"""Tests for SessionRegistry, 3-tier recovery router, and multimodal MessageBus circuit breaker."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.orchestrator.message_bus import MessageBus, RoundLimitExceededError
from core.orchestrator.recovery import choose_recovery_level
from core.orchestrator.session_registry import SessionRegistry
from core.runner.keepalive import consume_mailbox
from core.workspace.paths import WorkspacePaths


@pytest.mark.parametrize(("threshold", "used", "level"), [(2_360, 2_100, 2), (2_360, 2_360, 3), (0, 17_000, 1)])
def test_recovery_uses_the_persisted_compaction_limit(
    tmp_path: Path, threshold: int, used: int, level: int,
) -> None:
    """Use the effective route budget for resumed sessions, including disabled compaction."""
    registry = SessionRegistry(WorkspacePaths(tmp_path))
    registry.upsert(agent_id="unit", session_id="session", unit="U2", context_used=used, hard_threshold=threshold)
    record = registry.get("unit")
    assert record is not None and record.hard_threshold == threshold
    assert choose_recovery_level(record).level == level


def test_three_tier_recovery_and_multimodal_message_bus_without_default_round_cap(tmp_path: Path) -> None:
    """Verify Level 1/2/3 recovery, all 3 delivery paths, unlimited default rounds, and opt-in round cap."""
    ws = WorkspacePaths(tmp_path / "ws_bus")
    ws.ensure_dirs("in_paper")
    reg = SessionRegistry(ws)
    bus = MessageBus(ws, registry=reg)

    # Level 1 (< 85% of 450K) -> direct --resume
    r1 = reg.upsert(
        agent_id="u4:fig_q2",
        session_id="sess_fig_q2",
        unit="U4",
        target_artifact="figures/fig_q2.pdf",
        status="idle",
        context_used=200_000,
        hard_threshold=450_000,
        home_dir=ws.zcode_home_dir / "h1",
    )
    assert choose_recovery_level(r1).level == 1
    assert reg.find_by_artifact("figures/fig_q2.pdf") is not None
    assert reg.get_home_dir("u4:fig_q2") == (ws.zcode_home_dir / "h1").resolve()

    # Level 2 (>= 85% under custom engine) -> in-kernel compact keepalive
    r2 = reg.upsert(
        agent_id="u4:fig_q2",
        session_id="sess_fig_q2",
        unit="U4",
        status="idle",
        context_used=400_000,
        hard_threshold=450_000,
    )
    assert choose_recovery_level(r2, engine_mode="custom").level == 2
    # Level 3 on rapid_refill or cross_unit or stock_fallback >= 85%
    assert choose_recovery_level(r2, rapid_refill=True).level == 3
    assert choose_recovery_level(r2, cross_unit=True).level == 3
    assert choose_recovery_level(r2, engine_mode="stock_fallback").level == 3

    # Path 1: same_session_mcp (round 1)
    d1 = bus.dispatch(
        sender_agent="mcp:check_figure",
        recipient_agent="u4:fig_q2",
        unit="U4",
        kind="figure_feedback",
        payload={"artifact_path": "figures/fig_q2.pdf", "issues": [{"code": "overlap", "fix": "move legend"}]},
        attachments=["work/figures/fig_q2.png"],
        same_session=True,
    )
    assert d1.channel == "same_session_mcp"
    assert d1.message.round_index == 1

    # Path 2: running_mailbox (round 2)
    reg.upsert(agent_id="u4:fig_q2", session_id="sess_fig_q2", unit="U4", status="running")
    d2 = bus.dispatch(
        sender_agent="u5:reviewer",
        recipient_agent="u4:fig_q2",
        unit="U4",
        kind="figure_feedback",
        payload={"artifact_path": "figures/fig_q2.pdf", "issues": [{"code": "font_small", "fix": "increase pt"}]},
        attachments=["work/figures/fig_q2.png"],
        running_task_id="bg_u4_worker",
    )
    assert d2.channel == "running_mailbox"
    inbox = consume_mailbox(ws.mailbox_dir, "bg_u4_worker")
    assert len(inbox) == 1 and inbox[0]["attachments"] == ["work/figures/fig_q2.png"]

    # Path 3: idle session -> resume_session (round 3)
    reg.upsert(
        agent_id="u4:fig_q2",
        session_id="sess_fig_q2",
        unit="U4",
        status="idle",
        context_used=120_000,
        hard_threshold=450_000,
    )
    d3 = bus.dispatch(
        sender_agent="u5:judge",
        recipient_agent="u4:fig_q2",
        unit="U4",
        kind="figure_feedback",
        payload={"artifact_path": "figures/fig_q2.pdf", "summary": "Fix axis unit"},
        attachments=["work/figures/fig_q2.png"],
    )
    assert d3.channel == "resume_session"
    assert d3.recovery is not None and d3.recovery.level == 1
    assert "view_figure" in d3.delta_prompt

    # Default dispatch has no fixed round cap: round 4 is still delivered.
    d4 = bus.dispatch(
        sender_agent="u5:judge",
        recipient_agent="u4:fig_q2",
        unit="U4",
        kind="figure_feedback",
        payload={"artifact_path": "figures/fig_q2.pdf", "summary": "Fourth round allowed"},
    )
    assert d4.channel == "resume_session" and d4.message.round_index == 4 and d4.message.max_rounds == 0

    # An explicit positive max_rounds still enforces its own caller-selected cap.
    with pytest.raises(RoundLimitExceededError):
        bus.dispatch(
            sender_agent="u5:judge",
            recipient_agent="u4:fig_q2",
            unit="U4",
            kind="figure_feedback",
            payload={"artifact_path": "figures/fig_q2.pdf", "summary": "Capped fourth round"},
            max_rounds=3,
        )
