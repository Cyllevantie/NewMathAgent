"""Bounded, per-MCP-session read reuse. No credentials or user inputs are persisted."""
from __future__ import annotations

import copy
import threading
import time
from collections import OrderedDict
from concurrent.futures import Future
from typing import Any, Callable


class ReadMemo:
    """Share one in-flight operation per key, including concurrent tool calls."""

    def __init__(self, capacity: int = 64) -> None:
        self.capacity = capacity
        self._lock = threading.Lock()
        self._ready: OrderedDict[tuple, tuple[float, Any]] = OrderedDict()
        self._pending: dict[tuple, Future] = {}
        self._cooldowns: dict[tuple, tuple[float, str]] = {}

    def get(self, key: tuple, read: Callable, ttl: float | Callable) -> tuple[Any, bool]:
        with self._lock:
            hit = self._ready.pop(key, None)
            if hit and hit[0] > time.monotonic():
                self._ready[key] = hit
                return copy.deepcopy(hit[1]), True
            future = self._pending.get(key)
            owner = future is None
            if owner:
                future = self._pending[key] = Future()
        if not owner:
            return copy.deepcopy(future.result()), True
        try:
            value = read()
            lifetime = ttl(value) if callable(ttl) else ttl
            if lifetime > 0:
                with self._lock:
                    self._ready[key] = (time.monotonic() + lifetime, value)
                    while len(self._ready) > self.capacity:
                        self._ready.popitem(last=False)
            future.set_result(value)
        except BaseException as exc:
            future.set_exception(exc)
            raise
        finally:
            with self._lock:
                self._pending.pop(key, None)
        return copy.deepcopy(value), False

    def cool_down(self, source: tuple, seconds: float, reason: str) -> None:
        with self._lock:
            until = time.monotonic() + seconds
            if until > self._cooldowns.get(source, (0, ""))[0]:
                self._cooldowns[source] = (until, reason)

    def paused(self, source: tuple) -> tuple[int, str]:
        with self._lock:
            until, reason = self._cooldowns.get(source, (0, ""))
            left = until - time.monotonic()
            if left <= 0:
                self._cooldowns.pop(source, None)
                return 0, ""
            return int(left) + 1, reason
