"""Modeling-specific route, snapshot, recovery and local evidence regressions."""
import json
from pathlib import Path
from uuid import uuid4

import pytest

from core.context.pin_anchors import bind_turn_anchors, build_pin_anchors, refresh_pin_anchors
from core.context.shadow_search import search_shadow
from core.contracts.schemas import (
    DecisionEntry, DecisionsLedger, ModelProfile, ProviderConfig, RepairTicket, TelemetryStep,
)
from core.orchestrator.recovery import detect_rapid_refill
from core.runner.profile_router import resolve_discussion_route, resolve_unit_route
from core.runner.stream_parser import parse_stream_event
from core.runner.zcode_runner import materialize_isolated_home
from core.workspace.paths import WorkspacePaths


def _profile():
    return ModelProfile(provider=ProviderConfig(model_id="glm-4.1v-thinking-flash"))


def test_small_routes_and_explicit_floor():
    profile = _profile()
    for route in [resolve_unit_route(profile, "U3"), resolve_discussion_route(profile, unit="U3")]:
        assert route.hard_threshold == 31536
        assert route.compact.live_cut_min_tokens == 15768
    profile.compact.live_cut_min_tokens = 12000
    assert resolve_unit_route(profile, "U3").compact.live_cut_min_tokens == 12000


def test_decisions_and_task_contract_priority(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    ledger = DecisionsLedger(entries=[
        DecisionEntry(id="d1", unit="U2", user_raw_text="", rejected=[str(i) for i in range(14)]),
        DecisionEntry(id="d2", unit="U3", user_raw_text="", rejected=["NO_GA"], accepted=["USE_MILP"]),
    ])
    ws.decisions_json.write_text(ledger.model_dump_json(), encoding="utf8")
    ws.task_contract_json.write_text(json.dumps({
        "contest_profile": {"page_width_mm": 160}, "problems": [{"id": "Q2"}],
        "hard_constraints": ["maxCost=200"], "constraints": [str(i) for i in range(25)],
        "requirements": [{"id": "memo1", "paper_document": {"role": "memo", "max_pages": 2}}],
    }), encoding="utf-8-sig")
    anchors = build_pin_anchors(ws)
    assert len(anchors.user_decisions_rejected) == 12
    assert "NO_GA" in anchors.user_decisions_rejected[0]
    assert "USE_MILP" in anchors.user_decisions_rejected[1]
    for token in ("maxCost=200", "memo1", "max_pages", "problems=Q2", "160"):
        assert token in str(anchors.task_contract_numbers)


def test_repair_discussion_and_resume_do_not_share_pin_files(tmp_path: Path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    profile = _profile()
    ticket = RepairTicket(ticket_id="t01", target_unit="U3", source_unit="judge", summary="fix solver")
    unit = resolve_unit_route(profile, "U3", pin_anchors_file=str(ws.pin_anchors_json))
    repair = bind_turn_anchors(unit, ws, active_ticket=ticket, scope_allowlist=["code/only.py"])
    refresh_pin_anchors(ws)
    discussion = bind_turn_anchors(resolve_discussion_route(profile, unit="U3"), ws)
    resume = bind_turn_anchors(unit, ws, scope_allowlist=["code/new.py"])

    def materialize(route, home, name):
        run = materialize_isolated_home(tmp_path / home, route, "local", provider_dir=tmp_path / name)
        path = Path(json.loads(run.cli_config_path.read_text())["compact"]["pinAnchorsFile"])
        assert path.parent == tmp_path / name and path != ws.pin_anchors_json
        return path
    original = materialize(repair, "author", "first")
    chat = materialize(discussion, "discuss", "second")
    again = materialize(resume, "author", "third")
    assert "t01" in original.read_text() and "only.py" in original.read_text()
    assert "t01" not in chat.read_text() and "only.py" not in chat.read_text()
    assert "t01" not in again.read_text() and "new.py" in again.read_text()
    stock = resolve_unit_route(profile, "U2", engine_mode="stock_fallback")
    assert bind_turn_anchors(stock, ws).pin_snapshot is None
    profile.compact.enabled = False
    assert bind_turn_anchors(resolve_unit_route(profile, "U2"), ws).pin_snapshot is None


@pytest.mark.parametrize(("unit", "source"), [
    ("U1", "reports/DATA_PROFILE.json"), ("U2", "reports/DERIVATION_INDEX.json"),
    ("U3", "reports/COMPUTE_RECEIPTS.json"), ("U4", "reports/FIGURE_MANIFEST.json"),
    ("U5", "reports/SUBMISSION_MANIFEST.json"),
])
def test_manifest_by_current_stage(tmp_path, unit, source):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    (ws.work_dir / source).write_text("{}")
    anchors = build_pin_anchors(ws, unit=unit)
    assert any(x.startswith(source + " sha256=") for x in anchors.artifact_manifest_head)


def test_refill_expires_after_five_quiet_steps():
    step = TelemetryStep(project_id="p", unit="U3", session_id="s")
    hard = step.model_copy(update={"event_kind": "compact_hard"})
    full = step.model_copy(update={"context_used": step.hard_threshold})
    old = [hard, full] + [step] * 4
    other = step.model_copy(update={"session_id": "other"})
    assert detect_rapid_refill(old + [other] * 8, "s")
    assert not detect_rapid_refill(old + [step], "s")
    assert detect_rapid_refill(old + [step, hard, full], "s")


def test_local_shadow_query_limits_and_scope(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    name = f"cut_{uuid4()}.json"
    for session in ["sess_x", "other/id"]:
        folder = ws.compact_shadow_for_session(session)
        folder.mkdir()
        (folder / name).write_text(json.dumps({"messages": [
            {"role": "assistant", "content": "objective secret"},
            {"role": "tool", "toolCallId": "a", "content": [
                {"type": "reasoning", "text": "objective hidden"},
                {"type": "text", "text": "x\nobjective " + session + "\nobjective 2"},
            ]},
        ]}))
    item = search_shadow(ws, "sess_x", "objective", card=name, limit=1)
    assert item["truncated"] and len(item["matches"]) == 1
    assert item["matches"][0] == {"card": name, "tool": "a", "line": 2, "text": "objective sess_x"}
    assert not search_shadow(ws, "other/id", "sess_x")["matches"]
    with pytest.raises(ValueError):
        search_shadow(ws, "sess_x", "x", card="../" + name)


def test_only_enumerated_reasons_cross_stream_boundary():
    for reason in ["pin_anchors_unavailable", "rewrite_budget", "unbalanced_tools", "cooldown", "private data"]:
        event = parse_stream_event({"type": "session.updated", "payload": {
            "stopReason": "tool_use", "usage": {"inputTokens": 99}, "liveCutSkipReason": reason,
        }})
        assert event.live_cut_skip_reason == (reason if reason != "private data" else "")
