# -*- coding: utf-8 -*-
"""Bind bundle fields to an atlas template's data contract.

`field_map` keys are the template's field names (its manifest
``required_fields``); values say where the data comes from:

  "C_field"                 bundle field of that name
  {"field": "C_field"}      explicit form of the same
  {"literal": 0.15}         constant (threshold, angle, a label)
  {"list": ["a", "b"]}      list of resolved items
  {"series": {...}}         long table -> {series_name: {x, y}}; with
                            ``{"x": "t", "y": ["a", "b"], "label": [...]}``
                            it reads a wide bundle instead (``form="list"``
                            emits [{label, x, y}, ...], ``form="values"``
                            emits {label: values} for grouped bars)
  {"groups": {...}}         long table -> {group_name: [values]} or item dicts
  {"features": {...}}       long table -> {feature: (values_a, values_b)}
  {"panels": {...}}         long table -> [{labels, values, low, high}, ...]

A missing required field is an error: templates must not silently fall back to
their demo data, or a wrong binding would render a plausible but false figure.

``POSITIONAL_BINDERS`` lists the data parameters of the templates whose draw
signature takes several positional arguments (D98-D108 and friends).  The
values are derived from the signature; the table exists so the reachability
report and the gate can name the required fields without importing templates.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from lib.paper_profile import active_language  # noqa: E402
from lib.visualization.provenance import require_literals  # noqa: E402

ATLAS_REL = Path("skills") / "research-figures" / "atlas"

# Required fields that may be omitted: templates default them or they are
# presentation text supplied by `options`.
OPTIONAL_FIELDS = {"labels", "style", "threshold", "annotations", "reference",
                   "bands", "markers", "xlabel", "ylabel", "zlabel", "note"}

# Containers built from a long table rather than read as one bundle field.
CONTAINER_KEYS = {
    "series": {"group", "x", "y", "form", "label"},
    "groups": {"group", "value", "form", "label", "error", "side"},
    "features": {"feature", "a", "b"},
    "panels": {"panel", "labels", "values", "low", "high", "reference"},
    "events": {"labels", "times", "event", "time"},
}

LABEL_FIELDS = {"labels", "categories", "row_labels", "col_labels", "columns",
                "variables", "names", "parameters", "stages"}
GEOMETRY_FIELDS = {
    "D98": {"R", "r", "L", "w0", "w1"},
    "D99": {"R", "r", "L"},
    "D100": {"R", "t", "r_center", "r_bolt", "r_bolt_hole"},
    "D101": {"R", "r", "L"}, "D102": {"R", "L", "angle"},
    "D103": {"R", "r", "L", "w0", "w1"}, "D104": {"R"},
    "D105": {"R", "r"}, "D106": {"R", "r"},
    "D107": {"r_in", "r_throat", "r_exit", "x_throat", "L", "t"},
    "D108": {"radii"},
}


def field_roles(atlas: str, manifest: dict | None = None) -> dict:
    """Trusted literal roles; unlisted numeric fields require empirical provenance."""
    roles = {name: "label" for name in LABEL_FIELDS}
    roles.update({name: "geometry" for name in GEOMETRY_FIELDS.get(atlas, ())})
    roles.update({"level": "constant_or_empirical", "threshold": "constant_or_empirical",
                  "reference": "sourced_constant_or_empirical", "series.label": "label"})
    if atlas in {"D69", "D95"}:
        roles.update({"reference.y": "constant_or_empirical", "reference.label": "label"})
    roles.update((manifest or {}).get("field_roles") or {})
    return roles


def option_bindings(options: dict, manifest: dict) -> dict:
    names = set(required_fields(manifest) + optional_fields(manifest))
    names.update({"reference", "threshold", "level"})
    return {name: value for name, value in (options or {}).items() if name in names}


def bind_options(root, atlas, options, *, data_root=None):
    """Validate data-bearing options while leaving visual options unchanged."""
    manifest = atlas_manifest(root, atlas)
    semantic = option_bindings(options, manifest)
    require_literals(semantic, field_roles(atlas, manifest), root=data_root or root)
    return {name: (value["literal"] if isinstance(value, dict) and "literal" in value else value)
            for name, value in (options or {}).items()}


def _load(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


def _atlas_root(root: str | Path) -> Path:
    return Path(root) / ATLAS_REL


def atlas_entry(root: str | Path, atlas: str) -> dict:
    taxonomy = _load(_atlas_root(root) / "taxonomy.json")
    for row in taxonomy.get("figures") or []:
        if isinstance(row, dict) and str(row.get("index")) == str(atlas):
            return row
    raise KeyError(f"unknown atlas {atlas!r}")


def atlas_manifest(root: str | Path, atlas: str) -> dict:
    row = atlas_entry(root, atlas)
    return _load(_atlas_root(root) / str(row.get("folder") or "") / "manifest.json")


def required_fields(manifest: dict) -> list[str]:
    """Normalise ``panels[].labels`` into the container key ``panels``."""
    out: list[str] = []
    for raw in manifest.get("required_fields") or []:
        name = str(raw).split("[", 1)[0].strip()
        if name and name not in out:
            out.append(name)
    return out


def optional_fields(manifest: dict) -> list[str]:
    """Fields the template can draw when present but does not require.

    Keeping these separate from ``required_fields`` is what lets a template
    degrade (drop a baseline/background layer) without a second template.
    """
    out: list[str] = []
    for raw in manifest.get("optional_fields") or []:
        name = str(raw).split("[", 1)[0].strip()
        if name and name not in out and name not in required_fields(manifest):
            out.append(name)
    return out


def _pick(bundle, name: str):
    try:
        return bundle[name]
    except (KeyError, TypeError):
        raise ValueError(f"bundle 缺少字段 {name!r}") from None


def _unique(values) -> list:
    out = []
    for value in values:
        if value not in out:
            out.append(value)
    return out


def _resolve(spec, bundle):
    if isinstance(spec, str):
        return _pick(bundle, spec)
    if isinstance(spec, dict):
        if "field" in spec:
            return _pick(bundle, str(spec["field"]))
        if "literal" in spec:
            return spec["literal"]
        if "list" in spec:
            return [_resolve(item, bundle) for item in spec["list"]]
        for kind in CONTAINER_KEYS:
            if kind in spec:
                return _container(kind, spec[kind], bundle)
        # A named mapping of fields, e.g. D20/D60's data dict.
        if set(spec) == {"dict"} and isinstance(spec["dict"], dict):
            return {str(key): _resolve(value, bundle)
                    for key, value in spec["dict"].items()}
        # A curve is a dict of two column names, e.g. D66's mask_boundary.
        if set(spec) <= {"x", "y"} and {"x", "y"} <= set(spec):
            return {"x": _resolve(spec["x"], bundle),
                    "y": _resolve(spec["y"], bundle)}
    raise ValueError(f"无法解析 field_map 项：{spec!r}")


def _container(kind: str, spec, bundle):
    if not isinstance(spec, dict):
        raise ValueError(f"{kind} 绑定必须是对象")
    unknown = set(spec) - CONTAINER_KEYS[kind]
    if unknown:
        raise ValueError(f"{kind} 绑定含未知键 {sorted(unknown)}")
    if kind == "series":
        y_spec = spec.get("y")
        wide = "group" not in spec and isinstance(y_spec, (list, tuple))
        x = None if (wide and spec.get("form") == "values") else \
            _pick(bundle, str(spec.get("x") or ""))
        if wide:
            # Wide bundle: one x column + several y columns.  ``form="list"``
            # feeds templates that take [{label,x,y}, ...]; ``form="values"``
            # feeds grouped bars ({label: values}); the default feeds templates
            # that take {label: {x, y}}.
            labels = spec.get("label")
            if isinstance(labels, str) or not isinstance(labels, (list, tuple)):
                labels = [str(name) for name in y_spec]
            if len(labels) != len(y_spec):
                raise ValueError("series 宽表的 label 与 y 必须等长")
            rows = [{"label": str(label), "x": [] if x is None else list(x),
                     "y": list(_pick(bundle, str(name)))}
                    for name, label in zip(y_spec, labels)]
            if spec.get("form") == "values":
                # Grouped-bar templates take {series_name: values}.
                return {row["label"]: row["y"] for row in rows}
            if spec.get("form") == "list":
                return rows
            return {row["label"]: {"x": row["x"], "y": row["y"]} for row in rows}
        if not spec.get("group"):
            raise ValueError("series 缺 group；单条宽表序列写 form: list、x: 横轴字段、y: [数值字段]")
        group = _pick(bundle, str(spec["group"]))
        y = _pick(bundle, str(y_spec or ""))
        if spec.get("form") == "list":
            out = []
            for name in _unique(group):
                out.append({"label": str(name),
                            "x": [xx for xx, keep in zip(x, group) if keep == name],
                            "y": [yy for yy, keep in zip(y, group) if keep == name]})
            return out
        return {str(name): {"x": [xx for xx, keep in zip(x, group) if keep == name],
                            "y": [yy for yy, keep in zip(y, group) if keep == name]}
                for name in _unique(group)}
    if kind == "groups":
        group = _pick(bundle, str(spec.get("group") or ""))
        value = _pick(bundle, str(spec.get("value") or ""))
        if spec.get("form") == "arrays":
            return [[v for v, g in zip(value, group) if g == name]
                    for name in _unique(group)]
        if spec.get("form") == "pairs":
            side = _pick(bundle, str(spec.get("side") or "side"))
            sides = _unique(side)
            if len(sides) != 2:
                raise ValueError("groups form=pairs 需要恰好两个 side")
            out = {}
            for name in _unique(group):
                pair = []
                for wanted in sides:
                    pair.append([v for v, g, s in zip(value, group, side)
                                 if g == name and s == wanted])
                out[str(name)] = tuple(pair)
            return out
        if spec.get("form") == "items":
            error = _pick(bundle, str(spec["error"])) if spec.get("error") else None
            label = _pick(bundle, str(spec["label"])) if spec.get("label") else None
            out = []
            for name in _unique(group):
                items = []
                for index, (v, g) in enumerate(zip(value, group)):
                    if g != name:
                        continue
                    item = {"label": str(label[index]) if label is not None
                            else str(index), "value": v}
                    if error is not None:
                        item["err"] = error[index]
                    items.append(item)
                out.append({"label": str(name), "items": items})
            return out
        return {str(name): [v for v, g in zip(value, group) if g == name]
                for name in _unique(group)}
    if kind == "features":
        feature = _pick(bundle, str(spec.get("feature") or ""))
        a = _pick(bundle, str(spec.get("a") or ""))
        b = _pick(bundle, str(spec.get("b") or ""))
        return {str(name): ([v for v, g in zip(a, feature) if g == name],
                            [v for v, g in zip(b, feature) if g == name])
                for name in _unique(feature)}
    if kind == "panels":
        panel = _pick(bundle, str(spec.get("panel") or ""))
        labels = _pick(bundle, str(spec.get("labels") or ""))
        values = _pick(bundle, str(spec.get("values") or ""))
        out = []
        for name in _unique(panel):
            row = {"labels": [v for v, p in zip(labels, panel) if p == name],
                   "values": [v for v, p in zip(values, panel) if p == name]}
            for key in ("low", "high"):
                if spec.get(key):
                    series = _pick(bundle, str(spec[key]))
                    row[key] = [v for v, p in zip(series, panel) if p == name]
            if spec.get("reference") is not None:
                row["reference"] = spec["reference"]
            out.append(row)
        return out
    if kind == "events":
        labels = _pick(bundle, str(spec.get("labels") or spec.get("event") or ""))
        times = _pick(bundle, str(spec.get("times") or spec.get("time") or ""))
        return {str(label): float(time)
                for label, time in zip(labels, times)}
    raise ValueError(f"unknown container {kind}")


def _resolve_field(name: str, spec, bundle):
    """Container fields are named by the required field (``series`` etc.)."""
    if isinstance(spec, dict) and name in CONTAINER_KEYS:
        if not ({"field", "literal", "list"} & set(spec)):
            return _container(name, spec, bundle)
    return _resolve(spec, bundle)


def d95_axis_defaults(field_map: dict, entry: dict, *, root: Path | None,
                      language: str) -> dict[str, str]:
    """Describe the columns bound to a D95 series, using only declared units."""
    series = field_map.get("series")
    if (not isinstance(series, dict) or set(series) - CONTAINER_KEYS["series"]
            or series.get("form") == "values"):
        return {}
    x = series.get("x")
    y = series.get("y")
    if isinstance(y, str):
        y = [y]
    if not isinstance(x, str) or not x or not isinstance(y, (list, tuple)) or not y:
        return {}
    if not all(isinstance(name, str) and name for name in y):
        return {}
    y = list(dict.fromkeys(y))
    fields = entry.get("fields") or {}
    legacy_fields = (entry.get("data") or {}).get("fields") or {}
    labels = {}
    if root is not None:
        try:
            key = "labels_en" if language == "en" else "labels"
            registered = _load(Path(root) / "reports" / "FIGURE_LABELS.json").get(key)
            if isinstance(registered, dict):
                labels = registered
        except (OSError, ValueError):
            pass

    def unit(name):
        declared = (fields.get(name) or {}).get("unit")
        if declared is None:
            declared = (legacy_fields.get(name) or {}).get("unit")
        return str(declared or "").strip()

    def label(name):
        display = labels.get(name)
        if isinstance(display, str) and display.strip():
            return display.strip()
        roles = (fields.get(name) or {}).get("roles") or []
        if name == "time" or "time" in roles:
            return "Time" if language == "en" else "时间"
        return name

    def with_unit(text, declared):
        suffix = f" / {declared}"
        return text + suffix if declared and declared != "1" and not text.endswith(suffix) else text

    y_units = {unit(name) for name in y}
    y_label = label(y[0]) if len(y) == 1 else ("Value" if language == "en" else "数值")
    return {"xlabel": with_unit(label(x), unit(x)),
            "ylabel": with_unit(y_label, next(iter(y_units)) if len(y_units) == 1 else "")}


def overlap_coordinate_unit(entry: dict, boundaries: list[str], area_field: str) -> str:
    """Return the common coordinate unit if the registered area uses its square."""
    fields = entry.get("fields") or {}
    units = {str((fields.get(field) or {}).get("unit") or "").strip()
             for field in boundaries}
    if len(units) != 1:
        return ""
    unit, = units
    area_unit = str((fields.get(area_field) or {}).get("unit") or "").strip()
    return unit if unit and area_unit in {f"{unit}²", f"{unit}^2", f"{unit}**2"} else ""


def _bind_overlap_unit(field_map: dict, data: dict, root: Path, bundle_name: str) -> None:
    overlap = data.pop("overlap", None)
    if not isinstance(overlap, dict) or not bundle_name:
        return
    area_spec, region_spec = field_map.get("overlap"), field_map.get("regions")
    if not isinstance(area_spec, dict) or not isinstance(region_spec, dict):
        return
    area = (area_spec.get("dict") or {}).get("area")
    regions = region_spec.get("list") or []
    if not isinstance(area, str) or len(regions) != 2:
        return
    boundaries = [(row.get("dict") or {}).get("xy") for row in regions
                  if isinstance(row, dict) and isinstance(row.get("dict"), dict)]
    if len(boundaries) != 2 or not all(isinstance(name, str) for name in boundaries):
        return
    try:
        manifest = _load(root / "figures" / "DATA_MANIFEST.json")
    except (OSError, ValueError):
        return
    entry = (manifest.get("figures") or {}).get(bundle_name) or {}
    unit = overlap_coordinate_unit(entry, boundaries, area)
    if unit:
        data["overlap"] = {"area": overlap["area"], "coordinate_unit": unit}


def bind_panel(root: str | Path, atlas: str, field_map: dict,
               bundle: dict, *, options: dict | None = None,
               data_root: str | Path | None = None, bundle_name: str = "") -> dict:
    """Build the ``data`` mapping passed to one atlas panel's draw call."""
    if not isinstance(field_map, dict):
        raise ValueError("field_map 必须是对象")
    manifest = atlas_manifest(root, atlas)
    require_literals(field_map, field_roles(atlas, manifest), root=data_root or root)
    data = {}
    required = required_fields(manifest)
    for name in required + optional_fields(manifest):
        if name in field_map:
            data[name] = _resolve_field(name, field_map[name], bundle)
        elif name in OPTIONAL_FIELDS or name not in required:
            continue
        else:
            raise ValueError(f"{atlas}: field_map 缺少必填字段 {name!r}")
    for name, value in bind_options(root, atlas, options, data_root=data_root).items():
        data.setdefault(name, value)
    if atlas == "D95" and bundle_name and not {"xlabel", "ylabel"} <= data.keys():
        workspace = Path(data_root or root)
        try:
            entries = _load(workspace / "figures" / "DATA_MANIFEST.json").get("figures") or {}
        except (OSError, ValueError):
            entries = {}
        defaults = d95_axis_defaults(field_map, entries.get(bundle_name) or {},
                                     root=workspace, language=active_language(workspace))
        for name, value in defaults.items():
            data.setdefault(name, value)
    if atlas == "D115" and "overlap" in data:
        _bind_overlap_unit(field_map, data, Path(data_root or root), bundle_name)
    return data


def load_bundle(root: Path, name: str) -> dict:
    """Read the NPZ input used by the director, including registered derived bundles."""
    import numpy as np

    if not name:
        raise ValueError("缺 panel.bundle")
    directory = root / "figures" / "data"
    path = directory / f"{name}.npz"
    if not path.resolve().is_relative_to(directory.resolve()):
        raise ValueError(f"bundle {name!r} 不在 figures/data 内")
    with np.load(path, allow_pickle=False) as arrays:
        return {key: arrays[key] for key in arrays.files}


def bind_bundle_panel(item: dict, bundle: dict, *, root: Path, project_root: Path) -> dict:
    """Build the same panel payload for preflight and rendering."""
    if __package__:
        from . import custom_panels
    else:
        import custom_panels

    atlas = str(item.get("atlas") or item.get("index") or "")
    options = {key: value for key, value in (item.get("options") or {}).items()
               if key not in {"panel_title", "color_family", "color_scope",
                              "series_colors", "_field_color_identity"}}
    fields = item.get("field_map") or {}
    kwargs = item.get("kwargs") or {}
    if custom_panels.is_custom(atlas):
        if item.get("synth"):
            return {**item, "data": {}}
        data = custom_panels.bind_custom(atlas, fields, bundle, root=root)
        kwargs = custom_panels.bind_options(atlas, {**options, **kwargs}, root=root)
    else:
        kwargs = bind_options(project_root, atlas, kwargs, data_root=root)
        data = bind_panel(project_root, atlas, fields, bundle, options=options, data_root=root,
                          bundle_name=str(item.get("bundle") or ""))
    return {**item, "data": data, "kwargs": kwargs}


def _draw_params(root: str | Path, atlas: str) -> list[str]:
    row = atlas_entry(root, atlas)
    path = _atlas_root(root) / str(row.get("folder")) / "figure.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "draw":
            return [arg.arg for arg in node.args.args]
    raise ValueError(f"{atlas}: figure.py 没有 draw")


COLOR_PARAMS = {"color", "colors", "color_map", "bar_colors",
                "series_colors", "group_colors"}


def color_capable(root: str | Path, atlas: str) -> bool:
    """Whether a template exposes a semantic colour hook.

    A ``**kwargs`` draw is treated as capable because it can read
    ``options.color`` / ``options.color_map``; a fixed-colour signature is
    not, even if its STYLE block happens to contain a colour.
    """
    row = atlas_entry(root, atlas)
    path = _atlas_root(root) / str(row.get("folder")) / "figure.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "draw":
            names = {arg.arg for arg in node.args.args}
            names |= {arg.arg for arg in node.args.kwonlyargs}
            return bool(names & COLOR_PARAMS) or node.args.kwarg is not None
    return False


def _medium(root: str | Path, atlas: str) -> str:
    registry = _load(_atlas_root(root) / "panel_registry.json")
    for entry in registry.values():
        if isinstance(entry, dict) and str(entry.get("index")) == str(atlas):
            return str(entry.get("medium") or "")
    return ""


def positional_binders(root: str | Path) -> dict[str, list[str]]:
    """Data parameter names for templates with a multi-argument draw call."""
    out = {}
    for row in _load(_atlas_root(root) / "taxonomy.json").get("figures") or []:
        atlas = str(row.get("index") or "")
        if _medium(root, atlas) == "figure":
            continue
        params = _draw_params(root, atlas)
        if len(params) > 2:
            out[atlas] = params[1:]
    return out


POSITIONAL_BINDERS = positional_binders(Path(__file__).resolve().parents[3])


def binder_kind(root: str | Path, atlas: str) -> str:
    """Classify how a template is reached: recipe / data / positional / figure."""
    medium = _medium(root, atlas)
    if medium == "figure":
        return "figure"
    recipe_map = _load(Path(root) / "skills" / "research-figures" / "data-figures" /
                       "assets" / "recipe_atlas_map.json").get("recipes") or {}
    if any(isinstance(v, dict) and str(v.get("atlas")) == str(atlas)
           for v in recipe_map.values()):
        return "recipe"
    params = _draw_params(root, atlas)
    return "data" if len(params) == 2 else "positional"
