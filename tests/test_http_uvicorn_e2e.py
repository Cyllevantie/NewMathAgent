"""Real-uvicorn HTTP + SSE end-to-end tests (marked slow)."""

from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import httpx
import pytest

from core.contracts.app_paths import AppPaths
from core.orchestrator.ledger import UnitLedger
from core.runner.task_registry import terminate_pid_tree
from core.workspace.paths import WorkspacePaths

_SERVER_SCRIPT = """
import sys
from pathlib import Path
import uvicorn
from api.app import create_app
from core.contracts.app_paths import AppPaths

root = Path(sys.argv[1])
port = int(sys.argv[2])
app = create_app(AppPaths(root=root), service_port=port)
uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
"""


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _seed_isolated_app(tmp_path: Path) -> Path:
    repo = AppPaths.default()
    app_root = tmp_path / "e2e_app"
    paths = AppPaths(root=app_root)
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    if repo.model_profile_example_file.is_file():
        shutil.copy2(repo.model_profile_example_file, paths.model_profile_example_file)
    if repo.custom_zcode_entry.is_file():
        paths.runtime_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.custom_zcode_entry, paths.custom_zcode_entry)
    if repo.builtin_provider_config.is_file():
        paths.builtin_provider_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.builtin_provider_config, paths.builtin_provider_config)
    return app_root


def _wait_for_ready(base_url: str, timeout_s: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_s
    last_err = ""
    while time.monotonic() < deadline:
        try:
            r = httpx.get(f"{base_url}/api/health/ready", timeout=1.5)
            if r.status_code == 200 and r.json().get("ready") is True:
                return
            last_err = f"status={r.status_code} body={r.text[:200]}"
        except Exception as exc:
            last_err = str(exc)
        time.sleep(0.2)
    raise AssertionError(f"uvicorn server did not become ready in {timeout_s}s: {last_err}")


@pytest.mark.slow
def test_real_uvicorn_http_run_cancel_and_sse_workflow_done(tmp_path: Path) -> None:
    """Boot a real uvicorn HTTP server, stream SSE over TCP, run and cancel a real ZCode turn."""
    from test_zcode_runtime_smoke import _MockAnthropicServer, _anthropic_sse_text

    repo_root = AppPaths.default().root
    app_root = _seed_isolated_app(tmp_path)
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"

    env = dict(**{k: v for k, v in __import__("os").environ.items()})
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(repo_root)
    env["NMA_PORT"] = str(port)

    server_proc = subprocess.Popen(
        [sys.executable, "-c", _SERVER_SCRIPT, str(app_root), str(port)],
        cwd=str(repo_root),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    release_mock = threading.Event()
    mock_hit = threading.Event()

    def slow_reply(_idx: int, _req: dict[str, Any]) -> bytes:
        mock_hit.set()
        release_mock.wait(timeout=45.0)
        return _anthropic_sse_text("done")

    try:
        _wait_for_ready(base_url, timeout_s=20.0)

        # Verify dynamic CORS allows the ephemeral port.
        cors_resp = httpx.get(f"{base_url}/api/health/live", headers={"Origin": base_url}, timeout=3.0)
        assert cors_resp.status_code == 200
        assert cors_resp.headers.get("access-control-allow-origin") == base_url

        with _MockAnthropicServer(slow_reply) as mock:
            client = httpx.Client(base_url=base_url, timeout=15.0)
            try:
                # Save bound profile pointing to local mock Anthropic SSE server.
                profile_payload = {
                    "profile": {
                        "provider": {
                            "id": "e2e-mock",
                            "apiType": "anthropic-messages",
                            "baseUrl": mock.base_url,
                            "modelId": "claude-sonnet-4-5",
                            "contextWindow": 500_000,
                        },
                        "proxy": {"mode": "direct"},
                    },
                    "apiKey": "sk-e2e-local",
                }
                r_prof = client.post("/api/model_profile", json=profile_payload)
                assert r_prof.status_code == 200, r_prof.text

                r_ws = client.post("/api/workspaces", data={"name": "HTTP E2E", "contest": "mcm"},
                files=[("files", ("problem.txt", b"Problem statement", "text/plain"))])
                assert r_ws.status_code == 200, r_ws.text
                pid = r_ws.json()["workspace"]["project_id"]

                sse_events: list[tuple[str, dict[str, Any]]] = []
                done_event = threading.Event()
                sse_ready = threading.Event()

                def _read_sse() -> None:
                    try:
                        with httpx.Client(base_url=base_url, timeout=None) as stream_client:
                            with stream_client.stream("GET", f"/api/workspaces/{pid}/events") as resp:
                                current_ev = ""
                                for line in resp.iter_lines():
                                    if line.startswith("event:"):
                                        current_ev = line.split(":", 1)[1].strip()
                                    elif line.startswith("data:"):
                                        raw = line.split(":", 1)[1].strip()
                                        parsed = json.loads(raw)
                                        sse_events.append((current_ev, parsed))
                                        if current_ev == "snapshot":
                                            sse_ready.set()
                                        if current_ev == "workflow_done":
                                            done_event.set()
                                            return
                    except httpx.HTTPError:
                        return

                sse_thread = threading.Thread(target=_read_sse, daemon=True)
                sse_thread.start()
                assert sse_ready.wait(timeout=10.0)

                r_run = client.post(
                    f"/api/workspaces/{pid}/run",
                    json={"start_unit": "U1", "u1_confirm_mode": "auto"},
                )
                assert r_run.status_code == 200 and r_run.json()["accepted"] is True
                assert mock_hit.wait(timeout=45.0), f"Mock LLM not reached; sse_events={sse_events}"

                # Cancel the live real-ZCode run over HTTP and wait for SSE workflow_done.
                r_cancel = client.post(f"/api/workspaces/{pid}/cancel")
                assert r_cancel.status_code == 200
                assert r_cancel.json()["cancelled"] is True
                assert done_event.wait(timeout=10.0)
                sse_thread.join(timeout=3.0)

                done_frames = [p for ev, p in sse_events if ev == "workflow_done"]
                assert done_frames and done_frames[-1]["payload"].get("cancelled") is True

                ws = WorkspacePaths(app_root / "workspaces" / pid)
                assert not ws.run_lock_file.exists()
                assert UnitLedger(ws).get("U1").status == "cancelled"
            finally:
                client.close()
    finally:
        release_mock.set()
        terminate_pid_tree(server_proc.pid)
        try:
            server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_proc.kill()
