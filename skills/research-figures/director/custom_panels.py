# -*- coding: utf-8 -*-
"""Generic custom panels for claims the atlas cannot express.

The atlas is a finite library.  When a claim needs a view that no template
carries, the director can emit ``atlas = "custom:<primitive>"`` and the
renderer builds it from the same ``studio`` primitives the atlas uses.  This
is a *view* of an existing bundle, not a new experiment: the primitive only
slices, thresholds, or re-encodes arrays already in the bundle.

Registered primitives:
  threshold_timeline  series + level -> event timeline (first crossing per series)
  ecdf                series -> empirical CDF with a threshold line
  profile             x + series -> profile curves
  convergence         x + series -> convergence curves with a reference line
"""
from __future__ import annotations

import sys
from collections.abc import Mapping
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parents[2]) not in sys.path:
    sys.path.insert(0, str(HERE.parents[2]))

from lib.visualization.provenance import require_literals  # noqa: E402

CUSTOM_PREFIX = "custom:"

PRIMITIVES: dict[str, dict] = {
    "threshold_timeline": {
        "family": "line",
        "weight": "medium",
        "name": "阈值事件时间轴（自定义）",
        "required": ["series", "level"],
        "when": "多条时程先后穿越同一阈值；要直接读事件时刻而不是再画一遍折线",
        "avoid": "只需要一条时程的连续取值时（用注释折线）",
    },
    "ecdf": {
        "family": "distribution",
        "weight": "light",
        "name": "经验累计分布（自定义）",
        "required": ["series"],
        "when": "要读“小于某个阈值的比例”，多组同图比较",
        "avoid": "只关心均值/中位数时",
    },
    "profile": {
        "family": "line",
        "weight": "medium",
        "name": "剖面曲线（自定义）",
        "required": ["x", "series"],
        "when": "沿一个有序轴比较多条剖面/时刻",
        "avoid": "需要逐格读数或二维纹理时",
    },
    "convergence": {
        "family": "line",
        "weight": "light",
        "name": "收敛曲线（自定义）",
        "required": ["x", "series"],
        "when": "结果随网格/步长/迭代趋于平台",
        "avoid": "没有明确的离散规模轴时",
    },
    "ablation": {
        "family": "category",
        "weight": "medium",
        "name": "同条件消融图（自定义）",
        "required": ["categories", "values"],
        "optional": ["baseline", "low", "high"],
        "when": "同一基线下逐项开关模块，要同时读绝对值和 Δ",
        "avoid": "没有共同基线（差值不可归因），或只有一个变体时",
    },
    "bracket": {
        "family": "line",
        "weight": "medium",
        "name": "上下界阶梯（自定义）",
        "required": ["levels", "lower", "upper"],
        "optional": ["feasible"],
        "when": "同一量的多级区间逐级收紧，末端有一个可行解",
        "avoid": "区间不是同一量纲，或没有证明单调性却想标成数学界时",
    },
    "time_budget": {
        "family": "category",
        "weight": "medium",
        "name": "时间预算瀑布（自定义）",
        "required": ["stages", "durations"],
        "optional": ["total"],
        "when": "总时长按阶段可加，要读每段耗时与累计",
        "avoid": "阶段之间不独立、时长不能直接相加时",
    },
    "invariance": {
        "family": "category",
        "weight": "medium",
        "name": "结论不变性龙卷风（自定义）",
        "required": ["parameters", "values", "baseline"],
        "optional": ["flip"],
        "when": "参数扫描后按 |Δt| 排序，并列读绝对值和结论是否翻转",
        "avoid": "没有共同基线，或参数扫描不是同一模型口径时",
    },
    "table": {
        "family": "matrix",
        "weight": "heavy",
        "name": "证据表（自定义）",
        "required": ["columns", "rows"],
        "optional": ["highlight", "align", "col_widths", "font_scale"],
        "when": "精度–代价、观测/代理/预测、实验台账、条件化主表这类按行列读的证据",
        "avoid": "能用折线/柱状直接读趋势时（表不显示形状）",
    },
    "contrast2x2": {
        "family": "matrix",
        "weight": "medium",
        "name": "2×2 受控对照（自定义）",
        "required": ["row_labels", "col_labels", "values"],
        "optional": ["baseline", "oracle", "selected", "capture", "direction"],
        "when": "两个二值因素交叉，比较四个格子并读归一化改进捕获率",
        "avoid": "因素不是二值，或四个格子不是同一口径时",
    },
    "scene": {
        "family": "mechanism",
        "weight": "medium",
        "name": "几何场景（自定义）",
        "required": [],
        "literal": True,
        "when": "claim 是几何构造/覆盖/交集关系，且 9 个 scene preset 都不贴合",
        "avoid": "能用一个现有 preset 或原子图表达时（先查 preset）",
    },
}

FIELD_ROLES = {
    "threshold_timeline": {"series": "empirical", "series.label": "label",
                           "level": "constant_or_empirical"},
    "ecdf": {"series": "empirical", "series.label": "label"},
    "profile": {"x": "empirical", "series": "empirical", "series.label": "label"},
    "convergence": {"x": "empirical", "series": "empirical", "series.label": "label"},
    "ablation": {"categories": "label", "values": "empirical", "baseline": "empirical",
                 "low": "empirical", "high": "empirical"},
    "bracket": {"levels": "label", "lower": "empirical", "upper": "empirical",
                "feasible": "empirical"},
    "time_budget": {"stages": "label", "durations": "empirical", "total": "empirical"},
    "invariance": {"parameters": "label", "values": "empirical",
                   "baseline": "empirical", "flip": "empirical"},
    "table": {"columns": "label", "rows": "empirical", "highlight": "geometry",
              "align": "label", "col_widths": "geometry", "font_scale": "geometry"},
    "contrast2x2": {"row_labels": "label", "col_labels": "label", "values": "empirical",
                    "baseline": "empirical", "oracle": "empirical", "selected": "empirical",
                    "capture": "empirical", "direction": "label"},
}
for _name, _roles in FIELD_ROLES.items():
    PRIMITIVES[_name]["field_roles"] = _roles


def field_roles(atlas: str) -> dict:
    return dict((PRIMITIVES.get(primitive_name(atlas)) or {}).get("field_roles") or {})


def option_bindings(atlas: str, options: Mapping) -> dict:
    spec = PRIMITIVES.get(primitive_name(atlas)) or {}
    names = set(spec.get("required") or []) | set(spec.get("optional") or [])
    names.update({"reference", "threshold", "level"})
    return {name: value for name, value in (options or {}).items() if name in names}


def bind_options(atlas: str, options: Mapping, *, root=None) -> dict:
    roles = {**field_roles(atlas), "reference": "sourced_constant_or_empirical",
             "threshold": "constant_or_empirical", "level": "constant_or_empirical"}
    require_literals(option_bindings(atlas, options), roles, root=root)
    return {name: (value["literal"] if isinstance(value, dict) and "literal" in value else value)
            for name, value in (options or {}).items()}


def is_custom(atlas: str) -> bool:
    return str(atlas).startswith(CUSTOM_PREFIX)


def is_literal(atlas: str) -> bool:
    """True when the panel's data is authored inline (a scene), not bound."""
    return bool((PRIMITIVES.get(primitive_name(atlas)) or {}).get("literal"))


def primitive_name(atlas: str) -> str:
    return str(atlas).split(":", 1)[1]


def family_of(atlas: str) -> str:
    if str(atlas).startswith("custom:synth:mechanism:"):
        return "mechanism"
    return str((PRIMITIVES.get(primitive_name(atlas)) or {}).get("family") or "")


# The closest atomic template per family, used only when the candidate pool
# gives no same-family row.  A custom panel is a modification of one of these,
# not a new drawing language: based_on makes that provenance explicit.
BASE_BY_FAMILY = {
    "line": "D95",
    "category": "D46",
    "distribution": "D13",
    "matrix": "D18",
    "field3d": "D01",
}


def infer_based_on(atlas: str, candidates=None) -> str:
    """Pick the nearest atomic template for a custom primitive.

    The claim's candidate pool is the authority: take its highest-scoring
    non-custom row in the same family.  The family default is only a fallback
    for standalone skill tests and pools that contain custom rows only.
    """
    family = family_of(atlas)
    for item in candidates or []:
        if not isinstance(item, Mapping):
            continue
        candidate = str(item.get("atlas") or "")
        if not candidate or is_custom(candidate):
            continue
        if str(item.get("family") or "") == family:
            return candidate
    return str(BASE_BY_FAMILY.get(family) or "")


def required_fields(atlas: str) -> list[str]:
    return list((PRIMITIVES.get(primitive_name(atlas)) or {}).get("required") or [])


def _resolve(value, bundle: Mapping):
    if isinstance(value, str):
        if value not in bundle:
            raise ValueError(f"custom 字段 {value!r} 不在 bundle 里")
        return bundle[value]
    if isinstance(value, dict):
        if "literal" in value:
            return value["literal"]
        return {k: _resolve(v, bundle) for k, v in value.items()
                if k not in {"label", "reason"}}
    if isinstance(value, list):
        return [_resolve(v, bundle) for v in value]
    return value


def bind_custom(atlas: str, field_map: Mapping, bundle: Mapping, *, root=None) -> dict:
    name = primitive_name(atlas)
    spec = PRIMITIVES.get(name)
    if spec is None:
        raise ValueError(f"未知 custom primitive {name!r}")
    missing = [k for k in spec["required"] if k not in (field_map or {})]
    if missing:
        raise ValueError(f"{atlas}: field_map 缺必填键 {missing}")
    require_literals(field_map, field_roles(atlas), root=root)
    data = {key: _resolve(field_map[key], bundle)
            for key in spec["required"] if key in field_map}
    for key in spec.get("optional") or []:
        if key in field_map:
            data[key] = _resolve(field_map[key], bundle)
    # ``series`` is {x, y: [...], label: [...]}; keep the literal labels.
    series = data.get("series")
    if isinstance(series, dict):
        labels = field_map["series"].get("label") if isinstance(field_map.get("series"), dict) else None
        if isinstance(labels, dict) and "literal" in labels:
            labels = labels["literal"]
        if labels is not None:
            series["label"] = [str(x) for x in labels] if isinstance(labels, list) else labels
    return data


def _series_dict(data: Mapping) -> dict[str, np.ndarray]:
    series = data.get("series")
    if isinstance(series, Mapping):
        x = np.asarray(series.get("x"), float)
        ys = series.get("y")
        if isinstance(ys, (list, tuple)):
            labels = series.get("label") or [f"序列{i + 1}" for i in range(len(ys))]
            return {str(labels[i] if i < len(labels) else f"序列{i + 1}"):
                    np.asarray(ys[i], float) for i in range(len(ys))}, x
        return {"序列": np.asarray(ys, float)}, x
    raise ValueError("custom series 必须是 {x, y, label} 对象")


def _studio():
    from atlas_runtime import studio
    return studio


def _axes_width_mm(ax) -> float:
    """Physical width of one panel's axes, for half-width type and layout."""
    try:
        figure_mm = float(ax.figure.get_size_inches()[0]) * 25.4
        return max(1.0, figure_mm * float(ax.get_position().width))
    except (AttributeError, TypeError, ValueError):
        return 160.0


RESERVE_MM = {"left": 32.0, "right": 32.0, "bottom": 20.0, "top": 20.0}
MIN_AXES_MM = 30.0


def scene_document(item: Mapping) -> Mapping:
    """The scene dict behind a custom scene panel (literal or synth IR)."""
    synth = item.get("synth") or {}
    if isinstance(synth, Mapping) and synth.get("ir"):
        params = (synth["ir"].get("mark") or {}).get("params")
        return params if isinstance(params, Mapping) else {}
    data = item.get("data")
    return data if isinstance(data, Mapping) else {}


def scene_reserve(scene: Mapping) -> dict[str, float]:
    """Reserve mm inside a panel rect for outside legends/notes.

    ``design.reserve`` may be a dict of mm, ``False``/``0`` to disable, or
    absent/``"auto"`` to infer from the outside anchors.
    """
    zero = {"left": 0.0, "right": 0.0, "bottom": 0.0, "top": 0.0}
    if not isinstance(scene, Mapping):
        return zero
    design = scene.get("design") or {}
    setting = design.get("reserve", "auto")
    if setting is False or setting == 0:
        return zero
    if isinstance(setting, Mapping):
        return {key: float(setting.get(key, 0.0) or 0.0) for key in zero}
    out = dict(zero)

    def anchor(x, y):
        if x > 1.0:
            out["right"] = max(out["right"], RESERVE_MM["right"])
        elif x < 0.0:
            out["left"] = max(out["left"], RESERVE_MM["left"])
        if y > 1.0:
            out["top"] = max(out["top"], RESERVE_MM["top"])
        elif y < 0.0:
            out["bottom"] = max(out["bottom"], RESERVE_MM["bottom"])

    bbox = scene.get("legend_bbox")
    if bbox:
        try:
            anchor(float(bbox[0]), float(bbox[1]))
        except (IndexError, TypeError, ValueError):
            pass
    for obj in scene.get("objects") or []:
        if not isinstance(obj, Mapping):
            continue
        if str(obj.get("type") or "").lower() != "text":
            continue
        if str(obj.get("coords") or "data").lower() != "axes":
            continue
        at = obj.get("at")
        try:
            anchor(float(at[0]), float(at[1]))
        except (IndexError, TypeError, ValueError):
            continue
    return out


def export_rows(atlas: str, data: Mapping):
    """Tidy rows for the panel's source CSV (the numbers actually drawn)."""
    name = primitive_name(atlas)
    if name in {"ablation", "bracket", "time_budget", "invariance", "table",
                "contrast2x2"}:
        from evidence_panels import export_rows as evidence_rows
        return evidence_rows(name, data)
    if name == "scene":
        from scene_compiler import compile_scene
        spec = compile_scene(dict(data))
        rows = []
        for ident, value in (spec.get("_derived") or {}).items():
            if "distance" in value:
                rows.append([str(ident), "distance",
                             round(float(value["distance"]), 6)])
            if "radius" in value:
                rows.append([str(ident), "radius",
                             round(float(value["radius"]), 6)])
            if "areas" in value:
                for index, area in enumerate(value["areas"]):
                    rows.append([f"{ident}[{index}]", "area",
                                 round(float(area), 6)])
            for key in ("area_sum", "boundary_area"):
                if key in value:
                    rows.append([str(ident), key,
                                 round(float(value[key]), 6)])
        return ["relation", "quantity", "value"], rows
    if name == "threshold_timeline":
        series, x = _series_dict(data)
        level = float(np.asarray(data["level"]).reshape(-1)[0])
        rows = []
        for label, y in series.items():
            hit = np.flatnonzero(np.asarray(y, float) <= level)
            if hit.size:
                rows.append([str(label), float(np.asarray(x, float)[hit[0]])])
        return ["series", "crossing_time"], rows
    if name == "ecdf":
        series, _ = _series_dict(data)
        rows = []
        for label, values in series.items():
            values = np.sort(np.asarray(values, float))
            for index, value in enumerate(values):
                rows.append([str(label), float(value),
                             (index + 1) / max(values.size, 1)])
        return ["series", "value", "cdf"], rows
    series, x = _series_dict(data)
    labels = list(series)
    rows = []
    for index in range(np.asarray(x).size):
        rows.append([float(np.asarray(x)[index])] +
                    [float(np.asarray(series[label])[index]) for label in labels])
    return ["x"] + labels, rows


def _style(ax, ctx) -> None:
    _studio().clean(ax)


def draw_custom(ax, atlas: str, data: Mapping, ctx, **options):
    studio = _studio()
    name = primitive_name(atlas)
    if name == "scene":
        from geom_design import audit_spec
        from scene_compiler import compile_scene
        scene = {key: value for key, value in dict(data).items()
                 if key != "width_mm"}
        width_mm = float(options.get("width_mm") or _axes_width_mm(ax))
        spec = compile_scene(scene, width_mm=width_mm)
        hard = [issue for issue in audit_spec(spec, width_mm=width_mm)
                if issue.get("severity") == "hard"]
        if hard:
            raise ValueError(
                f"{atlas}: 场景设计检查未通过: "
                + "; ".join(str(issue.get("code")) for issue in hard))
        studio.geom_panel(ax, spec, ctx)
        return ax
    if name in {"ablation", "bracket", "time_budget", "invariance", "table",
                "contrast2x2"}:
        from evidence_panels import (draw_ablation, draw_bracket,
                                     draw_contrast2x2, draw_invariance,
                                     draw_table, draw_time_budget)
        draw = {"ablation": draw_ablation, "bracket": draw_bracket,
                "time_budget": draw_time_budget,
                "invariance": draw_invariance, "table": draw_table,
                "contrast2x2": draw_contrast2x2}[name]
        draw(ax, data, ctx, **options)
        return ax
    if name == "threshold_timeline":
        series, x = _series_dict(data)
        level = float(np.asarray(data["level"]).reshape(-1)[0])
        events = {}
        for label, y in series.items():
            hit = np.flatnonzero(np.asarray(y, float) <= level)
            if hit.size:
                events[str(label)] = float(np.asarray(x, float)[hit[0]])
        if not events:
            raise ValueError(f"{atlas}: 所有序列都没有穿越 {level:g}")
        studio.timeline_panel(ax, events, ctx,
                             xlabel=str(options.get("xlabel") or ctx.L("time_h")),
                             time_fmt=str(options.get("time_fmt") or "{:.2f}"))
        return ax
    if name == "ecdf":
        series, _ = _series_dict(data)
        for index, (label, values) in enumerate(series.items()):
            values = np.sort(np.asarray(values, float))
            frac = np.arange(1, values.size + 1) / max(values.size, 1)
            ax.plot(values, frac, color=studio._series(ctx)[index % len(studio._series(ctx))],
                    lw=1.2, label=str(label))
        level = options.get("level")
        if level is not None:
            ax.axvline(float(level), color=studio._semantic(ctx, "warn"),
                       ls="--", lw=0.9)
        ax.set_xlabel(str(options.get("xlabel") or ctx.L("value")))
        ax.set_ylabel(str(options.get("ylabel") or "累计比例"))
        ax.set_ylim(0, 1.02)
        ax.legend(loc="lower right", fontsize=matplotlib.rcParams["legend.fontsize"])
        _style(ax, ctx)
        return ax
    if name == "profile":
        series, x = _series_dict(data)
        studio.profile_panel(ax, x, series, ctx,
                             xlabel=str(options.get("xlabel") or ctx.L("x")),
                             ylabel=str(options.get("ylabel") or ctx.L("value")))
        return ax
    if name == "convergence":
        series, x = _series_dict(data)
        reference = options.get("reference")
        for index, (label, y) in enumerate(series.items()):
            ax.plot(x, y, marker="o", ms=4, lw=1.2,
                    color=studio._series(ctx)[index % len(studio._series(ctx))],
                    label=str(label))
        if reference is not None:
            ax.axhline(float(reference), color=studio._semantic(ctx, "muted"),
                       ls="--", lw=0.9)
        ax.set_xlabel(str(options.get("xlabel") or ctx.L("x")))
        ax.set_ylabel(str(options.get("ylabel") or ctx.L("value")))
        if len(series) > 1:
            ax.legend(loc="best", fontsize=matplotlib.rcParams["legend.fontsize"])
        _style(ax, ctx)
        return ax
    raise ValueError(f"未知 custom primitive {name!r}")
