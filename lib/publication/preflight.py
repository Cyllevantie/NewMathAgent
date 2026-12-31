# -*- coding: utf-8 -*-
"""Early post-compile PDF preflight for U5 (runs before Wave 2 and final publication gates).

Produces a structured report so references 1-page / Summary 1-page / memo anchor / anonymity
failures are caught immediately after compilation instead of surfacing for the first time
as cryptic publication ValueErrors.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from lib.paper_structure.outline import is_mcm_root, load_outline, load_structure_for_root

_CJK_RE = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uf900-\ufaff]")
_PLACEHOLDER_RE = re.compile(r"<(?:Paper Title|Name|keyword[^>]*|Summary[^>]*|Model[^>]*|Outcome[^>]*|Audience[^>]*|Action-oriented[^>]*)[^>]*>")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
_IDENTITY_META_RE = re.compile(r"(?:university|college|school|institute|author|导师|大学|学院|学校|姓名)", re.I)


def run_preflight(root: Path | str, pdf_path: Path | str | None = None) -> dict:
    """Inspect compiled paper/main.pdf and return structured preflight report."""
    import pymupdf

    base = Path(root).resolve()
    st = load_structure_for_root(base)
    outline = load_outline(base)
    is_mcm = is_mcm_root(base, st)
    # APMCM/CUMCM references policy differs: project policy References<=1 only for MCM (unless profile overrides)
    refs_max = None
    if is_mcm:
        refs_max = 1
    elif outline and isinstance(outline.get("page_budget"), dict) and outline["page_budget"].get("references"):
        refs_max = int(outline["page_budget"]["references"])

    pdf_file = Path(pdf_path) if pdf_path else base / "paper" / "main.pdf"
    report: dict = {
        "schema_version": 1,
        "checker": "preflight",
        "pdf": str(pdf_file),
        "status": "PASS",
        "issues": [],
        "warnings": [],
        "metrics": {},
    }
    if not pdf_file.is_file():
        report["status"] = "NEEDS_INPUT"
        report["issues"] = [f"缺少编译后的 PDF：{pdf_file}"]
        return report

    policy_limit = 25 if is_mcm else int(st.get("page_limit") or 30)
    # Read contest profile page_limit if available via publication prepare _policy
    try:
        from lib.publication.prepare import contest_profile
        prof = contest_profile(base, st)
        policy_limit = int(prof.get("page_limit") or policy_limit)
    except Exception:
        pass

    hard: list[str] = []
    warn: list[str] = []
    with pymupdf.open(pdf_file) as doc:
        total_pages = len(doc)
        # Try to classify pages using prepare._spans if markers present
        kinds = {}
        counted_pages = total_pages
        try:
            from lib.publication.prepare import _policy, contest_profile
            prof = contest_profile(base, st)
            pol = _policy(prof, st)
            if st.get("page_markers"):
                pol["kind_start_markers"] = st["page_markers"]
            from lib.publication.prepare import _spans
            spans = _spans(doc, st, pol)
            page_kind = {}
            for sp in spans:
                for p in range(sp["first"], sp["last"] + 1):
                    page_kind[p] = sp["kind"]
            kinds = page_kind
            counted_set = set(pol.get("counted_kinds") or [])
            if counted_set:
                counted_pages = sum(1 for k in page_kind.values() if k in counted_set)
            else:
                counted_pages = total_pages
        except Exception:
            # Fallback structural count
            counted_pages = total_pages
            spans = []

        summary_pages = sum(1 for k in kinds.values() if k == "summary")
        refs_pages = sum(1 for k in kinds.values() if k == "references")

        report["metrics"] = {
            "total_pages": total_pages,
            "counted_pages": counted_pages,
            "summary_pages": summary_pages,
            "references_pages": refs_pages,
            "page_limit": policy_limit,
        }

        # Page 1 must be Summary / Abstract
        p1_text = doc[0].get_text("text") if total_pages >= 1 else ""
        if is_mcm and summary_pages == 1 and kinds.get(1) != "summary":
            hard.append(
                "[MCM-O-03] Summary Sheet 未位于物理第 1 页（第 1 页判定为 "
                f"{kinds.get(1)!r}）—— Summary 必须从第 1 页开始，正文用 \\clearpage 起新页"
            )
        if is_mcm and summary_pages != 1:
            hard.append(
                f"[MCM-O-03] Summary Sheet 实际页数为 {summary_pages} 页（要求恰好 1 页且位于物理第 1 页）——"
                "请精简 Summary 至约 380–480 词并确保正文从第 2 页开始（\\clearpage）"
            )

        # References project policy (MCM <=1 page) reported EARLY here, not as a late publication ValueError
        if refs_max is not None and refs_pages > refs_max:
            hard.append(
                f"[MCM-P-01] project policy: References ≤{refs_max} 页（当前 PDF 中参考文献约 {refs_pages} 页；"
                "这是项目自设排版策略而非 COMAP 官方规则）——写后预检已提前拦截：请优先删除低价值/重复文献、"
                "合并同厂商 AI 工具条目并调整条目间距（严禁缩小正文字号、页边距或行距），重新编译后更新 outline.page_budget"
            )

        if counted_pages > policy_limit:
            hard.append(
                f"[MCM-O-01] 计页内容共 {counted_pages} 页，超过官方 {policy_limit} 页上限（非 AI 报告部分）——"
                "请压缩正文冗余或移除非必要图表（附录同样计入美赛 25 页）"
            )

        # Scan all pages for CJK, placeholders and unresolved ??
        cjk_pages = []
        ph_pages = []
        qq_pages = []
        for n, page in enumerate(doc, 1):
            t = page.get_text("text")
            # Strip PDF form placeholders? None expected after compile
            if _CJK_RE.search(t):
                cjk_pages.append(n)
            if _PLACEHOLDER_RE.search(t):
                ph_pages.append(n)
            if "??" in t:
                qq_pages.append(n)
        if cjk_pages and (is_mcm or st.get("language") == "en"):
            hard.append(f"[MCM-O-01] PDF 第 {cjk_pages[:10]} 页含中文（CJK）残留——所有论文面文本须为英文")
        if ph_pages:
            hard.append(f"[MCM-S-11] PDF 第 {ph_pages[:10]} 页仍含模板占位文本 <...>——请替换全部占位符")
        if qq_pages:
            hard.append(f"[MCM-S-11] PDF 第 {qq_pages[:10]} 页含未解析交叉引用 '??'——请检查 \\\\label 与 \\\\cref/\\\\ref 并重编两遍")

        # PDF metadata anonymity
        meta = doc.metadata or {}
        for k in ("author", "title", "subject", "creator"):
            val = str(meta.get(k) or "")
            if k == "author" and val and val.lower() not in ("", "anonymous"):
                hard.append(f"[MCM-O-02] PDF metadata 的 author 非空：{val!r}，请清空作者元数据以符合匿名要求")
            if k in ("title", "subject") and _EMAIL_RE.search(val):
                hard.append(f"[MCM-O-02] PDF metadata {k} 含邮箱地址，存在泄露身份风险")

        # Deliverable document anchors (from merged task_documents / outline)
        if is_mcm:
            from lib.publication.task_documents import read_task_documents
            try:
                req_docs = read_task_documents(base)
            except Exception:
                req_docs = {}
            if req_docs:
                names = doc.resolve_names()
                for did, dspec in req_docs.items():
                    st_n = names.get(f"fma-doc-{did}-start", {}).get("page")
                    en_n = names.get(f"fma-doc-{did}-end", {}).get("page")
                    if type(st_n) is not int or type(en_n) is not int:
                        hard.append(
                            f"[MCM-S-09] 交付文书 {did}（{dspec.get('role')}）缺 PDF 起止锚点 fma-doc-{did}-start/end——"
                            "请确认该文书由当前 outline 生成且包含 \\DocumentStart/\\DocumentEnd 后已重编译"
                        )
                        continue
                    cnt = en_n - st_n + 1
                    lo, hi = dspec.get("min_pages"), dspec.get("max_pages")
                    if lo is not None and cnt < lo:
                        hard.append(f"[MCM-S-09] 交付文书 {did} 实占 {cnt} 页，少于题面要求的 min_pages={lo}")
                    if hi is not None and cnt > hi:
                        hard.append(f"[MCM-S-09] 交付文书 {did} 实占 {cnt} 页，超过题面上限 max_pages={hi}")

    report["issues"] = hard
    report["warnings"] = warn
    report["status"] = "FAIL" if hard else ("ADVISORY" if warn else "PASS")
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="U5 early PDF preflight check")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    rep = run_preflight(args.root)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    if rep["status"] == "PASS" or rep["status"] == "ADVISORY" or rep["status"] == "NEEDS_INPUT" and "--optional" in (argv or []):
        return 0
    return 1 if rep["status"] != "NEEDS_INPUT" else 0


if __name__ == "__main__":
    raise SystemExit(main())
