# -*- coding: utf-8 -*-
"""Caption numbers: declared values are re-computed, undeclared ones warn.

O2 rule: only "number + unit" tokens are scanned, using the unit whitelist in
``config/figure_contract.json``.  A declared value that does not match the
derived field is a hard failure; an undeclared caption number is a warning for
⑧'s final review.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[2]
NUMBER = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?")


def _load(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _units(root: Path) -> list[str]:
    contract = _load(root / "config" / "figure_contract.json", {}) or {}
    return [str(x) for x in (contract.get("caption_units") or [])]


def _caption_numbers(text: str, units: list[str]) -> list[tuple[str, str]]:
    out = []
    if not units:
        return out
    pattern = re.compile(
        r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)\s*("
        + "|".join(re.escape(unit) for unit in sorted(units, key=len, reverse=True))
        + r")(?![A-Za-z])")
    for value, unit in pattern.findall(str(text or "")):
        out.append((value, unit))
    return out


def _derived_value(root: Path, field: str) -> float | None:
    manifest = _load(root / "figures" / "derived_manifest.json", {}) or {}
    entry = (manifest.get("entries") or {}).get(field)
    if not isinstance(entry, dict):
        return None
    path = root / str(entry.get("path") or "")
    if not path.is_file():
        return None
    with np.load(path) as npz:
        if "value" not in npz.files:
            return None
        values = np.asarray(npz["value"], float)
        if values.size == 1:
            return float(values.reshape(-1)[0])
    return None


def check(root: str | Path = PROJECT) -> dict:
    root = Path(root)
    units = _units(root)
    issues: list[str] = []
    advisories: list[str] = []
    metas = sorted((root / "figures").glob("*.meta.json"))
    checked = 0
    for path in metas:
        meta = _load(path, {}) or {}
        caption = str(meta.get("caption") or "")
        if not caption:
            continue
        checked += 1
        declared = meta.get("cited_fields") or []
        declared_pairs = set()
        for item in declared:
            if not isinstance(item, dict):
                continue
            field = str(item.get("field") or "")
            value = item.get("value")
            unit = str(item.get("unit") or "")
            if not field or value is None:
                issues.append(f"{path.stem}: cited_fields 缺 field/value")
                continue
            declared_pairs.add((str(value), unit))
            derived = _derived_value(root, field)
            if derived is not None:
                try:
                    declared_float = float(value)
                except (TypeError, ValueError):
                    issues.append(f"{path.stem}: {field} 的声明值不是数字")
                    continue
                if abs(declared_float - derived) > 1e-9:
                    issues.append(
                        f"{path.stem}: caption 声明 {field}={declared_float}，"
                        f"派生字段重算为 {derived}（算错是硬失败）")
        for value, unit in _caption_numbers(caption, units):
            if (value, unit) not in declared_pairs:
                advisories.append(
                    f"{path.stem}: caption 的 {value} {unit} 未在 cited_fields 声明；"
                    "⑧ 终审确认来源")
    return {"checker": "caption_numbers", "issues": issues,
            "advisories": advisories, "counts": {"metas": checked},
            "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=PROJECT)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    result = check(args.root)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("PASS" if result["ok"] else "FAIL")
        for issue in result["issues"]:
            print(" -", issue)
        for advisory in result["advisories"]:
            print(" ~", advisory)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
