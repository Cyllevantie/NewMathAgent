"""Tests for persistent workspace run locks, workflow cancellation, and lifespan shutdown."""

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
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.run_lock import WorkspaceBusyError, WorkspaceRunLock, inspect_run_lock
from core.runner.profile_router import resolve_unit_route, save_model_profile
from core.runner.task_registry import is_pid_alive
from core.runner.zcode_runner import TurnResult, ZCodeRunner
from core.workspace.paths import WorkspacePaths


def _app_paths(tmp_path: Path) -> AppPaths:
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
        )
    )
    save_model_profile(profile, paths)
    save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "sk-test-bound-key")
    return paths


def _spawn_sleeper() -> subprocess.Popen[Any]:
    node_bin = shutil.which("node.exe") or shutil.which("node")
    cmd = [node_bin, "-e", "setInterval(() => {}, 1000)"] if node_bin else [sys.executable, "-c", "import time; time.sleep(60)"]
    kwargs: dict[str, Any] = {
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "stdin": subprocess.DEVNULL,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen(cmd, **kwargs)


def _wait_until(predicate, timeout_s: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return bool(predicate())


def test_engine_concurrency_guard_rejects_duplicate_lock_and_running_ledger(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_guard")
    ws.ensure_dirs()
    lock = WorkspaceRunLock(ws, unit="U1")
    lock.acquire()
    try:
        engine = OrchestratorEngine(
            ws,
            ModelProfile(),
            "",
            turn_executor=lambda **kw: TurnResult(0, "s1", ws.tmp_dir, "custom", "ok", 0.01),
            gate_runner=lambda w, u, **kw: MechanicalGateResult(u, True, "pass", False),
        )
        with pytest.raises(WorkspaceBusyError):
            engine.run_pipeline(start_unit="U1", confirm_mode="auto")
    finally:
        lock.release()

    # Even without a lock file, a running unit in ledger blocks a new pipeline run.
    UnitLedger(ws).update("U2", status="running")
    engine2 = OrchestratorEngine(
        ws,
        ModelProfile(),
        "",
        turn_executor=lambda **kw: TurnResult(0, "s1", ws.tmp_dir, "custom", "ok", 0.01),
        gate_runner=lambda w, u, **kw: MechanicalGateResult(u, True, "pass", False),
    )
    with pytest.raises(WorkspaceBusyError) as exc_info:
        engine2.run_pipeline(start_unit="U1", confirm_mode="auto")
    assert exc_info.value.stale is True
    assert not ws.run_lock_file.exists()


def test_cancel_terminates_live_subprocess_marks_ledger_and_is_idempotent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    paths = _app_paths(tmp_path)
    app = create_app(paths)
    started = threading.Event()
    holder: dict[str, Any] = {}
    published: list[tuple[str, dict[str, Any]]] = []
    orig_publish = app.state.sse_hub.publish

    def record_publish(pid: str, event_type: str, payload: dict[str, Any]) -> None:
        published.append((event_type, payload))
        orig_publish(pid, event_type, payload)

    monkeypatch.setattr(app.state.sse_hub, "publish", record_publish)

    import api.services.workflow_hooks as wh

    orig_cls = wh.OrchestratorEngine

    class _BlockingEngine(orig_cls):
        def run_pipeline(self, **kwargs):
            proc = _spawn_sleeper()
            holder["proc"] = proc
            self._register_child_pid(proc.pid)
            self.ledger.update("U1", status="running")
            started.set()
            try:
                while not self.is_cancelled() and proc.poll() is None:
                    time.sleep(0.05)
                if self.is_cancelled():
                    self.ledger.update("U1", status="cancelled", notes="任务已取消")
                    return []
                return []
            finally:
                self._unregister_child_pid(proc.pid)

    monkeypatch.setattr(wh, "OrchestratorEngine", _BlockingEngine)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Cancel Demo", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)

        r_run = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
        assert r_run.status_code == 200 and r_run.json()["accepted"] is True
        assert started.wait(timeout=5.0)
        child_proc: subprocess.Popen[Any] = holder["proc"]
        assert is_pid_alive(child_proc.pid)
        assert ws.run_lock_file.is_file()

        # Concurrent run must be rejected with 409.
        r_dup = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
        assert r_dup.status_code == 409

        stale = client.post(f"/api/workspaces/{pid}/cancel", params={"run_id": "previous"})
        assert stale.status_code == 409
        assert is_pid_alive(child_proc.pid) and UnitLedger(ws).get("U1").status == "running"

        # Cancel terminates the child process tree within 5s and marks unit cancelled.
        t0 = time.monotonic()
        r_cancel = client.post(f"/api/workspaces/{pid}/cancel", params={"run_id": r_run.json()["run_id"]})
        assert r_cancel.status_code == 200
        body = r_cancel.json()
        assert body["accepted"] is True and body["cancelled"] is True
        assert "U1" in body["cancelled_units"]
        assert _wait_until(lambda: not is_pid_alive(child_proc.pid), timeout_s=5.0)
        assert (time.monotonic() - t0) < 5.0
        child_proc.wait(timeout=5)

        assert _wait_until(lambda: not ws.run_lock_file.exists(), timeout_s=3.0)
        assert UnitLedger(ws).get("U1").status == "cancelled"
        assert any(ev == "workflow_done" and data.get("cancelled") is True for ev, data in published)

        # Second cancel call is idempotent.
        r_again = client.post(f"/api/workspaces/{pid}/cancel")
        assert r_again.status_code == 200
        assert r_again.json()["already_stopped"] is True
        assert r_again.json()["cancelled"] is False


def test_cancel_blocks_restart_until_cleanup_finishes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pause cancellation after the run lock disappears and try to start the next run."""
    import api.services.workflow_hooks as wh

    app = create_app(_app_paths(tmp_path))
    started, cleaning, release = threading.Event(), threading.Event(), threading.Event()

    class BlockingEngine(wh.OrchestratorEngine):
        def run_pipeline(self, **kwargs):
            started.set()
            self.cancel_event.wait(8)
            return []

    monkeypatch.setattr(wh, "OrchestratorEngine", BlockingEngine)
    coordinator = app.state.run_coordinator
    terminate = coordinator.terminate_active_run

    def terminate_then_wait(active):
        result = terminate(active)
        active.thread.join(timeout=3)
        cleaning.set()
        release.wait(8)
        return result

    monkeypatch.setattr(coordinator, "terminate_active_run", terminate_then_wait)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "race", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        url = f"/api/workspaces/{pid}"
        assert client.post(url + "/run", json={"start_unit": "U1"}).status_code == 200
        assert started.wait(5)
        responses = []
        request = threading.Thread(target=lambda: responses.append(client.post(url + "/cancel")))
        request.start()
        try:
            assert cleaning.wait(5)
            assert coordinator.in_process_active_run(pid) is None
            assert not app.state.workspace_manager.workspace_paths(pid).run_lock_file.exists()
            assert client.post(url + "/run", json={"start_unit": "U2"}).status_code == 409
        finally:
            release.set()
            request.join(5)
        assert responses[0].status_code == 200
        assert not coordinator.is_workspace_running(pid)


def test_crashed_server_restart_blocks_run_with_409_until_cancelled(tmp_path: Path) -> None:
    paths = _app_paths(tmp_path)
    app1 = create_app(paths)
    with TestClient(app1) as client1:
        pid = client1.post("/api/workspaces", data={"name": "Crash Recovery", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app1.state.workspace_manager.workspace_paths(pid)

    # Simulate an exited server process leaving .run.lock + surviving orphan child + running ledger.
    dead_proc = subprocess.Popen([sys.executable, "-c", "pass"])
    dead_proc.wait(timeout=5)
    orphan = _spawn_sleeper()
    try:
        ws.run_lock_file.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "run_id": "run_crashed_01",
                    "pid": dead_proc.pid,
                    "started_at": "2026-12-13T00:00:00+00:00",
                    "updated_at": "2026-12-13T00:00:01+00:00",
                    "unit": "U2",
                    "child_pids": [orphan.pid],
                }
            ),
            encoding="utf-8",
        )
        UnitLedger(ws).update("U2", status="running")

        # Fresh app instance simulates uvicorn restart with empty in-memory active_runs.
        app2 = create_app(paths)
        with TestClient(app2) as client2:
            status = client2.get(f"/api/workspaces/{pid}/status").json()
            assert status["running"] is False
            assert status["unreconciled_run"] is True

            r_run = client2.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
            assert r_run.status_code == 409
            assert "未正常收尾" in r_run.json()["detail"]

            r_cancel = client2.post(f"/api/workspaces/{pid}/cancel")
            assert r_cancel.status_code == 200
            assert r_cancel.json()["recovered_stale"] is True
            assert orphan.pid in r_cancel.json()["killed_pids"]
            assert _wait_until(lambda: not is_pid_alive(orphan.pid), timeout_s=5.0)
            assert not ws.run_lock_file.exists()
            assert UnitLedger(ws).get("U2").status == "cancelled"
    finally:
        if is_pid_alive(orphan.pid):
            orphan.kill()
        orphan.wait(timeout=5)


def test_lifespan_shutdown_terminates_active_child_processes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    paths = _app_paths(tmp_path)
    app = create_app(paths)
    started = threading.Event()
    holder: dict[str, Any] = {}

    import api.services.workflow_hooks as wh

    orig_cls = wh.OrchestratorEngine

    class _ShutdownEngine(orig_cls):
        def run_pipeline(self, **kwargs):
            proc = _spawn_sleeper()
            holder["proc"] = proc
            self._register_child_pid(proc.pid)
            self.ledger.update("U1", status="running")
            started.set()
            try:
                while not self.is_cancelled() and proc.poll() is None:
                    time.sleep(0.05)
                return []
            finally:
                self._unregister_child_pid(proc.pid)

    monkeypatch.setattr(wh, "OrchestratorEngine", _ShutdownEngine)

    ws_ref: dict[str, WorkspacePaths] = {}
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Lifespan Demo", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws_ref["ws"] = app.state.workspace_manager.workspace_paths(pid)
        r = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
        assert r.status_code == 200
        assert started.wait(timeout=5.0)
        assert is_pid_alive(holder["proc"].pid)

    # Exiting the TestClient context triggers FastAPI lifespan shutdown.
    child_proc: subprocess.Popen[Any] = holder["proc"]
    assert _wait_until(lambda: not is_pid_alive(child_proc.pid), timeout_s=5.0)
    child_proc.wait(timeout=5)
    assert not inspect_run_lock(ws_ref["ws"]).locked
    assert UnitLedger(ws_ref["ws"]).get("U1").status == "cancelled"


def test_zcode_runner_cancel_event_kills_node_subprocess(tmp_path: Path) -> None:
    node_bin = shutil.which("node.exe") or shutil.which("node")
    if not node_bin:
        pytest.skip("node not installed")
    script = tmp_path / "hang_cli.cjs"
    script.write_text("setInterval(() => {}, 1000);\n", encoding="utf-8")

    ws = WorkspacePaths(tmp_path / "ws_node")
    ws.ensure_dirs()
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com",
            model_id="claude-sonnet-5",
        )
    )
    runner = ZCodeRunner(env={"WEBDRIVER_ZCODE": str(script)})
    route = resolve_unit_route(profile, "U1", engine_mode=runner.engine_mode)
    cancel_evt = threading.Event()
    started_pids: list[int] = []
    exited_pids: list[int] = []
    pid_ready = threading.Event()

    def _on_start(pid: int) -> None:
        started_pids.append(pid)
        pid_ready.set()

    def _trigger_cancel() -> None:
        if pid_ready.wait(timeout=5.0):
            time.sleep(0.15)
            cancel_evt.set()

    t = threading.Thread(target=_trigger_cancel, daemon=True)
    t.start()
    t0 = time.monotonic()
    res = runner.run_turn(
        prompt="hello",
        work_dir=ws.work_dir,
        route=route,
        api_key="test-key",
        timeout_s=30.0,
        cancel_event=cancel_evt,
        on_process_start=_on_start,
        on_process_exit=exited_pids.append,
    )
    elapsed = time.monotonic() - t0
    t.join(timeout=2)
    assert res.cancelled is True and res.failed is True
    assert elapsed < 5.0
    assert started_pids and exited_pids == started_pids
    assert _wait_until(lambda: not is_pid_alive(started_pids[0]), timeout_s=3.0)


def test_judge_cancellation_does_not_persist_unavailable_verdict(tmp_path: Path) -> None:
    import os

    from core.orchestrator.gates import IndependentJudgeRunner
    from core.orchestrator.lifecycle import UnitCancelledError

    assert is_pid_alive(os.getpid()) is True
    assert is_pid_alive(0) is False

    ws = WorkspacePaths(tmp_path / "ws_judge_cancel")
    ws.ensure_dirs()
    cancel_evt = threading.Event()

    def _cancelled_turn(**kw):
        cancel_evt.set()
        return TurnResult(-1, "", ws.tmp_dir, "custom", "", 0.01, cancelled=True, failed=True, error_message="cancelled")

    runner = IndependentJudgeRunner(
        ws,
        ModelProfile(),
        "",
        turn_executor=_cancelled_turn,
        cancel_event=cancel_evt,
    )
    with pytest.raises(UnitCancelledError):
        runner.run_u2_judge(round_index=1)
    assert UnitLedger(ws).read_verdict("u2_gate1") is None


def test_cancel_does_not_unlink_live_lock_during_exclusive_edit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    paths = _app_paths(tmp_path)
    app = create_app(paths)
    entered = threading.Event()
    release = threading.Event()

    import api.services.workflow_hooks as wh

    orig_fpe = wh.FocusPatchEngine

    class _BlockingFocusPatch(orig_fpe):
        def execute(self, **kwargs):
            lock = WorkspaceRunLock(self.ws, unit="U2")
            lock.acquire()
            entered.set()
            try:
                release.wait(timeout=5.0)
                return super().execute(**kwargs)
            finally:
                lock.release()

    monkeypatch.setattr(wh, "FocusPatchEngine", _BlockingFocusPatch)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Edit Guard", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        t = threading.Thread(
            target=lambda: client.post(
                f"/api/workspaces/{pid}/focus-patch",
                json={"target_nodes": [], "instruction": "noop", "confirmed": True},
            ),
            daemon=True,
        )
        t.start()
        assert entered.wait(timeout=5.0)
        assert ws.run_lock_file.is_file()

        r_cancel = client.post(f"/api/workspaces/{pid}/cancel")
        assert r_cancel.status_code == 409
        assert ws.run_lock_file.is_file()

        release.set()
        t.join(timeout=5.0)
        assert not ws.run_lock_file.exists()

