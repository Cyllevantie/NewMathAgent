"""Standalone XeLaTeX/TikZ vector mechanism figure compiler synchronized with active scientific palettes."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

import pymupdf

from core.figures.color_context import EffectiveColorContext, resolve_effective_color_context
from core.figures.html_export import check_pdf_geometry

_COMMON_XELATEX_PATHS: tuple[str, ...] = (
    # TeX Live (Windows)
    r"D:\texlive\2026\bin\windows\xelatex.exe",
    r"D:\texlive\2025\bin\windows\xelatex.exe",
    r"C:\texlive\2026\bin\windows\xelatex.exe",
    r"C:\texlive\2025\bin\windows\xelatex.exe",
    r"C:\texlive\2024\bin\windows\xelatex.exe",
    # MiKTeX (Windows lightweight auto-package distribution)
    r"C:\Program Files\MiKTeX\miktex\bin\x64\xelatex.exe",
    r"D:\MiKTeX\miktex\bin\x64\xelatex.exe",
    # macOS / Linux common paths
    "/Library/TeX/texbin/xelatex",
)


def _iter_candidate_xelatex_paths() -> list[Path]:
    """Build ordered candidate xelatex paths including user-local MiKTeX and TinyTeX installs."""
    cands: list[Path] = [Path(p) for p in _COMMON_XELATEX_PATHS]
    local_app = os.environ.get("LOCALAPPDATA", "").strip()
    roaming_app = os.environ.get("APPDATA", "").strip()
    home = Path.home()
    if local_app:
        cands.extend(
            [
                Path(local_app) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64" / "xelatex.exe",
                Path(local_app) / "MiKTeX" / "miktex" / "bin" / "x64" / "xelatex.exe",
                Path(local_app) / "TinyTeX" / "bin" / "windows" / "xelatex.exe",
            ]
        )
    if roaming_app:
        cands.extend(
            [
                Path(roaming_app) / "TinyTeX" / "bin" / "windows" / "xelatex.exe",
                Path(roaming_app) / "TinyTeX" / "bin" / "win32" / "xelatex.exe",
            ]
        )
    cands.extend(
        [
            home / ".TinyTeX" / "bin" / "windows" / "xelatex.exe",
            home / "Library" / "TinyTeX" / "bin" / "universal-darwin" / "xelatex",
            home / ".TinyTeX" / "bin" / "x86_64-linux" / "xelatex",
            home / ".TinyTeX" / "bin" / "aarch64-linux" / "xelatex",
        ]
    )
    return cands


@dataclass(frozen=True)
class TikzExportResult:
    """Result of compiling a standalone TikZ vector schematic to PDF, PNG, and optional SVG."""

    ok: bool
    pdf_path: str = ""
    png_path: str = ""
    svg_path: str = ""
    width_mm: float = 0.0
    height_mm: float = 0.0
    min_font_pt: float = 0.0
    geometry_issues: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""
    log_tail: str = ""


def find_xelatex() -> str | None:
    """Locate an installed xelatex binary on PATH, TeX Live, MiKTeX, or TinyTeX install locations."""
    found = shutil.which("xelatex")
    if found:
        return found
    for cand in _iter_candidate_xelatex_paths():
        if cand.is_file():
            return str(cand)
    return None


def _hex_no_hash(color: str, fallback: str = "1F4E79") -> str:
    cleaned = str(color or "").strip().lstrip("#")
    if re.fullmatch(r"[0-9A-Fa-f]{6}", cleaned):
        return cleaned.upper()
    return fallback


def _build_palette_latex_defs(color_ctx: EffectiveColorContext) -> str:
    slots = list(color_ctx.tokens.get("slots") or [])
    lines = [
        r"\definecolor{ink}{HTML}{1E293B}",
        r"\definecolor{muted}{HTML}{475569}",
        r"\definecolor{wire}{HTML}{64748B}",
        r"\definecolor{panelbg}{HTML}{F8FAFC}",
    ]
    for idx in range(1, 7):
        if idx - 1 < len(slots):
            sl = slots[idx - 1]
            solid = _hex_no_hash(str(sl.get("solid") or ""))
            tint = _hex_no_hash(str(sl.get("tint") or ""), "CBD5E1")
            soft = _hex_no_hash(str(sl.get("soft") or ""), "F1F5F9")
            # Keep accent ink vibrant instead of muddy dark brown/olive: mix 82% solid + 18% dark slate.
            ink = _hex_no_hash(str(sl.get("solid") or ""), "0F172A")
        else:
            solid, tint, soft, ink = "1F4E79", "93C5FD", "EFF6FF", "1F4E79"
        lines.append(rf"\definecolor{{c{idx}}}{{HTML}}{{{solid}}}")
        lines.append(rf"\definecolor{{c{idx}tint}}{{HTML}}{{{tint}}}")
        lines.append(rf"\definecolor{{c{idx}soft}}{{HTML}}{{{soft}}}")
        lines.append(rf"\colorlet{{c{idx}ink}}{{c{idx}!84!ink}}")
    return "\n".join(lines)


_TIKZ_SHARED_STYLES = (
    "\\tikzset{\n"
    "  >=Stealth,\n"
    "  line cap=round,\n"
    "  line join=round,\n"
    "  panelt/.style={font=\\sffamily\\small\\bfseries, text=ink, anchor=west, inner sep=1pt},\n"
    "  lbl/.style={font=\\sffamily\\footnotesize, text=ink, align=left, inner sep=1pt},\n"
    "  lblc/.style={lbl, align=center},\n"
    "  symlbl/.style={font=\\sffamily\\footnotesize, text=ink, align=center, fill=white, fill opacity=0.88, text opacity=1, inner sep=0.6pt, rounded corners=0.8pt},\n"
    "  subnote/.style={font=\\sffamily\\scriptsize, text=muted, align=left, inner sep=0.8pt},\n"
    "  eqbox/.style={draw=c1!35, fill=panelbg, rounded corners=3pt, inner sep=4.5pt, font=\\footnotesize, text=ink, align=center},\n"
    "  leader/.style={draw=wire, line width=0.65pt, -{Circle[length=3pt,width=3pt]}, shorten >=1pt}\n"
    "}\n"
)


def wrap_tikz_document(
    tikz_source: str,
    *,
    color_ctx: EffectiveColorContext,
    lang: str = "zh",
) -> str:
    """Wrap raw TikZ body into a standalone XeLaTeX document combining crisp sans/Hei labels with TeX math."""
    src = str(tikz_source or "").strip()
    if r"\documentclass" in src:
        # Inject active palette color definitions & clean styles right before \begin{document} if missing
        inject_parts: list[str] = []
        if r"\definecolor{c1}" not in src:
            inject_parts.append(_build_palette_latex_defs(color_ctx))
        if "panelt/.style" not in src:
            inject_parts.append(_TIKZ_SHARED_STYLES)
        if inject_parts and r"\begin{document}" in src:
            src = src.replace(r"\begin{document}", "\n".join(inject_parts) + "\n\\begin{document}", 1)
        return src

    if r"\begin{tikzpicture}" not in src:
        src = "\\begin{tikzpicture}[>=Stealth, line cap=round, line join=round]\n" + src + "\n\\end{tikzpicture}"

    cjk_block = (
        "\\usepackage[UTF8]{ctex}\n"
        "\\IfFontExistsTF{Times New Roman}{\\setmainfont{Times New Roman}}{}\n"
        "\\IfFontExistsTF{Arial}{\\setsansfont{Arial}}{}\n"
        "\\IfFontExistsTF{Microsoft YaHei}{\\setCJKsansfont{Microsoft YaHei}}{"
        "\\IfFontExistsTF{SimHei}{\\setCJKsansfont{SimHei}}{}}\n"
        if str(lang).lower().startswith("zh")
        else (
            "\\usepackage{fontspec}\n"
            "\\IfFontExistsTF{Times New Roman}{\\setmainfont{Times New Roman}}{}\n"
            "\\IfFontExistsTF{Arial}{\\setsansfont{Arial}}{}\n"
        )
    )
    palette_defs = _build_palette_latex_defs(color_ctx)
    return (
        "\\documentclass[tikz,border=6pt]{standalone}\n"
        f"{cjk_block}"
        "\\usepackage{amsmath,amssymb,bm}\n"
        "\\usepackage{xcolor}\n"
        "\\usetikzlibrary{arrows.meta,positioning,calc,shapes.geometric,shapes.arrows,"
        "decorations.pathreplacing,decorations.markings,patterns,fit,backgrounds,angles,quotes}\n"
        f"{palette_defs}\n"
        f"{_TIKZ_SHARED_STYLES}"
        "\\begin{document}\n"
        f"{src}\n"
        "\\end{document}\n"
    )


def export_tikz_to_pdf(
    tikz_source_or_path: str | Path,
    out_pdf: Path | str,
    *,
    width_mm: float = 160.0,
    lang: str = "zh",
    palette: str | None = None,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
    out_png: Path | str | None = None,
    out_svg: Path | str | None = None,
    dpi: int = 220,
    timeout_s: float = 45.0,
) -> TikzExportResult:
    """Compile a standalone TikZ diagram with XeLaTeX into vector PDF, 220dpi PNG, and optional SVG."""
    xelatex = find_xelatex()
    if not xelatex:
        return TikzExportResult(ok=False, error="xelatex not installed on this machine; cannot compile TikZ.")

    if isinstance(tikz_source_or_path, Path) or (
        isinstance(tikz_source_or_path, str)
        and "\n" not in tikz_source_or_path
        and Path(tikz_source_or_path).is_file()
    ):
        raw_tex = Path(tikz_source_or_path).read_text(encoding="utf-8-sig", errors="replace")
    else:
        raw_tex = str(tikz_source_or_path or "")

    if not raw_tex.strip():
        return TikzExportResult(ok=False, error="Empty TikZ source.")

    color_ctx = resolve_effective_color_context(
        palette_id=palette,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        config_dir=config_dir,
        respect_env=True,
        inherit_ui_prefs=False,
    )
    full_tex = wrap_tikz_document(raw_tex, color_ctx=color_ctx, lang=lang)

    pdf_dst = Path(out_pdf).resolve()
    pdf_dst.parent.mkdir(parents=True, exist_ok=True)
    png_dst = Path(out_png).resolve() if out_png else pdf_dst.with_suffix(".png")
    svg_dst = Path(out_svg).resolve() if out_svg else pdf_dst.with_suffix(".svg")

    with tempfile.TemporaryDirectory(prefix="nma_tikz_") as tmp:
        tmp_dir = Path(tmp)
        tex_file = tmp_dir / "diagram.tex"
        tex_file.write_text(full_tex, encoding="utf-8")

        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        try:
            proc = subprocess.run(
                [xelatex, "-interaction=nonstopmode", "-halt-on-error", "diagram.tex"],
                cwd=str(tmp_dir),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return TikzExportResult(ok=False, error=f"xelatex compilation timed out after {timeout_s:.0f}s.")
        except OSError as exc:
            return TikzExportResult(ok=False, error=f"Failed to launch xelatex: {exc}")

        built_pdf = tmp_dir / "diagram.pdf"
        if proc.returncode != 0 or not built_pdf.is_file():
            log_file = tmp_dir / "diagram.log"
            log_txt = (
                log_file.read_text(encoding="utf-8", errors="replace")[-1200:]
                if log_file.is_file()
                else (proc.stdout or proc.stderr or "")[-1200:]
            )
            err_lines = [ln for ln in log_txt.splitlines() if ln.startswith("!") or "Error" in ln]
            err_summary = "; ".join(err_lines[:3]) or f"xelatex exited with code {proc.returncode}"
            return TikzExportResult(ok=False, error=err_summary, log_tail=log_txt)

        shutil.copy2(built_pdf, pdf_dst)

        # Render high-DPI PNG preview and optional SVG via PyMuPDF
        try:
            with pymupdf.open(str(pdf_dst)) as doc:
                if len(doc) == 0:
                    return TikzExportResult(ok=False, error="Compiled TikZ PDF has 0 pages.")
                page = doc[0]
                page.get_pixmap(dpi=dpi).save(str(png_dst))
                try:
                    # Outline TeX math & CJK glyphs as exact vector paths so browsers never show Computer Modern
                    # fallback fonts or &#xfffd; tofu for CMEX/CMSY math delimiters in Figure Workbench.
                    svg_str = page.get_svg_image(text_as_path=True)
                    if svg_str:
                        svg_str = svg_str.replace(' data-text="&#xfffd;"', "").replace(' data-text="\ufffd"', "")
                        svg_dst.write_text(svg_str, encoding="utf-8")
                except Exception:
                    pass
        except Exception as exc:
            return TikzExportResult(ok=False, error=f"Failed to rasterize compiled TikZ PDF: {exc}")

    geom = check_pdf_geometry(pdf_dst, expected_width_mm=float(width_mm or 160.0))
    return TikzExportResult(
        ok=True,
        pdf_path=str(pdf_dst),
        png_path=str(png_dst),
        svg_path=str(svg_dst) if svg_dst.is_file() else "",
        width_mm=float(geom.get("width_mm") or 0.0),
        height_mm=float(geom.get("height_mm") or 0.0),
        min_font_pt=float(geom.get("min_font_pt") or 0.0),
        geometry_issues=list(geom.get("issues") or []),
    )
