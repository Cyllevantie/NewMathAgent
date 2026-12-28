"""Per-workspace optional LaTeX package registry and config materializer."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from core.workspace.paths import WorkspacePaths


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


LATEX_PACKAGE_OPTIONS: tuple[LatexPackageOption, ...] = (
    LatexPackageOption(
        id="microtype", label="microtype 微排版", package="microtype",
        description="字距与标点微调，段落更匀、更少 Overfull，几乎零成本。",
        category="版面与字体", flag="NMAmicrotype",
    ),
    LatexPackageOption(
        id="setspace", label="setspace 行距控制", package="setspace",
        description="用 \\setstretch 统一行距；不勾选时沿用模板的基础行距设置。",
        category="版面与字体", flag="NMAsetspace",
    ),
    LatexPackageOption(
        id="mathtools", label="mathtools 公式扩展", package="mathtools",
        description="dcases、mathclap 等公式排版扩展；勾选后替代基础 amsmath 加载。",
        category="数学表达", flag="NMAmathtools",
    ),
    LatexPackageOption(
        id="unicode-math", label="unicode-math / XITS Math", package="unicode-math",
        description="Times 风格数学字体，与 Times New Roman 正文匹配（XeLaTeX）。",
        category="数学表达", flag="NMAunicodemath",
    ),
    LatexPackageOption(
        id="bm", label="bm 粗体向量/矩阵", package="bm",
        description="提供 \\bm 粗体向量；与 unicode-math 同时选中时自动映射为 \\symbf。",
        category="数学表达", flag="NMAbm",
    ),
    LatexPackageOption(
        id="siunitx", label="siunitx 数字与单位", package="siunitx",
        description="\\qty 单位、\\num 千分位与表格 S 列小数对齐。",
        category="数学表达", flag="NMAsiunitx",
    ),
    LatexPackageOption(
        id="empheq", label="empheq 核心公式框", package="empheq",
        description="把核心模型公式组框成一组；自动依赖 mathtools。",
        category="数学表达", flag="NMAempheq", requires=("mathtools",),
    ),
    LatexPackageOption(
        id="cancel", label="cancel 约去项", package="cancel",
        description="\\cancel / \\bcancel 在推导中划去抵消项，突出化简过程。",
        category="数学表达", flag="NMAcancel",
    ),
    LatexPackageOption(
        id="makecell", label="makecell 单元格换行", package="makecell",
        description="表头两行、局部加粗，避免列宽被挤爆。",
        category="表格", flag="NMAmakecell",
    ),
    LatexPackageOption(
        id="threeparttable", label="threeparttable 表注", package="threeparttable",
        description="表注与表格同宽，放数据来源、划分比例、显著性说明。",
        category="表格", flag="NMAthreeparttable",
    ),
    LatexPackageOption(
        id="multirow", label="multirow 合并行", package="multirow",
        description="表格中合并行分组（如模型家族）。",
        category="表格", flag="NMAmultirow",
    ),
    LatexPackageOption(
        id="gradbars", label="gradbars 表内数据图", package="gradbars",
        description="在表格/正文中内嵌数据条、棒棒糖、热力格与 sparkline；适合结果对比表，按需使用。",
        category="表格", flag="NMAgradbars",
    ),
    LatexPackageOption(
        id="diagbox", label="diagbox 斜线表头", package="diagbox",
        description="用 \\diagbox 生成对角线表头，适合混淆矩阵与交叉对比表。",
        category="表格", flag="NMAdiagbox",
    ),
    LatexPackageOption(
        id="tabularray", label="tabularray 现代表格", package="tabularray",
        description="长表格、彩色表头/行、合并单元格与更灵活列宽；适合复杂结果表，按需使用。",
        category="表格", flag="NMAtabularray",
    ),
    LatexPackageOption(
        id="rotating", label="rotating 横排宽表/宽图", package="rotating",
        description="sidewaystable / sidewaysfigure 把超宽表格或图旋转 90° 排布，避免压字。",
        category="表格", flag="NMArotating",
    ),
    LatexPackageOption(
        id="algorithm2e", label="algorithm2e 算法伪代码", package="algorithm2e",
        description="Input/Output、行号与伪代码排版。",
        category="算法与重点框", flag="NMAalgorithm",
    ),
    LatexPackageOption(
        id="tcolorbox", label="tcolorbox 强调框", package="tcolorbox",
        description="提供 keyfinding / limitation / reproducibility 结论、局限、复现框。",
        category="算法与重点框", flag="NMAtcolorbox",
    ),
    LatexPackageOption(
        id="natbib", label="natbib 文献引用", package="natbib",
        description="支持 \\citep 与数字 sort&compress 引用；需与 References 配合。",
        category="引用与导航", flag="NMAnatbib",
    ),
    LatexPackageOption(
        id="xurl", label="xurl 长 URL 断行", package="xurl",
        description="长链接自动折行，不冲出页边。",
        category="引用与导航", flag="NMAxurl",
    ),
    LatexPackageOption(
        id="mhchem", label="mhchem 化学式", package="mhchem",
        description="\\ce{} 化学式与反应方程式；化学/环境类题目按需使用。",
        category="学科专用", flag="NMAchem",
    ),
)

_BY_ID = {option.id: option for option in LATEX_PACKAGE_OPTIONS}


def latex_package_options_payload() -> list[dict[str, Any]]:
    """Serialize the selectable package registry for the API/UI."""
    return [
        {
            "id": option.id,
            "label": option.label,
            "package": option.package,
            "description": option.description,
            "category": option.category,
            "requires": list(option.requires),
            "default": option.default,
        }
        for option in LATEX_PACKAGE_OPTIONS
    ]


def normalize_latex_packages(values: Any) -> list[str]:
    """Validate selected package ids and return them in registry order (default empty)."""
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
    chosen: set[str] = set()
    for item in parsed:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("latex_packages 只能包含非空字符串 ID")
        key = item.strip()
        if key not in _BY_ID:
            raise ValueError(f"未知的 LaTeX 宏包：{key}")
        chosen.add(key)
    return [option.id for option in LATEX_PACKAGE_OPTIONS if option.id in chosen]


def render_latex_packages_tex(selected: Iterable[str]) -> str:
    """Render a TeX flag file consumed by the English template preamble."""
    chosen = set(normalize_latex_packages(list(selected)))
    lines = ["% Generated by NewMathAgent for this workspace; edit the selection from the workspace config."]
    if not chosen:
        lines.append("% No optional LaTeX packages selected (base template packages only).")
    for option in LATEX_PACKAGE_OPTIONS:
        if option.id in chosen:
            lines.append(f"\\{option.flag}true")
    return "\n".join(lines) + "\n"


def _workspace_contest(ws: WorkspacePaths) -> str:
    if ws.project_json.is_file():
        try:
            data = json.loads(ws.project_json.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            data = {}
        if isinstance(data, dict):
            return str(data.get("contest") or "").strip().lower()
    return ""


def ensure_paper_latex_packages_config(
    ws: WorkspacePaths, paper_dir: Path | None = None, contest: str | None = None
) -> Path | None:
    """Copy workspace package flags next to the template base dir (base/ or _base/)."""
    source = ws.work_dir / "config" / "latex_packages.tex"
    if not source.is_file():
        return None
    target_root = Path(paper_dir) if paper_dir is not None else ws.paper_dir
    contest_id = (contest or _workspace_contest(ws)).strip().lower()
    if not contest_id and (target_root / "_base").is_dir() and not (target_root / "base").is_dir():
        base_name = "_base"
    else:
        base_name = "_base" if contest_id == "cumcm" else "base"
    target = target_root / base_name / "latex_packages.tex"
    target.parent.mkdir(parents=True, exist_ok=True)
    content = source.read_text(encoding="utf-8")
    if not target.is_file() or target.read_text(encoding="utf-8", errors="replace") != content:
        target.write_text(content, encoding="utf-8")
    return target


def write_latex_package_config(ws: WorkspacePaths, selected: Iterable[str], *, contest: str = "") -> list[str]:
    """Write JSON + TeX config under work/config/ and mirror flags into paper/<base>/."""
    normalized = normalize_latex_packages(list(selected))
    config_dir = ws.work_dir / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "selected": normalized,
        "packages": [option.id for option in LATEX_PACKAGE_OPTIONS if option.id in set(normalized)],
    }
    (config_dir / "latex_packages.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (config_dir / "latex_packages.tex").write_text(render_latex_packages_tex(normalized), encoding="utf-8")
    ensure_paper_latex_packages_config(ws, contest=contest)
    return normalized


def load_selected_latex_packages(ws: WorkspacePaths) -> list[str]:
    """Read the workspace package selection for prompts/checks; tolerate old workspaces."""
    for path in (ws.work_dir / "config" / "latex_packages.json", ws.project_json):
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        values = data.get("selected") if path.name == "latex_packages.json" else data.get("latex_packages")
        try:
            return normalize_latex_packages(values)
        except ValueError:
            continue
    return []
