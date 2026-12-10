# -*- coding: utf-8 -*-
"""The contract checker is generic: one synthetic 2D problem and the 2026A
example use the same code, and every mutation is caught through data, not
through a branch on the problem name."""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from lib.problem_contract import floor, hard_problems, migrate_v2, problems, report, validate  # noqa: E402

sys.path.insert(0, str(PROJECT / "regression"))
try:  # reuse the driver's isolated loader; it AST-replaces the project ROOT
    from test_workflow import load_server as _load_server  # noqa: E402
except Exception:  # pragma: no cover - only if the sibling test module is absent
    _load_server = None

FIXTURE = PROJECT / "regression" / "fixtures" / "problem_contracts" / "synthetic_plate.json"
CONTRACT_REL = "reports/PROBLEM_CONTRACT.json"


class ProblemContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "reports").mkdir(parents=True)
        (self.root / "results").mkdir(parents=True)
        (self.root / "reports" / "MODEL.md").write_text(
            "2D plate with Cartesian coordinates; T in K.\n", encoding="utf-8")
        self.contract = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.contract["coordinates"].append({
            "id": "plate-long",
            "artifact": "results/plate.json",
            "system": "physical",
            "coordinate_values": {"artifact": "results/plate.json", "pointer": "/x"},
            "domain": {"min": 0, "max": 20, "unit": "mm"},
        })
        self._write_contract()
        self._write_artifacts()

    def tearDown(self):
        self.tmp.cleanup()

    def _write_contract(self):
        (self.root / CONTRACT_REL).write_text(
            json.dumps(self.contract, ensure_ascii=False, indent=2), encoding="utf-8")

    def _write_artifacts(self):
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sheet1"
        ws.append(["time", 0, 10, 20, "x / mm"])
        for i in range(25):
            ws.append([i * 300, 0, 10, 300 + i])
        wb.save(self.root / "results" / "plate.xlsx")
        (self.root / "results" / "event.json").write_text(json.dumps({
            "first_hot": 101,
            "bracket": {"lo": 100, "hi": 101, "value_lo": 0.79, "value_hi": 0.81},
            "output_step": 300,
        }), encoding="utf-8")
        (self.root / "results" / "scope.json").write_text(
            json.dumps({"end": 7200}), encoding="utf-8")
        (self.root / "results" / "plate.json").write_text(
            json.dumps({"T": [300, 301, 299], "x": [0, 10, 20]}), encoding="utf-8")
        (self.root / "results" / "registry.json").write_text(json.dumps({
            "metrics": {"peak_temp": {"unit": "K", "precision": 3,
                                      "value": "300", "display": "300.00"}}
        }), encoding="utf-8")
        (self.root / "reports" / "figure_map.json").write_text(json.dumps({
            "figures": [{
                "figure_id": "fig_plate",
                "panels": [{
                    "panel_id": "a",
                    "field_map": {"x": "x_mm", "y": "y_mm", "z": "T_K"},
                    "options": {"xlabel": "x / mm", "ylabel": "y / mm"},
                }],
            }]
        }), encoding="utf-8")

    def _issues(self, stage="write"):
        return validate(self.root, stage, CONTRACT_REL)

    def _hard(self, stage="write"):
        return [item for item in self._issues(stage) if item["severity"] == "hard"]

    def test_synthetic_contract_passes(self):
        self.assertEqual(self._hard(), [])

    def test_identical_row_count_does_not_certify_delivery_entity_coverage(self):
        entry = self.contract["delivery"][0]
        entry.update(artifact="results/by-unit.csv", expected_rows=4,
                     entity_coverage={"column": 2, "ids": ["A", "B"]})
        self.contract["schema_version"] = 2
        self._write_contract()
        path = self.root / entry["artifact"]
        path.write_text("time,unit,value\n0,A,1\n5,A,2\n0,B,3\n5,B,4\n", encoding="utf-8")
        finding_id = f"{entry['id']}.entity_coverage"
        for stage in ("code", "audit", "robustness"):
            with self.subTest(stage=stage):
                rows = report(self.root, stage)["coverage"]
                self.assertEqual(next(item["status"] for item in rows if item["id"] == finding_id), "PASS")
        path.write_text("time,unit,value\n0,A,1\n5,A,2\n0,A,3\n5,A,4\n", encoding="utf-8")
        issues = self._hard("audit")
        self.assertEqual([item["id"] for item in issues], [finding_id])
        self.assertIn("['B']", issues[0]["evidence"])
        for wrong_id, message in (("Z", "['Z']"), ("", "没有有效对象 ID")):
            with self.subTest(wrong_id=wrong_id):
                path.write_text(f"time,unit,value\n0,A,1\n5,{wrong_id},2\n0,B,3\n5,B,4\n",
                                encoding="utf-8")
                self.assertIn(message, self._hard("audit")[0]["evidence"])

    def test_legacy_delivery_does_not_claim_entity_coverage(self):
        entry = self.contract["delivery"][0]
        finding_id = f"{entry['id']}.entity_coverage"
        self.assertEqual(self._hard("audit"), [])
        rows = report(self.root, "audit")["coverage"]
        self.assertEqual(next(item["status"] for item in rows if item["id"] == finding_id), "NOT_APPLICABLE")
        entry["entity_coverage"] = {"column": 2, "ids": ["A"]}
        self._write_contract()
        self.assertIn(f"delivery.{entry['id']}.version", [item["id"] for item in self._hard("audit")])
        with self.assertRaisesRegex(ValueError, "含 v2 字段"):
            migrate_v2(self.contract)

    def test_bound_mathematical_needs_evidence(self):
        self.contract["claims"][0]["bound"] = {"kind": "mathematical"}
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("claims.peak.bound.evidence", ids)

    def test_bound_evidence_pointer_is_checked(self):
        (self.root / "results" / "bound.json").write_text(
            json.dumps({"verified": True}), encoding="utf-8")
        self.contract["claims"][0]["bound"] = {
            "kind": "mathematical",
            "evidence": {"artifact": "results/bound.json", "pointer": "/missing"},
        }
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("peak.bound.evidence", ids)

    def test_bound_evidence_passes_when_file_and_pointer_exist(self):
        (self.root / "results" / "bound.json").write_text(
            json.dumps({"verified": True}), encoding="utf-8")
        self.contract["claims"][0]["bound"] = {
            "kind": "mathematical",
            "evidence": {"artifact": "results/bound.json", "pointer": "/verified"},
        }
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertNotIn("peak.bound.evidence", ids)

    def test_claim_links_must_be_string_arrays(self):
        self.contract["claims"][0]["claim_ids"] = ["C1", ""]
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("claims.peak.claim_ids", ids)

    def test_parameters_require_id_value_unit_used_by(self):
        self.contract["parameters"] = [
            {"id": "R0", "value": 2.0, "unit": "cm",
             "used_by": ["Q1", "Q3"], "shared": True},
            {"id": "R0", "value": "two", "unit": "",
             "used_by": [], "shared": True},
        ]
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("parameters[2].id", ids)
        self.assertIn("parameters[2].value", ids)
        self.assertIn("parameters[2].unit", ids)
        self.assertIn("parameters[2].used_by", ids)
        self.assertIn("parameters[2].shared", ids)

    def test_bound_claim_must_declare_kind(self):
        self.contract["claims"][0]["paper_required_tokens"] = ["上界"]
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("peak.bound_missing", ids)

    def test_bound_claim_with_kind_passes(self):
        (self.root / "results" / "bound.json").write_text(
            json.dumps({"feasible": True}), encoding="utf-8")
        self.contract["claims"][0]["paper_required_tokens"] = ["上界"]
        self.contract["claims"][0]["bound"] = {
            "kind": "feasible",
            "evidence": {"artifact": "results/bound.json", "pointer": "/feasible"},
        }
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertNotIn("peak.bound_missing", ids)

    def test_bound_kind_must_be_known(self):
        self.contract["claims"][0]["bound"] = {"kind": "guess"}
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("claims.peak.bound.kind", ids)

    def test_benchmark_rejects_non_finite_values(self):
        self.contract["benchmarks"][0]["reference_value"] = float("nan")
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("benchmarks.peak-reference.reference_value", ids)
        self.contract["benchmarks"][0]["reference_value"] = 300.0
        self.contract["benchmarks"][0]["tolerance"] = float("inf")
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("benchmarks.peak-reference.tolerance", ids)

    def test_relation_without_threshold_is_a_finding(self):
        del self.contract["events"][0]["threshold"]
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("events.first-hot.threshold", ids)

    def test_threshold_must_be_numeric_or_pointer(self):
        self.contract["events"][0]["threshold"] = "0.8"
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("first-hot.threshold", ids)

    def test_output_step_without_table_step_is_a_finding(self):
        del self.contract["events"][0]["table_step"]
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("events.first-hot.table_step", ids)

    def test_model_scope_path_spelling_cannot_bypass_self_check(self):
        self.contract["delivery"][0]["model_scope"]["artifact"] = "./results/plate.xlsx"
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-window.scope_self", ids)

    def test_array_pointer_out_of_range_is_a_finding_not_a_crash(self):
        (self.root / "results" / "arr.json").write_text(
            json.dumps({"arr": [1, 2, 3]}), encoding="utf-8")
        self.contract["events"][0]["record"] = {
            "artifact": "results/arr.json", "pointer": "/arr/9"}
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("first-hot.record", ids)

    def test_physical_non_numeric_input_is_a_finding_not_a_crash(self):
        (self.root / "results" / "names.json").write_text(
            json.dumps({"T": ["hot", "cold"]}), encoding="utf-8")
        self.contract["physical"][0] = {
            "id": "nonnegative",
            "variable": "T",
            "min": 0,
            "inputs": {"T": {"artifact": "results/names.json", "pointer": "/T"}},
        }
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("nonnegative.input", ids)

    def test_coordinate_domain_mutation_is_caught(self):
        self.contract["coordinates"][0]["domain"]["max"] = 5
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-table.domain", ids)

    def test_blank_ratio_is_checked(self):
        self.contract["coordinates"][0]["blank"] = {"ratio": 0.5, "tolerance": 0.01}
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-table.blank", ids)

    def test_blank_ratio_matching_passes(self):
        self.contract["coordinates"][0]["blank"] = {"ratio": 0.0, "tolerance": 0.001}
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertNotIn("plate-table.blank", ids)

    def test_blank_none_rejects_a_blank_cell(self):
        import openpyxl
        self.contract["coordinates"][0]["blank"] = "none"
        self._write_contract()
        wb = openpyxl.load_workbook(self.root / "results" / "plate.xlsx")
        ws = wb["Sheet1"]
        ws.cell(row=3, column=2).value = None
        wb.save(self.root / "results" / "plate.xlsx")
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-table.blank", ids)

    def test_malformed_blank_rule_is_a_finding(self):
        self.contract["coordinates"][0]["blank"] = {"ratio": 2}
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("coordinates.plate-table.blank.ratio", ids)

    def test_long_format_coordinate_values_are_checked(self):
        self.contract["coordinates"][1]["domain"]["max"] = 5
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-long.domain", ids)

    def test_event_output_step_mutation_is_caught(self):
        self.contract["events"][0]["output_step"]["pointer"] = "/output_step"
        event = json.loads((self.root / "results" / "event.json").read_text())
        event["output_step"] = 60
        (self.root / "results" / "event.json").write_text(
            json.dumps(event), encoding="utf-8")
        ids = {item["id"] for item in self._hard()}
        self.assertIn("first-hot.output_step", ids)

    def test_event_crossing_mutation_is_caught(self):
        event = json.loads((self.root / "results" / "event.json").read_text())
        event["bracket"]["value_hi"] = 0.79
        (self.root / "results" / "event.json").write_text(
            json.dumps(event), encoding="utf-8")
        ids = {item["id"] for item in self._hard()}
        self.assertIn("first-hot.crossing", ids)

    def test_model_scope_cannot_certify_itself(self):
        self.contract["delivery"][0]["model_scope"]["artifact"] = "results/plate.xlsx"
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-window.scope_self", ids)

    def test_benchmark_mismatch_is_caught(self):
        self.contract["benchmarks"][0]["reference_value"] = 400.0
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("peak-reference.mismatch", ids)

    def test_benchmark_source_quote_is_checked(self):
        self.contract["benchmarks"][0]["source"]["quote"] = "not in the model text"
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("peak-reference.source", ids)

    def test_refuted_red_team_claim_fails(self):
        self.contract["red_team"][0]["verdict"] = "refuted"
        self.contract["red_team"][0]["residual_risk"] = "high"
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("peak-perturbation.refuted", ids)

    def test_red_team_must_cover_every_claim(self):
        self.contract["red_team"][0]["claim_id"] = "other"
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("red_team.coverage", ids)

    def test_physical_mutation_is_caught(self):
        self.contract["physical"][0]["expr"] = "min(T) >= 1000"
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("nonnegative.expr", ids)

    def test_figure_percent_mutation_is_caught(self):
        figure = json.loads((self.root / "reports" / "figure_map.json").read_text())
        figure["figures"][0]["panels"][0]["options"]["ylabel"] = "T / %"
        (self.root / "reports" / "figure_map.json").write_text(
            json.dumps(figure), encoding="utf-8")
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-field.percent", ids)

    def test_figure_field_mutation_is_caught(self):
        figure = json.loads((self.root / "reports" / "figure_map.json").read_text())
        figure["figures"][0]["panels"][0]["field_map"]["x"] = "t_s"
        (self.root / "reports" / "figure_map.json").write_text(
            json.dumps(figure), encoding="utf-8")
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-field.x_field", ids)

    def test_structure_requires_model_anchor(self):
        del self.contract["model_anchor"]
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("contract.model_anchor", ids)

    def test_malformed_entry_is_a_finding_not_a_crash(self):
        self.contract["coordinates"].append("not-an-object")
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertTrue(any("coordinates" in item for item in ids), ids)

    def test_non_object_contract_is_a_finding_not_a_crash(self):
        (self.root / CONTRACT_REL).write_text("[]", encoding="utf-8")
        ids = {item["id"] for item in self._hard()}
        self.assertIn("contract.root", ids)

    def test_empty_contract_is_rejected(self):
        for family in ("coordinates", "events", "delivery", "claims", "physical",
                       "figures", "benchmarks", "red_team"):
            self.contract[family] = []
        self._write_contract()
        ids = {item["id"] for item in self._hard()}
        self.assertIn("contract.empty", ids)

    def test_paper_tokens_are_checked_when_paper_exists(self):
        self.contract["delivery"][0]["paper_tokens"] = ["7200 s"]
        self._write_contract()
        (self.root / "paper" / "sections").mkdir(parents=True)
        (self.root / "paper" / "sections" / "body.tex").write_text(
            "The plate is integrated to 7200 s.\n", encoding="utf-8")
        self.assertEqual(self._hard(), [])
        (self.root / "paper" / "sections" / "body.tex").write_text(
            "The plate is integrated to the end.\n", encoding="utf-8")
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-window.paper", ids)

    def test_english_paper_uses_en_anchor_fields(self):
        self.contract["delivery"][0]["paper_tokens"] = ["结束时间"]
        self.contract["delivery"][0]["paper_tokens_en"] = ["7200 s"]
        self._write_contract()
        (self.root / "paper" / "sections").mkdir(parents=True)
        (self.root / "paper" / "structure.json").write_text(
            json.dumps({"template": "en/apmcm-latex", "language": "en"}), encoding="utf-8")
        body = self.root / "paper" / "sections" / "body.tex"
        body.write_text("The plate is integrated to 7200 s.\n", encoding="utf-8")
        self.assertEqual(self._hard(), [])
        body.write_text("The plate is integrated to the end.\n", encoding="utf-8")
        ids = {item["id"] for item in self._hard()}
        self.assertIn("plate-window.paper", ids)

    def test_floor_only_runs_when_switch_exists(self):
        self.assertIsNone(floor(self.root, "audit"),
                          "没有 config/problem_contract.json 时不能拦门禁")
        (self.root / "config").mkdir()
        (self.root / "config" / "problem_contract.json").write_text("{}", encoding="utf-8")
        self.assertIsNone(floor(self.root, "audit"), "契约本身通过时不应拦")
        self.contract["coordinates"][0]["domain"]["max"] = 5
        self._write_contract()
        out = floor(self.root, "audit")
        self.assertEqual(out["target"], "code")
        self.assertEqual(out["status"], "NEEDS_FIX")

    def test_server_gate_rejects_bad_contract_and_ignores_soft(self):
        if _load_server is None:
            self.skipTest("test_workflow.load_server is unavailable")
        (self.root / "config").mkdir()
        (self.root / "config" / "problem_contract.json").write_text("{}", encoding="utf-8")
        self.contract["coordinates"][0]["domain"]["max"] = 5
        self._write_contract()
        server = _load_server(self.root)
        # code 阶段没有 gate；用 audit（有 gate，且临时 root 没有其他 config 开关）。
        stage = next(item for item in server.STAGES if item["id"] == "audit")
        out = server._mechanical_floor(stage)
        self.assertIsNotNone(out)
        self.assertEqual(out["reason"], "problem_contract_failed")
        self.assertEqual(out["target"], "code")
        # soft-only finding same root: gate must stay green
        contract = json.loads(FIXTURE.read_text(encoding="utf-8"))
        contract["coordinates"].append({
            "id": "plate-long",
            "artifact": "results/plate.json",
            "system": "physical",
            "coordinate_values": {"artifact": "results/plate.json", "pointer": "/x"},
            "domain": {"min": 0, "max": 20},
        })
        contract["physical"][0]["expr"] = "min(T) >= 1000"
        contract["physical"][0]["severity"] = "soft"
        self.contract = contract
        self._write_contract()
        self.assertIsNone(server._mechanical_floor(stage))

    def test_soft_physical_finding_does_not_block_the_gate(self):
        (self.root / "config").mkdir()
        (self.root / "config" / "problem_contract.json").write_text("{}", encoding="utf-8")
        self.contract["physical"][0]["expr"] = "min(T) >= 1000"
        self.contract["physical"][0]["severity"] = "soft"
        self._write_contract()
        self.assertIsNone(floor(self.root, "audit"))
        self.assertTrue(any(item["severity"] == "soft" for item in self._issues("audit")))
        self.assertEqual(hard_problems(self.root, "audit"), [])
        self.assertTrue(problems(self.root, "audit"))

    def test_2026a_example_passes_result_level(self):
        live_contract = PROJECT / CONTRACT_REL
        live_results = PROJECT / "results" / "registry.json"
        if not live_contract.is_file() or not live_results.is_file():
            self.skipTest("live 2026A example is not present in this checkout")
        hard = [item for item in validate(PROJECT, "audit") if item["severity"] == "hard"]
        self.assertEqual(hard, [], hard)

    def test_shared_code_has_no_problem_literals(self):
        # The contract is data; these tokens must only live in reports/ and tests.
        pattern = re.compile(
            r"2026A|药材|烘干|材料坐标|t_dry|wetbulb|Q[1-4]|0\.15|R\(t\)|xi\s*=|r0\s*=")
        hits = []
        for path in sorted((PROJECT / "lib" / "problem_contract").glob("*.py")):
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if pattern.search(line):
                    hits.append(f"{path.name}:{lineno}:{line.strip()}")
        self.assertEqual(hits, [], hits)


if __name__ == "__main__":
    unittest.main()
