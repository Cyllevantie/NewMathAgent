"""Compliance checks for the flat `产物/` workspace deliverable tree."""

from __future__ import annotations

from pathlib import Path

from lib.utils.ai_statement import AIStatementMode

from .core import (
    AI_STATEMENT_DIR,
    OTHER_DIR,
    PAPER_DIR,
    RAW_DATA_DIR,
    SUPPORT_DIR,
    ai_pdf_name,
    ai_pdf_required,
    body_pdf_name,
    load_manifest,
    resolve_ai_statement_mode,
)


class CandidateRejected(ValueError):
    """Raised when a staged deliverable tree violates flat layout or manifest rules."""

    def __init__(self, issues: list[str]) -> None:
        self.issues = list(issues)
        super().__init__("；".join(self.issues))


def allowed_top_dirs(include_ai_dir: bool) -> set[str]:
    """Return the exact whitelist of top-level directories permitted inside `产物/`."""
    dirs = {PAPER_DIR, RAW_DATA_DIR, SUPPORT_DIR, OTHER_DIR}
    if include_ai_dir:
        dirs.add(AI_STATEMENT_DIR)
    return dirs


def precheck_groups(work_root: Path | str) -> dict[str, list[str]]:
    """Run lightweight precheck groups before final packaging."""
    work = Path(work_root).resolve()
    groups: dict[str, list[str]] = {
        "manifest": [],
        "paper": [],
    }
    try:
        load_manifest(work)
    except ValueError as exc:
        groups["manifest"].append(str(exc))
    if not (work / "paper/main.pdf").is_file():
        groups["paper"].append("缺少编译后的论文 PDF：paper/main.pdf")
    return groups


def check(
    work_root: Path | str,
    deliverables_dir: Path | str,
    items: list[dict[str, str]] | None = None,
    *,
    workspace_root: Path | str | None = None,
    ai_statement_mode: AIStatementMode | None = None,
) -> list[str]:
    """Validate that `deliverables_dir` conforms to the flat `产物/` layout contract."""
    work = Path(work_root).resolve()
    out = Path(deliverables_dir).resolve()
    issues: list[str] = []

    if not out.is_dir():
        return [f"产物目录不存在：{out}"]

    include_ai = ai_pdf_required(work, workspace_root=workspace_root, explicit_mode=ai_statement_mode)
    allowed = allowed_top_dirs(include_ai)
    entries = sorted(p for p in out.iterdir() if not p.name.startswith("."))

    for entry in entries:
        if entry.is_file():
            issues.append(f"产物根目录不允许散落文件：{entry.name}（应归类至 论文/、支持材料/ 或 其他/）")
            continue
        if entry.name not in allowed:
            if entry.name == AI_STATEMENT_DIR and not include_ai:
                issues.append(
                    f"当前赛事模板为论文内置 AI 声明（ai_statement_mode=in_paper），不应生成独立目录 {AI_STATEMENT_DIR}/"
                )
            else:
                issues.append(f"产物根目录出现非白名单目录：{entry.name}/")

    for req_dir in (PAPER_DIR, RAW_DATA_DIR, SUPPORT_DIR, OTHER_DIR):
        if not (out / req_dir).is_dir():
            issues.append(f"产物目录缺少必选子目录：{req_dir}/")

    if include_ai and not (out / AI_STATEMENT_DIR).is_dir():
        issues.append(f"当前赛事要求独立 AI 使用说明，缺少目录：{AI_STATEMENT_DIR}/")

    paper_pdfs = sorted((out / PAPER_DIR).glob("*.pdf")) if (out / PAPER_DIR).is_dir() else []
    if not paper_pdfs:
        issues.append(f"{PAPER_DIR}/ 下缺少论文 PDF（期望 {body_pdf_name(work)}）")

    if include_ai and (out / AI_STATEMENT_DIR).is_dir():
        ai_pdfs = sorted((out / AI_STATEMENT_DIR).glob("*.pdf"))
        if items is not None:
            expected_ai = ai_pdf_name(work)
            ai_declared = any(it.get("path") == expected_ai for it in items)
            if ai_declared and not ai_pdfs:
                issues.append(f"{AI_STATEMENT_DIR}/ 下缺少独立 AI 说明 PDF（期望 {expected_ai}）")

    return issues


def require_compliant(
    work_root: Path | str,
    deliverables_dir: Path | str,
    items: list[dict[str, str]] | None = None,
    *,
    workspace_root: Path | str | None = None,
    ai_statement_mode: AIStatementMode | None = None,
) -> None:
    """Raise CandidateRejected if any flat delivery check fails."""
    issues = check(
        work_root,
        deliverables_dir,
        items,
        workspace_root=workspace_root,
        ai_statement_mode=ai_statement_mode,
    )
    if issues:
        raise CandidateRejected(issues)


def report(
    work_root: Path | str,
    deliverables_dir: Path | str,
    *,
    workspace_root: Path | str | None = None,
    ai_statement_mode: AIStatementMode | None = None,
    smoke_result: dict | None = None,
) -> dict:
    """Produce a machine-readable delivery verification report."""
    work = Path(work_root).resolve()
    out = Path(deliverables_dir).resolve()
    mode = resolve_ai_statement_mode(work, workspace_root=workspace_root, explicit_mode=ai_statement_mode)
    items = None
    manifest_err: str | None = None
    if (work / "reports/SUBMISSION_MANIFEST.json").is_file():
        try:
            items = load_manifest(work)
        except ValueError as exc:
            manifest_err = str(exc)

    issues = check(
        work,
        out,
        items,
        workspace_root=workspace_root,
        ai_statement_mode=mode,
    )
    if manifest_err:
        issues.insert(0, manifest_err)

    payload: dict = {
        "schema_version": 2,
        "status": "PASS" if not issues else "FAIL",
        "deliverables_dir": str(out),
        "ai_statement_mode": mode,
        "issues": issues,
    }
    if smoke_result is not None:
        payload["smoke"] = smoke_result
    return payload
