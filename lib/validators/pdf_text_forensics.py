# -*- coding: utf-8 -*-
"""Post-compile PDF text forensics (CUMCM F10 / MCM E03).

Source-level checkers (``check_skeleton``, ``prose_lint``) read ``.tex`` before
LaTeX strips comments/macros.  A bare ``%`` silently deletes the rest of a line,
and template residue (``（表1 格式）``, ``result1.xlsx``) only shows up in the
rendered PDF that a judge actually reads.  This checker reads the compiled
``paper/main.pdf`` text back and reports what a reader sees:

* unreplaced ``<...>`` placeholders and unresolved ``??`` cross-references;
* template residue (``（表N 格式）`` / ``按模板`` / ``模板列``) on any page;
* ``result*.xlsx`` leaked into page 1 (Abstract / Summary page);
* table/figure caption lines that are far over the short-noun-phrase budget;
* an abstract/Summary page that does not end with a sentence terminator
  (a symptom of a swallowed ``%`` line end).

When PyMuPDF is unavailable or the PDF is missing the check reports
``UNVERIFIED`` / ``NEEDS_INPUT`` instead of silently passing.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from lib.validators.placeholders import find_placeholders

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_TEMPLATE_RESIDUE_RE = re.compile(r"（\s*表\s*\d+\s*格式\s*）|按模板|模板列|表\s*\d+\s*格式")
_XLSX_RE = re.compile(r"result\d*\.xlsx", re.I)
_CAPTION_LINE_RE = re.compile(r"^(?:表|图|Table|Figure)\s*[A-Za-z]?\d+[\s.:：]")

#: hard limits for rendered captions (Chinese characters or English words).
CAPTION_MAX_HARD = 80
CAPTION_MAX_ADVISORY = 50


def _page_lines(doc) -> list[list[str]]:
    return [[ln.strip() for ln in page.get_text("text").splitlines() if ln.strip()] for page in doc]


_TITLE_NORM_RE = re.compile(r"[\s、,，.。:：]+")
_RESTATE_SECTION_RE = re.compile(r"问题重述|Restatement|Introduction", re.I)
_APPENDIX_SECTION_RE = re.compile(r"附录|Appendix", re.I)


def _norm_title(text: str) -> str:
    return _TITLE_NORM_RE.sub("", text).lower()


def _locate_heading(pages: list[list[str]], title: str, start_page: int) -> tuple[int, int] | None:
    """Find the first line whose normalized text matches the normalized section title.

    LaTeX-to-PDF heading text differs slightly from the bookmark title (``一 问题重述``
    vs ``一、问题重述``; ``附录 A 附录`` vs ``附录``), so accept either direction of prefix.
    """
    needle = _norm_title(title)
    if not needle:
        return None
    for p_idx in range(start_page, len(pages)):
        for l_idx, line in enumerate(pages[p_idx]):
            norm = _norm_title(line)
            if norm and ((needle in norm and len(norm) <= len(needle) + 4)
                         or (len(norm) >= 2 and norm in needle)):
                return (p_idx, l_idx)
    return None


def _section_span(doc, pages: list[list[str]], pattern: re.Pattern) -> tuple[tuple[int, int], tuple[int, int]] | None:
    """Return ((start_page, start_line), (end_page, end_line)) for the first top-level TOC section
    whose title matches ``pattern``.  The section ends right before the next top-level TOC heading
    (or at the end of the document when it is the last section).  When the TOC is empty the span is
    unknown and callers stay strict."""
    try:
        toc = doc.get_toc() or []
    except Exception:
        return None
    top = [entry for entry in toc if entry[0] == 1]
    for idx, (_level, title, page_no) in enumerate(top):
        if not pattern.search(str(title).strip()):
            continue
        start = _locate_heading(pages, str(title), max(0, page_no - 1))
        if start is None:
            continue
        end = None
        for _lvl, nxt_title, nxt_page in top[idx + 1:]:
            cand = _locate_heading(pages, str(nxt_title), max(0, nxt_page - 1))
            if cand is not None and cand > start:
                end = cand
                break
        end = end or (len(pages), 0)
        return start, end
    return None


def _in_span(page_idx: int, line_idx: int, span) -> bool:
    if span is None:
        return False
    (sp, sl), (ep, el) = span
    return (page_idx, line_idx) >= (sp, sl) and (page_idx, line_idx) < (ep, el)


def inspect_pdf(pdf_path: Path) -> tuple[list[str], list[str], dict]:
    """Return ``(issues, advisories, metrics)`` for a rendered PDF."""
    issues: list[str] = []
    advisories: list[str] = []
    metrics: dict = {"pages": 0, "checked": True}
    try:
        import pymupdf
    except Exception:
        try:
            import fitz as pymupdf  # type: ignore
        except Exception:
            return [], [], {"pages": 0, "checked": False, "reason": "PyMuPDF 不可用"}
    try:
        doc = pymupdf.open(pdf_path)
    except Exception as exc:
        return [], [], {"pages": 0, "checked": False, "reason": f"无法打开 PDF：{exc}"}
    with doc:
        pages = _page_lines(doc)
        restate_span = _section_span(doc, pages, _RESTATE_SECTION_RE)
        appendix_span = _section_span(doc, pages, _APPENDIX_SECTION_RE)
        has_outline = bool(doc.get_toc())
    metrics["pages"] = len(pages)
    metrics["restatement_span"] = bool(restate_span)
    metrics["appendix_span"] = bool(appendix_span)
    if not pages:
        return [], [], {"pages": 0, "checked": False, "reason": "PDF 无页面"}

    placeholder_pages: list[tuple[int, str]] = []
    qq_pages: list[int] = []
    residue_pages: list[tuple[int, str]] = []
    xlsx_p1: list[str] = []
    xlsx_other_pages: list[int] = []
    long_caps: list[tuple[int, int, str]] = []
    exempt_residue: list[tuple[int, str]] = []
    exempt_xlsx: list[tuple[int, str]] = []

    for number, lines in enumerate(pages, 1):
        page_idx = number - 1
        for line_idx, line in enumerate(lines):
            in_restate = _in_span(page_idx, line_idx, restate_span)
            in_appendix = _in_span(page_idx, line_idx, appendix_span)
            # A restatement section quotes the problem statement verbatim (including
            # "按表 1、表 2 格式填表 … 保存到 result2.xlsx"); the appendix lists material
            # files and source-code comments.  The ledger (CUMCM C06 / D07) explicitly
            # allows file names there and bans them in the Abstract and body.
            if in_restate or in_appendix:
                for m in _TEMPLATE_RESIDUE_RE.finditer(line):
                    exempt_residue.append((number, m.group(0)))
                for m in _XLSX_RE.finditer(line):
                    exempt_xlsx.append((number, m.group(0)))
                continue
            for m in _TEMPLATE_RESIDUE_RE.finditer(line):
                residue_pages.append((number, m.group(0)))
            for m in _XLSX_RE.finditer(line):
                if number == 1:
                    xlsx_p1.append(m.group(0))
                else:
                    xlsx_other_pages.append(number)
        text = "\n".join(lines)
        for _line, token in find_placeholders(text):
            placeholder_pages.append((number, token))
        if "??" in text:
            qq_pages.append(number)
        for line in lines:
            if _CAPTION_LINE_RE.match(line):
                if _CJK_RE.search(line):
                    length = len(re.sub(r"\s+", "", line))
                else:
                    length = len(line.split())
                if length > CAPTION_MAX_HARD:
                    long_caps.append((number, length, line[:60]))
                elif length > CAPTION_MAX_ADVISORY:
                    long_caps.append((number, length, line[:60]))

    if placeholder_pages:
        issues.append(
            "[PDF-F-01] 编译后 PDF 第 "
            + "、".join(str(p) for p in sorted({p for p, _ in placeholder_pages})[:8])
            + " 页仍含模板占位符："
            + "、".join(token for _, token in placeholder_pages[:6])
        )
    if qq_pages:
        issues.append(
            "[PDF-F-02] 编译后 PDF 第 "
            + "、".join(str(p) for p in qq_pages[:8])
            + " 页含未解析交叉引用 '??' —— 检查 \\label/\\ref 并重新编译两遍"
        )
    if residue_pages:
        issues.append(
            "[PDF-F-03] 编译后 PDF 含模板残留措辞："
            + "、".join(sorted({token for _, token in residue_pages})[:6])
            + f"（第 {sorted({p for p, _ in residue_pages})[:8]} 页）"
        )
    if xlsx_p1:
        issues.append(
            "[PDF-F-04] 摘要/Summary 首页出现结果文件名 "
            + "、".join(sorted(set(xlsx_p1))[:4])
            + " —— 结论页只写数值与单位，不写 result*.xlsx 文件名"
        )
    if xlsx_other_pages:
        advisories.append(
            "[PDF-F-05] 正文/附录第 "
            + "、".join(str(p) for p in sorted(set(xlsx_other_pages))[:8])
            + " 页出现 result*.xlsx 文件名；材料文件名仅应在问题重述与附录清单出现"
        )
    hard_caps = [c for c in long_caps if c[1] > CAPTION_MAX_HARD]
    soft_caps = [c for c in long_caps if CAPTION_MAX_ADVISORY < c[1] <= CAPTION_MAX_HARD]
    if hard_caps:
        issues.append(
            "[PDF-F-06] 编译后图表题注超长（>" + str(CAPTION_MAX_HARD) + " 字/词）："
            + "；".join(f"p{p} {line!r}" for p, _n, line in hard_caps[:4])
        )
    if soft_caps:
        advisories.append(
            "[PDF-F-07] 编译后图表题注偏长（>" + str(CAPTION_MAX_ADVISORY) + " 字/词）："
            + "；".join(f"p{p} {line!r}" for p, _n, line in soft_caps[:4])
        )

    # Abstract/Summary page (physical page 1) must end with a terminator: a bare
    # `%` deletes the rest of the source line and the rendered paragraph stops mid-way.
    content = [ln for ln in pages[0] if not re.fullmatch(r"\d+", ln)]
    kw_idx = next((i for i, ln in enumerate(content)
                   if re.match(r"^(?:关键词|Keywords?)\s*[:：]", ln, re.I)), None)
    if kw_idx is not None:
        content = content[:kw_idx]
    if content:
        last = content[-1]
        if not re.search(r"[。．.!！?？:：）)】\]]$", last):
            advisories.append(
                f"[PDF-F-08] 首页末行以 {last[-12:]!r} 结尾且无句末标点——检查源码是否有裸 `%` 吞掉行尾"
            )
    metrics.update({
        "placeholder_hits": len(placeholder_pages),
        "template_residue_hits": len(residue_pages),
        "caption_overlong": len(long_caps),
    })
    return issues, advisories, metrics


def check(root: Path | str) -> dict:
    root = Path(root).resolve()
    pdf_path = root / "paper" / "main.pdf"
    if not pdf_path.is_file():
        return {"schema_version": 1, "checker": "pdf_text_forensics", "status": "NEEDS_INPUT",
                "issues": ["缺少编译后的 paper/main.pdf，无法回读 PDF 文本"], "advisories": [], "metrics": {}}
    issues, advisories, metrics = inspect_pdf(pdf_path)
    if not metrics.get("checked"):
        return {"schema_version": 1, "checker": "pdf_text_forensics", "status": "UNVERIFIED",
                "issues": [metrics.get("reason") or "PDF 文本回读不可用"], "advisories": [], "metrics": metrics}
    status = "FAIL" if issues else ("ADVISORY" if advisories else "PASS")
    return {"schema_version": 1, "checker": "pdf_text_forensics", "status": status,
            "issues": issues, "advisories": advisories, "metrics": metrics}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Post-compile PDF text forensics")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    rep = check(args.root)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    if rep["status"] in ("PASS", "ADVISORY"):
        return 0
    if rep["status"] in ("NEEDS_INPUT", "UNVERIFIED"):
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
