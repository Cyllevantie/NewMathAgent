# -*- coding: utf-8 -*-
"""跨机自包含哨兵：ZCode 隔离、模型档案、PATH、环境清单与渲染器留痕。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "regression"))
from test_workflow import load_server  # noqa: E402


class StageIsolationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.s = load_server(self.root)
        self.config = self.root / "config"
        self.config.mkdir(exist_ok=True)
        self.profile = {
            "isolate": True,
            "provider": {"providerId": "fma", "providerName": "FMA",
                         "apiType": "openai-chat-completions",
                         "baseUrl": "https://zcode.endpoint.test/v1",
                         "apiKeyEnv": "ZCODE_API_KEY"},
            "modelId": "probe-model", "contextWindow": 500000,
        }
        (self.config / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")

    def test_stage_call_uses_zcode_profile_and_isolated_provider_paths(self):
        captured = {}

        def fake_worker(cmd, sh):
            captured["cmd"] = list(cmd)
            captured["sh"] = sh
            sh.update({"pid": 424242, "rc": 0, "tail": "", "done": True})

        with mock.patch.dict(os.environ, {"ZCODE_API_KEY": "test-api-key"}, clear=False), \
             mock.patch.object(self.s.kernel_mod.ZCodeKernel, "_resolve_launcher",
                               return_value=["fake-zcode"]), \
             mock.patch.object(self.s, "_kernel_worker", side_effect=fake_worker):
            import asyncio
            result = asyncio.run(self.s._call("x", "review"))

        self.assertEqual(result[0], 0)
        self.assertEqual(captured["cmd"][0], "fake-zcode")
        self.assertNotIn("--model", captured["cmd"])
        self.assertNotIn("--settings", captured["cmd"])
        kernel_env = captured["sh"]["kernel_env"]
        home = Path(kernel_env["HOME"])
        self.assertEqual(Path(kernel_env["USERPROFILE"]), home)
        self.assertEqual(Path(kernel_env["ZCODE_DATA_BASE_DIR"]), home)
        provider_path = Path(kernel_env["ZCODE_PERSONAL_PROVIDER_CONFIG_FILE"])
        self.assertEqual(provider_path, home / ".zcode" / "v2" / "provider_config.json")
        self.assertTrue(provider_path.is_file())
        provider = json.loads(provider_path.read_text(encoding="utf-8"))["config"]
        self.assertEqual(provider["defaultModelSelection"]["modelId"], "probe-model")
        self.assertEqual(provider["providerConfigRules"]["providerRules"][0]
                         ["config"]["access"]["apiKey"], "test-api-key")

    def test_prompt_uses_repository_skill_source(self):
        stage = next(s for s in self.s.STAGES if s["id"] == "drawio")
        text = self.s.prompt_for(stage)
        self.assertIn("skills/", text)
        self.assertIn("仓库", text)


class EnvironmentLockTests(unittest.TestCase):
    def test_lock_names_the_hard_and_optional_tools(self):
        lock = json.loads((PROJECT / "config/environment.lock.json").read_text(encoding="utf-8"))
        tools = lock["tools"]
        self.assertEqual(lock["kernel"]["policy"], "zcode")
        self.assertTrue(lock["kernel"]["required"], "ZCode 是项目唯一的硬依赖内核")
        self.assertNotIn("claude", tools)
        self.assertTrue(tools["zcode"]["required"], "ZCode CLI 应是硬依赖")
        self.assertTrue(tools["xelatex"]["required"], "XeLaTeX 应是硬依赖")
        for name in ("drawio", "msedge"):
            self.assertFalse(tools[name]["required"], f"{name} 应是可选依赖")
        for name in ("pandoc", "pdftoppm", "bash", "node"):
            self.assertNotIn(name, tools)
        self.assertIn("latex", lock["fonts"])
        self.assertIn("matplotlib", lock["fonts"])
        profile = json.loads((PROJECT / "config/model_profile.json.example").read_text(encoding="utf-8"))
        self.assertNotIn("kernel", profile)
        self.assertEqual(profile["provider"]["apiKeyEnv"], "ZCODE_API_KEY")
        env_example = (PROJECT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("FMA_ZCODE_DISALLOWED=", env_example)
        self.assertIn("FMA_ZCODE_WORKFLOW_MODE=", env_example)
        self.assertIn("ZCODE_API_KEY=", env_example)
        tinytex = (PROJECT / "config/tinytex-packages.txt").read_text(encoding="utf-8")
        for pkg in ("ctex", "xecjk", "geometry", "booktabs"):
            self.assertIn(pkg, tinytex)

    def test_model_profile_diagnostic_does_not_echo_credentials(self):
        sys.path.insert(0, str(PROJECT / "runtime"))
        import doctor

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "config").mkdir()
            (root / "config/model_profile.json.example").write_text(
                json.dumps({
                    "isolate": True,
                    "provider": {"apiKeyEnv": "ZCODE_API_KEY"},
                    "modelId": "example-model",
                }), encoding="utf-8")
            secret = "should-never-appear-in-doctor-output"
            (root / ".env").write_text(f"ZCODE_API_KEY={secret}\n", encoding="utf-8")

            result = doctor.model_profile_status(root=root, environ={})
            serialized = json.dumps(result)

        self.assertTrue(result["api_key_present"])
        self.assertEqual(result["credential_source"], "dotenv")
        self.assertEqual(result["api_key_env"], "ZCODE_API_KEY")
        self.assertNotIn(secret, serialized)
        self.assertEqual(result["source"], "model_profile.json.example")
        self.assertTrue(any("示例模型档案" in warning for warning in result["warnings"]))
        self.assertTrue(any("占位值" in warning for warning in result["warnings"]))

    def test_zcode_diagnostic_uses_dotenv_with_environment_precedence(self):
        sys.path.insert(0, str(PROJECT / "runtime"))
        import doctor

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".env").write_text(
                "WEBDRIVER_ZCODE=C:/dotenv/zcode.exe\n",
                encoding="utf-8")
            values = doctor._kernel_dotenv_values(root=root, environ={
                "WEBDRIVER_ZCODE": "C:/tools/zcode.exe"})

        self.assertEqual(values, {
            "WEBDRIVER_ZCODE": "C:/tools/zcode.exe",
        })


class RendererCheckTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "figures").mkdir()
        (self.root / "reports").mkdir()
        (self.root / "figures/fig_roadmap.pdf").write_bytes(b"pdf")

    def _check(self):
        import importlib.util
        p = PROJECT / "skills/7Route-diagram/scripts/check_renderer.py"
        spec = importlib.util.spec_from_file_location("check_renderer_probe", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.issues(self.root)

    def test_missing_renderer_is_flagged(self):
        (self.root / "reports/DRAWIO_REPORT.md").write_text("# report\n", encoding="utf-8")
        self.assertTrue(self._check())

    def test_explicit_renderer_passes(self):
        (self.root / "reports/DRAWIO_REPORT.md").write_text(
            "## 导出与自检记录\nrenderer: matplotlib（本机无 DrawIO）\n", encoding="utf-8")
        self.assertEqual(self._check(), [])

    def test_a_nearby_mention_does_not_count_as_the_renderer_value(self):
        """`渲染器：make_roadmap.py` 后文随手提到 matplotlib 不算留痕。"""
        (self.root / "reports/DRAWIO_REPORT.md").write_text(
            "## 导出与自检记录\n渲染器：`figures/make_roadmap.py`\n"
            "以下是环境备注。\n本机安装了 matplotlib 3.11。\n", encoding="utf-8")
        self.assertTrue(self._check())


class DocumentationSentinelTests(unittest.TestCase):
    def test_live_skills_do_not_name_user_level_skills(self):
        offenders = []
        for p in (PROJECT / "skills").rglob("*.md"):
            text = p.read_text(encoding="utf-8", errors="replace")
            for name in ("scibox-diagram", "scientific-figure-making"):
                if name in text:
                    offenders.append(f"{p.relative_to(PROJECT)}: {name}")
        self.assertEqual(offenders, [], "项目技能里又点名了用户级 skill：" + "; ".join(offenders))

    def test_coding_skill_requires_no_bytecode_in_submission(self):
        text = (PROJECT / "skills/4Coding-and-computation/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("sys.dont_write_bytecode", text)

    def test_roadmap_skill_requires_renderer_provenance(self):
        skill_dir = PROJECT / "skills/7Route-diagram"
        text = "\n".join(
            [(skill_dir / "SKILL.md").read_text(encoding="utf-8")]
            + [p.read_text(encoding="utf-8") for p in sorted((skill_dir / "references").glob("*.md"))]
        )
        self.assertIn("renderer: drawio", text)
        self.assertIn("renderer: matplotlib", text)


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(PROJECT / "runtime"))
        import bootstrap
        self.bootstrap = bootstrap
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()

    def test_write_runtime_config_preserves_tools(self):
        cfg = self.root / "config/runtime.local.json"
        cfg.write_text(json.dumps({"python": "old", "tool_directories": ["D:/tex"]}),
                       encoding="utf-8")
        self.bootstrap.write_runtime_config(sys.executable, self.root)
        got = json.loads(cfg.read_text(encoding="utf-8"))
        self.assertEqual(got["python"], str(Path(sys.executable)))
        self.assertEqual(got["tool_directories"], ["D:/tex"])

    def test_main_skip_install_only_writes_config(self):
        rc = self.bootstrap.main(["--root", str(self.root), "--skip-install",
                                  "--python", sys.executable, "--tools", "D:/tex"])
        self.assertEqual(rc, 0)
        got = json.loads((self.root / "config/runtime.local.json").read_text(encoding="utf-8"))
        self.assertEqual(got["python"], str(Path(sys.executable)))
        self.assertEqual(got["tool_directories"], ["D:/tex"])

    def test_setup_bat_is_ascii_and_calls_bootstrap(self):
        p = PROJECT / "setup.bat"
        self.assertTrue(p.is_file())
        raw = p.read_bytes()
        self.assertTrue(all(b < 128 for b in raw), "setup.bat 含非 ASCII 字节")
        self.assertIn("runtime\\bootstrap.py", raw.decode("ascii"))
        run = (PROJECT / "run.bat").read_text(encoding="ascii")
        self.assertIn("setup.bat", run, "run.bat 首次缺配置时应自动调 setup.bat")

    def test_skills_index_covers_every_skill_dir(self):
        idx = json.loads((PROJECT / "skills/skills.sh.json").read_text(encoding="utf-8"))
        names = [n for sec in idx["sections"] for n in sec["skills"]]
        dirs = sorted(p.name for p in (PROJECT / "skills").iterdir()
                      if (p / "SKILL.md").is_file())
        self.assertEqual(sorted(names), dirs)


class LaunchPathTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(PROJECT / "runtime"))
        import launch
        self.launch = launch

    def test_project_python_directory_enters_path(self):
        old = os.environ.get("PATH", "")
        self.addCleanup(lambda: os.environ.__setitem__("PATH", old))
        with mock.patch.object(self.launch, "configured_python", return_value=sys.executable):
            d = self.launch.apply_python_dir()
        self.assertTrue(d)
        self.assertIn(d, os.environ["PATH"].split(os.pathsep))

    def test_missing_configured_python_fails_instead_of_falling_back(self):
        with mock.patch.object(self.launch, "configured_python",
                               return_value=str(PROJECT / "没有这个解释器.exe")):
            code = self.launch.maybe_reexec_into_project_python([])
        self.assertIsNotNone(code)
        self.assertEqual(code.returncode, 2)


class RenderPagesTests(unittest.TestCase):
    """Built-in PyMuPDF PDF-to-PNG renderer replaces external pdftoppm."""

    def _make_sample_pdf(self, path: Path, pages: int = 3) -> None:
        import pymupdf as fitz

        with fitz.open() as doc:
            for idx in range(pages):
                page = doc.new_page(width=200, height=200)
                page.insert_text((20, 40), f"Page {idx + 1}")
            doc.save(str(path))

    def test_render_full_and_selective_pages_and_cli(self):
        from lib.publication.checks import render_pdf_pages

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf = root / "sample.pdf"
            self._make_sample_pdf(pdf, pages=3)

            full_dir = root / "full"
            res = render_pdf_pages(pdf, full_dir, dpi=72)
            self.assertEqual(res["total_pages"], 3)
            self.assertEqual(res["rendered_pages"], [1, 2, 3])
            for idx in (1, 2, 3):
                png = full_dir / f"page-{idx:03d}.png"
                self.assertTrue(png.is_file(), png)
                self.assertEqual(png.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            sel_dir = root / "sel"
            sel = render_pdf_pages(pdf, sel_dir, dpi=72, pages="1,3")
            self.assertEqual(sel["rendered_pages"], [1, 3])
            self.assertTrue((sel_dir / "page-001.png").is_file())
            self.assertFalse((sel_dir / "page-002.png").exists())
            self.assertTrue((sel_dir / "page-003.png").is_file())

            with self.assertRaises(ValueError):
                render_pdf_pages(pdf, sel_dir, pages="0")
            with self.assertRaises(ValueError):
                render_pdf_pages(pdf, sel_dir, pages="99")

            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "lib.publication",
                    "--root",
                    str(root),
                    "render-pages",
                    "sample.pdf",
                    "cli_out",
                    "--dpi",
                    "72",
                    "--pages",
                    "2",
                ],
                cwd=str(PROJECT),
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["rendered_pages"], [2])
            self.assertTrue((root / "cli_out/page-002.png").is_file())


if __name__ == "__main__":
    unittest.main()
