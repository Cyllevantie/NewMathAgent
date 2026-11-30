# -*- coding: utf-8 -*-
"""Verify derived views: whitelist, source hash, code fingerprint, rerun.

A derived array is only a view of an audited bundle.  The checker never
re-runs a model: it re-applies the recorded op to the recorded source and
compares the result with the stored npz.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import derive_views  # noqa: E402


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


def check(root: str | Path, *, names=None) -> dict:
    root = Path(root)
    manifest = _load(root / derive_views.MANIFEST_REL, {}) or {}
    entries = manifest.get("entries") if isinstance(manifest, dict) else {}
    if not isinstance(entries, dict):
        entries = {}
    issues: list[str] = []
    selected = set(names) if names is not None else None
    if selected is not None:
        issues.extend(f"{name}: 派生条目缺失" for name in sorted(selected - set(entries)))
        entries = {name: entry for name, entry in entries.items() if name in selected}
    code = derive_views._code_fingerprint()
    for name, entry in sorted(entries.items()):
        if not isinstance(entry, dict):
            issues.append(f"{name}: 条目必须是对象")
            continue
        path = root / str(entry.get("path") or "")
        if not path.is_file():
            issues.append(f"{name}: 派生文件不存在 {entry.get('path')}")
            continue
        if entry.get("output_hash") and _sha(path) != entry["output_hash"]:
            issues.append(f"{name}: 派生文件被改动（output_hash 不一致）")
        if entry.get("code_fingerprint") and entry["code_fingerprint"] != code:
            issues.append(f"{name}: derive_views.py 已变，派生结果需重跑")
        if entry.get("op") not in derive_views.OPS:
            issues.append(f"{name}: 算子 {entry.get('op')!r} 不在白名单")
            continue
        try:
            bundle, field, source = derive_views._source(
                root, str(entry.get("source") or ""))
        except (OSError, ValueError) as exc:
            issues.append(f"{name}: source 不可用：{exc}")
            continue
        source_path = root / "figures" / "data" / f"{bundle}.npz"
        if entry.get("source_hash") and _sha(source_path) != entry["source_hash"]:
            issues.append(f"{name}: source bundle 已变（source_hash 不一致）")
        try:
            expected = derive_views._op_values(
                root, str(entry["op"]), source, dict(entry.get("params") or {}))
        except (OSError, ValueError, KeyError) as exc:
            issues.append(f"{name}: 重跑算子失败：{exc}")
            continue
        with np.load(path) as npz:
            stored = {key: npz[key] for key in npz.files}
        for key, value in expected.items():
            if key not in stored:
                issues.append(f"{name}: 输出缺数组 {key!r}")
            elif not np.array_equal(np.asarray(value), np.asarray(stored[key])):
                issues.append(f"{name}: 数组 {key!r} 与重跑结果不一致")
    return {"checker": "derived_data", "issues": issues, "counts": {
        "entries": len(entries)}, "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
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
