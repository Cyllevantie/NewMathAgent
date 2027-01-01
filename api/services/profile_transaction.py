"""Persist profile and primary/per-route provider credentials with atomic rollback on partial failure."""

from __future__ import annotations

import logging
import stat
import threading
from pathlib import Path
from typing import Any, Mapping

from api.services.env_store import read_secret_with_origin
from api.services.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    ROUTE_SLOTS,
    CredentialScopeError,
    credential_scope,
    effective_slot_provider,
    normalize_route_slot,
    profile_provider_scope,
    route_env_var_names,
    save_route_credentials_batch,
)
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.runner.profile_router import (
    load_model_profile,
    load_workspace_model_profile,
    save_model_profile,
    save_workspace_model_profile,
)
from core.runner.provider_credentials import (
    VISION_API_KEY_NAME,
    VISION_API_SCOPE_NAME,
    VISION_SECONDARY_API_KEY_NAME,
    VISION_SECONDARY_API_SCOPE_NAME,
    resolve_slot_card_credential,
)
from lib.utils.atomic_write import atomic_write_bytes
from lib.utils.env_file import parse_env_file, read_env_pair, upsert_env_file

logger = logging.getLogger(__name__)
_PROFILE_LOCK = threading.Lock()


def _snapshot(path: Path) -> tuple[bytes, int] | None:
    try:
        return path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
    except FileNotFoundError:
        return None


def _restore(path: Path, snapshot: tuple[bytes, int] | None) -> None:
    if snapshot is None:
        path.unlink(missing_ok=True)
        return
    content, mode = snapshot
    atomic_write_bytes(path, content, mode=mode)


def _slot_label(slot: str) -> str:
    if slot == "chat":
        return "对话子代理"
    if slot.startswith("artist_"):
        return f"绘图画手 {slot.split('_', 1)[1]}"
    return f"阶段 {slot}"


def _vision_primary_scope(profile: ModelProfile) -> str:
    if getattr(profile.vision, "use_primary_provider", True):
        api_type = profile.provider.api_type
        base_url = profile.provider.base_url
    else:
        api_type = profile.vision.api_type or "openai-chat-completions"
        base_url = profile.vision.base_url
    if not str(base_url or "").strip():
        return ""
    try:
        return credential_scope(api_type, base_url)
    except ValueError:
        return ""


def _vision_secondary_scope(profile: ModelProfile) -> str:
    api_type = profile.vision.secondary_api_type or "openai-chat-completions"
    base_url = profile.vision.secondary_base_url
    if not str(base_url or "").strip():
        return ""
    try:
        return credential_scope(api_type, base_url)
    except ValueError:
        return ""


def _collect_vision_secret_updates(
    profile: ModelProfile,
    previous_profile: ModelProfile | None,
    extra_secrets: Mapping[str, str] | None,
    *,
    target_env: Path | None,
) -> dict[str, str]:
    """Compute scoped Vision .env updates and retroactively bind legacy unscoped keys when endpoints change."""
    supplied = {
        str(k).strip(): str(v).strip()
        for k, v in (extra_secrets or {}).items()
        if str(k).strip() in (VISION_API_KEY_NAME, VISION_SECONDARY_API_KEY_NAME) and str(v).strip()
    }
    updates: dict[str, str] = {}
    slots: tuple[tuple[str, str, str, str], ...] = (
        (
            VISION_API_KEY_NAME,
            VISION_API_SCOPE_NAME,
            _vision_primary_scope(profile),
            _vision_primary_scope(previous_profile) if previous_profile is not None else "",
        ),
        (
            VISION_SECONDARY_API_KEY_NAME,
            VISION_SECONDARY_API_SCOPE_NAME,
            _vision_secondary_scope(profile),
            _vision_secondary_scope(previous_profile) if previous_profile is not None else "",
        ),
    )
    for key_name, scope_name, new_scope, prev_scope in slots:
        new_key = supplied.get(key_name, "")
        if new_key:
            updates[key_name] = new_key
            if new_scope:
                updates[scope_name] = new_scope
            continue
        if previous_profile is not None and prev_scope != new_scope and target_env is not None and target_env.is_file():
            existing_key, existing_scope = read_env_pair(key_name, scope_name, target_env, fallback_environ=False)
            if existing_key and not existing_scope:
                updates[scope_name] = prev_scope or "__unbound_legacy__"
    return updates


def save_profile_transaction(
    paths: AppPaths,
    profile: ModelProfile,
    api_key: str = "",
    *,
    route_api_keys: Mapping[str, str] | None = None,
    extra_secrets: Mapping[str, str] | None = None,
) -> None:
    """Save profile plus primary and per-route API keys while preserving previous files on failure."""
    with _PROFILE_LOCK:
        previous_profile = load_model_profile(paths)
        previous_key, saved_scope = read_secret_with_origin(API_KEY_NAME, API_SCOPE_NAME, paths)
        secret_exists = bool(previous_key)
        try:
            prior_key_matches_profile = bool(
                previous_key
                and saved_scope == credential_scope(
                    previous_profile.provider.api_type, previous_profile.provider.base_url,
                )
            )
        except ValueError:
            prior_key_matches_profile = False
        if not api_key and secret_exists and not prior_key_matches_profile:
            raise CredentialScopeError("Stored API Key is not bound to the current profile. Enter and save it again.")
        if not api_key and prior_key_matches_profile and profile_provider_scope(profile) != profile_provider_scope(previous_profile):
            raise CredentialScopeError("Provider URL changed. Enter the API Key again before saving.")

        normalized_route_keys: dict[str, str] = {}
        for raw_slot, raw_val in (route_api_keys or {}).items():
            cleaned = str(raw_val or "").strip()
            if not cleaned:
                continue
            slot = normalize_route_slot(raw_slot)
            if slot == "primary":
                if not api_key:
                    api_key = cleaned
                continue
            normalized_route_keys[slot] = cleaned

        primary_scope = profile_provider_scope(profile)
        cred_batch: dict[str, tuple[str, str, str]] = {}
        if api_key:
            cred_batch["primary"] = (profile.provider.api_type, profile.provider.base_url, api_key)

        u4_prov = effective_slot_provider(profile, "U4")
        u4_scope = credential_scope(u4_prov.api_type, u4_prov.base_url)
        u4_key_name, u4_scope_name = route_env_var_names("U4")
        u4_existing_key, u4_existing_scope = read_secret_with_origin(u4_key_name, u4_scope_name, paths)
        u4_has_valid_key = bool(
            "U4" in normalized_route_keys
            or (u4_existing_key and u4_existing_scope == u4_scope)
            or (u4_scope == primary_scope and (api_key or prior_key_matches_profile))
        )

        for slot in ROUTE_SLOTS:
            if slot == "primary":
                continue
            prov = effective_slot_provider(profile, slot)
            eff_scope = credential_scope(prov.api_type, prov.base_url)
            supplied_slot_key = normalized_route_keys.get(slot, "")
            if supplied_slot_key:
                cred_batch[slot] = (prov.api_type, prov.base_url, supplied_slot_key)
                continue
            if slot.startswith("artist_") and eff_scope == u4_scope and u4_has_valid_key:
                continue
            if eff_scope != primary_scope:
                key_name, scope_name = route_env_var_names(slot)
                existing_slot_key, existing_slot_scope = read_secret_with_origin(key_name, scope_name, paths)
                if not (existing_slot_key and existing_slot_scope == eff_scope):
                    raise CredentialScopeError(
                        f"{_slot_label(slot)}配置了独立的请求地址或协议，请填写并保存对应的 API Key。"
                    )

        clean_extra = _collect_vision_secret_updates(
            profile,
            previous_profile,
            extra_secrets,
            target_env=paths.env_file,
        )

        profile_snapshot = _snapshot(paths.model_profile_file)
        env_snapshot = _snapshot(paths.env_file) if (cred_batch or clean_extra) else None
        try:
            if cred_batch:
                save_route_credentials_batch(paths, cred_batch)
            if clean_extra:
                from api.services.env_store import write_secrets

                write_secrets(clean_extra, paths)
            save_model_profile(profile, paths)
        except Exception:
            logger.exception("Profile transaction failed; restoring previous profile and .env snapshots")
            if cred_batch or clean_extra:
                _restore(paths.env_file, env_snapshot)
            _restore(paths.model_profile_file, profile_snapshot)
            raise


def save_workspace_profile_transaction(
    paths: AppPaths,
    ws: Any,
    profile: ModelProfile,
    api_key: str = "",
    *,
    route_api_keys: Mapping[str, str] | None = None,
    extra_secrets: Mapping[str, str] | None = None,
    dry_run: bool = False,
) -> None:
    """Validate and atomically persist a per-workspace ModelProfile + custom keys without touching global config."""
    ws_env: Path | None = getattr(ws, "env_file", None) if ws is not None else None
    ws_prof_path: Path | None = getattr(ws, "model_profile_json", None) if ws is not None else None

    with _PROFILE_LOCK:
        previous_profile = load_workspace_model_profile(ws, paths) if ws is not None else load_model_profile(paths)
        primary_scope = profile_provider_scope(profile)

        normalized_route_keys: dict[str, str] = {}
        for raw_slot, raw_val in (route_api_keys or {}).items():
            cleaned = str(raw_val or "").strip()
            if not cleaned:
                continue
            slot = normalize_route_slot(raw_slot)
            if slot == "primary":
                if not api_key:
                    api_key = cleaned
                continue
            normalized_route_keys[slot] = cleaned

        def _has_bound_key(slot_name: str, api_type: str, base_url: str, target_scope: str) -> bool:
            kn, sn = route_env_var_names(slot_name)
            if ws_env is not None and ws_env.is_file():
                wk, wsc = read_env_pair(kn, sn, ws_env, fallback_environ=False)
                if wk and wsc == target_scope:
                    return True
            if resolve_slot_card_credential(paths, profile, slot_name, api_type, base_url):
                return True
            gk, gsc = read_secret_with_origin(kn, sn, paths)
            if gk and gsc == target_scope:
                return True
            if slot_name != "primary":
                gpk, gpsc = read_secret_with_origin(API_KEY_NAME, API_SCOPE_NAME, paths)
                if gpk and gpsc == target_scope:
                    return True
            return False

        # Primary endpoint check: if a previous global/ws key existed and primary URL moved to an unbound endpoint, require key.
        prev_global_key, prev_global_scope = read_secret_with_origin(API_KEY_NAME, API_SCOPE_NAME, paths)
        primary_has_key = bool(
            api_key
            or _has_bound_key("primary", profile.provider.api_type, profile.provider.base_url, primary_scope)
        )
        if not primary_has_key and prev_global_key:
            try:
                prev_scope = profile_provider_scope(previous_profile)
            except ValueError:
                prev_scope = ""
            if primary_scope != prev_scope or prev_global_scope != primary_scope:
                raise CredentialScopeError("主模型请求地址或协议已变更，请填写对应的 API Key（或从已保存卡片选择）。")

        u4_prov = effective_slot_provider(profile, "U4")
        u4_scope = credential_scope(u4_prov.api_type, u4_prov.base_url)
        u4_has_valid_key = bool(
            "U4" in normalized_route_keys
            or _has_bound_key("U4", u4_prov.api_type, u4_prov.base_url, u4_scope)
            or (u4_scope == primary_scope and primary_has_key)
        )

        ws_env_updates: dict[str, str] = {}
        if api_key:
            kn, sn = route_env_var_names("primary")
            ws_env_updates[kn] = api_key
            ws_env_updates[sn] = primary_scope

        for slot in ROUTE_SLOTS:
            if slot == "primary":
                continue
            prov = effective_slot_provider(profile, slot)
            eff_scope = credential_scope(prov.api_type, prov.base_url)
            supplied_slot_key = normalized_route_keys.get(slot, "")
            if supplied_slot_key:
                kn, sn = route_env_var_names(slot)
                ws_env_updates[kn] = supplied_slot_key
                ws_env_updates[sn] = eff_scope
                continue
            if slot.startswith("artist_") and eff_scope == u4_scope and u4_has_valid_key:
                continue
            if eff_scope != primary_scope:
                if not _has_bound_key(slot, prov.api_type, prov.base_url, eff_scope):
                    raise CredentialScopeError(
                        f"{_slot_label(slot)}配置了独立的请求地址或协议，请填写并保存对应的 API Key。"
                    )

        ws_env_updates.update(
            _collect_vision_secret_updates(
                profile,
                previous_profile,
                extra_secrets,
                target_env=ws_env,
            )
        )

        if dry_run:
            return
        if ws is None or ws_prof_path is None or ws_env is None:
            raise ValueError("Workspace paths are required to save a workspace model profile.")

        profile_snapshot = _snapshot(ws_prof_path)
        env_snapshot = _snapshot(ws_env) if ws_env_updates else None
        try:
            if ws_env_updates:
                upsert_env_file(ws_env, ws_env_updates, restrict_permissions=True)
            save_workspace_model_profile(ws, profile)
        except Exception:
            logger.exception("Workspace profile transaction failed; restoring snapshots for %s", ws_prof_path)
            if ws_env_updates:
                _restore(ws_env, env_snapshot)
            _restore(ws_prof_path, profile_snapshot)
            raise


def sync_workspace_card_profile_transaction(
    ws: Any,
    profile: ModelProfile,
    primary_key: str = "",
    *,
    route_api_keys: Mapping[str, str] | None = None,
    extra_secrets: Mapping[str, str] | None = None,
) -> None:
    """Atomically sync a workspace profile after a bound model card updates, refreshing any shadowed .workspace/.env keys."""
    ws_env: Path | None = getattr(ws, "env_file", None) if ws is not None else None
    ws_prof_path: Path | None = getattr(ws, "model_profile_json", None) if ws is not None else None
    if ws is None or ws_prof_path is None:
        raise ValueError("Workspace paths are required to sync a workspace model profile.")

    with _PROFILE_LOCK:
        ws_env_updates: dict[str, str] = {}
        if ws_env is not None and ws_env.is_file():
            existing_ws_env = parse_env_file(ws_env)
            if primary_key:
                kn, sn = route_env_var_names("primary")
                if existing_ws_env.get(kn):
                    ws_env_updates[kn] = primary_key
                    ws_env_updates[sn] = profile_provider_scope(profile)
            for raw_slot, raw_val in (route_api_keys or {}).items():
                cleaned = str(raw_val or "").strip()
                if not cleaned:
                    continue
                slot = normalize_route_slot(raw_slot)
                kn, sn = route_env_var_names(slot)
                if existing_ws_env.get(kn):
                    prov = effective_slot_provider(profile, slot)
                    ws_env_updates[kn] = cleaned
                    ws_env_updates[sn] = credential_scope(prov.api_type, prov.base_url)
            for raw_k, raw_v in (extra_secrets or {}).items():
                ck = str(raw_k).strip()
                cv = str(raw_v).strip()
                if ck in (VISION_API_KEY_NAME, VISION_SECONDARY_API_KEY_NAME) and cv:
                    if existing_ws_env.get(ck):
                        ws_env_updates[ck] = cv
                        scope_name = (
                            VISION_API_SCOPE_NAME
                            if ck == VISION_API_KEY_NAME
                            else VISION_SECONDARY_API_SCOPE_NAME
                        )
                        vis_scope = (
                            _vision_primary_scope(profile)
                            if ck == VISION_API_KEY_NAME
                            else _vision_secondary_scope(profile)
                        )
                        if vis_scope:
                            ws_env_updates[scope_name] = vis_scope

        profile_snapshot = _snapshot(ws_prof_path)
        env_snapshot = _snapshot(ws_env) if (ws_env is not None and ws_env_updates) else None
        try:
            if ws_env is not None and ws_env_updates:
                upsert_env_file(ws_env, ws_env_updates, restrict_permissions=True)
            save_workspace_model_profile(ws, profile)
        except Exception:
            logger.exception("Workspace card sync failed; restoring snapshots for %s", ws_prof_path)
            if ws_env is not None and ws_env_updates:
                _restore(ws_env, env_snapshot)
            _restore(ws_prof_path, profile_snapshot)
            raise


def delete_workspace_profile_transaction(ws: Any) -> None:
    """Serialize removal of a workspace's custom model profile and .workspace/.env under _PROFILE_LOCK."""
    with _PROFILE_LOCK:
        ws.model_profile_json.unlink(missing_ok=True)
        ws.env_file.unlink(missing_ok=True)
