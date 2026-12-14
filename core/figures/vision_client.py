"""Independent multimodal vision reviewer for figures and PDF pages with strict 0/1/2 exit semantics."""

from __future__ import annotations

import base64
import json
import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProxyConfig
from core.runner.provider_scope import provider_credential_scope
from core.runner.provider_credentials import read_provider_credential

logger = logging.getLogger(__name__)

_DEFAULT_TIMEOUT_S = 35.0
_JSON_BLOCK_RE = re.compile(r"\{[\s\S]*\}")
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})


def _post_without_redirects(
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout_s: float,
    client: httpx.Client | None,
    cfg: VisionEndpointConfig | None = None,
) -> httpx.Response:
    """Disable redirects even for injected clients while honoring configured proxy settings."""
    own = client is None
    if client is not None:
        session = client
    elif cfg is not None:
        kwargs = _build_httpx_kwargs(cfg)
        kwargs["follow_redirects"] = False
        session = httpx.Client(**kwargs)
    else:
        session = httpx.Client(timeout=timeout_s, follow_redirects=False)
    request = session.build_request("POST", url, headers=headers, json=payload)
    try:
        response = session.send(request, follow_redirects=False)
    finally:
        if own:
            session.close()
    if response.status_code in _REDIRECT_STATUSES:
        raise httpx.TooManyRedirects("Vision provider redirected; credentials were not sent to another endpoint.")
    return response

_FIGURE_REVIEW_PROMPT = (
    "You are a strict academic publication visual reviewer. Inspect this single figure image.\n"
    "Check for: text/label overlap, clipped text or axes, unreadable/tiny labels, legend covering data, "
    "broken math/garbled glyphs, low contrast or clutter, and missing narrative focus.\n"
    "Return ONLY valid JSON with schema:\n"
    '{"verdict": "pass" | "fail", "issues": [{"code": "<short_snake_case>", "severity": "blocker" | "major" | "minor", '
    '"location": "<region>", "description": "<concise defect>", "fix_hint": "<concrete edit>"}]}\n'
    "If there are no clear visual defects, return {\"verdict\": \"pass\", \"issues\": []}."
)

_PDF_PAGE_REVIEW_PROMPT = (
    "You are a strict academic typesetting visual reviewer. Inspect this rendered paper page.\n"
    "Check for: overflow into margins, awkward blank half-pages, orphan headings at bottom edge, "
    "figure/table separated from caption, overlapping text/equations, or inconsistent font/spacing.\n"
    "Return ONLY valid JSON with schema:\n"
    '{"verdict": "pass" | "fail", "issues": [{"code": "<short_snake_case>", "severity": "blocker" | "major" | "minor", '
    '"location": "<region>", "description": "<concise defect>", "fix_hint": "<concrete LaTeX fix>"}]}\n'
    "If layout quality is clean, return {\"verdict\": \"pass\", \"issues\": []}."
)


@dataclass(frozen=True)
class VisionEndpointConfig:
    """Resolved multimodal vision endpoint settings (never logs or exposes api_key)."""

    api_type: str
    base_url: str
    model_id: str
    api_key: str
    timeout_s: float = _DEFAULT_TIMEOUT_S
    proxy: ProxyConfig | None = None


def _build_httpx_kwargs(cfg: VisionEndpointConfig) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"timeout": cfg.timeout_s, "follow_redirects": False}
    proxy = cfg.proxy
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


def _read_dotenv_secret(env_path: Path, key: str) -> str:
    if not env_path.is_file():
        return ""
    try:
        for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            k, v = stripped.split("=", 1)
            if k.strip() == key:
                return v.strip().strip('"').strip("'")
    except OSError:
        return ""
    return ""


def resolve_vision_config(app_paths: AppPaths | None = None) -> VisionEndpointConfig | None:
    """Resolve independent vision API settings from env overrides or active model_profile.json."""
    if os.environ.get("VISION_DISABLE", "").strip().lower() in ("1", "true", "yes"):
        return None

    paths = app_paths or AppPaths.default()
    env_key = os.environ.get("VISION_API_KEY", "").strip()
    env_base = os.environ.get("VISION_API_BASE", "").strip()
    env_model = os.environ.get("VISION_MODEL", "").strip()
    env_type = os.environ.get("VISION_API_TYPE", "").strip()

    # Fall back to configured model profile + ZCODE_API_KEY (or VISION_API_KEY in .env).
    profile: ModelProfile | None = None
    if paths.model_profile_file.is_file():
        try:
            profile = ModelProfile.model_validate_json(paths.model_profile_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            profile = None

    if profile and not profile.vision.enabled:
        return None
    if env_key and env_base and env_model:
        return VisionEndpointConfig(
            api_type=env_type or "openai-chat-completions",
            base_url=env_base.rstrip("/"),
            model_id=env_model,
            api_key=env_key,
            proxy=profile.proxy if profile else None,
        )
    if profile is None:
        return None

    dedicated = not profile.vision.use_primary_provider
    provider = profile.vision if dedicated else profile.provider
    base_url = (env_base or provider.base_url or "").strip().rstrip("/")
    model_id = (env_model or provider.model_id or "").strip()
    api_type = (env_type or provider.api_type or "openai-chat-completions").strip()
    if not base_url or not model_id:
        return None

    dedicated_key = env_key or _read_dotenv_secret(paths.env_file, "VISION_API_KEY")
    if dedicated_key:
        api_key = dedicated_key
    elif not dedicated and not (env_base or env_type):
        try:
            api_key = read_provider_credential(
                paths,
                provider.api_type,
                provider.base_url,
                required=False,
            )
        except ValueError:
            api_key = ""
    else:
        api_key = ""
    if not api_key:
        return None
    return VisionEndpointConfig(
        api_type=api_type,
        base_url=base_url,
        model_id=model_id,
        api_key=api_key,
        proxy=profile.proxy,
    )


def _extract_json_verdict(raw_text: str) -> tuple[int, list[dict[str, Any]]]:
    text = (raw_text or "").strip()
    if not text:
        return 2, [{"code": "vision_empty_response", "severity": "info", "description": "Vision reviewer returned empty text."}]
    candidate = text
    match = _JSON_BLOCK_RE.search(text)
    if match:
        candidate = match.group(0)
    try:
        data = json.loads(candidate)
    except ValueError:
        return 2, [{"code": "vision_unparseable_response", "severity": "info", "description": "Vision reviewer output was not valid JSON."}]
    if not isinstance(data, dict):
        return 2, [{"code": "vision_invalid_schema", "severity": "info", "description": "Vision reviewer output must be a JSON object."}]

    raw_issues = data.get("issues")
    if (str(data.get("verdict", "")).strip().lower() not in ("pass", "fail")
            or not isinstance(raw_issues, list)
            or any(not isinstance(item, dict) or not str(item.get("description") or "").strip()
                   for item in raw_issues)):
        return 2, [{"code": "vision_invalid_schema", "severity": "info",
                    "description": "Expected pass or fail and a structured list of findings."}]
    issues: list[dict[str, Any]] = []
    for item in raw_issues:
        desc = str(item["description"]).strip()
        issues.append(
            {
                "code": str(item.get("code") or "vision_defect").strip(),
                "severity": str(item.get("severity") or "major").strip(),
                "location": str(item.get("location") or "").strip(),
                "description": desc,
                "fix_hint": str(item.get("fix_hint") or "").strip(),
                "source": "vision_reviewer",
            }
        )
    verdict = str(data.get("verdict") or "").strip().lower()
    if verdict == "fail" or any(i["severity"] in ("blocker", "major") for i in issues):
        return 1, issues
    return 0, issues


def _call_anthropic_vision(
    cfg: VisionEndpointConfig,
    image_b64: str,
    prompt: str,
    *,
    client: httpx.Client | None = None,
) -> tuple[int, list[dict[str, Any]]]:
    base = cfg.base_url.rstrip("/")
    url = f"{base}/messages" if base.endswith("/v1") else f"{base}/v1/messages"
    headers = {
        "x-api-key": cfg.api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": cfg.model_id,
        "max_tokens": 600,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "base64", "media_type": "image/png", "data": image_b64},
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    }
    resp = _post_without_redirects(
        url, headers=headers, payload=payload, timeout_s=cfg.timeout_s, client=client, cfg=cfg,
    )
    if resp.status_code != 200:
        return 2, [{"code": "vision_http_error", "severity": "info", "description": f"Vision endpoint HTTP {resp.status_code}."}]
    data = resp.json()
    blocks = data.get("content") if isinstance(data, dict) else []
    text = "\n".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
    return _extract_json_verdict(text)


def _call_openai_vision(
    cfg: VisionEndpointConfig,
    image_b64: str,
    prompt: str,
    *,
    client: httpx.Client | None = None,
) -> tuple[int, list[dict[str, Any]]]:
    base = cfg.base_url.rstrip("/")
    url = f"{base}/chat/completions" if base.endswith("/v1") else f"{base}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg.api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": cfg.model_id,
        "max_tokens": 600,
        "temperature": 0.0,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}"}},
                ],
            }
        ],
    }
    resp = _post_without_redirects(
        url, headers=headers, payload=payload, timeout_s=cfg.timeout_s, client=client, cfg=cfg,
    )
    if resp.status_code != 200:
        return 2, [{"code": "vision_http_error", "severity": "info", "description": f"Vision endpoint HTTP {resp.status_code}."}]
    data = resp.json()
    choices = data.get("choices") if isinstance(data, dict) else []
    if not choices or not isinstance(choices[0], dict):
        return 2, [{"code": "vision_empty_choices", "severity": "info", "description": "Vision response contained no choices."}]
    msg = choices[0].get("message") or {}
    content = msg.get("content")
    if isinstance(content, list):
        text = "\n".join(str(part.get("text") or "") for part in content if isinstance(part, dict))
    else:
        text = str(content or "")
    return _extract_json_verdict(text)


def review_image_with_vision(
    png_path: Path,
    context: dict[str, Any] | None = None,
    *,
    mode: str = "figure",
    config: VisionEndpointConfig | None = None,
    app_paths: AppPaths | None = None,
    http_client: httpx.Client | None = None,
) -> tuple[int, list[dict[str, Any]]]:
    """Run an independent multimodal review on one PNG and return (0|1|2, issues)."""
    if not png_path.is_file():
        return 2, [{"code": "missing_png", "severity": "info", "description": f"PNG not found: {png_path}"}]

    cfg = config or resolve_vision_config(app_paths)
    if cfg is None:
        return 2, [{"code": "vision_unconfigured", "severity": "info", "description": "Vision API endpoint/key not configured."}]

    image_b64 = base64.b64encode(png_path.read_bytes()).decode("ascii")
    base_prompt = _PDF_PAGE_REVIEW_PROMPT if mode == "pdf_page" else _FIGURE_REVIEW_PROMPT
    if context:
        ctx_line = json.dumps(
            {k: v for k, v in context.items() if k in ("fig_id", "width_mm", "page", "total_pages")},
            ensure_ascii=False,
        )
        prompt = f"{base_prompt}\nMetadata: {ctx_line}"
    else:
        prompt = base_prompt

    try:
        if cfg.api_type == "anthropic-messages":
            return _call_anthropic_vision(cfg, image_b64, prompt, client=http_client)
        return _call_openai_vision(cfg, image_b64, prompt, client=http_client)
    except Exception as exc:
        logger.exception("Vision review request failed for %s", png_path.name)
        return 2, [{"code": "vision_request_error", "severity": "info", "description": f"Vision review unavailable: {type(exc).__name__}"}]


def make_vision_callback(
    *,
    mode: str = "figure",
    app_paths: AppPaths | None = None,
    http_client: httpx.Client | None = None,
) -> Any | None:
    """Return a vision_fn callback when a vision endpoint is configured, or None otherwise."""
    cfg = resolve_vision_config(app_paths)
    if cfg is None:
        return None

    def _cb(png_path: Path, ctx: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
        return review_image_with_vision(png_path, ctx, mode=mode, config=cfg, http_client=http_client)

    return _cb
