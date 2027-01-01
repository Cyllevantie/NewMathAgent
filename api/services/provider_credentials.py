"""Resolve primary and per-route saved provider keys and their endpoint scope bindings."""

from __future__ import annotations

from typing import Any, Mapping

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.runner.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    ROUTE_SLOTS,
    VISION_API_KEY_NAME,
    VISION_SECONDARY_API_KEY_NAME,
    CredentialScopeError,
    effective_slot_provider,
    normalize_route_slot,
    read_provider_credential as read_scoped_provider_credential,
    read_scoped_vision_credential,
    resolve_route_credential,
    resolve_slot_card_credential,
    route_env_var_names,
)
from core.runner.provider_scope import provider_credential_scope, validate_profile_provider_routes

from api.services.env_store import mask_secret, read_secret_with_origin, write_secrets
from lib.utils.env_file import read_env_pair, read_env_value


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
        card_key = resolve_slot_card_credential(app_paths, profile, norm_slot, api_type, base_url)
        if card_key:
            return card_key, False
        key_name, scope_name = route_env_var_names(norm_slot)
        slot_key, slot_scope = read_secret_with_origin(key_name, scope_name, app_paths)
        if slot_key and slot_scope == req_scope:
            return slot_key, False
        if norm_slot.startswith("artist_"):
            u4_card_key = resolve_slot_card_credential(app_paths, profile, "U4", api_type, base_url)
            if u4_card_key:
                return u4_card_key, False
            u4_key_name, u4_scope_name = route_env_var_names("U4")
            u4_key, u4_scope = read_secret_with_origin(u4_key_name, u4_scope_name, app_paths)
            if u4_key and u4_scope == req_scope:
                return u4_key, False

    try:
        primary_scope = profile_provider_scope(profile)
    except ValueError:
        primary_scope = ""
    if primary_scope and req_scope == primary_scope:
        prim_card_key = resolve_slot_card_credential(app_paths, profile, "primary", api_type, base_url)
        if prim_card_key:
            return prim_card_key, False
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

    u4_scope = ""
    u4_own_key = ""
    u4_own_bound = False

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
        own_source = ""
        if ws_env is not None and ws_env.is_file():
            wk, ws_sc = read_env_pair(key_name, scope_name, ws_env, fallback_environ=False)
            if wk and eff_scope and ws_sc == eff_scope:
                own_key, own_bound, own_source = wk, True, "workspace_env"
        if not own_bound and eff_scope:
            ck = resolve_slot_card_credential(app_paths, profile, slot, prov.api_type, prov.base_url)
            if ck:
                own_key, own_bound, own_source = ck, True, "card"
        slot_key, slot_scope = read_secret_with_origin(key_name, scope_name, app_paths)
        if not own_bound and slot_key and eff_scope and slot_scope == eff_scope:
            own_key, own_bound, own_source = slot_key, True, "slot_env"

        if slot == "U4":
            u4_scope = eff_scope
            u4_own_key = own_key
            u4_own_bound = own_bound

        inherits_u4_key = bool(
            slot.startswith("artist_")
            and not own_bound
            and eff_scope
            and eff_scope == u4_scope
            and u4_own_bound
        )
        inherits_primary_key = bool(
            not own_bound
            and not inherits_u4_key
            and not uses_custom_endpoint
            and primary_bound
        )
        effective_bound = bool(own_bound or inherits_u4_key or inherits_primary_key)
        effective_source = (
            own_source
            if own_bound
            else ("u4" if inherits_u4_key else ("primary" if inherits_primary_key else ""))
        )
        masked_key = (
            mask_secret(own_key)
            if own_bound
            else (mask_secret(u4_own_key) if inherits_u4_key else "")
        )
        statuses[slot] = {
            "has_api_key": bool(own_key or slot_key),
            "api_key_bound": own_bound,
            "api_key_masked": masked_key,
            "uses_custom_endpoint": uses_custom_endpoint,
            "effective_bound": effective_bound,
            "inherits_u4_key": inherits_u4_key,
            "effective_source": effective_source,
        }

    # Vision primary & secondary credential status (used by VisionSlotsPanel saved-key badges).
    ws_prof_path = getattr(ws, "model_profile_json", None) if ws is not None else None
    ws_has_override = bool(ws_prof_path is not None and ws_prof_path.is_file())
    use_primary_vision = bool(getattr(profile.vision, "use_primary_provider", True))

    def _safe_vis_scope(a_type: str, b_url: str) -> str:
        if not str(b_url or "").strip():
            return ""
        try:
            return credential_scope(a_type or "openai-chat-completions", b_url)
        except ValueError:
            return ""

    def _resolve_vision_own(
        slot_name: str, a_type: str, b_url: str, scope_val: str,
    ) -> tuple[str, bool, str]:
        if not scope_val:
            return "", False, ""
        if ws_env is not None and ws_env.is_file():
            wk = read_scoped_vision_credential(
                app_paths,
                a_type,
                b_url,
                slot=slot_name,
                env_file=ws_env,
                fallback_environ=False,
                allow_legacy_unscoped=True,
            )
            if wk:
                return wk, True, "workspace_env"
        ck = resolve_slot_card_credential(app_paths, profile, slot_name, a_type, b_url)
        if ck:
            return ck, True, "card"
        gk = read_scoped_vision_credential(
            app_paths,
            a_type,
            b_url,
            slot=slot_name,
            env_file=app_paths.env_file,
            fallback_environ=False,
            allow_legacy_unscoped=not ws_has_override,
        )
        if gk:
            return gk, True, "slot_env"
        return "", False, ""

    vis_api_type = (
        profile.provider.api_type
        if use_primary_vision
        else (profile.vision.api_type or "openai-chat-completions")
    )
    vis_base_url = profile.provider.base_url if use_primary_vision else profile.vision.base_url
    vis_scope = _safe_vis_scope(vis_api_type, vis_base_url)
    vis_own_key, vis_own_bound, vis_own_source = _resolve_vision_own(
        "vision", vis_api_type, vis_base_url, vis_scope,
    )
    vis_raw_env = read_env_value(VISION_API_KEY_NAME, app_paths.env_file, fallback_environ=False)
    vis_uses_custom = bool(not use_primary_vision and vis_scope and vis_scope != primary_scope)
    if use_primary_vision:
        vis_inherits_primary = bool(primary_bound and vis_scope and vis_scope == primary_scope)
        vis_effective_bound = bool(vis_inherits_primary or vis_own_bound)
        vis_effective_source = "primary" if vis_inherits_primary else vis_own_source
        statuses["vision"] = {
            "has_api_key": bool(vis_own_key or vis_raw_env),
            "api_key_bound": False,
            "api_key_masked": "",
            "uses_custom_endpoint": False,
            "effective_bound": vis_effective_bound,
            "effective_source": vis_effective_source,
        }
    else:
        vis_inherits_primary = bool(not vis_own_bound and not vis_uses_custom and primary_bound)
        vis_effective_bound = bool(vis_own_bound or vis_inherits_primary)
        vis_effective_source = vis_own_source if vis_own_bound else ("primary" if vis_inherits_primary else "")
        statuses["vision"] = {
            "has_api_key": bool(vis_own_key or vis_raw_env),
            "api_key_bound": vis_own_bound,
            "api_key_masked": mask_secret(vis_own_key) if vis_own_bound else "",
            "uses_custom_endpoint": vis_uses_custom,
            "effective_bound": vis_effective_bound,
            "effective_source": vis_effective_source,
        }

    sec_api_type = profile.vision.secondary_api_type or "openai-chat-completions"
    sec_base_url = profile.vision.secondary_base_url or ""
    sec_scope = _safe_vis_scope(sec_api_type, sec_base_url)
    sec_own_key, sec_own_bound, sec_own_source = _resolve_vision_own(
        "visionSecondary", sec_api_type, sec_base_url, sec_scope,
    )
    sec_raw_env = read_env_value(VISION_SECONDARY_API_KEY_NAME, app_paths.env_file, fallback_environ=False)
    sec_uses_custom = bool(sec_scope and sec_scope != primary_scope)
    sec_inherits_vision = bool(
        not sec_own_bound and not use_primary_vision and sec_scope and sec_scope == vis_scope and vis_own_bound
    )
    sec_inherits_primary = bool(
        not sec_own_bound and not sec_inherits_vision and sec_scope and sec_scope == primary_scope and primary_bound
    )
    sec_effective_bound = bool(sec_own_bound or sec_inherits_vision or sec_inherits_primary)
    sec_effective_source = (
        sec_own_source
        if sec_own_bound
        else ("vision" if sec_inherits_vision else ("primary" if sec_inherits_primary else ""))
    )
    statuses["visionSecondary"] = {
        "has_api_key": bool(sec_own_key or sec_raw_env),
        "api_key_bound": sec_own_bound,
        "api_key_masked": mask_secret(sec_own_key) if sec_own_bound else "",
        "uses_custom_endpoint": sec_uses_custom,
        "effective_bound": sec_effective_bound,
        "effective_source": sec_effective_source,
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
