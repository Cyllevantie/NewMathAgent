# -*- coding: utf-8 -*-
"""Claude Code 内核：现有行为原样保留（只把 argv 拼装与事件解析搬出 server.py）。

搬出来的时候**一处行为都不改**（阶段 1 的验收标准就是「跑完全链与改前一致」），只有一处例外：
`--agents` 改成传**内联 JSON**。

为什么这一处必须改：实测（`项目理解/NewMathAgent_成本优化清单（核实）.md` §3 P0-4）
把 `--agents <路径>` 传给 CLI 时，六种传法（相对路径/绝对路径/@路径/目录/{"agents":{…}}/[{…}]）
**全部静默不注册**，只有内联对象生效。原实现在 `server.py:5375` 传的正是路径 ⇒
`config/agents.json` 里 28 个角色当前一个都没注册，子 agent 只能退化成 general-purpose。
内联之后角色才真的可用；要退回旧法可设 `FMA_CLAUDE_AGENTS_MODE=path`。
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Optional

from . import base


def model_settings_args(env: dict) -> list:
    """由 `__init__.register_model_settings_args()` 注入（见该函数注释）。"""
    from . import _model_settings_args as fn  # type: ignore[attr-defined]
    if fn is None:
        return []
    return list(fn(env))


class ClaudeKernel(base.Kernel):
    name = "claude"
    display = "Claude Code"
    waits_for_background = False          # 靠 CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 + 看门狗

    def find_executable(self) -> Optional[str]:
        """找 claude 可执行文件。两条路，顺序有讲究：

        1. 驱动注入的 `_find_claude()` —— 它会**现取**扩展目录（扩展更新会换目录名，缓存会过期）；
        2. 没注入时退回 `lib/web/claude_bin.find_claude()` —— 自检（`runtime/doctor.py`）
           与单测不会去 import server（那会连带 fastapi/uvicorn 与一堆副作用），
           所以必须有这条退路，否则自检会谎报「claude 不在」。
        """
        from . import _find_claude as fn  # type: ignore[attr-defined]
        if fn is not None:
            return fn()
        try:
            from claude_bin import find_claude   # lib/web 在 sys.path 上时
        except Exception:
            try:
                from ..claude_bin import find_claude  # 作为包的子模块导入时
            except Exception:
                return None
        try:
            found = find_claude()
        except Exception:
            return None
        # 统一成 str：`claude_bin.find_claude()` 可能返回 Path，
        #   而 doctor 会把结果直接 json.dumps —— Path 不可序列化，直接让自检崩（实测）。
        return str(found) if found else None

    def build_argv(self, spec: base.CallSpec) -> list:
        cbin = self.find_executable() or "claude"
        # 顺序与 `server.py` 改前逐项一致；新增项只能加在末尾（历史日志按位置断言过）。
        cmd = [str(cbin), "-p", spec.prompt, "--output-format", "stream-json", "--verbose"]
        # 项目级隔离：只加载仓库 `.claude/settings.json` / `settings.local.json`，不读用户级 `~/.claude/**`。
        cmd += ["--setting-sources", "project,local"]
        cmd += ["--strict-mcp-config"]
        if spec.disable_skills:
            cmd += ["--disable-slash-commands"]
        if spec.model:
            cmd += ["--model", spec.model]
        if spec.effort:
            cmd += ["--effort", spec.effort]
        if spec.agents_file and spec.agents_file.is_file():
            mode = (os.environ.get("FMA_CLAUDE_AGENTS_MODE") or "inline").strip().lower()
            if mode == "path":
                cmd += ["--agents", str(spec.agents_file)]
            else:
                # 内联：CLI 只认这个形态（路径六种传法全部静默失效，见模块 docstring）。
                try:
                    payload = json.loads(spec.agents_file.read_text(encoding="utf-8"))
                    cmd += ["--agents", json.dumps(payload, ensure_ascii=False, separators=(",", ":"))]
                except Exception:
                    # 读不出来就退回路径（旧行为），让 CLI 自己报错，不要在这里假装成功。
                    cmd += ["--agents", str(spec.agents_file)]
        if spec.mcp_file and spec.mcp_file.is_file():
            cmd += ["--mcp-config", str(spec.mcp_file)]
        # Stop hook 事件是「主 agent 回合结束」在流里的唯一信号，必须始终加。
        cmd += ["--include-hook-events"]
        if spec.stream_detail:
            cmd += ["--forward-subagent-text"]
        if spec.schema_file and spec.schema_file.is_file():
            cmd += ["--json-schema", spec.schema_file.read_text(encoding="utf-8").strip()]
        if spec.perms == "bypass":
            cmd += ["--dangerously-skip-permissions"]
        else:
            cmd += ["--permission-mode", "acceptEdits"]
        if spec.session_id:
            cmd += ["--resume", spec.session_id]
        return cmd

    def late_argv(self, env: dict) -> list:
        """spawn 前一步才算的 argv（模型三键要读 env，且两个 spawn 口共用）。"""
        return model_settings_args(env)

    def env_overrides(self, spec: base.CallSpec) -> dict:
        return {
            # 关掉 CLI 自己的「等后台任务 600 秒」上限，否则门禁阶段会被静默掐死（历史事故）。
            "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0",
        }

    # ── 事件解析：与 `server.py:_note_stream_event` + worker 内联解析逐行等价 ──
    def parse_line(self, obj: dict) -> Optional[base.StreamNote]:
        if not isinstance(obj, dict):
            return None
        sid = obj.get("session_id")
        data = {}
        if sid:
            data["session_id"] = sid
        # init 事件带的会话 id：用来过滤子 agent 的 hook（见下）
        if obj.get("type") == "assistant" and not obj.get("parent_tool_use_id"):
            # 主 agent 又说话了（后台任务回来把它唤醒）⇒ 上一个「回合结束」作废，重新计时。
            # 只认主 agent 的 assistant；子 agent 的被 --forward-subagent-text 转发时带 parent_tool_use_id。
            return base.StreamNote(base.KIND_MAIN_MESSAGE, data=data)
        if obj.get("type") == "result":
            data["usage"] = obj.get("usage")
            data["cost_usd"] = obj.get("total_cost_usd")
            data["model_usage"] = obj.get("modelUsage")
            return base.StreamNote(base.KIND_RESULT, data=data)
        if obj.get("type") == "system" and obj.get("subtype") in ("hook_response", "stop_hook_summary"):
            if obj.get("subtype") == "hook_response":
                if obj.get("hook_event") != "Stop" and obj.get("hook_name") != "Stop":
                    return None
            # 子 agent 的 stop summary 也会被转发；只认主会话的收尾事件（session 过滤见驱动侧）。
            return base.StreamNote(base.KIND_TURN_END, data=data)
        return None

    def scan_content(self, obj: dict) -> list:
        """把 message.content 里的 text / tool_use / tool_result 翻成 notes。

        与改前 worker 的内联循环一一对应，包括「非 JSON 行也保留」这条：那部分由驱动处理，
        因为要读原始行文本（JSON 解析失败时没有 obj）。
        """
        notes = []
        msg = obj.get("message") or {}
        content = msg.get("content", []) or []
        if isinstance(content, str):
            if content.strip():
                notes.append(base.StreamNote(base.KIND_MAIN_MESSAGE, tail=content))
            return notes
        for c in content:
            if not isinstance(c, dict):
                continue
            typ = c.get("type")
            if typ == "text" and c.get("text", "").strip():
                notes.append(base.StreamNote("text", tail=c["text"]))
            elif typ == "tool_use":
                nm = c.get("name", "")
                # 名字白名单**不许有**（见 server.py 原注释）：漏记会把「日志里没有」读成「没发生」。
                arg = base.tool_arg_summary(c.get("input", {}))
                notes.append(base.StreamNote(base.KIND_TOOL, data={"tool": nm, "arg": arg}))
            elif typ == "tool_result" and c.get("is_error"):
                notes.append(base.StreamNote(base.KIND_TOOL_ERROR,
                                             data={"text": str(c.get("content", ""))[-400:]}))
        return notes

    def final_usage(self, obj: dict) -> Optional[dict]:
        if isinstance(obj, dict) and obj.get("type") == "result":
            return {"usage": obj.get("usage"), "cost_usd": obj.get("total_cost_usd")}
        return None
