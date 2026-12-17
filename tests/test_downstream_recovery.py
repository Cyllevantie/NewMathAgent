"""Offline regression of downstream review, retry, process and tool boundaries."""
from __future__ import annotations

import json
from collections import Counter
from types import SimpleNamespace

import pytest
from test_orchestrator_engine import _pass_gate, _profile
from test_u2_review_recovery import batch, reply

from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools import bg_task_tools as bg
from core.mcp_bridge.tools import latex_build_tools as tex
from core.mcp_bridge.tools.math_verify_tools import handle_verify_derivation
from core.orchestrator import checkpoints
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.turn_progress import TurnProgress, progress_hash
from core.runner.task_registry import TaskRegistry
from core.runner.zcode_runner import RepeatedToolLoop
from core.workspace.paths import WorkspacePaths

CODE = "code_fidelity_and_handoff"
TRANS, CROSS, STYLE = "transcription_check", "paper_cross_consistency", "style_compliance"
FAIL = '{"status":"FAIL","issues":[{"code":"E17","description":"mismatch","suggestion":"check row 4"}]}'
PASS = '{"status":"PASS","issues":[]}'


@pytest.fixture()
def ws(tmp_path, monkeypatch):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    ws.results_registry_json.write_text("{}")
    for name in ("CONSTRAINT_AUDIT", "KNIFE_EDGE_SCREEN"):
        (ws.reports_dir / (name + ".json")).write_text("{}")
    ws.figures_registry_json.write_text("{}")
    (ws.figures_dir / "latex_includes.tex").write_text("fig")
    (ws.paper_dir / "main.tex").write_text("draft")
    monkeypatch.setattr("core.orchestrator.lifecycle.publication.prepare", lambda root: None)
    def package(self, verify, commit):
        verify(self.ws.tmp_dir)
        commit()
        return {"ok": True}
    monkeypatch.setattr(OrchestratorEngine, "_package_deliverables_zero_token", package)
    return ws


def execute(ws, unit, turn, gate=_pass_gate, *, profile=None, **opts):
    engine = OrchestratorEngine(ws, profile or _profile(), "offline", turn_executor=turn, gate_runner=gate)
    return engine.run_unit(unit, confirm_mode="auto", **opts)


def finish(ws, role):
    if role == "U3:robustness":
        ws.data_freeze_json.write_text("{}")
    if role == "U5:layout":
        (ws.paper_dir / "main.pdf").write_bytes(b"mock layout")
        (ws.reports_dir / "SUBMISSION_MANIFEST.json").write_text("{}")
    return reply(ws, PASS)


def failed_gate(unit):
    return MechanicalGateResult(unit, False, "fail", False,
                                rows=[{"name": "E17", "five_state": "fail", "reason": "missing figure"}])


@pytest.mark.parametrize("unit,total", [("U3", 4), ("U4", 3), ("U5", 5)])
def test_noop_repair_is_bounded_across_restarts_and_never_passes(ws, unit, total):
    calls = Counter()

    def turn(**k):
        calls[k.get("track_name", k["role_key"])] += 1
        if not k["read_only"] and calls["primary"] > 1:
            assert "E17" in k["prompt"]
        return reply(ws, FAIL)

    def gate(ws, u, **k):
        calls["gate"] += 1
        return failed_gate(u) if u == "U4" else _pass_gate(ws, u)

    for i in (1, 2, 3):
        out = execute(ws, unit, turn, gate)
        assert out.status == "failed" and "E17" in out.message and out.repair_rounds == i
        if i == 1:
            assert sum(calls.values()) == total
    out = execute(ws, unit, turn, gate)
    assert "上限" in out.message and not UnitLedger(ws).get(unit).output_hash
    assert calls["primary"] == 4 and calls["gate"] == 4
    assert calls[CODE] + calls[TRANS] + calls[CROSS] == total - 3


def test_figure_reverting_to_earlier_version_stops_before_third_audit(ws):
    versions = iter(("A", "B", "A"))
    checked = []
    fig = ws.figures_dir / "fig.pdf"

    def turn(**k):
        fig.write_text(next(versions))
        return reply(ws)

    def gate(ws, u, **k):
        checked.append(fig.read_text())
        return failed_gate(u)

    out = execute(ws, "U4", turn, gate)
    assert out.status == "failed" and out.repair_rounds == 2 and checked == ["A", "B"]


@pytest.mark.parametrize("unit,pending", [("U3", CODE), ("U5", TRANS), ("U5", STYLE)])
def test_restart_only_judges_unfinished_tracks_and_uses_clean_post_session(ws, unit, pending):
    calls = Counter()

    def turn(**k):
        name = k.get("track_name", k["role_key"])
        calls[name] += 1
        if name == pending and calls[name] == 1:
            return reply(ws, timed_out=True, failed=True)
        if name in ("U3:robustness", "U5:layout"):
            assert not k["resume_session_id"]
        return finish(ws, name)

    first = execute(ws, unit, turn)
    assert first.status == "unavailable" and not first.repair_rounds
    second = execute(ws, unit, turn)
    assert second.status == "passed", second.message
    expected = [CODE, "U3:robustness"] if unit == "U3" else [TRANS, CROSS, STYLE, "U5:layout"]
    assert calls == Counter(["primary", *expected, pending])


def test_confirmed_defect_repaired_before_retrying_disconnected_u5_track(ws):
    calls = Counter()

    def turn(**k):
        name = k.get("track_name", k["role_key"])
        calls[name] += 1
        if name == TRANS and calls[name] == 1:
            return reply(ws, FAIL)
        if name == CROSS and calls[name] == 1:
            raise OSError("outage")
        if name == "primary" and calls[name] == 2:
            assert not k["resume_session_id"]
            assert "E17" in k["prompt"] and "check row 4" in k["prompt"]
            assert "runtime_error" not in k["prompt"] and "pending U2" not in k["prompt"]
            (ws.paper_dir / "main.tex").write_text("revised")
        return finish(ws, name)

    assert execute(ws, "U5", turn).status == "unavailable"
    assert calls == Counter(["primary", TRANS, CROSS])
    again = execute(ws, "U5", turn)
    assert again.status == "passed" and again.repair_rounds == 1, again.message
    assert calls == Counter(["primary", TRANS, CROSS, "primary", TRANS, CROSS, STYLE, "U5:layout"])


@pytest.mark.parametrize("change", ["draft", "judge_config", "force", "input", "verdict"])
def test_different_material_or_reviewer_invalidates_u5_cached_wave(ws, change):
    calls = Counter()
    profile = _profile()

    def turn(**k):
        name = k.get("track_name", k["role_key"])
        calls[name] += 1
        if name == STYLE:
            return reply(ws, failed=True)
        return finish(ws, name)

    assert execute(ws, "U5", turn, profile=profile).status == "unavailable"
    if change == "draft":
        (ws.paper_dir / "main.tex").write_text("edited")
    elif change == "input":
        ws.results_registry_json.write_text('{"metrics":{}}')
    elif change == "verdict":
        (ws.verdicts_dir / "u5_gate3_wave1.verdict.json").unlink()
    elif change == "judge_config":
        profile.effort_overrides_by_role["U5:judge_wave1"] = "max"
    assert execute(ws, "U5", turn, profile=profile, force=change == "force").status == "unavailable"
    assert calls[TRANS] == calls[CROSS] == calls[STYLE] == 2
    assert calls["primary"] == (1 if change in ("judge_config", "verdict") else 2)


@pytest.mark.parametrize("unit,phase", [("U3", "freeze"), ("U5", "verify"), ("U4", None)])
def test_unavailable_gate_rechecked_without_regenerating_or_judging(ws, unit, phase):
    calls = Counter()
    checks = Counter()

    def turn(**k):
        name = k.get("track_name", k["role_key"])
        calls[name] += 1
        return finish(ws, name)

    def gate(ws, u, **k):
        checks[k["phase"]] += 1
        if k["phase"] == phase and checks[phase] == 1:
            return MechanicalGateResult(u, False, "unavailable", True, ["tool offline"])
        return _pass_gate(ws, u)

    def run():
        return execute(ws, unit, turn, gate, skip_ai_judges=unit == "U4")

    first = run()
    assert first.status == "unavailable", first.message
    before = calls.copy()
    assert not UnitLedger(ws).get(unit).output_hash
    result = run()
    assert result.status == "passed", result.message
    assert calls == before and checks[phase] == 2 and sum(checks.values()) == (2 if unit == "U4" else 3)
    assert run().status == "skipped"


@pytest.mark.parametrize("change", ["none", "pdf", "verdict", "baseline"])
def test_retry_package_only_when_layout_and_evidence_unchanged(ws, monkeypatch, change):
    calls = Counter()

    def turn(**k):
        role = k.get("track_name", k["role_key"])
        calls[role] += 1
        return finish(ws, role)

    def package(self, verify, commit):
        calls["package"] += 1
        if calls["package"] > 1:
            verify(self.ws.tmp_dir)
            commit()
        return {"ok": calls["package"] > 1, "error": "locked"}

    monkeypatch.setattr(OrchestratorEngine, "_package_deliverables_zero_token", package)
    out = execute(ws, "U5", turn)
    assert out.status == "failed" and "locked" in out.message, out.message
    if change == "pdf":
        (ws.paper_dir / "main.pdf").write_bytes(b"external modification")
    elif change == "verdict":
        (ws.verdicts_dir / "u5_gate3_wave2.verdict.json").unlink()
    elif change == "baseline":
        (ws.work_dir / "_tmp/format_before/LAYOUT_BASELINE.json").write_text("{}")
    out = execute(ws, "U5", turn)
    assert out.status == "passed", out.message
    assert calls["package"] == 2
    assert calls["primary"] == calls["U5:layout"] == calls[TRANS] == calls[STYLE] == (1 if change == "none" else 2)


@pytest.mark.parametrize("unit,tool,args", [
    ("U3", "start_bg_task", {"command": ["python", "solve.py"]}),
    ("U4", "check_figure", {"fig_id": "f", "pdf": "f.pdf"}),
    ("U4", "render_html_figure", {"html": "a.html"}),
    ("U5", "check_pdf_page", {"pages": "1,3"}),
    ("U5", "compile_tex", {"tex_file": "main.tex"}),
])
def test_repeated_checks_stop_but_can_continue_after_real_edits(ws, unit, tool, args):
    monitor = TurnProgress(ws, unit)
    source = {"U3": ws.results_registry_json, "U4": ws.figures_dir / "f.pdf", "U5": ws.paper_dir / "main.tex"}[unit]
    for i in range(5):
        for j in range(3):
            batch(monitor, "mcp__nma__" + tool, **args)
        source.write_text(f"revision {i}")
        batch(monitor, tool, **args)
    for _ in range(3):
        batch(monitor, tool, **args)
    with pytest.raises(RepeatedToolLoop, match=tool):
        batch(monitor, tool, **args)


@pytest.mark.parametrize("unit", ["U3", "U4", "U5"])
def test_repeated_audits_vs_real_exploration_and_normal_heartbeats(ws, unit):
    monitor = TurnProgress(ws, unit)
    judge = TurnProgress(ws, unit, judge=True)
    for i in range(70):
        batch(judge, "Read", file_path="results/log.csv", offset=i * 100)
        batch(monitor, "check_pdf_page", pages=str(i + 1))
        batch(monitor, "check_figure", fig_id=f"fig{i}")
    for i in range(10):
        batch(monitor, "wait_task", task_id="legal")
    with pytest.raises(RepeatedToolLoop, match="评委"):
        for _ in range(12):
            batch(judge, "Read", file_path="results/log.csv", offset=0)
    with pytest.raises(RepeatedToolLoop, match=unit):
        for i in range(64):
            batch(monitor, "Bash", command=f"inspect reports/CONSTRAINT_AUDIT.json {i}")


def test_noise_detection_never_replaces_exact_review_hash(ws):
    def registry(time, value):
        row = {"key": "cost", "updated_at": time, "value": value}
        ws.results_registry_json.write_text(json.dumps({"results": {"cost": row}}))

    registry(1, 42)
    u3 = progress_hash(ws, "U3")
    exact = checkpoints.review_snapshot(ws, "U3")
    registry(2, 42)
    assert u3 == progress_hash(ws, "U3") and exact != checkpoints.review_snapshot(ws, "U3")
    registry(2, 43)
    assert u3 != progress_hash(ws, "U3")
    u5 = progress_hash(ws, "U5")
    for name in ("main.pdf", "main.log", "main.aux", "page-map.json"):
        (ws.paper_dir / name).write_text("new build")
    assert u5 == progress_hash(ws, "U5")
    fig = ws.figures_dir / "fig.pdf"
    fig.write_text("fig /CreationDate(D:20261007) /ID [<af><be>]")
    u4 = progress_hash(ws, "U4")
    fig.write_text("fig /CreationDate(D:20261215) /ID [<cf><bf>]")
    (ws.figures_dir / "vision_ledger.json").write_text('{"timestamp":1}')
    assert u4 == progress_hash(ws, "U4")
    fig.write_text("repaired figure")
    assert u4 != progress_hash(ws, "U4")


@pytest.mark.parametrize("unit", ["U3", "U4", "U5"])
@pytest.mark.parametrize("ending", ["ready", "missing", "again", "cancelled", "blocked"])
def test_at_most_one_closing_turn_requires_artifacts_and_new_checks(ws, unit, ending):
    calls = []

    def turn(**k):
        name = k.get("track_name", k["role_key"])
        calls.append(name)
        if len(calls) == 1 or ending == "again":
            return reply(ws, failed=True, repeated_tool_loop=True, error_message="loop")
        if len(calls) == 2:
            assert not k["resume_session_id"] and f"{unit}_READY" in k["prompt"]
            if ending == "missing":
                {"U3": ws.results_registry_json, "U4": ws.figures_registry_json,
                 "U5": ws.paper_dir / "main.tex"}[unit].write_bytes(b"")
            return reply(ws, "blocked" if ending == "blocked" else f"{unit}_READY", cancelled=ending == "cancelled")
        return finish(ws, name)

    def gate(ws, u, **k):
        calls.append("gate")
        return _pass_gate(ws, u)

    out = execute(ws, unit, turn, gate)
    assert calls[:2] == ["primary", "primary"]
    if ending == "ready":
        assert out.status == "passed" and calls[2] == "gate"
        if unit != "U4":
            assert CODE in calls or {CROSS, TRANS, STYLE}.issubset(calls)
    else:
        assert out.status == ("cancelled" if ending == "cancelled" else "failed")
        assert len(calls) == 2 and not UnitLedger(ws).get(unit).output_hash


def test_u3_real_solver_duplicate_wait_and_stalled_cleanup(ws):
    ctx = MCPBridgeContext(workspace_root=ws.root, unit="U3")
    args = {"command": ["python", "-c", "import time; time.sleep(60)"], "label": "test"}
    first = bg.handle_start_bg_task(ctx, args)
    task = {"task_id": first["task_id"]}
    try:
        second = bg.handle_start_bg_task(ctx, {**args, "label": "retry"})
        assert second["reused"] and second["pid"] == first["pid"]
        waited = bg.handle_wait_task(ctx, {**task, "timeout_s": 0.05, "max_keepalives": 1})
        assert waited["status"] == "stalled" and not waited["ok"]
        assert bg.handle_start_bg_task(ctx, args)["task_id"] == first["task_id"]
        calls = []

        def turn(**k):
            calls.append(k["role_key"])
            return reply(ws, failed=True, repeated_tool_loop=True, error_message="loop")

        assert execute(ws, "U3", turn).status == "unavailable"
        assert calls == ["primary"]
        registry = bg._registry_for(ctx)
        assert registry.kill_all_running() == [first["task_id"]]
        late = registry.update_task(first["task_id"], status="running", keepalive_seq=2)
        assert late.status == "killed" and not registry.kill_all_running()
    finally:
        bg.handle_kill_task(ctx, task)


def test_lost_solver_handle_does_not_poll_exited_pid_forever(ws):
    state = ws.tmp_dir / "bg_tasks"
    registry = TaskRegistry(state)
    (state / "registry.json").write_text('{"lost":{"task_id":"lost","pid":0,"status":"running"}}')
    assert registry.poll_task("lost").status == "interrupted"
    assert not registry.kill_all_running()


def test_u3_equation_check_does_not_stamp_u2_index(ws):
    path = ws.reports_dir / "DERIVATION_INDEX.json"
    original = b'{"equations":{}}'
    path.write_bytes(original)
    ctx = MCPBridgeContext(workspace_root=ws.root, unit="U3")
    result = handle_verify_derivation(ctx, {"eq_id": "eq:q1:sym", "lhs": "x+x", "rhs": "2*x", "vars": ["x"]})
    assert result["verified"] and path.read_bytes() == original


@pytest.mark.parametrize("code", [0, 1])
def test_failed_tex_first_pass_never_repeats_or_returns_stale_output(ws, monkeypatch, code):
    calls = []

    def compile_fail(*args, **k):
        calls.append(args)
        return SimpleNamespace(returncode=code, stdout="! Compile failed" if code else "No pages", stderr="")

    monkeypatch.setattr(tex.shutil, "which", lambda name: "xelatex")
    monkeypatch.setattr(tex.subprocess, "run", compile_fail)
    (ws.paper_dir / "main.pdf").write_bytes(b"stale")
    ctx = MCPBridgeContext(workspace_root=ws.root, unit="U5")
    (ws.paper_dir / "main.log").write_text("! stale diagnostic")
    result = tex.handle_compile_tex(ctx, {"runs": 3, "precompile_fix": False})
    assert len(calls) == 1
    assert not result["ok"] and not result["pdf_path"] and not result["layout_metrics"]
    assert result["errors"] == (["! Compile failed"] if code else [])
    assert tex._parse_page_selection("1-9999999999", 2) == [1, 2]
    assert tex._parse_page_selection("2-9999999999", 9999999999) == list(range(2, 8))


@pytest.mark.parametrize("unit", ["U3", "U5"])
@pytest.mark.parametrize("edit_source", [False, True])
def test_restart_during_post_phase_only_reuses_unchanged_review_source(ws, unit, edit_source):
    calls = Counter()
    post = "U3:robustness" if unit == "U3" else "U5:layout"

    def turn(**k):
        role = k.get("track_name", k["role_key"])
        calls[role] += 1
        if role == post and calls[role] == 1:
            if unit == "U3":
                (ws.reports_dir / "ROBUSTNESS_REPORT.md").write_text("unfinished")
            else:
                (ws.paper_dir / "main.log").write_text("compile error")
                (ws.paper_dir / "main.aux").write_text("unfinished")
            return reply(ws, failed=True, error_message="interrupted")
        return finish(ws, role)

    assert execute(ws, unit, turn).status == "failed"
    if edit_source:
        src = ws.code_dir / "solver.py" if unit == "U3" else ws.paper_dir / "main.tex"
        src.write_text("new source")
    result = execute(ws, unit, turn)
    assert result.status == "passed", result.message
    assert calls["primary"] == calls[CODE if unit == "U3" else STYLE] == 1 + edit_source
    assert calls[post] == 2


@pytest.mark.parametrize("unit,tool,content", [
    ("U4", "check_figure", [{"type": "text", "text": '{"ok":false,"vision_status":"unavailable"}'}]),
    ("U5", "compile_tex", 'MCP tool returned an error:\n{"ok":false,"error":"TeX file not found"}'),
])
def test_successful_transport_does_not_mask_repeated_mcp_failures(ws, unit, tool, content):
    from core.runner.stream_parser import ParsedStreamEvent

    progress = TurnProgress(ws, unit)
    with pytest.raises(RepeatedToolLoop) as exc:
        for i in range(4):
            for step in ({"kind": "scheduled", "input": {}, "toolCallId": i},
                         {"kind": "result", "toolCallId": i, "result": {"success": True, "content": content}},
                         {"kind": "batch", "toolCallIds": [i]}):
                progress.observe(ParsedStreamEvent(kind="tool", raw_type="tool.updated", tool_name=tool,
                                                   raw={"payload": step}))
    assert exc.value.blocked
    calls = []

    def turn(**kw):
        calls.append(kw["role_key"])
        return reply(ws, failed=True, tool_blocked=True, repeated_tool_loop=True, error_message=str(exc.value))

    out = execute(ws, unit, turn)
    assert out.status == "unavailable" and calls == ["primary"] and tool in out.message


def test_visual_recheck_binds_rendered_image_width_and_reviewer(ws):
    import pymupdf
    from core.figures.checker import inspect_figure

    calls = []
    path = ws.figures_dir / "fig.pdf"

    def draw(title, metadata):
        with pymupdf.open() as pdf:
            pdf.new_page(width=453.5, height=210).insert_text((36, 64), title, fontsize=12)
            pdf.set_metadata({"title": metadata})
            pdf.save(path)

    def review(image, ctx):
        calls.append(ctx["width_mm"])
        return 0, []

    def check(width=160):
        return inspect_figure(ws, fig_id="fig", pdf_path=path, expected_width_mm=width, vision_fn=review)

    draw("Sample academic figure with readable labels", "a")
    first = check()
    assert not first.cached and first.exit_code == 0
    draw("Sample academic figure with readable labels", "b")
    same = check()
    assert same.cached and same.sha256 != first.sha256 and len(calls) == 1
    assert not check(150).cached
    review.cache_identity = "new reviewer"
    assert not check(150).cached
    draw("Revised figure with corrected labels", "c")
    assert not check(150).cached and calls == [160, 150, 150, 150]


def test_pid_reuse_never_terminates_an_unrelated_process(ws, monkeypatch):
    from core.runner import task_registry

    state = ws.tmp_dir / "bg_tasks"
    registry = TaskRegistry(state)
    record = {"task_id": "old", "pid": 42, "status": "stalled", "process_start": "old-instance"}
    (state / "registry.json").write_text(json.dumps({"old": record}))
    monkeypatch.setattr(task_registry, "is_pid_alive", lambda pid: True)
    monkeypatch.setattr(task_registry, "_process_start", lambda pid: "new-instance")
    monkeypatch.setattr(task_registry, "terminate_pid_tree", lambda pid: pytest.fail("unrelated process"))
    assert registry.kill_task("old").status == "interrupted"
    assert registry.kill_all_running() == []


@pytest.mark.parametrize("blocked", [False, True])
def test_requested_figure_review_outage_recovers_only_the_pending_figure(ws, blocked):
    import pymupdf
    from lib.gate.checks.u4_checks import check_figure_pdf_quality

    path = ws.figures_dir / "unresolved.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page(width=453.5, height=220).insert_text((42, 64), "Review page", fontsize=12)
        pdf.save(path)
    calls = []
    record = {"fig_id": "pending_id", "pdf_path": "figures/unresolved.pdf",
              "mechanical_passed": True, "vision_status": "unavailable"}

    def save():
        ws.figures_registry_json.write_text(json.dumps({"figures": [
            record, {"fig_id": "passed_elsewhere", "vision_status": "passed"},
        ]}))

    def turn(**k):
        calls.append(k["role_key"])
        if len(calls) == 1:
            save()
            if blocked:
                return reply(ws, failed=True, repeated_tool_loop=True, tool_blocked=True, error_message="unavailable")
        else:
            assert "pending_id" in k["prompt"] and "passed_elsewhere" not in k["prompt"]
            record["vision_status"] = "passed"
            save()
        return reply(ws)

    def gate(ws, u, **k):
        rc = check_figure_pdf_quality(ws.work_dir)
        if rc == 2:
            return MechanicalGateResult(u, False, "unavailable", True, ["figure_pdf_quality_check"])
        assert rc == 0
        return _pass_gate(ws, u)

    out = execute(ws, "U4", turn, gate)
    assert out.status == "unavailable" and not out.repair_rounds and calls == ["primary"]
    result = execute(ws, "U4", turn, gate)
    assert result.status == "passed" and calls == ["primary", "primary"], result.message
    record.update(vision_status="unavailable", manual_reviewed=True)
    save()
    assert check_figure_pdf_quality(ws.work_dir) == 0
    record.update(vision_status="cached_fail")
    save()
    assert check_figure_pdf_quality(ws.work_dir) == 1


def test_judge_mutation_restored_without_a_blind_author_repair(ws):
    calls = Counter()
    paper = ws.paper_dir / "main.tex"

    def turn(**k):
        name = k.get("track_name", k["role_key"])
        calls[name] += 1
        if name == STYLE and calls[name] == 1:
            paper.write_text("illegal judge change")
        return finish(ws, name)

    out = execute(ws, "U5", turn)
    assert out.status == "unavailable" and not out.repair_rounds and paper.read_text() == "draft"
    assert execute(ws, "U5", turn).status == "passed"
    assert calls == Counter(["primary", TRANS, CROSS, STYLE, STYLE, "U5:layout"])


@pytest.mark.parametrize("unit,post", [("U3", "U3:robustness"), ("U5", "U5:layout")])
def test_retry_after_final_defect_passes_diagnostic_to_post_turn(ws, unit, post):
    calls = Counter()

    def turn(**k):
        name = k.get("track_name", k["role_key"])
        calls[name] += 1
        if name == post and calls[name] == 2:
            assert "E17" in k["prompt"] and "missing figure" in k["prompt"]
        return finish(ws, name)

    def gate(ws, u, **k):
        if k.get("phase") in ("freeze", "verify") and calls[post] == 1:
            return failed_gate(u)
        return _pass_gate(ws, u)

    out = execute(ws, unit, turn, gate)
    assert out.status == "failed" and calls[post] == 1
    again = execute(ws, unit, turn, gate)
    assert again.status == "passed" and calls[post] == 2 and calls["primary"] == 1, again.message
