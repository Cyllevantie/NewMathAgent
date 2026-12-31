"""Static checks and LaTeX environment patterns for optional-package integration.

Why this module exists:
- Before these checks, writing an unselected macro (e.g. ``\\qty`` without ``siunitx`` or
  ``\\KwIn`` without ``algorithm2e``) only failed minutes later inside XeLaTeX with an
  ``Undefined control sequence`` cascade. Here the paper is checked against
  ``work/config/latex_packages.json`` so repair tickets get an exact, actionable diagnosis.
- Package environments such as ``tblr`` (tabularray) and ``empheq`` boxes previously slipped past
  table/non-prose/citation regexes in ``check_skeleton`` and ``prose_lint`` (false positives or
  false negatives). Shared regex helpers below keep every gate's view of LaTeX consistent.

Scope rule: ``package_usage_problems`` returns ``[]`` whenever no package config exists
(legacy workspaces / ad-hoc fixtures), preserving historical behavior.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from lib.latex_packages import normalize_latex_packages, read_latex_package_selection
from lib.validators.skeleton_tex import _strip_comment

# Unified citation regex: supports \cite, \citep, \citet, \citeauthor, \citeyear, \citealp etc.,
# with ANY number of optional [..] arguments (natbib \citep[see][p.~3]{key}).
CITE_CMD_RE = re.compile(r"\\cite[a-zA-Z]*(?:\s*\[[^\]]*\])*\s*\{([^}]+)\}")
CITE_STRIP_RE = re.compile(
    r"\\(?:cite[a-zA-Z]*|ref|eqref|autoref|cref|Cref|label)(?:\s*\[[^\]]*\])*\s*\{[^{}]*\}"
)

# Environment identifiers recognized as tables or math/non-prose blocks by prose/masking checks.
TABLE_ENV_NAMES = (
    "table", "table*", "tableblock", "longtable", "tabularx", "tabular",
    "tblr", "longtblr", "talltblr", "threeparttable", "sidewaystable", "sidewaystable*",
)
_TABLE_OPEN_BODY = "|".join(map(re.escape, TABLE_ENV_NAMES))
TABLE_OR_MATH_ENV_RE = re.compile(
    r"\\begin\{(" + _TABLE_OPEN_BODY + r"|figure\*?|equation\*?|align\*?|gather\*?|"
    r"multline\*?|flalign\*?|eqnarray\*?|empheq\*?|modelconstraints|verbatim\*?|lstlisting|"
    r"algorithm\*?|algorithm2e\*?)\}(?:\s*\[[^\]]*\])*[\s\S]*?\\end\{\1\}",
    re.S,
)

# Regex for detecting presence of tables/figures inside a subsection (used for non-empty checks).
TABLE_FIG_PRESENCE_RE = re.compile(
    r"\\(?:threelinetable|notedtable|paperfigure|paperfigurehere|appfigure|paperfigurepair|"
    r"paperfigurestack|paperfigurepairw|includegraphics)\b"
    r"|\\begin\{(?:" + _TABLE_OPEN_BODY + r"|figure\*?|sidewaysfigure\*?)\}"
)

# Environments/aliases that produce an `empheq` box internally (for equation-end punctuation).
EMPH_EQ_ENVS = ("empheq", "corebox")


_LITERALS = re.compile(
    r"\\begin\{(verbatim\*?|lstlisting)\}[\s\S]*?\\end\{\1\}|\\verb\*?([^ \t\r\n]).*?\2"
)
_ENV_RE = re.compile(r"(?<!\\)\\begin\s*\{\s*([a-zA-Z]+\*?)\s*\}")
_CMD_RE = re.compile(r"\\(\\|[a-zA-Z]+|[^a-zA-Z])")


def _clean_source(text: str) -> str:
    return "\n".join(_strip_comment(line) for line in _LITERALS.sub("", text).splitlines())


def _package_sources(root: Path):
    paper = root / "paper" if (root / "paper").is_dir() else root
    for directory in ("sections", "blocks"):
        for path in sorted((paper / directory).rglob("*.tex")):
            yield path.relative_to(paper).as_posix(), _clean_source(path.read_text(encoding="utf-8", errors="replace"))
    for name in ("main.tex", "references.tex"):
        path = paper / name
        if path.is_file():
            text = _clean_source(path.read_text(encoding="utf-8", errors="replace"))
            if name == "main.tex":
                _, marker, text = text.partition(r"\begin{document}")
                if not marker:
                    continue
            yield name, text


# Each rule: rule_id -> (package id required in selected, message hint).
# Environment names inside \begin{...} or commands in sections.
_ENV_REQUIREMENTS = (
    ("empheq", "empheq", "核心模型框环境 empheq（或 \\corebox）"),
    ("tblr", "tabularray", "tabularray 的 tblr 表格环境"),
    ("longtblr", "tabularray", "tabularray 的 longtblr 长表环境"),
    ("talltblr", "tabularray", "tabularray 的 talltblr 表注环境"),
    ("dcases", "mathtools", "dcases 分段公式环境"),
    ("rcases", "mathtools", "rcases 右侧大括号环境"),
    ("threeparttable", "threeparttable", "threeparttable 表注环境"),
    ("keyfinding", "tcolorbox", "tcolorbox 的 keyfinding 强调框"),
    ("limitation", "tcolorbox", "tcolorbox 的 limitation 强调框"),
    ("reproducibility", "tcolorbox", "tcolorbox 的 reproducibility 强调框"),
    ("algorithm", "algorithm2e", "algorithm2e 的 algorithm 伪代码环境（当前模板 algorithm 环境由 algorithm2e 提供）"),
    ("sidewaystable", "rotating", "rotating 的 sidewaystable 横排宽表环境"),
    ("sidewaysfigure", "rotating", "rotating 的 sidewaysfigure 横排图环境"),
    ("adjustbox", "adjustbox", "adjustbox 自适应缩放环境"),
)

_CMD_REQUIREMENTS = (
    ("corebox", "empheq", r"\corebox 封装宏（依赖 empheq）"),
    ("notedtable", "threeparttable", r"\notedtable 封装宏（依赖 threeparttable）"),
    ("scorebar", "gradbars", r"\scorebar 封装宏（依赖 gradbars）"),
    ("KwIn", "algorithm2e", r"\KwIn（algorithm2e 专属）"),
    ("KwOut", "algorithm2e", r"\KwOut（algorithm2e 专属）"),
    ("qty", "siunitx", r"\qty（siunitx 专属）"),
    ("SI", "siunitx", r"\SI（siunitx 专属）"),
    ("makecell", "makecell", r"\makecell（makecell 专属）"),
    ("multirow", "multirow", r"\multirow（multirow 专属）"),
    ("diagbox", "diagbox", r"\diagbox（diagbox 专属）"),
    ("cancel", "cancel", r"\cancel（cancel 专属）"),
    ("ce", "mhchem", r"\ce（mhchem 专属）"),
    ("bm", "bm", r"\bm 粗体命令"),
    ("symbf", "unicode-math", r"\symbf Unicode 数学粗体命令"),
    ("num", "siunitx", r"\num 数字格式命令"),
    ("unit", "siunitx", r"\unit 单位命令"),
    ("bcancel", "cancel", r"\bcancel 约去项命令"),
    ("gradbar", "gradbars", r"\gradbar 表内数据条命令"),
    ("adjustbox", "adjustbox", r"\adjustbox 自适应盒命令"),
    ("cellcolor", "colortbl", r"\cellcolor 单元格底色命令"),
    ("citep", "natbib", r"\citep 括号引用命令"),
    ("citet", "natbib", r"\citet 作者叙述命令"),
    ("citeauthor", "natbib", r"\citeauthor 引文作者命令"),
    ("citeyear", "natbib", r"\citeyear 引文年份命令"),
    ("citealp", "natbib", r"\citealp 引文命令"),
    ("citealt", "natbib", r"\citealt 引文命令"),
    ("rowcolor", "colortbl", r"\rowcolor（colortbl 专属）"),
)


def _usage_in_source(text: str) -> dict[str, str]:
    commands = {match[1] for match in _CMD_RE.finditer(text)}
    environments = {match[1].rstrip("*") for match in _ENV_RE.finditer(text)}
    found = {package: label for name, package, label in _ENV_REQUIREMENTS if name in environments}
    for name, package, label in _CMD_REQUIREMENTS:
        if name in commands:
            found.setdefault(package, label)
    return found


def latex_packages_used_in_paper(work_dir: Path) -> dict[str, list[str]]:
    """Report written package features and the source files where they appear."""
    used: dict[str, list[str]] = {}
    for path, text in _package_sources(work_dir):
        for package in _usage_in_source(text):
            used.setdefault(package, []).append(path)
    return used


def _selection_for_work_dir(root: Path) -> list[str] | None:
    work_dir = root / "work" if (root / "work" / "paper").is_dir() else root
    project_json = root / ".workspace" / "project.json"
    if not project_json.is_file():
        project_json = work_dir.parent / ".workspace" / "project.json"
    if not project_json.is_file():
        project_json = root / "project.json"
    return read_latex_package_selection(work_dir, project_json)


def package_usage_problems(root, *, selected: Iterable[str] | None = None) -> list[str]:
    """Report written features outside the current optional package selection."""
    root = Path(root)
    chosen = _selection_for_work_dir(root) if selected is None else normalize_latex_packages(list(selected))
    if chosen is None:
        return []
    work_dir = root / "work" if (root / "work" / "paper").is_dir() else root
    problems: list[str] = []
    for path, text in _package_sources(work_dir):
        for package, label in _usage_in_source(text).items():
            if package not in chosen:
                problems.append(
                    f"{path}: 使用了 {label}，但本工作区未勾选 {package}。请开启该宏包，或改为模板基础写法。"
                )
        if "setspace" in chosen and re.search(r"\\setstretch\s*\{|\\(?:double|onehalf)spacing\b", text):
            problems.append(f"{path}: 正文使用了局部行距命令。行距由模板导言区统一管理，请删除正文中的设置。")
    return problems


def package_usage_warnings(root) -> list[str]:
    """Non-blocking quota advisories: keep emphasis boxes, model boxes and data bars purposeful."""
    work_root = Path(root)
    if _selection_for_work_dir(work_root) is None:
        return []
    source_root = work_root / "work" if (work_root / "work" / "paper").is_dir() else work_root
    all_text = "\n".join(text for _, text in _package_sources(source_root))
    warnings: list[str] = []

    def count(pattern: str) -> int:
        return len(re.findall(pattern, all_text))

    n_core = count(r"\\corebox(?![a-zA-Z])") + count(r"\\begin\{empheq\*?\}")
    if n_core > 4:
        warnings.append(f"核心模型框 empheq/corebox 共 {n_core} 个（建议全篇 ≤4 个、每问 ≤1 个）；普通推导请用普通 equation/align")
    n_tcb = count(r"\\begin\{(?:keyfinding|limitation|reproducibility)\}")
    if n_tcb > 4:
        warnings.append(f"强调框 keyfinding/limitation/reproducibility 共 {n_tcb} 个（建议全篇合计 ≤4 个，只框结论/边界/复现要点）")
    n_alg = count(r"\\begin\{algorithm\*?\}")
    if n_alg > 5:
        warnings.append(f"伪代码环境 algorithm 共 {n_alg} 个（建议全篇 ≤3 个，避免把论文写成代码说明书）")
    if count(r"\\begin\{sideways(?:table|figure)\*?\}") > 1:
        warnings.append("横排图表超过 1 处。可先精简表头与次要列，再决定哪些确实需要横排。")
    return warnings


def extract_empheq_bodies(text: str) -> list[tuple[int, str, int]]:
    """Yield `(start_pos, inner_formula, end_pos)` from empheq envs and `\\corebox{...}` calls."""
    results: list[tuple[int, str, int]] = []
    for m in re.finditer(r"\\begin\{empheq\*?\}(?:\[[^\]]*\])*\{(?:align|gather|equation)\*?\}", text):
        end_m = re.search(r"\\end\{empheq\*?\}", text[m.end():])
        if end_m:
            e = m.end() + end_m.end()
            results.append((m.start(), text[m.end():m.end() + end_m.start()], e))
    for m in re.finditer(r"\\corebox\s*\{", text):
        start = m.end()
        depth, i = 1, start
        while i < len(text) and depth > 0:
            ch = text[i]
            if ch == "{" and (i == 0 or text[i - 1] != "\\"):
                depth += 1
            elif ch == "}" and (i == 0 or text[i - 1] != "\\"):
                depth -= 1
            i += 1
        if depth == 0:
            results.append((m.start(), text[start:i - 1], i))
    return results
