"""Resolve primary and per-route saved provider keys and their endpoint scope bindings."""

from __future__ import annotations

from typing import Any, Mapping

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.runner.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    ROUTE_SLOTS,
    CredentialScopeError,
    effective_slot_provider,
    normalize_route_slot,
    read_provider_credential as read_scoped_provider_credential,
    resolve_route_credential,
    resolve_slot_card_credential,
    route_env_var_names,
)
from core.runner.provider_scope import provider_credential_scope, validate_profile_provider_routes

from api.services.env_store import mask_secret, read_secret_with_origin, write_secrets
from lib.utils.env_file import read_env_pair


def credential_scope(api_type: str, base_url: str) -> str:
    """Return a protocol-qualified provider endpoint scope."""
    return provider_credential_scope(api_type, base_url)


def profile_provider_scope(profile: ModelProfile) -> str:
    """Return the primary provider endpoint scope stored with the primary API key."""
    return credential_scope(profile.provider.api_type, profile.provider.base_url)


def slot_provider_scope(profile: ModelProfile, slot: str) -> str:
    """Return the effective protocol+endpoint scope for a route slot ('primary', 'chat', 'U1'..'U5')."""
    prov = effective_slot_provider(profile, slot)
    return credential_scope(prov.api_type, prov.base_url)


def validate_profile_routes(profile: ModelProfile) -> None:
    """Validate URL safety for primary, chat subagent, and all per-unit provider routes."""
    try:
        validate_profile_provider_routes(profile)
    except ValueError as exc:
        raise CredentialScopeError(str(exc)) from exc


def resolve_request_credential(
    app_paths: AppPaths,
    profile: ModelProfile,
    api_type: str,
    base_url: str,
    explicit_key: str = "",
    *,
    route_slot: str = "",
) -> tuple[str, bool]:
    """Use a supplied one-request key, or the saved key bound to that slot/primary exact endpoint."""
    supplied = str(explicit_key or "").strip()
    if supplied:
        return supplied, True

    req_scope = credential_scope(api_type, base_url)
    norm_slot = normalize_route_slot(route_slot) if route_slot else "primary"
    if norm_slot != "primary":
        key_name, scope_name = route_env_var_names(norm_slot)
        slot_key, slot_scope = read_secret_with_origin(key_name, scope_name, app_paths)
        if slot_key and slot_scope == req_scope:
            return slot_key, False

    if req_scope == profile_provider_scope(profile):
        return read_profile_credential(app_paths, profile), False

    if norm_slot != "primary":
        raise CredentialScopeError(
            f"Route '{norm_slot}' API Key is not bound to this provider endpoint. Enter and save it again."
        )
    raise CredentialScopeError("Saved API Key can only be reused with the exact saved provider endpoint.")


def read_provider_credential(
    app_paths: AppPaths,
    api_type: str,
    base_url: str,
    *,
    required: bool = True,
    slot: str = "primary",
) -> str:
    """Return a stored key only when its protocol and endpoint binding match."""
    key_name, scope_name = route_env_var_names(slot)
    try:
        return read_scoped_provider_credential(
            app_paths, api_type, base_url, required=required, key_name=key_name, scope_name=scope_name,
        )
    except ValueError as exc:
        if required:
            raise CredentialScopeError(str(exc)) from exc
        return ""


def read_profile_credential(
    app_paths: AppPaths, profile: ModelProfile, *, required: bool = True, ws: Any = None,
) -> str:
    try:
        validate_profile_routes(profile)
        ws_env = getattr(ws, "env_file", None) if ws is not None else None
        key = resolve_route_credential(
            app_paths,
            profile,
            profile.provider.api_type,
            profile.provider.base_url,
            route_slot="primary",
            ws_env_file=ws_env,
        )
        return key
    except ValueError as exc:
        if required:
            raise CredentialScopeError(str(exc)) from exc
        return ""


def read_profile_slot_credential(
    app_paths: AppPaths, profile: ModelProfile, slot: str, *, required: bool = True, ws: Any = None,
) -> str:
    """Resolve the active credential for a stage ('U1'..'U5') or 'chat', falling back to primary on matching scope."""
    norm = normalize_route_slot(slot)
    if norm == "primary":
        return read_profile_credential(app_paths, profile, required=required, ws=ws)
    try:
        validate_profile_routes(profile)
        prov = effective_slot_provider(profile, norm)
        ws_env = getattr(ws, "env_file", None) if ws is not None else None
        return resolve_route_credential(
            app_paths,
            profile,
            prov.api_type,
            prov.base_url,
            route_slot=norm,
            ws_env_file=ws_env,
        )
    except ValueError as exc:
        if required:
            raise CredentialScopeError(str(exc)) from exc
        return ""


def read_route_credentials_status(
    app_paths: AppPaths, profile: ModelProfile, *, ws: Any = None,
) -> dict[str, dict[str, Any]]:
    """Return masked, non-secret binding status for chat and U1..U5 routes."""
    ws_env = getattr(ws, "env_file", None) if ws is not None else None
    try:
        primary_scope = profile_provider_scope(profile)
    except ValueError:
        primary_scope = ""
    primary_key = ""
    primary_bound = False
    if ws_env is not None and ws_env.is_file():
        wk, ws_sc = read_env_pair(API_KEY_NAME, API_SCOPE_NAME, ws_env, fallback_environ=False)
        if wk and primary_scope and ws_sc == primary_scope:
            primary_key, primary_bound = wk, True
    if not primary_bound:
        ck = resolve_slot_card_credential(app_paths, profile, "primary", profile.provider.api_type, profile.provider.base_url)
        if ck:
            primary_key, primary_bound = ck, True
    if not primary_bound:
        pk, saved_primary_scope = read_secret_with_origin(API_KEY_NAME, API_SCOPE_NAME, app_paths)
        if pk and primary_scope and saved_primary_scope == primary_scope:
            primary_key, primary_bound = pk, True

    statuses: dict[str, dict[str, Any]] = {}
    for slot in ROUTE_SLOTS:
        if slot == "primary":
            continue
        key_name, scope_name = route_env_var_names(slot)
        prov = effective_slot_provider(profile, slot)
        try:
            eff_scope = credential_scope(prov.api_type, prov.base_url)
        except ValueError:
            eff_scope = ""
        uses_custom_endpoint = bool(eff_scope and eff_scope != primary_scope)
        own_key = ""
        own_bound = False
        if ws_env is not None and ws_env.is_file():
            wk, ws_sc = read_env_pair(key_name, scope_name, ws_env, fallback_environ=False)
            if wk and eff_scope and ws_sc == eff_scope:
                own_key, own_bound = wk, True
        if not own_bound and eff_scope:
            ck = resolve_slot_card_credential(app_paths, profile, slot, prov.api_type, prov.base_url)
            if ck:
                own_key, own_bound = ck, True
        slot_key, slot_scope = read_secret_with_origin(key_name, scope_name, app_paths)
        if not own_bound and slot_key and eff_scope and slot_scope == eff_scope:
            own_key, own_bound = slot_key, True
        inherits_primary_key = not own_bound and not uses_custom_endpoint and primary_bound
        statuses[slot] = {
            "has_api_key": bool(own_key or slot_key),
            "api_key_bound": own_bound,
            "api_key_masked": mask_secret(own_key) if own_bound else "",
            "uses_custom_endpoint": uses_custom_endpoint,
            "effective_bound": own_bound or inherits_primary_key,
        }
    return statuses


def save_provider_credential(
    app_paths: AppPaths, api_type: str, base_url: str, key: str, *, slot: str = "primary",
) -> None:
    cleaned = str(key or "").strip()
    if not cleaned:
        raise ValueError("An API Key is required to create a provider credential binding.")
    key_name, scope_name = route_env_var_names(slot)
    write_secrets({key_name: cleaned, scope_name: credential_scope(api_type, base_url)}, app_paths)


def save_route_credentials_batch(
    app_paths: AppPaths,
    entries: Mapping[str, tuple[str, str, str]],
) -> None:
    """Atomically write multiple (slot -> (api_type, base_url, api_key)) bindings into .env."""
    env_updates: dict[str, str] = {}
    for slot, (api_type, base_url, key) in entries.items():
        cleaned = str(key or "").strip()
        if not cleaned:
            continue
        key_name, scope_name = route_env_var_names(slot)
        env_updates[key_name] = cleaned
        env_updates[scope_name] = credential_scope(api_type, base_url)
    if env_updates:
        write_secrets(env_updates, app_paths)
