#!/usr/bin/env python3
"""Bounded, dependency-free HTTP benchmark for isolated loopback GET endpoints."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import http.client
import json
import math
import sys
import time
from urllib.parse import urlsplit


MAX_BODY_BYTES = 4 * 1024 * 1024


@dataclass(frozen=True)
class Target:
    host: str
    port: int
    path: str


def parse_target(url):
    """Allow literal loopback HTTP only. No proxies, redirects or credentials."""
    try:
        parts = urlsplit(url)
        host = parts.hostname
        if (
            parts.scheme != "http"
            or host not in ("127.0.0.1", "::1")
            or parts.username is not None
            or parts.password is not None
            or parts.fragment
            or any(ord(char) < 32 or ord(char) == 127 for char in url)
        ):
            raise ValueError
        port = parts.port if parts.port is not None else 80
        if not 1 <= port <= 65535:
            raise ValueError
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        return Target(host, port, path)
    except ValueError:
        raise argparse.ArgumentTypeError(
            "use an HTTP URL with literal loopback host 127.0.0.1 or [::1], "
            "without credentials or fragments"
        ) from None


def bounded_int(minimum, maximum):
    def parse(value):
        try:
            result = int(value)
            if minimum <= result <= maximum:
                return result
        except ValueError:
            pass
        raise argparse.ArgumentTypeError(f"must be an integer from {minimum} to {maximum}")
    return parse


def request_once(target, timeout, expected_status):
    """Return status, failure category, and successful full-response latency."""
    start = time.perf_counter()
    conn = http.client.HTTPConnection(target.host, target.port, timeout=timeout)
    status = None
    try:
        conn.request("GET", target.path, headers={"Connection": "close"})
        with conn.getresponse() as response:
            status = response.status
            if status != expected_status:
                return status, "unexpected_status", None
            expected_length = response.length
            if expected_length is not None and expected_length > MAX_BODY_BYTES:
                return status, "response_too_large", None
            received = 0
            while True:
                chunk = response.read(min(65536, MAX_BODY_BYTES + 1 - received))
                if not chunk:
                    break
                received += len(chunk)
                if received > MAX_BODY_BYTES:
                    return status, "response_too_large", None
            if expected_length is not None and received != expected_length:
                return status, "incomplete_response", None
        return status, None, (time.perf_counter() - start) * 1000
    except TimeoutError:
        return status, "timeout", None
    except http.client.IncompleteRead:
        return status, "incomplete_response", None
    except (OSError, http.client.HTTPException, UnicodeError, ValueError):
        return status, "request_error", None
    finally:
        conn.close()


def run_batch(target, requests, concurrency, timeout, expected_status):
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        results = list(pool.map(
            lambda _: request_once(target, timeout, expected_status), range(requests)
        ))
    return results, time.perf_counter() - start


def percentile(values, percent):
    """Nearest-rank percentile; return None for no successful measurements."""
    if not values:
        return None
    return sorted(values)[math.ceil(len(values) * percent / 100) - 1]


def summarize(results, elapsed):
    latencies = [latency for _, error, latency in results if error is None]
    statuses = Counter(str(status) for status, _, _ in results if status is not None)
    failures = Counter(error for _, error, _ in results if error is not None)
    total = len(results)
    succeeded = len(latencies)
    return {
        "requests": total,
        "succeeded": succeeded,
        "failed": total - succeeded,
        "failure_rate": (total - succeeded) / total if total else 0,
        "status_counts": dict(sorted(statuses.items())),
        "failure_counts": dict(sorted(failures.items())),
        "elapsed_seconds": elapsed,
        "successful_requests_per_second": succeeded / elapsed if elapsed else 0,
        "success_latency_ms": {
            f"p{p}": percentile(latencies, p) for p in (50, 95, 99)
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", type=parse_target, help="isolated local read-only HTTP endpoint")
    parser.add_argument("--requests", type=bounded_int(1, 10000), default=100)
    parser.add_argument("--concurrency", type=bounded_int(1, 32), default=1)
    parser.add_argument("--warmup", type=bounded_int(0, 1000), default=10)
    parser.add_argument("--timeout", type=bounded_int(1, 30), default=5,
                        help="per-socket-operation timeout in seconds")
    parser.add_argument("--expected-status", type=bounded_int(200, 299), default=200)
    args = parser.parse_args(argv)

    config = {
        "host": args.url.host,
        "port": args.url.port,
        "requests": args.requests,
        "concurrency": args.concurrency,
        "warmup": args.warmup,
        "timeout_seconds": args.timeout,
        "expected_status": args.expected_status,
        "connection_mode": "new connection per request",
        "percentile_method": "nearest rank",
    }
    warmup, warmup_elapsed = run_batch(
        args.url, args.warmup, args.concurrency, args.timeout, args.expected_status
    )
    warmup_report = summarize(warmup, warmup_elapsed)
    report = {"config": config, "warmup": warmup_report, "measurement": None}
    if warmup_report["failed"]:
        print(json.dumps(report, indent=2))
        return 1

    results, elapsed = run_batch(
        args.url, args.requests, args.concurrency, args.timeout, args.expected_status
    )
    report["measurement"] = summarize(results, elapsed)
    print(json.dumps(report, indent=2))
    return int(report["measurement"]["failed"] > 0)


if __name__ == "__main__":
    sys.exit(main())
