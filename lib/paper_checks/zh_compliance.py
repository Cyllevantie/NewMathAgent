# -*- coding: utf-8 -*-
"""2026 CUMCM official compliance checks: AI statement, appendix source code and materials list.

Two scopes:
  1. Explicitly disabling an official role in ``structure.disabled`` is ALWAYS a failure for CUMCM.
  2. Full structural completeness (roles enabled, AI statement present with official wording and before
     references, appendix/materials content) is enforced on assembled CUMCM structures (those with
     ``paper_structure_sha256`` or top-level ``model``/``restatement`` in ``order``), or when ``ai_statement.tex`` exists.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

COMPLIANCE_ROLES = ("ai_statement", "appendix", "materials_list")
_OFFICIAL_AI_USE_RE = re.compile(
    r"本参赛队[\s\S]{0,30}使用了\s*AI\s*工具[\s\S]{0,90}详细使用情况见支撑材料", re.I
)
_OFFICIAL_AI_NONE_RE = re.compile(r"本参赛队在竞赛过程中未使用任何\s*AI\s*工具")


def _strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines():
        cut = len(line)
        pos = 0
        while pos < len(line):
            p = line.find("%", pos)
            if p < 0:
                break
            bs = 0
            j = p - 1
            while j >= 0 and line[j] == "\\":
                bs += 1
                j -= 1
            if bs % 2 == 0:
                cut = p
                break
            pos = p + 1
        out.append(line[:cut])
    return "\n".join(out)


def _read_clean(path: Path) -> str:
    try:
        return _strip_comments(path.read_text(encoding="utf-8-sig", errors="replace")).strip()
    except OSError:
        return ""


def is_cumcm_structure(structure: dict) -> bool:
    if structure.get("template") == "cumcm":
        return True
    if structure.get("language") == "zh" and "model" in (structure.get("order") or []):
        return True
    return False


def is_external_appendix_mode(structure: dict) -> bool:
    """Return True when CUMCM uses 2026 external supporting-materials mode (0p embedded appendix)."""
    return str(structure.get("appendix_mode") or "").strip().lower() == "external_supporting"


def is_full_assembled_plan(structure: dict) -> bool:
    order = set(structure.get("order") or [])
    if structure.get("paper_structure_sha256") and "model" in order:
        return True
    return {"model", "restatement", "evaluation"} <= order


def explicit_disabled_compliance_roles(structure: dict) -> list[str]:
    disabled = set(structure.get("disabled") or [])
    req_roles = ("ai_statement",) if is_external_appendix_mode(structure) else COMPLIANCE_ROLES
    issues = []
    for rid in req_roles:
        if rid in disabled:
            issues.append(
                f"国赛官方合规角色 {rid} 被列入 structure.disabled 禁用；"
                + (
                    "AI 工具使用声明为 2026 官方强制项（disablable=false）"
                    if rid == "ai_statement"
                    else "在内置附录模式（appendix_mode=embedded）下，附录源程序与支撑材料清单不可禁用"
                )
            )
    return issues


def zh_compliance_issues(root: Path | str, structure: dict | None = None) -> list[str]:
    root = Path(root)
    if structure is None:
        sp = root / "paper/structure.json"
        structure = {}
        if sp.is_file():
            try:
                structure = json.loads(sp.read_text(encoding="utf-8-sig")) or {}
            except ValueError:
                structure = {}
    if not isinstance(structure, dict) or not is_cumcm_structure(structure):
        return []

    issues: list[str] = explicit_disabled_compliance_roles(structure)
    full = is_full_assembled_plan(structure)
    ai_block_path = root / "paper" / "blocks" / "ai_statement.tex"
    check_block = full or ai_block_path.is_file()
    if not full and not check_block:
        return issues

    enabled = list(structure.get("enabled") or [])
    roles = structure.get("roles") if isinstance(structure.get("roles"), dict) else {}
    disabled = set(structure.get("disabled") or [])
    ext_app = is_external_appendix_mode(structure)
    req_roles = ("ai_statement",) if ext_app else COMPLIANCE_ROLES
    if full:
        for rid in req_roles:
            if rid not in disabled and enabled and rid not in enabled:
                issues.append(f"国赛官方合规角色 {rid} 未在 structure.enabled 中启用（官方强制角色必须启用）")
            r_spec = roles.get(rid)
            if rid == "ai_statement" and isinstance(r_spec, dict) and r_spec.get("disablable") is True:
                issues.append(f"role {rid} 的 disablable 应为 false")

        inputs = list(structure.get("inputs") or [])
        ai_idx = next((i for i, x in enumerate(inputs) if "ai_statement" in str(x)), None)
        ref_idx = next((i for i, x in enumerate(inputs) if "references" in str(x)), None)
        if ai_idx is None:
            issues.append("paper-structure.tex / structure.json.inputs 未包含 AI 工具使用声明块（必须在参考文献之前）")
        elif ref_idx is not None and ai_idx > ref_idx:
            issues.append("AI 工具使用声明位置错误：必须位于参考文献（references）之前")

    if check_block:
        ai_block = _read_clean(ai_block_path)
        if not ai_block:
            issues.append("缺或空的正文 AI 声明文件 paper/blocks/ai_statement.tex（中文赛必须有正文 AI 工具使用声明）")
        elif not re.search(r"<[^<>]{3,}>", ai_block):
            if "AI工具使用声明" not in ai_block and "AI 工具使用声明" not in ai_block:
                issues.append("paper/blocks/ai_statement.tex 缺固定标题“AI工具使用声明”")
            if not (_OFFICIAL_AI_USE_RE.search(ai_block) or _OFFICIAL_AI_NONE_RE.search(ai_block)):
                issues.append(
                    "AI 声明未使用官方句式：应为“本参赛队在竞赛过程中使用了AI工具，主要用于【简要用途】，详细使用情况见支撑材料。”"
                    "或“本参赛队在竞赛过程中未使用任何 AI 工具。”"
                )

    if full and not ext_app:
        app_rel = str((roles.get("appendix") or {}).get("file") or "sections/A1_appendix.tex")
        mat_rel = str((roles.get("materials_list") or {}).get("file") or "sections/A1_materials.tex")
        app_text = _read_clean(root / "paper" / app_rel)
        mat_text = _read_clean(root / "paper" / mat_rel)
        has_body = (
            len(re.sub(r"\\[a-zA-Z]+\*?\{[^{}]*\}", "", app_text).strip()) >= 20
            or "lstinputlisting" in app_text
            or r"\input" in app_text
        )
        if not app_text or (not has_body and not re.search(r"<标题>", app_text)):
            issues.append(f"附录 {app_rel} 内容为空或未包含补充材料/源程序（内置附录模式要求附录含核心源程序）")
        if not mat_text:
            issues.append(f"缺支撑材料文件清单 {mat_rel}（必须与支撑材料压缩包一致）")
    return issues
