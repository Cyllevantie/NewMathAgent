# -*- coding: utf-8 -*-
"""Claim -> metric -> evidence -> figure -> verification matrix."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from lib.problem_contract import matrix as M  # noqa: E402


class EvidenceMatrixTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for rel in ("reports", "figures", "results"):
            (self.root / rel).mkdir()
        self.put("reports/PROBLEM_CONTRACT.json", {
            "claims": [{
                "id": "q1", "metric": "m1", "claim_ids": ["C1"],
                "verification": ["check1"],
                "bound": {"kind": "feasible"},
            }],
            "parameters": [{"id": "R0", "value": 2.0, "unit": "cm",
                            "used_by": ["Q1", "Q3"], "source": "题面"}],
        })
        self.put("reports/CLAIMS.json", {
            "claims": [{"claim_id": "C1", "statement": "主结果",
                        "evidence_refs": [{"bundle": "b1", "structure": "series",
                                           "fields": {"x": "t", "y": "y"}}]}],
        })
        self.put("reports/figure_map.json", {
            "figures": [{"figure_id": "F1", "panels": [
                {"panel_id": "a", "claim_id": "C1", "atlas": "D69",
                 "bundle": "b1"}]}],
        })
        self.put("figures/DATA_MANIFEST.json", {
            "figures": {"b1": {"data": {"fields": {"t": {}, "y": {}}}}},
        })
        self.put("results/registry.json", {
            "metrics": {"m1": {"display": "1.23", "value": "1.23"}},
        })
        self.put("results/validation.json", {
            "checks": [{"id": "check1", "passed": True, "evidence": "残差 0"}],
        })

    def put(self, rel, value):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def test_complete_matrix(self):
        data = M.build(self.root)
        self.assertEqual(data["issues"], [])
        self.assertEqual(len(data["rows"]), 1)
        row = data["rows"][0]
        self.assertEqual(row["value"], "1.23")
        self.assertEqual(row["bound"], "feasible")
        self.assertIn("C1", row["claim_ids"])
        self.assertIn("b1", row["evidence"])
        self.assertIn("F1/a", row["panels"])
        self.assertIn("check1: PASS", row["verification"])
        self.assertEqual(data["parameters"][0]["id"], "R0")
        text = M.render_markdown(data)
        self.assertIn("C1", text)
        self.assertIn("D69", text)
        self.assertIn("check1: PASS", text)
        self.assertIn("共享参数", text)

    def test_missing_links_are_reported_not_raised(self):
        self.put("reports/PROBLEM_CONTRACT.json", {
            "claims": [{"id": "q1", "metric": "m1"}],
        })
        data = M.build(self.root)
        self.assertTrue(any("claim_ids" in item for item in data["hard_issues"]))
        self.assertTrue(any("verification" in item for item in data["hard_issues"]))
        self.assertEqual(len(data["unlinked_claims"]), 1)
        self.assertEqual(len(data["unlinked_checks"]), 1)

    def test_strict_only_fails_hard_gaps(self):
        self.put("reports/figure_map.json", {"figures": []})
        data = M.build(self.root)
        self.assertEqual(data["hard_issues"], [])
        self.assertTrue(data["soft_issues"])
        self.assertEqual(M.main(["--root", str(self.root), "--strict"]), 0)

    def test_main_writes_markdown(self):
        code = M.main(["--root", str(self.root)])
        self.assertEqual(code, 0)
        text = (self.root / "reports" / "EVIDENCE_MATRIX.md").read_text(
            encoding="utf-8")
        self.assertIn("# 证据—核验矩阵", text)
        self.assertIn("F1/a", text)


if __name__ == "__main__":
    unittest.main()
