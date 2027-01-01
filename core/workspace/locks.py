"""Weak-referenced per-workspace re-entrant locks shared across workspace and orchestrator stores."""

from __future__ import annotations

import threading
import weakref
from pathlib import Path


class WorkspaceLock:
    """Weak-referenceable wrapper around ``threading.RLock`` scoped to one workspace root."""

    def __init__(self) -> None:
        self._lock = threading.RLock()

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        return self._lock.acquire(blocking=blocking, timeout=timeout)

    def release(self) -> None:
        self._lock.release()

    def __enter__(self) -> WorkspaceLock:
        self._lock.acquire()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._lock.release()


_LOCKS_GUARD = threading.Lock()
_WORKSPACE_LOCKS: weakref.WeakValueDictionary[Path, WorkspaceLock] = weakref.WeakValueDictionary()


def workspace_lock_for(root: Path) -> WorkspaceLock:
    """Return a shared re-entrant lock for a canonical workspace root without unbounded dict growth."""
    key = root.resolve()
    with _LOCKS_GUARD:
        lock = _WORKSPACE_LOCKS.get(key)
        if lock is None:
            lock = WorkspaceLock()
            _WORKSPACE_LOCKS[key] = lock
        return lock
