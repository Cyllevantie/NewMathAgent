"""Reproduce the saved coordinate case and run a small source-to-submission chain."""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from lib.problem_contract.core import report as contract_report
from lib.result_contract.core import audit, build, export
from lib.visualization.provenance import check_literals
from regression.test_delivery import make_workspace
from regression.test_source_certification import figure_lock, studio
from regression.test_workflow import load_server

PROJECT = Path(__file__).resolve().parents[1]
FIXTURE = PROJECT / "regression/fixtures/stage7_coordinate"
sys.path.insert(0, str(PROJECT / "skills/research-figures/director"))
from custom_panels import bind_custom


def write_json(root, rel, value):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def lock_field(root, bundle, data, sources):
    studio.save_data(root, bundle, {key: np.array(value["value"]) for key, value in data.items()},
                     claims=["C1"], sources=sources,
                     structures=[{"kind": "series", "x": "t_h", "y": "radius"}],
                     field_roles={key: ["coordinate" if key in {"xi", "r", "t_h"} else "value"] for key in data},
                     units={key: value["unit"] for key, value in data.items()})


class SavedCoordinateCaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for rel in ("config", "reports", "results"):
            (self.root / rel).mkdir()
        shutil.copyfile(PROJECT / "config/visualization.json", self.root / "config/visualization.json")
        (self.root / "reports/model.md").write_text("A field uses material or physical coordinates.", encoding="utf-8")
        write_json(self.root, "reports/CLAIMS.json", {"schema_version": 2, "claims": [
            {"claim_id": "C1", "statement": "Synthetic moving domain."}]})
        self.data = {"xi": {"value": [0, 0.5, 1], "unit": "1"},
                     "t_h": {"value": [0, 1], "unit": "h"},
                     "radius": {"value": [2, 1], "unit": "cm"},
                     "r": {"value": [[0, 1, 2], [0, 0.5, 1]], "unit": "cm"},
                     "C_field": {"value": [[10, 11, 12], [20, 21, 22]], "unit": "kg/kg"}}
        write_json(self.root, "results/field.json", self.data)
        lock_field(self.root, "q4_field", self.data, ["results/field.json"])
        case = json.loads((FIXTURE / "panel.json").read_text(encoding="utf-8"))
        self.figure = {"figure_id": case["figure_id"], "panels": [copy.deepcopy(case["panel"])]}
        self.panel = self.figure["panels"][0]
        self.entry = {"id": "field-axis", "figure_id": self.figure["figure_id"], "panel_id": "c",
                      "x_kind": "physical", "x_field": "xi", "unit": "cm",
                      "xlabel_equals": self.panel["options"]["xlabel"]}
        self.contract = {"schema_version": 2, "problem_id": "coordinate-case",
                         "model_anchor": {"file": "reports/model.md", "quote": "material or physical coordinates"},
                         "material_fields": ["xi"], "coordinate_fields": ["xi", "r"], "figures": [self.entry]}

    def report(self):
        write_json(self.root, "reports/figure_map.json", {"figures": [self.figure]})
        write_json(self.root, "reports/PROBLEM_CONTRACT.json", self.contract)
        return contract_report(self.root, "figreview")

    def test_saved_xi_as_physical_label_fails_even_with_valid_data_lock(self):
        self.assertEqual(figure_lock.verify_one(self.root, "q4_field", check_meta=False), [])
        result = self.report()
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any(item["id"] == "field-axis.axis_semantics" for item in result["issues"]))
        self.assertTrue((FIXTURE / "original.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    def test_correct_material_coordinate_is_a_valid_control(self):
        self.entry.update(x_kind="material", unit="1", xlabel_equals="材料坐标 ξ")
        self.panel["options"]["xlabel"] = "材料坐标 ξ"
        self.assertEqual(self.report()["status"], "PASS")

    def test_actual_radius_transform_is_a_valid_control_and_wrong_values_fail(self):
        self.panel["field_map"]["x"] = "r"
        self.panel["fields"].append("r")
        self.panel["options"]["xlabel"] = "物理半径 r / cm"
        self.entry.update(x_field="r", xlabel_equals=self.panel["options"]["xlabel"])
        self.entry["transform"] = {
            "expression": "xi * radius", "unit": "cm",
            "inputs": {"xi": {"artifact": "results/field.json", "pointer": "/xi", "broadcast": "columns"},
                       "radius": {"artifact": "results/field.json", "pointer": "/radius", "broadcast": "rows"}},
            "output": {"bundle": "q4_field", "field": "r"}}
        self.assertEqual(self.report()["status"], "PASS")
        self.entry["transform"]["expression"] = "xi"
        self.assertEqual(self.report()["status"], "FAIL")

    def test_four_lock_drifts_are_checked_separately_from_axis_semantics(self):
        self.entry.update(x_kind="material", unit="1", xlabel_equals="材料坐标 ξ")
        self.panel["options"]["xlabel"] = "材料坐标 ξ"
        names = ("q4_factor", "q4_field", "q4_material", "q4_shrinkage")
        for name in names:
            if name != "q4_field":
                lock_field(self.root, name, self.data, ["results/field.json"])
        manifest_path = self.root / "figures/DATA_MANIFEST.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for name in names:
            manifest["figures"][name]["fields"]["radius"]["roles"].append("auxiliary")
        write_json(self.root, "figures/DATA_MANIFEST.json", manifest)
        self.assertEqual(self.report()["status"], "PASS")
        for name in names:
            findings = figure_lock.verify_one(self.root, name, check_meta=False)
            self.assertTrue(any(item.get("kind") == "data" for item in findings), (name, findings))
        log = (FIXTURE / "checks.log").read_text(encoding="utf-8")
        self.assertEqual(log.count("[lock:data]"), 4)


PROGRAM = '''import json
from pathlib import Path
data = json.loads(Path("input.json").read_text())
xi, radius = data["xi"], data["radius"]
r = [[x * size for x in xi] for size in radius]
field = [[10 if x <= size else None for x in data["physical_x"]] for size in radius]
Path("smoke-result.json").write_text(json.dumps({"metric": sum(radius), "r": r,
    "table": {"headers": ["time"] + data["physical_x"],
              "rows": [[t] + row for t, row in zip(data["times"], field)]}}))
'''


class SmallPipelineTests(unittest.TestCase):
    def setUp(self):
        self.root = make_workspace()
        self.addCleanup(shutil.rmtree, self.root)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name) / "submission"
        write_json(self.root, "input.json", {"xi": [0, 0.5, 1], "radius": [2, 1],
                                             "physical_x": [0, 1, 2], "times": [0, 1]})
        (self.root / "code/run_all.py").write_text(PROGRAM, encoding="utf-8")
        (self.root / "运行说明.md").write_text("python run_all.py --smoke", encoding="utf-8")
        write_json(self.root, "results/metric-spec.json", {
            "schema_version": 1, "problem_id": "small-pipeline", "run_id": "small-case",
            "inputs": ["input.json"], "scripts": ["code/run_all.py"],
            "metrics": [{"id": "radius_sum", "label": "sum", "unit": "cm", "scenario": "small",
                         "source": "smoke-result.json", "pointer": "/metric", "precision": 2}]})
        self.manifest = json.loads((self.root / "reports/SUBMISSION_MANIFEST.json").read_text(encoding="utf-8"))
        self.manifest["items"].append({"path": "input.json", "source": "input.json", "desc": "small case"})
        self.manifest["smoke"] = {"schema_version": 1,
                                  "manual": {"file": "运行说明.md", "quote": "python run_all.py --smoke"},
                                  "command": ["{python}", "run_all.py", "--smoke"],
                                  "expected": [{"artifact": "smoke-result.json", "pointer": "/metric", "value": 3},
                                               {"artifact": "smoke-result.json", "pointer": "/r", "value": [[0, 1, 2], [0, 0.5, 1]]},
                                               {"artifact": "smoke-result.json", "pointer": "/table/rows", "value": [[0, 10, 10, 10], [1, 10, 10, None]]}]}

    def collect(self, final=True):
        write_json(self.root, "reports/SUBMISSION_MANIFEST.json", self.manifest)
        server = load_server(self.root)
        server._submission_dir = lambda: self.out
        return server, server._real_collect_outputs(final=final)

    def test_legacy_manifest_does_not_start_an_execution(self):
        del self.manifest["smoke"]
        with mock.patch("lib.delivery.smoke.smoke", side_effect=AssertionError("legacy must not run")):
            server, success = self.collect()
        self.assertTrue(success, server.log.call_args_list)

    def test_intermediate_package_does_not_execute_a_declared_smoke(self):
        with mock.patch("lib.delivery.smoke.smoke", side_effect=AssertionError("intermediate must not run")):
            server, success = self.collect(final=False)
        self.assertTrue(success, server.log.call_args_list)

    def test_wrong_final_result_prevents_chain_completion(self):
        (self.root / "code/run_all.py").write_text(PROGRAM.replace("sum(radius)", "sum(radius) + 1"), encoding="utf-8")
        server, success = self.collect()
        self.assertFalse(success)
        result = json.loads((self.root / "reports/DELIVERY_CHECK.json").read_text(encoding="utf-8"))
        self.assertEqual(result["smoke"]["status"], "FAIL")
        self.assertTrue(any("独立运行未通过" in str(call) for call in server.log.call_args_list))

    def test_declared_but_unverified_smoke_also_prevents_completion(self):
        self.manifest["smoke"] = None
        server, success = self.collect()
        self.assertFalse(success)
        result = json.loads((self.root / "reports/DELIVERY_CHECK.json").read_text(encoding="utf-8"))
        self.assertEqual(result["smoke"]["status"], "UNVERIFIED")

    def test_registry_binding_contract_and_independent_submission_run(self):
        subprocess.run([sys.executable, "-B", "code/run_all.py", "--smoke"], cwd=self.root, check=True)
        registry = build(self.root)
        export(self.root)
        self.assertEqual(registry["metrics"]["radius_sum"]["display"], "3.00")
        self.assertEqual(audit(self.root, validation=False), [])
        (self.root / "config").mkdir(exist_ok=True)
        shutil.copyfile(PROJECT / "config/visualization.json", self.root / "config/visualization.json")
        write_json(self.root, "reports/CLAIMS.json", {"schema_version": 2, "claims": [
            {"claim_id": "C1", "statement": "Radius sum for a small case."}]})
        studio.save_data(self.root, "summary", {"x": np.array([0.]), "v": np.array([3.])},
                         claims=["C1"], sources=["input.json", "smoke-result.json"],
                         structures=[{"kind": "series", "x": "x", "y": "v"}],
                         field_roles={"x": ["coordinate"], "v": ["value"]}, units={"x": "1", "v": "cm"})
        literal = {"literal": [3.], "literal_kind": "empirical", "unit": "cm",
                   "source": {"bundle": "summary", "field": "v"}}
        mapping = {"categories": {"literal": ["sum"]}, "values": literal}
        bound = bind_custom("custom:ablation", mapping, {}, root=self.root)
        self.assertEqual(bound["values"], [3.])
        self.assertEqual(check_literals(mapping, {"categories": "label", "values": "empirical"}, root=self.root), [])
        self.assertEqual(figure_lock.verify_one(self.root, "summary", check_meta=False), [])
        write_json(self.root, "reports/PROBLEM_CONTRACT.json", {
            "schema_version": 2, "problem_id": "small-pipeline",
            "model_anchor": {"file": "运行说明.md", "quote": "python run_all.py --smoke"},
            "coordinates": [{"id": "field-domain", "artifact": "smoke-result.json", "rows_pointer": "/table",
                             "system": "physical", "axis_column": 1,
                             "coordinate_columns": {"start": 2, "end": 4},
                             "domain_by_time": {"time": {"artifact": "input.json", "pointer": "/times"},
                                                "bounds": {"min": 0, "max": {"artifact": "input.json", "pointer": "/radius"}},
                                                "inside": "required", "outside": "blank"}}],
            "delivery": [{"id": "field-time", "artifact": "smoke-result.json", "rows_pointer": "/table",
                          "axis_column": 1, "window": {"start": 0, "end": 1},
                          "time_grid": {"axis_kind": "output", "kind": "uniform", "strict": True, "step": 1}}]})
        result = contract_report(self.root, "audit")
        self.assertEqual(result["status"], "PASS", result)
        server, success = self.collect()
        self.assertTrue(success, server.log.call_args_list)
        report = json.loads((self.root / "reports/DELIVERY_CHECK.json").read_text(encoding="utf-8"))
        receipt = report["smoke"]
        self.assertEqual(receipt["status"], "PASS", receipt)
        self.assertFalse(receipt["reused"])
        self.assertFalse(Path(receipt["cwd"]).is_relative_to(self.root))
        self.assertFalse(Path(receipt["cwd"]).is_relative_to(self.out))
        self.assertEqual(len(receipt["checks"]), 3)


if __name__ == "__main__":
    unittest.main()
