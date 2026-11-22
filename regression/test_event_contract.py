"""Event facts, evidence quality and sampled observations stay distinct."""
from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
for path in (PROJECT, PROJECT / "lib/web",
             PROJECT / "skills/research-figures/data-figures/scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from lib.visualization.event_contract import event_issues  # noqa: E402
import check_claim_data_sufficiency as sufficiency  # noqa: E402
import check_spec_claims  # noqa: E402
import studio  # noqa: E402


def event_claim():
    return {
        "claim_id": "E1", "claim_type": "threshold_event", "evidence_shape": "event",
        "statement": "观察窗内没有记录到超过阈值的观测。", "falsifier": "出现超阈记录。",
        "evidence_refs": [{"bundle": "events", "structure": "event",
                           "fields": {"time": "t", "value": "v"}}],
        "event": {"schema_version": 1, "event_state": "not_observed",
                  "evidence_status": "sufficient", "threshold": 10.0,
                  "direction": "above", "strict": True, "unit": "m", "time_unit": "s",
                  "window": {"start": 0.0, "end": 2.0},
                  "evidence_refs": [{"bundle": "events", "time": "t", "value": "v"}]},
    }


class EventContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        shutil.copy2(PROJECT / "config/figure_contract.json", self.root / "config/figure_contract.json")
        (self.root / "reports").mkdir()
        (self.root / "figures/data").mkdir(parents=True)
        self.claim = event_claim()

    def write(self, values=(1.0, 2.0, 3.0), times=(0.0, 1.0, 2.0), *, value_unit="m"):
        np.savez_compressed(self.root / "figures/data/events.npz", t=times, v=values)
        fields = {
            "t": {"unit": "s", "shape": [len(times)], "roles": ["time"]},
            "v": {"unit": value_unit, "shape": [len(values)], "roles": ["value"]},
        }
        entry = {"claims": ["E1"], "fields": fields, "statistics": {"unit": "样本"},
                 "data": {"fields": fields},
                 "structures": [{"kind": "event", "time": "t", "value": "v", "level": 10.0}]}
        (self.root / "figures/DATA_MANIFEST.json").write_text(
            json.dumps({"schema_version": 2, "figures": {"events": entry}}), encoding="utf-8")
        studio.save_claims(self.root, [self.claim])
        return sufficiency.check(self.root)

    def test_unobserved_event_is_drawable_with_window_evidence(self):
        result = self.write()
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(check_spec_claims.check_manifest(self.root)["status"], "PASS")

    def test_event_survives_writer_round_trip(self):
        self.write()
        saved = json.loads((self.root / "reports/CLAIMS.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["claims"][0]["event"], self.claim["event"])

    def test_occurred_requires_a_later_satisfied_sample(self):
        self.claim["event"]["event_state"] = "occurred"
        self.assertTrue(self.write((1, 12, 13))["ok"])
        self.assertFalse(self.write((1, 2, 3))["ok"])
        self.assertFalse(self.write((12, 13, 14))["ok"])

    def test_initially_satisfied_requires_a_start_record(self):
        self.claim["event"]["event_state"] = "initially_satisfied"
        self.assertTrue(self.write((12, 13, 14))["ok"])
        self.assertFalse(self.write((1, 12, 13))["ok"])
        self.assertFalse(self.write((12, 13, 14), (-1, 1, 2))["ok"])

    def test_direction_and_strictness_apply_to_actual_samples(self):
        self.assertTrue(self.write((1, 2, 10))["ok"])
        self.claim["event"]["strict"] = False
        self.assertFalse(self.write((1, 2, 10))["ok"])
        self.claim["event"].update(event_state="occurred", direction="below", strict=True)
        self.assertTrue(self.write((12, 11, 9))["ok"])
        self.assertFalse(self.write((12, 11, 10))["ok"])

    def test_insufficient_is_evidence_quality_not_an_event_fact(self):
        self.claim["event"].update(event_state=None, evidence_status="insufficient")
        self.assertEqual(event_issues(self.claim), [])
        self.assertFalse(self.write()["ok"])
        self.claim["event"]["event_state"] = "insufficient"
        with self.assertRaises(ValueError):
            self.write()

    def test_unverified_evidence_does_not_certify_a_state(self):
        self.claim["event"]["evidence_status"] = "unverified"
        self.assertFalse(self.write()["ok"])

    def test_short_window_and_units_are_checked(self):
        self.assertFalse(self.write(times=(0, 0.5, 1))["ok"])
        self.assertFalse(self.write(value_unit="cm")["ok"])

    def test_missing_or_nonmonotonic_samples_fail(self):
        self.assertFalse(self.write(times=(0, 1, 1))["ok"])
        self.assertFalse(self.write(times=(0, 2, 1))["ok"])
        self.assertFalse(self.write(values=(1, np.nan, 3))["ok"])
        self.assertFalse(self.write(values=(1, 2))["ok"])
        self.assertFalse(self.write(values=(1 + 4j, 2, 3))["ok"])

    def test_malformed_opt_in_never_falls_back_to_legacy(self):
        for patch in ({"schema_version": 2}, {"evidence_status": "ok"},
                      {"strict": "true"}, {"threshold": float("inf")},
                      {"unit": ""}, {"event_state": []}, {"unknown": True}):
            with self.subTest(patch=patch):
                claim = event_claim()
                claim["event"].update(patch)
                self.assertTrue(event_issues(claim))
                with self.assertRaises(ValueError):
                    studio.save_claims(self.root, [claim])

    def test_manifest_audit_catches_tampered_event_without_writer(self):
        self.write()
        path = self.root / "reports/CLAIMS.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["claims"][0]["event"]["schema_version"] = 4
        path.write_text(json.dumps(data), encoding="utf-8")
        result = check_spec_claims.check_manifest(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertFalse(sufficiency.check(self.root)["ok"])

    def test_event_source_must_belong_to_claim(self):
        self.claim["event"]["evidence_refs"][0]["bundle"] = "another"
        with self.assertRaises(ValueError):
            self.write()

    def test_legacy_event_keeps_crossing_requirement(self):
        self.claim.pop("event")
        self.assertFalse(self.write()["ok"])
        self.assertTrue(self.write((1, 12, 13))["ok"])

    def test_observation_checks_do_not_require_a_continuous_certificate(self):
        result = self.write((1, 1, 1))
        self.assertTrue(result["ok"], result["issues"])
        self.assertNotIn("continuous", result)


if __name__ == "__main__":
    unittest.main()
