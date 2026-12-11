# -*- coding: utf-8 -*-
"""质检器契约层：把「同一个退出码在不同脚本里意思不同」显式登记并归一。

`pass << fail / error / unavailable / needs-input`；`not-applicable` 才是不拦链的跳过。
没查不等于查过。
子模块一律按模块导出（`classify / report / runner / specs`），函数另起名，
避免包属性把同名子模块遮住。
"""
from . import classify, report, runner, specs
from .classify import BLOCKING, SKIP_KINDS, STATUSES, UNAVAILABLE_MARKER
from .classify import classify as classify_row
from .report import render_text, skipped_rows, summarize, unavailable_rows
from .runner import context, run_all, run_one, run_step
from .specs import CHECKER_SPECS, TOOL, spec_by_name, specs_for_step, steps, validate

__all__ = ["BLOCKING", "CHECKER_SPECS", "SKIP_KINDS", "STATUSES", "TOOL",
           "UNAVAILABLE_MARKER", "classify", "classify_row", "context", "render_text",
           "report", "run_all", "run_one", "run_step", "runner", "skipped_rows",
           "spec_by_name", "specs", "specs_for_step", "steps", "summarize",
           "unavailable_rows", "validate"]
