# -*- coding: utf-8 -*-
"""把一批归一后的结果汇总成 pass 与否，并渲染人读的口径。

判定只有一条：`pass = total > 0 且没有 fail / error / unavailable / needs-input`。
`skipped` 分两种：`not-applicable`（本来就没有对象）不拦链；
`needs-input`（应该有但还没交）**拦链** —— **没查不等于查过**。
"""
from __future__ import annotations

from .classify import BLOCKING, STATUSES

MARKS = {"pass": "✓", "fail": "✗", "skipped": "○", "unavailable": "⚠", "error": "！"}


def _blocks(row):
    """A row blocks the gate: a bad status, or a skip that means ‘should have run’."""
    if row["status"] in BLOCKING:
        return True
    return row["status"] == "skipped" and row.get("skip_kind") == "needs-input"


def summarize(rows, mutating_skipped=()):
    """Reduce rows to counts, a pass verdict, and the list that needs action.

    not-applicable 是唯一不阻断的跳过：它表示「本来就没有可查对象」，是工作区事实。
    needs-input（「应该有但还没交」）必须阻断 —— 把它当通过，正是这一层要防的假绿。
    """
    counts = {status: 0 for status in STATUSES}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    total = len(rows)
    # 只有 blocking=True 的条目才拦链；非阻断条目的 fail 仍计入 counts 供人看。
    enforced = [row for row in rows if row.get("blocking", True)]
    blocked = [row["name"] for row in enforced if _blocks(row)]
    # 被跳过的改写型检查器也算「这一项没跑」：不给绿点。
    pass_ = total > 0 and not blocked and not mutating_skipped
    # counts 里的 "pass" 是条数，判定布尔值必须另起一个键：同名会把条数覆盖成 bool。
    summary = {"total": total, **counts, "passed": counts["pass"], "pass": pass_,
               "requires_action": blocked + list(mutating_skipped),
               "blocking_skips": [row["name"] for row in enforced
                                  if row["status"] == "skipped"
                                  and row.get("skip_kind") == "needs-input"],
               "mutating_skipped": list(mutating_skipped)}
    if total == 0:
        summary["reason"] = "本步没有登记任何检查器 —— 没查过，不算通过"
    return summary


def skipped_rows(rows):
    """Return 'name（kind）: reason' lines for every skipped row, for NA reporting."""
    return [f"{row['name']}（{row.get('skip_kind', 'not-applicable')}）：{row['reason']}"
            for row in rows if row["status"] == "skipped"]


def unavailable_rows(rows):
    """Return 'name: reason' lines for every unavailable row."""
    return [f"{row['name']}：{row['reason']}" for row in rows if row["status"] == "unavailable"]


def render_text(step, rows, summary):
    """Render one step as a console block: one line per checker, then the verdict."""
    lines = [f"闸 {step}：{summary['total']} 条（pass {summary['passed']} / fail {summary['fail']}"
             f" / skipped {summary['skipped']} / unavailable {summary['unavailable']}"
             f" / error {summary['error']}）"]
    for row in rows:
        mark = MARKS.get(row["status"], "?")
        detail = row.get("skip_kind") or row["status"]
        lines.append(f"  {mark} {row['name']} [{detail}] {row['reason']}")
    if summary["mutating_skipped"]:
        lines.append("  · 改写型检查器未跑（要跑加 --include-mutating）："
                     + "、".join(summary["mutating_skipped"]))
    na = skipped_rows(rows)
    if na:
        lines.append("  没查（报 NA，不报 PASS）：")
        lines.extend(f"    ○ {line}" for line in na)
    bad = unavailable_rows(rows)
    if bad:
        lines.append("  不可用（补环境后重跑，不许当通过）：")
        lines.extend(f"    ⚠ {line}" for line in bad)
    if summary["requires_action"]:
        lines.append("  要处理：" + "、".join(summary["requires_action"]))
    lines.append("  判定：" + ("通过" if summary["pass"] else "不通过（含不可用/失败/缺输入/空闸）"))
    return "\n".join(lines)


def skip_kinds_doc():
    """Describe the three 'not done' semantics for the docs and the CLI help."""
    return {"not-applicable": "本来就没有可查对象（纯建模题没有数据文件）",
            "needs-input": "应该有但还没交（缺附件/缺清单/缺台账）",
            "unavailable": "检查器跑不起来（缺依赖/缺工具/脚本崩了）—— 不算通过"}
