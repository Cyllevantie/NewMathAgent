# -*- coding: utf-8 -*-
"""按统一模板生成独立 AI 工具使用说明 PDF（CUMCM 中文 / APMCM 英文）。

输入：`reports/AI_TOOL_USAGE.json`（可选配合 `config/AI_USAGE_FACTS.json` 校验模型厂商）
输出：`paper/ai_tools/AI工具使用详情.tex` + `.pdf`（英文版为 `<problem><team>ai.pdf` 或 `AI_Usage_Statement.pdf`）

设计口径：
- 12pt 宋体、行距 1.375、页边距与论文正文模板一致（上 2.42 / 下 2.27 / 左 2.50 / 右 2.18 cm）；
- 六节标准结构：一、基本信息（竞赛与题目表 + 工具/访问/用途表 + 可选使用日期行）→
  二、使用原则与范围 → 三、具体使用记录（`提示词：` / `AI：` / `队员：`）→
  四、采纳与人工核验 → 五、代码与数据说明 → 六、人工主导说明；
- 写盘前校验：普通文本字段不得出现“我”及“本参赛队”“使用起止时间”“未保留完整聊天截图”
  “问题重述”等禁用短语，且禁止把宿主客户端 `ZCode` 填为工具名或开发机构
  （`equation` / `ai_code` 原样排版，不查）；
- `--no-compile` 只写 `.tex` 时也删掉旧 PDF，避免交付检查误把上一版当成当前版本。

用法（工作区 `work/` 根目录或传 `--root`）::

    python -m lib.validators.make_ai_tools_pdf --root work
    python -m lib.validators.make_ai_tools_pdf --root work --no-compile
    python -m lib.validators.make_ai_tools_pdf --root work --language en

JSON schema 见 `skills/_references/writing/ai_tools_pdf.md`。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from lib.utils.ai_usage import ai_usage_declaration_advisories

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DEFAULT_DATA = "reports/AI_TOOL_USAGE.json"
DEFAULT_OUT = "paper/ai_tools"
DEFAULT_ZH_NAME = "AI工具使用详情.pdf"
DEFAULT_EN_NAME = "AI_Usage_Statement.pdf"

# 正文口径：普通文本不得出现第一人称叙述“我/我们”，也不得出现这些禁用短语。
# 允许官方赛题名中的“我国/我省/我市”以及提示词字段中合理的“帮我/替我/给我/自我/我们”等真实用户提问用语。
FORBIDDEN_WORDS = ("我",)
FORBIDDEN_PHRASES = ("本参赛队", "使用起止时间", "未保留完整聊天截图", "问题重述")
_ALLOWED_WO_COMPOUND_RE = re.compile(r"我(?:国|省|市|区|县|院|校|军|党|方)|自我|忘我|敌我|你我")
_ALLOWED_PROMPT_WO_RE = re.compile(r"(?:帮|替|给|为|向|对|让|请)我(?:们)?|我们")
_PROMPT_FIELD_RE = re.compile(r"^records\[\d+\]\.prompt$")
CN_SECTION_NO = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十")
_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_HOST_CLIENT_RE = re.compile(r"^\s*z\s*code\s*$", re.I)

UNICODE_MAP = (
    ("α", r"\alpha"), ("β", r"\beta"), ("γ", r"\gamma"), ("δ", r"\delta"),
    ("ε", r"\varepsilon"), ("ζ", r"\zeta"), ("η", r"\eta"), ("θ", r"\theta"),
    ("ι", r"\iota"), ("κ", r"\kappa"), ("λ", r"\lambda"), ("μ", r"\mu"),
    ("µ", r"\mu"), ("ν", r"\nu"), ("ξ", r"\xi"), ("π", r"\pi"),
    ("ρ", r"\rho"), ("σ", r"\sigma"), ("τ", r"\tau"), ("υ", r"\upsilon"),
    ("φ", r"\varphi"), ("χ", r"\chi"), ("ψ", r"\psi"), ("ω", r"\omega"),
    ("Γ", r"\Gamma"), ("Δ", r"\Delta"), ("Θ", r"\Theta"), ("Λ", r"\Lambda"),
    ("Ξ", r"\Xi"), ("Π", r"\Pi"), ("Σ", r"\Sigma"), ("Φ", r"\Phi"),
    ("Ψ", r"\Psi"), ("Ω", r"\Omega"),
    ("≥", r"\geq"), ("≤", r"\leq"), ("≈", r"\approx"), ("≠", r"\neq"),
    ("±", r"\pm"), ("×", r"\times"), ("÷", r"\div"), ("∑", r"\sum"),
    ("∫", r"\int"), ("∂", r"\partial"), ("√", r"\sqrt{}"), ("∞", r"\infty"),
    ("→", r"\rightarrow"), ("←", r"\leftarrow"), ("↔", r"\leftrightarrow"),
    ("∈", r"\in"), ("∉", r"\notin"), ("⊂", r"\subset"), ("⊆", r"\subseteq"),
    ("∪", r"\cup"), ("∩", r"\cap"), ("·", r"\cdot"), ("°", r"^{\circ}"),
)


def _plain(value) -> str:
    return "" if value is None else str(value)


def _check_text(field: str, value: str) -> str:
    """拦禁用表述。只查普通文本字段；`equation` / `ai_code` 是原样排版的 LaTeX/代码，不查。"""
    for bad in FORBIDDEN_PHRASES:
        if bad in value:
            raise ValueError(f"{field} 含禁用表述“{bad}”")
    scrubbed = _ALLOWED_WO_COMPOUND_RE.sub("", value)
    if _PROMPT_FIELD_RE.match(field):
        scrubbed = _ALLOWED_PROMPT_WO_RE.sub("", scrubbed)
    for bad in FORBIDDEN_WORDS:
        if bad in scrubbed:
            raise ValueError(f"{field} 含禁用表述“{bad}”")
    return value


def _check_english(field: str, value: str) -> str:
    """English statement: same forbidden phrases plus no CJK characters."""
    _check_text(field, value)
    if _CJK_RE.search(value):
        raise ValueError(f"{field} 含中文；英文 AI 使用说明必须全英文")
    return value


def _format_tool_display(tool: dict, *, english: bool = False) -> str:
    """Combine compatible `name` / `version` / `developer` fields cleanly without duplication."""
    name = _plain(tool.get("name")).strip()
    version = _plain(tool.get("version")).strip()
    developer = _plain(tool.get("developer")).strip()
    if _HOST_CLIENT_RE.match(name) or _HOST_CLIENT_RE.match(developer):
        raise ValueError(
            "tools 中不得将宿主客户端 ZCode 填为工具名或开发机构；"
            "请对照 config/AI_USAGE_FACTS.json 填写实际模型名称、版本与底层开发机构"
        )
    display = name
    if version and version.lower() not in display.lower():
        display = f"{display} {version}" if english else f"{display}（{version}）"
    if developer and developer.lower() not in display.lower():
        if english:
            display = f"{display} ({developer})"
        elif display.endswith("）"):
            display = f"{display[:-1]}，{developer}）"
        else:
            display = f"{display}（{developer}）"
    return display


def tex_escape(value) -> str:
    """把普通文本转成可排版的 LaTeX（不用于 equation / ai_code）。"""
    s = _plain(value).replace("\r\n", "\n").replace("\r", "\n")
    table = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    out = [table.get(ch, ch) for ch in s]
    s = "".join(out)
    s = re.sub(r"\n\s*\n+", r"\\par ", s)
    s = s.replace("\n", " ")
    return s.strip()


def _records(data: dict, english: bool = False) -> list[dict[str, str]]:
    records = data.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("`records` 至少要有 1 条（建议 2–5 条典型提示词与人工核验记录）")
    out: list[dict[str, str]] = []
    check = _check_english if english else _check_text
    for i, rec in enumerate(records, 1):
        if not isinstance(rec, dict):
            raise ValueError(f"records[{i}] 必须是对象")
        title = _plain(rec.get("title")).strip()
        prompt = _plain(rec.get("prompt")).strip()
        ai = _plain(rec.get("ai")).strip()
        member = _plain(rec.get("member")).strip()
        if not (title and prompt and member):
            raise ValueError(f"records[{i}] 缺少 title/prompt/member")
        rec_out = {
            "title": title,
            "prompt": prompt,
            "equation": _plain(rec.get("equation")).strip(),
            "ai": ai,
            "ai_code": _plain(rec.get("ai_code")).strip(),
            "member": member,
            "adoption": _plain(rec.get("adoption")).strip(),
            "check": _plain(rec.get("check")).strip(),
        }
        for key in ("title", "prompt", "ai", "member", "adoption", "check"):
            check(f"records[{i}].{key}", rec_out[key])
        out.append(rec_out)
    return out


def _add_unicode_map(add) -> None:
    add(r"\usepackage{newunicodechar}")
    for ch, cmd in UNICODE_MAP:
        add(r"\newunicodechar{" + ch + r"}{\ensuremath{" + cmd + r"}}")


def build_tex(data: dict) -> str:
    """Build CUMCM / Chinese standalone AI usage PDF source (6-section three-line table layout)."""
    competition = _plain(data.get("competition")).strip() or "全国大学生数学建模竞赛（2026 年）"
    problem = _plain(data.get("problem")).strip()
    if not problem:
        raise ValueError("缺少 `problem`（题号与题目）")
    _check_text("competition", competition)
    _check_text("problem", problem)

    tools = data.get("tools")
    if not isinstance(tools, list) or not tools:
        raise ValueError("`tools` 至少要有 1 项")
    tool_rows: list[tuple[str, str, str]] = []
    for i, tool in enumerate(tools, 1):
        if not isinstance(tool, dict):
            raise ValueError("`tools` 每一项必须是对象")
        for key in ("name", "purpose"):
            value = _plain(tool.get(key)).strip()
            if not value:
                raise ValueError(f"tools[{i}] 缺少 {key}")
            _check_text(f"tools[{i}].{key}", value)
        access = _plain(tool.get("access")).strip()
        if not access:
            raise ValueError(f"tools[{i}] 缺少 access（如 网页端 / 编辑器插件 / 命令行工具）")
        _check_text(f"tools[{i}].access", access)
        for opt_k in ("version", "developer"):
            opt_v = _plain(tool.get(opt_k)).strip()
            if opt_v:
                _check_text(f"tools[{i}].{opt_k}", opt_v)
        display_name = _format_tool_display(tool, english=False)
        tool_rows.append((display_name, access, _plain(tool.get("purpose")).strip()))

    use_date = _plain(data.get("use_date") or data.get("date_range")).strip()
    if use_date:
        _check_text("use_date", use_date)

    principles = _plain(data.get("principles")).strip()
    if principles:
        _check_text("principles", principles)

    records = _records(data, english=False)
    code_rows = data.get("code_rows") or []
    if not isinstance(code_rows, list):
        raise ValueError("`code_rows` 必须是数组")
    for i, row in enumerate(code_rows, 1):
        if not isinstance(row, dict):
            raise ValueError("`code_rows` 每一项必须是对象")
        for key in ("part", "ai"):
            value = _plain(row.get(key)).strip()
            if not value:
                raise ValueError(f"code_rows[{i}] 缺少 {key}")
            _check_text(f"code_rows[{i}].{key}", value)
    manual_note = _plain(data.get("manual_note")).strip()
    _check_text("manual_note", manual_note)

    lines: list[str] = []
    add = lines.append
    add(r"\documentclass[12pt,a4paper]{ctexart}")
    add(r"\usepackage[top=2.42cm,bottom=2.27cm,left=2.50cm,right=2.18cm]{geometry}")
    add(r"\usepackage{amsmath,amssymb,booktabs,tabularx,array,xcolor,enumitem,hyperref}")
    add(r"\setCJKmainfont[BoldFont=SimHei]{SimSun}")
    add(r"\setCJKsansfont{SimHei}")
    add(r"\usepackage{longtable}")
    _add_unicode_map(add)
    add(r"\linespread{1.375}")
    add(r"\setlength{\parindent}{2em}")
    add(r"\setlength{\parskip}{0pt}")
    add(r"\renewcommand{\arraystretch}{1.35}")
    add(r"\setlength{\tabcolsep}{4pt}")
    add(r"\pagestyle{plain}")
    add(r"\begin{document}")
    add(r"\begin{center}")
    add(r"{\fontsize{17pt}{20.4pt}\selectfont\bfseries AI 工具使用详情}\\[4pt]")
    add(r"{\small " + tex_escape(competition) + r"}\\[2pt]")
    add(r"{\small 支撑材料}")
    add(r"\end{center}")
    add("")
    add(r"\section*{一、基本信息}")
    add(r"\noindent\begin{tabular}{@{}p{3.0cm}p{12.8cm}@{}}")
    add(r"\toprule")
    add(r"竞赛名称 & " + tex_escape(competition) + r" \\")
    add(r"题号与题目 & " + tex_escape(problem) + r" \\")
    add(r"\bottomrule")
    add(r"\end{tabular}")
    add("")
    add(r"\vspace{0.6em}")
    add(r"\noindent\begin{tabular}{@{}p{3.8cm}p{3.6cm}p{8.4cm}@{}}")
    add(r"\toprule")
    add(r"工具及型号 & 访问方式 & 主要用途 \\")
    add(r"\midrule")
    for name_disp, access, purpose in tool_rows:
        add(f"{tex_escape(name_disp)} & {tex_escape(access)} & {tex_escape(purpose)} \\\\")
    add(r"\bottomrule")
    add(r"\end{tabular}")
    if use_date:
        add("")
        add(r"\vspace{0.4em}")
        add(r"\noindent{\small 使用日期：" + tex_escape(use_date) + r"；工具与型号按参赛队确认填写。}")
    add("")
    add(r"\section*{二、使用原则与范围}")
    add(
        tex_escape(principles)
        or (
            r"AI 工具在本文中只承担辅助性工作：公式排版、代码框架、图表文字建议和语言润色。"
            r"核心建模与分析由参赛队员主导，包括问题理解、模型假设、控制方程、离散格式、边界条件、"
            r"求解路线、参数取值、结果分析和结论。AI 输出不直接进入论文或结果文件；每次输出都经过"
            r"队员逐项核对、修改或舍弃。论文数据均来自题面附件或队员计算，未使用 AI 生成数据、文献或结论。"
        )
    )
    add("")
    add(r"\newpage")
    add(r"\section*{三、具体使用记录}")
    add("")
    for i, rec in enumerate(records, 1):
        add(r"\subsection*{记录 " + str(i) + r"：" + tex_escape(rec["title"]) + "}")
        add(r"\textbf{提示词：}" + tex_escape(rec["prompt"]))
        add("")
        if rec["equation"]:
            add(r"\[")
            add(rec["equation"])
            add(r"\]")
            add("")
        if rec["ai"]:
            add(r"\textbf{AI：}" + tex_escape(rec["ai"]))
            add("")
        if rec["ai_code"]:
            add(r"\begin{verbatim}")
            add(rec["ai_code"])
            add(r"\end{verbatim}")
            add("")
        add(r"\textbf{队员：}" + tex_escape(rec["member"]))
        add("")

    # 节号随小节省略而顺延：采纳/核验全空时整节不出现，代码说明与人工主导说明各升一级。
    section_no = 3
    if any(rec["adoption"] or rec["check"] for rec in records):
        section_no += 1
        add(r"\section*{" + CN_SECTION_NO[section_no - 1] + r"、采纳与人工核验}")
        add(r"\begin{longtable}{@{}p{3.2cm}p{2.4cm}p{10.2cm}@{}}")
        add(r"\toprule")
        add(r"环节 & AI 采纳 & 人工核验重点 \\")
        add(r"\midrule")
        add(r"\endfirsthead")
        add(r"\toprule")
        add(r"环节 & AI 采纳 & 人工核验重点 \\")
        add(r"\midrule")
        add(r"\endhead")
        for rec in records:
            if rec["adoption"] or rec["check"]:
                add(
                    f"{tex_escape(rec['title'])} & {tex_escape(rec['adoption']) or '—'} & "
                    f"{tex_escape(rec['check']) or '—'} \\\\"
                )
        add(r"\bottomrule")
        add(r"\end{longtable}")
        add("")
    if code_rows:
        section_no += 1
        add(r"\section*{" + CN_SECTION_NO[section_no - 1] + r"、代码与数据说明}")
        add(r"\begin{longtable}{@{}p{3.6cm}p{12.2cm}@{}}")
        add(r"\toprule")
        add(r"部分 & AI 参与情况 \\")
        add(r"\midrule")
        add(r"\endfirsthead")
        add(r"\toprule")
        add(r"部分 & AI 参与情况 \\")
        add(r"\midrule")
        add(r"\endhead")
        for row in code_rows:
            add(f"{tex_escape(row.get('part'))} & {tex_escape(row.get('ai'))} \\\\")
        add(r"\bottomrule")
        add(r"\end{longtable}")
        add("")
    section_no += 1
    add(r"\section*{" + CN_SECTION_NO[section_no - 1] + r"、人工主导说明}")
    add(
        tex_escape(manual_note)
        or (
            r"除上述辅助环节外，选题、模型建立、算法设计、参数选择、结果分析和结论均由队员完成。"
            r"AI 输出均经过人工审查与核验；语言润色未改变数值、公式和结论。"
        )
    )
    add("")
    add(r"\end{document}")
    return "\n".join(lines) + "\n"


def build_tex_en(data: dict) -> str:
    """English statement for APMCM, following the CUMCM six-section layout."""
    competition = _plain(data.get("competition")).strip()
    problem = _plain(data.get("problem")).strip()
    if not competition:
        raise ValueError("缺少 `competition`（英文竞赛名称）")
    if not problem:
        raise ValueError("缺少 `problem`（题号与题目）")
    _check_english("competition", competition)
    _check_english("problem", problem)
    tools = data.get("tools")
    if not isinstance(tools, list) or not tools:
        raise ValueError("`tools` 至少要有 1 项")
    tool_rows: list[tuple[str, str, str]] = []
    for i, tool in enumerate(tools, 1):
        if not isinstance(tool, dict):
            raise ValueError("`tools` 每一项必须是对象")
        for key in ("name", "access", "purpose"):
            value = _plain(tool.get(key)).strip()
            if not value:
                raise ValueError(f"tools[{i}] 缺少 {key}")
            _check_english(f"tools[{i}].{key}", value)
        for opt_k in ("version", "developer"):
            opt_v = _plain(tool.get(opt_k)).strip()
            if opt_v:
                _check_english(f"tools[{i}].{opt_k}", opt_v)
        display_name = _format_tool_display(tool, english=True)
        tool_rows.append((display_name, _plain(tool.get("access")).strip(), _plain(tool.get("purpose")).strip()))

    use_date = _plain(data.get("use_date") or data.get("date_range")).strip()
    if use_date:
        _check_english("use_date", use_date)
    principles = _plain(data.get("principles")).strip()
    if principles:
        _check_english("principles", principles)

    records = _records(data, english=True)
    code_rows = data.get("code_rows") or []
    if not isinstance(code_rows, list):
        raise ValueError("`code_rows` 必须是数组")
    for i, row in enumerate(code_rows, 1):
        if not isinstance(row, dict):
            raise ValueError("`code_rows` 每一项必须是对象")
        for key in ("part", "ai"):
            value = _plain(row.get(key)).strip()
            if not value:
                raise ValueError(f"code_rows[{i}] 缺少 {key}")
            _check_english(f"code_rows[{i}].{key}", value)
    manual_note = _plain(data.get("manual_note")).strip()
    _check_english("manual_note", manual_note)
    default_note = (
        "Beyond the auxiliary tasks listed above, the topic selection, model "
        "construction, algorithm design, parameter choices, result analysis and "
        "conclusions were completed by the team. All AI output was reviewed and "
        "verified by the team; language editing did not change any numerical "
        "value, equation or conclusion."
    )

    lines: list[str] = []
    add = lines.append
    add(r"\documentclass[12pt,a4paper]{article}")
    add(r"\usepackage[top=2.42cm,bottom=2.27cm,left=2.50cm,right=2.18cm]{geometry}")
    add(r"\usepackage{fontspec}")
    add(r"\setmainfont{Times New Roman}")
    add(r"\usepackage{amsmath,amssymb,booktabs,tabularx,array,longtable,enumitem,hyperref}")
    _add_unicode_map(add)
    add(r"\linespread{1.375}")
    add(r"\setlength{\parindent}{2em}")
    add(r"\setlength{\parskip}{0.35em}")
    add(r"\renewcommand{\arraystretch}{1.35}")
    add(r"\setlength{\tabcolsep}{4pt}")
    add(r"\pagestyle{plain}")
    add(r"\begin{document}")
    add(r"\begin{center}")
    add(r"{\fontsize{17pt}{20.4pt}\selectfont\bfseries Report on the Use of AI Tools}\\[4pt]")
    add(r"{\small " + tex_escape(competition) + r"}\\[2pt]")
    add(r"{\small Supporting Material}")
    add(r"\end{center}")
    add("")
    add(r"\section*{1.\quad AI Tools and Scope}")
    add(r"\noindent\begin{tabular}{@{}p{0.24\linewidth}p{0.68\linewidth}@{}}")
    add(r"\toprule")
    add(r"Competition & " + tex_escape(competition) + r" \\")
    add(r"Problem & " + tex_escape(problem) + r" \\")
    add(r"\bottomrule")
    add(r"\end{tabular}")
    add("")
    add(r"\vspace{0.6em}")
    add(r"\noindent\begin{tabular}{@{}p{0.28\linewidth}p{0.20\linewidth}p{0.44\linewidth}@{}}")
    add(r"\toprule")
    add(r"Tool & Access & Purpose \\")
    add(r"\midrule")
    for name_disp, access, purpose in tool_rows:
        add(f"{tex_escape(name_disp)} & {tex_escape(access)} & {tex_escape(purpose)} \\\\")
    add(r"\bottomrule")
    add(r"\end{tabular}")
    if use_date:
        add("")
        add(r"\vspace{0.4em}")
        add(r"\noindent{\small Dates of use: " + tex_escape(use_date) + r".}")
    add("")
    add(r"\section*{2.\quad Principles and Scope}")
    add(
        tex_escape(principles)
        or (
            r"AI tools were used only as auxiliary aids: LaTeX formatting of equations, "
            r"code drafting and debugging, figure and table wording suggestions, and "
            r"language editing. The core modelling and analysis were led by the team, "
            r"including problem interpretation, model assumptions, governing equations, "
            r"discretisation, boundary conditions, solution strategy, parameter choices, "
            r"result analysis and conclusions. AI output did not enter the paper or the "
            r"result files without item-by-item human checking, revision or rejection. "
            r"All reported data come from the competition attachments or the team's "
            r"computations; no data, references or conclusions were generated by AI."
        )
    )
    add("")
    add(r"\newpage")
    add(r"\section*{3.\quad Representative Usage Records}")
    add("")
    for i, rec in enumerate(records, 1):
        add(r"\subsection*{Record " + str(i) + r": " + tex_escape(rec["title"]) + "}")
        add(r"\textbf{Prompt: }" + tex_escape(rec["prompt"]))
        add("")
        if rec["equation"]:
            add(r"\[")
            add(rec["equation"])
            add(r"\]")
            add("")
        if rec["ai"]:
            add(r"\textbf{AI output: }" + tex_escape(rec["ai"]))
            add("")
        if rec["ai_code"]:
            add(r"\begin{verbatim}")
            add(rec["ai_code"])
            add(r"\end{verbatim}")
            add("")
        add(r"\textbf{Team member: }" + tex_escape(rec["member"]))
        add("")
    section_no = 3
    if any(rec["adoption"] or rec["check"] for rec in records):
        section_no += 1
        add(r"\section*{" + str(section_no) + r".\quad Adoption and Human Verification}")
        add(r"\begin{longtable}{@{}p{0.26\linewidth}p{0.16\linewidth}p{0.48\linewidth}@{}}")
        add(r"\toprule")
        add(r"Stage & AI adoption & Human verification focus \\")
        add(r"\midrule")
        add(r"\endfirsthead")
        add(r"\toprule")
        add(r"Stage & AI adoption & Human verification focus \\")
        add(r"\midrule")
        add(r"\endhead")
        for rec in records:
            if rec["adoption"] or rec["check"]:
                add(
                    f"{tex_escape(rec['title'])} & {tex_escape(rec['adoption']) or '--'} & "
                    f"{tex_escape(rec['check']) or '--'} \\\\"
                )
        add(r"\bottomrule")
        add(r"\end{longtable}")
        add("")
    if code_rows:
        section_no += 1
        add(r"\section*{" + str(section_no) + r".\quad Code and Data Statement}")
        add(r"\begin{longtable}{@{}p{0.30\linewidth}p{0.60\linewidth}@{}}")
        add(r"\toprule")
        add(r"Part & AI involvement \\")
        add(r"\midrule")
        add(r"\endfirsthead")
        add(r"\toprule")
        add(r"Part & AI involvement \\")
        add(r"\midrule")
        add(r"\endhead")
        for row in code_rows:
            add(f"{tex_escape(row.get('part'))} & {tex_escape(row.get('ai'))} \\\\")
        add(r"\bottomrule")
        add(r"\end{longtable}")
        add("")
    section_no += 1
    add(r"\section*{" + str(section_no) + r".\quad Human-Led Work and Responsibility}")
    add(tex_escape(manual_note) or tex_escape(default_note))
    add("")
    add(r"\end{document}")
    return "\n".join(lines) + "\n"


def _structure(root: Path) -> dict:
    try:
        data = json.loads((root / "paper/structure.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _resolve_language(root: Path, requested: str) -> str:
    if requested in {"zh", "en"}:
        return requested
    return "en" if str(_structure(root).get("language") or "") == "en" else "zh"


def _format_submission_name(root: Path, pattern: str) -> str:
    stem = _structure(root)
    submission = stem.get("submission") if isinstance(stem.get("submission"), dict) else {}
    team = str(stem.get("team_number") or "").strip()
    problem = str(stem.get("problem_chosen") or "").strip()
    pattern = pattern or str(submission.get("ai_name") or "").strip()
    if not team:
        return ""
    if not pattern and str(stem.get("template") or "") in ("apmcm", "en/apmcm-latex"):
        pattern = "{problem}{team}ai.pdf"
    if not pattern:
        return ""
    try:
        name = pattern.format(team=team, problem=problem)
    except (KeyError, ValueError):
        return ""
    name = Path(name).name
    if not name or name.startswith("<"):
        return ""
    return name if name.lower().endswith(".pdf") else name + ".pdf"


def _output_name(root: Path, language: str, explicit: str | None) -> str:
    if explicit:
        name = Path(explicit.strip()).name
        return name if name.lower().endswith(".pdf") else name + ".pdf"
    if language == "zh":
        return DEFAULT_ZH_NAME
    return _format_submission_name(root, "") or DEFAULT_EN_NAME


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="生成 AI 使用说明 PDF（CUMCM 中文 / APMCM 英文）")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--data", default=DEFAULT_DATA)
    ap.add_argument("--out-dir", default=DEFAULT_OUT)
    ap.add_argument(
        "--language",
        choices=("auto", "zh", "en"),
        default="auto",
        help="auto 读 paper/structure.json.language；zh=CUMCM 中文，en=APMCM 英文",
    )
    ap.add_argument(
        "--out-name",
        default=None,
        help="输出文件名（默认：中文 AI工具使用详情.pdf；英文读 submission.ai_name，"
             "APMCM 回落 <problem><team>ai.pdf）",
    )
    ap.add_argument("--no-compile", action="store_true", help="只写 .tex，不跑 xelatex")
    args = ap.parse_args(argv)

    root = args.root.resolve()
    data_path = root / args.data
    if not data_path.is_file():
        print(f"缺 {data_path}；schema 见 skills/_references/writing/ai_tools_pdf.md", file=sys.stderr)
        return 2
    language = _resolve_language(root, args.language)
    try:
        data = json.loads(data_path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("JSON 根节点必须是对象")
        tex = build_tex_en(data) if language == "en" else build_tex(data)
    except Exception as exc:  # noqa: BLE001
        print(f"AI_TOOL_USAGE.json 不合法：{exc}", file=sys.stderr)
        return 2

    # 软提示：对照遥测 config/AI_USAGE_FACTS.json 检查是否遗漏主要实际模型。
    for adv in ai_usage_declaration_advisories(root):
        print(f"[ADVISORY] {adv}", file=sys.stderr)

    out_dir = root / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    name = _output_name(root, language, args.out_name)
    tex_path = out_dir / f"{Path(name).stem}.tex"
    pdf_path = out_dir / name
    tex_path.write_text(tex, encoding="utf-8")
    if args.no_compile:
        # 只写 .tex 也要清掉旧 PDF，免得 delivery 按“文件存在”交出上一版。
        pdf_path.unlink(missing_ok=True)
        print(f"已写 {tex_path}")
        return 0

    xelatex = shutil.which("xelatex")
    if not xelatex:
        print("找不到 xelatex；先安装 TeX Live，或仅用 --no-compile 生成 .tex", file=sys.stderr)
        return 2
    # 旧 PDF 先删：xelatex -halt-on-error 失败时可能写出半份，不能留给 delivery。
    pdf_path.unlink(missing_ok=True)
    for _ in range(2):
        p = subprocess.run(
            [xelatex, "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
            cwd=str(out_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if p.returncode != 0:
            pdf_path.unlink(missing_ok=True)
            print(p.stdout[-3000:], file=sys.stderr)
            print(p.stderr[-1000:], file=sys.stderr)
            return 1
    if not pdf_path.is_file() or pdf_path.stat().st_size < 1000:
        pdf_path.unlink(missing_ok=True)
        print(f"PDF 未生成或过小：{pdf_path}", file=sys.stderr)
        return 1
    print(f"已生成 {pdf_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
