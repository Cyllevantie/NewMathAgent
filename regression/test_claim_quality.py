# -*- coding: utf-8 -*-
"""CLAIMS v2: claim_type and evidence_shape are required and map to families."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "skills/research-figures/director"))

import check_claim_quality as Q  # noqa: E402
from check_common import Report  # noqa: E402


def _run(claims):
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "CLAIMS.json"
        path.write_text(json.dumps(claims, ensure_ascii=False), encoding="utf-8")
        report = Report("claim_quality")
        Q.check(SimpleNamespace(claims=str(path), map_path=None), report)
        return report.as_dict()


def _claim(**overrides):
    claim = {
        "claim_id": "Q2.1",
        "statement": "maxC 在 57.14 h 首次降到 0.15 以下。",
        "claim_type": "threshold_event",
        "evidence_shape": "series",
        "section": "Q2",
        "importance": "primary",
        "evidence_refs": [{"bundle": "q2_series", "structure": "series",
                           "fields": {"x": "t", "series": "maxC"}}],
        "falsifier": "若 57.14 h 时 maxC 仍高于 0.15，则 claim 不成立。",
    }
    claim.update(overrides)
    return {"schema_version": 2, "claims": [claim]}


class ClaimQualityV2Tests(unittest.TestCase):
    def test_a_valid_claim_passes(self):
        result = _run(_claim())
        self.assertTrue(result["ok"], result["issues"])

    def test_claim_type_is_required(self):
        payload = _claim()
        payload["claims"][0].pop("claim_type")
        text = json.dumps(_run(payload)["issues"], ensure_ascii=False)
        self.assertIn("claim_type", text)

    def test_evidence_shape_is_required(self):
        payload = _claim()
        payload["claims"][0].pop("evidence_shape")
        text = json.dumps(_run(payload)["issues"], ensure_ascii=False)
        self.assertIn("evidence_shape", text)

    def test_unknown_shape_is_rejected(self):
        text = json.dumps(_run(_claim(evidence_shape="blob"))["issues"],
                          ensure_ascii=False)
        self.assertIn("blob", text)

    def test_evidence_refs_must_name_bundle_and_structure(self):
        payload = _claim()
        payload["claims"][0]["evidence_refs"] = [{"fields": {"x": "t"}}]
        text = json.dumps(_run(payload)["issues"], ensure_ascii=False)
        self.assertIn("bundle", text)
        self.assertIn("structure", text)

    def test_single_value_vs_bound_gets_a_threshold_hint(self):
        payload = _claim(claim_type="contrast", evidence_shape="series",
                         statement="t_dry=57.1383 h 低于 72 h 上界。")
        advisories = json.dumps(_run(payload)["advisories"], ensure_ascii=False)
        self.assertIn("threshold_event", advisories)


if __name__ == "__main__":
    unittest.main()
