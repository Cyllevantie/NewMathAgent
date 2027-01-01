"""Local .env secret reader/writer that never echoes plaintext API keys to API clients."""

from __future__ import annotations

from pathlib import Path

from core.contracts.app_paths import AppPaths
from lib.utils.env_file import (
    parse_env_file,
    read_env_pair,
    read_env_value,
    remove_env_keys,
    restrict_secret_file_permissions,
    upsert_env_file,
)


def _parse_env_file(path: Path) -> dict[str, str]:
    """Compatibility alias delegating to the canonical .env parser."""
    return parse_env_file(path)


def read_secret(key: str, app_paths: AppPaths | None = None) -> str:
    """Resolve a secret from .env first and process environment second."""
    paths = app_paths or AppPaths.default()
    return read_env_value(key, paths.env_file, fallback_environ=True)


def write_secrets(values: dict[str, str], app_paths: AppPaths | None = None) -> Path:
    """Atomically upsert a related set of local secret and metadata entries."""
    paths = app_paths or AppPaths.default()
    return upsert_env_file(paths.env_file, values, restrict_permissions=True)


def read_secret_with_origin(secret_key: str, origin_key: str, app_paths: AppPaths | None = None) -> tuple[str, str]:
    """Resolve a secret and its endpoint marker from the same configuration source."""
    paths = app_paths or AppPaths.default()
    return read_env_pair(secret_key, origin_key, paths.env_file, fallback_environ=True)


def write_secret(key: str, value: str, app_paths: AppPaths | None = None) -> Path:
    """Atomically upsert one key=value entry inside the repository .env file."""
    return write_secrets({key: value}, app_paths)


def delete_secrets(keys: list[str] | tuple[str, ...] | set[str], app_paths: AppPaths | None = None) -> Path:
    """Atomically remove one or more keys from the repository .env file."""
    paths = app_paths or AppPaths.default()
    return remove_env_keys(paths.env_file, keys, restrict_permissions=True)


def mask_secret(secret: str) -> str:
    """Return a non-reversible masked preview of a secret key."""
    s = secret.strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "*" * len(s)
    return f"{s[:4]}...{s[-4:]}"


__all__ = [
    "_parse_env_file",
    "delete_secrets",
    "mask_secret",
    "read_secret",
    "read_secret_with_origin",
    "restrict_secret_file_permissions",
    "write_secret",
    "write_secrets",
]
