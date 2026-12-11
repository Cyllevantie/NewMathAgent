"""Per-workspace Server-Sent Events pub/sub hub for live workflow and telemetry updates."""

from __future__ import annotations

import asyncio
import json
import threading
from collections import defaultdict
from typing import Any, AsyncIterator

from core.contracts.schemas import utc_now_iso


class SSEHub:
    """Thread-safe async pub/sub broker delivering SSE frames scoped by project_id."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[tuple[asyncio.AbstractEventLoop, asyncio.Queue[str]]]] = defaultdict(list)

    def publish(self, project_id: str, event_type: str, payload: dict[str, Any]) -> None:
        """Broadcast one SSE event to all active subscribers of a workspace."""
        envelope = {"type": event_type, "timestamp": utc_now_iso(), "payload": payload}
        frame = f"event: {event_type}\ndata: {json.dumps(envelope, ensure_ascii=False)}\n\n"
        with self._lock:
            targets = list(self._subscribers.get(project_id, ()))
        for loop, queue in targets:
            if loop.is_closed():
                continue
            try:
                loop.call_soon_threadsafe(queue.put_nowait, frame)
            except (RuntimeError, asyncio.QueueFull):
                continue

    async def subscribe(
        self,
        project_id: str,
        *,
        initial_events: list[tuple[str, dict[str, Any]]] | None = None,
        heartbeat_s: float = 20.0,
        max_events: int | None = None,
    ) -> AsyncIterator[str]:
        """Yield SSE frames for a workspace until client disconnect or optional max_events cap."""
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[str] = asyncio.Queue(maxsize=256)
        entry = (loop, queue)
        with self._lock:
            self._subscribers[project_id].append(entry)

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
                    yield frame
                    emitted += 1
                    if max_events is not None and emitted >= max_events:
                        return
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            with self._lock:
                subs = self._subscribers.get(project_id)
                if subs and entry in subs:
                    subs.remove(entry)
                if subs is not None and not subs:
                    self._subscribers.pop(project_id, None)
