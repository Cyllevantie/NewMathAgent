from __future__ import annotations

import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from api.local_access import provider_endpoint_scope, require_loopback_bind
from api.routes import model_config
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.runner.profile_router import save_model_profile
from api.services import profile_transaction


def _paths(tmp_path: Path) -> AppPaths:
    root = AppPaths.default()
    paths = AppPaths(root=tmp_path)
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    if root.model_profile_example_file.is_file():
        shutil.copy2(root.model_profile_example_file, paths.model_profile_example_file)
    if root.builtin_provider_config.is_file():
        paths.builtin_provider_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root.builtin_provider_config, paths.builtin_provider_config)
    return paths


def _profile() -> ModelProfile:
    return ModelProfile(provider=ProviderConfig(
        api_type="openai-chat-completions",
        base_url="https://configured.example/v1",
        model_id="model-a",
    ))


def _save_profile_with_key(client: TestClient, profile: ModelProfile, key: str) -> None:
    response = client.post("/api/model_profile", json={
        "profile": profile.model_dump(by_alias=True, mode="json"),
        "apiKey": key,
    })
    assert response.status_code == 200


def test_profile_and_key_are_restored_when_profile_write_fails(tmp_path: Path, monkeypatch) -> None:
    paths = _paths(tmp_path)
    client = TestClient(create_app(paths))
    original = _profile()
    _save_profile_with_key(client, original, "old-test-key")
    original_profile = paths.model_profile_file.read_bytes()
    original_env = paths.env_file.read_bytes()
    changed = original.model_copy(deep=True)
    changed.provider.model_id = "model-b"

    def fail_profile_write(profile, app_paths):
        raise OSError("simulated profile write failure")

    monkeypatch.setattr(profile_transaction, "save_model_profile", fail_profile_write)
    result = client.post("/api/model_profile", json={
        "profile": changed.model_dump(by_alias=True, mode="json"),
        "apiKey": "new-test-key",
    })

    assert result.status_code == 500
    assert paths.model_profile_file.read_bytes() == original_profile
    assert paths.env_file.read_bytes() == original_env


def test_server_rejects_non_loopback_client_before_api_routes(tmp_path: Path) -> None:
    client = TestClient(create_app(_paths(tmp_path)), client=("198.51.100.8", 41000))
    response = client.get("/api/health")
    assert response.status_code == 403


def test_server_rejects_untrusted_host_and_origin_headers(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    client = TestClient(create_app(paths), headers={"host": "attacker.example"})
    assert client.get("/api/health").status_code == 400
    client = TestClient(create_app(paths), headers={"origin": "https://attacker.example"})
    assert client.get("/api/health").status_code == 403
    client = TestClient(create_app(paths), headers={"origin": "http://127.0.0.1:9999"})
    assert client.get("/api/health").status_code == 403


def test_service_entrypoints_reject_non_loopback_bind_addresses() -> None:
    for host in ("0.0.0.0", "192.168.1.20", "::"):
        try:
            require_loopback_bind(host)
        except ValueError:
            pass
        else:
            raise AssertionError(f"non-loopback host accepted: {host}")
    for host in ("localhost", "127.0.0.1", "::1"):
        assert require_loopback_bind(host) == host


def test_saved_model_key_is_not_sent_to_a_different_provider_or_base_path(tmp_path: Path, monkeypatch) -> None:
    paths = _paths(tmp_path)
    client = TestClient(create_app(paths))
    profile = _profile()
    _save_profile_with_key(client, profile, "saved-test-key")
    calls: list[dict[str, str]] = []

    class Result:
        def to_dict(self):
            return {"ok": True}

    def fake_discover_models(*, base_url: str, api_type: str, api_key: str, proxy=None):
        calls.append({"base_url": base_url, "api_type": api_type, "api_key": api_key})
        return Result()

    monkeypatch.setattr(model_config, "discover_models", fake_discover_models)
    for url in ("https://attacker.example/v1", "https://configured.example/v2"):
        denied = client.post("/api/model_config/models", json={
            "baseUrl": url, "apiType": "openai-chat-completions", "apiKey": "",
        })
        assert denied.status_code == 409
    assert calls == []

    allowed = client.post("/api/model_config/models", json={
        "baseUrl": "https://configured.example/v1/",
        "apiType": "openai-chat-completions",
        "apiKey": "",
    })
    assert allowed.status_code == 200
    assert calls[-1]["api_key"] == "saved-test-key"
    assert provider_endpoint_scope(calls[-1]["base_url"]) == provider_endpoint_scope(profile.provider.base_url)

    explicit = client.post("/api/model_config/models", json={
        "baseUrl": "https://attacker.example/v1",
        "apiType": "openai-chat-completions",
        "apiKey": "one-request-key",
    })
    assert explicit.status_code == 200
    assert calls[-1]["api_key"] == "one-request-key"
    assert len(calls) == 2


def test_discovery_rejects_plain_http_remote_url_before_connecting(tmp_path: Path, monkeypatch) -> None:
    paths = _paths(tmp_path)
    client = TestClient(create_app(paths))
    calls: list[dict[str, object]] = []
    monkeypatch.setattr(model_config, "discover_models", lambda **kwargs: calls.append(kwargs))
    response = client.post("/api/model_config/models", json={
        "baseUrl": "http://external.example/v1",
        "apiType": "openai-chat-completions",
        "apiKey": "explicit-test-key",
    })
    assert response.status_code == 400
    assert calls == []
