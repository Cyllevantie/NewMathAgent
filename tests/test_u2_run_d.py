"""26A: recover a reviewed, oversized handoff and isolate malformed reviewer responses."""
from __future__ import annotations

import hashlib
import json
from collections import Counter

import pytest
from test_orchestrator_engine import _pass_gate, _profile
from test_u2_review_recovery import PROOF, SYMBOLS, TASK, artifacts, reply

from core.context.digest import MAX_DIGEST_BYTES, MAX_U2_DIGEST_BYTES, build_unit_digest, load_unit_digest, save_unit_digest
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
    original = dict(long_digest(), schema_version=1, updated_at="2026-12-17T05:30:00Z", extra={"ordered":[3,2,1]})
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
    assert saved["status"] == "passed" and not saved.get("truncated")
    assert MAX_DIGEST_BYTES < ws.unit_digest_json("U2").stat().st_size <= MAX_U2_DIGEST_BYTES
    if mode == "auto":
        assert ws.unit_digest_json("U2").read_bytes() == raw
    assert {**saved, "updated_at": original["updated_at"]} == original
    assert not (ws.reports_dir / "digest_sources").exists()
    assert "reports/U2_DIGEST.json" in checkpoints.upstream_paths(ws, "U3")
    assert solver_input(ws, saved) == saved
    assert e.run_unit("U2",confirm_mode=mode).status == "skipped"
    assert calls == {"primary":1,PROOF:1,TASK:1,SYMBOLS:1}
    ws.unit_digest_json("U2").write_bytes(b"changed")
    assert checkpoints.output_hash(ws,"U2") != e.ledger.get("U2").output_hash


def solver_input(ws, data):
    prompt = assemble_unit_prompt(ws, unit="U3", unit_skill_text="solver", digest_summary=data)
    return json.loads(prompt.dynamic_tail.split("## Upstream Digest", 1)[1].splitlines()[2])


def test_full_decision_lists_and_discussion_keep_the_last_rejection(ws, monkeypatch):
    from core.contracts.schemas import DecisionEntry, DecisionsLedger
    from core.patch.discussion_agent import DiscussionRequest, DiscussionSubAgent

    rejected = [f"rejected-{i}" for i in range(20)]
    ledger = DecisionsLedger(entries=[DecisionEntry(id="1", unit="U2", user_raw_text="stop", rejected=rejected)])
    e = engine(ws, lambda **kw: reply(ws, PASS))
    monkeypatch.setattr(e, "_load_decisions", lambda: ledger)
    data = long_digest()
    del data["decisions_summary"]
    save_unit_digest(ws, "U2", data)
    result = e.run_unit("U2", confirm_mode="auto")
    assert result.status == "passed", result.message
    saved = load_unit_digest(ws, "U2")
    assert saved["decisions_summary"]["rejected"] == rejected
    for unit in ("U2", "U3"):
        prompt = assemble_unit_prompt(ws, unit=unit, unit_skill_text="unit", decisions=ledger)
        assert rejected[-1] in prompt.dynamic_tail
    agent = DiscussionSubAgent(ws, _profile(), "offline")
    package = agent._build_delta_state_package(DiscussionRequest(message="what was rejected?"),
                                                current_unit="U3", is_running=False, include_full_preamble=True)
    assert json.loads(package.split("## Unit Digests", 1)[1].splitlines()[2])["U2"] == saved


def test_size_only_skill_upgrade_preserves_review_fingerprint(ws):
    e = engine(ws, lambda **kw: reply(ws, PASS))
    current = e._load_skill_text("U2")
    legacy = current.replace("≤32 KiB，完整保留方法、约束、风险、决策和否决理由", "≤6 KB 交接摘要")
    assert current != legacy
    def fingerprint(skill):
        return checkpoints.input_hash(ws, "U2", e._load_decisions(), skill=skill)
    assert fingerprint(current) == fingerprint(legacy)
    assert fingerprint(current + " changed method") != fingerprint(legacy)


def test_u2_budget_includes_last_utf8_byte_and_never_drops_fields(ws):
    data = long_digest()
    data["key_metrics"] = [{"value": n, "note": "物流" * 50} for n in range(50)]
    data["custom"] = "🚚"
    size = len(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode())
    data["custom"] += "x" * (MAX_U2_DIGEST_BYTES - size)
    path = save_unit_digest(ws, "U2", data)
    raw = path.read_bytes()
    assert len(raw) == MAX_U2_DIGEST_BYTES
    assert solver_input(ws, load_unit_digest(ws, "U2")) == data
    data["custom"] += "x"
    with pytest.raises(ValueError, match="32769"):
        save_unit_digest(ws, "U2", data)
    assert path.read_bytes() == raw
    with pytest.raises(ValueError, match="32769"):
        solver_input(ws, data)
    with pytest.raises(ValueError, match="未删减"):
        build_unit_digest(unit="U2", status="passed", notes="x" * MAX_U2_DIGEST_BYTES)


def test_rejected_oversized_review_remains_intact_and_blocks_solver(ws):
    data = dict(long_digest(), details="约束" * 6000)
    raw = json.dumps(data, ensure_ascii=False).encode()
    ws.unit_digest_json("U2").write_bytes(raw)
    e = engine(ws, lambda **kw: reply(ws, PASS))
    result = e.run_unit("U2", confirm_mode="auto")
    assert result.status == "failed" and "未删减" in result.message
    assert ws.unit_digest_json("U2").read_bytes() == raw
    assert not e.ledger.get("U2").output_hash


def test_legacy_handoff_uses_only_the_verified_original(ws):
    data = long_digest()
    raw = json.dumps(data, ensure_ascii=False).encode()
    checksum = hashlib.sha256(raw).hexdigest()
    relative = f"reports/digest_sources/U2-{checksum}.json"
    archive = ws.work_dir / relative
    archive.parent.mkdir()
    archive.write_bytes(raw)
    old = dict(truncated=True, unit="U2", notes="excerpt", full_digest=relative, full_digest_sha256=checksum)
    path = ws.unit_digest_json("U2")
    path.write_text(json.dumps(old), encoding="utf8")
    before = checkpoints.output_hash(ws, "U2")
    assert solver_input(ws, load_unit_digest(ws, "U2", strict=True)) == data
    assert checkpoints.output_hash(ws, "U2") == before
    assert relative in checkpoints.upstream_paths(ws, "U3")
    archive.write_bytes(b"{}")
    assert checkpoints.output_hash(ws, "U2") != before
    with pytest.raises(ValueError, match="校验失败"):
        load_unit_digest(ws, "U2", strict=True)
    with pytest.raises(ValueError, match="不完整"):
        solver_input(ws, old)
    e = engine(ws, lambda **kw: pytest.fail("must not run U3 with missing evidence"))
    assert e.run_unit("U3", confirm_mode="auto").status == "failed"
    path.write_text(json.dumps(dict(old, full_digest="../different.json")), encoding="utf8")
    with pytest.raises(ValueError, match="路径"):
        load_unit_digest(ws, "U2", strict=True)


def test_reviewed_digest_cannot_overwrite_a_changed_file(ws):
    target = ws.unit_digest_json("U2")
    reviewed = target.read_bytes()
    target.write_bytes(b'{"new":true}')
    with pytest.raises(ValueError, match="重新核验"):
        save_unit_digest(ws, "U2", long_digest(), reviewed=reviewed)
    assert target.read_bytes() == b'{"new":true}'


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
