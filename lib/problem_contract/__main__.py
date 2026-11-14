# -*- coding: utf-8 -*-
"""``python -m lib.problem_contract --root . --stage code|audit|...``"""
from __future__ import annotations

import argparse
import json
import sys

from .core import STAGES, validate


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate reports/PROBLEM_CONTRACT.json against the current run")
    parser.add_argument("--root", default=".")
    parser.add_argument("--stage", default="all", choices=STAGES)
    parser.add_argument("--contract", default=None,
                        help="override contract path (default reports/PROBLEM_CONTRACT.json)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    issues = validate(args.root, args.stage, args.contract)
    hard = [item for item in issues if item["severity"] == "hard"]
    if args.json:
        print(json.dumps({"stage": args.stage, "ok": not hard, "issues": issues},
                         ensure_ascii=False, indent=2))
    else:
        if not issues:
            print(f"problem contract: PASS ({args.stage})")
        for item in issues:
            print(f"[{item['severity']}/{item['target']}] {item['id']}: {item['evidence']}")
            print(f"  fix: {item['fix']}")
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
