"""Restrict the application HTTP boundary to the local machine."""

from __future__ import annotations

import os
from typing import Iterable, Mapping
from urllib.parse import urlsplit

from starlette.responses import JSONResponse

from core.runner.provider_scope import (
    is_loopback_host,
    provider_endpoint_scope,
    provider_origin,
    validate_provider_url,
)

DEFAULT_DEV_PORTS: frozenset[int] = frozenset({5173})
DEFAULT_SERVICE_PORT: int = 8000


def require_single_worker(workers: int | None = None, *, env: Mapping[str, str] | None = None) -> int:
    """Enforce single-process execution because runtime locks and SSE state live in-process."""
    environ = env if env is not None else os.environ
    candidates: list[tuple[str, str | int]] = []
    if workers is not None:
        candidates.append(("--workers", workers))
    for key in ("NMA_WORKERS", "WEB_CONCURRENCY"):
        raw = str(environ.get(key) or "").strip()
        if raw:
            candidates.append((key, raw))
    for source, raw_val in candidates:
        try:
            count = int(raw_val)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid worker count in {source}: {raw_val!r}") from exc
        if count != 1:
            raise ValueError(
                f"Single-process mode is required ({source}={count} is unsupported; use 1 worker)."
            )
    return 1


def resolve_allowed_ports(
    service_port: int | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> frozenset[int]:
    """Return the single-source set of loopback ports permitted for CORS and Origin checks."""
    environ = env if env is not None else os.environ
    ports: set[int] = set(DEFAULT_DEV_PORTS)
    if service_port is not None and int(service_port) > 0:
        ports.add(int(service_port))
    else:
        raw_port = str(environ.get("NMA_PORT") or "").strip()
        if raw_port.isdigit() and int(raw_port) > 0:
            ports.add(int(raw_port))
        else:
            ports.add(DEFAULT_SERVICE_PORT)
    extra_raw = str(environ.get("NMA_ALLOWED_PORTS") or "").strip()
    if extra_raw:
        for item in extra_raw.split(","):
            token = item.strip()
            if token.isdigit() and int(token) > 0:
                ports.add(int(token))
    return frozenset(ports)


def build_cors_origins(
    service_port: int | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> list[str]:
    """Build exact loopback CORS allow_origins derived from resolve_allowed_ports."""
    origins: list[str] = []
    for port in sorted(resolve_allowed_ports(service_port, env=env)):
        origins.append(f"http://localhost:{port}")
        origins.append(f"http://127.0.0.1:{port}")
        origins.append(f"http://[::1]:{port}")
    return origins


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


def is_local_origin(
    value: str,
    request_host: str,
    service_port: int | None = None,
    *,
    allowed_ports: Iterable[int] | None = None,
) -> bool:
    """Accept same-service loopback origins and the local development UI."""
    try:
        origin = urlsplit(value)
        urlsplit("//" + str(request_host or "").strip())
        origin_port = origin.port or (443 if origin.scheme == "https" else 80)
        request_port = service_port
    except ValueError:
        return False
    permitted = set(allowed_ports) if allowed_ports is not None else set(DEFAULT_DEV_PORTS)
    if request_port is not None:
        permitted.add(request_port)
    return (
        origin.scheme in {"http", "https"}
        and bool(origin.hostname and is_loopback_host(origin.hostname))
        and origin.username is None
        and origin.password is None
        and origin.path in {"", "/"}
        and not origin.query
        and not origin.fragment
        and (origin.scheme == "http" or request_port == 443)
        and origin_port in permitted
    )


class LocalOnlyMiddleware:
    """Pure ASGI middleware rejecting non-loopback peers, hosts, and origins without buffering SSE."""

    def __init__(self, app, *, allowed_ports: Iterable[int] | None = None) -> None:
        self.app = app
        self._allowed_ports: frozenset[int] | None = (
            frozenset(int(p) for p in allowed_ports if int(p) > 0) if allowed_ports is not None else None
        )

    async def __call__(self, scope: dict, receive, send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        client = scope.get("client")
        peer = str(client[0]) if client and len(client) >= 1 and client[0] else ""
        if peer.lower() not in {"testclient", "testserver"} and not is_loopback_host(peer):
            resp = JSONResponse(status_code=403, content={"detail": "Local access only."})
            await resp(scope, receive, send)
            return
        host_header = ""
        origin = ""
        for raw_k, raw_v in scope.get("headers") or ():
            k = raw_k.lower()
            if k == b"host":
                host_header = raw_v.decode("latin-1", errors="ignore")
            elif k == b"origin":
                origin = raw_v.decode("latin-1", errors="ignore")
        server = scope.get("server") or (None, None)
        service_port = server[1] if len(server) > 1 else None
        if not is_local_host_header(host_header, service_port):
            resp = JSONResponse(status_code=400, content={"detail": "Invalid local host."})
            await resp(scope, receive, send)
            return
        if origin and not is_local_origin(origin, host_header, service_port, allowed_ports=self._allowed_ports):
            resp = JSONResponse(status_code=403, content={"detail": "Local browser origin required."})
            await resp(scope, receive, send)
            return
        await self.app(scope, receive, send)
