# -*- coding: utf-8 -*-
"""Check minimum drawable evidence without mixing unrelated evidence sets."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[2]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))
from lib.visualization.event_contract import event_issues, evidence_set_issues


def _load(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _contract(root: Path) -> dict:
    return _load(root / "config" / "figure_contract.json", {}) or {}


def _bundle(root: Path, name: str) -> dict:
    directory = (root / "figures" / "data").resolve()
    path = (directory / f"{name}.npz").resolve()
    if not path.is_relative_to(directory):
        raise ValueError("bundle 必须在 figures/data 内")
    if not path.is_file():
        return {}
    with np.load(path) as npz:
        return {key: npz[key] for key in npz.files}


def _unique(values) -> list:
    out = []
    for value in values:
        if value not in out:
            out.append(value)
    return out


def _apply_filter(data: dict, flt: dict | None) -> dict:
    if not isinstance(flt, dict):
        return data
    fname = flt.get("field")
    if not fname or str(fname) not in data:
        return data
    arr = np.asarray(data[str(fname)])
    if arr.ndim != 1:
        return data
    if "equals" in flt:
        mask = arr == flt["equals"]
    elif "in" in flt:
        vals = flt["in"] if isinstance(flt["in"], (list, tuple, set)) else [flt["in"]]
        mask = np.isin(arr, list(vals))
    elif "not_equals" in flt:
        mask = arr != flt["not_equals"]
    else:
        return data
    n = len(arr)
    return {
        k: (v[mask] if isinstance(v, np.ndarray) and v.ndim == 1 and len(v) == n else v)
        for k, v in data.items()
    }


def _structure_stats(root: Path, bundle: str, structure: dict, *, flt: dict | None = None) -> dict:
    data = _apply_filter(_bundle(root, bundle), flt)
    kind = str(structure.get("kind") or "")

    def field(name):
        value = structure.get(name)
        return data.get(str(value)) if value is not None else None

    stats = {"kind": kind}
    if kind in ("grid", "response_surface"):
        x, y = field("x"), field("y")
        if x is not None:
            stats["grid"] = True
            stats["grid_cols"] = len(np.unique(x))
            stats["ordered_points"] = len(x)
        if y is not None:
            stats["grid_rows"] = len(np.unique(y))
    if kind in ("series", "event"):
        x = field("x")
        if x is None:
            x = field("time")
        if x is not None:
            stats["ordered_points"] = len(np.unique(x))
            stats["resolutions"] = len(np.unique(x))
    if kind in ("distribution", "groups", "ranking", "composition"):
        group = field("group")
        if group is None:
            group = field("category")
        if group is not None:
            names = _unique(group)
            stats["groups"] = len(names)
            stats["items"] = len(names)
            stats["perturbation_levels"] = len(names)
            stats["resolutions"] = len(names)
            value = field("value")
            if value is not None and len(value) == len(group):
                sizes = [int(np.sum(np.asarray(group) == name)) for name in names]
                stats["per_group"] = min(sizes) if sizes else 0
    if kind == "paired":
        group = field("group")
        if group is not None:
            stats["groups"] = len(_unique(group))
        stats["value_fields"] = sum(
            1 for key in ("a", "b") if structure.get(key))
        lengths = []
        for key in ("a", "b"):
            name = structure.get(key)
            if name and str(name) in data:
                lengths.append(len(data[str(name)]))
        stats["pairs"] = min(lengths) if lengths else 0
    if kind == "matrix":
        rows, columns = field("row"), field("column")
        if rows is not None:
            stats["grid_rows"] = len(rows)
        if columns is not None:
            stats["grid_cols"] = len(columns)
        if rows is not None and columns is not None:
            stats["rows"], stats["cols"] = len(rows), len(columns)
    if kind == "geometry":
        stats["geometry"] = True
        stats["geometry_or_labels"] = True
    if kind == "event":
        level = structure.get("level")
        stats["level"] = level is not None
        value = field("field")
        if value is None:
            value = field("value")
        if value is not None and level is not None:
            lo, hi = float(np.nanmin(value)), float(np.nanmax(value))
            stats["crossing"] = lo <= float(level) <= hi
    if structure.get("kind") == "composition":
        group = field("group")
        if group is None:
            group = field("category")
        value = field("value")
        parts = len(_unique(group)) if group is not None else (
            len(np.asarray(value).ravel()) if value is not None else 0
        )
        summable = False
        if parts >= 2 and value is not None:
            arr = np.asarray(value)
            if not np.iscomplexobj(arr) and arr.ndim == 1 and arr.size > 0:
                if group is None or len(arr) == len(group):
                    try:
                        farr = np.asarray(arr, dtype=float)
                        if (np.all(np.isfinite(farr))
                                and np.all(farr >= -1e-12)
                                and float(np.sum(farr)) > 0.0):
                            summable = True
                    except (TypeError, ValueError):
                        summable = False
        stats["parts"] = parts
        stats["summable"] = summable
    return stats


def _evidence(root: Path, ref: dict, figures: dict) -> tuple[dict, dict, dict]:
    """Return one declared structure and its own statistics and metadata."""
    bundle = str(ref.get("bundle") or "")
    entry = figures.get(bundle) or {}
    structures = [s for s in entry.get("structures") or [] if isinstance(s, dict)]
    structure = next((s for s in structures
                      if str(s.get("kind")) == str(ref.get("structure"))), None)
    if structure is None:
        structure = {"kind": str(ref.get("structure") or "")}
    stats = _structure_stats(root, bundle, structure, flt=ref.get("filter"))
    return stats, structure, entry


def _concat_grouped(root: Path, claim: dict, group: dict, figures: dict) -> dict:
    """Combine explicitly compatible rows, rejecting duplicate sample identities."""
    references = claim.get("evidence_refs") or []
    grouped, units, observations, identities = [], set(), set(), set()
    identity_kinds, group_kinds = set(), set()
    for index in group["refs"]:
        ref = references[index]
        if not isinstance(ref, dict):
            raise ValueError("合并引用必须是对象")
        _, structure, entry = _evidence(root, ref, figures)
        if structure.get("kind") not in {"distribution", "groups"}:
            raise ValueError("concat_grouped 仅支持分组观测")
        data = _bundle(root, str(ref.get("bundle") or ""))
        group_name = structure.get("group") or structure.get("category")
        value_name, identity_name = structure.get("value"), group["sample_id"]
        if not all(name in data for name in (group_name, value_name, identity_name)):
            raise ValueError("合并数据缺组、观测值或样本身份字段")
        names, values, ids = (np.asarray(data[name]) for name in
                              (group_name, value_name, identity_name))
        if (any(array.ndim != 1 for array in (names, values, ids))
                or not len(names) or not (len(names) == len(values) == len(ids))):
            raise ValueError("合并字段必须是一维、非空、等长数组")
        if np.iscomplexobj(values) or not np.all(np.isfinite(np.asarray(values, dtype=float))):
            raise ValueError("合并观测值必须有限，缺失处理应在数据层声明")
        identity_kinds.add(ids.dtype.kind)
        group_kinds.add(names.dtype.kind)
        meta = entry.get("fields") or {}
        unit = str((meta.get(value_name) or {}).get("unit") or "").strip()
        observation = str((entry.get("statistics") or {}).get("unit") or "").strip()
        if not unit or not observation:
            raise ValueError("合并必须明确字段单位和观测单位")
        units.add(unit)
        observations.add(observation)
        for label, identity in zip(names.tolist(), ids.tolist()):
            if identity is None or not str(identity).strip():
                raise ValueError("合并样本身份不能为空")
            if isinstance(identity, float) and not np.isfinite(identity):
                raise ValueError("合并样本身份必须有限")
            key = (type(label).__name__, str(label), type(identity).__name__, str(identity))
            if key in identities:
                raise ValueError("同组样本身份重复，不能累计为独立观测")
            identities.add(key)
        grouped.extend(names.tolist())
    if len(units) != 1 or len(observations) != 1:
        raise ValueError("字段单位或观测单位不同，不能合并")
    if len(identity_kinds) != 1 or len(group_kinds) != 1:
        raise ValueError("组或样本身份类型不同，需先在数据层统一")
    names = _unique(grouped)
    sizes = [grouped.count(name) for name in names]
    return {"groups": len(names), "items": len(names),
            "perturbation_levels": len(names), "resolutions": len(names),
            "per_group": min(sizes) if sizes else 0}


def _event_data_issues(root: Path, claim: dict, figures: dict) -> list[str]:
    """Check sampled event records, units and window coverage only."""
    event = claim["event"]
    if event["evidence_status"] != "sufficient":
        return [f"event 证据为 {event['evidence_status']}，不能认证事件结论"]
    start, end = event["window"]["start"], event["window"]["end"]
    tolerance = 1e-9 * max(1.0, abs(start), abs(end))
    issues = []
    for ref in event["evidence_refs"]:
        bundle = ref["bundle"]
        data = _bundle(root, bundle)
        entry = figures.get(bundle) or {}
        metadata = entry.get("fields") or {}
        if not all(name in data for name in (ref["time"], ref["value"])):
            issues.append(f"event {bundle} 缺时间或数值字段")
            continue
        for key, declared in (("time", "time_unit"), ("value", "unit")):
            actual = str((metadata.get(ref[key]) or {}).get("unit") or "").strip()
            if actual != event[declared].strip():
                issues.append(f"event {bundle}:{ref[key]} 单位与 {declared} 不一致")
        if np.iscomplexobj(data[ref["time"]]) or np.iscomplexobj(data[ref["value"]]):
            issues.append(f"event {bundle} 时间和阈值观测必须为实数")
            continue
        times = np.asarray(data[ref["time"]], dtype=float)
        values = np.asarray(data[ref["value"]], dtype=float)
        if (times.ndim != 1 or values.ndim != 1 or len(times) < 2
                or len(times) != len(values) or not np.all(np.isfinite(times))
                or not np.all(np.isfinite(values)) or not np.all(np.diff(times) > 0)):
            issues.append(f"event {bundle} 必须提供有限、等长、严格递增的一维时间序列")
            continue
        if times[0] > start + tolerance or times[-1] < end - tolerance:
            issues.append(f"event {bundle} 未覆盖声明观察窗口")
            continue
        inside = (times >= start - tolerance) & (times <= end + tolerance)
        observed = values[inside]
        if len(observed) < 2:
            issues.append(f"event {bundle} 窗口内少于两个观测点")
            continue
        threshold = event["threshold"]
        if event["direction"] == "above":
            satisfied = observed > threshold if event["strict"] else observed >= threshold
        else:
            satisfied = observed < threshold if event["strict"] else observed <= threshold
        state = event["event_state"]
        if state == "occurred" and (satisfied[0] or not np.any(satisfied[1:])):
            issues.append(f"event {bundle} 采样值不支持窗口内由未满足到满足")
        elif state == "not_observed" and np.any(satisfied):
            issues.append(f"event {bundle} 存在满足阈值的记录，不能声明窗口内未观察到")
        elif state == "initially_satisfied":
            if abs(times[inside][0] - start) > tolerance or not satisfied[0]:
                issues.append(f"event {bundle} 起点记录不支持起点即满足")
    return issues


def _check_checks(checks: list[dict], stats: dict, mode: str) -> bool:
    results = []
    for check in checks:
        ok = True
        for key, expected in check.items():
            if isinstance(expected, bool):
                if key not in stats or bool(stats[key]) != expected:
                    ok = False
            elif key == "per_group":
                if int(stats.get("per_group") or 0) < int(expected):
                    ok = False
            elif key in ("ordered_points", "groups", "items", "pairs",
                         "grid_rows", "grid_cols", "parts",
                         "perturbation_levels", "resolutions"):
                if int(stats.get(key) or 0) < int(expected):
                    ok = False
            elif key in ("rows", "cols"):
                if int(stats.get(key) or stats.get(f"grid_{key}") or 0) < int(expected):
                    ok = False
            elif not stats.get(key):
                ok = False
        results.append(ok)
    return any(results) if mode == "any" else all(results)


def check(root: str | Path = PROJECT) -> dict:
    root = Path(root)
    claims_doc = _load(root / "reports" / "CLAIMS.json", {}) or {}
    manifest = _load(root / "figures" / "DATA_MANIFEST.json", {}) or {}
    table = _contract(root).get("claim_min_data") or {}
    figures = manifest.get("figures") if isinstance(manifest, dict) else {}
    if not isinstance(figures, dict):
        figures = {}
    claims = [c for c in (claims_doc.get("claims") or []) if isinstance(c, dict)]
    issues, advisories, counts = [], [], {"claims": len(claims)}
    for claim in claims:
        cid = str(claim.get("claim_id") or "")
        ctype = str(claim.get("claim_type") or "")
        rule = table.get(ctype)
        if not rule:
            issues.append(f"{cid}: claim_type {ctype!r} 没有 min_data 规则")
            continue
        declaration_issues = event_issues(claim) + evidence_set_issues(claim)
        if declaration_issues:
            issues.extend(f"{cid}: {message}" for message in declaration_issues)
            continue
        if "event" in claim:
            try:
                errors = _event_data_issues(root, claim, figures)
            except (OSError, ValueError, TypeError, KeyError) as exc:
                errors = [f"event 数据不可核验：{exc}"]
            issues.extend(f"{cid}: {message}" for message in errors)
            continue
        candidates = []
        for ref in claim.get("evidence_refs") or []:
            if not isinstance(ref, dict):
                continue
            try:
                stats, _, _ = _evidence(root, ref, figures)
                candidates.append(stats)
            except (OSError, ValueError, TypeError, IndexError) as exc:
                issues.append(f"{cid}: 单项证据不可读取：{exc}")
        for group in claim.get("evidence_sets") or []:
            try:
                candidates.append(_concat_grouped(root, claim, group, figures))
            except (OSError, ValueError, TypeError, KeyError) as exc:
                issues.append(f"{cid}: evidence_sets 不可合并：{exc}")
        min_rule = rule.get("min_drawable") or {}
        ok = any(_check_checks(min_rule.get("checks") or [], stats,
                              str(min_rule.get("mode") or "all"))
                 for stats in candidates)
        if not ok:
            issues.append(
                f"{cid}: 数据不满足 {ctype} 的 min_drawable（{rule.get('rule')}）；"
                f"独立证据集实测 {candidates}；④ 补数据或降级 claim")
        recommended = rule.get("recommended") or {}
        if recommended and not any(_check_checks([recommended], stats, "all")
                                   for stats in candidates):
            advisories.append(
                f"{cid}: 低于 recommended（{recommended}）；⑤ 写统计 caveat")
    return {"checker": "claim_data_sufficiency", "issues": issues,
            "advisories": advisories, "counts": counts, "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=PROJECT)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    result = check(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json
          else ("PASS" if result["ok"] else "FAIL"))
    for issue in result["issues"]:
        print(" -", issue)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
