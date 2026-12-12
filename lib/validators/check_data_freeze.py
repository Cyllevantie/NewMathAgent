# -*- coding: utf-8 -*-
"""Verify frozen data dependencies before rendering figures."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))
from lib.visualization.robustness_source import FREEZE as FREEZE_REL, source_references
SECTIONS = ("source_hash", "derived_contract", "transform_code",
            "robustness_outputs", "robustness_evidence")


def _load(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _hash_matches(root: Path, rel: str, expected: str) -> list[str]:
    path = (root / str(rel)).resolve()
    if not path.is_relative_to(root.resolve()):
        return [f"冻结清单路径超出工作目录：{rel}"]
    if not path.is_file():
        return [f"{rel} 不存在（冻结清单登记了它）"]
    expected = str(expected or "").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        return [f"{rel} 的 sha256 缺失或格式非法（冻结清单必须写完整哈希）"]
    actual = _sha(path)
    if actual != expected.lower():
        return [f"{rel} 的 sha256 与冻结清单不一致（数据/代码已变，拒绝渲染）"]
    return []


def check(root: str | Path = PROJECT) -> dict:
    root = Path(root)
    path = root / FREEZE_REL
    if not path.is_file():
        return {"checker": "data_freeze",
                "issues": [f"{FREEZE_REL} 缺失：U3 稳健性实验后必须签署数据冻结"],
                "counts": {}, "ok": False}
    data = _load(path, {})
    if not isinstance(data, dict):
        return {"checker": "data_freeze", "issues": [f"{FREEZE_REL} 不可读"],
                "counts": {}, "ok": False}
    issues: list[str] = []
    counts: dict[str, int] = {}
    documents = [root / "reports/figure_map.json", *(root / "figures/spec").glob("*.json")]
    references = [ref for document in documents
                  for ref in source_references(_load(document, {}))]
    counts["robustness_source_refs"] = len(references)
    if references:
        for section, relative in (("source_hash", "reports/CLAIMS.json"),
                                  ("robustness_outputs", "reports/ROBUSTNESS_OUTPUTS.json"),
                                  ("robustness_evidence", "reports/ROBUSTNESS_EVIDENCE.json")):
            records = data.get(section)
            if not isinstance(records, dict) or relative not in records:
                issues.append(f"⑥来源启用时 {section} 必须登记 {relative}")
    source = data.get("source_hash") or {}
    if not isinstance(source, dict) or not source:
        issues.append("source_hash 必须是非空对象（源 bundle/results 的 sha256）")
    else:
        for required in ("results/registry.json", "results/validation.json",
                         "reports/CLAIMS.json", "reports/ROBUSTNESS_REPORT.md"):
            if required not in source:
                issues.append(f"source_hash 必须绑定 {required}")
    registry = _load(root / "results/registry.json")
    if (not isinstance(registry, dict) or not data.get("metrics")
            or data["metrics"] != registry.get("metrics")):
        issues.append("冻结指标与登记表不一致")
    for section in ("derived_contract", "transform_code",
                    "robustness_outputs", "robustness_evidence"):
        value = data.get(section)
        if value is None:
            continue
        if not isinstance(value, dict):
            issues.append(f"{section} 必须是对象")
            continue
        for rel, expected in value.items():
            issues.extend(_hash_matches(root, rel, str(expected)))
            counts[section] = counts.get(section, 0) + 1
    for rel, expected in source.items() if isinstance(source, dict) else []:
        issues.extend(_hash_matches(root, rel, str(expected)))
        counts["source_hash"] = counts.get("source_hash", 0) + 1
    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        issues.append("claims 必须是非空数组（冻结时认证的 claim ids）")
    return {"checker": "data_freeze", "issues": issues, "counts": counts,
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
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
