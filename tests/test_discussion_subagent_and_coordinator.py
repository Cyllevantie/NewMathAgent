"""Tests for front-desk fork discussion sub-agent, RunCoordinator, countdowns, and cancellable ops."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.services.provider_credentials import save_provider_credential
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import DecisionEntry, ModelProfile, ProviderConfig
from core.orchestrator.dep_graph import DepGraphManager, default_problem_dep_graph
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.session_registry import SessionRegistry
from core.patch.discussion_agent import DiscussionRequest, DiscussionSubAgent
from core.runner.keepalive import consume_mailbox
from core.runner.profile_router import save_model_profile
from core.runner.task_registry import is_pid_alive
from core.runner.zcode_runner import READ_ONLY_DISCUSSION_DISALLOWED_TOOLS, TurnResult
from core.workspace.paths import WorkspacePaths
from core.workspace.store import WorkspaceStore


def _setup_app_paths(tmp_path: Path) -> AppPaths:
    repo = AppPaths.default()
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    if repo.model_profile_example_file.is_file():
        shutil.copy2(repo.model_profile_example_file, paths.model_profile_example_file)
    if repo.builtin_provider_config.is_file():
        paths.builtin_provider_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.builtin_provider_config, paths.builtin_provider_config)
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com",
            model_id="claude-sonnet-5",
        ),
        chat_subagent_effort="medium",
    )
    save_model_profile(profile, paths)
    save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "sk-test-bound-key")
    return paths


def _seed_home(home: Path, marker: str) -> Path:
    (home / ".zcode" / "sessions").mkdir(parents=True, exist_ok=True)
    (home / ".zcode" / "sessions" / "marker.txt").write_text(marker, encoding="utf-8")
    return home


def _wait_until(predicate, timeout_s: float = 4.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.03)
    return bool(predicate())


def test_discussion_fork_fallback_chain_readonly_tools_and_epoch_reuse(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_fork")
    ws.ensure_dirs()
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com",
            model_id="claude-sonnet-5",
        ),
        chat_subagent_model="deepseek-v4-flash",
        chat_subagent_effort="low",
    )
    sessions = SessionRegistry(ws)
    ledger = UnitLedger(ws)

    # 1. Idle U1 -> forks idle current unit snapshot and keeps read-only tool allowlist.
    u1_home = _seed_home(ws.zcode_home_dir / "u1_home", "u1-snapshot")
    sessions.upsert(agent_id="u1_primary", session_id="sess_u1", unit="U1", status="completed", home_dir=u1_home)
    ledger.update("U1", status="paused_confirm")

    calls: list[dict[str, Any]] = []

    def fake_exec(**kw: Any) -> TurnResult:
        calls.append(kw)
        return TurnResult(
            exit_code=0,
            session_id=kw["resume_session_id"] or "sess_fresh",
            home_dir=kw["home_dir"],
            engine_mode="custom",
            response_text="这是基于 U1 快照的回答。",
            elapsed_s=0.05,
            context_used=12_000,
        )

    sub = DiscussionSubAgent(ws, profile, "k", turn_executor=fake_exec)
    r1 = sub.chat(DiscussionRequest(message="为什么题目分成三问？"))
    assert r1.ok is True
    assert r1.base_source == "idle_current"
    assert r1.base_unit == "U1"
    assert r1.reused_epoch is False
    assert r1.model_id == "deepseek-v4-flash"
    assert r1.effort == "low"
    assert (calls[0]["home_dir"] / ".zcode" / "sessions" / "marker.txt").read_text(encoding="utf-8") == "u1-snapshot"
    assert "Write" in calls[0]["disallowed_tools"]
    assert "Bash" in calls[0]["disallowed_tools"]
    assert "Read" not in calls[0]["disallowed_tools"]
    assert "Grep" not in calls[0]["disallowed_tools"]
    assert calls[0]["disallowed_tools"] == READ_ONLY_DISCUSSION_DISALLOWED_TOOLS

    # 2. Second turn on the same model reuses the same epoch via --resume with effort override.
    r2 = sub.chat(DiscussionRequest(message="展开说明第二问约束", effort_override="high"))
    assert r2.ok is True
    assert r2.reused_epoch is True
    assert r2.epoch_id == r1.epoch_id
    assert r2.model_id == "deepseek-v4-flash"
    assert r2.effort == "high"
    assert calls[1]["resume_session_id"] == "sess_u1"

    # 2b. Switching to a different model_override starts a fresh isolated epoch rather than cross-model --resume.
    r2b = sub.chat(DiscussionRequest(message="换用主模型复核第二问约束", model_override="claude-sonnet-5", effort_override="high"))
    assert r2b.ok is True
    assert r2b.reused_epoch is False
    assert r2b.epoch_id != r1.epoch_id
    assert r2b.model_id == "claude-sonnet-5"
    assert r2b.effort == "high"

    # Active-Discussion Lock prevents premature eviction on background stage advance.
    assert sub.has_active_discussion_lock() is True
    assert sub.maybe_recycle_on_stage_advance("U2") is False

    # Manual recycle cleans temp cloned home dir, records chat_memory.md, and preserves chat_history.jsonl.
    cloned_home = Path(sub.load_epoch().home_dir)  # type: ignore[union-attr]
    assert cloned_home.is_dir()
    assert sub.recycle_epoch(reason="manual_reset") is True
    assert not cloned_home.exists()
    assert sub.load_epoch() is None
    assert "chat_memory" or WorkspaceStore(ws).read_chat_memory()
    assert f"Epoch `{r2b.epoch_id}`" in WorkspaceStore(ws).read_chat_memory()
    assert len(WorkspaceStore(ws).read_chat_history()) == 6

    # 3. U2 running WITH a Turn checkpoint -> clones Turn checkpoint.
    u2_ckpt_src = _seed_home(ws.zcode_home_dir / "u2_src", "u2-turn-1")
    sessions.record_turn_checkpoint(unit="U2", agent_id="u2_primary", session_id="sess_u2_t1", source_home_dir=u2_ckpt_src)
    ledger.update("U1", status="passed")
    ledger.update("U2", status="running")
    r3 = sub.chat(DiscussionRequest(message="当前建模方向我想换鲁棒优化"))
    assert r3.base_source == "turn_checkpoint"
    assert r3.base_unit == "U2"
    assert (calls[3]["home_dir"] / ".zcode" / "sessions" / "marker.txt").read_text(encoding="utf-8") == "u2-turn-1"
    sub.recycle_epoch(reason="test_cleanup")

    # 4. U3 running WITHOUT Turn checkpoint -> falls back to previous completed unit (U1).
    ledger.update("U2", status="passed")
    ledger.update("U3", status="running")
    r4 = sub.chat(DiscussionRequest(message="求解器会不会超时？"))
    assert r4.base_source == "previous_unit"
    assert r4.base_unit == "U1"
    assert "Live Main-Pipeline Snapshot" in calls[3]["prompt"]


def test_fastapi_chat_commit_mailbox_countdown_and_operation_cancel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_app_paths(tmp_path)
    app = create_app(paths)
    app.state.run_coordinator.confirm_timeout_s = 0.25

    import api.services.workflow_hooks as wh

    # Fake DiscussionSubAgent that returns a structured confirm_proposal envelope.
    orig_sub_cls = wh.DiscussionSubAgent

    class _FakeSubAgent(orig_sub_cls):
        def __init__(self, ws, profile, api_key, **kwargs):
            def _exec(**kw):
                payload = {
                    "action": "confirm_proposal",
                    "reply": "建议把目标函数切换为两阶段鲁棒模型，涉及 Q2 建模与求解。",
                    "summary": "切换 Q2 为两阶段鲁棒优化",
                    "target_unit": "U2",
                    "target_nodes": ["model:q2"],
                    "execution_mode": "running_mailbox",
                    "instruction": "不要用确定性线性模型，改用两阶段鲁棒优化",
                    "accepted": ["采用两阶段鲁棒优化"],
                    "rejected": ["不要用确定性线性模型"],
                }
                return TurnResult(0, "sess_disc_1", kw["home_dir"], "custom", json.dumps(payload, ensure_ascii=False), 0.05)

            super().__init__(ws, profile, api_key, turn_executor=_exec, **kwargs)

    monkeypatch.setattr(wh, "DiscussionSubAgent", _FakeSubAgent)

    auto_confirmed = threading.Event()
    orig_confirm = app.state.workflow_service.confirm_unit

    def _spy_confirm(pid: str, payload: dict[str, Any]) -> dict[str, Any]:
        auto_confirmed.set()
        return {"accepted": True, "unit": payload.get("unit"), "approved": True, "status": "passed"}

    monkeypatch.setattr(app.state.workflow_service, "confirm_unit", _spy_confirm)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Arch Demo", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        DepGraphManager(ws).save(default_problem_dep_graph(2))
        UnitLedger(ws).update("U1", status="paused_confirm")

        # Start countdown (0.25s) and immediately pause it via /chat.
        app.state.run_coordinator.start_confirm_countdown(
            pid, "U1", on_expire=app.state.workflow_service._auto_confirm_after_timeout
        )
        r_chat = client.post(
            f"/api/workspaces/{pid}/chat",
            json={
                "message": "我想把第二问改成鲁棒优化，稳妥吗？",
                "quotes": [{"file_path": "work/reports/models/q2.md", "start_line": 1, "end_line": 5, "excerpt": "min c^T x"}],
            },
        )
        assert r_chat.status_code == 200
        body = r_chat.json()
        assert body["accepted"] is True
        assert body["action"] == "confirm_proposal"
        assert body["proposal"]["target_unit"] == "U2"
        assert body["countdown"]["state"] == "paused"

        # Wait longer than the original 0.25s timeout -> must NOT auto-confirm while paused!
        time.sleep(0.35)
        assert auto_confirmed.is_set() is False

        # History endpoint exposes permanent chat log + pending proposal.
        r_hist = client.get(f"/api/workspaces/{pid}/chat/history")
        assert r_hist.status_code == 200
        assert len(r_hist.json()["history"]) == 2
        assert r_hist.json()["pending_proposal"]["proposal_id"] == body["proposal"]["proposal_id"]

        # Dismissing resumes the countdown and triggers auto-confirm cleanly.
        r_dismiss = client.post(
            f"/api/workspaces/{pid}/chat/commit",
            json={"proposal_id": body["proposal"]["proposal_id"], "approved": False},
        )
        assert r_dismiss.status_code == 200
        assert r_dismiss.json()["dismissed"] is True
        assert auto_confirmed.wait(timeout=2.0)

        # Restore real confirm_unit and test mid-run mailbox commit without killing active task.
        monkeypatch.setattr(app.state.workflow_service, "confirm_unit", orig_confirm)
        r_chat2 = client.post(f"/api/workspaces/{pid}/chat", json={"message": "现在立刻切换鲁棒优化"})
        prop_id2 = r_chat2.json()["proposal"]["proposal_id"]

        # Simulate active exclusive run so running_mailbox tier is selected.
        op_sim = app.state.run_coordinator.begin_operation(pid, "simulated_run", exclusive=True, emit_sse=False)
        try:
            r_commit = client.post(
                f"/api/workspaces/{pid}/chat/commit",
                json={"proposal_id": prop_id2, "approved": True, "execution_mode": "running_mailbox"},
            )
            assert r_commit.status_code == 200
            cbody = r_commit.json()
            assert cbody["committed"] is True
            assert cbody["epoch_recycled"] is True
            assert cbody["execution"]["mode"] == "running_mailbox"
            msgs = consume_mailbox(ws.mailbox_dir, "u2_primary")
            assert len(msgs) == 1
            assert msgs[0]["kind"] == "user_intervention"
        finally:
            app.state.run_coordinator.end_operation(op_sim, ok=True, emit_sse=False)

        # Cancellable long-running operation terminates child PID cleanly via /operations/{op_id}/cancel.
        proc = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        op_live = app.state.run_coordinator.begin_operation(pid, "figure_redo", exclusive=False)
        op_live.register_pid(proc.pid)
        try:
            assert is_pid_alive(proc.pid)
            r_op_cancel = client.post(f"/api/workspaces/{pid}/operations/{op_live.op_id}/cancel")
            assert r_op_cancel.status_code == 200
            assert r_op_cancel.json()["cancelled"] is True
            assert op_live.cancel_event.is_set()
            assert _wait_until(lambda: not is_pid_alive(proc.pid), timeout_s=4.0)
            proc.wait(timeout=4)
        finally:
            if is_pid_alive(proc.pid):
                proc.kill()
            app.state.run_coordinator.end_operation(op_live, ok=False, cancelled=True)


def test_engine_abort_and_restart_unit(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_abort_restart")
    ws.ensure_dirs()
    events: list[tuple[str, dict[str, Any]]] = []
    run_count = {"n": 0}

    def _fake_turn(**kw: Any) -> TurnResult:
        run_count["n"] += 1
        (ws.reports_dir / "MODEL_DESIGN.md").write_text(f"# Run {run_count['n']}\n", encoding="utf-8")
        return TurnResult(0, f"sess_u2_{run_count['n']}", ws.zcode_home_dir / f"h_{run_count['n']}", "custom", "ok", 0.02)

    engine = OrchestratorEngine(
        ws,
        ModelProfile(),
        "",
        project_id="ws_abort_restart",
        turn_executor=_fake_turn,
        gate_runner=lambda w, u, **kw: MechanicalGateResult(u, True, "pass", False),
        event_publisher=lambda pid, ev, data: events.append((ev, data)),
    )
    decision = DecisionEntry(
        id="dec_redirect_u2",
        unit="U2",
        user_raw_text="放弃遗传算法，改用 MILP 精确求解",
        accepted=["改用 MILP 精确求解"],
        rejected=["放弃遗传算法"],
    )
    res = engine.abort_and_restart_unit("U2", decision_entry=decision, confirm_mode="auto", skip_ai_judges=True)
    assert res.status == "passed"
    assert run_count["n"] == 1
    assert any(ev == "unit_restarted" and data.get("decision_id") == "dec_redirect_u2" for ev, data in events)
    assert any(e.id == "dec_redirect_u2" for e in WorkspaceStore(ws).load_decisions().entries)


def test_discussion_provenance_reset_countdown_endpoints_and_direct_patch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_app_paths(tmp_path)
    app = create_app(paths)
    app.state.run_coordinator.confirm_timeout_s = 30.0

    import api.services.workflow_hooks as wh

    orig_sub_cls = wh.DiscussionSubAgent

    class _DirectPatchSubAgent(orig_sub_cls):
        def __init__(self, ws, profile, api_key, **kwargs):
            def _exec(**kw):
                payload = {
                    "action": "direct_local_patch",
                    "reply": "已定位 STEP 02 区域并准备局部重绘配色。",
                    "target_unit": "U4",
                    "fig_id": "missing_fig",
                    "palette": "blue",
                    "instruction": "将 STEP 02 配色改为深蓝",
                }
                return TurnResult(0, "sess_dp_1", kw["home_dir"], "custom", json.dumps(payload, ensure_ascii=False), 0.04)

            super().__init__(ws, profile, api_key, turn_executor=_exec, **kwargs)

    monkeypatch.setattr(wh, "DiscussionSubAgent", _DirectPatchSubAgent)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Prov Demo", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        app.state.run_coordinator.start_confirm_countdown(
            pid, "U1", on_expire=lambda _p, _u: None
        )

        # Manual pause and resume countdown endpoints.
        r_pause = client.post(f"/api/workspaces/{pid}/confirm-countdown/pause")
        assert r_pause.status_code == 200
        assert r_pause.json()["countdown"]["state"] == "paused"

        r_resume = client.post(f"/api/workspaces/{pid}/confirm-countdown/resume")
        assert r_resume.status_code == 200
        assert r_resume.json()["countdown"]["state"] == "running"

        # Structured provenance (quote loc/note + region_label) round-trips through /chat and /chat/history.
        r_chat = client.post(
            f"/api/workspaces/{pid}/chat",
            json={
                "message": "调整该区域配色",
                "quotes": [
                    {
                        "file_path": "02_model.md",
                        "start_line": 10,
                        "end_line": 14,
                        "excerpt": "min f(x)",
                        "loc": "第 10–14 行",
                        "note": "核对符号",
                    }
                ],
                "regions": [
                    {
                        "fig_id": "fig2",
                        "file_path": "figures/fig2.png",
                        "x": 12.5,
                        "y": 22.0,
                        "width": 30.0,
                        "height": 18.0,
                        "note": "改深蓝",
                        "region_label": "STEP 02",
                    }
                ],
            },
        )
        assert r_chat.status_code == 200
        cbody = r_chat.json()
        assert cbody["accepted"] is True
        assert cbody["action"] == "direct_local_patch"
        assert cbody["direct_patch_execution"]["dispatched"] is False
        assert cbody["direct_patch_execution"]["reason"] == "figure_not_found"

        hist = client.get(f"/api/workspaces/{pid}/chat/history").json()
        user_entry = hist["history"][0]
        assert user_entry["quotes"][0]["loc"] == "第 10–14 行"
        assert user_entry["quotes"][0]["note"] == "核对符号"
        assert user_entry["regions"][0]["region_label"] == "STEP 02"

        # Reset epoch archives summary and clears active epoch without deleting history.
        r_reset = client.post(f"/api/workspaces/{pid}/chat/reset")
        assert r_reset.status_code == 200
        assert r_reset.json()["recycled"] is True

        hist_after = client.get(f"/api/workspaces/{pid}/chat/history").json()
        assert hist_after["epoch"] is None
        assert len(hist_after["history"]) == 2
        assert "Epoch `" in hist_after["memory"]
