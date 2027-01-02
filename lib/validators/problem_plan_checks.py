# -*- coding: utf-8 -*-
"""Skeleton and content checks driven by CUMCM ``paper/paper-plan.json``.

Kept separate from ``check_skeleton.py`` so the plan-driven logic stays readable and unit-testable;
``check_skeleton`` imports and calls these functions in both role and legacy branches for CUMCM.
"""
from __future__ import annotations

import re
from pathlib import Path

from lib.paper_structure.plan import (
    COMPLIANCE_ROLES,
    NODE_ORDER,
    VALIDATION_DEFAULT_SECTIONS,
    load_paper_plan,
    load_structure_json,
    subsection_is_generic,
    validate_global_validation,
    validate_plan_data,
)
from lib.validators.skeleton_tex import _balanced, _prose_len, _strip_comment

_DISPLAY_MATH_RE = re.compile(
    r"\\begin\{(equation|align|gather|multline|flalign|alignat|eqnarray|empheq|modelconstraints)\*?\}"
    r"(?:\s*\[[^\]]*\])*(?:\s*\{[^{}]*\})*(.*?)\\end\{\1\*?\}"
    r"|\\corebox(?:\s*\[[^\]]*\])?\s*\{((?:[^{}]|\{[^{}]*\})*)\}"
    r"|\\\[(.*?)\\\]"
    r"|\$\$(.*?)\$\$",
    re.S,
)
_EQ_REF_RE = re.compile(r"\\(?:eqref|ref|cref|Cref|autoref)\s*\{[^}]+\}")
_FIG_TAB_REF_RE = re.compile(r"\\(?:ref|cref|Cref|autoref)\s*\{[^}]*(?:fig|tab|tbl)[^}]*\}", re.I)
_HEADING_RE = re.compile(r"\\(section|subsection|subsubsection)\*?\s*\{")

LEGACY_SUBSECTION_NAMES = frozenset({"具体分析", "模型准备", "模型建立", "模型求解", "结果分析"})


def _read_clean(path: Path) -> str:
    try:
        return "\n".join(_strip_comment(line) for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines())
    except OSError:
        return ""


def _parse_subsub_blocks(text: str) -> list[tuple[str, str]]:
    """Return [(subsubsection_title, body), ...] in file order (excluding headings)."""
    matches = list(re.finditer(r"\\subsubsection\*?\s*\{", text))
    out = []
    for i, m in enumerate(matches):
        title = _balanced(text, m.end())
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body_start = min(end, m.end() + len(title) + 1)
        body = text[body_start:end]
        subsec_next = re.search(r"\\(?:sub)?section\*?\s*\{", body)
        if subsec_next:
            body = body[: subsec_next.start()]
        out.append((title.strip(), body))
    return out


def _balanced_brace_at(text: str, open_brace_end: int) -> str:
    inner = _balanced(text, open_brace_end)
    return "{" + inner + "}"


def _section_blocks(text: str) -> list[tuple[str, str]]:
    """Return [(section_title, body), ...]."""
    matches = list(re.finditer(r"\\section\*?\s*\{", text))
    out = []
    for i, m in enumerate(matches):
        inner = _balanced(text, m.end())
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        after = min(end, m.end() + len(inner) + 1)
        out.append((inner.strip(), text[after:end]))
    return out


def _subsection_blocks(text: str) -> list[tuple[str, str]]:
    """Return [(subsection_title, body), ...]."""
    matches = list(re.finditer(r"\\subsection\*?\s*\{", text))
    out = []
    for i, m in enumerate(matches):
        inner = _balanced(text, m.end())
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        after = min(end, m.end() + len(inner) + 1)
        out.append((inner.strip(), text[after:end]))
    return out


def is_cumcm_root(root: Path) -> bool:
    from lib.paper_profile import normalize_template_id

    st = load_structure_json(root)
    tpl = normalize_template_id(st.get("template"))
    if tpl:
        return tpl == "cumcm" or st.get("language") == "zh"
    plan = load_paper_plan(root)
    if plan:
        return True
    return False


def _compliance_role_problems(root: Path, structure: dict) -> list[str]:
    """Official compliance roles cannot be explicitly disabled (respecting 2026 external_supporting appendix mode)."""
    if not structure:
        return []
    from lib.paper_checks.zh_compliance import (
        explicit_disabled_compliance_roles,
        is_cumcm_structure,
        is_external_appendix_mode,
        is_full_assembled_plan,
    )
    if not is_cumcm_structure(structure):
        return []
    problems = list(explicit_disabled_compliance_roles(structure))
    if not is_full_assembled_plan(structure):
        return problems
    enabled = list(structure.get("enabled") or [])
    disabled = set(structure.get("disabled") or [])
    roles = structure.get("roles") if isinstance(structure.get("roles"), dict) else {}
    req_roles = ("ai_statement",) if is_external_appendix_mode(structure) else COMPLIANCE_ROLES
    for rid in req_roles:
        if rid not in disabled and enabled and rid not in enabled:
            problems.append(f"国赛官方合规角色 {rid} 未在 structure.enabled 中启用（不可禁用）")
        r_spec = roles.get(rid)
        if rid == "ai_statement" and isinstance(r_spec, dict) and r_spec.get("disablable") is True:
            problems.append(f"role {rid} 的 disablable 应为 false（官方合规角色不可禁用）")
    return problems


def _plan_structure_problems(root: Path) -> list[str]:
    """Validate paper-plan.json against 5_problemN.tex headings & node structure (blocking)."""
    st = load_structure_json(root)
    plan = load_paper_plan(root)
    sec_dir = Path(root) / "paper" / "sections"

    # Compliance check runs independently of paper-plan presence
    problems = list(_compliance_role_problems(root, st))

    if plan is None:
        from lib.paper_checks.zh_compliance import is_full_assembled_plan
        files = sorted(sec_dir.glob("5_problem*.tex")) if sec_dir.is_dir() else []
        is_full_model = is_full_assembled_plan(st) or bool(
            st.get("enabled") and "model" in st.get("enabled") and st.get("paper_structure_sha256")
        )
        if files or is_full_model:
            problems.append(
                "缺少或无法读取 paper/paper-plan.json —— 国赛第五节必须按 paper-plan.json 声明的"
                "内容节点写作；当前文件未声明内容节点或仍使用固定流程格子模板（具体分析、模型准备等），请先编写 paper-plan.json 并同步改写小节标题"
            )
        return problems

    # Schema & contract issues (filter out warnings-level verbosity: validate_plan_data returns blocking contract errors)
    expected_count = st.get("problem_count") if isinstance(st.get("problem_count"), int) else None
    plan_issues = validate_plan_data(plan, expected_count=expected_count)
    # validate_plan_data with expected_count=None handles count check via problems
    problems.extend(f"[paper-plan] {msg}" for msg in plan_issues)

    if not isinstance(plan.get("problems"), list):
        return problems

    modeling_layout = str(plan.get("modeling_layout") or st.get("modeling_layout") or "unified_section").strip().lower()
    per_problem_sec = modeling_layout == "per_problem_sections"

    for p in plan["problems"]:
        if not isinstance(p, dict) or not isinstance(p.get("no"), int):
            continue
        no = p["no"]
        fpath = sec_dir / f"5_problem{no}.tex"
        if not fpath.is_file():
            problems.append(f"缺 5_problem{no}.tex（paper-plan.json 声明了问题 {no}）")
            continue
        text = _read_clean(fpath)
        if re.search(r"<(?:内容化标题|核心方法与对象模型名)[^>]*>", text):
            # Template starter left unfilled -> report as unwritten placeholder
            problems.append(f"5_problem{no}.tex 仍含模板占位标题（<...>），请按 paper-plan.json 的 title 填入实际标题与内容")
            continue

        top_blocks = _section_blocks(text) if per_problem_sec else _subsection_blocks(text)
        top_cmd = r"\section" if per_problem_sec else r"\subsection"
        node_blocks = _subsection_blocks(text) if per_problem_sec else _parse_subsub_blocks(text)
        node_cmd = r"\subsection" if per_problem_sec else r"\subsubsection"

        sub_heads = [t for t, _ in top_blocks]
        want_sub = str(p.get("title") or "").strip()
        if sub_heads != [want_sub]:
            problems.append(
                f"5_problem{no}.tex 的 {top_cmd} 标题 {sub_heads} 与 paper-plan.json 的 title「{want_sub}」不一致"
                f"（禁止“问题N的模型的建立和求解”等泛词标题）"
            )

        actual_titles = [t for t, _ in node_blocks]
        want_sections = [s for s in (p.get("sections") or []) if isinstance(s, dict)]
        want_titles = [str(s.get("title") or "").strip() for s in want_sections]

        # Reject legacy fixed five outright with migration hint
        if len(actual_titles) >= 4 and all(t in LEGACY_SUBSECTION_NAMES for t in actual_titles):
            problems.append(
                f"5_problem{no}.tex 仍使用旧五段式通用小节 {actual_titles} —— "
                "已废弃（迁移：按 paper-plan.json 声明的 2–5 个内容节点重命名标题并重新组织正文）"
            )
        else:
            if actual_titles != want_titles:
                problems.append(
                    f"5_problem{no}.tex 的 {node_cmd} 序列与 paper-plan.json 的 sections 不一一对应：\n"
                    f"    实际：{actual_titles}\n    计划：{want_titles}"
                    "（plan 外多出的小节须先补进 plan，缺节须补齐）"
                )
            legacy_used = [t for t in actual_titles if subsection_is_generic(t)]
            if legacy_used and not (len(actual_titles) == len(want_titles) and set(actual_titles) != set(want_titles)):
                problems.append(
                    f"5_problem{no}.tex 含通用工序占位小节名 {legacy_used}；标题须写出具体内容（如模型名、算法名、对象）"
                )

    # shared_base consistency with model_section.tex wrapper
    sb = plan.get("shared_base") or {}
    if sb.get("enabled"):
        wrapper = Path(root) / "paper" / "blocks" / "model_section.tex"
        wtext = _read_clean(wrapper)
        want_sb_title = str(sb.get("title") or "共用建模基础").strip()
        if not any(want_sb_title in t for t, _ in (_section_blocks(wtext) + _subsection_blocks(wtext))):
            problems.append(
                f"paper-plan.json 启用 shared_base（{want_sb_title}），但 blocks/model_section.tex 中未写对应的「{want_sb_title}」标题"
            )

    # Check chapter 6 headings aligned with global_validation (skip when validation_layout='inline' or check disabled)
    val_layout = str(plan.get("validation_layout") or st.get("validation_layout") or "standalone_compact").strip().lower()
    if val_layout != "inline" and (not st.get("enabled") or "check" in (st.get("enabled") or [])):
        problems.extend(_check_chapter_problems(root, plan, st))
    return problems


def _check_chapter_problems(root: Path, plan: dict, st: dict) -> list[str]:
    ch6 = Path(root) / "paper" / "sections" / "6_check.tex"
    if not ch6.is_file():
        return []
    text = _read_clean(ch6)
    if re.search(r"<[^>{}]{1,40}>", text):
        return []  # unfilled template placeholders handled at writing stage
    gv = plan.get("global_validation") or {}
    want_ch_title = str(gv.get("chapter_title") or "模型检验与稳健性分析").strip()
    sec_heads = [t for lvl, t in _all_sec_heads(text) if lvl == "section"]
    problems = []
    if sec_heads and want_ch_title not in sec_heads and not any(h in sec_heads for h in ("模型检验与分析", "模型检验与稳健性分析")):
        problems.append(f"6_check.tex 的章标题 {sec_heads} 应与 plan.global_validation.chapter_title「{want_ch_title}」一致")
    # Custom subsections allowed: global_validation.sections or defaults
    want_subs = gv.get("sections")
    if isinstance(want_subs, list) and want_subs and all(isinstance(x, str) for x in want_subs):
        actual_subs = [t for t, _ in _subsection_blocks(text)]
        if actual_subs and actual_subs != want_subs:
            problems.append(f"6_check.tex 二级标题 {actual_subs} 与 plan.global_validation.sections {want_subs} 不一致")
    return problems


def _all_sec_heads(text: str) -> list[tuple[str, str]]:
    return [(m.group(1), _balanced(text, m.end())) for m in _HEADING_RE.finditer(text)]


def _node_body(root: Path, no: int, node: str, p: dict, *, per_problem_sec: bool | None = None) -> str | None:
    fpath = Path(root) / "paper" / "sections" / f"5_problem{no}.tex"
    if not fpath.is_file():
        return None
    text = _read_clean(fpath)
    if per_problem_sec is None:
        plan = load_paper_plan(root) or {}
        st = load_structure_json(root) or {}
        per_problem_sec = str(plan.get("modeling_layout") or st.get("modeling_layout") or "unified_section").lower() == "per_problem_sections"
    blocks = _subsection_blocks(text) if per_problem_sec else _parse_subsub_blocks(text)
    secs = [s for s in (p.get("sections") or []) if isinstance(s, dict)]
    bodies = []
    for idx, s in enumerate(secs):
        if s.get("node") == node and idx < len(blocks):
            bodies.append(blocks[idx][1])
    return "\n\n".join(bodies) if bodies else None


def _node_content_problems(root: Path, stage: str = "write") -> list[str]:
    """Blocking only for missing formulation/results substance; advisory-level hints for optional nodes."""
    plan = load_paper_plan(root)
    if not isinstance(plan, dict) or not isinstance(plan.get("problems"), list):
        return []
    problems: list[str] = []
    for p in plan["problems"]:
        if not isinstance(p, dict) or not isinstance(p.get("no"), int):
            continue
        no = p["no"]
        fpath = Path(root) / "paper" / "sections" / f"5_problem{no}.tex"
        if not fpath.is_file():
            continue
        raw_text = fpath.read_text(encoding="utf-8-sig", errors="replace")
        if re.search(r"<(?:内容化标题|核心方法与对象模型名)[^>]*>", raw_text):
            continue  # placeholders reported in _plan_structure_problems

        form_body = _node_body(root, no, "formulation", p)
        res_body = _node_body(root, no, "results", p)
        sol_body = _node_body(root, no, "solution", p)
        val_body = _node_body(root, no, "validation", p)

        # formulation: must have >=1 numbered/display equation OR explicit constraint/objective math block, and symbols explained
        if form_body is not None and _prose_len(form_body) > 30:
            has_display = bool(_DISPLAY_MATH_RE.search(form_body))
            has_math = has_display or "$" in form_body or bool(_EQ_REF_RE.search(form_body))
            if not has_math:
                problems.append(
                    f"5_problem{no}.tex formulation 节点缺数学表达（未见公式/约束方程）——模型建立须给出目标函数/控制方程/约束公式"
                )
            elif has_display and not re.search(r"其中|式中|这里|此处|表示|记为", form_body):
                problems.append(
                    f"5_problem{no}.tex formulation 节点的公式后缺少“其中/式中”符号解释段"
                )

        # solution: if present, check non-empty content (algorithm/steps/params or analytic derivation)
        if sol_body is not None and _prose_len(sol_body) < 30 and "$" not in sol_body and not _DISPLAY_MATH_RE.search(sol_body):
            problems.append(f"5_problem{no}.tex solution 节点内容过短（空壳小节），需写明算法步骤/参数/停止条件或解析求解推导")

        # results: must not be empty; deliverable answer + numeric/evidence anchor
        if res_body is not None:
            res_prose = _prose_len(res_body)
            from lib.validators.package_integration import TABLE_FIG_PRESENCE_RE
            has_blk = "table" in res_body or "tblr" in res_body or "threelinetable" in res_body or "notedtable" in res_body
            if res_prose < 20 and "\\ResultValue" not in res_body and not has_blk:
                problems.append(f"5_problem{no}.tex results 节点为空壳（既无结果文字也无表格/结果宏）")
            else:
                has_numeric_anchor = bool(re.search(r"\d|\\ResultValue", res_body))
                has_table_or_fig = bool(TABLE_FIG_PRESENCE_RE.search(res_body) or _FIG_TAB_REF_RE.search(res_body))
                if not has_numeric_anchor and not has_table_or_fig:
                    problems.append(
                        f"5_problem{no}.tex results 节点既没有数值（数字或 \\ResultValue）也没有方案表/结果图——"
                        "结果与答案必须给出可核查的结果证据"
                    )
                deliverables = [str(d).strip() for d in (p.get("deliverables") or []) if str(d).strip()]
                if deliverables:
                    has_answer_closure = bool(
                        re.search(r"问题\s*[一二三四五六七八九十\d]+\s*(?:的)?(?:答案|结果|解|方案)|因此|由此|综上|可得|得到|求得|即[为：:]", res_body)
                    )
                    if not has_answer_closure:
                        problems.append(
                            f"5_problem{no}.tex results 节点缺少明确的答案收口句（未找到“因此/由此/问题N的答案”类直接回答题目的语句）"
                        )

        if val_body is not None and val_body.strip():
            if not re.search(r"\d|\\ResultValue|\\%|±|\\pm", val_body):
                problems.append(f"5_problem{no}.tex validation 节点未给出任何数字/阈值/误差/扰动幅度量化证据")
    return problems


def results_node_bodies(root: Path, p_path: Path) -> list[str] | None:
    """For _emphasis_problems: return bodies of `results` node subsections from plan, else None."""
    plan = load_paper_plan(root)
    if not isinstance(plan, dict):
        return None
    m = re.fullmatch(r"5_problem(\d+)\.tex", p_path.name)
    if not m:
        return None
    no = int(m.group(1))
    p = next((x for x in plan.get("problems") or [] if isinstance(x, dict) and x.get("no") == no), None)
    if not p:
        return None
    body = _node_body(root, no, "results", p)
    if body is not None:
        return [body]
    # fallback to last subsubsection
    blocks = _parse_subsub_blocks(_read_clean(p_path))
    return [blocks[-1][1]] if blocks else []


def analysis_length_problems(root: Path) -> list[str]:
    """Enforce concise per-question analysis: hollow (<35 chars) or bloated (>480 chars) -> FAIL.

    Target per question: ~150–300 chars, warn >340 chars, FAIL >480 chars (whole section <=1.8p).
    """
    from lib.validators.skeleton_tex import _prose_len as plen

    p = Path(root) / "paper" / "sections" / "2_analysis.tex"
    if not p.is_file():
        return []
    text = _read_clean(p)
    subs = _subsection_blocks(text)
    problems = []
    for title, body in subs:
        m = re.match(r"^\s*问题\s*([零一二三四五六七八九十\d]+)\s*(?:的|：|:)", title)
        if not m:
            continue
        cleaned = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})?", " ", body)
        n = plen(cleaned)
        if 0 < n < 35:
            problems.append(
                f"2_analysis.tex: 「{title}」正文仅约 {n} 字，内容空壳（至少写清要交的交付物、难点特征与路线理由）"
            )
        elif n > 480:
            problems.append(
                f"2_analysis.tex: 「{title}」正文约 {n} 字，超过 480 字硬上限（建议约 150–320 字）；"
                "请精简为「交付物→难点→路线理由→接口」，把算法细节与公式留给建模主章"
            )
    return problems


def analysis_length_warnings_new(root: Path) -> list[str]:
    from lib.validators.skeleton_tex import _prose_len as plen
    p = Path(root) / "paper" / "sections" / "2_analysis.tex"
    if not p.is_file():
        return []
    text = _read_clean(p)
    warnings = []
    total_chars = 0
    for title, body in _subsection_blocks(text):
        m = re.match(r"^\s*问题\s*([零一二三四五六七八九十\d]+)\s*(?:的|：|:)", title)
        if not m:
            continue
        cleaned = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})?", " ", body)
        n = plen(cleaned)
        total_chars += n
        if 340 < n <= 480:
            warnings.append(
                f"2_analysis.tex: 「{title}」约 {n} 字偏长（建议约 150–320 字），可压缩冗余阐述，把求解细节留给建模主章"
            )
        elif 0 < n < 90:
            warnings.append(
                f"2_analysis.tex: 「{title}」约 {n} 字偏短，确认已写清交付物/难点/路线理由/接口"
            )
    if total_chars > 1400:
        warnings.append(
            f"2_analysis.tex: 各问分析合计约 {total_chars} 字，全节可能超过 1.8 页，建议精炼表述"
        )
    return warnings
