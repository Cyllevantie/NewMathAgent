"""Persist profile and provider credentials with rollback on partial failure."""

from __future__ import annotations

import logging
import os
import stat
import tempfile
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

from api.services.env_store import read_secret_with_origin
from api.services.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    CredentialScopeError,
    credential_scope,
    profile_provider_scope,
    save_provider_credential,
)
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.runner.profile_router import load_model_profile, save_model_profile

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
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def save_profile_transaction(paths: AppPaths, profile: ModelProfile, api_key: str = "") -> None:
    """Save one profile/key update while preserving both previous files on failure."""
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
        profile_snapshot = _snapshot(paths.model_profile_file)
        env_snapshot = _snapshot(paths.env_file) if api_key else None
        try:
            if api_key:
                save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, api_key)
            save_model_profile(profile, paths)
        except Exception:
            logger.exception("Profile transaction failed; restoring previous profile and .env snapshots")
            if api_key:
                _restore(paths.env_file, env_snapshot)
            _restore(paths.model_profile_file, profile_snapshot)
            raise
