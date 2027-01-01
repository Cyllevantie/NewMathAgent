"""Read primary and per-route provider credentials only when their stored endpoint bindings match."""

from __future__ import annotations

from pathlib import Path
import re

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.runner.provider_scope import provider_credential_scope
from lib.utils.env_file import read_env_pair, read_env_value

API_KEY_NAME = "ZCODE_API_KEY"
API_SCOPE_NAME = "NMA_ZCODE_API_KEY_SCOPE"
VISION_API_KEY_NAME = "VISION_API_KEY"
VISION_API_SCOPE_NAME = "NMA_VISION_API_KEY_SCOPE"
VISION_SECONDARY_API_KEY_NAME = "VISION_SECONDARY_API_KEY"
VISION_SECONDARY_API_SCOPE_NAME = "NMA_VISION_SECONDARY_API_KEY_SCOPE"

ROUTE_SLOTS: tuple[str, ...] = (
    "primary",
    "chat",
    "U1",
    "U2",
    "U3",
    "U4",
    "U5",
    "artist_1",
    "artist_2",
    "artist_3",
    "artist_4",
)
_SLOT_ENV_MAP: dict[str, tuple[str, str]] = {
    "primary": (API_KEY_NAME, API_SCOPE_NAME),
    "chat": ("ZCODE_CHAT_API_KEY", "NMA_ZCODE_CHAT_API_KEY_SCOPE"),
    "U1": ("ZCODE_U1_API_KEY", "NMA_ZCODE_U1_API_KEY_SCOPE"),
    "U2": ("ZCODE_U2_API_KEY", "NMA_ZCODE_U2_API_KEY_SCOPE"),
    "U3": ("ZCODE_U3_API_KEY", "NMA_ZCODE_U3_API_KEY_SCOPE"),
    "U4": ("ZCODE_U4_API_KEY", "NMA_ZCODE_U4_API_KEY_SCOPE"),
    "U5": ("ZCODE_U5_API_KEY", "NMA_ZCODE_U5_API_KEY_SCOPE"),
    "artist_1": ("ZCODE_ARTIST_1_API_KEY", "NMA_ZCODE_ARTIST_1_API_KEY_SCOPE"),
    "artist_2": ("ZCODE_ARTIST_2_API_KEY", "NMA_ZCODE_ARTIST_2_API_KEY_SCOPE"),
    "artist_3": ("ZCODE_ARTIST_3_API_KEY", "NMA_ZCODE_ARTIST_3_API_KEY_SCOPE"),
    "artist_4": ("ZCODE_ARTIST_4_API_KEY", "NMA_ZCODE_ARTIST_4_API_KEY_SCOPE"),
}


class CredentialScopeError(ValueError):
    """The stored credential is absent or bound to a different endpoint."""


def normalize_route_slot(slot: str | None) -> str:
    """Normalize a route slot name to 'primary', 'chat', 'U1'..'U5', or 'artist_1'..'artist_4'."""
    raw = str(slot or "").strip()
    low = raw.lower()
    if not raw or low == "primary":
        return "primary"
    if low in ("chat", "chat_subagent", "discussion"):
        return "chat"
    if low in ("artist_1", "artist_2", "artist_3", "artist_4"):
        return low
    upper = raw.upper()
    if upper in ("U1", "U2", "U3", "U4", "U5"):
        return upper
    raise ValueError(f"Unsupported route credential slot: {slot!r}")


_CARD_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def card_env_var_names(card_id: str) -> tuple[str, str]:
    """Return the (api_key_env_name, scope_env_name) pair for a saved model card."""
    cleaned = str(card_id or "").strip()
    if not _CARD_ID_RE.match(cleaned):
        raise ValueError(f"Unsupported model card id: {card_id!r}")
    token = re.sub(r"[^A-Za-z0-9]", "_", cleaned).upper()
    return f"NMA_CARD_{token}_API_KEY", f"NMA_CARD_{token}_API_KEY_SCOPE"


def route_env_var_names(slot: str = "primary") -> tuple[str, str]:
    """Return the (api_key_env_name, scope_env_name) pair for a route slot."""
    return _SLOT_ENV_MAP[normalize_route_slot(slot)]


def vision_env_var_names(slot: str = "vision") -> tuple[str, str]:
    """Return the (api_key_env_name, scope_env_name) pair for primary or secondary vision."""
    low = str(slot or "vision").strip().lower()
    if low in ("vision", "vision_primary", "visionprimary", "primary_vision"):
        return VISION_API_KEY_NAME, VISION_API_SCOPE_NAME
    if low in ("vision_secondary", "visionsecondary", "secondary", "secondary_vision"):
        return VISION_SECONDARY_API_KEY_NAME, VISION_SECONDARY_API_SCOPE_NAME
    raise ValueError(f"Unsupported vision credential slot: {slot!r}")


def read_scoped_vision_credential(
    app_paths: AppPaths,
    api_type: str,
    base_url: str,
    *,
    slot: str = "vision",
    env_file: Path | None = None,
    fallback_environ: bool = True,
    allow_legacy_unscoped: bool = True,
) -> str:
    """Read a stored Vision API key only when its scope matches (or unscoped legacy if allowed)."""
    key_name, scope_name = vision_env_var_names(slot)
    target_env = env_file if env_file is not None else app_paths.env_file
    key, bound_scope = read_env_pair(key_name, scope_name, target_env, fallback_environ=fallback_environ)
    if not key:
        return ""
    try:
        requested_scope = provider_credential_scope(api_type, base_url)
    except ValueError:
        return ""
    if bound_scope:
        return key if bound_scope == requested_scope else ""
    return key if allow_legacy_unscoped else ""


def effective_slot_provider(profile: ModelProfile, slot: str) -> ProviderConfig:
    """Resolve the effective ProviderConfig (api_type, base_url, model_id) for one route slot."""
    norm = normalize_route_slot(slot)
    primary = profile.provider
    if norm == "primary":
        return primary.model_copy(deep=True)
    override: ProviderConfig | None
    fallback_model = ""
    if norm == "chat":
        override = profile.chat_subagent_provider
        fallback_model = profile.chat_subagent_model
    elif norm.startswith("artist_"):
        base_u4 = effective_slot_provider(profile, "U4")
        override = (getattr(profile, "figure_artist_overrides", None) or {}).get(norm)
        if override is None:
            return base_u4
        merged = base_u4.model_copy(deep=True)
        merged.id = override.id or norm
        has_custom_url = bool(override.base_url.strip())
        api_type_set = "api_type" in getattr(override, "model_fields_set", set())
        if has_custom_url:
            merged.base_url = override.base_url.strip()
            merged.api_type = override.api_type
        elif api_type_set and override.api_type:
            merged.api_type = override.api_type
        elif override.api_type and override.api_type != "anthropic-messages":
            merged.api_type = override.api_type
        chosen_model = override.model_id.strip()
        if chosen_model:
            merged.model_id = chosen_model
        if override.max_output_tokens:
            merged.max_output_tokens = override.max_output_tokens
        endpoint_or_model_changed = (
            has_custom_url
            or merged.api_type != base_u4.api_type
            or (bool(chosen_model) and chosen_model != base_u4.model_id)
        )
        if override.supported_levels_override:
            merged.supported_levels_override = list(override.supported_levels_override)
        elif endpoint_or_model_changed:
            merged.supported_levels_override = []
        if override.effort_mapping:
            merged.effort_mapping = dict(override.effort_mapping)
        elif endpoint_or_model_changed:
            merged.effort_mapping = {}
        return merged
    else:
        override = profile.unit_model_overrides.get(norm)  # type: ignore[arg-type]
    if override is None:
        merged = primary.model_copy(deep=True)
        if fallback_model.strip():
            merged.model_id = fallback_model.strip()
        return merged
    merged = primary.model_copy(deep=True)
    merged.id = override.id or norm.lower()
    has_custom_url = bool(override.base_url.strip())
    api_type_set = "api_type" in getattr(override, "model_fields_set", set())
    if has_custom_url:
        merged.base_url = override.base_url.strip()
        merged.api_type = override.api_type
    elif api_type_set and override.api_type:
        merged.api_type = override.api_type
    elif override.api_type and override.api_type != "anthropic-messages":
        merged.api_type = override.api_type
    chosen_model = override.model_id.strip() or fallback_model.strip()
    if chosen_model:
        merged.model_id = chosen_model
    if override.max_output_tokens:
        merged.max_output_tokens = override.max_output_tokens
    endpoint_or_model_changed = (
        has_custom_url
        or merged.api_type != primary.api_type
        or (bool(chosen_model) and chosen_model != primary.model_id)
    )
    if override.supported_levels_override:
        merged.supported_levels_override = list(override.supported_levels_override)
    elif endpoint_or_model_changed:
        merged.supported_levels_override = []
    if override.effort_mapping:
        merged.effort_mapping = dict(override.effort_mapping)
    elif endpoint_or_model_changed:
        merged.effort_mapping = {}
    return merged


def read_provider_credential(
    app_paths: AppPaths, api_type: str, base_url: str, *, required: bool = True,
    key_name: str = API_KEY_NAME, scope_name: str = API_SCOPE_NAME,
    env_file: Path | None = None,
    fallback_environ: bool = True,
) -> str:
    """Return a stored key only for its exact protocol and endpoint scope."""
    target_env = env_file if env_file is not None else app_paths.env_file
    key, bound_scope = read_env_pair(key_name, scope_name, target_env, fallback_environ=fallback_environ)
    if not key:
        if required:
            raise CredentialScopeError("No API Key is configured for the provider endpoint.")
        return ""
    try:
        requested_scope = provider_credential_scope(api_type, base_url)
    except ValueError as exc:
        if required:
            raise CredentialScopeError("The provider endpoint is invalid.") from exc
        return ""
    if bound_scope != requested_scope:
        if required:
            raise CredentialScopeError(
                "Saved API Key is not bound to the active provider endpoint. Enter and save it again."
            )
        return ""
    return key


def read_card_credential_by_id(
    app_paths: AppPaths,
    card_id: str,
    api_type: str,
    base_url: str,
) -> str:
    """Read a model card's bound key from global .env only when its scope matches exactly."""
    cid = str(card_id or "").strip()
    if not cid or not base_url:
        return ""
    try:
        key_name, scope_name = card_env_var_names(cid)
        return read_provider_credential(
            app_paths,
            api_type,
            base_url,
            required=False,
            key_name=key_name,
            scope_name=scope_name,
            fallback_environ=False,
        )
    except ValueError:
        return ""


def resolve_slot_card_credential(
    app_paths: AppPaths,
    profile: ModelProfile,
    slot: str,
    api_type: str,
    base_url: str,
) -> str:
    """Read the bound card credential referenced by profile.slot_card_ids[slot] on exact scope match."""
    slot_refs = getattr(profile, "slot_card_ids", None) or {}
    if not slot_refs or not base_url:
        return ""
    cid = str(slot_refs.get(slot) or "").strip()
    if not cid:
        return ""
    return read_card_credential_by_id(app_paths, cid, api_type, base_url)


def read_workspace_env_secret(ws_env_file: Path | None, key_name: str) -> str:
    """Read a non-empty secret strictly from a workspace-local .workspace/.env file."""
    if ws_env_file is None or not ws_env_file.is_file():
        return ""
    return read_env_value(key_name, ws_env_file, fallback_environ=False)


def read_slot_credential(
    app_paths: AppPaths,
    slot: str,
    api_type: str,
    base_url: str,
    *,
    required: bool = True,
    env_file: Path | None = None,
    fallback_environ: bool = True,
) -> str:
    """Read a credential bound to a specific route slot ('primary', 'chat', or 'U1'..'U5')."""
    key_name, scope_name = route_env_var_names(slot)
    return read_provider_credential(
        app_paths,
        api_type,
        base_url,
        required=required,
        key_name=key_name,
        scope_name=scope_name,
        env_file=env_file,
        fallback_environ=fallback_environ,
    )


def resolve_route_credential(
    app_paths: AppPaths,
    profile: ModelProfile,
    api_type: str,
    base_url: str,
    *,
    explicit_key: str = "",
    route_slot: str = "",
    ws_env_file: Path | None = None,
) -> str:
    """Resolve credential safely for concurrent workspaces: workspace .env -> bound card -> global slot -> primary."""
    if not base_url:
        return ""
    route_scope = provider_credential_scope(api_type, base_url)
    norm_slot = normalize_route_slot(route_slot) if route_slot else ""
    primary_scope = ""
    if profile.provider.base_url.strip():
        try:
            primary_scope = provider_credential_scope(profile.provider.api_type, profile.provider.base_url)
        except ValueError:
            primary_scope = ""

    # 1. Per-workspace custom .env (strictly isolated to this workspace, never falls back to process env).
    if ws_env_file is not None and ws_env_file.is_file():
        if norm_slot and norm_slot != "primary":
            ws_slot_key = read_slot_credential(
                app_paths, norm_slot, api_type, base_url,
                required=False, env_file=ws_env_file, fallback_environ=False,
            )
            if ws_slot_key:
                return ws_slot_key
            if norm_slot.startswith("artist_"):
                ws_u4_key = read_slot_credential(
                    app_paths, "U4", api_type, base_url,
                    required=False, env_file=ws_env_file, fallback_environ=False,
                )
                if ws_u4_key:
                    return ws_u4_key
        if route_scope == primary_scope or norm_slot in ("", "primary"):
            ws_prim_key = read_provider_credential(
                app_paths, api_type, base_url,
                required=False, env_file=ws_env_file, fallback_environ=False,
            )
            if ws_prim_key:
                return ws_prim_key

    # 2. Bound reusable model card key (concurrent-safe across workspaces with different configs).
    if norm_slot and norm_slot != "primary":
        card_key = resolve_slot_card_credential(app_paths, profile, norm_slot, api_type, base_url)
        if card_key:
            return card_key
        if norm_slot.startswith("artist_"):
            u4_card_key = resolve_slot_card_credential(app_paths, profile, "U4", api_type, base_url)
            if u4_card_key:
                return u4_card_key
    if route_scope == primary_scope or norm_slot in ("", "primary"):
        prim_card_key = resolve_slot_card_credential(app_paths, profile, "primary", api_type, base_url)
        if prim_card_key:
            return prim_card_key

    # 3. Global per-slot key bound in app_paths.env_file.
    if norm_slot and norm_slot != "primary":
        slot_key = read_slot_credential(app_paths, norm_slot, api_type, base_url, required=False)
        if slot_key:
            return slot_key
        if norm_slot.startswith("artist_"):
            u4_key = read_slot_credential(app_paths, "U4", api_type, base_url, required=False)
            if u4_key:
                return u4_key

    # 4. Explicit / global primary key on matching endpoint scope.
    if route_scope == primary_scope:
        if explicit_key:
            return explicit_key
        return read_provider_credential(app_paths, api_type, base_url, required=True)

    if norm_slot and norm_slot != "primary":
        return read_slot_credential(app_paths, norm_slot, api_type, base_url, required=True)
    return read_provider_credential(app_paths, api_type, base_url, required=True)
