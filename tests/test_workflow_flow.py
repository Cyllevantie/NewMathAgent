"""Exercise real turn routing, checkpoint integrity and observable workflow state."""

import json
from pathlib import Path

import pytest

from core.contracts.schemas import ModelProfile, ProviderConfig
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths


def accepted(ws, unit, **kwargs):
    return MechanicalGateResult(unit, True, "pass", False)


def test_real_runner_starts_and_resumes_at_first_repair(tmp_path: Path):
    from test_zcode_runtime_smoke import _MockAnthropicServer, _anthropic_sse_text

    ws = WorkspacePaths(tmp_path / "flow")
    ws.ensure_dirs()
    with _MockAnthropicServer(lambda i, req: _anthropic_sse_text("done")) as mock:
        profile = ModelProfile(provider=ProviderConfig(
            id="mock-anthropic", api_type="anthropic-messages", base_url=mock.base_url,
            model_id="claude-sonnet-4-5", context_window=500_000,
        ))
        def gate(ws, unit, **kw):
            if len(mock.requests) == 1:
                return MechanicalGateResult(unit, False, "fail", False, rows=[
                    {"five_state": "fail", "name": "intake", "reason": "state the missing units"}
                ])
            return accepted(ws, unit)

        engine = OrchestratorEngine(ws, profile, "local", gate_runner=gate)
        outcome = engine.run_unit("U1", confirm_mode="auto")
        assert outcome.status == "passed", outcome.message
        assert len(mock.requests) == 2
        assert "state the missing units" in json.dumps(mock.requests[1])
        assert any(t["name"].endswith("profile_data") for t in mock.requests[0]["tools"])
        assert outcome.repair_rounds == 1


@pytest.mark.parametrize("crash", [False, True])
def test_failure_restores_original_and_records_failure(tmp_path, crash):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    original = ws.deliverable_raw_data_dir / "problem.txt"
    original.write_bytes(b"initial")

    def faulty(**kw):
        original.write_bytes(b"changed")
        if crash:
            raise RuntimeError("simulated interruption")
        return TurnResult(1, "", ws.tmp_dir, "custom", "", 0, failed=True, error_message="interrupted")

    engine = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=faulty)
    res = engine.run_unit("U1")
    assert res.status == "failed" and engine.ledger.get("U1").status == "failed"
    assert original.read_bytes() == b"initial"
    assert engine.ledger.get("U1").notes


def test_api_refuses_out_of_order_confirmation(tmp_path):
    from fastapi.testclient import TestClient
    from api.app import create_app
    from core.contracts.app_paths import AppPaths

    with TestClient(create_app(AppPaths(root=tmp_path))) as client:
        pid = client.post("/api/workspaces", data={"name": "Q", "contest":"mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        url = f"/api/workspaces/{pid}"
        for unit in ("U5", "U1"):
            assert client.post(url + "/confirm", json={"unit":unit}).status_code == 409
        assert client.get(url + "/status").json()["units"] == {}


@pytest.mark.parametrize("failure", ["U3:robustness", "U5:layout", "style_compliance", "package"])
def test_late_failure_is_terminal(tmp_path, failure):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    def execute(**kw):
        hit = failure in (kw.get("role_key"), kw.get("track_name"))
        return TurnResult(int(hit), "session", ws.tmp_dir, "custom", '{"status":"PASS"}',
                          0, failed=hit, error_message="step failed" if hit else "")

    engine = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=execute, gate_runner=accepted)
    unit = "U3" if failure.startswith("U3") else "U5"
    outcome = engine.run_unit(unit)
    expected = "unavailable" if failure == "style_compliance" else "failed"
    assert outcome.status == engine.ledger.get(unit).status == expected


def test_checkpoint_uses_raw_inputs_outputs_and_preserves_digest(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    raw = ws.deliverable_raw_data_dir / "problem.txt"
    raw.write_text("A")
    def produce(**kw):
        ws.task_contract_json.write_text('{"problem_count":2}')
        ws.unit_digest_json("U1").write_text('{"open_risks":["test"],"key_metrics":[{"value":42}]}')
        return TurnResult(0, "s", ws.tmp_dir, "custom", "done", 0)

    engine = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=produce, gate_runner=accepted)
    run = lambda: engine.run_unit("U1", confirm_mode="auto").status
    assert run() == "passed"
    assert run() == "skipped"
    raw.write_text("B")
    assert run() == "passed"
    ws.task_contract_json.rename(ws.reports_dir / "contract.bak")
    assert run() == "passed"
    assert json.loads(ws.unit_digest_json("U1").read_text())["open_risks"] == ["test"]
    assert "model:q2" in engine.dep_graph.load().nodes


@pytest.mark.parametrize("repeat", [False, True])
def test_rapid_refill_restarts_once_with_context(tmp_path, repeat):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    seen = []

    def execute(**kw):
        seen.append(kw)
        refill = repeat or len(seen) == 1
        return TurnResult(int(refill), f"s{len(seen)}", ws.tmp_dir, "custom", "", 0.1,
                          failed=refill, rapid_refill=refill)

    e = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=execute, gate_runner=accepted)
    outcome = e.run_unit("U2", confirm_mode="auto", skip_ai_judges=True,
                         task_instruction="vary cost Q2", focus_scope=["reports/models/q2.md"])
    assert len(seen) == 2
    assert seen[-1]["resume_session_id"] == ""
    assert "# HANDOFF_PACKET" in seen[-1]["prompt"] and "vary cost Q2" in seen[-1]["prompt"]
    assert "reports/models/q2.md" in seen[-1]["prompt"]
    assert outcome.status == ("failed" if repeat else "passed")


def test_cli_chat_completions_cache_usage(tmp_path):
    from test_zcode_runtime_smoke import _MockAnthropicServer
    from core.context.telemetry import TelemetryStore
    from core.runner.profile_router import resolve_unit_route
    from core.runner.zcode_runner import ZCodeRunner

    def reply(index, request):
        usage = {"prompt_tokens": 100, "completion_tokens": 2, "total_tokens": 102}
        if index:
            usage.update(prompt_cache_hit_tokens=60, prompt_cache_miss_tokens=40)
        data = [
            {"choices": [{"index": 0, "delta": {"role": "assistant", "content": "ok"}, "finish_reason": None}]},
            {"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}], "usage": usage},
        ]
        return ("".join("data: " + json.dumps(dict(
            d, id="chatcmpl-1", object="chat.completion.chunk", model=request["model"], created=1700000000,
        )) + "\n\n" for d in data) + "data: [DONE]\n\n").encode()

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    store = TelemetryStore(ws.telemetry_steps_jsonl, "test")
    with _MockAnthropicServer(reply) as server:
        p = ModelProfile(provider=ProviderConfig(
            id="local", api_type="openai-chat-completions", base_url=server.base_url, model_id="deepseek-flash",
        ))
        p.proxy.mode = "direct"
        runner = ZCodeRunner(env={})
        route = resolve_unit_route(p, "U1", engine_mode=runner.engine_mode)
        for _ in range(2):
            result = runner.run_turn(prompt="reply ok", work_dir=ws.work_dir, route=route, api_key="local",
                                     proxy=p.proxy, timeout_s=30, on_event=store.make_stream_callback(unit="U1"))
            assert not result.failed and result.response_text.strip() == "ok", result.error_message
        assert server.requests[0]["model"] == "deepseek-flash"
    steps = store.read_all()
    assert steps[0].cache_hit_rate is None
    assert steps[1].cache_read_tokens == 60
    assert steps[1].cache_hit_rate == 0.6


def test_cli_can_invoke_unit_modules_from_work_dir(tmp_path, monkeypatch):
    from test_zcode_runtime_smoke import _MockAnthropicServer, _anthropic_sse_text, _anthropic_sse_tool_use
    from core.runner.profile_router import resolve_unit_route
    from core.runner.zcode_runner import ZCodeRunner

    def respond(index, request):
        if not index:
            return _anthropic_sse_tool_use("toolu_test", "Bash", {
                "command": "python -B -m lib.validators.check_robustness_handoff --help",
                "description": "Read available options for signing results",
            }, input_tokens=200)
        return _anthropic_sse_text("done")

    monkeypatch.delenv("PYTHONPATH", raising=False)
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    with _MockAnthropicServer(respond) as mock:
        profile = ModelProfile(provider=ProviderConfig(
            id="offline", api_type="anthropic-messages", base_url=mock.base_url,
            model_id="claude-sonnet-4-5",
        ))
        profile.proxy.mode = "direct"
        runner = ZCodeRunner(env={})
        route = resolve_unit_route(profile, "U3", engine_mode=runner.engine_mode)
        result = runner.run_turn(prompt="read module options", work_dir=ws.work_dir, route=route,
                                 api_key="local", proxy=profile.proxy, timeout_s=40)
        assert not result.failed, result.error_message
        reply = json.dumps(mock.requests[-1]["messages"][-1])
        assert "--write" in reply, reply[:450]


@pytest.mark.parametrize("unit,role", [("U3", "U3:robustness"), ("U5", "U5:layout")])
def test_rerun_needs_new_post_review_artifact(tmp_path, unit, role):
    from test_orchestrator_engine import seed_layout

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    if unit == "U5":
        seed_layout(ws)
    else:
        ws.data_freeze_json.write_text("{}")
    observed = []

    def execute(**kw):
        observed.append(kw["role_key"])
        return TurnResult(0, "s", ws.tmp_dir, "custom", '{"status":"PASS"}', 0)

    engine = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=execute, gate_runner=accepted)
    outcome = engine.run_unit(unit, confirm_mode="auto", force=True)
    assert role in observed
    assert outcome.status == "failed" and "未更新" in outcome.message


def test_manual_confirm_rechecks_instruction_and_raw_input(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    raw = ws.deliverable_raw_data_dir / "input"
    raw.write_text("A")

    def execute(**kw):
        ws.task_contract_json.write_text('{"problem_count":1}')
        return TurnResult(0, "s", ws.tmp_dir, "custom", "", 0)

    engine = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=execute, gate_runner=accepted)
    assert engine.run_unit("U1", task_instruction="first instruction").status == "paused_confirm"
    assert engine.confirm_unit("U1")["approved"]
    assert engine.run_unit("U1", task_instruction="another instruction").status == "paused_confirm"
    raw.write_text("B")
    with pytest.raises(ValueError):
        engine.confirm_unit("U1")


def test_interrupted_judge_cannot_modify_reviewed_subject(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    code = ws.code_dir / "problem_1.py"
    added = ws.code_dir / "judge.py"

    def execute(**kwargs):
        if kwargs["read_only"]:
            code.write_text("modified")
            added.write_text("extra")
            raise RuntimeError("interrupted review")
        code.write_text("original")
        return TurnResult(0, "s", ws.tmp_dir, "custom", "", 0)

    engine = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=execute, gate_runner=accepted)
    outcome = engine.run_unit("U3", confirm_mode="auto")
    assert outcome.status in {"failed", "unavailable"}
    assert code.read_text() == "original" and not added.exists()


@pytest.mark.parametrize("busy", [1, 10])
def test_report_replacement_when_file_is_busy(tmp_path, monkeypatch, busy):
    from lib.visualization.evidence import write_json

    path = tmp_path / "report.json"
    write_json(path, {"score": 41})
    replace = Path.replace
    calls = 0

    def locked(source, dest):
        nonlocal calls
        calls += 1
        if calls <= busy:
            error = PermissionError("busy")
            error.winerror = 5
            raise error
        return replace(source, dest)

    monkeypatch.setattr(Path, "replace", locked)
    if busy == 1:
        write_json(path, {"score": 42})
        assert json.loads(path.read_text()) == {"score": 42}
    else:
        with pytest.raises(PermissionError):
            write_json(path, {"score": 42})
        assert json.loads(path.read_text()) == {"score": 41}
    assert not list(tmp_path.glob("*.tmp"))


def test_ledger_survives_brief_lock_after_confirmation(tmp_path, monkeypatch):
    import os
    from core.orchestrator.ledger import UnitLedger

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    ledger = UnitLedger(ws)
    ledger.update("U1", status="passed", confirm_approved=True)
    replace = os.replace
    attempts = []

    def busy(src, dest, **kwargs):
        attempts.append(dest)
        if len(attempts) == 1:
            error = PermissionError("busy")
            error.winerror = 5
            raise error
        return replace(src, dest, **kwargs)

    monkeypatch.setattr(os, "replace", busy)
    ledger.update("U2", status="running")
    assert len(attempts) == 2
    assert ledger.get("U1").confirm_approved and ledger.get("U2").status == "running"
