"""Regression tests for Phase C modular services, shared deps, and single-source utilities."""

from __future__ import annotations

import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from api.services.discussion_service import DiscussionService
from api.services.provider_credentials import CredentialScopeError as ApiCredentialScopeError
from api.services.studio_service import list_documents_payload, read_document_content
from core.contracts.app_paths import AppPaths
from core.contracts.state_io import CorruptStateFileError
from core.figures.vision_client import _read_dotenv_secret
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.literature_tools import _resolve_aminer_key
from core.runner.provider_credentials import CredentialScopeError as CoreCredentialScopeError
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


def test_credential_scope_error_is_single_source() -> None:
    assert ApiCredentialScopeError is CoreCredentialScopeError


def test_global_corrupt_state_file_exception_handler(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    app = create_app(paths)

    @app.get("/api/_test/corrupt")
    def _raise_corrupt() -> dict[str, str]:
        raise CorruptStateFileError(
            paths.config_dir / "broken.json",
            backup_path=paths.config_dir / "broken.json.corrupt.123",
        )

    with TestClient(app) as client:
        resp = client.get("/api/_test/corrupt")
        assert resp.status_code == 500
        detail = resp.json()["detail"]
        assert detail["code"] == "corrupt_state_file"
        assert detail["degraded"] is True
        assert detail["file"] == "broken.json"
        assert detail["backup"] == "broken.json.corrupt.123"


def test_workflow_service_delegates_to_discussion_service(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    app = create_app(paths)
    svc = app.state.workflow_service
    assert isinstance(svc.discussion_service, DiscussionService)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Disc Delegate", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        hist = client.get(f"/api/workspaces/{pid}/chat/history")
        assert hist.status_code == 200
        assert hist.json()["project_id"] == pid
        reset = client.post(f"/api/workspaces/{pid}/chat/reset")
        assert reset.status_code == 200
        assert reset.json()["accepted"] is True


def test_studio_service_lists_and_reads_documents(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_docs")
    ws.ensure_dirs()
    report = ws.reports_dir / "U1_INTAKE_REPORT.md"
    report.write_text("# 审题与数据核验\n\n## 背景\n核心数据已核验。\n", encoding="utf-8")

    listing = list_documents_payload("ws_docs", ws)
    assert listing["count"] >= 1
    assert "U1" in listing["stage_docs"]
    assert listing["stage_docs"]["U1"]["title"] == "审题与数据核验"

    content = read_document_content("ws_docs", ws, "work/reports/U1_INTAKE_REPORT.md")
    assert content["title"] == "审题与数据核验"
    assert "核心数据已核验" in content["content"]


def test_dotenv_delegation_preserves_env_precedence(tmp_path: Path, monkeypatch) -> None:
    paths = _paths(tmp_path)
    paths.env_file.write_text('VISION_API_KEY="from_dotenv"\nAMINER_API_KEY="aminer_dotenv"\n', encoding="utf-8")
    ws = WorkspacePaths(tmp_path / "ws_env")
    ws.ensure_dirs()
    ctx = MCPBridgeContext(unit="U1", workspace_root=ws.root, app_paths=paths)

    monkeypatch.delenv("AMINER_API_KEY", raising=False)
    assert _read_dotenv_secret(paths.env_file, "VISION_API_KEY") == "from_dotenv"
    assert _resolve_aminer_key(ctx) == "aminer_dotenv"

    monkeypatch.setenv("AMINER_API_KEY", "aminer_env_override")
    assert _resolve_aminer_key(ctx) == "aminer_env_override"
