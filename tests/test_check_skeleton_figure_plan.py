"""Regression: a missing figure-plan checker must not deadlock the U5 gate.

The validator resolves ``skills/7Route-diagram/scripts/check_figure_plan.py``
relative to the workspace root, but the repository never ships that script.
Declaring a figure plan therefore left ``figure_plan`` UNVERIFIED with
``required=True`` forever.  Coverage stays UNVERIFIED for audit, but it is
advisory now.
"""

from __future__ import annotations

import json
from pathlib import Path

from lib import check_coverage
from lib.validators import check_skeleton


def _coverage(root: Path) -> dict[str, dict[str, object]]:
    with check_coverage.capture() as rows:
        assert check_skeleton._figure_plan_problems(root, stage="write") == []
    return rows


def test_declared_plan_without_checker_is_advisory(tmp_path: Path) -> None:
    (tmp_path / "figures").mkdir()
    (tmp_path / "figures" / "manifest.json").write_text(
        json.dumps({"figures": []}), encoding="utf-8")

    row = _coverage(tmp_path)[("figure_plan", "figure_plan")]

    assert row["status"] == "UNVERIFIED"
    assert row["reason"] == "checker_missing_advisory"
    assert row["required"] is False


def test_absent_plan_is_not_applicable(tmp_path: Path) -> None:
    row = _coverage(tmp_path)[("figure_plan", "figure_plan")]

    assert row["status"] == "NOT_APPLICABLE"
    assert row["required"] is False
