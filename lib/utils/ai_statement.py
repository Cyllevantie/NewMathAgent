"""Shared AI statement deliverable mode type and directory predicate."""

from __future__ import annotations

from typing import Literal

AIStatementMode = Literal["in_paper", "standalone_pdf", "both"]


def requires_standalone_ai_statement_dir(mode: AIStatementMode) -> bool:
    """Return True only when the contest requires a standalone AI statement deliverable."""
    return mode in ("standalone_pdf", "both")
