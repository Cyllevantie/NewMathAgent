# -*- coding: utf-8 -*-
"""Plan slot operations for the temporary-template synthesizer (P1).

This module is pure: it reads a static profile and a DATA_MANIFEST-style view,
returns a deterministic plan, and never imports matplotlib or touches files.
Rendering belongs to P2; production selection still belongs to ⑦.

The planner only spends effort on the first synthesis wave: line,
distribution and matrix.  A template outside that wave, or one whose profile
says ``eligible: false``, is returned as ``blocked`` with the profile's reason.
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

GRAMMAR_REL = Path("config") / "synthesis_grammar.json"
PROFILES_REL = Path("config") / "template_profiles.json"
MANIFEST_REL = Path("figures") / "DATA_MANIFEST.json"

SERIES_NAMES = {"series", "curves", "lines", "bars"}
INTERVAL_CORE = {"low", "lower", "high", "upper"}

# Templates whose shape alone does not prove the slot's meaning.  D19 wants a
# correlation matrix, not any 2D field; only a derived correlation is honest.
SEMANTIC_TRANSFORMS = {
    "correlation_matrix": {"series_to_correlation"},
    "split_raincloud": {"grid_to_groups_split"},
}

# Some distribution templates have a stricter group cap than their label
# capacity (an overlaid histogram stops reading at three groups).
GROUP_CAP = {
    "histogram_distribution": 3,
    "hist_kde_compare": 2,
}
SCALAR_ALIASES = {
    "radius": ("R_cm", "radius_cm", "R"),
}


def _max_groups(profile: dict) -> int:
    cap = GROUP_CAP.get(str(profile.get("id") or ""))
    if cap:
        return cap
    return int((profile.get("label_capacity") or {}).get("max") or 6)


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def load_grammar(root: str | Path = ".") -> dict:
    data = _load(Path(root) / GRAMMAR_REL)
    return data if isinstance(data, dict) else {"families": {}}


def load_profiles(root: str | Path = ".") -> dict:
    data = _load(Path(root) / PROFILES_REL)
    return (data or {}).get("profiles") or {}


def build_view(entry: dict) -> dict:
    """Normalise one DATA_MANIFEST figure entry for the planner."""
    fields = {}
    for name, meta in (entry.get("fields") or {}).items():
        meta = meta if isinstance(meta, dict) else {}
        shape = list(meta.get("shape") or [])
        fields[str(name)] = {
            "roles": set(meta.get("roles") or []),
            "shape": shape,
            "unit": str(meta.get("unit") or ""),
            "dtype": str(meta.get("dtype") or ""),
            "arity": "matrix" if len(shape) >= 2 else
                     "scalar" if not shape else "array",
        }
    structures = []
    warnings = []
    for structure in entry.get("structures") or []:
        if not isinstance(structure, dict):
            continue
        kind = str(structure.get("kind") or "")
        names = []
        for key in ("x", "y", "value", "category", "row", "column", "matrix",
                    "group", "a", "b", "level", "time", "label"):
            if structure.get(key):
                names.append(str(structure[key]))
        for name in structure.get("series") or []:
            names.append(str(name))
        missing = [name for name in names if name not in fields]
        if missing:
            warnings.append(f"{kind}: 字段不在 bundle 里 {sorted(set(missing))}")
        structures.append(dict(structure))
    series_count = max((len(structure.get("series") or [])
                        for structure in structures
                        if structure.get("kind") == "series"), default=0)
    return {
        "bundle": str(entry.get("figure_id") or entry.get("id") or ""),
        "fields": fields,
        "structures": structures,
        "series_count": series_count,
        "warnings": warnings,
    }


def _pick_structure(view: dict, kind: str, selector: dict | None = None) -> dict | None:
    for structure in view.get("structures") or []:
        if str(structure.get("kind") or "") != kind:
            continue
        if selector and not _matches(structure, selector):
            continue
        return structure
    if kind == "grid":
        return _pick_structure(view, "response_surface", selector)
    return None


def _matches(structure: dict, selector: dict) -> bool:
    for key, value in selector.items():
        if key == "series_contains":
            if str(value) not in [str(x) for x in structure.get("series") or []]:
                return False
        elif structure.get(key) != value:
            return False
    return True


def _select(view: dict, options: dict) -> dict | None:
    selector = options.get("structure")
    return selector if isinstance(selector, dict) else None


def _field(view: dict, name: str) -> dict:
    return (view.get("fields") or {}).get(str(name)) or {}


def _unit(view: dict, name: str | None) -> str:
    return str(_field(view, str(name)).get("unit") or "")


def _units(view: dict, names) -> set[str]:
    return {unit for name in names
            if (unit := _unit(view, name))}


def _field_names(view: dict, roles: set[str], used: set[str] | None = None,
                 preferred: str | None = None,
                 arity: str | None = None) -> list[str]:
    used = used or set()
    names = [name for name, meta in (view.get("fields") or {}).items()
             if roles & set(meta.get("roles") or []) and name not in used
             and (arity is None or meta.get("arity") == arity)]
    return sorted(names, key=lambda name: (name != preferred, name))


def _shape(view: dict, name: str | None) -> tuple[int, ...]:
    return tuple(int(item) for item in
                 (_field(view, str(name)).get("shape") or []))


def _same_shape(view: dict, names) -> bool:
    shapes = {_shape(view, name) for name in names if name}
    return len(shapes) <= 1


def _binding_series_structure(view: dict, structure: dict | None):
    if not structure:
        return None
    names = [str(name) for name in structure.get("series") or []]
    if not names:
        return None
    units = _units(view, names)
    if len(units) > 1 or not _same_shape(view, names + [structure.get("x")]):
        return None
    return {
        "kind": "series",
        "x": str(structure.get("x") or ""),
        "x_unit": _unit(view, structure.get("x")),
        "names": names,
        "unit": next(iter(units), ""),
        "bundle": view.get("bundle"),
    }


def _binding_series(view: dict, selector: dict | None = None):
    return _binding_series_structure(
        view, _pick_structure(view, "series", selector))


_LABEL_NOISE = ("径向剖面", "剖面", "分布", "曲线", "场", "对比", "对照",
                "示意", "图")


def _label_terms(label) -> list[str]:
    text = str(label or "")
    for token in _LABEL_NOISE:
        text = text.replace(token, "")
    return [part.strip() for part in re.split(r"[、，,与和及/]", text)
            if len(part.strip()) >= 2]


def _binding_series_by_text(view: dict, selector: dict | None, text: str):
    """Prefer the series structure whose manifest label names the claim topic."""
    if selector:
        return _binding_series(view, selector)
    text = str(text or "")
    best = None
    for structure in view.get("structures") or []:
        if str(structure.get("kind") or "") != "series":
            continue
        terms = _label_terms(structure.get("label"))
        score = sum(1 for term in terms if term in text)
        if score and (best is None or score > best[0]):
            best = (score, structure)
    if best is not None:
        return _binding_series_structure(view, best[1])
    return _binding_series(view)


def _binding_groups_by_text(view: dict, selector: dict | None, text: str):
    """Prefer the group table whose field stem (q3/q4) is named in the claim."""
    if selector:
        return _binding_groups(view, selector)
    text = str(text or "").lower()
    for structure in _group_structures(view):
        value = str(structure.get("value") or "").lower()
        stem = value.split("_", 1)[0]
        if stem and re.search(r"(?<![a-z0-9])" + re.escape(stem)
                              + r"(?![a-z0-9])", text):
            binding = _binding_groups(
                view, {"category": structure["category"],
                       "value": structure["value"]})
            if binding:
                return binding
    return _binding_groups(view)


def _group_structures(view: dict) -> list[dict]:
    fields = view.get("fields") or {}
    out = []
    for structure in view.get("structures") or []:
        if str(structure.get("kind") or "") != "groups":
            continue
        if str(structure.get("category") or "") in fields \
                and str(structure.get("value") or "") in fields:
            out.append(structure)
    return out


def _binding_groups(view: dict, selector: dict | None = None):
    structure = _pick_structure(view, "groups", selector)
    if not structure:
        return None
    category = str(structure.get("category") or "")
    value = str(structure.get("value") or "")
    if category not in (view.get("fields") or {}) or value not in (view.get("fields") or {}):
        return None
    if not _same_shape(view, [category, value]):
        return None
    shape = _field(view, category).get("shape") or []
    return {"kind": "groups", "category": category, "value": value,
            "count": int(shape[0]) if shape else 0,
            "unit": _unit(view, value), "bundle": view.get("bundle")}


def _binding_paired(view: dict, selector: dict | None = None):
    structure = _pick_structure(view, "paired", selector)
    if not structure:
        return None
    group = str(structure.get("group") or "")
    a = str(structure.get("a") or "")
    b = str(structure.get("b") or "")
    if not a or not b:
        return None
    units = _units(view, [a, b])
    if not _same_shape(view, [a, b]):
        return None
    return {"kind": "paired", "group": group, "a": a, "b": b,
            "unit": next(iter(units), ""), "unit_mismatch": len(units) > 1,
            "bundle": view.get("bundle")}


def _binding_features(view: dict, selector: dict | None = None):
    paired = _binding_paired(view, selector)
    if not paired or paired.get("unit_mismatch"):
        return None
    return {"kind": "features", "feature": paired["group"],
            "a": paired["a"], "b": paired["b"],
            "unit": paired["unit"], "bundle": view.get("bundle")}


def _binding_matrix(view: dict, selector: dict | None = None):
    structure = _pick_structure(view, "matrix", selector)
    if not structure:
        return None
    row = str(structure.get("row") or "")
    column = str(structure.get("column") or "")
    matrix = str(structure.get("matrix") or "")
    if matrix not in (view.get("fields") or {}):
        return None
    shape = tuple(_shape(view, matrix))
    if len(shape) != 2:
        return None
    if row and row in (view.get("fields") or {}) \
            and _shape(view, row) not in {(), (shape[0],)}:
        return None
    if column and column in (view.get("fields") or {}) \
            and _shape(view, column) not in {(), (shape[1],)}:
        return None
    return {"kind": "matrix", "row": row, "column": column, "matrix": matrix,
            "unit": _unit(view, matrix), "semantic": structure.get("semantic"),
            "bundle": view.get("bundle")}


def _event_structures(view: dict) -> list[dict]:
    return [item for item in view.get("structures") or []
            if str(item.get("kind") or "") == "event"]


def _binding_event(view: dict, selector: dict | None = None):
    structure = _pick_structure(view, "event", selector)
    if not structure:
        return None
    return {"kind": "event", "level": structure.get("level"),
            "time": str(structure.get("time") or ""),
            "value": str(structure.get("value") or ""),
            "bundle": view.get("bundle")}


def _binding_grid(view: dict, selector: dict | None = None):
    for kind in ("grid", "response_surface"):
        structure = _pick_structure(view, kind, selector)
        if structure:
            return {"kind": kind, "x": str(structure.get("x") or ""),
                    "x_unit": _unit(view, structure.get("x")),
                    "y": str(structure.get("y") or ""),
                    "y_unit": _unit(view, structure.get("y")),
                    "value": str(structure.get("value") or ""),
                    "unit": _unit(view, structure.get("value")),
                    "bundle": view.get("bundle")}
    return None


def _binding_interval_direct(view: dict):
    names = set(view.get("fields") or {})
    labels = "labels" if "labels" in names else ""
    values = "values" if "values" in names else "mean" if "mean" in names else ""
    low = "low" if "low" in names else "lower" if "lower" in names else ""
    high = "high" if "high" in names else "upper" if "upper" in names else ""
    if not (labels and values and low and high):
        return None
    return {"kind": "interval", "labels": labels, "values": values,
            "low": low, "high": high, "bundle": view.get("bundle")}


def _core_names(profile: dict) -> set[str]:
    return {str(slot.get("name")) for slot in (profile.get("slots") or {}).get("core") or []}


def _is_interval(profile: dict) -> bool:
    names = _core_names(profile)
    return bool(names & INTERVAL_CORE) or (
        "mean" in names and "positions" in names)


def _is_matrix_like_field(profile: dict) -> bool:
    """True for field3d templates whose grid is a discrete cell matrix."""
    return (str(profile.get("family") or "") == "field3d"
            and str(profile.get("shape_kind") or "") == "matrix_like")


def _slot_target(slot: dict, profile: dict, view: dict) -> str:
    name = str(slot.get("name") or "")
    role = str(slot.get("role") or "")
    core = _core_names(profile)
    family = str(profile.get("family") or "")
    interval = _is_interval(profile)
    if _is_matrix_like_field(profile):
        if name == "values":
            return "matrix"
        if name == "groups":
            return "group_matrix"
        if role in {"position", "group"}:
            return "matrix_axis_slot"
    if role == "option":
        return "option"
    if name in SERIES_NAMES:
        return "series"
    if name == "values":
        if family == "line" and _pick_structure(view, "series"):
            return "series"
        if family == "matrix":
            return "matrix"
        return "value"
    if name in {"x", "r", "resolution"}:
        return "position"
    if name == "positions":
        return "interval_labels" if interval else "position"
    if name == "y":
        return "position_y" if _binding_grid(view) else "value"
    if name == "z":
        return "grid_value"
    if name == "profile":
        return "value"
    if name == "mean":
        return "interval_values" if interval else "value"
    if name in {"low", "lower"}:
        return "interval_low"
    if name in {"high", "upper"}:
        return "interval_high"
    if name == "labels":
        return "interval_labels" if interval else "label"
    if name in {"side_values", "column_groups"}:
        return name
    if name in {"size", "color"}:
        return "encoding"
    if name in {"rows", "columns", "variables"}:
        return "matrix_axis"
    if family == "distribution" and name in {"categories", "components"} \
            and "components" in core:
        return "composition"
    if role == "series":
        return "series"
    if role == "group":
        if name == "features":
            return "features"
        if name in {"before", "after"}:
            return "paired_" + name
        return "groups"
    if role == "matrix":
        return "matrix"
    if role == "matrix_axis":
        return "matrix_axis"
    if role == "interval":
        return {"low": "interval_low", "lower": "interval_low",
                "high": "interval_high", "upper": "interval_high"}.get(
                    name, "interval_values")
    if role == "event":
        return "events"
    if role == "points":
        return "points"
    if role == "boundary":
        return "boundary"
    if role == "panel":
        return "panels"
    if role == "bundle":
        return "bundle"
    if role == "encoding":
        return "encoding"
    if role == "scalar":
        return "scalar"
    if role == "label":
        return "label"
    if role == "position":
        return "position"
    if role == "value":
        return "value"
    return "unsupported"


FALLBACK_MARKS = {
    "stacked_composition": ("bar_label", "groups"),
    "horizontal_stacked_bar": ("bar_label", "groups"),
    "multi_stacked_bar": ("bar_label", "groups"),
    "waterfall_contribution": ("dot_rank", "groups"),
    "multi_panel_dot_interval": ("dot_grid", "panels"),
}

# needs_model templates: a model object (predictions, SHAP values, ROC scores,
# a reference field, ...) is absent.  Only substitutions that keep the same
# question are listed here; everything else stays blocked rather than drawing
# a chart whose numbers did not come from the data.
NEEDS_MODEL_FALLBACKS = {
    "D31": {
        "mark": "dot_rank", "source": "groups", "family": "category",
        "display_name": "效应排序（无模型归因）",
        "why": "SHAP 值需要模型与特征矩阵；当前只有分组效应量，改用同用途的"
               "排序点图，标签用实际口径，不伪造归因值",
        "drop": ["shap_values", "feature_values"],
    },
    "D57": {
        "mark": "dot_rank", "source": "groups", "family": "category",
        "display_name": "效应排序（无 SHAP 蜂群）",
        "why": "SHAP 蜂群需要逐样本归因；当前只有分组效应量，降级为"
               "同一目的的排序点图",
        "drop": ["shap_values", "feature_values"],
    },
    "D44": {
        "mark": "dot_rank", "source": "groups", "family": "category",
        "display_name": "效应排序（无显著性）",
        "why": "火山图需要效应量与 p 值两列；当前只有效应量，保留排序、"
               "明确丢掉显著性，不构造 p 值",
        "drop": ["p_values", "significance"],
    },
    "D34": {
        "mark": "matrix", "source": "series_correlation", "family": "matrix",
        "display_name": "相关矩阵（无半边小提琴）",
        "why": "相关矩阵可由同长序列直接派生；半边小提琴需要逐变量分组分布，"
               "当前没有，降级为纯相关矩阵",
        "drop": ["half_violin", "feature_distributions"],
    },
    "D27": {
        "mark": "xy", "source": "series_phase", "family": "line",
        "display_name": "状态轨迹（相平面）",
        "why": "同一时间轴上的两个状态序列可画成相轨迹；只做坐标投影，"
               "不新增状态量",
        "drop": [],
    },
}

# No honest substitute with the objects available today.  The reason is
# surfaced by plan() so a blocked candidate explains itself instead of
# silently disappearing.
NEEDS_MODEL_BLOCKED = {
    "D21": "需要同一对象的 observed/predicted 成对数组；当前 bundle 没有模型预测角色",
    "D22": "ROC 需要二分类真值与连续分数；当前没有分类模型输出",
    "D23": "Taylor 图需要参考场与多模型标准差/相关系数；当前没有参考角色",
    "D24": "雷达图需要共享类别的多指标矩阵；当前分组表类别不一致",
    "D40": "残差图需要 observed/predicted 成对数组；当前没有模型预测角色",
    "D41": "流线场需要向量场 u/v；当前只有标量场，梯度派生渲染器未接",
    "D47": "主图+残差条带需要成对的模型输出与诊断量",
    "D48": "STL 分解需要趋势/季节/残差；当前没有季节项，不能只画趋势冒充",
    "D67": "相图+轨迹需要二维相区场与声明的 path 轨迹",
    "D76": "环形树需要层次分类树；当前数据没有分类层级",
}

_NEEDS_MODEL_EFFECT_TERMS = ("贡献", "重要性", "敏感", "影响", "效应",
                             "主效应", "排序", "特征", "归因", "shap",
                             "火山")
_NEEDS_MODEL_CORR_TERMS = ("相关", "关联", "关系", "一致性", "共变")
_NEEDS_MODEL_PHASE_TERMS = ("相轨迹", "相图", "状态空间", "轨迹", "路径",
                            "相平面")


def _needs_model_allowed(profile_id: str, options: dict) -> bool:
    spec = NEEDS_MODEL_FALLBACKS.get(profile_id)
    if not spec:
        return False
    if options.get("allow_needs_model"):
        return True
    text = str(options.get("claim_text") or "").lower()
    claim_type = str(options.get("claim_type") or "")
    if spec["source"] == "groups":
        return claim_type in {"sensitivity", "ranking"} or any(
            term in text for term in _NEEDS_MODEL_EFFECT_TERMS)
    if spec["source"] == "series_correlation":
        return claim_type == "relationship" or any(
            term in text for term in _NEEDS_MODEL_CORR_TERMS)
    if spec["source"] == "series_phase":
        return any(term in text for term in _NEEDS_MODEL_PHASE_TERMS)
    return False


def _phase_series(view: dict, text: str = "", explicit=None):
    """Two state series sharing one x axis, for a phase-plane projection.

    A pair is only chosen when it is the only pair on that axis, is named by
    the claim, or is passed explicitly; otherwise the projection would be an
    arbitrary pick among unrelated series.
    """
    by_x: dict[str, list[str]] = {}
    for structure in view.get("structures") or []:
        if str(structure.get("kind") or "") != "series":
            continue
        names = [str(name) for name in structure.get("series") or []]
        x = str(structure.get("x") or "")
        if names and x:
            by_x.setdefault(x, []).extend(names)
    wanted = [str(name) for name in (explicit or [])]
    text = str(text or "").lower()
    for x, names in by_x.items():
        names = list(dict.fromkeys(names))
        if wanted and all(name in names for name in wanted[:2]):
            if len(wanted) >= 2 and _same_shape(view, wanted[:2] + [x]):
                return x, wanted[:2]
        if len(names) == 2 and _same_shape(view, names + [x]):
            return x, names
        if len(names) > 2 and text:
            mentioned = [name for name in names if name.lower() in text]
            if len(mentioned) >= 2 \
                    and _same_shape(view, mentioned[:2] + [x]):
                return x, mentioned[:2]
    return None


def _needs_model_plan(profile: dict, view: dict, options: dict) -> dict | None:
    ident = str(profile.get("atlas") or "")
    spec = NEEDS_MODEL_FALLBACKS.get(ident)
    if spec is None or not _needs_model_allowed(ident, options):
        return None
    selector = _select(view, options)
    text = str(options.get("claim_text") or "")
    family = str(spec.get("family") or "")
    if spec["source"] == "groups":
        groups = _binding_groups_by_text(view, selector, text)
        if not groups:
            return None
        # Keep category and value as separate field bindings: the mark's label
        # reader takes the binding's value array, so a shared groups binding
        # would print the numeric values as tick labels.
        bindings = {
            "labels": {"kind": "field", "name": groups["category"],
                       "bundle": groups.get("bundle")},
            "values": {"kind": "field", "name": groups["value"],
                       "unit": groups.get("unit"),
                       "bundle": groups.get("bundle")},
        }
        mark = {"type": spec["mark"], "labels": "labels", "values": "values",
                "template": profile.get("atlas")}
    elif spec["source"] == "series_correlation":
        series = _binding_series_by_text(view, selector, text)
        if not series or len(series["names"]) < 3:
            return None
        sources = [f"{view['bundle']}:{name}" for name in series["names"]]
        params = {"sources": sources}
        binding = {
            "kind": "matrix", "source": ", ".join(sources),
            "derive": {"op": "correlation", "params": params},
            "bundle": view.get("bundle"),
            "rows": "derived", "columns": "derived", "matrix": "derived",
            "variables": series["names"],
        }
        bindings = {"matrix": binding}
        mark = {"type": spec["mark"], "variant": "heatmap",
                "binding": "matrix", "correlation": True,
                "template": profile.get("atlas")}
    elif spec["source"] == "series_phase":
        pair = _phase_series(view, text, options.get("phase_pair"))
        if pair is None:
            return None
        _, names = pair
        bindings = {
            "x": {"kind": "field", "name": names[0],
                  "unit": _unit(view, names[0]), "bundle": view.get("bundle")},
            "y": {"kind": "field", "name": names[1],
                  "unit": _unit(view, names[1]), "bundle": view.get("bundle")},
        }
        mark = {"type": spec["mark"], "x": "x", "y": "y", "mode": "path",
                "template": profile.get("atlas")}
    else:
        return None
    return {
        "atlas": profile.get("atlas"),
        "bundle": view.get("bundle"),
        "family": family,
        "shape_kind": profile.get("shape_kind"),
        "eligible": True,
        "bindings": bindings,
        "missing": [],
        "drop": list(spec.get("drop") or []),
        "ops": [{"op": "substitute", "from": profile.get("atlas"),
                 "to": spec["mark"], "why": spec.get("why") or ""}],
        "cost": 2,
        "mode": "synthesize",
        "reasons": ["needs_model_fallback:" + str(spec["mark"])],
        "warnings": list(view.get("warnings") or []),
        "mark_override": mark,
        "family_override": family,
        "display_name": spec.get("display_name"),
        "fallback_note": spec.get("why"),
    }


def has_fallback(profile: dict) -> bool:
    return (str(profile.get("id") or "") in FALLBACK_MARKS
            or str(profile.get("atlas") or "") in NEEDS_MODEL_FALLBACKS)


def _fallback_plan(profile: dict, view: dict, options: dict) -> dict | None:
    spec = FALLBACK_MARKS.get(str(profile.get("id") or ""))
    if not spec:
        return None
    mark_type, source = spec
    base = {
        "atlas": profile.get("atlas"),
        "bundle": view.get("bundle"),
        "family": "category",
        "shape_kind": profile.get("shape_kind"),
        "eligible": True,
        "bindings": {},
        "missing": [],
        "drop": [],
        "ops": [],
        "cost": 2,
        "mode": "synthesize",
        "reasons": [f"fallback:{mark_type}"],
        "warnings": list(view.get("warnings") or []),
    }
    if source == "groups":
        groups = _binding_groups(view, _select(view, options))
        if not groups:
            return None
        binding = {"kind": "groups", "category": groups["category"],
                   "value": groups["value"], "bundle": groups.get("bundle")}
        base["bindings"] = {"groups": binding, "values": binding}
        mark = {"type": mark_type, "values": "values",
                "template": profile.get("atlas")}
        mark["groups" if mark_type == "bar_label" else "labels"] = "groups"
        base["mark_override"] = mark
        base["ops"] = [{"op": "substitute", "from": profile.get("atlas"),
                        "to": mark_type,
                        "why": "模板缺组成分量，换成同用途的排序/条形语法"}]
        return base
    structures = _group_structures(view)
    if len(structures) < 2:
        return None
    sources = [f"{view['bundle']}:{item['value']}" for item in structures]
    labels = [f"{view['bundle']}:{item['category']}" for item in structures]
    names = [str(item.get("label") or item["value"]) for item in structures]
    params = {"sources": sources, "labels": labels, "panels": names}
    binding = {"kind": "bundle", "source": ", ".join(sources),
               "derive": {"op": "panels", "params": params},
               "bundle": view.get("bundle")}
    base["bindings"] = {"panels": binding}
    base["mark_override"] = {"type": "dot_grid", "binding": "panels",
                             "template": profile.get("atlas")}
    base["ops"] = [{"op": "substitute", "from": profile.get("atlas"),
                    "to": "dot_grid",
                    "why": "多指标模板降级成小多图点阵"}]
    return base


def _bind_slot(slot: dict, profile: dict, view: dict, *,
               series=None, groups=None, paired=None, features=None,
               matrix=None, event=None, grid=None, interval=None,
               options: dict | None = None) -> dict | None:
    target = _slot_target(slot, profile, view)
    name = str(slot.get("name") or "")
    options = options or {}
    if target == "option":
        return {"kind": "option"}
    if target == "series":
        if profile.get("id") == "dual_axis_bar_line":
            return None
        if profile.get("id") == "grouped_bars" and paired:
            return paired
        if profile.get("id") == "waterfall3d" \
                and len((series or {}).get("names") or []) < 3:
            return None
        return series
    if target == "groups":
        if profile.get("id") == "grouped_bars" and paired:
            return {"kind": "field", "name": paired.get("group"),
                    "unit": paired.get("unit", ""), "bundle": paired.get("bundle")}
        if profile.get("id") == "split_raincloud" and not (groups or {}).get("side"):
            return None
        # A circular template can carry several groups around one ring; keep the
        # direct binding only when the bundle really has one group.
        if str(profile.get("family") or "") == "circular" \
                and len(_group_structures(view)) > 1:
            return None
        if groups and groups.get("count", 0) > _max_groups(profile):
            return None
        return groups
    if target == "features":
        return features
    if target == "paired_before":
        return {**paired, "kind": "paired_side", "side": "a"} if paired else None
    if target == "paired_after":
        return {**paired, "kind": "paired_side", "side": "b"} if paired else None
    if target == "matrix":
        if profile.get("id") == "correlation_matrix" \
                and (matrix or {}).get("semantic") != "correlation":
            return None
        if profile.get("id") in {"annotated_heatmap", "dot_matrix_heatmap", "dotplot_matrix"} \
                and matrix:
            shape = _shape(view, matrix.get("matrix"))
            if len(shape) < 2 or min(int(shape[0]), int(shape[1])) < 3:
                return None
        return matrix
    if target == "matrix_axis_slot":
        # The axis arrays belong to the same matrix_view as the values; a
        # standalone field with the same label is not evidence of that axis.
        return None
    if target == "group_matrix":
        if not matrix:
            return None
        meta = _field(view, "groups")
        if meta and tuple(meta.get("shape") or []) == _shape(view, matrix["matrix"]):
            return {"kind": "field", "name": "groups",
                    "unit": meta.get("unit") or "", "bundle": matrix["bundle"]}
        return None
    if target == "points":
        names = _field_names(view, {"points"}, preferred="points")
        return {"kind": "field", "name": names[0]} if names else None
    if target == "boundary":
        names = _field_names(view, {"boundary"}, preferred=name)
        return {"kind": "field", "name": names[0]} if names else None
    if target == "matrix_axis":
        if not matrix:
            return None
        axis = "row" if name in {"rows", "variables"} else "column"
        out = {"kind": "matrix_axis", "axis": axis,
               "bundle": matrix.get("bundle")}
        out["row" if axis == "row" else "column"] = matrix.get(
            "row" if axis == "row" else "column")
        return out
    if target == "grid_value":
        return {"kind": "field", "name": grid["value"],
                "unit": grid.get("unit")} if grid else None
    if target == "position_y":
        return {"kind": "field", "name": grid["y"],
                "unit": grid.get("y_unit") or ""} if grid else None
    if target == "position":
        # A template that already consumes a grid (x/y/z) must take the grid's
        # own x, not a series that happens to share the same label.
        if grid and name == "x" and "z" in _core_names(profile):
            return {"kind": "field", "name": grid["x"],
                    "unit": grid.get("x_unit") or ""}
        if series and name in {"x", "r", "resolution"}:
            if name == "r" and "spatial" not in _field(view, series["x"]).get("roles", set()):
                return None
            return {"kind": "field", "name": series["x"],
                    "unit": _unit(view, series["x"])}
        if grid and name == "x":
            return {"kind": "field", "name": grid["x"],
                    "unit": grid.get("x_unit") or ""}
        preferred = name if name in (view.get("fields") or {}) else None
        names = _field_names(view, {"x", "time", "spatial"}, preferred=preferred,
                            arity="array")
        return {"kind": "field", "name": names[0]} if names else None
    if target == "value":
        if name == "values" and groups:
            return {"kind": "field", "name": groups["value"],
                    "unit": groups.get("unit"), "pooled_groups": True}
        if name == "values" and series:
            first = series["names"][0]
            return {"kind": "field", "name": first,
                    "unit": _unit(view, first)}
        preferred = name if name in (view.get("fields") or {}) else None
        names = _field_names(view, {"value", "z"}, preferred=preferred,
                            arity="array")
        return {"kind": "field", "name": names[0],
                "unit": _unit(view, names[0])} if names else None
    if target == "interval_labels":
        if interval:
            return {"kind": "field", "name": interval["labels"]}
        if groups:
            return {"kind": "field", "name": groups["category"]}
        return None
    if target in {"interval_values", "interval_low", "interval_high"}:
        if interval:
            return {"kind": "field",
                    "name": interval[{"interval_values": "values",
                                      "interval_low": "low",
                                      "interval_high": "high"}[target]]}
        return None
    if target == "label":
        if groups:
            return {"kind": "field", "name": groups["category"]}
        names = _field_names(view, {"category"})
        return {"kind": "field", "name": names[0]} if names else None
    if target == "events":
        if profile.get("id") == "timeline" and len(_event_structures(view)) < 2:
            return None
        return event
    if target == "panels":
        structure = _pick_structure(view, "panels")
        return {"kind": "panels", "structure": structure} if structure else None
    if target == "bundle":
        return None
    if target == "encoding":
        if matrix and name in matrix:
            return {"kind": "encoding", "name": matrix[name]}
        if name in (view.get("fields") or {}):
            return {"kind": "field", "name": name}
        return None
    if target == "scalar":
        if name in (view.get("fields") or {}):
            return {"kind": "field", "name": name,
                    "unit": _unit(view, name)}
        for alias in SCALAR_ALIASES.get(name, ()):
            if alias in (view.get("fields") or {}):
                return {"kind": "field", "name": alias,
                        "unit": _unit(view, alias)}
        literals = options.get("literals") or {}
        if name in literals:
            return {"kind": "literal", "value": literals[name]}
        if "level" in literals and name in {"level", "reference", "threshold", "baseline"}:
            return {"kind": "literal", "value": literals["level"]}
        if name in {"level", "reference", "threshold", "baseline"}:
            names = _field_names(view, {"level"})
            return {"kind": "field", "name": names[0]} if names else None
        return None
    if target == "side_values":
        return {"kind": "side_values", "name": matrix.get("side_values")} \
            if matrix and matrix.get("side_values") else None
    if target == "column_groups":
        return {"kind": "column_groups", "values": matrix.get("column_groups")} \
            if matrix and matrix.get("column_groups") else None
    if target == "composition":
        return None
    return None


def _direct_bind(profile: dict, view: dict, options: dict) -> tuple[dict, list[str]]:
    selector = _select(view, options)
    series = _binding_series(view, selector)
    groups = _binding_groups(view, selector)
    paired = _binding_paired(view, selector)
    if paired and paired.get("unit_mismatch"):
        paired = None
    features = _binding_features(view, selector)
    matrix = _binding_matrix(view, selector)
    event = _binding_event(view, selector)
    grid = _binding_grid(view, selector)
    interval = _binding_interval_direct(view)
    bindings = {}
    warnings = []
    for slot in (profile.get("slots") or {}).get("core") or []:
        binding = _bind_slot(slot, profile, view, series=series, groups=groups,
                             paired=paired, features=features, matrix=matrix,
                             event=event, grid=grid, interval=interval,
                             options=options)
        if binding is not None:
            bindings[str(slot["name"])] = binding
            if binding.get("pooled_groups"):
                warnings.append(f"pooled_groups:{slot['name']}")
    if str(profile.get("family") or "") == "category":
        for left, right in (("labels", "values"), ("categories", "values"),
                            ("params", "low"), ("params", "high")):
            if left not in bindings or right not in bindings:
                continue
            a, b = bindings[left], bindings[right]
            if a.get("kind") != "field" or b.get("kind") != "field":
                continue
            if _shape(view, a.get("name")) != _shape(view, b.get("name")):
                bindings.pop(left)
                bindings.pop(right)
                warnings.append(f"shape_mismatch:{left}+{right}")
    if str(profile.get("family") or "") == "line" and "z" not in bindings:
        for left, right in (("x", "y"), ("x", "profile")):
            if left not in bindings or right not in bindings:
                continue
            a, b = bindings[left], bindings[right]
            if a.get("kind") != "field" or b.get("kind") != "field":
                continue
            if _shape(view, a.get("name")) != _shape(view, b.get("name")):
                # x and y must come from the same sampling grid; a mismatched
                # pair is not a line, it is two unrelated arrays.
                bindings.pop(left)
                bindings.pop(right)
                warnings.append(f"shape_mismatch:{left}+{right}")
    return bindings, warnings


def _missing(profile: dict, bindings: dict) -> list[str]:
    return [str(slot["name"]) for slot in (profile.get("slots") or {}).get("core") or []
            if str(slot.get("role") or "") != "option"
            and str(slot["name"]) not in bindings]


def _optional_missing(profile: dict, bindings: dict) -> list[str]:
    return [str(slot["name"]) for slot in (profile.get("slots") or {}).get("optional") or []
            if str(slot.get("role") or "") != "option"
            and str(slot["name"]) not in bindings]


def _targets(profile: dict, view: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for slot in (profile.get("slots") or {}).get("core") or []:
        target = _slot_target(slot, profile, view)
        out.setdefault(target, []).append(str(slot["name"]))
    return out


def _any_missing(targets: dict, bindings: dict, wanted) -> bool:
    return any(name not in bindings
               for target in wanted for name in targets.get(target) or [])


def _apply_profiles(profile, view, bindings, options, transform):
    grid = _binding_grid(view, _select(view, options))
    targets = _targets(profile, view).get("series") or []
    if not grid or not targets or all(name in bindings for name in targets):
        return None
    n = int(options.get("n_profiles") or min(
        int((profile.get("label_capacity") or {}).get("max") or 6), 6))
    n = max(1, n)
    source = f"{view['bundle']}:{grid['value']}"
    params = {
        "source": source,
        "x": f"{view['bundle']}:{grid['x']}",
        "y": f"{view['bundle']}:{grid['y']}",
        "axis": 0,
        "n": n,
    }
    binding = {"kind": "series", "x": grid["x"], "names": "derived",
               "source": source, "derive": {"op": "profiles", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        if name not in new:
            new[name] = binding
    ops = [{"op": "derive", "derive_op": "profiles", "target": ",".join(targets),
            "source": source, "params": params,
            "why": "grid -> 沿时间/空间轴抽剖面"}]
    shape = _field(view, grid["value"]).get("shape") or []
    if shape and int(shape[0]) > n:
        ops.append({"op": "sample", "target": ",".join(targets),
                    "kept": n, "dropped": int(shape[0]) - n,
                    "why": "剖面数超过标签容量，等距抽样"})
    return new, ops, transform["cost"], []


def _apply_groups(profile, view, bindings, options, transform):
    grid = _binding_grid(view, _select(view, options))
    targets = _targets(profile, view).get("groups") or []
    if not grid or not targets or all(name in bindings for name in targets):
        return None
    cap = GROUP_CAP.get(str(profile.get("id") or ""))
    n = int(options.get("n_groups") or cap or min(
        int((profile.get("label_capacity") or {}).get("max") or 6), 6))
    n = max(1, n)
    source = f"{view['bundle']}:{grid['value']}"
    params = {"source": source, "axis": 0, "n": n,
              "labels": f"{view['bundle']}:{grid['y']}"}
    binding = {"kind": "groups", "source": source,
               "derive": {"op": "groups", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        if name not in new:
            new[name] = binding
    ops = [{"op": "derive", "derive_op": "groups", "target": ",".join(targets),
            "source": source, "params": params,
            "why": "grid -> 按时间/空间切片成多组分布"}]
    shape = _field(view, grid["value"]).get("shape") or []
    if shape and int(shape[0]) > n:
        ops.append({"op": "sample", "target": ",".join(targets),
                    "kept": n, "dropped": int(shape[0]) - n,
                    "why": "组数超过标签容量，等距抽样"})
    return new, ops, transform["cost"], []


def _apply_groups_split(profile, view, bindings, options, transform):
    split_at = options.get("split_at")
    if split_at is None:
        return None
    grid = _binding_grid(view, _select(view, options))
    targets = _targets(profile, view).get("groups") or []
    if not grid or not targets or all(name in bindings for name in targets):
        return None
    cap = GROUP_CAP.get(str(profile.get("id") or ""))
    n = int(options.get("n_groups") or cap or min(
        int((profile.get("label_capacity") or {}).get("max") or 6), 6))
    source = f"{view['bundle']}:{grid['value']}"
    params = {"source": source, "axis": 0, "n": max(1, n),
              "x": f"{view['bundle']}:{grid['x']}",
              "y": f"{view['bundle']}:{grid['y']}",
              "split_at": float(split_at),
              "sides": list(options.get("sides") or ["A", "B"]),
              "balanced": bool(options.get("balanced", True))}
    binding = {"kind": "groups", "source": source,
               "derive": {"op": "split_groups", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        if name not in new:
            new[name] = binding
    return new, [{"op": "derive", "derive_op": "split_groups",
                  "target": ",".join(targets), "source": source,
                  "params": params, "why": "grid -> 按分界切成两侧分布"}], \
        transform["cost"], []


def _apply_matrix_groups(profile, view, bindings, options, transform):
    matrix = _binding_matrix(view, _select(view, options))
    targets = _targets(profile, view).get("groups") or []
    if not matrix or not targets or all(name in bindings for name in targets):
        return None
    cap = GROUP_CAP.get(str(profile.get("id") or ""))
    n = int(options.get("n_groups") or cap or min(
        int((profile.get("label_capacity") or {}).get("max") or 6), 6))
    source = f"{view['bundle']}:{matrix['matrix']}"
    params = {"source": source, "axis": 1, "n": max(1, n),
              "labels": f"{view['bundle']}:{matrix['column']}"}
    binding = {"kind": "groups", "source": source,
               "derive": {"op": "groups", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        if name not in new:
            new[name] = binding
    return new, [{"op": "derive", "derive_op": "groups",
                  "target": ",".join(targets), "source": source,
                  "params": params, "why": "matrix -> 按列拆成多组分布"}], \
        transform["cost"], []


_GROUP_LABELS = {
    "center": "中心",
    "surface": "表面",
    "mean": "平均",
    "material": "材料",
    "physical": "物理",
}


def _time_unit(view: dict) -> str:
    for name, meta in (view.get("fields") or {}).items():
        roles = meta.get("roles") or set()
        if "time" in roles or str(name).startswith("t_"):
            return str(meta.get("unit") or "")
    return ""


def _series_group_label(name: str, time_unit: str = "") -> str:
    name = str(name)
    tail = name.split("_", 1)[-1].lower() if "_" in name else name.lower()
    if tail in _GROUP_LABELS:
        return _GROUP_LABELS[tail]
    if tail.isdigit():
        return f"t={tail} {time_unit}".strip()
    return name


def _apply_series_groups(profile, view, bindings, options, transform):
    """Several same-unit series -> one distribution per series."""
    targets = _targets(profile, view).get("groups") or []
    label_targets = _targets(profile, view).get("label") or []
    if not targets or all(name in bindings for name in targets):
        return None
    series = _binding_series_by_text(
        view, _select(view, options), options.get("claim_text") or "")
    if not series:
        return None
    by_unit: dict[str, list[str]] = {}
    for name in series["names"]:
        by_unit.setdefault(_unit(view, name) or "", []).append(name)
    chosen = max(by_unit.values(), key=len)
    if len(chosen) < 2:
        return None
    if any((_field(view, name).get("shape") or [0])[0] < 4
           for name in chosen):
        return None
    cap = max(2, _max_groups(profile))
    if len(chosen) > cap:
        picks = sorted({round(index * (len(chosen) - 1) / max(1, cap - 1))
                        for index in range(cap)})
        chosen = [chosen[index] for index in picks]
    sources = [f"{view['bundle']}:{name}" for name in chosen]
    labels = [_series_group_label(name, _time_unit(view))
              for name in chosen]
    params = {"sources": sources, "groups": labels}
    binding = {"kind": "groups", "source": ", ".join(sources),
               "unit": next(iter(_units(view, chosen)), ""),
               "derive": {"op": "concat", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets + label_targets:
        if name not in new:
            new[name] = binding
    return new, [{"op": "derive", "derive_op": "concat",
                  "target": ",".join(targets + label_targets),
                  "source": ", ".join(sources), "params": params,
                  "why": "同一单位的多条序列 -> 每组一个分布"}], \
        transform["cost"], []


def _apply_paired_groups(profile, view, bindings, options, transform):
    paired = _binding_paired(view, _select(view, options))
    targets = _targets(profile, view).get("groups") or []
    if not paired or not targets or all(name in bindings for name in targets):
        return None
    sources = [f"{view['bundle']}:{paired['a']}", f"{view['bundle']}:{paired['b']}"]
    params = {"sources": sources, "groups": ["before", "after"]}
    binding = {"kind": "groups", "source": ", ".join(sources),
               "derive": {"op": "concat", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        if name not in new:
            new[name] = binding
    return new, [{"op": "derive", "derive_op": "concat",
                  "target": ",".join(targets), "source": ", ".join(sources),
                  "params": params, "why": "paired -> before/after 两组分布"}], \
        transform["cost"], []


def _apply_interval(profile, view, bindings, options, transform):
    groups = _binding_groups(view, _select(view, options))
    targets = _targets(profile, view)
    needed = [name for name in targets
              if name in {"interval_labels", "interval_values",
                          "interval_low", "interval_high"}]
    if not groups or not needed:
        return None
    if all(core_name in bindings
           for target in needed for core_name in targets[target]):
        return None
    source = f"{view['bundle']}:{groups['value']}"
    params = {"source": source, "by": f"{view['bundle']}:{groups['category']}",
              "low_q": float(options.get("low_q", 0.1)),
              "high_q": float(options.get("high_q", 0.9))}
    binding = {"kind": "interval", "source": source,
               "derive": {"op": "interval", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    names = {"interval_labels": "labels", "interval_values": "values",
             "interval_low": "low", "interval_high": "high"}
    for target in needed:
        for core_name in _targets(profile, view)[target]:
            if core_name not in new:
                new[core_name] = {"kind": "interval_derive",
                                  "part": names[target], **binding}
    return new, [{"op": "derive", "derive_op": "interval",
                  "target": ",".join(sorted(names[t] for t in needed)),
                  "source": source, "params": params,
                  "why": "groups -> 每组均值与 10–90% 区间"}], \
        transform["cost"], []


def _apply_grid_matrix(profile, view, bindings, options, transform):
    grid = _binding_grid(view, _select(view, options))
    targets = _targets(profile, view)
    wanted = [target for target in
              ("matrix", "matrix_axis", "encoding", "side_values", "column_groups")
              if target in targets]
    matrix_consumer = "matrix" in targets or bool(targets.get("matrix_axis"))
    if not grid or not matrix_consumer \
            or not _any_missing(targets, bindings, wanted):
        return None
    n_rows = int(options.get("n_rows") or 10)
    n_cols = int(options.get("n_cols") or 8)
    shape = _field(view, grid["value"]).get("shape") or []
    if profile.get("id") in {"annotated_heatmap", "dot_matrix_heatmap", "dotplot_matrix"}:
        # A 2x2 heatmap/dot matrix is four boxes, not a matrix.
        if len(shape) < 2 or min(int(shape[0]), int(shape[1])) < 3:
            return None
        if profile.get("id") == "annotated_heatmap":
            # Annotated text stops fitting past 6x6.
            n_rows = min(n_rows, 6)
            n_cols = min(n_cols, 6)
    params = {
        "source": f"{view['bundle']}:{grid['value']}",
        "x": f"{view['bundle']}:{grid['x']}",
        "y": f"{view['bundle']}:{grid['y']}",
        "n_rows": max(1, n_rows),
        "n_cols": max(1, n_cols),
        "encodings": "encoding" in targets,
        "side": "side_values" in targets,
    }
    groups = options.get("column_groups")
    if isinstance(groups, list) and groups and "column_groups" in targets:
        params["groups"] = [str(item) for item in groups]
    source = params["source"]
    binding = {"kind": "matrix", "source": source,
               "derive": {"op": "matrix_view", "params": params},
               "bundle": view.get("bundle"),
               "rows": "derived", "columns": "derived",
               "matrix": "derived",
               "size": "derived" if params["encodings"] else None,
               "color": "derived" if params["encodings"] else None,
               "side_values": "derived" if params["side"] else None,
               "column_groups": params.get("groups")}
    new = _assign_matrix(profile, view, bindings, binding)
    ops = [{"op": "derive", "derive_op": "matrix_view",
            "target": ",".join(wanted), "source": source, "params": params,
            "why": "grid -> 抽样矩阵并派生行列标签/编码"}]
    shape = _field(view, grid["value"]).get("shape") or []
    if len(shape) >= 2 and (int(shape[0]) > n_rows or int(shape[1]) > n_cols):
        ops.append({"op": "sample", "target": ",".join(wanted),
                    "kept": [min(int(shape[0]), n_rows),
                             min(int(shape[1]), n_cols)],
                    "dropped": [max(0, int(shape[0]) - n_rows),
                                max(0, int(shape[1]) - n_cols)],
                    "why": "矩阵超过打印尺寸，等距抽样"})
    return new, ops, transform["cost"], []


def _apply_matrix_enhanced(profile, view, bindings, options, transform):
    matrix = _binding_matrix(view, _select(view, options))
    targets = _targets(profile, view)
    wanted = [target for target in
              ("matrix", "matrix_axis", "encoding", "side_values", "column_groups")
              if target in targets]
    matrix_consumer = "matrix" in targets or bool(targets.get("matrix_axis"))
    if not matrix or not matrix_consumer \
            or not _any_missing(targets, bindings, wanted):
        return None
    n_rows = int(options.get("n_rows") or 10)
    n_cols = int(options.get("n_cols") or 8)
    shape = _shape(view, matrix["matrix"])
    if profile.get("id") in {"annotated_heatmap", "dot_matrix_heatmap", "dotplot_matrix"}:
        if len(shape) < 2 or min(int(shape[0]), int(shape[1])) < 3:
            return None
        if profile.get("id") == "annotated_heatmap":
            n_rows = min(n_rows, 6)
            n_cols = min(n_cols, 6)
    params = {
        "source": f"{view['bundle']}:{matrix['matrix']}",
        "x": f"{view['bundle']}:{matrix['column']}",
        "y": f"{view['bundle']}:{matrix['row']}",
        "n_rows": max(1, n_rows),
        "n_cols": max(1, n_cols),
        "encodings": "encoding" in targets,
        "side": "side_values" in targets,
    }
    groups = options.get("column_groups")
    if isinstance(groups, list) and groups and "column_groups" in targets:
        params["groups"] = [str(item) for item in groups]
    binding = {"kind": "matrix", "source": params["source"],
               "derive": {"op": "matrix_view", "params": params},
               "bundle": view.get("bundle"),
               "rows": "derived", "columns": "derived", "matrix": "derived",
               "size": "derived" if params["encodings"] else None,
               "color": "derived" if params["encodings"] else None,
               "side_values": "derived" if params["side"] else None,
               "column_groups": params.get("groups")}
    new = _assign_matrix(profile, view, bindings, binding)
    return new, [{"op": "derive", "derive_op": "matrix_view",
                  "target": "matrix", "source": params["source"],
                  "params": params, "why": "matrix -> 抽样并派生侧条/编码"}], \
        transform["cost"], []


def _assign_matrix(profile, view, bindings, binding):
    new = dict(bindings)
    for slot in (profile.get("slots") or {}).get("core") or []:
        name = str(slot["name"])
        if name in new:
            continue
        target = _slot_target(slot, profile, view)
        if target == "matrix":
            new[name] = binding
        elif target == "matrix_axis":
            part = "rows" if name in {"rows", "variables"} else "columns"
            new[name] = {**binding, "kind": "matrix_axis", "part": part}
        elif target == "encoding" and binding.get(name):
            new[name] = {**binding, "kind": "matrix_encoding", "part": name}
        elif target == "side_values" and binding.get("side_values"):
            new[name] = {**binding, "kind": "side_values"}
        elif target == "column_groups" and binding.get("column_groups"):
            new[name] = {"kind": "column_groups",
                         "values": binding.get("column_groups")}
    return new


def _apply_data_bundle(profile, view, bindings, options, transform):
    series = _binding_series(view, _select(view, options))
    targets = _targets(profile, view).get("bundle") or []
    if not series or len(series["names"]) < 2 or not targets \
            or all(name in bindings for name in targets):
        return None
    sources = [f"{view['bundle']}:{name}" for name in series["names"]]
    params = {"sources": sources}
    binding = {"kind": "bundle", "source": ", ".join(sources),
               "derive": {"op": "columns", "params": params},
               "variables": series["names"], "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        new[name] = binding
    return new, [{"op": "derive", "derive_op": "columns",
                  "target": ",".join(targets), "source": ", ".join(sources),
                  "params": params, "why": "同长序列 -> 变量字典（散点矩阵）"}], \
        transform["cost"], []


def _apply_correlation(profile, view, bindings, options, transform):
    series = _binding_series(view, _select(view, options))
    targets = _targets(profile, view)
    if not series or len(series["names"]) < 2 or "matrix" not in targets \
            or not _any_missing(targets, bindings, ["matrix", "matrix_axis"]):
        return None
    if profile.get("id") in {"annotated_heatmap", "dot_matrix_heatmap",
                             "dotplot_matrix", "correlation_matrix"} and len(series["names"]) < 3:
        return None
    sources = [f"{view['bundle']}:{name}" for name in series["names"]]
    params = {"sources": sources}
    binding = {"kind": "matrix", "source": ", ".join(sources),
               "derive": {"op": "correlation", "params": params},
               "bundle": view.get("bundle"),
               "rows": "derived", "columns": "derived",
               "matrix": "derived", "variables": series["names"]}
    new = _assign_matrix(profile, view, bindings, binding)
    for slot in (profile.get("slots") or {}).get("core") or []:
        name = str(slot["name"])
        if name in new:
            continue
        if _slot_target(slot, profile, view) == "matrix_axis" and name == "variables":
            new[name] = {"kind": "matrix_axis", "axis": "row",
                         "names": series["names"]}
    return new, [{"op": "derive", "derive_op": "correlation",
                  "target": "matrix", "source": ", ".join(sources),
                  "params": params, "why": "同长序列 -> 相关矩阵"}], \
        transform["cost"], []


def _slot_by_name(profile: dict, name: str) -> dict:
    for slot in (profile.get("slots") or {}).get("core") or []:
        if str(slot.get("name")) == name:
            return slot
    return {}


def _matrix_view_binding(view: dict, *, grid=None, matrix=None,
                         n_rows: int = 6, n_cols: int = 6) -> dict | None:
    if grid:
        source = f"{view['bundle']}:{grid['value']}"
        params = {
            "source": source,
            "x": f"{view['bundle']}:{grid['x']}",
            "y": f"{view['bundle']}:{grid['y']}",
            "x_unit": grid.get("x_unit") or "",
            "y_unit": grid.get("y_unit") or "",
            "unit": grid.get("unit") or "",
            "n_rows": max(1, n_rows),
            "n_cols": max(1, n_cols),
        }
    elif matrix:
        source = f"{view['bundle']}:{matrix['matrix']}"
        params = {
            "source": source,
            "x": f"{view['bundle']}:{matrix['column']}",
            "y": f"{view['bundle']}:{matrix['row']}",
            "x_unit": _unit(view, matrix.get("column")),
            "y_unit": _unit(view, matrix.get("row")),
            "unit": matrix.get("unit") or "",
            "n_rows": max(1, n_rows),
            "n_cols": max(1, n_cols),
        }
    else:
        return None
    binding = {
        "kind": "matrix", "source": source,
        "derive": {"op": "matrix_view", "params": params},
        "bundle": view.get("bundle"),
        "rows": "derived", "columns": "derived", "matrix": "derived",
    }
    if matrix:
        binding.update({"row": matrix.get("row"),
                        "column": matrix.get("column"),
                        "matrix_field": matrix.get("matrix")})
    return binding


def _group_matrix_binding(view: dict, matrix_binding: dict | None):
    if not matrix_binding:
        return None
    params = (matrix_binding.get("derive") or {}).get("params") or {}
    source = str(params.get("source") or "")
    if ":" not in source:
        return None
    bundle, field_name = source.split(":", 1)
    matrix_meta = _field(view, field_name)
    meta = _field(view, "groups")
    if not meta or tuple(meta.get("shape") or []) != tuple(matrix_meta.get("shape") or []):
        return None
    return {"kind": "field", "name": "groups", "bundle": bundle,
            "unit": meta.get("unit") or ""}


def _apply_bars3d(profile, view, bindings, options, transform):
    """Matrix-like field3d: two discrete axes + cell values (+ groups)."""
    grid = _binding_grid(view, _select(view, options))
    matrix = _binding_matrix(view, _select(view, options))
    targets = _targets(profile, view)
    axis_targets = targets.get("matrix_axis_slot") or []
    matrix_targets = targets.get("matrix") or []
    group_targets = targets.get("group_matrix") or []
    if not axis_targets or not matrix_targets:
        return None
    if all(name in bindings
           for name in axis_targets + matrix_targets + group_targets):
        return None
    n_rows = int(options.get("n_rows") or 6)
    n_cols = int(options.get("n_cols") or 6)
    binding = _matrix_view_binding(view, grid=grid, matrix=matrix,
                                   n_rows=n_rows, n_cols=n_cols)
    if binding is None:
        return None
    new = dict(bindings)
    for name in matrix_targets:
        new[name] = binding
    for index, name in enumerate(axis_targets):
        slot = _slot_by_name(profile, name)
        axis = str(slot.get("axis") or ("x" if index == 0 else "y")).lower()
        part = "columns" if axis in {"x", "column", "columns"} else "rows"
        new[name] = {**binding, "kind": "matrix_axis", "part": part}
    if group_targets:
        groups = _group_matrix_binding(view, binding)
        if groups is None:
            return None
        for name in group_targets:
            new[name] = groups
    wanted = ",".join(axis_targets + matrix_targets + group_targets)
    ops = [{"op": "derive", "derive_op": "matrix_view", "target": wanted,
            "source": binding["source"],
            "params": binding["derive"]["params"],
            "why": "grid/matrix -> 3D 柱体的行、列与单元格值"}]
    shape = []
    if grid:
        shape = _field(view, grid["value"]).get("shape") or []
    elif matrix:
        shape = _field(view, matrix["matrix"]).get("shape") or []
    if profile.get("id") == "bar3d_matrix":
        # Four huge 3D blocks read worse than a table; require a real matrix.
        if len(shape) < 2 or min(int(shape[0]), int(shape[1])) < 3:
            return None
    if len(shape) >= 2 and (int(shape[0]) > n_rows or int(shape[1]) > n_cols):
        ops.append({"op": "sample", "target": wanted,
                    "kept": [min(int(shape[0]), n_rows),
                             min(int(shape[1]), n_cols)],
                    "dropped": [max(0, int(shape[0]) - n_rows),
                                max(0, int(shape[1]) - n_cols)],
                    "why": "3D 柱体超过打印尺寸，等距抽样"})
    return new, ops, transform["cost"], []


def _apply_points(profile, view, bindings, options, transform):
    """Grid values -> (position, value) points for a 2D KDE contour."""
    grid = _binding_grid(view, _select(view, options))
    targets = _targets(profile, view).get("points") or []
    if not grid or not targets or all(name in bindings for name in targets):
        return None
    source = f"{view['bundle']}:{grid['value']}"
    params = {"source": source,
              "x": f"{view['bundle']}:{grid['x']}",
              "x_unit": grid.get("x_unit") or "",
              "unit": grid.get("unit") or "",
              "n": int(options.get("n_points") or 2000)}
    binding = {"kind": "bundle", "source": source,
               "derive": {"op": "points", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        new[name] = binding
    return new, [{"op": "derive", "derive_op": "points",
                  "target": ",".join(targets), "source": source,
                  "params": params,
                  "why": "grid -> (位置, 值) 散点，供二维 KDE 使用"}], \
        transform["cost"], []


def _apply_front(profile, view, bindings, options, transform):
    """Field + threshold front: derive the iso-value boundary from the grid."""
    grid = _binding_grid(view, _select(view, options))
    targets = _targets(profile, view).get("boundary") or []
    if not grid or not targets or all(name in bindings for name in targets):
        return None
    literals = options.get("literals") or {}
    level = options.get("level", literals.get("level"))
    if level is None:
        return None
    source = f"{view['bundle']}:{grid['value']}"
    params = {"source": source,
              "x": f"{view['bundle']}:{grid['x']}",
              "y": f"{view['bundle']}:{grid['y']}",
              "x_unit": grid.get("x_unit") or "",
              "y_unit": grid.get("y_unit") or "",
              "unit": grid.get("unit") or "",
              "level": float(level)}
    binding = {"kind": "bundle", "source": source,
               "derive": {"op": "front", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        new[name] = binding
    return new, [{"op": "derive", "derive_op": "front",
                  "target": ",".join(targets), "source": source,
                  "params": params,
                  "why": "grid + level -> 阈值前沿/掩膜边界"}], \
        transform["cost"], []


def _apply_circular_groups(profile, view, bindings, options, transform):
    """Several flat group tables -> one grouped circular binding."""
    targets = _targets(profile, view).get("groups") or []
    if not targets or all(name in bindings for name in targets):
        return None
    structures = _group_structures(view)
    if len(structures) < 2:
        return None
    names = options.get("group_labels")
    if not isinstance(names, list) or len(names) < len(structures):
        names = [str(item.get("label") or f"组{i + 1}")
                 for i, item in enumerate(structures)]
    sources, labels, group_names = [], [], []
    for index, structure in enumerate(structures):
        sources.append(f"{view['bundle']}:{structure['value']}")
        labels.append(f"{view['bundle']}:{structure['category']}")
        group_names.append(str(names[index]))
    params = {"sources": sources, "label_sources": labels,
              "groups": group_names}
    if options.get("label_max"):
        params["label_max"] = int(options["label_max"])
    binding = {"kind": "bundle", "source": ", ".join(sources),
               "derive": {"op": "concat", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        new[name] = binding
    return new, [{"op": "derive", "derive_op": "concat",
                  "target": ",".join(targets), "source": ", ".join(sources),
                  "params": params,
                  "why": "多组类别 -> 同一环形图的分组条"}], \
        transform["cost"], []


def _apply_group_panels(profile, view, bindings, options, transform):
    targets = _targets(profile, view).get("panels") or []
    structures = _group_structures(view)
    if not targets or len(structures) < 2             or all(name in bindings for name in targets):
        return None
    sources, labels, names = [], [], []
    for index, structure in enumerate(structures):
        sources.append(f"{view['bundle']}:{structure['value']}")
        labels.append(f"{view['bundle']}:{structure['category']}")
        names.append(str(structure.get("label") or structure["value"]))
    params = {"sources": sources, "labels": labels, "panels": names}
    binding = {"kind": "bundle", "source": ", ".join(sources),
               "derive": {"op": "panels", "params": params},
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        new[name] = binding
    return new, [{"op": "derive", "derive_op": "panels",
                  "target": ",".join(targets), "source": ", ".join(sources),
                  "params": params, "why": "多组指标 -> 小多图面板"}],         transform["cost"], []


_DUAL_ALIASES = {
    "center": {"中心"},
    "surface": {"表面"},
    "mean": {"平均"},
    "cm": {"半径", "r"},
    "material": {"材料"},
    "physical": {"物理"},
}


def _dual_tokens(name: str) -> set[str]:
    name = str(name)
    tokens = {name.lower()}
    if "_" in name:
        tail = name.rsplit("_", 1)[-1].lower()
        if tail:
            tokens.add(tail)
    for token in list(tokens):
        tokens |= _DUAL_ALIASES.get(token, set())
    return tokens


def _pick_dual_names(names, text: str, limit: int = 2) -> list[str]:
    """Keep at most ``limit`` series, preferring the ones the claim names."""
    names = [str(name) for name in names]
    text = str(text or "").lower()
    mentioned = [name for name in names
                 if any(token and token in text
                        for token in _dual_tokens(name))]
    if mentioned:
        return mentioned[:limit]
    # Without a named series, one latest layer per side is enough for a
    # dual axis; drawing a whole profile family makes a picket fence.
    return names[-1:]


def _apply_dual_series(profile, view, bindings, options, transform):
    targets = _targets(profile, view).get("series") or []
    if not targets or all(name in bindings for name in targets):
        return None
    text = str(options.get("claim_text") or "")
    groups: dict[str, list[dict]] = {}
    for structure in view.get("structures") or []:
        if str(structure.get("kind") or "") != "series":
            continue
        names = [str(name) for name in structure.get("series") or []]
        x = str(structure.get("x") or "")
        if not (names and x):
            continue
        units = _units(view, names)
        if len(units) >= 2:
            by_unit: dict[str, list[str]] = {}
            for name in names:
                u = _unit(view, name)
                if u:
                    by_unit.setdefault(u, []).append(name)
            for unit_names in by_unit.values():
                if _same_shape(view, unit_names + [x]):
                    groups.setdefault(x, []).append({"x": x, "names": unit_names})
        else:
            groups.setdefault(x, []).append({"x": x, "names": names})
    pairs = []
    for x, structures in groups.items():
        meta = _field(view, x)
        dtype = str(meta.get("dtype") or "")
        if dtype and not any(token in dtype for token in ("float", "int")):
            continue
        for i in range(len(structures)):
            for j in range(i + 1, len(structures)):
                first, second = structures[i], structures[j]
                if len(_units(view, first["names"] + second["names"])) <= 1:
                    continue
                bars = _pick_dual_names(first["names"], text, 2)
                lines = _pick_dual_names(second["names"], text, 2)
                if not bars or not lines:
                    continue
                if len(_units(view, bars + lines)) <= 1:
                    continue
                mention = sum(1 for name in bars + lines
                              if any(token and token in text.lower()
                                     for token in _dual_tokens(name)))
                pairs.append((mention, x, first, second, bars, lines))
    if not pairs:
        return None
    _, x, first, second, bars, lines = max(
        pairs, key=lambda item: (item[0], -len(item[4]) - len(item[5])))
    max_bands = int((profile.get("label_capacity") or {}).get("max") or 12)
    n_bands = max(3, min(int(options.get("n_bands") or 8), max_bands))
    params = {
        "by": f"{view['bundle']}:{x}",
        "n_bands": n_bands,
        "series": {
            "bars": [f"{view['bundle']}:{name}" for name in bars],
            "lines": [f"{view['bundle']}:{name}" for name in lines],
        },
    }
    binding = {"kind": "dual_series", "x": x, "x_unit": _unit(view, x),
               "bars": bars, "lines": lines,
               "source": f"{view['bundle']}:{x}",
               "derive": {"op": "dual_bands", "params": params},
               "bars_unit": next(iter(_units(view, bars)), ""),
               "lines_unit": next(iter(_units(view, lines)), ""),
               "bundle": view.get("bundle")}
    new = dict(bindings)
    for name in targets:
        new[name] = binding
    core_names = {str(s.get("name") or "") for s in (profile.get("slots") or {}).get("core") or []}
    if "x" in core_names and "x" not in new:
        new["x"] = {"kind": "field", "name": x, "unit": _unit(view, x)}
    ops = [{"op": "derive", "derive_op": "dual_bands",
            "target": ",".join(targets),
            "source": f"{view['bundle']}:{x}", "params": params,
            "why": "长序列按 x 分窗取均值，柱读左轴、线读右轴"}]
    shape = _field(view, x).get("shape") or []
    if shape and int(shape[0]) > n_bands:
        ops.append({"op": "sample", "target": ",".join(targets),
                    "kept": n_bands, "dropped": int(shape[0]) - n_bands,
                    "why": "双轴类别数超过标签容量，等距分窗"})
    return new, ops, transform["cost"], []


def _apply_literal(profile, view, bindings, options, transform):
    literals = options.get("literals") or {}
    if not isinstance(literals, dict):
        return None
    new = dict(bindings)
    ops = []
    for slot in (profile.get("slots") or {}).get("core") or []:
        name = str(slot["name"])
        if name in new or _slot_target(slot, profile, view) != "scalar":
            continue
        value = literals.get(name)
        if value is None and name in {"reference", "level", "threshold", "baseline"}:
            value = literals.get("level")
        if value is None:
            continue
        new[name] = {"kind": "literal", "value": value}
        ops.append({"op": "literal", "slot": name, "value": value,
                    "why": "标量来自 claim/option，不是数据派生"})
    if not ops:
        return None
    return new, ops, transform["cost"], []


APPLIERS = {
    "grid_to_profiles": _apply_profiles,
    "grid_to_groups": _apply_groups,
    "grid_to_groups_split": _apply_groups_split,
    "matrix_to_groups": _apply_matrix_groups,
    "paired_to_groups": _apply_paired_groups,
    "series_to_groups": _apply_series_groups,
    "groups_to_interval": _apply_interval,
    "grid_to_matrix": _apply_grid_matrix,
    "matrix_enhanced": _apply_matrix_enhanced,
    "series_to_correlation": _apply_correlation,
    "series_to_data_bundle": _apply_data_bundle,
    "grid_to_bars3d": _apply_bars3d,
    "matrix_to_bars3d": _apply_bars3d,
    "grid_to_points": _apply_points,
    "grid_to_front": _apply_front,
    "groups_to_circular_groups": _apply_circular_groups,
    "groups_to_panels": _apply_group_panels,
    "dual_series_to_dual_axis": _apply_dual_series,
    "literal_scalar": _apply_literal,
}


def _requirements_ok(transform: dict, profile: dict, view: dict,
                     missing: list[str], options: dict) -> bool:
    for requirement in transform.get("requires") or []:
        if requirement.startswith("structure:"):
            kind = requirement.split(":", 1)[1]
            if not _pick_structure(view, kind, _select(view, options)):
                return False
        elif requirement.startswith("slot:"):
            # Slot requirements are documentation for the grammar; the
            # applier itself decides whether it can fill any missing slot.
            continue
        elif requirement.startswith("option:"):
            key = requirement.split(":", 1)[1]
            literals = options.get("literals")
            if key == "literal":
                if not isinstance(literals, dict):
                    return False
            elif options.get(key) is None and not (
                    isinstance(literals, dict) and literals.get(key) is not None):
                return False
    return True


def missing_slots(profile: dict, missing: list[str]) -> list[dict]:
    return [slot for slot in (profile.get("slots") or {}).get("core") or []
            if str(slot.get("name")) in set(missing)]


def _plan_with(profile, view, base, missing, transforms, options):
    bindings = dict(base)
    ops = []
    reasons = []
    warnings = []
    cost = 0
    for transform in transforms:
        if not _requirements_ok(transform, profile, view, missing, options):
            return None
        applier = APPLIERS.get(str(transform.get("id") or ""))
        if applier is None:
            return None
        result = applier(profile, view, bindings, options, transform)
        if result is None:
            return None
        bindings, new_ops, step_cost, new_warnings = result
        ops.extend(new_ops)
        cost += int(step_cost)
        reasons.append("transform:" + str(transform.get("id")))
        warnings.extend(new_warnings)
        missing = _missing(profile, bindings)
    if missing:
        return None
    return bindings, ops, cost, reasons, warnings


def plan(profile: dict, view: dict, options: dict | None = None,
         grammar: dict | None = None, allow_p4: bool = False) -> dict:
    """Return one deterministic plan for a template and a data view."""
    options = dict(options or {})
    family = str(profile.get("family") or "")
    synthesis = profile.get("synthesis") or {}
    p4_eligible = bool(allow_p4 and synthesis.get("p4_eligible"))
    base = {
        "atlas": profile.get("atlas"),
        "bundle": view.get("bundle"),
        "family": family,
        "shape_kind": profile.get("shape_kind"),
        "eligible": bool(synthesis.get("eligible")) or p4_eligible,
        "bindings": {},
        "missing": [],
        "drop": [],
        "ops": [],
        "cost": 0,
        "mode": "blocked",
        "reasons": [],
        "warnings": list(view.get("warnings") or []),
    }
    if not base["eligible"]:
        fallback = _fallback_plan(profile, view, options) \
            or _needs_model_plan(profile, view, options)
        if fallback is not None:
            return fallback
        atlas = str(profile.get("atlas") or "")
        blocked = NEEDS_MODEL_BLOCKED.get(atlas)
        if blocked:
            base["reasons"] = ["needs_model:" + blocked]
        elif atlas in NEEDS_MODEL_FALLBACKS:
            base["reasons"] = [
                "needs_model:fallback_not_applicable"
                if not _needs_model_allowed(atlas, options)
                else "needs_model:fallback_source_missing"]
        else:
            base["reasons"] = ["profile:" + str(
                synthesis.get("reason") or "not_eligible")]
        return base
    grammar = grammar or {}
    family_grammar = (grammar.get("families") or {}).get(family) or {}
    transforms = [item for item in family_grammar.get("transforms") or []
                  if isinstance(item, dict)]
    allowed = SEMANTIC_TRANSFORMS.get(str(profile.get("id") or ""))
    if allowed:
        transforms = [item for item in transforms
                      if str(item.get("id")) in allowed]
    bindings, warnings = _direct_bind(profile, view, options)
    base["bindings"] = bindings
    base["warnings"].extend(warnings)
    if profile.get("id") in {"regression_scatter", "density_scatter"}:
        xb = bindings.get("x") if isinstance(bindings.get("x"), dict) else {}
        yb = bindings.get("y") if isinstance(bindings.get("y"), dict) else {}
        if xb.get("name") and xb.get("name") == yb.get("name"):
            base["missing"] = ["y"]
            base["reasons"] = ["blocked:xy_same_field"]
            return base
    missing = _missing(profile, bindings)
    optional_missing = _optional_missing(profile, bindings)
    if not missing:
        base["mode"] = "degrade" if optional_missing else "bind"
        base["drop"] = optional_missing
        base["cost"] = 1 if optional_missing else 0
        if optional_missing:
            base["ops"] = [{"op": "drop_optional", "slots": optional_missing,
                            "why": "可选槽位缺失，不影响核心语义"}]
            base["reasons"] = ["drop_optional"]
        else:
            base["reasons"] = ["direct"]
        return base

    candidates = []
    for depth in (1, 2):
        for index, combo in enumerate(itertools.combinations(transforms, depth)):
            result = _plan_with(profile, view, bindings, missing, combo, options)
            if result is None:
                continue
            new_bindings, ops, cost, reasons, new_warnings = result
            candidates.append({
                "bindings": new_bindings, "ops": ops, "cost": cost,
                "reasons": reasons, "warnings": new_warnings,
                "order": (cost, len(ops), index),
            })
    if not candidates:
        base["missing"] = missing
        base["reasons"] = ["blocked:missing_core:" + ",".join(missing)]
        return base
    best = min(candidates, key=lambda item: item["order"])
    base.update({
        "mode": "synthesize",
        "bindings": best["bindings"],
        "ops": best["ops"],
        "cost": best["cost"],
        "missing": [],
        "drop": [],
        "reasons": best["reasons"],
        "warnings": base["warnings"] + best["warnings"],
    })
    return base


def plan_candidates(profiles: dict, view: dict, options: dict | None = None,
                    grammar: dict | None = None, family: str | None = None,
                    allow_p4: bool = False) -> list[dict]:
    """Plan every eligible profile; return non-blocked plans by cost then atlas."""
    out = []
    for atlas, profile in sorted((profiles or {}).items()):
        if family and profile.get("family") != family:
            continue
        result = plan(profile, view, options, grammar, allow_p4=allow_p4)
        if result["mode"] != "blocked":
            out.append(result)
    return sorted(out, key=lambda item: (item["cost"], str(item["atlas"])))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--manifest", default=str(MANIFEST_REL))
    ap.add_argument("--figure")
    ap.add_argument("--family")
    ap.add_argument("--options", help="JSON options for the planner")
    ap.add_argument("--p4", action="store_true", help="allow field3d/circular P4 templates")
    args = ap.parse_args(argv)
    root = Path(args.root)
    manifest = _load(root / args.manifest) or {}
    profiles = load_profiles(root)
    grammar = load_grammar(root)
    options = json.loads(args.options) if args.options else {}
    figures = manifest.get("figures") or {}
    selected = [args.figure] if args.figure else sorted(figures)
    out = {}
    for figure_id in selected:
        entry = figures.get(figure_id)
        if not isinstance(entry, dict):
            continue
        view = build_view(entry)
        plans = plan_candidates(profiles, view, options, grammar, args.family,
                                allow_p4=args.p4)
        out[figure_id] = plans
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
