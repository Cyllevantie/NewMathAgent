"""Independent multimodal vision reviewer for figures and PDF pages with strict 0/1/2 exit semantics."""

from __future__ import annotations

import base64
import io
import json
import logging
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import httpx

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProxyConfig
from core.runner.provider_credentials import read_provider_credential
from lib.utils.env_file import read_env_value

logger = logging.getLogger(__name__)

_DEFAULT_TIMEOUT_S = 75.0
_MAX_IMAGE_BYTES = 3_500_000
_MAX_IMAGE_SIDE = 2200
_JSON_BLOCK_RE = re.compile(r"\{[\s\S]*\}")
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
_TRANSIENT_STATUSES = frozenset({408, 425, 429, 500, 502, 503, 504})
_RETRY_DELAYS_S: tuple[float, ...] = (1.5, 4.0)

_DATA_FIGURE_REVIEW_PROMPT = (
    "You are a strict academic publication visual reviewer inspecting a DATA FIGURE "
    "(line, bar, scatter, heatmap, boxplot, multi-panel, or 3D plot).\n"
    "Report ONLY clear readability defects that impair comprehension; do NOT fail for aesthetic taste or minor whitespace.\n"
    "Check these 11 concrete defects:\n"
    "1. Axis labels or tick values clipped or cut off at canvas borders.\n"
    "2. Legend covering curves, bars, scatter points, panel tags, or callouts, or clipped outside canvas.\n"
    "3. Overlapping or illegible x/y tick labels.\n"
    "4. Multi-panel subplots severely cramped or subplot titles colliding with adjacent panels.\n"
    "5. Multiple series indistinguishable in grayscale print (same color family with no distinct linestyle/marker).\n"
    "6. Numeric labels, thresholds, or annotations crossed by curves/bars, or opaque text boxes hiding data.\n"
    "7. Low contrast text blending into its background color.\n"
    "8. Inset zoom, stat callout, and legend stacked on each other or hiding primary data.\n"
    "9. Log-axis minor ticks merging into a dense black comb, or crowded dual-y labels.\n"
    "10. Panel labels colliding with spines/legends, or edge callouts colliding.\n"
    "11. Blank/pure-white output, garbled glyphs, or obvious rendering artifacts.\n"
    "When uncertain whether something hurts readability, pass and put optional suggestions in \"notes\".\n"
    "Return ONLY valid JSON with schema:\n"
    '{"verdict": "pass" | "fail", '
    '"issues": [{"code": "<short_snake_case>", "severity": "blocker" | "major", '
    '"location": "<region>", "description": "<concise defect>", "fix_hint": "<concrete edit>"}], '
    '"notes": ["<optional non-blocking polish tip>"]}\n'
    'If there are no readability defects, return {"verdict": "pass", "issues": [], "notes": []}.'
)

_DIAGRAM_FIGURE_REVIEW_PROMPT = (
    "You are a strict academic publication visual reviewer inspecting a DIAGRAM / FLOWCHART / ARCHITECTURE FIGURE.\n"
    "Step 1: List the visible connectors/arrows in \"edges\" (start node, end node, whether both ends cleanly touch a node "
    "or connector without dangling in empty space, and edge label if any).\n"
    "Step 2: Separate HARD READABILITY DEFECTS (\"issues\", must fix) from POLISH OBSERVATIONS (\"notes\", non-blocking):\n"
    "Hard defects (\"issues\"):\n"
    "1. Text clipped, overflowing its node box/canvas, or unreadably tiny.\n"
    "2. Nodes overlapping and hiding text or other boxes.\n"
    "3. Connectors crossing through nodes/text, broken lines, or dangling arrow endpoints (never ask to invent missing edges).\n"
    "4. Edge labels colliding with lines/nodes or ambiguous about which connector they belong to.\n"
    "5. Raw HTML/LaTeX code, garbled math glyphs, or broken shapes.\n"
    "Polish observations (\"notes\" only, NEVER put in \"issues\"): alignment, symmetry, whitespace balance, palette polish.\n"
    "Return ONLY valid JSON with schema:\n"
    '{"verdict": "pass" | "fail", '
    '"edges": [{"from": "<source>", "to": "<target>", "connected": true, "label": ""}], '
    '"issues": [{"code": "<short_snake_case>", "severity": "blocker" | "major", '
    '"location": "<region>", "description": "<concise defect>", "fix_hint": "<concrete edit>"}], '
    '"notes": ["<optional non-blocking observation>"]}\n'
    'If there are no hard defects, return {"verdict": "pass", "edges": [...], "issues": [], "notes": [...]}.'
)

_FIGURE_REVIEW_PROMPT = _DATA_FIGURE_REVIEW_PROMPT

_PDF_PAGE_REVIEW_PROMPT = (
    "You are a strict academic typesetting visual reviewer. Inspect this rendered paper page.\n"
    "Check for: overflow into margins, awkward blank half-pages, orphan headings at bottom edge, "
    "figure/table separated from caption, overlapping text/equations, or inconsistent font/spacing.\n"
    "Return ONLY valid JSON with schema:\n"
    '{"verdict": "pass" | "fail", "issues": [{"code": "<short_snake_case>", "severity": "blocker" | "major" | "minor", '
    '"location": "<region>", "description": "<concise defect>", "fix_hint": "<concrete LaTeX fix>"}], '
    '"notes": ["<optional polish tip>"]}\n'
    'If layout quality is clean, return {"verdict": "pass", "issues": [], "notes": []}.'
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
    reasoning_effort: str = "low"


def select_vision_prompt(mode: str = "figure", track: str = "") -> str:
    """Select the specialized visual review prompt based on review mode and figure track."""
    m = (mode or "figure").strip().lower()
    t = (track or "").strip().lower()
    if m == "pdf_page":
        return _PDF_PAGE_REVIEW_PROMPT
    if m == "diagram_figure" or (m == "figure" and t in ("html_katex", "diagram", "drawio", "tikz")):
        return _DIAGRAM_FIGURE_REVIEW_PROMPT
    return _DATA_FIGURE_REVIEW_PROMPT


def encode_image_for_vision(
    image_path: Path,
    *,
    max_bytes: int = _MAX_IMAGE_BYTES,
    max_side: int = _MAX_IMAGE_SIDE,
) -> tuple[str, str]:
    """Read an image and proportionally downscale/compress it if it exceeds vision API limits."""
    raw = image_path.read_bytes()
    ext = image_path.suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(ext, "image/png")

    needs_resize = len(raw) > max_bytes
    if not needs_resize:
        try:
            from PIL import Image

            with Image.open(io.BytesIO(raw)) as im:
                if max(im.size) > max_side:
                    needs_resize = True
        except Exception:
            needs_resize = False

    if needs_resize:
        try:
            from PIL import Image

            with Image.open(io.BytesIO(raw)) as im:
                if im.mode not in ("RGB", "L"):
                    im = im.convert("RGB")
                longest = max(im.size)
                if longest > max_side:
                    ratio = float(max_side) / float(longest)
                    resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
                    im = im.resize(
                        (max(1, int(im.size[0] * ratio)), max(1, int(im.size[1] * ratio))),
                        resample,
                    )
                buf = io.BytesIO()
                for quality in (85, 75, 65, 55):
                    buf.seek(0)
                    buf.truncate()
                    im.save(buf, format="JPEG", quality=quality, optimize=True)
                    if buf.tell() <= max_bytes:
                        break
                raw = buf.getvalue()
                mime = "image/jpeg"
        except Exception:
            logger.debug("Falling back to raw image bytes for %s", image_path.name)

    return base64.b64encode(raw).decode("ascii"), mime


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


def _post_with_retry(
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout_s: float,
    client: httpx.Client | None,
    cfg: VisionEndpointConfig | None = None,
    retry_delays: tuple[float, ...] = _RETRY_DELAYS_S,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> httpx.Response:
    """Send POST with bounded retries for transient network/5xx/429 errors without following redirects."""
    attempts = 0
    while True:
        try:
            resp = _post_without_redirects(
                url,
                headers=headers,
                payload=payload,
                timeout_s=timeout_s,
                client=client,
                cfg=cfg,
            )
        except httpx.TooManyRedirects:
            raise
        except (httpx.TimeoutException, httpx.ConnectError, httpx.RemoteProtocolError, OSError):
            if attempts >= len(retry_delays):
                raise
            sleep_fn(retry_delays[attempts])
            attempts += 1
            continue

        if resp.status_code not in _TRANSIENT_STATUSES or attempts >= len(retry_delays):
            return resp
        delay = retry_delays[attempts]
        retry_after = str(resp.headers.get("Retry-After") or "").strip()
        if retry_after.isdigit():
            delay = max(delay, min(float(retry_after), 20.0))
        sleep_fn(delay)
        attempts += 1


def _read_dotenv_secret(env_path: Path, key: str) -> str:
    return read_env_value(key, env_path, fallback_environ=False)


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


def _extract_json_verdict(raw_text: str, *, truncated: bool = False) -> tuple[int, list[dict[str, Any]]]:
    if truncated:
        return 2, [{"code": "vision_truncated", "severity": "info",
                    "description": "Vision output reached its token limit. A complete verdict is required."}]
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
    if (
        str(data.get("verdict", "")).strip().lower() not in ("pass", "fail")
        or not isinstance(raw_issues, list)
        or any(not isinstance(item, dict) or not str(item.get("description") or "").strip() for item in raw_issues)
    ):
        return 2, [
            {
                "code": "vision_invalid_schema",
                "severity": "info",
                "description": "Expected pass or fail and a structured list of findings.",
            }
        ]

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

    # Diagram connector audit: surface explicit dangling/unconnected edges if not already listed.
    raw_edges = data.get("edges")
    if isinstance(raw_edges, list):
        existing_codes = {i["code"] for i in issues}
        for edge in raw_edges:
            if isinstance(edge, dict) and edge.get("connected") is False:
                src_node = str(edge.get("from") or "?").strip()
                dst_node = str(edge.get("to") or "?").strip()
                if "dangling_connector" not in existing_codes:
                    issues.append(
                        {
                            "code": "dangling_connector",
                            "severity": "major",
                            "location": f"{src_node} -> {dst_node}",
                            "description": f"Connector between '{src_node}' and '{dst_node}' appears disconnected/dangling.",
                            "fix_hint": "Attach both connector endpoints cleanly to node borders.",
                            "source": "vision_reviewer",
                        }
                    )

    # Non-blocking polish notes stay severity='info' and never fail the figure.
    raw_notes = data.get("notes")
    if isinstance(raw_notes, list):
        for note in raw_notes:
            note_text = str(note.get("description") if isinstance(note, dict) else note or "").strip()
            if note_text:
                issues.append(
                    {
                        "code": "vision_polish_note",
                        "severity": "info",
                        "location": str(note.get("location") or "").strip() if isinstance(note, dict) else "",
                        "description": note_text,
                        "fix_hint": "",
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
    mime_type: str,
    prompt: str,
    *,
    max_tokens: int = 900,
    client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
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
        "max_tokens": max_tokens,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "base64", "media_type": mime_type, "data": image_b64},
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    }
    resp = _post_with_retry(
        url,
        headers=headers,
        payload=payload,
        timeout_s=cfg.timeout_s,
        client=client,
        cfg=cfg,
        sleep_fn=sleep_fn,
    )
    if resp.status_code != 200:
        return 2, [{"code": "vision_http_error", "severity": "info", "description": f"Vision endpoint HTTP {resp.status_code}."}]
    data = resp.json()
    blocks = data.get("content") if isinstance(data, dict) else []
    text = "\n".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
    truncated = isinstance(data, dict) and str(data.get("stop_reason") or "") == "max_tokens"
    return _extract_json_verdict(text, truncated=truncated)


def _call_openai_vision(
    cfg: VisionEndpointConfig,
    image_b64: str,
    mime_type: str,
    prompt: str,
    *,
    max_tokens: int = 900,
    client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int, list[dict[str, Any]]]:
    base = cfg.base_url.rstrip("/")
    url = f"{base}/chat/completions" if base.endswith("/v1") else f"{base}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg.api_key}",
        "Content-Type": "application/json",
    }
    payload: dict[str, Any] = {
        "model": cfg.model_id,
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_b64}"}},
                ],
            }
        ],
    }
    if cfg.reasoning_effort:
        payload["reasoning_effort"] = cfg.reasoning_effort

    resp = _post_with_retry(
        url,
        headers=headers,
        payload=payload,
        timeout_s=cfg.timeout_s,
        client=client,
        cfg=cfg,
        sleep_fn=sleep_fn,
    )
    # Retry once without reasoning_effort if provider rejects the field with HTTP 400.
    if (
        resp.status_code == 400
        and "reasoning_effort" in payload
        and "reasoning" in (resp.text or "").lower()
    ):
        fallback_payload = {k: v for k, v in payload.items() if k != "reasoning_effort"}
        resp = _post_with_retry(
            url,
            headers=headers,
            payload=fallback_payload,
            timeout_s=cfg.timeout_s,
            client=client,
            cfg=cfg,
            sleep_fn=sleep_fn,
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
    truncated = str(choices[0].get("finish_reason") or "") == "length"
    return _extract_json_verdict(text, truncated=truncated)


def review_image_with_vision(
    png_path: Path,
    context: dict[str, Any] | None = None,
    *,
    mode: str = "figure",
    config: VisionEndpointConfig | None = None,
    app_paths: AppPaths | None = None,
    http_client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int, list[dict[str, Any]]]:
    """Run an independent track-aware multimodal review on one image and return (0|1|2, issues)."""
    if not png_path.is_file():
        return 2, [{"code": "missing_png", "severity": "info", "description": f"PNG not found: {png_path}"}]

    cfg = config or resolve_vision_config(app_paths)
    if cfg is None:
        return 2, [{"code": "vision_unconfigured", "severity": "info", "description": "Vision API endpoint/key not configured."}]

    image_b64, mime_type = encode_image_for_vision(png_path)
    track = str((context or {}).get("track") or "")
    base_prompt = select_vision_prompt(mode=mode, track=track)
    if context:
        ctx_line = json.dumps(
            {k: v for k, v in context.items() if k in ("fig_id", "track", "width_mm", "page", "total_pages")},
            ensure_ascii=False,
        )
        prompt = f"{base_prompt}\nMetadata: {ctx_line}"
    else:
        prompt = base_prompt

    try:
        call = _call_anthropic_vision if cfg.api_type == "anthropic-messages" else _call_openai_vision
        code, findings = call(cfg, image_b64, mime_type, prompt, client=http_client, sleep_fn=sleep_fn)
        if code == 2 and any(item.get("code") == "vision_truncated" for item in findings):
            # Reasoning and JSON share the generation budget. A blind repeat can truncate forever.
            prompt += "\nReturn only the complete required JSON. Keep descriptions concise. Omit optional polish notes."
            return call(cfg, image_b64, mime_type, prompt, max_tokens=3600, client=http_client, sleep_fn=sleep_fn)
        return code, findings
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

    # Bind cached image judgments to the actual reviewer, without including credentials.
    _cb.cache_identity = (cfg.api_type, cfg.base_url, cfg.model_id, cfg.reasoning_effort)
    return _cb
