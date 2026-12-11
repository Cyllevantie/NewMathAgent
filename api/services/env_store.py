"""Local .env secret reader/writer that never echoes plaintext API keys to API clients."""

from __future__ import annotations

import os
from pathlib import Path

from core.contracts.app_paths import AppPaths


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


def write_secret(key: str, value: str, app_paths: AppPaths | None = None) -> Path:
    """Atomically upsert one key=value entry inside the repository .env file."""
    paths = app_paths or AppPaths.default()
    env_path = paths.env_file
    env_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned_val = value.replace("\r", "").replace("\n", "").strip()

    lines: list[str] = []
    replaced = False
    if env_path.is_file():
        for raw_line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = raw_line.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                k = stripped.split("=", 1)[0].strip()
                if k == key:
                    lines.append(f"{key}={cleaned_val}")
                    replaced = True
                    continue
            lines.append(raw_line)
    if not replaced:
        lines.append(f"{key}={cleaned_val}")

    tmp = env_path.with_suffix(".env.tmp")
    tmp.write_bytes(("\n".join(lines).rstrip() + "\n").encode("utf-8"))
    os.replace(tmp, env_path)
    return env_path


def mask_secret(secret: str) -> str:
    """Return a non-reversible masked preview of a secret key."""
    s = secret.strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "*" * len(s)
    return f"{s[:4]}...{s[-4:]}"
