"""Persist profile and primary/per-route provider credentials with atomic rollback on partial failure."""

from __future__ import annotations

import logging
import stat
import threading
from pathlib import Path
from typing import Mapping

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
from core.runner.profile_router import load_model_profile, save_model_profile
from lib.utils.atomic_write import atomic_write_bytes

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

        clean_extra = {
            str(k).strip(): str(v).strip()
            for k, v in (extra_secrets or {}).items()
            if str(k).strip() in ("VISION_API_KEY", "VISION_SECONDARY_API_KEY", "IMAGE_GEN_API_KEY") and str(v).strip()
        }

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
