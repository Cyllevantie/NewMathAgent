"""Regression cases from the 26C capture. All author and judge responses are local fixtures."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pymupdf
import pytest
from test_orchestrator_engine import _pass_gate, _profile
from test_u2_review_recovery import PROOF, SYMBOLS, TASK, artifacts, reply

from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.latex_build_tools import handle_check_pdf_page
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.formula_review import FormulaLayoutError, review_final_formulas
from core.orchestrator.gates import MechanicalGateResult, run_mechanical_gate
from core.orchestrator.session_registry import SessionRegistry
from core.workspace.paths import WorkspacePaths
from lib.delivery import checks as delivery_checks
from lib.publication.checks import formula_hints, formula_review_issues
from lib.visualization.evidence import sha


@pytest.fixture
def ws(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs("in_paper")
    ws.project_json.write_text(json.dumps({"contest_profile": {"ai_statement_mode": "in_paper"}}))
    return ws


def paper(ws):
    (ws.paper_dir / "main.tex").write_text("First formula $$x=1$$ second formula continuation")
    with pymupdf.open() as doc:
        for page in (1, 2):
            doc.new_page().insert_text((60, 100), "First formula x=1 on the first page" if page == 1
                                       else "Second formula continuation on the next page")
        (ws.paper_dir / "main.pdf").write_bytes(doc.tobytes())
    (ws.reports_dir / "SUBMISSION_MANIFEST.json").write_text(json.dumps({
        "schema_version": 1, "items": [{"source": "paper/main.pdf", "path": "paper.pdf", "desc": "paper"}],
    }))


def render(ws, monkeypatch, engine, pages="1,2"):
    with monkeypatch.context() as m:
        m.setenv("NMA_FORMULA_REVIEW_ID", engine._run_id)
        result = handle_check_pdf_page(MCPBridgeContext(unit="U5", workspace_root=ws.root),
                                       {"pages": pages, "dpi": 96})
    assert json.loads(result.content[0].text)["passed"]


DECISION = {"index": 1, "page": 1, "end_page": 2, "reason": "Both pages legible", "decision": "retain"}


@pytest.mark.parametrize("fault", ["no_page", "partial", "prior_turn", "missing", "duplicate", "range",
                                   "blank", "write", "layout", "unavailable", "cancelled"])
def test_formula_evidence_never_rebound_without_current_review(ws, monkeypatch, fault):
    paper(ws)
    path = ws.paper_dir / "formula-review.json"
    old = b'{"pdf_sha256":"stale","items":[]}'
    path.write_bytes(old)
    pdf = ws.paper_dir / "main.pdf"
    digest = sha(pdf)

    def execute(**kw):
        assert kw["read_only"] and kw["track_name"] == "formula_review" and not kw["resume_session_id"]
        assert "mcp_nma_U5_check_pdf_page" in kw["prompt"]
        if fault == "write":
            pdf.write_bytes(b"tamper")
        if fault == "partial":
            render(ws, monkeypatch, engine, "1")
        if fault == "prior_turn":
            render(ws, monkeypatch, engine)
            engine._run_id = "b" * 32
        if fault == "layout":
            return reply(ws, '{"status":"FAIL","summary":"equation cropped"}')
        if fault == "unavailable":
            return reply(ws, failed=True)
        if fault == "cancelled":
            return reply(ws, cancelled=True)
        items = {"missing": [], "duplicate": [DECISION, DECISION], "range": [dict(DECISION, end_page=3)],
                 "blank": [dict(DECISION, reason=None)]}.get(fault, [DECISION])
        return reply(ws, json.dumps({"status": "PASS", "items": items}))

    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=execute)
    engine._run_id = "a" * 32
    with pytest.raises(FormulaLayoutError if fault == "layout" else (ValueError, RuntimeError)):
        review_final_formulas(engine, skip_ai=False)
    assert path.read_bytes() == old and sha(pdf) == digest
    assert formula_review_issues(ws.work_dir, formula_hints(ws.work_dir), digest, total_pages=2)


def test_u5_recheck_only_missing_formula_review_then_publish_verified_candidate(ws, monkeypatch):
    monkeypatch.setattr("core.orchestrator.lifecycle.publication.prepare", lambda root: None)
    previous = ws.deliverable_paper_dir / "old.pdf"
    previous.write_bytes(b"verified")
    calls = Counter()

    def execute(**kw):
        role = kw["role_key"]
        calls[role] += 1
        if role == "primary":
            (ws.paper_dir / "main.tex").write_text("First formula $$x=1$$ second formula continuation")
            (ws.paper_dir / "formula-review.json").write_text('{"pdf_sha256":"stale","items":[]}')
            return reply(ws, context_used=444_474)
        if role == "U5:layout":
            assert not kw["resume_session_id"]
            paper(ws)
        if role == "U5:formula_review":
            if calls[role] == 1:
                return reply(ws, '{"status":"UNVERIFIED","summary":"page missing"}')
            render(ws, monkeypatch, engine)
            return reply(ws, json.dumps({"status": "PASS", "items": [DECISION]}))
        return reply(ws, '{"status":"PASS","issues":[]}')

    def gate(workspace, unit, **kwargs):
        if kwargs["phase"] == "verify":
            calls["verify"] += 1
            candidate = kwargs["delivery_dir"]
            assert candidate != ws.deliverables_dir and previous.read_bytes() == b"verified"
            assert sha(candidate / "论文/paper.pdf") == sha(ws.paper_dir / "main.pdf")
            assert not delivery_checks.check(ws.work_dir, candidate)
        return _pass_gate(ws, unit)

    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=execute, gate_runner=gate)
    first = engine.run_unit("U5")
    assert first.status == "unavailable" and "page missing" in first.message
    assert previous.is_file() and not calls["verify"] and engine.ledger.get("U5").final_check_hash
    result = engine.run_unit("U5")
    assert result.status == "passed", result.message
    assert calls == {"primary": 1, "U5:judge_wave1": 2, "U5:judge_wave2": 1, "U5:layout": 1,
                     "U5:formula_review": 2, "verify": 1}
    assert not previous.exists() and review_final_formulas(engine, skip_ai=False) == 0
    assert engine.run_unit("U5").status == "skipped"
    (ws.deliverable_paper_dir / "paper.pdf").write_bytes(b"%PDF-another version")
    assert any("不一致" in i for i in delivery_checks.check(ws.work_dir, ws.deliverables_dir))


@pytest.mark.parametrize("failure", ["fail", "unavailable", "cancelled"])
def test_real_package_swap_is_after_all_gates(ws, monkeypatch, failure):
    monkeypatch.setattr("core.orchestrator.lifecycle.publication.prepare", lambda root: None)
    previous = ws.deliverable_paper_dir / "old.pdf"
    previous.write_bytes(b"verified")
    def turn(**kw):
        if kw["role_key"] == "U5:layout":
            paper(ws)
            (ws.paper_dir / "main.tex").write_text("text")
        return reply(ws, '{"status":"PASS","issues":[]}')

    def gate(ws, unit, **kw):
        if kw["phase"] == "verify":
            assert (kw["delivery_dir"] / "论文/paper.pdf").is_file()
            return MechanicalGateResult(unit, False, failure, failure == "unavailable", ["publication"], rows=[
                {"name": "publication", "five_state": "fail", "stdout": json.dumps({
                    "issues": ["wrong page"], "formula_hints": ["verbose diagnostics"]})}])
        return _pass_gate(ws, unit)
    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=turn, gate_runner=gate)
    outcome = engine.run_unit("U5")
    assert outcome.status == ("failed" if failure == "fail" else failure), outcome.message
    if failure == "fail":
        assert "wrong page" in outcome.message and "formula_hints" not in outcome.message
    assert previous.read_bytes() == b"verified" and not engine.ledger.get("U5").output_hash
    assert not list(ws.root.glob(".产物.building-*"))


@pytest.mark.parametrize("partial", [False, True])
def test_new_judgment_after_third_repair_can_resume_once_without_regeneration(ws, partial):
    artifacts(ws)
    calls = Counter()
    def turn(**kw):
        name = kw.get("track_name", "primary")
        calls[name] += 1
        if name == "primary":
            if calls[name] > 1:
                assert "SIGN" in kw["prompt"]
                (ws.reports_dir / "MODEL_DESIGN.md").write_text(f"model version {calls[name]}")
            if calls[name] == 5:
                assert not kw["resume_session_id"]
        if name == SYMBOLS and calls[name] <= 4:
            return reply(ws, '{"status":"FAIL","issues":[{"code":"SIGN","description":"wrong sign"}]}')
        if partial and name == PROOF and calls[name] == 4:
            return reply(ws, failed=True, error_message="Model request failed.")
        return reply(ws, '{"status":"PASS","issues":[]}')

    def run():
        return OrchestratorEngine(ws, _profile(), "offline", turn_executor=turn,
                                  gate_runner=_pass_gate).run_unit("U2", confirm_mode="auto")

    first = run()
    assert first.status in ("failed", "unavailable") and first.repair_rounds == 3 and calls["primary"] == 4
    second = run()
    assert second.status == "passed" and second.repair_rounds == 1, second.message
    assert calls == {"primary": 5, TASK: 5, PROOF: 5, SYMBOLS: 5}


def test_windows_checkpoint_directory_rename_denied_and_index_publish_failure(ws, monkeypatch):
    home = ws.tmp_dir / "home"
    home.mkdir()
    (home / "session").write_text("state")
    registry = SessionRegistry(ws)
    replace = Path.replace
    def locked(path, target):
        if path.is_dir():
            raise PermissionError(5, "locked by scanner")
        return replace(path, target)
    monkeypatch.setattr(Path, "replace", locked)
    def record(sid):
        return registry.record_turn_checkpoint(unit="U2", agent_id="u2_primary", session_id=sid,
                                               source_home_dir=home, max_keep=1)
    one = record("one")
    with monkeypatch.context() as m:
        def reject(_):
            raise PermissionError("index locked")
        m.setattr(registry, "_save_turn_checkpoints", reject)
        with pytest.raises(PermissionError):
            record("two")
    assert registry.latest_turn_checkpoint("U2") == one
    assert (Path(one["home_dir"]) / "session").read_text() == "state"
    three = record("three")
    assert registry.latest_turn_checkpoint("U2") == three
    assert not Path(one["home_dir"]).exists() and len(list((ws.turn_checkpoints_dir / "U2").iterdir())) == 1


@pytest.mark.parametrize("bad", [
    {"status": "PASS", "issues": {"code": "bad"}},
    {"status": "ADVISORY", "issues": [{"severity": "major", "description": "data mismatch"}]},
    {"status": "FAIL", "issues": [{}]},
])
def test_u5_contradictory_or_malformed_judgment_never_passes(ws, bad):
    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=lambda **kw: reply(ws, json.dumps(bad)))
    assert engine.judges.run_u5_judge_wave2().status == "unavailable"


def test_rebuttal_cannot_suppress_another_issue_with_same_code(ws):
    def turn(**kw):
        return reply(ws, json.dumps({"status": "FAIL", "issues": [
            {"code": "STYLE", "location": next(locations), "description": "mismatch"}]}))
    locations = iter(["page 1", "page 9"])
    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=turn)
    first = engine.judges.run_u5_judge_wave2()
    engine.ledger.record_rebuttal(first.gate_name, "STYLE", "Page 1 matches the template.")
    second = engine.judges.run_u5_judge_wave2()
    assert second.status == "verified_failure" and second.issues[0].location == "page 9"


def test_verify_recalculates_without_overwriting_frozen_validation(ws):
    from test_contract_flow import seed_results

    seed_results(ws)
    receipt = ws.results_dir / "validation.json"
    original = receipt.read_bytes() + b"\n"
    receipt.write_bytes(original)
    def verify():
        return run_mechanical_gate(ws, "U5", phase="verify", specs=["result_contract_validate"])
    assert verify().passed and receipt.read_bytes() == original
    (ws.results_dir / "solution.json").write_text('{"x":[0],"objective":0}')
    assert not verify().passed and receipt.read_bytes() == original


def test_formula_reviewer_real_cli_mcp_round_trip(ws):
    from test_runner import _LocalMockRelay, _sse_text
    from test_runtime_flow import _profile as relay_profile
    from test_zcode_runtime_smoke import _anthropic_sse_tool_use
    from core.runner.zcode_runner import ZCodeRunner

    paper(ws)
    def respond(index, body):
        if index == 0:
            return _anthropic_sse_tool_use("call_check", "mcp_nma_U5_check_pdf_page",
                                           {"pages": "1,2", "dpi": 96})
        return _sse_text(json.dumps({"status": "PASS", "items": [DECISION]}), input_tokens=5300)
    with _LocalMockRelay(respond) as relay:
        engine = OrchestratorEngine(ws, relay_profile(relay.base_url), "offline", runner=ZCodeRunner(env={}))
        engine._run_id = "f" * 32
        assert review_final_formulas(engine, skip_ai=False) == 1
    tools = {t["name"] for t in relay.requests[0]["tools"]}
    assert "mcp_nma_U5_check_pdf_page" in tools
    assert tools.isdisjoint({"Write", "Edit", "Bash", "mcp_nma_U5_compile_tex", "mcp_nma_U5_register_citation"})
    assert len(relay.requests) == 2
    assert '"type": "image"' in json.dumps(relay.requests[-1]["messages"])


def test_earlier_fenced_example_cannot_override_final_rejection(ws):
    answer = '```json\n{"status":"PASS"}\n```\n{"status":"FAIL","issues":[{"description":"wrong unit"}]}'
    engine = OrchestratorEngine(ws, _profile(), "offline", turn_executor=lambda **kw: reply(ws, answer))
    assert engine.judges.run_u5_judge_wave2().status == "verified_failure"


def test_empty_terminal_report_is_not_a_pass(ws, monkeypatch):
    from unittest.mock import Mock
    process = Mock(pid=1, returncode=0)
    process.communicate.return_value = ('{"summary":{"pass":true,"verdict_state":"pass"},"results":[]}', "")
    monkeypatch.setattr("core.orchestrator.gates.subprocess.Popen", lambda *a, **kw: process)
    result = run_mechanical_gate(ws, "U5", phase="verify")
    assert result.halt_repair and result.verdict_state == "unavailable" and not result.passed
