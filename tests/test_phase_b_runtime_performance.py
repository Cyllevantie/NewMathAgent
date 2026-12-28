"""Regression tests for Phase B runtime performance, concurrency locks, ASGI middleware, and launcher parity."""

from __future__ import annotations

import asyncio
import gc
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import _READINESS_PY_PACKAGES, create_app
from api.local_access import LocalOnlyMiddleware
from api.services.sse_hub import SSEHub
from core.context.run_log import RunLogStore
from core.context.telemetry import TelemetryStep, TelemetryStore
from core.contracts.app_paths import AppPaths
from core.runner.doctor import REQUIRED_PY_PACKAGES
from core.workspace.locks import _WORKSPACE_LOCKS, workspace_lock_for
from runtime.launch import _format_http_url


def test_run_log_store_cached_sequence_and_reopen(tmp_path: Path) -> None:
    log_file = tmp_path / "run.log.jsonl"
    store = RunLogStore(log_file)
    for idx in range(1, 151):
        rec = store.append(unit="U1", message=f"line {idx}")
        assert rec["seq"] == idx
    # Reopen a fresh store on the same file; tail-seek must resume at 151.
    store2 = RunLogStore(log_file)
    rec151 = store2.append(unit="U2", message="after reopen")
    assert rec151["seq"] == 151
    entries, last_seq = store2.read(after_seq=148)
    assert last_seq == 151
    assert [e["seq"] for e in entries] == [149, 150, 151]


def test_workspace_lock_weakref_eviction_and_reentrancy(tmp_path: Path) -> None:
    ws_dir = tmp_path / "ws_ephemeral"
    ws_dir.mkdir()
    lock = workspace_lock_for(ws_dir)
    with lock:
        with lock:
            assert ws_dir.resolve() in _WORKSPACE_LOCKS
    del lock
    gc.collect()
    assert ws_dir.resolve() not in _WORKSPACE_LOCKS


def test_telemetry_badge_summary_sidecar_cache_and_single_scan_lobby(tmp_path: Path) -> None:
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    paths.workspaces_dir.mkdir(parents=True, exist_ok=True)
    app = create_app(paths)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Perf Lobby", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        tstore = TelemetryStore(ws.telemetry_steps_jsonl, project_id=pid)
        tstore.append(
            TelemetryStep(
                project_id=pid,
                unit="U1",
                role="primary",
                input_tokens=10_000,
                cache_read_tokens=8_000,
                output_tokens=1_200,
                cache_status="reported",
            )
        )
        badge1 = tstore.read_badge_summary()
        assert badge1["weighted_hit_rate"] == 0.8
        assert tstore.summary_file.is_file()
        badge2 = tstore.read_badge_summary()
        assert badge2 == badge1

        listing = client.get("/api/workspaces").json()
        assert listing["counts"]["all"] == 1
        assert listing["counts"]["competition"] == 1
        assert listing["items"][0]["telemetry_summary"]["weighted_hit_rate"] == 0.8


def test_local_only_middleware_is_pure_asgi_and_sse_close_all() -> None:
    from starlette.middleware.base import BaseHTTPMiddleware

    assert not issubclass(LocalOnlyMiddleware, BaseHTTPMiddleware)

    async def _exercise() -> int:
        hub = SSEHub()
        got: list[str] = []

        async def _reader():
            async for frame in hub.subscribe("p1", heartbeat_s=10.0):
                got.append(frame)

        task = asyncio.create_task(_reader())
        await asyncio.sleep(0.02)
        closed = hub.close_all()
        await asyncio.wait_for(task, timeout=1.0)
        return closed

    assert asyncio.run(_exercise()) == 1


def test_readiness_doctor_package_parity_and_ipv6_url() -> None:
    assert _READINESS_PY_PACKAGES == REQUIRED_PY_PACKAGES
    assert _format_http_url("127.0.0.1", 8000) == "http://127.0.0.1:8000"
    assert _format_http_url("::1", 8000) == "http://[::1]:8000"
