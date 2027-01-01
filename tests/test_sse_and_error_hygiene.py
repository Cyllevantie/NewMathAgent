"""Tests for SSE backpressure accounting, subscriber caps, coalescing, and API error hygiene."""

from __future__ import annotations

import asyncio
import shutil
import threading
import time
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.services.model_discovery import discover_models
from api.services.provider_credentials import save_provider_credential
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.runner.profile_router import save_model_profile


def test_sse_backpressure_counts_exact_drops_with_zero_loop_exceptions() -> None:
    """With maxsize=1 and 100 published frames, exactly 99 are dropped with zero loop callback exceptions."""

    async def _exercise() -> tuple[int, int, list[dict[str, Any]], str]:
        loop = asyncio.get_running_loop()
        loop_errors: list[dict[str, Any]] = []
        loop.set_exception_handler(lambda _lp, ctx: loop_errors.append(dict(ctx)))

        hub = SSEHub(max_queue_size=1)
        gen = hub.subscribe(
            "proj_bp",
            initial_events=[("snapshot", {"ok": True})],
            heartbeat_s=5.0,
            maxsize=1,
        )

        # Consume the initial snapshot so subscribe() is registered and paused before queue.get().
        init_frame = await gen.__anext__()
        assert "event: snapshot" in init_frame
        assert hub.subscriber_count("proj_bp") == 1

        # Blast 100 frames from a background thread while the subscriber queue has maxsize=1.
        def _burst() -> None:
            for idx in range(100):
                hub.publish("proj_bp", "unit_status", {"seq": idx})

        worker = threading.Thread(target=_burst)
        worker.start()
        worker.join(timeout=5.0)
        # Allow all 100 call_soon_threadsafe callbacks to run on the event loop.
        await asyncio.sleep(0.05)

        first_frame = await asyncio.wait_for(gen.__anext__(), timeout=2.0)
        await gen.aclose()
        assert hub.subscriber_count("proj_bp") == 0
        return hub.dropped_count, hub.dropped_count_for("proj_bp"), loop_errors, first_frame

    total_dropped, proj_dropped, errors, frame = asyncio.run(_exercise())
    assert errors == []
    assert total_dropped == 99
    assert proj_dropped == 99
    assert "event: unit_status" in frame
    assert '"seq": 0' in frame


def test_sse_subscriber_cap_and_high_frequency_coalescing() -> None:
    """Enforce per-project subscriber cap via oldest-eviction and coalesce rapid telemetry bursts."""

    async def _exercise() -> tuple[int, int, int, list[str]]:
        hub = SSEHub(max_subscribers_per_project=2, coalesce_interval_s=0.5)
        gens = [hub.subscribe("proj_cap", heartbeat_s=5.0) for _ in range(3)]
        tasks = [asyncio.create_task(g.__anext__()) for g in gens]
        await asyncio.sleep(0.03)

        # Third subscriber must evict the first so active count stays capped at 2.
        assert hub.subscriber_count("proj_cap") == 2
        assert hub.evicted_count == 1
        with pytest.raises(StopAsyncIteration):
            await tasks[0]

        # Burst 10 telemetry events inside coalesce window -> only 1 delivered, 9 coalesced.
        for idx in range(10):
            hub.publish("proj_cap", "telemetry", {"step": idx})
        # Critical unit_status events must never be coalesced.
        hub.publish("proj_cap", "unit_status", {"unit": "U1", "status": "passed"})

        f1 = await asyncio.wait_for(tasks[1], timeout=2.0)
        f2 = await asyncio.wait_for(gens[1].__anext__(), timeout=2.0)
        for g in gens[1:]:
            await g.aclose()
        tasks[2].cancel()
        try:
            await tasks[2]
        except BaseException:
            pass
        return hub.coalesced_count, hub.evicted_count, hub.subscriber_count("proj_cap"), [f1, f2]

    coalesced, evicted, remaining, frames = asyncio.run(_exercise())
    assert coalesced == 9
    assert evicted == 1
    assert remaining == 0
    assert "event: telemetry" in frames[0]
    assert "event: unit_status" in frames[1]


def test_api_errors_do_not_leak_internal_exception_class_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Workflow failures, model test errors, and model discovery errors emit stable human text without class names."""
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
    save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "sk-key")

    app = create_app(paths)
    published: list[tuple[str, dict[str, Any]]] = []
    done = threading.Event()
    orig_publish = app.state.sse_hub.publish

    def capture(pid: str, ev: str, data: dict[str, Any]) -> None:
        published.append((ev, data))
        orig_publish(pid, ev, data)
        if ev == "workflow_done":
            done.set()

    monkeypatch.setattr(app.state.sse_hub, "publish", capture)

    import api.services.workflow_hooks as wh

    class _ExplodingEngine:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("secret internal stack failure")

    monkeypatch.setattr(wh, "OrchestratorEngine", _ExplodingEngine)

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Error Hygiene", "contest": "mcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        assert client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1"}).status_code == 200
        assert done.wait(timeout=5.0)
        failed_events = [d for ev, d in published if ev == "unit_status" and d.get("status") == "failed"]
        assert failed_events
        assert failed_events[0]["error_code"] == "workflow_execution_failed"
        assert "RuntimeError" not in failed_events[0]["error"]

        # Model connection test error must not leak exception type names.
        monkeypatch.setattr("core.runner.zcode_runner.ZCodeRunner", _ExplodingEngine)
        r_test = client.post(
            "/api/model_config/test",
            json={"baseUrl": "https://api.example.com", "apiType": "anthropic-messages", "modelId": "claude-sonnet-5", "apiKey": "k"},
        )
        assert r_test.status_code == 200
        body = r_test.json()
        assert body["ok"] is False
        assert body["error_code"] == "model_test_start_failed"
        assert "RuntimeError" not in body["error"]

    # Model discovery network error must not leak httpx exception class names.
    class _FailingClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, *args, **kwargs):
            raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(httpx, "Client", _FailingClient)
    disc = discover_models(base_url="https://api.example.com/v1", api_type="openai-chat-completions", api_key="k")
    assert disc.ok is False
    assert "ConnectError" not in disc.error
