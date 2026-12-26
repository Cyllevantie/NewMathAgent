"""Regression tests for Phase A P0 security, concurrency, pipe-deadlock, and contract fixes."""

from __future__ import annotations

import io
import os
import sys
import threading
import zipfile
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.workspace.manager import UploadedFile
from core.contracts.schemas import ProxyConfig
from core.figures.vision_client import VisionEndpointConfig, review_image_with_vision
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.figure_studio_tools import handle_render_html_figure
from core.mcp_bridge.tools.literature_tools import handle_web_read
from core.runner.subprocess_utils import run_cancellable_subprocess
from core.workspace.paths import WorkspacePathViolationError


def _make_app(tmp_path: Path):
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    paths.workspaces_dir.mkdir(parents=True, exist_ok=True)
    return create_app(paths), paths


def test_run_cancellable_subprocess_drains_large_stdout_without_pipe_deadlock(tmp_path: Path) -> None:
    """Emitting >256 KiB to stdout + stderr must complete quickly without deadlocking OS pipes."""
    script = (
        "import sys; "
        "sys.stdout.write('A' * 200000); "
        "sys.stderr.write('B' * 200000); "
        "sys.stdout.flush(); sys.stderr.flush()"
    )
    rc, out, err = run_cancellable_subprocess(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        env=dict(os.environ),
        timeout_s=15.0,
    )
    assert rc == 0
    assert len(out) == 200_000
    assert len(err) == 200_000


def test_delete_workspace_rejects_active_operation_and_allows_when_idle(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Delete Guard", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        op = app.state.run_coordinator.begin_operation(pid, "discussion_chat", exclusive=False)
        try:
            blocked = client.delete(f"/api/workspaces/{pid}")
            assert blocked.status_code == 409
        finally:
            app.state.run_coordinator.end_operation(op, ok=True)

        ok = client.delete(f"/api/workspaces/{pid}")
        assert ok.status_code == 200
        assert ok.json()["deleted"] is True


def test_concurrent_discussion_operation_rejected_with_409(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Disc Lock", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        op = app.state.run_coordinator.begin_discussion_operation(pid, "discussion_chat", emit_sse=False)
        assert op is not None
        try:
            assert app.state.run_coordinator.begin_discussion_operation(pid, "discussion_commit", emit_sse=False) is None
            r_chat = client.post(f"/api/workspaces/{pid}/chat", json={"message": "并发提问"})
            assert r_chat.status_code == 409
            r_commit = client.post(f"/api/workspaces/{pid}/chat/commit", json={"proposal_id": "p1", "approved": True})
            assert r_commit.status_code == 409
            r_reset = client.post(f"/api/workspaces/{pid}/chat/reset")
            assert r_reset.status_code == 409
        finally:
            app.state.run_coordinator.end_operation(op, ok=True, emit_sse=False)


def test_mcp_web_read_blocks_loopback_and_private_ips(tmp_path: Path) -> None:
    ctx = MCPBridgeContext(unit="U1", workspace_root=tmp_path)
    for bad_url in (
        "http://127.0.0.1:8000/api/studio/dirs",
        "http://localhost:8000/api/health/live",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/secret",
        "http://[::1]:8000/",
        "https://user:pass@example.org/",
    ):
        res = handle_web_read(ctx, {"url": bad_url})
        assert res["ok"] is False


def test_mcp_render_html_figure_rejects_template_traversal_and_outside_work(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    ws = app.state.workspace_manager.workspace_paths(
        app.state.workspace_manager.create_workspace(name="Fig Sec", contest="mcm", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")]).project_id
    )
    ctx = MCPBridgeContext(unit="U4", workspace_root=ws.root)
    bad_tpl = handle_render_html_figure(ctx, {"out_pdf": "work/figures/a.pdf", "template_id": "../../config/secret"})
    assert bad_tpl["ok"] is False
    with pytest.raises(WorkspacePathViolationError):
        handle_render_html_figure(ctx, {"out_pdf": "work/../.workspace/evil.pdf", "template_id": "roadmap_pipeline"})


def test_studio_open_location_blocks_app_root_env_and_root_output_dir(tmp_path: Path) -> None:
    app, paths = _make_app(tmp_path)
    (paths.root / ".env").write_text("ZCODE_API_KEY=secret\n", encoding="utf-8")
    with TestClient(app) as client:
        r_env = client.post("/api/studio/open-location", json={"path": str(paths.root / ".env"), "dry_run": True})
        assert r_env.status_code == 403
        drive_root = Path(tmp_path).anchor
        r_root = client.post("/api/studio/settings", json={"default_output_dir": drive_root})
        assert r_root.status_code == 400


def test_import_workspace_zip_rejects_symlink_entry(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        info = zipfile.ZipInfo("evil_link.txt")
        info.external_attr = (0o120777 << 16)
        zf.writestr(info, "/etc/passwd")
    buf.seek(0)
    with TestClient(app) as client:
        resp = client.post(
            "/api/workspaces/import",
            files={"archive": ("bad.zip", buf.getvalue(), "application/zip")},
            data={"name": "BadZip", "contest": "mcm"},
        )
        assert resp.status_code == 400


def test_vision_client_honors_proxy_config_when_creating_httpx_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    png = tmp_path / "sample.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    captured: list[dict] = []

    class _FakeClient:
        def __init__(self, **kwargs):
            captured.append(kwargs)

        def build_request(self, method, url, headers=None, json=None):
            return httpx.Request(method, url, headers=headers, json=json)

        def send(self, request, follow_redirects=False):
            assert follow_redirects is False
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": '{"verdict": "pass", "issues": []}'}}]},
            )

        def close(self):
            pass

    monkeypatch.setattr(httpx, "Client", _FakeClient)
    cfg = VisionEndpointConfig(
        api_type="openai-chat-completions",
        base_url="https://api.example.invalid/v1",
        model_id="v1",
        api_key="k",
        proxy=ProxyConfig(mode="custom", https_proxy="http://127.0.0.1:7890"),
    )
    code, issues = review_image_with_vision(png, config=cfg)
    assert code == 0
    assert issues == []
    assert len(captured) == 1
    assert captured[0]["trust_env"] is False
    assert captured[0]["follow_redirects"] is False
    assert "https://" in captured[0]["mounts"]
