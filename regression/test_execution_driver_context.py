"""运行器上下文由驱动派发快照传递，不导入或启动服务。"""
import ast
import asyncio
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest.mock import Mock


PROJECT = Path(__file__).resolve().parents[1]
SERVER = PROJECT / "lib/web/server.py"


class BeforeSpawn(Exception):
    pass


def load_dispatch(root, environ, state, digest):
    """只执行派发准备与 worker 的 spawn 边界，隔离服务模块副作用。"""
    tree = ast.parse(SERVER.read_text(encoding="utf-8-sig"))
    # 内核层桩：`_call` 现在先问内核要 argv（见 lib/web/kernel/）。这里只关心
    #   「派发快照有没有传进子进程环境」，所以内核只要能返回一条 argv 就够。
    class _Kernel:
        name = "zcode"
        display = "ZCode"
        waits_for_background = False
        def find_executable(self):
            return "unused-zcode.exe"
        def prepare(self, spec):
            return None
        def build_argv(self, spec):
            return ["unused-zcode.exe", "--prompt", spec.prompt]
        def late_argv(self, env):
            return []
        def env_overrides(self, spec):
            # 内核注入的环境变量必须真的进子进程：漏传过一次，症状是 ZCode 报
            # 「无法定位 CLI ZCode Built-in Provider Config」（隔离与 builtin 路径全丢），
            # 而日志里只看到 CLI 的报错，看不出是驱动没传。
            return {"FMA_ZCODE_PROBE": "1"}
        def api_base_url(self, spec):
            return "https://zcode.endpoint.test/v1"
        def parse_line(self, obj):
            return None
        def scan_content(self, obj):
            return []
    call_specs = []
    def make_call_spec(**kwargs):
        spec = types.SimpleNamespace(**kwargs)
        call_specs.append(spec)
        return spec
    kernel_mod = types.SimpleNamespace(
        get_kernel=_Kernel,
        base=types.SimpleNamespace(CallSpec=make_call_spec,
                                   KIND_TOOL_ERROR="tool_error"),
        ZCodeKernel=_Kernel,
    )
    proxy_calls = []
    ns = {
        "os": types.SimpleNamespace(environ=environ), "time": time,
        "ROOT": root, "state": state, "_source_digest": digest,
        "log": lambda *_a, **_k: None,
        "kernel_mod": kernel_mod,
        "MODEL": "", "STAGE_EFFORT": "", "STAGE_MCP": {},
        "STAGE_JSON_SCHEMA": {}, "ZCODE_MODE": "edit",
        "_apply_proxy_policy": lambda env, base_url=None: proxy_calls.append(base_url),
        # 账本/续会话是 _call 的旁路依赖，这里只需要它们存在（返回空即"不续会话"）。
        "_resume_session_for": lambda sid: "",
        "_record_kernel_accounting": lambda *a, **k: None,
    }
    ns["_proxy_calls"] = proxy_calls
    ns["_call_specs"] = call_specs
    worker = next(n for n in tree.body
                  if isinstance(n, ast.FunctionDef) and n.name == "_kernel_worker")
    call = next(n for n in tree.body
                if isinstance(n, ast.AsyncFunctionDef) and n.name == "_call")
    boundary = next(i for i, n in enumerate(call.body)
                    if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "sh" for t in n.targets))
    call.body = call.body[:boundary + 1] + [ast.Return(value=ast.Name(id="sh", ctx=ast.Load()))]
    module = ast.fix_missing_locations(ast.Module(body=[call, worker], type_ignores=[]))
    exec(compile(module, str(SERVER), "exec"), ns)
    spawn = Mock(side_effect=BeforeSpawn)
    ns["subprocess"] = types.SimpleNamespace(Popen=spawn, PIPE=-1, STDOUT=-2, DEVNULL=-3)
    return ns, spawn


class ExecutionDriverContextTests(unittest.TestCase):
    def test_dispatch_snapshot_survives_later_workflow_change(self):
        with tempfile.TemporaryDirectory() as directory:
            env = {"FMA_WORKFLOW_RUN_ID": "spoof", "FMA_SOURCE_DIGEST": "spoof"}
            state = {"run_id": "workflow-one"}
            digest = Mock(return_value="input-one")
            ns, spawn = load_dispatch(Path(directory), env, state, digest)
            sh = asyncio.run(ns["_call"]("unused", "code"))
            state["run_id"] = "workflow-two"
            digest.return_value = "input-two"
            ns["_kernel_worker"](["unused-zcode.exe"], sh)
            self.assertTrue(sh["done"], "Popen 抛错也必须通知看门狗 worker 已结束")
            self.assertEqual(sh["rc"], -1)
            child_env = spawn.call_args.kwargs["env"]
            self.assertEqual(child_env["FMA_WORKFLOW_RUN_ID"], "workflow-one")
            self.assertEqual(child_env["FMA_SOURCE_DIGEST"], "input-one")
            self.assertEqual(child_env["FMA_STAGE"], "code")
            self.assertEqual(child_env["FMA_ZCODE_PROBE"], "1",
                             "内核 env_overrides 没进子进程（隔离与 builtin 路径会一起丢）")
            self.assertEqual(ns["_call_specs"][0].mode, "edit")
            self.assertEqual(ns["_proxy_calls"], ["https://zcode.endpoint.test/v1"])
            digest.assert_called_once_with()
            self.assertEqual(env["FMA_WORKFLOW_RUN_ID"], "spoof")

    def test_missing_workflow_context_does_not_inherit_spoofed_values(self):
        with tempfile.TemporaryDirectory() as directory:
            env = {"FMA_WORKFLOW_RUN_ID": "spoof", "FMA_SOURCE_DIGEST": "spoof"}
            ns, spawn = load_dispatch(Path(directory), env, {}, lambda: "actual-input")
            sh = {"sid": "code", "lines": []}
            ns["_kernel_worker"](["unused-zcode.exe"], sh)
            self.assertTrue(sh["done"])
            self.assertEqual(sh["rc"], -1)
            child_env = spawn.call_args.kwargs["env"]
            self.assertEqual(child_env["FMA_WORKFLOW_RUN_ID"], "")
            self.assertEqual(child_env["FMA_SOURCE_DIGEST"], "")

    def test_direct_dispatch_can_record_absent_workflow_without_inventing_id(self):
        with tempfile.TemporaryDirectory() as directory:
            ns, spawn = load_dispatch(Path(directory), {}, {"run_id": None}, lambda: "input")
            sh = asyncio.run(ns["_call"]("unused", "audit"))
            ns["_kernel_worker"](["unused-zcode.exe"], sh)
            self.assertTrue(sh["done"])
            child_env = spawn.call_args.kwargs["env"]
            self.assertEqual(child_env["FMA_WORKFLOW_RUN_ID"], "")
            self.assertEqual(child_env["FMA_SOURCE_DIGEST"], "input")
            self.assertEqual(child_env["FMA_STAGE"], "audit")

    def test_worker_start_failure_releases_waiter_and_keeps_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            ns, spawn = load_dispatch(Path(directory), {}, {}, lambda: "input")
            spawn.side_effect = OSError("executable disappeared")
            sh = {"sid": "code", "lines": []}
            ns["_kernel_worker"](["unused-zcode.exe"], sh)
            self.assertTrue(sh["done"])
            self.assertEqual(sh["rc"], -1)
            self.assertIn("executable disappeared", sh["tail"])
            self.assertTrue(any("启动阶段进程失败" in line for line in sh["lines"]))


if __name__ == "__main__":
    unittest.main()
