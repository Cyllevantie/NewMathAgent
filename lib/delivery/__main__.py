"""CLI entry point for `python -m lib.delivery`: precheck, package, check, report, smoke."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from lib.visualization.evidence import write_json

from .checks import CandidateRejected, precheck_groups, report, require_compliant
from .core import (
    load_manifest,
    package,
    provisional_items,
    resolve_deliverables_dir,
)
from .support import build_support_archive


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="扁平产物目录（产物/）打包与合规校验")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="工作区 work/ 目录")
    parser.add_argument("--workspace-root", type=Path, default=None, help="工作区根目录（含 产物/）")
    parser.add_argument("--output-dir", default=None, help="覆盖产物输出目录（默认 <workspace_root>/产物）")
    parser.add_argument(
        "--ai-statement-mode",
        choices=("in_paper", "standalone_pdf", "both"),
        default=None,
        help="显式指定 AI 说明交付模式",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    pre = sub.add_parser("precheck", help="只读预检")
    pre.add_argument("--groups", default="", help="逗号分隔的预检分组")
    sub.add_parser("check", help="只读校验扁平 产物/ 结构")
    sub.add_parser("package", help="按清单打包至扁平 产物/")
    sub.add_parser("report", help="校验并写入 reports/DELIVERY_CHECK.json")
    sub.add_parser("smoke", help="校验并运行提交脚本冒烟检查")
    sub.add_parser("support", help="按模板生成可选支撑材料压缩包")
    args = parser.parse_args(argv)

    work_root = Path(args.root).resolve()
    ws_root = args.workspace_root.resolve() if args.workspace_root else None
    out_dir = resolve_deliverables_dir(work_root, output_dir=args.output_dir, workspace_root=ws_root)

    if args.action == "precheck":
        groups = precheck_groups(work_root)
        wanted = {x.strip() for x in str(args.groups or "").split(",") if x.strip()}
        picked = {k: v for k, v in groups.items() if not wanted or k in wanted}
        print(json.dumps(picked, ensure_ascii=False, indent=2))
        return 0 if not any(picked.values()) else 1

    if args.action == "support":
        try:
            result = build_support_archive(work_root)
        except ValueError as exc:
            print(json.dumps({"status": "FAIL", "issues": [str(exc)]}, ensure_ascii=False, indent=2))
            return 1
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.action == "package":
        try:
            items = (
                load_manifest(work_root)
                if (work_root / "reports/SUBMISSION_MANIFEST.json").is_file()
                else provisional_items(
                    work_root,
                    workspace_root=ws_root,
                    ai_statement_mode=args.ai_statement_mode,
                )
            )
            package(
                work_root,
                out_dir,
                items,
                workspace_root=ws_root,
                ai_statement_mode=args.ai_statement_mode,
                validate_candidate=lambda candidate: require_compliant(
                    work_root,
                    candidate,
                    items,
                    workspace_root=ws_root,
                    ai_statement_mode=args.ai_statement_mode,
                ),
            )
        except CandidateRejected as exc:
            print("产物候选包验收失败：")
            for issue in exc.issues:
                print("  ✗", issue)
            return 1
        except (OSError, ValueError) as exc:
            print(f"打包失败：{exc}")
            return 1
        print(f"已打包 → {out_dir}")
        return 0

    smoke_result = None
    if args.action == "smoke":
        from .smoke import smoke
        smoke_result = smoke(out_dir / "支持材料", python=sys.executable)

    result = report(
        work_root,
        out_dir,
        workspace_root=ws_root,
        ai_statement_mode=args.ai_statement_mode,
        smoke_result=smoke_result,
    )
    if args.action in {"report", "smoke"}:
        write_json(work_root / "reports/DELIVERY_CHECK.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    failed = result["status"] != "PASS" or (
        smoke_result is not None and smoke_result.get("status") != "PASS"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
