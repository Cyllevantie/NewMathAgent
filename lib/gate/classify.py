# -*- coding: utf-8 -*-
"""把一次检查器调用归一成五个状态之一（pass / fail / skipped / unavailable / error）。

为什么要有这一层：同一个退出码在不同脚本里意思不同 —— 2 可能是「跳过」、也可能是
「环境不可用」、也可能是「证据不足」。所以本模块**只按登记表逐条查表**，不写全局规则；
表里没有的码一律 fail。**不可用不算通过**是这里唯一不能商量的判定。
"""
from __future__ import annotations

import json
import re

STATUSES = ("pass", "advisory", "fail", "skipped", "needs_input", "unavailable", "error")
FIVE_STATES = ("pass", "advisory", "fail", "unavailable", "needs_input")
SKIP_KINDS = ("not-applicable", "needs-input")
BLOCKING = ("fail", "unavailable", "error", "needs_input")
UNAVAILABLE_MARKER = "[CHECK_UNAVAILABLE]"

#: 检查器自己在输出里说「没有可查对象」。只对显式 opt-in 的 spec 生效 ——
#: 因为不少脚本的**修法文本**里也含这个词，默认扫会把「提示」读成「跳过」。
SKIP_TEXT = re.compile(r"(跳过[，,、]?\s*不阻塞|—+\s*跳过|已跳过|NOT_APPLICABLE)")
_DECODER = json.JSONDecoder()


def _pairs(value):
    """Read a (code, name) table that may arrive as a dict, a tuple of pairs, or nothing."""
    if isinstance(value, dict):
        return dict(value)
    if not value:
        return {}
    try:
        return dict(value)
    except (TypeError, ValueError):
        return {}


def five_state_of(row: dict) -> str:
    """Project a normalized checker row onto the unified five-state taxonomy."""
    status = str(row.get("status") or "error")
    blocking = bool(row.get("blocking", True))
    if status in ("unavailable", "error"):
        return "unavailable"
    if status == "needs_input":
        return "needs_input"
    if status == "skipped":
        return "needs_input" if row.get("skip_kind") == "needs-input" else "pass"
    if status == "advisory":
        return "advisory"
    if status == "fail":
        return "fail" if blocking else "advisory"
    return "pass"


def _row(status, reason, skip_kind=None):
    """Build one normalized result row; skip_kind is only meaningful for skipped."""
    row = {"status": status, "reason": str(reason)}
    if status == "skipped":
        row["skip_kind"] = skip_kind if skip_kind in SKIP_KINDS else "not-applicable"
    row["five_state"] = five_state_of(row)
    return row


def _json_objects(text):
    """Yield the top-level JSON objects in text, in order of appearance.

    跳过嵌套对象：检查器常把逐条 coverage 行也写成 {"status": ...}，若连它们一起收，
    最后读到的会是一条**子项**的 status，而不是整份裁决。
    """
    index = text.find("{")
    while index >= 0:
        try:
            value, end = _DECODER.raw_decode(text, index)
        except ValueError:
            index = text.find("{", index + 1)
            continue
        if isinstance(value, dict):
            yield value
        index = text.find("{", end)


def declared_status(spec, stdout):
    """Return the status the checker declares in its own JSON, or None.

    Last object wins: several CLIs print a warning object first and the verdict last.
    """
    field = getattr(spec, "status_field", None)
    if not field or not (stdout or "").strip():
        return None
    found = None
    for value in _json_objects(stdout):
        if field in value:
            found = value[field]
    if isinstance(found, str) and found.strip():
        return found.strip()
    return None


def _from_declared(spec, code, stated, out):
    """Map a self-declared status; refuse to honour PASS when the exit code disagrees."""
    meaning = _pairs(getattr(spec, "status_meaning", ()))
    status = meaning.get(stated)
    if status is None:
        return None
    if status == "pass" and code != 0:
        return _row("fail", f"检查器自述 {stated} 但退出码 {code} —— 按 fail 处理（自述与退出码不一致）")
    if status == "skipped" and code != 0 and code not in (2, 3):
        return None
    if status == "skipped":
        kind = _pairs(getattr(spec, "skip_kind_by_status", ())).get(stated, "not-applicable")
        return _row("skipped", f"检查器自述 {stated}（退出码 {code}）", kind)
    return _row(status, f"检查器自述 {stated}（退出码 {code}）")


def _first_line(text):
    """Return the first non-empty line of stdout, trimmed for a one-line reason."""
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()[:120]
    return ""


def classify(spec, code, stdout="", stderr="", *, timed_out=False, spawn_error=None):
    """Normalize one checker run into a status row. Never returns pass by default."""
    out = f"{stdout or ''}\n{stderr or ''}"
    if spawn_error:
        return _row("error", f"进程起不来：{spawn_error}")
    if timed_out:
        return _row("error", f"超过 {getattr(spec, 'timeout', '?')} 秒未返回 —— 按 error，不按 pass")
    if not getattr(spec, "enabled", True):
        return _row("unavailable", f"登记为停用：{getattr(spec, 'notes', '')}")
    if not getattr(spec, "invocable", True):
        return _row("unavailable", f"登记为库模块（不是 CLI）：{getattr(spec, 'notes', '')}")

    if "Traceback (most recent call last)" in (stderr or ""):
        return _row("error", f"脚本抛异常（退出码 {code}）—— 这是崩了，不是判了失败")

    stated = declared_status(spec, stdout)
    if stated is not None:
        mapped = _from_declared(spec, code, stated, out)
        if mapped is not None:
            return mapped

    if getattr(spec, "exit_code_is_count", False):
        if code == 0:
            return _row("pass", "退出码 0（计数为 0）")
        return _row("fail", f"退出码 {code} = 检出 {code} 个（退出码是计数，不是 1/2/3 语义）")

    meaning = _pairs(getattr(spec, "exit_meaning", ()))
    if code in meaning:
        status = meaning[code]
        if status == "pass" and UNAVAILABLE_MARKER in out:
            return _row("unavailable", f"退出码 {code} 登记为 pass，但输出含 {UNAVAILABLE_MARKER} ⇒ 没跑成")
        if status in ("skipped", "unavailable") and UNAVAILABLE_MARKER in out and status != "fail":
            return _row("unavailable", f"退出码 {code} + {UNAVAILABLE_MARKER} 标记 ⇒ 检查器没跑成")
        if status == "skipped":
            kind = _pairs(getattr(spec, "skip_kind", ())).get(code, "not-applicable")
            said = _first_line(stdout) or getattr(spec, "notes", "")
            return _row("skipped", f"退出码 {code} 登记为跳过：{said}", kind)
        if status == "unavailable":
            return _row("unavailable", f"退出码 {code} 登记为不可用：{getattr(spec, 'notes', '')}")
        return _row(status, f"退出码 {code} 登记为 {status}")

    if code == 0:
        if UNAVAILABLE_MARKER in out:
            return _row("unavailable", f"退出码 0 但输出含 {UNAVAILABLE_MARKER} ⇒ 没跑成")
        if getattr(spec, "honours_skip_text", False) and SKIP_TEXT.search(out):
            return _row("skipped", "退出码 0 但输出说「跳过」⇒ 没有可查对象",
                        getattr(spec, "zero_skip_kind", "not-applicable"))
        return _row("pass", "退出码 0")

    fallback = getattr(spec, "nonzero_means", "fail")
    if fallback not in STATUSES:
        fallback = "fail"
    if not out.strip():
        return _row("error", f"退出码 {code} 且没有任何输出（静默失败：既没通过也没说为什么）")
    return _row(fallback, f"退出码 {code} 未登记（默认 fail，不默认 pass）")
