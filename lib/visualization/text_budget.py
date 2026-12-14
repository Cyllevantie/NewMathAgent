"""AST-based figure text budget checker to prevent multi-sentence prose inside plots."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_CJK_RE = re.compile(r"[\u3400-\u9fff]")
_MATH_RE = re.compile(r"(?<!\\)\$.*?(?<!\\)\$", re.DOTALL)
_PANEL_TAG_RE = re.compile(r"^[\(\[]?[a-zA-Z][\)\]\.]?$")
_DIGIT_RE = re.compile(r"\d")
_HARD_SENT_PUNCT_RE = re.compile(r"[。；;？！]")
_SOFT_PROSE_PUNCT_RE = re.compile(r"[，、：。；;？！]")
_LEADING_ARROW_PROSE_RE = re.compile(r"(?:^|\n)\s*(?:→|⇒|->)\s*[\u3400-\u9fffA-Za-z]")

_CONCLUSION_WORDS_ZH: tuple[str, ...] = (
    "因此",
    "可见",
    "表明",
    "说明",
    "综上所述",
    "由此可见",
    "这意味着",
    "显著优于",
    "明显优于",
    "验证了",
    "证明了",
    "建议采用",
    "详见正文",
    "不可行",
)
_CONCLUSION_WORDS_EN: tuple[str, ...] = (
    "therefore",
    "thus ",
    "hence ",
    "indicates that",
    "shows that",
    "proves that",
    "demonstrates that",
    "we conclude",
    "in conclusion",
    "see section",
)

_ANNOTATION_CALLS: dict[str, int] = {
    "text": 2,          # ax.text(x, y, s) / plt.text(x, y, s)
    "annotate": 0,      # ax.annotate(text, xy, ...)
    "AnchoredText": 0,  # AnchoredText(s, loc=...)
    "auto_stat_note": 1,  # auto_stat_note(ax, text, ...)
}
_FIGTEXT_CALLS: dict[str, int] = {
    "figtext": 2,       # plt.figtext(x, y, s)
}
_AXIS_LABEL_CALLS: dict[str, int] = {
    "set_xlabel": 0,
    "set_ylabel": 0,
    "set_zlabel": 0,
    "xlabel": 0,
    "ylabel": 0,
    "set_title": 0,
    "title": 0,
    "suptitle": 0,
}

MAX_ANCHOR_WIDTH = 44
MAX_PURE_LABEL_WIDTH = 26
MAX_FIGTEXT_WIDTH = 28
MAX_AXIS_LABEL_WIDTH = 48


@dataclass(frozen=True)
class TextBudgetIssue:
    """Single figure text budget violation detected in a Python plotting script."""

    code: str
    severity: str
    lineno: int
    call: str
    sample: str
    description: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "severity": self.severity,
            "lineno": self.lineno,
            "call": self.call,
            "sample": self.sample,
            "description": self.description,
        }


def display_width(text: str) -> int:
    """Estimate terminal/visual display width (CJK/fullwidth=2, ASCII=1) across the longest line."""
    if not text:
        return 0
    return max(
        sum(2 if _CJK_RE.match(ch) or ord(ch) > 0xFF00 else 1 for ch in line)
        for line in text.splitlines()
    )


def total_display_width(text: str) -> int:
    """Compute cumulative display width across all lines excluding newlines."""
    return sum(2 if _CJK_RE.match(ch) or ord(ch) > 0xFF00 else 1 for ch in text if ch not in "\r\n")


def strip_mathtext(text: str) -> str:
    """Remove inline TeX math spans ($...$) before prose length inspection."""
    return _MATH_RE.sub("", text)


def _has_conclusion_prose(plain: str) -> str | None:
    low = plain.lower()
    for word in _CONCLUSION_WORDS_ZH:
        if word in plain:
            return word
    for word in _CONCLUSION_WORDS_EN:
        if word in low:
            return word.strip()
    return None


def evaluate_inplot_text(raw: str, *, is_figtext: bool = False) -> str | None:
    """Return a concise violation reason if an in-plot annotation contains prose/commentary, else None."""
    text = (raw or "").strip()
    if not text:
        return None
    if _PANEL_TAG_RE.match(text):
        return None

    plain = strip_mathtext(text).strip()
    if not plain:
        return None

    lines = [ln.strip() for ln in plain.splitlines() if ln.strip()]
    cjk_count = len(_CJK_RE.findall(plain))
    has_digit = bool(_DIGIT_RE.search(text))
    tot_w = total_display_width(plain)
    max_line_w = display_width(plain)

    prose_word = _has_conclusion_prose(plain)
    if prose_word:
        return f"图内标注包含结论/阐述词「{prose_word}」，请移入正文叙述，图内只保留数值或短锚点标签"

    if _HARD_SENT_PUNCT_RE.search(plain):
        return "图内标注出现成句标点（。/；/？/！），请移入论文正文，图内仅留数值或短标签"

    if _LEADING_ARROW_PROSE_RE.search(plain):
        return "图内标注存在行首推导箭头叙述，请改写为纯数值区间或移入正文"

    if is_figtext:
        if tot_w > MAX_FIGTEXT_WIDTH or len(lines) > 2:
            return f"fig.text 字符过长（显示宽 {tot_w}>{MAX_FIGTEXT_WIDTH}），fig.text 仅用于简短面板标号"
        return None

    if len(lines) > 3:
        return f"图内标注超过 3 行（{len(lines)} 行），请精简为短锚点或移入正文"

    if cjk_count > 12:
        return f"图内标注汉字过多（{cjk_count} 字 > 12），请精简为短标签，口径与结论写入正文"

    if has_digit:
        if tot_w > MAX_ANCHOR_WIDTH and max_line_w > MAX_ANCHOR_WIDTH:
            return f"图内数值标注过长（显示宽 {max_line_w}>{MAX_ANCHOR_WIDTH}），请精简为数值+简短标签"
        return None

    # Text without numbers: allow only concise anchor labels without prose punctuation.
    if _SOFT_PROSE_PUNCT_RE.search(plain) and cjk_count >= 6:
        return "图内非数值文字包含分句标点，疑似说明语句，请精简为短标签"
    if tot_w > MAX_PURE_LABEL_WIDTH:
        return f"图内非数值文字过长（显示宽 {tot_w}>{MAX_PURE_LABEL_WIDTH}），请精简或移入图例/正文"
    return None


def evaluate_axis_or_legend_label(raw: str) -> str | None:
    """Return a violation reason if an axis label, title, or legend entry embeds long prose."""
    text = (raw or "").strip()
    if not text or text.startswith("_"):
        return None
    plain = strip_mathtext(text).strip()
    if not plain:
        return None

    prose_word = _has_conclusion_prose(plain)
    if prose_word:
        return f"轴/图例标签包含结论性词「{prose_word}」，请只保留量名与单位"
    if _HARD_SENT_PUNCT_RE.search(plain):
        return "轴/图例标签包含句号或分号，疑似长句说明，请精简为「量名（单位）」"

    tot_w = total_display_width(plain)
    if tot_w > MAX_AXIS_LABEL_WIDTH:
        return f"轴/图例标签过长（显示宽 {tot_w}>{MAX_AXIS_LABEL_WIDTH}），请将口径解释写入正文"
    return None


def _extract_string_expr(node: ast.AST, env: dict[str, str]) -> str | None:
    """Resolve string constants, simple string variables, string concat, and f-string literals."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name) and node.id in env:
        return env[node.id]
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for val in node.values:
            if isinstance(val, ast.Constant) and isinstance(val.value, str):
                parts.append(val.value)
            elif isinstance(val, ast.FormattedValue):
                # Represent interpolated dynamic metrics with a compact numeric token.
                parts.append("0")
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _extract_string_expr(node.left, env)
        right = _extract_string_expr(node.right, env)
        if left is not None and right is not None:
            return left + right
    return None


def _call_name(node: ast.Call) -> tuple[str, str]:
    """Return (receiver_hint, func_name) for a Call AST node."""
    func = node.func
    if isinstance(func, ast.Attribute):
        recv = func.value.id if isinstance(func.value, ast.Name) else ""
        return recv.lower(), func.attr
    if isinstance(func, ast.Name):
        return "", func.id
    return "", ""


def scan_script_text_budget(src_path: Path) -> list[dict[str, Any]]:
    """AST-scan a Python plotting script for excessive in-plot prose or verbose axis labels."""
    if not src_path.is_file() or src_path.suffix.lower() != ".py":
        return []
    try:
        source = src_path.read_text(encoding="utf-8-sig", errors="replace")
        tree = ast.parse(source, filename=str(src_path))
    except (OSError, SyntaxError):
        return []

    str_env: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            resolved = _extract_string_expr(node.value, str_env)
            if resolved is not None:
                str_env[node.targets[0].id] = resolved

    findings: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        recv, fname = _call_name(node)
        lineno = int(getattr(node, "lineno", 0))

        # 1. Figure-level fig.text / plt.figtext.
        is_figtext = fname in _FIGTEXT_CALLS or (fname == "text" and recv.startswith("fig"))
        if is_figtext:
            arg_idx = _FIGTEXT_CALLS.get(fname, 2)
            text_node = node.args[arg_idx] if len(node.args) > arg_idx else None
            if text_node is None:
                text_node = next((kw.value for kw in node.keywords if kw.arg == "s"), None)
            if text_node is not None:
                raw = _extract_string_expr(text_node, str_env)
                if raw is not None:
                    reason = evaluate_inplot_text(raw, is_figtext=True)
                    if reason:
                        findings.append(
                            TextBudgetIssue(
                                code="figure_prose_overflow",
                                severity="major",
                                lineno=lineno,
                                call=f"{recv}.{fname}" if recv else fname,
                                sample=raw.replace("\n", " ")[:48],
                                description=f"{src_path.name}:{lineno} ({fname}): {reason}",
                            ).to_dict()
                        )
            continue

        # 2. In-axes text / annotate / AnchoredText / auto_stat_note.
        if fname in _ANNOTATION_CALLS:
            arg_idx = _ANNOTATION_CALLS[fname]
            text_node = node.args[arg_idx] if len(node.args) > arg_idx else None
            if text_node is None:
                text_node = next((kw.value for kw in node.keywords if kw.arg in ("s", "text")), None)
            if text_node is not None:
                raw = _extract_string_expr(text_node, str_env)
                if raw is not None:
                    reason = evaluate_inplot_text(raw, is_figtext=False)
                    if reason:
                        findings.append(
                            TextBudgetIssue(
                                code="figure_prose_overflow",
                                severity="major",
                                lineno=lineno,
                                call=fname,
                                sample=raw.replace("\n", " ")[:48],
                                description=f"{src_path.name}:{lineno} ({fname}): {reason}",
                            ).to_dict()
                        )
            continue

        # 3. Axis labels / titles.
        if fname in _AXIS_LABEL_CALLS:
            arg_idx = _AXIS_LABEL_CALLS[fname]
            label_node = node.args[arg_idx] if len(node.args) > arg_idx else None
            if label_node is None:
                label_node = next((kw.value for kw in node.keywords if kw.arg in ("xlabel", "ylabel", "label", "t")), None)
            if label_node is not None:
                raw = _extract_string_expr(label_node, str_env)
                if raw is not None:
                    reason = evaluate_axis_or_legend_label(raw)
                    if reason:
                        findings.append(
                            TextBudgetIssue(
                                code="axis_label_too_verbose",
                                severity="major",
                                lineno=lineno,
                                call=fname,
                                sample=raw.replace("\n", " ")[:48],
                                description=f"{src_path.name}:{lineno} ({fname}): {reason}",
                            ).to_dict()
                        )

        # 4. Series label=... keyword argument in plotting calls.
        for kw in node.keywords:
            if kw.arg == "label":
                raw = _extract_string_expr(kw.value, str_env)
                if raw is not None:
                    reason = evaluate_axis_or_legend_label(raw)
                    if reason:
                        findings.append(
                            TextBudgetIssue(
                                code="axis_label_too_verbose",
                                severity="major",
                                lineno=lineno,
                                call=f"{fname}(label=...)",
                                sample=raw.replace("\n", " ")[:48],
                                description=f"{src_path.name}:{lineno} ({fname} label): {reason}",
                            ).to_dict()
                        )

    return findings
