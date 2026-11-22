# -*- coding: utf-8 -*-
"""Assess whether a template can express a claim, and how.

Selection is description-first; this module answers the second question:
*given the fields the claim actually has, what is the cheapest adaptation?*

Modes, in order:
  bind        every required slot is directly available
  degrade     only optional/decorative slots are missing; drop them
  derive      a missing core slot can be built by a declared view recipe
  synthesize  the template's core grammar cannot be bound; use its fallback
  blocked     none of the above

The templates are references, not schemas: ``config/template_adaptation.json``
declares which slots are core, which are decoration, and which fallback keeps
the same visual grammar.
"""
from __future__ import annotations

import json
from pathlib import Path

import recipe_readiness

CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "template_adaptation.json"
OPTIONAL_FIELDS = {"labels", "style", "level", "threshold", "note",
                   "annotations", "reference", "bands", "markers",
                   "xlabel", "ylabel", "zlabel", "title", "order"}
CONTAINER_STRUCTURES = {
    "series": {"series", "event", "grid"},
    "groups": {"distribution", "groups", "ranking", "composition"},
    "features": {"distribution", "paired"},
    "panels": {"groups", "ranking", "composition", "distribution"},
    "values": {"distribution", "groups", "ranking", "composition",
               "response_surface", "series"},
    "data": {"grid", "series", "matrix", "distribution", "response_surface"},
    "points": {"grid", "distribution", "series"},
    "curves": {"series", "grid"},
    "matrix": {"matrix"},
    "rows": {"matrix"},
    "columns": {"matrix"},
    "categories": {"groups", "ranking", "composition"},
    "events": {"event", "series"},
}
NAME_ROLE_ALIASES = {
    "z": "value", "field": "value", "values": "value",
    "categories": "category", "groups": "group",
}
_CONFIG: dict | None = None


def load_config() -> dict:
    global _CONFIG
    if _CONFIG is None:
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            data = {}
        _CONFIG = data if isinstance(data, dict) else {}
    return _CONFIG


def template_config(atlas: str) -> dict:
    entry = (load_config().get("templates") or {}).get(str(atlas))
    return entry if isinstance(entry, dict) else {}


def recipe_config(name: str) -> dict:
    entry = (load_config().get("recipes") or {}).get(str(name))
    return entry if isinstance(entry, dict) else {}


def purpose(atlas: str, row: dict | None = None) -> str:
    entry = template_config(atlas)
    if entry.get("purpose"):
        return str(entry["purpose"])
    if row:
        return " ".join(str(x) for x in (row.get("name"), row.get("when"),
                                         row.get("description"),
                                         row.get("data_shape")) if x)
    return ""


def _available(name: str, roles: set[str], kinds: set[str],
               fields: set[str]) -> bool:
    if name in OPTIONAL_FIELDS or name in fields:
        return True
    if name in roles or NAME_ROLE_ALIASES.get(name) in roles:
        return True
    # Event timelines need label+time columns, not merely an "event" structure:
    # a series bundle with a threshold event has time/value but no labels.
    if name == "events":
        return bool({"event", "time"} <= fields
                    or {"label", "time"} <= fields)
    if name == "groups" and {"group", "value"} <= fields:
        return True
    allowed = CONTAINER_STRUCTURES.get(name)
    return bool(allowed and (kinds & allowed))


def _recipe_ready(recipe: str, roles: set[str], kinds: set[str],
                  fields: set[str], series_count: int) -> bool:
    required = set(recipe_config(recipe).get("requires") or [])
    if not required:
        return False
    have: set[str] = set()
    if series_count >= 2:
        have.add("series_wide")
    if roles & {"x", "time", "spatial"} or "x" in fields:
        have.add("x")
    if kinds & {"grid", "response_surface"}:
        have.add("grid")
    if "level" in fields or "threshold" in fields:
        have.add("level")
    if "series" in roles or kinds & {"series", "event"}:
        have.add("series")
    if "groups" in roles or kinds & {"groups", "distribution", "ranking", "grid"}             or {"group", "value"} <= fields:
        have.add("groups")
    if "N" in fields or "resolution" in fields:
        have.add("convergence")
    if "values" in fields:
        have.add("values")
    if "paired" in kinds or {"a", "b"} <= fields:
        have.add("paired")
    if (kinds & {"matrix", "response_surface"}
            or {"rows", "columns"} <= fields or "matrix" in fields):
        have.add("matrix")
    # Sensitivity bundles store signed percentage changes; the sign is data,
    # not a structural capability, so the recipe may assume it.
    if "signed" in required:
        have.add("signed")
    return required <= have


def assess(atlas: str, row: dict, roles: set[str], kinds: set[str],
           fields: set[str], series_count: int = 0) -> dict:
    """Return ``{mode, missing, drop, fallback, reasons}`` for one template."""
    entry = template_config(atlas)
    required = [str(x) for x in (row.get("required_fields") or [])]
    core = [str(x) for x in (entry.get("core") or required)]
    optional = {str(x) for x in (entry.get("optional") or [])}
    optional |= {str(x) for x in (row.get("optional_fields") or [])}
    missing = [name for name in required
               if not _available(name, roles, kinds, fields)]
    missing_core = [name for name in core
                    if not _available(name, roles, kinds, fields)]
    reasons: list[str] = []

    shape = str(row.get("data_shape") or "").lower()
    if shape.startswith(("grid", "moving grid")) \
            and not (kinds & {"grid", "response_surface", "matrix"}):
        reasons.append("shape:needs_grid")
    recipe = str(entry.get("recipe") or "")
    paired_from_grid = (recipe in {"paired_half_violin", "grouped_paired_raincloud"}
                        and bool(kinds & {"grid", "response_surface"}))
    if "paired" in shape and "paired" not in kinds and not paired_from_grid:
        reasons.append("shape:needs_paired")
    if atlas == "D69" and series_count <= 1:
        reasons.append("shape:single_series")
    shape_blocked = bool(reasons)

    if not shape_blocked and not missing:
        return {"mode": "bind", "missing": [], "drop": [],
                "fallback": "", "reasons": []}
    if not shape_blocked and set(missing) <= optional:
        drop = [name for name in (entry.get("drop_order") or [])
                if name in missing] or sorted(missing)
        return {"mode": "degrade", "missing": missing, "drop": drop,
                "fallback": "", "reasons": ["drop:" + ",".join(drop)]}
    recipe = str(entry.get("recipe") or "")
    if not shape_blocked and recipe and _recipe_ready(
            recipe, roles, kinds, fields, series_count):
        return {"mode": "derive", "missing": missing_core or missing,
                "drop": [], "fallback": "",
                "reasons": [f"recipe:{recipe}"]}
    if not shape_blocked and entry.get("fallback"):
        return {"mode": "synthesize", "missing": missing_core or missing,
                "drop": [], "fallback": str(entry["fallback"]),
                "reasons": ["fallback:" + str(entry["fallback"])]}
    return {"mode": "blocked", "missing": missing_core or missing,
            "drop": [], "fallback": "",
            "reasons": reasons or ["missing_core:" + ",".join(missing_core or missing)]}


def readiness(atlas: str, assessment: dict, sources: list[dict]) -> dict:
    """Check execution prerequisites separately from the adaptation strategy."""
    if assessment.get("mode") == "blocked":
        return {"status": "unsupported", "reasons": assessment.get("reasons") or [],
                "bindings": {}}
    recipe = str(template_config(atlas).get("recipe") or "")
    return recipe_readiness.candidate(atlas, str(assessment.get("mode") or ""),
                                      recipe, sources)


def mode_bonus(mode: str) -> float:
    return {"bind": 0.5, "degrade": 0.35, "derive": 0.25,
            "synthesize": 0.1}.get(str(mode), 0.0)
