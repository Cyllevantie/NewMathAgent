"""Regression tests for Batch 1 Track 2 API & Services fixes (C2, C3, C11, C12, C13)."""

from __future__ import annotations

import io
import json
import math
import shutil
import subprocess
import threading
import time
import zipfile
from pathlib import Path
from typing import Any

import pandas as pd
import pymupdf
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.routes import figures as figures_route
from api.routes import model_config
from api.services import figure_paper_sync, updater_service
from api.services.file_preview_service import _json_cell, read_excel_preview
from api.services.provider_credentials import save_provider_credential
from api.services.review_tree_service import build_review_tree, invalidate_review_tree
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig, ProxyConfig
from core.orchestrator.run_lock import WorkspaceRunLock
from core.runner.profile_router import save_model_profile
from core.workspace.manager import UploadedFile
from core.workspace.paths import WorkspacePaths
from core.workspace.store import WorkspaceStore


def _make_paths(tmp_path: Path) -> AppPaths:
    repo = AppPaths.default()
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    paths.workspaces_dir.mkdir(parents=True, exist_ok=True)
    if repo.model_profile_example_file.is_file():
        shutil.copy2(repo.model_profile_example_file, paths.model_profile_example_file)
    if repo.builtin_provider_config.is_file():
        paths.builtin_provider_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.builtin_provider_config, paths.builtin_provider_config)
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com/v1",
            model_id="claude-sonnet-5",
        )
    )
    save_model_profile(profile, paths)
    save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "sk-primary-bound-1111")
    return paths


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return proc.stdout.strip()


# ---------------------------------------------------------------------------
# C2: updater_service + RunCoordinator global exclusive lock + exact clone_sha
# ---------------------------------------------------------------------------


def test_c2_global_exclusive_operation_blocks_workspace_and_is_atomic(tmp_path: Path) -> None:
    paths = _make_paths(tmp_path)
    app = create_app(paths)
    coordinator = app.state.run_coordinator
    wm = app.state.workspace_manager
    pid = wm.create_workspace(
        name="Update Lock Test",
        contest="cumcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem")],
    ).project_id

    # Active workspace op blocks begin_global_exclusive_operation atomically.
    ws_op = coordinator.begin_operation(pid, "discussion_chat", exclusive=False, emit_sse=False)
    try:
        g_op, active = coordinator.begin_global_exclusive_operation("system_update", emit_sse=False)
        assert g_op is None
        assert any(t["project_id"] == pid and t["kind"] == "discussion_chat" for t in active)
    finally:
        coordinator.end_operation(ws_op, ok=True, emit_sse=False)

    # Once idle, global exclusive op blocks is_workspace_running, begin_operation, and begin_discussion_operation.
    g_op, active = coordinator.begin_global_exclusive_operation("system_update", emit_sse=False)
    assert g_op is not None and active == []
    try:
        assert coordinator.has_global_exclusive_operation() is True
        assert coordinator.is_workspace_running(pid) is True
        assert coordinator.is_workspace_running(pid, include_figure_ops=False) is True
        assert coordinator.begin_discussion_operation(pid, "discussion_chat", emit_sse=False) is None
        with pytest.raises(RuntimeError):
            coordinator.begin_operation(pid, "focus_patch", exclusive=True, emit_sse=False)
        with pytest.raises(RuntimeError):
            coordinator.begin_global_exclusive_operation("system_update", emit_sse=False)
    finally:
        coordinator.end_operation(g_op, ok=True, emit_sse=False)

    assert coordinator.has_global_exclusive_operation() is False
    assert coordinator.is_workspace_running(pid) is False


def test_c2_rebuild_frontend_uses_cancellable_subprocess_and_applies_proxy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_root = tmp_path / "app"
    web_dir = app_root / "web"
    (web_dir / "node_modules" / "react").mkdir(parents=True)
    (web_dir / "package.json").write_text(
        json.dumps({"name": "web", "dependencies": {"react": "^18.0.0"}}),
        encoding="utf-8",
    )
    (web_dir / "node_modules" / "react" / "package.json").write_text('{"name":"react"}', encoding="utf-8")

    seen_calls: list[dict[str, Any]] = []

    def _fake_run(cmd, *, cwd, env, timeout_s, cancel_event=None, on_process_start=None, on_process_exit=None, cancel_message=""):
        seen_calls.append(
            {
                "cmd": list(cmd),
                "cwd": Path(cwd),
                "env": dict(env),
                "timeout_s": timeout_s,
            }
        )
        return 0, "✓ built 中文产物 🚀", ""

    monkeypatch.setattr(updater_service.shutil, "which", lambda b: "C:/fake/pnpm.cmd" if "pnpm" in b else None)
    monkeypatch.setattr(updater_service, "run_cancellable_subprocess", _fake_run)

    proxy = ProxyConfig(mode="custom", http_proxy="http://127.0.0.1:7890", https_proxy="http://127.0.0.1:7890")
    ok, note = updater_service._rebuild_frontend_bundle(app_root, proxy=proxy)
    assert ok is True
    assert "pnpm" in note
    assert len(seen_calls) == 1
    assert seen_calls[0]["cmd"][-2:] == ["run", "build"]
    assert seen_calls[0]["env"].get("HTTP_PROXY") == "http://127.0.0.1:7890"
    assert seen_calls[0]["env"].get("HTTPS_PROXY") == "http://127.0.0.1:7890"


@pytest.mark.skipif(shutil.which("git") is None, reason="git binary required")
def test_c2_apply_update_resets_git_head_to_exact_clone_sha_not_drifted_origin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If remote advances to v3 between clone(v2) and git fetch, HEAD must reset to v2 (clone_sha), NOT v3."""
    bare = tmp_path / "origin.git"
    bare.mkdir()
    _git(bare, "init", "--bare")

    seed = tmp_path / "seed"
    seed.mkdir()
    _git(seed, "init")
    _git(seed, "config", "user.email", "ci@example.com")
    _git(seed, "config", "user.name", "CI Tester")
    _git(seed, "checkout", "-b", "V3.0-zcode")

    for rel, content in (
        ("api/app.py", "# v1\n"),
        ("core/contracts/app_paths.py", "# v1\n"),
        ("web/package.json", '{"name":"web"}\n'),
        (".gitignore", ".env\nconfig/\nworkspaces/\n.nma_update_backups/\n"),
    ):
        p = seed / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    _git(seed, "add", ".")
    _git(seed, "commit", "-m", "v1")
    _git(seed, "remote", "add", "origin", str(bare))
    _git(seed, "push", "-u", "origin", "V3.0-zcode")

    install_dir = tmp_path / "installed_app"
    _git(tmp_path, "clone", "--branch", "V3.0-zcode", str(bare), str(install_dir))

    # Push v2
    (seed / "api" / "app.py").write_text("# v2\n", encoding="utf-8")
    _git(seed, "add", "-A")
    _git(seed, "commit", "-m", "v2")
    v2_sha = _git(seed, "rev-parse", "HEAD")
    _git(seed, "push", "origin", "V3.0-zcode")

    orig_clone = updater_service._clone_branch_to_staging

    def _clone_then_push_v3(*args, **kwargs):
        cloned_repo, sha, msg = orig_clone(*args, **kwargs)
        assert sha == v2_sha
        # Simulate another commit (v3) landing on remote before apply_update runs git fetch/reset.
        (seed / "api" / "app.py").write_text("# v3 drifted\n", encoding="utf-8")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "v3 drifted")
        _git(seed, "push", "origin", "V3.0-zcode")
        return cloned_repo, sha, msg

    monkeypatch.setattr(updater_service, "_clone_branch_to_staging", _clone_then_push_v3)

    paths = AppPaths(root=install_dir)
    app = create_app(paths)
    res = updater_service.apply_update(paths, coordinator=app.state.run_coordinator, rebuild_web=False)
    assert res["ok"] is True
    assert res["new_sha"] == v2_sha
    assert _git(install_dir, "rev-parse", "HEAD") == v2_sha
    assert (install_dir / "api" / "app.py").read_text(encoding="utf-8") == "# v2\n"


# ---------------------------------------------------------------------------
# C3: file_preview_service NaN/Inf JSON safety + .xls BytesIO / handle close
# ---------------------------------------------------------------------------


def test_c3_json_cell_sanitizes_nan_inf_and_xls_preview_from_disk_and_zip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _json_cell(float("nan")) is None
    assert _json_cell(float("inf")) is None
    assert _json_cell(float("-inf")) is None
    assert _json_cell(3.14) == 3.14
    assert _json_cell(pd.NaT) is None
    assert _json_cell(True) is True

    ws = WorkspacePaths(tmp_path / "ws_xls")
    ws.ensure_dirs()
    xls_path = ws.work_dir / "table.xls"
    xls_path.write_bytes(b"FAKE-XLS-BINARY-CONTENT")

    zip_path = ws.work_dir / "bundle.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("nested/sheet.xls", b"FAKE-ZIP-XLS-CONTENT")

    closed_handles: list[bool] = []
    parsed_sources: list[bytes] = []

    class _FakeExcelFile:
        def __init__(self, source: Any) -> None:
            self.source = source
            self.sheet_names = ["Sheet1", "Sheet2"]
            self.closed = False
            if isinstance(source, io.BytesIO):
                # Reading once during init simulates xlrd consuming BytesIO stream!
                self._data = source.read()
                parsed_sources.append(self._data)
            else:
                self._data = Path(source).read_bytes()
                parsed_sources.append(self._data)

        def __enter__(self) -> _FakeExcelFile:
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            self.closed = True
            closed_handles.append(True)

        def parse(self, sheet_name: str, header: Any = None) -> pd.DataFrame:
            assert not self.closed
            assert self._data  # BytesIO would have been at EOF under double-open!
            return pd.DataFrame([[1.5, float("nan"), float("inf")], ["ok", pd.NaT, 42]])

    monkeypatch.setattr(pd, "ExcelFile", _FakeExcelFile)

    disk_res = read_excel_preview(ws, "work/table.xls")
    assert disk_res["sheets"] == ["Sheet1", "Sheet2"]
    assert disk_res["rows"] == [[1.5, None, None], ["ok", None, 42]]
    # Must be strict RFC-compliant JSON (no NaN/Infinity tokens).
    json.dumps(disk_res, allow_nan=False)

    zip_res = read_excel_preview(ws, "work/bundle.zip", entry="nested/sheet.xls", sheet="Sheet2")
    assert zip_res["sheet"] == "Sheet2"
    assert zip_res["rows"] == [[1.5, None, None], ["ok", None, 42]]
    json.dumps(zip_res, allow_nan=False)

    # Both ExcelFile handles were closed cleanly via context manager (no Windows file handle leak).
    assert len(closed_handles) == 2
    assert parsed_sources == [b"FAKE-XLS-BINARY-CONTENT", b"FAKE-ZIP-XLS-CONTENT"]


# ---------------------------------------------------------------------------
# C11: figure regen / workbench / candidate switch / paper sync concurrency
# ---------------------------------------------------------------------------


def test_c11_figure_regen_blocks_pipeline_and_delete_while_allowing_parallel_other_figure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _make_paths(tmp_path)
    app = create_app(paths)
    wm = app.state.workspace_manager
    pid = wm.create_workspace(
        name="C11 Concurrency",
        contest="cumcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem")],
    ).project_id

    started_a = threading.Event()
    release_a = threading.Event()
    captured_op_thread: dict[str, Any] = {}

    def _fake_regen(ws_arg, **kwargs):
        fid = kwargs["fig_id"]
        if fid == "fig_a":
            ops = app.state.run_coordinator._active_ops
            for op in ops.values():
                if op.project_id == pid and op.kind == "figure_regenerate":
                    captured_op_thread["thread"] = op.thread
            started_a.set()
            release_a.wait(timeout=4.0)
        return {
            "ok": True,
            "fig_id": fid,
            "selected_candidate": "v2",
            "version": {"artist_id": "v2", "artist_title": "版本 2", "model_id": "test-model"},
        }

    monkeypatch.setattr(figures_route, "regenerate_single_figure_version", _fake_regen)
    monkeypatch.setattr(
        figures_route,
        "list_figure_candidates",
        lambda _ws, _pid, fid: {"fig_id": fid, "selected_candidate": "v2", "candidates": [{"artist_id": "v2", "ok": True}]},
    )

    with TestClient(app) as client:
        r_a = client.post(f"/api/workspaces/{pid}/figures/fig_a/regenerate/start", json={"topic": "图A"})
        assert r_a.status_code == 200
        assert started_a.wait(timeout=3.0)

        # op.thread must already be populated before worker executed.
        assert isinstance(captured_op_thread.get("thread"), threading.Thread)

        # While fig_a is regenerating:
        # 1) Same fig_a candidate select / workbench save / sync regenerate -> 409!
        r_sel_same = client.post(
            f"/api/workspaces/{pid}/figures/fig_a/candidates/select",
            json={"artist_id": "v1"},
        )
        assert r_sel_same.status_code == 409
        r_wb_same = client.post(
            f"/api/workspaces/{pid}/figures/fig_a/workbench/save",
            json={"mode": "scene", "title": "图A"},
        )
        assert r_wb_same.status_code == 409
        r_sync_same = client.post(
            f"/api/workspaces/{pid}/figures/fig_a/regenerate",
            json={"topic": "图A"},
        )
        assert r_sync_same.status_code == 409

        # 2) Pipeline run & delete workspace MUST be blocked with 409!
        r_run = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1"})
        assert r_run.status_code == 409
        r_del = client.delete(f"/api/workspaces/{pid}")
        assert r_del.status_code == 409

        # 3) A DIFFERENT figure (fig_b) can still regenerate concurrently!
        r_b = client.post(f"/api/workspaces/{pid}/figures/fig_b/regenerate/start", json={"topic": "图B"})
        assert r_b.status_code == 200

        release_a.set()
        deadline = time.monotonic() + 4.0
        while time.monotonic() < deadline and app.state.run_coordinator.is_workspace_running(pid):
            time.sleep(0.05)
        assert app.state.run_coordinator.is_workspace_running(pid) is False


def test_c11_paper_sync_checks_run_lock_inside_workspace_sync_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_sync_lock")
    ws.ensure_dirs()
    (ws.paper_dir / "figures").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "sections").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "sections" / "s1.tex").write_text(r"\paperfigure{fig_a}{Cap}{lbl}", encoding="utf-8")
    with pymupdf.open() as doc:
        doc.new_page()
        doc.save(ws.figures_dir / "fig_a.pdf")

    lock_acquired_before_inspect = {"ok": False}
    real_lock = figure_paper_sync.workspace_sync_lock(ws)

    class _SpyLock:
        def __init__(self) -> None:
            self.held = False

        def __enter__(self) -> _SpyLock:
            real_lock.acquire()
            self.held = True
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            self.held = False
            real_lock.release()

    spy = _SpyLock()
    monkeypatch.setattr(figure_paper_sync, "workspace_sync_lock", lambda _ws: spy)

    import core.orchestrator.run_lock as run_lock_mod

    orig_inspect = run_lock_mod.inspect_run_lock

    def _spy_inspect(ws_arg):
        lock_acquired_before_inspect["ok"] = spy.held
        return orig_inspect(ws_arg)

    monkeypatch.setattr(run_lock_mod, "inspect_run_lock", _spy_inspect)

    run_lock = WorkspaceRunLock(ws, unit="U5")
    run_lock.acquire()
    try:
        res = figure_paper_sync.sync_figure_to_paper(ws, "fig_a")
        assert res["paper_synced"] is False
        assert "运行中" in res["note"]
        assert lock_acquired_before_inspect["ok"] is True
    finally:
        run_lock.release()


# ---------------------------------------------------------------------------
# C12: discussion_service stale running SSE + review_tree_service repair/wave2
# ---------------------------------------------------------------------------


def test_c12_stale_running_direct_patch_status_does_not_publish_sse(tmp_path: Path) -> None:
    paths = _make_paths(tmp_path)
    app = create_app(paths)
    wm = app.state.workspace_manager
    pid = wm.create_workspace(
        name="C12 Stale SSE",
        contest="cumcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem")],
    ).project_id
    ws = wm.workspace_paths(pid)
    store = WorkspaceStore(ws)
    store.append_chat_event(
        {
            "role": "assistant",
            "epoch_id": "ep_1",
            "reply": "done",
            "direct_patch_execution": {
                "patch_job_id": "dp_fast01",
                "status": "completed",
                "mode": "focus_patch",
            },
        }
    )

    published: list[tuple[str, dict[str, Any]]] = []
    orig_pub = app.state.sse_hub.publish

    def _spy_pub(project_id: str, event_type: str, payload: dict[str, Any]) -> Any:
        published.append((event_type, dict(payload)))
        return orig_pub(project_id, event_type, payload)

    app.state.sse_hub.publish = _spy_pub  # type: ignore[method-assign]
    ds = app.state.workflow_service.discussion_service

    # Late "running" / "queued" regression after "completed" must NOT overwrite history OR emit SSE.
    ds._record_direct_patch_status(
        pid,
        ws,
        epoch_id="ep_1",
        patch_job_id="dp_fast01",
        payload={"patch_job_id": "dp_fast01", "status": "running", "op_id": "op_late"},
        publish_sse=True,
    )
    ds._record_direct_patch_status(
        pid,
        ws,
        epoch_id="ep_1",
        patch_job_id="dp_fast01",
        payload={"patch_job_id": "dp_fast01", "status": "queued", "op_id": "op_late"},
        publish_sse=True,
    )
    assert published == []
    hist = store.read_chat_history()
    assert hist[-1]["direct_patch_execution"]["status"] == "completed"


def test_c12_review_tree_closes_repair_on_next_judge_and_merges_wave2_fields(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_rtree")
    ws.ensure_dirs()
    invalidate_review_tree(ws)

    log_rows = [
        # Round 1 Wave 1: PASS
        {"seq": 1, "timestamp": "2026-12-30T10:00:00Z", "unit": "U5", "tag": "judge_started", "message": "启动第 1 轮评审（第 1 组）"},
        {"seq": 2, "timestamp": "2026-12-30T10:00:10Z", "unit": "U5", "tag": "model_step", "message": "[U5:judge/layout] 检查排版"},
        {"seq": 3, "timestamp": "2026-12-30T10:00:20Z", "unit": "U5", "tag": "judge_verdict", "message": "第 1 组评审通过"},
        # Round 1 Wave 2: VERIFIED FAILURE (higher severity than Wave 1 PASS)
        {"seq": 4, "timestamp": "2026-12-30T10:01:00Z", "unit": "U5", "tag": "judge_started", "message": "启动第 1 轮评审（第 2 组）"},
        {"seq": 5, "timestamp": "2026-12-30T10:01:15Z", "unit": "U5", "tag": "model_step", "message": "[U5:judge/formula_review] 复核公式"},
        {"seq": 6, "timestamp": "2026-12-30T10:01:30Z", "unit": "U5", "tag": "judge_verdict", "message": "第 2 组评审未通过（公式异常）"},
        # Repair triggered for Round 1
        {"seq": 7, "timestamp": "2026-12-30T10:02:00Z", "unit": "U5", "tag": "stage_review", "message": "发起定向返修（2 项）"},
        {"seq": 8, "timestamp": "2026-12-30T10:02:30Z", "unit": "U5", "tag": "model_step", "message": "[primary] 正在修复公式"},
        # Round 2 starts -> MUST seal Round 1's repair so later [primary] steps don't extend Round 1's repair!
        {"seq": 9, "timestamp": "2026-12-30T10:05:00Z", "unit": "U5", "tag": "judge_started", "message": "启动第 2 轮评审"},
        {"seq": 10, "timestamp": "2026-12-30T10:05:10Z", "unit": "U5", "tag": "model_step", "message": "[U5:judge/formula_review] 复查公式"},
        {"seq": 11, "timestamp": "2026-12-30T10:05:20Z", "unit": "U5", "tag": "judge_verdict", "message": "第 2 轮评审通过"},
        # Post-Round-2 primary step must NOT mutate Round 1's repair duration/steps!
        {"seq": 12, "timestamp": "2026-12-30T10:15:00Z", "unit": "U5", "tag": "model_step", "message": "[primary] 收尾总结"},
    ]
    ws.run_log_jsonl.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in log_rows) + "\n", encoding="utf-8")

    verdicts = [
        {
            "gate_name": "u5_wave1",
            "unit": "U5",
            "status": "pass",
            "round_index": 1,
            "_wave": 1,
            "created_at": "2026-12-30T10:00:20Z",
            "track_statuses": {"layout": "pass"},
            "track_summaries": {"layout": "ok"},
            "issues_by_track": {"layout": [{"code": "L_NOTE", "severity": "minor", "description": "minor"}]},
        },
        {
            "gate_name": "u5_wave2",
            "unit": "U5",
            "status": "verified_failure",
            "round_index": 1,
            "_wave": 2,
            "created_at": "2026-12-30T10:01:30Z",
            "track_statuses": {"formula_review": "fail"},
            "track_summaries": {"formula_review": "bad formula"},
            "issues_by_track": {
                "formula_review": [
                    {"code": "F_ERR_1", "severity": "major", "description": "err 1"},
                    {"code": "L_NOTE", "severity": "minor", "description": "dup code"},
                    {"code": "F_ERR_2", "severity": "major", "description": "err 2"},
                ]
            },
        },
    ]
    ws.verdicts_dir.mkdir(parents=True, exist_ok=True)
    (ws.verdicts_dir / "history.jsonl").write_text(
        "\n".join(json.dumps(v, ensure_ascii=False) for v in verdicts) + "\n",
        encoding="utf-8",
    )

    tree = build_review_tree(ws)
    u5 = tree["stages"]["U5"]
    assert u5["review_count"] == 2
    r1 = u5["batches"][0]
    # Wave 2 merged into Round 1: status escalated, verdict_label updated, issues_count summed, issue_codes deduped.
    assert r1["status"] == "verified_failure"
    assert "未通过" in r1["verdict_label"]
    assert r1["issues_count"] >= 3  # Wave 1 (1) + Wave 2 (2 from repair or 3 issues)
    assert r1["issue_codes"] == ["L_NOTE", "F_ERR_1", "F_ERR_2"]
    # Round 1 repair sealed before seq=12 (duration 30s, steps 1, NOT 780s / 2 steps).
    assert r1["repair"]["steps"] == 1
    assert r1["repair"]["duration_s"] == 30.0


# ---------------------------------------------------------------------------
# C13: model test try...finally cleanup + workspace Vision probe credential fallback
# ---------------------------------------------------------------------------


def test_c13_model_connection_tests_never_leak_coordinator_op_on_unexpected_exception(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _make_paths(tmp_path)
    app = create_app(paths)
    coordinator = app.state.run_coordinator

    class _ExplodingRunner:
        engine_mode = "custom"

        def __init__(self, *args, **kwargs) -> None:
            raise TypeError("unexpected internal bug")

    import core.runner.zcode_runner as zr

    monkeypatch.setattr(zr, "ZCodeRunner", _ExplodingRunner)

    with TestClient(app, raise_server_exceptions=False) as client:
        r1 = client.post(
            "/api/model_config/test",
            json={
                "baseUrl": "https://api.example.com/v1",
                "apiType": "anthropic-messages",
                "modelId": "claude-sonnet-5",
            },
        )
        assert r1.status_code == 500
        assert coordinator.list_operations("__global__") == []

        r2 = client.post(
            "/api/model_cards/test",
            json={
                "baseUrl": "https://api.example.com/v1",
                "apiType": "anthropic-messages",
                "modelId": "claude-sonnet-5",
                "apiKey": "sk-direct-test",
            },
        )
        assert r2.status_code == 500
        assert coordinator.list_operations("__global__") == []


def test_c13_workspace_vision_probe_resolves_card_and_global_fallback_with_normalized_scope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _make_paths(tmp_path)
    app = create_app(paths)
    seen_keys: list[str] = []

    class _FakeDiscovery:
        def to_dict(self) -> dict[str, Any]:
            return {"ok": True, "models": ["vision-pro"]}

    def _fake_discover(*, base_url: str, api_type: str, api_key: str, proxy=None):
        seen_keys.append(api_key)
        return _FakeDiscovery()

    monkeypatch.setattr(model_config, "discover_models", _fake_discover)

    with TestClient(app) as client:
        card_v1 = client.post(
            "/api/model_cards",
            json={
                "name": "Vision Card 1",
                "apiType": "openai-chat-completions",
                "baseUrl": "https://vision1.example.com/v1",
                "modelId": "vis-1",
                "apiKey": "sk-vis-card-1111",
            },
        ).json()["card"]
        card_v2 = client.post(
            "/api/model_cards",
            json={
                "name": "Vision Card 2",
                "apiType": "openai-chat-completions",
                "baseUrl": "https://vision2.example.com/v1",
                "modelId": "vis-2",
                "apiKey": "sk-vis-card-2222",
            },
        ).json()["card"]

        pid = client.post(
            "/api/workspaces",
            data={"name": "Vision Probe WS", "contest": "mcm"},
            files=[("files", ("problem.txt", b"Problem", "text/plain"))],
        ).json()["workspace"]["project_id"]

        # Save workspace override referencing vision cards (no VISION_API_KEY in workspace .env!).
        r_save = client.post(
            f"/api/workspaces/{pid}/model_profile",
            json={
                "profile": {
                    "provider": {
                        "id": "primary",
                        "apiType": "anthropic-messages",
                        "baseUrl": "https://api.example.com/v1",
                        "modelId": "claude-sonnet-5",
                    },
                    "slotCardIds": {
                        "vision": card_v1["id"],
                        "visionSecondary": card_v2["id"],
                    },
                    "vision": {
                        "enabled": True,
                        "usePrimaryProvider": False,
                        "apiType": "openai-chat-completions",
                        "baseUrl": "https://vision1.example.com/v1",
                        "modelId": "vis-1",
                        "secondaryApiType": "openai-chat-completions",
                        "secondaryBaseUrl": "https://vision2.example.com/v1",
                        "secondaryModelId": "vis-2",
                    },
                }
            },
        )
        assert r_save.status_code == 200, r_save.text

        # Probe vision & visionSecondary using different URL casing + explicit default port :443 + trailing slash!
        r_probe_v1 = client.post(
            "/api/model_config/models",
            json={
                "projectId": pid,
                "routeSlot": "vision",
                "apiType": "openai-chat-completions",
                "baseUrl": "HTTPS://VISION1.EXAMPLE.COM:443/v1/",
            },
        )
        assert r_probe_v1.status_code == 200, r_probe_v1.text
        assert seen_keys[-1] == "sk-vis-card-1111"

        r_probe_v2 = client.post(
            "/api/model_config/models",
            json={
                "projectId": pid,
                "routeSlot": "visionSecondary",
                "apiType": "openai-chat-completions",
                "baseUrl": "https://Vision2.Example.com:443/v1/",
            },
        )
        assert r_probe_v2.status_code == 200, r_probe_v2.text
        assert seen_keys[-1] == "sk-vis-card-2222"

        # Probe mismatched endpoint for visionSecondary must still fail closed with 409!
        r_probe_bad = client.post(
            "/api/model_config/models",
            json={
                "projectId": pid,
                "routeSlot": "visionSecondary",
                "apiType": "openai-chat-completions",
                "baseUrl": "https://attacker.example.com/v1",
            },
        )
        assert r_probe_bad.status_code == 409
