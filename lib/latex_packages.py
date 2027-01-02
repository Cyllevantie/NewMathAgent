"""Optional LaTeX package registry, organic-writing guidance and config materializer (pure helpers)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from lib.utils.atomic_write import atomic_write_text

_ENGLISH_CONTEST_IDS = frozenset({"mcm", "icm", "mcm-icm", "apmcm", "en/mcm-latex", "en/apmcm-latex"})
_BUILTIN_FALLBACK_PACKAGES = frozenset({"gradbars"})


def is_english_contest(contest: str | None) -> bool:
    """Return True for English contest ids/template keys without misclassifying CUMCM."""
    cid = str(contest or "").strip().lower()
    if not cid:
        return False
    return cid in _ENGLISH_CONTEST_IDS or cid.startswith("en/")


@dataclass(frozen=True)
class LatexPackageOption:
    id: str
    label: str
    package: str
    description: str
    category: str
    flag: str
    requires: tuple[str, ...] = ()
    default: bool = False
    # Organic-integration metadata: WHEN a package fits real content, exact macro signatures,
    # and hard scope limits so enabled packages are used purposefully instead of decoratively.
    when: str = ""
    usage_zh: str = ""
    usage_en: str = ""
    limits: str = ""


LATEX_PACKAGE_OPTIONS: tuple[LatexPackageOption, ...] = (
    LatexPackageOption(
        id="microtype", label="microtype 微排版", package="microtype",
        description="字距与标点微调，段落更匀、更少 Overfull，几乎零成本。",
        category="版面与字体", flag="NMAmicrotype",
        when="所有论文自动受益，正文无需改写任何命令。",
        usage_zh=r"加载即生效，正文无需写任何 microtype 命令，不要手动调字符间距。",
        usage_en="Works automatically once loaded; never write manual tracking/kerning commands.",
        limits="自动生效",
    ),
    LatexPackageOption(
        id="setspace", label="setspace 行距控制", package="setspace",
        description="统一行距宏包；美赛 MCM 控制整体 1.25 倍行距，亚太 APMCM 与中文国赛保持各自官方标准行距。",
        category="版面与字体", flag="NMAsetspace",
        when="美赛 MCM 需要规整 1.25 倍行距时自动生效；APMCM（1.38 倍）与国赛（1.375 倍弹性行距，\\lineskiplimit=1pt）均保留模板校准。",
        usage_zh=r"中文赛已自动保留模板弹性行距（\lineskiplimit=1pt），禁止在正文写 \setstretch 或 \doublespacing（会破坏摘要一页与行距一致）。",
        usage_en=r"Loaded globally in MCM (\setstretch{1.25}; APMCM keeps its official 1.38 stretch); do not change line spacing mid-body.",
        limits="禁止正文内改行距",
    ),
    LatexPackageOption(
        id="mathtools", label="mathtools 公式扩展", package="mathtools",
        description="dcases 条件公式、声明式算子、aligned 等式组与跨行对齐扩展；自动替代基础 amsmath。",
        category="数学表达", flag="NMAmathtools",
        when="分段函数（如分段电价/分档惩罚/分段目标函数）、带长条件注记的公式、多行大括号约束组。",
        usage_zh=r"分段函数写 \begin{dcases} a, & x \ge 0 \\ b, & x < 0 \end{dcases}（dcases 使分支右列条件左对齐）；注意公式末尾不加标点。",
        usage_en=r"Piecewise definitions: \begin{dcases} ... \end{dcases}; align constraint systems with aligned.",
        limits="优先用于分段函数与复杂条件公式",
    ),
    LatexPackageOption(
        id="unicode-math", label="unicode-math 数学字体", package="unicode-math",
        description="由模板选择 Unicode 数学字体，让公式字形与正文协调（XeLaTeX）。",
        category="数学表达", flag="NMAunicodemath",
        when="需要公式与论文正文字体协调时，由模板选择 Unicode 数学字体。",
        usage_zh=r"字体自动生效。仅选 unicode-math 时用 \symbf{\theta}；同时勾选 bm 时可沿用 \bm{\theta}，模板会映射到 \symbf。",
        usage_en=r"With unicode-math alone use \symbf{\theta}. If bm is also selected, the template maps \bm{\theta} to \symbf.",
        limits="与 bm 配套自动适配",
    ),
    LatexPackageOption(
        id="bm", label="bm 粗体向量/矩阵", package="bm",
        description=r"用 \bm{} 统一表示粗斜体向量与矩阵，对希腊字母（如 \bm{\theta}）同样有效。",
        category="数学表达", flag="NMAbm",
        when="出现向量、参数向量、状态向量、雅可比/协方差矩阵、梯度向量时。",
        usage_zh=r"所有向量与矩阵统一写 \bm{x}、\bm{\theta}、\bm{\Sigma}；全文统一，不要一会儿 \mathbf{x} 一会儿 \bm{x}。",
        usage_en=r"Write all vectors/matrices uniformly as \bm{x}, \bm{\theta}, \bm{W}; do not mix \mathbf and \bm for vectors.",
        limits="全文向量记号统一",
    ),
    LatexPackageOption(
        id="siunitx", label="siunitx 数字与单位", package="siunitx",
        description=r"\qty 标准单位、\num 千分位与科学计数法、表格 S 列小数点对齐。",
        category="数学表达", flag="NMAsiunitx",
        when="正文或表格给出带物理单位的结果（m、MW、kWh、°C、% 等）或多位小数精度对比表。",
        usage_zh=r"带单位量写 \qty{12.5}{\meter\per\second}（或 \qty{12.5}{m/s}）与 \qty{95.2}{\%}；大数用 \num{1284500}。普通文字混合的三线表优先用 l/c/r 列格式；纯数值列对齐需要时用 S[table-format=2.3]。表头已注明单位时不要重复写单位。",
        usage_en=r"Write physical quantities with \qty{12.5}{\meter} and large numbers with \num{1284500}; do not double units already stated in captions.",
        limits="同一数值不要重复标单位",
    ),
    LatexPackageOption(
        id="empheq", label="empheq 核心模型框", package="empheq",
        description="用学术细线框把“目标函数 + s.t. 约束组”整体框成一个核心模型；自动依赖 mathtools。",
        category="数学表达", flag="NMAempheq", requires=("mathtools",),
        when="每问只有 1 个最核心的“目标函数 + 约束组”模型总式值得框出（建模 formulation 节点）；普通推导步骤绝不框。",
        usage_zh=r"直接用项目封装宏 \corebox{多行 align 内容}（已自动套细线框 align 环境，参数里每行末尾写 \\ 换行、& 对齐）。整篇 2–4 个足够，每个 subsection 最多 1 个。",
        usage_en=r"Prefer wrapper \corebox{...} (wraps a framed align environment); use at most 1 per model formulation.",
        limits="每问 ≤1 个，全篇 ≤4 个",
    ),
    LatexPackageOption(
        id="cancel", label="cancel 约去项", package="cancel",
        description=r"\cancel / \bcancel 在推导中划去抵消项，直观展示化简过程。",
        category="数学表达", flag="NMAcancel",
        when="推导中确有对称项抵消（如平方差展开、守恒律加减抵消）且能一句话说清抵消原因时。",
        usage_zh=r"写 a + \cancel{b} - \cancel{b} = a，仅在关键 1–2 处展示化简逻辑，不要整段公式每个符号都划线。",
        usage_en=r"Use \cancel{x} sparingly (1–2 algebraic cancellations), never decorate long equations.",
        limits="全篇 ≤3 处",
    ),
    LatexPackageOption(
        id="makecell", label="makecell 单元格换行", package="makecell",
        description="表头两行或单元格局部换行/居中，避免列宽被长标题挤爆。",
        category="表格", flag="NMAmakecell",
        when="表头文字较长（如“平均绝对误差 MAPE (%)”“第 1 阶段运行成本”）导致三线表超出右边距时。",
        usage_zh=r"长表头可用 \makecell[l]{平均耗时\\(s)}。放入 S 数值列时用 {\makecell{平均耗时\\(s)}}，让 siunitx 将表头当作文本。",
        usage_en=r"Use \makecell{Mean time\\(s)} inside table headers to keep narrow columns.",
        limits="表头/短标签专用",
    ),
    LatexPackageOption(
        id="threeparttable", label="threeparttable 表注", package="threeparttable",
        description="表注与表格同宽，放置数据来源、样本划分、显著性符号与异常口径说明。",
        category="表格", flag="NMAthreeparttable",
        when="结果对比表、参数标定表、统计检验表有“上标 a/b 含义、数据样本区间、显著性说明、来源”需要脚注时。",
        usage_zh=r"优先用项目封装宏 \notedtable{短表题}{tab:英文label}{列格式}{表头行}{表体各行}{表注文字}（6 个参数，自动包 table+threeparttable 并固定 caption 位置）；也可手写 table + threeparttable + tablenotes。",
        usage_en=r"Prefer \notedtable{caption}{tab:label}{spec}{header}{body}{notes} (6 arguments, wraps table + threeparttable cleanly).",
        limits="注释保持 1–3 行，简短客观",
    ),
    LatexPackageOption(
        id="multirow", label="multirow 合并行", package="multirow",
        description="表格中合并行分组（如模型家族、场景类别跨多行指标）。",
        category="表格", flag="NMAmultirow",
        when="结果表同一分类标签（如“场景 1”“模型族”）连续占 2–4 行，重复写标签冗余时。",
        usage_zh=r"写 \multirow{2}{*}{场景一} & ... \\ & ... \\ 配合 \cmidrule(lr){2-4} 细分隔线；勿跨不同结构行。",
        usage_en=r"Use \multirow{2}{*}{Group A} with \cmidrule(lr){2-4} sub-rules.",
        limits="分组跨行 ≤4 行",
    ),
    LatexPackageOption(
        id="gradbars", label="gradbars 表内数据条", package="gradbars",
        description="在结果对比表的数值单元格内嵌紧凑单色数据条，帮助评委一眼看出优劣梯度（缺宏包时自动用纯 LaTeX 兜底）。",
        category="表格", flag="NMAgradbars",
        when="仅用于同量纲模型/方案对比表中的某一个核心指标列（如精度、得分、成本对比），让读者一眼比出梯度。",
        usage_zh=r"用项目封装宏 \scorebar{数值}{最大值}（自动打印单色细条和数值本身，因此该单元格不要再重复写一遍数值！例 \scorebar{0.94}{1}）。全篇最多 1–2 张对比表使用。",
        usage_en=r"Prefer wrapper \scorebar{value}{max} (prints bar + number together) in 1–2 comparison tables on one metric column only.",
        limits="全篇 ≤2 张表，仅对比型数值列",
    ),
    LatexPackageOption(
        id="diagbox", label="diagbox 斜线表头", package="diagbox",
        description=r"用 \diagbox 生成对角线表头，适合交叉对比表与参数灵敏度矩阵。",
        category="表格", flag="NMAdiagbox",
        when=r"表格左上角单元格同时表示“行维度”和“列维度”（如“扰动幅度 / 电价倍数”），普通单行表头易歧义时。",
        usage_zh=r"在表头左上角写 \diagbox{扰动}{参数} & ... \\；普通三列对比表不要硬加斜线表头。",
        usage_en=r"Use \diagbox{Row dim}{Col dim} only for true two-way cross-classification headers.",
        limits="仅双维交叉表头",
    ),
    LatexPackageOption(
        id="tabularray", label="tabularray 现代表格", package="tabularray",
        description="用 tblr 环境做合并单元格、强调行底色与精确列宽；兼容三线样式与门禁检查。",
        category="表格", flag="NMAtabularray",
        when=r"表格需要复杂合并、宽度控制或跨页重复表头时；普通三线表使用模板已有写法。",
        usage_zh=r"用 tblr 必须保持三线表风格（门禁拦截竖线 |）：\begin{tblr}{colspec={@{}lrr@{}}, row{1}={font=\bfseries}, hline{1,Z}={1pt}, hline{2}={0.5pt}} ... \\ ... \end{tblr}，外层照常 \begin{table}[htbp]\centering\caption{短表题}\label{tab:...}...\end{table}，正文必须引用解读。",
        usage_en=r"Keep tblr in three-line style (no vertical bars |), wrap in table with \caption and \label{tab:...}, and cite in prose.",
        limits="禁竖线；优先三线样式",
    ),
    LatexPackageOption(
        id="rotating", label="rotating 横排宽表/宽图", package="rotating",
        description="sidewaystable / sidewaysfigure 把超宽表格或图旋转 90° 排布，避免压字。",
        category="表格", flag="NMArotating",
        when="列数 ≥8 的宽表在 A4 纵向版心实在排不开时（先尝试 makecell 缩短表头或精简次要列，仍超宽才横排）。",
        usage_zh=r"\begin{sidewaystable}[htbp]\centering\caption{...}\label{tab:...}\begin{tabular}...\end{tabular}\end{sidewaystable}；全篇最多 1 处。",
        usage_en="Use sidewaysfigure/sidewaystable at most once in the whole paper.",
        limits="全篇 ≤1 处",
    ),
    LatexPackageOption(
        id="algorithm2e", label="algorithm2e 算法伪代码", package="algorithm2e",
        description="Input/Output（中文赛自动中文化为“输入/输出”）、行号与伪代码排版。",
        category="算法与重点框", flag="NMAalgorithm",
        when="求解算法/迭代流程确实需要展示不少于 5 步的明确执行逻辑（初始化、迭代循环、终止判据），且文字叙述不够清楚时。",
        usage_zh=r"中文赛模板已自动中文化标题与关键词（算法 N / 输入 / 输出），直接写：\begin{algorithm}[htbp]\caption{短算法名}\label{alg:...}\KwIn{...}\KwOut{...} 步骤一\; \For{条件}{步骤\;} \Return{...}\; \end{algorithm}（每行语句结尾必须用 \; 或 \\ 断行）。正文须写“求解流程见算法 X”并说明关键参数，单个算法 8–20 行内。",
        usage_en=r"\begin{algorithm}[htbp]\caption{...}\label{alg:...}\KwIn{...}\KwOut{...} statement\; \For{...}{...\;} \end{algorithm}; every statement ends with \; and is cited in text.",
        limits="8–20 行/个；禁把代码逐行照抄",
    ),
    LatexPackageOption(
        id="tcolorbox", label="tcolorbox 强调框", package="tcolorbox",
        description="提供 keyfinding / limitation / reproducibility 结论、局限、复现三个轻量框（中文赛默认中文标题）。",
        category="算法与重点框", flag="NMAtcolorbox",
        when="只框“核心答案收口”“模型真实局限边界”“复现关键参数”这三类高信息密度内容。",
        usage_zh=r"\begin{keyfinding} 一句结论+关键定量结果 \end{keyfinding}（标题默认“核心结论”，也可 [自定义短标题]）；\begin{limitation} ... \end{limitation}；\begin{reproducibility} 参数/种子/步长 \end{reproducibility}。全篇总共最多 2–4 个，绝不装整段推导或凑字数。",
        usage_en=r"\begin{keyfinding}[Title] ... \end{keyfinding}, limitation, reproducibility; 2–4 boxes per paper total.",
        limits="全篇合计 ≤4 个",
    ),
    LatexPackageOption(
        id="natbib", label="natbib 文献引用", package="natbib",
        description=r"支持 \citep 括号引用、\citet 作者叙述引用与数字 sort&compress 连号压缩。",
        category="引用与导航", flag="NMAnatbib",
        when="文中常出现“XXX 等指出……”作者主语引用，或连续多篇文献编号希望排成 [3–5] 时。",
        usage_zh=r"普通引用优先写 \cite{key} 或 \citep{key}（模板 references.tex 采用裸 \bibitem 时二者都稳定输出 [n]）；仅当 \bibitem[作者(年份)]{key} 带可选作者标签时才用 \citet{key}，否则 \citet 会打印 (author?)。",
        usage_en=r"Use \cite{key} and \citep{key} normally. Only write \citet{key} when \bibitem[Author(Year)]{key} supplies an optional author label, otherwise natbib prints (author?).",
        limits="文献键仍需在 references.tex 定义",
    ),
    LatexPackageOption(
        id="xurl", label="xurl 长 URL 断行", package="xurl",
        description="长链接自动折行，不冲出页边。",
        category="引用与导航", flag="NMAxurl",
        when="参考文献或附录含长 URL/DOI 链接时自动受益。",
        usage_zh=r"加载后自动生效，不要手动在 URL 中间插 \- 断词。",
        usage_en="Automatic URL line breaking once loaded.",
        limits="自动生效",
    ),
    LatexPackageOption(
        id="mhchem", label="mhchem 化学式", package="mhchem",
        description=r"\ce{} 化学式与反应方程式；化学、化工、环境类题目按需使用。",
        category="学科专用", flag="NMAchem",
        when="题目涉及化学反应、烟气脱硫、溶液浓度/化学反应计量式时。",
        usage_zh=r"化学式写 \ce{CO2}、\ce{2H2 + O2 -> 2H2O}（放在文本或公式模式中均可）。",
        usage_en=r"Write chemical formulas with \ce{H2SO4} and reactions with \ce{A -> B}.",
        limits="仅涉化学题使用",
    ),
    LatexPackageOption(
        id="adjustbox", label="adjustbox 防超宽自适应", package="adjustbox",
        description=r"用 max width=\linewidth 约束超宽公式或宽表不超出右边距（只收缩超宽部分，不动正常字号）。",
        category="版面与字体", flag="NMAadjustbox",
        when="多变量长公式、联合矩阵或宽表出现 Overfull 溢出右边距时（优先正常折行，实在折不动的矩阵/宽表用自适应盒）。",
        usage_zh=r"超宽单行矩阵/公式写 \begin{adjustbox}{max width=\linewidth}$\displaystyle ... $\end{adjustbox}（公式模式，外层可套 equation）或把宽表体包在 adjustbox 里；全篇应急使用。",
        usage_en=r"Wrap only overflowing matrices/tables in \begin{adjustbox}{max width=\linewidth}...\end{adjustbox}; prefer normal line breaks first.",
        limits="仅用于消除超宽溢出",
    ),
    LatexPackageOption(
        id="colortbl", label="colortbl 重点行底色", package="colortbl",
        description="为三线表的最优解/本文方法行加一层极浅底色（black!5）突出对比基准，黑白打印可辨。",
        category="表格", flag="NMAcolortbl",
        when="结果对比表中“本文模型/最优方案”整行需要从多行基线中跳出来时（配合 \textbf 更佳）。",
        usage_zh=r"在 tabular 的 \midrule 之后、本文模型那一行开头写 \rowcolor{black!5} 本文模型 & ... \\（全篇最多 3 张表用，每表最多高亮 1 行）。",
        usage_en=r"Prefix the best/proposed row with \rowcolor{black!5} inside tabular, at most 1 highlighted row per table.",
        limits="全篇 ≤3 张表，每表 ≤1 行",
    ),
)

_BY_ID = {option.id: option for option in LATEX_PACKAGE_OPTIONS}


def _find_kpsewhich(explicit: str | None = None) -> str | None:
    if explicit and Path(explicit).is_file():
        return str(explicit)
    found = shutil.which("kpsewhich")
    if found:
        return found
    xelatex = shutil.which("xelatex")
    if xelatex:
        cand = Path(xelatex).with_name("kpsewhich.exe" if Path(xelatex).suffix.lower() == ".exe" else "kpsewhich")
        if cand.is_file():
            return str(cand)
    return None


@lru_cache(maxsize=4)
def check_latex_package_availability(kpsewhich: str | None = None) -> dict[str, bool | None]:
    """Probe local TeX distribution once via kpsewhich for all optional .sty files."""
    kpse = _find_kpsewhich(kpsewhich)
    if not kpse:
        return {option.id: None for option in LATEX_PACKAGE_OPTIONS}
    sty_names = [f"{option.package}.sty" for option in LATEX_PACKAGE_OPTIONS]
    try:
        proc = subprocess.run(
            [kpse, *sty_names],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return {option.id: None for option in LATEX_PACKAGE_OPTIONS}
    found_files = {
        Path(line.strip()).name.lower()
        for line in (proc.stdout or "").splitlines()
        if line.strip()
    }
    return {
        option.id: (f"{option.package}.sty".lower() in found_files)
        for option in LATEX_PACKAGE_OPTIONS
    }


def latex_package_options_payload(
    *, include_availability: bool = False, kpsewhich: str | None = None,
) -> list[dict[str, Any]]:
    """Serialize the selectable package registry for the API/UI."""
    avail = check_latex_package_availability(kpsewhich) if include_availability else {}
    items: list[dict[str, Any]] = []
    for option in LATEX_PACKAGE_OPTIONS:
        row: dict[str, Any] = {
            "id": option.id,
            "label": option.label,
            "package": option.package,
            "description": option.description,
            "category": option.category,
            "requires": list(option.requires),
            "default": option.default,
            "when": option.when,
            "usage_zh": option.usage_zh,
            "usage_en": option.usage_en,
            "limits": option.limits,
            "has_fallback": option.id in _BUILTIN_FALLBACK_PACKAGES,
        }
        if include_availability:
            row["installed"] = avail.get(option.id)
        items.append(row)
    return items


def _parse_package_values(values: Any) -> list:
    if values is None:
        return []
    if isinstance(values, str):
        raw = values.strip()
        if not raw:
            return []
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError("latex_packages 需为 JSON 数组或逗号分隔的包 ID") from exc
        else:
            parsed = [part.strip() for part in raw.split(",") if part.strip()]
    elif isinstance(values, (list, tuple, set)):
        parsed = list(values)
    else:
        raise ValueError("latex_packages 需为数组或逗号分隔的字符串")
    if not isinstance(parsed, list):
        raise ValueError("latex_packages 需为数组")
    return parsed


def normalize_latex_packages(values: Any, *, expand_requires: bool = True) -> list[str]:
    """Validate selected package ids and return them in registry order (default empty).

    ``expand_requires=True`` (default) also materializes declared prerequisites such as
    ``empheq -> mathtools`` into the stored selection so TeX flags and prompts stay consistent.
    """
    parsed = _parse_package_values(values)
    chosen: set[str] = set()
    for item in parsed:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("latex_packages 只能包含非空字符串 ID")
        key = item.strip()
        if key not in _BY_ID:
            raise ValueError(f"未知的 LaTeX 宏包：{key}")
        chosen.add(key)
    if expand_requires:
        pending = list(chosen)
        while pending:
            cur = pending.pop()
            for req in _BY_ID[cur].requires:
                if req not in chosen:
                    chosen.add(req)
                    pending.append(req)
    return [option.id for option in LATEX_PACKAGE_OPTIONS if option.id in chosen]


def render_latex_packages_tex(selected: Iterable[str]) -> str:
    """Render a TeX flag file consumed by the paper preamble (with usage cheat-sheet comments)."""
    chosen_ids = normalize_latex_packages(list(selected))
    chosen = set(chosen_ids)
    lines = [
        "% Generated by NewMathAgent for this workspace. Do not edit flags by hand.",
        "% Wrapper macros defined for the selected packages (full guide: work/config/latex_packages.md):",
    ]
    if not chosen:
        lines.append("% (No optional packages selected — base template macros only.)")
    else:
        lines.append(r"%   \threelinetable (4 args CUMCM / 5 args EN) — base template three-line table macro.")
        if "empheq" in chosen:
            lines.append(r"%   \corebox{<align lines ending in \\>} -> thin-framed core model block (empheq).")
        if "threeparttable" in chosen:
            lines.append(r"%   \notedtable{caption}{label}{spec}{header}{body}{note} -> table + threeparttable (6 args).")
        if "gradbars" in chosen:
            lines.append(r"%   \scorebar{value}{max} -> single-color inline bar + compact number (gradbars).")
        if "natbib" in chosen:
            lines.append(r"%   Citations: \cite{key}, \citep{key}, \citet{key}, optional note \citep[see p.~3]{key}.")
    lines.append("")
    for option in LATEX_PACKAGE_OPTIONS:
        if option.id in chosen:
            lines.append(f"\\{option.flag}true")
    return "\n".join(lines) + "\n"


_COREBOX_EXAMPLE_ZH = r"""- **核心模型框**优先用项目封装宏 `\corebox{...}`（1 个参数，内部已套 0.6pt 学术细线框 `align` 环境）：参数里每行末尾写 `\\` 换行、用 `&` 作为对齐点；只给核心目标行加 `\label`，其余约束行末尾写 `\nonumber` 避免连出多个编号，例如：

```latex
\corebox{\max_{x} \quad & f(x) = \sum_{i=1}^{n} w_i x_i \label{eq:obj} \\ \text{s.t.} \quad & \sum_{i=1}^{n} c_i x_i \le B \nonumber}
```

  公式后必须紧跟“其中，……”符号解释段；每问最多 1 个，整篇 2–4 个。"""

_STANDARD_TABLE_EXAMPLE_ZH = r"""- **需要正文用 `\ref` 精确引用，或需要使用 threeparttable / rowcolor / S 列等增强特性时**：统一用标准浮动体：

```latex
\begin{table}[htbp]
  \centering
  \caption{短表题}
  \label{tab:model_cmp}
  \begin{tabular}{@{}lrr@{}}
    \toprule
    模型 & 误差 & 耗时 \\
    \midrule
    基线 & 1.24 & 2.8 \\
    本文模型 & \textbf{0.86} & 3.1 \\
    \bottomrule
  \end{tabular}
\end{table}
```
"""


def build_latex_package_guidance(selected: Iterable[str], lang: str = "zh") -> str:
    """Build the organic-integration guide injected into U5 prompts for this exact selection."""
    chosen = normalize_latex_packages(list(selected))
    is_en = str(lang).lower().startswith("en")
    vector = r"\bm{\theta}" if "bm" in chosen else r"\symbf{\theta}" if "unicode-math" in chosen else r"\boldsymbol{\theta}"
    lines: list[str] = []
    if is_en:
        lines.append("## Optional LaTeX packages enabled in this workspace (organic writing guide)")
        lines.append(
            "Only the packages listed below are loaded by the template preamble. Never use package-specific "
            "environments/macros that are NOT in this list (use base LaTeX instead). Use a package only when "
            "its content trigger below is present in what you are writing; never force it into the text."
        )
        lines.append(f"Use `{vector}` consistently for bold Greek vectors with this selection.")
        if not chosen:
            lines.append("Enabled optional set: **none** (base template packages only). Keep everything in base LaTeX.")
            return "\n".join(lines)
        lines.append("Enabled optional set: `" + "`, `".join(chosen) + "`.")
        hi_val_en = [
            hint for pkg, hint in (
                ("empheq", r"`\corebox` for primary governing/optimization models (<=1 per task)"),
                ("algorithm2e", "`algorithm` for iterative/heuristic solvers (<=3 paper-wide)"),
                ("siunitx", r"`\qty` / `S` columns for numeric tables with units"),
                ("threeparttable", r"`\notedtable` for tables needing source/assumption notes"),
                ("tcolorbox", "`keyfinding`/`limitation` boxes for key conclusions/boundaries (<=3-4 total)"),
                ("multirow", r"`\multirow` for grouped table headers"),
            ) if pkg in chosen
        ]
        if hi_val_en:
            lines.append(
                "High-value adoption targets (actively use these enabled tools where content naturally fits; "
                "leave niche packages like `mhchem`/`diagbox` unused unless needed): " + "; ".join(hi_val_en) + "."
            )
        lines.append("")
        lines.append("### Content trigger -> exact macro/environment")
        for opt in LATEX_PACKAGE_OPTIONS:
            if opt.id in chosen:
                u = opt.usage_en or opt.usage_zh
                lines.append(f"- **{opt.package}** (`{opt.id}`): when={opt.when or opt.description} Usage: {u}")
        lines.append("")
        lines.append("### Table and citation conventions that pass project gates")
        lines.append(
            r"- Three-line table macro `\threelinetable` in English templates takes **5 arguments**: "
            r"`\threelinetable{Caption}{colspec}{Header & Row}{Body & Row}{label}` "
            r"(pass bare `{label}`; the macro adds the final row break and emits `\label{tab:label}`). For rich tables prefer a plain float: "
            r"`\begin{table}[htbp]\centering\caption{Short title}\label{tab:...}` + `tabular` with `booktabs` rules."
        )
        if "tabularray" in chosen:
            lines.append(
                r"- Keep `tblr` tables in three-line style and use `\caption` and `\label{tab:...}` "
                r"on the outer table (or the native caption and label keys of a multipage `longtblr`)."
            )
        if "natbib" in chosen:
            lines.append(r"- natbib is active: prefer `\cite{key}` or `\citep{key}`; only use `\citet{key}` when `\bibitem[Author(Year)]{key}` has an optional author label (plain `\bibitem{key}` makes `\citet` print `(author?)`). `\citep[see][p.~3]{key}` is supported.")
        else:
            lines.append(r"- natbib is NOT selected: use `\cite{key}` only (do not write `\citep` or `\citet`).")
        if "empheq" in chosen:
            lines.append(
                r"- Core model box: prefer `\corebox{...}` (defined for this selection; wraps a framed `align` environment). "
                r"End each line with `\\`, align with `&`, number only the main line with `\label{eq:...}` and put `\nonumber` on constraint lines."
            )
        if "threeparttable" in chosen:
            lines.append(
                r"- Table notes: prefer `\notedtable{Short caption}{tab:label}{colspec}{Header}{Body}{Note text}` (6 arguments, defined for this selection)."
            )
        if "siunitx" in chosen:
            lines.append(r"- Keep registered metrics linked: \qty{\ResultValue{metric_id}}{\second} reuses the declared value. In an S numeric column, leave the unit in its braced header and use \ResultValue{metric_id} in the cell.")
        if "gradbars" in chosen:
            lines.append(r"- Inline data bars: prefer `\scorebar{value}{max}` (2 arguments; prints bar and value together, do not write the number a second time).")
        return "\n".join(lines)

    lines.append("## 本工作区已勾选的 LaTeX 可选宏包（有机融入写作指南）")
    lines.append(
        "模板导言区只会加载下面列出的可选宏包。**未列出的可选宏包专属命令/环境一律禁用**"
        "（否则直接编译失败）；列出的宏包只在写作内容确实触发其适用场景时使用，宁缺毋滥，不为了用而用。"
    )
    lines.append(f"本工作区的粗体希腊向量统一用 `{vector}`。")
    if not chosen:
        lines.append("当前已勾选集合：**无**（仅使用模板基础包：amsmath、booktabs、graphicx、tabularx、caption 等）。")
        lines.append(r"三线表用 `\threelinetable{表题}{列格式}{表头行}{表体}`（国赛 4 参，自动成块，正文紧跟文字解读）或标准 `table`+`tabular` 配 booktabs 三线规则。")
        return "\n".join(lines)
    lines.append("当前已勾选集合：`" + "、".join(chosen) + "`。")
    hi_val_zh = [
        hint for pkg, hint in (
            ("empheq", r"核心优化/控制方程用 `\corebox`（每问 ≤1 个）"),
            ("algorithm2e", "迭代/启发式求解过程用 `algorithm` 伪代码（全篇 ≤3 个）"),
            ("siunitx", r"带单位数值与小数点对齐表列用 `\qty`/`S` 列"),
            ("threeparttable", r"带口径说明的三线表用 `\notedtable`"),
            ("tcolorbox", "关键结论或边界条件用 `keyfinding`/`limitation` 框（全篇 ≤3–4 个）"),
            ("multirow", r"多级分类表头用 `\multirow`"),
        ) if pkg in chosen
    ]
    if hi_val_zh:
        lines.append(
            "高价值优先落点（写作遇到下列自然场景时请积极选用已启用宏包以提升版式清晰度；"
            "化学式 `mhchem`/斜线表头 `diagbox` 等细分包仅在题面需要时再用）：" + "；".join(hi_val_zh) + "。"
        )
    lines.append("")
    lines.append("### 一、内容触发条件 → 精确写法（按写作时遇到的真实素材对号入座）")
    for opt in LATEX_PACKAGE_OPTIONS:
        if opt.id in chosen:
            lines.append(
                f"- **{opt.package}（`{opt.id}`）**：适用场景：{opt.when or opt.description}"
                f"\n  写法：{opt.usage_zh} 约束：{opt.limits}。"
            )
    lines.append("")
    lines.append("### 二、项目级封装宏与表格精确签名（核对参数个数，按统一规则写）")
    lines.append(
        r"- **基础三线表 `\threelinetable{表题}{列格式}{表头行}{表体各行}`（国赛 4 参，英文 5 参时第 5 个为 label）**："
        "国赛版内部自动成块加粗表题，无需也不应再外套 `table` 环境；它不带独立 label 参数。"
    )
    lines.append(_STANDARD_TABLE_EXAMPLE_ZH)
    if "siunitx" in chosen:
        lines.append(r"- 登记结果沿用 \ResultValue{指标ID}。正文可写 \qty{\ResultValue{指标ID}}{\second}，S 列只放 \ResultValue{指标ID}，单位写在带大括号的表头中。")
    if {"siunitx", "threeparttable"} <= set(chosen):
        lines.append(r"- 数字列与表注可组合：\notedtable{运行时间对比}{tab:time}{l S[table-format=2.2]}{方案 & {耗时（s）}}{本文方案 & \ResultValue{runtime}}{说明计时区间和重复次数。}。表体多行只在行间写 \\，末行换行由封装补齐。")
    if {"empheq", "algorithm2e"} <= set(chosen):
        lines.append(r"- 模型段用 \corebox 把目标和约束放在一起，求解段用 algorithm 描述输入、迭代和终止。给二者各自编号，在正文交代算法求解的是哪一个模型。")
    if "empheq" in chosen:
        lines.append(_COREBOX_EXAMPLE_ZH)
    if "threeparttable" in chosen:
        lines.append(r"- **带表注三线表**可直接用项目封装宏 `\notedtable{短表题}{tab:英文label}{列格式}{表头行}{表体各行}{表注文字}`（6 个参数，已在宏文件定义）：自动包 `table` + `threeparttable` 与表注，caption 已固定在表内不会与表体分页。")
    if "gradbars" in chosen:
        lines.append(r"- **表内数据条**用项目封装宏 `\scorebar{数值}{最大值}`（2 个参数，已定义在宏文件）：它会把细条和数值一起打印在同一个单元格里，因此该单元格**只写 `\scorebar{...}{...}`，不要再重复写一遍数值**；只在最多 1–2 张结果对比表的某单个指标列使用。")
    lines.append("")
    lines.append("### 三、有机融入底线（违反会触发编译错误或机械门禁 FAIL）")
    lines.append(r"1. **未勾选的不写**：例如未勾选 algorithm2e 就绝不写 `\begin{algorithm}`、`\KwIn`；未勾选 natbib 就只写 `\cite{key}`，不写 `\citep/\citet`。")
    lines.append(r"2. **表注/表题/引用合规**：表题 ≤50 字短名词短语（禁“（表N 格式）/按模板/result*.xlsx/如下”）；表用 `\begin{table}`+`\label{tab:...}` 时正文要引用解读（写“见表 X”或直接写“由表中数据可见”配文字解读，禁整句只写“如表 X 所示”）。")
    lines.append("3. **公式间距与解释规则不变**：公式前不空行（紧接“满足：/定义为：”引导句），公式末尾不加逗号句号分号（含 corebox/empheq 框内最后一行！），公式后紧跟“其中，……”符号解释段。")
    lines.append(r"4. 保持上述向量命令一致；有量纲的登记值保留数据来源，单位与精度按本表口径填写。")
    lines.append(r"5. 宏包由模板统一加载。正文使用已选环境和命令，导言区、版心和字号随模板管理。")
    return "\n".join(lines)


def read_latex_package_selection(work_dir: Path, project_json: Path | None = None) -> list[str] | None:
    """Read an explicit selection, distinguishing a legacy workspace with no record from an empty selection."""
    for path, key in ((work_dir / "config" / "latex_packages.json", "selected"), (project_json, "latex_packages")):
        if path is None or not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict) and key in data:
                return normalize_latex_packages(data[key])
        except (OSError, ValueError):
            continue
    return None


def paper_latex_package_config_path(paper_dir: Path, contest: str) -> Path:
    """Place generated flags beside the preamble the paper actually uses."""
    main = paper_dir / "main.tex"
    if main.is_file():
        entry = main.read_text(encoding="utf-8-sig", errors="replace")
        match = re.search(r"(?m)^[ \t]*\\input\s*\{(_base|base)/preamble(?:\.tex)?\}", entry)
        if match:
            return paper_dir / match.group(1) / "latex_packages.tex"
    existing = [base for base in ("_base", "base") if (paper_dir / base / "preamble.tex").is_file()]
    base = existing[0] if len(existing) == 1 else "_base" if contest in ("cumcm", "zh/cumcm-latex") else "base"
    return paper_dir / base / "latex_packages.tex"


def sync_paper_latex_package_flags(
    work_dir: Path, paper_dir: Path, *, contest: str, project_json: Path | None = None,
) -> Path | None:
    selected = read_latex_package_selection(work_dir, project_json)
    source = work_dir / "config" / "latex_packages.tex"
    if selected is None and not source.is_file():
        return None
    content = render_latex_packages_tex(selected) if selected is not None else source.read_text(encoding="utf-8")
    target = paper_latex_package_config_path(paper_dir, contest)
    if not target.is_file() or target.read_text(encoding="utf-8", errors="replace") != content:
        atomic_write_text(target, content)
    return target
