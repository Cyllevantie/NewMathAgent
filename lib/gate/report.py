# -*- coding: utf-8 -*-
"""把一批归一后的结果汇总成 pass 与否，并渲染人读的口径。

判定只有一条：`pass = total > 0 且没有 fail / error / unavailable / needs-input`。
`skipped` 分两种：`not-applicable`（本来就没有对象）不拦链；
`needs-input`（应该有但还没交）**拦链** —— **没查不等于查过**。
"""
from __future__ import annotations

from .classify import BLOCKING, FIVE_STATES, STATUSES, five_state_of

MARKS = {
    "pass": "✓",
    "advisory": "△",
    "fail": "✗",
    "skipped": "○",
    "needs_input": "?",
    "unavailable": "⚠",
    "error": "！",
}


def _blocks(row):
    """A row blocks the gate when its five-state outcome is fail, unavailable, or needs_input."""
    state = five_state_of(row)
    return state in ("fail", "unavailable", "needs_input")


def summarize(rows, mutating_skipped=(), candidate_deprecated=()):
    """Reduce rows to counts, five-state rollup, pass verdict, and required actions."""
    counts = {status: 0 for status in STATUSES}
    five_counts = {state: 0 for state in FIVE_STATES}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
        fs = five_state_of(row)
        row["five_state"] = fs
        five_counts[fs] = five_counts.get(fs, 0) + 1
    total = len(rows)
    enforced = [row for row in rows if row.get("blocking", True)]
    enforced_five = {state: 0 for state in FIVE_STATES}
    for row in enforced:
        fs = row["five_state"]
        enforced_five[fs] = enforced_five.get(fs, 0) + 1
    blocked = [row["name"] for row in enforced if _blocks(row)]
    pass_ = total > 0 and not blocked and not mutating_skipped
    if enforced_five["unavailable"] > 0:
        verdict_state = "unavailable"
    elif enforced_five["needs_input"] > 0:
        verdict_state = "needs_input"
    elif enforced_five["fail"] > 0 or bool(mutating_skipped) or total == 0:
        verdict_state = "fail"
    elif five_counts["advisory"] > 0:
        verdict_state = "advisory"
    else:
        verdict_state = "pass"
    summary = {
        "total": total,
        **counts,
        "passed": counts["pass"],
        "five_state_counts": five_counts,
        "verdict_state": verdict_state,
        "halt_repair": verdict_state == "unavailable",
        "pass": pass_,
        "requires_action": blocked + list(mutating_skipped),
        "blocking_skips": [
            row["name"]
            for row in enforced
            if row["status"] == "needs_input"
            or (row["status"] == "skipped" and row.get("skip_kind") == "needs-input")
        ],
        "mutating_skipped": list(mutating_skipped),
        "candidate_deprecated": list(candidate_deprecated),
    }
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
    lines = [
        f"闸 {step}：{summary['total']} 条（pass {summary['passed']} / advisory {summary.get('advisory', 0)}"
        f" / fail {summary['fail']} / needs_input {summary.get('five_state_counts', {}).get('needs_input', 0)}"
        f" / unavailable {summary['unavailable']} / error {summary['error']}）"
    ]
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
