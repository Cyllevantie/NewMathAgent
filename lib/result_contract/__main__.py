import argparse
import json
from pathlib import Path
from .core import build, export, report, validate
from .execution import execute


def main():
    parser = argparse.ArgumentParser(description="Source-bound metrics and independent validation")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("build")
    sub.add_parser("export")
    validate_cmd = sub.add_parser("validate")
    validate_cmd.add_argument("--no-write", action="store_true", help="Check without replacing the frozen U3 receipt")
    run = sub.add_parser("execute")
    run.add_argument("--spec", default="results/metric-spec.json")
    run.add_argument("--registry", default="results/registry.json")
    check = sub.add_parser("audit")
    check.add_argument("--rendered", action="store_true")
    args = parser.parse_args()
    if args.action == "build": build(args.root)
    elif args.action == "export": export(args.root)
    elif args.action == "validate":
        result = validate(args.root, write_receipt=not args.no_write)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return result["status"] != "PASS"
    elif args.action == "execute":
        result = execute(args.root, args.spec, registry_path=args.registry)
        print(json.dumps({"execution_id": result["execution"]["execution_id"], "status": "PASS"}))
    else:
        result = report(args.root, rendered=args.rendered)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return result["status"] not in {"PASS", "ADVISORY"}
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
