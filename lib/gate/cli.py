"""Entry point for `python -m lib.gate`: list, verify, run by unit/step, or run one checker."""

from __future__ import annotations

import argparse
import json
import sys

from . import report as _report
from . import runner as _runner
from .specs import CHECKER_SPECS, TOOL, spec_by_name, specs_for_step, steps, validate


def _configure_stdout() -> None:
    """Force UTF-8 output on Windows consoles to preserve Chinese diagnostics."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _json(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _cmd_list(args: argparse.Namespace) -> int:
    if args.json:
        _json({
            "units": [
                {
                    "unit": unit,
                    "specs": [s.name for s in specs_for_step(unit)],
                    "candidate_deprecated": _runner.candidate_deprecated_for_step(unit),
                }
                for unit in steps()
            ]
        })
        return 0
    enabled_total = sum(len(specs_for_step(u)) for u in steps())
    disabled_total = len(CHECKER_SPECS) - enabled_total
    print(f"登记 {len(CHECKER_SPECS)} 条（启用 {enabled_total} / 候删打标 {disabled_total}），覆盖 {len(steps())} 个单元：")
    for unit in steps():
        names = [s.name for s in specs_for_step(unit)]
        dep = _runner.candidate_deprecated_for_step(unit)
        suffix = f"  [候删:{'、'.join(dep)}]" if dep else ""
        print(f"  {unit:<12} {'、'.join(names)}{suffix}")
    print("\n单条查：python -m lib.gate one <name>；整单元跑：python -m lib.gate run --unit <U1..U5>")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    problems = validate(args.root)
    if args.json:
        _json({"ok": not problems, "problems": problems})
        return 0 if not problems else 2
    if problems:
        print("登记表有问题：")
        for item in problems:
            print("  ✗ " + item)
        return 2
    print(f"登记表自洽：{len(CHECKER_SPECS)} 条指向的脚本/模块均存在，退出码表无未知状态")
    return 0


def _emit(args: argparse.Namespace, payload: dict, text: str) -> None:
    if args.json:
        _json(payload)
    else:
        print(text)


def _run_unit(unit: str, args: argparse.Namespace) -> int:
    if unit not in steps():
        print(f"未知单元：{unit}（用 python -m lib.gate list 查）")
        return 2
    ctx = _runner.context(args.root, args.python)
    if args.delivery_dir:
        ctx["delivery_dir"] = args.delivery_dir
    if args.phase and not specs_for_step(unit, args.phase):
        print(f"单元 {unit} 不含阶段 {args.phase}")
        return 2
    if args.specs:
        try:
            picked = tuple(spec_by_name(name, unit) for name in args.specs)
        except KeyError as exc:
            print(f"未知检查器：{exc.args[0]}（用 python -m lib.gate list 查名字）")
            return 2
        if args.phase and any(spec.phase != args.phase for spec in picked):
            print(f"所选检查不属于阶段 {args.phase}")
            return 2
        rows, mutating = _runner.run_step(
            unit, ctx, include_mutating=args.include_mutating, specs=picked
        )
    else:
        rows, mutating = _runner.run_step(
            unit, ctx, include_mutating=args.include_mutating, phase=args.phase
        )
    summary = _report.summarize(
        rows, mutating, candidate_deprecated=_runner.candidate_deprecated_for_step(unit)
    )
    payload = {
        "unit": unit,
        "step": unit,
        "root": str(ctx["root"]),
        "python": ctx["python"],
        "summary": summary,
        "results": rows,
    }
    _emit(args, payload, _report.render_text(unit, rows, summary))
    return 0 if summary["pass"] else 1


def _cmd_run(args: argparse.Namespace) -> int:
    selected = args.unit or args.step
    if selected:
        return _run_unit(selected, args)
    ctx = _runner.context(args.root, args.python)
    wanted = [s for s in steps() if s != TOOL]
    blocks: dict[str, dict] = {}
    worst = 0
    for unit in wanted:
        rows, mutating = _runner.run_step(unit, ctx, include_mutating=args.include_mutating)
        summary = _report.summarize(rows, mutating)
        blocks[unit] = {"summary": summary, "results": rows}
        worst = worst or (0 if summary["pass"] else 1)
    if args.json:
        _json({"root": str(ctx["root"]), "units": blocks})
    else:
        for unit in wanted:
            print(_report.render_text(unit, blocks[unit]["results"], blocks[unit]["summary"]))
            print()
        print("全表判定：" + ("通过" if not worst else "不通过"))
    return worst


def _cmd_one(args: argparse.Namespace) -> int:
    selected = args.unit or args.step
    try:
        spec = spec_by_name(args.name, selected)
    except KeyError:
        print(f"未知检查器：{args.name}（用 python -m lib.gate list 查名字）")
        return 2
    ctx = _runner.context(args.root, args.python)
    row = _runner.run_one(spec, ctx)
    summary = _report.summarize([row])
    payload = {"unit": spec.step, "step": spec.step, "summary": summary, "results": [row]}
    _emit(args, payload, _report.render_text(spec.step, [row], summary))
    return 0 if summary["pass"] else 1


def main(argv: list[str] | None = None) -> int:
    _configure_stdout()
    ap = argparse.ArgumentParser(description="机械质检器契约层：按单元运行检查器并输出五态归一结果")
    ap.add_argument("--root", default=".", help="工作区 work/ 目录（默认当前目录）")
    ap.add_argument("--python", default=None, help="运行检查器的 Python 解释器")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    sub = ap.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="列出全部单元与检查器")
    verify_p = sub.add_parser("verify", help="校验登记表目标路径与退出码映射")
    verify_p.add_argument("--root", default=argparse.SUPPRESS)

    run = sub.add_parser("run", help="按单元运行检查器（省略 --unit 时运行全部非 tool 单元）")
    run.add_argument("--root", default=argparse.SUPPRESS)
    run.add_argument("--python", default=argparse.SUPPRESS)
    run.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    run.add_argument("--unit", default=None, help="单元标识：U1 / U2 / U3 / U4 / U5")
    run.add_argument("--step", default=None, help="--unit 的兼容别名")
    run.add_argument("--phase", default=None, help="按单元子阶段过滤（U3 solve / freeze，U5 write / verify）")
    run.add_argument("--include-mutating", action="store_true", help="包含会改写工作区的检查器")
    run.add_argument("--specs", nargs="*", default=None, help="只运行指定名称的检查器")
    run.add_argument("--delivery-dir", help="在发布前对临时交付目录执行 delivery_check")

    one = sub.add_parser("one", help="单跑一条检查器")
    one.add_argument("--root", default=argparse.SUPPRESS)
    one.add_argument("--python", default=argparse.SUPPRESS)
    one.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    one.add_argument("--unit", default=None, help="同名检查器所属单元")
    one.add_argument("--step", default=None, help="--unit 的兼容别名")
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
