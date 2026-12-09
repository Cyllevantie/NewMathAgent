# -*- coding: utf-8 -*-
"""内核抽象层的公共契约：一个 CLI 内核只需要实现 4 个方法。

为什么要这一层（而不是在 `_call()` 里加 if 分支）：
  · `_call()` 现在是 224 行，把「找可执行文件 / 拼 flag / 读事件流 / 判退出」揉在一起；
    两个内核各写一遍这四件事，但**判据只能有一份**（见 AGENTS.md 的「判据唯一」口径）。
  · 「回合结束」这条判据是 `_result_exit_ready` 与看门狗收尾的唯一起点；两个内核各写一遍，
    迟早出现「claude 认 Stop hook、zcode 认 turn.completed，但兜底只认其中一个」的裂缝。
  · 所以：**事件解析归内核，状态机归驱动**。内核只把一行 stdout 翻译成 `StreamNote`，
    驱动拿到 kind 之后自己决定 `turn_end_at` / `result_seen` / 日志怎么写。

参考：`lib/web/kernel/README.md` 记录了每个 kind 的来源与证据（Claude / ZCode 各一套）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

# ── StreamNote.kind 全集 ────────────────────────────────────────────────
# 语义都是「驱动要据此改状态」，不是「内核想说点什么」。
KIND_MAIN_MESSAGE = "main_message"   # 主 agent 又说话了 ⇒ 上一个回合结束作废（turn_end_at 清零）
KIND_TURN_END = "turn_end"           # 主 agent 的回合结束（一次性/可重复，由驱动去重）
KIND_RESULT = "result"               # 会话终止行：最终答案 + 用量，之后不会再有事件
KIND_TOOL = "tool"                   # 一次工具调用（名字 + 参数摘要）
KIND_TOOL_ERROR = "tool_error"       # 工具返回错误
KIND_SUBAGENT = "subagent"           # 子 agent 事件（派遣/回话/结束）
KIND_USAGE = "usage"                 # 只带用量/上下文，不含正文（供成本计量）
KIND_TEXT = "text"                   # 纯正文片段（只追加 tail，**不**动 turn_end_at）
KIND_TURN_FAILED = "turn_failed"     # 回合以失败收尾（不是工具错，是整轮错）


@dataclass
class StreamNote:
    """一行 stdout 翻译出来的东西。"""

    kind: str
    tail: str = ""                    # 追加到 sh["tail"] 的正文片段
    log: str = ""                     # 需要写进面板日志的整行（已带 emoji 前缀）
    data: dict = field(default_factory=dict)  # session_id / usage / context_window 等


@dataclass
class CallSpec:
    """一次阶段调用的全部输入。内核只读它，不回写。"""

    prompt: str
    sid: str
    cwd: Path
    root: Path
    model: str = ""                   # 空 = 用内核自己的默认（Claude: --model，ZCode: 配置文件）
    effort: str = ""                  # 空 = 不指定（Claude: --effort，ZCode: thoughtLevel/reasoningLevel）
    agents_file: Optional[Path] = None
    mcp_file: Optional[Path] = None
    schema_file: Optional[Path] = None
    perms: str = "bypass"             # bypass | acceptEdits（由驱动按 .env 决定）
    stream_detail: bool = False
    disable_skills: bool = True
    session_id: str = ""              # 非空 = 续会话（Claude: --resume，ZCode: --resume）


class Kernel:
    """一个 CLI 内核。子类实现 4 个方法，其余继承。"""

    name = "base"
    display = "base"

    # ── 1. 可执行文件 ──
    def find_executable(self) -> Optional[str]:
        """返回可执行文件路径；找不到返回 None（**不许**抛异常：驱动要好报错）。"""
        raise NotImplementedError

    # ── 2. 文件/配置物化（在 spawn 之前调用，只做幂等写）──
    def prepare(self, spec: CallSpec) -> None:
        """需要写临时配置的内核在这里落盘（ZCode 要写 provider/cli 配置）。默认无操作。"""
        return None

    # ── 3. argv ──
    def build_argv(self, spec: CallSpec) -> list[str]:
        raise NotImplementedError

    # ── 4. 环境变量 ──
    def env_overrides(self, spec: CallSpec) -> dict:
        """额外环境变量（隔离目录、CLI 自己的开关）。默认无。"""
        return {}

    # ── 5. 事件 ──
    def parse_line(self, obj: dict) -> Optional[StreamNote]:
        """把一行已 JSON 解析的对象翻译成 StreamNote；不关心就返回 None。"""
        raise NotImplementedError

    # ── 可选：本次调用是否原生「等后台任务结束」（zcode 有，claude 靠环境变量+看门狗）──
    waits_for_background = False

    # ── 可选：最终用量（成本计量）。内核能给就给，给不了返回 None ──
    def final_usage(self, obj: dict) -> Optional[dict]:
        return None


def tool_arg_summary(inp: Any, limit: int = 500) -> str:
    """工具参数择一摘要：command / file_path / pattern / description，都没有就整体 str()。

    与 `server.py` 原来的 `short()` 保持同一取键顺序 —— 改顺序会让历史日志对不上。
    """
    if isinstance(inp, dict):
        for key in ("command", "file_path", "pattern", "description"):
            val = inp.get(key)
            if val:
                return str(val).replace("\n", " ")[:limit]
        return str(inp).replace("\n", " ")[:limit]
    return str(inp).replace("\n", " ")[:limit]
