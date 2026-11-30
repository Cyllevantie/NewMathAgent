"""Check execution coverage, context isolation and existing gate/report handoffs."""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lib import check_coverage as coverage
from lib.problem_contract.core import report as contract_report

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "lib/web"))
import check_innovation
import check_skeleton
from regression.test_workflow import load_server


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def item(self, name, status="PASS", required=False):
        return coverage.row("example", name, status, "actual_check", required=required)

    def test_rows_require_known_status_and_reason(self):
        for status, reason in (("OK", "checked"), ("PASS", "")):
            with self.assertRaises(ValueError):
                coverage.row("x", "x", status, reason)

    def test_nested_capture_and_exceptions_restore_the_parent(self):
        with coverage.capture() as outer:
            coverage.record(self.item("outer"))
            with self.assertRaises(RuntimeError):
                with coverage.capture() as inner:
                    coverage.record(self.item("inner"))
                    raise RuntimeError("probe")
            coverage.record(self.item("after"))
        self.assertEqual({item[1] for item in outer}, {"outer", "after"})
        self.assertEqual({item[1] for item in inner}, {"inner"})
        coverage.record(self.item("outside"))
        self.assertNotIn(("example", "outside"), outer)

    def test_gate_keeps_hard_failure_and_its_original_route(self):
        @coverage.gate(lambda: self.root)
        def decide(stage):
            coverage.record(self.item("missing", "UNVERIFIED", True))
            return {"status": "NEEDS_FIX", "reason": "existing_numerical_error", "target": "code", "issues": [{"id": "wrong_value"}]}
        result = decide({"id": "audit", "gate": True})
        self.assertEqual((result["status"], result["reason"], result["target"]),
                         ("NEEDS_FIX", "existing_numerical_error", "code"))
        self.assertEqual(result["issues"], [{"id": "wrong_value"}])
        self.assertTrue(any(item["status"] == "UNVERIFIED" for item in result["coverage"]))

    def test_gate_does_not_turn_a_required_unrun_check_into_pass(self):
        (self.root / "config").mkdir()
        (self.root / "config/problem_contract.json").write_text("{}", encoding="utf-8")
        @coverage.gate(lambda: self.root)
        def decide(stage):
            return {"status": "PASS", "issues": []}
        result = decide({"id": "audit", "gate": True})
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertEqual(result["reason"], "check_coverage_unverified")

    def test_verify_does_not_require_checks_moved_to_rubric(self):
        """⑮ 的机械地板已不跑问题契约/创新台账/图计划，期望表不能还要求它们。

        否则真实工作区的 ⑮ 会被 check_coverage 改判成 UNVERIFIED，整链过不了。
        """
        (self.root / "config").mkdir()
        (self.root / "config/problem_contract.json").write_text("{}", encoding="utf-8")
        (self.root / "config/innovation.json").write_text("{}", encoding="utf-8")
        (self.root / "paper/sections").mkdir(parents=True)
        (self.root / "reports").mkdir()
        (self.root / "reports/FIGURE_PLAN.md").write_text("# plan\n", encoding="utf-8")

        @coverage.gate(lambda: self.root)
        def decide(stage):
            return {"status": "PASS", "issues": []}

        result = decide({"id": "verify", "gate": True})
        self.assertEqual(result["status"], "PASS", result)
        self.assertFalse([i for i in result["coverage"]
                          if i["required"] and i["status"] == "UNVERIFIED"])

    def test_optional_unverified_and_not_applicable_do_not_change_legacy_pass(self):
        @coverage.gate(lambda: self.root)
        def decide(stage):
            coverage.record(self.item("optional", "UNVERIFIED"))
            return {"status": "PASS", "issues": []}
        result = decide({"id": "audit", "gate": True})
        self.assertEqual(result["status"], "PASS")
        self.assertTrue(any(item["status"] == "NOT_APPLICABLE" for item in result["coverage"]))

    def test_nested_gate_decisions_do_not_mix_coverage(self):
        @coverage.gate(lambda: self.root)
        def inner(stage):
            coverage.record(self.item("inner"))
            return {"status": "PASS", "issues": []}
        @coverage.gate(lambda: self.root)
        def outer(stage):
            nested = inner(stage)
            self.assertTrue(any(item["id"] == "inner" for item in nested["coverage"]))
            coverage.record(self.item("outer"))
            return {"status": "PASS", "issues": []}
        result = outer({"id": "audit", "gate": True})
        self.assertNotIn("inner", [item["id"] for item in result["coverage"]])
        self.assertIn("outer", [item["id"] for item in result["coverage"]])

    def test_figure_plan_missing_dependency_is_visible_without_fabricating_a_paper_defect(self):
        (self.root / "reports").mkdir()
        (self.root / "reports/FIGURE_PLAN.md").write_text("declared plan", encoding="utf-8")
        with coverage.capture() as rows:
            self.assertEqual(check_skeleton._figure_plan_problems(self.root), [])
        item = rows[("figure_plan", "figure_plan")]
        self.assertEqual((item["status"], item["reason"], item["required"]),
                         ("UNVERIFIED", "checker_missing", True))

    def test_missing_optional_plan_is_not_applicable(self):
        with coverage.capture() as rows:
            self.assertEqual(check_skeleton._figure_plan_problems(self.root), [])
        self.assertEqual(rows[("figure_plan", "figure_plan")]["status"], "NOT_APPLICABLE")

    def test_checker_unknown_status_does_not_pass(self):
        script = self.root / "skills/7Route-diagram/scripts/check_figure_plan.py"
        script.parent.mkdir(parents=True)
        script.write_text("def check(root, stage):\n    return {'status': 'OK', 'issues': []}\n", encoding="utf-8")
        with coverage.capture() as rows:
            check_skeleton._figure_plan_problems(self.root)
        self.assertEqual(rows[("figure_plan", "figure_plan")]["status"], "UNVERIFIED")

    def test_server_hil_and_feedback_use_the_existing_coverage_field(self):
        server = load_server(self.root)
        stage = next(item for item in server.STAGES if item["id"] == "audit")
        server._mechanical_floor = lambda st: None
        server.read_verdict = lambda *args, **kwargs: {"status": "PASS", "reason": "structured", "issues": []}
        result = server._gate_decision(stage)
        self.assertIn("coverage", result)
        server._write_hil_decision(stage, "probe")
        self.assertIn("机械检查覆盖", (self.root / "reports/HIL_DECISION.md").read_text(encoding="utf-8"))
        self.assertIn("check_coverage_unverified", server._MECHANICAL_FLOOR_REASONS)

    def test_server_does_not_certify_a_plan_with_missing_status_or_bad_exit(self):
        server = load_server(self.root)
        for data, returncode in (({"issues": []}, 0), ({"issues": [], "status": "PASS"}, 1),
                                 ({"issues": [], "status": "UNKNOWN"}, 0)):
            with self.subTest(data=data, returncode=returncode), coverage.capture() as rows:
                server._figure_check_coverage("figure_plan", data=data, returncode=returncode)
                self.assertEqual(rows[("figure_plan", "figure_plan")]["status"], "UNVERIFIED")


class ConcurrentCoverageTests(unittest.IsolatedAsyncioTestCase):
    async def test_async_tasks_do_not_share_records(self):
        async def probe(name):
            with coverage.capture() as rows:
                coverage.record(coverage.row("example", name, "PASS", "checked"))
                await asyncio.sleep(0)
                return list(rows)
        a, b = await asyncio.gather(probe("a"), probe("b"))
        self.assertEqual(a, [("example", "a")])
        self.assertEqual(b, [("example", "b")])


class ContractCoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for rel in ("reports", "results", "config"):
            (self.root / rel).mkdir()
        (self.root / "reports/model.md").write_text("Uniform output grid from an analytic model.", encoding="utf-8")
        self.entry = {"id": "output", "artifact": "results/table.json", "axis_column": 1,
                      "window": {"start": 0, "end": 120}}
        self.contract = {"schema_version": 2, "problem_id": "coverage-example",
                         "model_anchor": {"file": "reports/model.md", "quote": "Uniform output grid"},
                         "delivery": [self.entry]}
        self.table = {"headers": ["time", "value"], "rows": [[0, 1], [60, 2], [120, 3]]}

    def report(self):
        for rel, value in (("reports/PROBLEM_CONTRACT.json", self.contract), ("results/table.json", self.table)):
            (self.root / rel).write_text(json.dumps(value), encoding="utf-8")
        return contract_report(self.root, "audit")

    def feature(self, result):
        return next(item for item in result["coverage"] if item["id"] == "output.time_grid")

    def test_legacy_and_undeclared_extensions_are_not_applicable(self):
        self.contract["schema_version"] = 1
        result = self.report()
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(self.feature(result)["reason"], "legacy_scope")
        self.contract["schema_version"] = 2
        self.assertEqual(self.feature(self.report())["reason"], "not_declared")

    def test_disabled_strict_grid_is_not_reported_as_verified(self):
        self.entry["time_grid"] = {"axis_kind": "output", "kind": "uniform", "strict": False, "step": 60}
        result = self.report()
        self.assertEqual(result["status"], "PASS")
        self.assertEqual((self.feature(result)["status"], self.feature(result)["reason"]),
                         ("NOT_APPLICABLE", "strict_disabled"))

    def test_bad_declared_grid_fails_even_when_strict_is_disabled(self):
        self.entry["time_grid"] = {"axis_kind": "output", "kind": "wrong", "strict": False}
        result = self.report()
        self.assertEqual(self.feature(result)["status"], "FAIL")

    def test_strict_grid_pass_and_duplicate_failure_have_separate_coverage(self):
        self.entry["time_grid"] = {"axis_kind": "output", "kind": "uniform", "strict": True, "step": 60}
        self.assertEqual(self.feature(self.report())["status"], "PASS")
        self.table["rows"][1][0] = 0
        self.assertEqual(self.feature(self.report())["status"], "FAIL")

    def test_unknown_schema_stops_feature_certification(self):
        self.contract["schema_version"] = 20
        result = self.report()
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertEqual(len(result["coverage"]), 1)

    def test_innovation_legacy_unit_scope_is_not_v2_certification(self):
        guard = {"metric": "temperature", "why": "comparison", "allowed_relative_change": 0.1}
        data = {"items": [{"id": "INN", "kind": "innovation", "status": "adopted", "primary_guard": guard}]}
        with mock.patch.object(check_innovation, "validate", return_value=[]), mock.patch.object(check_innovation, "_load", return_value=(data, [])):
            result = check_innovation.report(self.root, "design")
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["coverage"][1]["status"], "NOT_APPLICABLE")
        self.assertIn("legacy_scope", result["coverage"][1]["reason"])


if __name__ == "__main__":
    unittest.main()
