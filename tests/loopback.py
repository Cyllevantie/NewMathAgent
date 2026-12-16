"""Local test servers on high ports accepted by the CLI's HTTP transport."""

from errno import EADDRINUSE
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from random import sample
import socket


class _LoopbackServer(ThreadingHTTPServer):
    # Windows SO_REUSEADDR can bind an already occupied port and route a CLI
    # request to a different process. Keep the reservation exclusive until close.
    allow_reuse_address = False

    def server_bind(self) -> None:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def local_http_server(handler: type[BaseHTTPRequestHandler]) -> ThreadingHTTPServer:
    """Bind the server directly so the chosen port stays reserved until shutdown."""
    for port in sample(range(49152, 65536), 32):
        try:
            return _LoopbackServer(("127.0.0.1", port), handler)
        except OSError as exc:
            if getattr(exc, "winerror", None) not in (10013, 10048) and exc.errno != EADDRINUSE:
                raise
    raise OSError("No available loopback test port")
