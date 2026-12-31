"""Read ZCode CLI rollout model-io files to expose real model reasoning, tool calls and generation timing."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass
class RolloutActivity:
    """One user-visible activity extracted from a completed model request."""

    kind: str  # thinking | tool_detail | model_timing
    ts: str = ""
    text: str = ""
    tool: str = ""
    call_id: str = ""
    arguments: str = ""
    output_tokens: int = 0
    duration_ms: int = 0
    tps: float = 0.0
    request_id: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


def _rollout_files(home_dir: Path, session_id: str = "") -> list[Path]:
    rollout_dir = Path(home_dir) / ".zcode" / "cli" / "rollout"
    if not rollout_dir.is_dir():
        return []
    files = sorted(rollout_dir.glob("model-io-*.jsonl"), key=lambda p: p.stat().st_mtime)
    if session_id:
        matched = [p for p in files if session_id in p.name]
        if matched:
            return matched
    return files


def _read_complete_lines(path: Path, offset: int) -> tuple[list[str], int]:
    """Return complete newline-terminated lines after offset and the new offset."""
    try:
        size = path.stat().st_size
    except OSError:
        return [], offset
    if size <= offset:
        return [], offset
    try:
        with path.open("rb") as fh:
            fh.seek(offset)
            chunk = fh.read(size - offset)
    except OSError:
        return [], offset
    cut = chunk.rfind(b"\n")
    if cut < 0:
        return [], offset
    complete = chunk[: cut + 1]
    lines = complete.decode("utf-8", errors="replace").splitlines()
    return [line for line in lines if line.strip()], offset + len(complete)


def _activity_from_line(
    line: str,
    seen_errors: set[str] | None = None,
    *,
    seen_error_ids: set[str] | None = None,
) -> list[RolloutActivity]:
    try:
        record = json.loads(line)
    except ValueError:
        return []
    if not isinstance(record, dict):
        return []
    response = record.get("response")
    if not isinstance(response, dict):
        return []
    seen = seen_errors if seen_errors is not None else (seen_error_ids if seen_error_ids is not None else set())
    ts = str(record.get("completedAt") or "")
    request_id = str(record.get("requestId") or "")
    duration_ms = int(record.get("durationMs") or 0)
    usage = response.get("usage") if isinstance(response.get("usage"), dict) else {}
    output_tokens = int(usage.get("outputTokens") or usage.get("output_tokens") or 0)
    activities: list[RolloutActivity] = []

    reasoning = str(response.get("reasoningText") or "").strip()
    if reasoning:
        activities.append(
            RolloutActivity(
                kind="thinking", ts=ts, text=reasoning[:12000], request_id=request_id,
                output_tokens=output_tokens, duration_ms=duration_ms,
            )
        )

    tool_calls = response.get("toolCalls")
    if isinstance(tool_calls, list):
        for call in tool_calls:
            if not isinstance(call, dict):
                continue
            name = str(call.get("name") or "")
            if not name:
                continue
            args = call.get("input")
            try:
                args_text = json.dumps(args, ensure_ascii=False) if args is not None else ""
            except (TypeError, ValueError):
                args_text = str(args)
            activities.append(
                RolloutActivity(
                    kind="tool_detail", ts=ts, tool=name,
                    call_id=str(call.get("id") or call.get("toolCallId") or ""),
                    arguments=args_text[:4000],
                    request_id=request_id, output_tokens=output_tokens, duration_ms=duration_ms,
                )
            )

    # Surface newly failed tool/MCP results (CLI emits tool.call.completed even for MCP isError=true).
    # Each rollout record re-sends a rolling conversation window where messageOffset is a global
    # index rather than a slice into `messages`. Prefer messages after the last assistant turn when
    # present, otherwise fall back to valid local offset / full window, and deduplicate by toolCallId.
    request = record.get("request")
    messages = request.get("messages") if isinstance(request, dict) else None
    if isinstance(messages, list):
        last_assistant_idx = -1
        for idx, msg in enumerate(messages):
            if isinstance(msg, dict) and msg.get("role") == "assistant":
                last_assistant_idx = idx
        if last_assistant_idx >= 0:
            candidate_msgs = messages[last_assistant_idx + 1 :]
        else:
            try:
                offset = int(request.get("messageOffset") or 0)
            except (TypeError, ValueError):
                offset = 0
            candidate_msgs = messages[offset:] if 0 < offset < len(messages) else messages
        for msg in candidate_msgs:
            if not isinstance(msg, dict) or msg.get("role") != "tool" or msg.get("isError") is not True:
                continue
            call_id = str(msg.get("toolCallId") or "")
            tool_name = str(msg.get("toolName") or "tool")
            err_content = msg.get("content")
            err_text = err_content if isinstance(err_content, str) else json.dumps(err_content, ensure_ascii=False)
            err_text = " ".join(str(err_text or "").split()).strip()
            dedupe_key = call_id or f"{tool_name}:{err_text[:120]}"
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            activities.append(
                RolloutActivity(
                    kind="tool_error", ts=ts,
                    tool=tool_name,
                    call_id=call_id,
                    text=err_text[:600] or "工具返回错误（isError=true）",
                    request_id=request_id,
                )
            )

    if output_tokens > 0 and duration_ms > 0:
        activities.append(
            RolloutActivity(
                kind="model_timing", ts=ts, request_id=request_id, output_tokens=output_tokens,
                duration_ms=duration_ms, tps=round(output_tokens / (duration_ms / 1000.0), 2),
            )
        )
    return activities


def collect_rollout_activity(
    home_dir: Path,
    *,
    session_id: str = "",
    offsets: dict[str, int] | None = None,
    seen_errors: set[str] | None = None,
    seen_error_ids: set[str] | None = None,
) -> list[RolloutActivity]:
    """Collect new activities from rollout files; pass offsets to make repeated calls incremental.

    ``seen_errors`` (optional, mutated in place) remembers toolCallIds whose isError result
    was already emitted, so a long-running tail does not re-emit the same failure for every
    later request.
    """
    store = offsets if offsets is not None else {}
    seen = seen_errors if seen_errors is not None else (seen_error_ids if seen_error_ids is not None else set())
    activities: list[RolloutActivity] = []
    for path in _rollout_files(Path(home_dir), session_id):
        key = str(path)
        start = store.get(key, 0)
        lines, new_offset = _read_complete_lines(path, start)
        if new_offset != start:
            store[key] = new_offset
        for line in lines:
            activities.extend(_activity_from_line(line, seen))
    return activities


def prime_rollout_offsets(home_dir: Path, *, session_id: str = "") -> dict[str, int]:
    """Record current file sizes so a tail only reports activity produced after this point."""
    offsets: dict[str, int] = {}
    for path in _rollout_files(Path(home_dir), session_id):
        try:
            offsets[str(path)] = path.stat().st_size
        except OSError:
            offsets[str(path)] = 0
    return offsets


class RolloutActivityTail:
    """Poll rollout files in a daemon thread and publish activities produced during this turn."""

    def __init__(self, home_dir: Path, *, session_id: str = "", interval_s: float = 1.0) -> None:
        self.home_dir = Path(home_dir)
        self.session_id = session_id
        self.interval_s = interval_s
        self.offsets = prime_rollout_offsets(self.home_dir, session_id=session_id)
        self.seen_errors: set[str] = set()
        self._seen_error_ids = self.seen_errors
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self, callback: Callable[[RolloutActivity], None]) -> None:
        def _loop() -> None:
            while not self._stop.wait(self.interval_s):
                try:
                    for activity in collect_rollout_activity(
                        self.home_dir,
                        session_id=self.session_id,
                        offsets=self.offsets,
                        seen_errors=self.seen_errors,
                    ):
                        callback(activity)
                except Exception:  # noqa: BLE001 - capture failure must never break the turn
                    time.sleep(0.5)

        self._thread = threading.Thread(target=_loop, name="nma-rollout-activity", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
