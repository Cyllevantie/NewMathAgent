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
_TAXONOMY_INDEX: dict[str, dict] | None = None


def _taxonomy_by_atlas() -> dict[str, dict]:
    global _TAXONOMY_INDEX
    if _TAXONOMY_INDEX is None:
        tax_path = Path(__file__).resolve().parents[1] / "atlas" / "taxonomy.json"
        try:
            data = json.loads(tax_path.read_text(encoding="utf-8-sig"))
            rows = data.get("figures") if isinstance(data, dict) else []
            _TAXONOMY_INDEX = {
                str(row.get("index")): row
                for row in (rows or [])
                if isinstance(row, dict) and row.get("index")
            }
        except (OSError, ValueError):
            _TAXONOMY_INDEX = {}
    return _TAXONOMY_INDEX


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


def template_hints(atlas: str, row: dict | None = None) -> dict:
    """Return concise adaptation and source-template hints for ``atlas``."""
    atlas_id = str(atlas or "")
    entry = template_config(atlas_id)
    tax = _taxonomy_by_atlas().get(atlas_id) or {}
    folder = str((row or {}).get("folder") or tax.get("folder") or "")
    figure_py = f"skills/research-figures/atlas/{folder}/figure.py" if folder else ""
    return {
        "atlas": atlas_id,
        "family": str((row or {}).get("family") or tax.get("family") or ""),
        "recipe": str(entry.get("recipe") or ""),
        "fallback": str(entry.get("fallback") or ""),
        "drop_order": list(entry.get("drop_order") or []),
        "figure_py": figure_py,
    }


def inspect_mismatches(refs: list[dict], figures: dict) -> list[dict]:
    """Detect unit/cardinality mismatches in referenced bundles and advise in-template adaptation."""
    hints: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    seen_bundles: set[str] = set()

    for ref in refs or []:
        if not isinstance(ref, dict):
            continue
        bundle = str(ref.get("bundle") or "")
        if not bundle or bundle in seen_bundles:
            continue
        seen_bundles.add(bundle)
        entry = (figures or {}).get(bundle)
        if not isinstance(entry, dict):
            continue
        fields = entry.get("fields") or {}

        # Group series structures sharing the same x-axis and 1D shape
        by_x: dict[str, list[str]] = {}
        for st in entry.get("structures") or []:
            if not isinstance(st, dict):
                continue
            kind = str(st.get("kind") or "")
            if kind == "series":
                x = str(st.get("x") or st.get("time") or "")
                raw_series = st.get("series") or st.get("value") or []
                if isinstance(raw_series, str):
                    names = [raw_series]
                elif isinstance(raw_series, dict):
                    names = list(raw_series.values())
                else:
                    names = [str(n) for n in raw_series if n]
                if not names:
                    continue
                if len(names) > 6:
                    key = ("high_series_count", bundle, x)
                    if key not in seen:
                        seen.add(key)
                        hints.append({
                            "kind": "high_series_count",
                            "bundle": bundle,
                            "x": x,
                            "count": len(names),
                            "limit": 6,
                            "strategy": "select_representative_in_template",
                            "advice": "保留原折线/剖面模板（如 D69/D62），抽 4–6 条代表性分位或关键时刻曲线，其余退灰或改用热图/小多图，不平地重造",
                        })
                if x:
                    bucket = by_x.setdefault(x, [])
                    for n in names:
                        if n not in bucket:
                            bucket.append(n)
            elif kind == "groups":
                cat = str(st.get("category") or st.get("categories") or "")
                meta = fields.get(cat) or {}
                shape = meta.get("shape") or []
                if isinstance(shape, list) and shape and isinstance(shape[0], int) and shape[0] > 12:
                    key = ("high_category_count", bundle, cat)
                    if key not in seen:
                        seen.add(key)
                        hints.append({
                            "kind": "high_category_count",
                            "bundle": bundle,
                            "field": cat,
                            "count": int(shape[0]),
                            "limit": 12,
                            "strategy": "top_k_plus_summary_in_template",
                            "advice": "保留排序条形/棒棒糖模板（如 D141/D72），先用 derive_views --op rank 取 Top-K + 汇总，不平地重造",
                        })

        for x, names in by_x.items():
            x_shape = tuple((fields.get(x) or {}).get("shape") or [])
            unit_map: dict[str, list[str]] = {}
            for name in names:
                meta = fields.get(name) or {}
                u = str(meta.get("unit") or "").strip()
                if not u:
                    continue
                n_shape = tuple(meta.get("shape") or [])
                if x_shape and n_shape and x_shape != n_shape:
                    continue
                unit_map.setdefault(u, []).append(name)
            if len(unit_map) == 2:
                key = ("multi_unit_series", bundle, x)
                if key not in seen:
                    seen.add(key)
                    hints.append({
                        "kind": "multi_unit_series",
                        "bundle": bundle,
                        "x": x,
                        "unit_count": 2,
                        "unit_groups": [{"unit": u, "fields": flds} for u, flds in unit_map.items()],
                        "strategy": "dual_axis_template",
                        "recommended_templates": ["D111", "D78"],
                        "addon_alternative": "options.secondary_overlay",
                        "advice": "同 x 轴含 2 种不同量纲，优先双轴模板（D111/D78）或单图 secondary_overlay，勿合并到单 y 轴",
                    })
            elif len(unit_map) >= 3:
                key = ("multi_unit_series", bundle, x)
                if key not in seen:
                    seen.add(key)
                    hints.append({
                        "kind": "multi_unit_series",
                        "bundle": bundle,
                        "x": x,
                        "unit_count": len(unit_map),
                        "unit_groups": [{"unit": u, "fields": flds} for u, flds in unit_map.items()],
                        "strategy": "split_side_by_side_by_unit",
                        "recommended_layout": "side_by_side",
                        "advice": "同 x 轴含 >=3 种量纲，按量纲拆为共享 x 轴的并排/堆叠面板，不在同一模板里硬挤多轴",
                    })

    return hints
