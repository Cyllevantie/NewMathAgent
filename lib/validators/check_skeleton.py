# -*- coding: utf-8 -*-
r"""骨架与版式对账：正文小节的标题、符号表的列、表的并排、措辞。

**给 `9Paper-writing` 收尾自检用**（也给人工排查用）。

五类检查：

1. **骨架**（`skeleton_issues`）——章节标题序列对不对。
2. **符号表形制**（`_symbols_problems`）——`4_symbols.tex` 必须是**三列：符号 / 含义 / 单位**，
   单位**单独成列**，不得塞进含义列的括号里（参考件的符号表即此形制）。写成两列
   `$\rho$ & 密度（kg/m$^3$）` 即版式不符，故机械核。
3. **表的并排**（`_table_pairing_problems`）——列结构与行数**完全相同**的两张表
   （典型：同构的两张表，共用同一批行标签与列标签）必须并排，各自独占会白占
   约一页高度（参考件里的同构表即如此）。
4. **措辞**（`_wording_problems` / `_topic_label_problems` / `_abstract_limit_problems`）——
   **全文不要引号**（`""` `“”` `「」` `『』`）；**正文、图注、表题与表格单元格里不写解释**；
   段首不用 `\paragraph{}`/`\subparagraph{}` 总结标签；摘要保留主结果条件，不罗列内部不足；
   **正文不写代码/实现层话语**（登记表/只读/存储底数/CSV/T0/字段/脚本/代码…）；
   **正文不写建模阶段的内部判据话术**（软判据/硬判据/预注册/判合规/缺陷合规/不合规/套绝对阈值）；
   **正文不写附件/文件清单**（附件/空白模板/已填写/标准化评分表…）；
   承载结论的正文节/文件（创新点/关键处理小节，三问 2.4、四问 2.5；
   5_problemN/6_check/7）有数值结果时须有结果数字强调，不设处数或方向词配额
   （表格与图注加粗不算；无实数值的纯方法/定性小节不要求）。
5. **图计划**（`_figure_plan_problems`）——`reports/FIGURE_PLAN.md` 的
   `body_must` 图必须在正文且不能进附录；`body_must=false` 的可选图正文/附录都可以
   （同一张不能两边各放一次）；被吸收 spec 不单独出现。由
   `skills/7Route-diagram/scripts/check_figure_plan.py` 统一判。

为什么要有它：模板 `sections/*.tex` 是**骨架** ——
`\\subsection{}`/`\\subsubsection{}` 的**名称、层级、顺序都是给定的**，`9Paper-writing` 只能往里填内容。
但骨架的约束若只写在 LaTeX **注释**里（"% 篇幅：全节 ≤ 一页、每个问题的分析 ≤ 3 行"），
**没有任何东西强制它** —— 不核就会把骨架当"参考"自行重排：

| 节 | 模板骨架 | 偏离写法 |
|---|---|---|
| 二、问题分析 | 问题一/二/三的分析 + **本文主要创新点** | 几何/数据/四问/求解方案，**创新点整节没了** |
| 三、模型假设 | 3–5 条（最多 5 条）、**每条不长** | 6 条（条数够）但每条 200–400 字 |
| 五、模型建立与求解 | **5.1 = 问题一**（具体分析/模型准备/模型建立/模型求解） | 前面插了"四问共用框架/共用方案"两节，问题一被挤到 5.3 |
| 六、模型检验与分析 | 误差分析 / 灵敏度分析 | 数值误差与收敛性 / 守恒性与解析校核 / 灵敏度分析 / 前提与稳健性 |
| 七、模型的评价与推广 | 优点 / 缺点 / 改进与推广 | **结论汇总** / 优点 / 缺点与局限 / 改进与推广 |

判据：**实际标题序列与某一族模板骨架完全一致即通过**（不指定用哪族 —— 谁的骨架对得上就是谁）。
都不一致时，报**最接近那一族**的逐条差异：多了哪个标题、少了哪个、哪个改了名、顺序哪里不对。

用法：

    python lib/web/check_skeleton.py                 # 在项目根跑
    python lib/web/check_skeleton.py --root <其它工作区>
    python lib/web/check_skeleton.py --json

返回码 `0 = 通过`、`1 = 与骨架不一致`、`2 = 找不到模板骨架（配置问题）`。
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib import check_coverage
from lib.paper_checks import content_issues
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

TEMPLATES_REL = "templates"
PAPER_SECTIONS_REL = "paper/sections"
BLOCKS_REL = "paper/blocks"
# 六种标准标题：section / subsection / subsubsection（含带星号的不编号变体）
HEADING_RE = re.compile(r"\\(section|subsection|subsubsection)\*?\{")
LEVELS = {"section": 1, "subsection": 2, "subsubsection": 3}
# `3_assumptions.tex` 的每一条：模板说「篇幅上限：一页；条数 3--5 条（最多 5 条），每条不长」。
ASSUMPTIONS_FILE = "3_assumptions.tex"
ASSUMPTION_MIN, ASSUMPTION_MAX = 3, 6      # 模型假设 3–6 条（通常 3–5 条）
ASSUMPTION_INTRO = "为了适当地对模型进行合理简化"   # 引入语示例常量（不再强制逐字照抄）
# 「每条不长」：40~80 字为宜，>120 字提醒（warning），>220 字判超（FAIL）。
ASSUMPTION_CHARS_WARN, ASSUMPTION_CHARS_FAIL = 120, 220

ANALYSIS_FILE = "2_analysis.tex"
ANALYSIS_CHARS_PER_PAGE = 989   # 页↔字的换算基准
ANALYSIS_CHARS_WARN = 1600      # 提醒线（warning，不判 FAIL）
ANALYSIS_CHARS_FAIL = 2000      # 全节硬上限（>2000 字判 FAIL）
ANALYSIS_PER_LINE = 38          # 正文一行约几个字
# 每个「问题N的分析」≤ 5 行（≈190 字），允许少量关键支撑结构事实。
ANALYSIS_MAX_LINES = 5
ANALYSIS_SUB_CHARS_FAIL = ANALYSIS_PER_LINE * ANALYSIS_MAX_LINES
# 每条「创新点X：」/「关键处理X：」≤ 6 行（≈228 字），下限 3 行（114 字）。
ANALYSIS_INNO_MAX_LINES = 6
ANALYSIS_INNO_CHARS_FAIL = ANALYSIS_PER_LINE * ANALYSIS_INNO_MAX_LINES
ANALYSIS_INNO_MIN_LINES = 3
ANALYSIS_INNO_CHARS_MIN = ANALYSIS_PER_LINE * ANALYSIS_INNO_MIN_LINES


def _strip_comment(line):
    """去掉 LaTeX 行内注释 —— 骨架的约束全写在注释里，但它们不是标题。"""
    out, i = [], 0
    while i < len(line):
        if line[i] == "%" and (i == 0 or line[i - 1] != "\\"):
            break
        out.append(line[i])
        i += 1
    return "".join(out)


def _prose_len(text):
    """一把尺子：去掉注释与 LaTeX 命令后数**字**（汉字、数字、拉丁词各算一个字符）。

    假设节（每条 ≤200 字）与问题分析节（全节 ≤1480 字）共用它 —— 阈值之所以能写成
    "页"，靠的是一份**页↔字**换算（见 `ANALYSIS_CHARS_PER_PAGE`：989 字/页）。
    """
    text = "\n".join(_strip_comment(l) for l in text.splitlines())
    text = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^{}]*\})*", "", text)
    return len(re.sub(r"[\s${}\\]", "", text))


def _balanced(text, start):
    """从 `{` 后取到配对的 `}`（标题里会有 `\\textbf{}` 这类嵌套）。"""
    depth, i, out = 1, start, []
    while i < len(text):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return "".join(out)
        out.append(ch)
        i += 1
    return "".join(out)


def headings_of(path):
    """一个 .tex 文件里的标题序列：[(层级, 标题原文)]，按出现顺序。"""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    text = "\n".join(_strip_comment(l) for l in text.splitlines())
    out, pos = [], 0
    while True:
        m = HEADING_RE.search(text, pos)
        if not m:
            break
        title = _balanced(text, m.end()).strip()
        out.append((LEVELS[m.group(1)], re.sub(r"\s+", " ", title)))
        pos = m.end()
    return out


def items_of(path):
    """`\\item` 的正文（已去注释、去空白），用于「条数 3–5（最多 5 条）、每条不长」。"""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    text = "\n".join(_strip_comment(l) for l in text.splitlines())
    heads = [m.start() for m in re.finditer(r"\\item\b", text)]
    return [re.sub(r"\s+", " ", text[a:b]).strip()
            for a, b in zip(heads, heads[1:] + [len(text)])]


def _skeletons(root):
    """所有模板族的骨架：{族名: {文件名: [(层级, 标题)]}}。"""
    base = root / TEMPLATES_REL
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
OPTIONAL_HEADINGS = {"结果分析"}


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
QHEAD_RE = re.compile(r"^问题[零一二三四五六七八九十百\d]+的")


ANALYSIS_25_TITLES = {"本文主要创新点", "模型特点与关键处理",
                      "本文主要创新点与模型特点"}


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
    """Check figure placement and report a missing checker as unverified coverage."""
    declared = any((Path(root) / rel).exists() for rel in
                   ("reports/FIGURE_PLAN.md", "reports/figure_map.json", "figures/manifest.json"))
    script = Path(root) / "skills" / "7Route-diagram" / "scripts" / "check_figure_plan.py"
    if not script.is_file():
        check_coverage.record(check_coverage.row("figure_plan", "figure_plan",
                              "UNVERIFIED" if declared else "NOT_APPLICABLE",
                              "checker_missing" if declared else "not_declared", required=declared))
        return []
    try:
        spec = importlib.util.spec_from_file_location("fma_check_figure_plan", script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        result = mod.check(Path(root), stage=stage)
        if not isinstance(result, dict) or not isinstance(result.get("issues"), list):
            raise ValueError("checker result needs an issues list")
        status = result.get("status")
        if status not in {"PASS", "FAIL", "UNVERIFIED", "NOT_APPLICABLE"}:
            status = "UNVERIFIED"
        check_coverage.record(check_coverage.row("figure_plan", "figure_plan", status,
                              "declared_plan_scope" if status == "PASS" else "checker_findings_or_unverified",
                              required=declared))
    except Exception as exc:                # noqa: BLE001 - a broken plan is a finding
        check_coverage.record(check_coverage.row("figure_plan", "figure_plan", "UNVERIFIED",
                              f"checker_error: {exc}", required=declared))
        return [f"图计划检查器未能运行（{type(exc).__name__}: {exc}）"]
    return [f"图计划：{issue}" for issue in (result.get("issues") or [])]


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
    for project in ("paper", "paper_appendix"):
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
        found = sorted((root / TEMPLATES_REL).glob("*/*/roles.json"))
        if len(found) == 1:
            tpl = found[0].parent.relative_to(root / TEMPLATES_REL).as_posix()
    if not tpl:
        return {}
    try:
        from lib.paper_structure.core import _templates_base
        from lib.visualization.evidence import path_in
        path = path_in(_templates_base(root), Path(tpl) / "roles.json")
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}


def _role_heading_problems(root: Path, data: dict) -> list[str]:
    """Require every role file to contain the headings its roles.json declares.

    The old role branch only checked files/inputs/orphans, so deleting
    `\\subsection{本文主要创新点}` or promoting a subsection to a section
    still passed ⑮.
    """
    roles = _template_roles(root, data).get("roles")
    if not isinstance(roles, dict):
        return []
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
        have = {_norm_title(t) for _, t in headings_of(path)}
        expected = list(spec.get("source_headings") or [])
        expected += list(spec.get("source_headings_after") or [])
        for title in expected:
            if not isinstance(title, str) or not title:
                continue
            if _norm_title(title) not in have:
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
        referenced = {Path(x).name for x in files}
        # Optional roles (letter / appendix / AI report) ship their files even
        # when disabled in the default profile; they are not orphans.
        roles_doc = _template_roles(root, data)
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
    return problems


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
    active_template = _active_template(root)
    if (structure is not None and active_template
            and structure.get("template")
            and structure.get("template") != active_template):
        return [f"paper/structure.json.template={structure.get('template')!r} 与当前选择 "
                f"{active_template!r} 不一致；先跑 ⑨ 按新模板重新组装 paper/"]
    if structure is not None:
        problems = _role_issues(root, structure)
        if problems:
            return problems
        return (_content_checks(root, stage, structure.get("content_checks"))
                + _paper_language_problems(root, stage))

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
            return (_content_checks(root, stage, roles_doc.get("content_checks"))
                    + _paper_language_problems(root, stage))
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
    problems += _content_checks(root, stage, roles_doc.get("content_checks"))
    problems += _paper_language_problems(root, stage)
    return problems


SYMBOLS_FILE_RE = re.compile(r"^\d+_symbols?\.tex$")
# 单位列该写什么：纯 ASCII/数学的单位串（`kg/m$^3$`、`J/(kg$\cdot$K)`、`m$^{-2}$`）。
# 允许「无量纲」这个中文特例。含义列里整段括号只有这种内容 = 单位本该另立一列。
_UNIT_ONLY_RE = re.compile(r"^(?:无量纲|[A-Za-z0-9/^.\-\\{}$\u00b7,; ]+)$")
_PAREN_RE = re.compile(r"（([^（）]*)）")
_TABLE_BEGIN_RE = re.compile(r"\\begin\{(longtable|tabular)\}")
_TABLE_END_RE = re.compile(r"\\end\{(longtable|tabular)\}")


def _table_blocks(text):
    """取出所有 `longtable`/`tabular` 环境的**列格式**、**表体文本**与**在原文中的位置**。"""
    out, pos = [], 0
    while True:
        m = _TABLE_BEGIN_RE.search(text, pos)
        if not m:
            return out
        # m.end() 指向列格式的 `{`，其内容由 _balanced 取出（列型如 L{0.19\textwidth} 会嵌套）
        spec = _balanced(text, m.end() + 1)
        body_start = m.end() + len(spec) + 2          # 跳过 `{colspec}`
        end = _TABLE_END_RE.search(text, body_start)
        if not end:
            return out
        body = text[body_start:end.start()]
        # 表体里的子环境（如 aligned）会带 `&`，先整体拿掉避免污染列计数
        body = re.sub(r"\\begin\{[^}]*\}.*?\\end\{[^}]*\}", "", body, flags=re.S)
        body = body.replace(r"\&", "\x00")
        for rule in (r"\endfirsthead", r"\endhead", r"\endfoot", r"\endlastfoot",
                     r"\toprule", r"\midrule", r"\bottomrule", r"\addlinespace"):
            body = body.replace(rule, "")
        out.append((spec, body, m.start(), end.end()))
        pos = end.end()


def _cell_text(cell):
    """一格里的可见文字：去掉 `\\textbf{}` 这类命令，只留内容（`\\textbf{符号}` → `符号`）。"""
    out = re.sub(r"\\[a-zA-Z]+\*?", "", cell)
    return re.sub(r"\s+", "", out).strip("{}").strip()


def _table_rows(body):
    """按 `\\\\` 切行，保留含 `&` 的那些；单元格原文已还原 `\\&`。"""
    rows = []
    for seg in body.split(r"\\"):
        seg = seg.strip()
        if "&" not in seg:
            continue
        rows.append([c.replace("\x00", r"\&").strip() for c in seg.split("&")])
    return rows


def _column_count(spec):
    """列格式里数出列数：`@{}`/`|`/`>{\\raggedright}` 不是列；`L{0.19\\textwidth}`/`p{2cm}` 各算一列。"""
    n, i = 0, 0
    while i < len(spec):
        ch = spec[i]
        if ch in "lcrXpmbLCR":
            n += 1
            i += 1
            if i < len(spec) and spec[i] == "{":      # 带参列型：`{...}` 是列宽，不是列
                i += len(_balanced(spec, i + 1)) + 2
        elif ch in ">|@!":                            # 前置修饰 `@{}`、`>{\raggedright...}`
            if i + 1 < len(spec) and spec[i + 1] == "{":
                i += len(_balanced(spec, i + 2)) + 3  # 跳过 `X{内容}`
            else:
                i += 1
        else:
            i += 1
    return n


# 标题下、第一个环境之前，允许 1–2 句符号/量纲约定导语（≤65 字散文），
# 仍拦截大段背景/元话语总述。
PROSE_HEAD_MAX = 65


def _prose_chars(text):
    """只数**散文**字数：去掉 LaTeX 命令/花括号骨架/可选参数后剩下的中日韩文字。

    为什么必须这么数：`4_symbols.tex` 的表**必须**把
      `\\setlength{\\LTleft}{\\fill}`、居中表题行 `{\\centering…}`、`\\nopagebreak`、`\\vspace`
      放在 `\\begin{longtable}` **之前**（表题放进表内会被压成 5.5pt，见模板注释），删不掉。
      按"非注释行**总字数** > 40"判 ⇒ **按模板写的任何一份都判不过**（模板自己就 297 字，
      逐字都是排版代码），既误报，又会让人去删表题/间距补丁
      （那会把符号表压坏）。改成只数散文之后：真有一段总述 ⇒ 照样报；只有排版代码 ⇒ 不报。
    """
    t = re.sub(r"\\[A-Za-z@]+\*?", " ", text)        # \command / \command*
    t = re.sub(r"\[[^\]]*\]", " ", t)                # [可选参数]
    t = re.sub(r"[{}$&_^~]", " ", t)                 # 骨架与数学上下标
    t = re.sub(r"\d+(?:\.\d+)?", " ", t)             # 数字（表号、字号）不算散文
    return "".join(re.findall(r"[\u4e00-\u9fff][\u4e00-\u9fff，。；：、（）《》…—·]*", t))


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
        if len(_prose) > PROSE_HEAD_MAX:
            problems.append(
                f"{p.name}: 标题下有一段的开头总述（约 {len(_prose)} 字散文）—— "
                f"**不要开头总结**，标题下直接出表；"
                f"单位口径若确要交代，写进表注或正文该量出现处")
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
                                f" 无量纲也要写明「无量纲」")
            for inner in _PAREN_RE.findall(cells[1]):
                if _UNIT_ONLY_RE.match(inner.strip()):
                    problems.append(
                        f"{p.name}: 第 {n} 行（{cells[0]}）把单位「{inner.strip()}」"
                        f"写进了含义列的括号里 —— 移到**单位列**，含义列只写「是什么」")
                    break
    return problems


THREELINE_RE = re.compile(r"\\threelinetable")
TABLE_NUM_RE = re.compile(r"表\s*\d+")
SECTION_SPLIT_RE = re.compile(r"\\(?:sub)*section\*?\{")


def _three_line_units(text):
    """`\\threelinetable{表题}{列格式}{表头}{表体}` 调用 → 表单元。

    这是本项目**最常用的建表方式**，它产出 `center` + `tabular`、**没有浮动体**，
    所以只扫 `\\begin{table}` 会整片漏掉（正文里 `table` 浮动体可能一个都没有，
    全靠这个宏）。
    """
    out = []
    for m in THREELINE_RE.finditer(text):
        i = m.end()
        groups = []
        for _ in range(4):
            while i < len(text) and text[i] in " \t\r\n":
                i += 1
            if i >= len(text) or text[i] != "{":
                break
            g = _balanced(text, i + 1)
            groups.append(g)
            i += len(g) + 2
        if len(groups) == 4:
            # 行数要按「表头 + 表体」算：宏把表头单独当第 3 个参数，而手写的 tabular
            # 把表头写在体内 —— 只数表体的话，宏建的表永远比手写的少一行，两者比不到一起。
            nrows = len([r for r in _table_rows(groups[2]) + _table_rows(groups[3])
                         if len(r) > 1])
            out.append({"start": m.start(), "end": i, "specs": [groups[1].strip()],
                        "rows": [nrows]})
    return out


def _table_units(text):
    """按文档顺序列出所有**表单元**：`table` 浮动体 / `\\threelinetable` / 裸 tabular。

    每单元给出内含的 tabular 列格式与数据行数。含 **两张** tabular 的浮动体
    （即已经用 minipage 并排过的）也算一个单元，但 `len(specs) > 1` 会让并排判断跳过它。
    """
    masked, units = list(text), []
    for m in re.finditer(r"\\begin\{table\}[\s\S]*?\\end\{table\}", text):
        specs, rows = [], []
        for spec, body, _, _ in _table_blocks(m.group(0)):
            specs.append(spec)
            rows.append(len([r for r in _table_rows(body) if len(r) > 1]))
        units.append({"start": m.start(), "end": m.end(), "specs": specs, "rows": rows})
        for i in range(m.start(), m.end()):
            masked[i] = " "                   # 挖掉，免得下面的裸 tabular 重复计数
    for u in _three_line_units(text):
        units.append(u)
        for i in range(u["start"], min(u["end"], len(masked))):
            masked[i] = " "
    holey = "".join(masked)
    for spec, body, a, b in _table_blocks(holey):
        units.append({"start": a, "end": b, "specs": [spec],
                      "rows": [len([r for r in _table_rows(body) if len(r) > 1])]})
    return sorted(units, key=lambda u: u["start"])


def _norm_spec(spec):
    """列格式归一，只为了让**写法不同、含义相同**的两种列格式能比到一起。

    - `@{}` 只影响边缘留白，去掉；
    - `*{5}{c}` 与 `ccccc` 是同一件事，展开；
    - `\\threelinetable` 惯写 `@{}c*{5}{c}@{}`，而手写的 `tabular` 常写 `cccccc` ——
      不归一的话，「宏建的表」与「手写的表」永远比不到一起。
    """
    s = re.sub(r"\s+", "", spec)
    s = s.replace("@{}", "")
    while True:
        m = re.search(r"\*\{(\d+)\}\{([^{}]*)\}", s)
        if not m:
            return s
        s = s[:m.start()] + m.group(2) * int(m.group(1)) + s[m.end():]


def _table_num(blk):
    m = TABLE_NUM_RE.search(blk)
    return m.group(0).replace(" ", "") if m else "（无表号）"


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


# 禁止直角引号「」『』；放行标准中文弯引号“...”及 LaTeX 重音 \"a。
QUOTE_RE = re.compile(r'[「」『』]')
# 解释型括号：仅拦截审计/台账标签与长解释分句括号；放行子图 (a)/(b)、短范围 (0～1)、
# 短交叉引用 (见图 3) 及 ≤10 字的简洁学术括号。
_PAREN_CONTENT_RE = re.compile(r"（([^（）]*)）")
_ALLOWED_PAREN_UNITS = {"无量纲", "细胞级", "列级", "行级", "记录级", "个体级", "样本级"}
_NUMERIC_UNIT_RE = re.compile(r"\d+\s*(?:维|个|块|次|组|折|类|种|档|%|％)")
_BANNED_AUDIT_PARENS = {"主", "主方案", "主答案", "对照", "对照档", "主档", "交付档"}
_EXPLANATORY_PREFIX_RE = re.compile(
    r"^(?:平均|按|若|即|仅|含|不含|其中|而非|一律|只在|问题[一二三四1-4]|单位[：:])"
)
_CROSS_REF_PAREN_RE = re.compile(
    r"^(?:见|详见|参见|如)?(?:图|表|式|公式|第\s*\d+(?:\.\d+)*\s*节|附录|附表|附图)\s*[A-Za-z0-9.()\-]+$|^下同$"
)


def _paren_is_explanatory(body: str) -> bool:
    """True = 这个全角括号属于审计标签或冗长解释分句，应删除/改写。"""
    body = body.strip()
    if not body:
        return False
    if re.fullmatch(r"(?:附录|附表|附图)\s*[A-Za-z0-9.]+", body):
        return False
    if body in _ALLOWED_PAREN_UNITS:
        return False
    if re.fullmatch(r"[A-Za-z]", body):       # 允许 （a）/（b）/（h） 子图与单位符号
        return False
    if _CROSS_REF_PAREN_RE.fullmatch(body):   # 允许 （见图 3）/（详见 5.2 节）/（下同）
        return False
    if not re.search(r"[\u4e00-\u9fff]", body):
        # 允许纯数字、公式、单位、缩写与数值范围（0～1）、（10%–20%）
        return False
    if _NUMERIC_UNIT_RE.fullmatch(body):
        return False
    if body in _BANNED_AUDIT_PARENS or _EXPLANATORY_PREFIX_RE.search(body):
        return True
    if any(ch in body for ch in "，；。") or re.search(r"而非|一律|只在|档$", body):
        return True
    return len(body) > 10


def _topic_label_problems(root):
    """段首加粗标签**不许以句号收尾**。

    反例：「6.1 这里 守恒校核。网格与步长收敛。离散化误差的量化。——」这类每段开头的
    没用的总结句。

    规则出处：`skills/9Paper-writing/SKILL.md` 的「段落不要用『（一）……。』这种概括句开头」——
    括号编号换掉之后，终止符只给了**举例**（正例 `\\textbf{时间方向的离散误差：}`、
    反例 `\\textbf{（一）不是刀刃解。}`）；只抓"段首加粗"这个形态、**不把句号当违规信号**
    就会漏掉。
    判据（零误报）：段落（空行分隔）去掉前导空白后以 `\\textbf{...}` / `\\emph{...}` 开头，
    且大括号内**最后一个字符是全角句号 `。`** ⇒ 报。冒号收尾放行、无标签放行。
    """
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    lead = re.compile(r"^\s*\\(?:textbf|emph)\{([^{}]{1,40})\}")
    para_lead = re.compile(r"\\(?:paragraph|subparagraph)\s*\{")
    hits = []
    for p in sorted(d.glob("*.tex")):
        raw_lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        text = "\n".join(_strip_comment(l) for l in raw_lines)
        for n, raw in enumerate(raw_lines, 1):
            if para_lead.search(_strip_comment(raw)):
                hits.append(
                    f"{p.name}:{n}: 正文用了 `\\paragraph{{...}}`/`\\subparagraph{{...}}` "
                    f"段首标签 —— 直接进入内容，不写总结标签；"
                    f"要分段用空行，要层级用模板给定的 `\\subsubsection`")
        for para in text.split("\n\n"):
            m = lead.match(para)
            if m and m.group(1).rstrip().endswith("。"):
                hits.append(f"{p.name}: 段首标签以句号收尾 —— 「{m.group(1)}」"
                            f"（段首标签用名词短语 + 全角冒号，"
                            f"句号收尾的就是被禁的「总结的一句话」）")
    return hits


def _nested_cell_problems(root):
    """表格源码里 `\\begin{tabular}` 的嵌套深度必须 = 1（**格内不许再套 tabular**）。

    格内嵌套 tabular 不带位置参数时，会在行的基线上**竖直居中** ⇒
    同行数据落在两行中间（表 6 偏 8.58pt、表 7 偏 8.58pt，正常行距 18.x pt），
    看上去就是「合并表头下面那一排数字不对齐」。唯一正确写法是带 `[t]`（或模板宏 `\\twolinecell`）。
    """
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    problems = []
    for p in sorted(d.glob("*.tex")):
        depth = 0
        for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            for m in re.finditer(
                    r"\\(begin|end)\{(?:tabular|longtable|tabularx)\}(\[[^\]]*\])?",
                    line):
                if m.group(1) == "end":
                    depth = max(0, depth - 1)
                    continue
                if depth >= 1 and (m.group(2) or "").replace(" ", "") != "[t]":
                    problems.append(
                        f"{p.name}:{n}: 表格里嵌套了第二层 tabular —— "
                        f"改用模板宏 `\\twolinecell{{第一行}}{{第二行}}`（或带 `[t]` 的嵌套）"
                        f"；不带位置参数的嵌套会在基线上竖直居中，把同行数据挤到两行中间 ✗")
                depth += 1
    return problems


def _wording_problems(root):
    """措辞两条硬规矩：**全文不出现引号**、**括号里不许写解释**。

    两条都是**全文**口径。只报**非注释行**（注释里的例子不算），
    每条给行号与原文，便于逐处改。

    摘要也要扫：摘要住在 `paper/main.tex`、**不在**
      `paper/sections/` 下。只扫 `paper/sections/` 的话，写在摘要里的
      `（对照档）`/`（主档）` 这类解释型括号根本扫不到，判据等于没生效。
      这里把 `main.tex` 一并纳入。
    """
    d = Path(root) / PAPER_SECTIONS_REL
    files = list(sorted(d.glob("*.tex"))) if d.is_dir() else []
    main_tex = Path(root) / "paper" / "main.tex"
    if main_tex.is_file():
        files.append(main_tex)
    blocks = Path(root) / BLOCKS_REL
    if blocks.is_dir():
        files.extend(sorted(blocks.glob("*.tex")))
    if not files:
        return []
    problems = []
    for p in files:
        quotes, parens = [], []
        for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            if not line.strip():
                continue
            if QUOTE_RE.search(line):
                quotes.append((n, line.strip()))
            for m in _PAREN_CONTENT_RE.finditer(line):
                if _paren_is_explanatory(m.group(1)):
                    parens.append((n, m.group(0)))
        if quotes:
            shown = "；".join(f"L{n} {t[:34]}" for n, t in quotes[:3])
            problems.append(
                f"{p.name}: {len(quotes)} 处**直角引号**（禁止使用「」『』）—— "
                f"要强调用粗体或标准弯引号，书名/文件题名用书名号。例：{shown}")
        if parens:
            shown = "；".join(f"L{n} {t}" for n, t in parens[:3])
            problems.append(
                f"{p.name}: {len(parens)} 处**解释型括号**（括号只放数字/误差、附录引用、"
                f"单位/缩写；解释/限定/对比/点名一律不要）—— 例：{shown}")
    return problems


# 必要条件与帕累托权衡（代价是/代价为）不按负面词判定；明确的不足叙述仍需核对摘要职责。
ABSTRACT_LIMIT_RE = re.compile(
    r"主要局限|局限是|局限在于|局限性|缺点|不足之处|不足是|不足在于|"
    r"样本量不足|数据量不足|数据不足|证据不足|未能完成|"
    r"负面结果|负结果|失败"
)
_ABSTRACT_ABSENCE_RE = re.compile(
    r"(?:无|没有|未(?:曾|发生|出现|观察到|发现)?|不(?:存在|曾))"
    r"(?:任何|一例|一次)?$")
_ABSTRACT_UNCERTAIN_RE = re.compile(
    r"(?:尚未|未(?:能|曾)?|没有|不能|无法|难以|不)"
    r"(?:充分|完全|明确)?(?:证明|证实|确认|验证|保证|说明|排除)|"
    r"并非|并不|不是|不代表|不意味着")


def _abstract_context(body: str, hit) -> tuple[str, str]:
    """提取命中所在分句的前后文，去掉不改变语义的格式宏。"""
    start = max(body.rfind(mark, 0, hit.start()) for mark in "。！？；;，,") + 1
    ends = [body.find(mark, hit.end()) for mark in "。！？；;，,"]
    end = min((pos for pos in ends if pos >= 0), default=len(body))
    parts = [re.sub(r"\\ResultValue\s*\{[^{}]*\}", "[RESULT]", part)
             for part in (body[start:hit.start()], body[hit.end():end])]
    return tuple(re.sub(r"\\[A-Za-z]+\*?|[{}\s]", "", part) for part in parts)


def _abstract_result_context(body: str, hit) -> bool:
    """识别已陈述的不存在断言或数值指标；外层不确定不能作为成功证据。"""
    prefix, suffix = _abstract_context(body, hit)
    if hit.group(0) == "失败" and re.match(
            r"(?:率|概率|次数|数量)(?:由|从|为|降至|降低至|低于|小于|不超过|达到|约为|控制在)"
            r"(?:[+-]?\d+(?:\.\d+)?|\[RESULT\])", suffix):
        return not _ABSTRACT_UNCERTAIN_RE.search(prefix + suffix)
    absence = _ABSTRACT_ABSENCE_RE.search(prefix)
    if absence is None:
        return False
    if _ABSTRACT_UNCERTAIN_RE.search(prefix[:absence.start()]):
        return False
    if (_ABSTRACT_UNCERTAIN_RE.search(suffix)
            or re.search(r"不(?:成立|属实|正确)", suffix)):
        return False
    return True


def _abstract_limit_problems(root):
    """定位摘要中的明确不足叙述，保留必要条件与真实的无失败结果。"""
    root = Path(root)
    # 先找 blocks/abstract.tex；它若只是模板占位（没有 \abstractcn），再回落 main.tex。
    # 只看"文件存在"会把旧稿里写在 main.tex 的摘要整段漏掉。
    path = text = m = None
    for cand in (root / "paper" / "blocks" / "abstract.tex",
                 root / "paper" / "main.tex"):
        if not cand.is_file():
            continue
        try:
            raw = cand.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        found = re.search(r"\\abstractcn\s*\{", raw)
        if found:
            path, text, m = cand, raw, found
            break
    if path is None:
        return []
    raw_body = _balanced(text, m.end())
    body = "\n".join(_strip_comment(line).ljust(len(line))
                     for line in raw_body.splitlines())
    found = []
    seen = set()
    for hit in ABSTRACT_LIMIT_RE.finditer(body):
        phrase = hit.group(0)
        if _abstract_result_context(body, hit):
            continue
        if phrase in seen:
            continue
        seen.add(phrase)
        line = (text[:m.end()].count("\n")
                + raw_body[:hit.start()].count("\n") + 1)
        found.append(f"「{phrase}」L{line}")
    if not found:
        return []
    return [f"{path.relative_to(root).as_posix()}: 摘要里出现局限/负面表述 "
            f"{'；'.join(found[:6])} —— 摘要只写方法、结果、结论；"
            f"笼统不足与内部流程问题移至第七节；影响主结果含义的条件须保留并核实，"
            f"不能将未证明的无失败写成已验证成功"]


# 正文不出现的内部流程/台账实现层话语（放行正常的 CSV/字段/代码溯源与求解器名）。
IMPLEMENTATION_WORDS = (
    "登记表", "只读", "存储底数", "transform_base",
    "变量名", "工作流", "pipeline", "台账", "结果契约", "自检证据", "脚本分工",
)


def _implementation_word_problems(root):
    """正文不写代码/实现层话语 —— 读者要的是列定义、存储形式、数据处理约定。"""
    root = Path(root)
    files = []
    d = root / PAPER_SECTIONS_REL
    if d.is_dir():
        files.extend(sorted(d.glob("*.tex")))
    blocks = root / BLOCKS_REL
    if blocks.is_dir():
        files.extend(sorted(blocks.glob("*.tex")))
    main_tex = root / "paper" / "main.tex"
    if main_tex.is_file():
        files.append(main_tex)
    problems = []
    for p in files:
        # A1 是支撑材料清单表；AI 说明按赛事要求写“代码调试”；参考文献条目
        # 可以原样保留题名里的“代码/脚本”。这些都不是正文行文。
        if p.name in {"A1_materials.tex", "materials_list.tex", "ai_statement.tex", "references.tex"}:
            continue
        hits, seen = [], set()
        for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            for word in IMPLEMENTATION_WORDS:
                if word in line and (n, word) not in seen:
                    seen.add((n, word))
                    hits.append((n, word, line.strip()))
        if hits:
            shown = "；".join(f"L{n} [{w}] {s[:42]}" for n, w, s in hits[:3])
            problems.append(
                f"{p.name}: 出现代码/实现层话语（{shown}）——正文改用"
                f"「列定义表/列定义、共用、存储形式、数据准备、支撑材料表」等读者语言；"
                f"不要把登记表/只读/存储底数/CSV/T0/字段/脚本/代码写进论文")
    return problems


# 建模阶段的内部流程/台账漏出词（放行正常的数学术语如“判据”“门槛”“有效位”“未舍入”）。
META_WORDS = (
    "软判据", "硬判据", "预注册", "预先声明", "同源", "主口径",
    "审计", "门禁", "回执", "关卡", "降级放行", "披露项",
    "复核记录", "脚本分工", "格式位",
    "创新台账", "未跑项", "不宣称创新", "结果契约", "负控制",
    "L0约定", "L0 约定", "由后续演示阶段产出", "未达要求",
)
# 项目交付/门禁/披露与题面元话术（放行正常的“数据缺失”“覆盖区间”“由问题X承载”“无需单独求解”）。
SCOPE_META_PATTERNS = (
    r"交付(?:窗口|范围|口径|件|要求|结果|物|包)",
    r"提交(?:件|包|清单)|验收(?:报告|清单)?|门禁|回执|审计|复核记录|登记表|manifest|spec|结果文件|随附程序|结果追溯|逐项复核|项目(?:侧|层|流程)|工作流|管线|pipeline|脚本分工",
    r"披露(?:性|项|对照|要求|说明)|接受并披露|豁免|waivers?",
    r"(?:题面|附件)(?:提供|给出|只给|仅给|未给|没有给出|未给出)",
)
# 题目本身的实体“门槛”（门框高度/入口门槛）不是项目话术，按题目语言保留。
_META_DOMAIN_ALLOW = {
    "门槛": ("门框", "门槛高度", "入口门槛"),
}


def _meta_word_problems(root):
    """正文不写建模阶段的软/硬判据、预注册等内部流程话语。"""
    root = Path(root)
    files = []
    d = root / PAPER_SECTIONS_REL
    if d.is_dir():
        files.extend(sorted(d.glob("*.tex")))
    blocks = root / BLOCKS_REL
    if blocks.is_dir():
        files.extend(sorted(blocks.glob("*.tex")))
    main_tex = root / "paper" / "main.tex"
    if main_tex.is_file():
        files.append(main_tex)
    problems = []
    for p in files:
        if p.name in {"A1_materials.tex", "materials_list.tex", "ai_statement.tex", "references.tex"}:
            continue
        hits = []
        for n, raw in enumerate(
                p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            matched = [w for w in META_WORDS if w in line]
            # 题目本身的实体门槛（门框高度/入口门槛）除外。
            matched = [w for w in matched
                       if not (w in _META_DOMAIN_ALLOW
                               and any(x in line for x in _META_DOMAIN_ALLOW[w]))]
            # `软判据` 命中时不要再报一遍子串 `判据`。
            matched = [w for w in matched
                       if not any(w != other and w in other for other in matched)]
            for pattern in SCOPE_META_PATTERNS:
                m = re.search(pattern, line)
                if m:
                    matched.append(m.group(0))
            matched = list(dict.fromkeys(matched))
            for word in matched:
                hits.append((n, word, line.strip()))
        if hits:
            # 每个不同的词至少露一条：只截前 3 条时，`软判据` 可能被同页的
            # 两个普通 `判据` 挤掉，写手就会漏改用户指的那一句。
            shown_hits, seen_words = [], set()
            for hit in hits:
                if hit[1] not in seen_words:
                    shown_hits.append(hit)
                    seen_words.add(hit[1])
            for hit in hits:
                if hit not in shown_hits and len(shown_hits) < 6:
                    shown_hits.append(hit)
            shown = "；".join(f"L{n} [{w}] {s[:42]}" for n, w, s in shown_hits[:6])
            problems.append(
                f"{p.name}: 出现内部流程/判据/交付/披露/题面覆盖话语（{shown}）——"
                f"项目/交付/披露话术直接删；数据只写建模输入与值，不写“题目给没给、覆盖到哪”；"
                f"判据/门槛改“参考线/判定条件”，或直接报结果")
    return problems


# 模型判据的“合规/套阈值”口语：来自建模报告内部话术（例如
# “作为描述性参照，不套绝对阈值判合规”）。正文应写“是否合格/是否达标/
# 是否满足约束/缺陷不恶化”，不要用“判合规/缺陷合规/不合规”。
# 只收窄到这些固定搭配，不误伤法律、监管语境里合法的“合规”单独用法。
JARGON_PHRASES = (
    (re.compile(r"判合规"), "判定是否合格"),
    (re.compile(r"缺陷合规"), "缺陷约束满足情况 / 缺陷不恶化"),
    (re.compile(r"不合规"), "不满足绝对阈值 / 已超阈"),
    (re.compile(r"检出限合规"), "检出限达标"),
    (re.compile(r"套[^。；，\n]{0,8}绝对阈值"), "按绝对阈值 / 以绝对阈值为标准"),
)


def _jargon_phrase_problems(root):
    """正文不写“判合规/缺陷合规/不合规/套绝对阈值”这类模型判据口语。"""
    root = Path(root)
    files = []
    d = root / PAPER_SECTIONS_REL
    if d.is_dir():
        files.extend(sorted(d.glob("*.tex")))
    blocks = root / BLOCKS_REL
    if blocks.is_dir():
        files.extend(sorted(blocks.glob("*.tex")))
    main_tex = root / "paper" / "main.tex"
    if main_tex.is_file():
        files.append(main_tex)
    # 附录 A 也是提交文本；它单独编译，但同样不该出现“判合规/缺陷合规”口语。
    app = root / "paper_appendix" / "sections"
    if app.is_dir():
        files.extend(sorted(app.glob("*.tex")))
    problems = []
    for p in files:
        if p.name in {"A1_materials.tex", "materials_list.tex", "ai_statement.tex", "references.tex"}:
            continue
        hits = []
        for n, raw in enumerate(
                p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            seen = set()
            for rx, repl in JARGON_PHRASES:
                m = rx.search(line)
                if m and m.group(0) not in seen:
                    seen.add(m.group(0))
                    hits.append((n, m.group(0), repl, line.strip()))
        if hits:
            shown = "；".join(
                f"L{n} [{phrase}]→{repl}（{s[:34]}）" for n, phrase, repl, s in hits[:6])
            problems.append(
                f"{p.name}: 出现模型判据口语（{shown}）——论文正文/附录不要写"
                f"“判合规/缺陷合规/不合规/套绝对阈值”；改成"
                f"“判定是否合格/是否达标/是否满足约束/缺陷不恶化/按绝对阈值”。")
    return problems


# 模板/内部表清单话术（允许正文正常溯源“附件 1（1.csv）”）。
ATTACHMENT_WORDS = (
    "空白模板", "已填写", "标准化评分表",
    "主表", "阈值表",
)
# 问题重述里另禁“哪份表有什么”的目录式写法。
ATTACHMENT_RESTATEMENT_WORDS = ("描述符表", "校准参考表")


def _attachment_word_problems(root):
    """正文不写附件/文件清单；问题重述里也不列“主表/描述符表/参考表”。"""
    root = Path(root)
    files = []
    d = root / PAPER_SECTIONS_REL
    if d.is_dir():
        files.extend(sorted(d.glob("*.tex")))
    blocks = root / BLOCKS_REL
    if blocks.is_dir():
        files.extend(sorted(blocks.glob("*.tex")))
    main_tex = root / "paper" / "main.tex"
    if main_tex.is_file():
        files.append(main_tex)
    problems = []
    for p in files:
        if p.name in {"A1_materials.tex", "materials_list.tex", "ai_statement.tex", "references.tex"}:
            continue
        words = list(ATTACHMENT_WORDS)
        if p.name == "1_restatement.tex":
            words += list(ATTACHMENT_RESTATEMENT_WORDS)
        hits = []
        for n, raw in enumerate(
                p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            for word in words:
                if word in line:
                    hits.append((n, word, line.strip()))
        if hits:
            # 每个不同的词至少露一条：1_restatement 里 `附件/主表` 在前面时，
            # `描述符表/校准参考表` 不能被截掉。
            shown_hits, seen_words = [], set()
            for hit in hits:
                if hit[1] not in seen_words:
                    shown_hits.append(hit)
                    seen_words.add(hit[1])
            for hit in hits:
                if hit not in shown_hits and len(shown_hits) < 8:
                    shown_hits.append(hit)
            shown = "；".join(f"L{n} [{w}] {s[:42]}" for n, w, s in shown_hits[:8])
            problems.append(
                f"{p.name}: 出现附件/文件清单话术（{shown}）——附件是给定的，"
                f"正文只写建模输入与它对模型的影响，不要写“哪个文件里有什么/"
                f"空白模板/已填写/标准化评分表”；问题重述里也不要列主表/描述符表/参考表")
    return problems


_TABLE_ENV_RE = re.compile(
    r"\\begin\{(table\*?|tableblock|longtable|tabularx|tabular)\}.*?"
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
    r"\d+\.\d+|\d+(?:\.\d+)?\s*(?:\\%|%|倍|个百分点)|\\ResultValue\s*\{")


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
    preamble = paper / "_base" / "preamble.tex"
    if preamble.is_file():
        source = re.sub(r"\\input\s*\{_base/preamble(?:\.tex)?\}",
                        lambda _: preamble.read_text(encoding="utf-8-sig"), source)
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


def _analysis_pieces(title, body):
    """一个小节里要**分别**计量哪几段，各段的上限是多少 —— 返回 `(名字, 正文, 上限)`。

    普通小节整段算一条，上限 3 行；`本文主要创新点` 与 `模型特点与关键处理` 里装的是
    多条，按「创新点X：」/「关键处理X：」逐条算 —— 否则三条各 4~5 行的条目合起来会被
    当成"这个小节超了"。逐条上限放宽到 5 行，理由见 `ANALYSIS_INNO_CHARS_FAIL` 注释。

    2.5 的两种命名（innovation / contribution）都走这一分支；实测写手会把贡献写成
    "朴素基线 → 本文处理 → 证据/差值"，一条就要 3~5 行，不能套普通小节的 3 行上限。
    """
    if "创新点" in title or "模型特点" in title:
        starts = list(ANALYSIS_ITEM_MARKER_RE.finditer(body))
        if starts:
            out = []
            for i, m in enumerate(starts):
                end = starts[i + 1].start() if i + 1 < len(starts) else len(body)
                out.append((f"{title} 第{_cn_num(i + 1)}条",
                            body[m.start():end], ANALYSIS_INNO_CHARS_FAIL))
            return out
    return [(title, body, ANALYSIS_SUB_CHARS_FAIL)]


def _is_analysis_item(name):
    """逐条计量的小节（名字以「第X条」结尾）；普通小节不套创新点的下限。"""
    return bool(_ANALYSIS_ITEM_NAME_RE.search(name))


def _analysis_detail(cuts):
    return "、".join(f"{t} {_prose_len(b)} 字" for t, b in cuts if _prose_len(b))


def _analysis_length_problems(root):
    """`2_analysis.tex` 的篇幅：**全节 ≤ 一页半**、**每个问题的分析 ≤ 3 行**。

    两个上限都按参考件量出来（见 `ANALYSIS_CHARS_PER_PAGE` 那段注释）。量不了页数就量
    字数，换算基准是 989 字/页、38 字/行。

    超了要报**分节明细**：只说"整节太长"，写手不知道该砍哪一段 —— 而超额的通常正是
    每一问的分析。
    """
    p = Path(root) / PAPER_SECTIONS_REL / ANALYSIS_FILE
    if not p.is_file():
        return []
    text = p.read_text(encoding="utf-8", errors="replace")
    cuts = _analysis_sections(text)
    problems = []

    n = _prose_len(text)
    if n > ANALYSIS_CHARS_FAIL:
        problems.append(
            f"{ANALYSIS_FILE}: 全节约 {n} 字 ≈ {n / ANALYSIS_CHARS_PER_PAGE:.2f} 页，"
            f"**超上限**（> {ANALYSIS_CHARS_FAIL} 字判超）。分节：{_analysis_detail(cuts)}")

    for title, body in cuts:
        for name, piece, limit in _analysis_pieces(title, body):
            k = _prose_len(piece)
            # 空占位符（模板里的 `\textbf{创新点一：}` 后面还没写字）不算"写太短" —— 那是没写。
            # 逐条计量的 contribution（关键处理）也要有下限；普通小节不套这条。
            if ("创新点" in name or _is_analysis_item(name)) and 0 < k < ANALYSIS_INNO_CHARS_MIN:
                problems.append(
                    f"{ANALYSIS_FILE}: {name} 约 {k} 字 ≈ {k / ANALYSIS_PER_LINE:.1f} 行，"
                    f"**不足 {ANALYSIS_INNO_MIN_LINES} 行**（< {ANALYSIS_INNO_CHARS_MIN} 字判短）。"
                    f"创新点只写一句撑不起这一节：写清「做了什么 + 带来什么实质改进」，"
                    f"并引一个关键数字当证据（参考件每条 4~5 行）。")
            elif k > limit:
                lines = limit // ANALYSIS_PER_LINE
                if "创新点" in name:
                    how = ("创新点写「做了什么 + 带来什么实质改进」，可以引一个关键数字当证据，"
                           "但别铺开做结果分析 —— 那是第五节与第六节的事。")
                else:
                    how = ("这一节只写「这一问要什么、难在哪、走什么路线」—— 数字、倍数、量级、"
                           "参数明细都是**结果**，归第五节求解与第六节检验，写在这里既超页又与后面重复。")
                problems.append(
                    f"{ANALYSIS_FILE}: {name} 约 {k} 字 ≈ {k / ANALYSIS_PER_LINE:.1f} 行，"
                    f"**超 {lines} 行上限**（> {limit} 字判超）。{how}")
    return problems


# 四种图命令的**实参表**（照 `skills/9Paper-writing/templates/_base/macros.tex` 抄，别猜）：
#   \paperfigure[宽]{文件}{图注}{标签}
#   \paperfigurepair {左图}{左题}{左标签}{右图}{右题}{右标签}          ← 各占半栏
#   \paperfigurestack{上图}{上题}{上标签}{下图}{下题}{下标签}          ← 上下排，各自编号
#   \paperfigurepairw{左宽}{左图}{左题}{左标签}{右宽}{右图}{右题}{右标签}
# 后三种都要认：只认 `\paperfigure` 的话，写在 pair/stack 里的图注
#   **完全绕开图题检查** —— 而"图题只能是短名词短语/不许报读数"这套规矩对每条图注都成立，
#   绕过去等于白加。双图的每一半各有自己的图注，
#   所以这里**摊平成"子图"**，`_caption_problems` 一行都不用改就覆盖到了。
_FIG_MACROS = {
    "paperfigure": (("file",), ("caption",), ("label",)),
    "paperfigurehere": (("file",), ("caption",), ("label",)),
    "paperfigurepair": (("file",), ("caption",), ("label",),
                        ("file",), ("caption",), ("label",)),
    "paperfigurestack": (("file",), ("caption",), ("label",),
                         ("file",), ("caption",), ("label",)),
    "paperfigurepairw": (("width",), ("file",), ("caption",), ("label",),
                         ("width",), ("file",), ("caption",), ("label",)),
}
# 双图半边的**实际**宽度（宏自己写死的）：pair 是 0.49\linewidth，stack 是 0.85\textwidth。
# 记准它是为了让「图 1 必须整栏」那条判据在双图里也说实话（pairw 由实参给，不在这里）。
_GROUP_WIDTH = {"paperfigurepair": r"0.49\textwidth", "paperfigurestack": r"0.85\textwidth"}
_FIG_RE = re.compile(r"\\(paperfigurepairw|paperfigurestack|paperfigurepair|paperfigurehere|paperfigure)"
                     r"\s*(\[[^\]]*\])?\s*\{")
ROADMAP_ID = "fig_roadmap"
ROADMAP_HOME = "1_restatement.tex"
ROADMAP_HOMES = {"1_restatement.tex", "2_analysis.tex"}
FULL_WIDTH = r"\textwidth"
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
    out = []
    for m in _FIG_RE.finditer(text):
        macro = m.group(1)
        i = m.end() - 1                                # 正则把 `{` 也吃进去了，回退一格
        width = (m.group(2) or "").strip("[]").strip() or FULL_WIDTH
        vals = []
        for (name,) in _FIG_MACROS[macro]:
            if i >= len(text) or text[i] != "{":
                vals = []
                break
            g = _balanced(text, i + 1)
            vals.append((name, g.strip()))
            i += len(g) + 2
        if not vals:
            continue                                   # 参数没读全（写坏了）⇒ 当作没这张图
        cur = {"width": _GROUP_WIDTH.get(macro, width)}
        for name, v in vals:
            cur[name] = v
            if name == "label":                        # 「图注 + 标签」= 一张子图收尾
                out.append({**cur, "start": m.start(), "end": i, "macro": macro,
                            "group": None if macro in ("paperfigure", "paperfigurehere") else macro})
                cur = {"width": _GROUP_WIDTH.get(macro, width)}
    return out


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


def _roadmap_placement_problems(root):
    """图 1（`fig_roadmap`）必须**正好一次**，放在 `1_restatement.tex`、**整栏**。

    大流程图（图1：分析流程图）该放在问题重述之后、问题分析之前，
    且全文只需要那一个。两种放错：① 整张漏掉；② 塞进 `2_analysis.tex`
    并缩到 `0.7\\textwidth` —— 954×1297 的竖版大图缩到七成栏宽，节点字直接糊掉。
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
        return [f"图 1 缺失：正文里没有 `\\paperfigure{{...}}{{{ROADMAP_ID}}}...` ——"
                f" 分析流程图是全文唯一的大图，必须排在**问题重述之后、问题分析之前**"
                f"（即 `{ROADMAP_HOME}` 末尾），栏宽 ≥ `[{ROADMAP_MIN_WIDTH:.2f}{FULL_WIDTH}]`"
                f"（参考件写的就是 `[0.85{FULL_WIDTH}]`）"]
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
    """「篇幅上限：一页；条数 3–6 条（通常 3–5 条），**每条简明扼要**」—— 条数与长度都能机械核。"""
    p = Path(root) / PAPER_SECTIONS_REL / ASSUMPTIONS_FILE
    if not p.is_file():
        return []
    its = items_of(p)
    problems = []
    if its and not (ASSUMPTION_MIN <= len(its) <= ASSUMPTION_MAX):
        problems.append(f"{ASSUMPTIONS_FILE}: 假设 {len(its)} 条，骨架要求 "
                        f"{ASSUMPTION_MIN}–{ASSUMPTION_MAX} 条"
                        f"（模型假设 3–6 条；篇幅上限一页）")
    # 标题下必须先写自然引入语再出列表（不强制逐字照抄同一句）。
    body = "\n".join(_strip_comment(l) for l in
                     p.read_text(encoding="utf-8", errors="replace").splitlines())
    if its:
        pre_list = re.split(r"\\begin\{(?:enumerate|itemize)\}", body, maxsplit=1)[0]
        pre_list = re.sub(r"\\section\*?\{[^{}]*\}", "", pre_list)
        intro_lines = [l for l in pre_list.splitlines() if len(_prose_chars(l)) >= 6]
        if not intro_lines:
            problems.append(f"{ASSUMPTIONS_FILE}: 缺标题下的引入语 —— 列表前要先写一句顶格引入语"
                            f"（如「为便于模型建立与求解，本文作如下合理假设：」）")
        elif not any(l.lstrip().startswith("\\noindent") for l in intro_lines):
            problems.append(f"{ASSUMPTIONS_FILE}: 引入语没有顶格 —— 该行要以 `\\noindent` 开头"
                            f"（这句左边不空格）")
    # 条目编号用「假设一：/假设二：…」、**不要项目符号**（不要「• 假设 1」这种）。
    if its:
        if "\\begin{itemize}" in body:
            problems.append(f"{ASSUMPTIONS_FILE}: 用了 `itemize`（圆点列表）—— "
                            f"假设条目用 `enumerate` + `[label=\\textbf{{假设\\chinese{{enumi}}：}}]`（不要 •）")
        elif not re.search(r"\\begin\{enumerate\}\[[^\]]*假设", body):
            problems.append(f"{ASSUMPTIONS_FILE}: 条目编号不是「假设一：/假设二：…」—— "
                            f"enumerate 要写 `[label=\\textbf{{假设\\chinese{{enumi}}：}}]`"
                            f"（中文数字、**标签与冒号加粗**，照「优点一：」的写法）")
        elif "\\textbf{假设" not in body:
            problems.append(f"{ASSUMPTIONS_FILE}: 「假设N：」这个标签没有加粗 —— "
                            f"要写 `\\textbf{{假设\\chinese{{enumi}}：}}`（照「优点一：」）")
    for n, item_body in enumerate(its, 1):
        words = _prose_len(item_body)
        if words > ASSUMPTION_CHARS_FAIL:
            problems.append(f"{ASSUMPTIONS_FILE}: 假设{n} 正文约 {words} 字 —— 骨架要求"
                            f"「每条不长」（> {ASSUMPTION_CHARS_FAIL} 字判超）。"
                            f"建议每条 40–80 字：只写「假设什么 + 依据/放宽影响」，"
                            f"展开的敏感性数字与量级论证移到检验与讨论节。")
    return problems


_BIBITEM_RE = re.compile(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}")
_CITE_CMD_RE = re.compile(r"\\cite[a-zA-Z]*(?:\[[^\]]*\])*\{([^}]+)\}")
_PLACEHOLDER_BIB_KEYS = {"ref1", "ref2", "ref3", "book", "journal", "online"}
_PLACEHOLDER_BIB_MARKERS = ("Author", "作者", "Title", "题名", "Book title", "Paper title", "Resource title")
_AI_TOOL_BIB_RE = re.compile(r"chatgpt|deepseek|claude|openai|gemini", re.I)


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
    for sub in ("paper/sections", "paper/blocks", "paper_appendix/sections"):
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
        if len(real_bibs) == 1 and _AI_TOOL_BIB_RE.search(real_bibs[0]):
            uncited = []
        else:
            uncited = [k for k in real_bibs if k not in cited_keys]
        if uncited:
            problems.append(
                f"references.tex: 参考文献条目在正文从未被 \\cite 引用（{', '.join(uncited[:5])}）—— "
                f"请删去未引条目或在正文对应位置引用")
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
    p = Path(root) / PAPER_SECTIONS_REL / ANALYSIS_FILE
    if not p.is_file():
        return []
    text = p.read_text(encoding="utf-8", errors="replace")
    n = _prose_len(text)
    if ANALYSIS_CHARS_WARN < n <= ANALYSIS_CHARS_FAIL:
        cuts = _analysis_sections(text)
        return [
            f"{ANALYSIS_FILE}: 全节约 {n} 字 ≈ {n / ANALYSIS_CHARS_PER_PAGE:.2f} 页，偏长"
            f"（> {ANALYSIS_CHARS_WARN} 字提醒；> {ANALYSIS_CHARS_FAIL} 判超）。"
            f"分节：{_analysis_detail(cuts)}"
        ]
    return []


def _assumption_warnings(root):
    p = Path(root) / PAPER_SECTIONS_REL / ASSUMPTIONS_FILE
    if not p.is_file():
        return []
    warnings = []
    for n, item_body in enumerate(items_of(p), 1):
        words = _prose_len(item_body)
        if ASSUMPTION_CHARS_WARN < words <= ASSUMPTION_CHARS_FAIL:
            warnings.append(
                f"{ASSUMPTIONS_FILE}: 假设{n} 正文约 {words} 字，偏长"
                f"（> {ASSUMPTION_CHARS_WARN} 字提醒；> {ASSUMPTION_CHARS_FAIL} 判超）"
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


def _symbol_unit_warnings(root):
    """高精度符号单位漂移提醒：检测符号表声明 s/h 与正文赋值单位全篇相反（非阻塞）。"""
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    sym_files = [p for p in sorted(d.glob("*.tex")) if SYMBOLS_FILE_RE.match(p.name)]
    if not sym_files:
        return []
    declared_time_units = {}
    for sf in sym_files:
        text = "\n".join(_strip_comment(l) for l in
                         sf.read_text(encoding="utf-8", errors="replace").splitlines())
        for _, body, _, _ in _table_blocks(text):
            for cells in _table_rows(body)[1:]:
                if len(cells) != 3:
                    continue
                unit = _cell_text(cells[2]).strip()
                if unit not in {"s", "h"}:
                    continue
                sym_parts = [s.strip().strip("$").strip() for s in re.split(r"[,，、;；]+", cells[0])]
                if len(sym_parts) != 1 or not sym_parts[0]:
                    continue
                sym = sym_parts[0]
                if len(sym) >= 2:
                    declared_time_units[sym] = unit
    if not declared_time_units:
        return []

    body_texts = []
    for p in sorted(d.glob("*.tex")):
        if SYMBOLS_FILE_RE.match(p.name):
            continue
        body_texts.append("\n".join(_strip_comment(l) for l in
                                    p.read_text(encoding="utf-8", errors="replace").splitlines()))
    combined = "\n".join(body_texts)
    if not combined:
        return []

    warnings = []
    for sym, tab_unit in declared_time_units.items():
        pat = re.compile(
            re.escape(sym)
            + r"\s*(?:=|\\approx|\\le|\\ge|<|>)\s*[0-9]+(?:\.[0-9]+)?\s*(?:\\,|\\;|\\\s|~|\s)*"
            + r"(?:\\mathrm\{)?\s*(h|s)\s*\}?(?![A-Za-z])"
        )
        found_units = [m.group(1) for m in pat.finditer(combined)]
        if not found_units:
            continue
        other = "h" if tab_unit == "s" else "s"
        if other in found_units and tab_unit not in found_units:
            warnings.append(
                f"符号单位漂移提醒：`{sym}` 在符号表单位为 `{tab_unit}`，但正文出现带 `{other}` 单位的赋值 —— 请核对是否统一"
            )
    return warnings


def skeleton_warnings(root, stage="format"):
    """返回非阻塞写作提醒列表（不影响 status/退出码）。"""
    root = Path(root).resolve()
    structure, _ = _load_structure(root)
    enabled = structure.get("content_checks") if isinstance(structure, dict) else None
    warnings = []
    if enabled is None or "analysis_length" in enabled:
        warnings.extend(_analysis_length_warnings(root))
    if enabled is None or "assumptions" in enabled:
        warnings.extend(_assumption_warnings(root))
    if enabled is None or "symbols" in enabled:
        warnings.extend(_symbol_unit_warnings(root))
    warnings.extend(_prose_rhythm_warnings(root))
    return warnings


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
    "roadmap_placement": _single(_roadmap_placement_problems),
    "figure_plan": _figure_plan_problems,
    "figure_pairing": _single(_figure_pairing_problems),
    "caption": _single(_caption_problems),
    "citation_closure": _single(_citation_closure_problems),
    "math_exposition": _single(_math_exposition_problems),
}


def report(root, stage="format"):
    """Expose checker findings and execution coverage in the existing JSON report."""
    with check_coverage.capture() as rows:
        problems = skeleton_issues(root, stage=stage)
        warnings = skeleton_warnings(root, stage=stage)
        if ("figure_plan", "figure_plan") not in rows:
            required = (Path(root) / "reports/FIGURE_PLAN.md").is_file()
            check_coverage.record(check_coverage.row("figure_plan", "figure_plan",
                                  "UNVERIFIED" if required else "NOT_APPLICABLE",
                                  "not_executed_due_structure" if required else "not_declared",
                                  required=required))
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
        print("\n修法：模板 `sections/*.tex` 里的 `\\subsection{}`/`\\subsubsection{}` "
              "**是给定的骨架** ——\n"
              "  只能往它们里面填正文，不得增、删、改名、换顺序；那些「四问共用…」之类的"
              "自有结构，\n"
              "  并进骨架已有的小节里（例如每问的「模型准备/模型建立」），而不是另开一节。\n"
              "  符号表照模板 `4_symbols.tex` 的**三列**（符号 / 含义 / 单位或类型）排，"
              "单位/类型单独成列，不塞进含义的括号。\n"
              "  列结构与行数完全相同的两张表（如两张同构表）并排放进同一个 "
              "`table`\n"
              "  （两个 `papertablehalf` 环境 + `\\hfill`），别各占一个浮动体。")
    else:
        print(f"骨架对账：{result['status']}：{root}")
        if warnings:
            print(f"提醒（{len(warnings)} 条，不阻塞）：")
            for w in warnings:
                print(f"  - {w}")
    # 配置类失败（找不到模板/正文目录）与内容类失败分开：前者该去修路径，后者该去改论文
    missing = any("找不到模板骨架" in p or "找不到正文小节目录" in p
                  or p.startswith("结构配置错误") for p in problems)
    return 0 if result["status"] == "PASS" else (2 if missing or result["status"] == "UNVERIFIED" else 1)


if __name__ == "__main__":
    raise SystemExit(main())
