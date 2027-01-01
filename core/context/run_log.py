"""Per-workspace structured execution log store persisted in .workspace/telemetry/run.log.jsonl."""

from __future__ import annotations

import json
import re
import threading
import weakref
from pathlib import Path
from typing import Any

from core.contracts.schemas import utc_now_iso
from core.runner.stream_parser import ParsedStreamEvent


# Reserve a small portion of each stage's rolling history for infrequent milestones.
MILESTONE_TAGS = frozenset({
    "skill_loaded", "skill_reference", "skill_fallback", "guide_loaded", "handoff_loaded",
    "handoff_saved", "checkpoint_reused", "session_rollover", "gate_result", "judge_verdict",
    "deliverables_packaged",
})

_STAGE_TODO_CALL = re.compile(r"^(?:\[primary\]\s+)?工具参数 · (?:TodoWrite|todo_write)\s+\{", re.IGNORECASE)


def is_stage_todo_log(tag: str, message: str) -> bool:
    """Recognize a main stage agent's TodoWrite argument record."""
    return tag == "tool_detail" and bool(_STAGE_TODO_CALL.match(message))


def stage_log_window(rows: list[dict[str, Any]], limit: int = 1000) -> list[dict[str, Any]]:
    """Bound a stage's rolling history while protecting its setup milestones (0 = no limit)."""
    if limit <= 0 or len(rows) <= limit:
        return rows
    protected = {row["seq"] for row in rows if row.get("milestone")}
    if len(protected) > 64:
        protected = set(sorted(protected)[-64:])
    drop = len(rows) - limit
    kept = []
    for row in rows:
        if drop and row["seq"] not in protected:
            drop -= 1
        else:
            kept.append(row)
    return kept


class _LogWriterState:
    """Weak-referenceable lock and sequence cache for one run.log.jsonl file."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.next_seq: int | None = None
        self.last_size: int = -1
        self.last_mtime_ns: int = -1


_LOG_STATES: weakref.WeakValueDictionary[Path, _LogWriterState] = weakref.WeakValueDictionary()
_LOG_STATES_GUARD = threading.Lock()


def _state_for(path: Path) -> _LogWriterState:
    key = path.resolve()
    with _LOG_STATES_GUARD:
        st = _LOG_STATES.get(key)
        if st is None:
            st = _LogWriterState()
            _LOG_STATES[key] = st
        return st


class RunLogStore:
    """Thread-safe JSONL append/read store for per-stage workspace execution logs."""

    def __init__(self, log_file: Path) -> None:
        self.log_file = log_file.resolve()
        self._state = _state_for(self.log_file)
        self._lock = self._state.lock

    def append(
        self,
        *,
        unit: str,
        message: str,
        level: str = "info",
        tag: str = "engine",
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Append one structured log record with an O(1) cached monotonic sequence number."""
        clean_msg = str(message or "").strip()
        if not clean_msg:
            return {}
        log_message = clean_msg[:2000]
        if is_stage_todo_log(tag, clean_msg):
            # Keep the runner's 4000-character arguments plus the tool prefix when possible.
            # The complete serialized record must fit in the 16 KiB sequence-recovery tail.
            candidate = clean_msg[:4096]
            if len(json.dumps(candidate, ensure_ascii=False).encode("utf-8")) <= 15_000:
                log_message = candidate
        with self._lock:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            seq = self._next_seq_unlocked()
            entry = {
                "seq": seq,
                "timestamp": timestamp or utc_now_iso(),
                "unit": str(unit or "U1").upper(),
                "level": level,
                "tag": tag,
                "message": log_message,
            }
            if tag in MILESTONE_TAGS:
                entry["milestone"] = True
            with self.log_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
            try:
                st = self.log_file.stat()
                self._state.last_size = st.st_size
                self._state.last_mtime_ns = st.st_mtime_ns
            except OSError:
                self._state.last_size = -1
                self._state.last_mtime_ns = -1
            self._state.next_seq = seq + 1
            return entry

    def _read_tail_after_seq(self, *, after_seq: int, file_size: int) -> tuple[list[dict[str, Any]], int] | None:
        """Scan backward in doubling chunks from EOF when reading incremental deltas on large logs."""
        chunk_bytes = 65_536
        while chunk_bytes < file_size:
            offset = max(0, file_size - chunk_bytes)
            try:
                with self.log_file.open("rb") as fh:
                    fh.seek(offset)
                    data = fh.read(file_size - offset)
            except OSError:
                return None
            raw_lines = data.splitlines()
            if offset > 0 and raw_lines:
                raw_lines = raw_lines[1:]
            parsed: list[dict[str, Any]] = []
            first_seq: int | None = None
            last_seq = max(0, after_seq)
            for raw in raw_lines:
                stripped = raw.strip()
                if not stripped:
                    continue
                try:
                    obj = json.loads(stripped.decode("utf-8", errors="replace"))
                except ValueError:
                    continue
                if not isinstance(obj, dict):
                    continue
                seq = int(obj.get("seq") or 0)
                if first_seq is None:
                    first_seq = seq
                if seq > last_seq:
                    last_seq = seq
                if seq > after_seq:
                    parsed.append(obj)
            if first_seq is not None and first_seq <= after_seq:
                return parsed, last_seq
            if offset == 0:
                return parsed, last_seq
            chunk_bytes *= 4
        return None

    def read(self, *, after_seq: int = 0, limit: int = 500) -> tuple[list[dict[str, Any]], int]:
        """Read entries with seq > after_seq up to limit, returning (entries, next_seq)."""
        if not self.log_file.is_file():
            return [], max(0, after_seq)
        last_seq = max(0, after_seq)
        if after_seq > 0:
            try:
                size = self.log_file.stat().st_size
            except OSError:
                size = 0
            if size > 131_072:
                with self._lock:
                    tail_res = self._read_tail_after_seq(after_seq=after_seq, file_size=size)
                if tail_res is not None:
                    entries, tail_last = tail_res
                    if limit > 0 and len(entries) > limit:
                        entries = entries[-limit:]
                    return entries, tail_last
        entries: list[dict[str, Any]] = []
        with self._lock:
            try:
                raw_bytes = self.log_file.read_bytes()
            except OSError:
                return [], last_seq
        for raw in raw_bytes.splitlines():
            stripped = raw.strip()
            if not stripped:
                continue
            try:
                obj = json.loads(stripped.decode("utf-8", errors="replace"))
            except ValueError:
                continue
            if not isinstance(obj, dict):
                continue
            seq = int(obj.get("seq") or 0)
            if seq > last_seq:
                last_seq = seq
            if seq > after_seq:
                entries.append(obj)
        if limit > 0 and len(entries) > limit:
            entries = entries[-limit:]
        return entries, last_seq

    def _next_seq_unlocked(self) -> int:
        if not self.log_file.is_file():
            self._state.next_seq = 1
            self._state.last_size = -1
            self._state.last_mtime_ns = -1
            return 1
        try:
            st = self.log_file.stat()
        except OSError:
            return 1
        if (
            self._state.next_seq is not None
            and st.st_size == self._state.last_size
            and st.st_mtime_ns == self._state.last_mtime_ns
        ):
            return self._state.next_seq
        if st.st_size == 0:
            self._state.next_seq = 1
            self._state.last_size = 0
            self._state.last_mtime_ns = st.st_mtime_ns
            return 1
        # Only read the tail of the log file (up to 16 KiB) to find the last valid sequence number in O(1).
        tail_bytes = min(st.st_size, 16_384)
        try:
            with self.log_file.open("rb") as fh:
                if st.st_size > tail_bytes:
                    fh.seek(st.st_size - tail_bytes)
                data = fh.read(tail_bytes)
        except OSError:
            return 1
        lines = [ln for ln in data.splitlines() if ln.strip()]
        for raw in reversed(lines[-5:]):
            try:
                obj = json.loads(raw.decode("utf-8", errors="replace"))
                if isinstance(obj, dict) and isinstance(obj.get("seq"), int):
                    next_seq = obj["seq"] + 1
                    self._state.next_seq = next_seq
                    self._state.last_size = st.st_size
                    self._state.last_mtime_ns = st.st_mtime_ns
                    return next_seq
            except ValueError:
                continue
        next_seq = len(lines) + 1
        self._state.next_seq = next_seq
        self._state.last_size = st.st_size
        self._state.last_mtime_ns = st.st_mtime_ns
        return next_seq


def format_stream_event_for_log(
    role: str,
    ev: ParsedStreamEvent,
    *,
    tool_call_names: dict[str, str] | None = None,
    seen_tool_calls: set[str] | None = None,
) -> tuple[str, str, str] | None:
    """Translate a stream event into (level, tag, message) for live stage logs."""
    if ev.kind == "heartbeat":
        phase = {"startup": "等待首个运行事件", "model_request_started": "模型请求已发出，等待响应",
                 "model_retry_scheduled": "正在等待模型请求重试", "tool": "上个事件为工具调用"}.get(
                     ev.raw_type, f"上个事件为 {ev.raw_type}")
        return "info", "heartbeat", f"[{role}] 进程仍在运行，{int(ev.elapsed_s)} 秒无新事件，{phase}。"
    if ev.kind == "model_retry_scheduled":
        status = f"（HTTP {ev.raw['statusCode']}）" if ev.raw.get("statusCode") else ""
        delay = f"{ev.raw['delayMs'] / 1000:.1f} 秒后" if "delayMs" in ev.raw else ""
        return "warn", "provider_retry", f"[{role}] 模型请求暂时失败{status}，{delay}重试当前请求。"
    if ev.kind == "model_stream_stalled":
        return "warn", "provider_stalled", f"[{role}] 模型响应流长时间未更新。"
    if ev.kind == "judge_retry":
        return "warn", "judge_retry", f"[{role}] {ev.text or '模型请求失败'}，单独补评一次。"

    if ev.kind == "tool":
        call_id = str(getattr(ev, "tool_call_id", "") or "")
        resolved_tool = ev.tool_name
        if tool_call_names is not None and call_id:
            if resolved_tool:
                tool_call_names[call_id] = resolved_tool
            else:
                resolved_tool = tool_call_names.get(call_id, "")
        if ev.error_message:
            return ("warn", f"tool:{resolved_tool or 'unknown'}", f"[{role}] 工具异常: {ev.error_message}")
        # The embedded CLI emits both scheduled and started for one tool call, plus periodic
        # "running" updates for long calls. Log one line per tool_call_id (errors still surface above).
        if (ev.raw.get("payload") or {}).get("kind") == "scheduled":
            return None
        if resolved_tool:
            call_id = str(getattr(ev, "tool_call_id", "") or "")
            if seen_tool_calls is not None and call_id:
                if call_id in seen_tool_calls:
                    return None
                seen_tool_calls.add(call_id)
            return ("info", f"tool:{resolved_tool}", f"[{role}] 调用工具 {resolved_tool}")
        return None

    if ev.kind == "model_step":
        inp = int(ev.usage.get("input_tokens") or 0)
        out = int(ev.usage.get("output_tokens") or 0)
        cr = int(ev.usage.get("cache_read_tokens") or 0)
        cw = int(ev.usage.get("cache_write_tokens") or 0)
        rate = f"{(cr / inp) * 100:.1f}%" if (ev.cache_reported and inp > 0) else "未回报"
        skip = f" · skip={ev.live_cut_skip_reason}" if ev.live_cut_skip_reason else ""
        if skip and ev.live_cut_provider_tokens and ev.live_cut_estimate_tokens:
            skip += f" · 决策前本地估算={ev.live_cut_estimate_tokens:,}，服务端推算={ev.live_cut_provider_tokens:,}"
        msg = f"[{role}] 模型步骤完成 · 缓存命中 {rate} · in={inp:,} (read={cr:,}, write={cw:,}) out={out:,}{skip}"
        return ("info", "model_step", msg)

    if ev.kind == "compact":
        pre = int(ev.compact_payload.get("preTokens") or ev.compact_payload.get("preCompactTokenCount") or 0)
        post = int(ev.compact_payload.get("postTokens") or ev.compact_payload.get("postCompactTokenCount") or 0)
        saved = max(0, pre - post) if pre and post else int(ev.compact_payload.get("tokensSaved") or 0)
        label = "动态小切" if ev.compact_kind == "live_cut" else "锚点硬压"
        return ("ok", f"compact:{ev.compact_kind}", f"[{role}] {label}完成 · 估算 {pre:,} -> {post:,} (释放 {saved:,} tokens)")

    if ev.kind == "compact_failed":
        return ("warn", "compact_failed", f"[{role}] 自动压缩失败 · 当前上下文 {ev.context_used or 0:,} tokens")

    if ev.kind == "turn_failed":
        return ("error", "turn_failed", f"[{role}] 回合失败: {ev.error_message or 'unknown error'}")

    if ev.kind == "text":
        snippet = " ".join(ev.text.strip().split())
        if snippet:
            return ("info", "assistant", f"[{role}] {snippet[:260]}")
    return None
