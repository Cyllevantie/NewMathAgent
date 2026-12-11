"""Wall-clock timer that excludes OS sleep and hibernation gaps."""

from __future__ import annotations

import time
from typing import Callable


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
        self._mono_fn = mono_fn or time.monotonic
        self._last_wall = self._wall_fn()
        self._last_mono = self._mono_fn()
        self._awake_s = 0.0
        self._sleep_skipped_s = 0.0

    def sample(self) -> float:
        """Advance internal counters and return total accumulated awake seconds."""
        now_wall = self._wall_fn()
        now_mono = self._mono_fn()
        delta_wall = max(0.0, now_wall - self._last_wall)
        delta_mono = max(0.0, now_mono - self._last_mono)
        self._last_wall = now_wall
        self._last_mono = now_mono

        # On Windows, monotonic clock can advance across sleep while wall jumps further,
        # or monotonic can freeze while wall advances; discard any excessive drift gap.
        drift = abs(delta_wall - delta_mono)
        if drift > self._sleep_gap_s:
            self._sleep_skipped_s += drift
            self._awake_s += min(delta_wall, delta_mono)
        elif delta_mono > self._sleep_gap_s * 4.0 and delta_wall > self._sleep_gap_s * 4.0:
            # Both clocks jumped symmetrically during a long suspended tick.
            self._awake_s += delta_mono
        else:
            self._awake_s += delta_mono
        return self._awake_s

    def elapsed(self) -> float:
        """Return total awake elapsed seconds since start or last reset."""
        return self.sample()

    def sleep_skipped(self) -> float:
        """Return cumulative host sleep seconds excluded from elapsed time."""
        self.sample()
        return self._sleep_skipped_s

    def reset(self) -> None:
        """Reset elapsed and skipped counters to zero at the current instant."""
        self._last_wall = self._wall_fn()
        self._last_mono = self._mono_fn()
        self._awake_s = 0.0
        self._sleep_skipped_s = 0.0
