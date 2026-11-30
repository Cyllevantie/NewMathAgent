# -*- coding: utf-8 -*-
"""Resolve the active paper profile from the frontend selection and the paper.

`runtime/effective_profile.json` is written when the user selects a template;
`paper/structure.json` is written by ⑨ when it assembles that template.  When
their template ids disagree, the explicit frontend selection wins until ⑨
rewrites the paper structure.  Every consumer (server prompts, figure context,
publication policy) must use this same rule.
"""
from __future__ import annotations

import json
from pathlib import Path


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def active_profile(root) -> dict:
    root = Path(root)
    paper = _read(root / "paper/structure.json")
    effective = _read(root / "runtime/effective_profile.json")
    if paper and effective and paper.get("template") != effective.get("template"):
        return effective
    return paper or effective or {}


def active_language(root, default: str = "zh") -> str:
    profile = active_profile(root)
    language = str(profile.get("language") or "")
    if language not in {"zh", "en"}:
        template = str(profile.get("template") or "")
        language = template.split("/", 1)[0] if "/" in template else ""
    return language if language in {"zh", "en"} else default
