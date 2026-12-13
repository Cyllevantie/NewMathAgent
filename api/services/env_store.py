"""Local .env secret reader/writer that never echoes plaintext API keys to API clients."""

from __future__ import annotations

import logging
import os
import subprocess
from pathlib import Path

from core.contracts.app_paths import AppPaths

logger = logging.getLogger(__name__)


def restrict_secret_file_permissions(path: Path) -> None:
    """Restrict .env file permissions to the current user on POSIX (0600) and Windows (ACL)."""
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
            ["icacls", str(path), "/inheritance:r", "/grant:r", f"{principal}:(R,W)"],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
        if res.returncode != 0:
            logger.warning("icacls failed for %s (rc=%s): %s", path, res.returncode, (res.stderr or res.stdout).strip())
    except (OSError, subprocess.TimeoutExpired):
        logger.warning("Unable to tighten Windows ACL for %s", path, exc_info=True)


def _parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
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


def read_secret(key: str, app_paths: AppPaths | None = None) -> str:
    """Resolve a secret from .env first and process environment second."""
    paths = app_paths or AppPaths.default()
    file_vals = _parse_env_file(paths.env_file)
    if file_vals.get(key):
        return file_vals[key]
    return str(os.environ.get(key) or "").strip()


def write_secrets(values: dict[str, str], app_paths: AppPaths | None = None) -> Path:
    """Atomically upsert a related set of local secret and metadata entries."""
    paths = app_paths or AppPaths.default()
    env_path = paths.env_file
    env_path.parent.mkdir(parents=True, exist_ok=True)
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
    tmp = env_path.with_suffix(".env.tmp")
    tmp.write_bytes(("\n".join(lines).rstrip() + "\n").encode("utf-8"))
    os.replace(tmp, env_path)
    restrict_secret_file_permissions(env_path)
    return env_path


def read_secret_with_origin(secret_key: str, origin_key: str, app_paths: AppPaths | None = None) -> tuple[str, str]:
    """Resolve a secret and its endpoint marker from the same configuration source."""
    paths = app_paths or AppPaths.default()
    values = _parse_env_file(paths.env_file)
    if values.get(secret_key):
        return values[secret_key], values.get(origin_key, "")
    return str(os.environ.get(secret_key) or "").strip(), str(os.environ.get(origin_key) or "").strip()


def write_secret(key: str, value: str, app_paths: AppPaths | None = None) -> Path:
    """Atomically upsert one key=value entry inside the repository .env file."""
    return write_secrets({key: value}, app_paths)


def mask_secret(secret: str) -> str:
    """Return a non-reversible masked preview of a secret key."""
    s = secret.strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "*" * len(s)
    return f"{s[:4]}...{s[-4:]}"
