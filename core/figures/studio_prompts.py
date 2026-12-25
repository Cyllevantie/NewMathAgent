"""Authentic paper-driven publication figure prompts, craft standards, and local X-Ray audit helpers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Sequence

from core.figures.color_context import EffectiveColorContext
from core.figures.reference_pool import CONTENT_SHAPE_GRAMMARS

_PT_PER_MM = 72.0 / 25.4
_PX_PER_MM = 96.0 / 25.4


@dataclass(frozen=True)
class ArtistRoleSpec:
    """Editorial craft lens assigned to one artist (never hardcodes fixed box layouts or card skins)."""

    artist_id: str
    title: str
    emphasis: str
    guidance: str


# Editorial craft lenses: guide visual craft priorities while keeping 100% layout freedom driven by the paper.
DEFAULT_ARTIST_ROLES: tuple[ArtistRoleSpec, ...] = (
    ArtistRoleSpec(
        artist_id="artist_1",
        title="机理叙事与直觉图示",
        emphasis="mechanistic_narrative",
        guidance=(
            "CRAFT LENS: Lead with physical/domain intuition. Invent the topology directly from how the problem "
            "mechanisms operate in the paper, pairing bespoke inline <svg> domain schematics with crisp directional flow "
            "so a reader grasps the core story in three seconds."
        ),
    ),
    ArtistRoleSpec(
        artist_id="artist_2",
        title="数学耦合与严谨结构",
        emphasis="mathematical_coupling",
        guidance=(
            "CRAFT LENS: Foreground logical and variable coupling as a refined, publication-grade node-and-arrow flowchart "
            "(NEVER bare/ugly PPT boxes!). Connect polished lightweight summary boxes with smooth labeled dependency and "
            "feedback arrows, pairing boxes with crisp inline <svg> micro-schematics, mini curves/matrices, and clean icons "
            "while keeping at most 1-2 ultra-short core anchor equations/objectives (NEVER an equation wall)."
        ),
    ),
    ArtistRoleSpec(
        artist_id="artist_3",
        title="顶刊信息图与层级对比",
        emphasis="editorial_infographic",
        guidance=(
            "CRAFT LENS: Craft a publication-grade visual narrative with clear foreground/background depth, subtle tonal "
            "grouping, integrated quantitative micro-charts or visual comparisons drawn strictly from paper data, and "
            "tight visual rhythm with zero wasted space."
        ),
    ),
    ArtistRoleSpec(
        artist_id="artist_4",
        title="克制线稿与建筑几何",
        emphasis="architectural_minimal",
        guidance=(
            "CRAFT LENS: Favor crisp architectural geometry, refined thin-line vector diagrams, restrained pale tints "
            "with bold focal accents, generous internal breathing room, and unmistakable reading order without heavy "
            "chrome or repetitive frames."
        ),
    ),
)

REFINE_EMPHASIS_SPECS: tuple[tuple[str, str, str], ...] = (
    (
        "artist_1",
        "原画手顺势深化",
        "Continue from your selected draft. Deepen visual clarity, sharpen every vector schematic and equation, "
        "tighten spacing and alignment, and elevate the whole sheet to publication finish without discarding the core composition.",
    ),
    (
        "artist_2",
        "色彩深浅与层次强化",
        "Take over the selected draft and focus on COLOUR DEPTH & VISUAL LAYERS: establish unmistakable contrast "
        "between quiet pale grounds, mid-tone secondary structure, and deep saturated focal elements using the active "
        "palette CSS variables (var(--c1..--c6), tint/soft/ink, --cmap-grad). Ensure WCAG >= 4.5:1 text legibility everywhere.",
    ),
    (
        "artist_3",
        "结构分组与视觉动线",
        "Take over the selected draft and focus on STRUCTURE, GROUPING & READING FLOW: align axes and columns cleanly "
        "(use data-align-col / data-align-row), eliminate ambiguous or awkward connectors, strengthen figure-ground "
        "separation, and make the primary causal path effortless to scan.",
    ),
    (
        "artist_4",
        "信息密度与精微细节",
        "Take over the selected draft and focus on DENSITY, MICRO-DETAIL & CRAFTSMANSHIP: eliminate empty gaps, "
        "upgrade any plain boxes into informative inline <svg> micro-schematics or compact mini-tables/sparklines "
        "using verified paper facts, refine arrow tips, typography hierarchy, and math typesetting.",
    ),
)

PRINTPAGE_SCRIPT = r'''"""Local print, Chromium Live-DOM X-Ray (--geom-check + --norm-check), and optional visual assist helper."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from core.figures.checker import scan_pdf_stray_numbers
from core.figures.html_export import check_pdf_geometry, export_html_to_pdf


def main() -> int:
    html_arg = sys.argv[1] if len(sys.argv) > 1 else "picture.html"
    html_path = Path(html_arg).resolve()
    if not html_path.is_file():
        print(f"STATUS: ERROR\nERROR: File not found: {html_path}")
        return 2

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
    min_drawings = int(cfg.get("min_drawings") or 20)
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
        dpi=220,
        preserve_html_height=True,
        run_dom_audit=True,
        max_aspect_ratio=max_aspect,
    )
    if not exp.ok or not pdf_path.is_file():
        print(f"STATUS: FAILED\nEXPORT_ERROR: {exp.error}")
        for issue in exp.geometry_issues:
            print(f"ISSUE: {json.dumps(issue, ensure_ascii=False)}")
        return 1

    geom = check_pdf_geometry(pdf_path, expected_width_mm=width_mm)
    dom_audit = exp.dom_audit or {}
    ref_file = html_path.parent / "paper" / "ref_numbers.txt"
    ref_texts = [ref_file.read_text(encoding="utf-8", errors="replace")] if ref_file.is_file() else []
    strays = scan_pdf_stray_numbers(pdf_path, ref_texts) if ref_texts else []

    all_issues = list(geom.get("issues") or []) + list(dom_audit.get("issues") or [])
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
            "Replace plain text boxes with bespoke inline <svg> schematics, micro-charts, or structured visual elements."
        )
    if blank_bottom > max_blank_bottom:
        extra_warns.append(
            f"[excess_bottom_whitespace] Bottom {blank_bottom * 100:.1f}% of the canvas is empty (limit {max_blank_bottom * 100:.0f}%). "
            f"Tighten @page and body height to ~{rec_h:.1f}mm or balance layout proportions cleanly."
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
import subprocess
import sys
from pathlib import Path

import pymupdf

from core.figures.checker import scan_pdf_stray_numbers, scan_script_for_hardcoded_arrays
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

    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["MPLBACKEND"] = "Agg"
    env["NMA_FIG_OUT_PDF"] = str(pdf_path)
    env["NMA_FIG_OUT_PNG"] = str(png_path)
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


def _format_color_block(color_ctx: EffectiveColorContext) -> str:
    slots = list(color_ctx.tokens.get("slots") or [])
    slot_lines = [
        f"  slot-{idx}: var(--c{idx})={sl['solid']}, var(--c{idx}-tint)={sl['tint']}, "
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
        "  CSS vars available: var(--cmap-1)..var(--cmap-8), var(--cmap-grad), var(--cmap-grad-v) "
        "(use for heat strips, magnitude bars, gradient legends, or continuous color encoding).\n"
    )


def _format_grammar_catalog() -> str:
    lines = [
        f"- `{g['id']}` ({g['name']}): {g['when']}"
        for g in CONTENT_SHAPE_GRAMMARS
    ]
    return "\n".join(lines)


def _format_house_style_block(house_style: dict[str, Any] | None) -> str:
    """Format Layer-3 Paper House Style specification into explicit visual craft directives."""
    if not isinstance(house_style, dict) or not house_style.get("id"):
        return ""
    rules = [f"- {str(r).strip()}" for r in (house_style.get("visual_spec") or []) if str(r).strip()]
    rules_txt = "\n".join(rules) if rules else "- Maintain crisp white-ground academic restraint, zero heavy Bento chrome."
    return (
        f"## Assigned Paper House Style (Layer 3 Visual Language — Follow Strictly)\n"
        f"- House Style: **{house_style.get('name') or house_style.get('id')}** (`{house_style.get('id')}`)\n"
        f"- Visual identity: {house_style.get('summary') or ''}\n"
        f"{rules_txt}\n"
        "- CRITICAL ANTI-BENTO & ANTI-UGLY-PPT DISCIPLINE: Do NOT default to heavy SaaS dashboard cards, dark navy header/footer banners, "
        "or 3-level nested boxes — AND equally do NOT draw crude, bare, flat rectangular PPT/Visio boxes! Build crisp, refined, "
        "editorial-grade **flowchart summary boxes** (hairline/soft-tinted frames, subtle left-accent bars or dashed stage backdrops, "
        "embedded inline `<svg>` micro-illustrations/mini-charts/icons) connected by smooth labeled arrows so the diagram reads "
        "both unmistakably as a flowchart AND unmistakably as a Nature/Science publication graphic.\n\n"
    )


def _format_topology_block(
    preferred_grammar: dict[str, str] | None = None,
    avoid_grammars: Sequence[str] = (),
) -> str:
    """Format Layer-2 topology guidance & anti-repetition rules across the paper."""
    parts: list[str] = []
    if isinstance(preferred_grammar, dict) and preferred_grammar.get("id"):
        parts.append(
            f"- Suggested spatial topology direction: `{preferred_grammar['id']}` ({preferred_grammar.get('name', '')}) — "
            f"{preferred_grammar.get('when', '')} (adapt freely to fit THIS paper's exact logic)."
        )
    avoid = [str(g).strip() for g in avoid_grammars if str(g).strip()]
    if avoid:
        parts.append(
            f"- Paper-wide anti-repetition: Other figures in this paper already use topologies [{', '.join(avoid)}]; "
            "choose a genuinely distinct spatial geometry for this figure."
        )
    if not parts:
        return ""
    return "## Layer-2 Spatial Topology & Anti-Repetition\n" + "\n".join(parts) + "\n\n"


def _format_data_publication_redlines(*, is_regenerate: bool = False) -> str:
    """Format strict top-journal Matplotlib publication rules (clean white ground, zero internal titles/KPI pills)."""
    decard = (
        "6. **De-Cardification Cleanup (Mandatory on Regenerate)**: If `current_before.png` or `base_draft.py` contains "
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
        "6. **Zero Line-Over-Text & Publication Math Hygiene**: `printplot.py` HARD-FAILS on `line_through_text`, `text_overlap`, and `text_crowding`. "
        "Offset callouts cleanly into open whitespace (or add a subtle white halo `bbox=dict(facecolor='white', alpha=0.88, edgecolor='none', pad=1.2)`), "
        "use proper LaTeX math (`$C^*$`, `$h_m$`, `$t^*$`, NEVER raw ASCII `C*`, `hm`, `t*`), and for sensitivity/tornado figures use `tornado_sensitivity()` "
        "with direct delta value labels, baseline callout, and perturbation amplitude.\n"
        f"{decard}\n"
    )


def build_first_figure_prompt(
    *,
    role: ArtistRoleSpec,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    house_style: dict[str, Any] | None = None,
    preferred_grammar: dict[str, str] | None = None,
    avoid_grammars: Sequence[str] = (),
    pool_reference: dict[str, Any] | None = None,
    template_meta: dict[str, Any] | None = None,
    template_mode: str = "reference",
    has_template_base_html: bool = False,
    has_illustrate_tool: bool = False,
    supports_vision: bool = True,
    repair_feedback: str = "",
    tool_mode: bool = True,
) -> str:
    """Build a paper-driven publication prompt for a first-figure / architecture / mechanism diagram."""
    width_pt = width_mm * _PT_PER_MM
    default_h_mm = round(width_mm * 0.65, 1)
    css_w = round(width_mm * _PX_PER_MM)
    css_h = round(default_h_mm * _PX_PER_MM)

    ref_section = ""
    if pool_reference:
        inspect_hint = (
            "Open `reference.png` with Read to study its publication finish."
            if supports_vision
            else "Reference style metadata:"
        )
        ref_section += (
            f"\n## Visual Craft Benchmark (`reference.png`)\n"
            f"- {inspect_hint} ({pool_reference.get('name', pool_reference.get('id'))}, grammar={pool_reference.get('grammar', '')}): "
            f"{pool_reference.get('notes', '')}\n"
            "- PURPOSE: Study its publication craftsmanship, visual hierarchy, density, vector finesse, and whitespace discipline. "
            "NEVER copy its text, subject matter, fixed panel count, or card skin — invent a layout born strictly from THIS paper.\n"
        )

    if template_meta:
        if template_mode == "beautify_base" and has_template_base_html:
            ref_section += (
                "\n## Matched Domain Template Base (`template_base.html`)\n"
                f"- Matched template: `{template_meta.get('id')}` ({template_meta.get('title') or template_meta.get('name')}) — "
                f"{template_meta.get('desc') or ''}\n"
                "- MODE: **Beautify & Elevate on Top of Template**. Read `template_base.html` as your starting structural skeleton, "
                "then richly adapt, expand, or reshape it to fit THIS paper's exact models, formulas, variables, and findings. "
                "Upgrade plain boxes with bespoke inline <svg> domain schematics, refined typography, and coordinated palette variables.\n"
            )
        else:
            ref_section += (
                "\n## Optional Domain Template Hint (Non-Mandatory)\n"
                f"- Related template: `{template_meta.get('id')}` ({template_meta.get('title') or template_meta.get('name')}) — "
                f"{template_meta.get('desc') or ''}\n"
                "- If this domain skeleton genuinely matches the paper, you may build upon `template_base.html` and elevate its craft; "
                "otherwise discard it freely and invent an original topology tailored to the paper.\n"
            )

    illustrate_section = (
        "\n## Micro-Illustration Tool (`illustrate.py` — ENABLED)\n"
        "- An active AI image-generation endpoint is configured! Whenever this paper features a tangible physical object, "
        "apparatus, specimen, terrain, or scene (e.g., cylindrical material cutaway, thermal oven, vehicle fleet, urban region), "
        "USE `illustrate.py` to generate a crisp flat white-background scientific spot illustration:\n"
        "  `python illustrate.py \"flat 2D scientific cutaway illustration of ...\" spot_1.png`\n"
        "- Embed via `<img src=\"spot_1.png\" ...>` while keeping ALL labels, formulas, arrows, and zone dividers pure crisp HTML/SVG. "
        "Fall back to clean inline `<svg>` only if the command reports unavailable.\n"
        if has_illustrate_tool
        else ""
    )

    vision_step = (
        "5. Open `picture.png` with Read and inspect every region at full detail alongside the X-Ray audit output. "
        if supports_vision
        else "5. Read EVERY metric and warning in the X-Ray audit output carefully (overflows, clipping, overlaps, SVG viewBox scaled pt, contrast, bottom whitespace). "
    )

    workflow_block = (
        "## Execution Workflow (Mandatory Tool Loop)\n"
        "Work strictly inside your current directory.\n"
        "1. Read `paper/context.md` thoroughly to understand the real scientific problem, equations, variables, constraints, and findings.\n"
        "2. Invent a composition topology born directly from the paper's logic (choose freely from or combine the 17 content-shape grammars below, "
        "or create a new geometry). Write a 4-6 sentence design rationale in `plan.md` AND a concise publication caption (Chinese <= 30 chars or English <= 16 words, no '图 X'/'Fig. X') in `caption.tex`.\n"
        "3. Write one self-contained HTML+CSS+SVG document into `picture.html`.\n"
        "4. Run `python printpage.py picture.html` via Bash. This exports vector `picture.pdf` + 220dpi `picture.png` and runs Chromium Live-DOM `--geom-check` & `--norm-check`.\n"
        f"{vision_step}"
        "Revise `picture.html` and re-run `python printpage.py picture.html` until STATUS is PASS (1 page only, zero blocking errors, "
        "HTML & scaled SVG text >= 8.2pt, WCAG contrast >= 4.5:1, balanced publication whitespace with blank_bottom <= 22%, bespoke inline SVG schematics).\n"
        "6. Finish with a concise <=5-line summary of the invented layout and custom vector schematics.\n"
        if tool_mode
        else "Return ONLY one complete self-contained HTML+CSS+SVG document.\n"
    )

    repair_block = f"\n## Audit Issues to Fix Strictly\n{repair_feedback}\n" if repair_feedback else ""
    context_section = (
        f"Full paper context is in `paper/context.md` (read it first). Excerpt:\n{context_text[:2800]}\n"
        if tool_mode
        else f"Paper context:\n{context_text[:6000]}\n"
    )
    style_block = _format_house_style_block(house_style)
    topo_block = _format_topology_block(preferred_grammar, avoid_grammars)

    return (
        "You are a publication-grade scientific illustrator designing an original journal-quality methodology / architecture "
        "figure directly from the paper. Visual craftsmanship, airy publication elegance, and faithful scientific communication are paramount.\n\n"
        f"{style_block}"
        f"{topo_block}"
        f"## Artist Craft Lens\n"
        f"- Lens: {role.title} ({role.emphasis})\n"
        f"- {role.guidance}\n"
        "- IMPORTANT: You have COMPLETE compositional freedom within the assigned Paper House Style. Do NOT force a generic "
        "Bento box-grid or repetitive dark-header card template. Let the paper's actual causal/mathematical structure dictate geometry.\n\n"
        "## Content-Shape Composition Grammar Vocabulary (FOR INSPIRATION ONLY — Never Mandatory)\n"
        f"{_format_grammar_catalog()}\n"
        f"{ref_section}"
        f"{illustrate_section}\n"
        f"{workflow_block}\n"
        "## Print Geometry & Strict Typography Rules\n"
        f"- Fixed print width: {width_mm:.1f}mm ({width_pt:.1f}pt = {css_w} CSS px). "
        f"Suggested starting height: {default_h_mm:.1f}mm (~{css_h} CSS px); freely choose height between 68mm and {round(width_mm * 1.04, 1):.1f}mm "
        "(H/W <= 1.05) with balanced publication margins and clean breathing room (do NOT cram extra filler boxes just to eliminate white space).\n"
        f"- Declare at top of <style>: `@page {{ size: {width_mm:.1f}mm {default_h_mm:.1f}mm; margin: 0; }}` and "
        f"`body {{ width: {width_mm:.1f}mm; height: {default_h_mm:.1f}mm; margin: 0; padding: 6px; box-sizing: border-box; overflow: hidden; background: var(--canvas-bg, #fff); }}`.\n"
        "- PRINT FONT FLOOR: At 1:1 scale, 1pt = 1.333 CSS px. Every visible label — INCLUDING `<svg><text>` AFTER `viewBox` scaling — "
        "MUST print >= 8.2pt (>= 11.2 CSS px; prefer 11.5–13px body, 13–15px bold headers). Keep every SVG `viewBox` near 1:1 with its rendered CSS size.\n"
        "- Typography: Pair clean Chinese/Latin sans (`'Lexend', 'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC', sans-serif`) "
        "with italic serif math/headers (`'Roboto Serif', 'Times New Roman', serif`). Avoid plain Arial/Helvetica.\n\n"
        "## Scientific Color System (Live Palette & Colormap Linkage)\n"
        f"{_format_color_block(color_ctx)}\n"
        "## Publication Craft Standards (Refined Box-Arrow Flowchart + Preserved Fine Visual Details)\n"
        "1. **Polished Summary-Box Nodes & Labeled Flow Arrows (Real Flowchart, ZERO Ugly Bare PPT Boxes!)**: Build the figure "
        "primarily from refined, lightweight **summary boxes/nodes** linked by smooth orthogonal/elbow directional arrows (and "
        "dashed feedback loops where relevant) across **3–5 clean, softly grouped stages/zones** with >= 25% airy white breathing "
        "room. Each node box holds ONE concise method/step summary (short bold heading of 4–10 Chinese chars or 2–5 English words "
        "+ at most 1 brief summary line), styled with refined publication craft (crisp hairline borders `var(--cN-tint)`, subtle "
        "left-accent bars or soft dashed zone backdrops `var(--cN-soft)`, clean white-halo pills for arrow transition labels/conditions/"
        "passed variables). **PRESERVE RICH VISUAL DETAILS**: NEVER produce bland plain-text rectangular PPT boxes! Pair key stages "
        "and summary boxes with **bespoke inline `<svg>` micro-illustrations** — miniature physical/domain schematics, mini trend "
        "curves/heat-strips/matrices, crisp vector icons, and numbered stage markers — so every node looks publication-crafted.\n"
        "2. **STRICT FORMULA RESTRAINT (Trim ONLY Equation Walls, Keep Fine Visual Craft!)**: A flowchart is a **visual workflow "
        "roadmap**, NOT an equation cheat-sheet! Equations are permitted **sparingly** — cap the ENTIRE flowchart at **at most 1–3 "
        "short anchor formulas** (e.g., one objective `min J` or 1–2 decisive governing relations), and NEVER put more than 1 compact "
        "single-line formula inside any box. Summarize all other equations, PDE/ODE systems, boundary conditions, and constraint lists "
        "into concise natural-language method phrases or compact symbol tags (e.g. '建立耦合动力学模型', '迭代求解 $T(r,t)$') — trim "
        "dense formula walls ONLY, while keeping ALL rich visual schematics, micro-charts, stage layering, and arrow annotations!\n"
        "3. **Domain-Specific & Properly Typeset**: Never output hollow generic shells like '数据预处理 -> 建立模型 -> 结果分析'; name "
        "THIS paper's actual methods, stages, inputs, outputs, and decision criteria. Where the 1–3 core formulas or symbol tags appear, "
        "use proper italic variables, `<sub>`/`<sup>`, CSS fractions, or KaTeX `$...$` (zero raw LaTeX `\\textbf`/`\\mathrm` or ASCII `x_ij^k`).\n"
        "4. **Visual Layers, Live Palette Variables & Clean Connectors**: Respect pure `#FFFFFF` ground restraint, use `var(--c1)`..`var(--c6)`, "
        "`var(--cN-tint)`, `var(--cN-soft)`, `var(--cN-ink)`, `var(--wire-stroke)`, and `var(--ink-primary)` EVERYWHERE — INCLUDING inside "
        "inline `<svg>` `fill` and `stroke` attributes (NEVER hardcode raw chromatic hex codes in SVG paths!) so live palette switching recolors "
        "100% of the figure cleanly. Ensure every arrow cleanly touches its target without crossing text.\n"
        "5. **Zero-Cost Editable Tags**: Tag editable blocks lightly with `data-edit=\"card|badge|text|formula|illustration|arrow\"` "
        "(note: `data-edit=\"card\"` is solely a semantic drag-handle tag — it does NOT require drawing a heavy bordered card box!) "
        "and aligned groups with `data-align-col=\"...\"` / `data-align-row=\"...\"`.\n"
        "6. **Strictly Prohibited**: NO outer figure number/title ('图 1' / 'Fig. 1'), NO internal pipeline terms (`TASK_CONTRACT`, `DATA_FREEZE`, `U3_DIGEST`, `台账`, `修正项`), "
        "NO truncated ellipsis (`…`), NO middle-dot phrase chaining (`·`), NO cartoonish clipart, NO unverified fabricated numbers.\n\n"
        f"## Target Figure Brief\n"
        f"- Topic: {topic}\n"
        f"- Section: {section}\n"
        f"- Target caption intent: {caption}\n\n"
        f"{context_section}"
        f"{repair_block}"
    )


def build_experiment_prompt(
    *,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    form_spec: dict[str, Any] | None = None,
    render_engine: str = "python",
    has_look_png: bool = False,
    has_base_script: bool = False,
    has_base_before_png: bool = False,
    has_chart_template_ref: bool = False,
    matched_chart_recipe: dict[str, Any] | None = None,
    workspace_results_hint: str = "",
    supports_vision: bool = True,
    repair_feedback: str = "",
) -> str:
    """Build a publication-grade experiment/data figure prompt (Python figkit/plot_utils or HTML/SVG)."""
    width_pt = width_mm * _PT_PER_MM
    form_desc = ""
    if form_spec:
        form_desc = (
            f"\n## Assigned Visual Form ({form_spec.get('variant', 'first')})\n"
            f"- Primary chart form: {form_spec.get('chart_type') or form_spec.get('form') or 'publication redesign'}\n"
            f"- Conclusion to foreground: {form_spec.get('conclusion') or caption or topic}\n"
            f"- Layout & visual guidance: {form_spec.get('design_note') or form_spec.get('rationale') or ''}\n"
            f"- Data source(s): {form_spec.get('data_sources') or workspace_results_hint or 'work/results/ and work/reports/DATA_FREEZE.json'}\n"
        )
    recipe_desc = ""
    if matched_chart_recipe:
        file_instruction = (
            "- **STAGED TEMPLATE SCRIPT (`chart_template_ref.py`)**: FIRST read `chart_template_ref.py` in your current directory! "
            "Adopt its proven subplot geometry, typography, spacing, visual accents, and color token structure as your starting skeleton, "
            "then replace 100% of its synthetic example arrays with REAL frozen data loaded dynamically from `paper/workspace_paths.json` / `work/results/`.\n"
            if has_chart_template_ref
            else "- Build upon this proven scientific chart grammar and elevate it to top-journal visual quality.\n"
        )
        recipe_desc = (
            "\n## Matched Scientific Chart Template / Recipe (Base to Elevate)\n"
            f"- Matched chart: `{matched_chart_recipe.get('id')}` — {matched_chart_recipe.get('name') or matched_chart_recipe.get('id')} "
            f"(family={matched_chart_recipe.get('family', '')}, scope={matched_chart_recipe.get('scope', 'live')})\n"
            f"- When to use: {matched_chart_recipe.get('when') or matched_chart_recipe.get('desc') or ''}\n"
            f"{file_instruction}"
        )
    look_desc = (
        "\n## Visual Consistency with Figure 1 (`look.png`)\n"
        + ("- Open `look.png` with Read: match its typography tone, color depth, annotation restraint, and level of craft.\n"
           if supports_vision else "- Match Figure 1's active color palette, typography, and restrained publication finish.\n")
        if has_look_png
        else ""
    )
    base_polish_desc = ""
    if has_base_script:
        base_polish_desc = (
            "\n## Existing Base Figure to Beautify (`base_draft.py`"
            + (" + `base_before.png`" if has_base_before_png else "")
            + ")\n"
            "- Read `base_draft.py` to preserve 100% of its real data loading paths and exact numerical calculations.\n"
            "- Elevate its visual design far beyond default Matplotlib: replace default styling with publication typography, "
            "direct data labels / callouts, clear primary-vs-secondary hierarchy, subtle gridlines behind data, active scientific "
            "palette & colormap, compact proportions, and zero legend occlusion.\n"
        )

    if render_engine == "html":
        exec_block = (
            "## Execution Workflow (Publication HTML/SVG Data Figure)\n"
            "1. Read `paper/context.md` and workspace data files listed below to obtain exact verified numbers (NEVER invent values).\n"
            "2. Write `plan.md` and `caption.tex`, then craft a precision vector HTML+SVG data visualization in `picture.html` "
            f"(exact width {width_mm:.1f}mm = {width_pt:.1f}pt, viewBox 1:1 with CSS px, all text >= 8.2pt, live CSS color vars).\n"
            "3. Run `python printpage.py picture.html` until STATUS: PASS with zero overlaps, zero clipping, and rich direct annotations.\n"
        )
    else:
        exec_block = (
            "## Execution Workflow (Publication Python Data Figure via `figkit` / `plot_utils`)\n"
            "1. Read `paper/context.md` and load REAL data dynamically from the workspace path in `paper/workspace_paths.json` "
            "(NEVER hardcode numeric arrays >= 6 elements — read JSON/CSV/Excel directly).\n"
            "2. You may use EITHER `core.figures.figkit` (exact pt-calibrated Canvas with `K.use(width=...)`, `K.points`, `K.beside`, "
            "`K.callout`, `K.frame`, `K.ramp`, synced to our active palette/colormap) OR `core.figures.plot_utils` "
            "(`set_paper_placement`, `get_palette('auto')`, `get_colormap()`, `declutter_axes`, `highlight_method`, `auto_extrema`, "
            "`auto_stat_note`, `auto_legend`, `save_academic_figure`).\n"
            "3. Write your script to `plot.py`, saving vector output to `os.environ.get('NMA_FIG_OUT_PDF', 'picture.pdf')`.\n"
            "4. Write concise `plan.md` and `caption.tex` (no '图 X' / 'Fig. X').\n"
            "5. Run `python printplot.py plot.py` via Bash. Inspect the audit output"
            + (" and open `picture.png` with Read" if supports_vision else "")
            + ". Iterate until STATUS: PASS (min_font_pt >= 8.0, 0 AST hardcoded arrays, 0 clipping/overlaps, crisp visual craft).\n"
        )

    repair_block = f"\n## Audit Issues to Fix Strictly\n{repair_feedback}\n" if repair_feedback else ""

    return (
        "You are a top-journal scientific data visualization designer crafting an experiment/results figure. "
        "Default plotting software output AND bloated BI-dashboard cards are BOTH strictly unacceptable.\n\n"
        f"{_format_data_publication_redlines(is_regenerate=False)}"
        "## Core Experiment Figure Craft Standards\n"
        "1. **Prominent Conclusion**: Foreground the decisive series with clean primary color and crisp weight; "
        "recede baseline/context series in muted tones, thinner lines, or dashed styles.\n"
        "2. **Rich Data Density**: Show distributions, sub-components, error bounds, thresholds, or delta intervals "
        "alongside aggregates — never waste space on sparse plain bars or giant empty frames.\n"
        "3. **Integrated Composition**: Share axes and consolidate legends cleanly (`frameon=False`); keep all category labels horizontal (transpose bars if names are long).\n"
        "4. **Exact Data Fidelity**: Every plotted value and annotation MUST come verbatim from workspace results / DATA_FREEZE (zero hardcoded arrays).\n"
        "5. **Strictly Prohibited**: NO `plt.title()` on single panels, NO `fig.suptitle()`, NO '图 X'/'Fig. X', NO colored KPI pills, "
        "NO middle dots (`·`), NO default Matplotlib tab10 colors.\n"
        f"{form_desc}"
        f"{recipe_desc}"
        f"{look_desc}"
        f"{base_polish_desc}\n"
        f"## Active Color System\n{_format_color_block(color_ctx)}\n"
        f"## Print Width\n- Exact printed width: {width_mm:.1f}mm ({width_pt:.1f}pt). Minimum printed font >= 8.0pt.\n\n"
        f"{exec_block}\n"
        f"## Target Figure\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n"
        f"- Workspace data summary:\n{workspace_results_hint[:2000]}\n\n"
        f"Paper context excerpt (full text in `paper/context.md`):\n{context_text[:2400]}\n"
        f"{repair_block}"
    )


def build_appendix_prompt(
    *,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    supports_vision: bool = True,
) -> str:
    """Build a restrained, clean single-artist prompt for an appendix figure."""
    return build_first_figure_prompt(
        role=ArtistRoleSpec(
            artist_id="artist_1",
            title="附录简洁制图",
            emphasis="appendix_minimal",
            guidance=(
                "CRAFT LENS: Appendix figure — prioritize crystal clarity, restrained monochrome + single accent from "
                "var(--c1), minimal decorative chrome, compact height, and strict factual precision."
            ),
        ),
        topic=topic,
        section=section,
        caption=caption,
        context_text=context_text,
        width_mm=width_mm,
        color_ctx=color_ctx,
        supports_vision=supports_vision,
        tool_mode=True,
    )


def build_say_prompt(
    *,
    instruction: str,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    is_python: bool = False,
    given_files: Sequence[str] = (),
    supports_vision: bool = True,
) -> str:
    """Build a targeted natural-language revision prompt (`say`) operating on an existing draft."""
    given_note = ""
    if given_files:
        given_note = (
            f"\nAuthor attached visual reference file(s) in `given/`: {', '.join(given_files)}. "
            + ("Open them with Read to see exactly what the author highlighted.\n" if supports_vision else "\n")
        )
    before_note = (
        "Open `before.png` with Read to see the current rendered figure before making edits."
        if supports_vision
        else "Read the existing source file carefully before making surgical edits."
    )
    if is_python:
        loop_note = "Edit `plot.py`, run `python printplot.py plot.py`, and verify STATUS: PASS."
    else:
        loop_note = "Edit `picture.html`, run `python printpage.py picture.html`, and verify STATUS: PASS."
    return (
        "## Author Revision Request (`say`)\n"
        f"{before_note}\n"
        f"{given_note}\n"
        f"**Author instruction**:\n{instruction.strip()}\n\n"
        "## Rules\n"
        "- Execute the author's request accurately while preserving the overall visual quality and untouched areas.\n"
        f"- Keep exact printed width {width_mm:.1f}mm, single page, all text >= 8.2pt, zero overlaps/clipping.\n"
        f"- Active color context: palette `{color_ctx.palette_name}` (`{color_ctx.palette_id}`), cmap `{color_ctx.cmap_name}`.\n"
        f"- {loop_note}\n"
        "- Reply in <= 4 lines summarizing the exact changes applied.\n"
    )


def build_refine_prompt(
    *,
    emphasis_title: str,
    emphasis_instruction: str,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    is_python: bool = False,
    supports_vision: bool = True,
) -> str:
    """Build one of the 4 parallel `refine` (1 original + 3 takeover) prompts around a selected draft."""
    inspect = (
        "First open `before.png` with Read and inspect `picture.html` (or `plot.py`) thoroughly."
        if supports_vision
        else "First read `picture.html` (or `plot.py`) and `paper/context.md` thoroughly."
    )
    cmd = "python printplot.py plot.py" if is_python else "python printpage.py picture.html"
    return (
        f"## Parallel Refinement Assignment: {emphasis_title}\n"
        f"{inspect}\n\n"
        f"**Your refinement focus**:\n{emphasis_instruction}\n\n"
        f"## Color System\n{_format_color_block(color_ctx)}\n"
        "## Constraints\n"
        "- Preserve factual fidelity to `paper/context.md`; do NOT invent numbers or drop key scientific content.\n"
        f"- Keep print width {width_mm:.1f}mm, single page, zero overflows/clipping/overlaps, all fonts >= 8.2pt.\n"
        "- Keep editable `data-edit` attributes and CSS color custom properties intact.\n"
        f"- Run `{cmd}` after editing until STATUS: PASS.\n"
        "- Reply in <= 4 lines summarizing the visual refinements made.\n"
    )


def build_propose_prompt(
    *,
    topic: str,
    caption: str,
    is_python: bool = False,
    supports_vision: bool = True,
) -> str:
    """Build a critique-only proposal prompt returning <= 6 concrete checkable improvements (NO file edits)."""
    src_name = "plot.py" if is_python else "picture.html"
    inspect = (
        f"Open `before.png` with Read and inspect the inlined `{src_name}`, mechanical/DOM audit, and paper context below to audit the figure region by region."
        if supports_vision
        else f"All inputs (`{src_name}`, mechanical/Live-DOM audit, and paper context) are ALREADY provided inline below. Do NOT invoke any tools, shell commands, or file reads — analyze the provided text directly."
    )
    return (
        "## Critical Figure Inspection & Improvement Proposals (`propose`)\n"
        f"{inspect}\n\n"
        "DO NOT edit any files and DO NOT call Bash/Write/Edit! Your job is to identify 3 to 6 concrete, high-impact, independently checkable "
        f"improvements for this figure ('{topic}', caption: '{caption}').\n"
        "Focus on: visual hierarchy, true flowchart readability (clear summary boxes + labeled arrows vs formula overload/equation walls), "
        "clarity of the core scientific conclusion, typography/spacing, connector clarity, "
        "custom domain visual richness, mathematical notation polish, and factual alignment with the paper.\n"
        "Every item must be concrete enough that if the author checks its box, an illustrator knows EXACTLY what to change.\n\n"
        "Output ONLY one raw valid JSON object (no tool-call tags, no markdown fences, no commentary) with this exact schema:\n"
        '{\n'
        '  "summary": "<one-sentence overall diagnosis in Chinese>",\n'
        '  "proposals": [\n'
        '    {\n'
        '      "id": "p1",\n'
        '      "region": "<specific region or element, e.g. 左上角机理图 / 阶段二公式区>",\n'
        '      "title": "<short imperative Chinese title <= 18 chars>",\n'
        '      "detail": "<concrete executable modification instruction in Chinese>",\n'
        '      "impact": "high" | "medium"\n'
        '    }\n'
        '  ]\n'
        '}\n'
    )


def build_correct_prompt(
    *,
    confirmed_issues: Sequence[dict[str, Any]],
    width_mm: float,
    is_python: bool = False,
    supports_vision: bool = True,
) -> str:
    """Build a minimal surgical `correct` prompt fixing ONLY confirmed proofread faults."""
    issue_lines = []
    for idx, it in enumerate(confirmed_issues[:10], start=1):
        loc = f" ({it.get('location')})" if it.get("location") else ""
        hint = f" -> Fix: {it.get('fix_hint')}" if it.get("fix_hint") else ""
        issue_lines.append(f"{idx}. [{it.get('code', 'fault')}]{loc}: {it.get('description', '')}{hint}")
    cmd = "python printplot.py plot.py" if is_python else "python printpage.py picture.html"
    return (
        "## Minimal Surgical Correction (`proof` -> `correct`)\n"
        + ("Open `before.png` with Read and inspect the source.\n" if supports_vision else "Inspect the source carefully.\n")
        + "Two independent proofread passes confirmed ONLY the following objective faults:\n"
        + "\n".join(issue_lines)
        + "\n\n## Strict Surgical Rules\n"
        "- Fix EVERY confirmed fault above with the SMALLEST possible edit.\n"
        "- Do NOT redesign the layout, palette, or untouched regions.\n"
        f"- Keep exact printed width {width_mm:.1f}mm and run `{cmd}` until STATUS: PASS.\n"
        "- Reply in <= 4 lines listing which faults were resolved.\n"
    )


def _format_user_regen_directives(
    user_instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
) -> str:
    """Format explicit user regeneration requirements and pinned region annotations with top priority."""
    instr = str(user_instruction or "").strip()
    reg_lines: list[str] = []
    for idx, rg in enumerate(regions or (), start=1):
        if not isinstance(rg, dict):
            continue
        note = str(rg.get("note") or "").strip()
        if not note:
            continue
        label = str(rg.get("region_label") or rg.get("regionLabel") or "指定区域").strip()
        x = rg.get("x")
        y = rg.get("y")
        w = rg.get("width")
        h = rg.get("height")
        coord = ""
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            if isinstance(w, (int, float)) and isinstance(h, (int, float)) and w > 0 and h > 0:
                coord = f" [框选 x={x:.0f}%..{x + w:.0f}%, y={y:.0f}%..{y + h:.0f}%]"
            else:
                coord = f" [定点 x={x:.0f}%, y={y:.0f}%]"
        reg_lines.append(f"  {idx}. 📍 {label}{coord}: {note}")

    if not instr and not reg_lines:
        return ""
    parts = ["## 用户指定的重新生成要求（最高优先级，必须逐条满足）"]
    if instr:
        parts.append(f"- 用户说明：{instr}")
    if reg_lines:
        parts.append("- 图片定点/框选标注：\n" + "\n".join(reg_lines))
    parts.append(
        "- 请在保留当前图件真实数据与版面尺寸的前提下，**优先完整落实上述用户要求**，并在修改后对照 `picture.png` 逐条核验。"
    )
    return "\n".join(parts) + "\n\n"


def build_regenerate_diagram_prompt(
    *,
    role: ArtistRoleSpec,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    width_mm: float,
    height_mm: float,
    color_ctx: EffectiveColorContext,
    ver_num: int,
    house_style: dict[str, Any] | None = None,
    preferred_grammar: dict[str, str] | None = None,
    avoid_grammars: Sequence[str] = (),
    has_current_png: bool = False,
    has_current_html: bool = False,
    has_semantic_outline: bool = False,
    pool_reference: dict[str, Any] | None = None,
    template_meta: dict[str, Any] | None = None,
    has_template_base_html: bool = False,
    has_illustrate_tool: bool = False,
    supports_vision: bool = True,
    user_instruction: str = "",
    regions: Sequence[dict[str, Any]] | None = None,
) -> str:
    """Build a current-figure-aware regeneration prompt that decouples old Bento CSS skins and applies a crisp House Style."""
    width_pt = width_mm * _PT_PER_MM
    eff_h_mm = round(max(68.0, min(width_mm * 1.08, height_mm or width_mm * 0.65)), 1)
    css_w = round(width_mm * _PX_PER_MM)
    css_h = round(eff_h_mm * _PX_PER_MM)

    inspect_steps: list[str] = []
    if has_current_png and supports_vision:
        inspect_steps.append(
            "1. FIRST open `current_before.png` using `Read` to inspect the CURRENT figure's scientific content, equations, "
            "and visual weaknesses (crowding, heavy Bento boxes, cluttered chrome, or awkward flow)."
        )
    else:
        inspect_steps.append("1. Inspect the staged semantic outline and paper context in your working directory first.")
    if has_semantic_outline:
        inspect_steps.append(
            "2. Read `current_semantic_outline.md` and `paper/context.md` to preserve 100% of the exact domain entities, "
            "variables, formulas, constraints, and verified numbers — WITHOUT inheriting any legacy CSS card/box styling."
        )
    elif has_current_html:
        inspect_steps.append(
            "2. Read `current_source.html` ONLY for its scientific text/formulas (DO NOT copy its CSS layout or card classes) "
            "alongside `paper/context.md`."
        )
    else:
        inspect_steps.append(
            "2. Read `paper/context.md` thoroughly to capture 100% of the exact domain entities, variables, formulas, constraints, and verified numbers."
        )

    ref_note = ""
    if pool_reference:
        ref_read = (
            "You may also open `reference.png` with `Read` for additional craft inspiration"
            if supports_vision
            else "Optional visual craft reference metadata"
        )
        ref_note = (
            f"\n## Optional Visual Craft Inspiration (`reference.png`)\n"
            f"- {ref_read} ({pool_reference.get('name', pool_reference.get('id'))}, grammar={pool_reference.get('grammar', '')}): "
            f"{pool_reference.get('notes', '')}\n"
            "- Never copy its subject matter or text; let THIS paper and the current figure's content drive everything.\n"
        )

    tpl_note = ""
    if template_meta:
        tpl_note = (
            f"\n## Optional Domain Skeleton Hint\n"
            f"- Related skeleton: `{template_meta.get('id')}` ({template_meta.get('title') or template_meta.get('name')}). "
            + ("`template_base.html` is available if helpful, but you are encouraged to invent a cleaner composition.\n" if has_template_base_html else "\n")
        )

    illustrate_note = (
        "\n## Optional Spot Illustration (`illustrate.py`)\n"
        "- If helpful for physical apparatus/objects, you may call `python illustrate.py \"clean white-background scientific spot illustration of ...\" spot_1.png`.\n"
        if has_illustrate_tool
        else ""
    )

    vision_verify = (
        "5. Open the newly rendered `picture.png` with `Read` and visually compare it against `current_before.png` alongside the X-Ray audit. "
        "Confirm it is a genuinely clearer, cleaner, freshly composed upgrade with zero overlaps, clipping, or microscopic SVG text."
        if supports_vision
        else "5. Read every X-Ray audit metric carefully and iterate until STATUS is PASS."
    )

    user_block = _format_user_regen_directives(user_instruction, regions)
    style_block = _format_house_style_block(house_style)
    topo_block = _format_topology_block(preferred_grammar, avoid_grammars)
    anchor_src = (
        " and `current_semantic_outline.md`"
        if has_semantic_outline
        else (" and `current_source.html` (content only)" if has_current_html else "")
    )
    return (
        f"You are regenerating Version {ver_num} of an existing publication-grade scientific methodology / architecture figure.\n"
        "Your mission is to **redesign ON TOP OF THE CURRENT FIGURE'S CONTENT WITH A FRESH VISUAL LANGUAGE & TOPOLOGY**: "
        "preserve 100% of its verified scientific meaning, equations, variables, and exact print footprint while completely "
        "shedding heavy legacy Bento boxes/cards and elevating the visual craft to top-journal publication standards.\n\n"
        f"{user_block}"
        f"{style_block}"
        f"{topo_block}"
        "## Core Regeneration Mandate (Skin-Decoupled Redesign, Flowchart Clarity & Preserved Fine Visual Details)\n"
        f"- **Anchor Scientific Content & Prune Formula Bloat**: Preserve 100% of the key workflow stages, methods, and verified findings from `current_before.png`{anchor_src} "
        "plus `paper/context.md`, while **actively condensing excessive equation blocks into refined summary boxes + labeled flow arrows** "
        "(cap the whole flowchart at **at most 1–3 short anchor formulas**; summarize remaining equations into crisp method phrases and compact symbol tags so it reads immediately as a clean flowchart, not a formula sheet!).\n"
        "- **STRICT SKIN DECOUPLING WITHOUT LOSING VISUAL CRAFT (NO Heavy Bento Cards AND NO Ugly Bare PPT Boxes!)**: Write `picture.html` from a CLEAN SLATE obeying the "
        "assigned Paper House Style above! Shed heavy dark-header SaaS dashboard cards and cramped box-in-box nesting, while **explicitly preserving and elevating rich publication-grade visual details**: "
        "refined lightweight summary boxes (crisp hairline borders, subtle left-accent bars or soft-tinted dashed stage zones), smooth labeled directional arrows with white-halo pills, "
        "and bespoke inline `<svg>` micro-illustrations, mini charts/curves/matrices, and clean domain icons so the result looks like a true top-journal graphic rather than a plain PPT diagram.\n"
        f"- **Exact Print Footprint Lock**: Keep exact width `{width_mm:.1f}mm` ({width_pt:.1f}pt = {css_w} CSS px) and target height `{eff_h_mm:.1f}mm` (~{css_h} CSS px, stay within ±4mm of `{eff_h_mm:.1f}mm`) "
        "so switching versions NEVER shifts the paper's LaTeX pagination.\n\n"
        f"## Artist Craft Lens\n"
        f"- Lens: {role.title} ({role.emphasis})\n"
        f"- {role.guidance}\n"
        f"{ref_note}"
        f"{tpl_note}"
        f"{illustrate_note}\n"
        "## Execution Workflow (Mandatory Tool Loop)\n"
        "Work strictly inside your current directory.\n"
        + "\n".join(inspect_steps)
        + "\n"
        "3. Write a concise 4-line redesign plan comparing what visual language and topology improvements you are making over `current_before.png` in `plan.md`, and keep a concise publication caption in `caption.tex`.\n"
        "4. Write one clean-slate self-contained HTML+CSS+SVG document into `picture.html` declaring:\n"
        f"   `@page {{ size: {width_mm:.1f}mm {eff_h_mm:.1f}mm; margin: 0; }}` and "
        f"`body {{ width: {width_mm:.1f}mm; height: {eff_h_mm:.1f}mm; margin: 0; padding: 6px; box-sizing: border-box; overflow: hidden; background: var(--canvas-bg, #fff); }}`.\n"
        "   Run `python printpage.py picture.html` via Bash.\n"
        f"{vision_verify}\n"
        "   Iterate until `STATUS: PASS` (1 page only, zero blocking errors, HTML & scaled SVG text >= 8.2pt, WCAG contrast >= 4.5:1, balanced whitespace with blank_bottom <= 22%).\n"
        "6. Finish with a <=4-line summary of the concrete visual improvements made over the current version.\n\n"
        "## Scientific Color System (Live Palette & Colormap Linkage)\n"
        f"{_format_color_block(color_ctx)}\n"
        "## Publication Craft & Editable Standards\n"
        "- Use proper italic math variables, `<sub>`/`<sup>`, CSS fractions, or KaTeX `$...$`; NEVER leak raw LaTeX (`\\textbf`, `\\mathrm`) or ASCII math (`x_ij`).\n"
        "- Tag editable blocks with `data-edit=\"card|badge|text|formula|illustration|arrow\"` (semantic drag handle only — never forces a boxed card visual!) and aligned groups with `data-align-col` / `data-align-row`.\n"
        "- Strictly NO outer '图 X'/'Fig. X', NO internal pipeline terms (`TASK_CONTRACT`, `DATA_FREEZE`, `U3_DIGEST`, `台账`), NO truncated `…`, NO fabricated numbers.\n\n"
        f"## Target Figure\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n\n"
        f"Paper context excerpt (full text in `paper/context.md`):\n{context_text[:2800]}\n"
    )


PRINTTIKZ_SCRIPT = r'''"""Local XeLaTeX/TikZ vector mechanism compiler and geometry audit helper."""
from __future__ import annotations

import json
import sys
from pathlib import Path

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
) -> str:
    """Build a dedicated publication-grade Matplotlib physical/geometric mechanism schematic prompt."""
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
            "- **STAGED GEOMETRIC TEMPLATE (`chart_template_ref.py`)**: FIRST read `chart_template_ref.py` in your current directory! "
            "Use its proven multi-panel physical cutaway / cross-section / control-volume layout as your foundation, and enrich it "
            "with THIS paper's exact physical geometry, boundary conditions, coordinate labels, and dual-direction flux/force arrows.\n"
            if has_chart_template_ref
            else "- Build a rich multi-panel publication-grade vector physical schematic matching this engineering archetype.\n"
        )
        ref_block = (
            "\n## Matched Physical Mechanism Template\n"
            f"- Template: `{matched_chart_recipe.get('id')}` — {matched_chart_recipe.get('name') or ''}\n"
            f"{ref_line}"
        )

    return (
        "You are a mathematical physics illustrator drawing ONE publication-grade vector physical/geometric mechanism "
        "schematic in standalone Matplotlib (`plot.py`, Nature / ASME / SIAM caliber).\n\n"
        "## Visual Excellence Standards (Rich Multi-Layer Physical Geometry, ZERO Formula-Wall Boxes!)\n"
        "1. **Two-Panel Complementary Physical Composition (85%+ Canvas Dedicated to Geometry!)**:\n"
        "   - Prefer a clean 2-panel composition — e.g. **(a) Macroscopic 3D/Longitudinal Geometry** (axial cutaway, dimensions "
        "`L`, `R_0`, symmetry axis, external flow/forcing arrows, optional small end-view cross-section) paired with **(b) Zoomed "
        "Cross-Section / Annular Control Volume / Local Discretization** (concentric layers/shells, radial coordinate `r`, node "
        "interfaces `r_{i-1/2}, r_{i+1/2}`, multi-arrow radial inward heat/driving flux AND outward mass/moisture flux in two "
        "contrasting vivid colors from `get_palette('auto')`).\n"
        "   - Leave pure `#FFFFFF` background, NO outer figure title/number ('图 X'/'Fig. X'), NO `fig.suptitle()`, and NO heavy outer frame.\n"
        "2. **STRICTLY FORBID Bulky Bottom Equation Boxes (`formula walls`)**:\n"
        "   - NEVER put a large multi-row bordered equation box at the bottom eating 25–35% of the figure!\n"
        "   - Instead, place short governing/boundary expressions directly beside their physical arrows or boundaries (e.g., "
        "`$h(T_\\infty - T_s)$`, `$h_m(C_s - C_\\infty)$`, `$-k\\partial T/\\partial r$`, `$-D\\partial C/\\partial r$`), a concise "
        "1-line symmetry note under the cross-section (`中心对称: $\\partial T/\\partial r = \\partial C/\\partial r = 0$`), and a crisp "
        "single-row bottom legend key for the arrow types.\n"
        "3. **Strict Sign & Direction Consistency**:\n"
        "   - Coordinate positive direction (`r`, `\\xi`, `z`), inward vs outward heat/mass/force arrows, and boundary formulas MUST "
        "match the exact sign conventions in `paper/context.md` (`MODEL_DESIGN.md` / `DERIVATION_LEDGER.md`)!\n"
        "4. **Zero Line-Through-Text & Crisp Typography**:\n"
        "   - Use `core.figures.plot_utils` (`get_palette('auto')`, `save_academic_figure`), clean sans/serif CJK fonts >= 8.5pt, "
        "and give EVERY label near lines/circles a clean white halo `bbox=dict(facecolor='white', alpha=0.90, edgecolor='none', pad=1.2)`.\n"
        "   - Push callouts into clean margin lanes with crisp leader arrows (`FancyArrowPatch` / `annotate`); `printplot.py` HARD-FAILS "
        "on `line_through_text`, `text_overlap`, and `text_crowding`!\n"
        f"5. **Exact Print Width**: `figsize=({w_in}, {h_in})` inches (`{width_mm:.1f}mm`, `{width_pt:.1f}pt`), saving vector PDF to "
        "`os.environ.get('NMA_FIG_OUT_PDF', 'picture.pdf')` via `save_academic_figure(fig, out_pdf, placed_width_mm=...)`.\n"
        f"{ref_block}\n"
        f"## Active Vivid Color System\n{_format_color_block(color_ctx)}\n"
        "## Execution Workflow\n"
        "Work strictly inside your current directory.\n"
        "1. Read `paper/context.md` (and `chart_template_ref.py` if present) to lock exact dimensions, symbols, boundary signs, and layers.\n"
        "2. Write concise `plan.md` (panel geometry & label lane coordinates) and `caption.tex` (concise noun phrase, no '图 X').\n"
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
) -> str:
    """Build a publication-grade XeLaTeX/TikZ prompt fusing rich multi-layer geometry & TeX math with vivid colors (no formula wall)."""
    repair_block = f"\n## Errors to Fix Strictly\n{repair_feedback}\n" if repair_feedback else ""
    inspect_step = (
        "5. Open `picture.png` with Read and inspect EVERY arrow, circle, leader line, and label pair for zero collisions.\n"
        if supports_vision
        else "5. Check `printtikz.py` output carefully for font size >= 8.2pt and zero `line_through_text` / `text_overlap` / `text_crowding` errors.\n"
    )
    return (
        "You are a mathematical physics illustrator drawing ONE crisp, publication-grade XeLaTeX/TikZ vector mechanism "
        "schematic (Nature / SIAM / ASME caliber) that combines rich multi-layer physical geometry & exact TeX math with clean, "
        "modern sans/Hei editorial labeling and vivid academic colors.\n\n"
        "## Auto-Injected Vivid Palette Colors & Clean Styles (Predefined by `printtikz.py`)\n"
        "- Vivid accent strokes & focal highlights: `c1` (primary geometry/structure), `c2` (thermal/flux/force accent), "
        "`c3` (mass/moisture/secondary field accent), `c4`, `c5`, `c6` — USE `c1`/`c2`/`c3` directly for colored labels & flux arrows; "
        "NEVER muddy warm accents into dull brown!\n"
        "- Soft fills & regions: `c1soft`, `c2soft`, `c3soft`, `c1tint`, `c2tint`, `panelbg` (#F8FAFC)\n"
        "- Neutral typography & structure: `ink` (#1E293B primary text), `muted` (#475569 parameter notes), `wire` (#64748B leader lines)\n"
        "- **MANDATORY PREDEFINED STYLES** (use these so typography is crisp, uniform, and collision-free):\n"
        "  * `panelt`: bold clean sans/Hei panel header `(a) ...`, `(b) ...` (placed in top header strip, never touching geometry)\n"
        "  * `lbl` / `lblc`: clean `\\sffamily\\footnotesize` callout label WITH built-in white halo (`fill=white, fill opacity=0.90`) so lines never slice text\n"
        "  * `subnote`: clean `\\sffamily\\scriptsize` muted secondary parameter note (e.g. `$h = 25\\,\\mathrm{W/(m^2\\cdot K)}$`)\n"
        "  * `leader`: thin dot-ended pointer line (`draw=wire, line width=0.65pt, -{Circle[...]}`)\n\n"
        "## Rich Multi-Layer Physical Craft & Strict Zero-Collision Layout (HARD-ENFORCED BY `printtikz.py`)\n"
        "1. Write ONLY the `\\begin{tikzpicture}...\\end{tikzpicture}` block into `diagram.tex` (do NOT override preamble fonts/colors).\n"
        "2. **Rich Complementary Two-Panel Geometry (85%+ Canvas = Physical Diagram, ZERO Bulky Bottom Equation Wall!)**:\n"
        "   - Dedicate the canvas to richly detailed physical/geometric illustration: e.g., **(a)** macroscopic axial/longitudinal cutaway "
        "(with length/radius dimensions, symmetry axis, surrounding convective arrows, and optional end-view cross-section) paired with "
        "**(b)** enlarged concentric annular control volume / radial cross-section or moving-boundary mapping featuring multi-arrow "
        "inward heat/driving flux (`c2`) AND outward mass/moisture flux (`c3`), radial nodes (`r_0, r_i, r_{i\\pm 1/2}, R_0`), and "
        "crisp inline boundary expressions directly beside their physical arrows.\n"
        "   - **STRICTLY FORBID bulky multi-row bottom equation boxes (`eqbox` formula walls)** that eat 25–35% of figure height! "
        "Keep at most 1 compact unboxed 1-line symmetry/discretization note or 1-row legend key below the geometry — never dump full PDE derivations into a giant bottom box.\n"
        "3. **Dedicated Non-Overlapping Zones & Sign Consistency**: Partition the ~14.5cm × 8.2cm canvas cleanly:\n"
        "   - Keep panel headers `(a)` / `(b)` in a clear top header band with >= 0.6cm vertical clearance above all shapes and labels.\n"
        "   - Place geometry in panel centers and push ALL text callouts into dedicated left/right margin lanes with `anchor=east` / "
        "`anchor=west` and >= 0.45cm vertical spacing between neighbors. NEVER crowd two independent text nodes side-by-side.\n"
        "   - Coordinate positive direction, flux arrow orientations, and boundary sign conventions MUST match `paper/context.md` strictly.\n"
        "4. **Strict Leader-Anchor Discipline (ZERO Line-Through-Text)**:\n"
        "   - Always name every callout node first (`\\node[lbl, anchor=east] (nHeat) at (...) {...};`) and start every leader/arrow strictly from its outer anchor "
        "(`\\draw[leader] (nHeat.east) -- (target);`). NEVER draw a line, axis, circle, or dotted centerline through any text node!\n"
        "   - Any short variable label (`$r$`, `$V_i$`, `$r_0=0$`) near a stroke MUST carry style `lbl` (white halo) AND be offset cleanly (`above=2pt` / `below=3pt`).\n"
        "5. **Uniform Typography & Clean Minimal Framing**:\n"
        "   - Keep ALL Chinese & English labels at consistent `\\footnotesize` / `\\small` (>= 8.5pt printed) using `lbl`/`panelt`/`subnote` "
        "with compact inline fractions (`\\tfrac{1}{2}` or `(r_{i+1/2}^2 - r_{i-1/2}^2)/2`). Pure white background, NO outer figure title/number ('图 X' / 'Fig. X'), NO heavy black outer border.\n"
        f"6. Target printed width ~{width_mm:.0f}mm (13.5–15.0cm TikZ width). `printtikz.py` HARD-FAILS (`STATUS: NEEDS_FIX`) on ANY `line_through_text`, `text_overlap`, or `text_crowding` — iterate until `STATUS: PASS`!\n\n"
        "## Execution Workflow\n"
        "Work strictly inside your current directory.\n"
        "1. Read `paper/context.md` to capture exact geometry, coordinate symbols, flux directions, and boundary conditions.\n"
        "2. Write concise `plan.md` (explicitly listing x/y coordinate zones for panels, shapes, flux arrows, and left/right label lanes) and `caption.tex` (no '图 X').\n"
        "3. Write rich, clean TikZ code into `diagram.tex` using `panelt`, `lbl`, `subnote`, `leader`, and vivid `c1`/`c2`/`c3`.\n"
        "4. Run `python printtikz.py diagram.tex` via Bash.\n"
        f"{inspect_step}"
        "6. If `STATUS: NEEDS_FIX` or any collision/crowding appears, shift label lanes/anchors immediately and re-run until `STATUS: PASS`. Reply in <= 4 lines.\n\n"
        f"## Target Mechanism Figure\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n\n"
        f"Paper context excerpt:\n{context_text[:3000]}\n"
        f"{repair_block}"
    )


def build_ai_diagram_spec_prompt(
    *,
    topic: str,
    section: str,
    caption: str,
    context_text: str,
    style: str = "schematic",
    lang: str = "zh",
) -> str:
    """Ask a text LLM to synthesize a crisp, strictly grounded flat-2D academic image-generation JSON spec."""
    is_arch = str(style).lower() == "architecture"
    style_hint = (
        "flat 2D academic methodology architecture diagram (left-to-right or layered modules, crisp orthogonal arrows, minimal pale zone tints)"
        if is_arch
        else "flat 2D Nature/Science physical/geometric mechanism schematic (cross-section / cutaway / control-volume / flux & force arrows / leader labels)"
    )
    lang_hint = (
        "Chinese labels MUST be short (2-8 Simplified Chinese characters each) plus concise math symbols like T(r,t), X(r,t), R; max 14 labels total."
        if str(lang).lower().startswith("zh")
        else "Concise English academic labels (2-5 words each) plus clean math symbols; max 18 labels total."
    )
    return (
        "Design a precise, strictly paper-grounded JSON specification for generating a publication-grade "
        f"{style_hint}.\n"
        f"Language rule: {lang_hint}\n"
        "STRICTLY AVOID: outer figure titles ('图 1'/'Figure 1'), sentence-long text, fake numerical data axes/ticks, "
        "3D glossy effects, or unverified numbers.\n\n"
        "Return ONLY valid JSON with this exact schema:\n"
        "{\n"
        f'  "style": "{"architecture" if is_arch else "schematic"}",\n'
        '  "aspect": "3:2",\n'
        '  "description": "<detailed English spatial/visual layout description for the illustrator: exact zones, geometric cutaway or modular flow, arrow directions, visual hierarchy, pure white background>",\n'
        '  "labels": ["<short label 1>", "<short label 2>", "..."]\n'
        "}\n\n"
        f"Target figure:\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n\n"
        f"Paper context:\n{context_text[:3600]}\n"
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
) -> str:
    """Build a current-figure-aware top-journal Matplotlib regeneration prompt enforcing minimal white-ground publication craft."""
    w_in = round(max(3.2, width_mm / 25.4), 2)
    h_in = round(max(2.0, (height_mm or width_mm * 0.58) / 25.4), 2)
    eff_h_mm = round(height_mm or width_mm * 0.58, 1)

    step1 = (
        "1. FIRST open `current_before.png` with `Read` so you SEE the current data figure visually "
        "(inspect chart form, axis labels, clutter, any forbidden internal titles/KPI pills/card borders, spacing, and visual hierarchy)."
        if (has_current_png and supports_vision)
        else "1. Inspect `base_draft.py` carefully to understand the current data chart."
    )
    step5 = (
        "5. Open the newly rendered `picture.png` with `Read` and visually compare it against `current_before.png` "
        "(verify: ZERO internal main title/suptitle, ZERO colored KPI pills or card borders, clean white ground, readable >= 8.5pt labels, "
        "zero clipping or overlap, and crisp publication aesthetics). Iterate until STATUS: PASS."
        if supports_vision
        else "5. Review all printplot.py audit messages and iterate until STATUS: PASS."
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
        tpl_ref_note = (
            f"## Optional Publication Chart Skeleton (`chart_template_ref.py`)\n"
            f"- Matched template: `{matched_chart_recipe.get('id')}` ({matched_chart_recipe.get('name') or ''}, {matched_chart_recipe.get('family') or ''}).\n"
            "- You may inspect `chart_template_ref.py` for clean publication-grade layout, spacing, and visual encoding techniques, "
            "while preserving 100% of `base_draft.py`'s real data loading and obeying all publication redlines above.\n\n"
        )

    user_block = _format_user_regen_directives(user_instruction, regions)
    return (
        f"You are regenerating Version {ver_num} of an existing scientific Matplotlib data figure for a top academic modeling paper.\n"
        "Create a **genuinely cleaner, publication-grade Matplotlib redesign ON TOP OF THE CURRENT FIGURE'S VERIFIED DATA** — "
        "upgrade the visual encoding (e.g., paired horizontal lollipop/dumbbell contrast, crisp diverging tornado/waterfall, "
        "aligned dual-panel comparison with shared axes, error/threshold clarity, or refined direct value encoding) while "
        "eliminating any PPT/dashboard clutter — NEVER merely swap colors!\n\n"
        f"{user_block}"
        f"{_format_data_publication_redlines(is_regenerate=True)}"
        f"{arch_note}"
        f"{tpl_ref_note}"
        "## Mandatory Tool Workflow\n"
        "Work strictly inside your current directory.\n"
        f"{step1}\n"
        "2. Read `base_draft.py` thoroughly. Preserve 100% of its real data loading and exact numerical calculations.\n"
        f"   - Resolve workspace files using `WORK = Path(os.environ.get('NMA_WORK_DIR', r'{work_dir_str}'))` (NEVER hardcode data arrays >= 6 numbers).\n"
        "3. Write the redesigned complete Python Matplotlib script to `plot.py`:\n"
        f"   - Lock exact figure print footprint: `figsize=({w_in}, {h_in})` inches (`{width_mm:.1f}mm x {eff_h_mm:.1f}mm`) so paper typesetting never shifts.\n"
        "   - Use `core.figures.plot_utils` (`get_palette('auto')`, `get_colormap()`, `declutter_axes`, `consolidate_shared_legends`, `auto_legend`, `save_academic_figure`).\n"
        "   - Remember: NO `plt.title()` on single-panel charts, NO `fig.suptitle()`, NO `auto_stat_note()` bordered KPI boxes unless explicitly requested by the user! Keep at most 2 concise single-line `#1E293B` annotations per panel.\n"
        "   - Honor `os.environ.get('NMA_FIG_OUT_PDF', 'picture.pdf')` when calling `save_academic_figure(fig, out_pdf)`.\n"
        "   - Ensure ALL printed fonts >= 8.5pt and zero overlapping/clipped labels.\n"
        "4. Run `python printplot.py plot.py` via Bash to execute the script and audit PDF geometry + AST data fidelity.\n"
        f"{step5}\n"
        "6. Finish with a <=3-line summary of what visual improvements you made over `current_before.png`.\n\n"
        f"## Active Scientific Color System\n{_format_color_block(color_ctx)}\n"
        f"## Target Figure\n- Topic: {topic}\n- Section: {section}\n- Caption intent: {caption}\n"
    )
