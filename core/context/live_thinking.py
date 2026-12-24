"""In-memory reasoning stream for the turn that is currently running.

The UI subscribes over SSE to show the model's thinking while it is still being produced.
Nothing here is persisted: completed reasoning already reaches the stage log and chat history
through the rollout activity records.
"""

from __future__ import annotations

import queue
import threading
import time
from typing import Any, Callable

MAX_TEXT_CHARS = 24_000
STALE_AFTER_S = 180.0
SUBSCRIBER_QUEUE_SIZE = 64


class LiveThinkingStore:
    """Thread-safe snapshot buffer keyed by ``project_id:channel``."""

    _lock = threading.RLock()
    _state: dict[str, dict[str, Any]] = {}
    _subscribers: dict[str, set[queue.Queue[dict[str, Any]]]] = {}
    _publisher: Callable[[str, dict[str, Any]], None] | None = None

    @classmethod
    def set_publisher(cls, publisher: Callable[[str, dict[str, Any]], None] | None) -> None:
        """Route snapshots into the app SSE hub so tabs reuse their single workspace stream."""
        with cls._lock:
            cls._publisher = publisher

    @classmethod
    def key(cls, project_id: str, channel: str) -> str:
        return f"{project_id}:{channel or 'primary'}"

    @classmethod
    def _entry(cls, key: str) -> dict[str, Any]:
        entry = cls._state.get(key)
        if entry is None:
            now = time.monotonic()
            entry = {
                "active": False,
                "phase": "idle",
                "text": "",
                "tool": "",
                "started_at": now,
                "request_started_at": now,
                "phase_started_at": now,
                "updated_at": now,
            }
            cls._state[key] = entry
        return entry

    @classmethod
    def begin(cls, key: str) -> None:
        with cls._lock:
            now = time.monotonic()
            entry = cls._entry(key)
            entry.update(
                active=True,
                phase="stream",
                text="",
                tool="",
                started_at=now,
                phase_started_at=now,
                updated_at=now,
            )
            if not entry.get("request_started_at"):
                entry["request_started_at"] = now
        cls._publish(key)

    @classmethod
    def request_started(cls, key: str) -> None:
        with cls._lock:
            now = time.monotonic()
            entry = cls._entry(key)
            entry.update(
                active=True,
                phase="request",
                tool="",
                text="",
                started_at=now,
                request_started_at=now,
                phase_started_at=now,
                updated_at=now,
            )
        cls._publish(key)

    @classmethod
    def delta(cls, key: str, text: str) -> None:
        if not text:
            return
        with cls._lock:
            now = time.monotonic()
            entry = cls._entry(key)
            entry["active"] = True
            entry["phase"] = "stream"
            entry["tool"] = ""
            entry["updated_at"] = now
            entry["text"] = (entry.get("text") or "") + text
            if len(entry["text"]) > MAX_TEXT_CHARS:
                entry["text"] = entry["text"][-MAX_TEXT_CHARS:]
        cls._publish(key)

    @classmethod
    def end_reasoning(cls, key: str) -> None:
        """Reasoning finished; the model is about to act or answer."""
        with cls._lock:
            entry = cls._entry(key)
            entry["phase"] = "request"
            entry["updated_at"] = time.monotonic()
        cls._publish(key)

    @classmethod
    def step_done(cls, key: str) -> None:
        """One model step completed; the workflow is now advancing (tools, gate, next turn)."""
        with cls._lock:
            now = time.monotonic()
            entry = cls._entry(key)
            entry.update(active=True, phase="step", phase_started_at=now, updated_at=now)
        cls._publish(key)

    @classmethod
    def block(cls, key: str, text: str) -> None:
        """Fallback for providers that only report reasoning once per model request."""
        clean = str(text or "").strip()
        if not clean:
            return
        with cls._lock:
            now = time.monotonic()
            entry = cls._entry(key)
            entry["active"] = True
            entry["updated_at"] = now
            merged = (entry.get("text") or "").strip()
            if merged.endswith(clean[-200:]):
                return
            entry["text"] = (merged + ("\n\n" if merged else "") + clean)[-MAX_TEXT_CHARS:]
        cls._publish(key)

    @classmethod
    def tool(cls, key: str, tool: str, arguments: str = "") -> None:
        with cls._lock:
            now = time.monotonic()
            entry = cls._entry(key)
            entry.update(
                active=True,
                phase="tool",
                tool=str(tool or "tool"),
                phase_started_at=now,
                updated_at=now,
            )
        cls._publish(key)

    @classmethod
    def finish(cls, key: str) -> None:
        with cls._lock:
            cls._state.pop(key, None)
        cls._publish(key)

    @classmethod
    def subscribe(cls, key: str) -> queue.Queue[dict[str, Any]]:
        """Register one SSE listener; the queue carries full snapshots, so drops lose no final state."""
        listener: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=SUBSCRIBER_QUEUE_SIZE)
        with cls._lock:
            cls._subscribers.setdefault(key, set()).add(listener)
        return listener

    @classmethod
    def unsubscribe(cls, key: str, listener: queue.Queue[dict[str, Any]]) -> None:
        with cls._lock:
            listeners = cls._subscribers.get(key)
            if not listeners:
                return
            listeners.discard(listener)
            if not listeners:
                cls._subscribers.pop(key, None)

    @classmethod
    def _publish(cls, key: str) -> None:
        """Push the latest snapshot to every listener; slow readers keep only the newest states."""
        with cls._lock:
            listeners = list(cls._subscribers.get(key, ()))
            publisher = cls._publisher
            if not listeners and publisher is None:
                return
            snap = cls.snapshot(key)
        for listener in listeners:
            try:
                listener.put_nowait(snap)
            except queue.Full:
                try:
                    listener.get_nowait()
                except queue.Empty:
                    pass
                try:
                    listener.put_nowait(snap)
                except queue.Full:
                    pass
        if publisher is not None:
            try:
                publisher(key, snap)
            except Exception:
                pass

    @classmethod
    def snapshot(cls, key: str) -> dict[str, Any]:
        with cls._lock:
            entry = cls._state.get(key)
            if entry is None:
                return {"active": False, "phase": "idle", "text": "", "elapsed_s": 0.0, "tool": ""}
            now = time.monotonic()
            active = bool(entry.get("active")) and (now - float(entry.get("updated_at") or now)) <= STALE_AFTER_S
            phase = str(entry.get("phase") or "idle")
            anchor = entry.get("phase_started_at") if phase != "request" else entry.get("request_started_at")
            return {
                "active": active,
                "phase": phase,
                "text": str(entry.get("text") or "") if active else "",
                "elapsed_s": max(0.0, round(now - float(anchor or now), 1)),
                "tool": str(entry.get("tool") or ""),
            }
