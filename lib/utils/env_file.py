"""Canonical .env parser, atomic upserter, and user-only permission helper."""

from __future__ import annotations

import logging
import os
import subprocess
from pathlib import Path
from typing import Mapping

from lib.utils.atomic_write import atomic_write_bytes

logger = logging.getLogger(__name__)

_SECRET_ENV_EXACT: frozenset[str] = frozenset(
    {
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_API_KEY",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "DEEPSEEK_API_KEY",
        "ZCODE_API_KEY",
        "VISION_API_KEY",
        "VISION_SECONDARY_API_KEY",
        "AMINER_API_KEY",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "GITHUB_TOKEN",
        "GH_TOKEN",
    }
)
_SECRET_ENV_SUFFIXES: tuple[str, ...] = (
    "_API_KEY",
    "_AUTH_TOKEN",
    "_ACCESS_TOKEN",
    "_SECRET_KEY",
    "_SECRET",
    "_TOKEN",
)


def sanitized_subprocess_env(
    base_env: Mapping[str, str] | None = None,
    *,
    extra: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Return a copy of the process environment with API keys/tokens/secrets stripped."""
    source = os.environ if base_env is None else base_env
    env: dict[str, str] = {}
    for key, value in source.items():
        upper = str(key).upper()
        if upper in _SECRET_ENV_EXACT or upper.endswith(_SECRET_ENV_SUFFIXES):
            continue
        env[str(key)] = str(value)
    if extra:
        for key, value in extra.items():
            env[str(key)] = str(value)
    return env


def parse_env_file(path: Path) -> dict[str, str]:
    """Parse key=value pairs from a .env file, skipping comments and blank lines."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return values
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        if key:
            values[key] = val
    return values


def read_env_value(key: str, env_path: Path, *, fallback_environ: bool = True) -> str:
    """Resolve one value from .env first, optionally falling back to process environment."""
    file_vals = parse_env_file(env_path)
    if file_vals.get(key):
        return file_vals[key]
    if fallback_environ:
        return str(os.environ.get(key) or "").strip()
    return ""


def read_env_pair(
    primary_key: str,
    companion_key: str,
    env_path: Path,
    *,
    fallback_environ: bool = True,
) -> tuple[str, str]:
    """Resolve a value and its companion metadata key from the same source (.env or os.environ)."""
    file_vals = parse_env_file(env_path)
    if file_vals.get(primary_key):
        return file_vals[primary_key], file_vals.get(companion_key, "")
    if fallback_environ:
        return (
            str(os.environ.get(primary_key) or "").strip(),
            str(os.environ.get(companion_key) or "").strip(),
        )
    return "", ""


def restrict_secret_file_permissions(path: Path) -> None:
    """Restrict secret file permissions to the current user on POSIX (0600) and Windows (ACL)."""
    if not path.is_file():
        return
    if os.name != "nt":
        try:
            os.chmod(path, 0o600)
        except OSError:
            logger.warning("Failed to chmod 0600 on secret file %s", path, exc_info=True)
        return
    user = os.environ.get("USERNAME") or ""
    domain = os.environ.get("USERDOMAIN") or ""
    principal = f"{domain}\\{user}" if domain and user else user
    if not principal:
        return
    try:
        res = subprocess.run(
            ["icacls", str(path), "/inheritance:r", "/grant:r", f"{principal}:(R,W,D)"],
            capture_output=True,
            text=True,
            encoding="oem",
            errors="replace",
            check=False,
            timeout=10,
        )
        if res.returncode != 0:
            logger.warning("icacls failed for %s (rc=%s): %s", path, res.returncode, (res.stderr or res.stdout).strip())
    except (OSError, subprocess.TimeoutExpired):
        logger.warning("Unable to tighten Windows ACL for %s", path, exc_info=True)


def upsert_env_file(
    env_path: Path,
    values: Mapping[str, str],
    *,
    restrict_permissions: bool = True,
) -> Path:
    """Atomically upsert key=value entries in a .env file while preserving comments and other keys."""
    clean_values = {key: value.replace("\r", "").replace("\n", "").strip() for key, value in values.items()}
    lines: list[str] = []
    replaced: set[str] = set()
    if env_path.is_file():
        for raw_line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = raw_line.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                current_key = stripped.split("=", 1)[0].strip()
                if current_key in clean_values:
                    lines.append(f"{current_key}={clean_values[current_key]}")
                    replaced.add(current_key)
                    continue
            lines.append(raw_line)
    for key, value in clean_values.items():
        if key not in replaced:
            lines.append(f"{key}={value}")
    raw = ("\n".join(lines).rstrip() + "\n").encode("utf-8")
    if restrict_permissions:
        # Upgrade legacy Windows ACLs (e.g. (R,W) without D) so the replace below is allowed.
        restrict_secret_file_permissions(env_path)
    atomic_write_bytes(env_path, raw, mode=0o600 if restrict_permissions and os.name != "nt" else None)
    if restrict_permissions:
        restrict_secret_file_permissions(env_path)
    return env_path


def remove_env_keys(
    env_path: Path,
    keys: set[str] | tuple[str, ...] | list[str],
    *,
    restrict_permissions: bool = True,
) -> Path:
    """Atomically remove specific key entries from a .env file while preserving comments and other keys."""
    targets = {str(k).strip() for k in keys if str(k).strip()}
    if not targets or not env_path.is_file():
        return env_path
    kept: list[str] = []
    changed = False
    for raw_line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = raw_line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            current_key = stripped.split("=", 1)[0].strip()
            if current_key in targets:
                changed = True
                continue
        kept.append(raw_line)
    if not changed:
        return env_path
    raw = (("\n".join(kept).rstrip() + "\n") if kept else "").encode("utf-8")
    if restrict_permissions:
        restrict_secret_file_permissions(env_path)
    atomic_write_bytes(env_path, raw, mode=0o600 if restrict_permissions and os.name != "nt" else None)
    if restrict_permissions:
        restrict_secret_file_permissions(env_path)
    return env_path
