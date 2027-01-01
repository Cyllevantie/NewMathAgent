"""Regression tests for capture Batch 2 fixes (P1-41, P1-46, P1-47)."""

from __future__ import annotations

import json
import shutil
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
from core.orchestrator.dep_graph import DepGraphManager, default_problem_dep_graph
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.errors import UnitCancelledError
from core.orchestrator.lifecycle import UnitExecutionResult
from core.runner.profile_router import save_model_profile
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths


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
    save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "sk-test-batch2")
    return paths


def _wait_until(predicate, timeout_s: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return bool(predicate())


def _seed_roadmap_figure_workspace(ws: WorkspacePaths) -> None:
    ws.ensure_dirs()
    (ws.reports_dir / "TASK_CONTRACT.json").write_text(
        json.dumps({"contest_profile": {"template": "cumcm", "lang": "zh", "page_width_mm": 160.0}}),
        encoding="utf-8",
    )
    # Seed default q1/q2 dep_graph WITHOUT fig01_roadmap (reproducing real U4 state).
    mgr = DepGraphManager(ws)
    mgr.save(default_problem_dep_graph(2))
    mgr.refresh_hashes()

    # Create real roadmap figure artifacts + registry.json.
    (ws.figures_dir / "gen_roadmap.html").write_text("<html><body>STEP 02-04 v1</body></html>", encoding="utf-8")
    (ws.figures_dir / "fig01_roadmap.pdf").write_bytes(b"%PDF-1.4 roadmap v1")
    (ws.figures_dir / "fig01_roadmap.png").write_bytes(b"\x89PNG\r\n\x1a\nv1")
    ws.figures_registry_json.write_text(
        json.dumps(
            {
                "figures": {
                    "fig01_roadmap": {
                        "fig_id": "fig01_roadmap",
                        "title": "总体技术路线图",
                        "pdf_path": "figures/fig01_roadmap.pdf",
                        "png_path": "figures/fig01_roadmap.png",
                        "src_path": "figures/gen_roadmap.html",
                    }
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def _install_fake_discussion_agent(
    monkeypatch: pytest.MonkeyPatch,
    envelope: dict[str, Any],
) -> None:
    import api.services.workflow_hooks as wh

    orig_cls = wh.DiscussionSubAgent

    class _FakeSubAgent(orig_cls):
        def __init__(self, ws, profile, api_key, **kwargs):
            def _exec(**kw):
                return TurnResult(
                    0,
                    "sess_b2",
                    kw["home_dir"],
                    "custom",
                    json.dumps(envelope, ensure_ascii=False),
                    0.02,
                )

            super().__init__(ws, profile, api_key, turn_executor=_exec, **kwargs)

    monkeypatch.setattr(wh, "DiscussionSubAgent", _FakeSubAgent)


def test_p1_47_region_fig_id_overrides_llm_drift_and_records_source_region(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_app_paths(tmp_path)
    app = create_app(paths)
    import api.services.workflow_hooks as wh

    # LLM drifts to fig:q1_main / fig:q2_main even though user box-selected fig01_roadmap.
    _install_fake_discussion_agent(
        monkeypatch,
        {
            "action": "direct_local_patch",
            "reply": "将按直接补丁调整技术路线图 STEP 02-04 框体文字与边框。",
            "target_unit": "U4",
            "target_nodes": ["fig:q1_main", "fig:q2_main"],
            "instruction": "只改 work/figures/gen_roadmap.html 中 STEP 02-04 的文字大小与边框粗细",
        },
    )

    executed_calls: list[dict[str, Any]] = []

    class _FakeEngine(OrchestratorEngine):
        def run_unit(self, unit: str, **kwargs: Any) -> UnitExecutionResult:
            executed_calls.append({"unit": unit, **kwargs})
            (self.ws.figures_dir / "gen_roadmap.html").write_text(
                "<html><body>STEP 02-04 v2 bold</body></html>", encoding="utf-8"
            )
            (self.ws.figures_dir / "fig01_roadmap.png").write_bytes(b"\x89PNG\r\n\x1a\nv2")
            return UnitExecutionResult(unit=unit, status="passed", repair_rounds=0, message="ok")

    monkeypatch.setattr(wh, "OrchestratorEngine", _FakeEngine)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "P1-47", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        _seed_roadmap_figure_workspace(ws)

        region = {
            "fig_id": "fig01_roadmap",
            "file_path": "work/figures/fig01_roadmap.png",
            "x": 30.0,
            "y": 30.0,
            "width": 35.0,
            "height": 40.0,
            "region_label": "STEP 02-04",
            "note": "文字放大/边框加粗",
        }
        resp = client.post(
            f"/api/workspaces/{pid}/chat",
            json={"message": "把选中区域文字放大、边框加粗", "regions": [region]},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["action"] == "direct_local_patch"
        assert body["direct_patch"]["target_nodes"] == ["fig:fig01_roadmap"]
        dp = body["direct_patch_execution"]
        assert dp["dispatched"] is True
        assert dp["async"] is True
        assert dp["target_nodes"] == ["fig:fig01_roadmap"]
        assert dp["dirty_nodes"] == ["fig:fig01_roadmap"]
        assert "fig:q1_main" not in dp["dirty_nodes"]
        assert "tex:q1" not in dp["dirty_nodes"]

        # Wait for async focus_patch to finish.
        assert _wait_until(
            lambda: not app.state.run_coordinator.is_workspace_running(pid) and len(executed_calls) == 1
        )

        # Only U4 ran (no spurious U5 rerun from tex:q1/tex:q2).
        assert [c["unit"] for c in executed_calls] == ["U4"]
        assert "figures/gen_roadmap.html" in executed_calls[0]["focus_scope"]
        assert "figures/fig01_roadmap.pdf" in executed_calls[0]["focus_scope"]

        # Verify manifest records exact target + source_region.
        revs = client.get(f"/api/workspaces/{pid}/revisions").json()["revisions"]
        assert len(revs) == 1
        rev = revs[0]
        assert rev["fig_id"] == "fig01_roadmap"
        assert rev["region_label"] == "STEP 02-04"
        assert rev["source_region"]["fig_id"] == "fig01_roadmap"
        assert "fig:fig01_roadmap" in rev["summary"]
        assert "fig:q1_main" not in rev["summary"]

        manifest_path = ws.versions_dir / rev["patch_id"] / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert manifest["metadata"]["dirty_nodes"] == ["fig:fig01_roadmap"]
        assert manifest["metadata"]["source_region"]["region_label"] == "STEP 02-04"


def test_p1_47_missing_region_figure_never_falls_back_to_unrelated_nodes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_app_paths(tmp_path)
    app = create_app(paths)
    _install_fake_discussion_agent(
        monkeypatch,
        {
            "action": "direct_local_patch",
            "reply": "准备修改图件。",
            "target_unit": "U4",
            "target_nodes": ["fig:q1_main"],
            "instruction": "改字体",
        },
    )

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "P1-47 Ghost", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        _seed_roadmap_figure_workspace(ws)

        resp = client.post(
            f"/api/workspaces/{pid}/chat",
            json={
                "message": "改这个不存在的图",
                "regions": [{"fig_id": "fig99_ghost", "file_path": "work/figures/fig99_ghost.png", "note": "放大"}],
            },
        )
        assert resp.status_code == 200
        dp = resp.json()["direct_patch_execution"]
        assert dp["dispatched"] is False
        assert dp["reason"] == "figure_not_found"
        assert dp["fig_id"] == "fig99_ghost"


def test_p1_46_chat_returns_immediately_and_updates_history_plus_sse_on_completion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_app_paths(tmp_path)
    app = create_app(paths)
    import api.services.workflow_hooks as wh

    _install_fake_discussion_agent(
        monkeypatch,
        {
            "action": "direct_local_patch",
            "reply": "已定位技术路线图区域，将在后台执行局部热修。",
            "target_unit": "U4",
            "target_nodes": ["fig:fig01_roadmap"],
            "instruction": "调大字号",
        },
    )

    started = threading.Event()
    release = threading.Event()

    class _SlowEngine(OrchestratorEngine):
        def run_unit(self, unit: str, **kwargs: Any) -> UnitExecutionResult:
            started.set()
            assert release.wait(timeout=5.0)
            (self.ws.figures_dir / "gen_roadmap.html").write_text("<html>v2</html>", encoding="utf-8")
            return UnitExecutionResult(unit=unit, status="passed", repair_rounds=0, message="done")

    monkeypatch.setattr(wh, "OrchestratorEngine", _SlowEngine)

    sse_events: list[tuple[str, dict[str, Any]]] = []
    orig_publish = app.state.sse_hub.publish

    def _capture_publish(project_id: str, event_type: str, payload: dict[str, Any]) -> Any:
        sse_events.append((event_type, dict(payload)))
        return orig_publish(project_id, event_type, payload)

    monkeypatch.setattr(app.state.sse_hub, "publish", _capture_publish)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "P1-46", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        _seed_roadmap_figure_workspace(ws)

        t0 = time.monotonic()
        resp = client.post(
            f"/api/workspaces/{pid}/chat",
            json={
                "message": "把字号调大",
                "regions": [{"fig_id": "fig01_roadmap", "file_path": "work/figures/fig01_roadmap.png", "note": "大字"}],
            },
        )
        elapsed = time.monotonic() - t0
        assert resp.status_code == 200
        assert elapsed < 2.0, f"/chat blocked for {elapsed:.2f}s instead of returning immediately"

        body = resp.json()
        dp = body["direct_patch_execution"]
        assert dp["dispatched"] is True
        assert dp["async"] is True
        assert dp["status"] == "running"
        assert dp["op_id"]
        assert dp["patch_job_id"]
        assert started.wait(timeout=3.0)

        # History preserves exact 2 rows and already reflects running status.
        hist_running = client.get(f"/api/workspaces/{pid}/chat/history").json()["history"]
        assert len(hist_running) == 2
        assert hist_running[1]["direct_patch_execution"]["status"] == "running"
        assert hist_running[1]["direct_patch_execution"]["op_id"] == dp["op_id"]

        # Unblock worker and verify completion persistence + SSE notifications.
        release.set()
        assert _wait_until(
            lambda: client.get(f"/api/workspaces/{pid}/chat/history").json()["history"][1]["direct_patch_execution"]["status"]
            == "completed"
        )
        hist_done = client.get(f"/api/workspaces/{pid}/chat/history").json()["history"]
        assert len(hist_done) == 2
        assert hist_done[1]["direct_patch_execution"]["patch_id"]
        assert any(ev == "direct_patch_status" and p.get("status") == "completed" for ev, p in sse_events)
        assert any(ev == "figure_patched" and p.get("fig_id") == "fig01_roadmap" for ev, p in sse_events)


def test_p1_46_async_direct_patch_can_be_cancelled_via_op_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_app_paths(tmp_path)
    app = create_app(paths)
    import api.services.workflow_hooks as wh

    _install_fake_discussion_agent(
        monkeypatch,
        {
            "action": "direct_local_patch",
            "reply": "后台执行改图。",
            "target_unit": "U4",
            "target_nodes": ["fig:fig01_roadmap"],
            "instruction": "重绘",
        },
    )

    started = threading.Event()

    class _CancelableEngine(OrchestratorEngine):
        def run_unit(self, unit: str, **kwargs: Any) -> UnitExecutionResult:
            started.set()
            assert self.cancel_event is not None
            assert self.cancel_event.wait(timeout=5.0)
            raise UnitCancelledError("用户取消了局部热修")

    monkeypatch.setattr(wh, "OrchestratorEngine", _CancelableEngine)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "P1-46 Cancel", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        _seed_roadmap_figure_workspace(ws)

        resp = client.post(
            f"/api/workspaces/{pid}/chat",
            json={
                "message": "重绘路线图",
                "regions": [{"fig_id": "fig01_roadmap", "file_path": "work/figures/fig01_roadmap.png"}],
            },
        )
        op_id = resp.json()["direct_patch_execution"]["op_id"]
        assert started.wait(timeout=3.0)

        cancel_resp = client.post(f"/api/workspaces/{pid}/operations/{op_id}/cancel")
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["cancelled"] is True

        assert _wait_until(
            lambda: client.get(f"/api/workspaces/{pid}/chat/history").json()["history"][1]["direct_patch_execution"]["status"]
            == "cancelled"
        )
        assert not app.state.run_coordinator.is_workspace_running(pid)


def test_p1_41_running_direct_patch_queued_and_auto_drained_after_run_finishes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_app_paths(tmp_path)
    app = create_app(paths)
    import api.services.workflow_hooks as wh

    _install_fake_discussion_agent(
        monkeypatch,
        {
            "action": "direct_local_patch",
            "reply": "将按直接补丁修改路线图。",
            "target_unit": "U4",
            "target_nodes": ["fig:q1_main"],  # Also tests P1-47 override through the queue!
            "instruction": "边框加粗",
        },
    )

    pipeline_started = threading.Event()
    pipeline_release = threading.Event()
    patch_runs: list[dict[str, Any]] = []

    class _PipelineAndPatchEngine(OrchestratorEngine):
        def run_pipeline(self, **kwargs: Any) -> dict[str, Any]:
            pipeline_started.set()
            assert pipeline_release.wait(timeout=5.0)
            return {}

        def run_unit(self, unit: str, **kwargs: Any) -> UnitExecutionResult:
            patch_runs.append({"unit": unit, **kwargs})
            (self.ws.figures_dir / "gen_roadmap.html").write_text("<html>queued-v2</html>", encoding="utf-8")
            return UnitExecutionResult(unit=unit, status="passed", repair_rounds=0, message="patched")

    monkeypatch.setattr(wh, "OrchestratorEngine", _PipelineAndPatchEngine)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "P1-41 Queue", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        _seed_roadmap_figure_workspace(ws)

        # 1. Start main pipeline run and wait until active.
        run_resp = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
        assert run_resp.status_code == 200
        assert pipeline_started.wait(timeout=3.0)

        # 2. Submit box-selected figure edit while workspace is running -> must enqueue, NOT silently drop.
        chat_resp = client.post(
            f"/api/workspaces/{pid}/chat",
            json={
                "message": "运行中顺便把路线图边框加粗",
                "regions": [
                    {
                        "fig_id": "fig01_roadmap",
                        "file_path": "work/figures/fig01_roadmap.png",
                        "region_label": "STEP 02",
                        "note": "边框加粗",
                    }
                ],
            },
        )
        assert chat_resp.status_code == 200
        dp = chat_resp.json()["direct_patch_execution"]
        assert dp["dispatched"] is False
        assert dp["queued"] is True
        assert dp["status"] == "queued"
        assert dp["reason"] == "workspace_running"
        assert dp["position"] == 1
        assert dp["target_nodes"] == ["fig:fig01_roadmap"]
        assert ws.pending_direct_patches_json.is_file()

        # Status & persisted chat history both reflect the queued patch.
        status_body = client.get(f"/api/workspaces/{pid}/status").json()
        assert len(status_body["pending_direct_patches"]) == 1
        hist_queued = client.get(f"/api/workspaces/{pid}/chat/history").json()["history"]
        assert len(hist_queued) == 2
        assert hist_queued[1]["direct_patch_execution"]["status"] == "queued"
        assert hist_queued[1]["direct_patch_execution"]["reason"] == "workspace_running"

        # 3. Let the pipeline finish -> queued direct patch auto-drains and executes!
        pipeline_release.set()
        assert _wait_until(
            lambda: client.get(f"/api/workspaces/{pid}/chat/history").json()["history"][1]["direct_patch_execution"]["status"]
            == "completed",
            timeout_s=5.0,
        )
        assert len(patch_runs) == 1
        assert patch_runs[0]["unit"] == "U4"
        assert "figures/gen_roadmap.html" in patch_runs[0]["focus_scope"]
        assert not ws.pending_direct_patches_json.exists()
        assert (ws.figures_dir / "gen_roadmap.html").read_text(encoding="utf-8") == "<html>queued-v2</html>"


def test_p1_41_queued_patch_is_not_auto_drained_when_user_cancels_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_app_paths(tmp_path)
    app = create_app(paths)
    import api.services.workflow_hooks as wh

    _install_fake_discussion_agent(
        monkeypatch,
        {
            "action": "direct_local_patch",
            "reply": "将按直接补丁修改路线图。",
            "target_unit": "U4",
            "target_nodes": ["fig:fig01_roadmap"],
            "instruction": "边框加粗",
        },
    )

    pipeline_started = threading.Event()
    patch_runs: list[str] = []

    class _CancelPipelineEngine(OrchestratorEngine):
        def run_pipeline(self, **kwargs: Any) -> dict[str, Any]:
            pipeline_started.set()
            assert self.cancel_event is not None
            self.cancel_event.wait(timeout=5.0)
            raise UnitCancelledError("cancelled")

        def run_unit(self, unit: str, **kwargs: Any) -> UnitExecutionResult:
            patch_runs.append(unit)
            return UnitExecutionResult(unit=unit, status="passed", repair_rounds=0, message="patched")

    monkeypatch.setattr(wh, "OrchestratorEngine", _CancelPipelineEngine)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "P1-41 Cancel", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        _seed_roadmap_figure_workspace(ws)

        client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
        assert pipeline_started.wait(timeout=3.0)

        chat_resp = client.post(
            f"/api/workspaces/{pid}/chat",
            json={
                "message": "边框加粗",
                "regions": [{"fig_id": "fig01_roadmap", "file_path": "work/figures/fig01_roadmap.png"}],
            },
        )
        assert chat_resp.json()["direct_patch_execution"]["queued"] is True

        cancel_resp = client.post(f"/api/workspaces/{pid}/cancel")
        assert cancel_resp.status_code == 200
        time.sleep(0.25)

        # User explicitly cancelled the run, so queued patch must NOT sneakily launch.
        assert patch_runs == []
        assert ws.pending_direct_patches_json.is_file()
