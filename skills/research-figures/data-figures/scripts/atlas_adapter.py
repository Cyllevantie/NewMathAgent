# -*- coding: utf-8 -*-
"""Opt-in runtime adapter: legacy spec panel -> atlas template draw.

The legacy declarative renderer (``studio._render_panel``) dispatches by recipe
name.  This module translates a supported panel's ``field_mapping``/``options``
into the ``data`` contract of the mapped panel template and calls its
``draw(ax, data)``.  A recipe not listed here keeps the legacy path.

It is deliberately conservative: only templates whose target is a panel and
whose second draw parameter is ``data`` (or D23's ``points``) are eligible.
``render_spec`` enables it with ``render.atlas = "auto"``;
There is no workspace-wide ``--atlas`` switch: the spec's own
``render.atlas`` is the only opt-in.
"""
from __future__ import annotations

import importlib.util
import inspect
import json
import sys
from pathlib import Path

import numpy as np

import studio

ATLAS = Path(__file__).resolve().parents[2] / "atlas"
_MODULE_CACHE: dict[str, object] = {}
_TAXONOMY_CACHE: dict[str, dict] | None = None


def _taxonomy() -> dict[str, dict]:
    global _TAXONOMY_CACHE
    if _TAXONOMY_CACHE is None:
        data = json.loads((ATLAS / "taxonomy.json").read_text(encoding="utf-8-sig"))
        _TAXONOMY_CACHE = {str(f.get("index")): f for f in data.get("figures") or []
                           if isinstance(f, dict)}
    return _TAXONOMY_CACHE


def _load_module(index: str):
    if index in _MODULE_CACHE:
        return _MODULE_CACHE[index]
    figure = _taxonomy().get(index)
    if not figure:
        return None
    path = ATLAS / str(figure.get("folder") or "") / "figure.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location(f"atlas_adapter_{index}", path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception:                     # noqa: BLE001 - unavailable template
        return None
    _MODULE_CACHE[index] = module
    return module


def _draw_takes_data(module, index: str | None = None) -> bool:
    try:
        params = list(inspect.signature(module.draw).parameters.values())
    except (AttributeError, TypeError, ValueError):
        return False
    if len(params) < 2:
        return False
    name = params[1].name
    # D23's public API is ``draw(ax, points, ...)``; every other adapted
    # template takes a single ``data`` mapping.
    return name == "data" or (name == "points" and index == "D23")


def _resolved(panel) -> str:
    try:
        return str(studio._resolved_recipe_name(panel) or "").strip().lower()
    except Exception:                     # noqa: BLE001
        return str(panel.get("recipe") or "").strip().lower()


def _options(panel) -> dict:
    options = panel.get("options") or {}
    return dict(options) if isinstance(options, dict) else {}


def _pick(data: dict, options: dict, keys) -> dict:
    for key in keys:
        if key in options:
            data[key] = options[key]
    return data


def _title(data: dict, panel) -> dict:
    title = panel.get("title") or _options(panel).get("title")
    if title and "title" not in data:
        data["title"] = title
    return data


def _field(panel, bundle, ctx):
    x = bundle[studio._panel_value(panel, "x", 0)]
    y = bundle[studio._panel_value(panel, "y", 1)]
    z = bundle[studio._panel_value(panel, "z", 2)]
    options = _options(panel)
    data = {"r": x, "t": y, "C": z}
    _pick(data, options, ("quantity", "colorbar_label", "xlabel", "ylabel"))
    data.setdefault("xlabel", ctx.L("radius_cm"))
    data.setdefault("ylabel", ctx.L("time_h"))
    # Some templates draw a criterion line by default.  Keep the key present
    # but null unless the spec supplies a level.
    data["level"] = options.get("level")
    data["level_label"] = options.get("level_label")
    kwargs = {key: options[key] for key in
              ("vmin", "vmax", "gamma", "levels", "xlim", "ylim",
               "show_level_legend", "label_lines", "annotations")
              if key in options}
    if panel.get("title"):
        kwargs["title"] = panel["title"]
    return data, kwargs


def _grid(panel, bundle):
    """x/y/z field grid with the atlas r/t/C spelling."""
    return {"r": bundle[studio._panel_value(panel, "x", 0)],
            "t": bundle[studio._panel_value(panel, "y", 1)],
            "C": bundle[studio._panel_value(panel, "z", 2)]}


def _field_waterfall(panel, bundle, ctx):
    options = _options(panel)
    data = _grid(panel, bundle)
    _pick(data, options, ("times", "n_profiles", "xlabel", "ylabel", "logy",
                          "direct", "legend", "legend_loc", "legend_ncol",
                          "legend_bbox", "ylim", "hline", "hline_label"))
    if "level" in options and "hline" not in data:
        data["hline"] = options["level"]
        data["hline_label"] = options.get("level_label")
    return _title(data, panel), {}


def _field_moving(panel, bundle, ctx):
    options = _options(panel)
    data = {"xi": bundle[studio._panel_value(panel, "x", 0)],
            "t": bundle[studio._panel_value(panel, "y", 1)],
            "z": bundle[studio._panel_value(panel, "z", 2)],
            "radius": bundle[studio._panel_value(panel, "radius", 3)]}
    _pick(data, options, ("quantity", "colorbar_label", "level",
                          "level_label", "gamma", "vmin", "vmax", "xlabel",
                          "ylabel", "r_lines", "annotations"))
    return _title(data, panel), {}


def _field_raincloud(panel, bundle, ctx):
    options = _options(panel)
    data = _grid(panel, bundle)
    groups = options.get("times") or options.get("groups")
    if isinstance(groups, dict):
        groups = list(groups.values())
    _pick(data, options, ("group_by", "n_groups", "xlabel", "group_labels",
                          "logx", "value_labels", "value_fmt"))
    if groups is not None:
        data["groups"] = groups
    if "level" in options:
        data.setdefault("reference", options["level"])
        data.setdefault("reference_label", options.get("level_label"))
    else:
        _pick(data, options, ("reference", "reference_label"))
    return _title(data, panel), {}


def _split_raincloud(panel, bundle, ctx):
    options = _options(panel)
    specs = options.get("groups") or {}
    if not isinstance(specs, dict):
        raise ValueError(f"面板 {panel.get('id')}: split_raincloud 需要 options.groups 字典")
    groups = {}
    for label, pair in specs.items():
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError(
                f"面板 {panel.get('id')}: 组 {label!r} 需要两个字段名")
        groups[str(label)] = (bundle[str(pair[0])], bundle[str(pair[1])])
    data = {"groups": groups}
    _pick(data, options, ("split_labels", "xlabel", "colors", "legend",
                          "logx", "xlim"))
    if "split_labels" in data:
        data["labels"] = data.pop("split_labels")
    return _title(data, panel), {}


def _field_split_raincloud(panel, bundle, ctx):
    options = _options(panel)
    data = _grid(panel, bundle)
    _pick(data, options, ("windows", "bands", "n_windows", "band_labels",
                          "xlabel", "logx", "xlim", "anomaly"))
    return _title(data, panel), {}


def _sampled_bars(panel, bundle, ctx):
    options = _options(panel)
    data = {"x": bundle[studio._panel_value(panel, "x", 0)],
            "series": studio._series_map(panel, bundle, ctx=ctx)}
    _pick(data, options, ("times", "n_samples", "category_fmt", "xlabel",
                          "ylabel", "horizontal", "value_fmt", "value_labels",
                          "hatches", "rotate_labels"))
    if "level" in options:
        data.setdefault("hline", options["level"])
        data.setdefault("hline_label", options.get("level_label"))
    return _title(data, panel), {}


def _ablation(panel, bundle, ctx):
    options = _options(panel)
    labels = studio._strings(panel, bundle, "labels",
                             default=list(panel.get("fields") or []))
    values = bundle[studio._panel_value(panel, "values", 0)]
    data = {"categories": labels,
            "series": {str(options.get("series_label") or ctx.L("value")):
                       values},
            "horizontal": True}
    _pick(data, options, ("value_fmt", "value_labels", "rotate_labels"))
    data.setdefault("value_fmt", "{:.2f}")
    return _title(data, panel), {}


def _importance(panel, bundle, ctx):
    options = _options(panel)
    labels = studio._strings(panel, bundle, "features", required=False)
    if not labels:
        fields = [str(x) for x in panel.get("fields") or []]
        first = fields[0] if fields else None
        labels = bundle[first] if first and first in bundle else fields
    mapping = panel.get("field_mapping") or {}
    value_key = mapping.get("importance") or mapping.get("values")
    if not value_key:
        fields = [str(x) for x in panel.get("fields") or []]
        value_key = fields[1] if len(fields) > 1 else (fields[0] if fields else None)
    if not value_key:
        raise ValueError(
            f"面板 {panel.get('id')}: feature_importance 缺 importance/values 字段")
    data = {"categories": labels,
            "series": {str(options.get("series_label") or ctx.L("importance")):
                       bundle[str(value_key)]},
            "horizontal": True}
    _pick(data, options, ("value_fmt", "value_labels", "rotate_labels"))
    data.setdefault("value_fmt", "{:.3f}")
    return _title(data, panel), {}


def _roc(panel, bundle, ctx):
    options = _options(panel)
    mapping = panel.get("field_mapping") or {}
    specs = options.get("curves") or []
    if not specs:
        raise ValueError(f"面板 {panel.get('id')}: roc_curve 需要 options.curves")
    curves = {}
    if isinstance(specs, dict):
        specs = [{"name": name, "y_true": pair[0], "y_score": pair[1]}
                 for name, pair in specs.items()]
    for item in specs:
        name = str(item.get("name") or item.get("model") or "曲线")
        y_true = item.get("y_true") or mapping.get("y_true")
        y_score = item.get("y_score") or mapping.get("y_score")
        if not y_true or not y_score:
            raise ValueError(f"面板 {panel.get('id')}: ROC {name} 缺少 y_true/y_score")
        curves[name] = (bundle[str(y_true)], bundle[str(y_score)])
    return _title({"curves": curves}, panel), {}


def _histogram(panel, bundle, ctx):
    options = _options(panel)
    data = {"groups": studio._distribution_groups(panel, bundle, options)}
    _pick(data, options, ("bins", "density", "alpha", "xlabel", "ylabel",
                          "logy"))
    return _title(data, panel), {}


def _ecdf(panel, bundle, ctx):
    options = _options(panel)
    data = {"groups": studio._distribution_groups(panel, bundle, options)}
    _pick(data, options, ("xlabel", "ylabel", "logx"))
    return _title(data, panel), {}


def _ridgeline(panel, bundle, ctx):
    options = _options(panel)
    data = {"groups": studio._distribution_groups(panel, bundle, options)}
    _pick(data, options, ("xlabel", "overlap", "fill", "logx"))
    order = options.get("order")
    if isinstance(order, str) and order in bundle:
        order = [str(x) for x in bundle[order]]
    if order:
        data["order"] = order
    return _title(data, panel), {}


def _taylor(panel, bundle, ctx):
    models = studio._strings(panel, bundle, "models")
    mapping = panel.get("field_mapping") or {}
    correlation = bundle[studio._panel_value(panel, "correlation", 0)]
    std_ratio = bundle[studio._panel_value(panel, "std_ratio", 1)]
    options = _options(panel)
    points = [(str(name), float(std), float(corr))
              for name, std, corr in zip(models, std_ratio, correlation)]
    kwargs = {"observed_std": float(options.get("observed_std", 1.0))}
    for key in ("rmax", "colors", "legend"):
        if key in options:
            kwargs[key] = options[key]
    if panel.get("title"):
        kwargs["title"] = panel["title"]
    return points, kwargs


def _radar(panel, bundle, ctx):
    options = _options(panel)
    categories = studio._strings(panel, bundle, "categories",
                                 default=options.get("metrics"))
    data = {"categories": categories,
            "series": studio._series_map(panel, bundle, ctx=ctx)}
    _pick(data, options, ("normalize", "legend"))
    return _title(data, panel), {}


def _trajectory(panel, bundle, ctx):
    options = _options(panel)
    mapping = panel.get("field_mapping") or {}
    x = bundle[studio._panel_value(panel, "x", 0)]
    y = bundle[studio._panel_value(panel, "y", 1)]
    data = {"x": x, "y": y}
    order_field = options.get("order") or mapping.get("path_order")
    time_field = options.get("time") or mapping.get("time")
    if order_field and str(order_field) in bundle:
        data["order"] = bundle[str(order_field)]
    if time_field and str(time_field) in bundle:
        data["t"] = bundle[str(time_field)]
    _pick(data, options, ("xlabel", "ylabel", "stride", "point_size"))
    return _title(data, panel), {}


def _streamfield(panel, bundle, ctx):
    options = _options(panel)
    data = {"x": bundle[studio._panel_value(panel, "x", 0)],
            "y": bundle[studio._panel_value(panel, "y", 1)],
            "u": bundle[studio._panel_value(panel, "u", 2)],
            "v": bundle[studio._panel_value(panel, "v", 3)]}
    _pick(data, options, ("density", "colorbar_label", "xlabel", "ylabel",
                          "cmap"))
    return _title(data, panel), {}


def _timeline(panel, bundle, ctx):
    options = _options(panel)
    mapping = panel.get("field_mapping") or {}
    if isinstance(options.get("events"), dict):
        events = {str(k): float(v) for k, v in options["events"].items()}
    else:
        labels_field = (options.get("events") or mapping.get("events")
                        or mapping.get("labels") or options.get("labels"))
        times_field = options.get("times") or mapping.get("times")
        if not (labels_field and times_field
                and str(labels_field) in bundle and str(times_field) in bundle):
            raise ValueError(
                f"面板 {panel.get('id')}: timeline 需要 options.events 字典，"
                "或 field_mapping 同时给出 labels/events 与 times")
        events = {str(name): float(t)
                  for name, t in zip(bundle[str(labels_field)],
                                     bundle[str(times_field)])}
    data = {"events": events}
    _pick(data, options, ("xlabel",))
    return _title(data, panel), {}


def _cylinder_schematic(panel, bundle, ctx):
    options = _options(panel)
    profile = bundle[studio._panel_value(panel, "profile", 0)]
    labels = {
        "boundary": ctx.L("evaporation_boundary"),
        "length": ctx.L("length"),
        "radius": ctx.L("radius"),
        "field": ctx.L(str(options.get("quantity") or "value")),
    }
    if isinstance(options.get("labels"), dict):
        labels.update(options["labels"])
    data = {
        "radius_cm": float(options.get("radius_cm") or 0.5),
        "length_cm": float(options.get("length_cm") or 8.0),
        "profile": profile,
        "labels": labels,
    }
    _pick(data, options, ("cmap", "annotate", "colorbar"))
    if "cmap" not in data and options.get("cmap_name"):
        data["cmap"] = options["cmap_name"]
    return _title(data, panel), {}


def _schematic_generic(panel, bundle, ctx):
    options = _options(panel)
    entities = options.get("entities")
    relations = options.get("relations") or []
    if isinstance(entities, str) and entities in bundle:
        raise ValueError(
            f"面板 {panel.get('id')}: entities 需要 options 字典，不能是字段名")
    data = {"entities": entities, "relations": relations}
    _pick(data, options, ("box_w", "box_h"))
    return _title(data, panel), {}


def _dotplot(panel, bundle, ctx):
    options = _options(panel)
    data = {"rows": studio._strings(panel, bundle, "rows"),
            "columns": studio._strings(panel, bundle, "columns"),
            "size": bundle[studio._panel_value(panel, "size", 2)],
            "color": bundle[studio._panel_value(panel, "color", 3)]}
    _pick(data, options, ("size_label", "color_label", "size_scale", "cmap"))
    return _title(data, panel), {}


def _volcano(panel, bundle, ctx):
    options = _options(panel)
    data = {"features": studio._strings(panel, bundle, "features"),
            "effect": bundle[studio._panel_value(panel, "effect_size", 1)],
            "p": bundle[studio._panel_value(panel, "adjusted_p", 2)]}
    _pick(data, options, ("p_threshold", "effect_threshold", "label_top",
                          "xlabel", "ylabel"))
    return _title(data, panel), {}


def _waterfall(panel, bundle, ctx):
    options = _options(panel)
    data = {"steps": studio._strings(panel, bundle, "steps"),
            "deltas": bundle[studio._panel_value(panel, "deltas", 1)]}
    _pick(data, options, ("baseline", "ylabel", "value_fmt", "total_label",
                          "show_total"))
    return _title(data, panel), {}


def _tornado(panel, bundle, ctx):
    options = _options(panel)
    mapping = panel.get("field_mapping") or {}
    fields = list(panel.get("fields") or [])
    baseline = options.get("baseline")
    if baseline is None:
        if mapping.get("baseline") or len(fields) > 3:
            baseline = bundle[studio._panel_value(panel, "baseline", 3)]
        else:
            baseline = 0.0
    baseline = float(np.asarray(baseline).ravel()[0])
    data = {"params": studio._strings(panel, bundle, "parameters"),
            "low": bundle[studio._panel_value(panel, "low", 1)],
            "high": bundle[studio._panel_value(panel, "high", 2)],
            "baseline": baseline}
    _pick(data, options, ("xlabel", "sort", "value_fmt"))
    return _title(data, panel), {}


def _profiles(panel, bundle, ctx):
    x = bundle[studio._panel_value(panel, "x", 0)]
    series = studio._series_map(panel, bundle, ctx=ctx)
    options = _options(panel)
    data = {"r": x, "series": series}
    _pick(data, options, ("xlabel", "ylabel", "logy", "logx", "direct",
                          "markers", "markevery", "legend", "title",
                          "legend_loc", "legend_bbox", "legend_ncol",
                          "divide_by_value", "normalize", "ylim", "hline",
                          "hline_label", "annotations"))
    data.setdefault("xlabel", ctx.L("radius_cm"))
    data.setdefault("ylabel", ctx.L("value"))
    data.setdefault("direct", True)
    data.setdefault("markers", False)
    data.setdefault("markevery", None)
    data.setdefault("legend", False)
    data.setdefault("legend_ncol", 1)
    if "level" in options:
        if "hline" not in data:
            data["hline"] = options["level"]
            if "level_label" in options:
                data["hline_label"] = options["level_label"]
        else:
            # Keep both lines: profile_panel has one hline slot, so the
            # criterion gets an annotation at the right edge.
            ann = list(data.get("annotations") or [])
            last_x = float(np.asarray(x).ravel()[-1])
            ann.append({
                "x": float(options.get("level_label_x", last_x)),
                "y": float(options["level"]),
                "text": str(options.get("level_label") or "level"),
                "color": str(options.get("level_color") or "#EF4444"),
                "dx": float(options.get("level_label_dx", 4)),
                "dy": float(options.get("level_label_dy", 4)),
                "ha": str(options.get("level_label_ha", "right")),
                "marker": False,
            })
            data["annotations"] = ann
    return _title(data, panel), {}


def _grouped(panel, bundle, ctx):
    categories = studio._strings(panel, bundle, "categories")
    series = studio._series_map(panel, bundle, ctx=ctx)
    options = _options(panel)
    data = {"categories": categories, "series": series}
    _pick(data, options, ("xlabel", "ylabel", "value_fmt", "horizontal",
                          "hatches", "value_labels", "hline", "hline_label",
                          "errors", "rotate_labels", "title"))
    data.setdefault("ylabel", ctx.L("value"))
    if "level" in options:
        data["hline"] = options["level"]
        data["hline_label"] = options.get("level_label")
    return _title(data, panel), {}


def _dot(panel, bundle, ctx):
    labels = studio._strings(panel, bundle, "labels",
                             default=list(panel.get("fields") or []))
    values = bundle[studio._panel_value(panel, "values", 0)]
    mapping = panel.get("field_mapping") or {}
    options = _options(panel)
    data = {"labels": labels, "values": values}

    def _resolve(source, key):
        if source is None:
            return None
        if isinstance(source, str):
            if source not in bundle:
                raise ValueError(
                    f"面板 {panel.get('id')}: {key} 指向的字段 {source!r} "
                    "不在 bundle 里")
            return bundle[source]
        return np.asarray(source)

    for key in ("low", "high"):
        source = mapping.get(key)
        if source is None:
            source = options.get(key)
        resolved = _resolve(source, key)
        if resolved is not None:
            data[key] = resolved
    for old_key, new_key in (("censored", "censored_values"),
                             ("censored_labels", "censored_labels")):
        source = mapping.get(old_key)
        if source is None:
            source = options.get(old_key)
        resolved = _resolve(source, old_key)
        if resolved is not None:
            data[new_key] = resolved
    data.setdefault("xlabel", ctx.L("value"))
    _pick(data, options, ("reference", "xlabel", "title", "groups", "sort",
                          "value_fmt", "value_labels", "censored_style",
                          "xlim", "reference_color", "label_map",
                          "interval_scope", "interval_note",
                          "highlight_threshold", "highlight_color",
                          "value_label_side"))
    return _title(data, panel), {}


def _annotated(panel, bundle, ctx):
    rows = studio._strings(panel, bundle, "rows")
    columns = studio._strings(panel, bundle, "columns")
    mapping = panel.get("field_mapping") or {}
    key = mapping.get("values") or mapping.get("matrix")
    if not key:
        fields = [str(x) for x in panel.get("fields") or []]
        key = fields[-1] if fields else None
    if not key:
        raise ValueError(f"面板 {panel.get('id')}: annotated_heatmap 缺 matrix 字段")
    options = _options(panel)
    if (_resolved(panel) == "annotated_heatmap"
            and (len(rows) < 2 or len(columns) < 2
                 or len(rows) * len(columns) < 6)):
        raise ValueError(
            f"面板 {panel.get('id')}: annotated_heatmap 只有 "
            f"{len(rows)}×{len(columns)} = {len(rows) * len(columns)} 格；"
            "少于 6 格或单维 <2，不适合画热力图。改用 grouped_bars"
            "（每个组合一根柱）或表格。")
    data = {"rows": rows, "cols": columns, "vals": bundle[str(key)]}
    _pick(data, options, ("quantity", "colorbar_label", "annotate",
                          "label_rotation", "value_fmt", "max_rows",
                          "max_cols", "cmap", "correlation"))
    if _resolved(panel) in {"table_heatmap", "composition_heatmap"}:
        # The legacy heatmap branch draws the full matrix and lets charts
        # decide annotation; D18's 10x8 annotated default would drop cells.
        # A small table is still a table, so bypass the heatmap size floor.
        data.setdefault("max_rows", len(rows))
        data.setdefault("max_cols", len(columns))
        data.setdefault("annotate", None)
        data.setdefault("allow_small", True)
    kwargs = {"title": panel["title"]} if panel.get("title") else {}
    return data, kwargs


def _correlation(panel, bundle, ctx):
    variables = studio._strings(panel, bundle, "variables",
                                default=list(panel.get("fields") or []))
    matrix = bundle[studio._panel_value(panel, "matrix", 0)]
    options = _options(panel)
    data = {"variables": variables, "matrix": matrix}
    _pick(data, options, ("colorbar_label", "lower"))
    kwargs = {"title": panel["title"]} if panel.get("title") else {}
    return _title(data, panel), kwargs


def _residual(panel, bundle, ctx):
    observed = bundle[studio._panel_value(panel, "observed", 0)]
    predicted = bundle[studio._panel_value(panel, "predicted", 1)]
    options = _options(panel)
    data = {"observed": observed, "predicted": predicted}
    _pick(data, options, ("xlabel", "ylabel", "title", "show_band"))
    return _title(data, panel), {}


def _convergence(panel, bundle, ctx):
    resolution = bundle[studio._panel_value(panel, "resolution", 0)]
    values = bundle[studio._panel_value(panel, "values", 1)]
    options = _options(panel)
    mapping = panel.get("field_mapping") or {}
    reference = options.get("reference")
    if reference is None and mapping.get("reference") in bundle:
        arr = np.asarray(bundle[str(mapping["reference"])]).ravel()
        reference = float(arr[0]) if arr.size else None
    data = {"resolution": resolution, "values": values, "reference": reference}
    _pick(data, options, ("xlabel", "ylabel", "logx", "logy", "normalize",
                          "band_pct", "vline", "value_labels", "value_fmt",
                          "title"))
    # The legacy convergence branch defaults to no per-point labels.
    data.setdefault("value_labels", False)
    return _title(data, panel), {}


def _surface3d(panel, bundle, ctx):
    x = bundle[studio._panel_value(panel, "x", 0)]
    y = bundle[studio._panel_value(panel, "y", 1)]
    z = bundle[studio._panel_value(panel, "z", 2)]
    options = _options(panel)
    data = {"x": x, "y": y, "z": z}
    _pick(data, options, ("quantity", "colorbar_label", "xlabel", "ylabel",
                          "zlabel", "view", "level", "colorbar", "cmap",
                          "level_color"))
    data.setdefault("colorbar_label", ctx.L("diffusivity"))
    data.setdefault("xlabel", ctx.L("value"))
    data.setdefault("ylabel", ctx.L("temperature"))
    return _title(data, panel), {}


def _stacked(panel, bundle, ctx):
    categories = studio._strings(panel, bundle, "categories")
    components = studio._series_map(panel, bundle, "components", ctx=ctx)
    options = _options(panel)
    data = {"categories": categories, "components": components}
    _pick(data, options, ("ylabel", "legend", "title"))
    data["normalize"] = bool(options.get("normalize", False))
    return _title(data, panel), {}


def _paired(panel, bundle, ctx):
    before = bundle[studio._panel_value(panel, "before", 0)]
    after = bundle[studio._panel_value(panel, "after", 1)]
    options = _options(panel)
    data = {"before": before, "after": after}
    for key in ("labels", "row_labels", "ylabel", "xlabel", "title",
                "seed"):
        if key in options:
            value = options[key]
            if key in ("labels", "row_labels") and isinstance(value, str)                     and value in bundle:
                value = bundle[value]
            data[key] = value
    kwargs = {"title": panel["title"]} if panel.get("title") else {}
    return _title(data, panel), kwargs


def _distribution(panel, bundle, ctx):
    groups = studio._distribution_groups(panel, bundle, _options(panel))
    options = _options(panel)
    data = {"groups": groups}
    _pick(data, options, ("ylabel", "xlabel", "logy", "logx", "title",
                          "reference_label", "sort", "value_labels",
                          "value_fmt", "show_points", "seed"))
    # D09/D10/D36 default to moisture; the legacy vertical distribution
    # recipes default to the generic "feature value" label.  Raincloud keeps
    # the category axis unlabelled because its values run along x.
    if _resolved(panel) == "raincloud":
        data.setdefault("ylabel", "")
    else:
        data.setdefault("ylabel", ctx.L("value"))
    if "reference_label" not in data and "level_label" in options:
        data["reference_label"] = options["level_label"]
    # D10 may have a default criterion line; draw one only when asked.
    data["reference"] = options.get("reference", options.get("level"))
    return _title(data, panel), {}


ADAPTERS = {
    "field_heatmap": _field,
    "field_contour": _field,
    "field_waterfall": _field_waterfall,
    "field_moving": _field_moving,
    "field_raincloud": _field_raincloud,
    "split_raincloud": _split_raincloud,
    "field_split_raincloud": _field_split_raincloud,
    "sampled_bars": _sampled_bars,
    "ablation_bars": _ablation,
    "feature_importance": _importance,
    "roc_curve": _roc,
    "taylor_diagram": _taylor,
    "radar": _radar,
    "trajectory": _trajectory,
    "streamfield": _streamfield,
    "timeline": _timeline,
    "schematic_cylinder": _cylinder_schematic,
    "cylinder_schematic": _cylinder_schematic,
    "schematic_generic": _schematic_generic,
    "histogram-distribution": _histogram,
    "ecdf": _ecdf,
    "ridgeline": _ridgeline,
    "dotplot-matrix": _dotplot,
    "volcano-plot": _volcano,
    "waterfall-contribution": _waterfall,
    "sensitivity-tornado": _tornado,
    "profiles": _profiles,
    "grouped_bars": _grouped,
    "dot_interval": _dot,
    "forest_plot": _dot,
    "annotated_heatmap": _annotated,
    "table_heatmap": _annotated,
    "composition_heatmap": _annotated,
    "correlation_matrix": _correlation,
    "residual_panel": _residual,
    "convergence": _convergence,
    "surface3d": _surface3d,
    "stacked_composition": _stacked,
    "paired_raincloud": _paired,
    "paired_dumbbell": _paired,
    "distribution_box": _distribution,
    "raincloud": _distribution,
    "distribution_violin": _distribution,
    "distribution_strip": _distribution,
}


def supports(recipe: str) -> bool:
    name = _resolved({"recipe": recipe})
    if name not in ADAPTERS:
        return False
    entry = studio.atlas_target(name)
    if not entry or entry.get("medium") != "panel" or not entry.get("atlas"):
        return False
    module = _load_module(str(entry["atlas"]))
    return module is not None and _draw_takes_data(module,
                                                   str(entry["atlas"]))


def render_panel(ax, panel, bundle, ctx) -> bool:
    """Draw one panel through its atlas template; False means use legacy."""
    name = _resolved(panel)
    adapter = ADAPTERS.get(name)
    if adapter is None:
        return False
    entry = studio.atlas_target(name)
    if not entry or entry.get("medium") != "panel" or not entry.get("atlas"):
        return False
    module = _load_module(str(entry["atlas"]))
    if module is None or not _draw_takes_data(module, str(entry["atlas"])):
        return False
    data, kwargs = adapter(panel, studio._translate_bundle(bundle, ctx), ctx)
    old = getattr(module, "ctx", None)
    module.ctx = ctx
    try:
        module.draw(ax, data, **kwargs)
    finally:
        if old is None:
            delattr(module, "ctx")
        else:
            module.ctx = old
    return True
