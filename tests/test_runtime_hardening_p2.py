"""Tests for dynamic CORS/Origin port unification, single-worker guard, readiness probes, and .env ACLs."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import __main__ as api_main
from api.app import create_app
from api.local_access import build_cors_origins, require_single_worker, resolve_allowed_ports
from api.services.env_store import write_secret
from core.contracts.app_paths import AppPaths
from runtime import launch


def test_dynamic_service_port_unifies_cors_and_local_origin_middleware(tmp_path: Path) -> None:
    """Shifted service ports (e.g., 8005) are consistently allowed by both CORS and LocalOnlyMiddleware."""
    paths = AppPaths(root=tmp_path / "app")
    app = create_app(paths, service_port=8005)

    assert resolve_allowed_ports(8005) == frozenset({5173, 8005})
    assert "http://127.0.0.1:8005" in build_cors_origins(8005)
    assert "http://localhost:8005" in build_cors_origins(8005)
    assert "http://[::1]:8005" in build_cors_origins(8005)
    assert "http://127.0.0.1:8000" not in app.state.cors_origins

    with TestClient(app) as client:
        ok = client.get("/api/health/live", headers={"origin": "http://127.0.0.1:8005"})
        assert ok.status_code == 200
        assert ok.headers.get("access-control-allow-origin") == "http://127.0.0.1:8005"

        denied = client.get(
            "/api/health/live",
            headers={"origin": "http://127.0.0.1:8000", "x-request-id": "req-deny-check"},
        )
        assert denied.status_code == 403
        assert denied.headers.get("x-request-id") == "req-deny-check"


def test_single_worker_guard_rejects_multi_worker_in_cli_and_env() -> None:
    """Reject --workers > 1 and multi-worker env vars across both launcher and api.__main__."""
    assert require_single_worker(1, env={}) == 1
    with pytest.raises(ValueError):
        require_single_worker(2, env={})
    with pytest.raises(ValueError):
        require_single_worker(None, env={"NMA_WORKERS": "4"})
    with pytest.raises(ValueError):
        require_single_worker(None, env={"WEB_CONCURRENCY": "2"})

    assert launch.main(["--workers", "2", "--check-only"]) == 2
    assert api_main.main(["--workers", "2"]) == 2


def test_health_splits_liveness_and_readiness_with_503_on_missing_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Liveness stays 200 while readiness returns 503 and /api/health reports degraded when runtime is unavailable."""
    # Healthy case against real repository AppPaths (contains embedded zcode-nma.cjs).
    repo_paths = AppPaths.default()
    with TestClient(create_app(repo_paths)) as healthy_client:
        assert healthy_client.get("/api/health/live").status_code == 200
        r_ready = healthy_client.get("/api/health/ready")
        assert r_ready.status_code == 200
        assert r_ready.json()["ready"] is True and r_ready.json()["status"] == "ok"
        r_health = healthy_client.get("/api/health")
        assert r_health.status_code == 200 and r_health.json()["status"] == "ok"

    # Broken runtime case: detect_zcode_runtime raises FileNotFoundError.
    import api.app as api_app_mod

    def missing_runtime(_paths):
        raise FileNotFoundError("zcode bundle missing")

    monkeypatch.setattr(api_app_mod, "detect_zcode_runtime", missing_runtime)
    paths = AppPaths(root=tmp_path / "broken")
    with TestClient(create_app(paths)) as broken_client:
        assert broken_client.get("/api/health/live").status_code == 200
        r_ready = broken_client.get("/api/health/ready")
        assert r_ready.status_code == 503
        body = r_ready.json()
        assert body["ready"] is False and body["status"] == "unready"
        assert body["checks"]["zcode_runtime"]["ok"] is False

        r_health = broken_client.get("/api/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "degraded"
        assert r_health.json()["ready"] is False


def test_env_secret_permissions_are_restricted_and_not_downloadable(tmp_path: Path) -> None:
    """Writing .env tightens file ACL/mode and HTTP static/artifact routes never expose .env."""
    paths = AppPaths(root=tmp_path / "sec")
    paths.web_dist_dir.mkdir(parents=True, exist_ok=True)
    (paths.web_dist_dir / "index.html").write_text("<html><body>SPA</body></html>", encoding="utf-8")

    env_path = write_secret("ZCODE_API_KEY", "sk-secret-acl-check", paths)
    assert env_path.is_file()
    if os.name == "nt":
        proc = subprocess.run(["icacls", str(env_path)], capture_output=True, text=True, check=False, timeout=10)
        assert proc.returncode == 0
        out = proc.stdout
        assert "(I)" not in out
        assert "Everyone" not in out
    else:
        assert stat.S_IMODE(env_path.stat().st_mode) == 0o600

    with TestClient(create_app(paths)) as client:
        pid = client.post("/api/workspaces", json={"name": "Env Guard", "contest": "mcm"}).json()["workspace"]["project_id"]
        r_spa = client.get("/.env")
        assert "sk-secret-acl-check" not in r_spa.text
        r_dl = client.get(f"/api/workspaces/{pid}/artifacts/download", params={"path": "../../../.env"})
        assert r_dl.status_code == 400
        assert "sk-secret-acl-check" not in r_dl.text


def test_launcher_module_imports_before_reexec_without_starlette() -> None:
    """runtime.launch must import cleanly without starlette so _reexec_if_needed can locate project Python."""
    import sys

    repo_root = AppPaths.default().root
    probe = (
        "import sys\n"
        "class _Block:\n"
        "    def find_spec(self, name, path, target=None):\n"
        "        if name == 'starlette' or name.startswith('starlette.'):\n"
        "            raise ModuleNotFoundError('No module named starlette')\n"
        "        return None\n"
        "sys.meta_path.insert(0, _Block())\n"
        "import runtime.launch\n"
        "print('IMPORT_OK')\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr
    assert "IMPORT_OK" in proc.stdout
