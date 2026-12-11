"""Lightweight paper content checks (language residue and in-paper AI report)."""

from __future__ import annotations

from pathlib import Path

from .ai_report import ai_report_issues
from .coverage import coverage_issues
from .terms import generate_terms


def content_issues(root: Path | str, structure: dict | None = None, stage: str = "write") -> list[str]:
    """Run active paper content checks without requiring a separate content plan artifact."""
    del stage
    issues: list[str] = []
    issues.extend(coverage_issues(root, structure=structure))
    issues.extend(ai_report_issues(root, structure=structure))
    return issues


__all__ = [
    "ai_report_issues",
    "content_issues",
    "coverage_issues",
    "generate_terms",
]
