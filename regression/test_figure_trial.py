"""Isolated figure inputs and the two-stage orchestration boundary."""
from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from lib.visualization import trial

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills/research-figures/data-figures/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import figure_lock
from lib.web.check_data_freeze import check as check_freeze
from lib.problem_contract import validate


class FigureTrialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "workspace"
        trial.prepare_workspace(self.root)

    def read(self, name):
        return json.loads((self.root / name).read_text(encoding="utf-8"))

    def run_trial(self, **kwargs):
        return asyncio.run(trial.run_trial(self.root, **kwargs))

    def runner(self, root, prompt, sid):
        report = "DRAWIO_REPORT.md" if sid == "drawio" else "FIGURE_REVIEW_REPORT.md"
        (root / "reports" / report).write_text("fixture boundary report\n" * 10,
                                             encoding="utf-8")
        return 0, "fixture runner", False

    def enable_live_tools(self, profile=True):
        marker = self.read(trial.MARKER)
        marker["with_tools"] = True
        trial._json(self.root / trial.MARKER, marker)
        for name in ("skills/7Route-diagram/SKILL.md", "skills/8Figure-gate/SKILL.md",
                     "skills/research-figures/data-figures/scripts/studio.py",
                     "config/runtime.local.json"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}", encoding="utf-8")
        if profile:
            trial._json(self.root / trial.MODEL_PROFILE, {
                "modelId": "fixture-model",
                "provider": {
                    "baseUrl": "https://fixture.example/v1",
                    "apiType": "openai-compatible",
                    "apiKeyEnv": "ZCODE_API_KEY",
                },
            })

    def test_fixture_contains_real_v2_locks_and_valid_freeze(self):
        self.assertEqual(self.read("reports/CLAIMS.json")["schema_version"], 2)
        self.assertEqual(self.read("figures/DATA_MANIFEST.json")["schema_version"], 2)
        for name in ("coverage", "response"):
            lock = self.read(f"figures/{name}.lock.json")
            self.assertEqual(lock["schema_version"], 2)
            self.assertEqual(lock["owner"], "4Coding-and-computation")
            self.assertEqual(figure_lock.verify_one(self.root, name, check_meta=False), [])
        self.assertTrue(check_freeze(self.root)["ok"])

    def test_fixture_has_a_valid_upstream_problem_contract(self):
        result = validate(self.root, stage="figreview")
        self.assertEqual(result, [])
        self.assertIn("reports/PROBLEM_CONTRACT.json", self.read(trial.MARKER)["immutable"])

    def test_upstream_reports_are_prepared_and_frozen(self):
        marker_hashes = self.read(trial.MARKER)["immutable"]
        frozen_hashes = self.read("figures/DATA_FREEZE.json")["source_hash"]
        for name in ("reports/FIGURE_TASKS.md", "reports/RESULTS_REPORT.md"):
            with self.subTest(report=name):
                report = self.root / name
                self.assertIn("Q1.1", report.read_text(encoding="utf-8"))
                self.assertIn("Q2.1", report.read_text(encoding="utf-8"))
                self.assertEqual(marker_hashes[name], trial._sha(report))
                self.assertEqual(frozen_hashes[name], marker_hashes[name])
        (self.root / "reports/FIGURE_TASKS.md").write_text("changed", encoding="utf-8")
        with patch.object(trial, "_load_driver") as loader:
            with self.assertRaisesRegex(ValueError, "源材料已改变"):
                self.run_trial()
            loader.assert_not_called()

    def test_fixture_is_not_a_finite_volume_case_or_reference_image(self):
        model = (self.root / "reports/ANALYSIS_MODELING_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("交集", model)
        self.assertFalse(any(self.root.rglob("*.png")))
        self.assertFalse(any(self.root.rglob("*.pdf")))
        self.assertFalse(self.read(trial.MARKER)["reference_images_provided"])

    def test_default_never_calls_model_and_stops_after_figure_review(self):
        result = self.run_trial()
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["stage_calls"], ["drawio", "figreview"])
        self.assertEqual(result["model_stage_calls"], 0)
        self.assertEqual(result["model_api_calls"], 0)
        self.assertEqual(result["validation_scope"], "stage_boundary_only")
        self.assertFalse(result["figure_review_passed"])
        self.assertEqual(result["stopped_after"], "figreview")
        self.assertEqual(result["input_changes"], [])
        self.assertFalse((self.root / "paper").exists())

    def test_runner_never_receives_write_or_other_stages(self):
        calls = []

        def runner(root, prompt, sid):
            calls.append(sid)
            self.assertIn(sid, trial.STAGES)
            return self.runner(root, prompt, sid)

        result = self.run_trial(runner=runner)
        self.assertTrue(result["ok"], result)
        self.assertEqual(calls, ["drawio", "figreview"])

    def test_input_mutation_stops_before_review(self):
        def runner(root, prompt, sid):
            response = self.runner(root, prompt, sid)
            (root / "request/problem.md").write_text("changed", encoding="utf-8")
            return response

        result = self.run_trial(runner=runner)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage_calls"], ["drawio"])
        self.assertIn("request/problem.md", result["input_changes"])

    def test_missing_output_does_not_advance_to_review(self):
        result = self.run_trial(runner=lambda root, prompt, sid: (0, "no output", False))
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage_calls"], ["drawio"])

    def test_handback_does_not_run_a_producer_or_review(self):
        def runner(root, prompt, sid):
            (root / "reports/HANDBACK_REQUEST.md").write_text(
                "target: code\nreason: fixture boundary\n", encoding="utf-8")
            return 0, "handback", False

        result = self.run_trial(runner=runner)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage_calls"], ["drawio"])

    def test_changed_prepared_source_is_rejected_before_running(self):
        (self.root / "figures/coverage.lock.json").write_text("{}", encoding="utf-8")
        with patch.object(trial, "_load_driver") as loader:
            with self.assertRaisesRegex(ValueError, "源材料已改变"):
                self.run_trial()
            loader.assert_not_called()

    def test_live_requires_tools_and_cannot_mix_mock_runner(self):
        with self.assertRaisesRegex(ValueError, "工具快照"):
            self.run_trial(live=True)
        marker = self.read(trial.MARKER)
        marker["with_tools"] = True
        trial._json(self.root / trial.MARKER, marker)
        with self.assertRaisesRegex(ValueError, "离线runner"):
            self.run_trial(live=True, runner=self.runner)

    def test_live_rejects_missing_zcode_credential_before_loading_driver(self):
        self.enable_live_tools()
        project = Path(self.temp.name) / "project"
        project.mkdir()
        (project / ".env").write_text("", encoding="utf-8")
        with patch.object(trial, "PROJECT", project), patch.dict(os.environ, {}, clear=True), \
                patch.object(trial, "_load_driver") as loader:
            with self.assertRaisesRegex(ValueError, "ZCode 配置"):
                self.run_trial(live=True)
            loader.assert_not_called()

    def test_existing_directory_is_not_overwritten(self):
        with self.assertRaisesRegex(ValueError, "必须为空"):
            trial.prepare_workspace(self.root)

    def test_tool_snapshot_does_not_copy_local_config_or_credentials(self):
        source = Path(self.temp.name) / "source"
        target = Path(self.temp.name) / "tools"
        for name in ("lib", "config", "docs", "skills/7Route-diagram",
                     "skills/8Figure-gate", "skills/research-figures", "skills/_references"):
            (source / name).mkdir(parents=True, exist_ok=True)
        for name in ("AGENTS.md", "README.md"):
            (source / name).write_text("fixture", encoding="utf-8")
        for name in ("runtime.local.json", "delivery.local.json", ".env"):
            (source / "config" / name).write_text("private", encoding="utf-8")
        (source / "config/visualization.json").write_text("{}", encoding="utf-8")
        trial._json(source / trial.MODEL_PROFILE, {
            "modelId": "fixture-model",
            "provider": {
                "baseUrl": "https://fixture.example/v1",
                "apiType": "openai-compatible",
                "apiKeyEnv": "ZCODE_API_KEY",
                "apiKey": "private-profile-secret",
            },
        })
        with patch.object(trial, "PROJECT", source):
            trial._copy_tools(target)
        runtime = json.loads((target / "config/runtime.local.json").read_text(encoding="utf-8"))
        self.assertEqual(runtime, {"python": sys.executable, "tool_directories": []})
        self.assertTrue((target / "config/visualization.json").is_file())
        self.assertFalse((target / "config/delivery.local.json").exists())
        self.assertFalse((target / "config/.env").exists())
        profile = json.loads((target / trial.MODEL_PROFILE).read_text(encoding="utf-8"))
        self.assertEqual(profile["provider"]["apiKeyEnv"], "ZCODE_API_KEY")
        self.assertNotIn("apiKey", profile["provider"])
        self.assertNotIn("private-profile-secret", json.dumps(profile))

    def test_live_rejects_a_missing_tool_snapshot_before_loading(self):
        marker = self.read(trial.MARKER)
        marker["with_tools"] = True
        trial._json(self.root / trial.MARKER, marker)
        env = {"ZCODE_API_KEY": "fixture"}
        with patch.dict(os.environ, env), patch.object(trial, "_load_driver") as loader:
            with self.assertRaisesRegex(ValueError, "工具快照不完整"):
                self.run_trial(live=True)
            loader.assert_not_called()

    def test_live_stops_after_the_first_stalled_call_and_passes_a_finite_cap(self):
        self.enable_live_tools()
        project = Path(self.temp.name) / "project"
        project.mkdir()
        (project / ".env").write_text(
            'export ZCODE_API_KEY="fixture-secret"\nWEBDRIVER_ZCODE=C:/fixture/zcode.exe\n',
            encoding="utf-8")

        model_call = AsyncMock(return_value=(1, "fixture timeout", True))

        class FakeDriver:
            STAGES = [{"id": "drawio", "report": "DRAWIO_REPORT.md"},
                      {"id": "figreview", "report": "FIGURE_REVIEW_REPORT.md"}]

            def __init__(self):
                self.state = {}
                self.ZCODE_MODE = "yolo"
                self._call = model_call

            async def run_stage(self, stage):
                if self.ZCODE_MODE != "edit":
                    raise AssertionError("live trial did not select ZCode edit mode")
                code, _, _ = await self._call("fixture", stage["id"], cap=1200)
                return "ok" if code == 0 else "failed"

        driver = FakeDriver()

        def load_driver(root, *, live=False):
            self.assertTrue(live)
            self.assertEqual(driver.ZCODE_MODE, "yolo")
            self.assertEqual(os.environ.get("ZCODE_API_KEY"), "fixture-secret")
            self.assertEqual(os.environ.get("WEBDRIVER_ZCODE"), "C:/fixture/zcode.exe")
            profile = json.loads((root / trial.MODEL_PROFILE).read_text(encoding="utf-8"))
            self.assertEqual(profile["modelId"], "fixture-model")
            self.assertNotIn("apiKey", profile["provider"])
            return driver

        with patch.object(trial, "PROJECT", project), patch.dict(os.environ, {}, clear=True), \
                patch.object(trial, "_load_driver", side_effect=load_driver):
            result = self.run_trial(live=True)
            self.assertNotIn("ZCODE_API_KEY", os.environ)
            self.assertNotIn("WEBDRIVER_ZCODE", os.environ)
        self.assertFalse(result["ok"])
        self.assertEqual(result["stage_calls"], ["drawio"])
        self.assertEqual(result["stopped_after"], "drawio")
        self.assertEqual(result["model_stage_cap_seconds"], trial.LIVE_STAGE_CAP_S)
        model_call.assert_awaited_once()
        self.assertEqual(model_call.await_args.kwargs["cap"], trial.LIVE_STAGE_CAP_S)

    def test_live_rejects_missing_profile_before_loading_driver(self):
        self.enable_live_tools(profile=False)
        project = Path(self.temp.name) / "project"
        project.mkdir()
        (project / ".env").write_text("ZCODE_API_KEY=fixture\n", encoding="utf-8")
        with patch.object(trial, "PROJECT", project), patch.dict(os.environ, {}, clear=True), \
                patch.object(trial, "_load_driver") as loader:
            with self.assertRaisesRegex(ValueError, "模型档案"):
                self.run_trial(live=True)
            loader.assert_not_called()

    def test_project_directory_is_never_a_trial_target(self):
        for target in (PROJECT, PROJECT / "tmp/trial", PROJECT.parent):
            with self.subTest(target=target):
                with self.assertRaisesRegex(ValueError, "独立"):
                    trial._workspace(target)


if __name__ == "__main__":
    unittest.main()
