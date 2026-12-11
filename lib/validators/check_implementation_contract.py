# -*- coding: utf-8 -*-
"""实现保真契约自检（④ 交付前 / ⑤ 审计收尾 / ⑩ 论文门禁前）。

用法（项目根目录）::

    python lib/web/check_implementation_contract.py --stage code
    python lib/web/check_implementation_contract.py --stage audit
    python lib/web/check_implementation_contract.py --stage mathproof        # 只验 ⑤ 认证（⑩ 开工前）
    python lib/web/check_implementation_contract.py --stage mathproof-final  # 另验 ⑩ 的契约对照表
    python lib/web/check_implementation_contract.py --stage all

返回码 `0 = 通过`、`1 = 有问题（含 [FINDING] 实质发现）`、`2 = 契约/证据/审计缺失`。
`[FINDING]` 不是 JSON 格式错：那是 ④ 自检失败或 ⑤ 判定实现/设计与契约不符，必须按
`IMPLEMENTATION_AUDIT.json` 的 target 回 ④/②，不能靠改报告措辞放行。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from lib.validators import implementation_contract as impl  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="实现保真契约自检")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--stage", choices=impl.STAGES, default="code",
                    help="code=④；audit=⑤；mathproof=⑩ 开工前的认证；"
                         "mathproof-final=⑩ 收尾（含契约对照表）；all=全链")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出，便于程序消费")
    ap.add_argument("--probe-plan", action="store_true", help="⑤交回前核对探针声明，执行回执由驱动生成")
    args = ap.parse_args()
    if args.probe_plan and args.stage != "audit":
        ap.error("--probe-plan 只用于 --stage audit")
    root = args.root.resolve()
    problems = impl.validate(root, args.stage, require_probe_execution=not args.probe_plan)
    findings = [p for p in problems if p.startswith("[FINDING]")]
    structural = [p for p in problems if not p.startswith("[FINDING]")]
    if args.json:
        print(json.dumps({"root": str(root), "stage": args.stage,
                          "status": "PASS" if not problems else "FAIL",
                          "structural": structural, "findings": findings,
                          "issues": problems}, ensure_ascii=False, indent=2))
    elif problems:
        print(f"实现保真契约自检不过（stage={args.stage}，{len(problems)} 条）：\n")
        for i, problem in enumerate(problems, 1):
            print(f"  {i}. {problem}")
        if findings:
            print("\n以上 [FINDING] 是**实质发现**：按 IMPLEMENTATION_AUDIT.json 的 target "
                  "回 ④ 修实现或回 ② 改设计；不要把代码错写成论文措辞问题。")
        else:
            print("\n修法：按 IMPLEMENTATION_CONTRACT.json 补齐条目/锚点/证据/独立复核；"
                  "代码锚点必须指到当前代码里真实存在的函数，探针必须能在当前 code/ 上重跑。")
    else:
        print(f"实现保真契约自检通过（stage={args.stage}）：{root}")
    # rc=2 只留给“契约/证据/审计本身缺失/不可读”，便于阶段区分“没交”与“交了但不过”。
    missing = any(("缺 `" in p and ("IMPLEMENTATION_" in p or "MATH_PROOF_REPORT" in p))
                  or "不可读" in p or "根节点必须是对象" in p for p in problems)
    return 0 if not problems else (2 if missing else 1)


if __name__ == "__main__":
    raise SystemExit(main())
