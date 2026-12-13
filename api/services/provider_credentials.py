"""Resolve the single saved provider key and its route constraints."""

from __future__ import annotations

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.runner.provider_credentials import read_provider_credential as read_scoped_provider_credential
from core.runner.provider_scope import provider_credential_scope, validate_profile_provider_routes

from api.services.env_store import write_secrets

API_KEY_NAME = "ZCODE_API_KEY"
API_SCOPE_NAME = "NMA_ZCODE_API_KEY_SCOPE"


class CredentialScopeError(ValueError):
    """The saved credential does not belong to the requested provider endpoint."""


def credential_scope(api_type: str, base_url: str) -> str:
    """Return a protocol-qualified provider endpoint scope."""
    return provider_credential_scope(api_type, base_url)


def profile_provider_scope(profile: ModelProfile) -> str:
    """Return the primary provider endpoint scope stored with the single API key."""
    return credential_scope(profile.provider.api_type, profile.provider.base_url)


def validate_profile_routes(profile: ModelProfile) -> None:
    """Reject per-unit endpoints that cannot use the profile's single saved key."""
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
) -> tuple[str, bool]:
    """Use a supplied one-request key, or the saved key on its exact endpoint."""
    supplied = str(explicit_key or "").strip()
    if supplied:
        return supplied, True
    if credential_scope(api_type, base_url) != profile_provider_scope(profile):
        raise CredentialScopeError("Saved API Key can only be reused with the exact saved provider endpoint.")
    return read_profile_credential(app_paths, profile), False


def read_provider_credential(
    app_paths: AppPaths, api_type: str, base_url: str, *, required: bool = True,
) -> str:
    """Return a stored key only when its protocol and endpoint binding match."""
    try:
        return read_scoped_provider_credential(app_paths, api_type, base_url, required=required)
    except ValueError as exc:
        if required:
            raise CredentialScopeError(str(exc)) from exc
        return ""


def read_profile_credential(
    app_paths: AppPaths, profile: ModelProfile, *, required: bool = True,
) -> str:
    try:
        validate_profile_routes(profile)
        return read_provider_credential(
            app_paths, profile.provider.api_type, profile.provider.base_url, required=required,
        )
    except ValueError as exc:
        if required:
            raise CredentialScopeError(str(exc)) from exc
        return ""


def save_provider_credential(app_paths: AppPaths, api_type: str, base_url: str, key: str) -> None:
    cleaned = str(key or "").strip()
    if not cleaned:
        raise ValueError("An API Key is required to create a provider credential binding.")
    write_secrets({API_KEY_NAME: cleaned, API_SCOPE_NAME: credential_scope(api_type, base_url)}, app_paths)
