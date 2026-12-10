"""Serve public/ on the LAN for previewing, telling browsers never to cache.

Pages get preview-only tools injected (tools/dev/*.js), which never ship to
Firebase: an X to flag photos (saved to tools/flagged.txt) and a panel of
sliders for the yellow and the washes (saved to tools/tuning.json).

Usage: python3 tools/serve.py [port]   (default 8765, all interfaces, IPv4 and IPv6)
"""
import functools, http.server, json, pathlib, socket, sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent / "public"
FLAGS = TOOLS / "flagged.txt"
TUNING = TOOLS / "tuning.json"
# Slider variables and their allowed ranges.
KNOBS = {
    "--yellow-l": (0.6, 1.0), "--yellow-c": (0.0, 0.25), "--yellow-h": (60.0, 130.0),
    "--yellow-wash": (0.0, 1.0),
    "--charcoal-near": (0.0, 1.0), "--charcoal-far": (0.0, 1.0), "--photo-gray": (0.0, 1.0),
}
INJECT = b'<script src="/__dev/flag.js"></script>\n<script src="/__dev/tune.js"></script>\n</body>'


def read_flags():
    return [l for l in FLAGS.read_text().splitlines() if l.strip()] if FLAGS.exists() else []


class Preview(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_body(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0].split("#")[0]
        if path in ("/__dev/flag.js", "/__dev/tune.js"):
            return self.send_body((TOOLS / "dev" / path.rsplit("/", 1)[1]).read_bytes(), "text/javascript")
        if path == "/__dev/tune":
            return self.send_body(TUNING.read_bytes() if TUNING.exists() else b"{}", "application/json")
        if path == "/__dev/flags":
            return self.send_body(json.dumps(read_flags()).encode(), "application/json")
        file = pathlib.Path(self.translate_path(path))
        if file.is_dir():
            file = file / "index.html"
        if file.suffix == ".html" and file.is_file():
            return self.send_body(file.read_bytes().replace(b"</body>", INJECT, 1), "text/html; charset=utf-8")
        super().do_GET()

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/__dev/tune":
            # Only the known knobs, clamped to their ranges.
            values = {k: round(min(hi, max(lo, float(body[k]))), 3) for k, (lo, hi) in KNOBS.items() if k in body}
            TUNING.write_text(json.dumps(values, indent=2) + "\n")
            return self.send_body(json.dumps(values).encode(), "application/json")
        if self.path != "/__dev/flag":
            return self.send_error(404)
        path = str(body.get("path", ""))
        # Only real files under public/ can be flagged.
        file = (ROOT / path.lstrip("/")).resolve()
        if not path.startswith("/") or ROOT not in file.parents or not file.is_file():
            return self.send_error(400, "not a file under public/")
        flags = read_flags()
        flags = [f for f in flags if f != path] if path in flags else flags + [path]
        FLAGS.write_text("".join(f + "\n" for f in sorted(flags)))
        self.send_body(json.dumps(flags).encode(), "application/json")


class DualStack(http.server.ThreadingHTTPServer):
    # server.local resolves to IPv6 first on Macs; listen on both families.
    address_family = socket.AF_INET6

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
DualStack(("::", port), functools.partial(Preview, directory=str(ROOT))).serve_forever()
