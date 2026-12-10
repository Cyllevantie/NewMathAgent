# -*- coding: utf-8 -*-
"""ZCode 内核的启动器发现、配置物化与事件解析（不 spawn 真 CLI）。

为什么这些必须测：实测发现两条「照文档写就会踩」的坑 ——
  1. 桌面版装出来的 zcode.exe 是 246MB 的 Electron 壳，**不是** CLI；
     真正的 CLI 在它旁边 resources/glm/zcode.cjs，需要用 node 跑；
  2. 那个 cjs 旁边没有 provider/zcode-builtin.json，不显式指定
     ZCODE_BUILTIN_PROVIDER_CONFIG_FILE 时 CLI 直接以 1 退出。
两条都是「不报错、只不工作」的类型，所以钉成用例。
"""
from __future__ import annotations

import json
import json as _json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from lib.web import kernel as K            # noqa: E402
from lib.web.kernel import zcode as Z      # noqa: E402


class BaseKernelContractTests(unittest.TestCase):
    def test_optional_hooks_have_safe_defaults(self):
        kernel = K.base.Kernel()
        self.assertEqual(kernel.late_argv({}), [])
        self.assertEqual(kernel.scan_content({}), [])


class ZCodeModeTests(unittest.TestCase):
    def test_build_argv_uses_the_zcode_mode_without_legacy_translation(self):
        kernel = Z.ZCodeKernel()
        spec = K.base.CallSpec(
            prompt="x", sid="analysis", cwd=Path("workspace"), root=Path("workspace"),
            mode="edit")
        with mock.patch.object(kernel, "_resolve_launcher", return_value=["zcode"]):
            argv = kernel.build_argv(spec)
        mode_index = argv.index("--mode")
        self.assertEqual(argv[mode_index + 1], "edit")


class LauncherDiscoveryTests(unittest.TestCase):
    def _fake_install(self, *, cjs: bool, exe: bool, resources: bool):
        root = Path(tempfile.mkdtemp())
        programs = root / "Programs" / "ZCode"
        programs.mkdir(parents=True)
        if resources:
            (programs / "resources").mkdir()
        if cjs:
            (programs / "resources" / "glm").mkdir(parents=True, exist_ok=True)
            (programs / "resources" / "glm" / "zcode.cjs").write_text("// stub", encoding="utf-8")
            (programs / "resources" / "config" / "provider").mkdir(parents=True, exist_ok=True)
            (programs / "resources" / "config" / "provider" / "zcode-builtin.json").write_text("{}", encoding="utf-8")
        if exe:
            (programs / "zcode.exe").write_bytes(b"MZ")
        return root

    def test_desktop_cli_bundle_wins_and_runs_through_node(self):
        root = self._fake_install(cjs=True, exe=True, resources=True)
        env = {"LOCALAPPDATA": str(root), "APPDATA": "", "PATH": os.environ.get("PATH", "")}
        with mock.patch.dict(os.environ, env, clear=False):
            os.environ.pop("WEBDRIVER_ZCODE", None)
            os.environ.pop("ZCODE_BIN", None)
            k = Z.ZCodeKernel()
            launcher = k._resolve_launcher()
        self.assertGreaterEqual(len(launcher), 2, launcher)
        self.assertTrue(str(launcher[1]).endswith("zcode.cjs"), launcher)
        self.assertTrue(str(launcher[0]).lower().endswith("node.exe") or "node" in str(launcher[0]).lower())

    def test_electron_shell_alone_is_not_treated_as_cli(self):
        """只有 zcode.exe + resources/ ⇒ 那是桌面壳，发现逻辑必须跳过它。"""
        root = self._fake_install(cjs=False, exe=True, resources=True)
        env = {"LOCALAPPDATA": str(root), "APPDATA": "", "PATH": ""}
        with mock.patch.dict(os.environ, env, clear=False):
            os.environ.pop("WEBDRIVER_ZCODE", None)
            os.environ.pop("ZCODE_BIN", None)
            kind, path = Z._which_zcode()
        self.assertIsNone(path, "桌面壳被当成 CLI 了：" + str(path))

    def test_standalone_exe_without_resources_is_accepted(self):
        root = self._fake_install(cjs=False, exe=True, resources=False)
        env = {"LOCALAPPDATA": str(root), "APPDATA": "", "PATH": ""}
        with mock.patch.dict(os.environ, env, clear=False):
            os.environ.pop("WEBDRIVER_ZCODE", None)
            os.environ.pop("ZCODE_BIN", None)
            kind, path = Z._which_zcode()
        self.assertEqual(kind, "exe")
        self.assertTrue(str(path).endswith("zcode.exe"))

    def test_explicit_cjs_without_node_is_unavailable(self):
        cjs = Path(tempfile.mkdtemp()) / "zcode.cjs"
        cjs.write_text("// stub", encoding="utf-8")
        env = {
            "WEBDRIVER_ZCODE": str(cjs),
            "ZCODE_BIN": "",
            "PATH": "",
            "LOCALAPPDATA": "",
            "APPDATA": "",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            with mock.patch.object(Z, "_find_node", return_value=None):
                self.assertEqual(Z._which_zcode(), (None, None))
                self.assertIsNone(Z.ZCodeKernel().find_executable())


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "config").mkdir()
        (self.root / "runtime" / "hooks").mkdir(parents=True)
        (self.root / "runtime" / "hooks" / "fma_hook.py").write_text("# stub", encoding="utf-8")
        # 隔离本机是否安装 ZCode Desktop，避免本机 zcode-builtin.json 影响抽象模型 "demo" 的单测。
        patcher = mock.patch.object(Z.ZCodeKernel, "_resolve_builtin_provider_config_path", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.profile = {
            "isolate": True,
            "provider": {"providerId": "fma", "providerName": "FMA",
                         "apiType": "anthropic-messages", "baseUrl": "https://profile.api.test",
                         "apiKeyEnv": "ZCODE_TEST_API_KEY"},
            "modelId": "demo", "contextWindow": 500000, "reasoningLevel": "high",
        }
        (self.root / "config" / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")

    def test_prepare_writes_provider_and_runtime_config(self):
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "sk-test"}, clear=False):
            k = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root)
            k.prepare(spec)
        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        pc = json.loads((home / ".zcode" / "v2" / "provider_config.json").read_text(encoding="utf-8"))
        cc = json.loads((home / ".zcode" / "cli" / "config.json").read_text(encoding="utf-8"))
        # 上下文窗口必须写入稀疏桶 providerModelRules；manualProviderModelRules 要求全部能力字段必填，
        # 写入残缺对象会导致 ZCode decodeProviderConfigFile() Zod 校验失败并整份丢弃配置。
        self.assertEqual(pc["config"]["modelConfigRules"]["manualProviderModelRules"], [])
        rule = pc["config"]["modelConfigRules"]["providerModelRules"][0]
        self.assertEqual(rule["config"]["properties"]["contextWindow"], 500000)
        self.assertEqual(pc["config"]["defaultModelSelection"]["options"]["reasoningLevel"], "high")
        # hooks 必须写在**用户级**配置里：项目级要过工作区信任，而 -p 无人值守拿不到授权
        self.assertTrue(cc["hooks"]["enabled"])
        self.assertEqual(sorted(cc["hooks"]["events"]), ["PostToolUse", "PreToolUse", "Stop"])
        self.assertEqual(cc["permission"]["disallowedTools"],
                         Z.DISALLOWED_DEFAULT.split())

    def test_prepare_borrows_the_user_provider_when_no_key(self):
        """没给密钥时**借用用户自己的 provider 配置**，但仍然隔离。

        为什么必须隔离（实测，runtime/kernel_probe.py）：不隔离会继承用户级 skills，
        本机发现 **110** 个；隔离后 skills=0。而本项目硬纪律是「阶段只读仓库
        skills/<name>/SKILL.md」，用户技能混进来等于换了一套做法。
        """
        user_home = Path(tempfile.mkdtemp())
        (user_home / ".zcode" / "v2").mkdir(parents=True)
        user_pc = user_home / ".zcode" / "v2" / "provider_config.json"
        user_pc.write_text(json.dumps({"schemaVersion": 1, "config": {
            "providerConfigRules": {"providerRules": []},
            "modelConfigRules": {"providerModelRules": [], "manualProviderModelRules": []},
            "defaultModelSelection": {"providerId": "p", "modelId": "m"}}}), encoding="utf-8")
        with mock.patch.dict(os.environ, {"USERPROFILE": str(user_home)}, clear=False):
            os.environ.pop("ZCODE_TEST_API_KEY", None)
            k = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root)
            k.prepare(spec)
            env = k.env_overrides(spec)
        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        copied = home / ".zcode" / "v2" / "provider_config.json"
        self.assertTrue(copied.is_file(), "没借用用户 provider 配置")
        self.assertEqual(json.loads(copied.read_text(encoding="utf-8")),
                         json.loads(user_pc.read_text(encoding="utf-8")))
        self.assertIn("HOME", env)
        self.assertIn("ZCODE_PERSONAL_PROVIDER_CONFIG_FILE", env)

    def test_no_isolation_when_nothing_can_be_borrowed(self):
        """既没密钥、也没有用户 provider 文件 ⇒ 只能退回不隔离（否则必然 401）。"""
        empty_home = Path(tempfile.mkdtemp())
        with mock.patch.dict(os.environ, {"USERPROFILE": str(empty_home)}, clear=False):
            os.environ.pop("ZCODE_TEST_API_KEY", None)
            k = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root)
            k.prepare(spec)
            env = k.env_overrides(spec)
        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        self.assertFalse((home / ".zcode" / "v2" / "provider_config.json").exists())
        self.assertNotIn("HOME", env)


    def test_reasoning_level_follows_the_stage_override(self):
        """P0-2 的落点：按阶段配推理档，而不是全链一个值。

        只有一个全局值时，为了 ④ 求解把全链拉到 max，等于让 ③⑪⑫ 这类判读阶段
        也按最高档烧钱。这里钉住「阶段覆盖 > 全局」这条优先级。
        """
        self.profile["reasoningLevel"] = "medium"
        self.profile["reasoningByStage"] = {"code": "max", "rubric": "low"}
        (self.root / "config" / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")
        got = {}
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "sk-test"}, clear=False):
            for sid in ("code", "rubric", "write"):
                k = Z.ZCodeKernel()
                k.prepare(K.base.CallSpec(prompt="x", sid=sid, cwd=self.root, root=self.root))
                home = self.root / "runtime" / "kernel" / "zcode" / sid / "home"
                pc = json.loads((home / ".zcode" / "v2" / "provider_config.json").read_text(encoding="utf-8"))
                got[sid] = pc["config"]["defaultModelSelection"]["options"].get("reasoningLevel")
        self.assertEqual(got, {"code": "max", "rubric": "low", "write": "medium"})

    def test_tool_concurrency_is_mapped_from_env(self):
        """P0-6 的驱动侧旋钮：不改 SKILL 的「并行 spawn N 个」，在执行层给上限。"""
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "sk-test",
                                          "FMA_TOOL_CONCURRENCY": "3"}, clear=False):
            k = Z.ZCodeKernel()
            k.prepare(K.base.CallSpec(prompt="x", sid="verify", cwd=self.root, root=self.root))
        home = self.root / "runtime" / "kernel" / "zcode" / "verify" / "home"
        cc = json.loads((home / ".zcode" / "cli" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cc["toolConcurrency"], {"maxConcurrency": 3})


    def test_incomplete_profile_is_not_isolated(self):
        """缺 modelId/baseUrl 时不许隔离：会写出一份「选不到模型」的配置。

        真机症状（2026-12-10，v0.18.3）：配置里模型不在 registry 时，CLI 直接
        以 1 退出并打印 "Select a model before sending a message" —— 不报配置错，
        只报"没选模型"，很难归因。所以宁可不隔离，也不能写半截配置。
        """
        self.profile["provider"]["baseUrl"] = ""
        (self.root / "config" / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "sk-test"}, clear=False):
            k = Z.ZCodeKernel()
            k.prepare(K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root))
            env = k.env_overrides(K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root))
        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        self.assertFalse((home / ".zcode" / "v2" / "provider_config.json").exists())
        self.assertNotIn("ZCODE_PERSONAL_PROVIDER_CONFIG_FILE", env)

    def test_builtin_and_personal_paths_come_together(self):
        """ZCode 规定两个 env 必须同时给，只给一个会 throw（runtime-paths.ts:21-30）。

        这条是实测踩出来的：只给 builtin 时 CLI 报 "Select a model"，
        因为它退回真实用户配置，而那份没有默认选择。
        """
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "sk-test"}, clear=False):
            k = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root)
            k.prepare(spec)
            env = k.env_overrides(spec)
        self.assertIn("ZCODE_PERSONAL_PROVIDER_CONFIG_FILE", env)
        # builtin 只有在能定位到桌面安装时才注入；注入时两者必须同时在场。
        if "ZCODE_BUILTIN_PROVIDER_CONFIG_FILE" in env:
            self.assertIn("ZCODE_PERSONAL_PROVIDER_CONFIG_FILE", env)



class AvailableTests(unittest.TestCase):
    '''available() 的结果会被 runtime/doctor.py 直接 json.dumps。

    自检输出要能交给 `json.dumps`，否则 doctor 不能稳定报告可用性。
    '''

    def test_available_is_json_serializable(self):
        rows = K.available()
        json.dumps(rows)          # 不抛就是通过
        self.assertIn("zcode", rows)
        for name, row in rows.items():
            self.assertIsInstance(row.get("ok"), bool, name)
            self.assertTrue(row.get("exe") is None or isinstance(row.get("exe"), str), name)
            for item in row.get("launcher") or []:
                self.assertIsInstance(item, str, name)




class SelectionConfigTests(unittest.TestCase):
    '''模型选择与上下文窗口落点（真机 A/B 得出的两条硬约束）。'''

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "config").mkdir()
        (self.root / "runtime" / "hooks").mkdir(parents=True)
        (self.root / "runtime" / "hooks" / "fma_hook.py").write_text("# stub", encoding="utf-8")
        patcher = mock.patch.object(Z.ZCodeKernel, "_resolve_builtin_provider_config_path", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.profile = {
            "isolate": True,
            "provider": {"providerId": "fma", "providerName": "FMA",
                         "apiType": "anthropic-messages", "baseUrl": "https://profile.api.test",
                         "apiKeyEnv": "ZCODE_TEST_API_KEY"},
            "modelId": "demo", "contextWindow": 500000, "reasoningLevel": "high",
        }
        (self.root / "config" / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")

    def _write_user_provider_config(self):
        config_dir = self.root / ".zcode" / "v2"
        config_dir.mkdir(parents=True, exist_ok=True)
        path = config_dir / "provider_config.json"
        path.write_text(json.dumps({
            "schemaVersion": 1,
            "config": {
                "providerConfigRules": {"providerRules": [{
                    "providerId": "fma", "providerName": "Old Provider Name",
                    "config": {
                        "group": "standard-personal",
                        "access": {"type": "api-key", "apiKey": "sk-existing"},
                        "api": {"type": "openai-chat-completions", "baseUrl": "https://old.example/v1"},
                        "personalModelIds": ["demo"],
                    },
                }]},
                "modelConfigRules": {
                    "providerModelRules": [{
                        "providerId": "fma", "modelId": "demo",
                        "config": {"enabled": True, "optionSpecs": {
                            "reasoningLevel": {"values": ["low", "high"]}},
                            "inputFormat": "chat-completions"},
                    }],
                    "manualProviderModelRules": [],
                },
                "defaultModelSelection": {"providerId": "fma", "modelId": "demo"},
            },
        }), encoding="utf-8")
        return path

    def test_selection_always_carries_non_empty_options(self):
        '''defaultModelSelection 的 options 不能是空对象。

        真机 A/B（2026-12-10，v0.18.3）：带 options 里 reasoningLevel 时选择被采纳
        （exit 0、真出回合）；省略或给空对象时选择被**静默丢弃**，CLI 退回 registry 顺序，
        于是打了排在前面的内置 provider（本机表现为 GLM 1309 套餐到期）。
        所以没配档位时必须补一个默认档，而不是留空。
        '''
        self.profile.pop("reasoningByStage", None)
        self.profile["reasoningLevel"] = ""
        (self.root / "config" / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "sk-test"}, clear=False):
            k = Z.ZCodeKernel()
            k.prepare(K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root))
        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        pc = json.loads((home / ".zcode" / "v2" / "provider_config.json").read_text(encoding="utf-8"))
        opts = pc["config"]["defaultModelSelection"].get("options")
        self.assertTrue(opts, "options 为空会被 CLI 静默丢弃")
        self.assertIn("reasoningLevel", opts)

    def test_context_window_never_lands_in_both_buckets(self):
        '''同一 provider/model 不能同时在智能桶与手动桶（rule-data-schema:70-84）。

        双写会让整份 provider 配置失效，而失效后的症状只是
        「Select a model before sending a message」—— 实测踩过，很难归因。
        '''
        agents = {
            "schemaVersion": 1,
            "config": {
                "providerConfigRules": {"providerRules": [{
                    "providerId": "fma", "providerName": "FMA",
                    "config": {"group": "standard-personal",
                               "access": {"type": "api-key", "apiKey": "sk-user"},
                               "api": {"type": "anthropic-messages", "baseUrl": "https://x.invalid"},
                               "personalModelIds": ["demo"]}}]},
                "modelConfigRules": {
                    "providerModelRules": [{"providerId": "fma", "modelId": "demo",
                                            "config": {"enabled": True, "properties": {}}}],
                    "manualProviderModelRules": []},
                "defaultModelSelection": {"providerId": "fma", "modelId": "demo"},
            },
        }
        (self.root / ".zcode" / "v2").mkdir(parents=True, exist_ok=True)
        (self.root / ".zcode" / "v2" / "provider_config.json").write_text(json.dumps(agents), encoding="utf-8")
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "sk-test",
                                          "USERPROFILE": str(self.root)}, clear=False):
            k = Z.ZCodeKernel()
            k.prepare(K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root))
        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        pc = json.loads((home / ".zcode" / "v2" / "provider_config.json").read_text(encoding="utf-8"))
        mc = pc["config"]["modelConfigRules"]
        smart = [m for m in (mc.get("providerModelRules") or [])
                 if m["providerId"] == "fma" and m["modelId"] == "demo"]
        manual = [m for m in (mc.get("manualProviderModelRules") or [])
                  if m["providerId"] == "fma" and m["modelId"] == "demo"]
        self.assertEqual(len(smart) + len(manual), 1, "同一模型只能在一侧有规则")
        hit = (smart + manual)[0]
        self.assertEqual(hit["config"]["properties"]["contextWindow"], 500000)

    def test_live_profile_provider_fields_override_only_the_isolated_copy(self):
        user_config_path = self._write_user_provider_config()
        original = json.loads(user_config_path.read_text(encoding="utf-8"))
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "sk-profile",
                                          "USERPROFILE": str(self.root)}, clear=False):
            kernel = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root)
            kernel.prepare(spec)

        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        isolated = json.loads((home / ".zcode" / "v2" / "provider_config.json").read_text(encoding="utf-8"))
        rule = isolated["config"]["providerConfigRules"]["providerRules"][0]
        self.assertEqual(rule["providerName"], "FMA")
        self.assertEqual(rule["config"]["api"], {
            "type": "anthropic-messages", "baseUrl": "https://profile.api.test"})
        self.assertEqual(rule["config"]["access"]["apiKey"], "sk-profile")
        self.assertEqual(rule["config"]["personalModelIds"], ["demo"])
        self.assertEqual(isolated["config"]["modelConfigRules"]["providerModelRules"][0]
                         ["config"]["optionSpecs"],
                         original["config"]["modelConfigRules"]["providerModelRules"][0]
                         ["config"]["optionSpecs"])
        self.assertEqual(user_config_path.read_text(encoding="utf-8"), json.dumps(original))

    def test_live_profile_overrides_borrowed_provider_without_environment_key(self):
        user_config_path = self._write_user_provider_config()
        original = user_config_path.read_text(encoding="utf-8")
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "",
                                          "USERPROFILE": str(self.root)}, clear=False):
            kernel = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root)
            kernel.prepare(spec)

        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        isolated = json.loads((home / ".zcode" / "v2" / "provider_config.json").read_text(encoding="utf-8"))
        rule = isolated["config"]["providerConfigRules"]["providerRules"][0]
        selected = isolated["config"]["defaultModelSelection"]
        model_rule = isolated["config"]["modelConfigRules"]["providerModelRules"][0]
        self.assertEqual(selected["modelId"], "demo")
        self.assertEqual(rule["config"]["api"], {
            "type": "anthropic-messages", "baseUrl": "https://profile.api.test"})
        self.assertEqual(rule["config"]["access"]["apiKey"], "sk-existing")
        self.assertEqual(model_rule["config"]["properties"]["contextWindow"], 500000)
        self.assertEqual(user_config_path.read_text(encoding="utf-8"), original)

    def test_explicit_default_context_removes_borrowed_context_override(self):
        user_config_path = self._write_user_provider_config()
        data = json.loads(user_config_path.read_text(encoding="utf-8"))
        data["config"]["modelConfigRules"]["providerModelRules"][0]["config"]["properties"] = {
            "contextWindow": 900000}
        user_config_path.write_text(json.dumps(data), encoding="utf-8")
        self.profile["contextWindow"] = None
        (self.root / "config" / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "",
                                          "USERPROFILE": str(self.root)}, clear=False):
            kernel = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root)
            kernel.prepare(spec)

        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        isolated = json.loads((home / ".zcode" / "v2" / "provider_config.json").read_text(encoding="utf-8"))
        props = isolated["config"]["modelConfigRules"]["providerModelRules"][0]["config"]["properties"]
        self.assertNotIn("contextWindow", props)

    def test_custom_personal_provider_path_is_used_for_prepare_and_status(self):
        user_config_path = self._write_user_provider_config()
        custom_path = self.root / "custom-provider.json"
        custom_path.write_bytes(user_config_path.read_bytes())
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "",
                                          "USERPROFILE": str(self.root),
                                          "ZCODE_PERSONAL_PROVIDER_CONFIG_FILE": str(custom_path)},
                            clear=False):
            kernel = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="custom", cwd=self.root, root=self.root)
            kernel.prepare(spec)
            env = kernel.env_overrides(spec)
            status = Z.ZCodeKernel.configuration_status(self.root, os.environ)

        home = self.root / "runtime" / "kernel" / "zcode" / "custom" / "home"
        isolated = json.loads((home / ".zcode" / "v2" / "provider_config.json").read_text(encoding="utf-8"))
        self.assertEqual(isolated["config"]["defaultModelSelection"]["modelId"], "demo")
        self.assertTrue(status["configured"])
        self.assertEqual(status["provider_id"], "fma")
        self.assertEqual(env["ZCODE_PERSONAL_PROVIDER_CONFIG_FILE"], str(
            home / ".zcode" / "v2" / "provider_config.json"))

    def test_example_profile_does_not_replace_a_users_provider_endpoint(self):
        user_config_path = self._write_user_provider_config()
        original = user_config_path.read_text(encoding="utf-8")
        self.profile.pop("_source", None)
        (self.root / "config" / "model_profile.json").unlink()
        (self.root / "config" / "model_profile.json.example").write_text(
            json.dumps(self.profile), encoding="utf-8")
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "sk-test",
                                          "USERPROFILE": str(self.root)}, clear=False):
            kernel = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root)
            kernel.prepare(spec)

        home = self.root / "runtime" / "kernel" / "zcode" / "code" / "home"
        isolated = json.loads((home / ".zcode" / "v2" / "provider_config.json").read_text(encoding="utf-8"))
        rule = isolated["config"]["providerConfigRules"]["providerRules"][0]
        self.assertEqual(rule["providerName"], "Old Provider Name")
        self.assertEqual(rule["config"]["api"], {
            "type": "openai-chat-completions", "baseUrl": "https://old.example/v1"})
        self.assertEqual(user_config_path.read_text(encoding="utf-8"), original)

    def test_proxy_endpoint_matches_the_selected_user_provider_when_no_key_is_set(self):
        user_config_path = self._write_user_provider_config()
        (self.root / "config" / "model_profile.json").unlink()
        example = dict(self.profile, modelId="example-model")
        example["provider"] = dict(self.profile["provider"], baseUrl="https://api.example.com")
        (self.root / "config" / "model_profile.json.example").write_text(
            json.dumps(example), encoding="utf-8")
        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "",
                                          "USERPROFILE": str(self.root)}, clear=False):
            self.assertEqual(Z.ZCodeKernel.configured_api_base_url(self.root), "https://old.example/v1")
            os.environ["ZCODE_PERSONAL_PROVIDER_CONFIG_FILE"] = str(user_config_path)
            self.assertEqual(Z.ZCodeKernel.configured_api_base_url(self.root), "https://old.example/v1")

    def test_example_profile_values_do_not_count_as_a_workable_configuration(self):
        self.profile["modelId"] = "example-model"
        self.profile["provider"]["baseUrl"] = "https://api.example.com"
        (self.root / "config" / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")
        status = Z.ZCodeKernel.configuration_status(
            self.root, {"ZCODE_TEST_API_KEY": "sk-test", "USERPROFILE": str(self.root)})
        self.assertFalse(status["configured"])
        self.assertIn("不能使用示例占位值", " ".join(status["missing"]))

    def test_live_profile_requires_a_key_and_uses_the_configured_endpoint(self):
        status = Z.ZCodeKernel.configuration_status(
            self.root, {"ZCODE_TEST_API_KEY": "sk-test", "USERPROFILE": str(self.root)})
        self.assertTrue(status["configured"])
        self.assertEqual(status["source"], "model_profile")
        self.assertEqual(status["base_url"], "https://profile.api.test")
        self.assertEqual(status["credential_source"], "model_profile")

    def test_profile_provider_status_matches_non_default_provider_used_by_prepare(self):
        self.profile["modelId"] = "profile-model"
        self.profile["provider"]["baseUrl"] = "https://profile.test/v1"
        (self.root / "config" / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")
        path = self._write_user_provider_config()
        data = json.loads(path.read_text(encoding="utf-8"))
        config = data["config"]
        config["providerConfigRules"]["providerRules"].append({
            "providerId": "personal-default", "providerName": "Default Provider",
            "config": {"access": {"apiKey": "sk-default"},
                       "api": {"type": "openai-chat-completions",
                               "baseUrl": "https://default.test/v1"},
                       "personalModelIds": ["default-model"]},
        })
        config["modelConfigRules"]["providerModelRules"].append({
            "providerId": "personal-default", "modelId": "default-model",
            "config": {"enabled": True, "properties": {"contextWindow": 900000}},
        })
        config["defaultModelSelection"] = {
            "providerId": "personal-default", "modelId": "default-model",
            "options": {"reasoningLevel": "high"},
        }
        path.write_text(json.dumps(data), encoding="utf-8")

        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "", "USERPROFILE": str(self.root)}, clear=False):
            status = Z.ZCodeKernel.configuration_status(self.root, os.environ)
            kernel = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="status-match", cwd=self.root, root=self.root)
            kernel.prepare(spec)

        prepared_path = (self.root / "runtime" / "kernel" / "zcode" / "status-match" / "home"
                         / ".zcode" / "v2" / "provider_config.json")
        prepared = Z._provider_configuration(prepared_path)
        self.assertTrue(status["configured"])
        self.assertEqual(status["source"], "model_profile")
        self.assertEqual((status["provider_id"], status["model"], status["base_url"]),
                         (prepared["provider_id"], prepared["model_id"], prepared["base_url"]))
        self.assertEqual(status["provider_id"], "fma")
        self.assertEqual(status["model"], "profile-model")
        self.assertEqual(status["base_url"], "https://profile.test/v1")

    def test_profile_provider_mismatch_does_not_open_gate_via_other_default_provider(self):
        self.profile["modelId"] = "profile-model"
        (self.root / "config" / "model_profile.json").write_text(
            json.dumps(self.profile), encoding="utf-8")
        path = self._write_user_provider_config()
        data = json.loads(path.read_text(encoding="utf-8"))
        rules = data["config"]["providerConfigRules"]["providerRules"]
        rules[0]["providerId"] = "other-provider"
        data["config"]["modelConfigRules"]["providerModelRules"][0]["providerId"] = "other-provider"
        data["config"]["defaultModelSelection"]["providerId"] = "other-provider"
        path.write_text(json.dumps(data), encoding="utf-8")

        with mock.patch.dict(os.environ, {"ZCODE_TEST_API_KEY": "", "USERPROFILE": str(self.root)}, clear=False):
            status = Z.ZCodeKernel.configuration_status(self.root, os.environ)

        self.assertFalse(status["configured"])
        self.assertEqual(status["source"], "incomplete")
        self.assertIn("providerId 与本机 ZCode provider 不匹配", " ".join(status["missing"]))
        self.assertEqual(Z.ZCodeKernel.configured_api_base_url(self.root), "")

    def test_local_provider_configuration_is_reported_without_exposing_its_key(self):
        self.profile["modelId"] = "example-model"
        self.profile["provider"]["baseUrl"] = "https://api.example.com"
        (self.root / "config" / "model_profile.json.example").write_text(
            json.dumps(self.profile), encoding="utf-8")
        (self.root / "config" / "model_profile.json").unlink()
        self._write_user_provider_config()
        status = Z.ZCodeKernel.configuration_status(self.root, {"USERPROFILE": str(self.root)})
        self.assertTrue(status["configured"])
        self.assertEqual(status["source"], "user_provider")
        self.assertTrue(status["api_key_present"])
        self.assertNotIn("sk-existing", json.dumps(status))


class ReasoningLevelPickTests(unittest.TestCase):
    '''档位必须调成该模型真支持的值，否则整个选择被静默丢弃。

    真机两次踩到：deepseek-v4.1-flash-1017 的 optionSpecs.reasoningLevel 是 null
    （写 medium 被丢、写 max 正常）；qwen4-max 只声明 [high, xhigh, max]。
    症状不是「档位不支持」，而是「模型选不到」—— 所以这里钉死归一化规则。
    '''

    def _rule(self, values):
        spec = {} if values is None else {"values": values}
        return {"providerId": "p", "modelId": "m",
                "config": {"enabled": True, "optionSpecs": {"reasoningLevel": spec}}}

    def test_declared_values_win_over_the_wanted_level(self):
        rule = self._rule(["high", "xhigh", "max"])
        self.assertEqual(Z.ZCodeKernel._pick_reasoning_level(rule, "medium"), "high")
        self.assertEqual(Z.ZCodeKernel._pick_reasoning_level(rule, "max"), "max")

    def test_medium_wins_when_the_model_declares_it(self):
        rule = self._rule(["low", "medium", "high"])
        self.assertEqual(Z.ZCodeKernel._pick_reasoning_level(rule, ""), "medium")

    def test_undeclared_spec_falls_back_to_max(self):
        # 该模型不声明档位：真机实测 max 可用、medium 会被丢。
        rule = self._rule(None)
        self.assertEqual(Z.ZCodeKernel._pick_reasoning_level(rule, ""), "max")
        self.assertEqual(Z.ZCodeKernel._pick_reasoning_level(rule, "xhigh"), "xhigh")

    def test_wildcard_disabled_enabled_maps_reasoning_levels_to_enabled(self):
        # ZCode builtin 的 `.*` 兜底规则只允许 ["disabled", "enabled"]，不能误选 disabled。
        rule = self._rule(["disabled", "enabled"])
        self.assertEqual(Z.ZCodeKernel._pick_reasoning_level(rule, "max"), "enabled")
        self.assertEqual(Z.ZCodeKernel._pick_reasoning_level(rule, "medium"), "enabled")
        self.assertEqual(Z.ZCodeKernel._pick_reasoning_level(rule, ""), "enabled")
        self.assertEqual(Z.ZCodeKernel._pick_reasoning_level(rule, "disabled"), "disabled")


class RelaySwitchAndSchemaTests(unittest.TestCase):
    """切换第三方中转站时，生成的隔离 provider_config.json 必须满足 ZCode 严格 Zod 契约。"""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "config").mkdir()
        (self.root / "runtime" / "hooks").mkdir(parents=True)
        (self.root / "runtime" / "hooks" / "fma_hook.py").write_text("# stub", encoding="utf-8")
        self.builtin = self.root / "zcode-builtin.json"
        self.builtin.write_text(json.dumps({
            "schemaVersion": 1,
            "config": {
                "modelConfigRules": {
                    "modelRules": [
                        {
                            "modelMatch": ".*",
                            "config": {
                                "enabled": True,
                                "optionSpecs": {
                                    "reasoningLevel": {"values": ["disabled", "enabled"], "map": "{}"},
                                },
                            },
                        },
                        {
                            "modelMatch": ".*deepseek-v4[.-]1-flash.*",
                            "config": {
                                "optionSpecs": {
                                    "reasoningLevel": {"values": ["disabled", "low", "high", "max"]},
                                },
                            },
                        },
                    ],
                    "modelApiRules": [],
                    "providerSiteRules": [],
                },
            },
        }), encoding="utf-8")

    def _assert_zcode_schema_valid(self, pc: dict):
        """按 zai-org/ZCode provider-config-file-codec.ts & rule-data-schema.ts 核对结构契约。"""
        self.assertEqual(pc.get("schemaVersion"), 1)
        conf = pc["config"]
        self.assertTrue(set(conf).issubset({
            "providerOrder", "providerConfigRules", "modelConfigRules", "defaultModelSelection"}))
        providers = conf["providerConfigRules"]["providerRules"]
        self.assertTrue(providers)
        mc = conf["modelConfigRules"]
        smart = mc["providerModelRules"]
        manual = mc["manualProviderModelRules"]
        # 1. manualProviderModelRules 不许写残缺对象（必须有完整 properties + optionSpecs）
        for item in manual:
            cfg = item["config"]
            self.assertIn("optionSpecs", cfg, "manualProviderModelRules 缺必填 optionSpecs")
            self.assertIn("reasoningLevel", cfg["optionSpecs"])
            self.assertIn("maxOutputTokens", cfg["optionSpecs"])
            props = cfg.get("properties") or {}
            for req_key in ("contextWindow", "inputFormat", "supportsJsonSchemaOutput",
                            "supportsNativeWebSearch", "supportsMidConversationSystem"):
                self.assertIn(req_key, props, f"manualProviderModelRules 缺必填 properties.{req_key}")
        # 2. 智能桶与手动桶互斥
        smart_ids = {(r["providerId"], r["modelId"]) for r in smart}
        manual_ids = {(r["providerId"], r["modelId"]) for r in manual}
        self.assertFalse(smart_ids & manual_ids, "同一模型不能同时出现在智能桶与手动桶")
        # 3. defaultModelSelection 选中的 provider 与 model 必须真的登记在 personalModelIds 里
        sel = conf["defaultModelSelection"]
        p_hit = next((p for p in providers if p["providerId"] == sel["providerId"]), None)
        self.assertIsNotNone(p_hit, "defaultModelSelection.providerId 不在 providerRules 中")
        p_cfg = p_hit["config"]
        self.assertIn(sel["modelId"], p_cfg.get("personalModelIds") or [],
                      "defaultModelSelection.modelId 不在 personalModelIds 中（ZCode 会报 model-not-found）")
        self.assertIn(p_cfg["api"]["type"], Z.VALID_API_TYPES)
        self.assertTrue((p_cfg["access"].get("apiKey") or "").strip())
        self.assertEqual(p_cfg["access"].get("type"), "api-key")
        self.assertTrue((sel.get("options") or {}).get("reasoningLevel"))

    def test_synthetic_relay_config_is_schema_valid_for_deepseek_and_custom_models(self):
        empty_home = Path(tempfile.mkdtemp())
        profile = {
            "isolate": True,
            "provider": {
                "providerId": "fma", "providerName": "Relay 1",
                "apiType": "anthropic-messages",
                "baseUrl": "https://api.topzdc.click/v1/",
                "apiKeyEnv": "ZCODE_TEST_API_KEY",
            },
            "modelId": "DeepSeek-V4.1-Flash",
            "contextWindow": 1000000,
            "reasoningLevel": "",
            "reasoningByStage": {"review": "medium"},
        }
        (self.root / "config" / "model_profile.json").write_text(json.dumps(profile), encoding="utf-8")
        with mock.patch.dict(os.environ, {
            "ZCODE_TEST_API_KEY": "sk-relay-1",
            "USERPROFILE": str(empty_home),
            "ZCODE_BUILTIN_PROVIDER_CONFIG_FILE": str(self.builtin),
        }, clear=False):
            kernel = Z.ZCodeKernel()
            kernel.prepare(K.base.CallSpec(prompt="x", sid="review", cwd=self.root, root=self.root))
        pc = json.loads((self.root / "runtime/kernel/zcode/review/home/.zcode/v2/provider_config.json")
                        .read_text(encoding="utf-8"))
        self._assert_zcode_schema_valid(pc)
        self.assertEqual(pc["config"]["modelConfigRules"]["manualProviderModelRules"], [])
        self.assertEqual(pc["config"]["modelConfigRules"]["providerModelRules"][0]
                         ["config"]["properties"]["contextWindow"], 1000000)
        self.assertEqual(pc["config"]["providerConfigRules"]["providerRules"][0]
                         ["config"]["api"]["baseUrl"], "https://api.topzdc.click/v1")
        # DeepSeek-V4.1-Flash 不支持 medium，必须归一化到 ["disabled", "low", "high", "max"] 内的 high
        self.assertEqual(pc["config"]["defaultModelSelection"]["options"]["reasoningLevel"], "high")

        # 未知自定义模型命中 `.*`（仅支持 disabled/enabled），必须归一化为 enabled 而非 max/medium
        profile["modelId"] = "custom-relay-model"
        (self.root / "config" / "model_profile.json").write_text(json.dumps(profile), encoding="utf-8")
        with mock.patch.dict(os.environ, {
            "ZCODE_TEST_API_KEY": "sk-relay-1",
            "USERPROFILE": str(empty_home),
            "ZCODE_BUILTIN_PROVIDER_CONFIG_FILE": str(self.builtin),
        }, clear=False):
            kernel = Z.ZCodeKernel()
            kernel.prepare(K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root, effort="max"))
        pc2 = json.loads((self.root / "runtime/kernel/zcode/code/home/.zcode/v2/provider_config.json")
                         .read_text(encoding="utf-8"))
        self._assert_zcode_schema_valid(pc2)
        self.assertEqual(pc2["config"]["defaultModelSelection"]["options"]["reasoningLevel"], "enabled")

    def test_switching_relay_and_model_over_existing_user_provider_updates_personal_models_and_strips_template(self):
        user_home = Path(tempfile.mkdtemp())
        user_pc = user_home / ".zcode" / "v2" / "provider_config.json"
        user_pc.parent.mkdir(parents=True)
        original = {
            "schemaVersion": 1,
            "config": {
                "providerConfigRules": {"providerRules": [{
                    "providerId": "dashscope",
                    "templateId": "dashscope",
                    "providerName": "Old DashScope",
                    "config": {
                        "group": "standard-personal",
                        "access": {"type": "zhipu-coding-plan-api-key", "apiKey": "sk-old"},
                        "api": {"type": "openai-chat-completions",
                                "baseUrl": "https://dashscope.aliyuncs.com/compatible-mode/v1"},
                        "personalModelIds": ["qwen4-max"],
                    },
                }]},
                "modelConfigRules": {"providerModelRules": [], "manualProviderModelRules": []},
                "defaultModelSelection": {"providerId": "dashscope", "modelId": "qwen4-max",
                                          "options": {"reasoningLevel": "high"}},
            },
        }
        user_pc.write_text(json.dumps(original), encoding="utf-8")
        profile = {
            "isolate": True,
            "provider": {
                "providerId": "dashscope", "providerName": "Relay 2",
                "apiType": "anthropic-messages",
                "baseUrl": "https://sub2api.yuchat.top/",
                "apiKeyEnv": "ZCODE_TEST_API_KEY",
            },
            "modelId": "deepseek-v4.1-flash",
            "contextWindow": 1000000,
            "reasoningLevel": "medium",
        }
        (self.root / "config" / "model_profile.json").write_text(json.dumps(profile), encoding="utf-8")
        with mock.patch.dict(os.environ, {
            "ZCODE_TEST_API_KEY": "sk-relay-2",
            "USERPROFILE": str(user_home),
            "ZCODE_BUILTIN_PROVIDER_CONFIG_FILE": str(self.builtin),
        }, clear=False):
            kernel = Z.ZCodeKernel()
            kernel.prepare(K.base.CallSpec(prompt="x", sid="analysis", cwd=self.root, root=self.root))
        pc = json.loads((self.root / "runtime/kernel/zcode/analysis/home/.zcode/v2/provider_config.json")
                        .read_text(encoding="utf-8"))
        self._assert_zcode_schema_valid(pc)
        rule = pc["config"]["providerConfigRules"]["providerRules"][0]
        self.assertNotIn("templateId", rule, "换不同域名中转站时必须清掉旧 templateId")
        self.assertIn("deepseek-v4.1-flash", rule["config"]["personalModelIds"])
        self.assertEqual(rule["config"]["api"], {
            "type": "anthropic-messages", "baseUrl": "https://sub2api.yuchat.top"})
        self.assertEqual(rule["config"]["access"], {"type": "api-key", "apiKey": "sk-relay-2"})
        self.assertEqual(pc["config"]["defaultModelSelection"]["options"]["reasoningLevel"], "high")
        self.assertEqual(pc["config"]["modelConfigRules"]["manualProviderModelRules"], [])
        self.assertEqual(pc["config"]["modelConfigRules"]["providerModelRules"][0]
                         ["config"]["properties"]["contextWindow"], 1000000)
        # 用户全局文件绝不被改写
        self.assertEqual(json.loads(user_pc.read_text(encoding="utf-8")), original)

    def test_extracted_cjs_locates_sibling_builtin_provider_config(self):
        extracted = Path(tempfile.mkdtemp())
        cjs = extracted / "zcode.cjs"
        cjs.write_text("// stub", encoding="utf-8")
        builtin = extracted / "config" / "provider" / "zcode-builtin.json"
        builtin.parent.mkdir(parents=True)
        builtin.write_text("{}", encoding="utf-8")
        profile = {
            "isolate": True,
            "provider": {"providerId": "fma", "apiType": "anthropic-messages",
                         "baseUrl": "https://api.topzdc.click/v1", "apiKeyEnv": "ZCODE_TEST_API_KEY"},
            "modelId": "DeepSeek-V4.1-Flash",
        }
        (self.root / "config" / "model_profile.json").write_text(json.dumps(profile), encoding="utf-8")
        with mock.patch.dict(os.environ, {
            "ZCODE_TEST_API_KEY": "sk-relay",
            "WEBDRIVER_ZCODE": str(cjs),
            "ZCODE_BUILTIN_PROVIDER_CONFIG_FILE": "",
            "USERPROFILE": str(extracted),
        }, clear=False):
            kernel = Z.ZCodeKernel()
            spec = K.base.CallSpec(prompt="x", sid="code", cwd=self.root, root=self.root)
            kernel.prepare(spec)
            env = kernel.env_overrides(spec)
        self.assertEqual(env.get("ZCODE_BUILTIN_PROVIDER_CONFIG_FILE"), str(builtin))



class ParseLineTests(unittest.TestCase):
    """事件解析的钉子。真机跑过一轮（v0.18.3），这里把观测到的形状固化成用例。"""

    def test_turn_completed_is_the_turn_end_signal(self):
        k = Z.ZCodeKernel()
        note = k.parse_line({"type": "turn.completed",
                             "payload": {"response": "可以", "tokenCount": 12,
                                         "toolCallCount": 0, "resultType": "success"}})
        self.assertEqual(note.kind, K.base.KIND_TURN_END)
        self.assertEqual(note.data.get("token_count"), 12)

    def test_turn_failed_has_structured_driver_failure_semantics(self):
        k = Z.ZCodeKernel()
        note = k.parse_line({"type": "turn.failed", "sessionId": "sess_failed",
                             "payload": {"turnPhase": "provider",
                                         "error": {"type": "ProviderError",
                                                   "message": "quota exceeded"}}})
        self.assertEqual(note.kind, K.base.KIND_TURN_FAILED)
        self.assertNotEqual(note.kind, K.base.KIND_TOOL_ERROR)
        self.assertEqual(note.data["session_id"], "sess_failed")
        self.assertTrue(note.data["failed"])
        self.assertEqual(note.data["failure_message"], "quota exceeded")
        self.assertEqual(note.data["failure_type"], "ProviderError")
        self.assertEqual(note.data["turn_phase"], "provider")
        self.assertIn("quota exceeded", note.log)

    def test_turn_failed_without_details_still_has_a_clear_failure_message(self):
        note = Z.ZCodeKernel().parse_line({"type": "turn.failed", "payload": {}})
        self.assertEqual(note.kind, K.base.KIND_TURN_FAILED)
        self.assertEqual(note.data["failure_message"], "turn.failed")
        self.assertIn("turn.failed", note.log)

    def test_result_carries_projection_for_cost_metering(self):
        k = Z.ZCodeKernel()
        note = k.parse_line({"type": "result", "sessionId": "sess_x", "response": "ok",
                             "usage": {"input_tokens": 10},
                             "projection": {"totalTokenCount": 99, "contextUsed": 5,
                                            "contextWindow": 1000000}})
        self.assertEqual(note.kind, K.base.KIND_RESULT)
        self.assertEqual(note.data["context_window"], 1000000)
        self.assertEqual(note.data["total_tokens"], 99)

    def test_subagent_events_are_recognised_through_the_catch_all_type(self):
        """真机：subagent_* 没有独立 type，全落 session.updated，只能靠载荷特征认。"""
        k = Z.ZCodeKernel()
        note = k.parse_line({"type": "session.updated",
                             "payload": {"agentId": "agent-7", "agentType": "review-math",
                                         "description": "数学审查"}})
        self.assertEqual(note.kind, K.base.KIND_SUBAGENT)
        self.assertEqual(note.data["agent_type"], "review-math")

    def test_model_complete_payload_becomes_a_usage_note(self):
        k = Z.ZCodeKernel()
        note = k.parse_line({"type": "session.updated",
                             "payload": {"cacheHit": {"hitRate": 0.5}, "contextWindow": 500000}})
        self.assertEqual(note.kind, K.base.KIND_USAGE)
        self.assertEqual(note.data["context_window"], 500000)

    def test_unknown_event_is_ignored_not_crashed(self):
        k = Z.ZCodeKernel()
        self.assertIsNone(k.parse_line({"type": "something.new", "payload": {}}))
        self.assertIsNone(k.parse_line({"type": "session.updated", "payload": {"x": 1}}))



class SubagentLedgerTests(unittest.TestCase):
    '''子 agent 台账：多 agent 编排只读这一份，不必理解内核原始事件。'''

    def test_record_writes_one_structured_row(self):
        import tempfile as _tf
        from pathlib import Path as _P
        from regression.test_workflow import load_server
        tmp = _P(_tf.mkdtemp())
        s = load_server(tmp)
        s._record_subagent("review", {"agent_id": "a1", "agent_type": "review-math",
                                        "description": "数学审查", "status": "running"}, {})
        log_path = tmp / "runtime" / "subagents.jsonl"
        self.assertTrue(log_path.is_file(), "台账没落盘")
        row = _json.loads(log_path.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(row["sid"], "review")
        self.assertEqual(row["agent_type"], "review-math")
        self.assertEqual(row["status"], "running")

    def test_record_never_raises(self):
        import tempfile as _tf
        from pathlib import Path as _P
        from regression.test_workflow import load_server
        s = load_server(_P(_tf.mkdtemp()))
        s.SUBAGENT_LOG = _P("Z:/definitely/not/writable/x.jsonl")   # 故意不可写
        s._record_subagent("review", {"agent_id": "a1"}, {})         # 不许抛


if __name__ == "__main__":
    unittest.main()
