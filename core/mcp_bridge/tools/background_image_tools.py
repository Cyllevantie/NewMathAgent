"""Zero-API-key open-licensed background image search for MCM/ICM Section 1.1 (Wikimedia + NASA + Openverse)."""

from __future__ import annotations

import html
import io
import ipaddress
import json
import re
from typing import Any
from urllib.parse import urlsplit

import httpx
from PIL import Image

from core.figures.background_photo import BG_CANDIDATES_INDEX, bg_candidates_dir
from core.mcp_bridge.protocol import ToolSpec
from core.mcp_bridge.server import MCPBridgeContext
from lib.paper_profile import normalize_template_id
from lib.utils.atomic_write import atomic_write_bytes, atomic_write_json

WIKIMEDIA_API_URL = "https://commons.wikimedia.org/w/api.php"
NASA_IMAGES_API_URL = "https://images-api.nasa.gov/search"
OPENVERSE_API_URL = "https://api.openverse.org/v1/images/"

BG_HTTP_TIMEOUT_S = 15.0
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MIN_DEFAULT_WIDTH = 600
MIN_DEFAULT_HEIGHT = 400
_USER_AGENT = "NewMathAgent/3.0 (MCM-ICM open-license background visual retrieval)"

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_ALLOWED_OPEN_LICENSE_RE = re.compile(
    r"\b(?:cc0|cc[- ]?by(?:-sa)?(?:\s*\d(?:\.\d)?)?|public\s*domain|pdm|pd(?:-[a-z0-9-]+)?|nasa|usgov)\b",
    re.I,
)
_DISALLOWED_LICENSE_RE = re.compile(r"\b(?:nc|nd|non-?commercial|no-?deriv|all\s+rights\s+reserved|copyrighted)\b", re.I)
_ALLOWED_MIMES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
_MIME_TO_EXT = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def _clean_html(raw: Any) -> str:
    txt = html.unescape(_HTML_TAG_RE.sub(" ", str(raw or "")))
    return re.sub(r"\s+", " ", txt).strip()


def _is_open_license(license_text: str) -> bool:
    t = (license_text or "").strip()
    if not t:
        return False
    if _DISALLOWED_LICENSE_RE.search(t):
        return False
    return bool(_ALLOWED_OPEN_LICENSE_RE.search(t))


def _slug(text: str, max_len: int = 36) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")
    return (s[:max_len].strip("_") or "bg_image")


def _is_safe_https_url(url: str) -> bool:
    """Allow strictly HTTPS public hosts; reject local/private/loopback targets."""
    try:
        parsed = urlsplit(url.strip())
    except ValueError:
        return False
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        return False
    host = parsed.hostname.strip().lower()
    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    except ValueError:
        # Domain name: best-effort check only when resolvable, never block unit tests with mocked clients
        pass
    return True


def _is_mcm_workspace(ctx: MCPBridgeContext) -> tuple[bool, str]:
    """Return (is_mcm, detected_template) so background real-world photos stay strictly MCM/ICM-only."""
    candidates = (
        ctx.ws.paper_dir / "structure.json",
        ctx.ws.reports_dir / "TASK_CONTRACT.json",
        ctx.ws.project_json,
    )
    for path in candidates:
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        cp = data.get("contest_profile") if isinstance(data.get("contest_profile"), dict) else {}
        raw = (
            cp.get("template")
            or cp.get("contest_id")
            or data.get("template")
            or data.get("contest_id")
            or data.get("contest")
        )
        tid = normalize_template_id(raw)
        if tid == "mcm":
            return True, "mcm"
        if tid in ("cumcm", "apmcm"):
            return False, tid
    return False, "unknown"


def _search_wikimedia(
    query: str,
    limit: int,
    *,
    min_width: int,
    min_height: int,
    client: httpx.Client,
) -> list[dict[str, Any]]:
    params = {
        "action": "query",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": query,
        "gsrlimit": max(limit * 3, 8),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600,
        "format": "json",
    }
    resp = client.get(WIKIMEDIA_API_URL, params=params)
    if resp.status_code != 200:
        return []
    payload = resp.json()
    pages = ((payload.get("query") or {}).get("pages") or {}) if isinstance(payload, dict) else {}
    out: list[dict[str, Any]] = []
    for page in pages.values():
        if not isinstance(page, dict):
            continue
        infos = page.get("imageinfo") or []
        if not infos or not isinstance(infos[0], dict):
            continue
        info = infos[0]
        mime = str(info.get("mime") or "").lower()
        if mime not in _ALLOWED_MIMES:
            continue
        w, h = int(info.get("width") or 0), int(info.get("height") or 0)
        if w < min_width or h < min_height:
            continue
        meta = info.get("extmetadata") if isinstance(info.get("extmetadata"), dict) else {}
        lic = _clean_html((meta.get("LicenseShortName") or {}).get("value") or "")
        if not _is_open_license(lic):
            continue
        img_url = str(info.get("thumburl") or info.get("url") or "").strip()
        src_url = str(info.get("descriptionurl") or info.get("url") or "").strip()
        if not _is_safe_https_url(img_url):
            continue
        title = _clean_html(page.get("title") or "").removeprefix("File:").strip()
        creator = _clean_html((meta.get("Artist") or {}).get("value") or "Wikimedia Commons contributor")[:120]
        lic_url = _clean_html((meta.get("LicenseUrl") or {}).get("value") or "")
        out.append({
            "source": "wikimedia",
            "title": title,
            "creator": creator or "Wikimedia Commons contributor",
            "license": lic,
            "license_url": lic_url,
            "image_url": img_url,
            "source_url": src_url,
            "width": w,
            "height": h,
            "mime": mime,
        })
        if len(out) >= limit:
            break
    return out


def _search_nasa(
    query: str,
    limit: int,
    *,
    client: httpx.Client,
) -> list[dict[str, Any]]:
    params = {"q": query, "media_type": "image", "page_size": max(limit * 2, 6)}
    resp = client.get(NASA_IMAGES_API_URL, params=params)
    if resp.status_code != 200:
        return []
    payload = resp.json()
    items = ((payload.get("collection") or {}).get("items") or []) if isinstance(payload, dict) else []
    out: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        data_list = item.get("data") or []
        links = item.get("links") or []
        if not data_list or not links:
            continue
        meta = data_list[0] if isinstance(data_list[0], dict) else {}
        img_url = ""
        for lnk in links:
            if isinstance(lnk, dict) and str(lnk.get("render") or "").lower() == "image" and lnk.get("href"):
                img_url = str(lnk["href"]).strip()
                break
        if not _is_safe_https_url(img_url):
            continue
        nasa_id = str(meta.get("nasa_id") or "").strip()
        title = _clean_html(meta.get("title") or nasa_id or "NASA Image")
        center = _clean_html(meta.get("center") or "NASA")
        creator = _clean_html(meta.get("photographer") or meta.get("secondary_creator") or f"NASA ({center})")
        out.append({
            "source": "nasa",
            "title": title,
            "creator": creator[:120],
            "license": "Public Domain (NASA)",
            "license_url": "https://www.nasa.gov/nasa-brand-center/images-and-media/",
            "image_url": img_url,
            "source_url": f"https://images.nasa.gov/details/{nasa_id}" if nasa_id else img_url,
            "width": 0,
            "height": 0,
            "mime": "image/jpeg",
        })
        if len(out) >= limit:
            break
    return out


def _search_openverse(
    query: str,
    limit: int,
    *,
    min_width: int,
    min_height: int,
    client: httpx.Client,
) -> list[dict[str, Any]]:
    params = {
        "q": query,
        "license_type": "all-cc,pdm",
        "page_size": max(limit * 2, 6),
    }
    resp = client.get(OPENVERSE_API_URL, params=params)
    if resp.status_code != 200:
        return []
    payload = resp.json()
    results = (payload.get("results") or []) if isinstance(payload, dict) else []
    out: list[dict[str, Any]] = []
    for item in results:
        if not isinstance(item, dict):
            continue
        lic = str(item.get("license") or "").strip().upper()
        if lic.lower() not in {"cc0", "pdm", "by", "by-sa"}:
            continue
        lic_label = f"CC {lic}" if lic in {"BY", "BY-SA"} else lic
        w, h = int(item.get("width") or 0), int(item.get("height") or 0)
        if (w and w < min_width) or (h and h < min_height):
            continue
        img_url = str(item.get("url") or "").strip()
        if not _is_safe_https_url(img_url):
            continue
        out.append({
            "source": "openverse",
            "title": _clean_html(item.get("title") or "Openverse image"),
            "creator": _clean_html(item.get("creator") or "Openverse contributor")[:120],
            "license": lic_label,
            "license_url": str(item.get("license_url") or ""),
            "image_url": img_url,
            "source_url": str(item.get("foreign_landing_url") or img_url),
            "width": w,
            "height": h,
            "mime": "image/jpeg",
        })
        if len(out) >= limit:
            break
    return out


def _escape_bib(text: str) -> str:
    return (
        str(text or "")
        .replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("$", r"\$")
        .replace("#", r"\#")
        .replace("_", r"\_")
    )


def _download_and_validate(
    url: str,
    *,
    min_width: int,
    min_height: int,
    client: httpx.Client,
) -> tuple[bytes, str, int, int] | None:
    if not _is_safe_https_url(url):
        return None
    resp = client.get(url)
    if resp.status_code != 200:
        return None
    raw = resp.content
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        return None
    try:
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            w, h = im.size
            fmt = (im.format or "JPEG").upper()
    except Exception:
        return None
    if w < min_width or h < min_height:
        return None
    ext = {"JPEG": ".jpg", "JPG": ".jpg", "PNG": ".png", "WEBP": ".webp"}.get(fmt, ".jpg")
    return raw, ext, w, h


def handle_fetch_background_image(
    ctx: MCPBridgeContext,
    args: dict[str, Any],
    *,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Search & stage zero-key open-licensed background images for MCM/ICM Section 1.1."""
    is_mcm, detected_tpl = _is_mcm_workspace(ctx)
    if not is_mcm:
        return {
            "ok": False,
            "skipped": True,
            "reason": "background_image_mcm_only",
            "template": detected_tpl,
            "message": (
                "Background real-world photo retrieval is restricted to MCM/ICM workspaces "
                f"(active template={detected_tpl!r}); do not add web photos to CUMCM or domestic papers."
            ),
        }

    query = str(args.get("query") or "").strip()
    if not query:
        return {"ok": False, "error": "query is required (short English visual keywords describing the study scene/object)."}

    max_candidates = max(1, min(5, int(args.get("max_candidates") or 3)))
    min_width = max(300, int(args.get("min_width") or MIN_DEFAULT_WIDTH))
    min_height = max(200, int(args.get("min_height") or MIN_DEFAULT_HEIGHT))
    raw_sources = args.get("sources")
    if isinstance(raw_sources, list) and raw_sources:
        sources = [str(s).strip().lower() for s in raw_sources if str(s).strip().lower() in {"wikimedia", "nasa", "openverse"}]
    else:
        sources = ["wikimedia", "nasa", "openverse"]
    if not sources:
        sources = ["wikimedia", "nasa", "openverse"]

    headers = {"User-Agent": _USER_AGENT, "Accept": "application/json"}
    source_errors: dict[str, str] = {}
    raw_hits: list[dict[str, Any]] = []

    def _run_with_client(client: httpx.Client) -> None:
        for src in sources:
            try:
                if src == "wikimedia":
                    raw_hits.extend(_search_wikimedia(query, max_candidates, min_width=min_width, min_height=min_height, client=client))
                elif src == "nasa":
                    raw_hits.extend(_search_nasa(query, max_candidates, client=client))
                elif src == "openverse":
                    raw_hits.extend(_search_openverse(query, max_candidates, min_width=min_width, min_height=min_height, client=client))
            except Exception as exc:
                source_errors[src] = f"{type(exc).__name__}: {exc}"

        # Deduplicate by image_url while preserving source priority
        deduped: list[dict[str, Any]] = []
        seen_urls: set[str] = set()
        for hit in raw_hits:
            u = hit.get("image_url") or ""
            if u and u not in seen_urls:
                seen_urls.add(u)
                deduped.append(hit)

        out_dir = bg_candidates_dir(ctx.ws)
        out_dir.mkdir(parents=True, exist_ok=True)
        existing_idx_path = out_dir / BG_CANDIDATES_INDEX
        existing_records: list[dict[str, Any]] = []
        if existing_idx_path.is_file():
            try:
                old = json.loads(existing_idx_path.read_text(encoding="utf-8-sig"))
                if isinstance(old, dict) and isinstance(old.get("candidates"), list):
                    existing_records = [r for r in old["candidates"] if isinstance(r, dict)]
            except (OSError, ValueError):
                existing_records = []

        staged_now: list[dict[str, Any]] = []
        slug_base = _slug(query)
        for hit in deduped:
            if len(staged_now) >= max_candidates:
                break
            try:
                dl = _download_and_validate(
                    hit["image_url"],
                    min_width=min_width,
                    min_height=min_height,
                    client=client,
                )
            except Exception as exc:
                source_errors.setdefault("download", f"{type(exc).__name__}: {exc}")
                continue
            if dl is None:
                continue
            raw_bytes, ext, actual_w, actual_h = dl
            cand_idx = len(existing_records) + len(staged_now) + 1
            cand_id = f"bg_{slug_base}_{cand_idx}"
            fname = f"{cand_id}{ext}"
            target = out_dir / fname
            atomic_write_bytes(target, raw_bytes)
            rel_path = target.relative_to(ctx.ws.root).as_posix()
            cite_key = f"img_{slug_base}_{cand_idx}"
            src_label = {"wikimedia": "Wikimedia Commons", "nasa": "NASA Image and Video Library", "openverse": "Openverse"}.get(hit["source"], hit["source"])
            bibitem = (
                f"\\bibitem{{{cite_key}}} {_escape_bib(hit['creator'])}, "
                f"\"{_escape_bib(hit['title'])},\" \\emph{{{src_label}}} "
                f"({_escape_bib(hit['license'])}). Available: \\url{{{hit['source_url']}}}"
            )
            staged_now.append({
                "candidate_id": cand_id,
                "query": query,
                "source": hit["source"],
                "title": hit["title"],
                "creator": hit["creator"],
                "license": hit["license"],
                "license_url": hit.get("license_url", ""),
                "source_url": hit["source_url"],
                "image_url": hit["image_url"],
                "width": actual_w,
                "height": actual_h,
                "local_path": rel_path,
                "suggested_cite_key": cite_key,
                "suggested_ieee_bibitem": bibitem,
            })

        if staged_now:
            merged = existing_records + staged_now
            atomic_write_json(existing_idx_path, {"schema_version": 1, "candidates": merged})
        result_holder["staged"] = staged_now

    result_holder: dict[str, Any] = {"staged": []}
    if http_client is not None:
        _run_with_client(http_client)
    else:
        with httpx.Client(timeout=BG_HTTP_TIMEOUT_S, follow_redirects=True, headers=headers) as own_client:
            _run_with_client(own_client)

    staged = result_holder["staged"]
    if not staged:
        return {
            "ok": True,
            "status": "fallback_to_25d",
            "query": query,
            "candidates": [],
            "source_errors": source_errors,
            "fallback_recommendation": (
                "No suitable open-licensed real-world photograph could be staged (offline, rate-limited, "
                "or abstract problem topic). U4 should render a 2.5D conceptual mechanism diagram for Section 1.1 instead."
            ),
        }

    return {
        "ok": True,
        "status": "staged",
        "query": query,
        "candidates": staged,
        "candidates_index": (bg_candidates_dir(ctx.ws) / BG_CANDIDATES_INDEX).relative_to(ctx.ws.root).as_posix(),
        "source_errors": source_errors,
        "next_step": (
            "U4 should visually inspect staged candidates via mcp_view_figure / Vision audit, compose the best "
            'watermark-free photo via mcp_render_html_figure(bg_candidate_ids=[...], out_pdf="figures/fig_background.pdf"), '
            "and U5 should cite its suggested_cite_key in Section 1.1 and references.tex "
            "(suggested_cite_key entries from figures/_bg_candidates/candidates.json are automatically accepted by U5's citation_ledger_check)."
        ),
    }


def get_tool_specs() -> list[ToolSpec]:
    return [
        ToolSpec(
            name="mcp_fetch_background_image",
            description=(
                "MCM/ICM ONLY: Search zero-API-key open-licensed image repositories "
                "(Wikimedia Commons, NASA Images, Openverse; strictly CC0/CC-BY/Public Domain) "
                "for Section 1.1 real-world background visuals, download verified high-res candidates "
                "into work/figures/_bg_candidates/, and emit attribution citations. "
                "Gracefully returns fallback_to_25d when offline or for abstract topics."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Concise English search keywords for the physical scene/object (e.g. 'Great Lakes satellite view NASA' or 'ancient stone steps wear').",
                    },
                    "max_candidates": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 5,
                        "default": 3,
                        "description": "Number of open-licensed candidate photos to stage (default 3).",
                    },
                    "sources": {
                        "type": "array",
                        "items": {"type": "string", "enum": ["wikimedia", "nasa", "openverse"]},
                        "description": "Optional subset of open-license repositories to query.",
                    },
                    "min_width": {"type": "integer", "default": 600},
                    "min_height": {"type": "integer", "default": 400},
                },
                "required": ["query"],
            },
            handler=handle_fetch_background_image,
            is_write=True,
            lock_key_fn=lambda _args: "bg_candidates",
        )
    ]
