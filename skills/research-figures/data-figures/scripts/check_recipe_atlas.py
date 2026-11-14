#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Check the item-by-item ``old recipe -> atlas D`` map.

``assets/recipe_atlas_map.json`` is the bridge between the legacy
``data-figures/assets/recipes.json`` vocabulary and the 140-template atlas.
This checker makes the table falsifiable:

  * every recipe id, declared alias, ``_AXES_RECIPES`` spelling and
    ``_CUSTOM_ONLY`` spelling has exactly one entry;
  * every non-composite entry names a real atlas id, and the D index agrees
    with ``atlas/taxonomy.json``;
  * the atlas folder and ``figure.py`` exist;
  * aliases resolve to the same D as their target recipe;
  * the one historical name collision (``split-violin-corr-matrix`` is both a
    recipe id and an alias) is resolved the way ``studio`` resolves it;
  * overlapping entries in ``atlas/aliases.json`` do not contradict the table.

Usage:
    python skills/research-figures/data-figures/scripts/check_recipe_atlas.py
    python .../check_recipe_atlas.py --json
    python .../check_recipe_atlas.py --out reports/recipe_atlas.json
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parents[1]          # .../skills/research-figures
INDEX_RE = re.compile(r"^D\d{2,3}$")
RECIPE_MODES = {"same-id", "remap", "composite"}
ALIAS_MODES = {"alias", "alias-shadowed"}
DISPATCH_MODE = "dispatch-alias"
CUSTOM_MODE = "custom-alias"


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


def _assigned_value(tree: ast.Module, name: str):
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return node.value
    return None


def _literal_keys(studio_path: Path, name: str) -> set[str]:
    """Keys of a studio dict/set literal, read without importing matplotlib."""
    try:
        tree = ast.parse(studio_path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return set()
    value = _assigned_value(tree, name)
    if isinstance(value, ast.Dict):
        return {k.value for k in value.keys
                if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    if isinstance(value, (ast.Set, ast.List, ast.Tuple)):
        return {k.value for k in value.elts
                if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    return set()


def _dispatch_keys(studio_path: Path) -> set[str]:
    return _literal_keys(studio_path, "_AXES_RECIPES")


def _custom_keys(studio_path: Path) -> set[str]:
    return _literal_keys(studio_path, "_CUSTOM_ONLY")


def _index_maps(taxonomy: dict) -> tuple[dict, dict]:
    by_id = {}
    by_index = {}
    for figure in taxonomy.get("figures") or []:
        if not isinstance(figure, dict):
            continue
        fid = str(figure.get("id") or "")
        index = str(figure.get("index") or "")
        if fid:
            by_id[fid] = figure
        if index:
            by_index[index] = figure
    return by_id, by_index


def _entry_issue(issues: list[str], where: str, entry: dict,
                 by_id: dict, atlas_root: Path,
                 medium_by_index: dict) -> None:
    """Validate the atlas half of one entry (shared by recipes and aliases)."""
    atlas = entry.get("atlas")
    target = entry.get("target")
    if atlas is None and target is None:
        return
    if not isinstance(atlas, str) or not INDEX_RE.fullmatch(atlas):
        issues.append(f"{where}: atlas 必须是 Dnn 编号或 null，得到 {atlas!r}")
        return
    if not isinstance(target, str) or not target:
        issues.append(f"{where}: target 必须是非空 atlas id，得到 {target!r}")
        return
    figure = by_id.get(target)
    if figure is None:
        issues.append(f"{where}: target {target!r} 不在 atlas/taxonomy.json")
        return
    if str(figure.get("index")) != atlas:
        issues.append(
            f"{where}: atlas={atlas} 与 taxonomy 中 {target} 的编号 "
            f"{figure.get('index')} 不一致")
    folder = str(figure.get("folder") or "")
    if not folder:
        issues.append(f"{where}: taxonomy 没有给 {target} 配 folder")
    elif not (atlas_root / folder / "figure.py").is_file():
        issues.append(f"{where}: 模板文件不存在 {folder}/figure.py")
    medium = entry.get("medium")
    if medium not in {"panel", "subfigure", "figure"}:
        issues.append(f"{where}: medium={medium!r} 必须是 panel/subfigure/figure")
    elif medium_by_index and medium != medium_by_index.get(atlas):
        issues.append(
            f"{where}: medium={medium}，但 panel_registry 把 {atlas} 判成 "
            f"{medium_by_index.get(atlas)}")


def check(root: str | Path | None = None) -> dict:
    skill_root = Path(root or DEFAULT_ROOT).resolve()
    issues: list[str] = []
    advisories: list[str] = []
    counts: dict[str, int] = {}

    try:
        recipes_doc = _load(skill_root / "data-figures" / "assets" / "recipes.json")
        map_doc = _load(skill_root / "data-figures" / "assets" / "recipe_atlas_map.json")
        taxonomy = _load(skill_root / "atlas" / "taxonomy.json")
    except (OSError, ValueError) as exc:
        return {"checker": "check_recipe_atlas", "issues": [str(exc)],
                "advisories": [], "counts": {}, "ok": False}

    by_id, _by_index = _index_maps(taxonomy)
    atlas_root = skill_root / "atlas"
    medium_by_index: dict = {}
    try:
        atlas_path = str(atlas_root)
        if atlas_path not in sys.path:
            sys.path.insert(0, atlas_path)
        from atlas_runtime import panel_registry
        medium_by_index = {v["index"]: v["medium"]
                           for v in panel_registry.build(atlas_root).values()}
    except Exception as exc:          # noqa: BLE001 - taxonomy check still runs
        advisories.append(f"panel_registry 不可用，跳过 medium 核对：{exc}")
    recipe_ids = [str(r.get("id") or "") for r in recipes_doc.get("recipes") or []
                  if isinstance(r, dict) and r.get("id")]
    alias_keys = [str(k) for k in (recipes_doc.get("aliases") or {})]
    map_recipes = map_doc.get("recipes")
    map_aliases = map_doc.get("aliases")
    map_dispatch = map_doc.get("dispatch_aliases", {})
    map_custom = map_doc.get("custom_aliases", {})
    if not isinstance(map_recipes, dict):
        issues.append("recipe_atlas_map.json: recipes 必须是对象")
        map_recipes = {}
    if not isinstance(map_aliases, dict):
        issues.append("recipe_atlas_map.json: aliases 必须是对象")
        map_aliases = {}
    if not isinstance(map_dispatch, dict):
        issues.append("recipe_atlas_map.json: dispatch_aliases 必须是对象")
        map_dispatch = {}
    if not isinstance(map_custom, dict):
        issues.append("recipe_atlas_map.json: custom_aliases 必须是对象")
        map_custom = {}

    for rid in recipe_ids:
        if rid not in map_recipes:
            issues.append(f"recipe {rid!r}: 映射表缺这一条")
    for rid in map_recipes:
        if rid not in recipe_ids:
            issues.append(f"recipe {rid!r}: 映射表有，但 recipes.json 没有")
    for name in alias_keys:
        if name not in map_aliases:
            issues.append(f"alias {name!r}: 映射表缺这一条")
    for name in map_aliases:
        if name not in alias_keys:
            issues.append(f"alias {name!r}: 映射表有，但 recipes.json 没有")

    declared_names = set(recipe_ids) | set(alias_keys)
    dispatch_keys = _dispatch_keys(skill_root / "data-figures" / "scripts" / "studio.py")
    for name in sorted(dispatch_keys - declared_names):
        if name not in map_dispatch:
            issues.append(f"dispatch alias {name!r}: 映射表缺这一条")
    for name in map_dispatch:
        if name in declared_names:
            issues.append(f"dispatch alias {name!r}: 与 recipe/alias 重名")
        if name not in dispatch_keys:
            issues.append(f"dispatch alias {name!r}: studio._AXES_RECIPES 里没有")

    custom_keys = _custom_keys(skill_root / "data-figures" / "scripts" / "studio.py")
    expected_custom = custom_keys - declared_names - dispatch_keys
    for name in sorted(expected_custom):
        if name not in map_custom:
            issues.append(f"custom alias {name!r}: 映射表缺这一条")
    for name in map_custom:
        if name in declared_names or name in dispatch_keys:
            issues.append(f"custom alias {name!r}: 与 recipe/alias/dispatch 重名")
        if name not in custom_keys:
            issues.append(f"custom alias {name!r}: studio._CUSTOM_ONLY 里没有")

    for rid, entry in map_recipes.items():
        where = f"recipe {rid!r}"
        if not isinstance(entry, dict):
            issues.append(f"{where}: 条目必须是对象")
            continue
        mode = str(entry.get("mode") or "")
        if mode not in RECIPE_MODES:
            issues.append(f"{where}: mode={mode!r} 不在 {sorted(RECIPE_MODES)}")
        if not str(entry.get("note") or "").strip():
            issues.append(f"{where}: note 不能为空")
        if "data" in entry and not isinstance(entry.get("data"), str):
            issues.append(f"{where}: data 必须是字符串")
        if mode == "composite":
            if entry.get("atlas") is not None or entry.get("target") is not None:
                issues.append(f"{where}: composite 条目的 atlas/target 必须是 null")
            if entry.get("medium") is not None:
                issues.append(f"{where}: composite 条目的 medium 必须是 null")
            continue
        if entry.get("atlas") is None:
            issues.append(f"{where}: mode={mode} 的条目必须有 atlas/target")
        _entry_issue(issues, where, entry, by_id, atlas_root, medium_by_index)
        target = entry.get("target")
        if mode == "same-id" and target != rid:
            issues.append(f"{where}: mode=same-id 但 target={target!r}")
        if mode == "remap" and target == rid:
            issues.append(f"{where}: mode=remap 但 target 与 recipe 同名")

    declared = recipes_doc.get("aliases") or {}
    for name, entry in map_aliases.items():
        where = f"alias {name!r}"
        if not isinstance(entry, dict):
            issues.append(f"{where}: 条目必须是对象")
            continue
        mode = str(entry.get("mode") or "")
        if mode not in ALIAS_MODES:
            issues.append(f"{where}: mode={mode!r} 不在 {sorted(ALIAS_MODES)}")
        if not str(entry.get("note") or "").strip():
            issues.append(f"{where}: note 不能为空")
        via = str(entry.get("via") or "")
        if via not in map_recipes:
            issues.append(f"{where}: via={via!r} 不在 recipes 映射里")
            continue
        via_entry = map_recipes[via]
        if not isinstance(via_entry, dict):
            issues.append(f"{where}: via={via!r} 的 recipe 条目不是对象")
            continue
        if mode == "alias":
            want = str(declared.get(name) or "")
            if via != want:
                issues.append(f"{where}: via={via!r}，recipes.json 声明的是 {want!r}")
            if entry.get("atlas") != via_entry.get("atlas") or \
                    entry.get("target") != via_entry.get("target"):
                issues.append(
                    f"{where}: atlas/target 与 via {via!r} 不一致 "
                    f"({entry.get('atlas')}/{entry.get('target')} vs "
                    f"{via_entry.get('atlas')}/{via_entry.get('target')})")
        else:  # alias-shadowed: exact recipe id wins over the declared alias
            want = str(declared.get(name) or "")
            if str(entry.get("declared_target") or "") != want:
                issues.append(
                    f"{where}: declared_target={entry.get('declared_target')!r}，"
                    f"recipes.json 声明的是 {want!r}")
            recipe_entry = map_recipes.get(name)
            if not isinstance(recipe_entry, dict):
                issues.append(f"{where}: shadowed alias 必须有同名 recipe 条目")
            elif entry.get("atlas") != recipe_entry.get("atlas") or \
                    entry.get("target") != recipe_entry.get("target"):
                issues.append(
                    f"{where}: shadowed alias 应落到同名 recipe 的 "
                    f"{recipe_entry.get('atlas')}/{recipe_entry.get('target')}")
            if want and want == via:
                advisories.append(
                    f"{where}: declared_target 与 via 同名，alias-shadowed 可能已过期")
        if via_entry.get("mode") == "composite":
            if entry.get("atlas") is not None or entry.get("target") is not None:
                issues.append(f"{where}: via 是 composite，atlas/target 应为 null")
            if entry.get("medium") is not None:
                issues.append(f"{where}: via 是 composite，medium 应为 null")
        else:
            _entry_issue(issues, where, entry, by_id, atlas_root, medium_by_index)

    for name, entry in map_dispatch.items():
        where = f"dispatch alias {name!r}"
        if not isinstance(entry, dict):
            issues.append(f"{where}: 条目必须是对象")
            continue
        if entry.get("mode") != DISPATCH_MODE:
            issues.append(f"{where}: mode 必须是 {DISPATCH_MODE!r}")
        via = str(entry.get("via") or "")
        src = map_recipes.get(via)
        if not isinstance(src, dict):
            issues.append(f"{where}: via={via!r} 不是 recipes 映射里的对象")
            continue
        for key in ("atlas", "target", "medium"):
            if entry.get(key) != src.get(key):
                issues.append(
                    f"{where}: {key}={entry.get(key)!r} 与 via {via!r} 的 "
                    f"{src.get(key)!r} 不一致")
        if not str(entry.get("note") or "").strip():
            issues.append(f"{where}: note 不能为空")
        _entry_issue(issues, where, entry, by_id, atlas_root, medium_by_index)

    for name, entry in map_custom.items():
        where = f"custom alias {name!r}"
        if not isinstance(entry, dict):
            issues.append(f"{where}: 条目必须是对象")
            continue
        if entry.get("mode") != CUSTOM_MODE:
            issues.append(f"{where}: mode 必须是 {CUSTOM_MODE!r}")
        via = str(entry.get("via") or "")
        src = map_recipes.get(via)
        if not isinstance(src, dict):
            issues.append(f"{where}: via={via!r} 不是 recipes 映射里的对象")
            continue
        for key in ("atlas", "target", "medium"):
            if entry.get(key) != src.get(key):
                issues.append(
                    f"{where}: {key}={entry.get(key)!r} 与 via {via!r} 的 "
                    f"{src.get(key)!r} 不一致")
        if not str(entry.get("note") or "").strip():
            issues.append(f"{where}: note 不能为空")
        _entry_issue(issues, where, entry, by_id, atlas_root, medium_by_index)

    # atlas/aliases.json is the atlas-side synonym table.  Where it names an
    # old recipe that this table also covers, the D must agree.
    try:
        atlas_aliases = _load(atlas_root / "aliases.json")
    except (OSError, ValueError):
        atlas_aliases = {}
    for name, value in atlas_aliases.items():
        if not isinstance(value, dict):
            continue
        ours = map_recipes.get(name) or map_aliases.get(name) or {}
        if ours.get("atlas") and value.get("index") and \
                str(ours["atlas"]) != str(value["index"]):
            issues.append(
                f"atlas/aliases.json {name!r}: index={value['index']} 与映射表 "
                f"{ours['atlas']} 冲突")

    all_entries = (list(map_recipes.values()) + list(map_aliases.values())
                   + list(map_dispatch.values()) + list(map_custom.values()))
    mapped = sum(1 for e in all_entries
                 if isinstance(e, dict) and e.get("atlas"))
    composite = sum(1 for e in all_entries
                    if isinstance(e, dict) and e.get("atlas") is None)
    counts = {
        "recipes": len(recipe_ids),
        "recipe_entries": len(map_recipes),
        "aliases": len(alias_keys),
        "alias_entries": len(map_aliases),
        "dispatch_aliases": len(map_dispatch),
        "custom_aliases": len(map_custom),
        "mapped": mapped,
        "composite": composite,
        "unique_atlas": len({str(e.get("atlas")) for e in all_entries
                             if isinstance(e, dict) and e.get("atlas")}),
    }
    if counts["recipes"] and counts["alias_entries"] and \
            counts["recipes"] + counts["aliases"] > 0 and mapped == 0:
        advisories.append("映射表没有任何 D 目标；检查 atlas 列是否被清空")
    return {"checker": "check_recipe_atlas", "issues": issues,
            "advisories": advisories, "counts": counts, "ok": not issues}


def _coverage(map_doc: dict, root=None) -> dict:
    """Runtime adapter coverage for the declarative panel recipes."""
    if not isinstance(map_doc, dict) or not isinstance(map_doc.get("recipes"), dict):
        return {"available": False, "error": "recipe_atlas_map.recipes is not an object"}
    if root is not None:
        try:
            same_tree = Path(root).resolve() == DEFAULT_ROOT.resolve()
        except OSError:
            same_tree = False
        if not same_tree:
            return {"available": False,
                    "error": "coverage only measures the installed skill tree"}
    recipes = map_doc["recipes"]
    panel = {name: entry for name, entry in recipes.items()
             if isinstance(entry, dict) and entry.get("medium") == "panel"}
    try:
        from atlas_adapter import supports
    except Exception as exc:                  # noqa: BLE001 - standalone checker
        return {"available": False, "error": str(exc),
                "panel_recipes": len(panel)}
    adapted, errors = [], []
    for name in panel:
        try:
            if supports(name):
                adapted.append(name)
        except Exception as exc:              # noqa: BLE001 - report, don't abort
            errors.append(f"{name}: {exc}")
    missing = sorted(set(panel) - set(adapted))
    return {"available": True, "panel_recipes": len(panel),
            "adapted": len(adapted), "missing": missing,
            "errors": errors, "adapted_recipes": sorted(adapted)}


def _table(map_doc: dict) -> str:
    lines = []
    for section, title in (("recipes", "recipes"), ("aliases", "aliases"),
                           ("dispatch_aliases", "dispatch_aliases"),
                           ("custom_aliases", "custom_aliases")):
        lines.append(f"[{title}]")
        for name, entry in (map_doc.get(section) or {}).items():
            if not isinstance(entry, dict):
                lines.append(f"    ?  {'invalid':<14} {name:<28} -> —")
                continue
            atlas = entry.get("atlas") or "—"
            target = entry.get("target") or "—"
            mode = entry.get("mode") or "?"
            lines.append(f"{atlas:>5}  {mode:<14} {name:<28} -> {target}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    ap.add_argument("--json", action="store_true", help="print machine-readable JSON")
    ap.add_argument("--out", help="write machine-readable JSON here")
    ap.add_argument("--table", action="store_true", help="print the full mapping table")
    ap.add_argument("--coverage", action="store_true",
                    help="report which medium=panel recipes the runtime adapter supports")
    args = ap.parse_args(argv)
    result = check(args.root)
    if args.coverage:
        try:
            map_doc = _load(Path(args.root) / "data-figures" / "assets"
                            / "recipe_atlas_map.json")
        except (OSError, ValueError) as exc:
            map_doc = {}
            print(f"recipe_atlas_map: {exc}",
                  file=sys.stderr if args.json else sys.stdout)
        result["coverage"] = _coverage(map_doc, args.root)
        cov = result["coverage"]
        if cov.get("available") and not args.json:
            print(f"adapter coverage: {cov['adapted']}/{cov['panel_recipes']} "
                  f"panel recipes")
            if cov["missing"]:
                print("not adapted: " + ", ".join(cov["missing"]))
    if args.table and not args.json:
        try:
            print(_table(_load(Path(args.root) / "data-figures" / "assets"
                               / "recipe_atlas_map.json")))
        except (OSError, ValueError) as exc:
            print(f"recipe_atlas_map: {exc}")
    text = json.dumps(result, ensure_ascii=True, indent=2, default=str)
    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
    if args.json or not args.table:
        print(text)
    if args.table and result["issues"]:
        print("\n".join(result["issues"]))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
