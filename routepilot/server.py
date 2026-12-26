"""Loopback-only interactive studio; static allow-list and bounded JSON requests."""
import argparse, json
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .env import Layout, floor
from .learning import session, LAYOUT_SEEDS

ROOT = Path(__file__).resolve().parent.parent
ASSETS = {"/": ("web/index.html","text/html; charset=utf-8"),
          "/app.js": ("web/app.js","text/javascript; charset=utf-8"),
          "/style.css": ("web/style.css","text/css; charset=utf-8")}

@lru_cache(maxsize=12)
def cached(rows):
    return session(Layout(rows))

class Handler(BaseHTTPRequestHandler):
    def out(self, code, data, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def json(self, code, value):
        self.out(code, json.dumps(value, allow_nan=False).encode(), "application/json")

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ASSETS:
            filename, content_type = ASSETS[path]
            self.out(200,(ROOT / filename).read_bytes(),content_type)
        elif path == "/api/presets":
            self.json(200, [{"seed": seed, "rows": floor(seed).rows} for seed in LAYOUT_SEEDS])
        elif path == "/api/health":
            self.json(200, {"status":"ok"})
        else:
            self.json(404, {"error":"Not found"})

    def do_POST(self):
        if self.path != "/api/train":
            return self.json(404, {"error":"Not found"})
        if self.headers.get_content_type() != "application/json":
            return self.json(415, {"error":"JSON required"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2048:
                return self.json(413, {"error":"Expected a small layout."})
            body = json.loads(self.rfile.read(length))
            rows = body.get("rows") if isinstance(body, dict) else None
            if not isinstance(rows, list) or any(not isinstance(row,str) for row in rows):
                raise ValueError("Expected rows of text.")
            self.json(200, cached(tuple(rows)))
        except (ValueError, UnicodeError) as exc:
            self.json(400, {"error":str(exc)})

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8775)
    args = p.parse_args()
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"RoutePilot · http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
