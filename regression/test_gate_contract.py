# -*- coding: utf-8 -*-
"""质检器契约层的真值表：归一规则、pass 判定、登记表自洽。

每一条都成对：先证「该红的红了」，再证「该绿的是绿的」—— 只证一面等于没证。
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from lib.gate import classify as gate_classify           # noqa: E402  （包把子模块按模块导出）
from lib.gate import report as gate_report              # noqa: E402
from lib.gate import runner as gate_runner              # noqa: E402
from lib.gate import specs as gate_specs                # noqa: E402


def spec(**kw):
    base = {"name": "probe", "step": "tool", "argv": ("-c", "print('hi')")}
    base.update(kw)
    return gate_specs.Spec(**base)


class ClassifyTests(unittest.TestCase):
    def test_unregistered_code_fails_rather_than_passes(self):
        row = gate_classify.classify(spec(exit_meaning=((0, "pass"),)), 7, stdout="有诊断")
        self.assertEqual(row["status"], "fail")
        self.assertIn("未登记", row["reason"])

    def test_unregistered_code_without_output_is_silent_failure(self):
        row = gate_classify.classify(spec(exit_meaning=((0, "pass"),)), 7)
        self.assertEqual(row["status"], "error")
        self.assertIn("静默失败", row["reason"])

    def test_status_zero_passes(self):
        self.assertEqual(gate_classify.classify(spec(), 0)["status"], "pass")

    def test_marker_promotes_skipped_to_unavailable(self):
        table = ((0, "pass"), (1, "fail"), (2, "skipped"))
        self.assertEqual(gate_classify.classify(spec(exit_meaning=table), 2)["status"], "skipped")
        row = gate_classify.classify(spec(exit_meaning=table), 2,
                                     stderr="[CHECK_UNAVAILABLE] 缺 figure_text_budget.py")
        self.assertEqual(row["status"], "unavailable")
        self.assertIn("没跑成", row["reason"])

    def test_marker_on_zero_is_unavailable(self):
        row = gate_classify.classify(spec(), 0, stdout="[CHECK_UNAVAILABLE] 缺依赖")
        self.assertEqual(row["status"], "unavailable")

    def test_declared_unverified_is_unavailable_not_fail(self):
        one = spec(status_field="status",
                   status_meaning=(("PASS", "pass"), ("FAIL", "fail"), ("UNVERIFIED", "unavailable")),
                   exit_meaning=((0, "pass"), (1, "fail")))
        row = gate_classify.classify(one, 1, stdout='{"status": "UNVERIFIED", "issues": []}')
        self.assertEqual(row["status"], "unavailable")

    def test_declared_not_applicable_is_skipped(self):
        one = spec(status_field="status",
                   status_meaning=(("PASS", "pass"), ("FAIL", "fail"),
                                   ("UNVERIFIED", "unavailable"), ("NOT_APPLICABLE", "skipped")),
                   exit_meaning=((0, "pass"), (1, "fail")))
        row = gate_classify.classify(one, 0, stdout='{"status": "NOT_APPLICABLE"}')
        self.assertEqual(row["status"], "skipped")
        self.assertEqual(row["skip_kind"], "not-applicable")

    def test_declared_pass_with_nonzero_exit_is_fail(self):
        one = spec(status_field="status", status_meaning=(("PASS", "pass"),),
                   exit_meaning=((0, "pass"), (1, "fail")))
        row = gate_classify.classify(one, 1, stdout='{"status": "PASS"}')
        self.assertEqual(row["status"], "fail")
        self.assertIn("不一致", row["reason"])

    def test_nested_coverage_rows_do_not_override_verdict(self):
        text = ('{"status": "FAIL", "coverage": [{"status": "NOT_APPLICABLE"}]}')
        one = spec(status_field="status",
                   status_meaning=(("PASS", "pass"), ("FAIL", "fail"),
                                   ("NOT_APPLICABLE", "skipped")),
                   exit_meaning=((0, "pass"), (1, "fail")))
        self.assertEqual(gate_classify.classify(one, 1, stdout=text)["status"], "fail")

    def test_traceback_is_error_not_fail(self):
        row = gate_classify.classify(spec(), 1, stderr="Traceback (most recent call last):\n  ...")
        self.assertEqual(row["status"], "error")
        self.assertIn("崩了", row["reason"])

    def test_exit_code_is_count(self):
        one = spec(exit_code_is_count=True)
        self.assertEqual(gate_classify.classify(one, 0)["status"], "pass")
        row = gate_classify.classify(one, 3)
        self.assertEqual(row["status"], "fail")
        self.assertIn("检出 3 个", row["reason"])

    def test_disabled_and_library_specs_are_unavailable(self):
        self.assertEqual(gate_classify.classify(spec(enabled=False), 0)["status"], "unavailable")
        self.assertEqual(gate_classify.classify(spec(invocable=False), 0)["status"], "unavailable")

    def test_spawn_error_and_timeout_are_errors(self):
        self.assertEqual(gate_classify.classify(spec(), None, spawn_error="nope")["status"], "error")
        self.assertEqual(gate_classify.classify(spec(), None, timed_out=True)["status"], "error")


class ReportTests(unittest.TestCase):
    ROWS = [{"name": "a", "status": "pass", "reason": "ok"},
            {"name": "b", "status": "skipped", "skip_kind": "needs-input", "reason": "缺清单"},
            {"name": "c", "status": "unavailable", "reason": "缺依赖"}]

    def test_unavailable_blocks_pass(self):
        summary = gate_report.summarize(self.ROWS)
        self.assertFalse(summary["pass"])
        self.assertIn("c", summary["requires_action"])

    def test_not_applicable_alone_can_pass(self):
        rows = [r for r in self.ROWS if r["status"] != "unavailable"]
        rows[1] = dict(rows[1], skip_kind="not-applicable")
        summary = gate_report.summarize(rows)
        self.assertTrue(summary["pass"])
        self.assertEqual(summary["skipped"], 1)

    def test_needs_input_blocks_pass(self):
        rows = [r for r in self.ROWS if r["status"] != "unavailable"]
        summary = gate_report.summarize(rows)
        self.assertFalse(summary["pass"])
        self.assertIn("b", summary["requires_action"])
        self.assertEqual(summary["blocking_skips"], ["b"])

    def test_empty_gate_is_not_pass(self):
        summary = gate_report.summarize([])
        self.assertFalse(summary["pass"])
        self.assertIn("没有登记", summary["reason"])

    def test_text_names_the_na_and_unavailable_blocks(self):
        text = gate_report.render_text("verify", self.ROWS, gate_report.summarize(self.ROWS))
        self.assertIn("没查（报 NA，不报 PASS）", text)
        self.assertIn("不可用", text)
        self.assertIn("不通过", text)

    def test_text_prints_pass_count_not_boolean(self):
        text = gate_report.render_text("verify", self.ROWS, gate_report.summarize(self.ROWS))
        self.assertIn("pass 1 /", text)
        self.assertNotIn("pass True", text)

    def test_non_blocking_failure_does_not_block(self):
        rows = [{"name": "adv", "status": "fail", "reason": "advisory", "blocking": False}]
        summary = gate_report.summarize(rows)
        self.assertTrue(summary["pass"])
        self.assertEqual(summary["requires_action"], [])

    def test_mutating_skip_blocks_pass(self):
        summary = gate_report.summarize(
            [{"name": "a", "status": "pass", "reason": "ok"}], ["fixer"])
        self.assertFalse(summary["pass"])
        self.assertIn("fixer", summary["requires_action"])


class RegistryTests(unittest.TestCase):
    def test_registry_points_at_real_files(self):
        self.assertGreaterEqual(len(gate_specs.CHECKER_SPECS), 20, "登记表太短，扫面不对")
        self.assertEqual(gate_specs.validate(PROJECT), [])

    def test_every_status_in_tables_is_known(self):
        for one in gate_specs.CHECKER_SPECS:
            for _code, status in one.exit_meaning:
                self.assertIn(status, gate_classify.STATUSES, f"{one.name} 的退出码表有未知状态")
            for _status, mapped in one.status_meaning:
                self.assertIn(mapped, gate_classify.STATUSES, f"{one.name} 的自述表有未知状态")

    def test_steps_cover_the_stage_chain(self):
        steps = set(gate_specs.steps())
        for needed in ("analysis", "write", "format", "verify", "figreview"):
            self.assertIn(needed, steps)

    def test_duplicate_name_can_be_selected_by_step(self):
        self.assertEqual(gate_specs.spec_by_name("check_skeleton.py").step, "write")
        self.assertEqual(gate_specs.spec_by_name("check_skeleton.py", "format").step, "format")


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.ctx = gate_runner.context(PROJECT, sys.executable)

    def test_real_process_roundtrip(self):
        one = gate_specs.Spec(name="echo", step="tool", argv=("-c", "import sys; sys.exit(0)"))
        row = gate_runner.run_one(one, self.ctx)
        self.assertEqual(row["status"], "pass")
        self.assertEqual(row["code"], 0)
        self.assertGreater(row["duration_ms"], -1)

    def test_nonzero_code_without_output_is_silent_failure(self):
        one = gate_specs.Spec(name="bad", step="tool", argv=("-c", "import sys; sys.exit(3)"))
        row = gate_runner.run_one(one, self.ctx)
        self.assertEqual(row["code"], 3)
        self.assertEqual(row["status"], "error")
        self.assertIn("静默失败", row["reason"])

    def test_nonzero_code_with_output_is_fail(self):
        one = gate_specs.Spec(name="bad2", step="tool",
                              argv=("-c", "import sys; print(chr(10) + '有诊断'); sys.exit(3)"))
        row = gate_runner.run_one(one, self.ctx)
        self.assertEqual(row["code"], 3)
        self.assertEqual(row["status"], "fail")

    def test_absent_object_is_needs_input_without_running(self):
        one = gate_specs.Spec(name="needs", step="tool",
                              argv=("-c", "print('should not run')"),
                              requires=("no/such/path",))
        row = gate_runner.run_one(one, self.ctx)
        self.assertEqual(row["status"], "skipped")
        self.assertEqual(row["skip_kind"], "needs-input")
        self.assertEqual(row["stdout"], "")

    def test_partially_present_requires_is_needs_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "present").mkdir()
            one = gate_specs.Spec(name="needs-partial", step="tool",
                                  argv=("-c", "print('should not run')"),
                                  requires=("present", "missing"))
            row = gate_runner.run_one(one, gate_runner.context(root, sys.executable))
        self.assertEqual(row["status"], "skipped")
        self.assertEqual(row["skip_kind"], "needs-input")
        self.assertEqual(row["stdout"], "")

    def test_mutating_specs_are_skipped_by_default(self):
        one = gate_specs.Spec(name="fixer", step="tool", argv=("-c", "print(1)"), mutates=True)
        rows, skipped = gate_runner.run_step("tool", self.ctx, specs=(one,))
        self.assertEqual(rows, [])
        self.assertEqual(skipped, ["fixer"])

    def test_output_is_truncated_but_tail_kept(self):
        text = "a" * (gate_runner.OUTPUT_LIMIT * 2) + "TAIL-MARKER"
        clipped, cut = gate_runner._clip(text)
        self.assertTrue(cut)
        self.assertIn("TAIL-MARKER", clipped)
        self.assertLess(len(clipped), len(text))


if __name__ == "__main__":
    unittest.main()
