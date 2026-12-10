# -*- coding: utf-8 -*-
"""ZCode CLI 与 Web 驱动之间的事件和调用数据结构。

事件解析留在 `ZCodeKernel`，阶段状态机、看门狗和日志判据留在驱动。内核把一行 stdout
翻译成 `StreamNote`，驱动据此更新 `turn_end_at`、`result_seen` 和阶段状态。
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
    model: str = ""                   # 空 = 用 ZCode 模型档案中的默认模型
    effort: str = ""                  # 空 = 由 ZCode 模型档案或阶段配置决定推理档
    agents_file: Optional[Path] = None
    mcp_file: Optional[Path] = None
    schema_file: Optional[Path] = None
    mode: str = "yolo"                # yolo | edit（由 FMA_ZCODE_MODE 决定）
    stream_detail: bool = False
    disable_skills: bool = True
    session_id: str = ""              # 非空 = 续 ZCode 会话
    model_profile_override: Optional[dict] = None  # 单次探测用，不持久化
    disallowed_tools: Optional[str] = None          # None = 使用内核/项目默认值


class Kernel:
    """CLI 执行契约，由 ZCode 内核实现。"""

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

    def late_argv(self, env: dict) -> list[str]:
        """可选的环境相关 argv 补充。ZCode 当前不需要额外参数。"""
        return []

    # ── 5. 事件 ──
    def parse_line(self, obj: dict) -> Optional[StreamNote]:
        """把一行已 JSON 解析的对象翻译成 StreamNote；不关心就返回 None。"""
        raise NotImplementedError

    def scan_content(self, obj: dict) -> list[StreamNote]:
        """可选的正文/工具内容解析，事件本身已完整表达时返回空列表。"""
        return []

    # ── 本次调用是否会原生等待后台任务结束 ──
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
