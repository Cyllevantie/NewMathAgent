"""Figure candidate history, version snapshots, switching, scoring, and shared workspace helpers."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Sequence

import pymupdf

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import utc_now_iso
from core.figures.checker import contest_page_width, inspect_figure, is_vision_disabled_for_workspace
from core.figures.vision_ledger import sha256_file
from core.figures.color_context import EffectiveColorContext, resolve_effective_color_context
from core.figures.html_export import check_pdf_geometry, inline_local_images_in_html
from core.figures.policy import (
    ARTIST_ID_RE,
    FIG_ID_RE,
    IDEAL_FIGURE_FONT_PT,
    MIN_DATA_FIGURE_FONT_PT,
    MIN_HTML_DIAGRAM_FONT_PT,
    lookup_registry_record,
    read_figure_registry,
)
from core.figures.scene_renderer import normalize_scene
from core.figures.svg_live_utils import normalize_html_hardcoded_svg_colors
from core.patch.versions import VersionStore
from core.runner.runtime_config import runtime_python
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json
from lib.utils.env_file import sanitized_subprocess_env

_FIG_ID_RE = FIG_ID_RE
_ARTIST_ID_RE = ARTIST_ID_RE
_FIGURES_MODULE_DIR = Path(__file__).resolve().parent
_FIG_STATE_LOCK_GUARD = threading.Lock()
_FIG_STATE_LOCKS: dict[str, threading.RLock] = {}


def _figure_state_lock(ws: WorkspacePaths, fig_id: str) -> threading.RLock:
    """Per-(workspace, fig_id) reentrant lock protecting manifest/file swaps without blocking other figures."""
    key = f"{ws.root.resolve().as_posix()}::{fig_id}"
    with _FIG_STATE_LOCK_GUARD:
        lock = _FIG_STATE_LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _FIG_STATE_LOCKS[key] = lock
        return lock


def candidates_root(ws: WorkspacePaths, fig_id: str) -> Path:
    """Return workspace directory storing preserved candidate drafts for one figure."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")
    return ws.figures_dir / "candidates" / fig_id


def studio_root(ws: WorkspacePaths, fig_id: str) -> Path:
    """Return persistent figure-version directory storing sessions, states/1..N snapshots, runs.tsv, and sheets."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")
    return ws.figures_dir / "studios" / fig_id


def paper_look_path(ws: WorkspacePaths) -> Path:
    """Return canonical visual tone reference PNG path for a workspace."""
    return ws.figures_dir / "studios" / "_paper_look.png"


def _strip_code_fence(text: str) -> str:
    s = str(text or "").strip()
    m = re.search(r"```(?:json|html|python|latex|tex)?\s*\n(.*?)```", s, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return s


def _parse_artist_output(raw_text: str, fallback_title: str) -> tuple[str, Any]:
    """Parse an inline artist text response into ('scene', dict) or ('html', str)."""
    cleaned = _strip_code_fence(raw_text)
    if cleaned.startswith("{"):
        try:
            obj = json.loads(cleaned)
            if isinstance(obj, dict) and (obj.get("nodes") or obj.get("canvas")):
                return "scene", normalize_scene(obj)
        except ValueError:
            pass
    if "<html" in cleaned.lower() or "<!doctype html" in cleaned.lower() or "<svg" in cleaned.lower() or "<div" in cleaned.lower():
        if "<html" not in cleaned.lower():
            cleaned = (
                "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'/></head>"
                f"<body>{cleaned}</body></html>"
            )
        return "html", cleaned
    brace_start = cleaned.find("{")
    brace_end = cleaned.rfind("}")
    if 0 <= brace_start < brace_end and '"nodes"' in cleaned[brace_start : brace_end + 1]:
        try:
            obj = json.loads(cleaned[brace_start : brace_end + 1])
            if isinstance(obj, dict) and obj.get("nodes"):
                return "scene", normalize_scene(obj)
        except ValueError:
            pass
    raise ValueError(f"Artist output for {fallback_title} was neither valid HTML nor DiagramScene JSON.")


def _load_workspace_reference_texts(ws: WorkspacePaths) -> list[str]:
    texts: list[str] = []
    for folder in (ws.reports_dir, ws.results_dir):
        if not folder.is_dir():
            continue
        for p in sorted(folder.rglob("*")):
            if p.is_file() and p.suffix.lower() in (".json", ".md", ".txt", ".csv") and p.stat().st_size <= 512_000:
                try:
                    texts.append(p.read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    continue
    return texts


def _gather_paper_context(ws: WorkspacePaths, topic: str, explicit_context: str = "") -> str:
    eff_context = str(explicit_context or "").strip()
    if eff_context:
        return eff_context
    chunks: list[str] = []
    for rel_name, limit in (
        ("MODEL_DESIGN.md", 4500),
        ("U2_DIGEST.json", 3200),
        ("U3_DIGEST.json", 3400),
        ("DATA_FREEZE.json", 2400),
        ("TASK_CONTRACT.json", 1800),
    ):
        p = ws.reports_dir / rel_name
        if p.is_file():
            chunks.append(f"=== {rel_name} ===\n{p.read_text(encoding='utf-8', errors='replace')[:limit]}")
    paper_tex = ws.paper_dir / "paper.tex"
    if not chunks and paper_tex.is_file():
        chunks.append(f"=== paper.tex ===\n{paper_tex.read_text(encoding='utf-8', errors='replace')[:5500]}")
    return "\n\n".join(chunks) or f"Modeling topic: {topic}"


def _summarize_workspace_results(ws: WorkspacePaths) -> str:
    lines: list[str] = [f"workspace_work_dir: {ws.work_dir.resolve()}"]
    if ws.reports_dir.is_dir():
        for name in ("DATA_FREEZE.json", "U3_DIGEST.json"):
            p = ws.reports_dir / name
            if p.is_file():
                lines.append(f"- {p.resolve()} ({p.stat().st_size} bytes)")
    if ws.results_dir.is_dir():
        for p in sorted(ws.results_dir.rglob("*"))[:24]:
            if p.is_file() and p.suffix.lower() in (".json", ".csv", ".tsv", ".xlsx", ".parquet", ".txt"):
                lines.append(f"- {p.resolve()} ({p.stat().st_size} bytes)")
    return "\n".join(lines)


def _score_candidate(
    geom: dict[str, Any],
    dom_audit: dict[str, Any],
    stray_numbers: list[str],
    *,
    ast_issues: Sequence[dict[str, Any]] = (),
    vision_issues: Sequence[dict[str, Any]] = (),
    scene_node_count: int = 0,
    is_html_art: bool = False,
    is_python_plot: bool = False,
) -> tuple[float, list[str]]:
    """Compute deterministic publication-quality score combining PDF geometry, Live-DOM norms, and data fidelity."""
    issues = list(geom.get("issues") or []) + list(dom_audit.get("issues") or []) + list(ast_issues) + list(vision_issues)
    blocking = [i for i in issues if i.get("severity", "major") != "info"]
    advisories = [i for i in issues if i.get("severity", "major") == "info"]
    score = 100.0
    notes: list[str] = []

    if blocking:
        score -= 42.0 + 10.0 * len(blocking)
        notes.append(f"{len(blocking)} blocking quality error(s)")
    score -= 3.0 * min(6, len(advisories))

    min_pt = float(geom.get("min_font_pt") or 0.0)
    dom_min_svg = float(dom_audit.get("min_svg_font_pt") or 0.0)
    eff_min = min(v for v in (min_pt, dom_min_svg) if v > 0.0) if any(v > 0.0 for v in (min_pt, dom_min_svg)) else 0.0
    if eff_min >= IDEAL_FIGURE_FONT_PT:
        score += 6.0
    elif eff_min >= MIN_DATA_FIGURE_FONT_PT:
        score += 2.0
    elif eff_min > 0.0 and not (is_html_art and eff_min >= MIN_HTML_DIAGRAM_FONT_PT):
        score -= 14.0
        notes.append(f"min font {eff_min:.1f}pt")

    if stray_numbers:
        score -= 3.0 * min(4, len(stray_numbers))
        notes.append(f"{len(stray_numbers)} unverified number(s)")

    if is_html_art:
        drawings = int(geom.get("drawing_count") or 0)
        if drawings >= 70:
            score += 12.0
        elif drawings >= 35:
            score += 8.0
        elif drawings >= 18:
            score += 4.0
        else:
            score -= 6.0
            notes.append(f"low vector richness ({drawings} paths)")
        blank_bottom = float(geom.get("blank_bottom_ratio") or 0.0)
        if blank_bottom <= 0.16:
            score += 5.0
        elif blank_bottom > 0.25:
            score -= 10.0
            notes.append(f"excess bottom whitespace ({blank_bottom * 100:.0f}%)")
        fill_w = float(geom.get("fill_width_ratio") or 0.0)
        if fill_w >= 0.88:
            score += 3.0
        elif fill_w < 0.78:
            score -= 6.0
    elif is_python_plot:
        if not ast_issues:
            score += 8.0
        if int(geom.get("drawing_count") or 0) >= 20:
            score += 5.0
    elif 4 <= scene_node_count <= 16:
        score += 5.0

    return round(score, 2), notes


score_candidate = _score_candidate


def _append_run_ledger(sroot: Path, row: Sequence[Any]) -> None:
    ledger = sroot / "runs.tsv"
    header = "timestamp\tmode\tartist_id\tmodel_id\tscore\tpassed\telapsed_s\tnotes\n"
    if not ledger.is_file():
        ledger.parent.mkdir(parents=True, exist_ok=True)
        ledger.write_text(header, encoding="utf-8")
    line = "\t".join(str(x).replace("\t", " ").replace("\n", " ")[:140] for x in row) + "\n"
    with ledger.open("a", encoding="utf-8") as fp:
        fp.write(line)


def _save_artist_state_snapshot(s_adir: Path, *, mode: str, score: float, note: str = "") -> int:
    """Snapshot the current version files into states/<N>/."""
    states_dir = s_adir / "states"
    states_dir.mkdir(parents=True, exist_ok=True)
    existing_nums = [int(p.name) for p in states_dir.iterdir() if p.is_dir() and p.name.isdigit()]
    next_num = (max(existing_nums) + 1) if existing_nums else 1
    dst = states_dir / str(next_num)
    dst.mkdir(parents=True, exist_ok=True)
    for fname in ("picture.html", "plot.py", "diagram.tex", "picture.pdf", "picture.png", "picture.svg", "figure.scene.json", "plan.md", "caption.tex"):
        src = s_adir / fname
        if src.is_file():
            shutil.copy2(src, dst / fname)
    atomic_write_json(
        dst / "state.json",
        {
            "state": next_num,
            "mode": mode,
            "score": score,
            "note": note[:200],
            "saved_at": utc_now_iso(),
        },
    )
    return next_num


def _list_artist_states(s_adir: Path) -> list[dict[str, Any]]:
    states_dir = s_adir / "states"
    if not states_dir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for sub in sorted(states_dir.iterdir(), key=lambda p: int(p.name) if p.name.isdigit() else 0):
        if not sub.is_dir() or not sub.name.isdigit():
            continue
        meta_file = sub / "state.json"
        meta: dict[str, Any] = {}
        if meta_file.is_file():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                meta = {}
        out.append(
            {
                "state": int(sub.name),
                "mode": str(meta.get("mode") or "draw"),
                "score": float(meta.get("score") or 0.0),
                "note": str(meta.get("note") or ""),
                "saved_at": str(meta.get("saved_at") or ""),
                "has_png": (sub / "picture.png").is_file(),
            }
        )
    return out


def _load_pil_font(size: int = 16) -> Any:
    from PIL import ImageFont

    for candidate in (
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        _FIGURES_MODULE_DIR / "html_templates" / "fonts" / "Lexend-SemiBold.ttf",
    ):
        if candidate.is_file():
            try:
                return ImageFont.truetype(str(candidate), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _compose_contact_sheet(cand_dirs: Sequence[tuple[str, str, Path]], out_png: Path) -> Path | None:
    """Compose a labeled 2x2 or 1x2 contact sheet of candidate PNGs into shown/sheet.png."""
    valid = [(aid, title, p) for aid, title, p in cand_dirs if p.is_file()]
    if not valid:
        return None
    try:
        from PIL import Image, ImageDraw

        cols = 2 if len(valid) >= 2 else 1
        rows = (len(valid) + cols - 1) // cols
        cell_w, cell_h = 720, 480
        pad, hdr = 18, 32
        sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * (cell_h + hdr) + (rows + 1) * pad), (248, 250, 252))
        draw = ImageDraw.Draw(sheet)
        font = _load_pil_font(15)
        for idx, (aid, title, png_path) in enumerate(valid[:4]):
            r, c = divmod(idx, cols)
            ox = pad + c * (cell_w + pad)
            oy = pad + r * (cell_h + hdr + pad)
            draw.text((ox, oy + 5), f"{aid}: {title[:36]}", fill=(30, 41, 59), font=font)
            with Image.open(png_path) as im:
                rgb = im.convert("RGB")
                rgb.thumbnail((cell_w, cell_h), Image.Resampling.LANCZOS)
                px = ox + (cell_w - rgb.width) // 2
                py = oy + hdr + (cell_h - rgb.height) // 2
                sheet.paste(rgb, (px, py))
                draw.rectangle([ox - 1, oy + hdr - 1, ox + cell_w, oy + hdr + cell_h], outline=(203, 213, 225), width=1)
        out_png.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(out_png, format="PNG", optimize=True)
        return out_png
    except Exception:
        return None


def _sync_artist_outputs_to_candidates(
    s_adir: Path,
    c_adir: Path,
    *,
    color_ctx: EffectiveColorContext | None = None,
) -> None:
    """Mirror canonical version outputs into work/figures/candidates/<fig_id>/<artist_id>/."""
    c_adir.mkdir(parents=True, exist_ok=True)
    mapping = (
        ("picture.pdf", "figure.pdf"),
        ("picture.png", "figure.png"),
        ("picture.svg", "figure.svg"),
        ("picture.html", "figure.html"),
        ("plot.py", "figure.py"),
        ("diagram.tex", "figure.tex"),
        ("figure.scene.json", "figure.scene.json"),
        ("plan.md", "plan.md"),
        ("caption.tex", "caption.tex"),
    )
    for src_name, dst_name in mapping:
        src = s_adir / src_name
        dst = c_adir / dst_name
        if src.is_file():
            if src_name == "picture.html":
                raw_html = src.read_text(encoding="utf-8", errors="replace")
                inlined = inline_local_images_in_html(raw_html, s_adir)
                if color_ctx is not None and str(color_ctx.palette_id or "").strip().lower() != "native":
                    inlined = normalize_html_hardcoded_svg_colors(
                        inlined,
                        palette_colors=color_ctx.raw_colors,
                        cmap_stops=color_ctx.cmap_stops,
                        diagram_role_order=True,
                    )
                dst.write_text(inlined, encoding="utf-8")
            else:
                shutil.copy2(src, dst)
        elif dst_name == "figure.scene.json" and dst.is_file():
            dst.unlink(missing_ok=True)


def _run_python_plot_file(
    script_path: Path,
    *,
    out_pdf: Path,
    out_png: Path,
    color_ctx: EffectiveColorContext,
    work_dir: Path,
    cwd: Path | None = None,
) -> tuple[bool, str]:
    script_resolved = script_path.resolve()
    pdf_resolved = out_pdf.resolve()
    png_resolved = out_png.resolve()
    eff_cwd = (cwd or script_resolved.parent).resolve()
    eff_cwd.mkdir(parents=True, exist_ok=True)
    pdf_resolved.parent.mkdir(parents=True, exist_ok=True)
    env = sanitized_subprocess_env(extra=color_ctx.to_env_dict())
    env.update(
        {
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "MPLBACKEND": "Agg",
            "NMA_FIG_OUT_PDF": str(pdf_resolved),
            "NMA_FIG_OUT_PNG": str(png_resolved),
            "NMA_FIG_OUT_SVG": str(pdf_resolved.with_suffix(".svg")),
            "NMA_WORK_DIR": str(work_dir.resolve()),
            "PYTHONPATH": os.pathsep.join([str(_FIGURES_MODULE_DIR.parents[1]), os.environ.get("PYTHONPATH", "")]),
        }
    )
    start_ns = time.time_ns()
    proc = subprocess.run(
        [runtime_python(), str(script_resolved)],
        cwd=str(eff_cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
        check=False,
    )
    if proc.returncode != 0:
        return False, (proc.stderr or proc.stdout or "Python script failed")[-600:]
    if not pdf_resolved.is_file() and eff_cwd == pdf_resolved.parent:
        fresh_pdfs = sorted(
            (
                p
                for p in eff_cwd.glob("*.pdf")
                if not p.name.startswith(".") and p.stat().st_mtime_ns >= start_ns - 1_000_000_000
            ),
            key=lambda p: p.stat().st_mtime_ns,
            reverse=True,
        )
        if fresh_pdfs:
            shutil.copy2(fresh_pdfs[0], pdf_resolved)
    if not pdf_resolved.is_file():
        return False, "Python script did not produce output PDF."
    with pymupdf.open(str(pdf_resolved)) as doc:
        if len(doc) > 0:
            doc[0].get_pixmap(dpi=220).save(str(png_resolved))
    return True, ""


def _resolve_figure_python_script(ws: WorkspacePaths, fig_id: str) -> Path | None:
    """Locate the Python source script for a workspace figure."""
    rec = _read_registry_record(ws, fig_id)
    if str(rec.get("src_path") or "").endswith(".py"):
        cand = (ws.root / str(rec["src_path"]).lstrip("/")).resolve()
        if cand.is_file():
            return cand
    stem = fig_id[4:] if fig_id.startswith("fig_") else fig_id
    for cand in (
        ws.figures_dir / f"gen_{fig_id}.py",
        ws.figures_dir / f"gen_{stem}.py",
        ws.figures_dir / f"{fig_id}.py",
    ):
        if cand.is_file():
            return cand
    return None


def _install_candidate_into_figures(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    artist_dir: Path,
    cand_meta: dict[str, Any],
    all_candidates: list[dict[str, Any]],
    caption: str,
    title: str,
    color_ctx: EffectiveColorContext,
    width_mm: float,
    reference_template_id: str,
    kind: str = "mechanism",
    create_snapshot: bool = False,
    snapshot_label: str = "",
    manual_reviewed: bool | None = None,
    app_paths: AppPaths | None = None,
) -> dict[str, Any]:
    """Install chosen candidate/version into work/figures/<fig_id>.* and update work/figures/registry.json."""
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    target_pdf = ws.figures_dir / f"{fig_id}.pdf"
    target_png = ws.figures_dir / f"{fig_id}.png"
    target_svg = ws.figures_dir / f"{fig_id}.svg"
    target_html = ws.figures_dir / f"{fig_id}.html"
    target_tex = ws.figures_dir / f"{fig_id}.tex"
    existing_py = _resolve_figure_python_script(ws, fig_id)
    target_py = existing_py or (ws.figures_dir / f"gen_{fig_id}.py")
    target_scene = ws.figures_dir / f"{fig_id}.scene.json"

    patch_id = ""
    if create_snapshot and (target_pdf.is_file() or target_png.is_file()):
        snap_paths = [
            p.relative_to(ws.work_dir).as_posix()
            for p in (target_pdf, target_png, target_svg, target_html, target_py, target_tex, target_scene, ws.figures_registry_json)
            if p.is_file()
        ]
        if snap_paths:
            patch_id = f"cand_{fig_id}_{int(time.time() * 1000)}_{uuid.uuid4().hex[:4]}"
            VersionStore(ws).create_snapshot(
                patch_id,
                snap_paths,
                label=snapshot_label or f"更新「{fig_id}」至 {cand_meta.get('artist_title') or cand_meta.get('artist_id')}",
                metadata={
                    "kind": "figure_candidate_switch",
                    "unit": "U4",
                    "fig_id": fig_id,
                    "source_file": target_png.relative_to(ws.work_dir).as_posix(),
                    "after_candidate": cand_meta.get("artist_id"),
                },
            )

    def _copy_first(names: Sequence[str], dst: Path) -> bool:
        for nm in names:
            src = artist_dir / nm
            if src.is_file():
                shutil.copy2(src, dst)
                return True
        return False

    _copy_first(("picture.pdf", "figure.pdf"), target_pdf)
    _copy_first(("picture.png", "figure.png"), target_png)
    has_svg = _copy_first(("picture.svg", "figure.svg"), target_svg)
    if not has_svg and target_svg.is_file():
        target_svg.unlink(missing_ok=True)
    has_html = _copy_first(("picture.html", "figure.html"), target_html)
    if has_html and target_html.is_file():
        raw_html = target_html.read_text(encoding="utf-8", errors="replace")
        cleaned_html = inline_local_images_in_html(raw_html, artist_dir)
        if str(color_ctx.palette_id or "").strip().lower() != "native":
            cleaned_html = normalize_html_hardcoded_svg_colors(
                cleaned_html,
                palette_colors=color_ctx.raw_colors,
                cmap_stops=color_ctx.cmap_stops,
                diagram_role_order=True,
            )
        target_html.write_text(cleaned_html, encoding="utf-8")
    has_py = _copy_first(("plot.py", "figure.py"), target_py)
    has_tex = _copy_first(("diagram.tex", "figure.tex"), target_tex)
    has_scene = _copy_first(("figure.scene.json",), target_scene)
    if not has_scene and target_scene.is_file():
        target_scene.unlink(missing_ok=True)
    # Enforce mutually exclusive carrier cleanup so stale .py/.tex/.html never leak across engine switches.
    if has_html:
        if not has_py and target_py.is_file():
            target_py.unlink(missing_ok=True)
        if not has_tex and target_tex.is_file():
            target_tex.unlink(missing_ok=True)
    elif has_py and not has_tex:
        if target_html.is_file():
            target_html.unlink(missing_ok=True)
        if target_tex.is_file():
            target_tex.unlink(missing_ok=True)
    elif has_tex and not has_py:
        if target_html.is_file():
            target_html.unlink(missing_ok=True)
        if target_py.is_file():
            target_py.unlink(missing_ok=True)

    eff_caption = caption
    cap_file = artist_dir / "caption.tex"
    if cap_file.is_file() and (not eff_caption or eff_caption == title or eff_caption == fig_id):
        drafted_cap = cap_file.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        if drafted_cap and 4 <= len(drafted_cap[0].strip()) <= 80:
            eff_caption = drafted_cap[0].strip()

    cand_eng = str(cand_meta.get("render_engine") or "").strip().lower()
    is_python_fig = (cand_eng == "python") or (has_py and not has_html and not has_tex)
    is_tikz_fig = (cand_eng == "tikz") or (has_tex and not has_html and not has_py)
    if is_tikz_fig:
        track = "tikz"
        src_for_check = target_tex if target_tex.is_file() else None
    elif is_python_fig:
        track = "mechanism" if str(kind or "").strip().lower() == "mechanism" else "matplotlib"
        src_for_check = target_py
    else:
        track = "html_katex"
        src_for_check = target_html if target_html.is_file() else None

    override_vs: str | None = None
    cand_vs = str(cand_meta.get("vision_status") or "").strip().lower()
    cand_vc = cand_meta.get("vision_exit_code")
    cand_vp = cand_meta.get("vision_passed")
    if cand_vs in ("passed", "cached_pass", "disabled"):
        override_vs = cand_vs
    elif cand_vp is True or cand_vc == 0:
        override_vs = "passed"
    else:
        audit_file = artist_dir / "vision_audit.json"
        if audit_file.is_file() and target_pdf.is_file():
            try:
                va = json.loads(audit_file.read_text(encoding="utf-8-sig"))
                if (
                    isinstance(va, dict)
                    and str(va.get("vision_status") or "").strip().lower() in ("passed", "cached_pass")
                    and str(va.get("pdf_sha256") or "") == sha256_file(target_pdf)
                ):
                    override_vs = str(va["vision_status"]).strip().lower()
            except (OSError, ValueError):
                pass

    vision_disabled = is_vision_disabled_for_workspace(ws, app_paths=app_paths, config_dir=color_ctx.config_dir)

    check = inspect_figure(
        ws,
        fig_id=fig_id,
        pdf_path=target_pdf,
        src_path=src_for_check,
        track=track,
        expected_width_mm=width_mm,
        vision_fn=None,
        require_vision=False,
        vision_disabled=vision_disabled,
        preserve_vision_status=(override_vs is None and not vision_disabled and bool(manual_reviewed)),
        manual_reviewed=manual_reviewed,
        override_vision_status=override_vs,
        update_registry=True,
        caption=eff_caption,
        template_id=reference_template_id,
        app_paths=app_paths,
    )

    reg_path = ws.figures_registry_json
    reg_data, figs = read_figure_registry(reg_path)
    entry = dict(figs.get(fig_id) or {})
    wb_mode = "scene" if has_scene else ("data" if (is_python_fig or is_tikz_fig) else "html_live")
    eff_render_engine = cand_eng or ("tikz" if is_tikz_fig else ("python" if is_python_fig else "html"))
    entry.update(
        {
            "title": title or entry.get("title") or fig_id,
            "caption": eff_caption or entry.get("caption") or title or fig_id,
            "palette": color_ctx.palette_id,
            "cmap_id": color_ctx.cmap_id,
            "template_id": reference_template_id or entry.get("template_id") or "",
            "reference_template_id": reference_template_id or entry.get("reference_template_id") or "",
            "scene_path": target_scene.relative_to(ws.root).as_posix() if has_scene else "",
            "workbench_mode": wb_mode,
            "studio_kind": kind,
            "render_engine": eff_render_engine,
            "generation_mode": f"studio_{kind}",
            "selected_candidate": cand_meta.get("artist_id"),
            "candidates": [
                {
                    "artist_id": c["artist_id"],
                    "artist_title": c["artist_title"],
                    "emphasis": c["emphasis"],
                    "score": c["score"],
                    "mechanical_passed": c["mechanical_passed"],
                    "min_font_pt": c["min_font_pt"],
                    "drawing_count": int(c.get("drawing_count") or 0),
                    "model_id": c.get("model_id", ""),
                    "render_engine": str(c.get("render_engine") or ""),
                    "reference_id": c.get("reference_id", ""),
                    "png_path": c["png_path"],
                    "scene_path": c.get("scene_path", ""),
                    "html_path": c.get("html_path", ""),
                    "selected": c["artist_id"] == cand_meta.get("artist_id"),
                }
                for c in all_candidates
            ],
            "updated_at": utc_now_iso(),
        }
    )
    figs[fig_id] = entry
    atomic_write_json(reg_path, reg_data)
    return {"check": check.to_dict(), "patch_id": patch_id, "record": entry}


def _load_studio_state(ws: WorkspacePaths, fig_id: str) -> dict[str, Any]:
    sfile = studio_root(ws, fig_id) / "studio.json"
    if sfile.is_file():
        try:
            data = json.loads(sfile.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    mfile = candidates_root(ws, fig_id) / "manifest.json"
    if mfile.is_file():
        try:
            data = json.loads(mfile.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return {}


def _save_studio_and_manifest(ws: WorkspacePaths, fig_id: str, studio_state: dict[str, Any]) -> None:
    sroot = studio_root(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    sroot.mkdir(parents=True, exist_ok=True)
    croot.mkdir(parents=True, exist_ok=True)
    atomic_write_json(sroot / "studio.json", studio_state)
    atomic_write_json(croot / "manifest.json", studio_state)


def _find_artist_dir(ws: WorkspacePaths, fig_id: str, artist_id: str) -> Path:
    s_dir = studio_root(ws, fig_id) / artist_id
    c_dir = candidates_root(ws, fig_id) / artist_id
    if s_dir.is_dir() and any(
        (s_dir / f).is_file() for f in ("picture.html", "plot.py", "diagram.tex", "picture.pdf", "picture.png", "picture.svg")
    ):
        if (
            c_dir.is_dir()
            and not (s_dir / "picture.html").is_file()
            and not (s_dir / "picture.svg").is_file()
            and (c_dir / "figure.svg").is_file()
        ):
            shutil.copy2(c_dir / "figure.svg", s_dir / "picture.svg")
        return s_dir
    if c_dir.is_dir():
        s_dir.mkdir(parents=True, exist_ok=True)
        for src_name, dst_name in (
            ("figure.html", "picture.html"),
            ("figure.py", "plot.py"),
            ("figure.tex", "diagram.tex"),
            ("figure.pdf", "picture.pdf"),
            ("figure.png", "picture.png"),
            ("figure.svg", "picture.svg"),
            ("figure.scene.json", "figure.scene.json"),
            ("plan.md", "plan.md"),
            ("caption.tex", "caption.tex"),
        ):
            src = c_dir / src_name
            if src.is_file() and not (s_dir / dst_name).is_file():
                shutil.copy2(src, s_dir / dst_name)
        return s_dir
    s_dir.mkdir(parents=True, exist_ok=True)
    return s_dir


def _next_history_id(
    existing: Sequence[dict[str, Any]],
    prefix: str = "v",
    *,
    ws: WorkspacePaths | None = None,
    fig_id: str | None = None,
) -> tuple[str, int]:
    used = {str(c.get("artist_id") or "") for c in existing if isinstance(c, dict)}
    if ws is not None and fig_id:
        for root_dir in (studio_root(ws, fig_id), candidates_root(ws, fig_id)):
            if root_dir.is_dir():
                try:
                    for child in root_dir.iterdir():
                        if child.is_dir():
                            used.add(child.name)
                except OSError:
                    pass
    num = len(existing) + 1
    while f"{prefix}{num}" in used:
        num += 1
    return f"{prefix}{num}", num


def list_figure_candidates(ws: WorkspacePaths, project_id: str, fig_id: str) -> dict[str, Any]:
    """Return preserved historical drafts/versions, state history, and preview URLs."""
    state = _load_studio_state(ws, fig_id)
    if not state or not [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]:
        state = ensure_initial_history_snapshot(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    sroot = studio_root(ws, fig_id)
    if not state:
        return {
            "fig_id": fig_id,
            "kind": "first_figure",
            "selected_candidate": "",
            "reference_template_id": "",
            "candidates": [],
            "states_by_artist": {},
            "sheet_url": "",
        }

    selected = str(state.get("selected_candidate") or "")
    out: list[dict[str, Any]] = []
    states_by_artist: dict[str, list[dict[str, Any]]] = {}
    for cand in state.get("candidates") or []:
        if not isinstance(cand, dict) or not cand.get("ok"):
            continue
        aid = str(cand.get("artist_id") or "")
        png_file = croot / aid / "figure.png"
        if not png_file.is_file():
            png_file = sroot / aid / "picture.png"
        ver = ""
        if png_file.is_file():
            st = png_file.stat()
            ver = f"{st.st_mtime_ns:x}-{st.st_size:x}"
        s_list = _list_artist_states(sroot / aid)
        if s_list:
            states_by_artist[aid] = s_list
        out.append(
            {
                **cand,
                "selected": aid == selected,
                "states_count": len(s_list),
                "preview_url": (
                    f"/api/workspaces/{project_id}/figures/{fig_id}/candidates/{aid}/preview?v={ver}"
                    if png_file.is_file()
                    else ""
                ),
            }
        )

    sheet_file = sroot / "shown" / "sheet.png"
    sheet_url = ""
    if sheet_file.is_file():
        st = sheet_file.stat()
        sheet_url = f"/api/workspaces/{project_id}/figures/{fig_id}/studio/asset/sheet.png?v={st.st_mtime_ns:x}"

    return {
        "fig_id": fig_id,
        "kind": str(state.get("kind") or "first_figure"),
        "topic": state.get("topic") or "",
        "selected_candidate": selected,
        "reference_template_id": state.get("reference_template_id") or "",
        "palette_id": state.get("palette_id") or "",
        "cmap_id": state.get("cmap_id") or "",
        "candidates": out,
        "states_by_artist": states_by_artist,
        "sheet_url": sheet_url,
    }


def switch_figure_candidate(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    artist_id: str,
    app_paths: AppPaths | None = None,
) -> dict[str, Any]:
    """Switch active work/figures/<fig_id>.* to one of the preserved candidate/version drafts with an undo snapshot."""
    if not _ARTIST_ID_RE.fullmatch(str(artist_id or "")):
        raise ValueError(f"Invalid artist_id: {artist_id!r}")
    with _figure_state_lock(ws, fig_id):
        state = _load_studio_state(ws, fig_id)
        if not state:
            raise ValueError("该图件尚未保存历史候选稿。")
        cands = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
        chosen = next((c for c in cands if c.get("artist_id") == artist_id), None)
        if not chosen:
            raise ValueError(f"未找到有效候选稿 {artist_id}。")

        state["selected_candidate"] = artist_id
        state["updated_at"] = utc_now_iso()
        _save_studio_and_manifest(ws, fig_id, state)

        color_ctx = resolve_effective_color_context(
            palette_id=str(chosen.get("palette_id") or state.get("palette_id") or "") or None,
            cmap_id=str(state.get("cmap_id") or "") or None,
            ws=ws,
            app_paths=app_paths,
            respect_env=True,
        )
        adir = _find_artist_dir(ws, fig_id, artist_id)
        installed = _install_candidate_into_figures(
            ws,
            fig_id=fig_id,
            artist_dir=adir,
            cand_meta=chosen,
            all_candidates=cands,
            caption=str(state.get("caption") or state.get("topic") or fig_id),
            title=str(state.get("topic") or fig_id),
            color_ctx=color_ctx,
            width_mm=float(state.get("width_mm") or contest_page_width(ws)),
            reference_template_id=str(chosen.get("template_id") or state.get("reference_template_id") or ""),
            kind=str(state.get("kind") or "first_figure"),
            create_snapshot=True,
            manual_reviewed=True,
            app_paths=app_paths,
        )
        return {
            "ok": True,
            "fig_id": fig_id,
            "selected_candidate": artist_id,
            "patch_id": installed["patch_id"],
            "check": installed["check"],
        }


def _read_registry_record(ws: WorkspacePaths, fig_id: str) -> dict[str, Any]:
    return lookup_registry_record(ws.figures_registry_json, fig_id)


def _detect_active_carrier(
    ws: WorkspacePaths,
    fig_id: str,
    rec: dict[str, Any],
    *,
    html_file: Path,
    tex_file: Path,
    py_file: Path | None,
) -> tuple[str, str]:
    """Return (active_carrier: 'html'|'tex'|'py'|'none', effective_render_engine) without mixing stale sources."""
    reg_eng = str(rec.get("render_engine") or "").strip().lower()
    reg_track = str(rec.get("track") or "").strip().lower()
    reg_wb = str(rec.get("workbench_mode") or "").strip().lower()
    reg_src = str(rec.get("src_path") or "").strip().lower()
    has_html = html_file.is_file()
    has_tex = tex_file.is_file()
    has_py = py_file is not None and py_file.is_file()

    if reg_eng in ("svg25d", "html") or reg_wb in ("html_live", "scene") or reg_track == "html_katex" or reg_src.endswith(".html"):
        if has_html:
            return "html", ("svg25d" if reg_eng == "svg25d" else "html")
    if reg_eng == "tikz" or reg_track == "tikz" or reg_src.endswith(".tex"):
        if has_tex:
            return "tex", "tikz"
    if reg_eng == "python" or reg_track == "matplotlib" or reg_src.endswith(".py"):
        if has_py:
            return "py", "python"

    if has_html:
        return "html", (reg_eng if reg_eng in ("svg25d", "html") else "html")
    if has_tex:
        return "tex", "tikz"
    if has_py:
        return "py", "python"
    return "none", (reg_eng or ("tikz" if reg_track == "tikz" else ("python" if reg_track == "matplotlib" else "html")))


def ensure_initial_history_snapshot(
    ws: WorkspacePaths,
    fig_id: str,
    *,
    app_paths: AppPaths | None = None,
    color_ctx: EffectiveColorContext | None = None,
) -> dict[str, Any]:
    """Ensure an already-installed figure is preserved as Version 1 (`v1`) before any regeneration or workbench edit."""
    with _figure_state_lock(ws, fig_id):
        state = _load_studio_state(ws, fig_id)
        valid = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
        if valid:
            return state

        pdf_file = ws.figures_dir / f"{fig_id}.pdf"
        png_file = ws.figures_dir / f"{fig_id}.png"
        svg_file = ws.figures_dir / f"{fig_id}.svg"
        html_file = ws.figures_dir / f"{fig_id}.html"
        tex_file = ws.figures_dir / f"{fig_id}.tex"
        scene_file = ws.figures_dir / f"{fig_id}.scene.json"
        py_file = _resolve_figure_python_script(ws, fig_id)
        if not (pdf_file.is_file() or png_file.is_file() or html_file.is_file() or tex_file.is_file()):
            return state

        rec = _read_registry_record(ws, fig_id)
        reg_title = str(rec.get("title") or fig_id)
        reg_caption = str(rec.get("caption") or reg_title)
        reg_tpl_id = str(rec.get("template_id") or rec.get("reference_template_id") or "")
        reg_studio_kind = str(rec.get("studio_kind") or "").strip().lower()
        active_carrier, init_engine = _detect_active_carrier(
            ws, fig_id, rec, html_file=html_file, tex_file=tex_file, py_file=py_file
        )

        eff_ctx = color_ctx or resolve_effective_color_context(ws=ws, fig_id=fig_id, app_paths=app_paths, respect_env=False)
        ver_id = "v1"
        sdir = studio_root(ws, fig_id) / ver_id
        cdir = candidates_root(ws, fig_id) / ver_id
        sdir.mkdir(parents=True, exist_ok=True)
        cdir.mkdir(parents=True, exist_ok=True)

        if pdf_file.is_file():
            shutil.copy2(pdf_file, sdir / "picture.pdf")
            if not png_file.is_file():
                try:
                    with pymupdf.open(str(pdf_file)) as doc:
                        if len(doc) > 0:
                            doc[0].get_pixmap(dpi=220).save(str(sdir / "picture.png"))
                except Exception:
                    pass
        if png_file.is_file():
            shutil.copy2(png_file, sdir / "picture.png")
        if svg_file.is_file() and active_carrier != "html":
            shutil.copy2(svg_file, sdir / "picture.svg")
        if active_carrier == "html" and html_file.is_file():
            shutil.copy2(html_file, sdir / "picture.html")
            if scene_file.is_file():
                shutil.copy2(scene_file, sdir / "figure.scene.json")
        elif active_carrier == "tex" and tex_file.is_file():
            shutil.copy2(tex_file, sdir / "diagram.tex")
        elif active_carrier == "py" and py_file is not None and py_file.is_file():
            shutil.copy2(py_file, sdir / "plot.py")
        elif scene_file.is_file():
            shutil.copy2(scene_file, sdir / "figure.scene.json")
        _sync_artist_outputs_to_candidates(sdir, cdir)

        geom = check_pdf_geometry(sdir / "picture.pdf", expected_width_mm=contest_page_width(ws)) if (sdir / "picture.pdf").is_file() else {}
        if not reg_tpl_id:
            try:
                from core.figures.plan_contract import lookup_planned_template_id

                reg_tpl_id = lookup_planned_template_id(ws, fig_id)
            except Exception:
                reg_tpl_id = ""

        is_tikz = init_engine == "tikz"
        is_py = init_engine == "python"
        init_kind = (
            reg_studio_kind
            if reg_studio_kind in ("mechanism", "experiment", "first_figure")
            else ("mechanism" if (is_tikz or init_engine == "svg25d") else ("experiment" if is_py else "first_figure"))
        )
        cand = {
            "artist_id": ver_id,
            "artist_title": "版本 1（初始版本）",
            "emphasis": "initial",
            "template_id": reg_tpl_id,
            "ok": True,
            "score": 95.0,
            "mechanical_passed": bool(geom.get("ok", True)) if geom else True,
            "min_font_pt": float(geom.get("min_font_pt") or 0.0),
            "drawing_count": int(geom.get("drawing_count") or 0),
            "render_engine": init_engine,
            "pdf_path": (cdir / "figure.pdf").relative_to(ws.root).as_posix() if (cdir / "figure.pdf").is_file() else "",
            "png_path": (cdir / "figure.png").relative_to(ws.root).as_posix() if (cdir / "figure.png").is_file() else "",
            "html_path": (cdir / "figure.html").relative_to(ws.root).as_posix() if (cdir / "figure.html").is_file() else "",
            "scene_path": (cdir / "figure.scene.json").relative_to(ws.root).as_posix() if (cdir / "figure.scene.json").is_file() else "",
            "generated_at": utc_now_iso(),
        }
        state = {
            "schema_version": 2,
            "fig_id": fig_id,
            "kind": str(state.get("kind") or init_kind),
            "topic": str(state.get("topic") or reg_title),
            "section": str(state.get("section") or ""),
            "caption": str(state.get("caption") or reg_caption),
            "palette_id": eff_ctx.palette_id,
            "cmap_id": eff_ctx.cmap_id,
            "width_mm": float(geom.get("width_mm") or state.get("width_mm") or contest_page_width(ws)),
            "height_mm": float(geom.get("height_mm") or 0.0),
            "reference_template_id": str(state.get("reference_template_id") or reg_tpl_id),
            "selected_candidate": ver_id,
            "candidates": [cand],
            "updated_at": utc_now_iso(),
        }
        _save_studio_and_manifest(ws, fig_id, state)
        return state


def record_workbench_history_version(
    ws: WorkspacePaths,
    fig_id: str,
    *,
    title: str = "",
    palette_id: str = "",
    cmap_id: str = "",
    summary: str = "",
    app_paths: AppPaths | None = None,
) -> dict[str, Any]:
    """Append the newly saved Figure Workbench output to the figure's version history."""
    with _figure_state_lock(ws, fig_id):
        state = _load_studio_state(ws, fig_id)
        existing = [c for c in (state.get("candidates") or []) if isinstance(c, dict) and c.get("ok")]
        wb_count = sum(1 for c in existing if str(c.get("artist_id") or "").startswith("wb_")) + 1
        ver_id, _ = _next_history_id(existing, prefix="wb_", ws=ws, fig_id=fig_id)
        sdir = studio_root(ws, fig_id) / ver_id
        cdir = candidates_root(ws, fig_id) / ver_id
        sdir.mkdir(parents=True, exist_ok=True)
        cdir.mkdir(parents=True, exist_ok=True)

        pdf_file = ws.figures_dir / f"{fig_id}.pdf"
        png_file = ws.figures_dir / f"{fig_id}.png"
        svg_file = ws.figures_dir / f"{fig_id}.svg"
        html_file = ws.figures_dir / f"{fig_id}.html"
        tex_file = ws.figures_dir / f"{fig_id}.tex"
        scene_file = ws.figures_dir / f"{fig_id}.scene.json"
        py_file = _resolve_figure_python_script(ws, fig_id)

        rec = _read_registry_record(ws, fig_id)
        reg_studio_kind = str(rec.get("studio_kind") or "").strip().lower()
        active_carrier, wb_engine = _detect_active_carrier(
            ws, fig_id, rec, html_file=html_file, tex_file=tex_file, py_file=py_file
        )

        if pdf_file.is_file():
            shutil.copy2(pdf_file, sdir / "picture.pdf")
        if png_file.is_file():
            shutil.copy2(png_file, sdir / "picture.png")
        elif pdf_file.is_file():
            try:
                with pymupdf.open(str(pdf_file)) as doc:
                    if len(doc) > 0:
                        doc[0].get_pixmap(dpi=220).save(str(sdir / "picture.png"))
            except Exception:
                pass
        if svg_file.is_file() and active_carrier != "html":
            shutil.copy2(svg_file, sdir / "picture.svg")
        if active_carrier == "html" and html_file.is_file():
            shutil.copy2(html_file, sdir / "picture.html")
            if scene_file.is_file():
                shutil.copy2(scene_file, sdir / "figure.scene.json")
        elif active_carrier == "tex" and tex_file.is_file():
            shutil.copy2(tex_file, sdir / "diagram.tex")
        elif active_carrier == "py" and py_file is not None and py_file.is_file():
            shutil.copy2(py_file, sdir / "plot.py")
        elif scene_file.is_file():
            shutil.copy2(scene_file, sdir / "figure.scene.json")
        _sync_artist_outputs_to_candidates(sdir, cdir)

        if not ((cdir / "figure.pdf").is_file() or (cdir / "figure.png").is_file()):
            return state

        geom = check_pdf_geometry(sdir / "picture.pdf", expected_width_mm=contest_page_width(ws)) if (sdir / "picture.pdf").is_file() else {}
        is_tikz = wb_engine == "tikz"
        is_py = wb_engine == "python"
        wb_kind = (
            str(state.get("kind") or "").strip().lower()
            or (reg_studio_kind if reg_studio_kind in ("mechanism", "experiment", "first_figure") else "")
            or ("mechanism" if (is_tikz or wb_engine == "svg25d") else ("experiment" if is_py else "first_figure"))
        )
        label = f"工作台修改 #{wb_count}" + (f" · {summary[:14]}" if summary else "")
        cand = {
            "artist_id": ver_id,
            "artist_title": label,
            "emphasis": "workbench_edit",
            "palette_id": palette_id or str(state.get("palette_id") or ""),
            "ok": True,
            "score": 96.0,
            "mechanical_passed": bool(geom.get("ok", True)) if geom else True,
            "min_font_pt": float(geom.get("min_font_pt") or 0.0),
            "drawing_count": int(geom.get("drawing_count") or 0),
            "render_engine": wb_engine,
            "pdf_path": (cdir / "figure.pdf").relative_to(ws.root).as_posix() if (cdir / "figure.pdf").is_file() else "",
            "png_path": (cdir / "figure.png").relative_to(ws.root).as_posix() if (cdir / "figure.png").is_file() else "",
            "html_path": (cdir / "figure.html").relative_to(ws.root).as_posix() if (cdir / "figure.html").is_file() else "",
            "scene_path": (cdir / "figure.scene.json").relative_to(ws.root).as_posix() if (cdir / "figure.scene.json").is_file() else "",
            "generated_at": utc_now_iso(),
        }
        existing.append(cand)
        state.update(
            {
                "schema_version": 2,
                "fig_id": fig_id,
                "kind": wb_kind,
                "topic": title or str(state.get("topic") or fig_id),
                "palette_id": palette_id or str(state.get("palette_id") or ""),
                "cmap_id": cmap_id or str(state.get("cmap_id") or ""),
                "width_mm": float(geom.get("width_mm") or state.get("width_mm") or contest_page_width(ws)),
                "selected_candidate": ver_id,
                "candidates": existing,
                "updated_at": utc_now_iso(),
            }
        )
        _save_studio_and_manifest(ws, fig_id, state)
        return state
