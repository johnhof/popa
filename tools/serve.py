"""Serve public/ on the LAN for previewing, telling browsers never to cache.

Usage: python3 tools/serve.py [port]   (default 8765, all interfaces)
"""
import functools, http.server, pathlib, sys

class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
root = pathlib.Path(__file__).resolve().parent.parent / "public"
handler = functools.partial(NoCache, directory=str(root))
http.server.ThreadingHTTPServer(("0.0.0.0", port), handler).serve_forever()
