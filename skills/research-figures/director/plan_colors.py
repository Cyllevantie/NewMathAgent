"""Extend the paper’s colour plan from its accepted figure map."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib as mpl

DIRECTOR = Path(__file__).resolve().parent
PROJECT = DIRECTOR.parents[2]
for path in (PROJECT, DIRECTOR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from color import allocate_series_colors, named_panel_series
from lib.visualization import field_color
from lib.visualization.evidence import path_in, write_json

PLAN_PATH = "reports/color_plan.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def figure_manifest(root):
    path = Path(root) / "figures" / "DATA_MANIFEST.json" if root else None
    return _load(path) if path and path.is_file() else {}


def field_color_identity(panel, manifest):
    fields = panel.get("field_map") or {}
    for role in ("z", "matrix", "values", "value"):
        ref = fields.get(role)
        if isinstance(ref, dict):
            ref = ref.get("field")
        if not isinstance(ref, str):
            continue
        bundle = (manifest.get("figures") or {}).get(panel.get("bundle"), {})
        metadata = ((bundle.get("data") or {}).get("fields") or {}).get(ref)
        if isinstance(metadata, dict):
            return {"field": ref, "unit": metadata.get("unit", ""),
                    "quantity": metadata.get("quantity", "")}
    return {}


def field_key(metadata):
    return field_color.identity(metadata["quantity"] or metadata["field"], metadata["unit"])


def _field_identities(figures, manifest):
    return [metadata for figure in figures for panel in figure.get("panels") or []
            if isinstance(panel, dict) and (metadata := field_color_identity(panel, manifest))]


def _color_registry(root):
    path = Path(root) / "config" / "visualization.json" if root else None
    if not path or not path.is_file():
        return {}
    try:
        return _load(path).get("quantity_cmap") or {}
    except (OSError, ValueError):
        return {}


def _parse(doc):
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise ValueError(f"{PLAN_PATH}: 需要 schema_version=1")
    series = doc.get("series")
    if not isinstance(series, dict) or any(
            not name or not isinstance(pair, dict) or any(
                not isinstance(pair.get(key), str) or not mpl.colors.is_color_like(pair[key])
                for key in ("line", "fill")) for name, pair in series.items()):
        raise ValueError(f"{PLAN_PATH}: series 必须为名称到 line/fill 颜色的映射")
    fields = doc.get("fields")
    if not isinstance(fields, dict) or any(not isinstance(units, dict) for units in fields.values()):
        raise ValueError(f"{PLAN_PATH}: fields 必须按物理量和单位登记色阶")
    flat = {(quantity, unit): cmap for quantity, units in fields.items()
            for unit, cmap in units.items()}
    if any(not isinstance(cmap, str) or cmap not in mpl.colormaps for cmap in flat.values()):
        raise ValueError(f"{PLAN_PATH}: fields 含无效色阶")
    return series, flat


def panel_colors(figures, manifest, root):
    """Read existing assignments. Legacy maps without a plan use the old defaults."""
    names = named_panel_series(figures, root)
    identities = _field_identities(figures, manifest)
    all_names = [name for panel in names.values() for name in panel]
    path = path_in(root, PLAN_PATH) if root else None
    if path and path.exists():
        series, fields = _parse(_load(path))
        missing_series = sorted(set(all_names) - series.keys())
        missing_fields = sorted({field_key(metadata) for metadata in identities} - fields.keys())
        if missing_series or missing_fields:
            raise ValueError(f"{PLAN_PATH}: 未登记序列 {missing_series} 或场图 {missing_fields}，"
                             "请用当前 figure_map 运行 plan_colors.py 后生成规格")
    else:
        series = allocate_series_colors(all_names)
        fields = field_color.plan(identities, _color_registry(root))
    return ({key: {name: series[name] for name in labels} for key, labels in names.items()},
            fields)


def _accept_legacy(values, key, value, path):
    if key in values and values[key] != value:
        raise ValueError(f"{path}: 历史规格对 {key!r} 的配色冲突，请先核对原图")
    values[key] = value


def _legacy_colors(root, figures, manifest, names):
    """Seed a first plan from retained, automatically coloured director specs."""
    series, fields = {}, {}
    for figure in figures:
        fid = figure.get("figure_id")
        path = path_in(root, f"figures/spec/{fid}.json")
        if not path.is_file():
            continue
        spec = _load(path)
        if spec.get("source") != "figure_map" or spec.get("figure_id") != fid:
            continue
        previous = {panel.get("panel_id"): panel for panel in spec.get("panels") or []
                    if isinstance(panel, dict)}
        for index, panel in enumerate(figure.get("panels") or []):
            if not isinstance(panel, dict):
                continue
            old = previous.get(panel.get("panel_id"), {})
            if old.get("atlas") != panel.get("atlas") or old.get("bundle") != panel.get("bundle"):
                continue
            options = old.get("options") or {}
            explicit = panel.get("options") or {}
            pairs = options.get("series_colors") or {}
            if "series_colors" not in explicit:
                for name in names.get((fid, index), ()):
                    if name in pairs:
                        _accept_legacy(series, name, pairs[name], path)
            identity = field_color_identity(panel, manifest)
            old_identity = options.get("_field_color_identity")
            if ("cmap" not in explicit and options.get("cmap") and identity == old_identity):
                _accept_legacy(fields, field_key(identity), options["cmap"], path)
    return series, fields


def suggest_paper_families(figures, *, primary: str = "C1",
                           secondary: str | None = "C4",
                           max_families: int = 2) -> dict:
    """Assign paper-wide C1–C10 color families via ``atlas/tools/pick_color_family.py``."""
    tools_dir = DIRECTOR.parent / "atlas" / "tools"
    if str(tools_dir) not in sys.path:
        sys.path.insert(0, str(tools_dir))
    from color_family_lib import load_profiles
    from pick_color_family import assign

    profiles = load_profiles()
    plan_items = []
    fig_map: list[tuple[str, str]] = []
    for figure in figures or []:
        if not isinstance(figure, dict):
            continue
        fid = str(figure.get("figure_id") or "")
        section = str(figure.get("section") or "")
        atlas_ref = ""
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            cand = str(panel.get("atlas") or "")
            if cand and not cand.startswith("custom:") and cand in profiles:
                atlas_ref = cand
                if panel.get("role") == "hero":
                    break
        if atlas_ref:
            item = {"ref": atlas_ref, "section": section}
            if figure.get("color_family"):
                item["family"] = str(figure["color_family"])
            plan_items.append(item)
            fig_map.append((fid, atlas_ref))
    if not plan_items:
        return {"primary_family": primary, "secondary_family": secondary,
                "families_used": [], "assignments": []}
    plan_doc = {
        "primary_family": primary,
        "secondary_family": secondary,
        "max_families": max_families,
        "figures": plan_items,
    }
    res = assign(plan_doc)
    for (fid, _ref), assigned in zip(fig_map, res.get("assignments") or []):
        assigned["figure_id"] = fid
    return res


def update_plan(root, map_doc, *, with_families: bool = False,
                primary_family: str = "C1",
                secondary_family: str | None = "C4"):
    figures = map_doc.get("figures") if isinstance(map_doc, dict) else None
    if not isinstance(figures, list) or any(not isinstance(figure, dict) for figure in figures):
        raise ValueError("figure_map.json: figures 必须是对象数组")
    path = path_in(root, PLAN_PATH)
    old = _load(path) if path.exists() else None
    names = named_panel_series(figures, root)
    manifest = figure_manifest(root)
    if old is None and not path.exists():
        series, fields = _legacy_colors(root, figures, manifest, names)
    else:
        series, fields = _parse(old)
    series = allocate_series_colors((name for panel in names.values() for name in panel), fixed=series)
    identities = _field_identities(figures, manifest)
    fields = field_color.plan(identities, _color_registry(root), fixed=fields)
    grouped = {}
    for (quantity, unit), cmap in fields.items():
        grouped.setdefault(quantity, {})[unit] = cmap
    plan = {"schema_version": 1, "series": series, "fields": grouped}
    if with_families:
        plan["color_families"] = suggest_paper_families(
            figures, primary=primary_family, secondary=secondary_family,
            max_families=2 if secondary_family else 1,
        )
    elif isinstance(old, dict) and "color_families" in old:
        plan["color_families"] = old["color_families"]
    _parse(plan)
    if not path.exists() or plan != old:
        write_json(path, plan)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--map", default="reports/figure_map.json")
    parser.add_argument("--with-families", action="store_true",
                        help="写入整篇 C1–C10 颜色家族轮换方案到 color_families")
    parser.add_argument("--primary-family", default="C1")
    parser.add_argument("--secondary-family", default="C4")
    args = parser.parse_args(argv)
    print(update_plan(
        args.root,
        _load(path_in(args.root, args.map)),
        with_families=args.with_families,
        primary_family=args.primary_family,
        secondary_family=args.secondary_family or None,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
