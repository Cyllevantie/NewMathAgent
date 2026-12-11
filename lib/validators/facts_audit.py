"""Three-way numerical reconciliation across results/registry.json, DATA_FREEZE.json, and paper/*.tex."""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)(?![A-Za-z0-9_])")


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
        if "value" in obj and isinstance(obj["value"], (int, float)) and not isinstance(obj["value"], bool):
            key = prefix or "value"
            out[key] = float(obj["value"])
            return out
        for k, v in obj.items():
            if k in ("schema_version", "updated_at", "meta", "sha256", "timestamp"):
                continue
            nxt = f"{prefix}.{k}" if prefix else str(k)
            out.update(_flatten_numeric_leaves(v, nxt))
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        if prefix:
            out[prefix] = float(obj)
    return out


def _numbers_match(a: float, b: float, rel_tol: float = 0.01, abs_tol: float = 1e-4) -> bool:
    if not (math.isfinite(a) and math.isfinite(b)):
        return False
    return abs(a - b) <= max(abs_tol, rel_tol * max(abs(a), abs(b)))


def _extract_paper_numbers(paper_dir: Path) -> list[float]:
    if not paper_dir.is_dir():
        return []
    nums: list[float] = []
    for tex in sorted(paper_dir.rglob("*.tex")):
        text = tex.read_text(encoding="utf-8-sig", errors="replace")
        cleaned = "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in text.splitlines())
        for m in _NUM_RE.finditer(cleaned):
            try:
                val = float(m.group(1))
                if math.isfinite(val):
                    nums.append(val)
            except ValueError:
                continue
    return nums


def audit_facts(work_root: Path, *, rel_tol: float = 0.015) -> dict[str, Any]:
    """Reconcile numeric metrics across results/registry.json, reports/DATA_FREEZE.json, and paper/*.tex."""
    root = work_root.resolve()
    reg_raw = _read_json(root / "results" / "registry.json")
    freeze_raw = _read_json(root / "reports" / "DATA_FREEZE.json")
    paper_nums = _extract_paper_numbers(root / "paper")

    reg_map: dict[str, float] = {}
    if isinstance(reg_raw, dict):
        bucket = reg_raw.get("results") if isinstance(reg_raw.get("results"), dict) else reg_raw.get("metrics") or reg_raw
        reg_map = _flatten_numeric_leaves(bucket)

    freeze_map: dict[str, float] = {}
    if isinstance(freeze_raw, dict):
        bucket = freeze_raw.get("metrics") or freeze_raw.get("results") or freeze_raw.get("facts") or freeze_raw
        freeze_map = _flatten_numeric_leaves(bucket)

    issues: list[str] = []
    advisories: list[str] = []

    shared_keys = sorted(set(reg_map) & set(freeze_map))
    for key in shared_keys:
        if not _numbers_match(reg_map[key], freeze_map[key], rel_tol=rel_tol):
            issues.append(f"三方对账冲突 `{key}`: registry={reg_map[key]} vs DATA_FREEZE={freeze_map[key]}")

    # Check whether key frozen metrics appear (within rounding tolerance) in paper prose/tables.
    target_metrics = freeze_map or reg_map
    matched_in_paper = 0
    if paper_nums and target_metrics:
        for key, val in sorted(target_metrics.items()):
            found = any(
                _numbers_match(val, pn, rel_tol=max(rel_tol, 0.02), abs_tol=0.05)
                or _numbers_match(val * 100.0, pn, rel_tol=0.02, abs_tol=0.05)
                for pn in paper_nums
            )
            if found:
                matched_in_paper += 1
            else:
                advisories.append(f"关键指标 `{key}={val}` 未在论文正文/表格中检索到对应数值")

    status = "FAIL" if issues else ("ADVISORY" if advisories else "PASS")
    return {
        "check": "facts_audit",
        "status": status,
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
