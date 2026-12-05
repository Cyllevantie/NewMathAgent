# -*- coding: utf-8 -*-
"""CLI for the language-neutral paper content plan."""
import argparse
import json
import sys
from pathlib import Path

from .core import content_issues, scaffold
from .terms import generate_terms

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build/check the English paper content plan")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="action", required=True)
    build = sub.add_parser("scaffold", help="write reports/PAPER_CONTENT_PLAN.json from claims/figures")
    build.add_argument("--force", action="store_true", help="overwrite an existing plan")
    terms = sub.add_parser("terms", help="merge English notation/data terms into PAPER_TERMS.json")
    terms.add_argument("--force", action="store_true", help="replace existing hand-authored terms")
    check = sub.add_parser("check", help="read-only content-plan / term / figure-language check")
    check.add_argument("--stage", choices=("write", "format", "verify"), default="format")
    for command in (build, terms, check):
        command.add_argument("--root", type=Path, default=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.action == "scaffold":
            result = scaffold(root, force=args.force)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.action == "terms":
            result = generate_terms(root, force=args.force)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        issues = content_issues(root, stage=args.stage)
        print(json.dumps({"status": "PASS" if not issues else "FAIL", "issues": issues},
                         ensure_ascii=False, indent=2))
        return 0 if not issues else 1
    except ValueError as exc:
        print(json.dumps({"status": "FAIL", "issues": [str(exc)]}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
