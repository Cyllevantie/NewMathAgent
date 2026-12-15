"""Three-tier warm recovery router selecting direct --resume, kernel keepalive, or HANDOFF rollover."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Literal

from core.contracts.schemas import SessionRecord, TelemetryStep

RecoveryLevel = Literal[1, 2, 3]
RecoveryAction = Literal["resume_direct", "kernel_compact_keepalive", "handoff_fresh_session"]

LEVEL1_RATIO_CAP = 0.85
RAPID_REFILL_STEPS = 5


def detect_rapid_refill(steps: Iterable[TelemetryStep], session_id: str) -> bool:
    """Flag rapid refills until five further steps have completed in the same session."""
    if not session_id:
        return False
    since_hard: int | None = None
    since_refill: int | None = None
    for step in steps:
        if step.session_id != session_id:
            continue
        if step.event_kind == "compact_hard":
            if since_hard is not None and since_hard <= RAPID_REFILL_STEPS:
                since_refill = 0
            since_hard = 0
        elif step.event_kind == "model_step" and since_hard is not None:
            since_hard += 1
            if since_refill is not None:
                since_refill += 1
            if since_hard <= RAPID_REFILL_STEPS and 0 < step.hard_threshold <= step.context_used:
                since_refill = 0
    return since_refill is not None and since_refill < RAPID_REFILL_STEPS


@dataclass(frozen=True)
class RecoveryDecision:
    """Selected warm-recovery tier and explanation for the next turn."""

    level: RecoveryLevel
    action: RecoveryAction
    reason: str
    session_id: str = ""
    usage_ratio: float = 0.0


def choose_recovery_level(
    record: SessionRecord | None,
    *,
    rapid_refill: bool = False,
    cross_unit: bool = False,
    force_fresh: bool = False,
    engine_mode: str = "custom",
) -> RecoveryDecision:
    """Route continuation across Level 1 (--resume), Level 2 (in-kernel compact), and Level 3 (HANDOFF)."""
    if force_fresh:
        return RecoveryDecision(level=3, action="handoff_fresh_session", reason="Fresh read-only session requested.")

    if cross_unit:
        return RecoveryDecision(level=3, action="handoff_fresh_session", reason="Cross-unit transition uses clean session with digest.")

    if record is None or not record.session_id.strip():
        return RecoveryDecision(level=3, action="handoff_fresh_session", reason="No active session_id available to resume.")

    if record.status in ("failed", "handed_off"):
        return RecoveryDecision(
            level=3,
            action="handoff_fresh_session",
            reason=f"Prior session status is '{record.status}'; rolling over via HANDOFF_PACKET.",
        )

    if rapid_refill:
        return RecoveryDecision(
            level=3,
            action="handoff_fresh_session",
            reason="Rapid context refill detected within 5 turns; rolling over via HANDOFF_PACKET.",
        )

    threshold = record.hard_threshold
    if threshold == 0:
        return RecoveryDecision(
            level=1,
            action="resume_direct",
            reason="The session has no automatic compaction budget.",
            session_id=record.session_id,
        )
    ratio = record.context_used / float(threshold)

    if ratio < LEVEL1_RATIO_CAP:
        return RecoveryDecision(
            level=1,
            action="resume_direct",
            reason=f"Context usage {ratio:.1%} is below 85% of hard threshold ({threshold}); direct --resume preserves KV cache.",
            session_id=record.session_id,
            usage_ratio=round(ratio, 4),
        )

    if engine_mode == "custom" and ratio < 1.0:
        return RecoveryDecision(
            level=2,
            action="kernel_compact_keepalive",
            reason=f"Context usage {ratio:.1%} >= 85%; continuing with in-kernel live_cut + pinned hard compaction.",
            session_id=record.session_id,
            usage_ratio=round(ratio, 4),
        )

    return RecoveryDecision(
        level=3,
        action="handoff_fresh_session",
        reason=f"Context usage {ratio:.1%} reached hard ceiling under '{engine_mode}'; rolling over via HANDOFF_PACKET.",
        usage_ratio=round(ratio, 4),
    )
