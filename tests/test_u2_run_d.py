"""26A: recover a reviewed, oversized handoff and isolate malformed reviewer responses."""
from __future__ import annotations

import hashlib
import json
from collections import Counter

import pytest
from test_orchestrator_engine import _pass_gate, _profile
from test_u2_review_recovery import PROOF, SYMBOLS, TASK, artifacts, reply

from core.context.digest import MAX_DIGEST_BYTES, load_unit_digest, save_unit_digest
from core.context.prompt_builder import assemble_unit_prompt
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.math_verify_tools import handle_check_dimensions, handle_check_property
from core.orchestrator import checkpoints
from core.orchestrator.engine import OrchestratorEngine
from core.workspace.paths import WorkspacePaths

PASS = '{"status":"PASS","issues":[]}'
BAD_JSON = '{"status":"ADVISORY","summary":"模型称"纯 MILP"。","issues":[]}'
CONFLICT = json.dumps({"status":"ADVISORY", "issues":[
    {"code":"MISCLAIM", "description":"bilinear product", "location":"reports/MODEL_DESIGN.md:31",
     "severity":"major"}]})
FAIL = json.dumps({"status":"FAIL", "issues":[
    {"code":"BAD_DECOMPOSITION","severity":"major","description":"cost decomposition invalid",
     "location":"reports/DERIVATION_LEDGER.md:42"}]})


@pytest.fixture
def ws(tmp_path):
    ws = WorkspacePaths(tmp_path)
    artifacts(ws)
    return ws


def engine(ws, turn):
    return OrchestratorEngine(ws, _profile(), "offline", turn_executor=turn, gate_runner=_pass_gate)


@pytest.mark.parametrize("volume", ["L", "liter", "litre", "mL"])
def test_fuel_volume_and_carbon_cost_units(ws, volume):
    ctx = MCPBridgeContext(unit="U2", workspace_root=ws.root)
    args = {"expr":"FPK*d/100*(P_o+P_c*eta)", "expected_unit":"CNY",
            "unit_map":{"FPK":volume+"/km","d":"km","P_o":"CNY/"+volume,"P_c":"CNY/kg","eta":"kg/"+volume}}
    assert handle_check_dimensions(ctx, args)["verified"]
    args["unit_map"]["eta"] = "kg/m**3"
    assert handle_check_dimensions(ctx, args)["verified"]
    args["unit_map"]["eta"] = "kg/m"
    assert not handle_check_dimensions(ctx, args)["verified"]


def test_missing_bounds_list_retains_multicharacter_variables(ws):
    ctx = MCPBridgeContext(unit="U2", workspace_root=ws.root)
    args = dict(expr="x*EPK*(1+alpha_e*lam)*(P_e+P_c*gam)+Abs(x)", property="positive",
                bounds={"x":[1,3],"lam":[0,1],"P_c":[1,2]})
    result = handle_check_property(ctx,args)
    assert not result["ok"] and not result["verified"]
    assert set(result["missing_bounds"]) == {"EPK","P_e","alpha_e","gam"}
    args["bounds"].update({key:[1,2] for key in result["missing_bounds"]})
    assert handle_check_property(ctx,args)["verified"]


def long_digest():
    return {"unit":"U2", "status":"passed", "methods_by_question":{"Q1":"拆分配送","Q2":"时段禁行","Q3":"重调度"},
            "decisions_summary":{"accepted":[{"model":"非凸规划"}],"rejected":["不允许省掉双线性项"]},
            "open_risks":[{"item":"需要复核时窗边界","level":"major"}],
            "key_metrics":[{"value":26,"name":"公式数"}], "artifact_paths":["reports/models/q4.md"],
            "notes":"早期笔记🚚。"*800 + "第五轮门审返修。已覆盖全部客户，26/26 核验。"}


@pytest.mark.parametrize("mode", ["auto","manual"])
def test_oversize_handoff_is_lossless_and_readable_by_u3(ws, mode):
    original = long_digest()
    raw = json.dumps(original, ensure_ascii=False, indent=2).encode("utf8") + b"\r\n"
    ws.unit_digest_json("U2").write_bytes(raw)
    calls = Counter()
    def turn(**kw):
        calls[kw.get("track_name","primary")] += 1
        return reply(ws,PASS)
    e = engine(ws,turn)
    result = e.run_unit("U2",confirm_mode=mode)
    if mode == "manual":
        assert result.status == "paused_confirm", result.message
        assert e.confirm_unit("U2")["approved"]
    else:
        assert result.status == "passed", result.message
    saved = load_unit_digest(ws,"U2")
    assert saved["truncated"] and saved["status"] == "passed"
    assert ws.unit_digest_json("U2").stat().st_size <= MAX_DIGEST_BYTES
    for key in ("methods_by_question","decisions_summary","open_risks","key_metrics","artifact_paths"):
        assert saved[key] == original[key]
    assert "26/26" in saved["notes"] and "早期笔记" not in saved["notes"]
    archived = ws.work_dir / saved["full_digest"]
    assert archived.read_bytes() == raw and saved["full_digest_sha256"] == hashlib.sha256(raw).hexdigest()
    assert saved["full_digest"] in checkpoints.upstream_paths(ws,"U3")
    prompt = assemble_unit_prompt(ws,unit="U3",unit_skill_text="solver",digest_summary=saved)
    assert saved["full_digest"] in prompt.dynamic_tail and "不允许省掉双线性项" in prompt.dynamic_tail
    assert e.run_unit("U2",confirm_mode=mode).status == "skipped"
    assert calls == {"primary":1,PROOF:1,TASK:1,SYMBOLS:1}
    archived.write_bytes(b"changed")
    assert checkpoints.output_hash(ws,"U2") != e.ledger.get("U2").output_hash


def test_structured_overflow_archives_full_entries_and_keeps_small_decisions(ws):
    data = long_digest()
    data["key_metrics"] = [{"value": n, "note":"物流"*100} for n in range(50)]
    data["custom"] = "x" * 7000
    path = save_unit_digest(ws,"U2",data)
    small = load_unit_digest(ws,"U2")
    assert path.stat().st_size <= MAX_DIGEST_BYTES and small["decisions_summary"] == data["decisions_summary"]
    assert small["methods_by_question"] == data["methods_by_question"]
    assert json.loads((ws.work_dir/small["full_digest"]).read_bytes()) == data


def test_archive_failure_keeps_original(ws, monkeypatch):
    raw = json.dumps(long_digest(),ensure_ascii=False).encode()
    target = ws.unit_digest_json("U2")
    target.write_bytes(raw)
    def fail(*_):
        raise PermissionError("archive locked")
    monkeypatch.setattr("core.context.digest.atomic_write_bytes",fail)
    with pytest.raises(PermissionError):
        save_unit_digest(ws,"U2",json.loads(raw),reviewed=raw)
    assert target.read_bytes() == raw


@pytest.mark.parametrize("initial", [BAD_JSON,CONFLICT])
@pytest.mark.parametrize("again", [False,True])
def test_one_bad_track_gets_one_retry_and_no_assumed_approval(ws, initial, again):
    calls = Counter()
    def turn(**kw):
        name = kw.get("track_name","primary")
        calls[name] += 1
        if name == SYMBOLS:
            if calls[name] == 2:
                assert "one valid JSON object" in kw["prompt"] and kw["read_only"]
            if calls[name] == 1 or again:
                return reply(ws, initial)
        return reply(ws, PASS)
    e = engine(ws,turn)
    result = e.run_unit("U2",confirm_mode="auto")
    assert result.status == ("unavailable" if again else "passed"), result.message
    assert calls == {"primary":1,PROOF:1,TASK:1,SYMBOLS:2}
    assert not result.repair_rounds
    if again:
        assert SYMBOLS in result.message and not e.ledger.get("U2").output_hash
    assert sum(l["tag"]=="judge_retry" for l in e.run_log.read()[0]) == 1


@pytest.mark.parametrize("persist", [True,False])
def test_mixed_fourth_review_has_one_bounded_extension_and_rechecks_every_track(ws, persist):
    calls = Counter()
    def turn(**kw):
        name = kw.get("track_name","primary")
        calls[name] += 1
        if name == "primary":
            if calls[name] > 1:
                assert "BAD_DECOMPOSITION" in kw["prompt"] and "MISCLAIM" not in kw["prompt"]
                (ws.reports_dir/"MODEL_DESIGN.md").write_text(f"revision {calls[name]}")
            if calls[name] == 5:
                assert not kw["resume_session_id"]
        if name == PROOF and (calls[name] <= 4 or persist):
            return reply(ws, FAIL)
        if name == TASK and (calls[name] == 4 or persist and calls[name] > 4):
            return reply(ws, CONFLICT)
        return reply(ws, PASS)
    e = engine(ws,turn)
    result = e.run_unit("U2",confirm_mode="auto")
    assert e.ledger.get("U2").repair_extension_used
    assert result.status == ("unavailable" if persist else "passed"), result.message
    n = 7 if persist else 5
    assert calls == {"primary":n,PROOF:n,TASK:n,SYMBOLS:n}
    if persist:
        assert not e.ledger.get("U2").output_hash
        assert e.run_unit("U2",confirm_mode="auto").status != "passed"
        assert calls["primary"] == n


@pytest.mark.parametrize("change", ["solver_additions","existing_code","upstream","reviewer","unknown"])
def test_finalization_resume_only_reuses_matching_approved_evidence(ws, monkeypatch, change):
    calls = Counter()
    if change == "existing_code":
        (ws.code_dir/"probe.py").write_text("x=1")
    def turn(**kw):
        calls[kw.get("track_name","primary")] += 1
        return reply(ws,PASS)
    e = engine(ws,turn)
    with monkeypatch.context() as m:
        def fail(*a,**kw):
            raise ValueError("Digest for U2 exceeds 6144 bytes.")
        m.setattr("core.orchestrator.engine.save_unit_digest",fail)
        assert e.run_unit("U2",confirm_mode="auto").status == "failed"
    (ws.code_dir/"solve.py").write_text("x=3")
    ws.results_registry_json.write_text("{}")
    (ws.paper_dir/"result-values.tex").write_text("macros")
    if change == "existing_code":
        (ws.code_dir/"probe.py").write_text("x=2")
    elif change == "upstream":
        ws.task_contract_json.write_text('{"different":true}')
    elif change == "reviewer":
        e.profile.effort_overrides_by_role["U2:judge"] = "max"
    elif change == "unknown":
        (ws.work_dir/"new-input.md").write_text("new")
    assert e.run_unit("U2",confirm_mode="auto").status == "passed"
    assert calls["primary"] == (2 if change=="upstream" else 1)
    assert calls[PROOF] == calls[TASK] == calls[SYMBOLS] == (1 if change=="solver_additions" else 2)
