"""Backend Figure Workbench persistence service: Mode A vector scenes, Mode B data-chart overlays, Mode C HTML extraction."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import quote

from core.runner.runtime_config import runtime_python
from core.contracts.schemas import utc_now_iso
from core.figures.checker import contest_page_width, inspect_figure, is_vision_disabled_for_workspace
from core.figures.color_context import resolve_effective_color_context
from core.figures.figure_match import load_template_scene
from core.figures.html_export import _extract_declared_page_height_mm, export_html_to_pdf
from core.figures.figure_history import (
    _figure_state_lock,
    _load_studio_state,
    candidates_root,
    ensure_initial_history_snapshot,
    list_figure_candidates,
    record_workbench_history_version,
    studio_root,
)
from core.figures.policy import (
    ARTIST_ID_RE,
    FIG_ID_RE,
    PT_PER_MM,
    PX_PER_MM,
    VALID_FIGURE_TRACKS,
    read_figure_registry,
)
from core.figures.scene_renderer import (
    export_scene_to_pdf,
    normalize_scene,
    render_scene_to_svg,
)
from core.figures.svg_live_utils import (
    export_svg_to_pdf_and_png,
    extract_editable_svg_from_pdf,
    normalize_html_hardcoded_svg_colors,
    parameterize_svg_palette,
    parse_svg_pixel_dimensions,
    svg_has_garbled_fonts,
)
from core.patch.versions import VersionStore
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json, replace_with_retry
from lib.utils.env_file import sanitized_subprocess_env

_FIG_ID_RE = FIG_ID_RE
_ARTIST_ID_RE = ARTIST_ID_RE


def _editable_svg(markup: str) -> str:
    """Remove the final presentation layer when restoring editable annotation state."""
    return re.sub(
        r'<svg\b[^>]*\bid="nma-workbench-annotations"[^>]*>.*?</svg>(?=\s*</svg>\s*$)',
        "", markup, count=1, flags=re.DOTALL,
    )


def _load_registry(ws: WorkspacePaths) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    return read_figure_registry(ws.figures_registry_json)


def _file_stamp(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        st = path.stat()
    except OSError:
        return ""
    if not st.st_size:
        return ""
    return f"{st.st_mtime_ns:x}-{st.st_size:x}-{st.st_ino:x}"


def _preview_url(ws: WorkspacePaths, project_id: str, path: Path) -> str:
    if not path.is_file():
        return ""
    st = path.stat()
    rel = path.relative_to(ws.root).as_posix()
    return f"/api/workspaces/{project_id}/figures/preview?path={quote(rel, safe='')}&v={st.st_mtime_ns:x}-{st.st_size:x}-{st.st_ino:x}"


def _figure_preview_url(
    ws: WorkspacePaths,
    project_id: str,
    pdf_path: Path | None,
    png_path: Path | None,
    fallback_path: Path | None = None,
) -> str:
    """Build a cache-busted preview URL matching list_workspace_figures (PDF preferred, PDF+PNG stamps)."""
    stamps: list[str] = []
    preview_path: Path | None = None
    for candidate in (pdf_path, png_path):
        if candidate is None:
            continue
        stamp = _file_stamp(candidate)
        if not stamp:
            continue
        stamps.append(stamp)
        if preview_path is None:
            preview_path = candidate
    if preview_path is None and fallback_path is not None:
        stamp = _file_stamp(fallback_path)
        if stamp:
            preview_path = fallback_path
            stamps.append(stamp)
    if preview_path is None:
        return ""
    rel = preview_path.relative_to(ws.root).as_posix()
    return f"/api/workspaces/{project_id}/figures/preview?path={quote(rel, safe='')}&v={'.'.join(stamps)}"


def _find_py_source(ws: WorkspacePaths, fig_id: str, rec: dict[str, Any] | None = None) -> Path:
    if rec and str(rec.get("src_path") or "").endswith(".py"):
        cand = (ws.root / str(rec["src_path"]).lstrip("/")).resolve()
        if cand.is_file():
            return cand
    stem = fig_id[4:] if fig_id.startswith("fig_") else fig_id
    for cand in (ws.figures_dir / f"gen_{fig_id}.py", ws.figures_dir / f"gen_{stem}.py", ws.figures_dir / f"{fig_id}.py"):
        if cand.is_file():
            return cand
    return ws.figures_dir / f"gen_{fig_id}.py"


def _find_html_source(ws: WorkspacePaths, fig_id: str, rec: dict[str, Any] | None = None) -> Path:
    direct = ws.figures_dir / f"{fig_id}.html"
    if direct.is_file():
        return direct
    ws_root = ws.root.resolve()
    if rec:
        raw_src = str(rec.get("src_path") or "").strip().replace("\\", "/")
        if raw_src.lower().endswith(".html"):
            rel = raw_src.lstrip("/")
            for cand in (
                ws.root / rel,
                ws.work_dir / rel,
                ws.figures_dir / Path(rel).name,
            ):
                try:
                    resolved = cand.resolve()
                    if (resolved == ws_root or ws_root in resolved.parents) and resolved.is_file():
                        return resolved
                except OSError:
                    continue
    stem = fig_id[4:] if fig_id.startswith("fig_") else fig_id
    candidates = [
        ws.figures_dir / f"gen_{fig_id}.html",
        ws.figures_dir / f"gen_{stem}.html",
    ]
    if "roadmap" in fig_id.lower():
        candidates.append(ws.figures_dir / "gen_roadmap.html")
    for cand in candidates:
        if cand.is_file():
            return cand
    return direct


def load_workbench_figure(
    ws: WorkspacePaths,
    project_id: str,
    fig_id: str,
    *,
    artist_id: str = "",
    config_dir: Path | None = None,
) -> dict[str, Any]:
    """Load a workspace figure (or a specific historical version when `artist_id` is given) into the Figure Workbench."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")
    _, figs = _load_registry(ws)
    rec = dict(figs.get(fig_id) or {})

    scene_path = ws.figures_dir / f"{fig_id}.scene.json"
    html_path = _find_html_source(ws, fig_id, rec)
    py_path = _find_py_source(ws, fig_id, rec)
    overlay_path = ws.figures_dir / f"{fig_id}.overlay.json"
    pdf_path = ws.figures_dir / f"{fig_id}.pdf"
    png_path = ws.figures_dir / f"{fig_id}.png"
    svg_path = ws.figures_dir / f"{fig_id}.svg"

    ver_id = str(artist_id or "").strip()
    studio_state = _load_studio_state(ws, fig_id)
    active_artist_id = str(studio_state.get("selected_candidate") or rec.get("selected_candidate") or "").strip()
    is_historical_view = False
    ver_prefers_html: bool | None = None
    if ver_id and _ARTIST_ID_RE.fullmatch(ver_id):
        is_historical_view = ver_id != active_artist_id
        s_ver = studio_root(ws, fig_id) / ver_id
        c_ver = candidates_root(ws, fig_id) / ver_id
        ver_has_html = (s_ver / "picture.html").is_file() or (c_ver / "figure.html").is_file()
        ver_has_py = (s_ver / "plot.py").is_file() or (c_ver / "figure.py").is_file()
        ver_has_tex = (s_ver / "diagram.tex").is_file() or (c_ver / "figure.tex").is_file()
        for p in (s_ver / "figure.scene.json", c_ver / "figure.scene.json"):
            if p.is_file():
                scene_path = p
                break
        else:
            # Clear top-level scene_path when target historical version is pure HTML/data/TikZ
            if ver_has_html or ver_has_py or ver_has_tex:
                scene_path = s_ver / "_absent.scene.json"
        for p in (s_ver / "picture.html", c_ver / "figure.html"):
            if p.is_file():
                html_path = p
                break
        else:
            if ver_has_py or ver_has_tex:
                html_path = s_ver / "_absent.html"
        for p in (s_ver / "plot.py", c_ver / "figure.py"):
            if p.is_file():
                py_path = p
                break
        else:
            if ver_has_html or ver_has_tex:
                py_path = s_ver / "_absent.py"
        if ver_has_html and not ver_has_py and not ver_has_tex:
            ver_prefers_html = True
        elif ver_has_py or ver_has_tex:
            ver_prefers_html = False
        for p in (s_ver / "picture.pdf", c_ver / "figure.pdf"):
            if p.is_file():
                pdf_path = p
                break
        for p in (s_ver / "picture.png", c_ver / "figure.png"):
            if p.is_file():
                png_path = p
                break
        for p in (s_ver / "picture.svg", c_ver / "figure.svg"):
            if p.is_file():
                svg_path = p
                break
        else:
            svg_path = s_ver / "_absent.svg"
        if is_historical_view:
            for p in (s_ver / "overlay.json", c_ver / "overlay.json"):
                if p.is_file():
                    overlay_path = p
                    break
            else:
                overlay_path = s_ver / "_absent.overlay.json"

    color_ctx = resolve_effective_color_context(
        palette_id=str(rec.get("palette") or "") or None,
        cmap_id=str(rec.get("cmap_id") or "") or None,
        ws=ws,
        config_dir=config_dir,
        respect_env=True,
    )
    title = str(rec.get("title") or fig_id)
    caption = str(rec.get("caption") or title)
    palette_id = str(rec.get("palette") or "") or color_ctx.palette_id
    cmap_id = str(rec.get("cmap_id") or "") or color_ctx.cmap_id
    tpl_id = str(rec.get("template_id") or rec.get("reference_template_id") or "")

    scene: dict[str, Any] | None = None
    html_content = ""
    html_width_mm = float(rec.get("width_mm") or contest_page_width(ws))
    html_height_mm = round(html_width_mm * 0.67, 2)
    mode = "data"
    extracted_from_html = False

    rec_wb_mode = str(rec.get("workbench_mode") or "").strip().lower()
    rec_track = str(rec.get("track") or "").strip().lower()
    rec_eng = str(rec.get("render_engine") or "").strip().lower()
    rec_src = str(rec.get("src_path") or "").strip().lower()
    active_prefers_html = (
        rec_wb_mode == "html_live"
        or rec_eng in ("svg25d", "html")
        or rec_track == "html_katex"
        or rec_src.endswith(".html")
    )
    prefer_html = ver_prefers_html if ver_prefers_html is not None else active_prefers_html

    if scene_path.is_file():
        try:
            scene = normalize_scene(json.loads(scene_path.read_text(encoding="utf-8-sig")))
            mode = "scene"
        except (OSError, ValueError):
            scene = None
    elif html_path.is_file() and (prefer_html or not py_path.is_file()):
        raw_html = html_path.read_text(encoding="utf-8", errors="replace")
        if str(palette_id or "").strip().lower() == "native":
            html_content = raw_html
        else:
            html_content = normalize_html_hardcoded_svg_colors(
                raw_html,
                palette_colors=color_ctx.raw_colors,
                cmap_stops=color_ctx.cmap_stops,
                diagram_role_order=True,
            )
        html_height_mm = _extract_declared_page_height_mm(html_content, html_width_mm, html_height_mm)
        if pdf_path.is_file():
            try:
                import pymupdf

                with pymupdf.open(str(pdf_path)) as doc:
                    if len(doc) > 0:
                        r = doc[0].rect
                        if r.width > 10 and r.height > 10:
                            html_width_mm = round(float(r.width) / PT_PER_MM, 2)
                            html_height_mm = round(float(r.height) / PT_PER_MM, 2)
            except Exception:
                pass
        mode = "html_live"
    elif tpl_id and not py_path.is_file() and rec.get("track") == "html_katex":
        tpl_scene = load_template_scene(tpl_id)
        if tpl_scene:
            scene = normalize_scene(tpl_scene)
            mode = "scene"

    overlay_data: dict[str, Any] = {"annotations": [], "style_opts": {}}
    if overlay_path.is_file():
        try:
            loaded_ov = json.loads(overlay_path.read_text(encoding="utf-8-sig"))
            if isinstance(loaded_ov, dict):
                overlay_data = {
                    "annotations": list(loaded_ov.get("annotations") or []),
                    "style_opts": dict(loaded_ov.get("style_opts") or {}),
                    "custom_colors": loaded_ov.get("custom_colors"),
                    "custom_cmap_stops": loaded_ov.get("custom_cmap_stops"),
                    "alpha_pct": loaded_ov.get("alpha_pct"),

                }
        except (OSError, ValueError):
            pass

    svg_content = ""
    svg_width_px = 960
    svg_height_px = 600
    svg_color_scope = "live"
    if mode == "data":
        raw_svg = ""
        svg_is_stale = False
        if svg_path.is_file() and pdf_path.is_file():
            try:
                svg_is_stale = (svg_path.stat().st_mtime_ns + 1_000_000_000) < pdf_path.stat().st_mtime_ns
            except OSError:
                svg_is_stale = False
        if svg_path.is_file() and not svg_is_stale:
            try:
                raw_svg = svg_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                raw_svg = ""
        raw_svg = _editable_svg(raw_svg)
        if (not raw_svg or svg_has_garbled_fonts(raw_svg)) and pdf_path.is_file():
            healed_svg = extract_editable_svg_from_pdf(pdf_path)
            if healed_svg:
                raw_svg = healed_svg
                if svg_path.name != "_absent.svg":
                    try:
                        svg_path.write_text(healed_svg, encoding="utf-8")
                    except OSError:
                        pass
        if raw_svg and "<svg" in raw_svg.lower():
            svg_content, svg_meta = parameterize_svg_palette(
                raw_svg,
                palette_colors=overlay_data.get("custom_colors") or color_ctx.raw_colors,
                cmap_stops=overlay_data.get("custom_cmap_stops") or color_ctx.cmap_stops,
            )
            svg_width_px, svg_height_px = parse_svg_pixel_dimensions(svg_content)
            svg_color_scope = str(svg_meta.get("scope") or "live")

    cands = list_figure_candidates(ws, project_id, fig_id)

    return {
        "fig_id": fig_id,
        "title": title,
        "caption": caption,
        "mode": mode,
        "extracted_from_html": extracted_from_html,
        "palette_id": palette_id,
        "cmap_id": cmap_id,
        "template_id": tpl_id,
        "has_python_source": py_path.is_file(),
        "scene": scene,
        "html_content": html_content,
        "html_width_mm": html_width_mm,
        "html_height_mm": html_height_mm,
        "html_width_px": round(html_width_mm * PX_PER_MM),
        "html_height_px": round(html_height_mm * PX_PER_MM),
        "svg_content": svg_content,
        "svg_width_px": svg_width_px,
        "svg_height_px": svg_height_px,
        "svg_color_scope": svg_color_scope,
        "annotations": overlay_data["annotations"],
        "custom_colors": overlay_data.get("custom_colors") or None,
        "custom_cmap_stops": overlay_data.get("custom_cmap_stops") or None,
        "alpha_pct": overlay_data.get("alpha_pct") or 0,

        "style_opts": overlay_data["style_opts"],
        "preview_url": _figure_preview_url(ws, project_id, pdf_path, png_path, svg_path),
        "candidates": cands.get("candidates") or [],
        "selected_candidate": cands.get("selected_candidate") or "",
        "record": rec,
    }


def _rerun_python_data_chart(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    py_path: Path,
    out_pdf: Path,
    out_png: Path,
    palette_id: str,
    custom_colors: Sequence[str] | None,
    alpha_pct: float,
    cmap_id: str,
    custom_cmap_stops: Sequence[str] | None,
    config_dir: Path | None = None,
) -> bool:
    """Re-execute a frozen Python chart script in-place with updated color environment variables."""
    if not py_path.is_file():
        return False
    env = sanitized_subprocess_env(
        extra={
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "MPLBACKEND": "Agg",
            "NMA_FIG_OUT_PDF": str(out_pdf),
            "NMA_FIG_OUT_PNG": str(out_png),
            "NMA_FIG_OUT_SVG": str(out_pdf.with_suffix(".svg")),
            "NMA_FIG_PALETTE": palette_id,
            "NMA_FIG_PALETTE_ALPHA": str(alpha_pct),
            "NMA_FIG_CMAP": cmap_id,
            "PYTHONPATH": os.pathsep.join([str(Path(__file__).resolve().parents[2]), os.environ.get("PYTHONPATH", "")]),
        }
    )
    if config_dir is not None:
        env["NMA_CONFIG_DIR"] = str(config_dir.resolve())
    if custom_colors:
        env["NMA_FIG_CUSTOM_COLORS"] = json.dumps(list(custom_colors))
    if custom_cmap_stops:
        env["NMA_FIG_CUSTOM_CMAP_STOPS"] = json.dumps(list(custom_cmap_stops))
    proc = subprocess.run(
        [runtime_python(), str(py_path)],
        cwd=str(ws.work_dir),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
        check=False,
    )
    return proc.returncode == 0 and out_pdf.is_file()


def save_workbench_figure(
    ws: WorkspacePaths,
    project_id: str,
    *,
    fig_id: str,
    mode: str,
    title: str = "",
    caption: str = "",
    palette_id: str = "qinglan",
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cmap_id: str = "parula",
    custom_cmap_stops: Sequence[str] | None = None,
    scene: dict[str, Any] | None = None,
    html_content: str | None = None,
    svg_content: str | None = None,
    rendered_svg: str | None = None,
    annotations: Sequence[dict[str, Any]] | None = None,
    style_opts: dict[str, Any] | None = None,
    rerun_script: bool = False,
    summary: str = "",
    config_dir: Path | None = None,
) -> dict[str, Any]:
    """Persist Figure Workbench changes back to work/figures/ with an undoable VersionStore snapshot."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")
    with _figure_state_lock(ws, fig_id):
        return _save_workbench_figure_locked(
            ws,
            project_id,
            fig_id=fig_id,
            mode=mode,
            title=title,
            caption=caption,
            palette_id=palette_id,
            custom_colors=custom_colors,
            alpha_pct=alpha_pct,
            cmap_id=cmap_id,
            custom_cmap_stops=custom_cmap_stops,
            scene=scene,
            html_content=html_content,
            svg_content=svg_content,
            rendered_svg=rendered_svg,
            annotations=annotations,
            style_opts=style_opts,
            rerun_script=rerun_script,
            summary=summary,
            config_dir=config_dir,
        )


def _save_workbench_figure_locked(
    ws: WorkspacePaths,
    project_id: str,
    *,
    fig_id: str,
    mode: str,
    title: str = "",
    caption: str = "",
    palette_id: str = "qinglan",
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cmap_id: str = "parula",
    custom_cmap_stops: Sequence[str] | None = None,
    scene: dict[str, Any] | None = None,
    html_content: str | None = None,
    svg_content: str | None = None,
    rendered_svg: str | None = None,
    annotations: Sequence[dict[str, Any]] | None = None,
    style_opts: dict[str, Any] | None = None,
    rerun_script: bool = False,
    summary: str = "",
    config_dir: Path | None = None,
) -> dict[str, Any]:
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    reg_raw, figs = _load_registry(ws)
    rec = dict(figs.get(fig_id) or {})

    target_pdf = ws.figures_dir / f"{fig_id}.pdf"
    target_png = ws.figures_dir / f"{fig_id}.png"
    target_svg = ws.figures_dir / f"{fig_id}.svg"
    target_html = ws.figures_dir / f"{fig_id}.html"
    target_scene = ws.figures_dir / f"{fig_id}.scene.json"
    target_overlay = ws.figures_dir / f"{fig_id}.overlay.json"

    # Snapshot existing files for one-click undo in Revisions panel
    snap_paths = [
        p.relative_to(ws.work_dir).as_posix()
        for p in (target_pdf, target_png, target_svg, target_html, target_scene, target_overlay, ws.figures_registry_json)
        if p.is_file()
    ]
    patch_id = f"wb_{uuid.uuid4().hex[:16]}"
    if snap_paths:
        VersionStore(ws).create_snapshot(
            patch_id,
            snap_paths,
            label=summary or f"在图工作台保存「{title or rec.get('title') or fig_id}」",
            metadata={
                "kind": "figure_workbench_save",
                "unit": "U4",
                "fig_id": fig_id,
                "source_file": target_png.relative_to(ws.work_dir).as_posix(),
                "before_palette": str(rec.get("palette") or ""),
                "after_palette": palette_id,
                "before_caption": str(rec.get("caption") or ""),
                "after_caption": caption or str(rec.get("caption") or ""),
            },
        )

    eff_title = title or str(rec.get("title") or fig_id)
    eff_caption = caption or str(rec.get("caption") or eff_title)
    width_mm = float(rec.get("width_mm") or contest_page_width(ws))
    vision_disabled = is_vision_disabled_for_workspace(ws, config_dir=config_dir)
    check_dict: dict[str, Any] = {}
    written = {"pdf": False, "png": False, "svg": False}

    # Preserve pre-edit installed figure as Version 1 if history is empty
    try:
        ensure_initial_history_snapshot(ws, fig_id)
    except Exception:
        pass

    if mode == "scene" and isinstance(scene, dict):
        norm_scene = normalize_scene(scene)
        svg_str = render_scene_to_svg(
            norm_scene,
            palette_id=palette_id,
            custom_colors=custom_colors,
            alpha_pct=alpha_pct,
            cmap_id=cmap_id,
            custom_cmap_stops=custom_cmap_stops,
            config_dir=config_dir,
            use_css_vars=False,
        )
        target_svg.write_text(svg_str, encoding="utf-8")
        written["svg"] = True
        exp = export_scene_to_pdf(
            norm_scene,
            target_pdf,
            title=eff_title,
            width_mm=float(norm_scene["canvas"].get("paper_width_mm") or width_mm),
            palette_id=palette_id,
            custom_colors=custom_colors,
            alpha_pct=alpha_pct,
            cmap_id=cmap_id,
            custom_cmap_stops=custom_cmap_stops,
            config_dir=config_dir,
            save_scene_path=target_scene,
            save_html_path=target_html,
            dpi=220,
        )
        if exp.ok and target_pdf.is_file():
            written.update(pdf=True, png=target_png.is_file())
            check = inspect_figure(
                ws,
                fig_id=fig_id,
                pdf_path=target_pdf,
                src_path=target_html,
                track="html_katex",
                expected_width_mm=exp.width_mm or width_mm,
                vision_fn=None,
                require_vision=False,
                vision_disabled=vision_disabled,
                preserve_vision_status=True,
                manual_reviewed=True,
                update_registry=True,
                caption=eff_caption,
                palette=palette_id,
                custom_colors=list(custom_colors) if custom_colors else None,
                alpha_pct=alpha_pct,
                cmap_id=cmap_id,
                custom_cmap_stops=list(custom_cmap_stops) if custom_cmap_stops else None,
                config_dir=config_dir,
            )
            check_dict = check.to_dict()
        else:
            # Headless browser unavailable fallback: scene.json + svg + html still saved cleanly
            atomic_write_json(target_scene, norm_scene)
        reg_raw, figs = _load_registry(ws)
        entry = dict(figs.get(fig_id) or rec)
        entry.update(
            {
                "fig_id": fig_id,
                "track": "html_katex",
                "title": eff_title,
                "caption": eff_caption,
                "palette": palette_id,
                "cmap_id": cmap_id,
                "src_path": target_html.relative_to(ws.root).as_posix() if target_html.is_file() else entry.get("src_path", ""),
                "scene_path": target_scene.relative_to(ws.root).as_posix(),
                "pdf_path": target_pdf.relative_to(ws.root).as_posix() if target_pdf.is_file() else entry.get("pdf_path", ""),
                "png_path": (
                    target_png.relative_to(ws.root).as_posix()
                    if target_png.is_file()
                    else target_svg.relative_to(ws.root).as_posix()
                ),
                "updated_at": utc_now_iso(),
            }
        )
        figs[fig_id] = entry
        reg_raw["figures"] = figs
        atomic_write_json(ws.figures_registry_json, reg_raw)
    elif mode == "html_live":
        # Plan A: preserve bespoke HTML+SVG craftsmanship verbatim; stage & export atomically before swapping installed files.
        eff_html_text = html_content if (html_content and html_content.strip()) else (
            target_html.read_text(encoding="utf-8", errors="replace") if target_html.is_file() else ""
        )
        if not eff_html_text.strip():
            raise ValueError("HTML 图件源码缺失，无法保存")
        overlay_payload = {
            "schema_version": 1,
            "fig_id": fig_id,
            "palette_id": palette_id,
            "cmap_id": cmap_id,
            "alpha_pct": alpha_pct,
            "custom_colors": list(custom_colors) if custom_colors else [],
            "custom_cmap_stops": list(custom_cmap_stops) if custom_cmap_stops else [],
            "annotations": list(annotations or []),
            "style_opts": dict(style_opts or {}),
            "updated_at": utc_now_iso(),
        }
        with tempfile.TemporaryDirectory(prefix=".workbench-html-", dir=ws.figures_dir) as staging:
            stage_dir = Path(staging)
            staged_html = stage_dir / target_html.name
            staged_pdf = stage_dir / target_pdf.name
            staged_png = stage_dir / target_png.name
            staged_html.write_text(eff_html_text, encoding="utf-8")
            exp = export_html_to_pdf(
                staged_html,
                staged_pdf,
                width_mm=width_mm,
                height_mm=None,
                palette=palette_id,
                custom_colors=list(custom_colors) if custom_colors else None,
                alpha_pct=alpha_pct,
                cmap_id=cmap_id,
                custom_cmap_stops=list(custom_cmap_stops) if custom_cmap_stops else None,
                config_dir=config_dir,
                out_png=staged_png,
                dpi=220,
                preserve_html_height=True,
            )
            if not exp.ok or not staged_pdf.is_file() or not staged_png.is_file():
                err_msg = str(getattr(exp, "error", "") or "").strip()
                raise ValueError(f"HTML 图件导出 PDF/PNG 失败，原图已保留{f'：{err_msg}' if err_msg else ''}")
            for staged, installed in ((staged_html, target_html), (staged_pdf, target_pdf), (staged_png, target_png)):
                replace_with_retry(staged, installed)

        atomic_write_json(target_overlay, overlay_payload)
        written.update(pdf=True, png=target_png.is_file())
        check = inspect_figure(
            ws,
            fig_id=fig_id,
            pdf_path=target_pdf,
            src_path=target_html,
            track="html_katex",
            expected_width_mm=exp.width_mm or width_mm,
            vision_fn=None,
            require_vision=False,
            vision_disabled=vision_disabled,
            preserve_vision_status=True,
            manual_reviewed=True,
            update_registry=True,
            caption=eff_caption,
            palette=palette_id,
            custom_colors=list(custom_colors) if custom_colors else None,
            alpha_pct=alpha_pct,
            cmap_id=cmap_id,
            custom_cmap_stops=list(custom_cmap_stops) if custom_cmap_stops else None,
            config_dir=config_dir,
            dom_audit=exp.dom_audit or None,
        )
        check_dict = check.to_dict() if check is not None else {}
        reg_raw, figs = _load_registry(ws)
        entry = dict(figs.get(fig_id) or rec)
        entry.update(
            {
                "fig_id": fig_id,
                "track": "html_katex",
                "workbench_mode": "html_live",
                "title": eff_title,
                "caption": eff_caption,
                "palette": palette_id,
                "cmap_id": cmap_id,
                "overlay_path": target_overlay.relative_to(ws.root).as_posix(),
                "src_path": target_html.relative_to(ws.root).as_posix() if target_html.is_file() else entry.get("src_path", ""),
                "pdf_path": target_pdf.relative_to(ws.root).as_posix() if target_pdf.is_file() else entry.get("pdf_path", ""),
                "png_path": target_png.relative_to(ws.root).as_posix() if target_png.is_file() else entry.get("png_path", ""),
                "updated_at": utc_now_iso(),
            }
        )
        figs[fig_id] = entry
        reg_raw["figures"] = figs
        atomic_write_json(ws.figures_registry_json, reg_raw)
    else:
        # Mode B: lock numerical data, save vector overlay + style options, optionally re-run Python script
        overlay_payload = {
            "schema_version": 1,
            "fig_id": fig_id,
            "palette_id": palette_id,
            "cmap_id": cmap_id,
            "alpha_pct": alpha_pct,
            "custom_colors": list(custom_colors) if custom_colors else [],
            "custom_cmap_stops": list(custom_cmap_stops) if custom_cmap_stops else [],
            "annotations": list(annotations or []),
            "style_opts": dict(style_opts or {}),
            "updated_at": utc_now_iso(),
        }
        reran = False
        exported_svg = False
        updated_svg_out = ""
        base_svg = (svg_content or "").strip()
        if not base_svg and target_svg.is_file():
            base_svg = _editable_svg(target_svg.read_text(encoding="utf-8", errors="replace"))
        if rendered_svg and not base_svg:
            raise ValueError("图件底图缺失，无法回写")
        if rerun_script or base_svg:
            # Keep the installed files intact until both rendered outputs exist.
            with tempfile.TemporaryDirectory(prefix=".workbench-", dir=ws.figures_dir) as staging:
                stage_dir = Path(staging)
                staged_pdf = stage_dir / target_pdf.name
                staged_png = stage_dir / target_png.name
                if rerun_script:
                    py_path = _find_py_source(ws, fig_id, rec)
                    reran = _rerun_python_data_chart(
                        ws, fig_id=fig_id, py_path=py_path, out_pdf=staged_pdf, out_png=staged_png,
                        palette_id=palette_id, custom_colors=custom_colors, alpha_pct=alpha_pct,
                        cmap_id=cmap_id, custom_cmap_stops=custom_cmap_stops, config_dir=config_dir,
                    )
                    if not reran:
                        raise ValueError("未能用冻结脚本重新生成图件")
                    staged_svg = staged_pdf.with_suffix(".svg")
                    fresh_svg = (staged_svg.read_text(encoding="utf-8", errors="replace")
                                 if staged_svg.is_file() else extract_editable_svg_from_pdf(staged_pdf))
                    eff_color_ctx = resolve_effective_color_context(
                        palette_id=palette_id or None,
                        custom_colors=list(custom_colors) if custom_colors else None,
                        alpha_pct=alpha_pct,
                        cmap_id=cmap_id or None,
                        custom_cmap_stops=list(custom_cmap_stops) if custom_cmap_stops else None,
                        ws=ws,
                        fig_id=fig_id,
                        config_dir=config_dir,
                        respect_env=True,
                    )
                    base_svg, _ = parameterize_svg_palette(
                        fresh_svg,
                        palette_colors=custom_colors or eff_color_ctx.raw_colors,
                        cmap_stops=custom_cmap_stops or eff_color_ctx.cmap_stops,
                    )
                artwork = (rendered_svg or "").strip() if not rerun_script else ""
                if "<svg" not in (artwork or base_svg).lower():
                    raise ValueError("图件缺少有效的 SVG 底图")
                exp = export_svg_to_pdf_and_png(
                    artwork or base_svg, staged_pdf, staged_png, width_mm=width_mm,
                    palette_id=palette_id, custom_colors=custom_colors, alpha_pct=alpha_pct,
                    cmap_id=cmap_id, custom_cmap_stops=custom_cmap_stops,
                    annotations=None if artwork else annotations, config_dir=config_dir, dpi=220,
                )
                if not exp.ok or not staged_pdf.is_file() or not staged_png.is_file():
                    raise ValueError("图件未生成 PDF 和 PNG，原图已保留")
                staged_svg = stage_dir / target_svg.name
                staged_svg.write_text(artwork or base_svg, encoding="utf-8")
                for staged, installed in ((staged_pdf, target_pdf), (staged_png, target_png), (staged_svg, target_svg)):
                    replace_with_retry(staged, installed)

            exported_svg = True
            updated_svg_out = base_svg
            written.update(pdf=True, png=True, svg=True)
            py_src = _find_py_source(ws, fig_id, rec)
            rec_track = str(rec.get("track") or "matplotlib")
            if rec_track not in VALID_FIGURE_TRACKS:
                rec_track = "matplotlib"
            inspect_figure(
                ws, fig_id=fig_id, pdf_path=target_pdf,
                src_path=py_src if py_src.is_file() else None, track=rec_track,
                expected_width_mm=exp.width_mm or width_mm, vision_fn=None,
                require_vision=False, vision_disabled=vision_disabled,
                preserve_vision_status=True, manual_reviewed=True,
                update_registry=True, caption=eff_caption,
                palette=palette_id,
            )
        atomic_write_json(target_overlay, overlay_payload)
        reg_raw, figs = _load_registry(ws)
        entry = dict(figs.get(fig_id) or rec)
        entry.update(
            {
                "fig_id": fig_id,
                "title": eff_title,
                "caption": eff_caption,
                "palette": palette_id,
                "cmap_id": cmap_id,
                "overlay_path": target_overlay.relative_to(ws.root).as_posix(),
                "updated_at": utc_now_iso(),
            }
        )
        if exported_svg:
            entry.update(
                workbench_mode="data",
                pdf_path=target_pdf.relative_to(ws.root).as_posix(),
                png_path=target_png.relative_to(ws.root).as_posix(),
            )
        figs[fig_id] = entry
        reg_raw["figures"] = figs
        atomic_write_json(ws.figures_registry_json, reg_raw)
        check_dict = {"reran_python": reran, "exported_svg": exported_svg}

    try:
        record_workbench_history_version(
            ws,
            fig_id,
            title=eff_title,
            palette_id=palette_id,
            cmap_id=cmap_id,
            summary=summary,
        )
    except Exception:
        pass

    return {
        "ok": True,
        "fig_id": fig_id,
        "patch_id": patch_id,
        "preview_url": _figure_preview_url(ws, project_id, target_pdf, target_png, target_svg),
        "svg_content": updated_svg_out if mode == "data" else "",
        "check": check_dict,
        "files": written,
    }
