"""Collect explicit editorial decisions against the last compiled PDF, before delivery."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pymupdf

from core.orchestrator.errors import UnitCancelledError
from core.orchestrator.judge_parsing import _extract_json_block
from lib.publication.checks import formula_hints, formula_review_issues
from lib.publication.formula_pages import locate_formula_pages
from lib.utils.atomic_write import atomic_write_json
from lib.utils.safe_walk import walk_files
from lib.visualization.evidence import path_in, sha


class FormulaLayoutError(ValueError):
    """An observed defect needs a new layout, not another read of the same PDF."""


# MCP tools explicitly disabled during read-only U5:formula_review (defense-in-depth).
FORMULA_REVIEW_DISALLOWED_MCP_TOOLS: tuple[str, ...] = (
    "mcp_nma_U5_compile_tex",
    "mcp_nma_U5_register_citation",
    "mcp_nma_U5_view_figure",
)


def _prompt(root: Path, hints: list[dict], pages: int) -> str:
    # Old page numbers are navigation aids only. Never carry decisions over to another PDF.
    previous = {}
    try:
        old = json.loads(path_in(root, "paper/formula-review.json").read_text(encoding="utf-8-sig"))
        for item in old["items"]:
            if type(item.get("page")) is int and 1 <= item["page"] <= pages:
                previous[item["file"], item["line"]] = item["page"]
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        pass
    locations = locate_formula_pages(root, hints)
    tasks = [
        dict(hint, index=i, matched_pages=locations[hint["file"], hint["line"]],
             previous_page=previous.get((hint["file"], hint["line"])))
        for i, hint in enumerate(hints, 1)
    ]
    work_root_posix = str(root.resolve()).replace("\\", "/")
    ws_root_posix = str(root.resolve().parent).replace("\\", "/")
    return (
        f"Strict workspace work/ root (NEVER read parent/sibling workspaces or repo-root work/): {work_root_posix}\n"
        f"Active workspace root (only work/ and ../.workspace/_tmp/pdf_pages/ inside this workspace): {ws_root_posix}\n"
        f"只读复核最终版 paper/main.pdf 的公式排版，共 {pages} 个物理页。工作目录为 work/（绝对路径：{work_root_posix}）。"
        "逐项用 Read 查看所列源文件行及上下文，调用 mcp_check_pdf_page 查看实际页面图像，"
        "每次最多 6 页。matched_pages 是当前 PDF 定位结果，必须逐页查看，previous_page 仅供参考。检查公式是否清晰、完整，"
        "有无越界、挤压或误读，同时顺带留意同页 \\multirow/\\cmidrule 双行表头与并排图件是否遮挡或重叠。查看页面图像时只能读取工具返回的 rendered_images 路径"
        "（如 ../.workspace/_tmp/pdf_pages/main_p07.png）或 Artifact 行给出的完整路径，"
        "不要自行拼接或截断 artifact 文件名。不可修改文件、重新编译或打包。发现需调整的排版缺陷时，"
        '返回 {"status":"FAIL","summary":"具体位置与排版缺陷"}，无法核实时用 UNVERIFIED。'
        "全部核实后仅返回 JSON。每个 index 恰好一条，decision 只能为 retain 或 reformatted，"
        "填写实际页码和逐项理由。跨页时核对每页，用 end_page 指明末页。"
        '格式 {"status":"PASS","items":[{"index":1,"page":1,'
        '"decision":"retain","reason":"具体复核依据"}]}。待核项如下。\n'
        + json.dumps(tasks, ensure_ascii=False)
    )


def _decisions(ws, run_id: str, answer: str, hints: list[dict], pdf_hash: str, pages: int) -> dict:
    data = _extract_json_block(answer) or {}
    if data.get("status") == "FAIL" and str(data.get("summary") or "").strip():
        raise FormulaLayoutError("公式排版需调整，" + str(data["summary"])[:400])
    if data.get("status") != "PASS" or not isinstance(data.get("items"), list):
        raise ValueError("公式排版待复核，" + str(data.get("summary") or "未收到逐项结论")[:400])
    items = []
    for row in data["items"]:
        index = row.get("index") if isinstance(row, dict) else None
        if type(index) is not int or not 1 <= index <= len(hints):
            raise ValueError("公式复核项编号无效")
        hint = hints[index - 1]
        items.append(dict(hint, page=row.get("page"), end_page=row.get("end_page", row.get("page")),
                          reason=row.get("reason"), decision=row.get("decision"),
                          source_sha256=sha(path_in(ws.work_dir, hint["file"]))))
    review = {"schema_version": 1, "pdf_sha256": pdf_hash, "items": items}
    issues = formula_review_issues(ws.work_dir, hints, pdf_hash, total_pages=pages, review=review)
    if issues:
        raise ValueError("、".join(issues))
    for page in {p for item in items for p in range(item["page"], item["end_page"] + 1)}:
        receipt = ws.tmp_dir / "pdf_pages" / "formula" / f"{page}.json"
        try:
            rendered = json.loads(receipt.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rendered = None
        if rendered != {"review_id": run_id, "pdf_sha256": pdf_hash}:
            raise ValueError(f"公式复核缺少本轮当前 PDF 第 {page} 页的有效抽页记录")
    return review


def key_visual_inspection_pages(root: Path, total_pages: int) -> list[int]:
    """Return key physical pages (Page 1, TOC if present, last body page) recommended for visual PDF checks."""
    if total_pages <= 0:
        return []
    pages: set[int] = {1}
    last_body: int | None = None
    page_map = root / "paper" / "page-map.json"
    if page_map.is_file():
        try:
            data = json.loads(page_map.read_text(encoding="utf-8-sig"))
            spans = data.get("spans") if isinstance(data, dict) else None
            if isinstance(spans, list):
                for span in spans:
                    if not isinstance(span, dict):
                        continue
                    kind = str(span.get("kind") or "").strip().lower()
                    first = span.get("first")
                    last = span.get("last")
                    if kind == "contents" and type(first) is int and 1 <= first <= total_pages:
                        pages.add(first)
                    elif kind == "body" and type(last) is int and 1 <= last <= total_pages:
                        last_body = last if last_body is None else max(last_body, last)
        except (OSError, ValueError):
            pass
    pages.add(last_body if last_body is not None else total_pages)
    return sorted(p for p in pages if 1 <= p <= total_pages)


def uninspected_key_pages(ws: Any) -> list[int]:
    """Return key PDF pages that lack a rendered visual-check PNG newer than paper/main.pdf."""
    root = Path(ws.work_dir)
    pdf = root / "paper" / "main.pdf"
    if not pdf.is_file():
        return []
    try:
        pdf_mtime = pdf.stat().st_mtime
        with pymupdf.open(pdf) as document:
            total_pages = len(document)
    except (OSError, RuntimeError, ValueError):
        return []
    key_pages = key_visual_inspection_pages(root, total_pages)
    pages_dir = Path(ws.tmp_dir) / "pdf_pages"
    missing: list[int] = []
    for pno in key_pages:
        png = pages_dir / f"main_p{pno:02d}.png"
        if not png.is_file():
            missing.append(pno)
            continue
        try:
            if png.stat().st_mtime + 1e-6 < pdf_mtime:
                missing.append(pno)
        except OSError:
            missing.append(pno)
    return missing


def review_final_formulas(engine: Any, *, skip_ai: bool) -> int:
    """Return the count of newly reviewed hints. Refuse to sign uninspected pages."""
    ws = engine.ws
    root = ws.work_dir
    hints = formula_hints(root)
    if not hints:
        return 0
    pdf = path_in(root, "paper/main.pdf")
    digest = sha(pdf)
    with pymupdf.open(pdf) as document:
        pages = len(document)
    issues = formula_review_issues(root, hints, digest, total_pages=pages)
    record = root / "paper/formula-review.json"
    receipt = ws.verdicts_dir / "u5_formula_receipt.json"
    if not issues:
        try:
            signed = json.loads(receipt.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            signed = {}
        if isinstance(signed, dict) and signed.get("pdf_sha256") == digest and signed.get("review_sha256") == sha(record):
            return 0
        issues = ["缺少与当前 PDF 和逐项记录对应的只读复核凭据"]
    if skip_ai:
        raise ValueError("、".join(issues))
    engine._emit("stage_review", {"unit": "U5", "message": f"最终 PDF 有 {len(hints)} 项公式需逐页复核。"})
    engine._check_cancelled()
    snapshot = engine.guard.prepare_unit("U5:formula_review", protected_work_paths=[rel for _, rel in walk_files(root)])
    try:
        turn = engine._execute_turn(unit="U5", role_key="U5:formula_review", agent_id="u5_formula_review",
                                    prompt=_prompt(root, hints, pages))
    finally:
        report = engine.guard.verify_and_restore(snapshot, read_only=True)
    if turn.cancelled or engine.is_cancelled():
        raise UnitCancelledError("公式复核已取消")
    if not report.ok:
        raise ValueError("公式复核期间文件发生变化，已恢复，需重新核对。")
    if (turn.failed or turn.timed_out or turn.exit_code or turn.repeated_tool_loop
            or turn.rapid_refill or turn.tool_blocked):
        raise RuntimeError(turn.error_message or "公式复核未完成")
    review = _decisions(ws, engine._run_id, turn.response_text, hints, digest, pages)
    if digest != sha(pdf) or formula_hints(root) != hints:
        raise ValueError("复核期间 PDF 或公式提示已变化，需重新核对。")
    engine._check_cancelled()
    atomic_write_json(record, review)
    atomic_write_json(receipt, {"review_id": engine._run_id, "pdf_sha256": digest, "review_sha256": sha(record)})
    return len(hints)
