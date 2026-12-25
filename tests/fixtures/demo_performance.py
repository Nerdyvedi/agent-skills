"""Manual end-to-end demo: python3 tests/fixtures/demo_performance.py.

Compare a local SQLite N+1 query endpoint with a grouped join over identical
synthetic data. Timing results are informational, not unit-test assertions.
"""

from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading


BENCHMARK = (
    Path(__file__).resolve().parents[2]
    / "skills/performance-engineering/scripts/benchmark_http.py"
)


def fetch_orders(db, optimized):
    with closing(sqlite3.connect(db)) as conn:
        queries = []
        conn.set_trace_callback(queries.append)
        if optimized:
            rows = conn.execute(
                "SELECT o.id, coalesce(sum(i.amount),0) FROM orders o "
                "LEFT JOIN items i ON i.order_id=o.id GROUP BY o.id ORDER BY o.id"
            ).fetchall()
        else:
            rows = [
                (order_id, conn.execute(
                    "SELECT coalesce(sum(amount),0) FROM items WHERE order_id=?",
                    (order_id,),
                ).fetchone()[0])
                for (order_id,) in conn.execute("SELECT id FROM orders ORDER BY id")
            ]
        return json.dumps(rows).encode(), len(queries)


def main():
    with tempfile.TemporaryDirectory() as temp:
        db = Path(temp) / "demo.sqlite"
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.executescript(
                "CREATE TABLE orders (id INTEGER PRIMARY KEY); "
                "CREATE TABLE items (order_id INTEGER, amount INTEGER);"
            )
            conn.executemany("INSERT INTO orders VALUES (?)", [(i,) for i in range(1, 301)])
            conn.executemany(
                "INSERT INTO items VALUES (?,?)",
                [(i, n) for i in range(1, 301) for n in range(1, 5)],
            )

        before, before_queries = fetch_orders(db, False)
        after, after_queries = fetch_orders(db, True)
        assert before == after, "The candidate changed the payload"
        print(f"Identical payload: {len(before)} bytes; SQL queries: {before_queries} -> {after_queries}")

        class Handler(BaseHTTPRequestHandler):
            optimized = False

            def do_GET(self):
                payload, _ = fetch_orders(db, self.optimized)
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        target = f"http://127.0.0.1:{server.server_port}/orders"
        command = [
            sys.executable, str(BENCHMARK), target,
            "--requests", "100", "--concurrency", "1", "--warmup", "10",
        ]
        print(f"Benchmark: {' '.join(command)}", flush=True)
        measurements = {"baseline": [], "candidate": []}
        try:
            for optimized in (False, True, True, False, False, True):
                Handler.optimized = optimized
                result = subprocess.run(command, text=True, capture_output=True, check=True, timeout=120)
                report = json.loads(result.stdout)["measurement"]
                label = "candidate" if optimized else "baseline"
                measurements[label].append(report)
                print(f"{label}: {json.dumps(report)}", flush=True)
            for label, reports in measurements.items():
                values = [r["success_latency_ms"]["p95"] for r in reports]
                print(f"{label} p95 median: {statistics.median(values):.2f} ms; "
                      f"range: {min(values):.2f}–{max(values):.2f} ms")
        finally:
            server.shutdown()
            server.server_close()
            worker.join()


if __name__ == "__main__":
    main()
