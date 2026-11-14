#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""⑦ 的合成图层：按 ``figures/composite_plan.json`` v2 拼 1–4 面板支撑图。

``render_specs.py`` 只画「一个 bundle 一张声明式 spec」；本脚本补上它做不到
的构图：一张图里同时放矩阵与剖面、柱与散点、时程与尾段。计划由 ⑦ 写；
没有 v2 计划时不生成合成图，不回放固定图库。

    python skills/research-figures/data-figures/scripts/render_composites.py --root .
    python skills/research-figures/data-figures/scripts/render_composites.py --root . --only my_composite

输出：

* ``figures/make_composites.py``   可哈希的渲染入口（manifest 用）
* ``figures/<id>.pdf/.svg/.png``   成品
* ``figures/composite_plan.json``  本阶段选了哪些 composite、吸收了哪些 bundle

缺 bundle 或缺字段的 composite 会被跳过并点名，不阻塞其它图。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import composites  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--only", action="append", default=None,
                    help="只渲染这个 composite（可重复）")
    ap.add_argument("--no-plan", action="store_true",
                    help="不写 figures/composite_plan.json（诊断用）")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    composites.write_launcher(root)
    results, absorbed = composites.render(root, args.only,
                                          write_plan=not args.no_plan)
    failed = 0
    for item in results:
        if item.get("status") == "ok":
            print(f"composite {item['id']} written")
        elif item.get("status") == "skip":
            failed += 1
            print(f"skip {item['id']}: " + "；".join(item.get("missing") or []))
        else:
            failed += 1
            print(f"failed {item['id']}: {item.get('error')}")
    for bundle_id, owner in sorted(absorbed.items()):
        print(f"absorbed {bundle_id}: 由 {owner or 'plate'} 承载")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
