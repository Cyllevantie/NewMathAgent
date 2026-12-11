"""Custom LaTeX contest template ingestor: inspect .tex/.cls geometry and emit a template manifest."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

_PAPER_WIDTH_MM = {
    "a4paper": 210.0,
    "letterpaper": 215.9,
}
_UNIT_TO_MM = {
    "mm": 1.0,
    "cm": 10.0,
    "in": 25.4,
    "pt": 25.4 / 72.27,
}
_LENGTH_RE = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*(mm|cm|in|pt)", re.IGNORECASE)
_GEOM_RE = re.compile(r"\\(?:geometry|usepackage\[([^\]]*)\]\{geometry\})(?:\{([^}]*)\})?", re.IGNORECASE)
_CJK_CLASS_RE = re.compile(r"(?:ctex|cumcm|xeCJK|zhnumber)", re.IGNORECASE)


def _parse_mm(raw: str) -> float | None:
    m = _LENGTH_RE.search(raw or "")
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2).lower()
    return round(val * _UNIT_TO_MM[unit], 2)


def inspect_latex_template(source_dir: Path) -> dict[str, Any]:
    """Inspect .tex/.cls/.sty files in source_dir and infer language, page_width_mm, and geometry margins."""
    src = source_dir.resolve()
    tex_texts: list[str] = []
    entry_tex = ""
    for ext in ("*.tex", "*.cls", "*.sty"):
        for path in sorted(src.rglob(ext)):
            content = path.read_text(encoding="utf-8", errors="replace")
            tex_texts.append(content)
            if path.suffix.lower() == ".tex" and "\\documentclass" in content and not entry_tex:
                entry_tex = path.relative_to(src).as_posix()

    combined = "\n".join(tex_texts)
    is_zh = bool(_CJK_CLASS_RE.search(combined))
    paper_width = _PAPER_WIDTH_MM["letterpaper"] if "letterpaper" in combined.lower() else _PAPER_WIDTH_MM["a4paper"]

    margins: dict[str, float] = {}
    for m in _GEOM_RE.finditer(combined):
        spec = (m.group(1) or "") + "," + (m.group(2) or "")
        for key in ("left", "right", "top", "bottom", "hmargin", "margin", "textwidth"):
            km = re.search(rf"\b{key}\s*=\s*([^,\]]+)", spec, re.IGNORECASE)
            if km:
                parsed = _parse_mm(km.group(1))
                if parsed is not None:
                    margins[key.lower()] = parsed

    if "textwidth" in margins:
        page_width_mm = margins["textwidth"]
    else:
        left = margins.get("left", margins.get("hmargin", margins.get("margin", 25.0)))
        right = margins.get("right", margins.get("hmargin", margins.get("margin", 25.0)))
        page_width_mm = round(max(100.0, paper_width - left - right), 1)

    return {
        "entry_tex": entry_tex or "main.tex",
        "lang": "zh" if is_zh else "en",
        "code_comment_lang": "zh" if is_zh else "en",
        "page_width_mm": page_width_mm,
        "paper_width_mm": paper_width,
        "margins_mm": margins,
    }


def ingest_custom_template(
    source_dir: Path,
    dest_root: Path,
    *,
    template_id: str,
    name: str = "",
    ai_statement_mode: str = "standalone_pdf",
    page_limit: int = 25,
) -> dict[str, Any]:
    """Copy a user LaTeX template directory into templates/<template_id>/ and write manifest + writing guide."""
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "", template_id.strip().lower())
    if not safe_id:
        raise ValueError(f"Invalid template_id: {template_id!r}")
    src = source_dir.resolve()
    if not src.is_dir():
        raise FileNotFoundError(f"Template source directory not found: {src}")

    info = inspect_latex_template(src)
    target = (dest_root.resolve() / safe_id).resolve()
    latex_dst = target / "latex"
    latex_dst.mkdir(parents=True, exist_ok=True)
    for item in src.rglob("*"):
        if item.is_file():
            rel = item.relative_to(src)
            dst = latex_dst / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, dst)

    manifest = {
        "contest_id": safe_id,
        "name": name.strip() or safe_id.upper(),
        "lang": info["lang"],
        "page_width_mm": info["page_width_mm"],
        "page_limit": int(page_limit),
        "ai_statement_mode": ai_statement_mode if ai_statement_mode in ("in_paper", "standalone_pdf", "both") else "standalone_pdf",
        "code_comment_lang": info["code_comment_lang"],
        "entry_tex": info["entry_tex"],
        "margins_mm": info["margins_mm"],
    }
    (target / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    guide_path = target / "writing_guide.md"
    if not guide_path.is_file():
        guide_path.write_text(
            f"# {manifest['name']} Writing Guide\n\n"
            f"- Language: `{manifest['lang']}`\n"
            f"- Printable text width: `{manifest['page_width_mm']} mm`\n"
            f"- Code comment language: `{manifest['code_comment_lang']}`\n"
            f"- AI statement mode: `{manifest['ai_statement_mode']}`\n"
            f"- Entry TeX: `{manifest['entry_tex']}`\n",
            encoding="utf-8",
        )
    return {"ok": True, "template_dir": str(target), "manifest": manifest}
