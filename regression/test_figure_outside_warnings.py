# -*- coding: utf-8 -*-
"""Soft canvas-overflow warnings: ledger -> VISUAL_REVIEW -> ⑧ check."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
for path in (PROJECT, DIRECTOR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import build_visual_review as B  # noqa: E402
import check_visual_review as C  # noqa: E402
from regression.workspace_cases import workspace_case  # noqa: E402


def _map():
    return {
        "figures": [{
            "figure_id": "F1",
            "primary_claim": "C1",
            "figure_level": "main",
            "panels": [{"panel_id": "p1", "role": "hero", "atlas": "D02",
                        "claim_id": "C1", "why": "主证据"}],
        }],
    }


def _warnings():
    return {"schema_version": 1, "warnings": [{
        "figure_id": "F1", "panel_id": "p1", "atlas": "D02",
        "kind": "legend_canvas", "overflow_mm": 3.25,
    }]}


def _review(with_outside=True):
    lines = [
        "# 视觉复核", "",
        "## F1", "",
        "- claim：C1",
        "- 面板：p1=D02",
        "- 构图说明：主证据用柱状图，图例外置到右侧。", "",
    ]
    if with_outside:
        lines += [
            "## 框外警告", "",
            "| figure_id | panel_id | atlas | kind | overflow_mm |",
            "|---|---|---|---|---|",
            "| F1 | p1 | D02 | legend_canvas | 3.25 |", "",
        ]
    lines += [
        "## 家族覆盖", "",
        "| 家族 | 已用图型 | 面板数 | 用/不用理由 |",
        "|---|---|---:|---|",
    ]
    for family in C._families():
        lines.append(f"| `{family}` | D02 | 1 | 本题用该族表达主证据 |")
    lines += [
        "", "## claim 类型覆盖", "",
        "| claim | 类型/证据形态 | 面板家族 | 理由 |",
        "|---|---|---|---|",
        "| `C1` | trend/curve | category | 主证据看趋势 |", "",
    ]
    return "\n".join(lines)


class OutsideWarningReviewTests(unittest.TestCase):
    def test_build_renders_warning_table(self):
        text = B.build(_map(), None, None, _warnings())
        self.assertIn("## 框外警告", text)
        self.assertIn("| F1 | p1 | D02 | legend_canvas | 3.25 |", text)

    def test_bare_list_ledger_is_accepted(self):
        records = _warnings()["warnings"]
        text = B.build(_map(), None, None, records)
        self.assertIn("| F1 | p1 | D02 | legend_canvas | 3.25 |", text)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "VISUAL_REVIEW.md"
            path.write_text(_review(), encoding="utf-8")
            result = C.check(_map(), path, None, records)
        self.assertTrue(result["ok"], result["issues"])

    def test_check_accepts_matching_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "VISUAL_REVIEW.md"
            path.write_text(_review(), encoding="utf-8")
            result = C.check(_map(), path, None, _warnings())
        self.assertTrue(result["ok"], result["issues"])

    def test_check_requires_table_when_ledger_has_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "VISUAL_REVIEW.md"
            path.write_text(_review(with_outside=False), encoding="utf-8")
            result = C.check(_map(), path, None, _warnings())
        self.assertFalse(result["ok"])
        self.assertTrue(any("框外警告" in issue for issue in result["issues"]))

    @workspace_case
    def test_ledger_merge_only_replaces_rendered_figures(self):
        import json
        from figures import make_figures as M
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "OUTSIDE_WARNINGS.json"
            path.write_text(json.dumps({"warnings": [{
                "figure_id": "F2", "panel_id": "p2", "atlas": "D03",
                "kind": "legend_canvas", "overflow_mm": 1.0,
            }]}), encoding="utf-8")
            M._write_outside_warnings(path, [], {"F1"})
            first = json.loads(path.read_text(encoding="utf-8"))["warnings"]
            self.assertEqual([row["figure_id"] for row in first], ["F2"])
            M._write_outside_warnings(path, [{
                "figure_id": "F1", "panel_id": "p1", "atlas": "D02",
                "kind": "legend_canvas", "overflow_mm": 2.5,
            }], {"F1"})
            second = json.loads(path.read_text(encoding="utf-8"))["warnings"]
            self.assertEqual({row["figure_id"] for row in second}, {"F1", "F2"})
            M._write_outside_warnings(path, [], {"F2"})
            third = json.loads(path.read_text(encoding="utf-8"))["warnings"]
            self.assertEqual([row["figure_id"] for row in third], ["F1"])


if __name__ == "__main__":
    unittest.main()
