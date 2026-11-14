# -*- coding: utf-8 -*-
"""P3.8: independent synth registry and reuse audit."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import build_synth_registry as R  # noqa: E402
import check_synthesis_registry as C  # noqa: E402
import synthesis_ir as I  # noqa: E402
import synthesis_planner as P  # noqa: E402


def _sample_ir() -> dict:
    m = json.loads((PROJECT / P.MANIFEST_REL).read_text(encoding="utf-8"))
    profiles = P.load_profiles(PROJECT)
    grammar = P.load_grammar(PROJECT)
    plan = P.plan(profiles["D73"], P.build_view(m["figures"]["q1_field"]),
                  {}, grammar, allow_p4=True)
    return I.build_ir(plan, profiles["D73"], claim_id="Q4.3")


class SynthesisRegistryTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="synth_registry_")
        self.root = Path(self.td.name)
        (self.root / "reports").mkdir()
        self.map = self.root / "reports" / "figure_map.json"
        self.map.write_text(json.dumps({
            "schema_version": 1,
            "figures": [{
                "figure_id": "f",
                "panels": [{
                    "panel_id": "p",
                    "claim_id": "Q4.3",
                    "synth": {"ir": _sample_ir()},
                }],
            }],
        }, ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        self.td.cleanup()

    def test_registry_is_derived_from_the_map(self):
        built = R.build(self.root)
        self.assertTrue(built["ok"], built["issues"])
        self.assertEqual(built["summary"]["entries"], 1)
        self.assertEqual(built["entries"][0]["based_on"], "D73")
        self.assertEqual(built["entries"][0]["claims"], ["Q4.3"])
        self.assertEqual(built["entries"][0]["sources"], ["figure_map"])

    def test_checker_requires_a_fresh_registry(self):
        missing = C.check(self.map)
        self.assertFalse(missing["ok"])
        self.assertTrue(any("缺少" in issue for issue in missing["issues"]))
        R.write_registry(self.root)
        self.assertTrue(C.check(self.map)["ok"])
        data = json.loads((self.root / R.REGISTRY_REL).read_text(encoding="utf-8"))
        data["entries"][0]["mark"] = "tampered"
        (self.root / R.REGISTRY_REL).write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")
        stale = C.check(self.map)
        self.assertFalse(stale["ok"])
        self.assertTrue(any("不一致" in issue for issue in stale["issues"]))

    def test_invalid_ir_is_not_registered(self):
        data = json.loads(self.map.read_text(encoding="utf-8"))
        data["figures"][0]["panels"][0]["synth"]["ir"]["id"] = "synth:bad"
        self.map.write_text(json.dumps(data, ensure_ascii=False),
                            encoding="utf-8")
        built = R.build(self.root)
        self.assertFalse(built["ok"])
        self.assertEqual(built["entries"], [])


if __name__ == "__main__":
    unittest.main()
