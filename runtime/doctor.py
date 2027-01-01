"""CLI wrapper for environment diagnostics delegating to core.runner.doctor."""

from __future__ import annotations

import argparse
import json
import sys

from core.runner.doctor import run_doctor


def main(argv: list[str] | None = None) -> int:
    """Run environment diagnostics from the command line."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="NewMathAgent 环境健康检查")
    ap.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    ap.add_argument("--deep", action="store_true", help="执行真实打印与 XeLaTeX 编译自检")
    args = ap.parse_args(argv)
    report = run_doctor(deep=args.deep)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        icons = {"ok": "[OK]  ", "warn": "[WARN]", "fail": "[FAIL]"}
        print(f"NewMathAgent 环境自检 (根目录: {report['app_root']})")
        for row in report["checks"]:
            print(f"  {icons[row['status']]} {row['label']}: {row['detail']}")
            if row["hint"]:
                print(f"         -> {row['hint']}")
        print(f"总体状态: {report['overall'].upper()}")
    return 0 if report["ok"] else 1


__all__ = ["main", "run_doctor"]


if __name__ == "__main__":
    raise SystemExit(main())
