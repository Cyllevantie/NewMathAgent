"""Three-way numerical reconciliation across results/registry.json, DATA_FREEZE.json, and paper/*.tex."""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

from lib.utils.tex import strip_tex_comments

_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)(?![A-Za-z0-9_])")
HIGH_PARAMETER_COUNT = 20


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _flatten_numeric_leaves(obj: Any, prefix: str = "") -> dict[str, float]:
    out: dict[str, float] = {}
    if isinstance(obj, dict):
        if "value" in obj:
            key = prefix or "value"
            value = obj["value"]
            try:
                out[key] = float(value) if not isinstance(value, bool) else math.nan
            except (TypeError, ValueError, OverflowError):
                out[key] = math.nan
            return out
        for k, v in obj.items():
            if k in ("schema_version", "updated_at", "meta", "sha256", "timestamp"):
                continue
            nxt = f"{prefix}.{k}" if prefix else str(k)
            out.update(_flatten_numeric_leaves(v, nxt))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            if isinstance(item, dict):
                item_id = item.get("id") or item.get("key") or item.get("metric_id") or item.get("name")
                if isinstance(item_id, str) and item_id.strip():
                    nxt = f"{prefix}.{item_id.strip()}" if prefix else item_id.strip()
                    if "value" in item:
                        value = item["value"]
                        try:
                            out[nxt] = float(value) if not isinstance(value, bool) else math.nan
                        except (TypeError, ValueError, OverflowError):
                            out[nxt] = math.nan
                    else:
                        rest = {k: v for k, v in item.items() if k not in ("id", "key", "metric_id", "name")}
                        out.update(_flatten_numeric_leaves(rest, nxt))
                    continue
            nxt = f"{prefix}[{idx}]" if prefix else f"[{idx}]"
            out.update(_flatten_numeric_leaves(item, nxt))
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        if prefix:
            out[prefix] = float(obj)
    return out


def _numbers_match(a: float, b: float, rel_tol: float = 0.01, abs_tol: float = 1e-4) -> bool:
    if not (math.isfinite(a) and math.isfinite(b)):
        return False
    return abs(a - b) <= max(abs_tol, rel_tol * max(abs(a), abs(b)))


def _extract_paper_numbers(paper_dir: Path) -> tuple[list[float], set[str]]:
    if not paper_dir.is_dir():
        return [], set()
    nums: list[float] = []
    keys = set()
    for tex in sorted(paper_dir.rglob("*.tex")):
        if tex.name == "result-values.tex" or {"base", "_base"}.intersection(tex.parts):
            continue
        text = tex.read_text(encoding="utf-8-sig", errors="replace")
        cleaned = strip_tex_comments(text)
        keys.update(re.findall(r"\\ResultValue\s*\{([A-Za-z][A-Za-z0-9_.-]*)\}", cleaned))
        for m in _NUM_RE.finditer(cleaned):
            try:
                val = float(m.group(1))
                if math.isfinite(val):
                    nums.append(val)
            except ValueError:
                continue
    return nums, keys


def audit_facts(work_root: Path, *, rel_tol: float = 0.015) -> dict[str, Any]:
    """Reconcile numeric metrics across results/registry.json, reports/DATA_FREEZE.json, and paper/*.tex."""
    root = work_root.resolve()
    reg_raw = _read_json(root / "results" / "registry.json")
    freeze_raw = _read_json(root / "reports" / "DATA_FREEZE.json")
    paper_nums, references = _extract_paper_numbers(root / "paper")

    reg_map: dict[str, float] = {}
    if isinstance(reg_raw, dict):
        bucket = reg_raw.get("results") if isinstance(reg_raw.get("results"), (dict, list)) else reg_raw.get("metrics")
        reg_map = _flatten_numeric_leaves(bucket)

    freeze_map: dict[str, float] = {}
    if isinstance(freeze_raw, dict):
        bucket = freeze_raw.get("metrics") or freeze_raw.get("results") or freeze_raw.get("facts")
        freeze_map = _flatten_numeric_leaves(bucket)

    issues: list[str] = []
    advisories: list[str] = []
    count = max(len(reg_map), len(freeze_map))
    for filename in ("TASK_CONTRACT.json", "MODEL_SKELETON.json"):
        declaration = _read_json(root / "reports" / filename)
        if isinstance(declaration, dict):
            parameters = declaration.get("parameters")
            if isinstance(parameters, (list, dict)):
                count = max(count, len(parameters))
            declared_count = declaration.get("parameter_count")
            if type(declared_count) is int:
                count = max(count, declared_count)
    strict = count >= HIGH_PARAMETER_COUNT

    shared_keys = sorted(set(reg_map) & set(freeze_map))
    if not shared_keys:
        issues.append("登记表与冻结表缺少可对账的公共指标")
    for key in sorted(set(reg_map) ^ set(freeze_map)):
        issues.append(f"指标 {key} 未在登记表与冻结表同时出现")
    for key in sorted(references - set(shared_keys)):
        issues.append(f"论文引用未登记的冻结指标 {key}")
    for key in shared_keys:
        if not _numbers_match(reg_map[key], freeze_map[key], rel_tol=rel_tol):
            issues.append(f"三方对账冲突 `{key}`: registry={reg_map[key]} vs DATA_FREEZE={freeze_map[key]}")

    # Check whether key frozen metrics appear (within rounding tolerance) in paper prose/tables.
    target_metrics = freeze_map or reg_map
    matched_in_paper = 0
    if target_metrics:
        for key, val in sorted(target_metrics.items()):
            found = key in references or (not strict and any(
                _numbers_match(val, pn, rel_tol=rel_tol, abs_tol=0.05)
                or _numbers_match(val * 100.0, pn, rel_tol=rel_tol, abs_tol=0.05)
                for pn in paper_nums
            ))
            if found:
                matched_in_paper += 1
            elif strict:
                issues.append(f"高参数题缺少冻结指标的显式引用：{key}")
            else:
                advisories.append(f"关键指标 `{key}={val}` 未在论文正文/表格中检索到对应数值")

    if target_metrics and not matched_in_paper:
        issues.append("论文没有引用任何冻结指标")
    status = "FAIL" if issues else ("ADVISORY" if advisories else "PASS")
    return {
        "check": "facts_audit",
        "status": status,
        "parameter_count": count,
        "strict": strict,
        "registry_count": len(reg_map),
        "freeze_count": len(freeze_map),
        "shared_checked": len(shared_keys),
        "paper_matched": matched_in_paper,
        "issues": issues,
        "advisories": advisories[:20],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Three-way numeric facts reconciliation")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--rel-tol", type=float, default=0.015)
    args = ap.parse_args(argv)
    rep = audit_facts(args.root, rel_tol=args.rel_tol)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
