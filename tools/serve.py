"""Serve public/ on the LAN for previewing, telling browsers never to cache.

Usage: python3 tools/serve.py [port]   (default 8765, all interfaces)
"""
import functools, http.server, pathlib, socket, sys

class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
root = pathlib.Path(__file__).resolve().parent.parent / "public"
handler = functools.partial(NoCache, directory=str(root))

class DualStack(http.server.ThreadingHTTPServer):
    # server.local resolves to IPv6 first on Macs; listen on both families.
    address_family = socket.AF_INET6

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()

DualStack(("::", port), handler).serve_forever()
