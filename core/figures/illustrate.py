"""Optional white-background scientific spot-illustration generator (OpenAI Images / Gemini Image) with SVG fallback."""

from __future__ import annotations

import base64
import io
import json
import os
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProxyConfig
from core.runner.provider_credentials import (
    read_provider_credential,
    read_workspace_env_secret,
    resolve_slot_card_credential,
)
from lib.utils.env_file import read_env_value


@dataclass(frozen=True)
class ImageGenEndpoint:
    """Resolved optional image-generation endpoint configuration."""

    api_type: str
    base_url: str
    model_id: str
    api_key: str
    timeout_s: float = 90.0
    proxy: ProxyConfig | None = None


@dataclass(frozen=True)
class IllustrateResult:
    """Structured result of one micro-illustration request."""

    ok: bool
    available: bool
    out_path: str = ""
    width: int = 0
    height: int = 0
    error: str = ""


def _discover_explicit_config_dir() -> Path | None:
    """Return an explicit isolated config_dir from NMA_CONFIG_DIR or local printpage_cfg.json when set."""
    cfg_env = os.environ.get("NMA_CONFIG_DIR", "").strip()
    if cfg_env:
        return Path(cfg_env).resolve()
    try:
        local_cfg = Path.cwd() / "printpage_cfg.json"
        if local_cfg.is_file():
            data = json.loads(local_cfg.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                cdir = str(data.get("config_dir") or "").strip()
                if cdir:
                    return Path(cdir).resolve()
    except (OSError, ValueError):
        pass
    return None


def _discover_app_paths(app_paths: AppPaths | None = None) -> AppPaths:
    """Resolve AppPaths reliably even when illustrate.py runs inside an isolated artist subdirectory."""
    if app_paths is not None:
        return app_paths
    explicit_cfg = _discover_explicit_config_dir()
    if explicit_cfg is not None:
        if explicit_cfg.name.lower() == "config":
            return AppPaths(root=explicit_cfg.parent)
        return AppPaths(root=explicit_cfg)
    for env_key in ("NMA_APP_ROOT",):
        raw = os.environ.get(env_key, "").strip()
        if raw and Path(raw).is_dir():
            return AppPaths(root=Path(raw).resolve())
    try:
        local_cfg = Path.cwd() / "printpage_cfg.json"
        if local_cfg.is_file():
            data = json.loads(local_cfg.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                repo_root = str(data.get("repo_root") or "").strip()
                if repo_root and Path(repo_root).is_dir():
                    return AppPaths(root=Path(repo_root).resolve())
    except (OSError, ValueError):
        pass
    return AppPaths.default()


def _build_httpx_kwargs(cfg: ImageGenEndpoint) -> dict[str, Any]:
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


def resolve_image_gen_config(
    app_paths: AppPaths | None = None,
    *,
    ws: Any = None,
    profile: ModelProfile | None = None,
) -> ImageGenEndpoint | None:
    """Resolve optional image generation settings from env, workspace profile, or global model_profile.json."""
    explicit_cfg = None if app_paths is not None else _discover_explicit_config_dir()
    paths = _discover_app_paths(app_paths)
    ws_prof = getattr(ws, "model_profile_json", None) if ws is not None else None
    ws_env = getattr(ws, "env_file", None) if ws is not None else None
    profile_file = (
        ws_prof
        if (isinstance(ws_prof, Path) and ws_prof.is_file())
        else (
            explicit_cfg / "model_profile.json"
            if (explicit_cfg is not None and explicit_cfg.name.lower() != "config")
            else paths.model_profile_file
        )
    )
    env_file = (
        explicit_cfg / ".env"
        if (explicit_cfg is not None and explicit_cfg.name.lower() != "config" and (explicit_cfg / ".env").is_file())
        else paths.env_file
    )
    ws_key = read_workspace_env_secret(ws_env, "IMAGE_GEN_API_KEY")
    env_key = os.environ.get("IMAGE_GEN_API_KEY", "").strip()
    env_base = os.environ.get("IMAGE_GEN_API_BASE", "").strip()
    env_model = os.environ.get("IMAGE_GEN_MODEL", "").strip()
    env_type = os.environ.get("IMAGE_GEN_API_TYPE", "").strip()
    if isinstance(ws_prof, Path) and ws_prof.is_file():
        # Workspace overrides own provider/model selection; do not let ambient host env leak in.
        env_key = ""
        env_base = env_model = env_type = ""
    env_key = env_key or read_env_value("IMAGE_GEN_API_KEY", env_file, fallback_environ=False)

    eff_profile: ModelProfile | None = profile
    if eff_profile is None and profile_file.is_file():
        try:
            eff_profile = ModelProfile.model_validate_json(profile_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            eff_profile = None
    proxy = eff_profile.proxy if eff_profile is not None else None

    if env_key and env_base and env_model:
        return ImageGenEndpoint(
            api_type=env_type or "openai-images",
            base_url=env_base.rstrip("/"),
            model_id=env_model,
            api_key=env_key,
            proxy=proxy,
        )

    if eff_profile is None or not eff_profile.image_gen.enabled:
        return None
    base_url = (env_base or eff_profile.image_gen.base_url or "").strip().rstrip("/")
    model_id = (env_model or eff_profile.image_gen.model_id or "").strip()
    api_type = (env_type or eff_profile.image_gen.api_type or "openai-images").strip()
    card_key = resolve_slot_card_credential(paths, eff_profile, "imageGen", api_type, base_url)
    resolved_key = ws_key or card_key or env_key
    if not resolved_key and base_url:
        try:
            resolved_key = read_provider_credential(paths, api_type, base_url, required=False)
        except ValueError:
            resolved_key = ""
    if not base_url or not model_id or not resolved_key:
        return None
    return ImageGenEndpoint(
        api_type=api_type,
        base_url=base_url,
        model_id=model_id,
        api_key=resolved_key,
        proxy=proxy,
    )


def _trim_and_save_png(raw_bytes: bytes, out_path: Path, max_side: int = 768) -> tuple[int, int]:
    from PIL import Image

    with Image.open(io.BytesIO(raw_bytes)) as im:
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA")
        w, h = im.size
        if max(w, h) > max_side:
            ratio = max_side / float(max(w, h))
            im = im.resize((max(1, int(w * ratio)), max(1, int(h * ratio))), Image.Resampling.LANCZOS)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        im.save(out_path, format="PNG", optimize=True)
        return im.size


def _gemini_base_url(raw_base: str) -> str:
    base = raw_base.rstrip("/")
    if base.endswith("/v1beta") or base.endswith("/v1"):
        return base
    return f"{base}/v1beta"


def _extract_gemini_inline_image(data: dict[str, Any]) -> bytes | None:
    for cand in data.get("candidates") or []:
        for part in ((cand.get("content") or {}).get("parts") or []):
            inline = part.get("inlineData") or part.get("inline_data")
            if isinstance(inline, dict) and inline.get("data"):
                return base64.b64decode(inline["data"])
    for pred in data.get("predictions") or []:
        if isinstance(pred, dict) and pred.get("bytesBase64Encoded"):
            return base64.b64decode(pred["bytesBase64Encoded"])
    return None


def _request_image_bytes(
    cfg: ImageGenEndpoint,
    crafted_prompt: str,
    *,
    size: str = "1024x1024",
    client: httpx.Client,
) -> tuple[bytes | None, str]:
    """Execute one provider-compatible image generation request and return (raw_bytes, error_msg)."""
    if cfg.api_type == "google-gemini-image":
        gbase = _gemini_base_url(cfg.base_url)
        model_low = cfg.model_id.lower()
        if model_low.startswith("imagen"):
            url = f"{gbase}/models/{cfg.model_id}:predict?key={cfg.api_key}"
            payload: dict[str, Any] = {
                "instances": [{"prompt": crafted_prompt}],
                "parameters": {"sampleCount": 1},
            }
            resp = client.post(url, json=payload)
            if resp.status_code != 200:
                return None, f"HTTP {resp.status_code}: {(resp.text or '')[:200]}"
            img_bytes = _extract_gemini_inline_image(resp.json())
            return (img_bytes, "") if img_bytes else (None, "Imagen provider returned no image payload.")

        url = f"{gbase}/models/{cfg.model_id}:generateContent?key={cfg.api_key}"
        payload = {
            "contents": [{"parts": [{"text": crafted_prompt}]}],
            "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
        }
        resp = client.post(url, json=payload)
        if resp.status_code == 400:
            payload["generationConfig"] = {"responseModalities": ["IMAGE"]}
            resp = client.post(url, json=payload)
        if resp.status_code != 200:
            return None, f"HTTP {resp.status_code}: {(resp.text or '')[:200]}"
        img_bytes = _extract_gemini_inline_image(resp.json())
        return (img_bytes, "") if img_bytes else (None, "Gemini image provider returned no inline image.")

    url = f"{cfg.base_url}/images/generations" if cfg.base_url.endswith("/v1") else f"{cfg.base_url}/v1/images/generations"
    headers = {"Authorization": f"Bearer {cfg.api_key}", "Content-Type": "application/json"}
    payload = {"model": cfg.model_id, "prompt": crafted_prompt, "size": size, "response_format": "b64_json"}
    resp = client.post(url, headers=headers, json=payload)
    # Newer OpenAI gpt-image-* models reject response_format="b64_json" with HTTP 400 and return b64_json by default.
    if resp.status_code == 400 and (
        "response_format" in (resp.text or "").lower()
        or "unknown parameter" in (resp.text or "").lower()
        or "gpt-image" in cfg.model_id.lower()
    ):
        fallback_payload = {"model": cfg.model_id, "prompt": crafted_prompt, "size": size}
        resp = client.post(url, headers=headers, json=fallback_payload)
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code}: {(resp.text or '')[:200]}"
    data = resp.json()
    items = data.get("data") or []
    if items and isinstance(items[0], dict):
        if items[0].get("b64_json"):
            return base64.b64decode(items[0]["b64_json"]), ""
        if items[0].get("url"):
            img_resp = client.get(str(items[0]["url"]))
            if img_resp.status_code == 200:
                return img_resp.content, ""
            return None, f"Image download failed: HTTP {img_resp.status_code}"
    return None, "Image provider returned no image payload."


def generate_spot_illustration(
    prompt: str,
    out_path: Path,
    *,
    size: str = "1024x1024",
    app_paths: AppPaths | None = None,
    ws: Any = None,
    endpoint: ImageGenEndpoint | None = None,
    http_client: httpx.Client | None = None,
) -> IllustrateResult:
    """Generate a clean white-background spot illustration PNG, or return unavailable for graceful SVG fallback."""
    cfg = endpoint or resolve_image_gen_config(app_paths, ws=ws)
    if cfg is None:
        return IllustrateResult(ok=False, available=False, error="IMAGE_GEN_UNAVAILABLE")

    crafted_prompt = (
        f"{prompt.strip()}. Clean flat scientific publication spot illustration on a pure solid #FFFFFF white background, "
        "subtle crisp outlines, restrained academic palette, NO text, NO letters, NO numbers, NO watermarks."
    )
    own = http_client is None
    client = http_client or httpx.Client(**_build_httpx_kwargs(cfg))
    try:
        img_bytes, err_msg = _request_image_bytes(cfg, crafted_prompt, size=size, client=client)
        if not img_bytes:
            return IllustrateResult(ok=False, available=True, error=err_msg or "Image provider returned no image payload.")
        w, h = _trim_and_save_png(img_bytes, out_path.resolve())
        return IllustrateResult(ok=True, available=True, out_path=str(out_path.resolve()), width=w, height=h)
    except Exception as exc:
        return IllustrateResult(ok=False, available=True, error=f"Image generation failed: {type(exc).__name__}: {exc}")
    finally:
        if own:
            client.close()


_ACADEMIC_ARCH_CONTRACT = (
    "STYLE: flat 2D academic publication architecture diagram drawn like Adobe Illustrator for a top journal "
    "(Nature / Science / IEEE). Must NOT look like AI art or 3D infographic.\n"
    "- Pure solid #FFFFFF white background. Flat 2D vector lines and crisp thin 1-1.5px dark-slate (#334155) outlines.\n"
    "- Clean rectangular or subtly rounded modules grouped inside light flat tinted zones with clear left-to-right or "
    "top-to-bottom causal flow.\n"
    "- Straight orthogonal arrows with small crisp solid arrowheads; balanced spacing and generous white margins.\n"
    "- Typography: clean black sans-serif/serif academic labels, math variables in italic serif; readable at 160mm print width.\n"
)

_ACADEMIC_SCHEMATIC_CONTRACT = (
    "STYLE: clean flat 2D scientific physical/engineering mechanism schematic in the style of Nature or Science, "
    "drawn as crisp vector art in Adobe Illustrator. Must NOT look like AI art or photorealistic rendering.\n"
    "- Pure solid #FFFFFF white background. Simplified geometric cross-sections, cutaways, control volumes, force/flux "
    "vectors, and boundary markers with crisp dark-slate (#334155) outlines and light neutral flat fills (#E6E8EC).\n"
    "- Use accent colors strictly for physical fluxes, thermal/concentration gradients, or emphasized interfaces.\n"
    "- Thin straight leader lines pointing to parts; clean mathematical symbols ($r$, $R$, $T$, $X$, $\\alpha$, etc.); "
    "NO fake numerical tick axes, NO fabricated data plots.\n"
)

_ACADEMIC_AVOID_CLAUSE = (
    "STRICTLY AVOID: 3D glossy rendering, drop shadows, neon glow, photorealism, watercolor, hand-drawn sketch texture, "
    "heavy gradients, decorative borders/frames around the whole image, outer figure title or 'Figure 1'/'图 1' header, "
    "sentence-long paragraphs, cartoon icons, watermarks, signatures, or garbled/misspelled characters."
)


def _aspect_to_openai_size(aspect: str) -> str:
    raw = str(aspect or "3:2").strip().lower()
    if raw in ("1:1", "square"):
        return "1024x1024"
    if raw in ("3:4", "2:3", "portrait", "vertical"):
        return "1024x1536"
    return "1536x1024"


def _save_png_and_pdf(
    raw_bytes: bytes,
    out_pdf: Path,
    *,
    out_png: Path | None = None,
    width_mm: float = 160.0,
    max_side: int = 1800,
) -> tuple[Path, Path, int, int]:
    import pymupdf

    pdf_dst = out_pdf.resolve()
    pdf_dst.parent.mkdir(parents=True, exist_ok=True)
    png_dst = out_png.resolve() if out_png else pdf_dst.with_suffix(".png")
    w, h = _trim_and_save_png(raw_bytes, png_dst, max_side=max_side)

    pt_w = float(width_mm) * (72.0 / 25.4)
    pt_h = pt_w * (float(h) / max(1.0, float(w)))
    doc = pymupdf.open()
    page = doc.new_page(width=pt_w, height=pt_h)
    page.insert_image(pymupdf.Rect(0, 0, pt_w, pt_h), filename=str(png_dst))
    doc.save(str(pdf_dst))
    doc.close()
    return pdf_dst, png_dst, w, h


def generate_academic_diagram(
    description: str,
    out_pdf: Path,
    *,
    style: str = "schematic",
    labels: tuple[str, ...] | list[str] = (),
    palette_colors: tuple[str, ...] | list[str] = (),
    width_mm: float = 160.0,
    aspect: str = "3:2",
    lang: str = "zh",
    out_png: Path | None = None,
    app_paths: AppPaths | None = None,
    ws: Any = None,
    endpoint: ImageGenEndpoint | None = None,
    http_client: httpx.Client | None = None,
) -> IllustrateResult:
    """Generate a publication-grade flat 2D academic architecture or mechanism schematic (PNG + exact-width PDF)."""
    cfg = endpoint or resolve_image_gen_config(app_paths, ws=ws)
    if cfg is None:
        return IllustrateResult(ok=False, available=False, error="IMAGE_GEN_UNAVAILABLE")

    style_key = str(style or "schematic").strip().lower()
    style_block = _ACADEMIC_ARCH_CONTRACT if style_key == "architecture" else _ACADEMIC_SCHEMATIC_CONTRACT

    pal = [str(c).strip() for c in palette_colors if str(c).strip().startswith("#")][:4]
    pal_clause = (
        f"PALETTE: Use {pal[0]} as primary accent and {', '.join(pal[1:])} as restrained secondary/soft tint accents; "
        "keep everything else crisp dark slate (#1E293B / #475569) on pure #FFFFFF white.\n"
        if len(pal) >= 2
        else (f"PALETTE: Use {pal[0]} as primary accent with crisp dark slate (#1E293B) on pure #FFFFFF white.\n" if pal else "")
    )
    lang_clause = (
        "LANGUAGE: Render all Chinese labels in crisp, accurate Simplified Chinese (short 2-8 character phrases, zero garbled strokes) "
        "and keep mathematical symbols/variables in clean Latin/Greek italic notation.\n"
        if str(lang).lower().startswith("zh")
        else "LANGUAGE: All text in crisp academic English; mathematical variables in italic serif.\n"
    )
    clean_labels = [str(s).strip() for s in labels if str(s).strip()][:22]
    label_clause = (
        "EXACT LABELS TO RENDER (render cleanly and accurately without adding extra prose or captions):\n- "
        + "\n- ".join(clean_labels)
        + "\n"
        if clean_labels
        else "TEXT DISCIPLINE: Keep labels ultra-concise (2-6 words or mathematical symbols); zero sentences or outer titles.\n"
    )

    crafted_prompt = (
        f"{style_block}"
        f"{pal_clause}"
        f"{lang_clause}"
        f"{label_clause}"
        f"CONTENT DESCRIPTION:\n{description.strip()}\n\n"
        f"{_ACADEMIC_AVOID_CLAUSE}"
    )

    size_req = _aspect_to_openai_size(aspect)
    own = http_client is None
    client = http_client or httpx.Client(**_build_httpx_kwargs(cfg))
    try:
        img_bytes, err_msg = _request_image_bytes(cfg, crafted_prompt, size=size_req, client=client)
        # Fallback to 1024x1024 if provider rejects custom landscape dimensions
        if not img_bytes and size_req != "1024x1024" and ("size" in (err_msg or "").lower() or "400" in (err_msg or "")):
            img_bytes, err_msg = _request_image_bytes(cfg, crafted_prompt, size="1024x1024", client=client)
        if not img_bytes:
            return IllustrateResult(ok=False, available=True, error=err_msg or "Image provider returned no image payload.")
        pdf_dst, _png_dst, w, h = _save_png_and_pdf(
            img_bytes,
            out_pdf,
            out_png=out_png,
            width_mm=width_mm,
            max_side=1800,
        )
        return IllustrateResult(ok=True, available=True, out_path=str(pdf_dst), width=w, height=h)
    except Exception as exc:
        return IllustrateResult(ok=False, available=True, error=f"Academic diagram generation failed: {type(exc).__name__}: {exc}")
    finally:
        if own:
            client.close()


def probe_image_gen_connection(
    endpoint: ImageGenEndpoint,
    *,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Run a quick end-to-end connectivity probe against an image-generation endpoint and return dimensions + latency."""
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="nma_imggen_test_") as tmp:
        out_png = Path(tmp) / "probe.png"
        res = generate_spot_illustration(
            "minimal geometric blue hexagon icon",
            out_png,
            size="1024x1024",
            endpoint=endpoint,
            http_client=http_client,
        )
    latency_ms = int(round((time.monotonic() - t0) * 1000))
    return {
        "ok": res.ok,
        "model_id": endpoint.model_id,
        "api_type": endpoint.api_type,
        "width": res.width,
        "height": res.height,
        "latency_ms": latency_ms,
        "error": res.error if not res.ok else "",
    }


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) < 2:
        print('Usage: python -m core.figures.illustrate "<prompt>" <out.png>')
        return 2
    res = generate_spot_illustration(args[0], Path(args[1]))
    if not res.available:
        print("IMAGE_GEN_UNAVAILABLE: No image generation endpoint configured; draw clean inline <svg> instead.")
        return 0
    if not res.ok:
        print(f"IMAGE_GEN_FAILED: {res.error}; draw clean inline <svg> instead.")
        return 1
    print(f"OK: {res.out_path} ({res.width}x{res.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

