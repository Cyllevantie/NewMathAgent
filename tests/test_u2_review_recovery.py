"""U2 recovery: distinguish review outages, productive modeling and repeated self-audits."""

from __future__ import annotations

import json
import threading
from collections import Counter
from pathlib import Path

import pytest
from test_orchestrator_engine import _pass_gate, _profile
from test_runner import _LocalMockRelay, _sse_text
from test_zcode_runtime_smoke import _anthropic_sse_tool_use

from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.u2_progress import JUDGE_REPEATS, WINDOW, U2Progress
from core.runner.profile_router import resolve_unit_route
from core.runner.stream_parser import ParsedStreamEvent
from core.runner.zcode_runner import RepeatedToolLoop, TurnResult, ZCodeRunner
from core.workspace.paths import WorkspacePaths

PROOF, TASK, SYMBOLS = "proof_counterexample", "task_mechanism", "cross_question_symbols"


def artifacts(ws: WorkspacePaths) -> None:
    ws.ensure_dirs()
    ws.derivation_ledger_md.write_text("eq:q4:motion", encoding="utf8")
    (ws.reports_dir / "DERIVATION_INDEX.json").write_text('{"equations":{"eq:q4:motion":{}}}')
    (ws.reports_dir / "MODEL_PROBES.json").write_text('{"test":true}')
    (ws.reports_dir / "MODEL_DESIGN.md").write_text("material frame")
    (ws.models_dir / "q4.md").write_text("no convection")
    ws.unit_digest_json("U2").write_text('{"methods_by_question":{"Q4":"add convection"}}')


def reply(ws, text="ok", **kw):
    return TurnResult(0, "session", ws.tmp_dir / "home", "custom", text, 0.1, **kw)


def batch(monitor, tool, **args):
    for extra in ({"kind": "scheduled", "toolCallId": "call", "input": args},
                  {"kind": "started", "toolCallId": "call"},
                  {"kind": "result", "toolCallId": "call"},
                  {"kind": "batch", "toolCallIds": ["call"]}):
        monitor.observe(ParsedStreamEvent(kind="tool", raw_type="tool.updated", tool_name=tool, raw={"payload": extra}))


def test_progress_tracks_bytes_not_timestamps_and_parallel_events(tmp_path):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    monitor = U2Progress(ws)
    for i in range(WINDOW * 2):
        # Vary shell commands, but actual writes are still productive.
        if i % 32 == 0:
            (ws.models_dir / "q4.md").write_text(f"version {i}")
        batch(monitor, "Bash", command=f"show MODEL_PROBES.json {i}")
    (ws.models_dir / "q4.md").write_text("last change")
    for i in range(8):
        batch(monitor, "Read", file_path="reports/models/q4.md")
    for i in range(WINDOW - 1):
        ws.derivation_ledger_md.touch()
        batch(monitor, "Bash", command=f"inspect reports/MODEL_PROBES.json {i}")
    with pytest.raises(RepeatedToolLoop, match="model_probes"):
        batch(monitor, "Read", file_path="reports/models/q4.md")


def test_new_read_ranges_and_incomplete_production_are_not_a_sustained_loop(tmp_path):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    monitor = U2Progress(ws)
    judge = U2Progress(ws, judge=True)
    for i in range(WINDOW * 2):
        for m in (judge, monitor):
            batch(m, "Read", file_path="reports/DERIVATION_LEDGER.md", offset=i * 80)
    ws.unit_digest_json("U2").unlink()
    initial = U2Progress(ws)
    for _ in range(WINDOW * 2):
        batch(initial, "Bash", command="inspect MODEL_PROBES.json")
    for _ in range(JUDGE_REPEATS - 1):
        batch(judge, "Read", file_path="reports/DERIVATION_LEDGER.md", offset=0)
    with pytest.raises(RepeatedToolLoop, match="评委"):
        batch(judge, "Read", file_path="reports/DERIVATION_LEDGER.md", offset=0)


def test_real_cli_stops_repeated_reads_without_cancelling_the_workflow(tmp_path):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    reads = ws.reports_dir / "MODEL_PROBES.json"
    monitor = U2Progress(ws)
    cancel = threading.Event()
    exited = []

    def respond(i, _body):
        if i >= WINDOW + 2:
            return _sse_text("unexpected", input_tokens=100)
        return _anthropic_sse_tool_use(f"call_{i}", "Read", {"file_path": str(reads)}, msg_id=f"m_{i}")

    with _LocalMockRelay(respond) as relay:
        profile = _profile()
        profile.provider.base_url = relay.base_url
        profile.proxy.mode = "direct"
        runner = ZCodeRunner(env={})
        turn = runner.run_turn(
            prompt="Check probe results", work_dir=ws.work_dir, route=resolve_unit_route(profile, "U2"),
            api_key="local", proxy=profile.proxy, on_event=monitor.observe,
            cancel_event=cancel, on_process_exit=exited.append, timeout_s=60,
        )
        assert turn.failed and turn.repeated_tool_loop, (len(relay.requests), turn.error_message)
        assert not turn.cancelled and not cancel.is_set() and not turn.timed_out
        assert len(exited) == 1 and len(relay.requests) <= WINDOW + 1
        assert "model_probes.json" in turn.error_message


@pytest.mark.parametrize("change", ["none", "profile", "probe", "model", "digest", "upstream", "force", "scope"])
def test_retry_only_missing_tracks_for_exact_subject_and_config(tmp_path, change):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    calls = Counter()
    profile = _profile()

    def executor(**kw):
        name = kw.get("track_name", "primary")
        calls[name] += 1
        if name == PROOF and calls[name] == 1:
            return reply(ws, failed=True, timed_out=True, error_message="judge timeout")
        return reply(ws, '{"status":"PASS"}')

    def gate(*args, **kwargs):
        calls["gate"] += 1
        return _pass_gate(*args, **kwargs)

    def run(**kw):
        return OrchestratorEngine(ws, profile, "test", gate_runner=gate, turn_executor=executor).run_unit(
            "U2", confirm_mode="auto", **kw,
        )

    result = run()
    cp = UnitLedger(ws).get("U2")
    assert result.status == "unavailable" and cp.review_hash and not cp.output_hash
    assert calls["primary"] == 1 and result.repair_rounds == 0
    if change == "profile":
        profile.effort_overrides_by_role["U2:judge"] = "max"
    elif change == "probe":
        (ws.reports_dir / "MODEL_PROBES.json").write_text('{"test":false}')
    elif change == "model":
        (ws.models_dir / "q4.md").write_text("another model")
    elif change == "digest":
        ws.unit_digest_json("U2").write_text("{}")
    elif change == "upstream":
        ws.task_contract_json.write_text('{"changed":true}')
    result = run(force=change == "force", focus_scope=["reports/models/q4.md"] if change == "scope" else None)
    assert result.status == "passed", result.message
    assert calls["primary"] == (1 if change in ("none", "profile") else 2)
    assert calls[PROOF] == calls["gate"] == 2
    assert calls[TASK] == calls[SYMBOLS] == (1 if change == "none" else 2)
    assert not UnitLedger(ws).get("U2").review_hash


def test_partial_failure_repair_is_targeted_then_all_tracks_recheck(tmp_path):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    calls = []
    digest = ws.unit_digest_json("U2")

    def executor(**kw):
        name = kw.get("track_name", "primary")
        calls.append(name)
        if name == "primary":
            if calls.count(name) == 2:
                assert not kw["resume_session_id"]
                assert "Q4-FRAME" in kw["prompt"] and "compare P13" in kw["prompt"]
                assert "runtime_error" not in kw["prompt"] and "timeout" not in kw["prompt"]
                digest.write_text('{"methods_by_question":{"Q4":"no convection"}}')
            return reply(ws)
        if calls.count(name) == 1:
            if name == PROOF:
                return reply(ws, failed=True, timed_out=True, error_message="timeout")
            if name == TASK:
                raise RuntimeError("provider rejected request")
            return reply(ws, json.dumps({"status": "FAIL", "issues": [
                {"code": "Q4-FRAME", "severity": "blocker", "description": "conflicting sign",
                 "location": "reports/U2_DIGEST.json", "suggestion": "compare P13"},
            ]}))
        return reply(ws, '{"status":"PASS","issues":[]}')

    def run():
        return OrchestratorEngine(ws, _profile(), "test", gate_runner=_pass_gate, turn_executor=executor).run_unit("U2")

    assert run().status == "unavailable"
    assert len(calls) == 4
    prior = UnitLedger(ws).read_verdict("u2_gate1")
    assert prior.track_statuses == {PROOF: "unavailable", TASK: "unavailable", SYMBOLS: "verified_failure"}
    result = run()
    assert result.status == "paused_confirm", result.message
    assert result.repair_rounds == 1
    assert calls[4] == "primary" and Counter(calls[5:]) == {PROOF: 1, TASK: 1, SYMBOLS: 1}
    assert json.loads(digest.read_text(encoding="utf8"))["methods_by_question"]["Q4"] == "no convection"
    assert not UnitLedger(ws).get("U2").confirm_approved


def test_unchanged_repairs_stop_without_a_round_cap(tmp_path):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    calls = Counter()

    def executor(**kw):
        name = kw.get("track_name", "primary")
        calls[name] += 1
        if name == SYMBOLS:
            return reply(ws, '{"status":"FAIL","issues":[{"code":"X","description":"conflict"}]}')
        return reply(ws, '{"status":"PASS"}')

    def run():
        return OrchestratorEngine(ws, _profile(), "test", gate_runner=_pass_gate, turn_executor=executor).run_unit("U2")

    for i in range(1, 5):
        result = run()
        assert result.status == "failed" and "未改变建模产物" in result.message
        assert result.repair_rounds == i
    assert calls == {PROOF: 1, TASK: 1, SYMBOLS: 1, "primary": 5}
    assert not UnitLedger(ws).get("U2").output_hash


@pytest.mark.parametrize("close", ["ready", "stuck", "blocked", "cancel"])
def test_loop_handoff_once_with_no_false_pass_or_cancel_retry(tmp_path, close):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    calls = []

    def executor(**kw):
        calls.append(kw.get("track_name", "primary"))
        if kw.get("read_only"):
            return reply(ws, '{"status":"PASS"}')
        if len(calls) == 1:
            return reply(ws, failed=True, repeated_tool_loop=True, cancelled=close == "cancel",
                         error_message="self-audit")
        assert "U2_READY" in kw["prompt"] and not kw["resume_session_id"]
        if close == "stuck":
            return reply(ws, failed=True, repeated_tool_loop=True, error_message="stuck twice")
        return reply(ws, "U2_READY" if close == "ready" else "missing evidence")

    def gate(*args, **kwargs):
        calls.append("gate")
        return _pass_gate(*args, **kwargs)

    result = OrchestratorEngine(ws, _profile(), "test", turn_executor=executor, gate_runner=gate).run_unit("U2")
    if close == "ready":
        assert calls[:3] == ["primary", "primary", "gate"]
        assert set(calls[3:]) == {PROOF, TASK, SYMBOLS}
        assert result.status == "paused_confirm"
    elif close == "cancel":
        assert result.status == "cancelled" and len(calls) == 1
    else:
        assert result.status == "failed" and len(calls) == 2
        assert not UnitLedger(ws).get("U2").output_hash


def test_cancel_during_mechanical_review_keeps_production_but_rechecks_gate(tmp_path):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    calls = Counter()

    def executor(**kw):
        calls[kw.get("track_name", "primary")] += 1
        return reply(ws, '{"status":"PASS"}')

    def gate(*args, **kwargs):
        calls["gate"] += 1
        if calls["gate"] == 1:
            return MechanicalGateResult("U2", False, "cancelled", True)
        return _pass_gate(*args, **kwargs)

    def run():
        return OrchestratorEngine(ws, _profile(), "test", turn_executor=executor, gate_runner=gate).run_unit("U2")

    assert run().status == "cancelled"
    assert run().status == "paused_confirm"
    assert calls == {"primary": 1, "gate": 2, PROOF: 1, TASK: 1, SYMBOLS: 1}


@pytest.mark.parametrize("change", [False, True])
def test_legacy_feedback_is_only_a_hint_for_matching_files(tmp_path, change):
    from core.orchestrator.ledger import JudgeIssue, JudgeVerdict, compute_subject_digest

    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    ws.task_contract_json.write_text("{}")
    old_subject = ["reports/MODEL_DESIGN.md", "reports/DERIVATION_LEDGER.md",
                   "reports/DERIVATION_INDEX.json", "reports/TASK_CONTRACT.json"]
    ledger = UnitLedger(ws)
    ledger.update("U2", status="cancelled")
    ledger.write_verdict(JudgeVerdict(
        gate_name="u2_gate1", unit="U2", status="unavailable",
        subject_digest=compute_subject_digest(ws, old_subject), issues=[
            JudgeIssue(code=PROOF + "_runtime_error", track=PROOF, description="timeout"),
            JudgeIssue(code="Q4-FRAME", track=SYMBOLS, description="Compare current Q4 sources"),
        ],
    ))
    if change:
        ws.task_contract_json.write_text('{"problems":[1]}')
    calls = []

    def executor(**kw):
        calls.append(kw)
        return reply(ws, '{"status":"PASS"}')

    engine = OrchestratorEngine(ws, _profile(), "test", turn_executor=executor, gate_runner=_pass_gate)
    result = engine.run_unit("U2", confirm_mode="auto")
    assert result.status == "passed" and len(calls) == 4
    assert ("Q4-FRAME" in calls[0]["prompt"]) == (not change)
    assert "proof_counterexample_runtime_error" not in calls[0]["prompt"]


def test_explicit_restart_uses_force_for_start_stage_only(tmp_path, monkeypatch):
    from core.orchestrator.lifecycle import UnitExecutionResult

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    engine = OrchestratorEngine(ws, _profile(), "test", gate_runner=_pass_gate)
    calls = {}

    def collect(unit, **kwargs):
        calls[unit] = kwargs["force"]
        return UnitExecutionResult(unit, "passed")

    monkeypatch.setattr(engine, "run_unit", collect)
    engine.run_pipeline(start_unit="U2", force_start=True)
    assert calls == {"U2": True, "U3": False, "U4": False, "U5": False}


def test_audit_closure_is_bounded_and_compaction_log_uses_real_estimates(tmp_path):
    from core.context.run_log import format_stream_event_for_log
    from core.orchestrator.u2_progress import CLOSING_WINDOW

    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    closing = U2Progress(ws, closing=True)
    for i in range(CLOSING_WINDOW - 1):
        batch(closing, "Read", file_path=f"other_{i}.md")
    with pytest.raises(RepeatedToolLoop, match="收尾"):
        batch(closing, "TodoWrite")
    event = ParsedStreamEvent(
        kind="compact", raw_type="session.updated", compact_kind="live_cut",
        compact_payload={"preTokens": 160000, "postTokens": 157960, "tokensSaved": 2040},
    )
    assert "160,000 -> 157,960" in format_stream_event_for_log("primary", event)[2]


def test_closure_cannot_skip_missing_model_files(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    calls = []

    def executor(**kw):
        calls.append(kw)
        if len(calls) == 1:
            return reply(ws, failed=True, repeated_tool_loop=True)
        return reply(ws, "U2_READY")

    engine = OrchestratorEngine(ws, _profile(), "test", turn_executor=executor, gate_runner=_pass_gate)
    outcome = engine.run_unit("U2")
    assert outcome.status == "failed" and "MODEL_PROBES.json" in outcome.message
    assert "MODEL_PROBES.json" in calls[1]["prompt"]
    assert len(calls) == 2 and not UnitLedger(ws).get("U2").output_hash


@pytest.mark.parametrize("inconsistent", [
    '{"status":"FAIL","issues":[]}',
    '{"status":"PASS","issues":[{"severity":"blocker","code":"X","description":"wrong"}]}',
])
def test_ambiguous_judgment_cannot_pass_or_start_a_blind_repair(tmp_path, inconsistent):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    calls = []

    def executor(**kw):
        calls.append(kw)
        return reply(ws, inconsistent if kw.get("track_name") == PROOF else '{"status":"PASS"}')

    engine = OrchestratorEngine(ws, _profile(), "test", turn_executor=executor, gate_runner=_pass_gate)
    outcome = engine.run_unit("U2")
    assert outcome.status == "unavailable" and len(calls) == 4 and not outcome.repair_rounds
    assert UnitLedger(ws).read_verdict("u2_gate1").track_statuses[PROOF] == "unavailable"


def test_one_tool_call_creates_one_log_entry():
    from core.context.run_log import format_stream_event_for_log

    entries = [format_stream_event_for_log("primary", ParsedStreamEvent(
        kind="tool", raw_type="tool.updated", tool_name="Read",
        raw={"payload": {"toolCallId": "id", "kind": kind}},
    )) for kind in ("scheduled", "started")]
    assert [row[1] for row in entries if row] == ["tool:Read"]


def test_api_passes_explicit_restart_flag_to_pipeline(tmp_path, monkeypatch):
    import api.services.workflow_hooks as hooks
    from api.app import create_app
    from fastapi.testclient import TestClient
    from test_run_lock_and_cancel import _app_paths

    app = create_app(_app_paths(tmp_path))
    calls = []
    finished = threading.Event()

    class Engine(hooks.OrchestratorEngine):
        def run_pipeline(self, **kw):
            calls.append(kw)
            finished.set()
            return []

    monkeypatch.setattr(hooks, "OrchestratorEngine", Engine)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "rerun", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        response = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U2", "force_start": True})
        assert response.status_code == 200 and finished.wait(5)
        assert calls[0]["start_unit"] == "U2" and calls[0]["force_start"] is True


def test_receipt_clock_changes_do_not_count_as_new_work(tmp_path):
    from core.orchestrator.checkpoints import output_hash
    from core.orchestrator.u2_progress import progress_hash
    from test_orchestrator_engine import seed_derivations

    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    seed_derivations(ws)
    index = ws.reports_dir / "DERIVATION_INDEX.json"
    data = json.loads(index.read_text(encoding="utf8"))
    before = progress_hash(ws)
    exact = output_hash(ws, "U2")
    entry = data["equations"]["eq:q1:cost"]
    check = entry["checks"]["verify_derivation"]
    entry["updated_at"] = check["timestamp"] = "later"
    index.write_text(json.dumps(data), encoding="utf8")
    assert progress_hash(ws) == before and output_hash(ws, "U2") != exact
    monitor = U2Progress(ws)
    for i in range(WINDOW - 1):
        check["timestamp"] = str(i)
        index.write_text(json.dumps(data), encoding="utf8")
        batch(monitor, "mcp__nma_u2__verify_derivation", eq_id="eq:q1:cost")
    with pytest.raises(RepeatedToolLoop, match="verify_derivation"):
        batch(monitor, "mcp__nma_u2__verify_derivation", eq_id="eq:q1:cost")
    check["verified"] = False
    index.write_text(json.dumps(data), encoding="utf8")
    assert progress_hash(ws) != before


def test_resumed_author_receives_only_stale_equation_ids(tmp_path):
    from core.orchestrator.u2_progress import derivation_progress
    from test_orchestrator_engine import seed_derivations

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    seed_derivations(ws)
    assert "匹配有效推导记录 2 条" in derivation_progress(ws)
    ws.derivation_ledger_md.write_text(
        ws.derivation_ledger_md.read_text(encoding="utf8") + "changed assumption", encoding="utf8",
    )
    calls = []

    def executor(**kw):
        calls.append(kw["prompt"])
        return reply(ws)

    engine = OrchestratorEngine(ws, _profile(), "test", gate_runner=_pass_gate, turn_executor=executor)
    engine.ledger.update("U2", status="cancelled")
    engine.run_unit("U2", skip_ai_judges=True)
    assert "匹配有效推导记录 1 条" in calls[0]
    assert "eq:q2:sched" in calls[0] and "eq:q1:cost" not in calls[0]


def test_interrupted_review_cannot_reuse_results_after_readonly_violation(tmp_path):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    calls = Counter()

    def executor(**kw):
        name = kw.get("track_name", "primary")
        calls[name] += 1
        if name == PROOF and calls[name] == 1:
            (ws.models_dir / "q4.md").write_text("unexpected edit")
            return reply(ws, failed=True, error_message="transport")
        return reply(ws, '{"status":"PASS"}')

    def run():
        return OrchestratorEngine(ws, _profile(), "test", gate_runner=_pass_gate, turn_executor=executor).run_unit("U2")

    assert run().status == "unavailable"
    assert (ws.models_dir / "q4.md").read_text() == "no convection"
    assert not UnitLedger(ws).read_verdict("u2_gate1").review_key
    assert run().status == "paused_confirm"
    assert calls == {"primary": 1, PROOF: 2, TASK: 2, SYMBOLS: 2}


def test_confirmed_u2_digest_keeps_rejected_methods_through_u3_prompt(tmp_path):
    from core.context.digest import load_unit_digest, MAX_DIGEST_BYTES
    from core.context.prompt_builder import assemble_unit_prompt

    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    choices = {"accepted": ["use material derivative"], "rejected": ["adding convection twice"]}
    summary = {
        "methods_by_question": {"Q4": "no extra convection"},
        "notes": "x" * 4370,
        "decisions_summary": choices,
    }
    ws.unit_digest_json("U2").write_text(json.dumps(summary), encoding="utf8")
    engine = OrchestratorEngine(ws, _profile(), "test", turn_executor=lambda **kw: reply(ws, '{"status":"PASS"}'),
                                gate_runner=_pass_gate)
    assert engine.run_unit("U2").status == "paused_confirm"
    assert engine.confirm_unit("U2")["approved"]
    saved = load_unit_digest(ws, "U2")
    assert ws.unit_digest_json("U2").stat().st_size <= MAX_DIGEST_BYTES
    assert saved["decisions_summary"] == choices
    assert saved["methods_by_question"] == summary["methods_by_question"]
    prompt = assemble_unit_prompt(ws, unit="U3", unit_skill_text="solver", digest_summary=saved)
    serialized = prompt.dynamic_tail.split("## Upstream Digest", 1)[1].splitlines()[2]
    assert json.loads(serialized) == saved
