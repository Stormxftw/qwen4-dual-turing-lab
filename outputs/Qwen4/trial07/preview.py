"""Serve only the reviewed static app on a loopback-only origin."""
import webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import sys

arm = 'Wayfare' if '--Wayfare' in sys.argv else 'Binwise'
port = 19001 if arm=='Wayfare' else 19002
home = Path(__file__).resolve().parent / arm / "app"
types = {
    "index.html": "text/html",
    "style.css": "text/css",
    "app.js": "text/javascript",
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{port}":
            return self.send_error(403)
        name = self.path.partition("?")[0][1:] or "index.html"
        if name not in types:
            return self.send_error(404)
        data = (home / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", types[name] + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    for f in types:
        if not (home / f).is_file():
            sys.exit(f"Missing {home/f}")
    url = f"http://127.0.0.1:{port}/"
    try:
        with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
            print(url, "| Press Ctrl+C to stop", flush=True)
            if "--no-browser" not in sys.argv:
                webbrowser.open(url)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError as e:
        sys.exit(f"{e} Close any other copy of {arm}.")

