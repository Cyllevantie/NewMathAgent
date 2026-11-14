# -*- coding: utf-8 -*-
"""Resolve a color family + binding into STYLE dotted-path updates.

Generation-time only.  Delivered figure.py must contain literal values and
must not import this module.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAMILY_DIR = ROOT / "grammar" / "color_families"
GENERATED_DIR = FAMILY_DIR / "generated"
BINDINGS_PATH = ROOT / "grammar" / "color_bindings.json"
PROFILES_PATH = ROOT / "grammar" / "color_profiles.json"

_MISSING = object()
_CACHE = {}


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_families() -> dict:
    if "families" in _CACHE:
        return _CACHE["families"]
    families = {}
    for path in sorted(FAMILY_DIR.glob("*.json")):
        if path.name == "schema.json":
            continue
        data = _read_json(path)
        if isinstance(data, dict) and data.get("id"):
            families[data["id"]] = data
    for path in sorted(GENERATED_DIR.glob("*.json")):
        data = _read_json(path)
        if isinstance(data, dict) and data.get("id"):
            families[data["id"]] = data
    _CACHE["families"] = families
    return families


def get_family(family_id: str) -> dict:
    families = load_families()
    if family_id not in families:
        raise KeyError(f"unknown color family {family_id!r}; known={sorted(families)}")
    return families[family_id]


def load_profiles() -> dict:
    if "profiles" not in _CACHE:
        _CACHE["profiles"] = _read_json(PROFILES_PATH)["figures"]
    return _CACHE["profiles"]


def get_profile(index: str) -> dict:
    profile = load_profiles().get(index)
    if profile is None:
        raise KeyError(f"unknown figure index {index!r}")
    return profile


def load_bindings() -> dict:
    if "bindings" not in _CACHE:
        _CACHE["bindings"] = _read_json(BINDINGS_PATH)["bindings"]
    return _CACHE["bindings"]


def _get_path(style: dict, path: str):
    node = style
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return _MISSING
        node = node[part]
    return node


def _adapt(value, target):
    """Fit a family value to the shape/length of the existing STYLE value."""
    if isinstance(target, list):
        if not target:
            return []
        if isinstance(value, (list, tuple)):
            source = list(value)
            if not source:
                return []
            return [source[i % len(source)] for i in range(len(target))]
        return [str(value)] * len(target)
    if isinstance(target, dict):
        keys = list(target)
        if isinstance(value, (list, tuple)):
            source = list(value)
            if not source:
                return {}
            return {key: source[i % len(source)] for i, key in enumerate(keys)}
        return {key: str(value) for key in keys}
    if isinstance(value, (list, tuple)):
        return value[0] if value else ""
    return value


def _role_value(family: dict, role: str):
    if role in family.get("semantic", {}):
        return family["semantic"][role]
    if role == "series":
        return family["categorical_line"]
    if role == "bars":
        return family["bar_series"]
    if role == "pair":
        return family["anchor_pair"]
    if role == "fill_pairs":
        fills = family["categorical_fill"]
        edges = family["categorical_line"]
        count = max(len(fills), len(edges))
        return [{"fill": fills[i % len(fills)], "edge": edges[i % len(edges)]}
                for i in range(count)]
    if role == "bar_a":
        return family["anchor_pair"][0]
    if role == "bar_b":
        return family["anchor_pair"][1]
    if role in family:
        return family[role]
    return _MISSING


def resolve(index: str, family_id: str, style: dict) -> tuple[dict, list[str]]:
    """Return ({dotted_path: value}, warnings)."""
    profile = get_profile(index)
    scope = profile.get("scope")
    if scope in {"locked", "fixed"}:
        return {}, [f"{index}: scope={scope}; no color-family update"]
    if family_id == "C1":
        # C1 is the existing library baseline, not a re-colouring pass.
        return {}, [f"{index}: C1 baseline; no update"]
    family = get_family(family_id)
    binding_name = profile.get("binding")
    binding = load_bindings().get(binding_name, {})
    if not binding:
        return {}, [f"{index}: empty binding {binding_name!r}"]
    updates = {}
    warnings = []
    for role, paths in binding.items():
        value = _role_value(family, role)
        if value is _MISSING:
            warnings.append(f"{index}: family {family_id} missing role {role}")
            continue
        for path in paths:
            current = _get_path(style, path)
            if current is _MISSING:
                continue
            updates[path] = _adapt(value, current)
    return updates, warnings


def describe(index: str, family_id: str) -> str:
    profile = get_profile(index)
    return (f"{index} {profile.get('name', '')}: scope={profile.get('scope')} "
            f"binding={profile.get('binding')} family={family_id}")
