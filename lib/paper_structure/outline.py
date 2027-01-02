# -*- coding: utf-8 -*-
"""MCM/ICM English paper writing contract: ``paper/outline.json``.

Single source of truth for English contest paper structure, task recipes,
deliverable documents, page budgets and Summary claims. Consumed by:
  - lib.paper_structure.core (assemble + check)
  - lib.validators.check_skeleton / prose_lint
  - lib.gate.checks.u5_checks (outline_check, summary_contract_check, deliverable_document_check)
  - lib.publication.preflight
"""
from __future__ import annotations

import json
import re
from pathlib import Path

OUTLINE_REL = "paper/outline.json"
OUTLINE_WORK_REL = "outline.json"

# 8 recipes: 7 task-type recipes + generic fallback
RECIPES: dict[str, tuple[str, ...]] = {
    "mechanism_dynamics": ("System Boundary", "Governing Equations", "Calibration and Checks"),
    "estimation_inverse": ("Problem Analysis", "Model Framework", "Results and Validation"),
    "prediction": ("Prediction Target", "Model and Baseline", "Out-of-Sample Evaluation"),
    "rule_comparison": ("Rules and Comparison Design", "Comparative Results", "Case Study", "Conclusion and Recommendation"),
    "factor_explanation": ("Problem Analysis", "Model Framework", "Empirical Results", "Summary of Key Findings"),
    "design_optimization": ("Problem Statement", "Evaluation Criteria", "Proposed Method", "Feasibility and Trade-offs", "Results"),
    "evaluation_policy": ("Criteria and Stakeholders", "Scenario Comparison", "Recommendation"),
    "generic": ("Task Definition", "Method and Evidence", "Results and Validation"),
}

# prompt_verb canonical categories -> recipe
PROMPT_VERB_TO_RECIPE = {
    "mechanism_dynamics": "mechanism_dynamics",
    "estimate": "estimation_inverse",
    "estimate_infer": "estimation_inverse",
    "prediction": "prediction",
    "predict_classify": "prediction",
    "compare": "rule_comparison",
    "rule_comparison": "rule_comparison",
    "explain": "factor_explanation",
    "factor_explanation": "factor_explanation",
    "design": "design_optimization",
    "optimize": "design_optimization",
    "design_optimize": "design_optimization",
    "evaluate": "evaluation_policy",
    "evaluate_policy": "evaluation_policy",
    "recommend": "evaluation_policy",
    "evaluation_policy": "evaluation_policy",
    "generic": "generic",
}

GENERIC_MODEL_TITLES = frozenset({
    "model development", "model formulation and solution", "model formulation and solutions",
    "model building", "model establishment", "models", "model", "model development and solution",
    "model development and solutions",
})
# Only the fixed template's boilerplate process cells are banned outright.
# Recipe canonical steps (e.g. "Results", "Problem Analysis") are NEVER in this set.
GENERIC_SUBSECTION_TITLES = frozenset({
    "problem decomposition and data provenance",
    "model selection and formulation",
    "solution, verification, and results",
    "solution verification and results",
    "model building and solving",
    "specific analysis", "model preparation",  # Chinese template leakage in English text
})

DOC_TYPES = ("memo", "letter", "article", "brief", "flyer", "guidance")
# Task-contract role names map onto document types (TASK_CONTRACT uses role: letter/memo/flyer/guidance)
DOC_TYPE_LABELS = {
    "memo": "Memorandum",
    "letter": "Letter to the Decision Maker",
    "article": "Article",
    "brief": "Policy Brief",
    "flyer": "Flyer",
    "guidance": "Guidance",
}

DOC_START_MACRO = r"\DocumentStart"
DOC_END_MACRO = r"\DocumentEnd"


def normalize_heading(text: str) -> str:
    """Case-insensitive whitespace/punctuation-tolerant English heading normalization."""
    t = str(text or "").strip().lower()
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\s*([:;,])\s*", r"\1 ", t)
    return t.strip(" .:").strip()


def recipe_matches(recipe_name: str, subsections: list[str], optional_extra: list[str] | None = None) -> tuple[bool, str]:
    """Check subsections against a recipe (or mixed(a,b)) while allowing explicit recipe extensions.

    Rules (§5.4.3):
      - For standard recipe: subsections must contain the recipe's core subsections in relative order
        (allowing extra domain-specific subsections declared in outline, or exact match).
      - Every subsection must be specific and non-empty (generic template cells are rejected separately).
    """
    optional_extra = optional_extra or []
    recipe_name = str(recipe_name or "").strip()
    mix = re.fullmatch(r"mixed\(([a-z_]+)\s*,\s*([a-z_]+)\)", recipe_name)
    if mix:
        r1, r2 = mix.group(1), mix.group(2)
        if r1 not in RECIPES or r2 not in RECIPES:
            return False, f"混合 recipe 代号未在 7 类 recipe 中：{recipe_name}"
        for core in RECIPES[r1] + RECIPES[r2]:
            if not _has_matching(core, subsections):
                return False, f"混合 recipe {recipe_name} 缺少核心子节 {core!r}"
        return True, ""

    if recipe_name not in RECIPES:
        return False, f"未知 recipe={recipe_name!r}（可选：{', '.join(RECIPES)} 或 mixed(a,b)）"
    core = list(RECIPES[recipe_name])
    # Subsequence check: all core steps appear in order (or match stem semantically)
    pos = 0
    for c in core:
        found = False
        while pos < len(subsections):
            if _is_related_subsection(subsections[pos], c):
                found = True
                pos += 1
                break
            pos += 1
        if not found:
            return False, f"{recipe_name} recipe 缺少或顺序颠倒核心子节「{c}」（当前：{subsections}）"
    return True, ""


_SUBSECTION_SYNONYMS: tuple[frozenset[str], ...] = (
    frozenset({"formulation", "framework", "model", "equations", "governing", "architecture", "methodology", "method", "design", "approach", "mechanism"}),
    frozenset({"results", "findings", "outcomes", "output", "performance", "insights", "evaluation", "impact", "implications"}),
    frozenset({"validation", "calibration", "verification", "checks", "testing", "robustness", "sensitivity", "benchmark", "backtest"}),
    frozenset({"criteria", "objectives", "metrics", "stakeholders", "rules", "indicators", "targets"}),
    frozenset({"comparison", "comparative", "baseline", "scenario", "scenarios", "ablation", "tradeoffs", "feasibility"}),
    frozenset({"analysis", "statement", "definition", "boundary", "motivation", "intuition", "context", "background"}),
    frozenset({"recommendation", "recommendations", "policy", "conclusion", "conclusions", "summary", "action", "strategy", "protocol"}),
)


def _synonym_group(word: str) -> int | None:
    for idx, grp in enumerate(_SUBSECTION_SYNONYMS):
        if word in grp:
            return idx
    return None


def _is_related_subsection(actual: str, canonical: str) -> bool:
    a, c = normalize_heading(actual), normalize_heading(canonical)
    if a == c:
        return True
    stop = {"and", "the", "of", "for", "with", "in", "on", "to", "a", "an", "our", "by", "from"}
    at = {w for w in re.findall(r"[a-z]+", a) if w not in stop}
    ct = {w for w in re.findall(r"[a-z]+", c) if w not in stop}
    if not ct or not at:
        return False
    # Exact token overlap (at least 1 substantive word) or shared semantic role group
    if at & ct:
        return True
    a_groups = {g for w in at if (g := _synonym_group(w)) is not None}
    c_groups = {g for w in ct if (g := _synonym_group(w)) is not None}
    return bool(a_groups & c_groups)


def get_model_chapters(outline: dict | None) -> list[dict]:
    """Return thematic model_chapters if present, otherwise legacy tasks."""
    if not isinstance(outline, dict):
        return []
    mc = outline.get("model_chapters")
    if isinstance(mc, list) and mc:
        return [c for c in mc if isinstance(c, dict)]
    tasks = outline.get("tasks")
    if isinstance(tasks, list) and tasks:
        return [t for t in tasks if isinstance(t, dict)]
    return []


def uses_thematic_chapters(outline: dict | None) -> bool:
    return bool(isinstance(outline, dict) and isinstance(outline.get("model_chapters"), list) and outline["model_chapters"])


def _has_matching(c: str, subs: list[str]) -> bool:
    return any(_is_related_subsection(s, c) for s in subs)


def is_generic_model_section(title: str) -> bool:
    n = normalize_heading(title)
    if n in GENERIC_MODEL_TITLES:
        return True
    # Bare Task/Problem/Model N without real model/domain title
    m = re.match(r"^(?:task|problem|model)\s*(?:\d+|[ivx]+)\s*:?\s*(.*)$", n)
    if m:
        rest = m.group(1).strip()
        if not rest or rest in ("name", "model", "model building", "model formulation", "title", "<name>"):
            return True
    return False


def is_generic_subsection(title: str) -> bool:
    return normalize_heading(title) in GENERIC_SUBSECTION_TITLES


def is_generic_title(text: str) -> str | None:
    """Validate a paper title candidate (§5.4.1): 6–14 words advisory-ish (hard reject placeholders/banned openings/acronym soup)."""
    t = str(text or "").strip()
    if not t or (t.startswith("<") and t.endswith(">")) or t.lower() in ("paper title", "title"):
        return "Title 为空或仍为模板占位符"
    words = re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", t)
    if len(words) < 3:
        return f"Title 过短（{len(words)} 词），无法表达对象与方法/洞察"
    low = t.lower()
    for banned in ("comprehensive study", "research on ", "study on ", "a study of ", "in-depth analysis of"):
        if low.startswith(banned):
            return f"Title 含空泛模板开头 {banned!r}；改用对象/冲突 + 方法/洞察结构"
    if t.count(":") >= 2:
        return "Title 不使用双冒号或多级副标题堆叠"
    # Acronym soup: >=4 uppercase acronyms of >=2 letters (ignore common domain words like US, NYC, AI, GDP? still flag dense ML model acronyms)
    acronyms = re.findall(r"\b[A-Z]{2,}\b", t)
    model_acronyms = [a for a in acronyms if a not in ("MCM", "ICM", "US", "USA", "UK", "NYC", "GDP", "CPI", "AI")]
    if len(model_acronyms) >= 3:
        return f"Title 堆叠模型缩写（{model_acronyms}），请改用读者能懂的机制或方法名称"
    return None


def load_outline(root: Path | str) -> dict | None:
    base = Path(root)
    for rel in (OUTLINE_REL, f"work/{OUTLINE_REL}", OUTLINE_WORK_REL):
        cand = base / rel
        if cand.is_file():
            try:
                data = json.loads(cand.read_text(encoding="utf-8-sig"))
                return data if isinstance(data, dict) else None
            except (OSError, ValueError):
                return None
    return None


def load_structure_for_root(root: Path | str) -> dict:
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


def is_mcm_root(root: Path | str, structure: dict | None = None) -> bool:
    from lib.paper_profile import normalize_template_id

    st = structure if structure is not None else load_structure_for_root(root)
    tpl = normalize_template_id(st.get("template"))
    if tpl == "mcm":
        return True
    if tpl in ("apmcm", "cumcm"):
        return False

    base = Path(root)
    candidates = (
        base / "reports" / "TASK_CONTRACT.json",
        base / "work" / "reports" / "TASK_CONTRACT.json",
        base / ".workspace" / "project.json",
        base.parent / ".workspace" / "project.json",
    )
    for p in candidates:
        if not p.is_file():
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        cp = d.get("contest_profile") if isinstance(d.get("contest_profile"), dict) else {}
        raw_tid = (
            cp.get("template")
            or cp.get("contest_id")
            or d.get("template")
            or d.get("contest_id")
            or d.get("contest")
        )
        tid = normalize_template_id(raw_tid)
        if tid == "mcm":
            return True
        if tid in ("apmcm", "cumcm"):
            return False
    return False


def validate_outline_data(
    outline: dict,
    expected_task_count: int | None = None,
    result_keys_available: set[str] | None = None,
    contract_docs: dict | None = None,
) -> list[str]:
    """Validate outline.json schema and cross-field rules (returns error strings)."""
    issues: list[str] = []
    if not isinstance(outline, dict):
        return ["outline.json 顶层必须是 JSON 对象"]
    if outline.get("schema_version") != 1:
        issues.append("outline.json 的 schema_version 必须为 1")
    lang = str(outline.get("language") or "en").lower()
    tpl = str(outline.get("template") or "mcm").lower()
    if lang != "en":
        issues.append("outline.json.language 必须为 'en'（中文国赛不使用 outline.json）")

    # Title candidates and chosen_title
    cands = outline.get("title_candidates")
    if not isinstance(cands, list) or len(cands) < 2:
        issues.append("outline.title_candidates 至少需要 2 个候选英文标题")
    chosen = outline.get("chosen_title")
    t_reason = is_generic_title(chosen)
    if t_reason:
        issues.append(f"chosen_title 不合格：{t_reason}")
    elif isinstance(cands, list) and normalize_heading(chosen) not in [normalize_heading(c) for c in cands if isinstance(c, str)]:
        issues.append("chosen_title 必须来自 title_candidates 之一（保持一致性）")

    # Optional assumptions/notations layout policy
    an_layout = outline.get("assumptions_notations_layout")
    if an_layout is not None and an_layout not in ("merged_section", "separate_sections", "notations_in_appendix"):
        issues.append(
            f"outline.assumptions_notations_layout={an_layout!r} 非法"
            "（可选：'merged_section' / 'separate_sections' / 'notations_in_appendix'）"
        )

    # Model chapters (thematic v2) OR legacy tasks (backward compatible)
    thematic = uses_thematic_chapters(outline)
    tasks = outline.get("model_chapters") if thematic else outline.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        return issues + ["outline 必须提供非空的 model_chapters（推荐 2–4 个主题建模章）或 tasks 数组"]

    if thematic:
        max_chapters = max(5, expected_task_count or 5)
        if expected_task_count is not None and expected_task_count >= 2 and len(tasks) > 5:
            issues.append(
                f"outline.model_chapters 数量为 {len(tasks)}，过多（美赛 O 奖推荐聚合为 2–4 个主题建模大章，硬上限 ≤5 章）"
            )
        covered_tasks: list[str] = []
        for idx, ch in enumerate(tasks, 1):
            if not isinstance(ch, dict):
                continue
            ct = ch.get("covers_tasks")
            if not isinstance(ct, list) or not ct or not all(str(x).strip() for x in ct):
                issues.append(f"model_chapters[{idx}] 必须声明非空 covers_tasks 列表（如 ['Q1', 'Q2']）以确保 100% 覆盖题面任务")
            else:
                covered_tasks.extend(str(x).strip() for x in ct)
        unique_covered = list(dict.fromkeys(covered_tasks))
        if expected_task_count is not None and unique_covered and len(unique_covered) < expected_task_count:
            issues.append(
                f"model_chapters.covers_tasks 仅覆盖 {len(unique_covered)} 个任务（{unique_covered}），"
                f"少于 TASK_CONTRACT/problem_count={expected_task_count}"
            )
    else:
        if expected_task_count is not None and len(tasks) != expected_task_count:
            issues.append(
                f"outline.tasks 数量为 {len(tasks)}，与 TASK_CONTRACT/problem_count={expected_task_count} 不一致"
            )

    tids: list[str] = []
    data_owners: list[str] = []
    all_unit_rkeys: list[tuple[str, list[str]]] = []
    for idx, t in enumerate(tasks, 1):
        if not isinstance(t, dict):
            issues.append(f"{'model_chapters' if thematic else 'tasks'}[{idx}] 不是对象")
            continue
        tid = str(t.get("id") or (f"M{idx}" if thematic else f"T{idx}")).strip()
        tids.append(tid)
        pv = str(t.get("prompt_verb") or "").strip()
        recipe = str(t.get("recipe") or "").strip()
        if not thematic:
            if pv not in PROMPT_VERB_TO_RECIPE and pv not in RECIPES:
                issues.append(f"{tid} 的 prompt_verb={pv!r} 不在标准动词类别内（如 design_optimize/predict_classify/evaluate/estimate 等）")
            expected_recipe = PROMPT_VERB_TO_RECIPE.get(pv, pv if pv in RECIPES else "generic")
            mix = re.fullmatch(r"mixed\(\s*([a-z_]+)\s*,\s*([a-z_]+)\s*\)", recipe)
            if recipe not in RECIPES and not mix:
                issues.append(f"{tid} 的 recipe={recipe!r} 非法（必须为 8 类之一或 mixed(a,b)）")
            elif recipe == "generic" and not str(t.get("generic_reason") or "").strip():
                issues.append(f"{tid} 使用 generic recipe 时必须在 generic_reason 中说明无法归入具体题型的原因")
            if (not mix and recipe in RECIPES and pv in PROMPT_VERB_TO_RECIPE
                    and expected_recipe != recipe and not str(t.get("recipe_override_reason") or "").strip()):
                issues.append(
                    f"{tid} 的 prompt_verb={pv!r} 对应 recipe={expected_recipe!r}，但填写 recipe={recipe!r}；"
                    "两者不一致时必须在 recipe_override_reason 写明理由"
                )
            if mix:
                m1, m2 = mix.group(1), mix.group(2)
                if m1 == m2 or "generic" in (m1, m2) or m1 not in RECIPES or m2 not in RECIPES:
                    issues.append(f"{tid} 的 recipe={recipe!r} 非法：mixed 须为两个不同的非 generic recipe")
        else:
            mix = re.fullmatch(r"mixed\(\s*([a-z_]+)\s*,\s*([a-z_]+)\s*\)", recipe) if recipe else None
            if recipe and recipe not in RECIPES and not mix:
                issues.append(f"{tid} 的 recipe={recipe!r} 非法（可选留空，或填 8 类之一 / mixed(a,b)）")

        stitle = str(t.get("section_title") or "").strip()
        if not stitle or is_generic_model_section(stitle) or normalize_heading(stitle) in GENERIC_MODEL_TITLES:
            issues.append(
                f"{tid} 的 section_title={stitle!r} 是通用标题；应使用具体主题/模型标题（如 'Model {idx}: <Framework> for <Domain>'）"
            )

        mname = str(t.get("model_name") or "").strip()
        if not mname or normalize_heading(mname) in ("model", "optimization model", "prediction model"):
            issues.append(f"{tid} 的 model_name 为空或过于泛化")

        if t.get("data_owner"):
            data_owners.append(tid)

        subs = t.get("subsections")
        if not isinstance(subs, list):
            issues.append(f"{tid} 的 subsections 必须是列表；空列表 [] 表示该章不设子节、以连续正文行文")
            subs = []
        subs_list = [str(s).strip() for s in subs if str(s).strip()]
        if len(subs_list) != len(subs) or len(subs_list) != len(set(subs_list)):
            issues.append(f"{tid} 的 subsections 含空标题或重复标题")
        if thematic and len(subs_list) > 6:
            issues.append(f"{tid} 的 subsections 共 {len(subs_list)} 个，过多（每章建议 2–5 个聚焦子节以防目录溢出 1 页）")
        for s in subs_list:
            if is_generic_subsection(s):
                issues.append(
                    f"{tid} 的子节标题 {s!r} 是模板通用工序占位名，请改写为本题领域化子节标题"
                )
        if not thematic and (recipe in RECIPES or mix) and subs_list:
            ok, why = recipe_matches(recipe, subs_list)
            if not ok:
                issues.append(f"{tid} 子节与 recipe 不匹配：{why}")
            has_data_sub = any("preprocess" in normalize_heading(s) or "data collection" in normalize_heading(s) or "data auditing" in normalize_heading(s) for s in subs_list)
            if has_data_sub and not t.get("data_owner"):
                issues.append(f"{tid} 含数据预处理子节但 data_owner=false；数据处理放在首次实质使用它的 data_owner 章节中")

        rkeys = [str(k).strip() for k in (t.get("result_keys") or []) if str(k).strip()]
        all_unit_rkeys.append((tid, rkeys))

    if len(data_owners) > 1:
        issues.append(f"data_owner=true 的章节最多一个（当前 {data_owners}），后续章节应回指数据来源")
    if len(tids) != len(set(tids)):
        issues.append(f"{'model_chapters' if thematic else 'tasks'} 的 id 存在重复：{tids}")

    # Anti-clone result_keys guard across chapters/tasks
    non_empty_rkey_units = [(tid, rk) for tid, rk in all_unit_rkeys if rk]
    if len(non_empty_rkey_units) >= 3:
        union_keys = {k for _, rk in non_empty_rkey_units for k in rk}
        if len(union_keys) == 1:
            issues.append(
                f"全部 {len(non_empty_rkey_units)} 个建模单元均复用了同一个单一 result_key={next(iter(union_keys))!r}；"
                "每个任务/主题模型必须声明各自独立的量化结果键"
            )

    # Requested documents
    docs = outline.get("requested_documents", [])
    if not isinstance(docs, list):
        issues.append("requested_documents 必须是数组（题面未要求时为空 []）")
        docs = []
    doc_ids = set()
    for d in docs:
        if not isinstance(d, dict):
            issues.append("requested_documents 元素必须是对象")
            continue
        did = str(d.get("id") or "").strip()
        dtype = str(d.get("type") or d.get("role") or "").strip()
        if not did or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", did):
            issues.append(f"requested_documents 含非法 id={did!r}")
        if did in doc_ids:
            issues.append(f"requested_documents 中 id={did} 重复")
        doc_ids.add(did)
        if dtype not in DOC_TYPES:
            issues.append(f"文书 {did} 的 type={dtype!r} 非法（支持 {', '.join(DOC_TYPES)}）")
        if not str(d.get("audience") or "").strip():
            issues.append(f"文书 {did} 缺少题面指定的 audience（读者）")
        for f in ("min_pages", "max_pages"):
            if f in d and d[f] is not None and (not isinstance(d[f], int) or isinstance(d[f], bool) or d[f] < 1):
                issues.append(f"文书 {did} 的 {f} 必须为正整数")
        lo, hi = d.get("min_pages"), d.get("max_pages")
        if isinstance(lo, int) and isinstance(hi, int) and lo > hi:
            issues.append(f"文书 {did} 的 min_pages > max_pages")

    # Cross-check TASK_CONTRACT paper_document declarations if available
    if contract_docs is not None:
        contract_ids = set(contract_docs.keys())
        outline_ids = {str(d.get("id")) for d in docs if isinstance(d, dict)}
        if contract_ids and contract_ids != outline_ids:
            issues.append(
                f"outline.requested_documents ({sorted(outline_ids)}) 与 TASK_CONTRACT.paper_document ({sorted(contract_ids)}) 不一致"
            )

    # Page budget
    pb = outline.get("page_budget")
    if not isinstance(pb, dict):
        issues.append("outline 缺 page_budget 对象")
    else:
        if pb.get("summary") != 1:
            issues.append("page_budget.summary 必须固定为 1 页")
        total_max = pb.get("total_counted_max", 25)
        if not isinstance(total_max, int) or isinstance(total_max, bool) or total_max > 25:
            issues.append(f"page_budget.total_counted_max={total_max} 非法或超过官方 25 页上限")
        if pb.get("references") != 1:
            issues.append(
                "page_budget.references 须设为 1（project policy: References ≤1 页）"
            )
        if "references" in pb and pb.get("references_policy") and "project" not in str(pb.get("references_policy")):
            issues.append("page_budget.references_policy 若填写须标明 project policy 来源")

    # Sensitivity placement
    sens = outline.get("sensitivity") or {}
    if not isinstance(sens, dict) or sens.get("placement") not in ("separate_section", "per_task", "integrated"):
        issues.append(
            f"sensitivity.placement 须为 'separate_section' / 'per_task' / 'integrated'（当前 {(sens or {}).get('placement')!r}）"
        )

    # Evaluation subsections (accept Strengths, Limitations/Weaknesses, Further Discussion/Conclusions)
    ev = outline.get("evaluation") or {}
    if not isinstance(ev, dict) or not isinstance(ev.get("required_subsections"), list) or not ev.get("required_subsections"):
        issues.append("outline.evaluation.required_subsections 必须为非空标题列表（如 Strengths/Weaknesses/Further Discussion）")
    else:
        subs_n = [normalize_heading(s) for s in ev["required_subsections"]]
        req_groups = (
            ("strength", ("strength",)),
            ("limitations/weaknesses", ("limitation", "weakness")),
            ("discussion/conclusion", ("discussion", "conclusion", "extension", "future")),
        )
        for label, kws in req_groups:
            if not any(any(kw in s for kw in kws) for s in subs_n):
                issues.append(f"evaluation.required_subsections 须覆盖 Strengths / Limitations(Weaknesses) / Further Discussion(Conclusions) 三类（缺 {label}）")

    # summary_plan
    sp = outline.get("summary_plan")
    if not isinstance(sp, dict):
        issues.append("outline 缺 summary_plan 对象")
    else:
        if not str(sp.get("opening_tension") or "").strip():
            issues.append("summary_plan.opening_tension 不能为空（开篇具体问题张力）")
        if not str(sp.get("closing_boundary") or "").strip():
            issues.append("summary_plan.closing_boundary 不能为空（结论成立边界与实务价值）")
        kws = sp.get("keywords")
        if not isinstance(kws, list) or not 3 <= len(kws) <= 6:
            issues.append("summary_plan.keywords 须为 3–6 个关键词")
        claims = sp.get("task_claims")
        if not isinstance(claims, dict):
            issues.append("summary_plan.task_claims 必须是 {task_id: [result_keys...]} 映射")
        else:
            missing_t = [tid for tid in tids if tid not in claims]
            if missing_t:
                issues.append(f"summary_plan.task_claims 未覆盖所有 task：缺 {missing_t}")
            task_key_map = {str(t.get("id")): t.get("result_keys") or [] for t in tasks if isinstance(t, dict)}
            for tid in tids:
                t_rkeys = task_key_map.get(tid, [])
                c_rkeys = claims.get(tid, [])
                if not isinstance(c_rkeys, list):
                    issues.append(f"summary_plan.task_claims[{tid}] 必须是列表")
                    continue
                # Only enforce non-empty when task declares result_keys
                if t_rkeys and not c_rkeys:
                    issues.append(f"summary_plan.task_claims[{tid}] 为空，但该 task 声明了 result_keys={t_rkeys}")
                unknown = [k for k in c_rkeys if t_rkeys and k not in t_rkeys]
                if unknown:
                    issues.append(f"summary_plan.task_claims[{tid}] 含未列入该 task result_keys 的键：{unknown}")
                if result_keys_available is not None:
                    bad_keys = [k for k in c_rkeys if k not in result_keys_available]
                    if bad_keys:
                        issues.append(f"summary_plan 引用了结果契约中不存在的 result_key：{bad_keys}")

    return issues
