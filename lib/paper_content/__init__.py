"""Language-neutral paper content plan and MCM AI-report contract.

Public API:
  - scaffold(root, force=False)
  - content_issues(root, structure=None, stage="write")
  - ai_report_issues(root, structure=None)
  - coverage_issues(root, structure=None)
"""
from .ai_report import ai_report_issues  # noqa: F401
from .coverage import coverage_issues  # noqa: F401
from .terms import generate_terms  # noqa: F401
from .core import (  # noqa: F401
    SCHEMA_VERSION,
    scaffold,
    content_issues,
)

__all__ = ["SCHEMA_VERSION", "scaffold", "content_issues", "ai_report_issues",
           "coverage_issues", "generate_terms"]
