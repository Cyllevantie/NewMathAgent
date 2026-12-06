"""Numeric bindings keep their values, shape, units and declared source."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills/research-figures"
for path in (PROJECT, SKILL, SKILL / "director", SKILL / "data-figures/scripts"):
    sys.path.insert(0, str(path))

from lib.visualization.provenance import check_literals, read_reference
from director import bind_panel as B, custom_panels as C
from director import check_figure_map as F
from director.check_common import Report
import derive_views
from regression.test_source_certification import save_locked_fixture


class BindingProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "request").mkdir()
        self.bundle = {"v": np.array([110., 120.]), "x": np.array([0., 1.]),
                       "z": np.array([[1., 2.], [3., 4.]])}
        self.manifest = save_locked_fixture(self.root, self.bundle, {"v": "h", "x": "cm", "z": "K"}, {
            "results/audited.json": {"reference": {"value": 110., "unit": "h"},
                                      "without_unit": [110., 120.]}})
        self.write("request/constants.json", {"threshold": {"value": 10., "unit": "cm"}})
        (self.root / "request/problem.md").write_text("阈值为10 cm，最大长度110 cm。", encoding="utf-8")

    def write(self, rel, value):
        (self.root / rel).write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def literal(self, value=None, **changes):
        spec = {"literal": [110., 120.] if value is None else value,
                "literal_kind": "empirical", "unit": "h",
                "source": {"bundle": "b1", "field": "v"}}
        spec.update(changes)
        return spec

    def bind(self, value):
        return C.bind_custom("custom:ablation", {
            "categories": {"literal": ["a", "b"]}, "values": value}, self.bundle, root=self.root)

    def gate(self, field_map, atlas="custom:ablation", **extra):
        panel = {"atlas": atlas, "claim_id": "C1", "bundle": "b1", "field_map": field_map}
        panel.update(extra)
        report = Report("figure_map")
        F._check_binding(panel, {"absorbed_bundles": ["b1"]}, "a", pool={},
                         manifest=self.manifest, project_root=self.root, report=report,
                         counts={"panels_with_field_map": 0})
        return [x for x in report.issues if x["code"] == "panel_literal_provenance"]

    def test_matching_empirical_literal_and_labels_bind(self):
        self.assertEqual(self.bind(self.literal())["values"], [110., 120.])
        self.assertEqual(self.gate({"categories": {"literal": ["a", "b"]},
                                    "values": self.literal()}), [])

    def test_changed_values_are_detected_by_bind_and_gate(self):
        bad = self.literal([900., 950.])
        with self.assertRaisesRegex(ValueError, "实际值/形状"):
            self.bind(bad)
        self.assertTrue(self.gate({"categories": "x", "values": bad}))

    def test_untyped_and_relabelled_empirical_literals_are_rejected(self):
        for bad in ({"literal": [900., 950.]},
                    self.literal(literal_kind="constant"), self.literal(literal_kind="label")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.bind(bad)
            self.assertTrue(self.gate({"categories": "x", "values": bad}))

    def test_raw_numeric_values_do_not_bypass_literal_check(self):
        for bad in ([900., 950.], 900., np.array([900., 950.])):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "实证数值"):
                self.bind(bad)

    def test_raw_nested_series_values_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "实证数值"):
            C.bind_custom("custom:profile", {"x": "x", "series": {
                "x": "x", "y": [[900., 950.]], "label": ["a"]}}, self.bundle)

    def test_nested_name_labels_cannot_downgrade_empirical_role(self):
        bad = {"series": {"dict": {"labels": {"literal": [900., 950.]}}}}
        self.assertTrue(check_literals(bad, B.field_roles("D69"), root=self.root))

    def test_legitimate_series_labels_and_fields_remain_valid(self):
        result = C.bind_custom("custom:profile", {"x": "x", "series": {
            "x": "x", "y": ["v"], "label": {"literal": ["a"], "literal_kind": "label"}}}, self.bundle)
        self.assertEqual(result["series"]["label"], ["a"])

    def test_shape_and_unit_mismatch_are_rejected(self):
        for bad in (self.literal([[110., 120.]]), self.literal(unit="K")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.bind(bad)

    def test_self_reported_source_unit_is_not_evidence(self):
        bad = self.literal(source={"artifact": "results/audited.json",
                                   "pointer": "/without_unit", "unit": "h"})
        with self.assertRaisesRegex(ValueError, "来源未登记单位"):
            self.bind(bad)

    def test_given_json_constant_is_verified(self):
        value = {"literal": 10., "literal_kind": "constant", "unit": "cm",
                 "source": {"artifact": "request/constants.json", "pointer": "/threshold"}}
        self.assertEqual(check_literals({"level": value}, C.field_roles("custom:threshold_timeline"), root=self.root), [])
        value["literal"] = 11.
        self.assertTrue(check_literals({"level": value}, B.field_roles("D02"), root=self.root))

    def test_chinese_quote_constant_and_full_number_boundary(self):
        source = {"file": "request/problem.md", "quote": "阈值为10 cm"}
        value = {"literal": 10., "literal_kind": "constant", "unit": "cm", "source": source}
        self.assertEqual(check_literals({"level": value}, B.field_roles("D02"), root=self.root), [])
        source["quote"] = "最大长度110 cm"
        self.assertTrue(check_literals({"level": value}, B.field_roles("D02"), root=self.root))

    def test_computed_result_cannot_be_registered_as_given_constant(self):
        value = {"literal": 10., "literal_kind": "constant", "unit": "cm",
                 "source": {"artifact": "figures/DATA_MANIFEST.json", "pointer": "/threshold"}}
        self.assertTrue(check_literals({"level": value}, B.field_roles("D02"), root=self.root))

    def test_geometry_and_given_threshold_keep_compatible_literals(self):
        self.assertEqual(check_literals({"R": {"literal": 30.}}, B.field_roles("D100")), [])
        self.assertEqual(check_literals({"level": {"literal": .15}}, B.field_roles("D02")), [])

    def test_table_numbers_cannot_be_hidden_as_labels(self):
        with self.assertRaises(ValueError):
            C.bind_custom("custom:table", {"columns": {"literal": ["case", "result"]},
                "rows": {"literal": [["a", 900]], "literal_kind": "label"}}, {})

    def test_ordinary_binder_enforces_provenance(self):
        field_map = {"x": self.literal([0., 1.], unit="cm", source={"bundle": "b1", "field": "x"}),
                     "y": "x", "z": "z"}
        result = B.bind_panel(PROJECT, "D01", field_map, self.bundle, data_root=self.root)
        self.assertEqual(result["x"], [0., 1.])
        field_map["x"]["literal"] = [900., 950.]
        with self.assertRaises(ValueError):
            B.bind_panel(PROJECT, "D01", field_map, self.bundle, data_root=self.root)

    def test_derived_values_are_recomputed_and_checked(self):
        derive_views.derive(self.root, "slice", "slice", "b1:v", {"stop": 1})
        value = self.literal([110.], source={"bundle": "derived/slice", "field": "value"})
        self.assertEqual(self.bind(value)["values"], [110.])
        np.savez(self.root / "figures/data/derived/slice.npz", value=np.array([900.]))
        with self.assertRaisesRegex(ValueError, "output_hash|重跑结果"):
            self.bind(value)

    def test_literal_metadata_is_not_misread_as_bundle_field_names(self):
        self.assertEqual(F._field_names(self.literal()), [])

    def test_data_options_cannot_supply_unreferenced_empirical_values(self):
        with self.assertRaisesRegex(ValueError, "实证数值"):
            B.bind_panel(PROJECT, "D28", {"resolution": "x", "values": "v"},
                         self.bundle, options={"reference": 950.})
        with self.assertRaises(ValueError):
            B.bind_options(PROJECT, "D28", {"reference": self.literal(
                110., source={"artifact": "request/constants.json", "pointer": "/missing"})}, data_root=self.root)

    def test_correct_data_option_and_visual_options_remain_usable(self):
        options = B.bind_options(PROJECT, "D28", {"reference": self.literal(
            110., source={"artifact": "results/audited.json", "pointer": "/reference"}),
            "linewidth": 1.2}, data_root=self.root)
        self.assertEqual(options["reference"], 110.)
        self.assertEqual(options["linewidth"], 1.2)

    def test_custom_reference_option_requires_a_source(self):
        with self.assertRaisesRegex(ValueError, "实证数值"):
            C.bind_options("custom:convergence", {"reference": 950.}, root=self.root)

    def test_gate_checks_options_and_kwargs_data_channels(self):
        for channel in ("options", "kwargs"):
            with self.subTest(channel=channel):
                issues = self.gate({"resolution": "x", "values": "v"}, atlas="D28",
                                   **{channel: {"reference": 950.}})
                self.assertTrue(issues)

    def test_unknown_source_units_do_not_certify_dimensionless_derivations(self):
        self.manifest["figures"]["b1"]["data"]["fields"]["v"] = {}
        self.write("figures/DATA_MANIFEST.json", self.manifest)
        derive_views.derive(self.root, "normalized", "normalize", "b1:v", {})
        with self.assertRaisesRegex(ValueError, "缺独立登记的单位"):
            read_reference(self.root, {"bundle": "derived/normalized", "field": "value"})

    def test_ratio_requires_matching_independent_source_units(self):
        derive_views.derive(self.root, "ratio", "ratio", "b1:v", {"other": "b1:x"})
        with self.assertRaisesRegex(ValueError, "两端单位不一致"):
            read_reference(self.root, {"bundle": "derived/ratio", "field": "value"})

    def test_source_path_cannot_escape_workspace(self):
        with self.assertRaises(ValueError):
            read_reference(self.root, {"artifact": "../outside.json"})

    def test_provenance_normalizes_equivalent_unit_spellings_only(self):
        from lib.visualization.provenance import _unit
        self.assertIsNone(_unit(None))
        self.assertEqual(_unit("m^2/s"), _unit("m² / s"))
        self.assertEqual(_unit(r"\mathrm{m}^2/\mathrm{s}"), _unit("m²/s"))
        self.assertNotEqual(_unit("kWh"), _unit("MWh"))


if __name__ == "__main__":
    unittest.main()
