"""Restrict the application HTTP boundary to the local machine."""

from __future__ import annotations

from urllib.parse import urlsplit

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from core.runner.provider_scope import (
    is_loopback_host,
    provider_endpoint_scope,
    provider_origin,
    validate_provider_url,
)


def require_loopback_bind(host: str) -> str:
    """Return a valid loopback bind address or raise to prevent remote exposure."""
    value = str(host or "").strip()
    if not is_loopback_host(value):
        raise ValueError("The local application server may bind to loopback addresses only.")
    return value[1:-1] if value.startswith("[") and value.endswith("]") else value


def provider_origins_match(first: str, second: str) -> bool:
    """Compare providers by normalized scheme, host, and port."""
    return provider_origin(first) == provider_origin(second)


def provider_endpoint_matches(first: str, second: str) -> bool:
    """Compare full provider scopes, including protocol and base path."""
    return provider_endpoint_scope(first) == provider_endpoint_scope(second)


def validate_provider_key_scope(base_url: str, marker: str, api_type: str) -> None:
    """Reject an unbound key or an endpoint that differs from its saved scope."""
    expected = f"{api_type}|{provider_endpoint_scope(base_url)}"
    if not marker or marker != expected:
        raise ValueError("Saved API key is not bound to this provider endpoint. Enter it again and save the settings.")


def is_local_host_header(value: str, service_port: int | None = None) -> bool:
    """Accept only loopback hosts and the in-process test client host."""
    try:
        parsed = urlsplit("//" + str(value or "").strip())
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        return False
    if host == "testserver":
        return True
    if not host or parsed.username is not None or parsed.password is not None or not is_loopback_host(host):
        return False
    return service_port is None or port is None or port == service_port


def is_local_origin(value: str, request_host: str, service_port: int | None = None) -> bool:
    """Accept same-service loopback origins and the local development UI."""
    try:
        origin = urlsplit(value)
        host = urlsplit("//" + str(request_host or "").strip())
        origin_port = origin.port or (443 if origin.scheme == "https" else 80)
        request_port = service_port
    except ValueError:
        return False
    allowed_ports = {5173}
    if request_port is not None:
        allowed_ports.add(request_port)
    return (
        origin.scheme in {"http", "https"}
        and bool(origin.hostname and is_loopback_host(origin.hostname))
        and origin.username is None
        and origin.password is None
        and origin.path in {"", "/"}
        and not origin.query
        and not origin.fragment
        and (origin.scheme == "http" or request_port == 443)
        and origin_port in allowed_ports
    )


class LocalOnlyMiddleware(BaseHTTPMiddleware):
    """Reject non-loopback peers, hosts, and browser origins before application routes."""

    async def dispatch(self, request: Request, call_next) -> Response:
        peer = request.client.host if request.client else ""
        if peer.lower() not in {"testclient", "testserver"} and not is_loopback_host(peer):
            return JSONResponse(status_code=403, content={"detail": "Local access only."})
        host_header = request.headers.get("host", "")
        server = request.scope.get("server") or (None, None)
        service_port = server[1] if len(server) > 1 else None
        if not is_local_host_header(host_header, service_port):
            return JSONResponse(status_code=400, content={"detail": "Invalid local host."})
        origin = request.headers.get("origin")
        if origin and not is_local_origin(origin, host_header, service_port):
            return JSONResponse(status_code=403, content={"detail": "Local browser origin required."})
        return await call_next(request)
