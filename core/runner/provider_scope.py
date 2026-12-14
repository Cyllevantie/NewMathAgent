"""Normalize and validate provider endpoints used for credential routing."""

from __future__ import annotations

from ipaddress import ip_address
from urllib.parse import urlsplit


def is_loopback_host(value: str) -> bool:
    """Return whether a literal host name or IP address is loopback."""
    host = str(value or "").strip().lower()
    if host in {"localhost", "localhost."}:
        return True
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    if "%" in host:
        host = host.split("%", 1)[0]
    try:
        address = ip_address(host)
    except ValueError:
        return False
    mapped = getattr(address, "ipv4_mapped", None)
    return bool(mapped.is_loopback if mapped is not None else address.is_loopback)


def provider_origin(base_url: str) -> tuple[str, str, int]:
    """Return a validated provider scheme, host, and effective port."""
    raw = str(base_url or "").strip()
    if any(ord(char) < 0x20 for char in raw):
        raise ValueError("The provider URL is invalid.")
    try:
        parsed = urlsplit(raw)
        host = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError("The provider URL is invalid.") from exc
    scheme = parsed.scheme.lower()
    if (
        scheme not in {"http", "https"}
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Use an HTTP(S) provider URL without credentials, query, or fragment.")
    if scheme != "https" and not is_loopback_host(host):
        raise ValueError("Non-loopback provider endpoints must use HTTPS.")
    effective_port = port if port is not None else (443 if scheme == "https" else 80)
    return scheme, host.rstrip(".").lower(), effective_port


def validate_provider_url(base_url: str) -> str:
    """Validate a provider endpoint and return its trimmed URL."""
    provider_origin(base_url)
    return str(base_url or "").strip()


def provider_endpoint_scope(base_url: str) -> str:
    """Return the canonical provider endpoint including its configured base path."""
    scheme, host, port = provider_origin(base_url)
    parsed = urlsplit(str(base_url or "").strip())
    path = parsed.path.rstrip("/")
    display_host = f"[{host}]" if ":" in host else host
    return f"{scheme}://{display_host}:{port}{path}"


def provider_credential_scope(api_type: str, base_url: str) -> str:
    """Return a protocol-qualified provider endpoint identity."""
    return f"{api_type}|{provider_endpoint_scope(base_url)}"


def require_provider_scope_match(
    expected_api_type: str, expected_base_url: str, actual_api_type: str, actual_base_url: str,
) -> None:
    """Reject a model route that would send one provider's key to another endpoint."""
    if provider_credential_scope(expected_api_type, expected_base_url) != provider_credential_scope(
        actual_api_type, actual_base_url,
    ):
        raise ValueError("Configured model route does not match the saved API key endpoint.")


def validate_profile_provider_routes(profile: object) -> None:
    """Validate URL safety for primary, chat subagent, and all per-unit provider routes."""
    primary = getattr(profile, "provider")
    validate_provider_url(primary.base_url)
    chat_provider = getattr(profile, "chat_subagent_provider", None)
    if chat_provider is not None and str(getattr(chat_provider, "base_url", "") or "").strip():
        validate_provider_url(chat_provider.base_url)
    overrides = getattr(profile, "unit_model_overrides") or {}
    for provider in overrides.values():
        if str(getattr(provider, "base_url", "") or "").strip():
            validate_provider_url(provider.base_url)
