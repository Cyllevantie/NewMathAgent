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

import json
import re
from pathlib import Path

# Unified citation regex: supports \cite, \citep, \citet, \citeauthor, \citeyear, \citealp etc.,
# with ANY number of optional [..] arguments (natbib \citep[see][p.~3]{key}).
CITE_CMD_RE = re.compile(r"\\cite[a-zA-Z]*(?:\s*\[[^\]]*\])*\s*\{([^}]+)\}")
CITE_STRIP_RE = re.compile(
    r"\\(?:cite[a-zA-Z]*|ref|eqref|autoref|cref|Cref|label)(?:\s*\[[^\]]*\])*\s*\{[^{}]*\}"
)

# Environment identifiers recognized as tables or math/non-prose blocks by prose/masking checks.
TABLE_ENV_NAMES = (
    "table", "table*", "tableblock", "longtable", "tabularx", "tabular",
    "tblr", "longtblr", "talltblr", "threeparttable",
)
_TABLE_OPEN_BODY = "|".join(TABLE_ENV_NAMES)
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
    r"|\\begin\{(?:table|table\*?|tableblock|longtable|tabular|tabularx|tblr|figure)\}"
)

# Environments/aliases that produce an `empheq` box internally (for equation-end punctuation).
EMPH_EQ_ENVS = ("empheq", "corebox")


def _strip_comments(tex: str) -> str:
    out = []
    for line in tex.splitlines():
        out.append(re.sub(r"(?<!\\)%.*$", "", line))
    return "\n".join(out)


def _read_selected_ids(work_root: Path) -> list[str] | None:
    """Read selected package ids from work_dir/config or <root>/work/config; None if absent."""
    for cfg in (
        work_root / "config" / "latex_packages.json",
        work_root / "work" / "config" / "latex_packages.json",
    ):
        if cfg.is_file():
            try:
                data = json.loads(cfg.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                return None
            if isinstance(data, dict):
                vals = data.get("selected")
                return [str(v) for v in vals] if isinstance(vals, list) else []
            return []
    # Legacy fall back to project.json only if explicitly present in work root
    pj = work_root / "project.json"
    if pj.is_file():
        try:
            data = json.loads(pj.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict) and isinstance(data.get("latex_packages"), list):
                return [str(v) for v in data["latex_packages"]]
        except (OSError, ValueError):
            pass
    return None


# Each rule: rule_id -> (package id required in selected, message hint).
# Environment names inside \begin{...} or commands in sections.
_ENV_REQUIREMENTS = (
    ("empheq", "empheq", "核心模型框环境 empheq（或 \\corebox）"),
    ("tblr", "tabularray", "tabularray 的 tblr 表格环境"),
    ("longtblr", "tabularray", "tabularray 的 longtblr 长表环境"),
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
    ("dcases", "mathtools", "dcases 环境（依赖 mathtools）"),
    ("bm", "bm", r"\bm 粗体命令（需勾选 bm 才会定义）"),
    ("rowcolor", "colortbl", r"\rowcolor（colortbl 专属）"),
)


def package_usage_problems(root) -> list[str]:
    """Fail on package-specific environments/commands used in body without the matching option enabled."""
    work_root = Path(root)
    selected_list = _read_selected_ids(work_root)
    if selected_list is None:
        return []
    selected = set(selected_list)
    # cross-known conditions that imply availability even if a minimal flag subset is in config
    if "mathtools" in selected or "empheq" in selected:
        pass
    sec_dir = work_root / "paper" / "sections"
    if not sec_dir.is_dir():
        sec_dir = work_root / "sections"
    files = sorted(sec_dir.glob("*.tex")) if sec_dir.is_dir() else []
    problems: list[str] = []
    reported: set[str] = set()

    for path in files:
        text = _strip_comments(path.read_text(encoding="utf-8", errors="replace"))
        for env, req_id, label in _ENV_REQUIREMENTS:
            if env == "algorithm":
                # avoid false-positives on algorithmic floats only: `algorithm` env specifically
                pattern = r"\\begin\{algorithm\*?\}"
                found = re.search(pattern, text)
            elif env == "dcases":
                continue
            else:
                found = re.search(r"\\begin\{" + re.escape(env) + r"\*?\}", text)
            if found and req_id not in selected:
                key = f"{req_id}:{label}"
                if key not in reported:
                    reported.add(key)
                    problems.append(
                        f"{path.name}: 使用了 {label}，但本工作区未勾选宏包 `{req_id}`，编译会报 Undefined control sequence。"
                        f"请改用基础 LaTeX 写法（或在排版授权下开启 `{req_id}` 后重写对应段落）"
                    )
        for cmd, req_id, label in _CMD_REQUIREMENTS:
            if cmd == "dcases":
                found = re.search(r"\\begin\{dcases\*?\}", text)
            else:
                found = re.search(r"\\" + re.escape(cmd) + r"(?![a-zA-Z])", text)
            if found and req_id not in selected:
                key = f"{req_id}:{label}"
                if key not in reported:
                    reported.add(key)
                    problems.append(
                        f"{path.name}: 使用了 {label}，但本工作区未勾选 `{req_id}`。"
                        f"请改用基础 LaTeX 写法或仅在对应宏包开启时使用"
                    )
        if "natbib" not in selected:
            m = re.search(r"\\(citep|citet|citeauthor|citeyear|citealp|citealt)(?![a-zA-Z])", text)
            if m and "natbib" not in reported_keys_guard(reported):
                reported.add("natbib")
                problems.append(
                    f"{path.name}: 使用了 \\{m.group(1)}（natbib 专属命令），但本工作区未勾选 natbib；"
                    r"请统一改写为 \cite{键名}（勾选 natbib 后亦支持 \citep/\citet）"
                )
        # setspace in Chinese templates must never be overridden inside body
        if "setspace" in selected:
            m_ss = re.search(r"\\setstretch\s*\{|\\doublespacing\b|\\onehalfspacing\b", text)
            if m_ss and "setstretch_override" not in reported:
                reported.add("setstretch_override")
                problems.append(
                    f"{path.name}: 正文出现 \\setstretch/\\doublespacing 改动行距；"
                    "行距由模板导言区统一管理（手动改行距会破坏行距一致性、摘要一页与页数约束），请删除该命令"
                )
    return problems


def reported_keys_guard(reported: set[str]) -> set[str]:
    return reported


def package_usage_warnings(root) -> list[str]:
    """Non-blocking quota advisories: keep emphasis boxes, model boxes and data bars purposeful."""
    work_root = Path(root)
    selected_list = _read_selected_ids(work_root)
    if selected_list is None:
        return []
    sec_dir = work_root / "paper" / "sections"
    if not sec_dir.is_dir():
        sec_dir = work_root / "sections"
    files = sorted(sec_dir.glob("*.tex")) if sec_dir.is_dir() else []
    all_text = "\n".join(_strip_comments(p.read_text(encoding="utf-8", errors="replace")) for p in files)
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
    if count(r"\\begin\{sidewaystable\}") > 1:
        warnings.append("sidewaystable 横排表超过 1 处；建议优先用 makecell 缩短表头改为纵向三线表")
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
