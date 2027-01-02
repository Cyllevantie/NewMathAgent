# -*- coding: utf-8 -*-
r"""骨架与版式对账：正文小节的标题、符号表的列、表的并排、措辞。

**给 U5 写作自检用**（也给人工排查用）。

五类检查：

1. **骨架**（`skeleton_issues`）——章节标题序列对不对。
2. **符号表形制**（`_symbols_problems`）——`4_symbols.tex` 必须是**三列：符号 / 含义 / 单位**，
   单位**单独成列**，不得塞进含义列的括号里（参考件的符号表即此形制）。写成两列
   `$\rho$ & 密度（kg/m$^3$）` 即版式不符，故机械核。
3. **表的并排**（`_table_pairing_problems`）——列结构与行数**完全相同**的两张表
   （典型：同构的两张表，共用同一批行标签与列标签）必须并排，各自独占会白占
   约一页高度（参考件里的同构表即如此）。
4. **措辞**（`_wording_problems` / `_topic_label_problems` / `_abstract_limit_problems`）——
   **正文不用直角引号**（`「」` `『』`）；**正文、图注、表题与表格单元格里不写冗长解释型/审计括号**；
   段首粗体标签不以句号收尾；摘要保留主结果条件，不罗列内部不足；
   **正文不写代码/实现层话语**（登记表/只读/存储底数/CSV/T0/字段/脚本/代码…）；
   **正文不写建模阶段的内部判据话术**（软判据/硬判据/预注册/判合规/缺陷合规/不合规/套绝对阈值）；
   **正文不写附件/文件清单**（附件/空白模板/已填写/标准化评分表…）；
   承载结论的正文节/文件（创新点/关键处理小节，三问 2.4、四问 2.5；
   5_problemN/6_check/7）有数值结果时须有结果数字强调，不设处数或方向词配额
   （表格与图注加粗不算；无实数值的纯方法/定性小节不要求）。
5. **图计划覆盖记录**（`_figure_plan_problems`）——图件规划与正文插图核验已由
   `FIGURE_PLAN.json` 与 `preflight`/`coverage` 接管，本项保留无阻塞兼容记录。

为什么要有它：模板 `sections/*.tex` 是**骨架** ——
`\\subsection{}`/`\\subsubsection{}` 的**名称、层级、顺序都是给定的**，U5 写作只能往里填内容。
但骨架的约束若只写在 LaTeX **注释**里（"% 篇幅：全节 ≤ 一页、每个问题的分析 ≤ 5 行"），
**没有任何东西强制它** —— 不核就会把骨架当"参考"自行重排：

| 节 | 模板骨架 | 偏离写法 |
|---|---|---|
| 二、问题分析 | 问题一/二/三的分析 + **本文主要创新点** | 几何/数据/四问/求解方案，**创新点整节没了** |
| 三、模型假设 | 4–8 条、**每条不长** | 9 条或每条 200–400 字 |
| 五、模型建立与求解 | 顶层固定；每问按 paper-plan.json 的 2–5 个内容节点标题展开 | 泛词标题、旧固定格子或 plan 外私增小节 |
| 六、模型检验与稳健性分析 | 检验设计 / 分问题检验结果 / 综合稳健性结论（验证矩阵） | 按题型矩阵选方法，不再固定误差+灵敏度 |
| 七、模型的评价与推广 | 优点 / 缺点 / 改进与推广 | **结论汇总** / 优点 / 缺点与局限 / 改进与推广 |

判据：**实际标题序列与某一族模板骨架完全一致即通过**（不指定用哪族 —— 谁的骨架对得上就是谁）。
都不一致时，报**最接近那一族**的逐条差异：多了哪个标题、少了哪个、哪个改了名、顺序哪里不对。

用法：

    python -m lib.validators.check_skeleton                 # 在项目根跑
    python -m lib.validators.check_skeleton --root <其它工作区>
    python -m lib.validators.check_skeleton --json

返回码 `0 = 通过`、`1 = 与骨架不一致`、`2 = 找不到模板骨架（配置问题）`。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import check_coverage
from lib.paper_checks import content_issues
from lib.utils.tex import (
    DEFAULT_FIGURE_WIDTH as FULL_WIDTH,
    iter_figure_macro_calls,
    skip_tex_ws_and_comments as _skip_ws_and_comments,
)
from lib.validators.skeleton_tex import (
    BLOCKS_REL,
    HEADING_RE,
    LEVELS,
    PAPER_SECTIONS_REL,
    SECTION_SPLIT_RE,
    TABLE_NUM_RE,
    TEMPLATES_REL,
    THREELINE_RE,
    _TABLE_BEGIN_RE,
    _TABLE_END_RE,
    _balanced,
    _cell_text,
    _column_count,
    _norm_spec,
    _prose_chars,
    _prose_len,
    _strip_comment,
    _table_blocks,
    _table_num,
    _table_rows,
    _table_units,
    _three_line_units,
    headings_of,
    items_of,
)
from lib.validators.skeleton_wording import (
    ABSTRACT_LIMIT_RE,
    ATTACHMENT_RESTATEMENT_WORDS,
    ATTACHMENT_WORDS,
    IMPLEMENTATION_WORDS,
    JARGON_PHRASES,
    META_WORDS,
    QUOTE_RE,
    SCOPE_META_PATTERNS,
    _ABSTRACT_ABSENCE_RE,
    _ABSTRACT_UNCERTAIN_RE,
    _ALLOWED_PAREN_UNITS,
    _BANNED_AUDIT_PARENS,
    _CROSS_REF_PAREN_RE,
    _EXPLANATORY_PREFIX_RE,
    _META_DOMAIN_ALLOW,
    _NUMERIC_UNIT_RE,
    _PAREN_CONTENT_RE,
    _abstract_context,
    _abstract_limit_problems,
    _abstract_result_context,
    _attachment_word_problems,
    _implementation_word_problems,
    _jargon_phrase_problems,
    _meta_word_problems,
    _nested_cell_problems,
    _paren_is_explanatory,
    _topic_label_problems,
    _wording_problems,
)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# `3_assumptions.tex` 的每一条：篇幅上限 ≤1 页；条数 3–8 条（真实国奖常见 4–7 条），每条 ≤260 字。
ASSUMPTIONS_FILE = "3_assumptions.tex"
ASSUMPTION_MIN, ASSUMPTION_MAX = 3, 8      # 模型假设 3–8 条（每条后文都要引用，控制 ≤1 页）
# 每条 >180 字作精简提醒（warning），>260 字判超长 FAIL。
ASSUMPTION_CHARS_WARN, ASSUMPTION_CHARS_FAIL = 180, 260

ANALYSIS_FILE = "2_analysis.tex"
# 问题分析目标每问 ~150–320 字，全节 ≤1.8 页；>340 字提醒，>480 字判 FAIL。
ANALYSIS_CHARS_WARN = 1400      # 全节偏长提醒线（warning）
ANALYSIS_CHARS_FAIL = 2000      # 全节上限参考
ANALYSIS_PER_LINE = 38          # 仅用于提醒换算展示
ANALYSIS_MAX_LINES = 8
ANALYSIS_SUB_CHARS_FAIL = 480   # 单问 >480 字判 FAIL
ANALYSIS_INNO_MAX_LINES = 6
ANALYSIS_INNO_CHARS_FAIL = 260  # 创新/关键处理每条 >260 字提醒


def _skeletons(root):
    """所有模板族的骨架：{族名: {文件名: [(层级, 标题)]}}。"""
    from lib.paper_structure.core import _templates_base
    base = _templates_base(Path(root))
    out = {}
    if not base.is_dir():
        return out
    for main in sorted(base.glob("*/*/main.tex")):
        fam = main.parent.relative_to(base).as_posix()
        sec = main.parent / "sections"
        if not sec.is_dir():
            continue
        out[fam] = {p.name: headings_of(p) for p in sorted(sec.glob("*.tex"))}
    return out


PROBLEM_FILE_RE = re.compile(r"^5_problem(\d+)\.tex$")
PROBLEM_TOKEN_RE = re.compile(r"问题[一二三四五六七八九十\d]+")
# 文件名用阿拉伯数字（`5_problem4.tex`），正文标题用汉字（「问题四的…」）——
# 展开期望骨架时要把 `4` 换成 `四`，否则比对必然不等。
_CN_DIGITS = "零一二三四五六七八九"


def _cn_num(n):
    if n < 10:
        return _CN_DIGITS[n]
    if n < 20:
        return "十" + (_CN_DIGITS[n % 10] if n % 10 else "")
    return "".join(_CN_DIGITS[int(d)] for d in str(n))
# 模板里标注为「**选加**」的小节（`(选加5.1.5 结果分析)`）—— 骨架的样例文件
# 未必每个都带它（`5_problem1.tex` 就没有、`5_problem3.tex` 有），所以：
# 实际里出现它**不算多出**，不出现**也不算缺**。
OPTIONAL_HEADINGS = set()


def _expand_problem_sections(skel, actual):
    """`5_problem4.tex` 这类**按题面子问题数往后加**的节，骨架里本来就只有样例。

    模板 `main.tex` 的注释：「题目不止三问时按同样的命名往后加 `5_problem4…`；
    子问题数由题面决定，不硬凑。」—— 所以实际出现的 `5_problemN`（N≥2）即使骨架里没有，
    也**不算多出**；它的期望骨架取 `5_problem1.tex`，把其中的「问题一」换成「问题N」比对。
    """
    skel = dict(skel)
    sample = skel.get("5_problem1.tex")
    if sample:
        for name in actual:
            m = PROBLEM_FILE_RE.match(name)
            if not m or name in skel:
                continue
            token = f"问题{_cn_num(int(m.group(1)))}"
            skel[name] = [(lvl, PROBLEM_TOKEN_RE.sub(token, title)) for lvl, title in sample]
    return skel


# 「问题三的分析」→「问题N的分析」：子问题数是**题面定的**，模板里的三只是举例
# （有几个问题就写几个问题分析，不固定死）。
# 若照抄模板只写到「问题三的分析」，题面四问时问题四的分析会整节漏掉 ——
# 而两边都是三节，逐条比对反而看不出问题。故此处既做归一（形状比对不误报「多出」），
# 又另设 `_question_count_problems` 按子问题数核**条数**。
QNUM_RE = re.compile(r"问题[零一二三四五六七八九十百\d]+")
QHEAD_RE = re.compile(r"^问题[零一二三四五六七八九十百\d]+(?:的|：|:)")


ANALYSIS_25_TITLES = {"本文主要创新点", "模型特点与关键处理",
                      "本文主要创新点与模型特点"}


def _en_norm_title(t):
    s = re.sub('\\s+', ' ', str(t or '').strip())
    return s.lower() if re.search('[A-Za-z]', s) else _norm_title(s)


def _norm_title(t):
    # 2.5 的三种标题按台账内容三选一（⑨ 的规则），骨架对账时视为同一节。
    if t in ANALYSIS_25_TITLES:
        return "2.5"
    return QNUM_RE.sub("问题N", t)


def _collapse(titles):
    """相邻且归一后相同的标题合成一项（`问题一/二/三的分析` → 一项「问题N的分析」）。"""
    out = []
    for t in titles:
        n = _norm_title(t)
        if not out or out[-1] != n:
            out.append(n)
    return out


def _shape_pairs(items):
    out = []
    for level, title in items:
        if title in OPTIONAL_HEADINGS:
            continue
        pair = (level, _norm_title(title))
        if not out or out[-1] != pair:
            out.append(pair)
    return out


def _same_headings(expected, actual):
    """两个标题序列算不算「一致」—— 标题与**层级**都必须一致。"""
    return _shape_pairs(expected) == _shape_pairs(actual)


def _display_title(t):
    """归一后的标题回显；2.5 的三种合法标题用可读写法。"""
    if t == "2.5":
        return "2.5（本文主要创新点 / 模型特点与关键处理 / 本文主要创新点与模型特点）"
    return t


def _diff(expected, actual, label, problems):
    """逐条比对两个标题序列，报「多了 / 少了 / 改名 / 顺序」。

    比对用的是**归一 + 合并后的形状**（见 `_collapse`）：`问题一/二/三的分析` 在骨架里
    只是举例，实际写到「问题四的分析」不该被判「多出」。真正的条数由
    `_question_count_problems` 按子问题数核。
    """
    e, a = [t for _, t in expected], [t for _, t in actual]
    if _shape_pairs(expected) == _shape_pairs(actual):
        return
    if _collapse(e) == _collapse(a):
        problems.append(
            f"{label}: 标题文字齐全但**层级**与骨架不同（section/subsection "
            f"被提升或降级）")
        return
    e_cmp = _collapse([t for t in e if t not in OPTIONAL_HEADINGS])
    a_cmp = _collapse([t for t in a if t not in OPTIONAL_HEADINGS])
    if e_cmp == a_cmp:
        return
    if set(e_cmp) == set(a_cmp):
        problems.append(f"{label}: 标题齐全但**顺序**与骨架不同 —— 骨架给的是 "
                        f"{' → '.join(_display_title(t) for t in e_cmp)}")
        return
    for t in e_cmp:
        if t not in a_cmp:
            problems.append(f"{label}: **缺**骨架给定的标题「{_display_title(t)}」")
    for t in a_cmp:
        if t not in e_cmp:
            problems.append(f"{label}: **多出**骨架里没有的标题「{_display_title(t)}」（骨架是给定的，"
                            f"只能往它里面填内容）")


def _figure_plan_problems(root, stage="format"):
    """Retire legacy external check_figure_plan.py script loading; record non-blocking coverage row."""
    del stage
    declared = any((Path(root) / rel).exists() for rel in
                   ("reports/FIGURE_PLAN.md", "reports/figure_map.json", "figures/manifest.json"))
    check_coverage.record(check_coverage.row(
        "figure_plan", "figure_plan",
        "UNVERIFIED" if declared else "NOT_APPLICABLE",
        "checker_missing_advisory" if declared else "not_declared",
        required=False,
    ))
    return []


def _content_checks(root, stage="format", enabled=None):
    """骨架之外的内容/版式检查。

    ``enabled=None`` keeps the legacy CUMCM behavior (all checks).  A template
    may declare a whitelist in ``roles.json``/``structure.default.json`` so an
    English paper does not run Chinese-only rules (Chinese quotes, 40-character
    captions, Chinese assumption wording, and so on).
    """
    names = list(_CONTENT_CHECK_FUNCS) if enabled is None else list(enabled)
    problems = []
    for name in names:
        func = _CONTENT_CHECK_FUNCS.get(str(name))
        if func is None:
            problems.append(f"模板 content_checks 含未知检查项：{name!r}")
            continue
        problems.extend(func(root, stage))
    return problems


_CJK_RE = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")

def _paper_language_problems(root, stage="format"):
    """English paper templates must not emit Chinese in paper-facing LaTeX.

    Internal reports and LaTeX comments may stay Chinese; only non-comment text
    in the paper workspace is checked.  The stage reports are deliberately
    outside this scan.
    """
    root = Path(root)
    structure, _ = _load_structure(root)
    language = ""
    try:
        from lib.paper_profile import active_profile
        language = str(active_profile(root).get("language") or "")
    except Exception:
        pass
    if not language:
        language = str((structure or {}).get("language") or "")
    if not language:
        roles = _template_roles(root, structure or {})
        language = str(roles.get("language") or "")
    if language != "en":
        return []
    files = []
    for project in ("paper",):
        base = root / project
        if not base.is_dir():
            continue
        for sub in ("sections", "blocks"):
            d = base / sub
            if d.is_dir():
                files.extend(sorted(d.glob("*.tex")))
        for rel in ("main.tex", "references.tex"):
            p = base / rel
            if p.is_file():
                files.append(p)
    problems = []
    for p in files:
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        hits = []
        for n, raw in enumerate(lines, 1):
            line = _strip_comment(raw)
            if line.strip() and _CJK_RE.search(line):
                hits.append((n, line.strip()[:48]))
        if hits:
            shown = "；".join(f"L{n} {text}" for n, text in hits[:4])
            problems.append(
                f"{p.relative_to(root).as_posix()}: 英文模板的论文正文/图表文字仍含中文 "
                f"（{len(hits)} 处；例：{shown}）—— 中文只保留在 reports/ 与注释里")
    problems.extend(content_issues(root, structure, stage=stage))
    return problems


def _load_structure(root):
    """Return (structure, error). Absent = (None, None); invalid = (None, error)."""
    p = Path(root) / "paper/structure.json"
    if not p.is_file():
        return None, None
    try:
        data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"结构配置错误：paper/structure.json 不可读（{exc}）"
    if not isinstance(data, dict):
        return None, "结构配置错误：paper/structure.json 顶层必须是对象"
    return data, None


def _template_roles(root: Path, data: dict) -> dict:
    tpl = ""
    try:
        from lib.paper_profile import active_profile
        tpl = str(active_profile(root).get("template") or "").strip()
    except Exception:
        pass
    if not tpl:
        tpl = str(data.get("template") or "").strip()
    if not tpl:
        try:
            profile = json.loads((root / "runtime" / "effective_profile.json")
                                 .read_text(encoding="utf-8-sig"))
            tpl = str(profile.get("template") or "").strip()
        except (OSError, ValueError, UnicodeDecodeError):
            tpl = ""
    if not tpl:
        tpl_root = root / TEMPLATES_REL
        found = sorted(tpl_root.glob("*/roles.json")) or sorted(tpl_root.glob("*/*/roles.json"))
        if len(found) == 1:
            tpl = found[0].parent.relative_to(tpl_root).as_posix()
    if not tpl:
        return {}
    try:
        from lib.paper_profile import normalize_template_id
        from lib.paper_structure.core import _templates_base
        from lib.utils.workspace_io import path_in
        norm_tpl = normalize_template_id(tpl) or tpl
        base = _templates_base(root)
        cand = path_in(base, Path(norm_tpl) / "roles.json")
        if not cand.is_file() and norm_tpl != tpl:
            cand = path_in(base, Path(tpl) / "roles.json")
        return json.loads(cand.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}


def _heading_matches_outline_or_default(
    rid: str,
    expected_title: str,
    top_sections: list[str],
    outline: dict | None,
) -> bool:
    """Match a top-level \\section under heading_policy='outline_or_default'."""
    norm_sections = [_en_norm_title(s) for s in top_sections if s.strip()]
    if not norm_sections:
        return False
    want_norm = _en_norm_title(expected_title)
    # 1. Exact or outline-declared title match
    outline_titles: list[str] = []
    if isinstance(outline, dict):
        for key in (f"{rid}_title", f"{rid}_section_title"):
            val = outline.get(key)
            if isinstance(val, str) and val.strip():
                outline_titles.append(_en_norm_title(val))
        role_cfg = outline.get(rid)
        if isinstance(role_cfg, dict):
            val = role_cfg.get("section_title") or role_cfg.get("title")
            if isinstance(val, str) and val.strip():
                outline_titles.append(_en_norm_title(val))
        sec_map = outline.get("sections")
        if isinstance(sec_map, dict) and isinstance(sec_map.get(rid), str) and sec_map[rid].strip():
            outline_titles.append(_en_norm_title(sec_map[rid]))
    for ot in outline_titles:
        if ot in norm_sections:
            return True

    # 2. Stem-based matching (e.g. "Introduction" -> "Introduction: Background and Motivation",
    #    "Assumptions and Justifications" -> "Assumptions and Notations")
    stems: set[str] = {want_norm}
    base_stem = re.split(r"\s+and\s+|[:—–-]", want_norm, maxsplit=1)[0].strip()
    if base_stem:
        stems.add(base_stem)
        if base_stem.endswith("s") and len(base_stem) >= 5:
            stems.add(base_stem[:-1])
    if rid == "assumptions":
        stems.update({"assumptions", "assumption", "model assumptions"})
        if isinstance(outline, dict) and outline.get("assumptions_notations_layout") == "merged_section":
            stems.add("assumptions and notations")
    elif rid == "notations":
        stems.update({"notations", "notation", "nomenclature", "symbols", "symbol"})

    for sec in norm_sections:
        for st in stems:
            if not st:
                continue
            if sec == st or re.match(rf"^(?:\d+\.?\s+)?{re.escape(st)}(?:\b|[:\s—–-])", sec):
                return True
        if rid == "assumptions" and ("assumptions" in sec or "assumption" in sec):
            return True
    return False


def _role_heading_problems(root: Path, data: dict) -> list[str]:
    """Require every role file to contain the headings its roles.json declares.

    The old role branch only checked files/inputs/orphans, so deleting
    `\\subsection{本文主要创新点}` or promoting a subsection to a section
    still passed ⑮.
    """
    roles = _template_roles(root, data).get("roles")
    if not isinstance(roles, dict):
        return []
    paper_plan = None
    mcm_outline = None
    problems: list[str] = []
    for rid in data.get("enabled") or []:
        spec = roles.get(rid)
        if not isinstance(spec, dict):
            continue
        rel = spec.get("file")
        if not rel:
            continue
        path = root / "paper" / rel
        if not path.is_file():
            continue
        file_headings = headings_of(path)
        have = {_norm_title(t) for _, t in file_headings} | {_en_norm_title(t) for _, t in file_headings}
        top_sections = [t for lvl, t in file_headings if lvl == 1]

        expected_choices = [c for c in (spec.get("source_headings_choices") or []) if isinstance(c, str) and c]
        if rid == "check":
            if paper_plan is None:
                try:
                    from lib.paper_structure.plan import load_paper_plan
                    paper_plan = load_paper_plan(root) or {}
                except Exception:
                    paper_plan = {}
            gv_title = str(((paper_plan or {}).get("global_validation") or {}).get("chapter_title") or "").strip()
            if gv_title and gv_title not in expected_choices:
                expected_choices.append(gv_title)

        choices_norm = {_norm_title(c) for c in expected_choices} | {_en_norm_title(c) for c in expected_choices}
        if expected_choices and not any(_norm_title(c) in have or _en_norm_title(c) in have for c in expected_choices):
            problems.append(
                f"角色 {rid} 的 paper/{rel} 缺标题（应为 {expected_choices} 之一）")

        heading_policy = str(spec.get("heading_policy") or "").strip()
        if heading_policy == "outline_or_default" and mcm_outline is None:
            try:
                from lib.paper_structure.outline import load_outline
                mcm_outline = load_outline(root) or {}
            except Exception:
                mcm_outline = {}

        source_headings = list(spec.get("source_headings") or [])
        after_headings = list(spec.get("source_headings_after") or [])
        choices_map = spec.get("source_headings_choices_map") or {}
        after_choices = spec.get("source_headings_after_choices") or []

        for title in source_headings + after_headings:
            if not isinstance(title, str) or not title:
                continue
            # When source_headings_choices already covers this alternative heading, do not require the default literally.
            if expected_choices and title in source_headings and (
                _norm_title(title) in choices_norm or _en_norm_title(title) in choices_norm
            ):
                continue
            options = choices_map.get(title) or ([title] + after_choices if title in after_headings else [title])
            if any(_norm_title(o) in have or _en_norm_title(o) in have for o in options):
                continue
            if heading_policy == "outline_or_default" and title in source_headings:
                if _heading_matches_outline_or_default(rid, title, top_sections, mcm_outline):
                    continue
            problems.append(
                f"角色 {rid} 的 paper/{rel} 缺标题「{_display_title(_norm_title(title))}」"
                f"（roles.json 的 source_headings 要求）")
    return problems


def _role_issues(root, data):
    """P1 role check: structure.json + paper-structure.tex + no orphan files.

    Legacy path is kept when `paper/structure.json` is absent; this function only
    runs for role-based workspaces.
    """
    paper = Path(root) / "paper"
    problems = []
    if data.get("schema_version") != 1:
        problems.append("结构配置错误：structure.json.schema_version 必须是 1")
    enabled, order, files = data.get("enabled"), data.get("order"), data.get("files")
    if not isinstance(order, list) or not order:
        problems.append("结构配置错误：structure.json.order 必须是非空列表")
    if not isinstance(enabled, list) or not enabled:
        problems.append("结构配置错误：structure.json.enabled 必须是非空列表")
    if isinstance(order, list) and isinstance(enabled, list) and set(enabled) - set(order):
        problems.append("结构配置错误：enabled 里有 order 之外的角色")
    if isinstance(order, list) and isinstance(enabled, list):
        expected = [r for r in order if r not in set(data.get("disabled") or [])]
        if enabled != expected:
            problems.append("结构配置错误：enabled != order - disabled（顺序必须保留）")
    if isinstance(files, list):
        for rel in files:
            if not (paper / rel).is_file():
                problems.append(f"缺角色文件：paper/{rel}")
    tex_path = paper / "paper-structure.tex"
    if not tex_path.is_file():
        problems.append("缺 paper/paper-structure.tex（⑨ 步骤 2.5 没生成？）")
    else:
        tex = tex_path.read_text(encoding="utf-8", errors="replace")
        actual_inputs = re.findall(r"\\input\{([^{}]+)\}", tex)
        if isinstance(data.get("inputs"), list) and actual_inputs != data["inputs"]:
            problems.append("paper-structure.tex 的 \\input 序列与 structure.json.inputs 不一致")
        for rel in actual_inputs:
            child = paper / (rel if rel.endswith(".tex") else rel + ".tex")
            if not child.is_file():
                problems.append(f"paper-structure.tex 引用了不存在的文件：{rel}")
    if isinstance(files, list):
        roles_doc = _template_roles(root, data)
        if not (roles_doc.get("allow_extra_tex_files") or data.get("allow_extra_tex_files")):
            referenced = {Path(x).name for x in files}
            # Optional roles (letter / appendix / AI report) ship their files even
            # when disabled in the default profile; they are not orphans.
            for rid in data.get("disabled") or []:
                role = (roles_doc.get("roles") or {}).get(rid) or {}
                for key in ("block", "file", "wrapper_block"):
                    if isinstance(role.get(key), str) and role[key]:
                        referenced.add(Path(role[key]).name)
            for sub in ("sections", "blocks"):
                d = paper / sub
                if d.is_dir():
                    for p in sorted(d.glob("*.tex")):
                        if p.name not in referenced:
                            problems.append(f"孤儿文件：paper/{sub}/{p.name} 没有被任何启用角色引用")
    main_tex = paper / "main.tex"
    if main_tex.is_file():
        text = "\n".join(_strip_comment(line) for line in main_tex.read_text(
            encoding="utf-8", errors="replace").splitlines())
        for pat, why in ((r"\\papertitle", "title"), (r"\\abstractcn", "abstract"),
                         (r"\\section\s*\{", "section")):
            if re.search(pat, text):
                problems.append(f"paper/main.tex 是稳定外壳，不应再出现 {why}（应放进 blocks/）")
    pc = data.get("problem_count")
    if not isinstance(pc, int) or isinstance(pc, bool) or pc < 1:
        problems.append("结构配置错误：structure.json.problem_count 不是正整数")
    problems.extend(_role_heading_problems(root, data))
    from lib.paper_profile import normalize_template_id
    _norm_tpl = normalize_template_id(data.get("template") or _active_template(root))
    if _norm_tpl == "mcm":
        from lib.validators.mcm_structure_checks import mcm_role_heading_problems
        problems.extend(mcm_role_heading_problems(root, data))
    is_zh_cumcm = _norm_tpl == "cumcm" or (not _norm_tpl and data.get("language") == "zh")
    if is_zh_cumcm:
        from lib.validators.problem_plan_checks import (
            _compliance_role_problems,
            _plan_structure_problems,
        )
        plan_probs = _plan_structure_problems(root)
        extra_comp = _compliance_role_problems(root, data)
        for item in extra_comp:
            if item not in plan_probs and item not in problems:
                problems.append(item)
        problems.extend(plan_probs)
    return problems


def _is_cumcm_plan_context(root: Path, active_template: str) -> bool:
    from lib.paper_profile import normalize_template_id
    if active_template:
        return normalize_template_id(active_template) == "cumcm"
    structure, _ = _load_structure(root)
    if structure:
        return normalize_template_id(structure.get("template")) == "cumcm" or structure.get("language") == "zh"
    return False


def _active_template(root: Path) -> str:
    try:
        from lib.paper_profile import active_profile
        return str(active_profile(root).get("template") or "")
    except Exception:
        return ""


def skeleton_issues(root, stage="format"):
    """比对正文结构与模板。返回问题串列表（空 = 通过）。

    双路径：有 `paper/structure.json` 时按角色计划校验；没有时保留旧的
    “文件集合 + 标题序列等于某一族骨架”逻辑（旧工作区、⑦ 在 ⑨ 之前都能跑）。
    ``stage`` 透传给图计划检查；写作期的正文承载规则只在 ``stage="write"`` 跑。
    """
    root = Path(root).resolve()
    structure, err = _load_structure(root)
    if err:
        return [err]
    from lib.paper_profile import normalize_template_id
    active_template = _active_template(root)
    norm_active = normalize_template_id(active_template)
    norm_struct = normalize_template_id(structure.get("template")) if structure is not None else ""
    if (structure is not None and norm_active
            and norm_struct
            and norm_struct != norm_active):
        return [f"paper/structure.json.template={structure.get('template')!r} 与当前选择 "
                f"{active_template!r} 不一致；先跑 ⑨ 按新模板重新组装 paper/"]
    if structure is not None:
        problems = _role_issues(root, structure)
        if problems:
            return problems
        roles_doc = _template_roles(root, structure)
        raw_checks = structure.get("content_checks")
        if raw_checks is None:
            raw_checks = roles_doc.get("content_checks")
        checks_enabled = list(raw_checks) if isinstance(raw_checks, list) else None
        from lib.validators.package_integration import package_usage_problems
        base = _content_checks(root, stage, checks_enabled) + _paper_language_problems(root, stage) + package_usage_problems(root)
        is_cumcm_tpl = norm_struct == "cumcm" or (not norm_struct and structure.get("language") == "zh")
        if is_cumcm_tpl and (checks_enabled is None or "plan_nodes" not in checks_enabled):
            base.extend(_plan_node_content_if_zh(root))
        return base

    skels = _skeletons(root)
    if not skels:
        return [f"找不到模板骨架：{TEMPLATES_REL}/<语言>/<族名>/sections/ 下没有 .tex"]
    actual_dir = root / PAPER_SECTIONS_REL
    if not actual_dir.is_dir():
        return [f"找不到正文小节目录：{PAPER_SECTIONS_REL}"]
    actual = {p.name: headings_of(p) for p in sorted(actual_dir.glob("*.tex"))}
    if not actual:
        return [f"{PAPER_SECTIONS_REL}/ 下没有 .tex"]

    for raw in skels.values():
        skel = _expand_problem_sections(raw, actual)
        if set(skel) == set(actual) and all(_same_headings(skel[k], actual[k]) for k in skel):
            # 骨架对得上 → 只报「骨架之外」的版式问题（假设条数/长度、符号表列数），
            # 不套「与骨架对不上」那句标题（否则读起来像骨架又错了）。
            roles_doc = _template_roles(root, {})
            raw_checks = roles_doc.get("content_checks")
            checks_enabled = list(raw_checks) if isinstance(raw_checks, list) else None
            from lib.validators.package_integration import package_usage_problems
            base_probs = (_content_checks(root, stage, checks_enabled)
                          + _paper_language_problems(root, stage) + package_usage_problems(root))
            if norm_active == "cumcm" or _is_cumcm_plan_context(root, active_template):
                from lib.validators.problem_plan_checks import _plan_structure_problems
                base_probs = base_probs + _plan_structure_problems(root)
            return base_probs
    # 都不完全一致 → 报**最接近**那一族的差异（差得最少 = 最可能是它）
    def distance(item):
        _, raw = item
        s = _expand_problem_sections(raw, actual)
        return sum(1 for k in set(s) | set(actual) if s.get(k) != actual.get(k))
    fam, skel = min(skels.items(), key=distance)
    skel = _expand_problem_sections(skel, actual)
    problems = [f"正文小节与模板骨架 `{fam}/sections/` 对不上："]
    for name in sorted(set(skel) | set(actual), key=lambda n: (n not in skel, n)):
        if name not in actual:
            problems.append(f"  · **缺文件** {name}（骨架里有）")
        elif name not in skel:
            problems.append(f"  · **多出文件** {name}（骨架里没有）")
        else:
            _diff(skel[name], actual[name], f"  · {name}", problems)
    roles_doc = _template_roles(root, {})
    raw_checks = roles_doc.get("content_checks")
    checks_enabled = list(raw_checks) if isinstance(raw_checks, list) else None
    problems += _content_checks(root, stage, checks_enabled)
    problems += _paper_language_problems(root, stage)
    return problems


SYMBOLS_FILE_RE = re.compile(r"^\d+_symbols?\.tex$")
# 单位列该写什么：纯 ASCII/数学的单位串（`kg/m$^3$`、`J/(kg$\cdot$K)`、`m$^{-2}$`）。
# 允许「无量纲」这个中文特例。含义列里整段括号只有这种内容 = 单位本该另立一列。
_UNIT_ONLY_RE = re.compile(r"^(?:无量纲|—|[A-Za-z0-9/^.\-\\{}$\u00b7,; ]+)$")
_PAREN_RE = re.compile(r"（([^（）]*)）")
PROSE_HEAD_MAX = 65


def _symbols_problems(root):
    """`*_symbols.tex` 里那张表：必须三列、第三列表头是「单位」、单位不塞进含义的括号。"""
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    files = [p for p in sorted(d.glob("*.tex")) if SYMBOLS_FILE_RE.match(p.name)]
    problems = []
    for p in files:
        text = "\n".join(_strip_comment(l) for l in
                         p.read_text(encoding="utf-8", errors="replace").splitlines())
        # **标题下不写开头总述段**（不要开头总结）：
        #   形如「除特别说明外，温度用摄氏度…全文所用符号的含义与单位汇总于表 1。」的
        #   总述/元话语不是符号说明；读者要的是表。单位口径确要交代就写表注或正文。
        #   判据：`\section{符号说明}` 之后、第一个环境/表格之前，不该有**非注释的成段文字**。
        _after = text.split("\\section", 1)[-1]
        _after = _after.split("}", 1)[-1] if "}" in _after else _after
        _head = re.split(r"\\begin\{|\n\s*\\\\", _after, maxsplit=1)[0]
        _para = [l for l in _head.splitlines() if l.strip()]
        _prose = _prose_chars("".join(_para))
        if len(_prose) > 130:
            problems.append(
                f"{p.name}: 符号表前有一段约 {len(_prose)} 字的背景长段，喧宾夺主；"
                f"如需交代统一单位口径写一句（≤130 字）即可，直接出三列符号表")
        blocks = _table_blocks(text)
        if not blocks:
            continue                    # 没表格：交给骨架/人工，不在本检查的能力范围
        spec, body = max(blocks, key=lambda b: len(b[1]))[:2]
        rows = _table_rows(body)
        if not rows:
            continue
        ncol = _column_count(spec)
        header = [_cell_text(c) for c in rows[0]]
        shown = " / ".join(header) or "（未读到表头）"
        if len(header) != ncol:
            problems.append(f"{p.name}: 列格式写了 {ncol} 列、表头只有 {len(header)} 格"
                            f"（「{shown}」）—— 两者对不上，先对齐列格式与表头")
            continue
        if ncol != 3:
            problems.append(
                f"{p.name}: 符号表是 **{ncol} 列**（表头「{shown}」）—— 参考件的符号表"
                f"是**三列**，列头依次为"
                f"「符号 / 含义 / 单位」，**单位单独成列**（不要塞进含义的括号里）")
            continue
        if not any(k in header[2] for k in ("单位", "类型", "域", "说明")):
            problems.append(f"{p.name}: 符号表第 3 列表头是「{header[2]}」，列头应为「单位」或「类型/取值域」——"
                            f" 单位/类型该独占一列")
            continue
        for n, cells in enumerate(rows[1:], 1):
            if len(cells) != 3:
                problems.append(f"{p.name}: 第 {n} 行 {len(cells)} 格，应为 3 格"
                                f"（符号 & 含义 & 单位）—— 一行里每格一个 `&`")
                continue
            if not cells[2].strip():
                problems.append(f"{p.name}: 第 {n} 行（{cells[0]}）**单位列为空** ——"
                                f" 无量纲写「—」，不留空")
            for inner in _PAREN_RE.findall(cells[1]):
                if _UNIT_ONLY_RE.match(inner.strip()):
                    problems.append(
                        f"{p.name}: 第 {n} 行（{cells[0]}）把单位「{inner.strip()}」"
                        f"写进了含义列的括号里 —— 移到**单位列**，含义列只写「是什么」")
                    break
    return problems


def _table_pairing_problems(root):
    """两张**同构**的表各自独占一处 → 该并排（两个 `papertablehalf` 装进一个 `table`）。

    判据照参考件自己的做法反推，
    三条同时成立才报：

    1. 两个表单元在文档里**相邻**，且中间没有 `\\section`/`\\subsection`（隔了小标题就不是一处）；
    2. 各自**只含一张** tabular —— 已经用 minipage 并排过的单元含两张，自动跳过；
    3. 两张的**列格式与数据行数完全相同** —— 即同一张网格的两种量。

    参考件里：两张同构表列格式相同、行数相同 → **并排**；
    两张列格式不同（`L{0.38}L{0.58}` vs `cccccc`）→ **不并排**。
    生成稿把多对同构表全拆成独立表，白占约一页高度（正文超页的主因之一）。
    """
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    problems = []
    for p in sorted(d.glob("*.tex")):
        text = "\n".join(_strip_comment(l) for l in
                         p.read_text(encoding="utf-8", errors="replace").splitlines())
        units = _table_units(text)
        for a, b in zip(units, units[1:]):
            if len(a["specs"]) != 1 or len(b["specs"]) != 1:
                continue                      # 已并排，或不是「单表单元」
            if (_norm_spec(a["specs"][0]) != _norm_spec(b["specs"][0])
                    or a["rows"] != b["rows"]):
                continue                      # 列结构/行数不同 —— 不是同一张网格，并排会挤
            if SECTION_SPLIT_RE.search(text[a["end"]:b["start"]]):
                continue                      # 中间隔了小标题 —— 不属同一处
            problems.append(
                f"{p.name}: {_table_num(text[a['start']:a['end']])} 与 "
                f"{_table_num(text[b['start']:b['end']])} **列结构与行数完全相同**，"
                f"却各占一处 —— 这是同一张网格的两种量，应**并排**放进同一个 `table`"
                f"（两个 `papertablehalf` 环境、中间 `\\hfill`），可省约一页高度")
    return problems


_TABLE_ENV_RE = re.compile(
    r"\\begin\{(table\*?|tableblock|longtable|tabularx?|tblr|longtblr|threeparttable|"
    r"empheq\*?|algorithm\*?|keyfinding|limitation|reproducibility|adjustbox)\}"
    r"(?:\[[^\]]*\])?(?:\{[^}]*\})?.*?"
    r"\\end\{\1\}", re.S)
_FIGURE_ENV_RE = re.compile(r"\\begin\{figure\*?\}.*?\\end\{figure\*?\}", re.S)
# 条目标签：`\textbf{优点一：}`、`\textbf{关键处理二：}`、`\textbf{表 3}`。
# 只看“词 + 中文/阿拉伯序号 + 冒号（或到结尾）”，不要把 `\textbf{表面温度显著升高}`、
# `\textbf{问题一的平均 Spearman 为 0.4058}` 这类正文结论误当成标签。
_LABEL_BOLD_RE = re.compile(
    r"^(?:问题|关键处理|创新点|优点|缺点|假设|分析|控制方程)"
    r"[零一二三四五六七八九十百\d]*(?:[：:]|$)"
    r"|^(?:表|图|注)[~\s]*\d+\s*(?:[：:]|$)"
    r"|^注[：:]"
)
# 正文里有没有实际结果的数字：带小数/百分号/倍数，或走结果登记宏。
_RESULT_NUMBER_RE = re.compile(
    r"\d+\.\d+|\d+(?:\.\d+)?\s*(?:\\%|倍|个百分点)|\\ResultValue\s*\{")


def _strip_float_envs(text: str) -> str:
    """去掉表格/图浮动体：表内与图注里的加粗不算正文关键加粗。"""
    prev = None
    while prev != text:
        prev = text
        text = _TABLE_ENV_RE.sub("", text)
        text = _FIGURE_ENV_RE.sub("", text)
    return text


def _strip_figure_commands(text: str) -> str:
    """去掉 `\\paperfigure...` 整条命令 —— 它的第 2 个参数是图注，不是正文。

    `_paperfigures` 在文件后部定义；这里运行时才调用，模块加载顺序不影响。
    解析失败（命令写坏）时原样返回，让图题检查去报那条。
    """
    try:
        figs = _paperfigures(text)
    except Exception:                       # noqa: BLE001 - 坏命令交给图题检查
        return text
    # pair/stack 的每个子图都从同一个宏起点开始；先把重叠区间并起来，
    # 否则按子图逐个删除会用已经移位过的下标切到正文。
    spans = sorted({(fig["start"], fig["end"]) for fig in figs})
    merged = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    for start, end in reversed(merged):
        text = text[:start] + text[end:]
    return text


def _emph_is_bold(root) -> bool:
    """仅在当前论文显式将 emph 定义为 textbf 时计作粗体。"""
    paper = Path(root) / "paper"
    main = paper / "main.tex"
    if not main.is_file():
        return False
    source = main.read_text(encoding="utf-8-sig", errors="replace")
    source = "\n".join(_strip_comment(line) for line in source.splitlines())
    for base_dir in ("_base", "base"):
        preamble = paper / base_dir / "preamble.tex"
        if preamble.is_file():
            source = re.sub(
                rf"\\input\s*\{{{base_dir}/preamble(?:\.tex)?\}}",
                lambda _, p=preamble: p.read_text(encoding="utf-8-sig"),
                source,
            )
    source = "\n".join(_strip_comment(line) for line in source.splitlines())
    definitions = list(re.finditer(
        r"\\(?:re)?newcommand\*?\s*\{\s*\\emph\s*\}\s*\[1\]\s*\{", source))
    return bool(definitions and _balanced(source, definitions[-1].end()).strip()
                == r"\textbf{#1}")


def _bold_contents(text: str, *, include_emph=False) -> list[str]:
    """提取粗体内容与嵌套结果宏；emph 是否计入由当前论文定义决定。"""
    out = []
    pos = 0
    commands = "textbf|emph" if include_emph else "textbf"
    while pos < len(text):
        m = re.search(r"\\(?:" + commands + r")\s*\{", text[pos:])
        if not m:
            break
        start = pos + m.end()
        body = _balanced(text, start)
        out.append(body)
        # `_balanced` 从 `{` 后开始，返回配对 `}` 前的内容；跳过这个 `}` 继续找。
        pos = start + len(body) + 1
    return out


def _subsection_bodies(text: str, needles) -> list[str]:
    """取标题含 `needles` 之一的 `\\subsubsection` 正文（不含标题本身）。"""
    heads = list(re.finditer(r"\\subsubsection\*?\{([^{}]*)\}", text))
    out = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        if any(n in m.group(1) for n in needles):
            out.append(text[m.end():end])
    return out


def _emphasis_problems(root):
    """承载数值结果的正文节须有结果数字强调；表格、图注、标签不代替正文。"""
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    include_emph = _emph_is_bold(root)
    problems = []
    for p in sorted(d.glob("*.tex")):
        if not (p.name in {"2_analysis.tex", "6_check.tex", "7_evaluation.tex"}
                or p.name.startswith("5_problem")):
            continue
        text = "\n".join(_strip_comment(l) for l in
                         p.read_text(encoding="utf-8", errors="replace").splitlines())
        text = _strip_figure_commands(text)
        prose = _strip_float_envs(text)
        # `2_analysis.tex` 的加粗要落在创新点/关键处理小节里：2.1~2.N 的
        # 分析段写得好，不能替代这一节的关键数字。没有该小节时退回全文，
        # 由骨架检查单独报「缺标题」。
        if p.name == ANALYSIS_FILE:
            innovation = [body for title, body in _analysis_sections(text)
                          if title in ANALYSIS_25_TITLES]
            if innovation:
                prose = _strip_float_envs("\n".join(innovation))
        # `5_problemN.tex` 的加粗要落在结果小节，别拿「模型建立」里的常数交差。
        elif p.name.startswith("5_problem"):
            from lib.validators.problem_plan_checks import results_node_bodies
            results = results_node_bodies(Path(root), p)
            if results is None:
                results = _subsection_bodies(text, ("模型求解", "结果分析"))
            if results:
                prose = _strip_float_envs("\n".join(results))
        # 方法/骨架小节没有实数值：不要求加粗（否则纯方法节会被误伤）。
        # contribution 可以只有定性证据；`\ResultValue{...}` 也算数值。
        if not _RESULT_NUMBER_RE.search(prose):
            continue
        bolds = _bold_contents(prose, include_emph=include_emph)
        content = [b.strip() for b in bolds
                   if b.strip() and not _LABEL_BOLD_RE.match(b.strip())]
        # `\ResultValue{ID}` 展开后是主指标数字；不能只认字面数字。
        numbers = [b for b in content
                   if re.search(r"\d", b) or "\\ResultValue" in b]
        if not numbers:
            problems.append(
                f"{p.name}: 正文关键加粗不足：没有强调任何结果数字 ——"
                f"突出主指标、关键差值或区间，不按固定处数、方向词或逐段数量凑数；"
                f"表格/图注/条目标签不代替正文结果强调")
    return problems


def _question_count_problems(root):
    """`2_analysis.tex` 里「问题N的分析」的**条数**必须等于题面的子问题数。

    子问题数从 `5_problemN.tex` 的文件名取（编号 1..Q，取最大者）—— 这是本项目里
    子问题数的唯一机械来源。模板 `2_analysis.tex` 只写了三节作**举例**，不是固定三节。
    题目四问而正文只有三节分析时，问题四会整节漏掉。
    """
    d = Path(root) / PAPER_SECTIONS_REL
    analysis = d / ANALYSIS_FILE
    if not analysis.is_file():
        return []
    qs = [int(m.group(1)) for p in d.glob("5_problem*.tex")
          if (m := PROBLEM_FILE_RE.match(p.name))]
    structure, _ = _load_structure(root)
    if structure and isinstance(structure.get("problem_count"), int) \
            and not isinstance(structure["problem_count"], bool) \
            and structure["problem_count"] > 0:
        want = structure["problem_count"]
    elif qs:
        want = max(qs)
    else:
        return []
    got = [t for _, t in headings_of(analysis) if QHEAD_RE.match(t)]
    if len(got) == want:
        return []
    missing = [f"问题{_cn_num(n)}" for n in range(1, want + 1)
               if not any(QNUM_RE.search(t) and _cn_num(n) in t for t in got)]
    detail = (f"缺 {'、'.join(missing)} 的分析" if missing
              else f"多出 {len(got) - want} 节")
    return [f"{ANALYSIS_FILE}: 有 {len(got)} 节问题分析（{'、'.join(got)}），"
            f"但正文有 {want} 个问题（`5_problem1…{want}.tex`）—— {detail}。"
            f"模板里「问题一/二/三的分析」是**举例**，题面有几问就写几节，"
            f"一节不缺、一节不多"]


def _analysis_sections(text):
    """把 `2_analysis.tex` 切成 (小节名, 正文)；标题下那段算「（标题下总述）」。"""
    key, cuts, pos = "\\subsection{", [], 0
    while True:
        i = text.find(key, pos)
        if i < 0:
            cuts.append(("（标题下总述）", text[pos:]))
            break
        if i > pos:
            cuts.append(("（标题下总述）", text[pos:i]))
        j = text.find("}", i)
        k = text.find(key, j)
        cuts.append((text[i + len(key):j], text[j + 1: k if k > 0 else len(text)]))
        if k < 0:
            break
        pos = k
    return cuts


ANALYSIS_ITEM_MARKER_RE = re.compile(r"\\textbf\{(?:创新点|关键处理)")
_ANALYSIS_ITEM_NAME_RE = re.compile(r"第[一二三四五六七八九十百\d]+条$")


def _analysis_length_problems(root):
    """问题分析不做 190 字/5 行硬 FAIL；只拦截明显空壳（<35 字），篇幅按建议区间提醒。"""
    from lib.validators.problem_plan_checks import analysis_length_problems
    return analysis_length_problems(root)


ROADMAP_ID = "fig_roadmap"
ROADMAP_HOME = "1_restatement.tex"
ROADMAP_HOMES = {"1_restatement.tex", "2_analysis.tex"}
# 图 1 的最小栏宽。口径照**参考件**取，不是"整栏"：参考件 `1_restatement.tex:40`
# 写的是 `\paperfigure[0.85\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}` ——
# **0.85 栏**。
# 阈值定在 0.85：`\textwidth` 与 `0.85\textwidth` 都收，`0.7` 及以下判缩得太小。
ROADMAP_MIN_WIDTH = 0.85


def _width_factor(width):
    """`\\textwidth` → 1.0；`0.85\\textwidth` → 0.85；绝对宽度（`120mm`）→ None（不判）。"""
    w = (width or "").strip()
    if w == FULL_WIDTH:
        return 1.0
    m = re.fullmatch(r"([0-9]*\.?[0-9]+)\s*\\textwidth", w)
    return float(m.group(1)) if m else None


def _paperfigures(text):
    """文中所有图命令 —— **每个子图一条**：
    `[{width, file, caption, label, start, end, macro, group}]`（已去注释）。

    · `macro`：它由哪条命令画出来的；`group`：属于哪个双图命令（`None` = 独立的一整张）。
    · 摊平成子图是为了让**逐条图注**的检查（`_caption_problems`）不用知道有双图这回事。
    """
    return [
        {
            "width": item.width,
            "file": item.file,
            "caption": item.caption,
            "label": item.label,
            "start": item.start,
            "end": item.end,
            "macro": item.macro,
            "group": item.group,
        }
        for item in iter_figure_macro_calls(text, include_appendix=False, skip_comments=True)
    ]


# 图题只能是**短名词短语

# 不合格的图题形如：「图 1：分析流程图；图中结果框标注的结果时长为 N=320、
# Δt=60 s 对照档，与正文主档的数值不同档」「图 4：某指标对比：
# 某时刻表面读数与中心读数」—— 都是把解释塞进了图题。
#
# 根因是**两条规矩打架**（门禁自己的 advisory 都写出来过：
#   「图注一行的纪律 与 图内数字须与正文主档区分 这两条要求目前互相冲突」）：
#     · ⑫ 的合规项要求「图内数字必须与正文主档区分开」 ⇒ 档位说明就被塞进图题；
#     · 而「图注要短、一行」这条只在 SKILL 里以「一行约 40 字」的排版口径出现，
#       **没有任何机械判据**，顺手就写成了一句解释。
#   结果两边都"满足"了，交付的却是一句塞进图题的小作文。
#
# 判据（**内容**而不是纯字数，免得误伤「问题 3 的收敛曲线」这类正常图题）：
#   ① 出现 `；` —— 图题不是分句的地方；
#   ② 数字出现 ≥2 次 —— 图题里不该报读数（读数属于正文或图内标注）；
#   ③ 去掉 LaTeX 命令与空白后超过 40 个字符。
# 口径：档位/主档对照、关键读数这些**一律不进图题** —— 放**图内标注**或**正文**。
MAX_CAPTION_CHARS = 55
# 「图题里不报读数」的判据是**数字带单位**，允许 1 个条件参数（如 5 m/s、50 °C），
# 出现 ≥2 处带单位数字才算在图题里堆读数。
CAPTION_READING_RE = re.compile(
    r"[0-9]+(?:\.[0-9]+)?\s*(?:h|s|min|℃|°C|\$?\^\\circ\$?\s*C|K|cm|mm|kg|g|%|倍|m/s)")
# 图题里的冒号只该引出**短标签**；冒号后面接一整个小句（≥18 字）才判写句子。
CAPTION_CLAUSE_MIN = 18
# 长度统计要剥掉的 LaTeX：`\alpha`、`\,`、`\%`、`\\`、`\{` 全都算排版噪声，不算字
_PLAIN_STRIP_RE = re.compile(r"\\[a-zA-Z]+\s*|\\.|[\s{}$~^_]+")


def _plain_caption(cap):
    """图题去 LaTeX 命令与空白，只留人读得出来的字（判长度用）。

    只剥 `\\字母命令名` 不够：`\\,`、`\\%`、`\\\\`、`\\{` 这些会**残留**进长度统计，
    一个 37 字的图题会被算成 41 字而误报。
    """
    return _PLAIN_STRIP_RE.sub("", cap)


def _cite_stripped(cap):
    """去掉 `\\cite{...}` / `\\ref{...}` / `\\label{...}` 的内容再找读数。

    那些键里带年份/编号（`\\cite{wang2024}`），不剥掉会被当成读数误报。
    """
    return re.sub(r"\\(?:cite|ref|eqref|label|autoref)\s*\{[^}]*\}", "", cap)


def _caption_problems(root):
    """图题必须是**短名词短语**：不许分句解释、不许报读数、不许超长。"""
    d = Path(root) / PAPER_SECTIONS_REL
    files = list(sorted(d.glob("*.tex"))) if d.is_dir() else []
    main_tex = Path(root) / "paper" / "main.tex"
    if main_tex.is_file():
        files.append(main_tex)
    blocks = Path(root) / BLOCKS_REL
    if blocks.is_dir():
        files.extend(sorted(blocks.glob("*.tex")))
    problems = []
    for p in files:
        text = "\n".join(_strip_comment(l) for l in
                         p.read_text(encoding="utf-8", errors="replace").splitlines())
        for fig in _paperfigures(text):
            cap = fig["caption"]
            if not cap:
                continue
            plain = _plain_caption(cap)
            why = []
            if "；" in cap:
                why.append("含分号（图题不是分句的地方）")
            # 读数 = 数字**带单位**。编号（问题 3、图 4）、`\cite{}` 里的年份都不算 ——
            # 用"有几个数字"当判据会把正确图题一起打掉（见 CAPTION_READING_RE 的注释）。
            reads = CAPTION_READING_RE.findall(_cite_stripped(cap))
            if len(reads) >= 2:
                why.append(f"报了多组读数（{'、'.join(reads[:3])}）—— 图题里不堆读数")
            # 冒号后面接一整个小句 = 在图题里写句子
            m_colon = cap.split("：", 1)
            if len(m_colon) == 2 and len(_plain_caption(m_colon[1])) >= CAPTION_CLAUSE_MIN:
                why.append(f"冒号后接了 {len(_plain_caption(m_colon[1]))} 字的小句（图题只放短标签）")
            if len(plain) > MAX_CAPTION_CHARS:
                why.append(f"去命令后 {len(plain)} 字 > {MAX_CAPTION_CHARS}")
            if why:
                problems.append(
                    f"{p.name}: 图 `{fig['file']}` 的图题不合格 —— {'；'.join(why)}。"
                    f"原图题：「{cap[:70]}{'…' if len(cap) > 70 else ''}」。"
                    f"图题只写**短名词短语**（如「问题 1 的目标量场」）；"
                    f"档位/主档对照、关键读数一律**不进图题** —— 放图内标注或正文")
    return problems


def _table_caption_problems(root):
    """表题校验（CUMCM D06）：禁模板残留/结果文件名/分句/超长。

    ``_caption_problems`` 只遍历图题；表题由 ``\\caption{}``、``\\threelinetable`` 首参、
    ``papertablehalf`` 首参和 ``tableblock`` 里的加粗“表 N\\quad …”四种写法给出。
    """
    d = Path(root) / PAPER_SECTIONS_REL
    files = list(sorted(d.glob("*.tex"))) if d.is_dir() else []
    main_tex = Path(root) / "paper" / "main.tex"
    if main_tex.is_file():
        files.append(main_tex)
    blocks = Path(root) / BLOCKS_REL
    if blocks.is_dir():
        files.extend(sorted(blocks.glob("*.tex")))
    residue_re = re.compile(r"（\s*表\s*\d+\s*格式\s*）|按表\s*\d+\s*格式|按模板|result\d*\.xlsx", re.I)
    label_prefix_re = re.compile(r"^\s*(?:表|Table)\s*[A-Za-z]?\d+\s*(?:\\quad|\\,|:)?\s*")
    problems = []
    for p in files:
        text = "\n".join(_strip_comment(l) for l in
                         p.read_text(encoding="utf-8", errors="replace").splitlines())
        caps = []
        for m in re.finditer(r"\\caption\s*\{", text):
            caps.append(_balanced(text, m.end()))
        for m in re.finditer(r"\\begin\{papertablehalf\}\s*\{", text):
            caps.append(_balanced(text, m.end()))
        for m in re.finditer(r"\\(?:threelinetable|notedtable)\s*\{", text):
            caps.append(_balanced(text, m.end()))
        for m in re.finditer(r"\\bfseries\s+([^\\\n]*?表\s*[A-Za-z]?\d+[^\n{}]*?)\\par", text):
            caps.append(m.group(1).strip())
        for cap in caps:
            why = []
            if residue_re.search(cap):
                why.append("含模板残留/结果文件名（（表N 格式）/按表N格式/按模板/result*.xlsx）")
            if "；" in cap:
                why.append("含分号（表题不是分句的地方）")
            if "如下" in cap:
                why.append("含“如下”")
            plain = label_prefix_re.sub("", _plain_caption(cap))
            # 长度档只对中文表题生效；英文表题在 content_checks 白名单里另有 prose_lint 管
            if _CJK_RE.search(cap) and len(plain) > 50:
                why.append(f"去命令后 {len(plain)} 字 > 50")
            if why:
                problems.append(
                    f"{p.name}: 表题不合格 —— {'；'.join(why)}。原表题：「{cap[:70]}」。"
                    f"表题只写**短名词短语**（如「问题 1 逐月评价指标」），"
                    f"不写“（表N 格式）”、不写文件名、目标 ≤30 字、硬上限 50 字")
    return problems


def _roadmap_placement_problems(root):
    """图 1（`fig_roadmap`）为推荐图（4/10 国奖论文不单设全篇路线图，缺失不再硬报错）。

    若正文放入了 `fig_roadmap`：须只出现一次、置于 `1_restatement.tex` 或 `2_analysis.tex`、
    且栏宽 ≥ `0.85\\textwidth`（缩到 0.70 栏时节点字会糊）。
    """
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    found, problems = [], []
    for p in sorted(d.glob("*.tex")):
        text = "\n".join(_strip_comment(l) for l in
                         p.read_text(encoding="utf-8", errors="replace").splitlines())
        for f in _paperfigures(text):
            if f["file"] == ROADMAP_ID:
                found.append((p.name, f["width"]))
    if not found:
        return []
    if len(found) > 1:
        where = "、".join(f"{n}（{w}）" for n, w in found)
        problems.append(f"图 1 出现了 {len(found)} 次（{where}）—— 它只该出现一次")
    for name, width in found:
        if name not in ROADMAP_HOMES:
            problems.append(f"图 1（{ROADMAP_ID}）放在 `{name}` 里了 ——"
                            f" 该放 `1_restatement.tex` 或 `2_analysis.tex`")
        factor = _width_factor(width)
        if factor is not None and factor < ROADMAP_MIN_WIDTH:
            problems.append(
                f"图 1（{ROADMAP_ID}）是 `[{width}]` = {factor:.2f} 栏 —— 它是全文唯一的大图，"
                f"缩不得（实测缩到 0.70 栏时节点字就糊了）。参考件用的是 "
                f"`[0.85{FULL_WIDTH}]`，照它写")
    return problems


def _figure_pairing_problems(root):
    """两张**同宽、非整栏**的图各占一行 → 该并排（`\\paperfigurepair`）。

    判据比表的并排**弱**（图没有"列结构/行数"这种硬身份），所以取得保守：只报
    「相邻、宽度相同、且都不是整栏、中间没小标题」这一种 —— 这已经是"作者自己也当它们
    是一对"的强信号。整栏图不在此列（它们本来就该独占一行）。

    `\\paperfigurepair`/`\\paperfigurestack` 画出来的**子图一条都不进这里**（`group` 非空就跳过）：
      pair 已经并排了；stack 是**故意**上下排的（两块宽高比差得大，并排会压成扁条，
      见 `macros.tex` 那段注释）⇒ 拿"同宽就该并排"去报它，是**把设计当缺陷**。
    """
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    problems = []
    for p in sorted(d.glob("*.tex")):
        text = "\n".join(_strip_comment(l) for l in
                         p.read_text(encoding="utf-8", errors="replace").splitlines())
        figs = _paperfigures(text)
        for a, b in zip(figs, figs[1:]):
            if a["group"] or b["group"]:               # 双图已经摆好了，别再劝它"该并排"
                continue
            if a["width"] != b["width"] or a["width"].strip() == FULL_WIDTH:
                continue
            if SECTION_SPLIT_RE.search(text[a["end"]:b["start"]]):
                continue
            problems.append(
                f"{p.name}: `{a['file']}` 与 `{b['file']}` **同为 `[{a['width']}]`**、"
                f"中间没有小标题，却各占一行 —— 两张同宽的图应**并排**成一个 `\\paperfigurepair`"
                f"（各自独立编号），可省一页高度")
    return problems


def _assumption_problems(root):
    """「篇幅上限：一页；条数 3–8 条，每条简明扼要（≤260 字）」—— 条数与长度机械核，不再对自然编号和 \\noindent 误杀。"""
    p = Path(root) / PAPER_SECTIONS_REL / ASSUMPTIONS_FILE
    if not p.is_file():
        return []
    its = items_of(p)
    problems = []
    if its and not (ASSUMPTION_MIN <= len(its) <= ASSUMPTION_MAX):
        problems.append(f"{ASSUMPTIONS_FILE}: 假设 {len(its)} 条，要求 "
                        f"{ASSUMPTION_MIN}–{ASSUMPTION_MAX} 条"
                        f"（模型假设须控制在 3–8 条、全节 ≤1 页）")
    for n, item_body in enumerate(its, 1):
        words = _prose_len(item_body)
        if words > ASSUMPTION_CHARS_FAIL:
            problems.append(
                f"{ASSUMPTIONS_FILE}: 假设{n} 正文约 {words} 字，超过 {ASSUMPTION_CHARS_FAIL} 字硬上限"
                "（每条建议 2–4 行，把展开的敏感性数字或长推导移入建模/检验章）"
            )
    body = "\n".join(_strip_comment(l) for l in
                     p.read_text(encoding="utf-8", errors="replace").splitlines())
    if its and "\\begin{itemize}" in body:
        problems.append(f"{ASSUMPTIONS_FILE}: 用了 `itemize`（圆点列表）—— "
                        f"假设条目应使用有序 `enumerate` 列表（推荐 `[label=\\textbf{{假设\\chinese{{enumi}}：}}]`）")
    return problems


_BIBITEM_RE = re.compile(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}")
_CITE_CMD_RE = re.compile(r"\\cite[a-zA-Z]*(?:\[[^\]]*\])*\{([^}]+)\}")
_PLACEHOLDER_BIB_KEYS = {"ref1", "ref2", "ref3", "book", "journal", "online"}
_PLACEHOLDER_BIB_MARKERS = ("Author", "作者", "Title", "题名", "Book title", "Paper title", "Resource title")


def _citation_closure_problems(root):
    """参考文献双向闭环：文献表与正文 \\cite 互相对应，杜绝漏引或悬空引用。"""
    root = Path(root)
    ref_files = [p for p in (root / "paper" / "references.tex",
                             root / "paper" / "blocks" / "references.tex") if p.is_file()]
    if not ref_files:
        return []
    bibkeys = []
    placeholder_keys = set()
    for rf in ref_files:
        for raw in rf.read_text(encoding="utf-8", errors="replace").splitlines():
            line = _strip_comment(raw)
            for m in _BIBITEM_RE.finditer(line):
                key = m.group(1).strip()
                if not key:
                    continue
                if key not in bibkeys:
                    bibkeys.append(key)
                if key in _PLACEHOLDER_BIB_KEYS and any(tok in line for tok in _PLACEHOLDER_BIB_MARKERS):
                    placeholder_keys.add(key)
    real_bibs = [k for k in bibkeys if k not in placeholder_keys]

    scan_files = []
    for sub in ("paper/sections", "paper/blocks"):
        d = root / sub
        if d.is_dir():
            scan_files.extend(sorted(d.glob("*.tex")))
    main_tex = root / "paper" / "main.tex"
    if main_tex.is_file():
        scan_files.append(main_tex)

    cited_keys = []
    for p in scan_files:
        if p.name == "references.tex":
            continue
        text = "\n".join(_strip_comment(l) for l in
                         p.read_text(encoding="utf-8", errors="replace").splitlines())
        for m in _CITE_CMD_RE.finditer(text):
            for k in m.group(1).split(","):
                k = k.strip()
                if k and k not in cited_keys:
                    cited_keys.append(k)

    problems = []
    if bibkeys:
        undefined = [k for k in cited_keys if k not in bibkeys]
        if undefined:
            problems.append(
                f"references.tex: 正文引用了未在文献表定义的条目（{', '.join(undefined[:5])}）—— "
                f"请核对 \\bibitem 键名或补全参考文献")
    if real_bibs:
        # AI tool entries must also be cited in the body (no uncited exemption, MCM D01/D07).
        uncited = [k for k in real_bibs if k not in cited_keys]
        if uncited:
            problems.append(
                f"references.tex: 参考文献条目在正文从未被 \\cite 引用（{', '.join(uncited[:5])}）—— "
                f"请删去未引条目或在正文对应位置引用（AI 工具条目同样必须在正文引用）")
    return problems


_DISPLAY_MATH_RE = re.compile(
    r"\\begin\{(equation\*?|align\*?|gather\*?)\}(.*?)\\end\{\1\}|\\\[(.*?)\\\]",
    re.S,
)


def _math_exposition_problems(root):
    """高精度静态预检：抓空壳公式、无方向排序简写、以及 U5/L0 等内部代号泄漏。"""
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    problems = []
    for p in sorted(d.glob("*.tex")):
        text = "\n".join(_strip_comment(l) for l in
                         p.read_text(encoding="utf-8", errors="replace").splitlines())
        if (re.search(r"\\Omega\s*\(\s*(?:\\Theta|\\theta)\s*\)", text)
                and re.search(r"ExtraTrees|极端随机森林|RandomForest|随机森林", text)
                and not re.search(r"\\Omega\s*\(\s*(?:\\Theta|\\theta)\s*\)\s*(?:=|:=|\\triangleq)", text)):
            problems.append(
                f"{p.name}: 树集成模型处出现未定义的空壳正则项 \\Omega(\\Theta) —— "
                f"请改写为与实际求解器同构的分裂准则与集成公式")
        for m in _DISPLAY_MATH_RE.finditer(text):
            blk = m.group(2) if m.group(2) is not None else (m.group(3) or "")
            if (re.search(r"Top\s*-?\s*(?:\d+|k)", blk, re.I)
                    and re.search(r"AggRank|平均秩", blk)
                    and not re.search(r"\\(?:arg)?(?:min|max)\b", blk)):
                problems.append(
                    f"{p.name}: 展示公式中出现无优化方向的形式简写（Top-k / AggRank）—— "
                    f"请明确决策变量、\\min/\\max 目标方向、约束条件与并列规则")
                break
        if re.search(r"\bU\d+\s*(?:趋势|末值|常量)|\bL0\s*约定", text):
            problems.append(
                f"{p.name}: 出现未定义的内部工程代号（如 U5/L0 约定）—— 请改为论文规范物理/数学术语")
    return problems


def _analysis_length_warnings(root):
    from lib.validators.problem_plan_checks import analysis_length_warnings_new
    return analysis_length_warnings_new(root)


def _assumption_warnings(root):
    p = Path(root) / PAPER_SECTIONS_REL / ASSUMPTIONS_FILE
    if not p.is_file():
        return []
    warnings = []
    all_items = items_of(p)
    if len(all_items) > ASSUMPTION_MAX:
        warnings.append(
            f"{ASSUMPTIONS_FILE}: 假设 {len(all_items)} 条，超过 {ASSUMPTION_MIN}–{ASSUMPTION_MAX} 条上限；"
            "请合并次要假设或移入正文口径说明"
        )
    for n, item_body in enumerate(all_items, 1):
        words = _prose_len(item_body)
        if ASSUMPTION_CHARS_WARN < words <= ASSUMPTION_CHARS_FAIL:
            warnings.append(
                f"{ASSUMPTIONS_FILE}: 假设{n} 正文约 {words} 字偏长（建议 ≤180 字），"
                "可将展开的敏感性数字或长说明移入第五/六章"
            )
    return warnings


_NON_PROSE_ENV_RE = re.compile(
    r"\\begin\{(table\*?|tableblock|longtable|tabularx|tabular|figure\*?|equation\*?|align\*?|gather\*?|enumerate|itemize)\}"
    r".*?\\end\{\1\}",
    re.S,
)


def _prose_rhythm_warnings(root):
    """非阻塞可读性提醒：抓超长文字墙（>550 字）与缺图检验节。"""
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    warnings = []
    for p in sorted(d.glob("*.tex")):
        raw_text = "\n".join(_strip_comment(l) for l in
                             p.read_text(encoding="utf-8", errors="replace").splitlines())
        if p.name == "6_check.tex":
            if _prose_len(raw_text) > 200 and not re.search(
                    r"\\(?:paperfigure|includegraphics)", raw_text):
                warnings.append(
                    f"{p.name}: 模型检验/灵敏度节超 200 字但未检测到配图 —— 建议补充灵敏度或误差可视化图")
        stripped = _NON_PROSE_ENV_RE.sub("\n\n", raw_text)
        for para in stripped.split("\n\n"):
            para = re.sub(r"^\s*(?:\\(?:section|subsection|subsubsection)\*?\{[^{}]*\}\s*)+", "", para)
            if not para.strip():
                continue
            cjk = len(re.findall(r"[\u4e00-\u9fff]", para))
            non_ws = len(re.sub(r"\s+", "", para))
            if cjk > 550 or (cjk < 20 and non_ws > 1400):
                warnings.append(
                    f"{p.name}: 存在超长连续文字墙（约 {cjk or non_ws} 字符）—— 建议分段或插入锚点提升可读性")
                break
    return warnings


_UNIT_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("time", ("s", "min", "h", "d")),
    ("length", ("mm", "cm", "m", "km")),
    ("mass", ("g", "kg", "t")),
    ("power", ("W", "kW", "MW")),
    ("energy", ("J", "kJ", "MJ", "kWh")),
    ("temp", ("°C", "K")),
    ("speed", ("m/s", "km/h")),
)
_UNIT_TO_FAMILY: dict[str, tuple[str, tuple[str, ...]]] = {
    unit: (fam, units) for fam, units in _UNIT_FAMILIES for unit in units
}


def _normalize_physical_unit(raw: str) -> str:
    u = str(raw or "").strip().strip("$").strip()
    u = re.sub(r"\\(?:mathrm|text|textrm|operatorname)\s*\{([^{}]*)\}", r"\1", u)
    u = re.sub(r"\s+", "", u)
    if u in {"℃", "°C", r"^\circC", r"^{\circ}C", r"\circC", "°c"}:
        return "°C"
    return u


def _family_unit_pattern(fam_name: str, fam_units: tuple[str, ...]) -> str:
    if fam_name == "temp":
        return r"(°C|℃|\$?\^\{\\circ\}\$?\s*(?:\\(?:mathrm|text)\{)?C\}?|\$?\^\\circ\$?\s*(?:\\(?:mathrm|text)\{)?C\}?|(?:\\(?:mathrm|text)\{)?K\}?)(?![A-Za-z/·\^])"
    ordered = sorted(fam_units, key=len, reverse=True)
    alts = "|".join(re.escape(u) for u in ordered)
    return rf"(?:\\(?:mathrm|text)\{{)?({alts})\}}?(?![A-Za-z/·\^])"


def _symbol_unit_warnings(root):
    """高精度符号单位漂移提醒：检测同一物理量族内符号表声明单位与正文赋值单位不一致（非阻塞 ADVISORY）。"""
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    sym_files = [
        p for p in sorted(d.glob("*.tex"))
        if SYMBOLS_FILE_RE.match(p.name)
        or re.match(r"^\d+_notations?\.tex$", p.name)
        or p.name == "2_assumptions.tex"
    ]
    if not sym_files:
        return []
    declared_units: dict[str, tuple[str, str]] = {}
    for sf in sym_files:
        text = "\n".join(_strip_comment(l) for l in
                         sf.read_text(encoding="utf-8", errors="replace").splitlines())
        for _, body, _, _ in _table_blocks(text):
            for cells in _table_rows(body)[1:]:
                if len(cells) != 3:
                    continue
                unit = _normalize_physical_unit(_cell_text(cells[2]))
                fam_info = _UNIT_TO_FAMILY.get(unit)
                if fam_info is None:
                    continue
                sym_parts = [s.strip().strip("$").strip() for s in re.split(r"[,，、;；]+", cells[0])]
                if len(sym_parts) != 1 or not sym_parts[0]:
                    continue
                sym = sym_parts[0]
                if len(sym) >= 2:
                    declared_units[sym] = (fam_info[0], unit)
    if not declared_units:
        return []

    body_lines: list[str] = []
    sym_names = {p.name for p in sym_files if p.name != "2_assumptions.tex"}
    for p in sorted(d.glob("*.tex")):
        if p.name in sym_names:
            continue
        for raw_line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            clean = _strip_comment(raw_line)
            if clean.strip():
                body_lines.append(clean)
    if not body_lines:
        return []

    warnings = []
    fam_units_map = dict(_UNIT_FAMILIES)
    for sym, (fam_name, tab_unit) in declared_units.items():
        fam_units = fam_units_map[fam_name]
        unit_pat = _family_unit_pattern(fam_name, fam_units)
        pat = re.compile(
            r"(?<![A-Za-z0-9_\\])"
            + re.escape(sym)
            + r"\s*(?:=|\\approx|\\le|\\ge|<|>)\s*-?[0-9]+(?:\.[0-9]+)?\s*(?:\\,|\\;|\\\s|~|\s)*"
            + unit_pat
        )
        found_units: list[str] = []
        drift_units: list[str] = []
        for line in body_lines:
            line_matches = []
            for m in pat.finditer(line):
                raw_u = m.group(1) if m.lastindex else m.group(0).split()[-1]
                norm_u = _normalize_physical_unit(raw_u)
                if norm_u in fam_units:
                    line_matches.append(norm_u)
            if not line_matches:
                continue
            found_units.extend(line_matches)
            # Skip explicit inline conversions on the same line (e.g. `L_1 = 500 cm = 5 m`)
            if tab_unit in line_matches:
                continue
            for u in line_matches:
                if u != tab_unit and u not in drift_units:
                    drift_units.append(u)
        if not found_units:
            continue
        if drift_units and (tab_unit not in found_units or len(drift_units) > 0):
            # Preserve high precision: flag when same symbol uses another unit in the same physical family
            others_str = " / ".join(drift_units)
            warnings.append(
                f"符号单位漂移提醒：`{sym}` 在符号表单位为 `{tab_unit}`（{fam_name}），"
                f"但正文出现带 `{others_str}` 单位的赋值 —— 请核对是否统一"
            )
    return warnings


def skeleton_warnings(root, stage="format"):
    """返回非阻塞写作提醒列表（不影响 status/退出码）。"""
    root = Path(root).resolve()
    structure, _ = _load_structure(root)
    roles_doc = _template_roles(root, structure or {})
    raw_checks = structure.get("content_checks") if isinstance(structure, dict) else None
    if raw_checks is None:
        raw_checks = roles_doc.get("content_checks")
    enabled = set(raw_checks) if isinstance(raw_checks, list) else None
    warnings = []
    if enabled is None or "analysis_length" in enabled:
        warnings.extend(_analysis_length_warnings(root))
    if enabled is None or "assumptions" in enabled:
        warnings.extend(_assumption_warnings(root))
    if enabled is None or "symbols" in enabled:
        warnings.extend(_symbol_unit_warnings(root))
    from lib.validators.package_integration import package_usage_warnings
    warnings.extend(_prose_rhythm_warnings(root))
    warnings.extend(package_usage_warnings(root))
    return warnings


def _plan_node_content_if_zh(root):
    from lib.validators.problem_plan_checks import is_cumcm_root, _node_content_problems
    if not is_cumcm_root(Path(root)):
        return []
    return _node_content_problems(root)


def _single(func):
    return lambda root, stage: func(root)


# Names usable in a template's content_checks whitelist.  None (legacy/CUMCM)
# runs every check in this table, preserving the old behavior.
_CONTENT_CHECK_FUNCS = {
    "assumptions": _single(_assumption_problems),
    "symbols": _single(_symbols_problems),
    "table_pairing": _single(_table_pairing_problems),
    "wording": _single(_wording_problems),
    "topic_label": _single(_topic_label_problems),
    "nested_cell": _single(_nested_cell_problems),
    "abstract_limit": _single(_abstract_limit_problems),
    "implementation_words": _single(_implementation_word_problems),
    "meta_words": _single(_meta_word_problems),
    "jargon": _single(_jargon_phrase_problems),
    "attachment_words": _single(_attachment_word_problems),
    "emphasis": _single(_emphasis_problems),
    "question_count": _single(_question_count_problems),
    "analysis_length": _single(_analysis_length_problems),
    "plan_nodes": lambda root, stage: _plan_node_content_if_zh(root),
    "roadmap_placement": _single(_roadmap_placement_problems),
    "figure_plan": _figure_plan_problems,
    "figure_pairing": _single(_figure_pairing_problems),
    "caption": _single(_caption_problems),
    "table_caption": _single(_table_caption_problems),
    "citation_closure": _single(_citation_closure_problems),
    "math_exposition": _single(_math_exposition_problems),
}


def report(root, stage="format"):
    """Expose checker findings and execution coverage in the existing JSON report."""
    with check_coverage.capture() as rows:
        problems = skeleton_issues(root, stage=stage)
        warnings = skeleton_warnings(root, stage=stage)
        if ("figure_plan", "figure_plan") not in rows:
            declared = any((Path(root) / rel).exists() for rel in
                           ("reports/FIGURE_PLAN.md", "reports/figure_map.json", "figures/manifest.json"))
            check_coverage.record(check_coverage.row(
                "figure_plan", "figure_plan",
                "UNVERIFIED" if declared else "NOT_APPLICABLE",
                "checker_missing_advisory" if declared else "not_declared",
                required=False,
            ))
        missing = any(item["required"] and item["status"] == "UNVERIFIED" for item in rows.values())
        status = "FAIL" if problems else "UNVERIFIED" if missing else "PASS"
        return {"root": str(Path(root).resolve()), "status": status, "issues": problems,
                "warnings": warnings, "coverage": list(rows.values())}


def main():
    ap = argparse.ArgumentParser(description="正文小节与模板骨架的对账")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--stage", default="format",
                    choices=("write", "format", "verify", "drawio"),
                    help="write 时额外核对正文对附录图的承载")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    root = args.root.resolve()
    result = report(root, stage=args.stage)
    problems = result["issues"]
    warnings = result.get("warnings") or []
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif problems:
        print(f"骨架对账不过（{len(problems)} 条）：\n")
        for i, p in enumerate(problems, 1):
            print(f"  {i}. {p}")
        if warnings:
            print(f"\n附加提醒（{len(warnings)} 条，不阻塞）：")
            for i, w in enumerate(warnings, 1):
                print(f"  - {w}")
        print("\n修法：国赛顶层章节顺序固定（ai_statement 强制启用；默认 appendix_mode=external_supporting 下附录归入支撑材料，"
              "若采用 embedded 模式则 appendix/materials_list 亦不可禁用），建模章节按 `work/paper/paper-plan.json` 声明的内容节点写作：\n"
              "  1. 先核对/修改 paper-plan.json 的 title、modeling_layout 与 sections（标题写具体模型名/算法名，不用通用工序格子名）；\n"
              "  2. 重跑 `python -m lib.paper_structure assemble` 同步 structure.json（如需），再让 "
              "`5_problemN.tex` 的各级标题（unified_section 用 \\subsection/\\subsubsection，per_problem_sections 用 \\section/\\subsection）与 plan 完全一致；\n"
              "  3. 不要新写旧式流程格子小节，也不要私加 plan 之外的小节。\n"
              "  符号表照 `4_symbols.tex` 的三列（符号 / 含义 / 单位）排，单位单独成列。\n")

    return 0 if result["status"] == "PASS" else (2 if any(item.get("required") and item.get("status") == "UNVERIFIED" for item in result.get("coverage", [])) or result["status"] == "UNVERIFIED" else 1)


if __name__ == "__main__":
    raise SystemExit(main())
