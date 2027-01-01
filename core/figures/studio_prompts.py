"""Publication figure prompts, craft standards, and local X-Ray audit helpers (mechanism + single-figure regen)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from core.figures.color_context import EffectiveColorContext
from core.figures.palette_engine import derive_palette_tokens
from core.figures.policy import PT_PER_MM, PX_PER_MM

_PT_PER_MM = PT_PER_MM
_PX_PER_MM = PX_PER_MM
_SVG25D_GUIDE_PATH = Path(__file__).resolve().parent / "html_templates" / "svg25d_craft_guide.md"


def load_svg25d_craft_guide() -> str:
    """Load the bundled Flat-3D (2.5D isometric HTML+SVG+KaTeX) mechanism craft guide."""
    if _SVG25D_GUIDE_PATH.is_file():
        return _SVG25D_GUIDE_PATH.read_text(encoding="utf-8", errors="replace")
    return ""


@dataclass(frozen=True)
class ArtistRoleSpec:
    """Role descriptor assigned to one figure-drafting slot."""

    artist_id: str
    title: str
    emphasis: str
    guidance: str


DEFAULT_ARTIST_ROLES: tuple[ArtistRoleSpec, ...] = (
    ArtistRoleSpec(
        artist_id="artist_1",
        title="Python 物理机理精绘",
        emphasis="mechanism_python",
        guidance=(
            "Draw a publication-grade vector physical/geometric mechanism schematic using standalone Matplotlib "
            "(multi-layer geometry, cutaway/cross-section, vivid inward/outward flux arrows, clean whitespace+leader labels with zero white-box cutouts, NO bottom equation wall)."
        ),
    ),
    ArtistRoleSpec(
        artist_id="artist_2",
        title="XeLaTeX / TikZ 矢量机理图",
        emphasis="mechanism_tikz",
        guidance=(
            "Draw a razor-sharp XeLaTeX/TikZ vector mechanism schematic fusing multi-layer physical geometry, vivid flux arrows, "
            "crisp sans/Hei annotations, and inline TeX math (NO bulky bottom formula-wall box)."
        ),
    ),
)

PRINTPAGE_SCRIPT = r'''"""Local print, Chromium Live-DOM X-Ray (--geom-check + --norm-check), clay-draft check, and quality audit helper."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from core.figures.checker import scan_pdf_cjk_leakage, scan_pdf_stray_numbers
from core.figures.html_export import check_pdf_geometry, export_html_to_pdf
from core.figures.iso_kit import load_matching_iso_audit

_DRAFT_DOM_GEOM_CODES = frozenset(
    {
        "svg_primitive_out_of_viewbox",
        "dom_edge_clipping",
        "dom_text_overflow",
        "declarative_alignment_drift",
        "aspect_ratio_too_tall",
        "dom_audit_failed",
    }
)


def main() -> int:
    raw_args = sys.argv[1:]
    flag_draft = "--draft" in raw_args
    flag_no_vision = "--no-vision" in raw_args
    flag_force_vision = "--vision" in raw_args
    pos_args = [a for a in raw_args if not a.startswith("--")]
    html_arg = pos_args[0] if pos_args else "picture.html"
    html_path = Path(html_arg).resolve()
    if not html_path.is_file():
        print(f"STATUS: ERROR\nERROR: File not found: {html_path}")
        return 2

    raw_html = html_path.read_text(encoding="utf-8", errors="replace")
    is_draft_html = 'class="fig draft-clay"' in raw_html
    is_draft = flag_draft or html_path.stem.lower().startswith("draft")

    cfg_path = html_path.parent / "printpage_cfg.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
    width_mm = float(cfg.get("width_mm") or 160.0)
    palette = str(cfg.get("palette_id") or "")
    custom_colors = cfg.get("custom_colors") or None
    alpha_pct = float(cfg.get("alpha_pct") or 0.0)
    cmap_id = str(cfg.get("cmap_id") or "") or None
    custom_cmap_stops = cfg.get("custom_cmap_stops") or None
    config_dir = Path(cfg["config_dir"]) if cfg.get("config_dir") else None
    max_aspect = float(cfg.get("max_aspect_ratio") or 1.08)
    min_drawings = int(cfg.get("min_drawings") or 16)
    max_blank_bottom = float(cfg.get("max_blank_bottom_ratio") or 0.22)
    pdf_path = html_path.with_suffix(".pdf")
    png_path = html_path.with_suffix(".png")

    exp = export_html_to_pdf(
        html_path,
        pdf_path,
        width_mm=width_mm,
        height_mm=None,
        palette=palette,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        config_dir=config_dir,
        out_png=png_path,
        dpi=180 if is_draft else 220,
        preserve_html_height=True,
        run_dom_audit=True,
        max_aspect_ratio=max_aspect,
        diagram_role_order=True,
    )
    if not exp.ok or not pdf_path.is_file():
        print(f"STATUS: FAILED\nEXPORT_ERROR: {exp.error}")
        for issue in exp.geometry_issues:
            print(f"ISSUE: {json.dumps(issue, ensure_ascii=False)}")
        return 1

    geom = check_pdf_geometry(pdf_path, expected_width_mm=width_mm)
    dom_audit = exp.dom_audit or {}
    iso_issues = load_matching_iso_audit(html_path)

    if is_draft:
        dom_geom_issues = [
            i for i in (dom_audit.get("issues") or [])
            if str(i.get("code") or "") in _DRAFT_DOM_GEOM_CODES
        ]
        all_issues = list(iso_issues) + dom_geom_issues
        blocking = [i for i in all_issues if i.get("severity", "major") != "info"]
        advisories = [i for i in all_issues if i.get("severity", "major") == "info"]

        vision_notes: list[str] = []
        want_draft_vision = (
            not blocking
            and not flag_no_vision
            and (flag_force_vision or bool(cfg.get("draft_vision_assist")))
            and os.environ.get("VISION_DISABLE", "").strip().lower() not in ("1", "true", "yes")
            and png_path.is_file()
        )
        if want_draft_vision:
            try:
                from core.contracts.app_paths import AppPaths
                from core.figures.vision_client import review_mechanism_draft_with_vision
                from core.workspace.paths import WorkspacePaths

                app_paths = AppPaths(root=Path(cfg["app_root"])) if cfg.get("app_root") else AppPaths.default()
                ws = WorkspacePaths(Path(cfg["ws_root"])) if cfg.get("ws_root") else None
                ctx_file = html_path.parent / "paper" / "context.md"
                ctx_txt = ctx_file.read_text(encoding="utf-8", errors="replace")[:1800] if ctx_file.is_file() else ""
                v_code, v_issues = review_mechanism_draft_with_vision(
                    png_path,
                    topic=str(cfg.get("topic") or ""),
                    paper_excerpt=ctx_txt,
                    width_mm=width_mm,
                    app_paths=app_paths,
                    ws=ws,
                )
                if v_code == 1:
                    for vi in v_issues:
                        if str(vi.get("severity") or "major") != "info":
                            loc = f" @ {vi.get('location')}" if vi.get("location") else ""
                            hint = f" (Fix: {vi.get('fix_hint')})" if vi.get("fix_hint") else ""
                            blocking.append(
                                {
                                    "code": f"draft_vision:{vi.get('code')}",
                                    "severity": str(vi.get("severity") or "major"),
                                    "description": f"{vi.get('description')}{loc}{hint}",
                                }
                            )
                elif v_code == 0:
                    vision_notes.append("DRAFT_VISION: PASS (clay geometry, alignment, occlusion, and arrows verified)")
            except Exception as exc:
                vision_notes.append(f"DRAFT_VISION: SKIPPED ({type(exc).__name__})")

        status = "PASS" if not blocking else "NEEDS_FIX"
        print("MODE: DRAFT_CLAY")
        print(f"STATUS: {status}")
        print(
            f"PAGE: {geom.get('width_pt')}x{geom.get('height_pt')} pt "
            f"({geom.get('width_mm')}x{geom.get('height_mm')} mm), vector_drawings={int(geom.get('drawing_count') or 0)}"
        )
        print(f"FILES: pdf={pdf_path.name}, png={png_path.name}")
        for vn in vision_notes:
            print(vn)
        for b in blocking[:10]:
            print(f"ERROR [{b.get('code')}]: {b.get('description')}")
        for a in advisories[:6]:
            print(f"WARN [{a.get('code')}]: {a.get('description')}")
        if status == "PASS":
            print("NEXT: Inspect draft.png (geometry/occlusion/anchors) -> then run 'python build_svg.py' and 'python printpage.py picture.html'.")
        else:
            print("NEXT: Fix 3D coordinates/anchors/supports in build_svg.py and re-run 'python build_svg.py --draft' + 'python printpage.py draft.html --draft'.")
        return 0

    ref_file = html_path.parent / "paper" / "ref_numbers.txt"
    ref_texts = [ref_file.read_text(encoding="utf-8", errors="replace")] if ref_file.is_file() else []
    strays = scan_pdf_stray_numbers(pdf_path, ref_texts) if ref_texts else []

    all_issues = list(geom.get("issues") or []) + list(dom_audit.get("issues") or []) + list(iso_issues)
    if str(cfg.get("lang") or "zh").strip().lower().startswith("en"):
        cjk_hits = scan_pdf_cjk_leakage(pdf_path)
        if cjk_hits:
            all_issues.insert(
                0,
                {
                    "code": "cjk_in_en_figure",
                    "severity": "blocker",
                    "description": (
                        f"English-contest figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                        "Translate ALL labels, panel headers, legends, and annotations into 100% academic English."
                    ),
                },
            )
    if is_draft_html:
        all_issues.insert(
            0,
            {
                "code": "draft_mode_left_on",
                "severity": "blocker",
                "description": (
                    f"{html_path.name} was rendered in clay draft mode (class='fig draft-clay'); "
                    "re-run 'python build_svg.py' WITHOUT --draft to produce the final colored & labeled figure."
                ),
            },
        )
    blocking = [i for i in all_issues if i.get("severity", "major") != "info"]
    advisories = [i for i in all_issues if i.get("severity", "major") == "info"]
    drawings = int(geom.get("drawing_count") or 0)
    blank_bottom = float(geom.get("blank_bottom_ratio") or 0.0)
    fill_w = float(geom.get("fill_width_ratio") or 0.0)
    fill_h = float(geom.get("fill_height_ratio") or 0.0)
    rec_h = float(geom.get("recommended_height_mm") or geom.get("height_mm") or 104.0)

    extra_warns: list[str] = []
    if drawings < min_drawings:
        extra_warns.append(
            f"[low_graphic_richness] Only {drawings} vector paths (<{min_drawings}). "
            "Pair summary boxes with clean vector icons from ICONS_GUIDE.md or concise inline <svg> micro-diagrams."
        )
    if blank_bottom > max_blank_bottom:
        extra_warns.append(
            f"[excess_bottom_whitespace] Bottom {blank_bottom * 100:.1f}% of the canvas is empty (limit {max_blank_bottom * 100:.0f}%). "
            f"Tighten layout height to ~{rec_h:.1f}mm or balance proportions cleanly."
        )
    if fill_w < 0.84:
        extra_warns.append(
            f"[narrow_content] Content spans only {fill_w * 100:.1f}% of page width; balance horizontal layout."
        )
    if strays:
        extra_warns.append(
            f"[stray_numbers] Numbers not verified in paper/results context: {', '.join(strays[:8])}"
        )

    status = "PASS" if (not blocking and drawings >= min_drawings and blank_bottom <= max_blank_bottom) else "NEEDS_FIX"
    print(f"STATUS: {status}")
    print(
        f"PAGE: {geom.get('width_pt')}x{geom.get('height_pt')} pt "
        f"({geom.get('width_mm')}x{geom.get('height_mm')} mm), pages={geom.get('page_count', 1)}, "
        f"aspect={dom_audit.get('aspect_ratio', round(float(geom.get('height_mm') or 0) / max(1.0, width_mm), 2))}"
    )
    print(
        f"COVERAGE: width={fill_w * 100:.1f}%, height={fill_h * 100:.1f}%, "
        f"blank_bottom={blank_bottom * 100:.1f}%, recommended_height_mm={rec_h:.1f}"
    )
    print(
        f"METRICS: pdf_min_font_pt={geom.get('min_font_pt')}, "
        f"dom_min_html_pt={dom_audit.get('min_html_font_pt', 0)}, "
        f"dom_min_svg_pt={dom_audit.get('min_svg_font_pt', 0)}, "
        f"min_stroke_pt={geom.get('min_stroke_pt')}, vector_drawings={drawings}"
    )
    print(f"FILES: pdf={pdf_path.name}, png={png_path.name}")
    for b in blocking[:10]:
        print(f"ERROR [{b.get('code')}]: {b.get('description')}")
    for a in advisories[:6]:
        print(f"WARN [{a.get('code')}]: {a.get('description')}")
    for w in extra_warns:
        print(f"ADVICE: {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

PRINTPLOT_SCRIPT = r'''"""Local Python experiment-plot runner and publication X-Ray audit helper."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pymupdf

from core.figures.checker import scan_pdf_cjk_leakage, scan_pdf_stray_numbers, scan_script_for_hardcoded_arrays
from core.figures.html_export import check_pdf_geometry
from lib.visualization.quality import inspect_png


def main() -> int:
    script_arg = sys.argv[1] if len(sys.argv) > 1 else "plot.py"
    script_path = Path(script_arg).resolve()
    if not script_path.is_file():
        print(f"STATUS: ERROR\nERROR: Script not found: {script_path}")
        return 2

    cfg_path = script_path.parent / "printpage_cfg.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
    width_mm = float(cfg.get("width_mm") or 160.0)
    pdf_path = script_path.parent / "picture.pdf"
    png_path = script_path.parent / "picture.png"

    _secret_exact = {
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_API_KEY",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "DEEPSEEK_API_KEY",
        "ZCODE_API_KEY",
        "VISION_API_KEY",
        "VISION_SECONDARY_API_KEY",
        "AMINER_API_KEY",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "GITHUB_TOKEN",
        "GH_TOKEN",
    }
    _secret_suffixes = ("_API_KEY", "_AUTH_TOKEN", "_ACCESS_TOKEN", "_SECRET_KEY", "_SECRET", "_TOKEN")
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() not in _secret_exact and not k.upper().endswith(_secret_suffixes)
    }
    env["PYTHONUTF8"] = "1"
    env["MPLBACKEND"] = "Agg"
    env["NMA_FIG_OUT_PDF"] = str(pdf_path)
    env["NMA_FIG_OUT_PNG"] = str(png_path)
    env["NMA_FIG_OUT_SVG"] = str(script_path.parent / "picture.svg")
    if cfg.get("work_dir"):
        env["NMA_WORK_DIR"] = str(cfg["work_dir"])
    if cfg.get("repo_root"):
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = os.pathsep.join([str(cfg["repo_root"]), existing_pp]) if existing_pp else str(cfg["repo_root"])
    if cfg.get("config_dir"):
        env["NMA_CONFIG_DIR"] = str(cfg["config_dir"])
    if cfg.get("palette_id"):
        env["NMA_FIG_PALETTE"] = str(cfg["palette_id"])
    if cfg.get("custom_colors"):
        env["NMA_FIG_CUSTOM_COLORS"] = json.dumps(cfg["custom_colors"])
    env["NMA_FIG_PALETTE_ALPHA"] = str(cfg.get("alpha_pct") or 0.0)
    if cfg.get("cmap_id"):
        env["NMA_FIG_CMAP"] = str(cfg["cmap_id"])
    if cfg.get("custom_cmap_stops"):
        env["NMA_FIG_CUSTOM_CMAP_STOPS"] = json.dumps(cfg["custom_cmap_stops"])

    proc = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(script_path.parent),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
        check=False,
    )
    if proc.returncode != 0:
        print("STATUS: FAILED")
        print("SCRIPT_ERROR:", (proc.stderr or proc.stdout or "")[-1200:])
        return 1

    if not pdf_path.is_file():
        pdfs = sorted(script_path.parent.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
        if pdfs:
            if pdfs[0].resolve() != pdf_path.resolve():
                shutil.copy2(pdfs[0], pdf_path)
            else:
                pdf_path = pdfs[0]
    if not pdf_path.is_file():
        print("STATUS: FAILED\nERROR: Script completed without writing picture.pdf")
        return 1

    with pymupdf.open(str(pdf_path)) as doc:
        doc[0].get_pixmap(dpi=220).save(str(png_path))

    geom = check_pdf_geometry(pdf_path, expected_width_mm=width_mm)
    is_mech = str(cfg.get("kind") or "").strip().lower() == "mechanism"
    ast_issues = [] if is_mech else scan_script_for_hardcoded_arrays(script_path)
    png_errs, png_warns = inspect_png(
        png_path,
        settings={"quality": {"minimum_width_px": 360, "minimum_height_px": 160, "maximum_dark_border_ratio": 0.35}},
        figure_id="picture",
    )
    ref_file = script_path.parent / "paper" / "ref_numbers.txt"
    ref_texts = [ref_file.read_text(encoding="utf-8", errors="replace")] if ref_file.is_file() else []
    strays = scan_pdf_stray_numbers(pdf_path, ref_texts) if ref_texts else []

    issues = list(geom.get("issues") or []) + list(ast_issues)
    if str(cfg.get("lang") or "zh").strip().lower().startswith("en"):
        cjk_hits = scan_pdf_cjk_leakage(pdf_path)
        if cjk_hits:
            issues.insert(
                0,
                {
                    "code": "cjk_in_en_figure",
                    "severity": "blocker",
                    "description": (
                        f"English-contest figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                        "Rewrite ALL text labels, axes, legends, and annotations in 100% academic English."
                    ),
                },
            )
    for err in png_errs:
        issues.append({"code": "bitmap_error", "severity": "major", "description": str(err)})
    for warn in png_warns:
        issues.append({"code": "bitmap_warn", "severity": "info", "description": str(warn)})
    blocking = [i for i in issues if i.get("severity", "major") != "info"]
    status = "PASS" if not blocking else "NEEDS_FIX"
    print(f"STATUS: {status}")
    print(
        f"PAGE: {geom.get('width_pt')}x{geom.get('height_pt')} pt "
        f"({geom.get('width_mm')}x{geom.get('height_mm')} mm), min_font_pt={geom.get('min_font_pt')}"
    )
    print(f"FILES: pdf={pdf_path.name}, png={png_path.name}")
    for b in blocking[:10]:
        print(f"ERROR [{b.get('code')}]: {b.get('description')}")
    for w in [i for i in issues if i.get("severity") == "info"][:6]:
        print(f"WARN [{w.get('code')}]: {w.get('description')}")
    if strays:
        print(f"ADVICE: [stray_numbers] Verify against paper/results: {', '.join(strays[:8])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

PRINTTIKZ_SCRIPT = r'''"""Local XeLaTeX/TikZ vector mechanism compiler and geometry audit helper."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from core.figures.checker import scan_pdf_cjk_leakage
from core.figures.tikz_engine import export_tikz_to_pdf


def main() -> int:
    tex_arg = sys.argv[1] if len(sys.argv) > 1 else "diagram.tex"
    tex_path = Path(tex_arg).resolve()
    if not tex_path.is_file():
        print(f"STATUS: ERROR\nERROR: TikZ file not found: {tex_path}")
        return 2
    cfg_path = tex_path.parent / "printpage_cfg.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
    width_mm = float(cfg.get("width_mm") or 160.0)
    pdf_path = tex_path.parent / "picture.pdf"
    png_path = tex_path.parent / "picture.png"
    res = export_tikz_to_pdf(
        tex_path,
        pdf_path,
        width_mm=width_mm,
        lang=str(cfg.get("lang") or "zh"),
        palette=str(cfg.get("palette_id") or "") or None,
        custom_colors=cfg.get("custom_colors") or None,
        alpha_pct=float(cfg.get("alpha_pct") or 0.0),
        cmap_id=str(cfg.get("cmap_id") or "") or None,
        custom_cmap_stops=cfg.get("custom_cmap_stops") or None,
        config_dir=Path(cfg["config_dir"]) if cfg.get("config_dir") else None,
        out_png=png_path,
        dpi=220,
    )
    if not res.ok:
        print("STATUS: FAILED")
        print(f"TIKZ_ERROR: {res.error}")
        if res.log_tail:
            print("LOG_TAIL:", res.log_tail[-600:])
        return 1
    blocking = [i for i in res.geometry_issues if i.get("severity", "major") != "info"]
    if str(cfg.get("lang") or "zh").strip().lower().startswith("en"):
        cjk_hits = scan_pdf_cjk_leakage(pdf_path)
        if cjk_hits:
            blocking.insert(
                0,
                {
                    "code": "cjk_in_en_figure",
                    "severity": "blocker",
                    "description": (
                        f"English-contest TikZ figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                        "Replace ALL Chinese text with 100% academic English."
                    ),
                },
            )
    status = "PASS" if not blocking else "NEEDS_FIX"
    print(f"STATUS: {status}")
    print(f"PAGE: {res.width_mm:.1f}x{res.height_mm:.1f} mm, min_font_pt={res.min_font_pt:.1f}")
    print(f"FILES: pdf={pdf_path.name}, png={png_path.name}")
    for b in blocking[:8]:
        print(f"ERROR [{b.get('code')}]: {b.get('description')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _format_language_lock_block(lang: str = "zh") -> str:
    """Format an explicit contest-language lock directive for figure prompts."""
    if str(lang or "zh").strip().lower().startswith("en"):
        return (
            "## MANDATORY OUTPUT LANGUAGE LOCK: ENGLISH ONLY (ZERO CHINESE CHARACTERS!)\n"
            "- This workspace is an **English-language contest paper** (`lang='en'`).\n"
            "- **100% of visible text inside the figure** — panel headers `(a)`, `(b)`, `(c)`, component callouts, "
            "axis titles, tick labels, dimension/parameter annotations, legend entries, and `caption.tex` — **MUST be "
            "written in concise, idiomatic academic English**.\n"
            "- **STRICTLY ZERO Chinese / CJK characters (`\\u4e00-\\u9fff`) anywhere in the rendered PDF or `caption.tex`!** "
            "Any Chinese character triggers an immediate HARD-FAIL (`cjk_in_en_figure`).\n"
            "- Use crisp Latin sans/serif fonts (`DejaVu Sans`, `Arial`, `Helvetica`, `Inter`) with standard LaTeX/KaTeX math.\n\n"
        )
    return (
        "## Output Language Standard: Chinese Academic Paper (`lang='zh'`)\n"
        "- Write visible figure annotations, panel titles, legend entries, and `caption.tex` in crisp, concise Chinese "
        "academic terminology paired with standard mathematical symbols and SI units.\n\n"
    )


def _format_color_block(color_ctx: EffectiveColorContext, *, diagram_role_order: bool = False) -> str:
    if diagram_role_order:
        eff_tokens = derive_palette_tokens(
            color_ctx.palette_id,
            cmap_id=color_ctx.cmap_id,
            custom_colors=list(color_ctx.raw_colors) or None,
            custom_stops=list(color_ctx.cmap_stops) or None,
            alpha_pct=color_ctx.alpha_pct,
            config_dir=color_ctx.config_dir,
            diagram_role_order=True,
        )
        slots = list(eff_tokens.get("slots") or [])
        cv = eff_tokens.get("css_vars") or {}
    else:
        slots = list(color_ctx.tokens.get("slots") or [])
        cv = color_ctx.tokens.get("css_vars") or {}
    slot_lines = [
        f"  slot-{idx}: var(--c{idx})={sl['solid']}, var(--c{idx}-light)={cv.get(f'--c{idx}-light', sl['tint'])}, "
        f"var(--c{idx}-mid)={cv.get(f'--c{idx}-mid', sl['solid'])}, var(--c{idx}-dark)={cv.get(f'--c{idx}-dark', sl['ink'])}, "
        f"var(--c{idx}-soft)={sl['soft']}, var(--c{idx}-ink)={sl['ink']}"
        for idx, sl in enumerate(slots[:6], start=1)
    ]
    cmap_stops = ", ".join(color_ctx.cmap_stops[:8])
    return (
        f"Active scientific palette: '{color_ctx.palette_name}' (id={color_ctx.palette_id}, alpha={color_ctx.alpha_pct:g}%)\n"
        "ALWAYS style colors with CSS custom properties + hex fallbacks so the figure stays live-recolorable:\n"
        + "\n".join(slot_lines)
        + f"\nActive continuous/diverging colormap: '{color_ctx.cmap_name}' (id={color_ctx.cmap_id}, kind={color_ctx.cmap_kind})\n"
        f"  Stops: [{cmap_stops}]\n"
        "  CSS vars available: var(--cmap-1)..var(--cmap-8), var(--cmap-grad), var(--cmap-grad-v).\n"
    )


def _format_data_publication_redlines(*, is_regenerate: bool = False) -> str:
    """Format strict top-journal Matplotlib publication rules (clean white ground, zero internal titles/KPI pills)."""
    decard = (
        "7. **De-Cardification Cleanup (Mandatory on Regenerate)**: If `current_before.png` or `base_draft.py` contains "
        "rounded dashboard cards, colored KPI pills, heavy tinted panel backgrounds, shaded summary banners, or big internal "
        "titles, STRIP ALL of them completely! Rebuild the exact same verified data as a razor-sharp, pure-white-ground "
        "journal Matplotlib figure (1-panel or clean aligned multi-panel).\n"
        if is_regenerate
        else ""
    )
    return (
        "## Strict Top-Journal Data Figure Publication Redlines (MANDATORY)\n"
        "1. **ZERO Figure-Internal Main Title or Subtitle**: NEVER call `plt.title()` on a single-panel figure, and NEVER call "
        "`fig.suptitle()` on a multi-panel figure! The full figure title and narrative belong exclusively in LaTeX `\\caption{}`.\n"
        "2. **Panel Labels ONLY on Multi-Panel Figures**: For multi-panel layouts (`nrows * ncols > 1`), use ONLY clean left-aligned "
        "bold panel headers `ax.set_title('(a) ...', loc='left', fontweight='bold', fontsize=9.5)`. For single-panel plots, leave "
        "the top edge completely clean.\n"
        "3. **Minimize In-Figure Text (Conclusions Belong in Paper Prose)**: STRICTLY FORBID colored rounded KPI pills, bordered "
        "multi-line conclusion boxes, dashboard metric cards, or explanatory paragraphs inside the axes. Keep at most 2 ultra-concise "
        "single-line annotations per panel in dark neutral ink (`#1E293B`), with zero colored pill backgrounds.\n"
        "4. **Pure White Ground & Crisp Axes**: Pure `#FFFFFF` figure/axes facecolor, thin dark spines (`0.75-0.85pt`), top/right "
        "spines removed via `declutter_axes(ax)`, horizontal category ticks (transpose bars when labels are long), subtle background "
        "grid (`alpha <= 0.30`), explicit `zorder`, and a single clean frameless/minimal legend (`frameon=False`, shared across panels "
        "via `consolidate_shared_legends` whenever series repeat).\n"
        "5. **Vivid High-Contrast Academic Color & Physical-Quantity Separation**: Use 2-4 crisp, distinct high-contrast colors from `get_palette('auto')`. "
        "NEVER wash out primary bars, Gantt intervals, or curves with heavy white blending (`lighten_hex` <= 0.18 or pure primary color); "
        "reserve pale tints and low alpha (`<= 0.25`) strictly for confidence bands and background zones. "
        "When subplots encode DIFFERENT physical quantities (e.g., Temperature $T$ vs Moisture $C$), NEVER reuse the same colormap for both — "
        "pair warm (`inferno`/`ylorrd`) for thermal/temperature with cool (`parula`/`mako`/`viridis`) for moisture/concentration. "
        "When multiple panels encode the SAME physical quantity & scale, deduplicate redundant colorbars into ONE shared colorbar (`shared_colorbar`).\n"
        "6. **Zero Line-Over-Text, Zero White-Box Cutouts & Publication Math Hygiene**: `printplot.py` HARD-FAILS on `line_through_text`, "
        "`opaque_label_patch`, `text_overlap`, and `text_crowding`. Place callouts cleanly into open whitespace with thin leader lines via "
        "`add_clean_callout(ax, text, xy, xytext, mode='leader')` (transparent text, NO white rectangle box!). STRICTLY FORBID slapping "
        "borderless opaque white `bbox` rectangles over curves, rays, or shaded regions; for tiny 1–4 char inline symbols (`$\\theta$`, `$r$`) "
        "that must touch a stroke, use contour-tight `add_clean_callout(..., mode='outline')` (`patheffects.withStroke`). Use proper LaTeX math "
        "(`$C^*$`, `$h_m$`, `$t^*$` — keep long multi-term equations in paper prose/caption, NEVER crammed into the plot), and for sensitivity/"
        "tornado figures use `tornado_sensitivity()`.\n"
        "7. **Multi-Panel Grid Symmetry & In-Axis Headroom (ANY Layout: 1×2, 1×3, 2×2, 2×3, 3×2, Mixed GridSpec)**: Keep equal-span sibling "
        "panels strictly uniform in rendered width/height! NEVER hang unclipped free annotations (`clip_on=False`) or per-subplot outside "
        "legends off one panel's outer margin (which bloats `bbox_inches='tight'` and warps the shared grid). When a line/bar/scatter panel "
        "is dense, call `reserve_headroom(ax, top=0.18)` to open clean IN-AXIS breathing space (NEVER call `reserve_headroom` on full-bleed "
        "`contourf`/`pcolormesh`/`imshow` heatmaps or phase fields — keep continuous fields flush to the axes frame with zero white top strip!); "
        "consolidate shared legends/colorbars into unified figure-level top/bottom/side strips (`consolidate_shared_legends`, `shared_colorbar`).\n"
        f"{decard}\n"
    )


def _format_user_regen_directives(
    user_instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
) -> str:
    """Format explicit user regeneration requirements and pinned region annotations with top priority."""
    instr = str(user_instruction or "").strip()
    reg_lines: list[str] = []
    for rg in regions or ():
        if not isinstance(rg, dict):
            continue
        note = str(rg.get("note") or "").strip() or str(rg.get("text") or "").strip()
        if not note:
            continue
        label = str(rg.get("region_label") or rg.get("regionLabel") or "指定区域").strip()
        x = rg.get("x")
        y = rg.get("y")
        w = rg.get("width")
        h = rg.get("height")
        coord = ""
        if (
            isinstance(x, (int, float))
            and not isinstance(x, bool)
            and isinstance(y, (int, float))
            and not isinstance(y, bool)
        ):
            if (
                isinstance(w, (int, float))
                and not isinstance(w, bool)
                and isinstance(h, (int, float))
                and not isinstance(h, bool)
                and w > 0
                and h > 0
            ):
                coord = f" [框选 x={x:.0f}%..{x + w:.0f}%, y={y:.0f}%..{y + h:.0f}%]"
            else:
                coord = f" [定点 x={x:.0f}%, y={y:.0f}%]"
        reg_lines.append(f"  {len(reg_lines) + 1}. 📍 {label}{coord}: {note}")

    if not instr and not reg_lines:
        return ""
    parts = ["## 用户指定的重新生成要求（最高优先级，必须逐条满足）"]
    if instr:
        parts.append(f"- 用户说明：{instr}")
    if reg_lines:
        parts.append("- 图片定点/框选标注：\n" + "\n".join(reg_lines))
    parts.append(
        "- 请在保留当前图件真实内容与版面尺寸的前提下，**优先完整落实上述用户要求**，并在修改后对照 `picture.png` 逐条核验。"
    )
    return "\n".join(parts) + "\n\n"


def build_mechanism_python_prompt(
    *,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    has_chart_template_ref: bool = False,
    matched_chart_recipe: dict[str, Any] | None = None,
    supports_vision: bool = True,
    repair_feedback: str = "",
    lang: str = "zh",
) -> str:
    """Build a dedicated publication-grade Matplotlib physical/geometric mechanism schematic prompt."""
    is_en = str(lang or "zh").strip().lower().startswith("en")
    lang_block = _format_language_lock_block(lang)
    width_pt = width_mm * _PT_PER_MM
    w_in = round(max(4.5, width_mm / 25.4), 2)
    h_in = round(w_in * 0.54, 2)
    repair_block = f"\n## Errors to Fix Strictly\n{repair_feedback}\n" if repair_feedback else ""
    inspect_step = (
        "5. Open `picture.png` with Read and inspect EVERY geometric contour, arrow direction, leader line, and label for zero collisions or sign mismatches.\n"
        if supports_vision
        else "5. Check `printplot.py` output carefully for font size >= 8.2pt and zero `line_through_text` / `text_overlap` / `text_crowding` errors.\n"
    )
    ref_block = ""
    if matched_chart_recipe:
        ref_line = (
            "- **OPTIONAL COMPOSITE / CUTAWAY REFERENCE (`chart_template_ref.py`)**: You may inspect `chart_template_ref.py` "
            "for multi-panel cutaway or inset-plot layout techniques — treat it strictly as OPTIONAL visual craft inspiration and "
            "**NEVER simplify or drop THIS paper's real engineering/physical sub-parts to imitate a simpler generic schematic**.\n"
            if has_chart_template_ref
            else "- Build a rich multi-panel publication-grade vector physical schematic tailored to THIS paper's exact domain geometry.\n"
        )
        ref_block = (
            "\n## Optional Physical Mechanism Reference\n"
            f"- Reference: `{matched_chart_recipe.get('id')}` — {matched_chart_recipe.get('name') or ''}\n"
            f"{ref_line}"
        )
    sym_example = (
        "`Axis of symmetry: $\\partial T/\\partial r = \\partial C/\\partial r = 0$`"
        if is_en
        else "`中心对称: $\\partial T/\\partial r = \\partial C/\\partial r = 0$`"
    )
    font_hint = "clean Latin sans/serif fonts >= 8.5pt" if is_en else "clean sans/serif CJK fonts >= 8.5pt"
    tier3_example = (
        "`Atmospheric transmittance $\\eta_{\\mathrm{at}}(d_{HR})$`"
        if is_en
        else "`大气透射 $\\eta_{\\mathrm{at}}(d_{HR})$`"
    )
    caption_no_num = "no 'Fig. X'" if is_en else "no '图 X'"

    return (
        "You are a mathematical physics illustrator drawing ONE publication-grade vector physical/geometric mechanism "
        "schematic in standalone Matplotlib (`plot.py`, Nature / ASME / SIAM caliber).\n\n"
        f"{lang_block}"
        "## Visual Excellence Standards (Rich Multi-Layer Physical Geometry, ZERO Formula-Wall Boxes!)\n"
        "1. **Rich Physical/Scene Geometry Composition (85%+ Canvas Dedicated to Concrete Geometry — STRICTLY FORBID Flowchart Card Chains!)**:\n"
        "   - **NEVER draw a mechanism figure as 3–5 side-by-side rounded text/formula cards connected by arrows (`(1) -> (2) -> (3) -> (4)` is a flowchart, NOT a physical/geometric mechanism!)**.\n"
        "   - Arrange the geometry freely to best fit the problem (e.g., 2-panel side-by-side, top/bottom, or central cutaway with callout sub-views — NO fixed left/right placement rule!), "
        "ensuring the figure ALWAYS contains BOTH: (i) **concrete physical / geometric / scene cross-section** (for physics/PDE: axial cutaway, dimensions "
        "`L`, `R_0`, symmetry axis, convective/flux arrows; for hazard/environmental/insurance-risk coupling: concrete scene cross-section with storm clouds, "
        "rainfall/surge waves, levee/barrier, exposed building/asset geometry, and directional forcing arrows) AND (ii) **zoomed 2D/3D local cutaway, geometric constraint, or physical subsystem schematic** "
        "(concentric annular shells & inward/outward flux arrows, zoomed pole–air-gap–coil cutaway, upper/lower stops & feasible-domain geometry bar, or signal-coupling / gauge / multi-channel array schematic in contrasting vivid colors from `get_palette('auto')`). "
        "**Do NOT bolt a generic numeric x-y data-chart plot (such as a scatter/line graph with numeric axes) onto a geometric mechanism figure** unless the user explicitly asks for a quantitative response curve — keep every sub-panel strictly geometric/physical!\n"
        "   - Leave pure `#FFFFFF` background, NO outer figure title/number ('图 X'/'Fig. X'), NO `fig.suptitle()`, and NO heavy outer frame.\n"
        "2. **STRICTLY FORBID Bulky Equation Walls ANYWHERE (Bottom OR Side, Boxed OR Unboxed!)**:\n"
        "   - NEVER put a multi-row equation box at the bottom OR a >=3-line stacked formula column/bullet list on the left/right eating 25–35% of the figure!\n"
        "   - Instead, fill secondary panels with concrete complementary physical geometry (2D zoomed cross-sections, geometric constraint/feasible-domain schematics, control/array topology), place short 1-line governing/boundary expressions directly beside their physical arrows or boundaries (e.g., "
        "`$h(T_\\infty - T_s)$`, `$h_m(C_s - C_\\infty)$`, `$-k\\partial T/\\partial r$`, `$-D\\partial C/\\partial r$`), a concise "
        f"1-line symmetry note under the cross-section ({sym_example}), and a crisp "
        "single-row bottom legend key for the arrow types.\n"
        "3. **Strict Sign, Closed-Loop & Direction Consistency**:\n"
        "   - Coordinate positive direction (`r`, `\\xi`, `z`), inward vs outward heat/mass/force arrows, action-reaction force pairs (`+F / -F`), and boundary formulas MUST "
        "match the exact sign conventions in `paper/context.md` (`MODEL_DESIGN.md` / `DERIVATION_LEDGER.md`)!\n"
        "   - Closed magnetic-flux / circulation loops MUST circulate continuously in one consistent sense across BOTH the main view and any zoomed inset (e.g., if the main loop goes DOWN through the right air gap, the zoomed inset of that right gap MUST also point DOWN, NEVER opposing the main loop!).\n"
        "4. **Zero Line-Through-Text, Zero White-Box Cutouts & Crisp Typography**:\n"
        f"   - Use `core.figures.plot_utils` (`get_palette('auto')`, `add_clean_callout`, `reserve_headroom`, `save_academic_figure`), {font_hint}.\n"
        "   - **3-Tier Clean Labeling (NEVER punch white rectangular holes through rays, beams, or geometry!)**:\n"
        "     * Tier 1 (Preferred, ~90% of labels): place transparent text cleanly in open whitespace lanes with thin `0.7pt` leader lines (`add_clean_callout(ax, text, xy, xytext, mode='leader')`).\n"
        "     * Tier 2 (Tiny 1–4 char symbols like `$\\theta$`, `$r$`, `$n$`, `$d_{HR}$` only when unavoidable on a line): use contour-tight text outline `add_clean_callout(..., mode='outline')` (`patheffects.withStroke(linewidth=2.6, foreground='white')`) — NEVER a rectangular white `bbox` block!\n"
        f"     * Tier 3 (Long empirical equations / multi-term polynomials): NEVER cram long formulas onto the diagram; label only the concise physical name + symbol (e.g., {tier3_example}) and leave the full equation to paper prose/caption.\n"
        "   - In multi-panel layouts (any 1×2, 2×2, 2×3, 3×2, etc.), lock equal-span panels symmetrically and keep callouts inside each panel's clean headroom (`clip_on=True` / `reserve_headroom`) so no single panel stretches the grid.\n"
        "   - `printplot.py` HARD-FAILS on `line_through_text`, `opaque_label_patch`, `text_overlap`, and `text_crowding`!\n"
        f"5. **Exact Print Width**: `figsize=({w_in}, {h_in})` inches (`{width_mm:.1f}mm`, `{width_pt:.1f}pt`), saving vector PDF to "
        "`os.environ.get('NMA_FIG_OUT_PDF', 'picture.pdf')` via `save_academic_figure(fig, out_pdf, placed_width_mm=...)`.\n"
        f"{ref_block}\n"
        f"## Active Vivid Color System\n{_format_color_block(color_ctx)}\n"
        "## Execution Workflow\n"
        "Work strictly inside your current directory.\n"
        "1. Read `paper/context.md` (and `chart_template_ref.py` if present) to lock exact dimensions, symbols, boundary signs, and layers.\n"
        f"2. Write concise `plan.md` (panel geometry & label lane coordinates) and `caption.tex` (concise noun phrase, {caption_no_num}).\n"
        "3. Write standalone Matplotlib script to `plot.py` (literal geometric coordinates for circles/arrows are expected here).\n"
        "4. Run `python printplot.py plot.py` via Bash.\n"
        f"{inspect_step}"
        "6. Iterate until `STATUS: PASS` with zero collisions, rich multi-layer physical geometry, and vivid color hierarchy. Reply in <= 4 lines.\n\n"
        f"## Target Mechanism Figure\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n\n"
        f"Paper context excerpt:\n{context_text[:3000]}\n"
        f"{repair_block}"
    )


def build_mechanism_tikz_prompt(
    *,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    supports_vision: bool = True,
    repair_feedback: str = "",
    height_mm: float | None = None,
    ver_num: int | None = None,
    has_base_tex: bool = False,
    has_current_png: bool = False,
    user_instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
    fresh_redesign: bool = False,
    lang: str = "zh",
) -> str:
    """Build a publication-grade XeLaTeX/TikZ prompt fusing rich multi-layer geometry & TeX math with vivid colors (no formula wall)."""
    is_en = str(lang or "zh").strip().lower().startswith("en")
    lang_block = _format_language_lock_block(lang)
    repair_block = f"\n## Errors to Fix Strictly\n{repair_feedback}\n" if repair_feedback else ""
    user_block = _format_user_regen_directives(user_instruction, regions)
    if ver_num is not None:
        if fresh_redesign:
            intro = (
                f"You are creating a BRAND-NEW XeLaTeX/TikZ vector physical/geometric mechanism redesign (Version {ver_num}, "
                "Nature / SIAM / ASME caliber) covering the exact physical/geometric mechanism in `paper/context.md` with sharper "
                "multi-layer geometry, exact TeX math, modern sans/Hei editorial labeling, and vivid academic colors.\n\n"
            )
        else:
            intro = (
                f"You are revising Version {ver_num} of a XeLaTeX/TikZ vector physical/geometric mechanism schematic "
                "(Nature / SIAM / ASME caliber). Preserve verified symbols, equations, and physical units while faithfully "
                "applying the user's targeted edits.\n\n"
            )
    else:
        intro = (
            "You are a mathematical physics illustrator drawing ONE crisp, publication-grade XeLaTeX/TikZ vector mechanism "
            "schematic (Nature / SIAM / ASME caliber) that combines rich multi-layer physical geometry & exact TeX math with clean, "
            "modern sans/Hei editorial labeling and vivid academic colors.\n\n"
        )

    step1_refs: list[str] = ["`paper/context.md`"]
    if has_base_tex and not fresh_redesign:
        step1_refs.append("`base_diagram.tex`")
    if has_current_png and supports_vision and (not fresh_redesign or regions):
        step1_refs.append("`current_before.png`")
    step1_line = (
        f"1. Read {' and '.join(step1_refs)} to capture exact geometry, coordinate symbols, flux directions, and boundary conditions.\n"
    )
    height_hint = f" (approximate height ~{height_mm:.1f}mm)" if (height_mm and height_mm > 30.0) else ""
    palette_summary = (
        f"- Active scientific palette: '{color_ctx.palette_name}' (id=`{color_ctx.palette_id}`, "
        f"cmap=`{color_ctx.cmap_id}`, alpha={color_ctx.alpha_pct:g}%), pre-bound by `printtikz.py` to `c1`..`c6`.\n"
    )
    inspect_step = (
        "5. Open `picture.png` with Read and inspect EVERY arrow, circle, leader line, and label pair for zero collisions.\n"
        if supports_vision
        else "5. Check `printtikz.py` output carefully for font size >= 8.2pt and zero `line_through_text` / `text_overlap` / `text_crowding` errors.\n"
    )
    return (
        f"{intro}"
        f"{lang_block}"
        f"{user_block}"
        "## Auto-Injected Vivid Palette Colors & Clean Styles (Predefined by `printtikz.py`)\n"
        f"{palette_summary}"
        "- Vivid accent strokes & focal highlights: `c1` (primary geometry/structure), `c2` (thermal/flux/force accent), "
        "`c3` (mass/moisture/secondary field accent), `c4`, `c5`, `c6` — USE `c1`/`c2`/`c3` directly for colored labels & flux arrows; "
        "NEVER muddy warm accents into dull brown!\n"
        "- Soft fills & regions: `c1soft`, `c2soft`, `c3soft`, `c1tint`, `c2tint`, `panelbg` (#F8FAFC)\n"
        "- Neutral typography & structure: `ink` (#1E293B primary text), `muted` (#475569 parameter notes), `wire` (#64748B leader lines)\n"
        "- **MANDATORY PREDEFINED STYLES** (use these so typography is crisp, uniform, and collision-free):\n"
        "  * `panelt`: bold clean sans/Hei panel header `(a) ...`, `(b) ...` (placed in top header strip, never touching geometry)\n"
        "  * `lbl` / `lblc`: clean transparent `\\sffamily\\footnotesize` callout label (NO opaque white box! Place in open whitespace lanes + `leader`)\n"
        "  * `symlbl`: ultra-tight `inner sep=0.6pt` white-backed micro-tag reserved STRICTLY for tiny 1–4 char inline symbols (`$\\theta$`, `$r$`, `$V_i$`) when unavoidable on a stroke\n"
        "  * `subnote`: clean transparent `\\sffamily\\scriptsize` muted secondary parameter note (e.g. `$h = 25\\,\\mathrm{W/(m^2\\cdot K)}$`)\n"
        "  * `leader`: thin dot-ended pointer line (`draw=wire, line width=0.65pt, -{Circle[...]}`)\n\n"
        "## Rich Multi-Layer Physical Craft & Strict Zero-Collision Layout (HARD-ENFORCED BY `printtikz.py`)\n"
        "1. Write ONLY the `\\begin{tikzpicture}...\\end{tikzpicture}` block into `diagram.tex` (do NOT override preamble fonts/colors).\n"
        "2. **Rich Physical/Scene Geometry Composition (85%+ Canvas = Concrete Geometry — STRICTLY FORBID Flowchart Card Chains & Bottom Formula Walls!)**:\n"
        "   - **STRICTLY FORBID drawing a mechanism diagram as 3–5 side-by-side rounded vertical cards/boxes connected left-to-right by arrows** (`(1)->(2)->(3)->(4)->(5)` is a flowchart, NOT a geometric/physical mechanism!).\n"
        "   - Organize the layout freely (side-by-side, stacked, or central cutaway with zoomed sub-views — NO fixed left/right requirement!), ensuring the canvas ALWAYS combines: "
        "(i) **concrete physical / geometric / scene cross-section** (for physics/PDE: axial cutaway, length/radius dimensions, symmetry axis, convective arrows; for hazard/environmental/insurance-risk coupling: "
        "concrete cross-section with storm clouds, rainfall, sea-level surge/waves, levee/defense barrier, exposed building/asset silhouette, and directional forcing arrows) "
        "AND (ii) **zoomed 2D local cutaway, moving-boundary / geometric constraint schematic, or physical subsystem topology** (e.g. zoomed pole–gap cross-section, feasible-domain stops, threshold gauge dial, or multi-channel array — **do NOT attach a generic numeric x-y data curve plot** unless explicitly requested) with vivid contrasting flux arrows (`c2`, `c3`) and crisp inline expressions right beside their physical arrows.\n"
        "   - **STRICTLY FORBID bulky multi-row equation walls ANYWHERE (bottom OR side, boxed OR unboxed, >=3 stacked equation lines)** that eat 25–35% of figure area! "
        "Use secondary panels for zoomed 2D/3D cutaways, geometric constraints, or physical subsystem schematics; keep at most 1 compact unboxed 1-line symmetry/discretization note or 1-row legend key below the geometry — never dump full equation lists onto the canvas.\n"
        "3. **Dedicated Non-Overlapping Zones & Sign Consistency**: Partition the ~14.5cm × 8.2cm canvas cleanly:\n"
        "   - Keep panel headers `(a)` / `(b)` in a clear top header band with >= 0.6cm vertical clearance above all shapes and labels.\n"
        "   - Place geometry in panel centers and push ALL text callouts into dedicated left/right margin lanes with `anchor=east` / "
        "`anchor=west` and >= 0.45cm vertical spacing between neighbors. NEVER crowd two independent text nodes side-by-side.\n"
        "   - Coordinate positive direction, flux arrow orientations, and boundary sign conventions MUST match `paper/context.md` strictly.\n"
        "4. **Strict Leader-Anchor & No-White-Cutout Discipline (ZERO Line-Through-Text / ZERO Band-Aid Boxes)**:\n"
        "   - Always name every callout node first (`\\node[lbl, anchor=east] (nHeat) at (...) {...};`) in open whitespace and start every leader strictly from its outer anchor "
        "(`\\draw[leader] (nHeat.east) -- (target);`). NEVER draw a line, beam, axis, or circle through any text node, and NEVER slap a multi-line/wide `fill=white` rectangle over rays or shaded geometry (`opaque_label_patch` HARD-FAIL)!\n"
        "   - Reserve `symlbl` ONLY for tiny 1–4 char symbols (`$\\theta$`, `$r$`, `$V_i$`) that must sit right beside a stroke (offset cleanly with `above=2pt` / `below=3pt`); keep long empirical equations out of the diagram (label short physical name + symbol only).\n"
        "5. **Uniform Typography & Clean Minimal Framing**:\n"
        + (
            "   - Keep ALL English labels at consistent `\\footnotesize` / `\\small` (>= 8.5pt printed) using `lbl`/`panelt`/`subnote` "
            if is_en
            else "   - Keep ALL Chinese & English labels at consistent `\\footnotesize` / `\\small` (>= 8.5pt printed) using `lbl`/`panelt`/`subnote` "
        )
        + "with compact inline fractions (`\\tfrac{1}{2}` or `(r_{i+1/2}^2 - r_{i-1/2}^2)/2`). Pure white background, NO outer figure title/number ('图 X' / 'Fig. X'), NO heavy black outer border.\n"
        f"6. Target printed width ~{width_mm:.0f}mm{height_hint} (13.5–15.0cm TikZ width). `printtikz.py` HARD-FAILS (`STATUS: NEEDS_FIX`) on ANY `line_through_text`, `opaque_label_patch`, `text_overlap`, or `text_crowding` — iterate until `STATUS: PASS`!\n\n"
        "## Execution Workflow\n"
        "Work strictly inside your current directory.\n"
        f"{step1_line}"
        "2. Write concise `plan.md` (explicitly listing x/y coordinate zones for panels, shapes, flux arrows, and left/right label lanes) and `caption.tex` ("
        + ("concise English noun phrase, no 'Fig. X'" if is_en else "no '图 X'")
        + ").\n"
        "3. Write rich, clean TikZ code into `diagram.tex` using `panelt`, `lbl`, `subnote`, `leader`, and vivid `c1`/`c2`/`c3`.\n"
        "4. Run `python printtikz.py diagram.tex` via Bash.\n"
        f"{inspect_step}"
        "6. If `STATUS: NEEDS_FIX` or any collision/crowding appears, shift label lanes/anchors immediately and re-run until `STATUS: PASS`. Reply in <= 4 lines.\n\n"
        f"## Target Mechanism Figure\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n\n"
        f"Paper context excerpt:\n{context_text[:3000]}\n"
        f"{repair_block}"
    )


def build_mechanism_svg25d_prompt(
    *,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    height_mm: float | None = None,
    has_svg25d_guide: bool = True,
    has_iso_kit: bool = True,
    supports_vision: bool = True,
    repair_feedback: str = "",
    ver_num: int | None = None,
    has_current_png: bool = False,
    has_current_html: bool = False,
    user_instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
    fresh_redesign: bool = False,
    lang: str = "zh",
) -> str:
    """Build a Flat-3D (2.5D matte isometric HTML+SVG+KaTeX) physical/geometric mechanism schematic prompt."""
    is_en = str(lang or "zh").strip().lower().startswith("en")
    lang_block = _format_language_lock_block(lang)
    width_pt = width_mm * _PT_PER_MM
    target_h_px = 520
    if height_mm and height_mm > 35.0:
        target_h_px = max(440, min(640, int(round(960.0 * (height_mm / max(80.0, width_mm))))))
    repair_block = f"\n## Errors to Fix Strictly\n{repair_feedback}\n" if repair_feedback else ""
    user_block = _format_user_regen_directives(user_instruction, regions)
    guide_note = (
        "1. FIRST read `SVG_25D_CRAFT_GUIDE.md` AND `paper/context.md` in your current directory. "
        + (
            "Use the staged zero-dep `iso_kit.py` (`IsoScene`, `anchor`, `pt`, `skeleton_line`, `skeleton_box`, `fit_region`, "
            "`box`, `cylinder`, `extrude`, `tilted_plate`, `coil`, `ray_fan`, `flux_loop`, `OrthoPanel`, `write_svg25d_html`) "
            "via `build_svg.py` using PS-style semantic layers (`skeleton -> solids -> fields -> forces -> leaders`) + two-step "
            "clay-first (`--draft`) verification so ALL 2.5D projections, 3-axis Painter's Order occlusion, shared anchors, "
            "symmetric ray cones, `{back, front}` coils, and local/global coordinates are locked mathematically!\n"
            if has_iso_kit
            else "Adopt the guide's matte flat-2.5D shading recipes, 3-layer DOM structure, and 5 reusable isometric building blocks.\n"
        )
        if has_svg25d_guide
        else "1. FIRST read `paper/context.md` thoroughly to lock exact physical dimensions, symbols, boundary signs, and layers.\n"
    )
    if ver_num is not None:
        if fresh_redesign:
            intro = (
                f"You are creating a BRAND-NEW Flat-3D (2.5D matte isometric HTML+SVG+KaTeX) redesign (Version {ver_num}) "
                "of this paper's physical/geometric mechanism schematic (Nature / Science / BioRender editorial vector caliber).\n\n"
            )
        else:
            intro = (
                f"You are revising Version {ver_num} of a Flat-3D (2.5D matte isometric HTML+SVG+KaTeX) physical/geometric "
                "mechanism schematic. Preserve verified physics while faithfully applying the user's targeted edits.\n\n"
            )
            if has_current_html:
                guide_note += "   - Also read `current_source.html`" + (" and inspect `current_before.png`" if (has_current_png and supports_vision) else "") + " before editing.\n"
    else:
        intro = (
            "You are a scientific illustrator drawing ONE publication-grade **Flat-3D (2.5D matte isometric HTML + SVG + KaTeX)** "
            "physical/geometric mechanism schematic (`picture.html`, Nature / Science / BioRender / Illustrator vector caliber).\n\n"
        )

    inspect_step = (
        "6. Open `picture.png` with `Read` and audit BOTH visual polish AND physical/geometric plausibility "
        "(optical reflection angles & perpendicular normals, consistent 30° isometric foreshortening, clean occlusion/cutaway alignment, "
        "flux/force arrow directions matching equations, prose direction matching equation signs, and zero label overlap or clipping).\n"
        if supports_vision
        else "6. Review all `printpage.py` X-Ray metrics carefully for zero geometry/DOM errors and readable printed fonts.\n"
    )
    outer_title_rule = (
        "zero outer `'Fig. X'`/`'Figure X'` title"
        if is_en
        else "zero outer `'图 X'`/`'Fig. X'` title"
    )
    support_heading = "**Support (Structural Support & Fixed Datum)**" if is_en else "**Support (支撑与固定参照)**"
    attachment_heading = "**Attachment (Contact Points & Force Application)**" if is_en else "**Attachment (接触点与着力点)**"
    constraint_heading = "**Constraint (Symmetry, Continuity & Anti-Pattern Redlines)**" if is_en else "**Constraint (等长对称与反模式红线)**"
    en_label_redline = (
        "   - **English-Only Label Redline (`lang='en'`)**: Write ALL SVG `<text>`, HTML `<div class=\"lbl\">`, panel headers "
        "`(a)`/`(b)`/`(c)`, callouts, legends, KaTeX `\\text{...}` annotations, and `caption.tex` in 100% concise, idiomatic "
        "academic English using clean Latin sans/serif fonts (`Inter`, `Arial`, `DejaVu Sans`). **STRICTLY ZERO Chinese/CJK "
        "characters (`\\u4e00-\\u9fff`) anywhere** (`cjk_in_en_figure` HARD-FAIL).\n"
        if is_en
        else ""
    )
    caption_hint = (
        "concise English noun phrase, no 'Fig. X', zero Chinese characters"
        if is_en
        else "concise noun phrase, no '图 X'"
    )

    return (
        f"{intro}"
        f"{lang_block}"
        f"{user_block}"
        "## Flat-3D (2.5D Matte Isometric Multi-Panel Vector) Visual & Physical Standards\n"
        "1. **Multi-Panel Physical Synthesis — Editorial Matte 2.5D + 2D Zoomed Cutaways (NEVER a Lonely 2.5D Object + Side Formula Wall + Bolted-On Data Curve!)**:\n"
        f"   - Pure `#FFFFFF` canvas, {outer_title_rule}, and **STRICTLY FORBID drawing 3–5 side-by-side rounded text cards connected by arrows**.\n"
        "   - **Compose 2–3 complementary physical sub-views** (just like top Nature / ASME multi-panel mechanism plates):\n"
        "     * **Panel `(a)` Main 2.5D Isometric Assembly / Cutaway** (left ~56–64% or top): focus cleanly on **3–4 core macro structural layers** with 3-face matte shading (`soft`/`light` top, `mid`/`solid` front, `dark` side), thin white fold highlights (`rgba(255,255,255,0.72)`), and soft slate shadow (`#94A3B8`, `opacity: 0.14–0.18`). Do NOT cram 6 nested internal parts + micro flux paths into one crowded isometric block!\n"
        "     * **Panel `(b)` Complementary 2D Orthographic Zoomed Cross-Section or Local 2.5D Detail** (`<svg data-edit=\"illustration\">`): pull intricate internal details (pole–air-gap–coil closed magnetic loop, internal damper/bellows, radial FV shell, optical truncation boundary, etc.) out into a crystal-clear enlarged cross-section.\n"
        "     * **Optional Panel `(c)` Physical Constraint / Feasible Domain / Subsystem Topology** (`<svg data-edit=\"illustration\">`): e.g. upper/lower mechanical stops & feasible interval, multi-channel array schematic, or gauge/signal-coupling diagram.\n"
        "   - **STRICTLY FORBID Formula Walls ANYWHERE (Bottom, Left, OR Right — Boxed OR Unboxed!)**: NEVER stack >=3 lines of standalone equations or bulleted formula lists in a side column or bottom box! Keep equations to concise 1-line inline annotations attached directly beside the physical arrow, gap, or boundary they describe.\n"
        "   - **Do NOT bolt a generic x-y data curve card onto a geometric mechanism** unless the user explicitly requests a quantitative response curve — prefer a zoomed 2D/3D cross-section or physical constraint sub-view so every panel speaks the same geometric language.\n"
        "2. **Mandatory Pre-Draw S.P.A.C.E. & Anti-Clipping Audit (Write into `plan.md` BEFORE Writing Code)**:\n"
        "   - Explicitly record using positive concrete statements (S.P.A.C.E.):\n"
        f"     * {support_heading}: state what rests on what and what is externally fixed (`role='fixed'`); NEVER balance a wide upper body off-center on one corner column, and NEVER place an externally fixed rail sitting on top of the moving base.\n"
        f"     * {attachment_heading}: every force vector (`F_e`, `F_k`, `mg`) MUST act directly on its real component centerline/contact face; coils MUST wrap symmetrically around poles (`scene.coil(...)` splitting `back -> core -> front`), NEVER pasted as flat blocks on outer side faces.\n"
        f"     * {constraint_heading}: **ZERO lines stopping in mid-air** (every ray/overflow line radiates from a shared apex or lands cleanly on a real surface); **ZERO rays passing through solid barriers** unless explicitly clipped/truncated; mirror normal $\\mathbf{{n}}$ MUST be perpendicular to the mirror and bisect equal-length symmetric incident/reflected cones (`OrthoPanel.reflect_pair` / `ray_fan`); closed flux loops MUST circulate continuously with opposite arrow senses in paired gaps (`flux_loop` / `closed_flux_loop`); **NEVER write global 960px coordinates inside a local sub-panel `<svg viewBox>`** (`printpage.py` HARD-FAILS on `svg_primitive_out_of_viewbox` and `iso_*` 3D geometry errors!).\n"
        "     * **Painter's Order & Panel Split**: `(a)` 2.5D macro (3–4 core layers) + `(b)/(c)` 2D zoomed cutaway/constraint; explicit `z`-elevation (bottom-to-top) + depth ordering so supporting/sandwiched parts are drawn strictly BEFORE overhanging upper bodies (`iso_kit.IsoScene` sorts this automatically!).\n"
        "3. **Live Palette Recoloring & 2D Flat Workbench Direct-Editing (ZERO Hardcoded Chromatic Hexes!)**:\n"
        "   - Style EVERY chromatic fill, stroke, arrow, and SVG `<stop>` with CSS custom properties (`style=\"stop-color: var(--c1-light, ...)\"`, "
        "`var(--c1)`, `var(--c1-dark)`, `var(--c2)`, `var(--c3)`, `var(--cmap-1..8)`) so switching palettes in Figure Workbench recolors all "
        "3-face shading and 2D sub-panels instantaneously! Use neutral slate hexes (`#F8FAFC`, `#DCE4EE`, `#CBD5E1`, `#94A3B8`, `#64748B`) only for neutral frames/shadows.\n"
        "   - Keep the 3-layer flat-editable DOM layout:\n"
        f"     * `.fig {{ position: relative; width: 960px; height: {target_h_px}px; background: #FFFFFF; overflow: hidden; }}` (NO `@page` rule needed; `printpage.py` scales `.fig` to `{width_mm:.1f}mm` / `{width_pt:.1f}pt`).\n"
        f"     * Layer 1: full-canvas `<svg class=\"scene\" viewBox=\"0 0 960 {target_h_px}\">` for the main `(a)` 2.5D scene (auto click-passthrough in Workbench).\n"
        "     * Layer 2: each complementary `(b)` / `(c)` zoomed 2D cross-section, local cutaway, or physical constraint sub-view as a separate `<svg data-edit=\"illustration\">` (flat-draggable in Workbench).\n"
        "     * Layer 3: panel headers `(a)`/`(b)` and all text/math annotations as HTML `<div class=\"lbl\" data-edit=\"text\">` or `<div class=\"lbl\" data-edit=\"formula\">` "
        "(and optional compact single-row legend bar `<div class=\"legend-bar\" data-edit=\"card\">`) placed in clean whitespace lanes with hairline dot-ended leaders — "
        "NEVER opaque white boxes over rays/geometry.\n"
        "4. **Guaranteed Print-Legible Typography & KaTeX Math**:\n"
        f"{en_label_redline}"
        "   - On a `960px` canvas printed at `160mm`, set `.lbl { font-size: 17px; }`, `.lbl .sub { font-size: 16.5px; }`, and `.katex { font-size: 1.05em !important; }` "
        "(so body prints >= 7.0pt and KaTeX sub/superscripts print >= 5.5pt, passing `check_pdf_geometry` cleanly).\n"
        "   - Use `$...$` inline KaTeX for math expressions (auto-rendered offline by `printpage.py`); NEVER write raw ASCII subscripts like `T_c` or `eta_opt` outside `$...$`.\n"
        "   - Avoid `<feDropShadow>` on `<g>` groups containing text so PDF text stays razor-sharp vectors.\n\n"
        f"## Active Scientific Color System (Diagram Role Order — Live Linked)\n{_format_color_block(color_ctx, diagram_role_order=True)}\n"
        "## Execution Workflow\n"
        "Work strictly inside your current directory.\n"
        f"{guide_note}"
        f"2. Write concise `plan.md` containing your S.P.A.C.E. physical anchor audit (Support / Attachment / Constraint / Panel split) and `caption.tex` ({caption_hint}).\n"
        + (
            "3. **PS-Layered Parametric Builder (`build_svg.py`)**: Import `iso_kit` and build STRICTLY layer by layer inside `build_svg.py`:\n"
            "   - **Layer 1 (`skeleton`)**: Call `scene.anchor(...)` and `scene.skeleton_line(...)` / `scene.skeleton_box(...)` first to pin every symmetry axis, rail datum, and component center; reference shared anchors (`\"part.top\"`, `scene.pt(\"rail_c\", dx=-40)`) everywhere so arrows, coils, and leaders NEVER drift.\n"
            "   - **Layer 2 (`solids`)**: Add 3D solids (`box`, `extrude`, `cylinder`, `tilted_plate`) + wrapped `coil(..., core_name=...)`; `IsoScene` automatically computes 3-axis separating-plane Painter's Order inside `data-layer=\"solids\"`.\n"
            "   - **Layers 3–5 (`fields -> forces -> leaders` + `OrthoPanel` + `labels`)**: Add `ray_fan`/`flux_loop`, `arrow3d`, `leader`, 2D sub-panels (`OrthoPanel`), and HTML `labels`, then call `iso.write_svg25d_html('picture.html', ...)` (leave `draft=None` so `--draft` CLI flag auto-routes to `draft.html`!) and print `report.summary()`.\n"
            "4. **Step 1 — Clay Draft Geometry Lock**: Run `python build_svg.py --draft` (auto-writes monochrome clay `draft.html` + `draft_iso_audit.json` with visible skeleton axes, anchor crosshairs, part-ID tags, and zero label clutter) and `python printpage.py draft.html --draft`"
            + (
                ", then inspect `draft.png` with `Read` (and check any `DRAFT_VISION` / `ISO_AUDIT` output). Fix ALL 3D alignment, support, occlusion, ray-symmetry, or force-placement flaws BEFORE moving on!\n"
                if supports_vision
                else " (checks `ISO_AUDIT`, live-DOM bounds, and clay-geometry vision feedback). Fix ALL 3D alignment, support, occlusion, ray-symmetry, or force-placement flaws until clay `STATUS: PASS`!\n"
            )
            + "5. **Step 2 — Final Colored + Labeled Layer Pass**: Run `python build_svg.py` (without `--draft`, writing full live-palette `picture.html` + `iso_audit.json` with construction guides hidden) and `python printpage.py picture.html` (checks `iso_audit.json`, live-DOM `svg_primitive_out_of_viewbox`, text collisions, and PDF print fonts).\n"
            if has_iso_kit
            else "3. Write one self-contained HTML+CSS+SVG+KaTeX document into `picture.html`.\n"
            "4. Run `python printpage.py picture.html` via Bash (checks live-DOM `svg_primitive_out_of_viewbox`, text collisions, and PDF print fonts).\n"
            "5. Verify layout spacing and label readability.\n"
        )
        + f"{inspect_step}"
        + "7. Iterate until final `picture.html` achieves `STATUS: PASS` with zero geometry/DOM errors and 100% physical fidelity. Reply in <= 4 lines.\n\n"
        f"## Target Mechanism Figure\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n\n"
        f"Paper context excerpt (full text in `paper/context.md`):\n{context_text[:3000]}\n"
        f"{repair_block}"
    )


def build_regenerate_diagram_prompt(
    *,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    width_mm: float,
    height_mm: float,
    color_ctx: EffectiveColorContext,
    ver_num: int,
    has_current_png: bool = False,
    has_current_html: bool = False,
    template_meta: dict[str, Any] | None = None,
    has_template_base_html: bool = False,
    has_template_skeleton: bool = False,
    has_icons_guide: bool = False,
    supports_vision: bool = True,
    user_instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
    fresh_redesign: bool = False,
    lang: str = "zh",
) -> str:
    """Build a style-first, content-driven flowchart regeneration prompt anchored on an O-award visual-style template."""
    lang_block = _format_language_lock_block(lang)
    width_pt = width_mm * _PT_PER_MM
    eff_h_mm = round(max(62.0, min(width_mm * 1.08, height_mm or width_mm * 0.65)), 1)
    css_w = round(width_mm * _PX_PER_MM)
    css_h = round(eff_h_mm * _PX_PER_MM)

    inspect_steps: list[str] = []
    if fresh_redesign:
        if has_current_png and supports_vision:
            inspect_steps.append(
                "1. Open `current_before.png` with `Read` ONLY to locate any user-pinned region annotations, then set the old layout aside."
            )
            inspect_steps.append(
                "2. Read `template_base.html` (and `template_skeleton.md` if present) PLUS `paper/context.md` thoroughly — build the new figure directly from `template_base.html`'s layout topology and visual craft, freshly re-organizing this paper's Q1–Qn logic."
            )
        else:
            inspect_steps.append(
                "1. FIRST read `template_base.html` (and `template_skeleton.md` if present) to study the assigned O-award template's exact layout topology, grid/SVG structure, CSS visual craft, and arrow style."
            )
            inspect_steps.append(
                "2. Read `paper/context.md` thoroughly to re-distill and re-organize 100% of this paper's verified Q1–Qn modeling workflow and key numerical outcomes into the NEW template's structure."
            )
    else:
        if has_current_png and supports_vision:
            inspect_steps.append(
                "1. FIRST open `current_before.png` with `Read` to inspect the CURRENT flowchart's verified scientific modules, "
                "flow arrows, and visual issues to fix."
            )
        else:
            inspect_steps.append("1. Inspect the staged paper context and reference files in your working directory first.")
        if has_current_html:
            inspect_steps.append(
                "2. Read `current_source.html` alongside `paper/context.md` to apply the user's targeted edits faithfully "
                "(only restructure the whole layout if the user explicitly asked to change layout/style)."
            )
        else:
            inspect_steps.append(
                "2. Read `paper/context.md` thoroughly to capture 100% of the paper's true Q1–Qn workflow stages and variables."
            )

    tpl_lines: list[str] = []
    if template_meta:
        tid = str(template_meta.get("id") or "")
        tname = str(template_meta.get("title") or template_meta.get("name") or tid)
        pat = str(template_meta.get("layout_pattern") or template_meta.get("layout_type") or "")
        sty = str(template_meta.get("visual_style") or "")
        shell_note = str(template_meta.get("shell_note") or "").strip()
        tpl_lines.append("## Assigned Visual-Style Template (Style-First, Content-Driven Layout)")
        tpl_lines.append(f"- Template: `{tid}` — {tname} (`{pat}` · `{sty}`)")
        if has_template_skeleton:
            tpl_lines.append("- Read `template_skeleton.md` and inspect CSS/layout rules in `template_base.html` to adopt its exact visual style and topology.")
        elif has_template_base_html:
            tpl_lines.append("- Read `template_base.html` and adopt its exact CSS visual language (palette vars, borders, radius, badges, shadows, arrow craft, typography).")
        if shell_note:
            tpl_lines.append(f"- **Removable Shell / Motif**: {shell_note}")
        if fresh_redesign:
            tpl_lines.append(
                f"- **TRUE REDESIGN FROM THIS TEMPLATE'S TOPOLOGY (`{pat}` · `{sty}`)**: Start from `template_base.html`'s "
                "actual multi-zone/grid/SVG spatial arrangement — DO NOT fall back to a generic equal-column card grid! "
                "Re-group and concisely re-phrase the paper's workflow from `paper/context.md` so it fits this template's visual hierarchy naturally."
            )
        tpl_lines.extend(
            [
                "- **STYLE LOCKED, BOX COUNT FREE**: Strictly inherit this template's visual polish and CSS language, "
                "while **freely adding, removing, or rearranging boxes and zones** so the layout matches THIS paper's exact logic — "
                "NEVER pad empty filler boxes and NEVER force unrelated decorative frames/icons from the template!",
                "",
            ]
        )
    tpl_block = "\n".join(tpl_lines)

    icons_note = (
        "- **Bundled Vector Icons (`ICONS_GUIDE.md`)**: Pick crisp `24×24` SVG icons from `ICONS_GUIDE.md` (using `stroke=\"var(--c1)\"`..`var(--c6)`) "
        "or write concise 10–30 line inline `<svg>` micro-diagrams tailored to this paper's actual subject.\n"
        if has_icons_guide
        else "- Add crisp, paper-faithful inline `<svg>` icons or micro-diagrams using `var(--c1)..var(--c6)`.\n"
    )

    if supports_vision:
        vision_verify = (
            "5. Open the newly rendered `picture.png` with `Read` and verify it faithfully embodies the NEW template's layout topology & style "
            "with zero overlaps, zero clipping, crisp hierarchy, and 100% factual fidelity to `paper/context.md`."
            if fresh_redesign
            else "5. Open the newly rendered `picture.png` with `Read` and visually compare it against `current_before.png` alongside the X-Ray audit. "
            "Confirm zero overlaps, zero clipping, authentic visual craft, and complete adherence to user instructions."
        )
    else:
        vision_verify = "5. Read every X-Ray audit metric carefully and iterate until STATUS is PASS."

    footprint_rule = (
        f"- **Natural Template Aspect & Paper Width Lock**: Keep exact printed width `{width_mm:.1f}mm` ({width_pt:.1f}pt), "
        f"and follow the assigned template's natural proportions around `~{eff_h_mm:.1f}mm` (flexibly within `82–{round(width_mm * 1.05, 1)}mm` "
        "so content breathes cleanly with zero bottom whitespace — NEVER squash a rich template into a flat strip).\n\n"
        if fresh_redesign
        else f"- **Exact Print Footprint Lock**: Keep exact width `{width_mm:.1f}mm` ({width_pt:.1f}pt = {css_w} CSS px) and target height "
        f"`{eff_h_mm:.1f}mm` (~{css_h} CSS px, within ±5mm; if rebuilding an overly flat roadmap <75mm, expand height to >=80mm naturally).\n\n"
    )
    canvas_hint = (
        f"use `.fig` root container matching `template_base.html`'s native coordinate scale or `{css_w}px × {css_h}px`; "
        "NO `@page` rule needed because `printpage.py` scales `.fig` to paper width automatically"
        if fresh_redesign
        else f"use `.fig` root container with explicit px width/height matching `{css_w}px × {css_h}px`; "
        "NO `@page` rule needed because `printpage.py` scales `.fig` automatically"
    )
    intro_block = (
        f"You are creating a BRAND-NEW alternative design (Version {ver_num}) for this paper's methodology / roadmap flowchart.\n"
        "Re-build the layout topology and visual style cleanly around the newly assigned O-award template while re-distilling "
        "this paper's verified scientific workflow from `paper/context.md` (100% faithful facts/numbers, fresh structure and clearer wording).\n\n"
        if fresh_redesign
        else f"You are regenerating Version {ver_num} of an existing publication-grade methodology / roadmap flowchart.\n"
        "Preserve 100% of this paper's verified scientific workflow while executing the user's targeted revisions "
        "(and adopting the assigned O-award template's visual style whenever restructuring).\n\n"
    )

    user_block = _format_user_regen_directives(user_instruction, regions)
    return (
        f"{intro_block}"
        f"{lang_block}"
        f"{user_block}"
        f"{tpl_block}"
        "## Core Regeneration Rules\n"
        "- **Full-Paper Floor (Minimum Only, Uncapped)**: For full-paper roadmaps, keep printed height **>= 80mm** (never a flat <75mm strip) "
        "and **>= 10 distinct content boxes** total, breaking each core question/stage into **at least 2–3 progressive sub-boxes** — with NO upper cap "
        "(add or remove boxes freely to fit the paper's true logic, never pad filler boxes). Cap the flowchart at **1–3 short anchor formulas** (NO formula walls!).\n"
        "- **Connector Labels, SVG Contrast & Crisp Math**: Prefer **horizontal arrow-pill labels** above/below arrows; if using rotated vertical text "
        "between columns, widen the inter-column gap to **>= 52px (>= 2.2× font-size)** and set `dominant-baseline=\"central\"` so text NEVER touches "
        "adjacent card borders! Never put `fill: #fff` in a generic SVG CSS class while overriding via attribute `fill=\"...\"` (CSS overrides SVG attributes "
        "and causes invisible white-on-white badges). Format subscripts with HTML `<sub>`/KaTeX/SVG `<tspan>` (NO raw `T_c`/`max_r`), and avoid `<feDropShadow>` "
        "filters on `<g>` groups containing text so Chromium keeps text crisp vectors in PDF.\n"
        f"{icons_note}"
        "- **Strip Irrelevant Decorative Shells**: Drop any desktop/window frames, shelves, or domain-specific cartoon icons that "
        "do not fit this paper; keep only the clean card/zone visual language.\n"
        f"{footprint_rule}"
        "## Execution Workflow (Mandatory Tool Loop)\n"
        "Work strictly inside your current directory.\n"
        + "\n".join(inspect_steps)
        + "\n"
        "3. Write a concise 3-line redesign note in `plan.md` and keep a concise publication caption in `caption.tex`.\n"
        f"4. Write one self-contained HTML+CSS+SVG document into `picture.html` ({canvas_hint}). "
        "Run `python printpage.py picture.html` via Bash.\n"
        f"{vision_verify}\n"
        "   Iterate until `STATUS: PASS` (1 page, zero blocking errors, readable printed fonts, zero clipping/overflow).\n"
        "6. Finish with a <=3-line summary of the concrete improvements made.\n\n"
        "## Scientific Color System (Live Palette Linkage)\n"
        f"{_format_color_block(color_ctx, diagram_role_order=True)}\n"
        "## Publication Craft & Editable Standards\n"
        "- Tag editable blocks with `data-edit=\"card|badge|text|formula|illustration|arrow\"` so the Figure Workbench stays lossless.\n"
        "- Strictly NO outer '图 X'/'Fig. X', NO internal pipeline terms (`TASK_CONTRACT`, `DATA_FREEZE`, `U3_DIGEST`), NO truncated `…`.\n\n"
        f"## Target Figure\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n\n"
        f"Paper context excerpt (full text in `paper/context.md`):\n{context_text[:2800]}\n"
    )


def build_regenerate_matplotlib_prompt(
    *,
    topic: str,
    section: str,
    caption: str,
    width_mm: float,
    height_mm: float,
    color_ctx: EffectiveColorContext,
    ver_num: int,
    work_dir_str: str,
    archetype: dict[str, Any] | None = None,
    has_current_png: bool = False,
    has_chart_template_ref: bool = False,
    matched_chart_recipe: dict[str, Any] | None = None,
    supports_vision: bool = True,
    user_instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
    fresh_redesign: bool = False,
    second_form_spec: dict[str, Any] | None = None,
    lang: str = "zh",
) -> str:
    """Build a top-journal Matplotlib regeneration prompt (alternative chart-form redesign or surgical targeted edit)."""
    lang_block = _format_language_lock_block(lang)
    w_in = round(max(3.2, width_mm / 25.4), 2)
    h_in = round(max(2.0, (height_mm or width_mm * 0.58) / 25.4), 2)
    eff_h_mm = round(height_mm or width_mm * 0.58, 1)

    if fresh_redesign:
        if has_current_png and supports_vision:
            step1 = (
                "1. Open `current_before.png` with `Read` ONLY to locate any user-pinned region annotations, "
                "then set the old chart layout aside and read `chart_template_ref.py` (if present) FIRST to adopt the NEW chart form."
            )
        elif has_chart_template_ref:
            step1 = (
                "1. FIRST read `chart_template_ref.py` thoroughly to study the assigned NEW publication chart template's "
                "exact visual encoding, multi-panel geometry, subplot proportions, and top-journal craft."
            )
        else:
            step1 = (
                "1. Plan a genuinely different publication chart form/visual encoding for this figure before inspecting `base_draft.py`."
            )
        step2 = (
            "2. Read `base_draft.py` STRICTLY to extract and preserve 100% of its real data loading and exact numerical calculations — "
            "**DISCARD its old chart type and old subplot layout**! Rebuild the visual encoding around the NEW chart form.\n"
            f"   - Resolve workspace files using `WORK = Path(os.environ.get('NMA_WORK_DIR', r'{work_dir_str}'))` (NEVER hardcode data arrays >= 6 numbers)."
        )
        step5 = (
            "5. Open the newly rendered `picture.png` with `Read` and verify it genuinely embodies the NEW alternative chart form "
            "(ZERO internal main title/suptitle, ZERO colored KPI pills or card borders, clean white ground, readable >= 8.5pt labels, "
            "zero clipping/overlap, and 100% faithful real data). Iterate until STATUS: PASS."
            if supports_vision
            else "5. Review all printplot.py audit messages and iterate until STATUS: PASS."
        )
        intro_block = (
            f"You are creating a BRAND-NEW alternative chart-form redesign (Version {ver_num}) for an existing scientific Matplotlib data figure.\n"
            "Re-encode the **EXACT SAME verified data and scientific conclusion** using a **GENUINELY DIFFERENT publication chart form** "
            "(anchored on `chart_template_ref.py`) — NEVER merely swap colors, tweak fonts, or keep the previous chart geometry!\n\n"
        )
    else:
        step1 = (
            "1. FIRST open `current_before.png` with `Read` so you SEE the current data figure visually "
            "(inspect chart form, axis labels, clutter, any forbidden internal titles/KPI pills/card borders, spacing, and visual hierarchy)."
            if (has_current_png and supports_vision)
            else "1. Inspect `base_draft.py` carefully to understand the current data chart."
        )
        step2 = (
            "2. Read `base_draft.py` thoroughly. Preserve 100% of its real data loading and exact numerical calculations, "
            "and execute the user's targeted edits faithfully.\n"
            f"   - Resolve workspace files using `WORK = Path(os.environ.get('NMA_WORK_DIR', r'{work_dir_str}'))` (NEVER hardcode data arrays >= 6 numbers)."
        )
        step5 = (
            "5. Open the newly rendered `picture.png` with `Read` and visually compare it against `current_before.png` "
            "(verify: ZERO internal main title/suptitle, ZERO colored KPI pills or card borders, clean white ground, readable >= 8.5pt labels, "
            "zero clipping or overlap, and crisp publication aesthetics). Iterate until STATUS: PASS."
            if supports_vision
            else "5. Review all printplot.py audit messages and iterate until STATUS: PASS."
        )
        intro_block = (
            f"You are regenerating Version {ver_num} of an existing scientific Matplotlib data figure for a top academic modeling paper.\n"
            "Create a **genuinely cleaner, publication-grade Matplotlib redesign ON TOP OF THE CURRENT FIGURE'S VERIFIED DATA** — "
            "execute the user's targeted edits while eliminating any PPT/dashboard clutter — NEVER merely swap colors!\n\n"
        )

    arch_note = ""
    if isinstance(archetype, dict) and archetype.get("id"):
        arch_rules = "\n".join(f"- {r}" for r in (archetype.get("style_rules") or []))
        arch_note = (
            f"## Matched Layer-1 Archetype: {archetype.get('name') or archetype.get('id')} (`{archetype.get('id')}`)\n"
            f"{arch_rules}\n\n"
        )
    tpl_ref_note = ""
    if has_chart_template_ref and isinstance(matched_chart_recipe, dict):
        sec_lines = ""
        if fresh_redesign and isinstance(second_form_spec, dict):
            sec_ct = str(second_form_spec.get("chart_type") or "").strip()
            sec_dn = str(second_form_spec.get("design_note") or "").strip()
            if sec_ct or sec_dn:
                sec_lines = (
                    f"- **Pre-Planned Alternative Angle (`second`)**: {sec_ct}"
                    + (f" — {sec_dn}" if sec_dn else "")
                    + "\n"
                )
        if fresh_redesign:
            tpl_ref_note = (
                "## Assigned Alternative Chart Template (`chart_template_ref.py` — MANDATORY NEW VISUAL FORM)\n"
                f"- Target new template: `{matched_chart_recipe.get('id')}` ({matched_chart_recipe.get('name') or ''}, {matched_chart_recipe.get('family') or ''}).\n"
                f"{sec_lines}"
                "- **BUILD FROM `chart_template_ref.py`'S VISUAL ENCODING**: Adopt its composite plot layers, geometry, and layout craft "
                "(extracting 1–4 fitting panels if it is a >=5-panel composite) while wiring 100% of `base_draft.py`'s real data and obeying all redlines.\n\n"
            )
        else:
            tpl_ref_note = (
                "## Optional Publication Chart Skeleton (`chart_template_ref.py`)\n"
                f"- Matched template: `{matched_chart_recipe.get('id')}` ({matched_chart_recipe.get('name') or ''}, {matched_chart_recipe.get('family') or ''}).\n"
                "- You may inspect `chart_template_ref.py` for clean publication-grade layout, spacing, and visual encoding techniques, "
                "while preserving 100% of `base_draft.py`'s real data loading and obeying all publication redlines above.\n\n"
            )

    user_block = _format_user_regen_directives(user_instruction, regions)
    return (
        f"{intro_block}"
        f"{lang_block}"
        f"{user_block}"
        f"{_format_data_publication_redlines(is_regenerate=True)}"
        f"{arch_note}"
        f"{tpl_ref_note}"
        "## Mandatory Tool Workflow\n"
        "Work strictly inside your current directory.\n"
        f"{step1}\n"
        f"{step2}\n"
        "3. Write the redesigned complete Python Matplotlib script to `plot.py`:\n"
        f"   - Lock exact figure print footprint: `figsize=({w_in}, {h_in})` inches (`{width_mm:.1f}mm x {eff_h_mm:.1f}mm`) so paper typesetting never shifts.\n"
        "   - Use `core.figures.plot_utils` (`get_palette('auto')`, `get_colormap()`, `declutter_axes`, `consolidate_shared_legends`, `auto_legend`, `save_academic_figure`).\n"
        "   - Remember: NO `plt.title()` on single-panel charts, NO `fig.suptitle()`, NO `auto_stat_note()` bordered KPI boxes unless explicitly requested by the user! Keep at most 2 concise single-line `#1E293B` annotations per panel.\n"
        "   - Honor `os.environ.get('NMA_FIG_OUT_PDF', 'picture.pdf')` when calling `save_academic_figure(fig, out_pdf)`.\n"
        "   - Ensure ALL printed fonts >= 8.5pt and zero overlapping/clipped labels.\n"
        "4. Run `python printplot.py plot.py` via Bash to execute the script and audit PDF geometry + AST data fidelity.\n"
        f"{step5}\n"
        "6. Finish with a <=3-line summary of the chart-form upgrade or visual improvements made.\n\n"
        f"## Active Scientific Color System\n{_format_color_block(color_ctx)}\n"
        f"## Target Figure\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n"
    )
