"""Publication-grade designed table studio: soft tinted headers, micro-bars, best/second emphasis, vector PDF/PNG + LaTeX."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any, Sequence

from core.contracts.app_paths import AppPaths
from core.figures.checker import contest_page_width
from core.figures.color_context import EffectiveColorContext, resolve_effective_color_context
from core.figures.html_export import export_html_to_pdf
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_text

_TABLE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_NUM_PARSE_RE = re.compile(r"[-+]?\d[\d,]*(?:\.\d+)?")


def _try_parse_number(val: Any) -> float | None:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return float(val)
    m = _NUM_PARSE_RE.search(str(val or ""))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", ""))
    except ValueError:
        return None


_LATEX_ESCAPE_MAP = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}",
}
_LATEX_ESCAPE_RE = re.compile("|".join(re.escape(k) for k in _LATEX_ESCAPE_MAP))


def _latex_escape(text: str) -> str:
    return _LATEX_ESCAPE_RE.sub(lambda m: _LATEX_ESCAPE_MAP[m.group(0)], str(text or ""))


def render_designed_table(
    ws: WorkspacePaths,
    *,
    table_id: str,
    title: str,
    columns: Sequence[str],
    rows: Sequence[Sequence[Any]],
    caption: str = "",
    higher_is_better: Sequence[bool | None] | None = None,
    inline_bar_cols: Sequence[int] | None = None,
    highlight_rows: Sequence[int] | None = None,
    width_mm: float | None = None,
    palette_id: str | None = None,
    cmap_id: str | None = None,
    app_paths: AppPaths | None = None,
    config_dir: Path | None = None,
) -> dict[str, Any]:
    """Render a publication-grade designed table into HTML, vector PDF, 220dpi PNG, and LaTeX booktabs .tex."""
    if not _TABLE_ID_RE.fullmatch(table_id):
        raise ValueError(f"Invalid table_id: {table_id!r}")
    if not columns or not rows:
        raise ValueError("Table requires non-empty columns and rows.")

    eff_width = float(width_mm or contest_page_width(ws))
    color_ctx: EffectiveColorContext = resolve_effective_color_context(
        palette_id=palette_id,
        cmap_id=cmap_id,
        ws=ws,
        app_paths=app_paths,
        config_dir=config_dir,
        respect_env=True,
    )
    n_cols = len(columns)
    n_rows = len(rows)
    bar_set = set(int(c) for c in (inline_bar_cols or ()))
    hl_row_set = set(int(r) for r in (highlight_rows or ()))

    # Identify best and second-best cells per numeric column
    col_nums: list[list[float | None]] = [
        [_try_parse_number(rows[r][c] if c < len(rows[r]) else "") for r in range(n_rows)]
        for c in range(n_cols)
    ]
    best_idx: dict[int, int] = {}
    second_idx: dict[int, int] = {}
    col_max: dict[int, float] = {}

    for c in range(n_cols):
        direction = (
            higher_is_better[c]
            if (higher_is_better is not None and c < len(higher_is_better))
            else (True if c > 0 else None)
        )
        pairs = [(r, v) for r, v in enumerate(col_nums[c]) if v is not None]
        if len(pairs) >= 2:
            col_max[c] = max(abs(v) for _, v in pairs) or 1.0
            if direction is not None:
                ranked = sorted(pairs, key=lambda kv: kv[1], reverse=bool(direction))
                best_idx[c] = ranked[0][0]
                if len(ranked) >= 2 and ranked[1][1] != ranked[0][1]:
                    second_idx[c] = ranked[1][0]

    # Build publication HTML table (zero vertical rules, pale tinted header, subtle zebra stripes, optional micro-bars)
    est_height_mm = round(max(36.0, min(180.0, 15.0 + n_rows * 8.2)), 1)
    header_cells = "".join(
        f'<th class="{"num" if c > 0 else "txt"}">{html.escape(str(col))}</th>'
        for c, col in enumerate(columns)
    )
    body_rows_html: list[str] = []
    for r, row in enumerate(rows):
        row_cls = "hl-row" if r in hl_row_set else ("alt" if r % 2 == 1 else "")
        tds: list[str] = []
        for c in range(n_cols):
            val = str(row[c] if c < len(row) else "")
            num_val = col_nums[c][r]
            cell_cls = "num" if (c > 0 and num_val is not None) else "txt"
            inner = html.escape(val)
            if best_idx.get(c) == r:
                inner = f'<strong class="best">{inner}</strong>'
            elif second_idx.get(c) == r:
                inner = f'<span class="second">{inner}</span>'
            if c in bar_set and num_val is not None and col_max.get(c, 0.0) > 0:
                pct = max(4.0, min(100.0, abs(num_val) / col_max[c] * 100.0))
                inner = (
                    '<div class="bar-cell">'
                    f'<span class="bar-track"><span class="bar-fill" style="width:{pct:.1f}%"></span></span>'
                    f'<span class="bar-val">{inner}</span>'
                    "</div>"
                )
            tds.append(f'<td class="{cell_cls}">{inner}</td>')
        body_rows_html.append(f'<tr class="{row_cls}">{"".join(tds)}</tr>')

    html_doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>{html.escape(title)}</title>
<style>
@page {{ size: {eff_width:.1f}mm {est_height_mm:.1f}mm; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{
  margin: 0; padding: 4px 6px; width: {eff_width:.1f}mm;
  font-family: 'Lexend', 'Microsoft YaHei', 'PingFang SC', sans-serif;
  background: var(--canvas-bg, #ffffff); color: var(--ink-primary, #111827);
  font-size: 11.5px; line-height: 1.35;
}}
table.pub-table {{
  width: 100%; border-collapse: collapse; table-layout: auto;
  border-top: 1.8px solid var(--c1-ink, #0f172a);
  border-bottom: 1.8px solid var(--c1-ink, #0f172a);
}}
thead tr {{
  background: var(--c1-tint, #dbeafe);
  border-bottom: 1.1px solid var(--c1, #1d4e89);
}}
th {{
  padding: 6px 8px; font-weight: 700; font-size: 11.5px;
  color: var(--c1-ink, #0f172a); white-space: nowrap;
}}
td {{ padding: 5.5px 8px; font-size: 11.5px; border-bottom: 0.5px solid #e5e7eb; }}
tbody tr:last-child td {{ border-bottom: none; }}
tbody tr.alt {{ background: var(--c1-soft, #f8fafc); }}
tbody tr.hl-row {{ background: var(--c2-soft, #ecfdf5); font-weight: 600; }}
th.txt, td.txt {{ text-align: left; }}
th.num, td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.best {{ color: var(--c1-ink, #0f172a); font-weight: 700; }}
.second {{ text-decoration: underline; text-underline-offset: 2px; color: var(--c2-ink, #0f766e); }}
.bar-cell {{ display: inline-flex; align-items: center; justify-content: flex-end; gap: 6px; width: 100%; }}
.bar-track {{ width: 42px; height: 6px; background: #e2e8f0; border-radius: 3px; overflow: hidden; flex-shrink: 0; }}
.bar-fill {{ display: block; height: 100%; background: var(--c1, #1d4e89); border-radius: 3px; }}
.bar-val {{ min-width: 34px; text-align: right; }}
</style>
</head>
<body data-palette="{html.escape(color_ctx.palette_id)}">
<table class="pub-table" data-edit="card">
  <thead><tr>{header_cells}</tr></thead>
  <tbody>
    {"".join(body_rows_html)}
  </tbody>
</table>
</body>
</html>
"""

    # Also build clean LaTeX booktabs snippet
    col_spec = "l" + "r" * max(0, n_cols - 1)
    tex_lines = [
        "% Auto-generated publication table (booktabs, zero vertical rules)",
        r"\begin{table}[htbp]",
        r"\centering",
        rf"\caption{{{_latex_escape(caption or title)}}}",
        rf"\label{{tab:{table_id}}}",
        rf"\begin{{tabular}}{{{col_spec}}}",
        r"\toprule",
        " & ".join(rf"\textbf{{{_latex_escape(str(c))}}}" for c in columns) + r" \\",
        r"\midrule",
    ]
    for r, row in enumerate(rows):
        cells: list[str] = []
        for c in range(n_cols):
            val = _latex_escape(str(row[c] if c < len(row) else ""))
            if best_idx.get(c) == r:
                val = rf"\textbf{{{val}}}"
            elif second_idx.get(c) == r:
                val = rf"\underline{{{val}}}"
            cells.append(val)
        tex_lines.append(" & ".join(cells) + r" \\")
    tex_lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])

    out_dir = ws.figures_dir / "tables"
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path = out_dir / f"{table_id}.html"
    tex_path = out_dir / f"{table_id}.tex"
    pdf_path = out_dir / f"{table_id}.pdf"
    png_path = out_dir / f"{table_id}.png"

    atomic_write_text(html_path, html_doc)
    atomic_write_text(tex_path, "\n".join(tex_lines))

    exp = export_html_to_pdf(
        html_path,
        pdf_path,
        width_mm=eff_width,
        height_mm=None,
        palette=color_ctx.palette_id,
        custom_colors=list(color_ctx.raw_colors),
        alpha_pct=color_ctx.alpha_pct,
        cmap_id=color_ctx.cmap_id,
        custom_cmap_stops=list(color_ctx.cmap_stops),
        config_dir=color_ctx.config_dir,
        out_png=png_path,
        dpi=220,
        preserve_html_height=True,
        run_dom_audit=True,
        max_aspect_ratio=1.6,
    )
    return {
        "ok": exp.ok,
        "table_id": table_id,
        "title": title,
        "caption": caption or title,
        "palette_id": color_ctx.palette_id,
        "html_path": html_path.relative_to(ws.root).as_posix(),
        "tex_path": tex_path.relative_to(ws.root).as_posix(),
        "pdf_path": pdf_path.relative_to(ws.root).as_posix() if pdf_path.is_file() else "",
        "png_path": png_path.relative_to(ws.root).as_posix() if png_path.is_file() else "",
        "width_mm": exp.width_mm,
        "height_mm": exp.height_mm,
        "min_font_pt": exp.min_font_pt,
        "issues": exp.geometry_issues,
        "error": exp.error,
    }
