# -*- coding: utf-8 -*-
"""渲染 atlas 模板做验证，**但不污染工作区**。

为什么必须有这个脚本（Issue #2 第 2 节）：142 个 figure.py 的 main() 都无条件写自己目录下的
example.png —— 「验证模板能跑」这个动作本身就是写操作，跑一遍 git status 就多 142 行 M。
本脚本把「验证」与「改写」在命令行层面分开：

  · 默认 --no-save：把 Figure.savefig 换成记账 + 丢弃，只渲染到内存；
  · --out DIR：改写到 DIR/<模板名>.png，工作区一个字节都不动；
  · 两者都会打印「本该写 N 个文件」，所以它不是偷偷跳过保存，而是有据可查地拦截。

用法：

    python skills/research-figures/atlas/verify_templates.py --no-save
    python skills/research-figures/atlas/verify_templates.py --out _tmp/atlas-preview --only 回归散点图

退出码：全部成功 0；有失败 1（并逐条打印异常类型与首行）。
"""
from __future__ import annotations

import argparse
import io
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "figures" / "data"


def _install_save_hook(out_dir, written):
    """把 Figure.savefig 换成「记账后丢弃」或「改写到 out_dir」。

    为什么改 savefig 而不是改 142 个 figure.py：
      · 改文件 = 142 处手工改动，且下次有人新增模板又会漏；
      · 改 savefig = 一处拦截，新模板自动受管；
      · 本脚本只用于**验证**，真正出图仍走模板自己的 main()。
    """
    from matplotlib.figure import Figure

    original = Figure.savefig

    def savefig(self, fname, *args, **kwargs):
        target = Path(fname)
        if out_dir is None:
            # **仍然真渲染一次**，只是渲到内存（BytesIO）。
            #   只 return None 的话 savefig 里的序列化根本不发生 —— 那等于只验了 draw()、
            #   没验「这张图能不能存出来」，而且跑得飞快（实测 142 张 9.6 秒 vs 真渲染约 150 秒），
            #   快本身就是"没干活"的证据。
            buf = io.BytesIO()
            original(self, buf, *args, **kwargs)
            written.append((str(target), None, len(buf.getvalue())))
            return None
        out_dir.mkdir(parents=True, exist_ok=True)
        dst = out_dir / (target.parent.name + ".png")
        written.append((str(target), str(dst), None))
        # 仍然真的渲染一次：只有真渲染才验证得出模板能不能跑。
        return original(self, dst, *args, **kwargs)

    Figure.savefig = savefig
    return original


def _targets(only, limit):
    items = sorted(TEMPLATES.glob("*/figure.py"))
    if only:
        items = [p for p in items if only in str(p.parent.name)]
    if limit:
        items = items[:limit]
    return items


def main(argv=None):
    ap = argparse.ArgumentParser(description="渲染 atlas 模板但不写工作区")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--no-save", action="store_true", help="只渲染，不落盘（默认）")
    g.add_argument("--out", default=None, help="改写到这个目录")
    ap.add_argument("--only", default=None, help="只跑名字含这个子串的模板")
    ap.add_argument("--limit", type=int, default=None, help="最多跑几个（冒烟用）")
    ap.add_argument("--dry-run", action="store_true", help="只列会跑哪些，不执行")
    args = ap.parse_args(argv)

    out_dir = Path(args.out).resolve() if args.out else None
    targets = _targets(args.only, args.limit)
    if not targets:
        print("没有匹配的模板。")
        return 1
    if args.dry_run:
        for p in targets:
            print("  " + p.parent.name)
        print("共 %d 个" % len(targets))
        return 0

    written = []
    original = _install_save_hook(out_dir, written)
    ok, bad = 0, []
    try:
        for script in targets:
            name = script.parent.name
            try:
                runpy.run_path(str(script), run_name="__main__")
                ok += 1
                print("  OK   " + name)
            except Exception as exc:                       # noqa: BLE001 —— 单张失败不该中断整批
                first = str(exc).splitlines()[0][:160] if str(exc) else ""
                bad.append((name, type(exc).__name__, first))
                print("  FAIL " + name + "  " + type(exc).__name__ + ": " + first)
    finally:
        from matplotlib.figure import Figure
        Figure.savefig = original

    dropped = sum(1 for row in written if row[1] is None)
    redirected = len(written) - dropped
    print()
    print("渲染成功 %d / %d" % (ok, len(targets)))
    print("拦截 savefig %d 次：渲到内存 %d，改写到 %s %d" % (
        len(written), dropped, out_dir if out_dir else "（无）", redirected))
    # 渲到内存的字节数：能看出"确实出了图"，而不是空跑一圈。
    sizes = [b for _, _, b in written if isinstance(b, int)]
    if sizes:
        print("内存渲染字节：min=%d max=%d 合计=%.1f MB" % (
            min(sizes), max(sizes), sum(sizes) / 1048576.0))
    if bad:
        print("失败清单：")
        for name, typ, msg in bad:
            print("  " + name + "  " + typ + ": " + msg)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
