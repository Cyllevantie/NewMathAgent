"""Canonical NMA tool names at the model, stdio and user-facing log boundaries."""
from __future__ import annotations

import re

_SCOPED = re.compile(
    r"(?<![a-zA-Z0-9_])mcp(?:__nma_[uU]([1-5])__(?:mcp_)?|_nma_[uU]([1-5])_)([a-z][a-z0-9_]*)"
)


def public_tool_name(unit: str, key: str) -> str:
    return f"mcp_nma_{unit.upper()}_{key.removeprefix('mcp_')}"


def normalize_tool_names(text: str) -> str:
    """Translate both legacy ZCode namespaces without changing third-party tools."""
    if not text or "mcp" not in text:
        return text
    return _SCOPED.sub(lambda m: f"mcp_nma_U{m[1] or m[2]}_{m[3]}", text)


def action_name(name: str) -> str:
    raw = name.strip()
    match = _SCOPED.fullmatch(raw)
    if match:
        return match[3]
    if raw.startswith("mcp__") and "__" in raw[5:]:
        raw = raw.rsplit("__", 1)[-1]
    return raw.removeprefix("mcp_")
