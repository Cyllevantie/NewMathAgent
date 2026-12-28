"""Lightweight paper content checks (language residue and in-paper AI report)."""

from __future__ import annotations

import json
from pathlib import Path

from .ai_report import ai_report_issues
from .coverage import coverage_issues
from .terms import generate_terms


def content_issues(root: Path | str, structure: dict | None = None, stage: str = "write") -> list[str]:
    """Run active paper content checks without requiring a separate content plan artifact."""
    del stage
    issues: list[str] = []
    if structure is None:
        path = Path(root) / "paper/structure.json"
        structure = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    from lib.publication.prepare import contest_profile
    try:
        profile = contest_profile(Path(root), structure)
    except (ValueError, OSError) as exc:
        return [str(exc)]
    if profile["lang"] == "en":
        issues.extend(coverage_issues(root, structure=structure))
        if profile["ai_statement_mode"] in ("in_paper", "both"):
            if "ai_statement" not in structure.get("enabled", []) or "ai_statement" not in structure.get("roles", {}):
                issues.append("当前赛事要求在论文中启用 ai_statement")
            issues.extend(ai_report_issues(root, structure=structure))
    elif profile["lang"] == "zh" or structure.get("template") == "cumcm":
        from lib.paper_checks.zh_compliance import zh_compliance_issues
        issues.extend(zh_compliance_issues(root, structure=structure))
    return issues


__all__ = [
    "ai_report_issues",
    "content_issues",
    "coverage_issues",
    "generate_terms",
]
