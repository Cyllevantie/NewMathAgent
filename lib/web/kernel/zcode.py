# -*- coding: utf-8 -*-
"""ZCode 内核（`zai-org/ZCode` 的 Agent CLI）。

契约全部来自本地源码（`项目理解/zcode/`，提交 `82a618d4`），每条带证据位置：

| 事项 | 证据 |
|---|---|
| argv 全集（有 / 没有） | `apps/zcode-cli/docs/usage/02-cli-reference.md` |
| stream-json 信封 | `packages/bootstrap/src/zcode-protocol/session-mapper.ts:325-335` |
| 线上事件 type 闭集 | 同上 `:1507-1558` |
| `result` 行字段 | `packages/cli/src/prompt-command.ts:397-415` |
| `-p` 自己等后台任务 | `packages/cli/src/headless-workflow.ts:314-329` + `docs/usage/13-automation.md` |
| 工具事件 payload | `packages/contracts/src/events/session.events.ts:960-1020` |
| 回合完成 payload | 同上 `:682-698` |
| `contextWindow` 可编辑 | `packages/provider/src/config/manual-model-config.ts:11-16` |

与 Claude 的三处关键差异（也是本内核存在的主要理由）：
  1. **回合结束有独立事件** `turn.completed` —— 不需要 Stop hook，收尾判据不依赖 hook 子系统；
  2. **`-p` 自己等后台任务结束** —— 不设超时，历史「交卷后空转 80 分钟」「600 秒被掐死」两个
     事故的根因直接消失，驱动侧 `_result_exit_ready` 退化成兜底；
  3. **没有 `--model` / `--settings` / `--effort`** —— 模型、推理档、上下文窗口、MCP、Hook
     全部走配置文件，所以 `prepare()` 要先把配置物化到隔离目录。
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Optional

from . import base

# `--disallowed-tools` 在**注册层**整项移除（`docs/usage/04-tools.md`）。
# 无人值守任务必须摘掉这三个：没有交互客户端时它们只会失败，还会把回合拖进计划模式。
DISALLOWED_DEFAULT = "AskUserQuestion EnterPlanMode ExitPlanMode"


def _which_zcode() -> Optional[str]:
    """找 zcode 可执行文件。三条路与 `claude_bin.py` 同构，但**独立实现**（互不牵连）。

    1. 覆盖键 `WEBDRIVER_ZCODE`（绝对路径）—— 排障/固定版本用；
    2. `ZCODE_BIN`（兼容旧名）；
    3. PATH + 几个常见安装位置。
    """
    for key in ("WEBDRIVER_ZCODE", "ZCODE_BIN"):
        raw = (os.environ.get(key) or "").strip().strip('"')
        if raw and Path(raw).exists():
            return raw
    for name in ("zcode.exe", "zcode.cmd", "zcode"):
        hit = shutil.which(name)
        if hit:
            return hit
    cands = []
    home = Path.home()
    cands += [home / ".local" / "bin" / "zcode", home / ".local" / "bin" / "zcode.exe"]
    appdata = os.environ.get("APPDATA") or ""
    if appdata:
        cands += [Path(appdata) / "npm" / "zcode.cmd", Path(appdata) / "npm" / "zcode"]
    local = os.environ.get("LOCALAPPDATA") or ""
    if local:
        cands += [Path(local) / "Programs" / "zcode" / "zcode.exe"]
    for p in cands:
        try:
            if p.exists():
                return str(p)
        except OSError:
            continue
    return None


def load_model_profile(root: Path) -> dict:
    """读 `config/model_profile.json`（缺省回落 `.example`）。

    这份文件是**驱动与 UI 的唯一约定**：模型设置界面写它，`prepare()` 读它并物化成
    ZCode 自己的 `provider_config.json`。字段见 `config/model_profile.json.example`。
    """
    for name in ("model_profile.json", "model_profile.json.example"):
        p = root / "config" / name
        if p.is_file():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    data["_source"] = str(p)
                    return data
            except Exception:
                continue
    return {}


class ZCodeKernel(base.Kernel):
    name = "zcode"
    display = "ZCode CLI"
    waits_for_background = True           # 进程自己等到后台任务结束才退出（不设超时）

    def __init__(self):
        self._session_id = ""
        self._usage = None
        self._context_window = None

    # ── 可执行文件 ──
    def find_executable(self) -> Optional[str]:
        return _which_zcode()

    # ── 配置物化 ──
    def prepare(self, spec: base.CallSpec) -> None:
        """把模型/运行配置写进**本阶段独立的**数据目录。

        为什么必须隔离：ZCode 的个人配置在 `~/.zcode/v2/provider_config.json`、运行配置在
        `~/.zcode/cli/config.json`（`docs/usage/03-config.md`）。不隔离就会改到用户全局配置，
        而「按阶段配模型 / 上下文窗口」正是本项目的核心诉求（成本清单 P0-2）。

        隔离靠三件一起设（同文档）：`HOME`、`USERPROFILE`、`ZCODE_DATA_BASE_DIR`。
        只设 `ZCODE_STORAGE_DIR` 不够（它只控制部分存储路径）。
        """
        profile = load_model_profile(spec.root)
        self._usage = None
        self._session_id = spec.session_id or ""
        if not profile or not profile.get("isolate", True):
            return None
        provider = profile.get("provider") or {}
        api_key = ""
        env_key = (provider.get("apiKeyEnv") or "").strip()
        if env_key:
            api_key = (os.environ.get(env_key) or "").strip()
        if not api_key:
            # 没有密钥就**不能**隔离：隔离目录里没有登录态，硬隔离等于让每个阶段都 401。
            # 这时退回用户自己的配置，并在驱动日志里说清楚（由 server 侧 log 一行）。
            return None
        home = self._home_dir(spec)
        (home / ".zcode" / "v2").mkdir(parents=True, exist_ok=True)
        (home / ".zcode" / "cli").mkdir(parents=True, exist_ok=True)

        model_id = str(profile.get("modelId") or spec.model or "").strip()
        provider_id = str(provider.get("providerId") or "fma").strip()
        ctx = profile.get("contextWindow")
        reasoning = str(profile.get("reasoningLevel") or spec.effort or "").strip()

        # 模型规则：用 manualProviderModelRules（手动定义）才能写 properties.contextWindow。
        # 证据：`packages/provider/src/config/manual-model-config.ts:11-16` 把 contextWindow
        # 列为可编辑叶子；`rule-data-schema.ts:70-84` 规定同一 provider/model 不能同时出现在
        # 智能桶与手动桶，所以这里**只**写手动桶。
        model_props = {}
        if isinstance(ctx, (int, float)) and ctx > 0:
            model_props["contextWindow"] = int(ctx)
        option_specs = {}
        options = {}
        if reasoning:
            # reasoningLevel 是「模型支持的档位」，写进 options 才是本次选择。
            options["reasoningLevel"] = reasoning
        manual_rules = []
        if model_id:
            manual_rules.append({
                "providerId": provider_id,
                "modelId": model_id,
                "config": {
                    "enabled": True,
                    "properties": model_props,
                    "optionSpecs": option_specs,
                },
            })
        provider_config = {
            "schemaVersion": 1,
            "config": {
                "providerConfigRules": {
                    "providerRules": [{
                        "providerId": provider_id,
                        "providerName": str(provider.get("providerName") or provider_id),
                        "config": {
                            "group": "standard-personal",
                            "access": {"type": "api-key", "apiKey": api_key},
                            "api": {
                                "type": str(provider.get("apiType") or "anthropic-messages"),
                                "baseUrl": str(provider.get("baseUrl") or ""),
                            },
                            "personalModelIds": [model_id] if model_id else [],
                        },
                    }],
                },
                "modelConfigRules": {
                    "providerModelRules": [],
                    "manualProviderModelRules": manual_rules,
                },
                "defaultModelSelection": {
                    "providerId": provider_id,
                    "modelId": model_id,
                    "options": options,
                },
            },
        }
        self._write_json(home / ".zcode" / "v2" / "provider_config.json", provider_config)

        # 运行配置：关掉一切「会自己找东西」的扩展，只留必要项。
        #   · features.skill=false —— 阶段读的是 `<project>/skills/<name>/SKILL.md`，不靠发现；
        #   · features.memory=false —— 记忆会跨题污染（数学建模换题频繁）；
        #   · features.mcp 按 spec.mcp_file 决定；
        #   · permission.disallowedTools 兜一层（注册层已经用 --disallowed-tools 摘过）。
        cli_config = {
            "features": {
                "mcp": bool(spec.mcp_file and spec.mcp_file.is_file()),
                "subagent": True,
                "memory": False,
                "skill": False,
            },
            "memory": {"use": False},
            "plugins": {"enabled": False},
            "skills": {"enabled": False},
            "hooks": {"enabled": True},
            "ui": {"locale": "zh-CN"},
            "modelStream": {"idleTimeoutMs": 600000},
        }
        mcp_servers = self._read_mcp(spec.mcp_file)
        if mcp_servers:
            cli_config["mcp"] = {"servers": mcp_servers}
        self._write_json(home / ".zcode" / "cli" / "config.json", cli_config)

    def _home_dir(self, spec: base.CallSpec) -> Path:
        """每阶段一个 home：`runtime/kernel/zcode/<sid>/home`。

        按 sid 分而不是全局一个：⑨ write 与 ⑮ verify 可能前后脚跑，共用一个 home 会互相看到
        对方的会话库与插件缓存。
        """
        return spec.root / "runtime" / "kernel" / "zcode" / spec.sid / "home"

    @staticmethod
    def _write_json(path: Path, data: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        # 原子写：先写临时文件再替换，避免半截 JSON 被下一个阶段读到。
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)

    @staticmethod
    def _read_mcp(path) -> dict:
        """把 Claude 形态的 `{"mcpServers": {...}}` 转成 ZCode 形态 `{"name": {type,...}}`。

        ZCode 要求每个 server 显式声明 `type`（`docs/usage/07-mcp.md`）；缺 type 时按有无 `url`
        推断 stdio / http，推断不出来就丢弃并让上层日志说一句。
        """
        if not path or not Path(path).is_file():
            return {}
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception:
            return {}
        servers = (raw.get("mcpServers") or raw.get("servers") or {}) if isinstance(raw, dict) else {}
        out = {}
        for name, conf in servers.items():
            if not isinstance(conf, dict):
                continue
            item = dict(conf)
            if "type" not in item:
                item["type"] = "http" if item.get("url") else "stdio"
            item.setdefault("enabled", True)
            out[name] = item
        return out

    # ── 环境变量 ──
    def env_overrides(self, spec: base.CallSpec) -> dict:
        profile = load_model_profile(spec.root)
        env = {}
        if profile and profile.get("isolate", True):
            provider = profile.get("provider") or {}
            env_key = (provider.get("apiKeyEnv") or "").strip()
            if env_key and (os.environ.get(env_key) or "").strip():
                home = self._home_dir(spec)
                home.mkdir(parents=True, exist_ok=True)
                env["HOME"] = str(home)
                env["USERPROFILE"] = str(home)
                env["ZCODE_DATA_BASE_DIR"] = str(home)
        # 与 FMA_STAGE 配套：让 hook 侧脚本能按阶段归档（ZCode 的 hook stdin 也带 session 信息）。
        env["FMA_STAGE"] = spec.sid
        return env

    # ── argv ──
    def build_argv(self, spec: base.CallSpec) -> list:
        cbin = self.find_executable() or "zcode"
        cmd = [str(cbin), "--prompt", spec.prompt, "--cwd", str(spec.cwd)]
        # 权限模式：Claude 的 bypass → yolo；acceptEdits → edit。
        # 语义差别（`docs/usage/05-permissions.md`）：yolo 跳过普通提示，但 alwaysAsk 与 Hook 仍能拦；
        # 所以驱动**不能**把 yolo 当「无条件执行」。真实生效模式由 server 打进日志。
        cmd += ["--mode", "yolo" if spec.perms == "bypass" else "edit"]
        cmd += ["--output-format", "stream-json", "--no-color"]
        if spec.stream_detail:
            cmd += ["--verbose"]
        disallowed = (os.environ.get("FMA_ZCODE_DISALLOWED") or DISALLOWED_DEFAULT).strip()
        if disallowed:
            cmd += ["--disallowed-tools", disallowed]
        # 工作流：默认 disabled（`docs/usage/06-sessions.md`）。
        # 本项目自己的编排在 Python 驱动里，不依赖 ZCode 的动态工作流。
        if (os.environ.get("FMA_ZCODE_WORKFLOW_MODE") or "").strip():
            cmd += ["--workflow-mode", os.environ["FMA_ZCODE_WORKFLOW_MODE"].strip()]
        if spec.session_id:
            cmd += ["--resume", spec.session_id]
        return cmd

    def late_argv(self, env: dict) -> list:
        return []      # ZCode 的模型三键走配置文件，不走 argv

    # ── 事件解析 ──
    def parse_line(self, obj: dict) -> Optional[base.StreamNote]:
        if not isinstance(obj, dict):
            return None
        typ = obj.get("type") or ""
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
        data = {}
        sid = obj.get("sessionId")
        if sid:
            data["session_id"] = str(sid)

        if typ == "turn.completed":
            # 回合结束的**独立事件**（`contracts/src/events/session.events.ts:682-698`）。
            data["token_count"] = payload.get("tokenCount")
            data["usage"] = payload.get("usage")
            data["tool_call_count"] = payload.get("toolCallCount")
            data["result_type"] = payload.get("resultType")
            resp = payload.get("response")
            note = base.StreamNote(base.KIND_TURN_END, data=data)
            if isinstance(resp, str) and resp.strip():
                note.tail = ""      # 正文由 message.upserted 累积，避免重复计入 tail
            return note

        if typ == "turn.failed":
            err = payload.get("error") if isinstance(payload.get("error"), dict) else {}
            msg = str(err.get("message") or payload.get("turnPhase") or "")[:200]
            data["failed"] = True
            return base.StreamNote(base.KIND_TURN_FAILED,
                                   log="  ✗ 回合失败: " + msg, data=data)

        if typ == "result":
            # 终止行（`packages/cli/src/prompt-command.ts:397-415`）。
            proj = payload.get("projection") if isinstance(obj.get("projection"), dict) else (obj.get("projection") or {})
            data["usage"] = obj.get("usage")
            data["projection"] = proj
            if isinstance(proj, dict):
                data["context_window"] = proj.get("contextWindow")
                data["context_used"] = proj.get("contextUsed")
                data["total_tokens"] = proj.get("totalTokenCount")
            resp = obj.get("response")
            note = base.StreamNote(base.KIND_RESULT, data=data)
            if isinstance(resp, str) and resp.strip():
                note.tail = resp
            return note

        if typ == "message.upserted":
            # 主 agent / 子 agent 的整条消息（`AssistantMessagePayload`）。
            content = payload.get("content")
            if isinstance(content, str) and content.strip():
                return base.StreamNote(base.KIND_TEXT, tail=content)
            return None

        if typ == "model.streaming":
            # 增量正文。kind 区分正文与工具参数增量（`ModelStreamingPayload.kind`）。
            kind = payload.get("kind")
            delta = payload.get("delta")
            if isinstance(delta, str) and delta and kind in (None, "text", "text_delta"):
                return base.StreamNote(base.KIND_TEXT, tail=delta)
            return None

        if typ == "tool.updated":
            kind = payload.get("kind")
            if kind == "scheduled":
                nm = str(payload.get("toolName") or "")
                arg = base.tool_arg_summary(payload.get("input"))
                return base.StreamNote(base.KIND_TOOL, data={"tool": nm, "arg": arg})
            if kind == "error":
                err = payload.get("error") if isinstance(payload.get("error"), dict) else {}
                msg = str(err.get("message") or err.get("type") or "")[-400:]
                return base.StreamNote(base.KIND_TOOL_ERROR, data={"text": msg})
            return None

        if typ == "session.updated":
            # catch-all：`model_complete` 落这里（`session-mapper.ts:1556-1557`）。
            # 它对成本计量有用：缓存命中率 + 上下文窗口 + 本步用量。
            if payload.get("cacheHit") or payload.get("contextWindow"):
                return base.StreamNote(base.KIND_USAGE, data={
                    "cache_hit": payload.get("cacheHit"),
                    "context_window": payload.get("contextWindow"),
                    "query_source": payload.get("querySource"),
                    "stop_reason": payload.get("stopReason"),
                })
            return None

        if typ.startswith("subagent"):
            return base.StreamNote("subagent", data={"type": typ, "payload": payload})

        return None

    def scan_content(self, obj: dict) -> list:
        """ZCode 的正文已经在 `parse_line` 里出过，这里不再拆第二遍（避免重复计 tail）。"""
        return []

    def final_usage(self, obj: dict) -> Optional[dict]:
        if not isinstance(obj, dict) or obj.get("type") != "result":
            return None
        proj = obj.get("projection") if isinstance(obj.get("projection"), dict) else {}
        return {
            "usage": obj.get("usage"),
            "total_tokens": proj.get("totalTokenCount"),
            "context_used": proj.get("contextUsed"),
            "context_window": proj.get("contextWindow"),
            "cost_usd": None,          # ZCode 不报美元（全仓库 0 处 costUsd），由驱动按单价算
        }
