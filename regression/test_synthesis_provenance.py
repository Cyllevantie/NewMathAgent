"""Check synthesized literals at their actual numeric and label use sites."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills/research-figures/director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import schematic_ir as S  # noqa: E402
import synthesis_ir as I  # noqa: E402
import render_synth as R  # noqa: E402
import check_figure_map as F  # noqa: E402
from check_common import Report  # noqa: E402
from regression.test_source_certification import save_locked_fixture  # noqa: E402


def _ir(mark, bindings, *, based_on="D69", family="line"):
    payload = {"based_on": based_on, "family": family, "bundle": "",
               "mark": mark, "bindings": bindings, "ops": []}
    return {"schema_version": 1, "id": f"synth:{family}:{I._hash(payload)}",
            **payload}


def _literal(value, **metadata):
    return {"kind": "literal", "value": value, **metadata}


class SynthesisProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="synth_provenance_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "request").mkdir()
        save_locked_fixture(self.root, {"x": [0, 1], "y": [110, 120]},
                            {"x": "s", "y": "cm"}, {"results.json": {
                                "x": {"value": [0, 1], "unit": "s"},
                                "y": {"value": [110, 120], "unit": "cm"}}})

    def empirical(self, key, value, unit):
        return _literal(value, literal_kind="empirical", unit=unit,
                        source={"artifact": "results.json", "pointer": "/" + key})

    def xy(self, **overrides):
        bindings = {"x": self.empirical("x", [0, 1], "s"),
                    "y": self.empirical("y", [110, 120], "cm")}
        bindings.update(overrides)
        return _ir({"type": "xy", "x": "x", "y": "y"}, bindings)

    def test_renaming_numeric_bindings_to_labels_does_not_change_their_roles(self):
        ir = _ir({"type": "xy", "x": "labels", "y": "categories"}, {
            "labels": _literal([0, 1], literal_kind="label"),
            "categories": _literal([900, 950], literal_kind="label"),
        })
        self.assertFalse(I.validate_ir(ir)["ok"])
        self.assertTrue(I.check_ir_literals(ir, self.root))
        with self.assertRaises(I.SynthesisError):
            I.export_rows(ir, self.root)
        with self.assertRaises(I.SynthesisError):
            R.draw_ir(None, None, ir, self.root)

    def test_geometry_template_does_not_exempt_numeric_xy_values(self):
        ir = self.xy(y=_literal([900, 950]))
        ir["based_on"] = "D98"
        self.assertTrue(I.check_ir_literals(ir, self.root))

    def test_numeric_use_overrides_a_label_use_of_the_same_binding(self):
        ir = _ir({"type": "dot_rank", "labels": "shared", "values": "shared"},
                 {"shared": _literal([1, 2], literal_kind="label")}, family="category")
        self.assertEqual(I.literal_roles(ir)["shared"], "empirical")
        self.assertTrue(I.check_ir_literals(ir, self.root))

    def test_matching_empirical_sources_export_the_verified_values(self):
        ir = self.xy()
        self.assertTrue(I.validate_ir(ir)["ok"])
        self.assertEqual(I.check_ir_literals(ir, self.root), [])
        self.assertEqual(I.export_rows(ir, self.root),
                         (["x", "y"], [[0.0, 110.0], [1.0, 120.0]]))

    def test_changed_empirical_value_shape_or_unit_is_rejected(self):
        for value, unit in (([900, 950], "cm"), ([110], "cm"), ([110, 120], "m")):
            with self.subTest(value=value, unit=unit):
                ir = self.xy(y=self.empirical("y", value, unit))
                with self.assertRaises(I.SynthesisError):
                    I.export_rows(ir, self.root)

    def test_reference_line_needs_provenance_at_the_draw_entry(self):
        ir = self.xy(reference=_literal(950))
        self.assertTrue(any("reference" in issue
                            for issue in I.check_ir_literals(ir, self.root)))
        with self.assertRaises(I.SynthesisError):
            R.draw_ir(None, None, ir, self.root)

    def test_question_reference_line_and_numeric_reuse_have_distinct_roles(self):
        (self.root / "request/problem.md").write_text("参考线为10 cm。", encoding="utf-8")
        reference = _literal(10, literal_kind="constant", unit="cm",
                             source={"file": "request/problem.md", "quote": "参考线为10 cm。"})
        ir = self.xy(reference=reference)
        self.assertTrue(I.validate_ir(ir)["ok"])
        self.assertEqual(I.check_ir_literals(ir, self.root), [])
        ir["mark"]["y"] = "reference"
        self.assertTrue(I.check_ir_literals(ir, self.root))

    def test_map_gate_checks_the_same_synth_numeric_sources(self):
        for ir, rejected in ((self.xy(), False), (self.xy(y=_literal([900, 950])), True)):
            with self.subTest(rejected=rejected):
                report = Report("figure_map")
                F._check_binding({"atlas": "custom:" + ir["id"], "synth": {"ir": ir}},
                                 {}, "panel", pool={}, manifest={}, project_root=self.root,
                                 report=report, counts={})
                findings = [x for x in report.issues if x["code"] == "panel_literal_provenance"]
                self.assertEqual(bool(findings), rejected, findings)

    def test_actual_category_labels_remain_legal(self):
        ir = _ir({"type": "dot_rank", "labels": "names", "values": "values"}, {
            "names": _literal(["甲", "乙"], literal_kind="label"),
            "values": self.empirical("y", [110, 120], "cm"),
        }, family="category")
        self.assertTrue(I.validate_ir(ir)["ok"])
        self.assertEqual(I.check_ir_literals(ir, self.root), [])
        header, rows = I.export_rows(ir, self.root)
        self.assertEqual(header, ["label", "value", "low", "high"])
        self.assertEqual(len(rows), 2)

    def test_threshold_literal_is_allowed_only_at_the_actual_level_slot(self):
        ir = _ir({"type": "field", "x": "x", "y": "y", "z": "z", "level": "cut"}, {
            "x": {"kind": "field", "name": "x"},
            "y": {"kind": "field", "name": "y"},
            "z": {"kind": "field", "name": "z"},
            "cut": _literal(0.15),
        }, family="field3d")
        self.assertEqual(I.check_ir_literals(ir, self.root), [])
        ir["mark"]["x"] = "cut"
        self.assertTrue(I.check_ir_literals(ir, self.root))

    def test_sourced_question_threshold_is_verified(self):
        (self.root / "request/problem.md").write_text("threshold 0.15 cm", encoding="utf-8")
        ir = _ir({"type": "field", "level": "cut"}, {
            "cut": _literal(0.15, literal_kind="constant", unit="cm",
                            source={"artifact": "request/problem.md", "quote": "threshold 0.15 cm"}),
        }, family="field3d")
        self.assertEqual(I.check_ir_literals(ir, self.root), [])
        ir["bindings"]["cut"]["value"] = 0.9
        self.assertTrue(I.check_ir_literals(ir, self.root))

    def test_pure_schematic_geometry_remains_legal(self):
        ir = S.build_schematic("cylinder_assembly", template="D101", claim_id="demo")
        self.assertTrue(I.validate_ir(ir)["ok"])
        self.assertEqual(I.check_ir_literals(ir, self.root), [])
        self.assertEqual(I.export_rows(ir, self.root), (["kind"], [["cylinder_assembly"]]))

    def test_direct_materialize_requires_numeric_provenance_by_default(self):
        with self.assertRaises(ValueError):
            I.materialize(_literal([900, 950]), self.root)
        values = I.materialize(self.empirical("y", [110, 120], "cm"), self.root)
        self.assertEqual(values["value"], [110, 120])

    def test_verified_xy_renders_to_a_temporary_png(self):
        output = self.root / "verified.png"
        result = R.render_ir(self.xy(), self.root, output)
        self.assertEqual(result["mark"], "xy")
        self.assertGreater(output.stat().st_size, 1000)

    def test_render_rejects_unverified_values_before_creating_the_output(self):
        output = self.root / "rejected.png"
        with self.assertRaises(I.SynthesisError):
            R.render_ir(self.xy(y=_literal([900, 950])), self.root, output)
        self.assertFalse(output.exists())

    def test_static_validation_preserves_malformed_ir_diagnostics(self):
        for mark, bindings in (([], {}), ({"type": "xy"}, [])):
            ir = {"schema_version": 1, "id": "synth:test", "mark": mark,
                  "bindings": bindings}
            self.assertFalse(I.validate_ir(ir)["ok"])


if __name__ == "__main__":
    unittest.main()
