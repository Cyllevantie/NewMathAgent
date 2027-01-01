"""Run the real orchestration state machine with deterministic local authors and judges."""
from __future__ import annotations

import json
import threading
from collections import Counter

import httpx
import pytest
from test_orchestrator_engine import _pass_gate, _profile
from test_u2_review_recovery import artifacts, batch, reply

from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.literature_tools import handle_register_citation
from core.orchestrator import checkpoints
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.turn_progress import TurnProgress
from core.orchestrator.u1_progress import U1Progress
from core.orchestrator.u2_progress import U2Progress
from core.runner.stream_parser import ParsedStreamEvent
from core.runner.zcode_runner import RepeatedToolLoop
from core.workspace.paths import WorkspacePaths

TRACK = "transcription_check"
CROSS = "paper_cross_consistency"
STYLE = "style_compliance"
PROOF = "proof_counterexample"
CODE = "code_fidelity_and_handoff"


def add_paper(ws, unit, name):
    ctx = MCPBridgeContext(unit=unit, workspace_root=ws.root)
    doi = "10.1000/" + name
    def response(_):
        return httpx.Response(200, json={"message": {"DOI": doi, "title": ["Paper " + name]}})
    with httpx.Client(transport=httpx.MockTransport(response)) as client:
        result = handle_register_citation(ctx, {"cite_key": name, "doi": doi}, http_client=client)
    assert result["verified"]


class Pipeline:
    def __init__(self, ws):
        self.ws = ws
        self.calls = Counter()
        self.checks = Counter()
        self.cancel_track = self.cancel_after = self.interrupt_gate = ""
        self.extra_citations = False
        self.cancel = threading.Event()
        self.hooks = {}

    def execute(self, **kw):
        ws = self.ws
        name = kw.get("track_name") or (kw["unit"] if kw["role_key"] == "primary" else kw["role_key"])
        self.calls[name] += 1
        if name == self.cancel_track:
            self.cancel.set()
            return reply(ws, failed=True, cancelled=True)
        if name == "U1":
            ws.task_contract_json.write_text('{"problems":[{"id":"Q1"}]}')
            ws.intake_report_md.write_text("Use pressure constraints.")
            add_paper(ws, "U1", "base")
        elif name == "U2":
            artifacts(ws)
        elif name == "U3":
            ws.results_registry_json.write_text('{"results":{"x":{"value":42}}}')
            (ws.code_dir / "solve.py").write_text("answer = 42")
        elif name == "U3:robustness":
            ws.data_freeze_json.write_text('{"value":42}')
        elif name == "U4":
            ws.figures_registry_json.write_text("{}")
            (ws.figures_dir / "latex_includes.tex").write_text("fig")
        elif name == "U5":
            if self.extra_citations:
                add_paper(ws, "U5", "extra")
                add_paper(ws, "U5", "extra2")
            (ws.paper_dir / "main.tex").write_text("Value is 42")
        elif name == "U5:layout":
            (ws.paper_dir / "main.pdf").write_bytes(b"final")
            (ws.reports_dir / "SUBMISSION_MANIFEST.json").write_text("{}")
        if name in self.hooks:
            self.hooks[name](kw)
        if self.cancel_after == name:
            self.cancel.set()
        return reply(ws, '{"status":"PASS","issues":[]}')

    def package(self, verify, commit):
        verify(self.ws.tmp_dir)
        self.calls["package"] += 1
        self.ws.deliverable_paper_dir.mkdir(parents=True, exist_ok=True)
        (self.ws.deliverable_paper_dir / "paper.pdf").write_bytes(b"packaged")
        commit()
        return {"ok": True}

    def gate(self, ws, unit, **kwargs):
        phase = kwargs.get("phase") or unit
        self.checks[phase] += 1
        if phase == self.interrupt_gate:
            return MechanicalGateResult(unit, False, "unavailable", True, ["lost response"])
        return _pass_gate(ws, unit)

    def engine(self, **kw):
        return OrchestratorEngine(self.ws, _profile(), "offline", gate_runner=self.gate,
                                  turn_executor=self.execute, cancel_event=self.cancel, **kw)

    def run(self, start="U1", mode="auto", **kw):
        return self.engine().run_pipeline(start_unit=start, confirm_mode=mode, **kw)


@pytest.fixture
def chain(tmp_path, monkeypatch):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    state = Pipeline(ws)
    monkeypatch.setattr("core.orchestrator.lifecycle.publication.prepare", lambda root: None)
    monkeypatch.setattr(OrchestratorEngine, "_package_deliverables_zero_token", lambda e, v, c: state.package(v, c))
    return state


def test_stage_logs_track_real_skills_handoffs_and_reviews_without_fingerprint_noise(chain):
    published = []
    e = chain.engine(event_publisher=lambda _, kind, data: published.append(data) if kind == "log" else None)
    e._compute_input_hash("U2", None)
    assert not e.run_log.read()[0]
    results = e.run_pipeline(confirm_mode="auto")
    assert [r.status for r in results] == ["passed"] * 5
    rows, cursor = e.run_log.read()
    assert rows == published
    for unit in checkpoints.UNIT_ORDER:
        stage = [r for r in rows if r["unit"] == unit]
        tags = [r["tag"] for r in stage]
        assert tags.count("skill_loaded") == tags.count("skill_reference") == 1
        assert tags.index("skill_loaded") < tags.index("gate_started") < tags.index("gate_result")
        assert tags.count("handoff_loaded") == int(unit != "U1")
        assert tags.count("handoff_saved") == 1
        assert tags.count("judge_verdict") == {"U2": 1, "U3": 1, "U5": 2}.get(unit, 0)
        assert tags.count("judge_verdict") == tags.count("judge_started")
        assert "stage_discipline.md" in stage[tags.index("skill_reference")]["message"]
        assert stage[tags.index("skill_loaded")]["milestone"]
    messages = " ".join(r["message"] for r in rows)
    assert "u2_model/SKILL.md" in messages and "完整载入 U2_DIGEST.json" in messages
    assert "Use pressure constraints" not in messages and str(chain.ws.root) not in messages
    assert [r.status for r in e.run_pipeline(confirm_mode="auto")] == ["skipped"] * 5
    assert [r["tag"] for r in e.run_log.read(after_seq=cursor)[0]] == ["checkpoint_reused"] * 5


def test_missing_skill_reports_fallback_only_on_prompt_assembly(chain, tmp_path):
    from core.contracts.app_paths import AppPaths

    engine = chain.engine(app_paths=AppPaths(root=tmp_path / "app"))
    assert "Unit Skill" in engine._assemble_prompt("U2")
    rows = engine.run_log.read()[0]
    assert [(r["tag"], r["level"]) for r in rows] == [("skill_fallback", "warn")]


def test_resume_at_pending_card_and_later_stage_never_runs_or_implicitly_approves(chain):
    for unit in ("U1", "U2"):
        paused = chain.run(mode="manual")[-1]
        assert paused.unit == unit and paused.status == "paused_confirm"
        before = chain.calls.copy(), chain.checks.copy()
        for start, mode in [(unit, "manual"), (unit, "auto"), ("U5", "auto")]:
            again = chain.run(start, mode)[-1]
            assert again.unit == unit and again.status == "paused_confirm"
            assert (chain.calls, chain.checks) == before
        chain.engine().confirm_unit(unit)
    assert [r.status for r in chain.run("U3", "manual")] == ["passed"] * 3
    assert [r.status for r in chain.run(mode="manual")] == ["skipped"] * 5
    assert all(v == 1 for v in chain.calls.values())


def test_switching_to_manual_requests_confirmation_without_regenerating(chain):
    assert chain.run()[-1].status == "passed"
    before = chain.calls.copy()
    assert chain.run(mode="manual")[-1].status == "paused_confirm"
    assert chain.calls == before
    chain.engine().confirm_unit("U1")
    assert chain.run(mode="manual")[-1].unit == "U2"
    assert chain.calls == before


@pytest.mark.parametrize("phase,unit", [("U1", "U1"), ("U2", "U2"), ("solve", "U3"), ("freeze", "U3"),
                                         ("U4", "U4"), ("write", "U5"), ("verify", "U5")])
def test_resume_from_first_or_stale_later_selection_only_rechecks_interrupted_gate(chain, phase, unit):
    chain.interrupt_gate = phase
    result = chain.run()[-1]
    assert result.status == "unavailable" and result.unit == unit
    chain.interrupt_gate = ""
    resumed = chain.run("U5")
    assert resumed[0].unit == unit and resumed[-1].status == "passed", resumed
    assert chain.checks[phase] == 2 and all(v == 1 for k, v in chain.checks.items() if k != phase)
    assert all(v == 1 for v in chain.calls.values()), chain.calls
    assert [r.status for r in chain.run()] == ["skipped"] * 5


@pytest.mark.parametrize("unit", ["U1", "U2", "U3", "U4", "U5"])
def test_cancel_at_author_handoff_keeps_evidence_and_still_requires_checks(chain, unit):
    chain.cancel_after = unit
    stopped = chain.run()[-1]
    assert stopped.status == "cancelled" and stopped.unit == unit
    pending = UnitLedger(chain.ws).get(unit)
    assert pending.review_hash and not pending.output_hash
    chain.cancel_after = ""
    chain.cancel.clear()
    assert chain.run()[-1].status == "passed"
    assert all(v == 1 for v in chain.calls.values()) and len(chain.checks) == 7


@pytest.mark.parametrize("unit,track,gate", [("U2", "cross_question_symbols", "u2_gate1"), ("U5", CROSS, "u5_gate3_wave1")])
def test_cancel_parallel_review_reuses_only_guarded_completed_tracks(chain, unit, track, gate):
    chain.cancel_track = track
    stop = chain.run()[-1]
    assert stop.status == "cancelled" and stop.unit == unit
    verdict = UnitLedger(chain.ws).read_verdict(gate)
    assert verdict.status == "unavailable" and verdict.track_statuses[track] == "unavailable"
    assert not UnitLedger(chain.ws).get(unit).output_hash
    chain.cancel_track = ""
    chain.cancel.clear()
    result = chain.run()
    assert result[-1].status == "passed", result
    assert chain.calls[track] == 2
    assert all(v == 1 for k, v in chain.calls.items() if k != track), chain.calls


def test_append_only_verified_u5_citations_do_not_reopen_intake_or_invalidate_other_stages(chain):
    chain.extra_citations = True
    chain.interrupt_gate = "write"
    assert chain.run()[-1].status == "unavailable"
    chain.interrupt_gate = ""
    assert [r.status for r in chain.run()] == ["skipped"] * 4 + ["passed"]
    assert [r.status for r in chain.run()] == ["skipped"] * 5
    assert all(v == 1 for v in chain.calls.values())
    ws = chain.ws
    ledger = json.loads(ws.literature_ledger_json.read_text(encoding="utf8"))
    assert len(ledger["entries"]) == 3
    ledger["entries"][0]["title"] = "Unreviewed change"
    ws.literature_ledger_json.write_text(json.dumps(ledger))
    assert UnitLedger(ws).get("U1").output_hash != checkpoints.output_hash(ws, "U1")
    assert UnitLedger(ws).get("U4").input_hash != chain.engine()._compute_input_hash("U4", None)
    assert UnitLedger(ws).get("U5").input_hash != chain.engine()._compute_input_hash("U5", None)


@pytest.mark.parametrize("change", ["absent", "modified"])
def test_terminal_retry_rebuilds_lost_or_modified_package_only(chain, change):
    path = chain.ws.deliverable_paper_dir / "paper.pdf"
    path.write_bytes(b"previously verified")
    chain.interrupt_gate = "verify"
    assert chain.run()[-1].status == "unavailable"
    assert not chain.calls["package"] and path.read_bytes() == b"previously verified"
    if change == "absent":
        path.unlink()
    else:
        path.write_bytes(b"changed")
    chain.interrupt_gate = ""
    assert chain.run("U5")[-1].status == "passed"
    assert chain.calls["package"] == 1 and path.read_bytes() == b"packaged"
    assert chain.calls["U5:layout"] == chain.calls[STYLE] == 1


def test_disconnect_during_status_publication_never_erases_completed_checkpoint(chain):
    def disconnect(_, event, payload):
        if event == "unit_status" and payload["status"] == "passed":
            raise BrokenPipeError("disconnected")

    results = chain.engine(event_publisher=disconnect).run_pipeline(confirm_mode="auto")
    assert [r.status for r in results] == ["passed"] * 5
    assert [r.status for r in chain.run()] == ["skipped"] * 5


def test_resuming_late_stage_detects_real_upstream_changes_and_stops_at_card(chain):
    assert chain.run()[-1].status == "passed"
    chain.ws.intake_report_md.write_text("new input")
    out = chain.run("U5", "manual")
    assert len(out) == 1 and out[0].unit == "U1" and out[0].status == "paused_confirm"
    assert chain.calls["U1"] == 2 and chain.calls["U5"] == 1


def test_forced_intake_without_changes_does_not_cascade_via_digest_timestamp(chain, monkeypatch):
    assert chain.run()[-1].status == "passed"
    monkeypatch.setattr("core.context.digest.utc_now_iso", lambda: "later")
    outcomes = chain.run(force_start=True)
    assert [r.status for r in outcomes] == ["passed"] + ["skipped"] * 4
    assert chain.calls["U1"] == 2 and chain.calls["U2"] == 1


@pytest.mark.parametrize("post", ["U3:robustness", "U5:layout"])
def test_terminal_author_completed_before_cancel_reuses_artifact_and_checks_it(chain, post, monkeypatch):
    prepared = []
    monkeypatch.setattr("core.orchestrator.lifecycle.publication.prepare", lambda root: prepared.append(root))
    chain.cancel_after = post
    unit = post[:2]
    result = chain.run()[-1]
    assert result.status == "cancelled" and result.unit == unit
    cp = UnitLedger(chain.ws).get(unit)
    assert cp.final_check_hash and not cp.output_hash and not prepared and not chain.calls["package"]
    chain.cancel_after = ""
    chain.cancel.clear()
    assert chain.run(unit)[-1].status == "passed"
    assert all(v == 1 for v in chain.calls.values()) and len(prepared) == 1
    assert len(chain.checks) == 7


@pytest.mark.parametrize("unit", ["U1", "U2", "U3", "U4", "U5"])
def test_long_closing_turn_concrete_new_evidence_is_not_a_loop(chain, unit):
    ws = chain.ws
    cases = {
        "U1": (U1Progress(ws, closing=True), "profile_data", lambda i: {"path": "data.xlsx", "sheet": f"row{i}"}),
        "U2": (U2Progress(ws, closing=True), "Read", lambda i: {"file_path": "reports/DERIVATION_LEDGER.md", "offset": 50*i}),
        "U3": (TurnProgress(ws, "U3", closing=True), "Bash", lambda i: {"command": f"sed -n '{i*50+1},{i*50+50}p' results/q1.csv"}),
        "U4": (TurnProgress(ws, "U4", closing=True), "check_figure", lambda i: {"fig_id": f"fig{i}"}),
        "U5": (TurnProgress(ws, "U5", closing=True), "check_pdf_page", lambda i: {"pages": str(i+1)}),
    }
    monitor, tool, args = cases[unit]
    for i in range(80):
        batch(monitor, tool, **args(i))
    with pytest.raises(RepeatedToolLoop):
        for _ in range(32):
            batch(monitor, tool, **args(1))


def test_figure_rechecks_distinguish_print_geometry_and_out_of_window_revisits(chain):
    monitor = TurnProgress(chain.ws, "U4")
    for i in range(10):
        batch(monitor, "check_figure", fig_id="figure", pdf="fig.pdf", width_mm=75 + i * 5)
    for i in range(6):
        batch(monitor, "check_figure", fig_id="figure", pdf="fig.pdf", width_mm=160)
        for j in range(20):
            batch(monitor, "Read", file_path=f"figures/{i}-{j}.py")
    with pytest.raises(RepeatedToolLoop, match="check_figure"):
        for i in range(4):
            batch(monitor, "check_figure", fig_id="figure", pdf="fig.pdf", width_mm=160)


def test_reused_shared_reference_in_a_parallel_read_batch_is_not_a_loop(chain):
    for i, monitor in enumerate([U2Progress(chain.ws), TurnProgress(chain.ws, "U5")]):
        for n in range(180):
            for name, path in (("fixed", "reports/DERIVATION_LEDGER.md"), ("section", f"reports/models/q{n}.md")):
                monitor.observe(ParsedStreamEvent(kind="tool", raw_type="tool.updated", tool_name="Read",
                    raw={"payload": {"kind": "scheduled", "toolCallId": name, "input": {"file_path": path}}}))
            monitor.observe(ParsedStreamEvent(kind="tool", raw_type="tool.updated",
                raw={"payload": {"kind": "batch", "toolCallIds": ["fixed", "section"]}}))


def test_judge_second_pass_over_different_sections_is_allowed_but_third_is_bounded(chain):
    monitor = TurnProgress(chain.ws, "U5", judge=True)
    for _ in range(2):
        for i in range(18):
            batch(monitor, "Read", file_path=f"paper/q{i}.tex")
    with pytest.raises(RepeatedToolLoop, match="评委"):
        for i in range(18):
            batch(monitor, "Read", file_path=f"paper/q{i}.tex")


def test_interrupted_unsafe_judge_does_not_save_partial_results(chain):
    def change(_):
        (chain.ws.paper_dir / "main.tex").write_text("not allowed")

    chain.cancel_track = CROSS
    chain.hooks[TRACK] = change
    assert chain.run()[-1].status == "cancelled"
    assert (chain.ws.paper_dir / "main.tex").read_text() == "Value is 42"
    assert UnitLedger(chain.ws).read_verdict("u5_gate3_wave1") is None
    chain.cancel_track = ""
    chain.cancel.clear()
    chain.hooks.clear()
    assert chain.run("U5")[-1].status == "passed"
    assert chain.calls[TRACK] == 2


@pytest.mark.parametrize("previous", ["passed", "paused_confirm"])
def test_cancel_during_engine_setup_preserves_completed_stage(tmp_path, monkeypatch, previous):
    import api.services.workflow_hooks as hooks
    from api.app import create_app
    from fastapi.testclient import TestClient
    from test_run_lock_and_cancel import _app_paths

    app = create_app(_app_paths(tmp_path))
    started = threading.Event()

    class WaitForCancel(hooks.OrchestratorEngine):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            started.set()
            assert self.cancel_event.wait(8)

        def run_pipeline(self, **kw):
            pytest.fail("cancelled before start")

    monkeypatch.setattr(hooks, "OrchestratorEngine", WaitForCancel)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "setup", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ledger = UnitLedger(app.state.workspace_manager.workspace_paths(pid))
        original = ledger.update("U1", status=previous, output_hash="saved", input_hash="input")
        res = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1"})
        assert res.status_code == 200 and started.wait(5)
        cancelled = client.post(f"/api/workspaces/{pid}/cancel", params={"run_id": res.json()["run_id"]})
        assert cancelled.status_code == 200
        assert ledger.get("U1") == original


def test_real_solver_checkpoint_advances_vs_unproductive_heartbeats(tmp_path):
    import sys
    from core.runner.task_registry import TaskRegistry
    from core.runner.keepalive import wait_for_task

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    registry = TaskRegistry(ws.tmp_dir / "bg_tasks")
    task = registry.start_task([sys.executable, "-c", "import time; time.sleep(60)"], cwd=ws.work_dir)
    progress = TurnProgress(ws, "U3", closing=True)
    try:
        for i in range(1, 21):
            registry.write_checkpoint(task.task_id, {"iteration": i})
            heartbeat = wait_for_task(registry, task.task_id, timeout_s=0.05, max_keepalives=2)
            assert heartbeat.status == "running" and heartbeat.checkpoint_advanced and heartbeat.keepalive_seq == i
            content = json.dumps({"ok": True, **heartbeat.to_compact_dict()})
            for payload in ({"kind": "scheduled", "toolCallId": str(i), "input": {"task_id": task.task_id}},
                            {"kind": "result", "toolCallId": str(i), "result": {"success": True, "content": content}},
                            {"kind": "batch", "toolCallIds": [str(i)]}):
                progress.observe(ParsedStreamEvent(kind="tool", raw_type="tool.updated", tool_name="wait_task",
                                                   raw={"payload": payload}))
        for i in (1, 2):
            # Rewind-and-repeat, timestamps and log noise cannot reset a stalled task.
            registry.write_checkpoint(task.task_id, {"iteration": 18 + i, "updated_at": str(i)})
            heartbeat = wait_for_task(registry, task.task_id, timeout_s=0.05, max_keepalives=2)
            assert not heartbeat.checkpoint_advanced
            assert heartbeat.status == ("running" if i == 1 else "stalled")
    finally:
        registry.kill_task(task.task_id)


def test_cross_stage_reuse_does_not_hide_replacement_or_manual_append(chain):
    ws = chain.ws
    ledger = UnitLedger(ws)
    assert chain.run()[-1].status == "passed"
    u1 = ledger.get("U1").output_hash
    before = chain.engine()._compute_input_hash("U5", None)
    add_paper(ws, "U5", "new-paper")
    assert u1 == checkpoints.output_hash(ws, "U1")
    assert before != chain.engine()._compute_input_hash("U5", None)
    path = ws.literature_ledger_json
    content = json.loads(path.read_text(encoding="utf8"))
    content["entries"].append({"title": "manual", "cite_key": "manual", "verified": True})
    path.write_text(json.dumps(content))
    assert u1 != checkpoints.output_hash(ws, "U1")
    add_paper(ws, "U5", "another-verified")
    assert u1 != checkpoints.output_hash(ws, "U1")


def test_completed_solver_read_does_not_treat_a_failed_turn_as_ready(chain):
    def fail(_):
        raise RuntimeError("aborted after writing a partial result")

    chain.hooks["U3"] = fail
    first = chain.run()[-1]
    assert first.unit == "U3" and first.status == "failed"
    assert not UnitLedger(chain.ws).get("U3").review_hash
    chain.hooks.clear()
    assert chain.run("U5")[-1].status == "passed"
    assert chain.calls["U3"] == 2 and chain.calls[CODE] == chain.calls["U3:robustness"] == 1


def test_fresh_repair_receives_previous_units_digest_and_only_active_issue(chain):
    ws = chain.ws
    ws.unit_digest_json("U3").write_text('{"unit":"U3","notes":"frozen maximum is 42"}')
    directions = []

    def turn(**kw):
        directions.append(kw["prompt"])
        if len(directions) == 1:
            ws.figures_registry_json.write_text("{}")
        else:
            ws.figures_registry_json.write_text('{"corrected":true}')
        return reply(ws)

    def gate(ws, u, **kw):
        if len(directions) == 1:
            return MechanicalGateResult(u, False, "unavailable", True, ["offline"])
        return _pass_gate(ws, u)

    def resumed_gate(ws, u, **kw):
        if len(directions) == 1:
            return MechanicalGateResult(u, False, "fail", False, rows=[
                {"name": "fig-width", "five_state": "fail", "reason": "check figure print width"}])
        return _pass_gate(ws, u)

    first = OrchestratorEngine(ws, _profile(), "local", turn_executor=turn, gate_runner=gate)
    assert first.run_unit("U4").status == "unavailable"
    resumed = OrchestratorEngine(ws, _profile(), "local", turn_executor=turn, gate_runner=resumed_gate)
    assert resumed.run_unit("U4").status == "passed"
    assert len(directions) == 2
    assert "frozen maximum is 42" in directions[1] and "check figure print width" in directions[1]


def test_checker_ranges_existing_read_files_and_compile_options_have_separate_evidence(chain):
    ws = chain.ws
    intake = U1Progress(ws)
    modeling = U2Progress(ws, closing=True)
    layout = TurnProgress(ws, "U5")
    for i in range(20):
        batch(intake, "Bash", command=f"sed -n '{i*5+1},{i*5+5}p' lib/validators/content_quality.py")
        name = f"reports/part_{i}.md"
        (ws.work_dir / name).write_text("evidence")
        batch(modeling, "Read", file_path=name)
    for runs in (1, 2, 3):
        for fixes in (True, False):
            batch(layout, "compile_tex", tex_file="main.tex", runs=runs, precompile_fix=fixes)
    with pytest.raises(RepeatedToolLoop):
        for _ in range(4):
            batch(layout, "compile_tex", tex_file="main.tex", runs=1, precompile_fix=False)


def test_actual_process_loss_after_wave1_reconciles_without_rewriting_or_rejudging(tmp_path, monkeypatch):
    import subprocess
    import sys
    from api.app import create_app
    from fastapi.testclient import TestClient
    from test_run_lock_and_cancel import _app_paths

    paths = _app_paths(tmp_path)
    app = create_app(paths)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "recovery", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
    child = """
import os,sys
sys.path.insert(0,'tests')
from test_orchestrator_engine import _profile,_pass_gate
from test_u2_review_recovery import reply
from core.workspace.paths import WorkspacePaths
from core.orchestrator.engine import OrchestratorEngine
ws=WorkspacePaths(sys.argv[1])
def execute(**kw):
    if not kw['read_only']:
        (ws.paper_dir/'main.tex').write_text('reviewed draft')
    if kw.get('track_name')=='style_compliance':
        os._exit(73)
    return reply(ws,'{"status":"PASS"}')
OrchestratorEngine(ws,_profile(),'local',turn_executor=execute,gate_runner=_pass_gate).run_unit('U5')
"""
    from pathlib import Path
    result = subprocess.run([sys.executable, "-X", "utf8", "-c", child, str(ws.root)],
                            cwd=Path(__file__).resolve().parents[1], timeout=90, capture_output=True)
    assert result.returncode == 73, result.stderr[-500:]
    assert UnitLedger(ws).get("U5").status == "running" and ws.run_lock_file.is_file()
    assert UnitLedger(ws).read_verdict("u5_gate3_wave1").status == "pass"
    new = create_app(paths)
    with TestClient(new) as client:
        assert client.get(f"/api/workspaces/{pid}/status").json()["unreconciled_run"]
        assert client.post(f"/api/workspaces/{pid}/cancel").json()["recovered_stale"]
        assert UnitLedger(ws).get("U5").status == "cancelled"
        assert not ws.run_lock_file.exists()

    state = Pipeline(ws)
    monkeypatch.setattr("core.orchestrator.lifecycle.publication.prepare", lambda root: None)
    monkeypatch.setattr(OrchestratorEngine, "_package_deliverables_zero_token", lambda e, v, c: state.package(v, c))
    assert state.run("U5")[-1].status == "passed"
    assert state.calls == {STYLE: 1, "U5:layout": 1, "package": 1}
    assert (ws.paper_dir / "main.tex").read_text() == "reviewed draft"
