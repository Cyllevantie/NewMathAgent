# -*- coding: utf-8 -*-
"""跨机自包含哨兵：项目技能、模型键、PATH、环境清单与渲染器留痕。

这些用例对应 2026-10-30 的“参考别的 agent 项目做隔离”改动：
  · 阶段 claude -p 只加载 project/local，用户级 skills/settings/MCP 不进来；
  · 模型/子 agent/小模型键全部随 `--settings` 递；
  · 项目技能注册到 `.claude/skills`，并有可检出的漂移台账；
  · launch.py 把项目解释器目录放进 PATH，配置缺解释器时硬失败；
  · fig_roadmap 报告必须写 renderer。
"""
import json
import os
import shutil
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


class ModelEnvArgsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.s = load_server(self.root)

    def test_api_key_only_is_passed_via_settings(self):
        env = {"ANTHROPIC_BASE_URL": "https://api.probe.test/anthropic",
               "ANTHROPIC_API_KEY": "sk-probe-not-a-real-key",
               "ANTHROPIC_MODEL": "probe-model[1M]"}
        args = self.s._model_settings_args(env)
        self.assertIn("--settings", args)
        got = json.loads(args[args.index("--settings") + 1])["env"]
        self.assertEqual(got["ANTHROPIC_API_KEY"], "sk-probe-not-a-real-key")
        self.assertEqual(got["ANTHROPIC_MODEL"], "probe-model[1M]")

    def test_subagent_and_small_fast_are_passed(self):
        env = {"ANTHROPIC_AUTH_TOKEN": "sk-probe-not-a-real-key",
               "CLAUDE_CODE_SUBAGENT_MODEL": "probe-sub",
               "ANTHROPIC_SMALL_FAST_MODEL": "probe-fast"}
        got = json.loads(self.s._model_settings_args(
            env, project_keys={"CLAUDE_CODE_SUBAGENT_MODEL",
                               "ANTHROPIC_SMALL_FAST_MODEL"})[1])["env"]
        self.assertEqual(got["CLAUDE_CODE_SUBAGENT_MODEL"], "probe-sub")
        self.assertEqual(got["ANTHROPIC_SMALL_FAST_MODEL"], "probe-fast")

    def test_no_credentials_still_means_no_interference(self):
        """对照组：没有令牌/API_KEY ⇒ 不塞 --settings，保留登录态用户凭据。"""
        self.assertEqual(self.s._model_settings_args(
            {"ANTHROPIC_BASE_URL": "https://api.probe.test", "ANTHROPIC_MODEL": "m"}), [])

    def test_inherited_user_aliases_are_not_forwarded(self):
        """驱动从 Claude Code 继承了用户级 env 时，不能把那些档位再塞进 --settings。"""
        env = {"ANTHROPIC_AUTH_TOKEN": "sk-probe-not-a-real-key",
               "CLAUDE_CODE_SUBAGENT_MODEL": "from-user-settings",
               "ANTHROPIC_DEFAULT_HAIKU_MODEL": "from-user-settings"}
        got = json.loads(self.s._model_settings_args(
            env, project_keys={"ANTHROPIC_AUTH_TOKEN"})[1])["env"]
        self.assertNotIn("CLAUDE_CODE_SUBAGENT_MODEL", got)
        self.assertNotIn("ANTHROPIC_DEFAULT_HAIKU_MODEL", got)


class StageIsolationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.s = load_server(self.root)
        self.captured = {}
        captured = self.captured

        def fake_worker(cmd, sh):
            captured["cmd"] = list(cmd)
            sh.update({"pid": 424242, "rc": 0, "tail": "", "done": True})

        self._real_worker = self.s._claude_worker
        self.s._claude_worker = fake_worker
        self.addCleanup(setattr, self.s, "_claude_worker", self._real_worker)
        # 这一组断的是「Claude 内核的 argv 隔离」：ZCode 侧没有这些 flag（模型/隔离全走配置文件），
        #   所以必须显式钉住内核，否则 FMA_KERNEL 缺省 zcode 时这一组会在别的层面失败。
        patcher = mock.patch.dict(os.environ, {"FMA_KERNEL": "claude"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def _spawn_cmd(self):
        import asyncio
        asyncio.run(self.s._call("x", "review"))
        return self.captured["cmd"]

    def test_stage_is_project_only_and_mcp_is_strict(self):
        cmd = self._spawn_cmd()
        i = cmd.index("--setting-sources")
        self.assertEqual(cmd[i + 1], "project,local")
        self.assertIn("--strict-mcp-config", cmd)

    def test_stage_disables_skill_tool_by_default(self):
        cmd = self._spawn_cmd()
        self.assertIn("--disable-slash-commands", cmd,
                      "默认必须关掉用户级 skill 发现；项目阶段读的是 skills/<name>/SKILL.md")

    def test_prompt_forbids_user_level_skills(self):
        stage = next(s for s in self.s.STAGES if s["id"] == "drawio")
        text = self.s.prompt_for(stage)
        self.assertIn("技能边界", text)
        self.assertIn("禁止调用", text)
        self.assertIn("~/.claude/skills", text)


class AgentModelTests(unittest.TestCase):
    def test_every_project_agent_explicitly_inherits_the_main_model(self):
        agents = json.loads((PROJECT / "config/agents.json").read_text(encoding="utf-8"))
        bad = [name for name, spec in agents.items()
               if not isinstance(spec, dict) or spec.get("model") != "inherit"]
        self.assertEqual(bad, [], f"这些子 agent 没有显式 model: inherit：{bad}")


class EnvironmentLockTests(unittest.TestCase):
    def test_lock_names_the_hard_and_optional_tools(self):
        lock = json.loads((PROJECT / "config/environment.lock.json").read_text(encoding="utf-8"))
        tools = lock["tools"]
        for name in ("claude", "xelatex"):
            self.assertTrue(tools[name]["required"], f"{name} 应是硬依赖")
        for name in ("drawio", "msedge"):
            self.assertFalse(tools[name]["required"], f"{name} 应是可选依赖")
        for name in ("pandoc", "pdftoppm", "bash", "node"):
            self.assertNotIn(name, tools)
        self.assertIn("latex", lock["fonts"])
        self.assertIn("matplotlib", lock["fonts"])
        tinytex = (PROJECT / "config/tinytex-packages.txt").read_text(encoding="utf-8")
        for pkg in ("ctex", "xecjk", "geometry", "booktabs"):
            self.assertIn(pkg, tinytex)


class SkillRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("alpha", "beta"):
            d = self.root / "skills" / name
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"# {name}\n", encoding="utf-8")
            (d / "payload.txt").write_text(name, encoding="utf-8")
        sys.path.insert(0, str(PROJECT / "runtime"))
        import sync_project_skills
        self.sync_mod = sync_project_skills

    def test_write_check_and_drift(self):
        self.assertEqual(self.sync_mod.sync(self.root, write=True), [])
        self.assertTrue((self.root / ".claude/skills/alpha/SKILL.md").is_file())
        self.assertEqual(self.sync_mod.sync(self.root, write=False), [])
        (self.root / "skills/alpha/payload.txt").write_text("changed", encoding="utf-8")
        issues = self.sync_mod.sync(self.root, write=False)
        self.assertTrue(any("漂移" in x for x in issues), issues)
        self.assertEqual(self.sync_mod.sync(self.root, write=True), [])
        self.assertEqual(self.sync_mod.sync(self.root, write=False), [])

    def test_stale_projection_is_removed(self):
        self.sync_mod.sync(self.root, write=True)
        shutil.rmtree(self.root / "skills/beta")
        issues = self.sync_mod.sync(self.root, write=False)
        self.assertTrue(any("多余" in x for x in issues), issues)
        self.sync_mod.sync(self.root, write=True)
        self.assertFalse((self.root / ".claude/skills/beta").exists())

    def test_main_skips_projection_under_zcode_kernel(self):
        '''FMA_KERNEL=zcode 时这层投影是空转：ZCode 不从 .claude/skills 发现技能。

        留着它只会让人以为「项目技能已经注册过了」。claude 内核或显式
        --kernel-agnostic 才真跑。
        '''
        import contextlib
        import io as _io
        import json as _json
        buf = _io.StringIO()
        with mock.patch.dict(os.environ, {"FMA_KERNEL": "zcode"}, clear=False),                 contextlib.redirect_stdout(buf):
            rc = self.sync_mod.main(["--json"])
        self.assertEqual(rc, 0)
        data = _json.loads(buf.getvalue().strip().splitlines()[-1])
        self.assertEqual(data.get("status"), "skipped", data)
        self.assertFalse((self.root / ".claude/skills").exists())

    def test_clean_removes_projection(self):
        self.sync_mod.sync(self.root, write=True)
        self.assertTrue((self.root / ".claude/skills").is_dir())
        self.sync_mod.clean(self.root)
        self.assertFalse((self.root / ".claude/skills").exists())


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
