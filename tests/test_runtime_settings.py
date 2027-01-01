"""Local runtime preferences, isolated provider probes and optional MATLAB integration."""
from pathlib import Path
import os
import sys

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.routes import runtime_settings
from core.contracts.app_paths import AppPaths
from core.figures.html_export import find_headless_browser
from core.mcp_bridge.server import build_zcode_mcp_entry
from core.runner import matlab_mcp
from core.runner.latex_runtime import find_xelatex
from core.runner.runtime_config import (
    RuntimeConfig, config_file, load_runtime, manual_executable, matlab_install, runtime_python,
)
from lib.utils.atomic_write import atomic_write_json


@pytest.fixture
def paths(tmp_path):
    return AppPaths(tmp_path / "example root")


def executable(folder: Path, name: str) -> Path:
    path = folder / (name + (".exe" if os.name == "nt" else ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"placeholder")
    path.chmod(0o755)
    return path


def fake_matlab(tmp_path: Path) -> Path:
    root = tmp_path / "MATLAB R2025a"
    exe = executable(root / "bin", "matlab")
    (root / "VersionInfo.xml").write_text("<release>R2025a</release>")
    return exe


def test_matlab_metadata_and_solver_only(paths, monkeypatch):
    exe = fake_matlab(paths.root)
    server = executable(paths.root, "matlab-mcp-server")
    monkeypatch.setenv("MATLAB_ROOT", str(exe.parent.parent))
    cfg = RuntimeConfig(matlab_mcp=str(server))
    assert matlab_install(cfg) == (str(exe.resolve()), "R2025a")
    assert matlab_install(RuntimeConfig(matlab=str(exe.parent.parent))) == matlab_install(cfg)
    assert matlab_install(RuntimeConfig(matlab=str(paths.root / "missing"))) == ("", "")
    work = paths.workspaces_dir / "some project"
    cfg_path = config_file(paths)
    atomic_write_json(cfg_path, cfg.model_dump())
    assert "matlab" not in build_zcode_mcp_entry(unit="U3", workspace_root=work, app_paths=paths)
    cfg.matlab_enabled = True
    atomic_write_json(cfg_path, cfg.model_dump())
    for unit in ("U1", "U2", "U3", "U4", "U5"):
        specs = build_zcode_mcp_entry(unit=unit, workspace_root=work, app_paths=paths)
        assert ("matlab" in specs) == (unit == "U3")
        assert f"nma_{unit.lower()}" in specs
        if unit == "U3":
            spec = specs["matlab"]
            assert spec["command"] == str(server)
            assert spec["cwd"] == str((work / "work").resolve())
            assert f"--matlab-root={exe.resolve().parent.parent}" in spec["args"]
            assert "--matlab-session-mode=new" in spec["args"]
            assert "--disable-telemetry=true" in spec["args"]
    server.unlink()
    assert matlab_mcp.solver_server(paths, work) is None


def test_manual_choices_reach_runtime_without_mutating_host(paths):
    original_path = os.environ.get("PATH")
    py = executable(paths.root / "Scripts", "python")
    tex = executable(paths.root / "bin", "xelatex")
    browser = executable(paths.root, "chrome")
    cfg = RuntimeConfig(python=str(py), xelatex=str(tex), browser=str(browser))
    atomic_write_json(config_file(paths), cfg.model_dump())
    assert runtime_python(paths) == str(py)
    assert find_xelatex(paths) == str(tex)
    assert find_headless_browser(paths) == str(browser)
    assert os.environ.get("PATH") == original_path
    assert runtime_python(AppPaths(paths.root / "another")) == sys.executable
    with pytest.raises(ValueError):
        manual_executable("python", str(browser))
    tex.unlink()
    assert find_xelatex(paths) is None


def test_runtime_save_conflict_invalid_paths_and_failed_mcp_preserve_settings(paths, monkeypatch):
    client = TestClient(create_app(paths))
    cfg = RuntimeConfig()
    url = "/api/studio/runtime"
    exe = fake_matlab(paths.root)
    before = client.get(url).json()
    assert before["settings"] == cfg.model_dump()
    assert "api_key" not in before and "env" not in before
    assert not config_file(paths).exists()
    for value in ("python --version", "//host/path", str(exe) + " -batch run", str(paths.root / "missing")):
        r = client.put(url, json={"key": "matlab", "value": value, "expected": before["settings"]})
        assert r.status_code == 422
    assert not config_file(paths).exists()
    body = {"key": "matlab", "value": str(exe.parent.parent), "expected": before["settings"]}
    assert client.put(url, json=body).status_code == 200
    assert client.put(url, json=body).status_code == 409
    saved = load_runtime(paths)
    assert saved.matlab == str(exe.resolve())
    def fail(*args):
        raise ValueError("handshake failed")
    monkeypatch.setattr(runtime_settings, "_handshake", fail)
    response = client.put(url, json={"key": "matlab_enabled", "value": True, "expected": saved.model_dump()})
    assert response.status_code == 422
    assert load_runtime(paths) == saved
    assert client.post(url + "/install", json={"expected": saved.model_dump(), "method": "custom"}).status_code == 422
    assert client.post(url + "/install", json={"expected": saved.model_dump(), "method": "source",
                                               "url": "https://invalid.local"}).status_code == 422
    response = client.put(url, json={"expected": saved.model_dump(), "key": "matlab", "value": ""})
    assert response.status_code == 200
    assert load_runtime(paths) == cfg


def test_broken_file_does_not_enable_mcp_or_get_overwritten(paths):
    cfg = config_file(paths)
    cfg.parent.mkdir(parents=True)
    cfg.write_bytes(b'{"matlab_enabled": true')
    assert not load_runtime(paths).matlab_enabled
    client = TestClient(create_app(paths))
    assert client.get("/api/studio/runtime").status_code == 409
    assert cfg.read_bytes() == b'{"matlab_enabled": true'


def test_install_fixed_sources_and_integrity_failure(paths, monkeypatch):
    monkeypatch.setattr(matlab_mcp.shutil, "which", lambda name: None)
    with pytest.raises(ValueError, match="Git"):
        matlab_mcp.install_server(paths, "source")
    def invalid(*args):
        raise ValueError("SHA-256")
    monkeypatch.setattr(matlab_mcp, "_release_bytes", invalid)
    with pytest.raises(ValueError, match="SHA-256"):
        matlab_mcp.install_server(paths, "release")
    assert not paths.config_dir.exists()
    monkeypatch.setattr(matlab_mcp, "_release_bytes", lambda progress: b"tested release")
    file = Path(matlab_mcp.install_server(paths, "release"))
    assert file.is_relative_to(paths.config_dir)
    assert file.read_bytes() == b"tested release"
    assert matlab_mcp.server_path(paths, RuntimeConfig()) == str(file)
    assert not load_runtime(paths).matlab_enabled


def test_scoped_discovery_selects_saved_secret_for_same_provider(paths, monkeypatch):
    client = TestClient(create_app(paths))
    url = "https://local.example/v1"
    payload = {"provider": {"apiType": "anthropic-messages", "modelId": "test-model", "baseUrl": url}}
    r = client.post("/api/model_profile", json={"profile": payload, "apiKey": "test-key-global"})
    assert r.status_code == 200
    r = client.post("/api/workspaces", data={"name": "one", "contest": "mcm"},
                    files=[("files", ("problem.txt", b"Problem statement", "text/plain"))])
    project = r.json()["workspace"]["project_id"]
    r = client.post(f"/api/workspaces/{project}/model_profile", json={"profile": payload, "apiKey": "test-key-local"})
    assert r.status_code == 200
    keys = []
    class Result:
        def to_dict(self):
            return {"ok": True, "models": []}
    def collect(**kwargs):
        keys.append(kwargs["api_key"])
        return Result()
    monkeypatch.setattr("api.routes.model_config.discover_models", collect)
    endpoint = "/api/model_config/models"
    for project_id in (project, ""):
        r = client.post(endpoint, json={"baseUrl": url, "projectId": project_id})
        assert r.status_code == 200
    assert keys == ["test-key-local", "test-key-global"]
    assert client.post(endpoint, json={"baseUrl": "https://other.example", "projectId": project}).status_code == 409
    assert len(keys) == 2


def test_standalone_host_vision_model_cannot_replace_selected_model(paths, monkeypatch):
    from core.contracts.schemas import ModelProfile
    from core.figures.vision_client import resolve_vision_config
    from api.services.provider_credentials import save_provider_credential

    for key in ("VISION_API_TYPE", "VISION_API_BASE", "VISION_API_KEY", "VISION_DISABLE"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("VISION_MODEL", "unbound-model")
    profile = ModelProfile()
    profile.provider.base_url = "https://example.test/v1"
    profile.provider.model_id = "selected-model"
    save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "test-provider-key")
    assert resolve_vision_config(paths, profile=profile).model_id == "selected-model"


def test_source_install_requires_pinned_commit_and_uses_local_go(paths, monkeypatch):
    from subprocess import CompletedProcess

    commands = []
    revision = "bad"
    def run(command, **kwargs):
        commands.append(command)
        if command[1] == "build":
            Path(command[command.index("-o") + 1]).write_bytes(b"test binary")
        return CompletedProcess(command, 0, stdout=revision.encode())

    monkeypatch.setattr(matlab_mcp.shutil, "which", lambda cmd: cmd)
    monkeypatch.setattr(matlab_mcp.subprocess, "run", run)
    with pytest.raises(ValueError, match="提交"):
        matlab_mcp.install_server(paths, "source")
    assert all(c[0] != "go" for c in commands)
    revision = matlab_mcp.COMMIT
    file = matlab_mcp.install_server(paths, "source")
    assert Path(file).read_bytes() == b"test binary"
    assert commands[-1][0:3] == ["go", "build", "-mod=readonly"]
    assert matlab_mcp.REPO + ".git" in commands[0]
    assert matlab_mcp.VERSION in commands[0]
