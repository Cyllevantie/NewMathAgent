#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Check that the synth registry matches the map and candidate pool."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_synth_registry as R  # noqa: E402


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _root_from(map_path: str | Path) -> Path:
    return Path(map_path).resolve().parent.parent


def check(map_path: str | Path) -> dict:
    root = _root_from(map_path)
    built = R.build(root)
    issues = list(built.get("issues") or [])
    path = root / R.REGISTRY_REL
    on_disk = _load(path)
    entries = built.get("entries") or []
    if entries:
        if not isinstance(on_disk, dict):
            issues.append(f"缺少 {R.REGISTRY_REL.as_posix()}；先运行 "
                          "build_synth_registry.py --write")
        else:
            disk_entries = on_disk.get("entries")
            if not isinstance(disk_entries, list):
                issues.append(f"{R.REGISTRY_REL.as_posix()} 缺 entries")
            elif disk_entries != entries:
                issues.append(f"{R.REGISTRY_REL.as_posix()} 与当前 IR 不一致")
            if (on_disk.get("summary") or {}) != (built.get("summary") or {}):
                issues.append(f"{R.REGISTRY_REL.as_posix()} summary 过期")
    elif isinstance(on_disk, dict) and on_disk.get("entries"):
        issues.append(f"{R.REGISTRY_REL.as_posix()} 有过期条目，当前没有 synth")
    return {"checker": "synthesis_registry", "issues": issues,
            "counts": built.get("summary") or {},
            "issue_count": len(issues), "ok": not issues}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True, dest="map_path")
    ap.add_argument("--claims", help="ignored; gate passes a common CLI")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    result = check(args.map_path)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    elif not args.quiet:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
