"""Tests for per-stage (U1..U5) and chat-subagent custom Base URL, API protocol, and bound API keys."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from api.app import create_app
from api.routes import model_config
from api.services import profile_transaction
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.patch.discussion_agent import DiscussionRequest, DiscussionSubAgent
from core.runner.profile_router import load_model_profile, resolve_discussion_route, resolve_unit_route
from core.runner.provider_credentials import resolve_route_credential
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


def _multi_route_profile() -> ModelProfile:
    return ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://anthropic.example",
            model_id="claude-sonnet-5",
        ),
        unit_model_overrides={
            "U1": ProviderConfig(
                id="u1",
                api_type="openai-chat-completions",
                base_url="https://openai.example/v1",
                model_id="gpt-6.2-sol",
            ),
            "U2": ProviderConfig(
                id="u2",
                api_type="anthropic-messages",
                base_url="https://anthropic.example",
                model_id="claude-opus-5.5",
            ),
        },
        chat_subagent_model="gemini-4-neon",
        chat_subagent_provider=ProviderConfig(
            id="chat",
            api_type="google-generative-ai",
            base_url="https://gemini.example/v1beta",
            model_id="gemini-4-neon",
        ),
    )


def test_multi_provider_save_masking_scope_enforcement_and_discovery(tmp_path: Path, monkeypatch) -> None:
    paths = _paths(tmp_path)
    app = create_app(paths)
    client = TestClient(app)
    profile = _multi_route_profile()

    # 1. Saving distinct U1/chat endpoints without their API keys fails closed with HTTP 409.
    denied = client.post(
        "/api/model_profile",
        json={
            "profile": profile.model_dump(by_alias=True, mode="json"),
            "apiKey": "sk-primary-1111",
        },
    )
    assert denied.status_code == 409

    # 2. Providing routeApiKeys for U1 and chat succeeds atomically; no plaintext keys in model_profile.json.
    ok = client.post(
        "/api/model_profile",
        json={
            "profile": profile.model_dump(by_alias=True, mode="json"),
            "apiKey": "sk-primary-1111",
            "routeApiKeys": {
                "U1": "sk-openai-u1-2222",
                "chat": "sk-gemini-chat-3333",
            },
        },
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["api_key_bound"] is True
    assert body["api_key_masked"] == "sk-p...1111"
    rc = body["route_credentials"]
    assert rc["U1"]["api_key_bound"] is True
    assert rc["U1"]["api_key_masked"] == "sk-o...2222"
    assert rc["U1"]["uses_custom_endpoint"] is True
    assert rc["chat"]["api_key_bound"] is True
    assert rc["chat"]["api_key_masked"] == "sk-g...3333"
    assert rc["chat"]["uses_custom_endpoint"] is True
    assert rc["U2"]["uses_custom_endpoint"] is False
    assert rc["U2"]["effective_bound"] is True

    profile_raw = paths.model_profile_file.read_text(encoding="utf-8")
    for secret in ("sk-primary-1111", "sk-openai-u1-2222", "sk-gemini-chat-3333"):
        assert secret not in profile_raw

    # 3. Updating U1 model on the SAME endpoint without re-entering U1 key succeeds smoothly.
    same_url_update = profile.model_copy(deep=True)
    same_url_update.unit_model_overrides["U1"].model_id = "gpt-6.2-sol-preview"
    r_reuse = client.post(
        "/api/model_profile",
        json={"profile": same_url_update.model_dump(by_alias=True, mode="json")},
    )
    assert r_reuse.status_code == 200

    # 4. Changing U1 baseUrl without providing a new U1 key is rejected with HTTP 409.
    changed_u1 = profile.model_copy(deep=True)
    changed_u1.unit_model_overrides["U1"].base_url = "https://other-openai.example/v1"
    r_changed = client.post(
        "/api/model_profile",
        json={"profile": changed_u1.model_dump(by_alias=True, mode="json")},
    )
    assert r_changed.status_code == 409

    # 5. Model discovery with routeSlot="U1" reuses U1's bound key ONLY on U1's exact endpoint.
    seen_calls: list[dict[str, str]] = []

    class _FakeDiscovery:
        def to_dict(self) -> dict[str, Any]:
            return {"ok": True, "models": ["gpt-6.2-sol"]}

    def fake_discover(*, base_url: str, api_type: str, api_key: str, proxy=None):
        seen_calls.append({"base_url": base_url, "api_type": api_type, "api_key": api_key})
        return _FakeDiscovery()

    monkeypatch.setattr(model_config, "discover_models", fake_discover)
    r_disc_ok = client.post(
        "/api/model_config/models",
        json={
            "baseUrl": "https://openai.example/v1/",
            "apiType": "openai-chat-completions",
            "apiKey": "",
            "routeSlot": "U1",
        },
    )
    assert r_disc_ok.status_code == 200
    assert seen_calls[-1]["api_key"] == "sk-openai-u1-2222"

    r_disc_deny = client.post(
        "/api/model_config/models",
        json={
            "baseUrl": "https://attacker.example/v1",
            "apiType": "openai-chat-completions",
            "apiKey": "",
            "routeSlot": "U1",
        },
    )
    assert r_disc_deny.status_code == 409
    assert len(seen_calls) == 1


def test_runtime_engine_and_discussion_resolve_distinct_slot_credentials(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    app = create_app(paths)
    client = TestClient(app)
    profile = _multi_route_profile()

    resp = client.post(
        "/api/model_profile",
        json={
            "profile": profile.model_dump(by_alias=True, mode="json"),
            "apiKey": "sk-primary-1111",
            "routeApiKeys": {
                "U1": "sk-openai-u1-2222",
                "chat": "sk-gemini-chat-3333",
            },
        },
    )
    assert resp.status_code == 200
    loaded = load_model_profile(paths)

    u1_route = resolve_unit_route(loaded, "U1")
    u2_route = resolve_unit_route(loaded, "U2")
    chat_route = resolve_discussion_route(loaded)

    assert u1_route.provider.model_id == "gpt-6.2-sol"
    assert u1_route.provider.api_type == "openai-chat-completions"
    assert u1_route.provider.base_url == "https://openai.example/v1"
    assert u2_route.provider.model_id == "claude-opus-5.5"
    assert u2_route.provider.base_url == "https://anthropic.example"
    assert chat_route.provider.model_id == "gemini-4-neon"
    assert chat_route.provider.api_type == "google-generative-ai"
    assert chat_route.provider.base_url == "https://gemini.example/v1beta"

    assert (
        resolve_route_credential(paths, loaded, u1_route.provider.api_type, u1_route.provider.base_url, route_slot="U1")
        == "sk-openai-u1-2222"
    )
    assert (
        resolve_route_credential(paths, loaded, u2_route.provider.api_type, u2_route.provider.base_url, route_slot="U2")
        == "sk-primary-1111"
    )
    assert (
        resolve_route_credential(
            paths, loaded, chat_route.provider.api_type, chat_route.provider.base_url, route_slot="chat"
        )
        == "sk-gemini-chat-3333"
    )

    # Verify OrchestratorEngine and DiscussionSubAgent dispatch the exact per-slot key & endpoint.
    ws = WorkspacePaths(tmp_path / "ws_multi")
    ws.ensure_dirs()
    observed: list[tuple[str, str, str, str]] = []

    def fake_turn(**kw: Any) -> TurnResult:
        r = kw["route"]
        unit_tag = kw.get("unit") or "chat"
        observed.append((kw.get("unit", ""), r.provider.model_id, r.provider.base_url, kw["api_key"]))
        default_home = ws.zcode_home_dir / f"home_{unit_tag}"
        default_home.mkdir(parents=True, exist_ok=True)
        return TurnResult(0, "s1", kw.get("home_dir") or default_home, "custom", "ok", 0.01)

    engine = OrchestratorEngine(
        ws,
        loaded,
        "sk-primary-1111",
        app_paths=paths,
        turn_executor=fake_turn,
        gate_runner=lambda w, u, **kw: MechanicalGateResult(u, True, "pass", False),
    )
    engine.run_unit("U1", confirm_mode="auto", skip_ai_judges=True)
    engine.run_unit("U2", confirm_mode="auto", skip_ai_judges=True)

    sub = DiscussionSubAgent(ws, loaded, "sk-primary-1111", app_paths=paths, turn_executor=fake_turn)
    sub.chat(DiscussionRequest(message="解释一下第一问"))

    assert observed[0] == ("U1", "gpt-6.2-sol", "https://openai.example/v1", "sk-openai-u1-2222")
    assert observed[1] == ("U2", "claude-opus-5.5", "https://anthropic.example", "sk-primary-1111")
    assert observed[2][1:] == ("gemini-4-neon", "https://gemini.example/v1beta", "sk-gemini-chat-3333")


def test_multi_route_transaction_rolls_back_env_and_profile_on_write_failure(tmp_path: Path, monkeypatch) -> None:
    paths = _paths(tmp_path)
    client = TestClient(create_app(paths))
    base = ModelProfile(
        provider=ProviderConfig(
            api_type="anthropic-messages",
            base_url="https://anthropic.example",
            model_id="claude-sonnet-5",
        )
    )
    assert client.post(
        "/api/model_profile",
        json={"profile": base.model_dump(by_alias=True, mode="json"), "apiKey": "sk-initial-0000"},
    ).status_code == 200
    orig_profile = paths.model_profile_file.read_bytes()
    orig_env = paths.env_file.read_bytes()

    def boom(_p, _paths):
        raise OSError("disk full")

    monkeypatch.setattr(profile_transaction, "save_model_profile", boom)
    updated = _multi_route_profile()
    res = client.post(
        "/api/model_profile",
        json={
            "profile": updated.model_dump(by_alias=True, mode="json"),
            "routeApiKeys": {"U1": "sk-u1-should-rollback", "chat": "sk-chat-should-rollback"},
        },
    )
    assert res.status_code == 500
    assert paths.model_profile_file.read_bytes() == orig_profile
    assert paths.env_file.read_bytes() == orig_env
