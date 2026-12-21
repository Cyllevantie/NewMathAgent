"""Tests for reusable Model Cards, transparent effort mapping policies, and safe GitHub in-place updater."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.runner.profile_router import (
    pick_reasoning_level,
    resolve_effort_table,
    resolve_model_capabilities,
    resolve_unit_route,
)
from core.runner.provider_credentials import resolve_route_credential
from lib.utils.env_file import read_env_value


def _make_paths(tmp_path: Path) -> AppPaths:
    repo = AppPaths.default()
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    if repo.model_profile_example_file.is_file():
        shutil.copy2(repo.model_profile_example_file, paths.model_profile_example_file)
    if repo.builtin_provider_config.is_file():
        paths.builtin_provider_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.builtin_provider_config, paths.builtin_provider_config)
    return paths


def test_effort_mapping_strategies_custom_rules_and_gpt6_capabilities() -> None:
    """Verify quality_first vs cost_first mapping, explicit custom overrides, and gpt-6 family capabilities."""
    # DeepSeek-style model missing medium & xhigh
    ds_levels = ["disabled", "low", "high", "max"]
    assert pick_reasoning_level(ds_levels, "medium", strategy="quality_first")[:2] == ("high", True)
    assert pick_reasoning_level(ds_levels, "medium", strategy="cost_first")[:2] == ("low", True)
    assert pick_reasoning_level(ds_levels, "xhigh", strategy="quality_first")[:2] == ("max", True)
    assert pick_reasoning_level(ds_levels, "xhigh", strategy="cost_first")[:2] == ("high", True)

    # Explicit custom mapping takes priority over default strategy
    eff, mapped, note = pick_reasoning_level(
        ds_levels,
        "medium",
        custom_mapping={"medium": "low"},
        strategy="quality_first",
    )
    assert eff == "low" and mapped is True and "自定义映射" in note

    # Newer gpt-6.* models get full tier set rather than collapsing to [disabled, enabled]
    caps = resolve_model_capabilities("gpt-6.3-astra", api_type="openai-chat-completions")
    assert "medium" in caps.supported_levels and "high" in caps.supported_levels and "max" in caps.supported_levels

    # Profile-level cost_first strategy maps U4/U5 medium -> low on deepseek-v4.1-flash
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.deepseek.com/anthropic",
            model_id="deepseek-v4.1-flash",
        ),
        effort_mapping_strategy="cost_first",
    )
    table = resolve_effort_table(profile)
    assert table["U4"].configured == "medium"
    assert table["U4"].effective == "low"
    assert table["U4"].mapped is True


def test_model_cards_crud_slot_reuse_and_auto_sync(tmp_path: Path) -> None:
    """Verify creating cards, binding slots by cardId without re-entering keys, previewing, syncing, and deleting."""
    paths = _make_paths(tmp_path)
    app = create_app(paths)
    client = TestClient(app)

    # 1. Create two reusable cards (DeepSeek primary & Relay GPT-6.3 for U4/vision)
    r1 = client.post(
        "/api/model_cards",
        json={
            "name": "DeepSeek 官方",
            "apiType": "anthropic-messages",
            "baseUrl": "https://api.deepseek.com/anthropic",
            "modelId": "deepseek-v4.1-flash",
            "apiKey": "sk-ds-card-1111",
            "contextWindowPreset": "500k",
        },
    )
    assert r1.status_code == 200, r1.text
    card_ds = r1.json()["card"]
    assert card_ds["apiKeyBound"] is True
    assert card_ds["apiKeyMasked"] == "sk-d...1111"

    r2 = client.post(
        "/api/model_cards",
        json={
            "name": "中转自定义档位",
            "apiType": "openai-chat-completions",
            "baseUrl": "https://relay.example.com/v1",
            "modelId": "custom-relay-v1",
            "apiKey": "sk-relay-card-2222",
            "supportedLevelsOverride": ["low", "high", "max"],
            "effortMapping": {"medium": "low"},
        },
    )
    assert r2.status_code == 200, r2.text
    card_relay = r2.json()["card"]
    assert card_relay["capabilities"]["supportedLevels"] == ["low", "high", "max"]

    # Ensure zero secrets leaked into model_cards.json
    cards_raw = paths.model_cards_file.read_text(encoding="utf-8")
    assert "sk-ds-card-1111" not in cards_raw
    assert "sk-relay-card-2222" not in cards_raw

    # 2. Save profile referencing cards ONLY via slotCardIds (NO manual apiKey / routeApiKeys / visionApiKey)
    profile_payload = {
        "schemaVersion": 1,
        "provider": {
            "id": "primary",
            "apiType": "anthropic-messages",
            "baseUrl": "https://api.deepseek.com/anthropic",
            "modelId": "deepseek-v4.1-flash",
        },
        "contextWindowPreset": "500k",
        "effortPreset": "custom",
        "effortMappingStrategy": "quality_first",
        "slotCardIds": {
            "primary": card_ds["id"],
            "U4": card_relay["id"],
            "vision": card_relay["id"],
        },
        "effortByUnit": {"U1": "high", "U2": "max", "U3": "high", "U4": "medium", "U5": "medium"},
        "effortOverridesByRole": {},
        "unitModelOverrides": {
            "U4": {
                "id": "u4",
                "apiType": "openai-chat-completions",
                "baseUrl": "https://relay.example.com/v1",
                "modelId": "custom-relay-v1",
            }
        },
        "vision": {
            "enabled": True,
            "usePrimaryProvider": False,
            "apiType": "openai-chat-completions",
            "baseUrl": "https://relay.example.com/v1",
            "modelId": "custom-relay-v1",
        },
    }

    # Preview reflects card_relay's custom effortMapping (U4 medium -> low) while U5 uses quality_first (medium -> high)
    prev = client.post("/api/model_profile/preview", json=profile_payload)
    assert prev.status_code == 200, prev.text
    eff = prev.json()["effort_resolutions"]
    assert eff["U4"]["effective"] == "low" and eff["U4"]["mapped"] is True
    assert eff["U5"]["effective"] == "high" and eff["U5"]["mapped"] is True

    # Save succeeds cleanly with keys auto-populated from cards!
    saved = client.post("/api/model_profile", json={"profile": profile_payload})
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["api_key_bound"] is True
    assert body["route_credentials"]["U4"]["api_key_bound"] is True
    assert read_env_value("VISION_API_KEY", paths.env_file, fallback_environ=False) == "sk-relay-card-2222"

    # 3. Edit card_relay's modelId and key -> referencing slot U4 & vision auto-sync!
    upd = client.put(
        f"/api/model_cards/{card_relay['id']}",
        json={
            "name": "中转自定义档位",
            "apiType": "openai-chat-completions",
            "baseUrl": "https://relay.example.com/v1",
            "modelId": "custom-relay-v2",
            "apiKey": "sk-relay-card-9999",
            "supportedLevelsOverride": ["low", "high", "max"],
            "effortMapping": {"medium": "high"},
        },
    )
    assert upd.status_code == 200, upd.text
    assert "U4" in upd.json()["syncedSlots"]
    assert "vision" in upd.json()["syncedSlots"]

    prof_after = ModelProfile.model_validate_json(paths.model_profile_file.read_text(encoding="utf-8"))
    u4_route = resolve_unit_route(prof_after, "U4", builtin_path=paths.builtin_provider_config)
    assert u4_route.provider.model_id == "custom-relay-v2"
    assert u4_route.effort.effective == "high"
    assert (
        resolve_route_credential(paths, prof_after, u4_route.provider.api_type, u4_route.provider.base_url, route_slot="U4")
        == "sk-relay-card-9999"
    )
    assert read_env_value("VISION_API_KEY", paths.env_file, fallback_environ=False) == "sk-relay-card-9999"

    # 4. Create an image_gen ("绘图模型") card and bind it to imageGen slot without re-entering key
    r_fig = client.post(
        "/api/model_cards",
        json={
            "name": "MixAPI GPT-Image",
            "cardKind": "image_gen",
            "apiType": "openai-images",
            "baseUrl": "https://mixapi.example.com/v1",
            "modelId": "gpt-image-2.6",
            "apiKey": "sk-imggen-card-7777",
        },
    )
    assert r_fig.status_code == 200, r_fig.text
    card_fig = r_fig.json()["card"]
    assert card_fig["cardKind"] == "image_gen"
    assert card_fig["apiKeyBound"] is True

    profile_payload["slotCardIds"]["imageGen"] = card_fig["id"]
    profile_payload["imageGen"] = {
        "enabled": True,
        "apiType": "openai-images",
        "baseUrl": "https://mixapi.example.com/v1",
        "modelId": "gpt-image-2.6",
    }
    saved_fig = client.post("/api/model_profile", json={"profile": profile_payload})
    assert saved_fig.status_code == 200, saved_fig.text
    assert read_env_value("IMAGE_GEN_API_KEY", paths.env_file, fallback_environ=False) == "sk-imggen-card-7777"

    # 5. Deleting card purges its .env key and clears slotCardIds references
    deleted = client.delete(f"/api/model_cards/{card_relay['id']}")
    assert deleted.status_code == 200, deleted.text
    assert "U4" in deleted.json()["clearedSlots"]


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return proc.stdout.strip()


@pytest.mark.skipif(shutil.which("git") is None, reason="git binary required")
def test_system_updater_checks_blocks_on_active_task_and_preserves_user_data(tmp_path: Path) -> None:
    """Verify branch update detection, 409 conflict when tasks run, and in-place clone sync preserving workspaces/config."""
    # Create a real local bare remote with branch V3.0-zcode
    bare = tmp_path / "origin.git"
    bare.mkdir()
    _git(bare, "init", "--bare")

    seed = tmp_path / "seed"
    seed.mkdir()
    _git(seed, "init")
    _git(seed, "config", "user.email", "ci@example.com")
    _git(seed, "config", "user.name", "CI Tester")
    _git(seed, "checkout", "-b", "V3.0-zcode")

    for rel, content in (
        ("api/app.py", "# v1\n"),
        ("core/contracts/app_paths.py", "# v1\n"),
        ("web/package.json", '{"name":"web"}\n'),
        ("obsolete.txt", "remove me in v2\n"),
        (".gitignore", ".env\nconfig/\nworkspaces/\n.nma_update_backups/\n"),
    ):
        p = seed / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    _git(seed, "add", ".")
    _git(seed, "commit", "-m", "v1 initial")
    _git(seed, "remote", "add", "origin", str(bare))
    _git(seed, "push", "-u", "origin", "V3.0-zcode")

    # Clone into our "installed" app directory
    install_dir = tmp_path / "installed_app"
    _git(tmp_path, "clone", "--branch", "V3.0-zcode", str(bare), str(install_dir))

    # Populate user workspaces, config, and .env that MUST survive update untouched!
    (install_dir / ".env").write_text("ZCODE_API_KEY=sk-user-secret-stay\n", encoding="utf-8")
    (install_dir / "config").mkdir(exist_ok=True)
    (install_dir / "config" / "model_profile.json").write_text('{"schemaVersion":1}\n', encoding="utf-8")
    (install_dir / "config" / "model_cards.json").write_text('{"schemaVersion":1,"cards":[]}\n', encoding="utf-8")
    ws_file = install_dir / "workspaces" / "my_paper_01" / "work" / "draft.md"
    ws_file.parent.mkdir(parents=True, exist_ok=True)
    ws_file.write_text("# Precious Paper Draft\n", encoding="utf-8")

    # Push a v2 commit to remote V3.0-zcode
    (seed / "api" / "app.py").write_text("# v2 updated\n", encoding="utf-8")
    (seed / "new_feature.py").write_text("VALUE = 42\n", encoding="utf-8")
    (seed / "obsolete.txt").unlink()
    _git(seed, "add", "-A")
    _git(seed, "commit", "-m", "v2 feature update")
    _git(seed, "push", "origin", "V3.0-zcode")

    paths = AppPaths(root=install_dir)
    app = create_app(paths)
    client = TestClient(app)

    # 1. Check detects new push on V3.0-zcode
    chk = client.get("/api/system/update/check?force=1")
    assert chk.status_code == 200, chk.text
    chk_data = chk.json()
    assert chk_data["ok"] is True
    assert chk_data["branch"] == "V3.0-zcode"
    assert chk_data["has_update"] is True
    assert chk_data["behind_count"] == 1
    assert chk_data["commits"][0]["message"] == "v2 feature update"
    assert chk_data["can_update"] is True

    # 2. Active task blocks update with HTTP 409!
    coordinator = app.state.run_coordinator
    active_op = coordinator.begin_operation("my_paper_01", "discussion_chat", exclusive=False, emit_sse=False)
    try:
        blocked = client.post("/api/system/update/apply", json={"rebuild_web": False})
        assert blocked.status_code == 409
        assert blocked.json()["detail"]["code"] == "active_tasks_running"
        assert (install_dir / "api" / "app.py").read_text(encoding="utf-8") == "# v1\n"
    finally:
        coordinator.end_operation(active_op, ok=True, emit_sse=False)

    # 3. Once tasks are paused/finished, in-place update applies cleanly and preserves user data!
    applied = client.post("/api/system/update/apply", json={"rebuild_web": False})
    assert applied.status_code == 200, applied.text
    res = applied.json()
    assert res["ok"] is True
    assert res["updated_files"] >= 2
    assert res["removed_files"] == 1

    # Updated & removed code verified
    assert (install_dir / "api" / "app.py").read_text(encoding="utf-8") == "# v2 updated\n"
    assert (install_dir / "new_feature.py").read_text(encoding="utf-8") == "VALUE = 42\n"
    assert not (install_dir / "obsolete.txt").exists()

    # Protected user workspaces, config, and .env are 100% preserved!
    assert ws_file.read_text(encoding="utf-8") == "# Precious Paper Draft\n"
    assert (install_dir / ".env").read_text(encoding="utf-8") == "ZCODE_API_KEY=sk-user-secret-stay\n"
    assert (install_dir / "config" / "model_profile.json").read_text(encoding="utf-8") == '{"schemaVersion":1}\n'
    assert (install_dir / "config" / "model_cards.json").read_text(encoding="utf-8") == '{"schemaVersion":1,"cards":[]}\n'
    assert (install_dir / "config" / "version_state.json").is_file()

    # Subsequent check confirms up to date
    chk2 = client.get("/api/system/update/check?force=1")
    assert chk2.status_code == 200
    assert chk2.json()["has_update"] is False
