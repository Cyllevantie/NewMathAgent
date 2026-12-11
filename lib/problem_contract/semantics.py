"""Check declared coordinate, time and entity semantics against actual outputs."""
from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np

from lib.visualization.provenance import _unit, read_reference

from .common import issue, read_json
from .expr import evaluate
from .tables import _cell_text, read_table
from .time_grid import check_time_grid

RESULT_STAGES = {"code", "audit", "robustness", "write", "format", "cross", "verify", "all"}
FIGURE_STAGES = {"drawio", "figreview", "write", "format", "cross", "verify", "all"}


def _number(value, label, *, text=False):
    if isinstance(value, (bool, np.bool_)) or (not text and not isinstance(value, (int, float, np.number))):
        raise ValueError(f"{label} 必须是有限数值，不能是 bool/空值")
    try:
        value = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"{label} 必须是有限数值") from exc
    if not math.isfinite(value):
        raise ValueError(f"{label} 必须是有限数值")
    return value


def _array(value, label, *, text=False):
    try:
        raw = np.asarray(value, dtype=object)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{label} 形状不规则") from exc
    if raw.size == 0 or raw.ndim > 2:
        raise ValueError(f"{label} 必须是非空标量/一维/二维数组")
    return np.array([_number(item, label, text=text) for item in raw.flat]).reshape(raw.shape)


def _tolerance(spec):
    value = _number(spec.get("tolerance", 1e-8), "tolerance")
    if value < 0:
        raise ValueError("tolerance 必须非负")
    return value


def _header_unit(header: object) -> str | None:
    text = str(header or "").strip()
    if not text:
        return None
    for pattern in (
        r"^.+?\(\s*([^()]+?)\s*\)\s*$",
        r"^.+?\[\s*([^\[\]]+?)\s*\]\s*$",
        r"^.+?\s+/\s+([^/]+(?:/[^/]+)?)\s*$",
    ):
        m = re.match(pattern, text)
        if m:
            cand = m.group(1).strip()
            if cand and not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", cand):
                return _unit(cand)
    return None


def _table_sidecar_unit(path: Path, header: object, col: int) -> str | None:
    sidecar = path.with_name(path.name + ".units.json")
    if not sidecar.is_file():
        return None
    try:
        mapping = read_json(sidecar.parent, sidecar.name)
    except Exception:
        return None
    if not isinstance(mapping, dict):
        return None
    hkey = str(header or "").strip()
    for key in (hkey, str(col)):
        if key and key in mapping and mapping[key] is not None:
            return _unit(mapping[key])
    return None


def _reference(root, ref):
    """Read without dropping empty cells or reshaping a declared array."""
    if not isinstance(ref, dict):
        raise ValueError("引用必须是 {artifact,pointer[,field|column]} 或 {bundle,field}")
    rel = ref.get("artifact")
    if rel and Path(str(rel)).suffix.lower() in {".csv", ".xlsx"}:
        path = (root / rel).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("artifact 跑出工作区")
        table = read_table(root, rel, ref)
        col = ref.get("column")
        if type(col) is not int or col < 1:
            raise ValueError("表引用需要正整数 column（1-based）")
        header = table["headers"][col - 1] if len(table["headers"]) >= col else ""
        unit = _table_sidecar_unit(path, header, col) or _header_unit(header)
        value = [row[col - 1] if len(row) >= col else None for row in table["data"]]
        return value, unit
    value, unit = read_reference(root, ref)
    if rel and Path(str(rel)).suffix.lower() == ".json":
        if "field" in ref:
            if not isinstance(value, list):
                raise ValueError("JSON field 需要对象行列表")
            value = [row.get(ref["field"]) if isinstance(row, dict) else None for row in value]
        if "column" in ref:
            col = ref["column"]
            if type(col) is not int or col < 1 or not isinstance(value, list):
                raise ValueError("JSON column 需要二维列表与正整数列号")
            value = [row[col - 1] if isinstance(row, (list, tuple)) and len(row) >= col else None
                     for row in value]
    return value, unit


def _read_array(root, ref, label):
    value, unit = _reference(root, ref)
    is_csv = isinstance(ref, dict) and str(ref.get("artifact") or "").lower().endswith(".csv")
    return _array(value, label, text=is_csv), unit


def _finding(tag, target, exc, *, unverified=False):
    result = issue(tag, target, str(exc), "修契约声明、来源或实际导出数据；不能只改显示标签")
    if unverified:
        result["status"] = "UNVERIFIED"
    return result


def _broadcast(value, shape, mode, label):
    if value.shape == ():
        return np.full(shape, value.item())
    if value.shape == shape:
        return value
    if len(shape) == 2 and value.ndim == 1:
        if mode == "rows" and value.shape[0] == shape[0]:
            return np.broadcast_to(value[:, None], shape)
        if mode == "columns" and value.shape[0] == shape[1]:
            return np.broadcast_to(value[None, :], shape)
    raise ValueError(f"{label} 形状 {value.shape} 与输出 {shape} 不符；二维广播须明确 rows/columns")


def check_transform(root, transform):
    """Recompute scalar expressions point by point; return the stored output and unit."""
    if not isinstance(transform, dict):
        raise ValueError("transform 必须是对象")
    expression, inputs = transform.get("expression"), transform.get("inputs")
    if not isinstance(expression, str) or not expression.strip() or not isinstance(inputs, dict) or not inputs:
        raise ValueError("transform 需要 expression 与非空 inputs")
    if not isinstance(transform.get("unit"), str) or not transform["unit"].strip():
        raise ValueError("transform 需要非空 unit（无量纲写 1）")
    actual, unit = _read_array(root, transform.get("output"), "transform.output")
    if unit is None:
        raise LookupError("transform.output 来源未独立登记单位，无法认证单位")
    if _unit(unit) != _unit(transform["unit"]):
        raise ValueError(f"transform.unit={transform['unit']!r} 与输出来源单位 {unit!r} 不一致")
    variables = {}
    for name, ref in inputs.items():
        if not isinstance(name, str) or not name.isidentifier():
            raise ValueError("transform.inputs 的名称须为有效变量名")
        value, stored_unit = _read_array(root, ref, f"inputs.{name}")
        if "unit" in ref and (stored_unit is None or _unit(stored_unit) != _unit(ref["unit"])):
            raise ValueError(f"inputs.{name}.unit 与独立来源单位不符或未登记")
        mode = ref.get("broadcast")
        if mode is not None and mode not in {"rows", "columns"}:
            raise ValueError("broadcast 只支持 rows/columns")
        variables[name] = _broadcast(value, actual.shape, mode, name)
    expected = np.empty_like(actual)
    for index in np.ndindex(actual.shape):
        env = {name: value[index].item() for name, value in variables.items()}
        expected[index] = _number(evaluate(expression, env), "transform.expression 输出")
    if not np.allclose(actual, expected, rtol=0, atol=_tolerance(transform)):
        raise ValueError("transform.output 与逐点表达式结果不一致")
    return actual, unit


def check_coordinate_transform(root, entry):
    output, unit = check_transform(root, entry["transform"])
    if "coordinate_values" in entry:
        actual, actual_unit = _read_array(root, entry["coordinate_values"], "实际坐标值")
        if actual_unit is not None and _unit(actual_unit) != _unit(unit):
            raise ValueError("coordinate_values 与 transform.output 的单位不一致")
    else:
        table = read_table(root, entry["artifact"], entry)
        span = entry.get("coordinate_columns")
        start, end = ((span.get("start"), span.get("end")) if isinstance(span, dict)
                      else span if isinstance(span, (list, tuple)) and len(span) == 2 else (None, None))
        if not all(type(item) is int and item >= 1 for item in (start, end)) or end < start or end > len(table["headers"]):
            raise ValueError("transform 需要实际 coordinate_values 或有效 coordinate_columns")
        actual = np.array([_number(value, "实际坐标表头", text=True)
                           for value in table["headers"][start - 1:end]])
    if _unit(entry.get("unit")) != _unit(unit):
        raise ValueError("坐标条目 unit 与 transform.output 独立来源单位不一致")
    if actual.shape != output.shape or not np.allclose(actual, output, rtol=0, atol=_tolerance(entry["transform"])):
        raise ValueError("transform.output 与实际坐标值/形状不一致")


def _column(table, column):
    if type(column) is not int or column < 1:
        raise ValueError("axis_column 必须是正整数（1-based）")
    return np.array([_number(row[column - 1] if len(row) >= column else None,
                             f"时间轴第 {index} 行", text=True)
                     for index, row in enumerate(table["data"], 1)])


def _bounds(root, value, count, label):
    values = (_read_array(root, value, label)[0]
              if isinstance(value, dict) else _array(value, label))
    if values.shape == ():
        return np.full(count, values.item())
    if values.shape != (count,):
        raise ValueError(f"{label} 必须是标量或逐时刻一维数组，长度为 {count}")
    return values


def check_domain(root, entry):
    spec = entry.get("domain_by_time")
    if not isinstance(spec, dict) or spec.get("inside") != "required" or spec.get("outside") != "blank":
        raise ValueError("domain_by_time 需要对象及 inside=required/outside=blank")
    table = read_table(root, entry["artifact"], entry)
    times = _column(table, entry.get("axis_column", 1))
    declared_times, _ = _read_array(root, spec.get("time"), "domain_by_time.time")
    tol = _tolerance(spec)
    if times.size == 0 or declared_times.shape != times.shape or not np.allclose(times, declared_times, rtol=0, atol=tol):
        raise ValueError("domain_by_time.time 与表的真实行时间不逐点对应")
    if np.any(np.diff(times) <= 0):
        raise ValueError("domain_by_time 的时间轴必须严格递增且不重复")
    span = entry.get("coordinate_columns")
    start, end = ((span.get("start"), span.get("end")) if isinstance(span, dict)
                  else span if isinstance(span, (list, tuple)) and len(span) == 2 else (None, None))
    if not all(type(item) is int and item >= 1 for item in (start, end)) or end < start or end > len(table["headers"]):
        raise ValueError("domain_by_time 需要有效 coordinate_columns，不能包括未声明列")
    headers = table["headers"][start - 1:end]
    if entry.get("surface_header") in headers:
        raise ValueError("surface_header 列须独立于 coordinate_columns")
    if "coordinates" in spec:
        coords, _ = _read_array(root, spec["coordinates"], "domain_by_time.coordinates")
    else:
        coords = np.array([_number(value, "坐标表头", text=True) for value in headers])
    coords = _broadcast(coords, (len(times), end - start + 1),
                        "columns" if coords.ndim == 1 else None, "domain coordinates")
    bounds = spec.get("bounds")
    if not isinstance(bounds, dict) or not {"min", "max"}.issubset(bounds):
        raise ValueError("domain_by_time.bounds 需要 min/max")
    lower, upper = (_bounds(root, bounds[key], len(times), f"bounds.{key}") for key in ("min", "max"))
    if np.any(lower > upper):
        raise ValueError("domain_by_time.bounds 的 min 不能大于 max")
    for row_index, (time, row) in enumerate(zip(times, table["data"])):
        for col_index in range(start, end + 1):
            value = row[col_index - 1] if len(row) >= col_index else None
            blank = value is None or value == ""
            x = coords[row_index, col_index - start]
            inside = lower[row_index] - tol <= x <= upper[row_index] + tol
            if inside:
                if blank:
                    raise ValueError(f"t={time:g} 的域内第 {col_index} 列缺数值")
                _number(value, f"t={time:g} 的域内第 {col_index} 列", text=True)
            elif not blank:
                raise ValueError(f"t={time:g} 的域外第 {col_index} 列必须留空")


def _panel(root, contract, entry):
    data = read_json(root, contract.get("figure_map", "reports/figure_map.json"))
    if not isinstance(data, dict):
        raise ValueError("figure_map 根节点必须是对象")
    for key in ("figures", "standalone_figures"):
        figures = data.get(key) or []
        for figure in figures.values() if isinstance(figures, dict) else figures:
            if not isinstance(figure, dict) or figure.get("figure_id") != entry.get("figure_id"):
                continue
            for panel in figure.get("panels") or []:
                if isinstance(panel, dict) and panel.get("panel_id") == entry.get("panel_id"):
                    return figure, panel
    raise ValueError("figure_map 找不到声明的面板")


def _bound_x(root, figure, panel, entry):
    mapping = panel.get("field_map")
    if not isinstance(mapping, dict):
        raise ValueError("面板 field_map 必须是对象")
    actual = mapping.get("x")
    if not isinstance(actual, str) or actual != entry.get("x_field"):
        raise ValueError("面板实际 x 绑定与 x_field 不符，不能只改轴标题")
    bundle = panel.get("bundle") or figure.get("bundle")
    if not bundle:
        absorbed = figure.get("absorbed_bundles") or []
        bundle = absorbed[0] if len(absorbed) == 1 else None
    if not isinstance(bundle, str) or not bundle:
        raise LookupError("面板没有可唯一定位的 bundle，x 来源尚未验证")
    return _read_array(root, {"bundle": bundle, "field": actual}, "实际 x 绑定")


def check_axis(root, contract, entry):
    figure, panel = _panel(root, contract, entry)
    if entry.get("x_kind") not in {"physical", "material", "normalized", "index", "other"}:
        raise ValueError("v2 轴语义需要 x_kind")
    unit = entry.get("unit")
    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("v2 轴语义需要 unit（无量纲写 1）")
    label = entry.get("xlabel_equals")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("v2 轴语义需要 xlabel_equals，明确声明期望轴标题")
    options = panel.get("options")
    if not isinstance(options, dict) or options.get("xlabel") != label:
        raise ValueError("面板实际 xlabel 与轴契约 xlabel_equals 不一致")
    actual, actual_unit = _bound_x(root, figure, panel, entry)
    if actual_unit is None:
        raise LookupError("实际 x 字段没有独立登记的单位")
    if _unit(actual_unit) != _unit(unit):
        raise ValueError(f"实际 x 单位 {actual_unit!r} 与轴契约 {unit!r} 不一致")
    transform = entry.get("transform")
    needs_transform = (entry["x_kind"] == "physical" and entry.get("x_field") in (contract.get("material_fields") or []))
    if needs_transform and transform is None:
        raise ValueError("material/normalized 字段声明为 physical 时需要可执行 transform")
    if transform is not None:
        output, output_unit = check_transform(root, transform)
        if _unit(output_unit) != _unit(unit) or actual.shape != output.shape or not np.allclose(actual, output, rtol=0, atol=_tolerance(transform)):
            raise ValueError("transform 输出与面板真实 x 绑定的值/形状/单位不一致")


def check_entity_coverage(root, entry):
    """Match delivered table IDs to the explicitly declared set of entities."""
    spec = entry["entity_coverage"]
    if not isinstance(spec, dict):
        raise ValueError("entity_coverage 必须是 {column, ids}")
    column, ids = spec.get("column"), spec.get("ids")
    if type(column) is not int or column < 1:
        raise ValueError("entity_coverage.column 必须是正整数（1-based）")
    if (not isinstance(ids, list) or not ids
            or any(not isinstance(item, str) or not item.strip() for item in ids)):
        raise ValueError("entity_coverage.ids 必须是非空字符串数组")
    expected = {item.strip() for item in ids}
    if len(expected) != len(ids):
        raise ValueError("entity_coverage.ids 有重复对象")
    table = read_table(root, entry["artifact"], entry)
    if column > len(table["headers"]):
        raise ValueError("entity_coverage.column 超出实际交付表的列范围")
    actual = set()
    for index, cells in enumerate(table["data"], 1):
        value = cells[column - 1] if len(cells) >= column else None
        if (type(value) not in (str, int, float)
                or (isinstance(value, float) and not math.isfinite(value))
                or not _cell_text(value)):
            raise ValueError(f"交付表数据第 {index} 行没有有效对象 ID")
        actual.add(_cell_text(value))
    missing, extra = sorted(expected - actual), sorted(actual - expected)
    if missing or extra:
        raise ValueError(f"交付对象不一致：缺 {len(missing)} 个 {missing[:8]}，多 {len(extra)} 个 {extra[:8]}")


def declared_features(contract, stage):
    """Enumerate extension applicability for the existing gate/report collector."""
    out = []
    for family, features in (("coordinates", ("transform", "domain_by_time")),
                             ("delivery", ("time_grid", "entity_coverage")),
                             ("figures", ("axis_semantics",))):
        active = stage in (FIGURE_STAGES if family == "figures" else RESULT_STAGES)
        for entry in contract.get(family) or []:
            if not isinstance(entry, dict):
                continue
            for feature in features:
                declared = (any(key in entry for key in ("unit", "transform", "xlabel_equals")) if feature == "axis_semantics"
                            else feature in entry)
                applicable = contract.get("schema_version") == 2 and active and declared
                reason = ("legacy_scope" if contract.get("schema_version") == 1 else
                          "stage_scope" if not active else "not_declared" if not declared else "declared")
                item = {"id": f"{entry.get('id', 'entry')}.{feature}", "family": family,
                        "feature": feature, "applicable": applicable, "reason": reason}
                if feature == "time_grid" and isinstance(entry.get("time_grid"), dict):
                    item["strict"] = entry["time_grid"].get("strict", False)
                    if applicable and item["strict"] is False:
                        item["reason"] = "strict_disabled"
                out.append(item)
    return out


def run_v2(root, contract, stage):
    if contract.get("schema_version") != 2:
        return []
    root, out = Path(root).resolve(), []
    for feature in declared_features(contract, stage):
        if not feature["applicable"]:
            continue
        family, name = feature["family"], feature["feature"]
        entry = next(row for row in contract[family] if isinstance(row, dict)
                     and f"{row.get('id', 'entry')}.{name}" == feature["id"])
        try:
            if name == "transform":
                check_coordinate_transform(root, entry)
            elif name == "time_grid":
                out.extend(check_time_grid(root, entry))
            elif name == "entity_coverage":
                check_entity_coverage(root, entry)
            elif name == "domain_by_time":
                check_domain(root, entry)
            else:
                check_axis(root, contract, entry)
        except (OSError, ValueError, KeyError, TypeError, IndexError, LookupError, ArithmeticError) as exc:
            out.append(_finding(feature["id"], "drawio" if family == "figures" else "code", exc,
                                unverified=isinstance(exc, LookupError) and not isinstance(exc, (KeyError, IndexError))))
    return out
