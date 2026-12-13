"""Read provider credentials only when their stored endpoint binding matches."""

from __future__ import annotations

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.runner.provider_scope import provider_credential_scope
from lib.utils.env_file import read_env_pair

API_KEY_NAME = "ZCODE_API_KEY"
API_SCOPE_NAME = "NMA_ZCODE_API_KEY_SCOPE"


class CredentialScopeError(ValueError):
    """The stored credential is absent or bound to a different endpoint."""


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


def resolve_route_credential(
    app_paths: AppPaths, profile: ModelProfile, api_type: str, base_url: str, *, explicit_key: str = "",
) -> str:
    """Use a primary key on its endpoint or require a separately bound route key."""
    if not base_url:
        return ""
    route_scope = provider_credential_scope(api_type, base_url)
    primary_scope = provider_credential_scope(profile.provider.api_type, profile.provider.base_url)
    if explicit_key and route_scope == primary_scope:
        return explicit_key
    return read_provider_credential(app_paths, api_type, base_url, required=True)
