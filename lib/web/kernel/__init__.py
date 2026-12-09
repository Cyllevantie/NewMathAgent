# -*- coding: utf-8 -*-
"""内核注册表：`FMA_KERNEL` 决定这次用哪个 CLI。

`FMA_KERNEL` 取值：`zcode`（缺省，本项目目标内核）/ `claude`（旧内核，保留回退）。
未设或取值不认识 ⇒ 按 `zcode` 处理，并在驱动日志里报一行（不静默）。

注入点：内核不 import server（会循环）。server 启动时把两个函数注册进来：
  · `register_find_claude(fn)`        —— Claude 内核找可执行文件（扩展目录会变，不能缓存）；
  · `register_model_settings_args(fn)` —— Claude 的模型三键要读 env 后拼 `--settings`。
"""
from __future__ import annotations

import os

from . import base
from .claude import ClaudeKernel
from .zcode import ZCodeKernel

KERNELS = {
    "claude": ClaudeKernel,
    "zcode": ZCodeKernel,
}
DEFAULT_KERNEL = "zcode"

_find_claude = None
_model_settings_args = None


def register_find_claude(fn) -> None:
    global _find_claude
    _find_claude = fn


def register_model_settings_args(fn) -> None:
    global _model_settings_args
    _model_settings_args = fn


def kernel_name() -> str:
    raw = (os.environ.get("FMA_KERNEL") or "").strip().lower()
    return raw or DEFAULT_KERNEL


def choose(name: str | None = None, allow_fallback: bool = False):
    """返回 (kernel, note)。note 非空表示发生了降级/回退，调用方要把它打进日志。

    `allow_fallback=True` 时：请求的内核找不到可执行文件 → 退到另一个可用的内核，
    并在 note 里写清「为什么退」。**不许**静默降级：阶段产物会因此换一套行为。
    """
    want = (name or kernel_name()).strip().lower()
    note = ""
    if want not in KERNELS:
        note = "FMA_KERNEL=%s 不认识，按 %s 处理" % (want, DEFAULT_KERNEL)
        want = DEFAULT_KERNEL
    kernel = KERNELS[want]()
    if not allow_fallback:
        return kernel, note
    if kernel.find_executable():
        return kernel, note
    for other_name, cls in KERNELS.items():
        if other_name == want:
            continue
        other = cls()
        if other.find_executable():
            extra = "%s 未找到可执行文件，本次回退到 %s" % (kernel.display, other.display)
            return other, (note + "；" + extra) if note else extra
    return kernel, (note + "；两个内核都不可用" if note else "两个内核都不可用")


def available() -> dict:
    """自检用：每个内核能不能找到可执行文件。`runtime/doctor.py` 与测试都读它。"""
    out = {}
    for name, cls in KERNELS.items():
        k = cls()
        try:
            exe = k.find_executable()
        except Exception as exc:  # 探测本身不许把自检打挂
            out[name] = {"ok": False, "exe": None, "error": "%s: %s" % (type(exc).__name__, exc)}
            continue
        row = {"ok": bool(exe), "exe": exe}
        # 有启动器的内核（zcode 可能是 node + zcode.cjs 两段）把完整 argv 前缀也报出来：
        #   否则自检只会显示 node.exe，看的人以为「用的是 node」。
        resolver = getattr(k, "_resolve_launcher", None)
        if callable(resolver):
            try:
                row["launcher"] = [str(x) for x in resolver()]
            except Exception:
                pass
        out[name] = row
    return out


__all__ = [
    "KERNELS", "DEFAULT_KERNEL", "base",
    "ClaudeKernel", "ZCodeKernel",
    "kernel_name", "choose", "available",
    "register_find_claude", "register_model_settings_args",
]