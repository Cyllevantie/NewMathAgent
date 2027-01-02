# -*- coding: utf-8 -*-
"""CUMCM per-paper modeling narrative contract: ``paper/paper-plan.json``.

Single source of truth for the adaptive per-problem structure:
  - validated by the assembler (``lib.paper_structure.core``);
  - enforced by the skeleton gate (``lib.validators.check_skeleton``);
  - queried by ``prose_lint`` and the Wave 2 judge prompt (``core.orchestrator.gates``).

Top-level chapters stay fixed by ``structure.json``; each problem declares 2–5 ordered
content nodes with content-bearing titles, explicit deliverables and a validation owner.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

PAPER_PLAN_REL = "paper/paper-plan.json"
WORK_PAPER_PLAN_REL = "paper-plan.json"  # relative to <root>/work/paper or <root>/paper

NODE_ORDER = ("preprocessing", "formulation", "solution", "results", "validation")
NODE_LABELS = {
    "preprocessing": "数据预处理与特征/变量构造",
    "formulation": "模型建立",
    "solution": "求解/计算方法",
    "results": "结果与答案",
    "validation": "局部检验与稳健性",
}

PROBLEM_TYPES = {
    "optimization", "prediction", "evaluation", "mechanism", "simulation", "data", "hybrid",
}
MODELING_LAYOUTS = ("unified_section", "per_problem_sections")
VALIDATION_LAYOUTS = ("standalone_compact", "inline", "hybrid")
APPENDIX_MODES = ("external_supporting", "embedded")

# Required node sets per problem type (solution required where solving is substantive).
REQUIRED_NODES_BY_TYPE: dict[str, tuple[str, ...]] = {
    "optimization": ("formulation", "solution", "results"),
    "prediction": ("preprocessing", "formulation", "results"),
    "evaluation": ("formulation", "results"),
    "mechanism": ("formulation", "solution", "results"),
    "simulation": ("formulation", "solution", "results"),
    "data": ("preprocessing", "formulation", "results"),
    "hybrid": ("formulation", "results"),  # plus solution OR explicit computation node
}

# Validation matrix: preferred check types by problem type, and disallowed statistical misfits.
VALIDATION_CHECKS = {
    "feasibility", "cost_reconciliation", "baseline_comparison", "optimality_gap",
    "sensitivity", "stability", "convergence", "residual", "error_metrics", "out_of_sample",
    "cross_validation", "interval_coverage", "weight_perturbation", "rank_stability",
    "conservation", "dimensional_check", "calibration", "ablation", "literature_comparison",
    "missing_data_sensitivity", "coverage", "holdout",
}

PREFERRED_CHECKS_BY_TYPE: dict[str, set[str]] = {
    "optimization": {"feasibility", "cost_reconciliation", "baseline_comparison", "optimality_gap", "sensitivity", "stability", "convergence"},
    "prediction": {"error_metrics", "residual", "baseline_comparison", "out_of_sample", "cross_validation", "interval_coverage", "holdout", "sensitivity"},
    "evaluation": {"weight_perturbation", "rank_stability", "baseline_comparison", "sensitivity", "ablation"},
    "mechanism": {"convergence", "conservation", "dimensional_check", "calibration", "literature_comparison", "sensitivity"},
    "simulation": {"convergence", "conservation", "dimensional_check", "calibration", "literature_comparison", "sensitivity"},
    "data": {"missing_data_sensitivity", "coverage", "residual", "error_metrics", "baseline_comparison", "holdout"},
}
PREFERRED_CHECKS_BY_TYPE["hybrid"] = set().union(*PREFERRED_CHECKS_BY_TYPE.values())

# Metrics that must NOT be forced onto problem types they do not fit.
INVALID_STAT_METRICS_FOR = {
    "optimization": ("R²", "R^2", "MAPE", "Ljung-Box"),
    "mechanism": ("MAPE", "Ljung-Box"),
    "simulation": ("MAPE", "Ljung-Box"),
    "evaluation": ("Ljung-Box",),
}

GENERIC_SUBSECTION_TITLES = frozenset({
    "具体分析", "模型准备", "模型建立", "模型求解", "结果分析",
    "模型目标与变量关系", "约束条件与模型方程", "求解算法", "求解结果与分析", "约束/方程", "结果与分析",
})

_GENERIC_SUFFIX_RE = re.compile(
    r"^(?:的)?(?:模型(?:的)?建立(?:与|和)求解|模型的建立|模型建立(?:与|和)求解|模型求解|求解与结果分析|问题分析|建模与求解|分析)$"
)
_GENERIC_AFTER_COLON = frozenset({
    "模型建立与求解", "模型的建立与求解", "模型的建立和求解", "模型建立和求解",
    "模型求解", "模型建立", "问题分析", "建模与求解", "分析", "求解", "求解结果与分析",
})
_CN_DIGITS = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_Q_PREFIX_RE = re.compile(r"^\s*问题\s*([一二三四五六七八九十两\d]+)\s*[：:]\s*(.+?)\s*$")

PROBLEM_CHAPTER_CANDIDATE_TITLES = (
    "模型检验与稳健性分析",
    "模型检验与分析",
)
VALIDATION_DEFAULT_SECTIONS = [
    "检验设计与方法选择",
    "分问题检验结果",
    "综合稳健性结论与适用边界",
]
LEGACY_FIXED_FIVE = ["具体分析", "模型准备", "模型建立", "模型求解", "结果分析"]

COMPLIANCE_ROLES = ("ai_statement", "appendix", "materials_list")


def parse_cn_int(token: str) -> int | None:
    token = str(token).strip()
    if token.isdigit():
        return int(token)
    if token in _CN_DIGITS:
        return _CN_DIGITS[token]
    if token == "十":
        return 10
    if token.startswith("十") and len(token) == 2 and token[1] in _CN_DIGITS:
        return 10 + _CN_DIGITS[token[1]]
    if len(token) == 2 and token[0] == "十" and token[1] in _CN_DIGITS:
        return 10 + _CN_DIGITS[token[1]]
    if "十" in token:
        left, _, right = token.partition("十")
        tens = _CN_DIGITS.get(left, 1) if left else 1
        ones = _CN_DIGITS.get(right, 0) if right else 0
        if tens and right in _CN_DIGITS or (left in _CN_DIGITS and right == ""):
            return tens * 10 + ones
    return None


def load_paper_plan(root: Path | str) -> dict | None:
    """Load ``paper-plan.json`` from ``<root>/paper/`` (work root) or ``<root>/work/paper/`` (workspace root)."""
    base = Path(root)
    for rel in (PAPER_PLAN_REL, f"work/{PAPER_PLAN_REL}", f"{WORK_PAPER_PLAN_REL}"):
        cand = base / rel
        if cand.is_file():
            try:
                data = json.loads(cand.read_text(encoding="utf-8-sig"))
                return data if isinstance(data, dict) else None
            except (OSError, ValueError):
                return None
    return None


def load_structure_json(root: Path | str) -> dict:
    base = Path(root)
    for rel in ("paper/structure.json", "work/paper/structure.json", "structure.json"):
        cand = base / rel
        if cand.is_file():
            try:
                data = json.loads(cand.read_text(encoding="utf-8-sig"))
                return data if isinstance(data, dict) else {}
            except (OSError, ValueError):
                return {}
    return {}


def title_is_generic(title: str, no: int | None = None) -> str | None:
    """Return a reason string when a problem title is a generic placeholder, else None."""
    s = re.sub(r"\s+", "", str(title or ""))
    if not s:
        return "标题为空"
    m = _Q_PREFIX_RE.match(str(title))
    if not m:
        return f"问题级标题须为“问题N：<核心方法/模型名>”格式（当前：{title!r}）"
    num = parse_cn_int(m.group(1))
    if no is not None and num != no:
        return f"标题中的问题编号（{m.group(1)}）与 problem no={no} 不一致"
    rest = re.sub(r"\s+", "", m.group(2))
    if len(rest) < 4:
        return f"冒号后标题过短且无实质模型/方法名：{rest!r}"
    if rest in _GENERIC_AFTER_COLON or _GENERIC_SUFFIX_RE.match(rest):
        return f"问题级标题不能只用“{rest}”等通用工序名，须写出核心方法/模型与对象（如“问题一：基于时变弧流的车队路径模型”）"
    return None


def subsection_is_generic(title: str) -> bool:
    clean = re.sub(r"\s+", "", str(title or ""))
    return clean in GENERIC_SUBSECTION_TITLES


def _required_nodes_for_type(ptype: str) -> tuple[str, ...]:
    return REQUIRED_NODES_BY_TYPE.get(ptype, ("formulation", "results"))


def validate_plan_data(plan: dict, expected_count: int | None = None) -> list[str]:
    """Validate ``paper-plan.json`` structure and cross-field contract; returns error strings."""
    issues: list[str] = []
    if not isinstance(plan, dict):
        return ["paper-plan.json 顶层必须是 JSON 对象"]
    if plan.get("schema_version") != 1:
        issues.append("paper-plan.json 的 schema_version 必须为 1")
    if str(plan.get("template") or "cumcm") != "cumcm":
        issues.append(f"paper-plan.json.template 须为 'cumcm'（当前 {plan.get('template')!r}）")

    m_layout = plan.get("modeling_layout")
    if m_layout is not None and m_layout not in MODELING_LAYOUTS:
        issues.append(f"paper-plan.json.modeling_layout={m_layout!r} 非法（可选：{', '.join(MODELING_LAYOUTS)}）")
    v_layout = plan.get("validation_layout")
    if v_layout is not None and v_layout not in VALIDATION_LAYOUTS:
        issues.append(f"paper-plan.json.validation_layout={v_layout!r} 非法（可选：{', '.join(VALIDATION_LAYOUTS)}）")
    a_mode = plan.get("appendix_mode")
    if a_mode is not None and a_mode not in APPENDIX_MODES:
        issues.append(f"paper-plan.json.appendix_mode={a_mode!r} 非法（可选：{', '.join(APPENDIX_MODES)}）")

    problems = plan.get("problems")
    if not isinstance(problems, list) or not problems:
        return issues + ["paper-plan.json.problems 必须是非空列表"]

    nos = []
    for idx, p in enumerate(problems, 1):
        if not isinstance(p, dict):
            issues.append(f"problems[{idx}] 不是对象")
            continue
        no = p.get("no")
        if not isinstance(no, int) or isinstance(no, bool) or no < 1:
            issues.append(f"problems[{idx}].no 必须是正整数")
            continue
        nos.append(no)
        ptype = str(p.get("type") or "").strip()
        if ptype not in PROBLEM_TYPES:
            issues.append(f"问题 {no} 的 type={ptype!r} 非法（可选：{', '.join(sorted(PROBLEM_TYPES))}）")
            ptype = ptype if ptype in REQUIRED_NODES_BY_TYPE else "hybrid"

        t_issue = title_is_generic(p.get("title"), no)
        if t_issue:
            issues.append(f"问题 {no} 标题不合格：{t_issue}")

        deliverables = p.get("deliverables")
        if not isinstance(deliverables, list) or not deliverables or not all(
            isinstance(d, str) and d.strip() for d in deliverables
        ):
            issues.append(f"问题 {no} 的 deliverables 必须是非空字符串列表（题目要交的数值/方案/表/文件）")

        secs = p.get("sections")
        if not isinstance(secs, list):
            issues.append(f"问题 {no} 缺 sections 列表")
            continue
        if not 2 <= len(secs) <= 5:
            issues.append(f"问题 {no} 的 sections 数量为 {len(secs)}，必须为 2–5 个小节")

        node_list: list[str] = []
        titles: list[str] = []
        for s_idx, s in enumerate(secs, 1):
            if not isinstance(s, dict):
                issues.append(f"问题 {no} 第 {s_idx} 个 section 不是对象")
                continue
            node = str(s.get("node") or "").strip()
            stitle = str(s.get("title") or "").strip()
            if node not in NODE_ORDER:
                issues.append(f"问题 {no} 第 {s_idx} 小节 node={node!r} 非法（只能取 {', '.join(NODE_ORDER)}）")
            else:
                node_list.append(node)
            if not stitle:
                issues.append(f"问题 {no} 第 {s_idx} 小节 title 为空")
            elif subsection_is_generic(stitle):
                issues.append(
                    f"问题 {no} 第 {s_idx} 小节标题 {stitle!r} 是通用占位名；"
                    "请按本节实际模型/算法/结果内容命名（如“拆单弧流混合整数模型”）"
                )
            titles.append(stitle)
        if len(titles) != len(set(titles)):
            issues.append(f"问题 {no} 的 sections 中出现重复的小节标题")

        # Order check by node rank (non-decreasing)
        ranks = [NODE_ORDER.index(n) for n in node_list if n in NODE_ORDER]
        if ranks != sorted(ranks):
            issues.append(
                f"问题 {no} 的 sections 节点顺序 {node_list} 违反 "
                "preprocessing → formulation → solution → results → validation 顺序"
            )
        if "formulation" not in node_list or "results" not in node_list:
            missing_core = [n for n in ("formulation", "results") if n not in node_list]
            issues.append(f"问题 {no} 缺核心内容节点：{', '.join(missing_core)}（formulation 与 results 不可省略）")

        required = _required_nodes_for_type(ptype)
        missing_req = [n for n in required if n not in node_list]
        if missing_req:
            # prediction allows preprocessing merged into formulation only if explicitly waived in contents
            issues.append(
                f"问题 {no}（type={ptype}）缺少该题型必需节点 {', '.join(missing_req)}"
                "（如某步确已并入其他小节，须在该题型允许合并的前提下调整 type 或在节点内容中说明）"
            )
        if ptype == "hybrid" and "solution" not in node_list and not p.get("solution_merged"):
            issues.append(
                f"问题 {no}（type=hybrid）须包含 solution 节点（若计算过程并入模型建立，"
                "请在 plan 中显式标注 \"solution_merged\": true 并在 formulation 内写明算法/参数）"
            )
        vo = str(p.get("validation_owner") or "").strip()
        if vo not in ("problem", "chapter6"):
            issues.append(f"问题 {no} 的 validation_owner 须为 'problem' 或 'chapter6'（当前 {vo!r}）")
        if vo == "problem" and "validation" not in node_list:
            issues.append(f"问题 {no} 声明 validation_owner='problem'，但 sections 中没有 validation 节点")
        if vo == "chapter6" and "validation" in node_list and not p.get("validation_in_problem_also"):
            # Allow short local pointer or local-only perturbation only if explicitly justified
            issues.append(
                f"问题 {no} 声明 validation_owner='chapter6'，但 sections 又列了 validation 小节"
                "（避免与第六章重复；如该小节只写本问特有局部校核，请设 \"validation_in_problem_also\": true 并说明边界）"
            )

    if nos != list(range(1, len(nos) + 1)):
        issues.append(f"problems 的 no 必须从 1 连续递增排列（当前 {nos}）")
    if expected_count is not None and len(problems) != expected_count:
        issues.append(
            f"paper-plan.json 声明了 {len(problems)} 个问题，但 structure/problem_count={expected_count}（必须一致）"
        )

    # depends_on validation
    all_nos = set(nos)
    for p in problems:
        if not isinstance(p, dict):
            continue
        deps = p.get("depends_on") or []
        if not isinstance(deps, list):
            issues.append(f"问题 {p.get('no')} 的 depends_on 必须是数组")
        else:
            bad = [
                d for d in deps
                if not (isinstance(d, int) and not isinstance(d, bool) and d in all_nos and d != p.get("no"))
                and d != "shared_base"
            ]
            if bad:
                issues.append(f"问题 {p.get('no')} 的 depends_on 含非法引用（正整数或 'shared_base'）：{bad}")

    sb = plan.get("shared_base")
    if sb is not None:
        if not isinstance(sb, dict):
            issues.append("shared_base 必须是对象")
        else:
            en = bool(sb.get("enabled", False))
            if en:
                contents = sb.get("contents") or []
                if not isinstance(contents, list) or len(contents) < 1:
                    issues.append("shared_base.enabled=true 时 contents 须为非空列表（列出跨问复用的基础内容）")
                if not str(sb.get("title") or "共用建模基础").strip():
                    issues.append("shared_base.title 不能为空")
                # At least 2 problems depend on shared base (explicit depends_on or cross-reference)
                dependents = [
                    p for p in problems if isinstance(p, dict) and (
                        p.get("uses_shared_base") is True
                        or (isinstance(p.get("depends_on"), list) and "shared_base" in p.get("depends_on"))
                    )
                ]
                # Numeric deps only reference problem numbers; allow >=2 problems referencing shared base text
                if len(dependents) < 2:
                    dependents = [
                        p for p in problems if isinstance(p, dict)
                        and (p.get("uses_shared_base") is True
                             or "shared_base" in (p.get("depends_on") or [])
                             or "shared" in [str(x) for x in (p.get("depends_on") or [])])
                    ]
                if len(dependents) < 2:
                    # Fallback: shared_base.contents non-empty and >=2 problems exist -> count referenced via shared_base_ref
                    ref_users = [
                        p for p in problems if isinstance(p, dict)
                        and (p.get("uses_shared_base") is True or p.get("shared_base_ref"))
                    ]
                    if len(ref_users) < 2:
                        issues.append(
                            "shared_base.enabled=true 但声明使用该共用基础的 problem 不足 2 个"
                            "（请在至少 2 个 problem 中设置 \"uses_shared_base\": true，避免为凑结构开空章）"
                        )

    gv = plan.get("global_validation")
    if v_layout == "inline":
        # Full inline validation: every problem must own its own validation node.
        non_local = [
            p.get("no") for p in problems
            if isinstance(p, dict) and p.get("validation_owner") != "problem"
        ]
        if non_local:
            issues.append(
                f"validation_layout='inline'（全内嵌检验，不设独立第六章）时，所有问题须设 validation_owner='problem' 并在 sections 包含 validation 节点（未设置：{non_local}）"
            )
        if isinstance(gv, dict) and gv.get("checks"):
            issues.extend(validate_global_validation(gv, nos, problems))
    else:
        issues.extend(validate_global_validation(gv, nos, problems))

    return issues


def validate_global_validation(gv: dict | None, problem_nos: list[int] | None = None, problems: list | None = None) -> list[str]:
    """Validate chapter 6 verification matrix against declared problem types."""
    issues: list[str] = []
    if not isinstance(gv, dict):
        return ["paper-plan.json 缺 global_validation（验证矩阵）对象"]
    ch_title = str(gv.get("chapter_title") or PROBLEM_CHAPTER_CANDIDATE_TITLES[0]).strip()
    if not ch_title:
        issues.append("global_validation.chapter_title 不能为空")
    checks = gv.get("checks")
    if not isinstance(checks, list) or not checks:
        return issues + ["global_validation.checks 必须是非空列表"]

    types_present: set[str] = set()
    covered: set[int] = set()
    for idx, c in enumerate(checks, 1):
        if not isinstance(c, dict):
            issues.append(f"global_validation.checks[{idx}] 不是对象")
            continue
        ctype = str(c.get("type") or "").strip()
        types_present.add(ctype)
        if ctype not in VALIDATION_CHECKS:
            issues.append(f"global_validation.checks[{idx}] 的检验类型 {ctype!r} 不在验证矩阵支持列表内")
        cov = c.get("covers") or []
        if not isinstance(cov, list) or not cov:
            issues.append(f"检验 {ctype} 的 covers 必须列出覆盖的问题编号（非空）")
            continue
        for n in cov:
            if problem_nos and n not in problem_nos:
                issues.append(f"检验 {ctype} 的 covers 引用了不存在的问题 {n}")
            else:
                covered.add(n)
        # Range flexibility: any explicit range with justification is fine (no ±20% hardcode)
        if not str(c.get("method") or c.get("range") or c.get("note") or "").strip() and ctype in ("sensitivity", "stability"):
            issues.append(f"检验 {ctype} 须写明扰动范围依据（range）或方法（method）")

    if len(types_present) < 2:
        issues.append(
            f"全篇验证矩阵至少包含 2 种不同检验（当前仅 {sorted(types_present)}；按题型选方法，不强制 R² 或 ±20%）"
        )
    if problem_nos:
        uncovered = [n for n in problem_nos if n not in covered]
        # Problems owning validation locally are exempt from chapter6 covers
        locally_owned = set()
        for p in problems or []:
            if isinstance(p, dict) and p.get("validation_owner") == "problem":
                locally_owned.add(p.get("no"))
        missing_cov = [n for n in uncovered if n not in locally_owned]
        if missing_cov:
            issues.append(f"问题 {missing_cov} 未在 global_validation.checks 中被覆盖，也未设置 validation_owner='problem'")

    # Type-specific forbidden metric checks and prediction mandatory error check
    pred_nos = set()
    if problems:
        for p in problems:
            if isinstance(p, dict) and p.get("type") == "prediction":
                pred_nos.add(p.get("no"))
    if pred_nos:
        pred_error_covered = set()
        for c in checks:
            if not isinstance(c, dict):
                continue
            if c.get("type") in {"error_metrics", "residual", "out_of_sample", "cross_validation", "holdout"}:
                pred_error_covered.update(c.get("covers") or [])
            # In-problem prediction residual coverage also counts if declared locally
        for p in problems or []:
            if isinstance(p, dict) and p.get("type") == "prediction" and p.get("validation_owner") == "problem":
                pred_error_covered.add(p.get("no"))
        miss_err = [n for n in sorted(pred_nos) if n not in pred_error_covered]
        if miss_err:
            issues.append(f"预测/统计类问题 {miss_err} 必须包含样本外误差/残差指标检验（error_metrics/residual/out_of_sample）")

    for c in checks:
        if not isinstance(c, dict):
            continue
        notes = str(c.get("method") or "") + " " + str(c.get("range") or "") + " " + str(c.get("note") or "")
        ctype = str(c.get("type") or "")
        for n in c.get("covers") or []:
            ptype = next((p.get("type") for p in (problems or []) if isinstance(p, dict) and p.get("no") == n), None)
            bad = INVALID_STAT_METRICS_FOR.get(str(ptype), ())
            for b in bad:
                if b in notes:
                    issues.append(f"问题 {n}（{ptype} 题型）不应强求统计指标 {b}，请改用该题型适配的检验（如可行性/守恒/基线）")
            if ctype == "sensitivity" and "±20" in notes and not c.get("range_basis"):
                issues.append(
                    f"问题 {n} 的 sensitivity 直接写死 ±20% 但未给 range_basis 依据；"
                    "扰动幅度应按数据波动/参数不确定度选取（如 ±5%、±10%）并写明理由"
                )
    return issues
