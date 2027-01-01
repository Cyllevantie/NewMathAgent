"""Per-workspace Server-Sent Events pub/sub hub with backpressure accounting and subscriber caps."""

from __future__ import annotations

import asyncio
import json
import threading
import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, AsyncIterator

from core.contracts.schemas import utc_now_iso

DEFAULT_COALESCABLE_EVENTS: frozenset[str] = frozenset({"telemetry", "progress", "cache_update"})


@dataclass
class _Subscriber:
    """Active subscriber handle registered under one project_id."""

    loop: asyncio.AbstractEventLoop
    queue: asyncio.Queue[str | None]


class SSEHub:
    """Thread-safe async pub/sub broker delivering SSE frames scoped by project_id."""

    def __init__(
        self,
        *,
        max_queue_size: int = 256,
        max_subscribers_per_project: int = 32,
        coalesce_interval_s: float = 0.05,
        coalescable_events: frozenset[str] = DEFAULT_COALESCABLE_EVENTS,
    ) -> None:
        self.max_queue_size = max(1, int(max_queue_size))
        self.max_subscribers_per_project = max(1, int(max_subscribers_per_project))
        self.coalesce_interval_s = max(0.0, float(coalesce_interval_s))
        self.coalescable_events = frozenset(coalescable_events)

        self._lock = threading.Lock()
        self._subscribers: dict[str, list[_Subscriber]] = defaultdict(list)
        self._dropped_by_project: dict[str, int] = defaultdict(int)
        self._dropped_total = 0
        self._coalesced_total = 0
        self._evicted_total = 0
        self._last_coalesce_ts: dict[tuple[str, str], float] = {}
        self._pending_coalesced: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
        self._trailing_timers: dict[tuple[str, str], threading.Timer] = {}

    @property
    def dropped_count(self) -> int:
        """Total frames dropped across all projects due to full subscriber queues."""
        with self._lock:
            return self._dropped_total

    @property
    def coalesced_count(self) -> int:
        """Total high-frequency repeatable events coalesced within the throttle window."""
        with self._lock:
            return self._coalesced_total

    @property
    def evicted_count(self) -> int:
        """Total oldest subscribers evicted after hitting max_subscribers_per_project."""
        with self._lock:
            return self._evicted_total

    def dropped_count_for(self, project_id: str) -> int:
        """Return total dropped frames recorded for one project_id."""
        with self._lock:
            return self._dropped_by_project.get(project_id, 0)

    def subscriber_count(self, project_id: str) -> int:
        """Return active subscriber count for one project_id."""
        with self._lock:
            return len(self._subscribers.get(project_id, ()))

    def stats(self) -> dict[str, Any]:
        """Return a snapshot of hub counters and active subscriber counts."""
        with self._lock:
            return {
                "dropped_total": self._dropped_total,
                "coalesced_total": self._coalesced_total,
                "evicted_total": self._evicted_total,
                "active_projects": len(self._subscribers),
                "active_subscribers": sum(len(v) for v in self._subscribers.values()),
            }

    def _record_drop(self, project_id: str) -> None:
        with self._lock:
            self._dropped_total += 1
            self._dropped_by_project[project_id] += 1

    @staticmethod
    def _frame_event_type(frame: str) -> str:
        if frame.startswith("event: "):
            return frame[7:].split("\n", 1)[0].strip()
        return ""

    def _safe_put(self, project_id: str, queue: asyncio.Queue[str | None], frame: str, event_type: str = "") -> None:
        """Enqueue inside the subscriber event loop; protect terminal/error events by evicting progress."""
        try:
            queue.put_nowait(frame)
            return
        except asyncio.QueueFull:
            pass
        priority = event_type in {
            "workflow_done",
            "operation_completed",
            "operation_failed",
            "operation_cancelled",
            "operation_cancel_requested",
            "confirm_required",
            "discussion_proposal_resolved",
        }
        if priority:
            buffered: list[str | None] = []
            while True:
                try:
                    buffered.append(queue.get_nowait())
                except asyncio.QueueEmpty:
                    break
            evict_idx = next(
                (
                    i
                    for i, item in enumerate(buffered)
                    if item is not None
                    and self._frame_event_type(item) not in {
                        "workflow_done",
                        "operation_completed",
                        "operation_failed",
                        "operation_cancelled",
                        "confirm_required",
                    }
                ),
                None,
            )
            if evict_idx is not None:
                buffered.pop(evict_idx)
                self._record_drop(project_id)
                buffered.append(frame)
                for item in buffered:
                    try:
                        queue.put_nowait(item)
                    except asyncio.QueueFull:
                        break
                return
            for item in buffered:
                try:
                    queue.put_nowait(item)
                except asyncio.QueueFull:
                    break
        self._record_drop(project_id)

    @staticmethod
    def _signal_close(queue: asyncio.Queue[str | None]) -> None:
        """Deliver a close sentinel to an evicted subscriber queue even when currently full."""
        while True:
            try:
                queue.put_nowait(None)
                return
            except asyncio.QueueFull:
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    return

    def _dispatch_frame(
        self,
        project_id: str,
        targets: list[_Subscriber],
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        envelope = {"type": event_type, "timestamp": utc_now_iso(), "payload": payload}
        frame = f"event: {event_type}\ndata: {json.dumps(envelope, ensure_ascii=False)}\n\n"
        for sub in targets:
            if sub.loop.is_closed():
                continue
            try:
                sub.loop.call_soon_threadsafe(self._safe_put, project_id, sub.queue, frame, event_type)
            except RuntimeError:
                continue

    def _cancel_trailing_key_locked(self, key: tuple[str, str]) -> threading.Timer | None:
        self._pending_coalesced.pop(key, None)
        return self._trailing_timers.pop(key, None)

    def _cancel_project_trailing_locked(self, project_id: str) -> list[threading.Timer]:
        for k in [k for k in self._pending_coalesced if k[0] == project_id]:
            self._pending_coalesced.pop(k, None)
        timers: list[threading.Timer] = []
        for k in [k for k in self._trailing_timers if k[0] == project_id]:
            t = self._trailing_timers.pop(k, None)
            if t is not None:
                timers.append(t)
        return timers

    def _schedule_trailing_locked(self, key: tuple[str, str], delay: float) -> None:
        if key in self._trailing_timers:
            return
        timer_ref: list[threading.Timer | None] = [None]

        def _flush() -> None:
            self._flush_trailing(key, timer_ref[0])

        timer = threading.Timer(max(0.001, delay), _flush)
        timer.daemon = True
        timer_ref[0] = timer
        self._trailing_timers[key] = timer
        timer.start()

    def _flush_trailing(self, key: tuple[str, str], expected_timer: threading.Timer | None) -> None:
        project_id = key[0]
        with self._lock:
            if expected_timer is not None and self._trailing_timers.get(key) is not expected_timer:
                return
            self._trailing_timers.pop(key, None)
            pending = self._pending_coalesced.pop(key, None)
            if pending is None:
                return
            targets = list(self._subscribers.get(project_id, ()))
            if not targets:
                return
            self._last_coalesce_ts[key] = time.monotonic()
            event_type, payload = pending
        self._dispatch_frame(project_id, targets, event_type, payload)

    def publish(self, project_id: str, event_type: str, payload: dict[str, Any]) -> None:
        """Broadcast one SSE event to all active subscribers of a workspace."""
        now = time.monotonic()
        stale_timer: threading.Timer | None = None
        with self._lock:
            targets = list(self._subscribers.get(project_id, ()))
            if not targets:
                return
            live_streaming = (
                event_type == "live_thinking"
                and isinstance(payload, dict)
                and isinstance(payload.get("snapshot"), dict)
                and bool(payload["snapshot"].get("active"))
                and payload["snapshot"].get("phase") == "stream"
            )
            channel = payload.get("channel") if isinstance(payload, dict) else ""
            if self.coalesce_interval_s > 0.0 and (event_type in self.coalescable_events or live_streaming):
                key = (project_id, f"{event_type}:{channel}" if event_type == "live_thinking" else event_type)
                last = self._last_coalesce_ts.get(key)
                if last is not None and (now - last) < self.coalesce_interval_s:
                    self._coalesced_total += 1
                    self._pending_coalesced[key] = (event_type, payload)
                    self._schedule_trailing_locked(key, self.coalesce_interval_s - (now - last))
                    return
                stale_timer = self._cancel_trailing_key_locked(key)
                self._last_coalesce_ts[key] = now
            elif event_type == "live_thinking":
                # Terminal / non-streaming live_thinking frame supersedes any pending trailing stream chunk.
                stale_timer = self._cancel_trailing_key_locked((project_id, f"live_thinking:{channel}"))

        if stale_timer is not None:
            stale_timer.cancel()
        self._dispatch_frame(project_id, targets, event_type, payload)

    async def subscribe(
        self,
        project_id: str,
        *,
        initial_events: list[tuple[str, dict[str, Any]]] | None = None,
        heartbeat_s: float = 20.0,
        max_events: int | None = None,
        maxsize: int | None = None,
    ) -> AsyncIterator[str]:
        """Yield SSE frames for a workspace until client disconnect, eviction, or max_events cap."""
        loop = asyncio.get_running_loop()
        qsize = self.max_queue_size if maxsize is None else max(1, int(maxsize))
        queue: asyncio.Queue[str | None] = asyncio.Queue(maxsize=qsize)
        entry = _Subscriber(loop=loop, queue=queue)

        evicted: list[_Subscriber] = []
        with self._lock:
            subs = self._subscribers[project_id]
            while len(subs) >= self.max_subscribers_per_project:
                oldest = subs.pop(0)
                evicted.append(oldest)
                self._evicted_total += 1
            subs.append(entry)

        for old in evicted:
            if not old.loop.is_closed():
                try:
                    old.loop.call_soon_threadsafe(self._signal_close, old.queue)
                except RuntimeError:
                    pass

        emitted = 0
        try:
            for ev_type, payload in initial_events or []:
                envelope = {"type": ev_type, "timestamp": utc_now_iso(), "payload": payload}
                yield f"event: {ev_type}\ndata: {json.dumps(envelope, ensure_ascii=False)}\n\n"
                emitted += 1
                if max_events is not None and emitted >= max_events:
                    return

            while True:
                try:
                    frame = await asyncio.wait_for(queue.get(), timeout=heartbeat_s)
                    if frame is None:
                        return
                    yield frame
                    emitted += 1
                    if max_events is not None and emitted >= max_events:
                        return
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            stale_timers: list[threading.Timer] = []
            with self._lock:
                subs = self._subscribers.get(project_id)
                if subs and entry in subs:
                    subs.remove(entry)
                if subs is not None and not subs:
                    self._subscribers.pop(project_id, None)
                    stale_timers = self._cancel_project_trailing_locked(project_id)
            for timer in stale_timers:
                timer.cancel()

    def close_project(self, project_id: str) -> int:
        """Close all SSE streams for one workspace and evict its tracking counters."""
        with self._lock:
            targets = self._subscribers.pop(project_id, [])
            self._dropped_by_project.pop(project_id, None)
            stale_keys = [k for k in self._last_coalesce_ts if k[0] == project_id]
            for k in stale_keys:
                self._last_coalesce_ts.pop(k, None)
            stale_timers = self._cancel_project_trailing_locked(project_id)
        for timer in stale_timers:
            timer.cancel()
        for sub in targets:
            if not sub.loop.is_closed():
                try:
                    sub.loop.call_soon_threadsafe(self._signal_close, sub.queue)
                except RuntimeError:
                    pass
        return len(targets)

    def close_all(self) -> int:
        """Close every open SSE stream cleanly during server shutdown."""
        with self._lock:
            all_subs: list[_Subscriber] = []
            for subs in self._subscribers.values():
                all_subs.extend(subs)
            self._subscribers.clear()
            self._dropped_by_project.clear()
            self._last_coalesce_ts.clear()
            all_timers = list(self._trailing_timers.values())
            self._trailing_timers.clear()
            self._pending_coalesced.clear()
        for timer in all_timers:
            timer.cancel()
        for sub in all_subs:
            if not sub.loop.is_closed():
                try:
                    sub.loop.call_soon_threadsafe(self._signal_close, sub.queue)
                except RuntimeError:
                    pass
        return len(all_subs)
