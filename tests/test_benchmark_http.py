import importlib.util
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import threading
import time
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/performance-engineering/scripts/benchmark_http.py"
spec = importlib.util.spec_from_file_location("benchmark_http", SCRIPT)
benchmark = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = benchmark
spec.loader.exec_module(benchmark)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = 200, b"ok"
        if self.path == "/failure":
            status, body = 503, b"unavailable"
        elif self.path == "/timeout":
            time.sleep(1.2)
            return
        elif self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/ok")
            self.end_headers()
            return
        elif self.path == "/truncated":
            self.send_response(200)
            self.send_header("Content-Length", "100")
            self.end_headers()
            self.wfile.write(b"partial")
            return
        elif self.path == "/oversized":
            self.send_response(200)
            self.send_header("Content-Length", str(benchmark.MAX_BODY_BYTES + 1))
            self.end_headers()
            return
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def invoke(self, path, *args):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), self.base + path, *args],
            capture_output=True, text=True, timeout=15,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_success_and_warmup_are_separate(self):
        code, report = self.invoke("/ok", "--warmup", "3", "--requests", "10", "--concurrency", "3")
        self.assertEqual(code, 0)
        self.assertEqual(report["warmup"]["succeeded"], 3)
        measurement = report["measurement"]
        self.assertEqual(measurement["succeeded"], 10)
        self.assertEqual(measurement["status_counts"], {"200": 10})
        self.assertEqual(measurement["failed"], 0)
        self.assertGreater(measurement["successful_requests_per_second"], 0)
        latency = measurement["success_latency_ms"]
        self.assertLessEqual(latency["p50"], latency["p95"])
        self.assertLessEqual(latency["p95"], latency["p99"])

    def test_http_errors_fail_without_success_latency(self):
        code, report = self.invoke("/failure", "--warmup", "0", "--requests", "3")
        self.assertEqual(code, 1)
        self.assertEqual(report["measurement"]["status_counts"], {"503": 3})
        self.assertEqual(report["measurement"]["failure_counts"], {"unexpected_status": 3})
        self.assertIsNone(report["measurement"]["success_latency_ms"]["p95"])

    def test_failed_warmup_skips_measurement(self):
        code, report = self.invoke("/failure", "--warmup", "2")
        self.assertEqual(code, 1)
        self.assertEqual(report["warmup"]["failed"], 2)
        self.assertIsNone(report["measurement"])

    def test_redirect_is_not_followed(self):
        code, report = self.invoke("/redirect", "--warmup", "0", "--requests", "1")
        self.assertEqual(code, 1)
        self.assertEqual(report["measurement"]["status_counts"], {"302": 1})

    def test_socket_timeout_fails(self):
        code, report = self.invoke("/timeout", "--warmup", "0", "--requests", "1", "--timeout", "1")
        self.assertEqual(code, 1)
        self.assertEqual(report["measurement"]["failure_counts"], {"timeout": 1})

    def test_truncated_body_fails(self):
        code, report = self.invoke("/truncated", "--warmup", "0", "--requests", "1")
        self.assertEqual(code, 1)
        self.assertEqual(report["measurement"]["failure_counts"], {"incomplete_response": 1})

    def test_oversized_body_fails(self):
        code, report = self.invoke("/oversized", "--warmup", "0", "--requests", "1")
        self.assertEqual(code, 1)
        self.assertEqual(report["measurement"]["failure_counts"], {"response_too_large": 1})

    def test_invalid_targets_rejected(self):
        for url in (
            "https://127.0.0.1/", "http://example.com/", "http://localhost/",
            "http://127.0.0.1.example.com/", "http://127.0.0.1:0/",
            "http://user@127.0.0.1/", "http://127.0.0.1/#fragment",
        ):
            with self.subTest(url=url), self.assertRaises(benchmark.argparse.ArgumentTypeError):
                benchmark.parse_target(url)
        self.assertEqual(benchmark.parse_target("http://[::1]:3000/a?b=1").path, "/a?b=1")

    def test_cli_bounds(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), self.base, "--concurrency", "33"],
            capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(proc.returncode, 2)

    def test_percentile_nearest_rank_and_failure_accounting(self):
        results = [(200, None, float(x)) for x in range(1, 101)]
        results.append((503, "unexpected_status", None))
        report = benchmark.summarize(results, 2.0)
        self.assertEqual(report["success_latency_ms"], {"p50": 50, "p95": 95, "p99": 99})
        self.assertEqual(report["successful_requests_per_second"], 50)
        self.assertEqual(report["failed"], 1)
        self.assertAlmostEqual(report["failure_rate"], 1 / 101)


if __name__ == "__main__":
    unittest.main()
