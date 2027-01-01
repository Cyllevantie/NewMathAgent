"""Regression tests for per-workspace model profile overrides, concurrent credential isolation, and API endpoints."""

from __future__ import annotations

import io
import threading
import time
import zipfile
from pathlib import Path
import shutil

from fastapi.testclient import TestClient

from api.app import create_app
from api.services.env_store import write_secrets
from api.services.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    credential_scope,
    read_profile_slot_credential,
)
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.figures.vision_client import resolve_secondary_vision_config, resolve_vision_config
from core.runner.profile_router import (
    has_workspace_model_profile,
    load_model_profile,
    load_workspace_model_profile,
    save_model_profile,
)
from core.runner.provider_credentials import resolve_route_credential


def _make_paths(tmp_path: Path) -> AppPaths:
    repo = AppPaths.default()
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    paths.workspaces_dir.mkdir(parents=True, exist_ok=True)
    if repo.model_profile_example_file.is_file():
        shutil.copy2(repo.model_profile_example_file, paths.model_profile_example_file)
    if repo.builtin_provider_config.is_file():
        paths.builtin_provider_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.builtin_provider_config, paths.builtin_provider_config)
    return paths


def _seed_global_default(paths: AppPaths) -> ModelProfile:
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://global.example.com/v1",
            model_id="global-default-model",
        ),
        effort_by_unit={"U1": "medium", "U2": "high", "U3": "high", "U4": "medium", "U5": "high"},
    )
    save_model_profile(profile, paths)
    write_secrets(
        {
            API_KEY_NAME: "sk-global-primary-0001",
            API_SCOPE_NAME: credential_scope("anthropic-messages", "https://global.example.com/v1"),
        },
        paths,
    )
    return profile


def test_workspace_model_profile_api_isolation_and_concurrent_cards(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("VISION_DISABLE", raising=False)
    monkeypatch.delenv("VISION_API_KEY", raising=False)
    monkeypatch.delenv("VISION_SECONDARY_API_KEY", raising=False)

    paths = _make_paths(tmp_path)
    _seed_global_default(paths)

    app = create_app(paths)
    client = TestClient(app)

    card_a = client.post(
        "/api/model_cards",
        json={
            "name": "Card Alpha",
            "cardKind": "general",
            "apiType": "openai-chat-completions",
            "baseUrl": "https://alpha.example.com/v1",
            "modelId": "alpha-pro",
            "apiKey": "sk-alpha-card-1111",
        },
    ).json()["card"]
    card_b = client.post(
        "/api/model_cards",
        json={
            "name": "Card Beta",
            "cardKind": "general",
            "apiType": "anthropic-messages",
            "baseUrl": "https://beta.example.com/v1",
            "modelId": "beta-opus",
            "apiKey": "sk-beta-card-2222",
        },
    ).json()["card"]

    ws_a_id = client.post(
        "/api/workspaces",
        data={"name": "Paper A", "contest": "mcm", "u1_confirm_mode": "manual"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
    ws_b_id = client.post(
        "/api/workspaces",
        data={"name": "Paper B", "contest": "cumcm", "u1_confirm_mode": "auto"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]

    # 1. Dry-run validate rejects custom endpoint without API key and creates no files.
    bad_validate = client.post(
        "/api/model_profile/validate",
        json={
            "profile": {
                "provider": {
                    "id": "primary",
                    "apiType": "anthropic-messages",
                    "baseUrl": "https://global.example.com/v1",
                    "modelId": "global-default-model",
                },
                "unitModelOverrides": {
                    "U3": {
                        "id": "u3",
                        "apiType": "openai-chat-completions",
                        "baseUrl": "https://unbound.example.com/v1",
                        "modelId": "unbound-model",
                    }
                },
            }
        },
    )
    assert bad_validate.status_code == 409

    # 2. Save workspace A override using Card Alpha for primary/vision, Card Beta for U3/visionSecondary,
    #    and an ad-hoc custom endpoint + custom key for U2 (never touching global config).
    profile_a_payload = {
        "profile": {
            "provider": {
                "id": "primary",
                "apiType": "openai-chat-completions",
                "baseUrl": "https://alpha.example.com/v1",
                "modelId": "alpha-pro",
            },
            "slotCardIds": {
                "primary": card_a["id"],
                "U3": card_b["id"],
                "vision": card_a["id"],
                "visionSecondary": card_b["id"],
            },
            "effortByUnit": {"U1": "low", "U2": "max", "U3": "xhigh", "U4": "high", "U5": "max"},
            "effortOverridesByRole": {"judge_math": "max"},
            "unitModelOverrides": {
                "U2": {
                    "id": "u2",
                    "apiType": "openai-chat-completions",
                    "baseUrl": "https://custom-u2.example.com/v1",
                    "modelId": "custom-u2-reasoner",
                },
                "U3": {
                    "id": "u3",
                    "apiType": "anthropic-messages",
                    "baseUrl": "https://beta.example.com/v1",
                    "modelId": "beta-opus",
                },
            },
            "vision": {
                "enabled": True,
                "usePrimaryProvider": False,
                "apiType": "openai-chat-completions",
                "baseUrl": "https://alpha.example.com/v1",
                "modelId": "alpha-pro",
                "secondaryApiType": "anthropic-messages",
                "secondaryBaseUrl": "https://beta.example.com/v1",
                "secondaryModelId": "beta-opus",
            },
            # Legacy imageGen field from older saved profiles must be silently ignored (backward compatibility)
            "imageGen": {
                "enabled": True,
                "apiType": "openai-images",
                "baseUrl": "https://img.example.com/v1",
                "modelId": "img-gen-v2",
            },
        },
        "routeApiKeys": {"U2": "sk-ws-a-custom-u2-9999"},
    }
    ok_validate = client.post("/api/model_profile/validate", json=profile_a_payload)
    assert ok_validate.status_code == 200
    assert ok_validate.json()["ok"] is True

    save_a = client.post(f"/api/workspaces/{ws_a_id}/model_profile", json=profile_a_payload)
    assert save_a.status_code == 200, save_a.text
    body_a = save_a.json()
    assert body_a["has_override"] is True
    assert body_a["profile"]["provider"]["modelId"] == "alpha-pro"
    assert body_a["api_key_bound"] is True
    assert body_a["route_credentials"]["U2"]["api_key_bound"] is True
    assert body_a["route_credentials"]["U3"]["api_key_bound"] is True

    # 3. Workspace B was untouched -> inherits global default cleanly.
    get_b = client.get(f"/api/workspaces/{ws_b_id}/model_profile")
    assert get_b.status_code == 200
    body_b = get_b.json()
    assert body_b["has_override"] is False
    assert body_b["profile"]["provider"]["modelId"] == "global-default-model"

    # Global config must remain completely unmodified.
    global_prof = load_model_profile(paths)
    assert global_prof.provider.model_id == "global-default-model"
    assert global_prof.provider.base_url == "https://global.example.com/v1"

    # 4. Concurrent credential & vision & imageGen resolution across Paper A and Paper B.
    manager = app.state.workspace_manager
    ws_a = manager.workspace_paths(ws_a_id)
    ws_b = manager.workspace_paths(ws_b_id)
    assert has_workspace_model_profile(ws_a) is True
    assert has_workspace_model_profile(ws_b) is False

    prof_a = load_workspace_model_profile(ws_a, paths)
    prof_b = load_workspace_model_profile(ws_b, paths)
    assert prof_a.provider.model_id == "alpha-pro"
    assert prof_a.effort_overrides_by_role.get("judge_math") == "max"
    assert prof_b.provider.model_id == "global-default-model"

    # Paper A credentials: primary -> Card Alpha, U2 -> ws_a/.workspace/.env, U3 -> Card Beta
    assert read_profile_slot_credential(paths, prof_a, "primary", ws=ws_a) == "sk-alpha-card-1111"
    assert read_profile_slot_credential(paths, prof_a, "U2", ws=ws_a) == "sk-ws-a-custom-u2-9999"
    assert read_profile_slot_credential(paths, prof_a, "U3", ws=ws_a) == "sk-beta-card-2222"
    assert (
        resolve_route_credential(
            paths,
            prof_a,
            "openai-chat-completions",
            "https://custom-u2.example.com/v1",
            route_slot="U2",
            ws_env_file=ws_a.env_file,
        )
        == "sk-ws-a-custom-u2-9999"
    )
    # Paper B credentials: global primary key; Paper A's ws_env never leaks to Paper B.
    assert read_profile_slot_credential(paths, prof_b, "primary", ws=ws_b) == "sk-global-primary-0001"
    assert read_profile_slot_credential(paths, prof_b, "U2", ws=ws_b) == "sk-global-primary-0001"

    # Vision resolution strictly respects per-workspace profile & bound cards.
    vis_a = resolve_vision_config(paths, ws=ws_a)
    vis_sec_a = resolve_secondary_vision_config(paths, ws=ws_a)
    assert vis_a is not None and vis_a.model_id == "alpha-pro" and vis_a.api_key == "sk-alpha-card-1111"
    assert vis_sec_a is not None and vis_sec_a.model_id == "beta-opus" and vis_sec_a.api_key == "sk-beta-card-2222"

    vis_b = resolve_vision_config(paths, ws=ws_b)
    assert vis_b is not None and vis_b.model_id == "global-default-model" and vis_b.api_key == "sk-global-primary-0001"

    # 5. WorkflowService builds distinct OrchestratorEngines per workspace.
    wf = app.state.workflow_service
    eng_a = wf._make_engine(ws_a_id, start_unit="U2", require_credentials=True)
    eng_b = wf._make_engine(ws_b_id, start_unit="U2", require_credentials=True)
    assert eng_a.profile.provider.model_id == "alpha-pro"
    assert eng_a.profile.effort_by_unit["U2"] == "max"
    assert eng_b.profile.provider.model_id == "global-default-model"
    assert eng_b.profile.effort_by_unit["U2"] == "high"

    # 6. Artifact export zip must never include .workspace/.env or .workspace/model_profile.json.
    exp = client.get(f"/api/workspaces/{ws_a_id}/export")
    assert exp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(exp.content)) as zf:
        names = zf.namelist()
    assert not any(".env" in n or "model_profile.json" in n for n in names)

    # 7. DELETE override cleanly reverts Paper A back to global defaults and removes .workspace/.env.
    del_a = client.delete(f"/api/workspaces/{ws_a_id}/model_profile")
    assert del_a.status_code == 200
    assert del_a.json()["has_override"] is False
    assert del_a.json()["profile"]["provider"]["modelId"] == "global-default-model"
    assert not ws_a.model_profile_json.exists()
    assert not ws_a.env_file.exists()


def test_workspace_override_ignores_ambient_vision_env_but_global_keeps_it(tmp_path: Path, monkeypatch) -> None:
    """Ambient host VISION_* vars must not redirect a workspace override's own provider/model."""
    monkeypatch.delenv("VISION_DISABLE", raising=False)
    monkeypatch.delenv("VISION_API_KEY", raising=False)

    paths = _make_paths(tmp_path)
    _seed_global_default(paths)
    app = create_app(paths)
    client = TestClient(app)
    card = client.post(
        "/api/model_cards",
        json={
            "name": "Card Alpha",
            "cardKind": "general",
            "apiType": "openai-chat-completions",
            "baseUrl": "https://alpha.example.com/v1",
            "modelId": "alpha-pro",
            "apiKey": "sk-alpha-card-1111",
        },
    ).json()["card"]
    ws_a_id = client.post(
        "/api/workspaces", data={"name": "Paper A", "contest": "mcm", "u1_confirm_mode": "manual"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
    ws_b_id = client.post(
        "/api/workspaces", data={"name": "Paper B", "contest": "mcm", "u1_confirm_mode": "manual"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
    save = client.post(
        f"/api/workspaces/{ws_a_id}/model_profile",
        json={
            "profile": {
                "provider": {
                    "id": "primary",
                    "apiType": "openai-chat-completions",
                    "baseUrl": "https://alpha.example.com/v1",
                    "modelId": "alpha-pro",
                },
                "slotCardIds": {"primary": card["id"]},
            }
        },
    )
    assert save.status_code == 200, save.text
    manager = app.state.workspace_manager
    ws_a = manager.workspace_paths(ws_a_id)
    ws_b = manager.workspace_paths(ws_b_id)

    monkeypatch.setenv("VISION_API_KEY", "sk-host-vision")
    monkeypatch.setenv("VISION_API_BASE", "https://host-other.example/v1")
    monkeypatch.setenv("VISION_MODEL", "host-desktop-vision-model")
    monkeypatch.setenv("VISION_API_TYPE", "openai-chat-completions")

    cfg_a = resolve_vision_config(paths, ws=ws_a)
    assert cfg_a is not None
    assert cfg_a.model_id == "alpha-pro"
    assert cfg_a.base_url == "https://alpha.example.com/v1"
    assert cfg_a.api_key == "sk-alpha-card-1111"

    cfg_b = resolve_vision_config(paths, ws=ws_b)
    assert cfg_b is not None
    assert cfg_b.model_id == "host-desktop-vision-model"
    assert cfg_b.base_url == "https://host-other.example/v1"


def test_two_workspaces_start_concurrently_with_distinct_profiles(tmp_path: Path, monkeypatch) -> None:
    """Two workspaces with different saved providers must be able to run at the same time."""
    monkeypatch.delenv("VISION_DISABLE", raising=False)
    monkeypatch.delenv("VISION_API_KEY", raising=False)
    paths = _make_paths(tmp_path)
    _seed_global_default(paths)
    app = create_app(paths)
    client = TestClient(app)
    card = client.post(
        "/api/model_cards",
        json={
            "name": "Card Alpha",
            "cardKind": "general",
            "apiType": "openai-chat-completions",
            "baseUrl": "https://alpha.example.com/v1",
            "modelId": "alpha-pro",
            "apiKey": "sk-alpha-card-1111",
        },
    ).json()["card"]
    ws_a_id = client.post(
        "/api/workspaces", data={"name": "Concurrent A", "contest": "mcm", "u1_confirm_mode": "auto"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
    ws_b_id = client.post(
        "/api/workspaces", data={"name": "Concurrent B", "contest": "mcm", "u1_confirm_mode": "auto"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
    save = client.post(
        f"/api/workspaces/{ws_a_id}/model_profile",
        json={
            "profile": {
                "provider": {
                    "id": "primary",
                    "apiType": "openai-chat-completions",
                    "baseUrl": "https://alpha.example.com/v1",
                    "modelId": "alpha-pro",
                },
                "slotCardIds": {"primary": card["id"]},
            }
        },
    )
    assert save.status_code == 200, save.text

    release = threading.Event()
    started: dict[str, str] = {}
    lock = threading.Lock()

    class _BlockingEngine:
        def __init__(self, ws, profile, api_key, **kwargs):
            self.ws = ws
            self.profile = profile

        def run_pipeline(self, **kwargs):
            with lock:
                started[self.ws.root.name] = self.profile.provider.model_id
            release.wait(timeout=5)

        def cancel(self):
            return []

    app.state.workflow_service._engine_factory = lambda: _BlockingEngine
    r_a = client.post(f"/api/workspaces/{ws_a_id}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
    r_b = client.post(f"/api/workspaces/{ws_b_id}/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
    assert r_a.status_code == 200 and r_a.json()["accepted"], r_a.text
    assert r_b.status_code == 200 and r_b.json()["accepted"], r_b.text
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        with lock:
            if len(started) == 2:
                break
        time.sleep(0.05)
    with lock:
        assert started == {ws_a_id: "alpha-pro", ws_b_id: "global-default-model"}
    release.set()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if not (
            client.get(f"/api/workspaces/{ws_a_id}/status").json()["running"]
            or client.get(f"/api/workspaces/{ws_b_id}/status").json()["running"]
        ):
            break
        time.sleep(0.05)
    assert not client.get(f"/api/workspaces/{ws_a_id}/status").json()["running"]
    assert not client.get(f"/api/workspaces/{ws_b_id}/status").json()["running"]


def test_card_update_and_delete_sync_workspace_profiles(tmp_path: Path, monkeypatch) -> None:
    """Editing or deleting a saved card must keep workspace profiles bound to it consistent."""
    monkeypatch.delenv("VISION_DISABLE", raising=False)
    monkeypatch.delenv("VISION_API_KEY", raising=False)
    paths = _make_paths(tmp_path)
    _seed_global_default(paths)
    app = create_app(paths)
    client = TestClient(app)
    card = client.post(
        "/api/model_cards",
        json={
            "name": "Card Alpha",
            "cardKind": "general",
            "apiType": "openai-chat-completions",
            "baseUrl": "https://alpha.example.com/v1",
            "modelId": "alpha-pro",
            "apiKey": "sk-alpha-card-1111",
        },
    ).json()["card"]
    ws_id = client.post(
        "/api/workspaces", data={"name": "Card Sync Workspace", "contest": "mcm", "u1_confirm_mode": "manual"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
    save = client.post(
        f"/api/workspaces/{ws_id}/model_profile",
        json={
            "profile": {
                "provider": {
                    "id": "primary",
                    "apiType": "openai-chat-completions",
                    "baseUrl": "https://alpha.example.com/v1",
                    "modelId": "alpha-pro",
                },
                "slotCardIds": {"primary": card["id"]},
            }
        },
    )
    assert save.status_code == 200, save.text

    updated = client.put(
        f"/api/model_cards/{card['id']}",
        json={
            "name": "Card Alpha v2",
            "cardKind": "general",
            "apiType": "openai-chat-completions",
            "baseUrl": "https://alpha2.example.com/v1",
            "modelId": "alpha-pro-2",
            "apiKey": "{{SECRET_updated_key}}",
        },
    )
    assert updated.status_code == 200, updated.text
    assert ws_id in updated.json().get("syncedWorkspaces", [])

    ws = app.state.workspace_manager.workspace_paths(ws_id)
    prof = load_workspace_model_profile(ws, paths)
    assert prof.provider.model_id == "alpha-pro-2"
    assert prof.provider.base_url == "https://alpha2.example.com/v1"
    assert read_profile_slot_credential(paths, prof, "primary", ws=ws) == "{{SECRET_updated_key}}"

    # A stale frontend draft still carrying old provider fields must not override the referenced card.
    stale_save = client.post(
        f"/api/workspaces/{ws_id}/model_profile",
        json={
            "profile": {
                "provider": {
                    "id": "primary",
                    "apiType": "openai-chat-completions",
                    "baseUrl": "https://stale.example.com/v1",
                    "modelId": "stale-model",
                },
                "slotCardIds": {"primary": card["id"]},
            }
        },
    )
    assert stale_save.status_code == 200, stale_save.text
    prof_stale = load_workspace_model_profile(ws, paths)
    assert prof_stale.provider.model_id == "alpha-pro-2"
    assert prof_stale.provider.base_url == "https://alpha2.example.com/v1"

    deleted = client.delete(f"/api/model_cards/{card['id']}")
    assert deleted.status_code == 200, deleted.text
    assert any(ws_id in item for item in deleted.json().get("clearedWorkspaces", []))
    prof_after = load_workspace_model_profile(ws, paths)
    assert "primary" not in (prof_after.slot_card_ids or {})


def test_card_key_rotation_refreshes_shadowed_workspace_env_and_preserves_vision_secondary(
    tmp_path: Path, monkeypatch
) -> None:
    """Rotating a card's API key on the same URL must overwrite stale shadow keys in .workspace/.env."""
    monkeypatch.delenv("VISION_DISABLE", raising=False)
    monkeypatch.delenv("VISION_API_KEY", raising=False)
    monkeypatch.delenv("VISION_SECONDARY_API_KEY", raising=False)

    paths = _make_paths(tmp_path)
    _seed_global_default(paths)
    app = create_app(paths)
    client = TestClient(app)

    card = client.post(
        "/api/model_cards",
        json={
            "name": "Rotate Card",
            "cardKind": "general",
            "apiType": "openai-chat-completions",
            "baseUrl": "https://rotate.example.com/v1",
            "modelId": "rot-v1",
            "apiKey": "sk-old-revoked-key",
        },
    ).json()["card"]
    ws_id = client.post(
        "/api/workspaces",
        data={"name": "Rotation WS", "contest": "mcm", "u1_confirm_mode": "manual"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))],
    ).json()["workspace"]["project_id"]

    # Save workspace profile WITH explicit shadow keys written into .workspace/.env alongside slotCardIds.
    save = client.post(
        f"/api/workspaces/{ws_id}/model_profile",
        json={
            "profile": {
                "provider": {
                    "id": "primary",
                    "apiType": "openai-chat-completions",
                    "baseUrl": "https://rotate.example.com/v1",
                    "modelId": "rot-v1",
                },
                "slotCardIds": {"primary": card["id"], "vision": card["id"]},
                "vision": {
                    "enabled": True,
                    "usePrimaryProvider": False,
                    "apiType": "openai-chat-completions",
                    "baseUrl": "https://rotate.example.com/v1",
                    "modelId": "rot-v1",
                },
            },
            "apiKey": "sk-old-revoked-key",
            "extraSecrets": {"visionApiKey": "sk-old-revoked-key"},
        },
    )
    assert save.status_code == 200, save.text

    # Rotate key on the card WITHOUT changing base_url or api_type.
    rotated = client.put(
        f"/api/model_cards/{card['id']}",
        json={
            "name": "Rotate Card",
            "cardKind": "general",
            "apiType": "openai-chat-completions",
            "baseUrl": "https://rotate.example.com/v1",
            "modelId": "rot-v1",
            "apiKey": "sk-brand-new-rotated-key",
        },
    )
    assert rotated.status_code == 200, rotated.text

    ws = app.state.workspace_manager.workspace_paths(ws_id)
    prof = load_workspace_model_profile(ws, paths)
    assert read_profile_slot_credential(paths, prof, "primary", ws=ws) == "sk-brand-new-rotated-key"
    vis = resolve_vision_config(paths, ws=ws)
    assert vis is not None and vis.api_key == "sk-brand-new-rotated-key"

    # Also verify visionSecondary respects preserve_explicit=True in _apply_card_endpoint_to_profile_slot.
    from api.services.model_cards_service import _apply_card_endpoint_to_profile_slot, load_model_cards_store

    saved_card = next(c for c in load_model_cards_store(paths).cards if c.id == card["id"])
    prof.vision.secondary_model_id = "explicit-secondary-model"
    _apply_card_endpoint_to_profile_slot(prof, "visionSecondary", saved_card, preserve_explicit=True)
    assert prof.vision.secondary_model_id == "explicit-secondary-model"
