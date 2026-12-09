# -*- coding: utf-8 -*-
"""`python -m lib.gate` 的入口：列登记表、跑一步、单跑一条、校验登记表本身。

退出码：`0` = 这一步通过；`1` = 不通过（含不可用项、含空闸）；`2` = 用法/登记表坏了。
"""
from __future__ import annotations

import argparse
import json
import sys

from . import report as _report
from . import runner as _runner
from .specs import CHECKER_SPECS, TOOL, spec_by_name, specs_for_step, steps, validate


def _configure_stdout():
    """Windows 控制台默认 GBK，中文诊断会在 print 时变成 traceback。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _json(payload):
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _cmd_list(args):
    if args.json:
        _json({"steps": [{"step": step, "specs": [s.name for s in specs_for_step(step)]}
                         for step in steps()]})
        return 0
    print(f"登记 {len(CHECKER_SPECS)} 条，覆盖 {len(steps())} 个 step：")
    for step in steps():
        names = [s.name for s in specs_for_step(step)]
        print(f"  {step:<12} {'、'.join(names)}")
    print(f"\n单条查：python -m lib.gate one <name>；整步跑：python -m lib.gate run --step <step>")
    return 0


def _cmd_verify(args):
    problems = validate(args.root)
    if args.json:
        _json({"ok": not problems, "problems": problems})
        return 0 if not problems else 2
    if problems:
        print("登记表有问题：")
        for item in problems:
            print("  ✗ " + item)
        return 2
    print(f"登记表自洽：{len(CHECKER_SPECS)} 条指向的脚本/模块都在，退出码表无未知状态")
    return 0


def _emit(args, payload, text):
    if args.json:
        _json(payload)
    else:
        print(text)


def _run(step, args):
    if step not in steps():
        print(f"未知 step：{step}（用 python -m lib.gate list 查）")
        return 2
    ctx = _runner.context(args.root, args.python)
    if args.specs:
        try:
            picked = tuple(spec_by_name(name, step) for name in args.specs)
        except KeyError as exc:
            print(f"未知检查器：{exc.args[0]}（用 python -m lib.gate list 查名字）")
            return 2
        rows, mutating = _runner.run_step(step, ctx, include_mutating=args.include_mutating,
                                          specs=picked)
    else:
        rows, mutating = _runner.run_step(step, ctx, include_mutating=args.include_mutating)
    summary = _report.summarize(rows, mutating)
    payload = {"step": step, "root": str(ctx["root"]), "python": ctx["python"],
               "summary": summary, "results": rows}
    _emit(args, payload, _report.render_text(step, rows, summary))
    return 0 if summary["pass"] else 1


def _cmd_run(args):
    if args.step:
        return _run(args.step, args)
    root = args.root
    ctx = _runner.context(root, args.python)
    wanted = [s for s in steps() if s != TOOL]
    blocks, worst = {}, 0
    for step in wanted:
        rows, mutating = _runner.run_step(step, ctx, include_mutating=args.include_mutating)
        summary = _report.summarize(rows, mutating)
        blocks[step] = {"summary": summary, "results": rows}
        worst = worst or (0 if summary["pass"] else 1)
    if args.json:
        _json({"root": str(ctx["root"]), "steps": blocks})
    else:
        for step in wanted:
            print(_report.render_text(step, blocks[step]["results"], blocks[step]["summary"]))
            print()
        print("全表判定：" + ("通过" if not worst else "不通过"))
    return worst


def _cmd_one(args):
    try:
        spec = spec_by_name(args.name, args.step)
    except KeyError:
        print(f"未知检查器：{args.name}（用 python -m lib.gate list 查名字）")
        return 2
    ctx = _runner.context(args.root, args.python)
    row = _runner.run_one(spec, ctx)
    summary = _report.summarize([row])
    payload = {"step": spec.step, "summary": summary, "results": [row]}
    _emit(args, payload, _report.render_text(spec.step, [row], summary))
    return 0 if summary["pass"] else 1


def main(argv=None):
    _configure_stdout()
    ap = argparse.ArgumentParser(description="质检器契约层：按登记表跑检查器并归一结果")
    ap.add_argument("--root", default=".", help="项目根（默认当前目录）")
    ap.add_argument("--python", default=None, help="用哪个解释器跑检查器（默认当前解释器）")
    ap.add_argument("--json", action="store_true", help="只输出机器可读 JSON")
    sub = ap.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="列出登记表")
    sub.add_parser("verify", help="校验登记表本身：脚本/模块都在、退出码表无未知状态")
    run = sub.add_parser("run", help="跑一步（不给 --step 就跑全部非 tool 步）")
    run.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                     help="同全局 --json（放在子命令后也行）")
    run.add_argument("--step", default=None)
    run.add_argument("--include-mutating", action="store_true",
                     help="连改写工作区的检查器一起跑（默认跳过）")
    run.add_argument("--specs", nargs="*", default=None, help="只跑这几条（按名字）")
    one = sub.add_parser("one", help="单跑一条")
    one.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                     help="同全局 --json（放在子命令后也行）")
    one.add_argument("--step", default=None, help="同名检查器的 step（如 check_skeleton.py）")
    one.add_argument("name")
    args = ap.parse_args(argv)
    if args.action == "list":
        return _cmd_list(args)
    if args.action == "verify":
        return _cmd_verify(args)
    if args.action == "run":
        return _cmd_run(args)
    return _cmd_one(args)


if __name__ == "__main__":
    raise SystemExit(main())
