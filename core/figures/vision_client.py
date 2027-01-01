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
from core.runner.provider_credentials import (
    read_provider_credential,
    read_scoped_vision_credential,
    resolve_slot_card_credential,
)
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
    "Step 2: Separate HARD READABILITY DEFECTS (\"issues\", MUST return verdict=\"fail\") from POLISH OBSERVATIONS (\"notes\", non-blocking):\n"
    "Hard defects (\"issues\", severity=\"blocker\" or \"major\"):\n"
    "1. Any text, box, arrow, or sub-panel clipped, truncated, touching/cut off by canvas borders, or half-rendered.\n"
    "2. Nodes or text blocks overlapping/colliding and hiding text or other boxes.\n"
    "3. Severely overcrowded wall of tightly crammed boxes where labels wrap awkwardly or become unreadable (<8pt printed).\n"
    "4. Connectors crossing through nodes/text, broken lines, or dangling arrow endpoints (never ask to invent missing edges).\n"
    "5. Edge labels colliding with lines/nodes or ambiguous about which connector they belong to.\n"
    "6. Raw HTML/LaTeX code, garbled math glyphs, or broken shapes.\n"
    "7. Severe formula overload (`formula_overload`): a methodology flowchart/roadmap stuffed with >4 dense multi-line equation "
    "blocks so it reads like a formula cheat-sheet instead of refined summary boxes connected by labeled arrows (flag in \"issues\" "
    "if equation walls crowd out step summaries or hurt scannability; put mild formula-trimming advice in \"notes\").\n"
    "Polish observations (\"notes\" only, NEVER put in \"issues\"): minor alignment tweaks, subtle palette preference, or bare/plain "
    "PPT-like boxes that could be enriched with inline micro-illustrations, mini curves, or layered stage accents.\n"
    "Return ONLY valid JSON with schema:\n"
    '{"verdict": "pass" | "fail", '
    '"edges": [{"from": "<source>", "to": "<target>", "connected": true, "label": ""}], '
    '"issues": [{"code": "<short_snake_case>", "severity": "blocker" | "major", '
    '"location": "<region>", "description": "<concise defect>", "fix_hint": "<concrete edit>"}], '
    '"notes": ["<optional non-blocking observation>"]}\n'
    'If there are no hard defects, return {"verdict": "pass", "edges": [...], "issues": [], "notes": [...]}.'
)

_FIGURE_REVIEW_PROMPT = _DATA_FIGURE_REVIEW_PROMPT

_MECHANISM_PHYSICS_REVIEW_PROMPT = (
    "You are a strict mathematical-physics and technical-illustration reviewer auditing a PHYSICAL / GEOMETRIC MECHANISM "
    "FIGURE (including Flat-3D / 2.5D isometric vector schematics, cutaways, optical ray diagrams, and control-volume models).\n"
    "Check BOTH physical/geometric plausibility against the provided topic & paper excerpt AND publication readability.\n"
    "Report ONLY concrete, objective physical/geometric contradictions or hard readability defects in \"issues\" (verdict=\"fail\"); "
    "do NOT fail for harmless stylistic taste or schematic (non-to-scale) proportions when dimensions are clearly labeled.\n"
    "Check these 7 concrete failure classes:\n"
    "1. `physics_direction_error`: Optical rays clearly violate reflection/refraction laws, mirror tilt contradicts the bisector normal "
    "(normal not perpendicular to mirror), or symmetric optical cone edges have noticeably unequal lengths/asymmetric angles; shadow cast "
    "on the sunlit side; closed magnetic-flux or circulation loops do NOT form a continuous self-consistent loop (e.g. both air gaps of a "
    "U-core + rail circuit pointing upward simultaneously violating div(B)=0, OR a zoomed air-gap inset whose field arrows point opposite "
    "to the main loop passing through that same gap); heat/mass/current/fluid flux arrows point opposite to the stated gradient or process; "
    "force/reaction vectors (+F_k / -F_k, F_e, gravity, thrust) float off-axis away from the acted body or contradict their upward/downward text label.\n"
    "2. `geometry_occlusion_error`: Impossible 2.5D/3D occlusion, clipping, mid-air disconnected lines, or Z-order stacking inversion "
    "(e.g., a spring, pillar, or support sandwiched beneath an upper body like a car body drawn ON TOP OF / cutting across the upper body's "
    "front wall instead of tucked cleanly underneath; a heavy horizontal body balanced off-center like a desk lamp on a single corner post "
    "or an externally fixed rail sitting on top of the moving base; coils pasted as disconnected flat blocks on side faces instead of wrapping "
    "symmetrically around poles; floating mid-air dashed rays/lines that do not radiate from a real vertex or terminate on any surface; "
    "back objects drawn over foreground objects; light cone or overflow ray cutting straight through a solid receiver/barrier without truncation "
    "or shadow; base floating disconnected above its platform).\n"
    "3. `perspective_topology_mismatch`: Conflicting viewpoints or broken ellipse foreshortening within one 2.5D scene, mismatched cutaway "
    "walls vs outer shell contour, truncated/clipped leader lines cut off at a sub-panel edge, inconsistent dimension chains (e.g. drawn "
    "extents violating h + z_f = h_0), or inverted spatial topology (e.g., $r=0$ center swapped with $r=R$ outer wall, or central tower drawn "
    "outside the stated field).\n"
    "4. `symbol_callout_mismatch`: Leader line points to the wrong physical component, a drawn force arrow has no matching label (or two "
    "opposing arrows inside an air gap share a single ambiguous label without +/- distinction), labeled symbol/units contradict the paper "
    "excerpt, or directional prose contradicts the adjacent equation's sign (e.g., labeling $z_f$ as '下移/downward' right next to "
    "$h = h_0 - z_f$ where increasing $z_f$ shrinks the upward gap $h$ to zero, meaning $z_f$ MUST be upward!).\n"
    "5. `flowchart_degeneration`: The figure degenerated into 3-5 generic rounded text cards connected by arrows instead of concrete "
    "physical/geometric bodies, cutaways, rays, or field structures.\n"
    "6. `legibility_defect`: Text or KaTeX math colliding with geometry/labels, clipped canvas borders, garbled math glyphs, or unreadable tiny text.\n"
    "7. `formula_wall_clutter`: A standalone multi-line formula stack (>=3 stacked equations or bulleted derivation lines, whether boxed OR "
    "unboxed, placed on the right, left, or bottom) eating large canvas area instead of complementary geometric/physical sub-views (such as a "
    "zoomed 2D cross-section, local cutaway, or physical constraint schematic).\n"
    "Return ONLY valid JSON with schema:\n"
    '{"verdict": "pass" | "fail", '
    '"issues": [{"code": "<short_snake_case>", "severity": "blocker" | "major", '
    '"location": "<region>", "description": "<exact physical/geometric or readability fault>", '
    '"fix_hint": "<concrete coordinate/layer/arrow edit>"}], '
    '"notes": ["<optional non-blocking polish tip>"]}\n'
    'If physically plausible and cleanly legible, return {"verdict": "pass", "issues": [], "notes": []}.'
)

_MECHANISM_DRAFT_CLAY_REVIEW_PROMPT = (
    "You are a strict 3D geometry and physical-mechanism auditor inspecting a GREY-BOX CLAY DRAFT (`draft.png`) "
    "before final colors and prose labels are applied.\n"
    "IMPORTANT: Monochrome light-grey moving solids, cool-slate fixed parts (`[F]`), cyan dashed skeleton axes / `@anchor` crosshairs, "
    "small monospace part-ID badges, and missing prose labels/legends are INTENTIONAL in clay draft mode — NEVER report them as defects!\n"
    "Inspect ONLY pure 3D structure, spatial alignment, occlusion, and physics geometry against the topic & paper excerpt:\n"
    "1. `clay_occlusion_error`: Impossible 3D overlap/clipping or Painter's Order inversion (e.g. a rail slicing across a foreground clasping riser, "
    "a spring/support painted over the upper body's front face, a coil pasted flat on a side face instead of wrapping behind & in front of its core).\n"
    "2. `clay_support_or_alignment_error`: A body floating disconnected without support, a heavy wide body balanced off-center like a desk lamp "
    "on a single corner column, an externally fixed rail sitting on top of the moving base, or misaligned coaxial parts off their skeleton axis.\n"
    "3. `clay_ray_or_flux_error`: Asymmetric or unequal-length optical cones, mirror normal not perpendicular to mirror, mid-air disconnected rays, "
    "rays passing through solid opaque barriers without truncation, or closed magnetic/fluid loops with inconsistent arrow senses.\n"
    "4. `clay_force_placement_error`: Force/motion vectors detached far from their acted body, pointing the wrong physical direction, or colliding.\n"
    "5. `clay_panel_framing_error`: Geometry overflowing/clipped against a panel boundary or colliding across sub-panels.\n"
    "Return ONLY valid JSON:\n"
    '{"verdict": "pass" | "fail", '
    '"issues": [{"code": "<short_snake_case>", "severity": "blocker" | "major", '
    '"location": "<part_id or panel>", "description": "<exact structural/geometric flaw>", '
    '"fix_hint": "<concrete 3D coordinate/anchor/support fix in build_svg.py>"}], '
    '"notes": ["<optional brief confirmation>"]}\n'
    'If the 3D clay structure, alignment, occlusion, and physics arrows are sound, return {"verdict": "pass", "issues": [], "notes": []}.'
)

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
    if m == "mechanism_draft":
        return _MECHANISM_DRAFT_CLAY_REVIEW_PROMPT
    if m == "mechanism_physics" or (m == "figure" and t in ("mechanism", "svg25d", "mechanism_svg25d")):
        return _MECHANISM_PHYSICS_REVIEW_PROMPT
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


def _has_workspace_profile_override(ws: Any) -> bool:
    """Return True when the workspace owns an explicit model profile (provider isolation boundary)."""
    prof = getattr(ws, "model_profile_json", None) if ws is not None else None
    return isinstance(prof, Path) and prof.is_file()


def _load_effective_profile(paths: AppPaths, ws: Any = None, profile: ModelProfile | None = None) -> ModelProfile | None:
    if profile is not None:
        return profile
    ws_prof = getattr(ws, "model_profile_json", None) if ws is not None else None
    if isinstance(ws_prof, Path) and ws_prof.is_file():
        try:
            return ModelProfile.model_validate_json(ws_prof.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    if paths.model_profile_file.is_file():
        try:
            return ModelProfile.model_validate_json(paths.model_profile_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
    return None


def resolve_vision_config(
    app_paths: AppPaths | None = None,
    *,
    ws: Any = None,
    profile: ModelProfile | None = None,
) -> VisionEndpointConfig | None:
    """Resolve independent vision API settings from env overrides, workspace profile, or global model_profile.json."""
    if os.environ.get("VISION_DISABLE", "").strip().lower() in ("1", "true", "yes"):
        return None

    paths = app_paths or AppPaths.default()
    ws_env = getattr(ws, "env_file", None) if ws is not None else None
    has_ws_override = _has_workspace_profile_override(ws)
    env_key = os.environ.get("VISION_API_KEY", "").strip()
    env_base = os.environ.get("VISION_API_BASE", "").strip()
    env_model = os.environ.get("VISION_MODEL", "").strip()
    env_type = os.environ.get("VISION_API_TYPE", "").strip()
    if has_ws_override:
        # Each workspace owns its provider/model selection; ambient VISION_* settings belong to the
        # host/global gateway and must never redirect a workspace-specific provider to another model/key.
        env_key = ""
        env_base = env_model = env_type = ""

    eff_profile = _load_effective_profile(paths, ws=ws, profile=profile)

    if eff_profile and not eff_profile.vision.enabled:
        return None
    if env_key and env_base and env_model:
        return VisionEndpointConfig(
            api_type=env_type or "openai-chat-completions",
            base_url=env_base.rstrip("/"),
            model_id=env_model,
            api_key=env_key,
            proxy=eff_profile.proxy if eff_profile else None,
        )
    if eff_profile is None:
        return None

    # A lone host model name carries no provider binding and must not silently
    # replace the model selected in Settings. Full gateway overrides still win above.
    if not env_base and not env_key:
        env_model = ""
    dedicated = not eff_profile.vision.use_primary_provider
    provider = eff_profile.vision if dedicated else eff_profile.provider
    base_url = (env_base or provider.base_url or "").strip().rstrip("/")
    model_id = (env_model or provider.model_id or "").strip()
    api_type = (env_type or provider.api_type or "openai-chat-completions").strip()
    if not base_url or not model_id:
        return None

    ws_vis_key = ""
    if isinstance(ws_env, Path) and ws_env.is_file():
        ws_vis_key = read_scoped_vision_credential(
            paths,
            api_type,
            base_url,
            slot="vision",
            env_file=ws_env,
            fallback_environ=False,
            allow_legacy_unscoped=True,
        )
    if has_ws_override:
        global_vis_key = read_scoped_vision_credential(
            paths,
            api_type,
            base_url,
            slot="vision",
            env_file=paths.env_file,
            fallback_environ=False,
            allow_legacy_unscoped=False,
        )
    else:
        global_vis_key = read_scoped_vision_credential(
            paths,
            api_type,
            base_url,
            slot="vision",
            env_file=paths.env_file,
            fallback_environ=True,
            allow_legacy_unscoped=True,
        )

    if not dedicated and not (env_base or env_type):
        # Primary-provider mode MUST match the active primary provider credential first so a stale
        # or unscoped VISION_API_KEY from another gateway never hijacks primary-provider requests.
        api_key = ""
        if isinstance(ws_env, Path) and ws_env.is_file():
            try:
                api_key = read_provider_credential(
                    paths,
                    provider.api_type,
                    provider.base_url,
                    required=False,
                    env_file=ws_env,
                    fallback_environ=False,
                )
            except ValueError:
                api_key = ""
        if not api_key:
            api_key = resolve_slot_card_credential(paths, eff_profile, "primary", provider.api_type, provider.base_url)
        if not api_key:
            try:
                api_key = read_provider_credential(
                    paths,
                    provider.api_type,
                    provider.base_url,
                    required=False,
                    env_file=paths.env_file,
                    fallback_environ=not has_ws_override,
                )
            except ValueError:
                api_key = ""
        if not api_key and isinstance(ws_env, Path) and ws_env.is_file():
            api_key = read_scoped_vision_credential(
                paths,
                provider.api_type,
                provider.base_url,
                slot="vision",
                env_file=ws_env,
                fallback_environ=False,
                allow_legacy_unscoped=False,
            )
        if not api_key:
            api_key = read_scoped_vision_credential(
                paths,
                provider.api_type,
                provider.base_url,
                slot="vision",
                env_file=paths.env_file,
                fallback_environ=not has_ws_override,
                allow_legacy_unscoped=False,
            )
    elif dedicated:
        api_key = (
            ws_vis_key
            or resolve_slot_card_credential(paths, eff_profile, "vision", api_type, base_url)
            or global_vis_key
        )
        if not api_key and base_url:
            if isinstance(ws_env, Path) and ws_env.is_file():
                try:
                    api_key = read_provider_credential(
                        paths,
                        api_type,
                        base_url,
                        required=False,
                        env_file=ws_env,
                        fallback_environ=False,
                    )
                except ValueError:
                    api_key = ""
            if not api_key:
                try:
                    api_key = read_provider_credential(
                        paths,
                        api_type,
                        base_url,
                        required=False,
                        env_file=paths.env_file,
                        fallback_environ=not has_ws_override,
                    )
                except ValueError:
                    api_key = ""
    else:
        api_key = ws_vis_key or global_vis_key
    if not api_key:
        return None
    return VisionEndpointConfig(
        api_type=api_type,
        base_url=base_url,
        model_id=model_id,
        api_key=api_key,
        proxy=eff_profile.proxy,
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


def _invoke_vision_text(
    cfg: VisionEndpointConfig,
    image_b64: str,
    mime_type: str,
    prompt: str,
    *,
    max_tokens: int = 2048,
    client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int, str, bool]:
    """Send one vision prompt to Anthropic or OpenAI-compatible API, handling reasoning models & 400 fallback.

    Returns `(http_status_code, text, truncated)`.
    """
    base = cfg.base_url.rstrip("/")
    disable_thinking = (cfg.reasoning_effort or "").strip().lower() in ("", "none", "off", "disabled", "low")

    if cfg.api_type == "anthropic-messages":
        url = f"{base}/messages" if base.endswith("/v1") else f"{base}/v1/messages"
        headers = {
            "x-api-key": cfg.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload: dict[str, Any] = {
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
        if disable_thinking:
            payload["thinking"] = {"type": "disabled"}
        resp = _post_with_retry(
            url, headers=headers, payload=payload, timeout_s=cfg.timeout_s, client=client, cfg=cfg, sleep_fn=sleep_fn
        )
        if resp.status_code == 400 and "thinking" in payload and "thinking" in (resp.text or "").lower():
            fallback_payload = {k: v for k, v in payload.items() if k != "thinking"}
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
            return resp.status_code, "", False
        data = resp.json()
        blocks = data.get("content") if isinstance(data, dict) else []
        text = "\n".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        truncated = isinstance(data, dict) and str(data.get("stop_reason") or "") == "max_tokens"
        return 200, text, truncated

    url = f"{base}/chat/completions" if base.endswith("/v1") else f"{base}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg.api_key}",
        "Content-Type": "application/json",
    }
    payload = {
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
    # Reasoning-capable OpenAI-compatible models (observed: LongCat-2.6-Flash-Preview and
    # deepseek-v4.1-flash-1214) spend the whole max_tokens budget on hidden thinking and return
    # truncated JSON unless thinking is explicitly disabled for low/off-effort vision review.
    if disable_thinking:
        payload["thinking"] = {"type": "disabled"}

    resp = _post_with_retry(
        url, headers=headers, payload=payload, timeout_s=cfg.timeout_s, client=client, cfg=cfg, sleep_fn=sleep_fn
    )
    if resp.status_code == 400 and "thinking" in payload and "thinking" in (resp.text or "").lower():
        payload = {k: v for k, v in payload.items() if k != "thinking"}
        resp = _post_with_retry(
            url, headers=headers, payload=payload, timeout_s=cfg.timeout_s, client=client, cfg=cfg, sleep_fn=sleep_fn
        )
    if resp.status_code == 400 and "reasoning_effort" in payload and "reasoning" in (resp.text or "").lower():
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
        return resp.status_code, "", False
    data = resp.json()
    choices = data.get("choices") if isinstance(data, dict) else []
    if not choices or not isinstance(choices[0], dict):
        return 204, "", False
    msg = choices[0].get("message") or {}
    content = msg.get("content")
    if isinstance(content, list):
        text = "\n".join(str(part.get("text") or "") for part in content if isinstance(part, dict))
    else:
        text = str(content or "")
    truncated = str(choices[0].get("finish_reason") or "") == "length"
    return 200, text, truncated


def _call_anthropic_vision(
    cfg: VisionEndpointConfig,
    image_b64: str,
    mime_type: str,
    prompt: str,
    *,
    max_tokens: int = 2048,
    client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int, list[dict[str, Any]]]:
    status, text, truncated = _invoke_vision_text(
        cfg, image_b64, mime_type, prompt, max_tokens=max_tokens, client=client, sleep_fn=sleep_fn
    )
    if status != 200:
        return 2, [{"code": "vision_http_error", "severity": "info", "description": f"Vision endpoint HTTP {status}."}]
    return _extract_json_verdict(text, truncated=truncated)


def _call_openai_vision(
    cfg: VisionEndpointConfig,
    image_b64: str,
    mime_type: str,
    prompt: str,
    *,
    max_tokens: int = 2048,
    client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int, list[dict[str, Any]]]:
    status, text, truncated = _invoke_vision_text(
        cfg, image_b64, mime_type, prompt, max_tokens=max_tokens, client=client, sleep_fn=sleep_fn
    )
    if status == 204:
        return 2, [{"code": "vision_empty_choices", "severity": "info", "description": "Vision response contained no choices."}]
    if status != 200:
        return 2, [{"code": "vision_http_error", "severity": "info", "description": f"Vision endpoint HTTP {status}."}]
    return _extract_json_verdict(text, truncated=truncated)


def review_image_with_vision(
    png_path: Path,
    context: dict[str, Any] | None = None,
    *,
    mode: str = "figure",
    config: VisionEndpointConfig | None = None,
    app_paths: AppPaths | None = None,
    ws: Any = None,
    http_client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int, list[dict[str, Any]]]:
    """Run an independent track-aware multimodal review on one image and return (0|1|2, issues)."""
    if not png_path.is_file():
        return 2, [{"code": "missing_png", "severity": "info", "description": f"PNG not found: {png_path}"}]

    cfg = config or resolve_vision_config(app_paths, ws=ws)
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


def review_mechanism_physics_with_vision(
    png_path: Path,
    *,
    topic: str = "",
    paper_excerpt: str = "",
    render_engine: str = "svg25d",
    width_mm: float = 160.0,
    config: VisionEndpointConfig | None = None,
    app_paths: AppPaths | None = None,
    ws: Any = None,
    http_client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int, list[dict[str, Any]]]:
    """Audit a physical/geometric mechanism figure (especially 2.5D SVG) for physical & geometric plausibility."""
    if not png_path.is_file():
        return 2, [{"code": "missing_png", "severity": "info", "description": f"PNG not found: {png_path}"}]

    cfg = config or resolve_vision_config(app_paths, ws=ws)
    if cfg is None:
        return 2, [{"code": "vision_unconfigured", "severity": "info", "description": "Vision API endpoint/key not configured."}]

    image_b64, mime_type = encode_image_for_vision(png_path)
    meta_str = json.dumps(
        {"topic": topic[:180], "render_engine": render_engine, "width_mm": width_mm},
        ensure_ascii=False,
    )
    excerpt_block = f"\nPaper physics & symbols excerpt:\n{paper_excerpt[:2400]}" if paper_excerpt else ""
    prompt = f"{_MECHANISM_PHYSICS_REVIEW_PROMPT}\nMetadata: {meta_str}{excerpt_block}"

    try:
        call = _call_anthropic_vision if cfg.api_type == "anthropic-messages" else _call_openai_vision
        code, findings = call(cfg, image_b64, mime_type, prompt, client=http_client, sleep_fn=sleep_fn)
        if code == 2 and any(item.get("code") == "vision_truncated" for item in findings):
            prompt += "\nReturn only the complete required JSON. Keep descriptions concise. Omit optional polish notes."
            return call(cfg, image_b64, mime_type, prompt, max_tokens=3600, client=http_client, sleep_fn=sleep_fn)
        return code, findings
    except Exception as exc:
        logger.exception("Mechanism physics vision audit failed for %s", png_path.name)
        return 2, [{"code": "vision_request_error", "severity": "info", "description": f"Physics review unavailable: {type(exc).__name__}"}]


def review_mechanism_draft_with_vision(
    png_path: Path,
    *,
    topic: str = "",
    paper_excerpt: str = "",
    width_mm: float = 160.0,
    config: VisionEndpointConfig | None = None,
    app_paths: AppPaths | None = None,
    ws: Any = None,
    http_client: httpx.Client | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int, list[dict[str, Any]]]:
    """Audit a monochrome grey-box clay draft (`draft.png`) for pure 3D geometry, alignment, support, and occlusion."""
    if not png_path.is_file():
        return 2, [{"code": "missing_png", "severity": "info", "description": f"PNG not found: {png_path}"}]

    cfg = config or resolve_vision_config(app_paths, ws=ws)
    if cfg is None:
        return 2, [{"code": "vision_unconfigured", "severity": "info", "description": "Vision API endpoint/key not configured."}]

    image_b64, mime_type = encode_image_for_vision(png_path)
    meta_str = json.dumps({"mode": "mechanism_draft_clay", "topic": topic[:180], "width_mm": width_mm}, ensure_ascii=False)
    excerpt_block = f"\nPaper physics & structure excerpt:\n{paper_excerpt[:1800]}" if paper_excerpt else ""
    prompt = f"{_MECHANISM_DRAFT_CLAY_REVIEW_PROMPT}\nMetadata: {meta_str}{excerpt_block}"

    try:
        call = _call_anthropic_vision if cfg.api_type == "anthropic-messages" else _call_openai_vision
        code, findings = call(cfg, image_b64, mime_type, prompt, client=http_client, sleep_fn=sleep_fn)
        if code == 2 and any(item.get("code") == "vision_truncated" for item in findings):
            prompt += "\nReturn only the complete required JSON. Keep descriptions concise. Omit notes."
            return call(cfg, image_b64, mime_type, prompt, max_tokens=2400, client=http_client, sleep_fn=sleep_fn)
        return code, findings
    except Exception as exc:
        logger.exception("Mechanism clay-draft vision audit failed for %s", png_path.name)
        return 2, [{"code": "vision_request_error", "severity": "info", "description": f"Clay draft review unavailable: {type(exc).__name__}"}]


_PROOFREAD_FIDELITY_PROMPT = (
    "You are an independent scientific proofreader checking a publication figure against its paper context.\n"
    "Check ONLY concrete factual fidelity and objective readability faults; NEVER give vague aesthetic opinions.\n"
    "Verify:\n"
    "1. Every quoted number, symbol, variable, equation, and stage name matches the paper context.\n"
    "2. Zero invented metrics, zero swapped labels, zero misdirected arrows, zero broken formulas.\n"
    "3. Zero overlapping text, zero clipped edges, zero illegible micro-labels.\n"
    "Return ONLY valid JSON:\n"
    '{"verdict": "pass" | "fail", '
    '"issues": [{"code": "<short_snake_case>", "severity": "blocker" | "major", '
    '"location": "<region>", "description": "<exact fault>", "fix_hint": "<minimal surgical edit>"}], '
    '"notes": ["<optional concise observation>"]}'
)


def resolve_secondary_vision_config(
    app_paths: AppPaths | None = None,
    *,
    ws: Any = None,
    profile: ModelProfile | None = None,
) -> VisionEndpointConfig | None:
    """Resolve an optional second independent vision proofreader endpoint (for dual-model proofreading)."""
    if os.environ.get("VISION_DISABLE", "").strip().lower() in ("1", "true", "yes"):
        return None
    paths = app_paths or AppPaths.default()
    ws_env = getattr(ws, "env_file", None) if ws is not None else None
    has_ws_override = _has_workspace_profile_override(ws)
    env_base = os.environ.get("VISION_SECONDARY_API_BASE", "").strip()
    env_model = os.environ.get("VISION_SECONDARY_MODEL", "").strip()
    env_type = os.environ.get("VISION_SECONDARY_API_TYPE", "").strip()
    if has_ws_override:
        env_base = env_model = env_type = ""

    eff_profile = _load_effective_profile(paths, ws=ws, profile=profile)
    if eff_profile and not eff_profile.vision.enabled:
        return None

    sec_base = env_base or (getattr(eff_profile.vision, "secondary_base_url", "") if eff_profile else "")
    sec_model = env_model or (getattr(eff_profile.vision, "secondary_model_id", "") if eff_profile else "")
    sec_type = env_type or (getattr(eff_profile.vision, "secondary_api_type", "") if eff_profile else "") or "openai-chat-completions"
    sec_base = sec_base.strip().rstrip("/")
    sec_model = sec_model.strip()
    if not sec_base or not sec_model:
        return None

    ws_sec_key = ""
    if isinstance(ws_env, Path) and ws_env.is_file():
        ws_sec_key = read_scoped_vision_credential(
            paths,
            sec_type,
            sec_base,
            slot="visionSecondary",
            env_file=ws_env,
            fallback_environ=False,
            allow_legacy_unscoped=True,
        )
    if has_ws_override:
        global_sec_key = read_scoped_vision_credential(
            paths,
            sec_type,
            sec_base,
            slot="visionSecondary",
            env_file=paths.env_file,
            fallback_environ=False,
            allow_legacy_unscoped=False,
        )
    else:
        global_sec_key = read_scoped_vision_credential(
            paths,
            sec_type,
            sec_base,
            slot="visionSecondary",
            env_file=paths.env_file,
            fallback_environ=True,
            allow_legacy_unscoped=True,
        )

    card_key = (
        resolve_slot_card_credential(paths, eff_profile, "visionSecondary", sec_type, sec_base)
        if eff_profile is not None
        else ""
    )
    api_key = ws_sec_key or card_key or global_sec_key
    if not api_key:
        primary_cfg = resolve_vision_config(paths, ws=ws, profile=eff_profile)
        if (
            primary_cfg
            and primary_cfg.api_type == sec_type
            and primary_cfg.base_url.rstrip("/") == sec_base
        ):
            api_key = primary_cfg.api_key
    if not api_key:
        return None
    return VisionEndpointConfig(
        api_type=sec_type,
        base_url=sec_base,
        model_id=sec_model,
        api_key=api_key,
        proxy=eff_profile.proxy if eff_profile else None,
    )


def proofread_figure_dual(
    png_path: Path,
    *,
    paper_excerpt: str = "",
    track: str = "html_katex",
    fig_id: str = "",
    width_mm: float = 160.0,
    app_paths: AppPaths | None = None,
    ws: Any = None,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Run 2 independent proofread passes (dual vision models if configured, else EDGE-first + fidelity dual pass)."""
    primary = resolve_vision_config(app_paths, ws=ws)
    if primary is None:
        return {
            "available": False,
            "verdict": "unavailable",
            "reviewers": [],
            "confirmed_issues": [],
            "notes": [],
        }
    secondary = resolve_secondary_vision_config(app_paths, ws=ws)
    image_b64, mime_type = encode_image_for_vision(png_path)
    meta_str = json.dumps({"fig_id": fig_id, "track": track, "width_mm": width_mm}, ensure_ascii=False)

    # Pass 1: EDGE-first layout & readability audit
    prompt_1 = select_vision_prompt(mode="figure", track=track) + f"\nMetadata: {meta_str}"
    call_1 = _call_anthropic_vision if primary.api_type == "anthropic-messages" else _call_openai_vision
    try:
        code_1, issues_1 = call_1(primary, image_b64, mime_type, prompt_1, client=http_client)
        if code_1 == 2 and any(item.get("code") == "vision_truncated" for item in issues_1):
            code_1, issues_1 = call_1(
                primary,
                image_b64,
                mime_type,
                prompt_1 + "\nReturn only the complete required JSON. Keep descriptions concise.",
                max_tokens=3600,
                client=http_client,
            )
    except Exception as exc:
        code_1, issues_1 = 2, [{"code": "vision_request_error", "severity": "info", "description": str(exc)}]

    # Pass 2: Independent paper fidelity & symbol accuracy audit (second model if configured, else primary)
    cfg_2 = secondary or primary
    excerpt = (paper_excerpt or "")[:3600]
    prompt_2 = f"{_PROOFREAD_FIDELITY_PROMPT}\nMetadata: {meta_str}\nPaper context:\n{excerpt}"
    call_2 = _call_anthropic_vision if cfg_2.api_type == "anthropic-messages" else _call_openai_vision
    try:
        code_2, issues_2 = call_2(cfg_2, image_b64, mime_type, prompt_2, client=http_client)
        if code_2 == 2 and any(item.get("code") == "vision_truncated" for item in issues_2):
            code_2, issues_2 = call_2(
                cfg_2,
                image_b64,
                mime_type,
                prompt_2 + "\nReturn only the complete required JSON. Keep descriptions concise.",
                max_tokens=3600,
                client=http_client,
            )
    except Exception as exc:
        code_2, issues_2 = 2, [{"code": "vision_request_error", "severity": "info", "description": str(exc)}]

    confirmed: list[dict[str, Any]] = []
    notes: list[str] = []
    seen_desc: set[str] = set()
    for reviewer_tag, items in (("layout_edge_reviewer", issues_1), ("fidelity_reviewer", issues_2)):
        for it in items:
            sev = str(it.get("severity") or "major").lower()
            desc = str(it.get("description") or "").strip()
            if not desc:
                continue
            if sev == "info":
                if desc not in notes:
                    notes.append(desc)
                continue
            key = desc.lower()[:80]
            if key not in seen_desc:
                seen_desc.add(key)
                confirmed.append({**it, "reviewer": reviewer_tag})

    available = code_1 in (0, 1) or code_2 in (0, 1)
    verdict = "unavailable" if not available else ("fail" if confirmed else "pass")
    return {
        "available": available,
        "verdict": verdict,
        "dual_model": secondary is not None,
        "reviewers": [
            {"role": "layout_edge", "model": primary.model_id, "exit_code": code_1, "issue_count": len(issues_1)},
            {"role": "fidelity", "model": cfg_2.model_id, "exit_code": code_2, "issue_count": len(issues_2)},
        ],
        "confirmed_issues": confirmed,
        "notes": notes[:10],
    }


def compose_before_after_png(before_png: Path, after_png: Path, out_png: Path) -> Path | None:
    """Create a crisp labeled side-by-side Before / After PNG sheet for proofread confirmation."""
    if not before_png.is_file() or not after_png.is_file():
        return None
    try:
        from PIL import Image, ImageDraw

        with Image.open(before_png) as im_b, Image.open(after_png) as im_a:
            b = im_b.convert("RGB")
            a = im_a.convert("RGB")
            target_h = min(1100, max(b.height, a.height))
            if b.height != target_h:
                b = b.resize((max(1, int(b.width * target_h / b.height)), target_h), Image.Resampling.LANCZOS)
            if a.height != target_h:
                a = a.resize((max(1, int(a.width * target_h / a.height)), target_h), Image.Resampling.LANCZOS)
            pad = 24
            header_h = 36
            total_w = b.width + a.width + pad * 3
            total_h = target_h + header_h + pad * 2
            sheet = Image.new("RGB", (total_w, total_h), (248, 250, 252))
            draw = ImageDraw.Draw(sheet)
            draw.text((pad, 10), "BEFORE", fill=(71, 85, 105))
            draw.text((pad * 2 + b.width, 10), "AFTER (Corrected)", fill=(15, 118, 110))
            sheet.paste(b, (pad, header_h))
            sheet.paste(a, (pad * 2 + b.width, header_h))
            draw.rectangle([pad - 1, header_h - 1, pad + b.width, header_h + b.height], outline=(203, 213, 225), width=2)
            draw.rectangle(
                [pad * 2 + b.width - 1, header_h - 1, pad * 2 + b.width + a.width, header_h + a.height],
                outline=(15, 118, 110),
                width=2,
            )
            out_png.parent.mkdir(parents=True, exist_ok=True)
            sheet.save(out_png, format="PNG", optimize=True)
            return out_png
    except Exception:
        logger.debug("Failed to compose before-after PNG", exc_info=True)
        return None


_CANDIDATE_SCORING_PROMPT = (
    "You are an impartial publication editor scoring a candidate academic figure (mechanism schematic, roadmap, or data plot).\n"
    "Evaluate the image strictly on 5 concrete publication criteria (0-20 points each, total 0-100):\n"
    "1. scientific_clarity (0-20): Immediately communicates the domain mechanism, physical/mathematical structure, and relationships.\n"
    "2. typography_legibility (0-20): Every Chinese/English character and mathematical symbol is sharp, accurately spelled, >=8pt, zero garbled strokes.\n"
    "3. layout_cleanliness (0-20): Pure white ground, balanced breathing room, crisp arrows/connectors cleanly attached, zero overlap or clipping.\n"
    "4. visual_craft (0-20): Publication-grade restraint (Nature/Science/IEEE quality), coherent palette contrast, zero cheap PPT/AI-art clutter.\n"
    "5. factual_discipline (0-20): No outer 'Figure 1'/'图 1' title, no fabricated numeric axis ticks on schematics, no clipped borders.\n"
    "Return ONLY valid JSON:\n"
    '{"score": <0-100 number>, "verdict": "pass" | "fail", '
    '"hard_defects": ["<concise blocking defect if any>"], '
    '"notes": ["<1-2 concise observations>"]}'
)


def score_figure_candidate_with_vision(
    png_path: Path,
    *,
    topic: str = "",
    kind: str = "mechanism",
    render_engine: str = "python",
    paper_excerpt: str = "",
    app_paths: AppPaths | None = None,
    ws: Any = None,
    config: VisionEndpointConfig | None = None,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Score one candidate figure PNG (0-100) using the configured multimodal vision model for multi-engine selection."""
    if not png_path.is_file():
        return {"available": False, "visual_score": 0.0, "passed": False, "hard_defects": [], "notes": []}
    cfg = config or resolve_vision_config(app_paths, ws=ws)
    if cfg is None:
        return {"available": False, "visual_score": 0.0, "passed": False, "hard_defects": [], "notes": []}

    image_b64, mime_type = encode_image_for_vision(png_path, max_side=1600)
    mech_clause = ""
    if str(kind or "").strip().lower() == "mechanism":
        mech_clause = (
            "\nMechanism Physical & Geometric Plausibility Gate (MANDATORY): Verify ray/flux/force arrow directions "
            "(including closed magnetic-flux loop continuity and action-reaction arrow labels), 2.5D/3D Z-order occlusion "
            "and cutaway alignment (no spring/support clipping on top of an overhanging upper body), consistent perspective, "
            "symbol-to-part leader accuracy, NO bulky >=3-line boxed/unboxed side or bottom formula wall, and that the "
            "diagram is NOT a card-and-arrow flowchart. Put ANY clear physical/geometric contradiction, occlusion clipping "
            "blunder, or heavy formula-wall clutter into \"hard_defects\" with verdict=\"fail\"."
        )
        if paper_excerpt:
            mech_clause += f"\nPaper physics context:\n{paper_excerpt[:1800]}"
    prompt = (
        f"{_CANDIDATE_SCORING_PROMPT}{mech_clause}\n"
        f"Figure metadata: topic={topic[:160]!r}, kind={kind!r}, render_engine={render_engine!r}."
    )
    try:
        status, raw_text, truncated = _invoke_vision_text(
            cfg, image_b64, mime_type, prompt, max_tokens=2048, client=http_client
        )
        if status == 200 and truncated and not _JSON_BLOCK_RE.search(raw_text or ""):
            retry_prompt = prompt + "\nReturn ONLY the compact valid JSON object with concise strings."
            status, raw_text, _ = _invoke_vision_text(
                cfg, image_b64, mime_type, retry_prompt, max_tokens=3200, client=http_client
            )
        if status != 200 or not raw_text:
            return {"available": False, "visual_score": 0.0, "passed": False, "hard_defects": [], "notes": []}
        m = _JSON_BLOCK_RE.search(raw_text or "")
        data = json.loads(m.group(0)) if m else json.loads(raw_text)
        if not isinstance(data, dict):
            return {"available": False, "visual_score": 0.0, "passed": False, "hard_defects": [], "notes": []}
        raw_score = float(data.get("score") if isinstance(data.get("score"), (int, float)) else 70.0)
        score = max(0.0, min(100.0, raw_score))
        defects = [str(d).strip() for d in (data.get("hard_defects") or []) if str(d).strip()][:5]
        notes = [str(n).strip() for n in (data.get("notes") or []) if str(n).strip()][:4]
        verdict = str(data.get("verdict") or "pass").strip().lower()
        passed = (verdict != "fail") and (len(defects) == 0)
        if not passed:
            score = min(score, 58.0)
        return {
            "available": True,
            "visual_score": round(score, 1),
            "passed": passed,
            "hard_defects": defects,
            "notes": notes,
        }
    except Exception:
        logger.debug("Candidate vision scoring unavailable for %s", png_path.name, exc_info=True)
        return {"available": False, "visual_score": 0.0, "passed": False, "hard_defects": [], "notes": []}


def make_vision_callback(
    *,
    mode: str = "figure",
    app_paths: AppPaths | None = None,
    ws: Any = None,
    http_client: httpx.Client | None = None,
) -> Any | None:
    """Return a vision_fn callback when a vision endpoint is configured, or None otherwise."""
    cfg = resolve_vision_config(app_paths, ws=ws)
    if cfg is None:
        return None

    def _cb(png_path: Path, ctx: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
        return review_image_with_vision(png_path, ctx, mode=mode, config=cfg, http_client=http_client)

    # Bind cached image judgments to the actual reviewer, without including credentials.
    _cb.cache_identity = (cfg.api_type, cfg.base_url, cfg.model_id, cfg.reasoning_effort)
    return _cb
