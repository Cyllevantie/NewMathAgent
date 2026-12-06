"""Exercise contract extensions against actual coordinates, rows and figure bindings."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from lib.problem_contract import floor, migrate_v2, validate
from lib.problem_contract.semantics import declared_features


class ContractV2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for rel in ("reports", "results", "config", "figures/data"):
            (self.root / rel).mkdir(parents=True)
        (self.root / "reports/MODEL.md").write_text("A moving domain with declared coordinates.", encoding="utf-8")
        self.contract = {
            "schema_version": 2, "problem_id": "moving-domain",
            "model_anchor": {"file": "reports/MODEL.md", "quote": "moving domain with declared coordinates"},
            "coordinates": [], "events": [], "delivery": [], "claims": [],
            "physical": [], "figures": [], "material_fields": ["xi"],
            "coordinate_fields": ["xi", "r"],
        }
        self.data = {"xi": {"value": [0, 0.5, 1], "unit": "1"},
                     "radius": {"value": [2, 1], "unit": "cm"},
                     "r": {"value": [[0, 1, 2], [0, 0.5, 1]], "unit": "cm"},
                     "t": [0, 1]}
        self.table = {"headers": ["time", 0, 1, 2, "surface"],
                      "rows": [[0, 10, 11, 12, 13], [1, 20, 21, None, 22]]}
        self.transform = {
            "expression": "u * length", "unit": "cm",
            "inputs": {"u": {"artifact": "results/values.json", "pointer": "/xi", "broadcast": "columns"},
                       "length": {"artifact": "results/values.json", "pointer": "/radius", "broadcast": "rows"}},
            "output": {"artifact": "results/values.json", "pointer": "/r"},
        }

    def write_json(self, rel, value):
        (self.root / rel).write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def save(self):
        self.write_json("reports/PROBLEM_CONTRACT.json", self.contract)
        self.write_json("results/values.json", self.data)
        self.write_json("results/table.json", self.table)

    def issues(self, stage="audit"):
        self.save()
        return validate(self.root, stage)

    def domain(self):
        entry = {"id": "domain-table", "artifact": "results/table.json", "system": "physical",
                 "axis_column": 1, "coordinate_columns": {"start": 2, "end": 4},
                 "surface_header": "surface", "blank": {"ratio": 1 / 6, "tolerance": 1e-8},
                 "domain_by_time": {"time": {"artifact": "results/values.json", "pointer": "/t"},
                                    "bounds": {"min": 0, "max": {"artifact": "results/values.json", "pointer": "/radius"}},
                                    "inside": "required", "outside": "blank"}}
        self.contract["coordinates"] = [entry]
        return entry

    def figure(self, field="r", kind="physical", unit="cm", transform=True):
        self.panel = {"panel_id": "c", "bundle": "field", "field_map": {"x": field},
                      "options": {"xlabel": "r / cm" if field == "r" else "coordinate ξ"}}
        self.write_json("reports/figure_map.json", {"figures": [{"figure_id": "profile", "panels": [self.panel]}]})
        np.savez(self.root / "figures/data/field.npz", xi=np.array([0, 0.5, 1]),
                 r=np.array(self.data["r"]["value"]))
        self.write_json("figures/DATA_MANIFEST.json", {"figures": {"field": {"data": {"fields": {
            "xi": {"unit": "1"}, "r": {"unit": "cm"}}}}}})
        entry = {"id": "profile-axis", "figure_id": "profile", "panel_id": "c",
                 "x_kind": kind, "x_field": field, "unit": unit,
                 "xlabel_equals": self.panel["options"]["xlabel"]}
        if transform:
            entry["transform"] = self.transform
        self.contract["figures"] = [entry]
        return entry

    def test_domain_checks_actual_blank_positions_and_surface_control(self):
        self.domain()
        self.assertEqual(self.issues(), [])
        self.table["rows"][1][1], self.table["rows"][1][3] = None, 20
        findings = self.issues()
        self.assertTrue(any(item["id"] == "domain-table.domain_by_time" for item in findings), findings)
        self.assertFalse(any(item["id"] == "domain-table.blank" for item in findings), findings)

    def test_domain_rejects_misaligned_times_and_nonfinite_bounds(self):
        self.domain()
        for times, bounds in (([1, 0], [2, 1]), ([0, 1], [2, float("nan")]), ([0], [2, 1])):
            with self.subTest(times=times, bounds=bounds):
                self.data["t"], self.data["radius"]["value"] = times, bounds
                self.assertTrue(any(item["id"].endswith("domain_by_time") for item in self.issues()))

    def test_domain_preserves_missing_rows_bool_and_short_cells(self):
        self.domain()
        for value in (None, True, "NaN", "inf"):
            with self.subTest(value=value):
                self.table["rows"][0][0] = value
                self.assertTrue(any(item["id"].endswith("domain_by_time") for item in self.issues()))
        self.table["rows"][0][0] = 0
        self.table["rows"][0] = [0, 10]
        self.assertTrue(any(item["id"].endswith("domain_by_time") for item in self.issues()))

    def test_domain_requires_declared_bounds_and_excludes_surface_column(self):
        entry = self.domain()
        del entry["domain_by_time"]["bounds"]["max"]
        self.assertTrue(any("bounds" in item["evidence"] for item in self.issues()))
        entry["domain_by_time"]["bounds"]["max"] = 2
        entry["coordinate_columns"]["end"] = 5
        self.assertTrue(any("surface_header" in item["evidence"] for item in self.issues()))

    def test_domain_accepts_explicit_coordinates_with_nonnumeric_column_labels(self):
        entry = self.domain()
        entry["blank"] = "allow"
        entry["domain_by_time"]["coordinates"] = {"artifact": "results/values.json", "pointer": "/r"}
        self.table["headers"][1:4] = ["node-a", "node-b", "node-c"]
        self.table["rows"][1][3] = 22
        self.assertEqual(self.issues(), [])

    def test_coordinate_transform_matches_actual_coordinate_values(self):
        self.contract["coordinates"] = [{"id": "mapped-coordinates", "artifact": "results/values.json",
            "system": "physical", "unit": "cm", "transform": self.transform,
            "coordinate_values": {"artifact": "results/values.json", "pointer": "/r/value"}}]
        self.assertEqual(self.issues(), [])
        self.contract["coordinates"][0]["coordinate_values"]["pointer"] = "/xi/value"
        self.assertTrue(any("实际坐标" in item["evidence"] for item in self.issues()))

    def test_correct_material_and_transformed_physical_axes_pass(self):
        self.figure()
        self.assertEqual(self.issues("figreview"), [])
        self.figure("xi", "material", "1", False)
        self.assertEqual(self.issues("figreview"), [])

    def test_native_physical_axis_does_not_require_a_transform(self):
        self.figure(transform=False)
        self.assertEqual(self.issues("figreview"), [])

    def test_material_data_cannot_be_relabelled_as_physical(self):
        entry = self.figure("xi", "physical", "cm", False)
        entry["mapping"] = "convert coordinates"
        self.assertTrue(any("单位" in item["evidence"] for item in self.issues("figreview")))

    def test_correct_metadata_does_not_exempt_an_incorrect_label(self):
        self.figure("xi", "material", "1", False)
        self.panel["options"]["xlabel"] = "physical radius r / cm"
        self.write_json("reports/figure_map.json", {"figures": [{"figure_id": "profile", "panels": [self.panel]}]})
        self.assertTrue(any("xlabel_equals" in item["evidence"] for item in self.issues("figreview")))

    def test_transform_checks_values_shape_and_explicit_broadcasting(self):
        self.figure()
        self.data["r"]["value"][1][1] = 900
        self.assertTrue(any("逐点表达式" in item["evidence"] for item in self.issues("figreview")))
        self.data["r"]["value"][1][1] = 0.5
        del self.transform["inputs"]["u"]["broadcast"]
        self.assertTrue(any("广播" in item["evidence"] for item in self.issues("figreview")))

    def test_transform_output_cannot_be_a_correct_but_unused_array(self):
        self.figure("xi", "material", "1", True)
        self.assertTrue(any("真实 x 绑定" in item["evidence"] for item in self.issues("figreview")))

    def test_transform_rejects_missing_values_bool_ragged_and_empty(self):
        self.figure()
        for values in ([None, 0.5, 1], [False, 0.5, 1], [], [[0], [1, 2]]):
            with self.subTest(values=values):
                self.data["xi"]["value"] = values
                self.assertTrue(any(item["id"].endswith("axis_semantics") for item in self.issues("figreview")))

    def test_transform_requires_independent_output_unit(self):
        self.figure()
        del self.data["r"]["unit"]
        findings = self.issues("figreview")
        self.assertTrue(any(item.get("status") == "UNVERIFIED" for item in findings), findings)

    def test_v1_and_migration_do_not_enable_new_checks(self):
        entry = self.domain()
        del entry["domain_by_time"]
        self.table["rows"][1][1], self.table["rows"][1][3] = None, 20
        self.contract["schema_version"] = 1
        self.assertEqual(self.issues(), [])
        self.contract = migrate_v2(self.contract)
        self.assertEqual(self.contract["schema_version"], 2)
        self.assertNotIn("domain_by_time", self.contract["coordinates"][0])
        self.assertEqual(self.issues(), [])
        self.assertTrue(all(not item["applicable"] for item in declared_features(self.contract, "audit")))

    def test_migration_is_a_copy_and_rejects_preexisting_v2_fields(self):
        self.domain()
        self.contract["schema_version"] = 1
        with self.assertRaises(ValueError):
            migrate_v2(self.contract)
        del self.contract["coordinates"][0]["domain_by_time"]
        upgraded = migrate_v2(self.contract)
        upgraded["coordinates"][0]["unit"] = "cm"
        self.assertNotIn("unit", self.contract["coordinates"][0])

    def test_existing_x_kind_does_not_activate_axis_extension_on_migration(self):
        entry = self.figure("xi", "material", "1", False)
        del entry["unit"], entry["xlabel_equals"]
        self.contract["schema_version"] = 1
        self.contract = migrate_v2(self.contract)
        self.assertEqual(self.issues("figreview"), [])
        self.assertFalse(declared_features(self.contract, "figreview")[0]["applicable"])

    def test_v2_axis_fields_cannot_be_hidden_by_version_downgrade(self):
        self.figure("xi", "material", "1", False)
        self.contract["schema_version"] = 1
        self.assertTrue(any(item["id"].endswith("version") for item in self.issues("figreview")))
        with self.assertRaises(ValueError):
            migrate_v2(self.contract)

    def test_axis_missing_expected_label_and_malformed_panel_are_findings(self):
        entry = self.figure("xi", "material", "1", False)
        del entry["xlabel_equals"]
        self.assertTrue(any("xlabel_equals" in item["evidence"] for item in self.issues("figreview")))
        entry["xlabel_equals"] = "coordinate ξ"
        self.panel["field_map"] = []
        self.write_json("reports/figure_map.json", {"figures": [{"figure_id": "profile", "panels": [self.panel]}]})
        self.assertTrue(any("field_map" in item["evidence"] for item in self.issues("figreview")))

    def test_unknown_version_is_unverified_and_does_not_run_semantics(self):
        self.domain()
        for version in (3, True, "2", None):
            with self.subTest(version=version):
                self.contract["schema_version"] = version
                self.save()
                with mock.patch("lib.problem_contract.core.run", side_effect=AssertionError("must not run")):
                    findings = validate(self.root, "audit")
                self.assertEqual(findings[0].get("status"), "UNVERIFIED")
                (self.root / "config/problem_contract.json").write_text("{}", encoding="utf-8")
                self.assertEqual(floor(self.root, "audit")["status"], "UNVERIFIED")

    def test_version_deletion_cannot_hide_declared_extensions(self):
        self.domain()
        self.contract["schema_version"] = 1
        self.assertTrue(any(item["id"].endswith("version") for item in self.issues()))

    def test_csv_header_and_sidecar_units_and_unit_normalization(self):
        from lib.problem_contract.semantics import _reference, check_transform
        (self.root / "results/energy.csv").write_text(
            "Entity,Energy (MWh),Bare\nA,12.5,3\nB,15.0,4\n", encoding="utf-8"
        )
        (self.root / "results/sidecar.csv").write_text(
            "Entity,Diffusivity\nA,0.5\nB,0.8\n", encoding="utf-8"
        )
        (self.root / "results/sidecar.csv.units.json").write_text(
            json.dumps({"Diffusivity": r"\mathrm{m}^2/\mathrm{s}"}), encoding="utf-8"
        )
        vals, unit = _reference(self.root, {"artifact": "results/energy.csv", "column": 2})
        self.assertEqual(vals, ["12.5", "15.0"])
        self.assertEqual(unit, "MWh")
        _, bare_unit = _reference(self.root, {"artifact": "results/energy.csv", "column": 3})
        self.assertIsNone(bare_unit)

        vals2, unit2 = _reference(self.root, {"artifact": "results/sidecar.csv", "column": 2})
        self.assertEqual(vals2, ["0.5", "0.8"])
        self.assertEqual(unit2, "m2/s")

        tr_ok = {
            "expression": "d * 1.0",
            "unit": "m²/s",
            "inputs": {"d": {"artifact": "results/sidecar.csv", "column": 2, "unit": "m^2/s"}},
            "output": {"artifact": "results/sidecar.csv", "column": 2},
        }
        _, out_u = check_transform(self.root, tr_ok)
        self.assertEqual(out_u, "m2/s")

        tr_bad = {
            "expression": "e * 1.0",
            "unit": "kWh",
            "inputs": {"e": {"artifact": "results/energy.csv", "column": 2}},
            "output": {"artifact": "results/energy.csv", "column": 2},
        }
        with self.assertRaisesRegex(ValueError, "不一致"):
            check_transform(self.root, tr_bad)


if __name__ == "__main__":
    unittest.main()
