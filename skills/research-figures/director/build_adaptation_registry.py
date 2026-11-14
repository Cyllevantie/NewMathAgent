#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Fill ``config/template_adaptation.json`` for every panel/subfigure template.

The registry is a coverage table, not a promise that every template can be
synthesized from the current bundles.  Each entry gets a status:

  recipe          a declared adaptation recipe exists
  bind            required fields can be bound directly when the data has them
  needs_model     requires model outputs (ROC/SHAP/Taylor/residual/STL/...)
  geometry        requires geometry/mechanism parameters rather than a bundle
  figure_only     medium=figure, cannot be a panel

Existing hand-written entries are preserved; only missing templates get a
default entry, and existing entries get a ``status`` field if absent.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import adapt_recipes  # noqa: E402

ATLAS = HERE.parent / "atlas"
CONFIG = HERE.parents[2] / "config" / "template_adaptation.json"
MODEL_TERMS = ("ROC", "SHAP", "Taylor", "预测", "残差", "STL", "交叉验证",
               "CV", "校准", "火山", "相关矩阵", "网络", "和弦", "Mantel",
               "树", "雷达", "环形热图", "流线", "相图")
GEOMETRY_FAMILIES = {"mechanism"}


def _load(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


def _catalog() -> list[dict]:
    taxonomy = _load(ATLAS / "taxonomy.json")
    registry = _load(ATLAS / "panel_registry.json")
    by_index = {str(entry.get("index")): entry
                for entry in registry.values() if isinstance(entry, dict)}
    out = []
    for member in taxonomy.get("figures") or []:
        if not isinstance(member, dict):
            continue
        atlas = str(member.get("index") or "")
        entry = by_index.get(atlas) or {}
        folder = str(member.get("folder") or "")
        manifest = _load(ATLAS / folder / "manifest.json") \
            if (ATLAS / folder / "manifest.json").is_file() else {}
        out.append({
            "atlas": atlas,
            "name": str(member.get("name") or manifest.get("name") or atlas),
            "family": str(member.get("family") or manifest.get("family") or ""),
            "medium": str(entry.get("medium") or ""),
            "when": str(member.get("when") or manifest.get("when") or ""),
            "description": str(manifest.get("description") or ""),
            "data_shape": str(manifest.get("data_shape") or ""),
            "required": [str(v).split("[", 1)[0]
                         for v in (manifest.get("required_fields") or [])],
            "optional": [str(v).split("[", 1)[0]
                         for v in (manifest.get("optional_fields") or [])],
        })
    return out


def _status(row: dict, recipe_by_atlas: dict[str, str]) -> tuple[str, str]:
    if row["medium"] == "figure":
        return "figure_only", "medium=figure，只能单独出图"
    atlas = row["atlas"]
    if atlas in recipe_by_atlas:
        return "recipe", recipe_by_atlas[atlas]
    text = " ".join((row["name"], row["when"], row["description"]))
    if any(term in text for term in MODEL_TERMS):
        return "needs_model", "需要模型输出/特定统计对象，不能只靠视图派生"
    if row["family"] in GEOMETRY_FAMILIES:
        return "geometry", "需要几何/机理参数，数据 bundle 不是唯一来源"
    return "bind", "required_fields 可直接绑定"


def build(project_root: Path, write: bool = False) -> dict:
    from adapt_recipes import RECIPE_ATLAS
    # One template can carry several recipes (D78: dual-axis bands and
    # Pareto).  The first entry is its primary data shape; later ones are
    # alternate views and must not overwrite the assessment recipe.
    recipe_by_atlas: dict[str, str] = {}
    for recipe, atlas in RECIPE_ATLAS.items():
        recipe_by_atlas.setdefault(atlas, recipe)
    config = _load(project_root / "config" / "template_adaptation.json")
    templates = config.get("templates")
    if not isinstance(templates, dict):
        templates = {}
    for row in _catalog():
        atlas = row["atlas"]
        status, reason = _status(row, recipe_by_atlas)
        entry = templates.get(atlas)
        if not isinstance(entry, dict):
            entry = {
                "purpose": row["description"] or row["when"] or row["name"],
                "core": row["required"] or [],
                "optional": row["optional"] or [],
                "status": status,
                "status_reason": reason,
            }
            templates[atlas] = entry
        else:
            entry.setdefault("purpose", row["description"] or row["when"] or row["name"])
            entry.setdefault("core", row["required"] or [])
            entry.setdefault("optional", row["optional"] or [])
            # Status is derived from the recipe table and the manifest; a
            # stale hand-set value would make coverage lie after a new recipe.
            entry["status"] = status
            entry["status_reason"] = reason
        if atlas in recipe_by_atlas:
            entry["recipe"] = recipe_by_atlas[atlas]
    config["templates"] = dict(sorted(templates.items()))
    config.setdefault("schema_version", 1)
    if write:
        (project_root / "config" / "template_adaptation.json").write_text(
            json.dumps(config, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    return config


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    config = build(Path(args.root), write=args.write)
    counts = {}
    for entry in config["templates"].values():
        status = str((entry or {}).get("status") or "")
        counts[status] = counts.get(status, 0) + 1
    print(json.dumps({"templates": len(config["templates"]),
                      "statuses": counts}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
