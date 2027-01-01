"""Five-protocol model discovery client without disk persistence."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx

from core.contracts.schemas import ApiType, ProxyConfig
from core.runner.profile_router import resolve_model_capabilities

logger = logging.getLogger(__name__)

DISCOVERY_TIMEOUT_S = 10.0

_LEAKED_KEY_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"Bearer\s+[A-Za-z0-9._*+/-]{8,}", re.IGNORECASE),
    re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_.*-]{6,}"),
    re.compile(r"(?<![A-Za-z0-9])AIza[A-Za-z0-9_-]{10,}"),
)


def _redact_error_snippet(text: str, api_key: str) -> str:
    """Scrub exact API keys and echoed/partially-masked provider key tokens from error snippets."""
    out = str(text or "")
    if not out:
        return ""
    cleaned_key = str(api_key or "").strip()
    if len(cleaned_key) >= 4:
        out = out.replace(cleaned_key, "<REDACTED>")
    for pattern in _LEAKED_KEY_PATTERNS:
        out = pattern.sub("<REDACTED>", out)
    return out


@dataclass(frozen=True)
class DiscoveredModel:
    """Single model option returned from an upstream endpoint with capability preview."""

    id: str
    display_name: str
    supported_levels: list[str]
    context_window: int
    max_output_tokens: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "display_name": self.display_name,
            "supported_levels": self.supported_levels,
            "context_window": self.context_window,
            "max_output_tokens": self.max_output_tokens,
        }


@dataclass(frozen=True)
class DiscoveryResult:
    """Result of probing an upstream provider's available models endpoint."""

    ok: bool
    api_type: ApiType
    endpoint: str
    auth_mode: str
    models: list[DiscoveredModel]
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "api_type": self.api_type,
            "endpoint": self.endpoint,
            "auth_mode": self.auth_mode,
            "count": len(self.models),
            "models": [m.to_dict() for m in self.models],
            "error": self.error,
        }


def _build_models_endpoint(base_url: str, api_type: ApiType) -> str:
    clean = base_url.strip().rstrip("/")
    if not clean:
        raise ValueError("base_url must not be empty.")
    low = clean.lower()

    if api_type in ("google-generative-ai", "google-interactions"):
        if low.endswith("/v1beta/models") or low.endswith("/v1/models"):
            return clean
        if low.endswith("/v1beta") or low.endswith("/v1"):
            return f"{clean}/models"
        return f"{clean}/v1beta/models"

    if api_type == "anthropic-messages":
        if low.endswith("/v1/models"):
            return clean
        if low.endswith("/v1"):
            return f"{clean}/models"
        return f"{clean}/v1/models"

    # OpenAI chat completions / responses: avoid duplicating /v1/v1 or /v3/v1 or /v4/v1.
    if low.endswith("/models"):
        return clean
    if (
        low.endswith("/v1")
        or low.endswith("/v2")
        or low.endswith("/v3")
        or low.endswith("/v4")
        or low.endswith("/openai")
    ):
        return f"{clean}/models"
    return f"{clean}/v1/models"


def _build_fallback_models_endpoints(base_url: str, api_type: ApiType, primary: str) -> list[str]:
    """Return same-origin fallback model-listing endpoints when a protocol subpath lacks /models."""
    clean = base_url.strip().rstrip("/")
    parsed = urlsplit(clean)
    if not parsed.scheme or not parsed.netloc:
        return []
    origin = f"{parsed.scheme}://{parsed.netloc}"
    path = parsed.path.rstrip("/")
    low_path = path.lower()

    candidates: list[str] = []
    if api_type == "anthropic-messages":
        # Providers mounting an Anthropic adapter (e.g. /anthropic) often expose /v1/models on the parent path.
        for suffix in ("/anthropic/v1", "/anthropic", "/claude/v1", "/claude"):
            if low_path.endswith(suffix):
                parent_path = path[: len(path) - len(suffix)].rstrip("/")
                parent = f"{origin}{parent_path}"
                candidates.append(f"{parent}/v1/models")
                candidates.append(f"{parent}/models")
                break
        if primary.lower().endswith("/v1/models") and not low_path.endswith("/v1"):
            candidates.append(f"{clean}/models")
    elif api_type in ("openai-chat-completions", "openai-responses"):
        for suffix in ("/openai/v1", "/openai"):
            if low_path.endswith(suffix):
                parent_path = path[: len(path) - len(suffix)].rstrip("/")
                parent = f"{origin}{parent_path}"
                candidates.append(f"{parent}/v1/models")
                candidates.append(f"{parent}/models")
                break
        if primary.lower().endswith("/v1/models") and not low_path.endswith("/v1"):
            candidates.append(f"{clean}/models")

    seen = {primary}
    out: list[str] = []
    for cand in candidates:
        c_parsed = urlsplit(cand)
        if c_parsed.scheme != parsed.scheme or c_parsed.netloc != parsed.netloc:
            continue
        if cand not in seen:
            seen.add(cand)
            out.append(cand)
    return out


def _build_discovered_models(
    data: Any,
    *,
    api_type: ApiType,
    base_url: str,
) -> list[DiscoveredModel]:
    raw_pairs = _parse_model_ids(data, api_type)
    dedup: dict[str, str] = {}
    for mid, display in raw_pairs:
        dedup.setdefault(mid, display)
    models: list[DiscoveredModel] = []
    for mid in sorted(dedup.keys(), key=str.lower):
        caps = resolve_model_capabilities(mid, api_type=api_type, base_url=base_url)
        models.append(
            DiscoveredModel(
                id=mid,
                display_name=dedup[mid],
                supported_levels=caps.supported_levels,
                context_window=caps.context_window,
                max_output_tokens=caps.max_output_tokens,
            )
        )
    return models


def _build_httpx_kwargs(proxy: ProxyConfig | None) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"timeout": DISCOVERY_TIMEOUT_S, "follow_redirects": False}
    if proxy is None or proxy.mode == "system":
        kwargs["trust_env"] = True
        return kwargs
    if proxy.mode == "direct":
        kwargs["trust_env"] = False
        return kwargs
    kwargs["trust_env"] = False
    mounts: dict[str, httpx.HTTPTransport] = {}
    if proxy.http_proxy:
        mounts["http://"] = httpx.HTTPTransport(proxy=proxy.http_proxy)
    if proxy.https_proxy:
        mounts["https://"] = httpx.HTTPTransport(proxy=proxy.https_proxy)
    if mounts:
        kwargs["mounts"] = mounts
    return kwargs


def _parse_model_ids(payload: Any, api_type: ApiType) -> list[tuple[str, str]]:
    """Extract (model_id, display_name) pairs from OpenAI, Anthropic, or Gemini model lists."""
    pairs: list[tuple[str, str]] = []
    if not isinstance(payload, dict):
        return pairs

    if api_type in ("google-generative-ai", "google-interactions"):
        for item in payload.get("models") or []:
            if not isinstance(item, dict):
                continue
            raw_name = str(item.get("name") or item.get("id") or "").strip()
            if not raw_name:
                continue
            model_id = raw_name[len("models/") :] if raw_name.startswith("models/") else raw_name
            display = str(item.get("displayName") or model_id).strip()
            pairs.append((model_id, display))
        return pairs

    rows = payload.get("data")
    if not isinstance(rows, list):
        rows = payload.get("models") if isinstance(payload.get("models"), list) else []
    for item in rows:
        if isinstance(item, str) and item.strip():
            mid = item.strip()
            pairs.append((mid, mid))
        elif isinstance(item, dict):
            mid = str(item.get("id") or item.get("model") or item.get("name") or "").strip()
            if not mid:
                continue
            display = str(item.get("display_name") or item.get("displayName") or mid).strip()
            pairs.append((mid, display))
    return pairs


def discover_models(
    *,
    base_url: str,
    api_type: ApiType,
    api_key: str,
    proxy: ProxyConfig | None = None,
) -> DiscoveryResult:
    """Query an upstream provider for available models across all 5 supported API protocols."""
    endpoint = _build_models_endpoint(base_url, api_type)
    client_kwargs = _build_httpx_kwargs(proxy)

    attempts: list[tuple[str, dict[str, str]]] = []
    if api_type == "anthropic-messages":
        attempts.append(
            ("x-api-key", {"x-api-key": api_key, "anthropic-version": "2023-06-01", "Accept": "application/json"})
        )
        # Many relays expose Anthropic endpoints behind Bearer auth rather than x-api-key.
        attempts.append(
            (
                "bearer_fallback",
                {
                    "Authorization": f"Bearer {api_key}",
                    "anthropic-version": "2023-06-01",
                    "Accept": "application/json",
                },
            )
        )
    elif api_type in ("google-generative-ai", "google-interactions"):
        # Always pass Gemini keys via x-goog-api-key header instead of URL query string.
        attempts.append(("x-goog-api-key", {"x-goog-api-key": api_key, "Accept": "application/json"}))
    else:
        attempts.append(("bearer", {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}))

    last_error = ""
    used_auth = attempts[0][0]
    primary_not_found = False
    with httpx.Client(**client_kwargs) as client:
        for auth_mode, headers in attempts:
            used_auth = auth_mode
            try:
                resp = client.get(endpoint, headers=headers)
            except httpx.HTTPError:
                logger.warning("Model discovery request failed for %s (%s)", endpoint, api_type, exc_info=True)
                last_error = "上游网络请求失败，请检查接口地址、网络连接或代理配置。"
                continue

            if resp.status_code == 200:
                try:
                    data = resp.json()
                except ValueError:
                    last_error = "上游返回的模型列表不是合法 JSON。"
                    continue
                return DiscoveryResult(
                    ok=True,
                    api_type=api_type,
                    endpoint=endpoint,
                    auth_mode=auth_mode,
                    models=_build_discovered_models(data, api_type=api_type, base_url=base_url),
                )

            raw_snippet = resp.text[:1000].strip().replace("\r", " ").replace("\n", " ")
            snippet = _redact_error_snippet(raw_snippet, api_key)[:200]
            last_error = f"HTTP {resp.status_code}: {snippet}"
            if resp.status_code in (404, 405):
                primary_not_found = True
                break

        if primary_not_found:
            fallback_endpoints = _build_fallback_models_endpoints(base_url, api_type, endpoint)
            fallback_auths: list[tuple[str, dict[str, str]]] = [
                ("bearer_sibling_fallback", {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}),
            ]
            if api_type == "anthropic-messages":
                fallback_auths.append(
                    (
                        "x-api-key_sibling_fallback",
                        {"x-api-key": api_key, "anthropic-version": "2023-06-01", "Accept": "application/json"},
                    )
                )
            for fb_endpoint in fallback_endpoints:
                for fb_auth_mode, fb_headers in fallback_auths:
                    try:
                        fb_resp = client.get(fb_endpoint, headers=fb_headers)
                    except httpx.HTTPError:
                        continue
                    if fb_resp.status_code == 200:
                        try:
                            fb_data = fb_resp.json()
                        except ValueError:
                            continue
                        return DiscoveryResult(
                            ok=True,
                            api_type=api_type,
                            endpoint=fb_endpoint,
                            auth_mode=fb_auth_mode,
                            models=_build_discovered_models(fb_data, api_type=api_type, base_url=base_url),
                        )
                    if fb_resp.status_code in (404, 405):
                        break

    return DiscoveryResult(
        ok=False,
        api_type=api_type,
        endpoint=endpoint,
        auth_mode=used_auth,
        models=[],
        error=_redact_error_snippet(last_error, api_key) or "无法获取模型列表",
    )
