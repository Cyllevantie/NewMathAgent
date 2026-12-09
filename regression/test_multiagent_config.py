# -*- coding: utf-8 -*-
"""多 agent 配置哨兵：hooks / 自定义子 agent / 面板锁 / 驱动接线。

这些配置没有类型检查：settings.json 写错一个事件名、agents.json 少一个角色、
server.py 忘了传 --agents，都要等阶段真跑起来才发现。这里只做静态存在性与 JSON 校验。
"""
import json
import re
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


class MultiAgentConfigTests(unittest.TestCase):
    def test_settings_hooks_point_to_existing_script(self):
        data = json.loads((PROJECT / ".claude/settings.json").read_text(encoding="utf-8"))
        hooks = data.get("hooks") or {}
        for event in ("PreToolUse", "PostToolUse", "SubagentStop", "Stop"):
            self.assertIn(event, hooks, event)
        specs = [h for rule in hooks["PreToolUse"] for h in rule.get("hooks", [])]
        self.assertTrue(specs)
        # exec form：command 是可执行文件，args 用 CLAUDE_PROJECT_DIR 占位，
        # 避免把绝对路径烤进 settings（换目录部署后 hook 会静默失效）。
        self.assertTrue(any(str(h.get("command", "")).lower().endswith("python")
                            for h in specs), specs)
        self.assertTrue(any("${CLAUDE_PROJECT_DIR}" in " ".join(h.get("args", []))
                            and "runtime/hooks/fma_hook.py" in " ".join(h.get("args", []))
                            for h in specs), specs)
        self.assertTrue((PROJECT / "runtime" / "hooks" / "fma_hook.py").is_file())

    def test_agents_json_has_panel_roles(self):
        agents = json.loads((PROJECT / "config" / "agents.json").read_text(encoding="utf-8"))
        need = {
            "idea-mechanism", "idea-data", "idea-adversarial", "idea-optimization",
            "review-math", "review-intent", "review-mechanism", "review-data-design",
            "review-innovation",
            "audit-metrics", "audit-leakage", "audit-repro",
            "robust-params", "robust-resample", "robust-extreme",
            "fig-candidate",
            "paper-claims", "paper-format",
            "verify-drift", "verify-build", "verify-figures", "verify-package",
            "demo-design",
            "lit-mechanism", "lit-method", "lit-cn",
        }
        missing = need - set(agents)
        self.assertFalse(missing, "agents.json 缺角色：%s" % sorted(missing))
        for name, spec in agents.items():
            self.assertTrue(spec.get("description"), name)
            self.assertTrue(spec.get("prompt"), name)
        # 新加的两个角色不能只剩“有 prompt”：视角/台账关键词必须还在。
        self.assertIn("失败模式", agents["idea-adversarial"]["prompt"])
        self.assertIn("可证伪", agents["idea-adversarial"]["prompt"])
        self.assertIn("INNOVATION_LEDGER", agents["review-innovation"]["prompt"])
        self.assertIn("主答案护栏", agents["review-innovation"]["prompt"])

    def test_verify_roles_match_the_skill(self):
        """⑮ SKILL 里的 verify-* 子 agent 与 config/agents.json 必须一一对应。

        只校验旧名单存在，SKILL 改名后不会暴露；这里做双向集合相等，
        防止新名字没注册（退化成 general-purpose）或旧内容审查角色残留。
        """
        agents = json.loads((PROJECT / "config" / "agents.json").read_text(encoding="utf-8"))
        skill = (PROJECT / "skills/15Verification/SKILL.md").read_text(encoding="utf-8")
        names = set(re.findall(r"verify-[a-z]+", skill))
        registered = {name for name in agents if name.startswith("verify-")}
        self.assertEqual(names, registered,
                         "⑮ SKILL 与 config/agents.json 的 verify-* 角色不一致")

    def test_panel_lock_protocol_exists(self):
        text = (PROJECT / "skills" / "_references" / "stage_discipline.md").read_text(encoding="utf-8")
        self.assertIn(".fma_panel_lock", text)
        self.assertIn("多 agent 面板的锁协议", text)

    def test_server_wires_agents_mcp_and_effort(self):
        """内核层的 argv 拼装已搬到 `lib/web/kernel/`（见该包 README）。

        断言分两半，防止「搬走之后没人再传」：
          · 驱动侧仍要把 agents/mcp/effort/阶段归属**传给**内核（CallSpec）；
          · Claude 内核侧仍要把它们翻成自己的 flag。
        """
        server = (PROJECT / "lib" / "web" / "server.py").read_text(encoding="utf-8")
        self.assertIn("STAGE_MCP", server)
        self.assertIn("STAGE_EFFORT", server)
        self.assertIn('env["FMA_STAGE"]', server)
        self.assertIn("kernel_mod.base.CallSpec", server)
        claude = (PROJECT / "lib" / "web" / "kernel" / "claude.py").read_text(encoding="utf-8")
        self.assertIn('"--agents"', claude)
        self.assertIn("--mcp-config", claude)
        self.assertIn('"--effort"', claude)
        zcode = (PROJECT / "lib" / "web" / "kernel" / "zcode.py").read_text(encoding="utf-8")
        self.assertIn('"--prompt"', zcode)
        self.assertIn('"--mode"', zcode)
        self.assertIn('stream-json', zcode)
        self.assertIn("--disallowed-tools", zcode)

    def test_literature_mcp_config_is_pinned_and_portable(self):
        # `literature.json` is a local opt-in file and is gitignored; the
        # checked-in example is what a fresh clone must be able to validate.
        path = PROJECT / "config" / "mcp" / "literature.json.example"
        data = json.loads(path.read_text(encoding="utf-8"))
        servers = data.get("mcpServers") or {}
        self.assertIn("arxiv", servers)

        arxiv = servers["arxiv"]
        self.assertEqual(arxiv.get("command"), "python")
        arxiv_args = arxiv.get("args") or []
        self.assertIn("runtime/mcp/launch_uvx.py", arxiv_args)
        self.assertIn("arxiv-mcp-server==0.8.2", arxiv_args)
        self.assertIn("arxiv-mcp-server", arxiv_args)
        storage = arxiv_args[arxiv_args.index("--storage-path") + 1]
        self.assertEqual(storage, "runtime/mcp/arxiv-papers")
        self.assertNotRegex(storage, r"^[A-Za-z]:")

        example = PROJECT / "config" / "mcp" / "literature.json.example"
        self.assertTrue(example.is_file())
        example_data = json.loads(example.read_text(encoding="utf-8"))
        self.assertIn("arxiv", example_data.get("mcpServers") or {})

        launcher = PROJECT / "runtime" / "mcp" / "launch_uvx.py"
        self.assertTrue(launcher.is_file())
        text = launcher.read_text(encoding="utf-8")
        self.assertIn("--default-index", text)
        self.assertIn("pypi.tuna.tsinghua.edu.cn", text)
        self.assertIn("WebSearch", text)

        # paper-search is optional: if a user adds it, it must also use the
        # project launcher and a pinned package instead of a bare uvx call.
        optional = PROJECT / "config" / "mcp" / "literature.paper-search.json.example"
        self.assertTrue(optional.is_file())
        if optional.is_file():
            search = json.loads(optional.read_text(encoding="utf-8"))["mcpServers"]["paper-search"]
            self.assertEqual(search.get("command"), "python")
            self.assertIn("runtime/mcp/launch_uvx.py", search.get("args") or [])
            self.assertIn("paper-search-mcp==0.1.4", search.get("args") or [])
            self.assertIn("mcp<2", search.get("args") or [])

    def test_hook_uses_utf8_and_additional_context(self):
        text = (PROJECT / "runtime" / "hooks" / "fma_hook.py").read_text(encoding="utf-8")
        self.assertIn('reconfigure(encoding="utf-8"', text)
        self.assertIn("hookSpecificOutput", text)
        self.assertIn("additionalContext", text)

    def test_stage_import_does_not_run_server_startup(self):
        """阶段 agent import server 只为拿 STAGES/门禁函数，不许顺带恢复状态、写日志。

        旧实现把 `_clock_load/_load_pending/_restore_*` 放在模块级：agent 一 import
        就会算指纹、跑机械地板、往 web_run.log 追加行，甚至重写 verdict 档。
        修复用 FMA_STAGE 区分"阶段子进程"与"服务器本进程"。
        """
        text = (PROJECT / "lib" / "web" / "server.py").read_text(encoding="utf-8")
        self.assertIn('if not os.environ.get("FMA_STAGE"):', text)
        self.assertIn("_clock_load()", text)
        self.assertIn("_load_pending()", text)



class ClaudeSettingsKeyTests(unittest.TestCase):
    '''.claude/settings.json 只服务 Claude 回退内核，且不许写 CLI 不认的键。

    三条都是实测/核实报告里的结论：
      · settings 的 env 块放 CLAUDE_CODE_EFFORT_LEVEL 会压过 --effort（按阶段配档位失效）；
      · ultracode / enableWorkflows 不是 CLI 的键（CLI 是 disableWorkflows +
        workflowKeywordTriggerEnabled，缺省 true），写了等于没写；
      · effortLevel / maxEffortLevel 是产品专有键，不该在这里重复声明。
    '''

    FORBIDDEN = ("ultracode", "enableWorkflows", "effortLevel", "maxEffortLevel")

    def _settings(self):
        return json.loads((PROJECT / ".claude" / "settings.json").read_text(encoding="utf-8"))

    def test_no_cli_unknown_keys(self):
        data = self._settings()
        for key in self.FORBIDDEN:
            self.assertNotIn(key, data, key + " 不是 CLI 认的键，写了等于没写")
        self.assertNotIn("CLAUDE_CODE_EFFORT_LEVEL", (data.get("env") or {}),
                         "它压过 --effort，会让按阶段配推理档失效")

    def test_hooks_still_present_for_the_fallback_kernel(self):
        data = self._settings()
        hooks = data.get("hooks") or {}
        for event in ("PreToolUse", "PostToolUse", "Stop"):
            self.assertIn(event, hooks, "Claude 回退内核仍需要这些 hook")


class ZCodeAgentMirrorTests(unittest.TestCase):
    """`.zcode/agents/*.md` 与 `config/agents.json` 的一一对应。

    内核换到 ZCode 之后，子 agent 角色**不再**靠 `--agents` 注册，而是靠
    `.zcode/agents/<角色>.md` 的 frontmatter（`docs/design/v2/tool/07-subagent.md`）。
    两份清单一旦漂移，表现是「某个审查角色静默退化成 general-purpose」——
    不报错，只是裁决变松，最难发现。
    """

    def test_registry_and_zcode_files_match(self):
        agents = json.loads((PROJECT / "config" / "agents.json").read_text(encoding="utf-8"))
        root = PROJECT / ".zcode" / "agents"
        self.assertTrue(root.is_dir(), "缺少 .zcode/agents/（ZCode 内核找不到任何角色）")
        files = {p.stem: p for p in root.glob("*.md")}
        self.assertEqual(set(files), set(agents),
                         "config/agents.json 与 .zcode/agents/ 的角色集合不一致")

    def test_each_file_has_matching_frontmatter_and_prompt(self):
        agents = json.loads((PROJECT / "config" / "agents.json").read_text(encoding="utf-8"))
        for path in sorted((PROJECT / ".zcode" / "agents").glob("*.md")):
            name = path.stem
            text = path.read_text(encoding="utf-8")
            with self.subTest(role=name):
                self.assertTrue(text.startswith("---"), "缺少 frontmatter")
                # name 必须与文件名一致：ZCode 拿 frontmatter 的 name 当 subagent_type，
                #   不一致时调用方按文件名写就找不到（静默退化）。
                self.assertIn("name: " + name, text)
                self.assertIn("description: ", text)
                body = text.split("---", 2)[-1].strip()
                self.assertEqual(body, agents[name]["prompt"].strip(),
                                 "正文必须与 agents.json 的 prompt 逐字一致")


if __name__ == "__main__":
    unittest.main()
