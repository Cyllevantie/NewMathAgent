"""Exercise actual small-case execution using only copied submission contents."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lib.delivery.checks import report
from lib.delivery.core import load_manifest, package
from lib.delivery.smoke import MANIFEST, package_hash, receipt_status, smoke
from regression.test_delivery import make_workspace

PROJECT = Path(__file__).resolve().parents[1]


PROGRAM = '''import json, os, sys
from pathlib import Path
assert not os.environ.get("PYTHONPATH")
assert not any(k.startswith("FMA_") for k in os.environ)
assert sys.dont_write_bytecode
data = json.loads(Path("input.json").read_text())
Path("smoke-result.json").write_text(json.dumps({
    "metric": sum(data["values"]), "r": [[0, 1, 2], [0, 0.5, 1]],
    "field": [[10, 11, 12], [20, 21, None]], "cwd": str(Path.cwd())}))
'''


class DeliverySmokeTests(unittest.TestCase):
    def setUp(self):
        self.root = make_workspace()
        self.addCleanup(shutil.rmtree, self.root)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / "submit"
        (self.root / "data").mkdir()
        (self.root / "data/input.json").write_text('{"values":[2,3]}', encoding="utf-8")
        (self.root / "code/run_all.py").write_text(PROGRAM, encoding="utf-8")
        (self.root / "运行说明.md").write_text("Run the small case: python run_all.py --smoke", encoding="utf-8")
        self.manifest = json.loads((self.root / "reports/SUBMISSION_MANIFEST.json").read_text(encoding="utf-8"))
        self.manifest["items"].append({"path": "input.json", "source": "data/input.json", "desc": "small-case input"})
        self.plan = {"schema_version": 1, "command": ["{python}", "run_all.py", "--smoke"],
                     "manual": {"file": "运行说明.md", "quote": "python run_all.py --smoke"},
                     "expected": [{"artifact": "smoke-result.json", "pointer": "/metric", "value": 5},
                                  {"artifact": "smoke-result.json", "pointer": "/r", "value": [[0, 1, 2], [0, 0.5, 1]]},
                                  {"artifact": "smoke-result.json", "pointer": "/field", "value": [[10, 11, 12], [20, 21, None]]}]}
        self.manifest["smoke"] = self.plan
        self.build()

    def build(self):
        (self.root / "reports/SUBMISSION_MANIFEST.json").write_text(json.dumps(self.manifest, ensure_ascii=False), encoding="utf-8")
        package(self.root, self.out, load_manifest(self.root))

    def run_smoke(self):
        with mock.patch.dict(os.environ, {"PYTHONPATH": str(self.root), "FMA_STAGE": "verify"}):
            return smoke(self.out, python=sys.executable)

    def test_run_uses_packaged_inputs_in_an_independent_directory(self):
        shutil.rmtree(self.root / "code")
        shutil.rmtree(self.root / "data")
        result = self.run_smoke()
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(len(result["checks"]), 3)
        self.assertEqual(result["package_hash"], package_hash(self.out))
        self.assertEqual(result["python"], str(Path(sys.executable).resolve()))
        self.assertFalse(Path(result["cwd"]).is_relative_to(self.root))
        self.assertFalse(Path(result["cwd"]).is_relative_to(self.out))
        self.assertFalse((self.out / "smoke-result.json").exists())
        self.assertFalse((self.out / "__pycache__").exists())

    def test_expected_values_shapes_and_blank_positions_are_checked(self):
        for key, value in (("/metric", 6), ("/r", [[0, 1], [0, 0.5]]),
                           ("/field", [[10, 11, 12], [None, 21, 20]])):
            with self.subTest(key=key):
                self.plan["expected"] = [{"artifact": "smoke-result.json", "pointer": key, "value": value}]
                self.build()
                result = self.run_smoke()
                self.assertEqual(result["status"], "FAIL", result)
                self.assertEqual(result["checks"][0]["status"], "FAIL")

    def test_numeric_tolerance_is_absolute_and_bool_is_not_a_number(self):
        self.plan["expected"] = [{"artifact": "smoke-result.json", "pointer": "/metric", "value": 5.01, "atol": 0.02}]
        self.build()
        self.assertEqual(self.run_smoke()["status"], "PASS")
        self.plan["expected"][0].update(value=True)
        self.build()
        self.assertEqual(self.run_smoke()["status"], "FAIL")

    def test_nonfinite_actual_and_expected_numbers_are_rejected(self):
        (self.root / "code/run_all.py").write_text('from pathlib import Path\nPath("smoke-result.json").write_text(\'{"metric":NaN}\')', encoding="utf-8")
        self.build()
        self.assertEqual(self.run_smoke()["status"], "FAIL")
        self.plan["expected"][0]["value"] = float("inf")
        self.build()
        self.assertEqual(self.run_smoke()["status"], "FAIL")

    def test_missing_packaged_dependency_fails_even_if_present_in_development(self):
        (self.out / "input.json").unlink()
        result = self.run_smoke()
        self.assertEqual(result["status"], "FAIL", result)
        self.assertNotEqual(result["returncode"], 0)
        self.assertTrue((self.root / "data/input.json").is_file())

    def test_old_outputs_cannot_make_a_noop_pass(self):
        (self.root / "code/run_all.py").write_text("pass", encoding="utf-8")
        self.build()
        (self.out / "smoke-result.json").write_text('{"metric":5}', encoding="utf-8")
        result = self.run_smoke()
        self.assertEqual(result["status"], "FAIL", result)
        self.assertEqual(result["returncode"], 0)

    def test_unset_plan_is_unverified(self):
        del self.manifest["smoke"]
        self.build()
        result = self.run_smoke()
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertEqual(result["reason"], "not_declared")

    def test_script_and_artifact_paths_must_stay_in_package(self):
        for command in (["{python}", "../run.py"], ["{python}", "C:/run.py"],
                        ["{python}", "-c", "print(1)"], ["{python}", "run_all.py", "--input=C:/outside.json"]):
            with self.subTest(command=command):
                self.plan["command"] = command
                self.build()
                self.assertEqual(self.run_smoke()["status"], "FAIL")
        self.plan["command"] = ["{python}", "run_all.py"]
        self.plan["expected"][0]["artifact"] = "../outside.json"
        self.build()
        self.assertEqual(self.run_smoke()["status"], "FAIL")

    def test_manual_quote_and_unknown_schema_do_not_execute(self):
        for mutate in (lambda: self.plan["manual"].update(quote="absent command"),
                       lambda: self.plan.update(schema_version=2)):
            mutate()
            self.build()
            with mock.patch("lib.delivery.smoke.subprocess.run", side_effect=AssertionError("must not execute")):
                self.assertEqual(self.run_smoke()["status"], "FAIL")

    def test_manual_command_must_match_argv_even_if_quote_exists(self):
        self.plan["manual"]["quote"] = "Run the small case"
        self.build()
        with mock.patch("lib.delivery.smoke.subprocess.run", side_effect=AssertionError("must not execute")):
            result = self.run_smoke()
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("identify the executed command", result["evidence"])

    def test_quoted_script_name_in_manual_matches_the_command(self):
        (self.root / "code/run small.py").write_text(PROGRAM, encoding="utf-8")
        self.manifest["items"].append({"path": "run small.py", "source": "code/run small.py", "desc": "small case"})
        self.plan["command"] = ["{python}", "run small.py", "--smoke"]
        self.plan["manual"]["quote"] = 'python "run small.py" --smoke'
        (self.root / "运行说明.md").write_text(self.plan["manual"]["quote"], encoding="utf-8")
        self.build()
        self.assertEqual(self.run_smoke()["status"], "PASS")

    def test_report_reuses_only_current_package_receipts_without_running(self):
        result = self.run_smoke()
        fresh = report(self.root, self.out, smoke_result=result)
        self.assertEqual(fresh["status"], "PASS", fresh)
        self.assertFalse(fresh["smoke"]["reused"])
        (self.root / "reports/DELIVERY_CHECK.json").write_text(json.dumps(fresh), encoding="utf-8")
        with mock.patch("lib.delivery.smoke.subprocess.run", side_effect=AssertionError("report must not execute")):
            reused = report(self.root, self.out)
        self.assertEqual(reused["smoke"]["status"], "PASS")
        self.assertTrue(reused["smoke"]["reused"])
        (self.out / "run_all.py").write_text("pass", encoding="utf-8")
        stale = report(self.root, self.out)
        self.assertEqual(stale["status"], "PASS")
        self.assertEqual(stale["smoke"]["status"], "UNVERIFIED")
        self.assertEqual(stale["smoke"]["reason"], "package_changed")

    def test_missing_receipt_does_not_change_legacy_layout_status(self):
        result = report(self.root, self.out)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["coverage"][1]["status"], "UNVERIFIED")

    def test_receipt_unknown_version_is_not_certified(self):
        result = self.run_smoke()
        result["schema_version"] = 2
        self.assertEqual(receipt_status(self.out, result)["status"], "UNVERIFIED")

    def test_incomplete_or_failed_execution_cannot_be_reused_as_pass(self):
        result = self.run_smoke()
        for field, value in (("checks", []), ("returncode", None), ("argv", []), ("returncode", False)):
            with self.subTest(field=field):
                corrupted = dict(result, **{field: value})
                self.assertEqual(receipt_status(self.out, corrupted)["status"], "UNVERIFIED")

    def test_cli_package_leaves_smoke_to_the_explicit_command(self):
        self.plan["expected"][0]["value"] = 0
        self.build()
        output_base = Path(self.tmp.name) / "cli-product"
        argv = [sys.executable, "-B", "-X", "utf8", "-m", "lib.delivery",
                "--root", str(self.root), "--output-dir", str(output_base)]

        built = subprocess.run(argv + ["package"], cwd=PROJECT, capture_output=True,
                               text=True, encoding="utf-8")
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        self.assertFalse((self.root / "reports/DELIVERY_CHECK.json").exists())
        executed = subprocess.run(argv + ["smoke"], cwd=PROJECT, capture_output=True,
                                  text=True, encoding="utf-8")
        self.assertEqual(executed.returncode, 1, executed.stdout + executed.stderr)
        result = json.loads((self.root / "reports/DELIVERY_CHECK.json").read_text(encoding="utf-8"))
        self.assertEqual(result["smoke"]["reason"], "result_mismatch")

    def test_explicit_cli_writes_the_existing_delivery_report(self):
        output_base = Path(self.tmp.name) / "cli-product"
        output = output_base / "提交作品/最新作品"
        shutil.copytree(self.out, output)
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "lib.delivery",
                               "--root", str(self.root), "--output-dir", str(output_base), "smoke"],
                              cwd=PROJECT, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads((self.root / "reports/DELIVERY_CHECK.json").read_text(encoding="utf-8"))
        self.assertEqual(result["smoke"]["status"], "PASS")
        self.assertFalse(result["smoke"]["reused"])
        self.assertEqual(result["smoke"]["package_hash"], package_hash(output))


if __name__ == "__main__":
    unittest.main()
