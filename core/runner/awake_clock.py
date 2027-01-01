"""Wall-clock timer that excludes OS sleep and hibernation gaps."""

from __future__ import annotations

import ctypes
import sys
import threading
import time
from typing import Callable

_WIN_QUERY_UNBIASED_INTERRUPT_TIME = None
if sys.platform == "win32":
    try:
        _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        _fn = _k32.QueryUnbiasedInterruptTime
        _fn.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
        _fn.restype = ctypes.c_int
        _WIN_QUERY_UNBIASED_INTERRUPT_TIME = _fn
    except (AttributeError, OSError):
        _WIN_QUERY_UNBIASED_INTERRUPT_TIME = None


def _default_unbiased_seconds() -> float:
    """Return awake-only monotonic seconds on Windows via QueryUnbiasedInterruptTime, else time.monotonic."""
    if _WIN_QUERY_UNBIASED_INTERRUPT_TIME is not None:
        ticks = ctypes.c_uint64(0)
        if _WIN_QUERY_UNBIASED_INTERRUPT_TIME(ctypes.byref(ticks)):
            # QueryUnbiasedInterruptTime returns 100-nanosecond intervals (1e-7 s) excluding OS sleep/hibernate.
            return float(ticks.value) * 1e-7
    return time.monotonic()


class AwakeClock:
    """Measure elapsed awake seconds while discarding host sleep intervals."""

    def __init__(
        self,
        *,
        sleep_gap_s: float = 15.0,
        wall_fn: Callable[[], float] | None = None,
        mono_fn: Callable[[], float] | None = None,
    ) -> None:
        self._sleep_gap_s = max(1.0, float(sleep_gap_s))
        self._wall_fn = wall_fn or time.time
        self._mono_fn = mono_fn or _default_unbiased_seconds
        self._lock = threading.Lock()
        self._last_wall = self._wall_fn()
        self._last_mono = self._mono_fn()
        self._awake_s = 0.0
        self._sleep_skipped_s = 0.0

    def sample(self) -> float:
        """Advance internal counters and return total accumulated awake seconds."""
        with self._lock:
            now_wall = self._wall_fn()
            now_mono = self._mono_fn()
            delta_wall = max(0.0, now_wall - self._last_wall)
            delta_mono = max(0.0, now_mono - self._last_mono)
            self._last_wall = now_wall
            self._last_mono = now_mono

            # On Windows, monotonic clock can advance across sleep while wall jumps further,
            # or unbiased interrupt time freezes while wall advances; discard any excessive drift gap.
            drift = abs(delta_wall - delta_mono)
            if drift > self._sleep_gap_s:
                self._sleep_skipped_s += drift
                self._awake_s += min(delta_wall, delta_mono)
            elif delta_mono > self._sleep_gap_s * 4.0 and delta_wall > self._sleep_gap_s * 4.0:
                # Both clocks jumped symmetrically during a long suspended tick; treat as sleep skip.
                self._sleep_skipped_s += delta_mono
            else:
                self._awake_s += delta_mono
            return self._awake_s

    def elapsed(self) -> float:
        """Return total awake elapsed seconds since start or last reset."""
        return self.sample()

    def sleep_skipped(self) -> float:
        """Return cumulative host sleep seconds excluded from elapsed time."""
        self.sample()
        with self._lock:
            return self._sleep_skipped_s

    def reset(self) -> None:
        """Reset elapsed and skipped counters to zero at the current instant."""
        with self._lock:
            self._last_wall = self._wall_fn()
            self._last_mono = self._mono_fn()
            self._awake_s = 0.0
            self._sleep_skipped_s = 0.0
