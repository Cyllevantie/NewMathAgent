# -*- coding: utf-8 -*-
"""Derived views: pure transforms of existing bundles, never new experiments.

⑦ may slice, group, aggregate, difference, ratio, threshold-cross, resample,
pivot, normalize and accumulate.  Every output is written under
``figures/data/derived/`` with its own lock-like manifest entry; the source
bundle is never modified and ``results/`` is read-only.

Usage:
    python derive_views.py --root . --name C_band_mean \
        --op aggregate --source q2_field:C_field \
        --params '{"by": "q2_field:t_h", "method": "mean"}'
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import json
import sys
import uuid
from pathlib import Path

import numpy as np

OPS = ("slice", "group_by", "aggregate", "difference", "ratio",
       "threshold_crossing", "resample", "melt_pivot", "normalize",
       "cumulative", "profiles", "points", "groups", "paired", "panels",
       "events", "interval", "correlation", "composition", "front",
       "gradient", "phase", "rank", "columns", "concat", "signed_bounds",
       "split_groups", "offset", "matrix_view", "abs", "features",
       "interval_panels", "band_means", "dual_bands", "radial_slice",
       "pareto")
MANIFEST_REL = "figures/derived_manifest.json"
SCRIPT = Path(__file__).resolve()
_PLAN = ContextVar("derived_view_plan", default=None)
_READS = ContextVar("derived_view_reads", default=None)
_SNAPSHOTS = ContextVar("derived_view_snapshots", default=None)


def _data_path(root: Path, bundle: str) -> Path:
    base = (Path(root) / "figures" / "data").resolve()
    path = (base / f"{bundle}.npz").resolve()
    if not path.is_relative_to(base):
        raise ValueError("派生来源必须在 figures/data 内")
    return path


def field_metadata(outputs: dict) -> dict:
    """Array size is the element count, independent of compressed file bytes."""
    return {name: {"shape": list(np.shape(value)), "dtype": str(np.asarray(value).dtype),
                   "size": int(np.size(value))} for name, value in outputs.items()}


def _json_hash(value) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _plan_key(plan: dict) -> str:
    return _json_hash({key: plan.get(key) for key in
                      ("schema_version", "code_fingerprint", "inputs", "steps")})


class _ArrayFile:
    def __init__(self, arrays):
        self.arrays = arrays
        self.files = list(arrays)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def __getitem__(self, name):
        return self.arrays[name]


def open_npz(root: str | Path, path: str | Path):
    """Read a disk bundle or a planned intermediate through the same interface."""
    target = Path(path).resolve()
    base = (Path(root) / "figures" / "data").resolve()
    if target.is_relative_to(base) and target.suffix == ".npz":
        bundle = target.relative_to(base).with_suffix("").as_posix()
        plan = _PLAN.get()
        if plan is not None and plan.root == Path(root).resolve():
            return _ArrayFile(plan.bundle(bundle))
    return np.load(target)


class DerivationPlan:
    """Evaluate candidate transforms in memory and publish only selected steps."""
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.steps: dict[str, dict] = {}
        self.arrays: dict[str, dict] = {}
        self.source_hashes: dict[str, str] = {}

    def bundle(self, name: str) -> dict:
        if name in self.arrays:
            return self.arrays[name]
        path = _data_path(self.root, name)
        digest = _sha(path)
        with np.load(path) as data:
            values = {key: data[key] for key in data.files}
        if _sha(path) != digest:
            raise ValueError(f"规划期间输入发生改变：{name}")
        self.arrays[name] = values
        self.source_hashes[name] = digest
        return values

    def derive(self, name: str, op: str, source: str, params: dict) -> dict:
        request = {"name": name, "op": op, "source": source, "params": params}
        if source.split(":", 1)[0] == f"derived/{name}":
            raise ValueError("派生计划不能原地覆盖自己的输入")
        previous = self.steps.get(name)
        if previous is not None:
            if _json_hash({key: previous[key] for key in request}) != _json_hash(request):
                raise ValueError(f"派生计划名称冲突：{name}")
            return previous["entry"]
        reads = set()
        token = _READS.set(reads)
        try:
            _, _, values = _source(self.root, source)
            outputs = _op_values(self.root, op, values, params)
        finally:
            _READS.reset(token)
        self.arrays[f"derived/{name}"] = outputs
        entry = {"path": f"figures/data/derived/{name}.npz", "generated_by": "derive_views",
                 "op": op, "params": params, "source": source,
                 "fields": sorted(outputs), "field_metadata": field_metadata(outputs),
                 "audit_scope": "derived", "cited": False, "planned": True}
        self.steps[name] = {**request, "reads": sorted(reads), "entry": entry}
        return entry

    def export(self, bundles) -> dict:
        steps = []
        visited = set()
        sources = {}

        def visit(bundle):
            name = str(bundle).removeprefix("derived/")
            if str(bundle).startswith("derived/") and name in self.steps:
                if name in visited:
                    return
                visited.add(name)
                step = self.steps[name]
                for reference in step["reads"]:
                    visit(reference.split(":", 1)[0])
                steps.append({**{key: step[key] for key in ("name", "op", "source", "params")},
                              "dependencies": step["reads"]})
            elif bundle in self.source_hashes:
                path = _data_path(self.root, bundle).relative_to(self.root).as_posix()
                sources[path] = self.source_hashes[bundle]

        for bundle in bundles:
            visit(bundle)
        payload = {"schema_version": 1, "code_fingerprint": _code_fingerprint(),
                   "inputs": sources, "steps": steps}
        return {**payload, "plan_key": _plan_key(payload)}


@contextmanager
def planning(root: str | Path):
    plan = DerivationPlan(root)
    token = _PLAN.set(plan)
    try:
        yield plan
    finally:
        _PLAN.reset(token)


def materialize(root: str | Path, plan: dict) -> list[dict]:
    """Reject stale plans before writing their selected transform dependency chain."""
    root = Path(root).resolve()
    if (not isinstance(plan, dict) or type(plan.get("schema_version")) is not int
            or plan.get("schema_version") != 1):
        raise ValueError("派生计划 schema_version 必须为 1")
    if plan.get("code_fingerprint") != _code_fingerprint():
        raise ValueError("派生计划的算子版本已改变，请重新规划")
    if plan.get("plan_key") != _plan_key(plan):
        raise ValueError("派生计划请求已改变，请重新规划")
    inputs = plan.get("inputs")
    steps = plan.get("steps")
    if not isinstance(inputs, dict) or not isinstance(steps, list):
        raise ValueError("派生计划缺 inputs/steps")
    for rel, digest in inputs.items():
        path = (root / str(rel)).resolve()
        if not path.is_relative_to(root / "figures" / "data") or _sha(path) != digest:
            raise ValueError(f"派生计划输入已改变：{rel}")
    requests = []
    produced = set()
    for step in steps:
        if (not isinstance(step, dict) or step.get("op") not in OPS
                or not isinstance(step.get("params"), dict)
                or not isinstance(step.get("name"), str)
                or not step["name"] or "/" in step["name"] or "\\" in step["name"]
                or not isinstance(step.get("source"), str)
                or not isinstance(step.get("dependencies"), list)
                or step["source"] not in step["dependencies"]
                or step["name"] in produced):
            raise ValueError("派生计划包含非法步骤")
        for reference in step["dependencies"]:
            if not isinstance(reference, str) or ":" not in reference:
                raise ValueError("派生计划依赖必须是 bundle:field")
            bundle = reference.split(":", 1)[0]
            if bundle.startswith("derived/") and bundle[8:] in produced:
                continue
            rel = _data_path(root, bundle).relative_to(root).as_posix()
            if rel not in inputs:
                raise ValueError(f"派生计划缺输入快照：{rel}")
        produced.add(step["name"])
        requests.append(step)
    return [derive(root, step["name"], step["op"], step["source"], step["params"])
            for step in requests]


def _load(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _code_fingerprint() -> str:
    return hashlib.sha256(SCRIPT.read_bytes()).hexdigest()


def _bundle(root: Path, name: str) -> dict:
    plan = _PLAN.get()
    if plan is not None and plan.root == Path(root).resolve():
        return plan.bundle(name)
    path = _data_path(root, name)
    if not path.is_file():
        raise FileNotFoundError(f"bundle 不存在：{path}")
    snapshots = _SNAPSHOTS.get()
    digest = _sha(path) if snapshots is not None else None
    with np.load(path) as npz:
        values = {key: npz[key] for key in npz.files}
    if snapshots is not None:
        if _sha(path) != digest or name in snapshots and snapshots[name] != digest:
            raise ValueError(f"派生期间输入发生改变：{name}")
        snapshots[name] = digest
    return values


def _source(root: Path, spec: str) -> tuple[str, str, np.ndarray]:
    if ":" not in str(spec):
        raise ValueError(f"source 必须是 bundle:field，实际 {spec!r}")
    bundle, field = str(spec).split(":", 1)
    data = _bundle(root, bundle)
    if field not in data:
        raise ValueError(f"{bundle} 没有字段 {field!r}")
    reads = _READS.get()
    if reads is not None:
        reads.add(str(spec))
    return bundle, field, data[field]


def _field(root: Path, spec: str | None, default: np.ndarray) -> np.ndarray:
    if not spec:
        return default
    _, _, value = _source(root, spec)
    return value


def _label(value, fmt: str | None = None, prefix: str = "") -> str:
    """Format one row/column label without assuming the source is numeric."""
    text = None
    if fmt:
        try:
            number = float(value)
            text = (str(fmt) % number if "%" in str(fmt)
                    else str(fmt).format(number))
        except (TypeError, ValueError):
            text = None
    if text is None:
        try:
            text = f"{float(value):g}"
        except (TypeError, ValueError):
            text = str(value)
    return f"{prefix}{text}"


def _even_picks(count: int, wanted: int) -> list[int]:
    count = max(1, int(count))
    wanted = max(1, min(int(wanted), count))
    return sorted(set(np.linspace(0, count - 1, wanted).round().astype(int).tolist()))


def _op_values(root: Path, op: str, source: np.ndarray, params: dict) -> dict:
    if op == "events":
        level = float(params.get("level"))
        time_spec = params.get("time")
        specs = params.get("sources")
        if not isinstance(specs, list) or not specs:
            specs = [None]
        labels = params.get("labels") or []
        events, times = [], []
        for index, spec in enumerate(specs):
            values = (np.asarray(source, float).reshape(-1) if spec is None
                      else np.asarray(_source(root, spec)[2], float).reshape(-1))
            clock = (_field(root, time_spec, np.arange(values.size))
                     if time_spec else np.arange(values.size, dtype=float))
            hit = np.flatnonzero(values <= level)
            if not hit.size:
                raise ValueError(f"events: 序列没有穿越 {level:g}")
            if index < len(labels):
                label = str(labels[index])
            elif spec is not None:
                label = str(str(spec).split(":", 1)[-1])
            else:
                label = str(params.get("label") or "event")
            events.append(label)
            times.append(float(np.asarray(clock)[hit[0]]))
        return {"event": np.asarray(events),
                "time": np.asarray(times, float)}
    if op == "interval":
        by = _field(root, params.get("by"), None)
        if by is None:
            raise ValueError("interval 需要 params.by = bundle:field")
        if len(by) != len(source):
            raise ValueError("interval: by 与 source 长度不同")
        low_q = float(params.get("low_q", 0.05))
        high_q = float(params.get("high_q", 0.95))
        names = _unique(by)
        labels, means, lows, highs = [], [], [], []
        for name in names:
            chunk = np.asarray(source, float)[np.asarray(by) == name]
            mean = float(np.nanmean(chunk))
            low = float(np.nanquantile(chunk, low_q))
            high = float(np.nanquantile(chunk, high_q))
            labels.append(str(name))
            means.append(mean)
            # A skewed chunk can put the mean outside its 10–90% quantiles;
            # point-interval templates require low <= mean <= high.
            lows.append(min(low, mean))
            highs.append(max(high, mean))
        return {"labels": np.asarray(labels), "values": np.asarray(means),
                "low": np.asarray(lows), "high": np.asarray(highs)}
    if op == "correlation":
        specs = params.get("sources") or []
        if not isinstance(specs, list) or len(specs) < 2:
            raise ValueError("correlation 需要 params.sources = [bundle:field, ...]")
        columns, names = [], []
        for spec in specs:
            _, field_name, arr = _source(root, spec)
            columns.append(np.asarray(arr, float).reshape(-1))
            names.append(str(field_name))
        if len({len(c) for c in columns}) != 1:
            raise ValueError("correlation: sources 长度不同")
        matrix = np.corrcoef(np.vstack(columns))
        return {"matrix": matrix, "variables": np.asarray(names)}
    if op == "composition":
        by = _field(root, params.get("by"), None)
        if by is None:
            raise ValueError("composition 需要 params.by = bundle:field")
        names = _unique(by)
        values = np.asarray([np.nansum(np.asarray(source, float)[np.asarray(by) == n])
                             for n in names], float)
        total = np.nansum(values) or 1.0
        return {"label": np.asarray([str(n) for n in names]),
                "value": values, "share": values / total}
    if op == "front":
        z = np.asarray(source, float)
        if z.ndim != 2:
            raise ValueError("front 需要二维 source")
        x = np.asarray(_field(root, params.get("x"), np.arange(z.shape[1])), float)
        y = np.asarray(_field(root, params.get("y"), np.arange(z.shape[0])), float)
        level = float(params.get("level"))
        mask = z <= level
        boundary = np.argwhere(mask[:, 1:] != mask[:, :-1])
        rows = boundary[:, 0] if boundary.size else np.array([], int)
        cols = boundary[:, 1] if boundary.size else np.array([], int)
        curve_x = x[cols]
        curve_y = y[rows]
        return {"mask_boundary": np.column_stack([curve_x, curve_y]),
                "front": np.column_stack([curve_x, curve_y]),
                "mask_x": curve_x, "mask_y": curve_y,
                "front_x": curve_x, "front_y": curve_y}
    if op == "gradient":
        z = np.asarray(source, float)
        if z.ndim != 2:
            raise ValueError("gradient 需要二维 source")
        x = _field(root, params.get("x"), np.arange(z.shape[1]))
        y = _field(root, params.get("y"), np.arange(z.shape[0]))
        v, u = np.gradient(z, np.asarray(y, float), np.asarray(x, float))
        return {"u": u, "v": v, "x": np.asarray(x, float),
                "y": np.asarray(y, float)}
    if op == "phase":
        x = _field(root, params.get("x"), None)
        y = _field(root, params.get("y"), None)
        if x is None or y is None:
            raise ValueError("phase 需要 params.x / params.y")
        if len(x) != len(y):
            raise ValueError("phase: x/y 长度不同")
        out = {"path": np.column_stack([np.asarray(x, float),
                                        np.asarray(y, float)])}
        field = _field(root, params.get("field"), None)
        if field is not None:
            out["field"] = np.asarray(field, float)
        return out
    if op == "rank":
        by = _field(root, params.get("by"), None)
        if by is None:
            raise ValueError("rank 需要 params.by = bundle:field")
        method = str(params.get("method") or "mean")
        names = _unique(by)
        values = np.asarray([_aggregate(np.asarray(source, float)[np.asarray(by) == n],
                                        method) for n in names], float)
        order = np.argsort(values)[::-1]
        return {"labels": np.asarray([str(names[i]) for i in order]),
                "values": values[order]}
    if op == "profiles":
        z = np.asarray(source, float)
        if z.ndim != 2:
            raise ValueError("profiles 需要二维 source（grid）")
        axis = int(params.get("axis", 0))
        x = _field(root, params.get("x"), np.arange(z.shape[1]))
        labels = _field(root, params.get("y"), np.arange(z.shape[0]))
        count = min(int(params.get("n") or 4), z.shape[axis])
        picks = sorted(set(np.linspace(0, z.shape[axis] - 1, count)
                           .round().astype(int).tolist()))
        out = {"x": np.asarray(x, float)}
        names = []
        for index, row in enumerate(picks):
            profile = z[row, :] if axis == 0 else z[:, row]
            out[f"profile_{index}"] = np.asarray(profile, float)
            label = labels[row]
            try:
                text = f"{float(label):g}"
            except (TypeError, ValueError):
                text = str(label)
            out[f"label_{index}"] = np.asarray(text)
            names.append(text)
        out["label"] = np.asarray(names)
        return out
    if op == "points":
        z = np.asarray(source, float) * float(params.get("scale") or 1.0)
        u = _field(root, params.get("u"), None)
        v = _field(root, params.get("v"), None)
        if u is not None and v is not None:
            if len(u) != len(v):
                raise ValueError("points: u/v 长度不同")
            points = np.column_stack([np.asarray(u, float), np.asarray(v, float)])
        else:
            if z.ndim != 2:
                raise ValueError("points 需要二维 source 或 params.u/v")
            x = _field(root, params.get("x"), np.arange(z.shape[1]))
            points = np.column_stack([
                np.repeat(np.asarray(x, float), z.shape[0]),
                z.reshape(-1)])
        limit = int(params.get("n") or 2000)
        if points.shape[0] > limit:
            picks = np.linspace(0, points.shape[0] - 1, limit).round().astype(int)
            points = points[picks]
        return {"points": points}
    if op == "groups":
        values = np.asarray(source, float)
        axis = int(params.get("axis", 0))
        names = None
        if values.ndim == 2:
            count = min(int(params.get("n") or values.shape[axis]),
                        values.shape[axis])
            picks = sorted(set(np.linspace(0, values.shape[axis] - 1, count)
                               .round().astype(int).tolist()))
            parts = ([values[i, :] for i in picks] if axis == 0
                     else [values[:, i] for i in picks])
            labels = _field(root, params.get("labels"), None)
            if labels is not None and len(labels) > max(picks):
                names = [f"{float(labels[i]):g}" for i in picks]
            else:
                names = [f"g{i}" for i in picks]
        else:
            count = int(params.get("n") or 3)
            parts = np.array_split(values, max(count, 1))
        groups, vals = [], []
        for index, part in enumerate(parts):
            part = np.asarray(part, float).reshape(-1)
            name = names[index] if names and index < len(names) else f"g{index}"
            groups.extend([name] * part.size)
            vals.extend(part.tolist())
        return {"group": np.asarray(groups), "value": np.asarray(vals, float)}
    if op == "paired":
        other = _field(root, params.get("other"), None)
        if other is None:
            raise ValueError("paired 需要 params.other = bundle:field")
        if np.shape(other) != np.shape(source):
            raise ValueError("paired: 两个字段 shape 不同")
        return {"before": np.asarray(source, float),
                "after": np.asarray(other, float)}
    if op == "panels":
        specs = params.get("sources") or []
        if not isinstance(specs, list) or not specs:
            raise ValueError("panels 需要 params.sources = [bundle:field, ...]")
        label_specs = params.get("labels") or []
        panel_names = params.get("panels") or []
        panel, label, value = [], [], []
        for index, spec in enumerate(specs):
            _, _, arr = _source(root, spec)
            arr = np.asarray(arr, float).reshape(-1)
            if index < len(label_specs):
                _, _, names = _source(root, label_specs[index])
                names = [str(x).replace("=", "：")
                         for x in np.asarray(names).reshape(-1)]
            else:
                names = [str(x) for x in np.arange(arr.size)]
            if len(names) != arr.size:
                raise ValueError("panels: labels 与 values 长度不同")
            panel_name = (str(panel_names[index]) if index < len(panel_names)
                          else f"panel_{index}")
            panel.extend([panel_name] * arr.size)
            label.extend(names)
            value.extend(arr.tolist())
        return {"panel": np.asarray(panel), "label": np.asarray(label),
                "value": np.asarray(value, float)}
    if op == "slice":
        axis = int(params.get("axis", 0))
        start = params.get("start")
        stop = params.get("stop")
        index = [slice(None)] * source.ndim
        index[axis] = slice(start, stop)
        return {"value": source[tuple(index)]}
    if op == "pareto":
        labels = _field(root, params.get("labels"), None)
        if labels is None:
            raise ValueError("pareto 需要 params.labels = bundle:field")
        values = np.asarray(source, float).reshape(-1)
        labels = np.asarray(labels).reshape(-1)
        if labels.size != values.size:
            raise ValueError("pareto: labels 与 source 长度不同")
        order = np.argsort(-values)
        sorted_values = values[order]
        total = float(np.nansum(sorted_values))
        cumulative = (np.cumsum(sorted_values) / total * 100.0
                      if total else np.zeros_like(sorted_values))
        return {"categories": labels[order],
                "bars": sorted_values,
                "cumulative": cumulative}
    if op == "radial_slice":
        z = np.asarray(source, float)
        if z.ndim != 2:
            raise ValueError("radial_slice 需要二维 source")
        x = np.asarray(_field(root, params.get("x"),
                              np.arange(z.shape[1])), float)
        if x.size != z.shape[1]:
            raise ValueError("radial_slice: x 与 source 列数不同")
        index = int(params.get("index", z.shape[0] - 1))
        if index < 0:
            index += z.shape[0]
        if not 0 <= index < z.shape[0]:
            raise ValueError(f"radial_slice: index={index} 越界")
        return {"r": x, "values": z[index, :]}
    if op == "group_by":
        by = _field(root, params.get("by"), None)
        if by is None:
            raise ValueError("group_by 需要 params.by = bundle:field")
        if len(by) != len(source):
            raise ValueError("group_by: by 与 source 长度不同")
        groups = {}
        for name in _unique(by):
            groups[str(name)] = source[np.asarray(by) == name]
        out = {}
        for index, (name, values) in enumerate(groups.items()):
            out[f"group_{index}"] = np.asarray(values)
            out[f"group_{index}_name"] = np.asarray(name)
        return out
    if op == "aggregate":
        by = _field(root, params.get("by"), None)
        method = str(params.get("method") or "mean")
        if by is None:
            raise ValueError("aggregate 需要 params.by = bundle:field")
        if len(by) != len(source):
            raise ValueError("aggregate: by 与 source 长度不同")
        names = _unique(by)
        values = []
        for name in names:
            chunk = np.asarray(source)[np.asarray(by) == name]
            values.append(_aggregate(chunk, method))
        return {"value": np.asarray(values), "label": np.asarray([str(x) for x in names])}
    if op in ("difference", "ratio"):
        other = _field(root, params.get("other"), None)
        if other is None:
            raise ValueError(f"{op} 需要 params.other = bundle:field")
        if np.shape(other) != np.shape(source):
            raise ValueError(f"{op}: 两个字段 shape 不同")
        if op == "difference":
            return {"value": np.asarray(source, float) - np.asarray(other, float)}
        with np.errstate(divide="ignore", invalid="ignore"):
            return {"value": np.asarray(source, float) / np.asarray(other, float)}
    if op == "threshold_crossing":
        level = float(params.get("level"))
        axis = int(params.get("axis", 0))
        mask = np.asarray(source, float) <= level
        hit = np.argmax(mask, axis=axis)
        return {"index": hit, "crossed": mask.any(axis=axis)}
    if op == "resample":
        factor = int(params.get("factor") or 1)
        if factor < 1:
            raise ValueError("resample.factor 必须 >= 1")
        axis = int(params.get("axis", 0))
        index = [slice(None)] * source.ndim
        index[axis] = slice(None, None, factor)
        return {"value": source[tuple(index)]}
    if op == "melt_pivot":
        axis = int(params.get("axis", 0))
        return {"value": np.moveaxis(np.asarray(source), axis, 0).reshape(
            np.shape(source)[axis], -1)}
    if op == "normalize":
        mode = str(params.get("mode") or "max")
        values = np.asarray(source, float)
        if mode == "max":
            scale = np.nanmax(np.abs(values)) or 1.0
        elif mode == "minmax":
            low, high = np.nanmin(values), np.nanmax(values)
            scale = (high - low) or 1.0
            return {"value": (values - low) / scale}
        elif mode == "sum":
            scale = np.nansum(values) or 1.0
        else:
            raise ValueError(f"normalize.mode 不支持 {mode!r}")
        return {"value": values / scale}
    if op == "cumulative":
        axis = int(params.get("axis", 0))
        return {"value": np.cumsum(np.asarray(source), axis=axis)}
    if op == "concat":
        specs = params.get("sources") or []
        if not isinstance(specs, list) or not specs:
            raise ValueError("concat 需要 params.sources = [bundle:field, ...]")
        label_specs = params.get("label_sources") or []
        groups = params.get("groups") or []
        values, labels, group_labels = [], [], []
        for index, spec in enumerate(specs):
            _, _, arr = _source(root, spec)
            flat = np.asarray(arr).reshape(-1)
            values.append(flat)
            if index < len(label_specs) and label_specs[index]:
                _, _, lab = _source(root, str(label_specs[index]))
                labels.append(np.asarray(lab).reshape(-1))
            if index < len(groups):
                group_labels.append(np.asarray([str(groups[index])] * flat.size))
        out = {"value": np.concatenate(values)}
        if labels:
            if len(labels) != len(values):
                raise ValueError("concat: label_sources 必须与 sources 等长")
            out["label"] = np.asarray(
                [str(value).replace("=", "：")
                 for value in np.concatenate(labels)])
        if group_labels:
            out["group"] = np.concatenate(group_labels)
            if params.get("prefix_groups") and "label" in out:
                out["label"] = np.asarray([
                    f"{group}（{label}）" for group, label
                    in zip(out["group"], out["label"])])
        if out.get("label") is not None and params.get("label_max"):
            width = max(1, int(params["label_max"]))
            out["label"] = np.asarray([str(value)[:width]
                                       for value in out["label"]])
        return out
    if op == "signed_bounds":
        values = np.asarray(source, float).reshape(-1)
        return {"low": np.minimum(values, 0.0),
                "high": np.maximum(values, 0.0)}
    if op == "offset":
        return {"value": np.asarray(source, float) - float(params.get("value", 0.0))}
    if op == "abs":
        return {"value": np.abs(np.asarray(source, float))}
    if op == "split_groups":
        z = np.asarray(source, float)
        if z.ndim != 2:
            raise ValueError("split_groups 需要二维 source")
        axis = int(params.get("axis", 0))
        x = np.asarray(_field(root, params.get("x"), np.arange(z.shape[1])), float)
        y = _field(root, params.get("y"), np.arange(z.shape[axis]))
        count = min(int(params.get("n") or 4), z.shape[axis])
        picks = sorted(set(np.linspace(0, z.shape[axis] - 1, count)
                           .round().astype(int).tolist()))
        split_at = float(params.get("split_at", float(np.median(x))))
        sides = [str(s) for s in (params.get("sides") or ["A", "B"])[:2]]
        if len(sides) != 2:
            raise ValueError("split_groups 需要两个 side 名称")
        group, side, value = [], [], []
        balanced = bool(params.get("balanced"))
        for index in picks:
            row = z[index, :] if axis == 0 else z[:, index]
            label = y[index]
            try:
                name = f"{float(label):g}"
            except (TypeError, ValueError):
                name = str(label)
            chunks = [np.asarray(row, float)[x < split_at],
                      np.asarray(row, float)[x >= split_at]]
            if balanced:
                size = min(chunk.size for chunk in chunks)
                chunks = [chunk[:size] for chunk in chunks]
            for side_name, chunk in zip(sides, chunks):
                group.extend([name] * chunk.size)
                side.extend([side_name] * chunk.size)
                value.extend(chunk.tolist())
        return {"group": np.asarray(group), "side": np.asarray(side),
                "value": np.asarray(value, float)}
    if op == "features":
        group = _field(root, params.get("group"), None)
        side = _field(root, params.get("side"), None)
        if group is None or side is None:
            raise ValueError("features 需要 params.group / params.side")
        values = np.asarray(source, float).reshape(-1)
        group = np.asarray(group).reshape(-1)
        side = np.asarray(side).reshape(-1)
        if len(group) != len(values) or len(side) != len(values):
            raise ValueError("features: group/side/value 长度不同")
        names = _unique(group)
        sides = _unique(side)
        if len(sides) != 2:
            raise ValueError("features 需要恰好两个 side")
        feature, a_values, b_values = [], [], []
        out = {}
        for index, name in enumerate(names):
            a = values[(group == name) & (side == sides[0])]
            b = values[(group == name) & (side == sides[1])]
            if a.size != b.size:
                raise ValueError("features: 每组两个 side 必须等长")
            if not a.size:
                continue
            feature.extend([str(name)] * a.size)
            a_values.extend(a.tolist())
            b_values.extend(b.tolist())
            out[f"name_{index}"] = np.asarray(str(name))
            out[f"series_{index}_a"] = np.asarray(a, float)
            out[f"series_{index}_b"] = np.asarray(b, float)
        out["feature"] = np.asarray(feature)
        out["a"] = np.asarray(a_values, float)
        out["b"] = np.asarray(b_values, float)
        return out
    if op == "band_means":
        by = _field(root, params.get("by"), None)
        if by is None:
            raise ValueError("band_means 需要 params.by")
        by = np.asarray(by, float).reshape(-1)
        count = max(1, int(params.get("n_bands") or 8))
        count = min(count, by.size)
        edges = np.linspace(0, by.size, count + 1).round().astype(int)
        specs = params.get("sources") or []
        if not isinstance(specs, list) or not specs:
            raise ValueError("band_means 需要 params.sources")
        scales = params.get("scales") or []
        labels = params.get("labels")
        if not isinstance(labels, list) or len(labels) != count:
            labels = []
            for index in range(count):
                start, stop = int(edges[index]), int(edges[index + 1])
                labels.append(f"{by[start]:g}–{by[stop - 1]:g}"
                              if stop > start else "")
        out = {"labels": np.asarray([str(item) for item in labels])}
        for index, spec in enumerate(specs):
            _, _, array = _source(root, str(spec))
            array = np.asarray(array, float).reshape(-1)
            if array.size != by.size:
                raise ValueError("band_means: source 与 by 长度不同")
            scale = float(scales[index]) if index < len(scales) else 1.0
            values = []
            for w_index in range(count):
                start, stop = int(edges[w_index]), int(edges[w_index + 1])
                chunk = array[start:stop]
                values.append(float(np.nanmean(chunk)) * scale if stop > start else np.nan)
            out[f"series_{index}"] = np.asarray(values, float)
        return out
    if op == "dual_bands":
        by = _field(root, params.get("by"), None)
        if by is None:
            raise ValueError("dual_bands 需要 params.by")
        by = np.asarray(by, float).reshape(-1)
        if by.size < 2:
            raise ValueError("dual_bands 的 by 至少需要两个点")
        if np.any(np.diff(by) < 0):
            raise ValueError("dual_bands 的 by 必须按时间/位置单调不减")
        count = max(2, min(int(params.get("n_bands") or 8), by.size))
        edges = np.linspace(0, by.size, count + 1).round().astype(int)

        def band_text(value) -> str:
            number = float(value)
            if number.is_integer() and abs(number) < 10000:
                return str(int(number))
            return f"{number:.3g}"

        labels = []
        for index in range(count):
            start, stop = int(edges[index]), int(edges[index + 1])
            if stop <= start:
                labels.append("")
            elif stop - start == 1:
                labels.append(band_text(by[start]))
            else:
                labels.append(f"{band_text(by[start])}–"
                              f"{band_text(by[stop - 1])}")
        out = {"x": np.arange(count, dtype=float),
               "labels": np.asarray(labels)}
        series = params.get("series")
        if not isinstance(series, dict):
            raise ValueError("dual_bands 需要 params.series")
        for side in ("bars", "lines"):
            specs = series.get(side) or []
            if not isinstance(specs, list):
                raise ValueError(f"dual_bands 的 {side} 必须是列表")
            out[side] = {}
            for spec in specs:
                _, field_name, array = _source(root, str(spec))
                array = np.asarray(array, float).reshape(-1)
                if array.size != by.size:
                    raise ValueError("dual_bands: source 与 by 长度不同")
                means = []
                for index in range(count):
                    start, stop = int(edges[index]), int(edges[index + 1])
                    chunk = array[start:stop]
                    means.append(float(np.nanmean(chunk))
                                 if stop > start else np.nan)
                out[side][field_name] = np.asarray(means, float)
        if not out["bars"] or not out["lines"]:
            raise ValueError("dual_bands 需要至少一条柱量序列和一条线量序列")
        return out
    if op == "interval_panels":
        specs = params.get("sources") or []
        if not isinstance(specs, list) or len(specs) < 1:
            raise ValueError("interval_panels 需要 params.sources")
        by = _field(root, params.get("by"), None)
        if by is None:
            raise ValueError("interval_panels 需要 params.by")
        by = np.asarray(by, float).reshape(-1)
        n_windows = max(1, int(params.get("n_windows") or 4))
        n_windows = min(n_windows, by.size)
        edges = np.linspace(0, by.size, n_windows + 1).round().astype(int)
        low_q = float(params.get("low_q", 0.1))
        high_q = float(params.get("high_q", 0.9))
        panel_names = params.get("panels") or []
        panel_col, label_col, value_col, low_col, high_col = [], [], [], [], []
        for p_index, spec in enumerate(specs):
            _, field_name, array = _source(root, str(spec))
            array = np.asarray(array, float)
            if array.ndim != 2 or array.shape[0] != by.size:
                raise ValueError("interval_panels: source 必须是 (by, ...) 的二维数组")
            panel_name = (str(panel_names[p_index]) if p_index < len(panel_names)
                          else str(field_name))
            for w_index in range(n_windows):
                start, stop = int(edges[w_index]), int(edges[w_index + 1])
                if stop <= start:
                    continue
                chunk = array[start:stop, :].reshape(-1)
                chunk = chunk[np.isfinite(chunk)]
                if not chunk.size:
                    continue
                panel_col.append(panel_name)
                label_col.append(f"{by[start]:g}–{by[stop - 1]:g}")
                value_col.append(float(np.nanmean(chunk)))
                low_col.append(float(np.nanquantile(chunk, low_q)))
                high_col.append(float(np.nanquantile(chunk, high_q)))
        return {"panel": np.asarray(panel_col),
                "labels": np.asarray(label_col),
                "values": np.asarray(value_col, float),
                "low": np.asarray(low_col, float),
                "high": np.asarray(high_col, float)}
    if op == "matrix_view":
        z = np.asarray(source, float)
        if z.ndim != 2:
            raise ValueError("matrix_view 需要二维 source")
        x = np.asarray(_field(root, params.get("x"), np.arange(z.shape[1])))
        y = np.asarray(_field(root, params.get("y"), np.arange(z.shape[0])))
        if x.size != z.shape[1] or y.size != z.shape[0]:
            if x.size == z.shape[0] and y.size == z.shape[1]:
                z = z.T
            else:
                raise ValueError("matrix_view: x/y 长度与矩阵形状不匹配")
        ri = _even_picks(z.shape[0], int(params.get("n_rows") or z.shape[0]))
        ci = _even_picks(z.shape[1], int(params.get("n_cols") or z.shape[1]))
        matrix = z[np.ix_(ri, ci)] * float(params.get("scale") or 1.0)
        row_fmt = params.get("row_format")
        col_fmt = params.get("col_format")
        out = {
            "matrix": matrix,
            "rows": np.asarray([_label(y[i], row_fmt, str(params.get("row_prefix") or ""))
                                for i in ri]),
            "columns": np.asarray([_label(x[i], col_fmt, str(params.get("col_prefix") or ""))
                                   for i in ci]),
        }
        if params.get("encodings"):
            out["size"] = np.abs(matrix)
            out["color"] = matrix
        if params.get("side"):
            out["side_values"] = np.nanmean(matrix, axis=1)
        groups = params.get("groups")
        if isinstance(groups, (list, tuple)) and groups:
            labels = [str(item) for item in groups]
            chunks = np.array_split(np.arange(matrix.shape[1]), len(labels))
            column_groups = np.empty(matrix.shape[1], dtype=object)
            for label, chunk in zip(labels, chunks):
                column_groups[chunk] = label
            out["column_groups"] = np.asarray([str(v) for v in column_groups])
        return out
    if op == "columns":
        # Assemble one adaptation bundle: copy source columns and optionally
        # run other whitelisted ops into the same npz, so a template that
        # needs several shapes can be bound from one file.
        specs = params.get("sources") or []
        if not isinstance(specs, list) or not specs:
            raise ValueError("columns 需要 params.sources = [bundle:field, ...]")
        names = params.get("names") if isinstance(params.get("names"), dict) else {}
        out = {}
        for spec in specs:
            _, field, values = _source(root, spec)
            name = str(names.get(str(spec)) or field)
            out[name] = np.asarray(values)
        for item in params.get("derived") or []:
            if not isinstance(item, dict):
                raise ValueError("columns.derived 每项必须是对象")
            _, _, values = _source(root, str(item.get("source") or ""))
            sub = _op_values(root, str(item.get("op") or ""),
                             np.asarray(values), item.get("params") or {})
            prefix = str(item.get("prefix") or "")
            for key, value in sub.items():
                out[prefix + str(key)] = np.asarray(value)
        return out
    raise ValueError(f"未知算子 {op!r}")


def _unique(values) -> list:
    out = []
    for value in values:
        if value not in out:
            out.append(value)
    return out


def _aggregate(chunk, method: str) -> float:
    if method == "mean":
        return float(np.nanmean(chunk))
    if method == "median":
        return float(np.nanmedian(chunk))
    if method == "std":
        return float(np.nanstd(chunk))
    if method == "min":
        return float(np.nanmin(chunk))
    if method == "max":
        return float(np.nanmax(chunk))
    if method == "quantile":
        return float(np.nanquantile(chunk, 0.5))
    raise ValueError(f"aggregate.method 不支持 {method!r}")


def _cache_key(op: str, source: str, params: dict, dependencies: dict) -> str:
    payload = {"op": op, "source": source, "params": params,
               "dependencies": dependencies, "code": _code_fingerprint()}
    return _json_hash(payload)


def _cache_entry(root: Path, name: str, op: str, source: str, params: dict):
    manifest = _load(root / MANIFEST_REL, {}) or {}
    entry = (manifest.get("entries") or {}).get(name)
    if not isinstance(entry, dict):
        return None
    if (entry.get("op") != op or entry.get("source") != source
            or entry.get("params") != params
            or entry.get("code_fingerprint") != _code_fingerprint()):
        return None
    dependencies = entry.get("dependency_hashes")
    if not isinstance(dependencies, dict) or source.split(":", 1)[0] not in dependencies:
        return None
    output = root / "figures" / "data" / "derived" / f"{name}.npz"
    if entry.get("path") != output.relative_to(root).as_posix():
        return None
    try:
        current = {bundle: _sha(_data_path(root, bundle)) for bundle in dependencies}
        if current != dependencies or _sha(output) != entry.get("output_hash"):
            return None
        if entry.get("cache_key") != _cache_key(op, source, params, current):
            return None
        with np.load(output) as data:
            arrays = {key: data[key] for key in data.files}
        if field_metadata(arrays) != entry.get("field_metadata"):
            return None
        return entry
    except (OSError, ValueError, TypeError):
        return None


def derive(root: str | Path, name: str, op: str, source_field: str,
           params: dict | None = None) -> dict:
    root = Path(root).resolve()
    if op not in OPS:
        raise ValueError(f"算子 {op!r} 不在白名单 {OPS}")
    if not name or "/" in name or "\\" in name:
        raise ValueError("派生名只能是单段文件名")
    params = dict(params or {})
    plan = _PLAN.get()
    if plan is not None and plan.root == root:
        return plan.derive(name, op, source_field, params)
    cached = _cache_entry(root, name, op, source_field, params)
    if cached is not None:
        return {**cached, "cache_status": "hit"}
    reads, snapshots = set(), {}
    token = _READS.set(reads)
    snapshot_token = _SNAPSHOTS.set(snapshots)
    try:
        bundle, _field_name, values = _source(root, source_field)
        outputs = _op_values(root, op, values, params)
    finally:
        _READS.reset(token)
        _SNAPSHOTS.reset(snapshot_token)
    if {source: _sha(_data_path(root, source)) for source in snapshots} != snapshots:
        raise ValueError("派生期间输入发生改变，请重新规划")
    out_path = root / "figures" / "data" / "derived" / f"{name}.npz"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_path, **outputs)
    source_path = root / "figures" / "data" / f"{bundle}.npz"
    entry = {
        "path": f"figures/data/derived/{name}.npz",
        "generated_by": "derive_views",
        "op": op,
        "params": params,
        "source": source_field,
        "source_hash": _sha(source_path),
        "dependency_hashes": snapshots,
        "cache_key": _cache_key(op, source_field, params, snapshots),
        "code_fingerprint": _code_fingerprint(),
        "output_hash": _sha(out_path),
        "fields": sorted(outputs),
        "field_metadata": field_metadata(outputs),
        "audit_scope": "derived",
        "cited": False,
    }
    manifest_path = root / MANIFEST_REL
    manifest = _load(manifest_path, {}) or {}
    entries = manifest.get("entries")
    if not isinstance(entries, dict):
        entries = {}
    entries[name] = entry
    _write(manifest_path, {"schema_version": 1, "entries": entries})
    return {**entry, "cache_status": "rebuilt"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--name", required=True)
    ap.add_argument("--op", required=True, choices=OPS)
    ap.add_argument("--source", required=True, help="bundle:field")
    ap.add_argument("--params", default="{}")
    args = ap.parse_args(argv)
    try:
        params = json.loads(args.params)
        if not isinstance(params, dict):
            raise ValueError("--params 必须是 JSON object")
        entry = derive(args.root, args.name, args.op, args.source, params)
    except (OSError, ValueError, KeyError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(entry, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
