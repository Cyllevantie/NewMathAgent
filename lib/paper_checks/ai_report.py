# -*- coding: utf-8 -*-
"""MCM ``Report on Use of AI`` contract.

The report is a paper-facing section after the 25 counted pages.  It is not an
appendix and must not carry a page header.  Its facts come from
``reports/AI_TOOL_USAGE.json`` (the same declaration CUMCM uses); the English
report is written directly from those facts, not translated from a Chinese PDF.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from lib.validators.placeholders import PLACEHOLDER_RE as _SHARED_PLACEHOLDER_RE

AI_USAGE_REL = "reports/AI_TOOL_USAGE.json"
AI_BLOCK_REL = "paper/blocks/ai_report.tex"
_CJK_RE = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")
_PLACEHOLDER_RE = re.compile(_SHARED_PLACEHOLDER_RE.pattern + r"|\b(?:TODO|TBD)\b")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+")
_IDENTITY_RE = re.compile(
    r"(?im)^\s*(?:name|school|university|advisor|institution|team\s+name|"
    r"姓名|学校|大学|导师|单位|队名)\s*[:：]")
_INSTITUTION_OF_RE = re.compile(
    r"\b(?:University|College|Institute|School|Department)\s+of\s+[A-Z][A-Za-z&'-]+"
)
_INSTITUTION_BEFORE_RE = re.compile(
    r"\b([A-Z][A-Za-z'-]+(?:\s+[A-Z][A-Za-z'-]+){0,3})\s+(University|College|Institute|School)\b"
)
_SELF_AFFIL_RE = re.compile(r"\b(?:my|our)\s+(?:university|college|institute|advisor|professor)\b", re.I)
_GENERIC_SCHOOL_PREFIXES = frozenset({
    "high", "middle", "elementary", "primary", "secondary", "public", "private",
    "medical", "law", "business", "graduate", "community", "junior", "senior",
    "local", "rural", "urban", "summer", "boarding", "charter", "driving", "flight",
    "research", "technical", "national", "state", "city", "county", "vocational",
    "the", "this", "that", "these", "those", "a", "an", "each", "every", "all",
    "some", "many", "most", "any", "for", "in", "at", "from", "to", "of", "by", "on", "with", "our",
})


def _has_institution_leak(text: str) -> bool:
    """Detect named institutions or self-affiliation while allowing generic terms like 'high school'/'college'."""
    if _INSTITUTION_OF_RE.search(text) or _SELF_AFFIL_RE.search(text):
        return True
    for m in _INSTITUTION_BEFORE_RE.finditer(text):
        prefix_words = [w.lower() for w in m.group(1).split()]
        if any(w not in _GENERIC_SCHOOL_PREFIXES for w in prefix_words):
            return True
    return False
_VERIFY_RE = re.compile(
    r"\b(?:verified|verification|checked|reviewed|confirmed|validated|audited|human)\b",
    re.I)
_QUERY_RE = re.compile(r"\b(?:query|prompt|input)\b", re.I)
_OUTPUT_RE = re.compile(r"\b(?:output|response|result)\b", re.I)
_TRANSLATION_RE = re.compile(r"\btranslat(?:e|ed|ion|ing)\b", re.I)


def _read_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError:
        return None
    except ValueError as exc:
        raise ValueError(f"{path} 不是合法 JSON：{exc}") from exc


def _strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def _enabled(structure: dict, role: str) -> bool:
    return role in (structure.get("enabled") or [])


def _tool_names(data: dict) -> list[str]:
    tools = data.get("tools") if isinstance(data, dict) else None
    if tools is None:
        return []
    if not isinstance(tools, list):
        raise ValueError("reports/AI_TOOL_USAGE.json 的 tools 必须是数组")
    names = []
    for index, tool in enumerate(tools, 1):
        if not isinstance(tool, dict):
            raise ValueError(f"AI_TOOL_USAGE.tools[{index}] 必须是对象")
        name = str(tool.get("name") or "").strip()
        purpose = str(tool.get("purpose") or "").strip()
        if not name or not purpose:
            raise ValueError(f"AI_TOOL_USAGE.tools[{index}] 缺 name 或 purpose")
        names.append(name)
    return names


def _name_mentioned(name: str, text: str) -> bool:
    low = text.lower()
    if name.lower() in low:
        return True
    tokens = [t for t in re.findall(r"[A-Za-z][A-Za-z0-9.+]{2,}", name)
              if t.lower() not in {"version", "model", "tool", "openai", "github"}]
    return any(t.lower() in low for t in tokens)


def _policy_issues(root: Path, structure: dict) -> list[str]:
    rel = str(structure.get("publication") or "").strip()
    if not rel or not (root / rel).is_file():
        # A missing policy is a workspace/config defect handled by
        # lib.publication; do not double-report it as an AI-report defect.
        return []
    data = _read_json(root / rel)
    if not isinstance(data, dict):
        return [f"AI 报告：publication policy 读不到：{rel}"]
    issues = []
    counted = [str(x) for x in (data.get("counted_kinds") or [])]
    if "ai_statement" in counted:
        issues.append("AI 报告被计入 25 页：publication.counted_kinds 不得包含 ai_statement")
    markers = data.get("kind_start_markers") or {}
    if "ai_statement" not in markers:
        issues.append("publication.kind_start_markers 缺 ai_statement（Report on Use of AI）")
    return issues


def ai_report_issues(root, structure: dict | None = None) -> list[str]:
    """Check the MCM AI-report declaration, block, order, language and page policy."""
    root = Path(root)
    if not isinstance(structure, dict):
        try:
            structure = _read_json(root / "paper/structure.json") or {}
        except ValueError:
            structure = {}
    roles = structure.get("roles") if isinstance(structure.get("roles"), dict) else {}
    role = roles.get("ai_statement")
    enabled = _enabled(structure, "ai_statement") and isinstance(role, dict)
    if not isinstance(role, dict):
        return []

    usage_path = root / AI_USAGE_REL
    usage, error = None, None
    try:
        usage = _read_json(usage_path)
    except ValueError as exc:
        error = str(exc)
    tools = []
    if isinstance(usage, dict):
        try:
            tools = _tool_names(usage)
        except ValueError as exc:
            error = str(exc)
    issues = [error] if error else []

    block_rel = str(role.get("block") or "blocks/ai_report.tex")
    block_path = root / "paper" / block_rel
    text = ""
    if block_path.is_file():
        text = _strip_comments(block_path.read_text(encoding="utf-8", errors="replace"))
    elif enabled:
        issues.append(f"缺 AI 报告块：paper/{block_rel}")

    if enabled:
        enabled_order = [str(x) for x in (structure.get("enabled") or [])]
        if enabled_order and enabled_order[-1] != "ai_statement":
            issues.append("Report on Use of AI 必须是最后一个内容角色（在 References/附录之后）")
        if not usage_path.is_file():
            issues.append(f"缺 {AI_USAGE_REL}：MCM AI 报告的事实源没有声明")
        if _PLACEHOLDER_RE.search(text):
            issues.append("AI 报告仍是模板占位符；按 AI_TOOL_USAGE.json 写英文报告")
        if text and not text.lstrip().startswith(r"\aireport"):
            issues.append(r"AI 报告块必须以 \aireport 开始（无页眉/页码，章标题由宏生成）")
        if re.search(r"\\section\{[^{}]*Report on Use of AI", text):
            issues.append("AI 报告标题必须不编号（用 \\aireport 或 \\section*）")
        if _CJK_RE.search(text):
            issues.append("AI 报告含中文；论文面内容必须全英文")
        if _EMAIL_RE.search(text):
            issues.append("AI 报告含邮箱；提交件不得出现个人/机构联系方式")
        if _IDENTITY_RE.search(text):
            issues.append("AI 报告含姓名/学校/导师字段；MCM 提交件必须匿名")
        if _has_institution_leak(text):
            issues.append("AI 报告提到学校/学院/机构名；MCM 提交件必须匿名")
        if tools:
            missing = [name for name in tools if not _name_mentioned(name, text)]
            if missing:
                issues.append("AI 报告未逐项列出声明的工具：" + "、".join(missing))
            if not _VERIFY_RE.search(text):
                issues.append("AI 报告缺人工核验说明（verified/checked/reviewed/confirmed）")
            if not _QUERY_RE.search(text) and not _TRANSLATION_RE.search(text):
                issues.append("AI 报告缺 query/prompt（纯翻译用途可写 translation 说明）")
            if not _OUTPUT_RE.search(text) and not _TRANSLATION_RE.search(text):
                issues.append("AI 报告缺 output/response（纯翻译用途可写 translation 说明）")
        elif usage_path.is_file() and not re.search(
                r"\b(?:no\s+AI|not\s+used|did\s+not\s+use|without\s+AI)\b", text, re.I):
            issues.append("ai_statement 已启用但 AI_TOOL_USAGE.tools 为空："
                          "要么声明工具，要么关闭 ai_statement")
        refs_path = root / "paper/references.tex"
        if tools and refs_path.is_file():
            refs_text = _strip_comments(
                refs_path.read_text(encoding="utf-8", errors="replace"))
            if refs_text.strip() and not _PLACEHOLDER_RE.search(refs_text):
                missing_refs = [name for name in tools
                                if not _name_mentioned(name, refs_text)]
                if missing_refs:
                    issues.append("References 未列出声明的 AI 工具："
                                  + "、".join(missing_refs))
        issues += _policy_issues(root, structure)
    elif tools:
        issues.append("AI_TOOL_USAGE.json 声明了 AI 工具，但 ai_statement 角色被禁用")
    return issues
