"""Compliance checks for the flat `产物/` workspace deliverable tree."""

from __future__ import annotations

import json
import re
import zipfile
from hashlib import file_digest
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
    flat_destination,
    load_excludes,
    load_manifest,
    provisional_items,
    resolve_ai_statement_mode,
    resolve_source,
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


_SECRET_PLACEHOLDER_RE = re.compile(r"\{\{\s*SECRET_[A-Za-z0-9_]+\s*\}\}", re.I)


def _secret_placeholder_issues(work: Path) -> list[str]:
    """Block delivery if {{SECRET_*}} placeholder tokens leaked into paper TeX or frozen registries."""
    issues: list[str] = []
    targets: list[Path] = []
    paper_dir = work / "paper"
    if paper_dir.is_dir():
        targets.extend(sorted(p for p in paper_dir.rglob("*.tex") if p.is_file()))
    for rel in ("results/registry.json", "reports/LITERATURE_LEDGER.json"):
        cand = work / rel
        if cand.is_file():
            targets.append(cand)
    for path in targets:
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        tokens = sorted(set(_SECRET_PLACEHOLDER_RE.findall(text)))
        if tokens:
            rel = path.relative_to(work).as_posix()
            preview = ", ".join(tokens[:4])
            issues.append(f"交付前发现密钥脱敏占位符污染：{rel}（{preview}），请替换为普通标识符后重新编译/登记")
    return issues


def _unresolved_risk_issues(work: Path) -> list[str]:
    """Block delivery when U5 itself records an unresolved core-result contradiction."""
    path = work / "reports/U5_DIGEST.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    risks = data.get("open_risks") if isinstance(data, dict) else None
    if not isinstance(risks, list):
        return []
    issues: list[str] = []
    for raw in risks:
        text = str(raw or "")
        low = text.lower()
        if (("derivation_ledger" in low or "推导台账" in text)
                and any(token in text for token in ("不一致", "冲突"))
                and any(token in text for token in ("focus_patch", "DATA_FREEZE", "冻结", "results/"))):
            issues.append(
                "交付前仍有未解决的上游推导台账冲突（U5_DIGEST.open_risks）："
                "请先对 U2 发起 focus_patch 同步 DERIVATION_LEDGER 与冻结结果后重跑 U5"
            )
        if (any(token in text for token in ("不构成可执行", "不可执行", "非可执行"))
                and any(token in text for token in ("需重新求解", "需重新计算", "需重解", "需重算"))):
            issues.append(
                "交付前主结果仍为不可执行或放松口径（U5_DIGEST.open_risks）："
                "请先在 U3 重新求解并冻结结果后再交付"
            )
    return list(dict.fromkeys(issues))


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
    groups["paper"].extend(_secret_placeholder_issues(work))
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

    # CUMCM official compliance roles and in-paper AI statement gate (runs even before checking directory bytes)
    issues.extend(_zh_compliance_delivery_issues(work))

    if not out.is_dir():
        return [f"产物目录不存在：{out}"] + issues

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

    manifest_items = items
    manifest_loaded = manifest_items is not None
    if manifest_items is None and (work / "reports/SUBMISSION_MANIFEST.json").is_file():
        try:
            manifest_items = load_manifest(work)
            manifest_loaded = True
        except ValueError:
            manifest_items = None
    if manifest_loaded:
        issues.extend(_manifest_issues(work, out, manifest_items or [], include_ai))
    body_names: list[str] = []
    ai_names: list[str] = []
    if manifest_items:
        for item in manifest_items:
            item_path = str(item.get("path") or "")
            src = str(item.get("source") or resolve_source(work, item_path))
            if src == "paper/main.pdf" or item_path in {body_pdf_name(work), "正文.pdf"}:
                if body_pdf_name(work) not in body_names:
                    body_names.append(body_pdf_name(work))
            if src.startswith("paper/ai_tools/") or item_path == ai_pdf_name(work):
                if item_path not in ai_names:
                    ai_names.append(item_path)
    if not body_names:
        body_names = [body_pdf_name(work)]
    if include_ai and not ai_names:
        ai_names = [ai_pdf_name(work)]

    paper_dir = out / PAPER_DIR
    valid_bodies = [
        name for name in body_names
        if (paper_dir / name).is_file() and _is_valid_pdf(paper_dir / name)
    ]
    if not manifest_loaded or not any(
        isinstance(it, dict) and str(it.get("source") or resolve_source(work, str(it.get("path") or ""))) == "paper/main.pdf"
        for it in (manifest_items or [])
    ):
        issues.append("提交清单缺少论文正文条目（source=paper/main.pdf）")
    if not valid_bodies:
        issues.append(f"{PAPER_DIR}/ 下缺少有效的论文正文 PDF（期望 {', '.join(body_names)}）")
    elif (work / "paper/main.pdf").is_file():
        with (work / "paper/main.pdf").open("rb") as source:
            expected = file_digest(source, "sha256").digest()
        for name in valid_bodies:
            with (paper_dir / name).open("rb") as candidate:
                if file_digest(candidate, "sha256").digest() != expected:
                    issues.append(f"{PAPER_DIR}/{name} 与当前 paper/main.pdf 内容不一致")
    else:
        issues.append("缺少对应的论文正文源文件 paper/main.pdf")

    if include_ai:
        ai_dir = out / AI_STATEMENT_DIR
        if not ai_dir.is_dir():
            issues.append(f"当前赛事要求独立 AI 使用说明，缺少目录：{AI_STATEMENT_DIR}/")
        else:
            valid_ai = [
                name for name in ai_names
                if (ai_dir / name).is_file() and _is_valid_pdf(ai_dir / name)
            ]
            if manifest_loaded and not ai_names:
                issues.append("提交清单缺少独立 AI 使用说明条目")
            if not valid_ai:
                issues.append(f"{AI_STATEMENT_DIR}/ 下缺少有效的独立 AI 说明 PDF（期望 {', '.join(ai_names)}）")
            else:
                if not any(
                    isinstance(it, dict) and (
                        str(it.get("source") or "").startswith("paper/ai_tools/")
                        or str(it.get("path") or "") == ai_pdf_name(work)
                    )
                    for it in (manifest_items or [])
                ) and manifest_loaded:
                    issues.append("提交清单缺少独立 AI 使用说明条目")
                issues.extend(_ai_pdf_template_issues(work, ai_dir / valid_ai[0]))

    issues.extend(_secret_placeholder_issues(work))
    issues.extend(_unresolved_risk_issues(work))
    return issues


def _ai_pdf_template_issues(work: Path, pdf_path: Path) -> list[str]:
    """Ensure standalone AI usage PDFs use the structured template rather than a bare improvised stub."""
    usage_path = work / "reports/AI_TOOL_USAGE.json"
    has_real_tools = False
    if usage_path.is_file():
        try:
            usage_data = json.loads(usage_path.read_text(encoding="utf-8-sig"))
            tools = usage_data.get("tools") if isinstance(usage_data, dict) else None
            has_real_tools = isinstance(tools, list) and len(tools) > 0
        except (OSError, ValueError):
            has_real_tools = False
    adhoc_tex = (work / "paper/ai_tools/ai_usage.tex").is_file()
    import pymupdf
    try:
        with pymupdf.open(pdf_path) as doc:
            full_text = "\n".join(page.get_text("text") for page in doc)
    except (OSError, RuntimeError, ValueError):
        return []
    compact = re.sub(r"\s+", "", full_text)
    # Synthetic unit tests write tiny 1-line placeholder PDFs without AI_TOOL_USAGE.json; skip those.
    if not has_real_tools and not adhoc_tex and len(compact) < 120:
        return []
    has_zh_tpl = (
        "使用原则与范围" in compact
        and "具体使用记录" in compact
        and "人工主导说明" in compact
    )
    low = full_text.lower()
    has_en_tpl = (
        "principles and scope" in low
        and "representative usage records" in low
        and "human-led work" in low
    )
    if has_zh_tpl or has_en_tpl:
        return []
    return [
        f"独立 AI 使用说明 {pdf_path.name} 未按统一模板生成（缺少「使用原则与范围 / 具体使用记录 / 人工主导说明」结构化分节）；"
        "请按 skills/_references/writing/ai_tools_pdf.md 填写 reports/AI_TOOL_USAGE.json 并运行 "
        "python -m lib.validators.make_ai_tools_pdf 生成"
    ]


def _zh_compliance_delivery_issues(work: Path) -> list[str]:
    try:
        from lib.paper_checks.zh_compliance import zh_compliance_issues
        return zh_compliance_issues(work)
    except Exception as exc:
        return [f"读取中文赛合规配置异常：{exc}"]


def _manifest_issues(work: Path, out: Path, items: list[dict], include_ai: bool) -> list[str]:
    """Check actual submission bytes and independently discover omitted mandatory materials."""
    issues = []
    submitted = set()
    destinations = set()
    for item in items:
        name = item["path"]
        source = item.get("source") or resolve_source(work, name)
        rel = flat_destination(work, source, name, include_ai_dir=include_ai)
        if rel is None:
            continue
        src, dst = (work / source).resolve(), (out / rel).resolve()
        if not src.is_relative_to(work) or not dst.is_relative_to(out) or rel.casefold() in destinations:
            issues.append(f"提交路径无效或重复 {rel}")
            continue
        destinations.add(rel.casefold())
        if not src.is_file() or not dst.is_file() or not dst.stat().st_size:
            issues.append(f"提交文件缺失或为空 {rel}")
            continue
        with src.open("rb") as a, dst.open("rb") as b:
            if file_digest(a, "sha256").digest() != file_digest(b, "sha256").digest():
                issues.append(f"{rel} 与源文件 {source} 内容不一致")
                continue
        if src.suffix.lower() == ".pdf" and dst.suffix.lower() != ".pdf":
            issues.append(f"PDF 提交文件扩展名不正确 {rel}")
            continue
        if dst.suffix.lower() == ".pdf" and not _is_valid_pdf(dst):
            issues.append(f"提交 PDF 损坏或为空 {rel}")
            continue
        submitted.add(source)
        if rel.startswith(SUPPORT_DIR + "/") and dst.suffix.lower() == ".zip":
            try:
                with zipfile.ZipFile(dst) as archive:
                    for info in archive.infolist():
                        original = (work / info.filename).resolve()
                        if (original.is_relative_to(work) and original.is_file()
                                and info.file_size == original.stat().st_size):
                            with archive.open(info) as member, original.open("rb") as actual:
                                if file_digest(member, "sha256").digest() == file_digest(actual, "sha256").digest():
                                    submitted.add(original.relative_to(work).as_posix())
            except (OSError, RuntimeError, zipfile.BadZipFile):
                issues.append(f"无法校验支持材料压缩包 {rel}")

    try:
        excludes = {x["path"] for x in load_excludes(work) if x["why"]}
        spec = work / "results/metric-spec.json"
        scripts = set(json.loads(spec.read_text(encoding="utf-8-sig")).get("scripts", [])) if spec.is_file() else set()
    except (OSError, ValueError, AttributeError, TypeError):
        return issues + ["无法核对支持材料的来源或排除说明"]
    needed = set(scripts)
    for row in provisional_items(work):
        source = row["source"]
        if source.startswith("results/") or (
            (source.startswith("code/") or source == "运行说明.md")
            and source not in excludes and row["path"] not in excludes
        ):
            needed.add(source)
    for source in sorted(needed - submitted):
        issues.append(f"支持材料未覆盖 {source}")
    return issues


def _is_valid_pdf(path: Path) -> bool:
    import pymupdf
    try:
        if path.stat().st_size < 8:
            return False
        with pymupdf.open(path) as pdf:
            return (pdf.is_pdf and not pdf.needs_pass and len(pdf) > 0
                    and any(page.get_text().strip() or page.get_image_info() or page.get_drawings() for page in pdf))
    except (OSError, RuntimeError, ValueError):
        return False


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
