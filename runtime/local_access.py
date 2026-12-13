"""Loopback-only network address checks for the local application server."""

from __future__ import annotations

import ipaddress


def is_loopback_host(host: str) -> bool:
    """Return whether a hostname is an explicit loopback name or address."""
    value = str(host or "").strip().lower()
    if value in ("localhost", "localhost."):
        return True
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    if "%" in value:
        value = value.split("%", 1)[0]
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    mapped = getattr(address, "ipv4_mapped", None)
    return bool(mapped.is_loopback if mapped is not None else address.is_loopback)


def require_loopback_host(host: str) -> str:
    """Return a normalized loopback bind host or reject external exposure."""
    value = str(host or "").strip()
    if not is_loopback_host(value):
        raise ValueError("The local application server may bind only to a loopback address.")
    if value.startswith("[") and value.endswith("]"):
        return value[1:-1]
    return value


def is_loopback_client(host: str) -> bool:
    """Allow network clients only from loopback, with explicit in-process test identities."""
    value = str(host or "").strip().lower()
    return value in ("testclient", "testserver") or is_loopback_host(value)


def is_local_host_header(value: str) -> bool:
    """Accept only loopback host names and the in-process test host."""
    from urllib.parse import urlsplit

    host = str(value or "").strip()
    try:
        parsed = urlsplit("//" + host)
        return parsed.hostname == "testserver" or bool(parsed.hostname and is_loopback_host(parsed.hostname))
    except ValueError:
        return False


def is_local_origin(origin: str) -> bool:
    """Return whether a browser Origin resolves syntactically to loopback."""
    from urllib.parse import urlsplit

    try:
        parsed = urlsplit(origin)
        return (
            parsed.scheme in ("http", "https")
            and parsed.username is None
            and parsed.password is None
            and bool(parsed.hostname and is_loopback_host(parsed.hostname))
        )
    except ValueError:
        return False


def provider_origin(base_url: str) -> tuple[str, str, int]:
    """Normalize an upstream API origin after rejecting ambiguous URL features."""
    from urllib.parse import urlsplit

    raw = str(base_url or "").strip()
    try:
        parsed = urlsplit(raw)
        host = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError("The provider URL is invalid.") from exc
    if (
        parsed.scheme not in ("http", "https")
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Use an HTTP(S) provider URL without credentials, query, or fragment.")
    if parsed.scheme != "https" and not is_loopback_host(host):
        raise ValueError("Non-loopback provider endpoints must use HTTPS.")
    default_port = 443 if parsed.scheme == "https" else 80
    return parsed.scheme.lower(), host.rstrip(".").lower(), port or default_port
