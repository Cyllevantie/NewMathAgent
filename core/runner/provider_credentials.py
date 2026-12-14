"""Read primary and per-route provider credentials only when their stored endpoint bindings match."""

from __future__ import annotations

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.runner.provider_scope import provider_credential_scope
from lib.utils.env_file import read_env_pair

API_KEY_NAME = "ZCODE_API_KEY"
API_SCOPE_NAME = "NMA_ZCODE_API_KEY_SCOPE"

ROUTE_SLOTS: tuple[str, ...] = ("primary", "chat", "U1", "U2", "U3", "U4", "U5")
_SLOT_ENV_MAP: dict[str, tuple[str, str]] = {
    "primary": (API_KEY_NAME, API_SCOPE_NAME),
    "chat": ("ZCODE_CHAT_API_KEY", "NMA_ZCODE_CHAT_API_KEY_SCOPE"),
    "U1": ("ZCODE_U1_API_KEY", "NMA_ZCODE_U1_API_KEY_SCOPE"),
    "U2": ("ZCODE_U2_API_KEY", "NMA_ZCODE_U2_API_KEY_SCOPE"),
    "U3": ("ZCODE_U3_API_KEY", "NMA_ZCODE_U3_API_KEY_SCOPE"),
    "U4": ("ZCODE_U4_API_KEY", "NMA_ZCODE_U4_API_KEY_SCOPE"),
    "U5": ("ZCODE_U5_API_KEY", "NMA_ZCODE_U5_API_KEY_SCOPE"),
}


class CredentialScopeError(ValueError):
    """The stored credential is absent or bound to a different endpoint."""


def normalize_route_slot(slot: str | None) -> str:
    """Normalize a route slot name to 'primary', 'chat', or 'U1'..'U5'."""
    raw = str(slot or "").strip()
    if not raw or raw.lower() == "primary":
        return "primary"
    if raw.lower() in ("chat", "chat_subagent", "discussion"):
        return "chat"
    upper = raw.upper()
    if upper in ("U1", "U2", "U3", "U4", "U5"):
        return upper
    raise ValueError(f"Unsupported route credential slot: {slot!r}")


def route_env_var_names(slot: str = "primary") -> tuple[str, str]:
    """Return the (api_key_env_name, scope_env_name) pair for a route slot."""
    return _SLOT_ENV_MAP[normalize_route_slot(slot)]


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
    if has_custom_url:
        merged.base_url = override.base_url.strip()
        merged.api_type = override.api_type
    elif override.api_type and override.api_type != "anthropic-messages":
        merged.api_type = override.api_type
    chosen_model = override.model_id.strip() or fallback_model.strip()
    if chosen_model:
        merged.model_id = chosen_model
    if override.max_output_tokens:
        merged.max_output_tokens = override.max_output_tokens
    return merged


def read_provider_credential(
    app_paths: AppPaths, api_type: str, base_url: str, *, required: bool = True,
    key_name: str = API_KEY_NAME, scope_name: str = API_SCOPE_NAME,
) -> str:
    """Return a stored key only for its exact protocol and endpoint scope."""
    key, bound_scope = read_env_pair(key_name, scope_name, app_paths.env_file, fallback_environ=True)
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


def read_slot_credential(
    app_paths: AppPaths,
    slot: str,
    api_type: str,
    base_url: str,
    *,
    required: bool = True,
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
    )


def resolve_route_credential(
    app_paths: AppPaths,
    profile: ModelProfile,
    api_type: str,
    base_url: str,
    *,
    explicit_key: str = "",
    route_slot: str = "",
) -> str:
    """Resolve the credential for a route: slot-bound key first, else primary key on matching scope."""
    if not base_url:
        return ""
    route_scope = provider_credential_scope(api_type, base_url)
    norm_slot = normalize_route_slot(route_slot) if route_slot else ""
    if norm_slot and norm_slot != "primary":
        slot_key = read_slot_credential(app_paths, norm_slot, api_type, base_url, required=False)
        if slot_key:
            return slot_key

    primary_scope = ""
    if profile.provider.base_url.strip():
        try:
            primary_scope = provider_credential_scope(profile.provider.api_type, profile.provider.base_url)
        except ValueError:
            primary_scope = ""
    if route_scope == primary_scope:
        if explicit_key:
            return explicit_key
        return read_provider_credential(app_paths, api_type, base_url, required=True)

    if norm_slot and norm_slot != "primary":
        return read_slot_credential(app_paths, norm_slot, api_type, base_url, required=True)
    return read_provider_credential(app_paths, api_type, base_url, required=True)
