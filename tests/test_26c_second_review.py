"""Negative cases from the second audit, plus recovery without changing the paper."""
import json
from collections import Counter
from unittest.mock import patch

import pytest
from test_26c_regressions import DECISION, paper, render, ws
from test_orchestrator_engine import _pass_gate, _profile
from test_u2_review_recovery import reply

from core.context.telemetry import TelemetryStore, build_cache_panel_payload
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.math_verify_tools import handle_check_property, handle_verify_derivation
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.formula_review import review_final_formulas
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.judge_parsing import _parse_track_verdict
from core.runner.stream_parser import parse_stream_event
from core.workspace.manager import mirror_deliverables_to_output_dir
from lib.delivery import checks, core
from lib.gate.checks.u1_u2_checks import check_derivation_ledger_schema
from lib.gate.checks.u5_checks import check_references
from lib.publication.checks import formula_hints, formula_review_issues
from lib.visualization.evidence import sha
from lib.delivery.core import body_pdf_name


@pytest.mark.parametrize("bad", [
    'Example {"status":"PASS"}\nActual {"status":"FAIL","issues":[',
    '{"status":"FAIL","issues":[{"status":"PASS"}',
    '{"status":"FAIL","issues":[{"description":"bad"}]} {"status":"PASS"}',
    '{"status":"FAIL","status":"PASS"}',
    '[{"status":"PASS"}]',
    '{"status":"PASS"}\nFinal verdict: FAIL',
])
def test_fail_closed_for_incomplete_or_conflicting_review(ws, bad):
    assert _parse_track_verdict("style", reply(ws, bad))[0] == "unavailable"


def test_missing_usage_after_model_switch(ws):
    store = TelemetryStore(ws.telemetry_steps_jsonl, "test")
    for session, window, usage in [("a", 500000, {"inputTokens": 99800}), ("b", 64000, {"outputTokens": 70})]:
        event = parse_stream_event({"type": "session.updated", "sessionId": session, "payload": {
            "contextWindow": window, "usage": usage, "stopReason": "end_turn"}})
        store.make_stream_callback(unit="U5", physical_window=window)(event)
    panel = build_cache_panel_payload(store.read_all(), project_id="test")
    for bucket in [panel["tier1_global"], panel["tier2_by_unit"]["U5"]]:
        assert bucket["input_tokens"] == 99800 and bucket["physical_window"] == 64000
        assert not bucket["context_reported"] and bucket["context_used"] == 0


@pytest.mark.parametrize("constant", ["", "1000000000", "10**25", "-1000000000"])
def test_abs_convexity_is_translation_invariant(ws, constant):
    ctx = MCPBridgeContext(unit="U2", workspace_root=ws.root)
    for sign, expected in (("-", False), ("+", True)):
        result = handle_check_property(ctx, dict(expr=constant+sign+"Abs(x)", property="convex", bounds={"x":[-1,1]}))
        assert result["verified"] is expected, result


def test_coordinate_result_cannot_clear_joint_failure(ws):
    ctx = MCPBridgeContext(unit="U2", workspace_root=ws.root)
    ws.derivation_ledger_md.write_text("## eq:q1:test\nf(x,y) = x^2-y^2\n")
    args = dict(eq_id="eq:q1:test", expr="x**2-y**2", property="convex", bounds={"x":[-1,1],"y":[-1,1]})
    assert handle_verify_derivation(ctx, dict(eq_id=args["eq_id"], lhs=args["expr"], rhs="(x-y)*(x+y)",
                                             vars=["x","y"]))["verified"]
    assert not handle_check_property(ctx, args)["verified"]
    assert handle_check_property(ctx, dict(args, wrt="x"))["verified"]
    assert check_derivation_ledger_schema(ws.work_dir) == 1


def test_escaped_percent_does_not_begin_tex_comment(ws):
    (ws.paper_dir/"main.tex").write_text("50\\% $$x=1$$\n% $$ignored$$")
    assert [h["line"] for h in formula_hints(ws.work_dir)] == [1]


@pytest.mark.parametrize("fake", ["wrong_page", "no_receipt", "cross_page_missing", "empty_reason"])
def test_formula_location_and_provenance(ws, monkeypatch, fake):
    paper(ws)
    record = ws.paper_dir/"formula-review.json"
    pdf = sha(ws.paper_dir/"main.pdf")
    hint = formula_hints(ws.work_dir)[0]
    row = dict(DECISION, source_sha256=sha(ws.paper_dir/"main.tex"), **hint)
    if fake == "wrong_page":
        row["page"] = 2
    if fake == "cross_page_missing":
        row["end_page"] = 1
    if fake == "empty_reason":
        row["reason"] = "OK"
    record.write_text(json.dumps(dict(pdf_sha256=pdf, items=[row])))
    if fake != "no_receipt":
        assert formula_review_issues(ws.work_dir, [hint], pdf, total_pages=2)
    def turn(**kw):
        render(ws, monkeypatch, engine)
        if fake == "no_receipt":
            return reply(ws, '{"status":"UNVERIFIED"}')
        return reply(ws, json.dumps({"status":"PASS","items":[row]}))
    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=turn)
    engine._run_id = "a"*32
    with pytest.raises(ValueError):
        review_final_formulas(engine, skip_ai=False)


@pytest.mark.parametrize("msg", ["! Emergency stop.", "Fatal error occurred, no output PDF file produced!",
                                 "main.tex:17: Undefined control sequence."])
def test_stale_pdf_after_latex_failure(ws, msg):
    paper(ws)
    (ws.paper_dir/"main.log").write_text(msg)
    assert check_references(ws.work_dir) == 1


def test_mirror_protects_untracked_and_modified_files_before_any_copy(ws):
    base = ws.root/"outside"
    local = ws.deliverable_paper_dir / body_pdf_name(ws.work_dir)
    local.write_bytes(b"first")
    dst = mirror_deliverables_to_output_dir(ws,str(base))
    local.write_bytes(b"second")
    mirror_deliverables_to_output_dir(ws,str(base))
    target = dst/f"论文/{body_pdf_name(ws.work_dir)}"
    assert target.read_bytes() == b"second"
    target.write_bytes(b"my edits")
    (ws.deliverable_paper_dir/"new.pdf").write_bytes(b"new")
    with pytest.raises(ValueError, match="人工修改"):
        mirror_deliverables_to_output_dir(ws,str(base))
    assert target.read_bytes() == b"my edits" and not (target.parent/"new.pdf").exists()
    (dst/".nma_mirror_manifest.json").unlink()
    with pytest.raises(ValueError):
        mirror_deliverables_to_output_dir(ws,str(base))
    assert target.read_bytes() == b"my edits"


def test_incomplete_submission_is_rejected_before_swap(ws):
    paper(ws)
    (ws.paper_dir/"structure.json").write_text('{"template":"cumcm"}')
    (ws.code_dir/"solve.py").write_text("print(1)")
    (ws.results_dir/"result4-2.xlsx").write_bytes(b"test")
    old = ws.deliverable_paper_dir/"old.pdf"
    old.write_bytes(b"preserve")
    def validate(candidate):
        checks.require_compliant(ws.work_dir,candidate)
    with pytest.raises(checks.CandidateRejected) as err:
        core.package(ws.work_dir,validate_candidate=validate)
    for what in ["solve.py","result4-2.xlsx"]:
        assert what in str(err.value)
    assert old.read_bytes()==b"preserve"


def test_header_only_is_not_a_pdf(ws):
    path = ws.paper_dir/"usage.pdf"
    path.write_bytes(b"%PDF-1.4")
    assert not checks._is_valid_pdf(path)


def test_committed_status_survives_late_cancel(ws, workflow):
    engine, _ = workflow
    def cancel_after_commit(project_id, kind, data):
        if kind == "deliverables_packaged" and data.get("ok"):
            engine.cancel_event.set()
    engine._publish = cancel_after_commit
    result = engine.run_unit("U5")
    assert engine.cancel_event.is_set()
    assert result.status == engine.ledger.get("U5").status == "passed"
    assert (ws.deliverable_paper_dir / body_pdf_name(ws.work_dir)).is_file()


@pytest.fixture
def workflow(ws,monkeypatch):
    monkeypatch.setattr("core.orchestrator.lifecycle.publication.prepare", lambda _: None)
    calls = Counter()
    def execute(**kwargs):
        role = kwargs["role_key"]
        calls[role] += 1
        if role == "primary":
            (ws.paper_dir/"main.tex").write_text("First formula $$x=1$$ second formula continuation")
        if role == "U5:layout":
            paper(ws)
        if role == "U5:formula_review":
            render(ws,monkeypatch,engine)
            return reply(ws,json.dumps({"status":"PASS","items":[DECISION]}))
        return reply(ws,'{"status":"PASS","issues":[]}')
    def gate(work,unit,**kw):
        calls[kw["phase"]] += 1
        if kw["phase"]=="verify" and calls["fail_fonts"]:
            return MechanicalGateResult(unit,False,"fail",False,["pdf_fonts"])
        return _pass_gate(work,unit)
    engine = OrchestratorEngine(ws,_profile(),"offline",turn_executor=execute,gate_runner=gate)
    return engine,calls


@pytest.mark.parametrize("failure",["ledger","cancel","digest"])
def test_publish_rolls_back_on_failure(ws,workflow,failure):
    engine,calls=workflow
    old = ws.deliverable_paper_dir/"old.pdf"
    old.write_bytes(b"keep")
    finalize=engine._finalize_unit
    def inject(*args,**kwargs):
        assert (ws.deliverable_paper_dir / body_pdf_name(ws.work_dir)).exists()
        if failure=="cancel":
            engine.cancel_event.set()
        if failure=="digest":
            raise OSError("disk full")
        return finalize(*args,**kwargs)
    update=engine.ledger.update
    def ledger(*a,**kw):
        if failure=="ledger" and kw.get("status")=="passed":
            raise OSError("ledger locked")
        return update(*a,**kw)
    with patch.object(engine,"_finalize_unit",inject),patch.object(engine.ledger,"update",ledger):
        result=engine.run_unit("U5")
    assert result.status==("cancelled" if failure=="cancel" else "failed"),result.message
    assert old.read_bytes()==b"keep" and not (ws.deliverable_paper_dir / body_pdf_name(ws.work_dir)).exists()
    assert not engine.ledger.get("U5").output_hash
    engine.cancel_event.clear()
    assert engine.run_unit("U5").status=="passed"
    assert calls["primary"]==calls["U5:layout"]==1


def test_retry_fonts_does_not_rewrite_or_rejudge(ws,workflow):
    engine,calls=workflow
    calls["fail_fonts"]=1
    first=engine.run_unit("U5")
    assert first.status=="failed" and "pdf_fonts" in first.message
    calls["fail_fonts"]=0
    result=engine.run_unit("U5")
    assert result.status=="passed", result.message
    assert calls["primary"]==calls["U5:judge_wave2"]==1 and calls["U5:judge_wave1"]==2
    assert calls["U5:layout"]==2 and calls["verify"]==2
    assert (ws.deliverable_other_dir/"内部报告/U5_DIGEST.json").read_bytes()==ws.unit_digest_json("U5").read_bytes()


@pytest.mark.parametrize("change",["policy","appendix","wave1","wave2","receipt"])
def test_completed_checkpoint_includes_terminal_evidence(ws,workflow,change):
    engine,calls=workflow
    assert engine.run_unit("U5").status=="passed"
    assert engine.run_unit("U5").status=="skipped"
    if change in ("policy","appendix"):
        path=ws.work_dir/("config/publication.json" if change=="policy" else "paper/sections/A1_appendix.tex")
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text("changed")
    else:
        path = ws.verdicts_dir / ("u5_formula_receipt.json" if change=="receipt" else f"u5_gate3_{change}.verdict.json")
        path.unlink()
    assert engine.run_unit("U5").status!="skipped"
