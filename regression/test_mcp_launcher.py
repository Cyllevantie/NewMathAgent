# -*- coding: utf-8 -*-
"""MCP 启动器：索引 fallback 与缺 uvx 时的退出行为。"""
import importlib.util
import subprocess
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parents[1]
LAUNCHER = PROJECT / "runtime/mcp/launch_uvx.py"


def load_launcher():
    spec = importlib.util.spec_from_file_location("launch_uvx", LAUNCHER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class McpLauncherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.launcher = load_launcher()

    def test_base_command_puts_mirror_before_package(self):
        command = self.launcher._base_command(
            "uvx", "pkg==1", ["dep<2"], "https://mirror/simple")
        self.assertEqual(command[:5], [
            "uvx", "--default-index", "https://mirror/simple",
            "--from", "pkg==1",
        ])
        self.assertEqual(command[5:], ["--with", "dep<2"])

    def test_missing_uvx_exits_without_launching(self):
        with mock.patch.object(self.launcher.shutil, "which", return_value=None):
            code = self.launcher.main([
                "--package", "pkg==1", "--entry", "pkg",
            ])
        self.assertEqual(code, 2)

    def test_first_index_failure_retries_mirror(self):
        failed = subprocess.CompletedProcess([], 1, "", "network down")
        ok = subprocess.CompletedProcess([], 0, "", "")
        with mock.patch.object(self.launcher.shutil, "which", return_value="uvx"), \
                mock.patch.object(self.launcher, "_install", side_effect=[failed, ok]) as install, \
                mock.patch.object(self.launcher, "_server_command", return_value=["uvx", "pkg"]) as server, \
                mock.patch.object(self.launcher.subprocess, "run", return_value=ok):
            code = self.launcher.main([
                "--package", "pkg==1", "--entry", "pkg",
                "--mirror", "https://mirror/simple",
            ])
        self.assertEqual(code, 0)
        self.assertEqual(install.call_args_list[0].args[3], None)
        self.assertEqual(install.call_args_list[1].args[3], "https://mirror/simple")
        self.assertEqual(server.call_args.args[3], "https://mirror/simple")


if __name__ == "__main__":
    unittest.main()
