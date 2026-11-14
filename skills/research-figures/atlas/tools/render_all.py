# -*- coding: utf-8 -*-
"""Run every figure.py in one kind (or all), isolating failures."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def figure_scripts(kind: str):
    if kind in {"all", "data"}:
        roots = [ROOT / "figures" / "data"]
    else:
        raise SystemExit(f"unknown kind: {kind}")
    for base in roots:
        for path in sorted(base.glob("*/figure.py")):
            yield path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kind", default="all",
                    choices=["all", "data"])
    ap.add_argument("--id", action="append", default=None,
                    help="only this folder id (repeatable)")
    args = ap.parse_args()
    wanted = set(args.id or [])
    failures = []
    total = 0
    for script in figure_scripts(args.kind):
        fid = script.parent.name
        if wanted:
            import json
            data = json.loads((script.parent / "manifest.json").read_text(encoding="utf-8-sig"))
            names = {fid, data.get("id", ""), data.get("index", ""), data.get("name", "")}
            if not (names & wanted):
                continue
        total += 1
        print(f"[{total}] {script.relative_to(ROOT)}", flush=True)
        proc = subprocess.run([sys.executable, str(script)], cwd=str(ROOT),
                              capture_output=True, text=True)
        if proc.returncode:
            failures.append((fid, proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "rc!=0"))
            print("   FAIL", failures[-1][1])
    print(f"\n{total - len(failures)}/{total} ok")
    for fid, msg in failures:
        print(" -", fid, msg)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
