"""Tests for fail-closed handling and .corrupt.<ts> backup of damaged config/state files."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.contracts.state_io import CorruptStateFileError
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.ledger import UnitLedger
from core.runner.profile_router import load_model_profile
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths


def _paths(tmp_path: Path) -> AppPaths:
    repo = AppPaths.default()
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    if repo.model_profile_example_file.is_file():
        shutil.copy2(repo.model_profile_example_file, paths.model_profile_example_file)
    if repo.builtin_provider_config.is_file():
        paths.builtin_provider_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.builtin_provider_config, paths.builtin_provider_config)
    return paths


def test_corrupt_decisions_fails_closed_with_backup_in_engine_and_api(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    app = create_app(paths)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Corrupt Decisions", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)

        # Write truncated JSON into decisions.json.
        ws.decisions_json.write_text('{"entries": [{"id": "d1"', encoding="utf-8")

        # Direct engine execution must fail closed without executing any turns.
        called = {"turns": 0}

        def fake_turn(**kw):
            called["turns"] += 1
            return TurnResult(0, "s1", ws.tmp_dir, "custom", "ok", 0.01)

        engine = OrchestratorEngine(
            ws,
            ModelProfile(),
            "",
            turn_executor=fake_turn,
            gate_runner=lambda w, u, **kw: MechanicalGateResult(u, True, "pass", False),
        )
        with pytest.raises(CorruptStateFileError) as exc_info:
            engine.run_pipeline(start_unit="U1", confirm_mode="auto")
        assert called["turns"] == 0
        assert exc_info.value.backup_path is not None and exc_info.value.backup_path.is_file()
        assert ".corrupt." in exc_info.value.backup_path.name
        assert exc_info.value.backup_path.read_text(encoding="utf-8") == '{"entries": [{"id": "d1"'

        # API run endpoint must reject with 500 + degraded metadata, never silently succeed.
        r_run = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
        assert r_run.status_code == 500
        detail = r_run.json()["detail"]
        assert detail["degraded"] is True
        assert detail["file"] == "decisions.json"
        assert ".corrupt." in detail["backup"]

        # Status and detail endpoints surface degraded=True cleanly.
        assert client.get(f"/api/workspaces/{pid}/status").json()["degraded"] is True
        assert client.get(f"/api/workspaces/{pid}").json()["degraded"] is True

        # Repeated failures reuse the same backup for identical corrupt bytes.
        backups = list(ws.meta_dir.glob("decisions.json.corrupt.*"))
        assert len(backups) == 1


def test_corrupt_model_profile_fails_closed_instead_of_default_fallback(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    paths.model_profile_file.write_text('{"provider": {"modelId": ', encoding="utf-8")

    with pytest.raises(CorruptStateFileError) as exc_info:
        load_model_profile(paths)
    assert exc_info.value.backup_path is not None and exc_info.value.backup_path.is_file()

    app = create_app(paths)
    with TestClient(app) as client:
        r_profile = client.get("/api/model_profile")
        assert r_profile.status_code == 500
        assert r_profile.json()["detail"]["degraded"] is True
        assert r_profile.json()["detail"]["file"] == "model_profile.json"

        pid = client.post("/api/workspaces", data={"name": "Corrupt Profile", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        r_run = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
        assert r_run.status_code == 500
        assert r_run.json()["detail"]["file"] == "model_profile.json"


def test_corrupt_ledger_fails_closed_while_missing_files_stay_valid(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_ledger")
    ws.ensure_dirs()
    # Missing files return clean defaults.
    assert UnitLedger(ws).load().units == {}

    ledger_file = ws.meta_dir / "unit_ledger.json"
    ledger_file.write_text("{broken json", encoding="utf-8")
    with pytest.raises(CorruptStateFileError) as exc_info:
        UnitLedger(ws).load()
    assert exc_info.value.backup_path is not None and exc_info.value.backup_path.is_file()


def test_cancel_recovers_stale_lock_and_confirm_returns_structured_error_on_corrupt_ledger(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    app = create_app(paths)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Corrupt Cancel", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        ws.run_lock_file.write_text("{corrupt_lock", encoding="utf-8")
        (ws.meta_dir / "unit_ledger.json").write_text("{broken_ledger", encoding="utf-8")

        r_cancel = client.post(f"/api/workspaces/{pid}/cancel")
        assert r_cancel.status_code == 200
        body = r_cancel.json()
        assert body["recovered_stale"] is True
        assert body["degraded"] is True
        assert any(item["file"] == "unit_ledger.json" for item in body["corrupt_files"])
        assert not ws.run_lock_file.exists()

        r_confirm = client.post(f"/api/workspaces/{pid}/confirm", json={"unit": "U1", "approved": True})
        assert r_confirm.status_code == 500
        detail = r_confirm.json()["detail"]
        assert detail["code"] == "corrupt_state_file"
        assert detail["degraded"] is True
        assert detail["file"] == "unit_ledger.json"
