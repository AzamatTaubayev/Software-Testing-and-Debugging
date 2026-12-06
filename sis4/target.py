"""
target.py - a deliberately small server for SIS 4 load testing.
Based on the Week 12 practice target, with my changes (see README, section 1):

  * WORKERS raised from 5 to 8
  * three endpoints with different processing times instead of one:
      GET /items          0.04 s   (fast list)
      GET /items/<id>     0.06 s   (item detail)
      GET /items/search   0.25 s   (deliberately slow search)
    All three share the same pool of 8 workers, so slow searches take
    workers away from the fast endpoints.

Run it:   python3 target.py
It listens on http://127.0.0.1:8000 (local only - never point a load test at
a system you do not own).
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

WORKERS = 8                    # how many requests the server works on at once
WORK_SECONDS = {               # how long one request takes, per endpoint
    "list": 0.04,
    "item": 0.06,
    "search": 0.25,
}
ITEMS = [{"id": i, "name": f"Item {i}", "price": round(i * 1.5, 2)} for i in range(1, 101)]

gate = threading.Semaphore(WORKERS)


def route(path):
    """Return (endpoint kind, response body) for a path, or (None, None) for 404."""
    if path == "/items":
        return "list", {"items": ITEMS[:20], "total": len(ITEMS)}
    if path == "/items/search":                 # checked before /items/<id>
        return "search", {"results": ITEMS[:5], "query": "test"}
    if path.startswith("/items/"):
        item_id = path.rsplit("/", 1)[-1]
        if item_id.isdigit() and 1 <= int(item_id) <= len(ITEMS):
            return "item", ITEMS[int(item_id) - 1]
    return None, None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        kind, payload = route(urlparse(self.path).path)
        if kind is None:
            self._send(404, {"error": "not found", "path": self.path})
            return
        with gate:                              # only WORKERS get through here at a time
            time.sleep(WORK_SECONDS[kind])
            self._send(200, payload)

    def _send(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass                                    # quiet, so Locust output stays readable


if __name__ == "__main__":
    mix = {"list": 0.6, "item": 0.3, "search": 0.1}      # the workload model in locustfile.py
    w = sum(mix[k] * WORK_SECONDS[k] for k in mix)
    print("listening on http://127.0.0.1:8000")
    print(f"weighted service time: {w:.3f} s, capacity: {WORKERS} / {w:.3f} = {WORKERS / w:.0f} req/s")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
