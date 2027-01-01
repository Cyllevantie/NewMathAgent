"""Detect repeated inspection of unchanged modeling artifacts at completed CLI tool batches."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from core.orchestrator.checkpoints import hash_files, unit_files
from core.orchestrator.turn_progress import (
    CLOSING_WINDOW as CLOSING_WINDOW, JUDGE_REPEATS as JUDGE_REPEATS, WINDOW as WINDOW,
    TurnProgress, canonical_tool_name, shell_read_scope,
)
from core.workspace.paths import WorkspacePaths
from lib.validators.derivation_evidence import EQUATION_ID, derivation_hashes, derivation_issues

_DOCUMENT = re.compile(
    r"\b(?:derivation_(?:ledger|index)|model_(?:design|probes|skeleton)|u2_digest|shared_(?:symbols|assumptions)|q\d+)"
    r"\.(?:md|json)\b", re.I,
)
_CORE = ("MODEL_DESIGN.md", "MODEL_PROBES.json", "DERIVATION_LEDGER.md", "DERIVATION_INDEX.json", "U2_DIGEST.json")


def progress_hash(ws: WorkspacePaths) -> str:
    """Ignore refreshed timestamps on unchanged receipts. Review reuse still requires exact bytes."""
    files = unit_files(ws, "U2")
    normalized = {}
    for name in ("DERIVATION_INDEX.json", "U2_DIGEST.json"):
        path = ws.reports_dir / name
        if path not in files:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except ValueError:
            continue
        if not isinstance(data, dict):
            continue
        data.pop("updated_at", None)
        equations = data.get("equations")
        if name == "DERIVATION_INDEX.json" and isinstance(equations, dict):
            for entry in equations.values():
                if not isinstance(entry, dict):
                    continue
                entry.pop("updated_at", None)
                checks = entry.get("checks")
                if isinstance(checks, dict):
                    for check in checks.values():
                        if isinstance(check, dict):
                            check.pop("timestamp", None)
        normalized[name] = data
        files.remove(path)
    return hash_files(ws, files, normalized)


def derivation_progress(ws: WorkspacePaths) -> str:
    """Give resumed authors a short list of changed or unverified equation blocks."""
    if not ws.derivation_ledger_md.is_file():
        return ""
    try:
        hashes = derivation_hashes(ws.derivation_ledger_md)
        data = json.loads((ws.reports_dir / "DERIVATION_INDEX.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return "推导账本或核验索引不可读取。请先检查文件完整性。"
    entries = data.get("equations") if isinstance(data, dict) else None
    if not isinstance(entries, dict) or not hashes:
        return "缺少可匹配的公式编号或核验索引，请先补全。"
    pending = [key for key in hashes if derivation_issues(key, entries.get(key), hashes)]
    orphaned = [key for key in entries if key not in hashes and EQUATION_ID.fullmatch(key)]
    message = f"账本共 {len(hashes)} 条公式，按当前内容匹配有效推导记录 {len(hashes) - len(pending)} 条。"
    if pending:
        message += " 优先核查缺失、失败或过期的记录：" + "、".join(pending[:12]) + "。"
    if orphaned:
        message += " 索引中未匹配推导块：" + "、".join(orphaned[:8]) + "。"
    return (message[:900] + " 未改动的有效记录无需重复生成。该统计只核对推导记录，仍需完成其余检查。")


def missing_core_reports(ws: WorkspacePaths) -> list[str]:
    """A forced wrap-up cannot mark an unfinished draft ready just by returning text."""
    missing = []
    for name in _CORE:
        path = ws.reports_dir / name
        try:
            if not path.is_file() or not path.stat().st_size:
                missing.append(name)
        except OSError:
            missing.append(name)
    return missing


class U2Progress(TurnProgress):
    """Modeling uses per-equation receipts and U2-specific report names."""

    def __init__(self, ws: WorkspacePaths, *, judge: bool = False, closing: bool = False) -> None:
        super().__init__(ws, "U2", judge=judge, closing=closing)

    def _content(self) -> str:
        return progress_hash(self.ws)

    def _incomplete(self) -> bool:
        return bool(missing_core_reports(self.ws))

    def _targets(self, tool: str, args: dict[str, Any]) -> set[str]:
        tool = canonical_tool_name(tool)
        if self.judge:
            if tool not in {"Read", "Grep", "Glob"}:
                return set()
            # A new page, range or pattern is legitimate work in a read-only review.
            raw = json.dumps([tool, args], sort_keys=True).encode()
            return {hashlib.sha256(raw).hexdigest()}
        if tool == "Read":
            filename = str(args.get("file_path", ""))
            doc = _DOCUMENT.search(filename)
            if doc:
                return {f"{doc[0].lower()}:{args.get('offset')}:{args.get('limit')}:{args.get('pages')}"}
            if self.closing and filename:
                try:
                    if self.ws.ensure_within_workspace(self.ws.work_dir / filename).is_file():
                        return super()._targets(tool, args)
                except (OSError, ValueError):
                    pass
        if tool in ("Grep", "Glob") or tool.split("__")[-1] in (
            "verify_derivation", "check_dimensions", "check_property",
        ):
            signature = hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()
            return {f"{tool.split('__')[-1]}:{signature}"}
        if tool == "Bash":
            # The same probe can be revisited with many syntactically different scripts.
            command = str(args.get("command", ""))
            scope = shell_read_scope(command)
            return {name.lower() + scope for name in _DOCUMENT.findall(command)}
        return set()
