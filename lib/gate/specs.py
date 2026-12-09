# -*- coding: utf-8 -*-
"""质检器登记表：每条检查器的原生参数、退出码语义、是否改写工作区。

表里的每一格都来自该脚本的 **docstring 或源码**（证据写在 `notes` 与
`docs/CHECKER_CONTRACT.md`）。这里**不统一参数** —— 各脚本收什么就传什么；
也**不改任何脚本**，只把它们的既有行为登记下来。
"""
from __future__ import annotations

import dataclasses
from pathlib import Path

#: 不是阶段门禁、但仍可被拉起的检查器。
TOOL = "tool"


@dataclasses.dataclass(frozen=True)
class Spec:
    """One checker invocation and how to read its result."""

    name: str
    step: str
    argv: tuple = ()
    blocking: bool = True
    mutates: bool = False
    enabled: bool = True
    invocable: bool = True
    exit_meaning: tuple = ((0, "pass"), (1, "fail"))
    nonzero_means: str = "fail"
    exit_code_is_count: bool = False
    status_field: str | None = None
    status_meaning: tuple = ()
    skip_kind: tuple = ()
    skip_kind_by_status: tuple = ()
    honours_skip_text: bool = False
    zero_skip_kind: str = "not-applicable"
    requires: tuple = ()
    requires_kind: str = "needs-input"
    timeout: int = 900
    notes: str = ""

    @property
    def exit_map(self) -> dict:
        return dict(self.exit_meaning)

    @property
    def status_map(self) -> dict:
        return dict(self.status_meaning)


_STD = ((0, "pass"), (1, "fail"), (2, "skipped"))
_JSON_STATUS = (("PASS", "pass"), ("FAIL", "fail"), ("UNVERIFIED", "unavailable"),
                ("NOT_APPLICABLE", "skipped"))


def _s(name, step, argv=(), **kw):
    return Spec(name=name, step=step, argv=tuple(argv), **kw)


CHECKER_SPECS = (
    # —— 阶段收尾自检（agent 在阶段内自己跑；判据与门禁共用同一个函数）——
    _s("check_contract.py", "analysis", ("-m", "lib.web.check_contract", "--root", "."),
       exit_meaning=_STD, skip_kind=((2, "needs-input"),),
       notes="2 同时覆盖「缺 reports/TASK_CONTRACT.json」与「结构错」——两者都按 needs-input 拦链（结构错要重写契约）"),
    _s("check_receipts.py", "audit", ("-m", "lib.web.check_receipts", "--root", "."),
       exit_meaning=_STD, skip_kind=((2, "needs-input"),),
       notes="2 = 台账不可读（本登记未加 --require；没有回执时缺台账按 0 通过，见 check_receipts.py:21）"),
    _s("check_skeleton.py", "write", ("lib/web/check_skeleton.py", "--root", ".", "--stage", "write", "--json"),
       exit_meaning=_STD, status_field="status", status_meaning=_JSON_STATUS, requires=("paper",),
       notes="带 --json 时读它自述的 status；2 = 配置类失败或 UNVERIFIED（:2263）"),
    _s("check_skeleton.py", "format", ("lib/web/check_skeleton.py", "--root", ".", "--stage", "format", "--json"),
       exit_meaning=_STD, status_field="status", status_meaning=_JSON_STATUS, requires=("paper",)),
    _s("check_skeleton.py", "verify", ("lib/web/check_skeleton.py", "--root", ".", "--stage", "verify", "--json"),
       exit_meaning=_STD, status_field="status", status_meaning=_JSON_STATUS, requires=("paper",)),

    # —— python -m 形式的只读校验（全部把 status 打在 JSON 里）——
    _s("lib.problem_contract", "code", ("-m", "lib.problem_contract", "--root", ".", "--stage", "code", "--json"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS,
       notes="缺契约时自述 NOT_APPLICABLE 且退出码 0（core.py:603）；未启用时按 not-applicable 记"),
    _s("lib.problem_contract", "audit", ("-m", "lib.problem_contract", "--root", ".", "--stage", "audit", "--json"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("lib.problem_contract", "drawio", ("-m", "lib.problem_contract", "--root", ".", "--stage", "drawio", "--json"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("lib.problem_contract", "cross", ("-m", "lib.problem_contract", "--root", ".", "--stage", "cross", "--json"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("lib.problem_contract", "write", ("-m", "lib.problem_contract", "--root", ".", "--stage", "write", "--json"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("lib.result_contract", "audit", ("-m", "lib.result_contract", "--root", ".", "audit"),
       requires=("results/registry.json",),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS,
       notes="UNVERIFIED 也退 1（__main__.py:33 是 status != PASS）—— 归一后与 fail 分开"),
    _s("lib.result_contract", "verify", ("-m", "lib.result_contract", "--root", ".", "validate"),
       requires=("results/validation-spec.json",), mutates=True,
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS,
       notes="validate 与 audit 同一形状；UNVERIFIED 退 1"),
    _s("lib.publication", "format", ("-m", "lib.publication", "--root", ".", "check"),
       requires=("paper",), exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS,
       notes="check 是只读子命令（__main__.py:21）；report 会写 reports/PUBLICATION_CHECK.json，属改写型"),
    _s("lib.publication", "verify", ("-m", "lib.publication", "--root", ".", "check"),
       requires=("paper",), exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("lib.paper_content", "write", ("-m", "lib.paper_content", "--root", ".", "check", "--stage", "write"),
       requires=("reports/PAPER_CONTENT_PLAN.json",),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("lib.paper_structure", "write", ("-m", "lib.paper_structure", "check", "--root", "."),
       requires=("paper",),
       exit_meaning=((0, "pass"), (1, "fail")),
       status_field="status", status_meaning=_JSON_STATUS,
       notes="check 是只读子命令、0/1 两态（__main__.py:50-53）；2 只可能来自 argparse 用法错，"
             "所以不许映射成 skipped —— 那会把参数写错伪装成「没准备好」"),
    _s("lib.delivery", "verify", ("-m", "lib.delivery", "--root", ".", "check"),
       requires=("reports/SUBMISSION_MANIFEST.json", "产物"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS,
       notes="UNVERIFIED / NOT_APPLICABLE 都退 1（__main__.py:97 是 status != PASS）"),
    _s("lib.visualization", "figreview", ("-m", "lib.visualization", "--root", ".", "audit"),
       requires=("figures", "reports/figure_map.json"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS,
       notes="零图且零清单时自述 PASS —— 那是没东西可查，适配层修不掉，见 CHECKER_CONTRACT §6"),

    # —— 新增判据（本仓库自带，判据口径见各文件 docstring）——
    _s("md_formula_wrap", "analysis", ("-m", "lib.gate.checks.md_formula_wrap", "--root", "."),
       exit_meaning=_STD, skip_kind=((2, "needs-input"),)),
    _s("md_formula_wrap", "write", ("-m", "lib.gate.checks.md_formula_wrap", "--root", "."),
       exit_meaning=_STD, skip_kind=((2, "needs-input"),)),
    _s("cjk_quotes", "write", ("-m", "lib.gate.checks.cjk_quotes", "--root", ".", "--dry-run"),
       exit_meaning=_STD, skip_kind=((2, "needs-input"),)),
    _s("cjk_quotes", "format", ("-m", "lib.gate.checks.cjk_quotes", "--root", ".", "--dry-run"),
       exit_meaning=_STD, skip_kind=((2, "needs-input"),)),
    _s("pdf_fonts", "format", ("-m", "lib.gate.checks.pdf_fonts", "--root", "."),
       exit_meaning=((0, "pass"), (1, "fail"), (2, "skipped"), (3, "unavailable")),
       skip_kind=((2, "needs-input"),)),
    _s("pdf_fonts", "verify", ("-m", "lib.gate.checks.pdf_fonts", "--root", "."),
       exit_meaning=((0, "pass"), (1, "fail"), (2, "skipped"), (3, "unavailable")),
       skip_kind=((2, "needs-input"),)),
    _s("asset_manifest", TOOL, ("-m", "lib.gate.checks.asset_manifest", "--root", "."),
       exit_meaning=((0, "pass"), (1, "fail"), (2, "skipped")), skip_kind=((2, "not-applicable"),)),

    # —— 环境与成交付自检 ——
    _s("runtime/doctor.py", TOOL, ("runtime/doctor.py",),
       exit_meaning=((0, "pass"), (1, "fail")),
       notes="1 = 有必需项缺失（清单在 JSON 的 missing）；体检自己崩不外露，见 CHECKER_CONTRACT §6"),
    _s("lib/web/healthcheck.py", TOOL, ("lib/web/healthcheck.py",),
       exit_meaning=((0, "pass"), (1, "fail")),
       notes="无 argparse，按 cwd 跑（:162 是 sys.exit(1 if bad else 0)）"),
    _s("check_verdict.py", TOOL, ("-m", "lib.web.check_verdict", "--stage", "verify", "--json"),
       exit_meaning=_STD, skip_kind=((2, "needs-input"),), status_field="status",
       status_meaning=(("PASS", "pass"), ("APPROVED", "pass"), ("CLEAN", "pass"),
                       ("REVISE_CLAIM", "pass"), ("NEEDS_FIX", "fail"), ("REVISE", "fail"),
                       ("REVISE_SOFT", "fail"), ("REVISE_HARD", "fail"), ("FAIL", "fail"),
                       ("UNVERIFIED", "unavailable")),
       notes="只回答「这份侧车会不会被打回」；退 0 也可能 status=NEEDS_FIX（check_verdict.py:30）"),
)


def spec_by_name(name, step=None):
    """Return the first spec with this name; a step disambiguates repeated names."""
    for spec in CHECKER_SPECS:
        if spec.name == name and (step is None or spec.step == step):
            return spec
    raise KeyError(name)


def specs_for_step(step):
    """Return every spec registered under one step id."""
    return tuple(spec for spec in CHECKER_SPECS if spec.step == step)


def steps():
    """Return the step ids that have at least one spec, in registration order."""
    seen = []
    for spec in CHECKER_SPECS:
        if spec.step not in seen:
            seen.append(spec.step)
    return tuple(seen)


def referenced_paths():
    """Return (script paths, module names) this table points at, for the registry sentinel."""
    scripts, modules = set(), set()
    for spec in CHECKER_SPECS:
        argv = list(spec.argv)
        if not argv:
            continue
        if argv[0] == "-m":
            modules.add(argv[1])
        elif argv[0].endswith(".py"):
            scripts.add(argv[0])
    return scripts, modules


def validate(root):
    """Return problems with the table itself: dead paths, modules without an entry point."""
    root = Path(root)
    problems = []
    scripts, modules = referenced_paths()
    for rel in sorted(scripts):
        if not (root / rel).is_file():
            problems.append(f"登记了不存在的脚本：{rel}")
    for name in sorted(modules):
        rel = Path(*name.split("."))
        if (root / (str(rel) + ".py")).is_file() or (root / rel / "__main__.py").is_file():
            continue
        problems.append(f"登记了不可执行的模块：{name}（既没有 {rel}.py，也没有 {rel}/__main__.py）")
    for spec in CHECKER_SPECS:
        for code, status in spec.exit_meaning:
            if status not in ("pass", "fail", "skipped", "unavailable", "error"):
                problems.append(f"{spec.name}/{spec.step}：退出码 {code} 映射到未知状态 {status}")
    return problems
