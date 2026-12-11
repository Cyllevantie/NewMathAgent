"""Validate explicitly declared output and integration time grids."""
from __future__ import annotations

import math
from numbers import Real
from pathlib import Path

from .common import issue, pointer, read_json
from .tables import read_table


def _number(value, label, *, text=False):
    if isinstance(value, bool) or (not text and not isinstance(value, Real)):
        raise ValueError(f"{label} 必须是有限数值，不能是 bool/空值")
    try:
        value = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"{label} 必须是有限数值") from exc
    if not math.isfinite(value):
        raise ValueError(f"{label} 必须是有限数值")
    return value


def _reference_messages(ref, label):
    if not isinstance(ref, dict):
        return [f"{label} 必须是 {{artifact,pointer}} 引用"]
    if not isinstance(ref.get("artifact"), str) or not ref["artifact"].strip():
        return [f"{label} 引用缺 artifact"]
    if Path(ref["artifact"]).suffix.lower() != ".json":
        return [f"{label} 期望引用仅支持 JSON pointer"]
    if not isinstance(ref.get("pointer"), str):
        return [f"{label} 引用缺 pointer（JSON pointer）"]
    return []


def _vector(values, label):
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError(f"{label} 必须是非空一维数值列表")
    return [_number(value, f"{label}[{index}]") for index, value in enumerate(values)]


def structure_messages(entry: dict) -> list[str]:
    """Check time_grid declarations without reading artifacts or enabling strict mode."""
    if "time_grid" not in entry:
        return []
    grid = entry["time_grid"]
    if not isinstance(grid, dict):
        return ["time_grid 必须是对象"]
    out = []
    if grid.get("axis_kind") not in ("output", "integration"):
        out.append("time_grid.axis_kind 必须是 output 或 integration")
    kind = grid.get("kind")
    if kind not in ("uniform", "explicit", "adaptive"):
        out.append("time_grid.kind 必须是 uniform、explicit 或 adaptive")
    if type(grid.get("strict", False)) is not bool:
        out.append("time_grid.strict 必须是 bool，默认 false")
    if type(entry.get("axis_column")) is not int or entry["axis_column"] < 1:
        out.append("时间表 axis_column 必须是正整数（1-based）")
    try:
        tolerance = _number(grid.get("tolerance", 1e-9), "time_grid.tolerance")
        if tolerance < 0:
            out.append("time_grid.tolerance 必须非负")
    except ValueError as exc:
        out.append(str(exc))
    if kind == "uniform":
        step = grid.get("step")
        if isinstance(step, dict):
            out.extend(_reference_messages(step, "time_grid.step"))
        else:
            try:
                if _number(step, "time_grid.step") <= 0:
                    out.append("time_grid.step 必须大于零")
            except ValueError as exc:
                out.append(str(exc))
        window = entry.get("window")
        if not isinstance(window, dict):
            out.append("uniform 需要 window.start/end 对象")
            window = {}
        for key in ("start", "end"):
            try:
                _number(window.get(key), f"window.{key}")
            except ValueError as exc:
                out.append(str(exc))
        if all(isinstance(window.get(key), Real) and not isinstance(window[key], bool)
               for key in ("start", "end")) and window["start"] > window["end"]:
            out.append("uniform window 必须 start <= end")
        if "values" in grid:
            out.append("uniform 使用 step，不混用 values")
    elif kind == "explicit":
        values = grid.get("values")
        if isinstance(values, dict):
            out.extend(_reference_messages(values, "time_grid.values"))
        else:
            try:
                _vector(values, "time_grid.values")
            except ValueError as exc:
                out.append(str(exc))
        if "step" in grid:
            out.append("explicit 使用 values，不混用 step")
    elif kind == "adaptive" and any(key in grid for key in ("step", "values")):
        out.append("adaptive 不声明期望等步或逐点网格；需要逐点核对时使用 explicit")
    return out


def _reference(root, ref):
    path = (root / ref["artifact"]).resolve()
    if not path.is_relative_to(root):
        raise ValueError("时间网格引用跑出工作区")
    if path.suffix.lower() != ".json":
        raise ValueError("时间网格期望引用仅支持 JSON pointer")
    return pointer(read_json(root, ref["artifact"]), ref["pointer"])


def _expected(root, entry, grid, tolerance):
    if grid["kind"] == "explicit":
        raw = grid["values"]
        expected = _vector(_reference(root, raw) if isinstance(raw, dict) else raw,
                           "time_grid.values")
        gaps = [b - a for a, b in zip(expected, expected[1:])]
        if any(gap <= 0 for gap in gaps):
            raise ValueError("期望 explicit 时间轴必须严格递增且无重复")
        if gaps and tolerance >= min(gaps) / 2:
            raise ValueError("time_grid.tolerance 须小于最小期望间距的一半")
        return len(expected), expected.__getitem__
    raw = grid["step"]
    step = _number(_reference(root, raw) if isinstance(raw, dict) else raw,
                   "time_grid.step")
    if step <= 0 or tolerance >= step / 2:
        raise ValueError("step 须为正，time_grid.tolerance 须小于 step 的一半")
    start = _number(entry["window"]["start"], "window.start")
    end = _number(entry["window"]["end"], "window.end")
    intervals = (end - start) / step
    if not math.isfinite(intervals) or intervals < 0:
        raise ValueError("uniform window 必须有限且 start <= end")
    count = round(intervals)
    if abs(start + count * step - end) > tolerance:
        raise ValueError("uniform window.end 必须落在 start + n * step 上")
    # A length mismatch is checked before iterating; a tiny step cannot allocate an enormous grid.
    return count + 1, lambda index: start + index * step


def check_time_grid(root, entry: dict) -> list[dict]:
    """Check every actual timestamp when strict is enabled; never discard missing cells."""
    tag = f"{entry.get('id') or 'entry'}.time_grid"
    messages = structure_messages(entry)
    if messages:
        return [issue(tag + ".structure", "code", message, "修 time_grid 声明")
                for message in messages]
    grid = entry.get("time_grid")
    if not isinstance(grid, dict) or grid.get("strict", False) is not True:
        return []
    root = Path(root).resolve()
    try:
        table = read_table(root, entry["artifact"], entry)
        column = entry["axis_column"] - 1
        raw = [row[column] if len(row) > column else None for row in table["data"]]
        if not raw:
            raise ValueError("实际时间轴不能为空")
        actual = [_number(value, f"实际时间轴第 {index + 1} 行", text=True)
                  for index, value in enumerate(raw)]
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        return [issue(tag + ".axis", "code", str(exc), "修时间列，不能跳过坏值或空行")]
    out = []
    for index, (a, b) in enumerate(zip(actual, actual[1:]), 2):
        if b <= a:
            out.append(issue(tag + ".order", "code",
                             f"实际时间轴第 {index} 行 {b} 不大于前行 {a}；有重复或倒序",
                             "输出时间必须严格递增；内部自适应步也不能重复/倒序"))
            break
    if grid["kind"] == "adaptive":
        return out
    try:
        tolerance = _number(grid.get("tolerance", 1e-9), "time_grid.tolerance")
        count, at = _expected(root, entry, grid, tolerance)
        if len(actual) != count:
            out.append(issue(tag + ".grid", "code",
                             f"实际时间点 {len(actual)} 个，期望 {count} 个",
                             "按已声明的输出网格逐点导出，不只对齐端点/行数"))
        else:
            for index, value in enumerate(actual):
                expected = at(index)
                if abs(value - expected) > tolerance:
                    out.append(issue(tag + ".grid", "code",
                                     f"实际时间轴第 {index + 1} 行 {value}，期望 {expected}",
                                     "按期望网格逐点修复；不使用正差中位数代替核对"))
                    break
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        out.append(issue(tag + ".expected", "code", str(exc), "修期望网格与容差声明"))
    return out
