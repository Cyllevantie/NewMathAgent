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

if str(DIRECTOR.parent) not in sys.path:
    sys.path.insert(0, str(DIRECTOR.parent))

from director import build_specs as B  # noqa: E402
import build_synth_registry as R  # noqa: E402
import check_synthesis_registry as C  # noqa: E402
import synthesis_ir as I  # noqa: E402
import synthesis_planner as P  # noqa: E402


def _sample_ir() -> dict:
    profile = P.load_profiles(PROJECT)["D73"]
    view = P.build_view({
        "figure_id": "sample",
        "fields": {
            "distance": {"shape": [4], "roles": ["spatial"], "unit": "cm"},
            "time": {"shape": [5], "roles": ["time"], "unit": "s"},
            "temperature": {"shape": [5, 4], "roles": ["value"], "unit": "°C"},
        },
        "structures": [{"kind": "grid", "x": "distance", "y": "time",
                        "value": "temperature"}],
    })
    plan = P.plan(profile, view, {}, P.load_grammar(PROJECT), allow_p4=True)
    return I.build_ir(plan, profile, claim_id="C1")


class SynthesisRegistryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="synth_registry_")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "reports").mkdir()
        self.map = self.root / "reports" / "figure_map.json"
        self.map.write_text(json.dumps({
            "schema_version": 1,
            "figures": [{
                "figure_id": "f",
                "panels": [{
                    "panel_id": "p",
                    "claim_id": "C1",
                    "synth": {"ir": _sample_ir()},
                }],
            }],
        }, ensure_ascii=False), encoding="utf-8")

    def test_registry_is_derived_from_the_map(self):
        built = R.build(self.root)
        self.assertTrue(built["ok"], built["issues"])
        self.assertEqual(built["summary"]["entries"], 1)
        self.assertEqual(built["entries"][0]["based_on"], "D73")
        self.assertEqual(built["entries"][0]["claims"], ["C1"])
        self.assertEqual(built["entries"][0]["sources"], ["figure_map"])

    def test_spec_cli_registers_the_current_map_before_rendering(self):
        mapping = json.loads(self.map.read_text(encoding="utf-8"))
        figure = mapping["figures"][0]
        figure["primary_claim"] = "C1"
        panel = figure["panels"][0]
        panel.update({"atlas": "custom:" + panel["synth"]["ir"]["id"],
                      "role": "hero", "why": "覆盖核心数据的结构。"})
        self.map.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
        claims = self.root / "reports" / "CLAIMS.json"
        claims.write_text(json.dumps({"claims": [{"claim_id": "C1"}]}), encoding="utf-8")
        specs = self.root / "figures" / "spec"
        args = ["--map", str(self.map), "--claims", str(claims), "--out", str(specs)]
        self.assertEqual(B.main(args), 0)
        self.assertTrue((specs / "f.json").is_file())
        self.assertTrue(C.check(self.map)["ok"])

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
