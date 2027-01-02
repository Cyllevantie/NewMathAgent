"""Inspect, assemble and trial-compile a self-contained contest package."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import fitz

from core.contracts.app_paths import AppPaths
from core.runner.latex_runtime import find_xelatex, xelatex_command, xelatex_environment, xelatex_failure
from core.contracts.schemas import ContestProfile
from lib.paper_structure import assemble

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
_COMMENT = re.compile(r"(?<!\\)%[^\r\n]*")
_DOCUMENT = re.compile(r"\\begin\s*\{document\}(.*?)\\end\s*\{document\}", re.S)
_BUILD_EXTENSIONS = {".aux", ".log", ".out", ".toc", ".fls", ".xdv", ".fdb_latexmk"}


def _uncomment(text: str) -> str:
    return _COMMENT.sub(lambda m: " " * len(m.group()), text)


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
    entries: list[Path] = []
    for ext in ("*.tex", "*.cls", "*.sty"):
        for path in sorted(src.rglob(ext)):
            if path.is_symlink() or not path.resolve().is_relative_to(src):
                raise ValueError("Template inputs must be regular files below the source directory.")
            content = _uncomment(path.read_text(encoding="utf-8-sig", errors="replace"))
            tex_texts.append(content)
            if path.suffix.lower() == ".tex" and re.search(r"\\documentclass\b", content):
                entries.append(path.relative_to(src))
    if not entries:
        raise ValueError("No TeX entry containing a document class was found.")
    entry = min(entries, key=lambda p: (len(p.parts), p.name.lower() != "main.tex", p.as_posix()))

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
        "entry_tex": entry.as_posix(),
        "lang": "zh" if is_zh else "en",
        "code_comment_lang": "zh" if is_zh else "en",
        "page_width_mm": page_width_mm,
        "paper_width_mm": paper_width,
        "margins_mm": margins,
    }


def _stage_latex(entry: Path, latex: Path) -> None:
    """Extract the editable document body and retain local classes, figures and styles."""
    latex.mkdir(parents=True)
    for item in entry.parent.rglob("*"):
        if item.is_symlink() or not item.resolve().is_relative_to(entry.parent):
            raise ValueError("A linked template input cannot be copied into the package.")
        if not item.is_file() or item == entry or item.suffix.lower() in _BUILD_EXTENSIONS:
            continue
        if item.name.lower() in {"main.pdf", entry.with_suffix(".pdf").name.lower()}:
            continue
        target = latex / item.relative_to(entry.parent)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(item, target)

    text = entry.read_text(encoding="utf-8-sig")
    match = _DOCUMENT.search(_uncomment(text))
    if not match:
        raise ValueError("The entry must contain a complete document environment.")
    body = text[match.start(1):match.end(1)]
    main = text[:match.start(1)] + "\n\\input{paper-structure}\n" + text[match.end(1):]
    structure = latex / "paper-structure.tex"
    if structure.is_file():
        # Keep a supplied section order as a distinct input to avoid including the generated file recursively.
        structure.rename(latex / "provided-structure.tex")
        body = re.sub(r"(\\input\s*\{)paper-structure(\.tex)?\}", r"\1provided-structure}", body)
    body_path = latex / "contest-body.tex"
    if body_path.exists() or (latex / "main.tex").exists():
        raise ValueError("Conflicting template files named main.tex or contest-body.tex.")
    body_path.write_text(body, encoding="utf-8")
    (latex / "main.tex").write_text(main, encoding="utf-8")


def _compile_trial(latex: Path, trial: Path) -> dict[str, Any]:
    """Compile a disposable copy and measure its real text width and page count."""
    engine = find_xelatex()
    if not engine:
        raise ValueError("XeLaTeX is required to verify a template.")
    shutil.copytree(latex, trial)
    main = trial / "main.tex"
    source = main.read_text(encoding="utf-8")
    document = _DOCUMENT.search(_uncomment(source))
    if document is None:
        raise ValueError("The assembled entry has no document environment.")
    offset = document.start(1)
    probe = "\n\\typeout{NMA-WIDTH=\\the\\textwidth}\n"
    main.write_text(source[:offset] + probe + source[offset:], encoding="utf-8")
    try:
        env = xelatex_environment(engine)
        env.update(TEXMFOUTPUT=str(trial), TEMP=str(trial), TMP=str(trial))
        proc = subprocess.run(
            xelatex_command(engine, "main.tex"),
            cwd=trial, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=60, encoding="utf-8", errors="replace",
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError("Template compilation did not finish.") from exc
    pdf = trial / "main.pdf"
    if proc.returncode or not pdf.is_file():
        detail = xelatex_failure(proc.stdout, "", proc.returncode)
        raise ValueError(f"Template failed XeLaTeX verification. {detail[:200]}")
    try:
        with fitz.open(pdf) as document_pdf:
            if not document_pdf.is_pdf or document_pdf.page_count < 1 or document_pdf.is_repaired:
                raise ValueError("Template produced no usable pages.")
            pages = document_pdf.page_count
            paper_width = round(document_pdf[0].rect.width * 25.4 / 72, 1)
    except (RuntimeError, ValueError) as exc:
        raise ValueError("Template produced an invalid PDF.") from exc
    width = re.search(r"^NMA-WIDTH=([0-9.]+)pt", proc.stdout, re.MULTILINE)
    if not width:
        raise ValueError("Template did not report its text width.")
    return {
        "engine": "xelatex", "verified": True, "pages": pages,
        "page_width_mm": round(float(width.group(1)) * _UNIT_TO_MM["pt"], 1),
        "paper_width_mm": paper_width,
    }


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_structure(package: Path, profile: ContestProfile) -> None:
    header = {"schema_version": 1, "template": profile.contest_id}
    roles_payload: dict[str, Any] = {
        **header,
        "label": profile.name,
        "language": profile.lang,
        "content_checks": [],
        "allow_extra_tex_files": True,
        "roles": {
            "body": {
                "label": "正文" if profile.lang == "zh" else "Body",
                "placement": "file",
                "file": "contest-body.tex",
                "required": True,
                "disablable": False,
                "numbering": "unnumbered",
                "page_kind": "body",
            }
        },
    }
    if profile.ai_statement_mode in ("in_paper", "both"):
        roles_payload["ai_statement_embedded_in_body"] = True
    _write_json(package / "roles.json", roles_payload)
    _write_json(package / "structure.default.json", {
        **header, "profile": f"template_default_{profile.contest_id}", "language": profile.lang,
        "numbering": "chinese" if profile.lang == "zh" else "arabic",
        "figure_width_mm": profile.page_width_mm, "figure_half_width_mm": round(profile.page_width_mm / 2, 1),
        "structure": {"order": ["body"], "disabled": [], "supplement": [], "problem_count_source": "auto"},
    })


def ingest_custom_template(
    source_dir: Path,
    dest_root: Path,
    *,
    template_id: str,
    name: str = "",
    ai_statement_mode: str = "standalone_pdf",
    page_limit: int = 25,
) -> dict[str, Any]:
    """Install a new contest package only after successful assembly and PDF verification."""
    safe_id = template_id.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", safe_id):
        raise ValueError(f"Invalid template_id: {template_id!r}")
    src = source_dir.resolve()
    if not src.is_dir():
        raise FileNotFoundError(f"Template source directory not found: {src}")
    root = dest_root.resolve()
    target = root / safe_id
    if root.is_relative_to(src) or src.is_relative_to(target):
        raise ValueError("Template source and installation directories overlap.")
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"Template already installed: {safe_id}")

    info = inspect_latex_template(src)
    delivery = ["论文", "原始数据", "支持材料", "其他"]
    if ai_statement_mode != "in_paper":
        delivery.insert(1, "AI使用说明")
    profile = ContestProfile.model_validate({
        **info, "contest_id": safe_id, "name": name.strip() or safe_id.upper(),
        "page_limit": page_limit, "ai_statement_mode": ai_statement_mode, "delivery_allowlist": delivery,
    })
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix=".trial-") as temporary:
        stage = Path(temporary)
        package = stage / "templates" / safe_id
        latex = package / "latex"
        _stage_latex(src / info["entry_tex"], latex)
        _write_structure(package, profile)
        assemble(stage, template=safe_id, out_dir=latex)
        trial = _compile_trial(latex, stage / "verify")
        if trial["page_width_mm"] > trial["paper_width_mm"]:
            raise ValueError("The text area is wider than the paper.")
        profile = ContestProfile.model_validate({**profile.model_dump(), "page_width_mm": trial["page_width_mm"]})
        _write_structure(package, profile)
        assemble(stage, template=safe_id, out_dir=latex)
        manifest = {
            **profile.model_dump(), "entry_tex": "main.tex", "source_entry": info["entry_tex"],
            "margins_mm": info["margins_mm"], "compilation": trial,
        }
        _write_json(package / "profile.json", profile.model_dump())
        _write_json(package / "manifest.json", manifest)
        (package / "writing_guide.md").write_text(
            f"# {profile.name} Writing Guide\n\n"
            f"Write in {profile.lang}. Use {profile.code_comment_lang} for code comments. "
            f"Keep the paper within {profile.page_limit} pages and figures within {profile.page_width_mm} mm. "
            f"Use the {profile.ai_statement_mode} disclosure mode.\n\n"
            "Edit contest-body.tex and its included sections. Keep the supplied preamble in main.tex. "
            "Compile main.tex with XeLaTeX and check all pages before delivery.\n",
            encoding="utf-8",
        )
        package.rename(target)
    return {"ok": True, "template_dir": str(target), "manifest": manifest, "compilation": trial}


def main() -> None:
    """Import a local template package into the application contest directory."""
    parser = argparse.ArgumentParser(description="Validate and install a LaTeX contest template.")
    parser.add_argument("source", type=Path)
    parser.add_argument("--template-id", required=True)
    parser.add_argument("--name", default="")
    parser.add_argument("--page-limit", type=int, default=25)
    parser.add_argument("--ai-statement-mode", choices=("in_paper", "standalone_pdf", "both"), default="standalone_pdf")
    parser.add_argument("--dest-root", type=Path, default=AppPaths.default().templates_dir)
    args = parser.parse_args()
    try:
        result = ingest_custom_template(
            args.source, args.dest_root, template_id=args.template_id, name=args.name,
            page_limit=args.page_limit, ai_statement_mode=args.ai_statement_mode,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
