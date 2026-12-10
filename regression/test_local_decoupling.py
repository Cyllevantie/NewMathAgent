# -*- coding: utf-8 -*-
"""绑定本机：更换别的机器/目录也正常运行。
这一族共三类，问题都是更换机器暴露：

1. **把指针当事实**：`config/runtime.local.json` 里就是几条本机绝对路径（python 在哪、
   texlive/pandoc 在哪）。若把它**整份按字节**哈希进 ④ 及下游的输入指纹，
   换个盘符/重装到别处就会字节变了而事实没变 ⇒ 整链从 ④ 重跑（小时级）。
   这里按**身份**（解释器版本 + 工具的 (名字,版本)）计入，见 `_env_identity`。
2. **绑定本机路径**：`lib/web/healthcheck.py` 的 ROOT 和 ZCode CLI 的显式安装路径。
3. **运行参数只有源码一处出处**：看门狗/墙钟那些常量，换台快慢不同的机器只能改源码。
   这里可被 `.env` 覆盖（`FMA_*`），**默认值保持原值不变**。

用 `load_server` 把 ROOT 指到临时目录（AST 改写），不 import 真 server.py。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "regression"))
from test_workflow import load_server  # noqa: E402


class ToolIdentityTests(unittest.TestCase):
    """`_tool_identity`：把「装在哪」折成「是什么」。"""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.s = load_server(self.root)

    def _with_tools(self, dirs, python="E:/x/python.exe"):
        # 用 json.dumps 写：`%r` 出来的是**单引号**，那不是 JSON，`_tool_dirs()` 读不动
        #   （写成 `%r` 的话两个用例都会退化成"空身份"，升级那条对照组当场变红）。
        import json
        (self.root / "config").mkdir(parents=True, exist_ok=True)
        (self.root / "config/runtime.local.json").write_text(
            json.dumps({"python": python, "tool_directories": list(dirs)}), encoding="utf-8")

    def test_tool_identity_ignores_the_drive_and_parents(self):
        for path, want in ((r"D:\texlive\2026\bin\windows", ("texlive", "2026")),
                           (r"E:\pandoc\pandoc-3.6.4", ("pandoc", "3.6.4")),
                           (r"E:\draw.io-31.3.2", ("draw.io", "31.3.2"))):
            with self.subTest(path=path):
                self.assertEqual(self.s._tool_identity(path), want)

    def test_tool_identity_falls_back_when_there_is_no_version(self):
        """手工放的一堆二进制没有版本号 ⇒ 只剩名字可认（**明知**的取舍，写在这里备查）。"""
        self.assertEqual(self.s._tool_identity(r"C:\tools\mytool"), ("mytool", ""))

    def test_moving_a_tool_does_not_change_the_identity(self):
        """重装到别的盘、同一个版本 ⇒ 身份不变 ⇒ **不该**判"事实变了"。"""
        self._with_tools([r"D:\texlive\2026\bin\windows", r"E:\pandoc\pandoc-3.6.4"])
        before = self.s._env_identity()
        self._with_tools([r"C:\tools\texlive\2026\bin\windows", r"D:\pandoc\pandoc-3.6.4"])
        self.assertEqual(self.s._env_identity(), before,
                         "只是换了个安装目录，不该让 ④ 及下游整链重跑")

    def test_upgrading_a_tool_does_change_the_identity(self):
        """对照组：真升级（版本变了）必须变 —— 否则上面那条可能只是恒真。"""
        self._with_tools([r"D:\texlive\2026\bin\windows"])
        before = self.s._env_identity()
        self._with_tools([r"D:\texlive\2025\bin\windows"])
        self.assertNotEqual(self.s._env_identity(), before, "工具升级了，指纹得跟着变")
        self.assertIn("texlive@2025", self.s._env_identity())

    def test_the_interpreter_is_in_the_identity(self):
        self._with_tools([])
        ident = self.s._env_identity()
        self.assertTrue(ident.startswith("python="), ident)
        self.assertIn(f"{sys.version_info[0]}.{sys.version_info[1]}", ident)

    def test_the_raw_config_file_is_no_longer_fingerprinted(self):
        """`config/runtime.local.json` 不许进**任何**阶段的输入清单。

        它装的是本机绝对路径（指针），不是事实；按字节哈希就是把"换台机器"当成"内容变了"。
        """
        self._with_tools([r"D:\texlive\2026\bin\windows"])
        offenders = [st["id"] for st in self.s.STAGES
                     if "config/runtime.local.json" in self.s._input_paths(st)]
        self.assertEqual(offenders, [], f"这些阶段的输入里又有那个指针文件了：{offenders}")
        # 依赖那两份仍要在（它们是仓库文件，内容变了就是真的变了）
        code = next(st for st in self.s.STAGES if st["id"] == "code")
        self.assertIn("requirements.lock.txt", self.s._input_paths(code))


class RuntimeKnobTests(unittest.TestCase):
    """`FMA_*` 运行参数：默认值不变，填错不炸。"""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.s = load_server(self.root)
        self._saved = {k: os.environ.get(k) for k in
                       ("FMA_STALL_SILENT", "FMA_OVERTIME_KILL", "FMA_NOPE")}
        for k in self._saved:
            os.environ.pop(k, None)
        self.addCleanup(self._restore)

    def _restore(self):
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_defaults_are_unchanged(self):
        """不填时各项取默认值 —— 这条钉住"解耦没有顺手改口径"。"""
        self.assertEqual(self.s.STALL_SILENT, 300)
        self.assertEqual(self.s.STALL_CONN, 1200)
        self.assertEqual(self.s.STALL_SAMPLE, 5)
        self.assertEqual(self.s.RETRY_CAP_DEFAULT, 1800)
        self.assertEqual(self.s.RETRY_CAP_EXTRA_MAX, 3600)
        self.assertEqual(self.s.RETRY_CAP_EXTRA_MIN, 600)
        self.assertEqual(self.s.RETRY_CAP_MIN, 600)
        self.assertEqual(self.s.CALL_HARD_CAP, 10800)
        self.assertEqual(self.s.CALL_PROTOCOL_CAP, 900)
        self.assertEqual(self.s.WAIT_AFTER_KILL, 60)
        self.assertIs(self.s.OVERTIME_KILL, False)
        self.assertIs(self.s.AUTO_RETRY_ENV_ERROR, True)

    def test_env_overrides_are_read(self):
        os.environ["FMA_STALL_SILENT"] = "600"
        self.assertEqual(self.s._num("FMA_STALL_SILENT", 300), 600)
        os.environ["FMA_STALL_SILENT"] = "600.0"          # 容忍小数写法
        self.assertEqual(self.s._num("FMA_STALL_SILENT", 300), 600)
        os.environ["FMA_OVERTIME_KILL"] = "yes"
        self.assertIs(self.s._flag("FMA_OVERTIME_KILL", False), True)
        os.environ["FMA_OVERTIME_KILL"] = "0"
        self.assertIs(self.s._flag("FMA_OVERTIME_KILL", False), False)

    def test_a_bad_value_falls_back_and_is_reported(self):
        """填错**不**让驱动起不来 —— 用默认值，并把这一行记下来（启动日志里会报）。"""
        n = len(self.s._RUNTIME_ENV_BAD)
        os.environ["FMA_STALL_SILENT"] = "半小时"
        self.assertEqual(self.s._num("FMA_STALL_SILENT", 300), 300)
        os.environ["FMA_NOPE"] = "也许"
        self.assertIs(self.s._flag("FMA_NOPE", True), True)
        self.assertEqual(len(self.s._RUNTIME_ENV_BAD), n + 2, self.s._RUNTIME_ENV_BAD)


class NoMachinePathTests(unittest.TestCase):
    """本机路径不许写死在会跑到的代码里。"""

    def test_healthcheck_root_follows_the_file(self):
        """`lib/web/healthcheck.py` 的 ROOT 必须从 `__file__` 推 —— 写死的话，换台机器它会去
        检查**另一棵不存在的树**，然后报"缺 skill"，看起来像仓库坏了。"""
        src = (PROJECT / "lib/web/healthcheck.py").read_text(encoding="utf-8")
        head = "\n".join(l for l in src.splitlines() if l.strip().startswith("ROOT"))
        self.assertIn("__file__", head, f"ROOT 又不是从文件位置推的了：{head}")
        self.assertNotIn("C:\\", head)

    def test_zcode_cli_explicit_override_is_used(self):
        """项目显式配置的 ZCode CLI 路径优先用于阶段调用。"""
        from lib.web.kernel.zcode import ZCodeKernel

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cli = root / "zcode.exe"
            cli.write_bytes(b"MZ")
            with patch.dict(os.environ, {
                    "WEBDRIVER_ZCODE": str(cli), "PATH": "",
                    "LOCALAPPDATA": "", "APPDATA": ""}, clear=False):
                kernel = ZCodeKernel()
                self.assertEqual(kernel.find_executable(), str(cli))

    def test_zcode_profile_status_uses_project_model_and_hides_secret(self):
        from lib.web.kernel.zcode import ZCodeKernel

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "config").mkdir()
            profile = {
                "isolate": True,
                "provider": {"providerId": "fma", "apiType": "openai-chat-completions",
                             "baseUrl": "https://api.zcode.test/v1", "apiKeyEnv": "ZCODE_API_KEY"},
                "modelId": "zcode-test-model",
            }
            (root / "config" / "model_profile.json").write_text(
                json.dumps(profile), encoding="utf-8")
            secret = "zcode-secret-that-must-not-be-reported"
            status = ZCodeKernel.configuration_status(root, {
                "ZCODE_API_KEY": secret, "USERPROFILE": str(root)})

        self.assertTrue(status["configured"])
        self.assertEqual(status["source"], "model_profile")
        self.assertEqual(status["model"], "zcode-test-model")
        self.assertEqual(status["base_url"], "https://api.zcode.test/v1")
        self.assertNotIn(secret, json.dumps(status))

    def test_project_dot_env_loads_zcode_key_and_keeps_environment_precedence(self):
        """项目 `.env` 可提供 ZCode 密钥，显式环境变量仍优先。"""
        previous = os.environ.get("ZCODE_API_KEY")
        try:
            os.environ.pop("ZCODE_API_KEY", None)
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                (root / ".env").write_text("ZCODE_API_KEY=dotenv-secret\n", encoding="utf-8")
                server = load_server(root)
                self.assertEqual(os.environ.get("ZCODE_API_KEY"), "dotenv-secret")
                self.assertIn("ZCODE_API_KEY", server._DOTENV_KEYS)

            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                (root / ".env").write_text("ZCODE_API_KEY=dotenv-secret\n", encoding="utf-8")
                os.environ["ZCODE_API_KEY"] = "shell-secret"
                server = load_server(root)
                self.assertEqual(os.environ.get("ZCODE_API_KEY"), "shell-secret")
                self.assertNotIn("shell-secret", json.dumps(server._model_config_status()))
        finally:
            os.environ.pop("ZCODE_API_KEY", None)
            if previous is not None:
                os.environ["ZCODE_API_KEY"] = previous


if __name__ == "__main__":
    unittest.main()
