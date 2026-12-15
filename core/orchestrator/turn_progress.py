"""Progress evidence for solver, figure and manuscript turns, plus shared CLI event handling."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, deque
from pathlib import Path
from typing import Any

from core.orchestrator.checkpoints import hash_files, review_source, unit_files
from core.runner.stream_parser import ParsedStreamEvent
from core.runner.zcode_runner import RepeatedToolLoop
from core.workspace.paths import WorkspacePaths

def canonical_tool_name(tool: str) -> str:
    """Normalize namespaced MCP tool names (mcp__server__mcp_tool) to their action token."""
    raw = str(tool or "").strip()
    if raw.startswith("mcp__") and "__" in raw[5:]:
        raw = raw.rsplit("__", 1)[-1]
    if raw.startswith("mcp_"):
        raw = raw[4:]
    return raw


WINDOW = 64
INCOMPLETE_WINDOW = 160
CLOSING_WINDOW = 16
JUDGE_REPEATS = 12
CHECK_REPEATS = 4
_EXPENSIVE = {"check_figure", "render_html_figure", "compile_tex", "check_pdf_page", "wait_task", "start_bg_task"}
_PATH = re.compile(r"(?i)\b(?:paper|reports|code|results|figures)[\\/][\w./\\-]+\.(?:tex|bib|py|json|md|html|pdf|png|csv)\b")
# Preserve evidence boundaries when a shell command reads a long document in slices.
_SLICE = re.compile(
    r"(?i)(?:\bsed\b[^|\n]*?\b\d+(?:,\s*\d+)?p\b|"
    r"\b(?:head|tail)\s+(?:-n\s*)?[-+]?\d+|\bSelect-Object\b[^|\n]*?-(?:Skip|First|Last)\s+\d+|"
    r"\b(?:skiprows|nrows|sheet_name|usecols|offset|page)\s*=\s*[^,\n)]+|"
    r"\[\s*\d+\s*:\s*\d*\s*\]|\b(?:rg|grep)\s+(?:-[\w-]+\s+)*[^\s|]+)"
)
_READY = {
    "U1": ("reports/TASK_CONTRACT.json", "reports/INTAKE_REPORT.md", "reports/LITERATURE_LEDGER.json",
           "reports/U1_DIGEST.json"),
    "U3": ("results/registry.json", "reports/CONSTRAINT_AUDIT.json", "reports/KNIFE_EDGE_SCREEN.json"),
    "U4": ("figures/registry.json", "figures/latex_includes.tex"),
    "U5": ("paper/main.tex",),
}


def missing_reports(ws: WorkspacePaths, unit: str, role: str = "") -> list[str]:
    required = _READY[unit]
    if role == "U3:robustness":
        required += ("reports/DATA_FREEZE.json", "reports/ROBUSTNESS_REPORT.md", "reports/CLAIMS.json")
    if role == "U5:layout":
        required += ("paper/main.pdf",)
    missing = []
    for name in required:
        try:
            path = ws.work_dir / name
            if not path.is_file() or not path.stat().st_size:
                missing.append(name)
        except OSError:
            missing.append(name)
    return missing


def _report(path: Path, name: str) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    for field in ("updated_at", "generated_at", "checked_at", "timestamp"):
        data.pop(field, None)
    if name == "results/registry.json" and isinstance(data.get("results"), dict):
        for row in data["results"].values():
            if isinstance(row, dict) and "value" in row:
                row.pop("updated_at", None)
    if name == "figures/registry.json":
        rows = data.get("figures", {})
        for row in rows.values() if isinstance(rows, dict) else rows if isinstance(rows, list) else ():
            if isinstance(row, dict):
                row.pop("updated_at", None)
                row.pop("vision_sha256", None)  # Figure bytes are checked separately.
                status = row.get("vision_status")
                if status in ("cached_pass", "cached_fail"):
                    row["vision_status"] = "passed" if status == "cached_pass" else "failed"
    return data


def progress_hash(ws: WorkspacePaths, unit: str, *, reviewing: bool = False) -> str:
    """Ignore reproducible build noise only for stall detection, never for approval."""
    paths = unit_files(ws, unit)
    if unit == "U5" and ws.literature_ledger_json.is_file():
        paths.append(ws.literature_ledger_json)
    files = []
    normalized = {}
    for path in paths:
        name = path.relative_to(ws.work_dir).as_posix()
        suffix = path.suffix.lower()
        if suffix in {".log", ".tmp"} or name == "figures/vision_ledger.json":
            continue
        if (reviewing or unit == "U5") and not review_source(unit, name):
            continue
        if unit == "U5" and suffix in {".out", ".synctex"}:
            continue
        if unit == "U4" and suffix == ".pdf":
            raw = path.read_bytes()
            raw = re.sub(rb"/(?:CreationDate|ModDate)\s*\(D:[^)]{1,48}\)|/ID\s*\[\s*<[a-fA-F0-9]+>\s*<[a-fA-F0-9]+>\s*\]", b"", raw)
            normalized[name] = hashlib.sha256(raw).hexdigest()
            continue
        if (name.startswith("reports/") or name in {"figures/registry.json", "results/registry.json"}) and suffix == ".json":
            data = _report(path, name)
            if data is not None:
                normalized[name] = data
                continue
        files.append(path)
    return hash_files(ws, files, normalized)


def _signature(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def shell_read_scope(command: str, *, ranges_only: bool = False) -> str:
    """Track explicit ranges, optionally distinguishing search expressions on research materials."""
    parts = _SLICE.findall(command)
    if ranges_only:
        parts = [p for p in parts if not p.lower().startswith(("grep ", "rg "))]
    return "|range=" + _signature(parts) if parts else ""


def _advanced_solver(result: Any) -> bool:
    if not isinstance(result, dict) or result.get("success") is False:
        return False
    content = result.get("content")
    for item in content if isinstance(content, list) else [content]:
        raw = item.get("text", item) if isinstance(item, dict) else item
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except ValueError:
                continue
        if (isinstance(raw, dict) and raw.get("ok") is True and raw.get("status") == "running"
                and raw.get("checkpoint_advanced") is True):
            return True
    return False


def _tool_error(result: Any) -> str:
    """ZCode can report a successful transport even if the MCP tool returned an error."""
    if not isinstance(result, dict):
        return ""
    fallback = "工具执行失败" if result.get("success") is False else ""
    content = result.get("content")
    items = content if isinstance(content, list) else [content]
    for item in items:
        raw = item.get("text") if isinstance(item, dict) and "text" in item else item
        if isinstance(raw, str):
            if raw.startswith("MCP tool returned an error:"):
                fallback = "工具返回错误"
            start = raw.find("{")
            if start < 0:
                continue
            try:
                raw, _ = json.JSONDecoder().raw_decode(raw, start)
            except ValueError:
                continue
        if not isinstance(raw, dict):
            continue
        if raw.get("ok") is False or raw.get("status") in ("unavailable", "interrupted", "stalled"):
            if raw.get("error"):
                return str(raw["error"])[:180]
            issues = raw.get("issues")
            if isinstance(issues, list) and issues and isinstance(issues[0], dict) and issues[0].get("code"):
                return str(issues[0]["code"])[:100]
            return str(raw.get("status") or raw.get("vision_status") or "工具返回错误")[:100]
    return fallback


class TurnProgress:
    """Observe completed batches, deduplicating parallel calls and ignoring streaming events."""

    costly_tools = _EXPENSIVE

    def __init__(self, ws: WorkspacePaths, unit: str, *, judge: bool = False, closing: bool = False) -> None:
        self.ws = ws
        self.unit = unit
        self.judge = judge
        self.closing = closing
        self._digest = "" if judge else self._content()
        self._visits: deque[set[str]] = deque(maxlen=WINDOW)
        self._pending: dict[str, set[str]] = {}
        self._solver_progress: set[str] = set()
        self._errors: dict[str, str] = {}
        self._seen: Counter[str] = Counter()
        self._judge_reads: deque[set[str]] = deque(maxlen=JUDGE_REPEATS)
        self._duplicates = 0
        self._unchanged = 0
        self._checks: Counter[str] = Counter()

    def _content(self) -> str:
        return progress_hash(self.ws, self.unit)

    def _incomplete(self) -> bool:
        return bool(missing_reports(self.ws, self.unit))

    def observe(self, event: ParsedStreamEvent) -> None:
        if event.kind != "tool":
            return
        payload = event.raw.get("payload") or {}
        call = str(payload.get("toolCallId"))
        if payload.get("kind") == "scheduled":
            args = payload.get("input")
            if isinstance(args, dict):
                self._pending[call] = self._targets(canonical_tool_name(event.tool_name), args)
        elif payload.get("kind") == "result":
            for target in self._pending.get(call, ()):
                if target.startswith("wait_task:") and _advanced_solver(payload.get("result")):
                    self._solver_progress.add(call)
                if target.partition(":")[0] in self.costly_tools:
                    self._errors[target] = _tool_error(payload.get("result"))
        elif payload.get("kind") == "batch":
            ids = payload.get("toolCallIds") or []
            if not ids:
                return
            targets: set[str] = set()
            for tool_id in ids:
                ident = str(tool_id)
                pending = self._pending.pop(ident, set())
                if ident in self._solver_progress:
                    self._solver_progress.discard(ident)
                    for target in pending:
                        self._checks.pop(target, None)
                    self._unchanged = 0
                    self._visits.clear()
                else:
                    targets.update(pending)
            self._complete_batch(targets)

    def _targets(self, tool: str, args: dict[str, Any]) -> set[str]:
        name = canonical_tool_name(tool)
        if self.judge:
            return {_signature([name, args])} if name in {"Read", "Grep", "Glob"} else set()
        if name == "Bash":
            command = str(args.get("command", ""))
            paths = {p.lower().replace("\\", "/") for p in _PATH.findall(command)}
            scope = shell_read_scope(command)
            return {"Bash:" + _signature(p) + scope for p in paths} or {"Bash:" + _signature(command)}
        if name in _EXPENSIVE or name in {"Read", "Grep", "Glob", "view_figure", "lookup_fact",
                                          "verify_derivation", "register_result", "pick_figure_template"}:
            if name == "check_figure":
                return {name + ":" + _signature([args.get("fig_id"), args.get("pdf") or args.get("pdf_path"),
                                                args.get("src") or args.get("src_path"), args.get("width_mm"),
                                                args.get("track", "matplotlib"), args.get("use_vision", True)])}
            if name == "compile_tex":
                return {name + ":" + _signature([args.get("tex_file") or "main.tex",
                                                args.get("precompile_fix", True), args.get("runs", 2)])}
            if name == "wait_task":
                return {name + ":" + _signature(args.get("task_id"))}
            return {name + ":" + _signature(args)}
        return set()

    def _reset(self) -> None:
        self._unchanged = 0
        self._visits.clear()
        self._checks.clear()
        self._errors.clear()

    def _complete_batch(self, targets: set[str]) -> None:
        if self.judge:
            self._duplicates = self._duplicates + 1 if targets and all(self._seen[t] for t in targets) else 0
            self._judge_reads.append(targets)
            self._seen.update(targets)
            # A second pass over many different sections may be deliberate cross-checking.
            if self._duplicates >= JUDGE_REPEATS and (
                len(set().union(*self._judge_reads)) <= 4 or all(self._seen[t] >= 3 for t in targets)
            ):
                raise RepeatedToolLoop(f"{self.unit} 评委连续 {JUDGE_REPEATS} 批重复相同读取，未给出有效结论。")
            return

        self._unchanged += 1
        self._visits.append(targets)
        # Do not accumulate occasional independent checks over an entire long turn.
        if len(self._visits) >= CLOSING_WINDOW and self._checks:
            recent = set().union(*list(self._visits)[-CLOSING_WINDOW:-1])
            for key in list(self._checks):
                if key not in recent:
                    del self._checks[key]
        costly = {t for t in targets if t.partition(":")[0] in self.costly_tools}
        # Most batches are first visits to independent figures, pages or result files.
        # Rehash the working tree on repeated checks and at observation boundaries.
        if self._unchanged % 8 and not any(self._checks[key] for key in costly):
            self._checks.update(costly)
            return
        try:
            digest = self._content()
        except OSError:
            # Losing an observation to a file lock is not evidence of stagnation.
            self._reset()
            return
        if digest != self._digest:
            self._digest = digest
            self._reset()
            return
        for key in costly:
            name = key.partition(":")[0]
            self._checks[key] += 1
            # A single legal wait may span 10 keepalives. Do not interrupt a live solver.
            error = self._errors.get(key)
            limit = 14 if name == "wait_task" and not error else CHECK_REPEATS
            if self._checks[key] >= limit:
                raise RepeatedToolLoop(
                    f"{self.unit} 对相同目标重复调用 {name} 达 {limit} 次，产物无实质变化。"
                    + (f"工具仍不可用或执行失败，已停止重试。{error}" if error else ""),
                    blocked=bool(error),
                )
        if self.closing and self._unchanged >= CLOSING_WINDOW:
            last = list(self._visits)[-CLOSING_WINDOW:]
            if len(set().union(*last)) < CLOSING_WINDOW // 2:
                raise RepeatedToolLoop(f"{self.unit} 收尾回合连续 {self._unchanged} 批未推进产物，且缺少新核验目标。")
        if self._unchanged < WINDOW or (self._unchanged < INCOMPLETE_WINDOW and self._incomplete()):
            return
        # Sporadic grep/sed variants amidst a broader audit still revisit the same document.
        # Sustained traversal of different ranges has its own evidence of progress.
        scopes: dict[str, set[str]] = {}
        for group in self._visits:
            for key in group:
                base, _, scope = key.partition("|range=")
                if scope:
                    scopes.setdefault(base, set()).add(scope)
        groups = [
            {key if len(scopes.get(key.partition("|range=")[0], ())) >= 8 else key.partition("|range=")[0]
             for key in batch} for batch in self._visits
        ]
        visits = Counter(key for batch in groups for key in batch)
        repeats = sum(visits.values()) - len(visits)
        # Parallel reads may include one shared reference alongside a new section in every batch.
        covered: set[str] = set()
        repeated_batches = 0
        for batch in groups:
            if batch and batch <= covered:
                repeated_batches += 1
            covered.update(batch)
        if repeats >= 24 and repeated_batches >= 12 and max(visits.values()) >= 6:
            common = ", ".join(dict.fromkeys(key.partition(":")[0] for key, _ in visits.most_common(3)))
            raise RepeatedToolLoop(
                f"{self.unit} 连续 {self._unchanged} 批工具操作未改变产物，最近 {WINDOW} 批重复访问 "
                f"{repeats} 次，主要涉及 {common}。"
            )
