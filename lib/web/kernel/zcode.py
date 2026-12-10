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

驱动集成的关键契约：
  1. **回合结束有独立事件** `turn.completed`，阶段收尾判据不依赖 Hook 子系统；
  2. **`-p` 自己等后台任务结束**，驱动不会用短时限中止它等待的子任务；
  3. **模型设置来自配置文件**，包括 provider、推理档、上下文窗口、MCP 和 Hook，
     所以 `prepare()` 会先把配置物化到隔离目录。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from . import base

#: ZCode 支持的上游 API 协议类型（见 packages/provider/src/config/provider-data-schema.ts）。
VALID_API_TYPES = (
    "anthropic-messages",
    "openai-chat-completions",
    "openai-responses",
    "google-generative-ai",
    "google-interactions",
)

#: 当本机拿不到 `zcode-builtin.json`（如独立 SEA 可执行文件或无安装环境的单测）时，
#: 对已知不支持 `medium` 等档位的模型族兜底，避免写出非法 reasoningLevel 被 CLI 静默丢弃。
_BUILTIN_REASONING_FALLBACKS = (
    (r".*deepseek-v4(?:[.-]1)?-(?:flash|pro).*", ("disabled", "low", "high", "max")),
)

# `--disallowed-tools` 在**注册层**整项移除（`docs/usage/04-tools.md`）。
# 无人值守任务必须摘掉这三个：没有交互客户端时它们只会失败，还会把回合拖进计划模式。
DISALLOWED_DEFAULT = "AskUserQuestion EnterPlanMode ExitPlanMode"


#: 桌面版自带的 CLI bundle 相对位置（实测 2026-12：ZCode Desktop 把 Agent CLI 打成
#: resources/glm/zcode.cjs，靠 node 跑；同目录 zcode.exe 是 246MB 的 Electron 桌面壳，
#: **不是** CLI —— 拿它当 CLI 跑 --prompt 会静默起一个 GUI）。
DESKTOP_CLI_REL = Path("resources") / "glm" / "zcode.cjs"
#: 桌面版自带的 builtin provider 配置。缺它时 CLI 直接以 1 退出并打印
#: 「无法定位 CLI ZCode Built-in Provider Config」（实测）。
DESKTOP_BUILTIN_REL = Path("resources") / "config" / "provider" / "zcode-builtin.json"
BUILTIN_ENV = "ZCODE_BUILTIN_PROVIDER_CONFIG_FILE"


def _find_node() -> Optional[str]:
    for name in ("node.exe", "node"):
        hit = shutil.which(name)
        if hit:
            return hit
    try:
        cand = Path(r"C:\Program Files\nodejs\node.exe")
        if cand.exists():
            return str(cand)
    except OSError:
        pass
    return None


def _which_zcode():
    """找 zcode 启动器。返回 (kind, path)：kind 是 exe（真 CLI）或 cjs（Node bundle）。

    顺序：覆盖键 -> PATH -> 桌面版 resources/glm/zcode.cjs。
    桌面壳 zcode.exe 只有在其旁边没有 resources/ 目录时才认（那是独立 CLI 安装形态）。
    """
    for key in ("WEBDRIVER_ZCODE", "ZCODE_BIN"):
        raw = (os.environ.get(key) or "").strip().strip(chr(34))
        if not raw:
            continue
        cand = Path(raw)
        if cand.suffix.lower() == ".cjs":
            if cand.is_file() and _find_node():
                return ("cjs", str(cand))
            continue
        if cand.is_file():
            return ("exe", str(cand))
    for name in ("zcode.cmd", "zcode"):
        hit = shutil.which(name)
        if hit:
            return ("exe", hit)
    local = os.environ.get("LOCALAPPDATA") or ""
    appdata = os.environ.get("APPDATA") or ""
    roots = []
    if local:
        roots.append(Path(local) / "Programs" / "ZCode")
    if appdata:
        roots.append(Path(appdata) / "npm")
    for root in roots:
        try:
            cjs = root / DESKTOP_CLI_REL
            if cjs.is_file() and _find_node():
                return ("cjs", str(cjs))
            exe = root / "zcode.exe"
            if exe.is_file() and not (root / "resources").is_dir():
                return ("exe", str(exe))
            cmd = root / "zcode.cmd"
            if cmd.is_file():
                return ("exe", str(cmd))
        except OSError:
            continue
    return (None, None)


def _as_subagent(payload):
    """从 session.updated 的载荷里认「这是子 agent 事件」。不是就返回 None。

    为什么靠特征而不是类型：ZCode 的 session-mapper 把 subagent_spawned /
    subagent_message / subagent_stopped 全落成 catch-all 的 session.updated
    （`session-mapper.ts:1556-1557` 的 default 分支），线上**没有** subagent 前缀的 type。
    载荷字段是 Record<string, unknown>（core/src/subagent/runner.ts），按「出现即认定」最稳。

    这层判别是多 agent 编排的铺垫：上层只关心「派了谁、什么时候回来」，
    不关心内核原始事件名（见 lib/web/kernel/README.md 的 kind 对照表）。
    """
    if not isinstance(payload, dict):
        return None
    agent_id = payload.get("agentId") or payload.get("subagentId")
    agent_type = payload.get("agentType") or payload.get("subagentType")
    if not (agent_id or agent_type):
        return None
    return {
        "agent_id": str(agent_id) if agent_id else "",
        "agent_type": str(agent_type) if agent_type else "",
        "description": str(payload.get("description") or payload.get("name") or "")[:120],
        "status": str(payload.get("status") or payload.get("outcome") or ""),
    }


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
                    # 只留真字段：`.example` 里那些下划线开头的是给人看的说明，
                    #   混进来会污染 /api/kernel 的输出，也可能被误当成阶段键用。
                    data = {k: v for k, v in data.items() if not str(k).startswith("_")}
                    nested = data.get("reasoningByStage")
                    if isinstance(nested, dict):
                        data["reasoningByStage"] = {k: v for k, v in nested.items()
                                                    if not str(k).startswith("_")}
                    data["_source"] = str(p)
                    return data
            except Exception:
                continue
    return {}


def _provider_configuration(path: Path, provider_id=None, model_id=None) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        conf = data.get("config") if isinstance(data, dict) else None
        if not isinstance(conf, dict):
            return {}
        selection = conf.get("defaultModelSelection") or {}
        selected_provider_id = str(provider_id or selection.get("providerId") or "")
        selected_model_id = str(model_id or (
            selection.get("modelId") if selected_provider_id == str(selection.get("providerId") or "")
            else "") or "")
        rules = (conf.get("providerConfigRules") or {}).get("providerRules") or []
        rule = next((item for item in rules
                     if str(item.get("providerId")) == selected_provider_id), None)
        if not isinstance(rule, dict):
            return {}
        if not selected_model_id:
            ids = (rule.get("config") or {}).get("personalModelIds") or []
            selected_model_id = str(ids[0]) if ids else ""
        if not selected_model_id:
            return {}
        api = (rule.get("config") or {}).get("api") or {}
        access = (rule.get("config") or {}).get("access") or {}
        model_config = conf.get("modelConfigRules") or {}
        model_rule = next((item for bucket in ("manualProviderModelRules", "providerModelRules")
                           for item in (model_config.get(bucket) or [])
                           if str(item.get("providerId")) == selected_provider_id
                           and str(item.get("modelId")) == selected_model_id), None)
        model_properties = ((model_rule or {}).get("config") or {}).get("properties") or {}
        options = selection.get("options") if isinstance(selection.get("options"), dict) else {}
        return {
            "provider_id": selected_provider_id,
            "provider_name": str(rule.get("providerName") or ""),
            "api_type": str(api.get("type") or ""),
            "model_id": selected_model_id,
            "base_url": str(api.get("baseUrl") or "").strip(),
            "has_api_key": bool(str(access.get("apiKey") or "").strip()),
            "context_window": model_properties.get("contextWindow"),
            "reasoning_level": str(options.get("reasoningLevel") or ""),
        }
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def _provider_configuration_for_profile(path: Path, profile: dict) -> dict:
    provider = profile.get("provider") if isinstance(profile.get("provider"), dict) else {}
    provider_id = str(provider.get("providerId") or "").strip()
    model_id = str(profile.get("modelId") or "").strip()
    if provider_id:
        return _provider_configuration(path, provider_id=provider_id, model_id=model_id)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        conf = data.get("config") if isinstance(data, dict) else None
        rules = ((conf or {}).get("providerConfigRules") or {}).get("providerRules") or []
        rule = next((item for item in rules
                     if (item.get("config") or {}).get("access", {}).get("apiKey")
                     and (item.get("config") or {}).get("personalModelIds")
                     and "bigmodel" not in str(item.get("providerId"))
                     and not str(item.get("providerId")).startswith("account:")), None)
        if not isinstance(rule, dict):
            return {}
        return _provider_configuration(
            path, provider_id=str(rule.get("providerId") or ""), model_id=model_id)
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def _provider_base_url(path: Path) -> str:
    return str(_provider_configuration(path).get("base_url") or "")


def _personal_provider_config_path(environ=None) -> Path:
    env = os.environ if environ is None else environ
    configured = str(env.get("ZCODE_PERSONAL_PROVIDER_CONFIG_FILE") or "").strip()
    if configured:
        return Path(configured)
    home = Path(env.get("USERPROFILE") or Path.home())
    return home / ".zcode" / "v2" / "provider_config.json"


def _normalize_base_url(value: str) -> str:
    return str(value or "").strip().rstrip("/")


def _url_host(value: str) -> str:
    try:
        return (urlparse(str(value or "").strip()).hostname or "").strip().lower()
    except ValueError:
        return ""


def _normalize_base_url_for_rule_match(value: str) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    try:
        parsed = urlparse(raw)
        if not parsed.scheme or not parsed.netloc:
            return raw.rstrip("/")
        path = (parsed.path or "").rstrip("/")
        return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{path}"
    except ValueError:
        return raw.rstrip("/")


def _matches_rule_pattern(pattern: str, value: str, *, ignore_case: bool = False) -> bool:
    if not pattern:
        return False
    try:
        flags = re.IGNORECASE if ignore_case else 0
        return bool(re.match(f"^(?:{pattern})$", value, flags))
    except re.error:
        return False


def _extract_reasoning_values(rule) -> list[str]:
    if isinstance(rule, (list, tuple)):
        return [str(v).strip() for v in rule if str(v).strip()]
    if not isinstance(rule, dict):
        return []
    cfg = rule.get("config") or {}
    if not isinstance(cfg, dict):
        return []
    spec = (cfg.get("optionSpecs") or {}).get("reasoningLevel") or {}
    if not isinstance(spec, dict):
        return []
    return [str(v).strip() for v in (spec.get("values") or []) if str(v).strip()]


def _find_personal_model_rule(conf: dict, provider_id: str, model_id: str) -> Optional[dict]:
    mc = conf.get("modelConfigRules") if isinstance(conf, dict) else None
    if not isinstance(mc, dict):
        return None
    for bucket in ("manualProviderModelRules", "providerModelRules"):
        for item in (mc.get(bucket) or []):
            if (isinstance(item, dict)
                    and str(item.get("providerId")) == provider_id
                    and str(item.get("modelId")) == model_id):
                return item
    return None


def _load_builtin_reasoning_values(
    builtin_path: Optional[Path], *, model_id: str, api_type: str = "", base_url: str = "",
) -> list[str]:
    """按 ZCode `zcode-builtin.json` 的分层规则求该模型合法的 `reasoningLevel.values`。

    真机/源码依据（`packages/provider/src/config/model-config.ts`）：
      · `modelRules` 按 `modelMatch`（忽略大小写）叠加；
      · `modelApiRules` 按 `modelMatch` + `apiTypeMatch` 叠加；
      · `providerSiteRules` 按 `modelMatch` + `baseUrlMatch`（+ 可选 `apiTypeMatch`）叠加。
    未命中任何特定模型时 `modelMatch: ".*"` 声明的是 `["disabled", "enabled"]`，
    `deepseek-v4.1-flash` 声明的是 `["disabled", "low", "high", "max"]` —— 两者都没有 `"medium"`。
    """
    values: list[str] = []
    if builtin_path and builtin_path.is_file():
        try:
            data = json.loads(builtin_path.read_text(encoding="utf-8"))
            mc = ((data.get("config") or {}).get("modelConfigRules") or {}) if isinstance(data, dict) else {}
        except (OSError, ValueError, AttributeError, TypeError):
            mc = {}
        if isinstance(mc, dict):
            norm_url = _normalize_base_url_for_rule_match(base_url)
            for rule in (mc.get("modelRules") or []):
                if isinstance(rule, dict) and _matches_rule_pattern(
                        str(rule.get("modelMatch") or ""), model_id, ignore_case=True):
                    found = _extract_reasoning_values(rule)
                    if found:
                        values = found
            for rule in (mc.get("modelApiRules") or []):
                if not isinstance(rule, dict):
                    continue
                if not _matches_rule_pattern(str(rule.get("modelMatch") or ""), model_id, ignore_case=True):
                    continue
                if api_type and not _matches_rule_pattern(str(rule.get("apiTypeMatch") or ""), api_type):
                    continue
                if not api_type and rule.get("apiTypeMatch"):
                    continue
                found = _extract_reasoning_values(rule)
                if found:
                    values = found
            for rule in (mc.get("providerSiteRules") or []):
                if not isinstance(rule, dict):
                    continue
                if not _matches_rule_pattern(str(rule.get("modelMatch") or ""), model_id, ignore_case=True):
                    continue
                if not norm_url or not _matches_rule_pattern(str(rule.get("baseUrlMatch") or ""), norm_url):
                    continue
                api_pat = str(rule.get("apiTypeMatch") or "")
                if api_pat and (not api_type or not _matches_rule_pattern(api_pat, api_type)):
                    continue
                found = _extract_reasoning_values(rule)
                if found:
                    values = found
            if values:
                return values
    for pattern, fallback in _BUILTIN_REASONING_FALLBACKS:
        if _matches_rule_pattern(pattern, model_id, ignore_case=True):
            return list(fallback)
    return []


def _is_example_value(value: str) -> bool:
    value = str(value or "").strip().lower()
    return (not value or "placeholder" in value or value.startswith("example-")
            or "example.com" in value or "example.net" in value or "example.org" in value
            or value.endswith(".example") or value.endswith(".invalid"))


def _profile_has_usable_provider(profile: dict) -> bool:
    provider = profile.get("provider") if isinstance(profile.get("provider"), dict) else {}
    model_id = str(profile.get("modelId") or "").strip()
    base_url = str(provider.get("baseUrl") or "").strip()
    if _is_example_value(model_id) or _is_example_value(base_url):
        return False
    try:
        return bool(urlparse(base_url).hostname)
    except ValueError:
        return False


def _profile_allows_provider_override(profile: dict) -> bool:
    source = Path(str(profile.get("_source") or "")).name
    return source == "model_profile.json" or bool(profile.get("_explicit_provider_override"))


def _profile_requires_provider_match(profile: dict) -> bool:
    return bool(profile.get("_explicit_provider_override"))


class ZCodeKernel(base.Kernel):
    name = "zcode"
    display = "ZCode CLI"
    waits_for_background = True           # 进程自己等到后台任务结束才退出（不设超时）

    def __init__(self):
        self._session_id = ""
        self._usage = None
        self._context_window = None
        self._launcher = None          # ["node", "…/zcode.cjs"] 或 ["…/zcode.exe"]

    @staticmethod
    def _profile_for_spec(spec: base.CallSpec) -> dict:
        if isinstance(spec.model_profile_override, dict):
            return spec.model_profile_override
        return load_model_profile(spec.root)

    # ── 可执行文件 ──
    def _resolve_launcher(self):
        if self._launcher is not None:
            return self._launcher
        kind, path = _which_zcode()
        if not path:
            self._launcher = []
        elif kind == "cjs":
            node = _find_node()
            self._launcher = [node, path] if node else []
        else:
            self._launcher = [path]
        return self._launcher

    def find_executable(self) -> Optional[str]:
        launcher = self._resolve_launcher()
        # 返回真正会被执行的那个（cjs 模式下是 node），available() 据此判可用。
        return launcher[0] if launcher else None

    @staticmethod
    def configured_api_base_url(root: Path) -> str:
        """Resolve the endpoint selected by the same profile/config fallback used by prepare()."""
        profile = load_model_profile(root)
        provider = profile.get("provider") if isinstance(profile.get("provider"), dict) else {}
        env_key = str(provider.get("apiKeyEnv") or "").strip()
        has_key = bool((os.environ.get(env_key) or "").strip()) if env_key else False
        personal_path = _personal_provider_config_path()
        personal_for_profile = _provider_configuration_for_profile(personal_path, profile)
        is_live_profile = (Path(str(profile.get("_source") or "")).name == "model_profile.json"
                           and _profile_has_usable_provider(profile))
        if (profile.get("isolate", True) and is_live_profile
                and (has_key or personal_for_profile.get("has_api_key"))):
            configured = str(provider.get("baseUrl") or "").strip()
            if configured:
                return configured
        if profile.get("isolate", True) and is_live_profile:
            return ""

        return _provider_base_url(personal_path)

    @staticmethod
    def configuration_status(root: Path, environ=None) -> dict:
        env = os.environ if environ is None else environ
        profile = load_model_profile(root)
        provider = profile.get("provider") if isinstance(profile.get("provider"), dict) else {}
        env_key = str(provider.get("apiKeyEnv") or "").strip()
        api_key_present = bool((env.get(env_key) or "").strip()) if env_key else False
        source = Path(str(profile.get("_source") or "")).name
        model_id = str(profile.get("modelId") or "").strip()
        base_url = str(provider.get("baseUrl") or "").strip()
        has_live_profile = source == "model_profile.json"

        personal_path = _personal_provider_config_path(env)
        personal = _provider_configuration(personal_path)
        personal_for_profile = _provider_configuration_for_profile(personal_path, profile)
        profile_usable = _profile_has_usable_provider(profile)
        profile_uses_personal = has_live_profile and profile_usable and profile.get("isolate", True)
        effective_personal = personal_for_profile if profile_uses_personal else personal
        profile_ready = (has_live_profile and profile_usable
                         and profile.get("isolate", True)
                         and bool(model_id) and bool(base_url)
                         and (api_key_present or personal_for_profile.get("has_api_key")))
        personal_ready = bool(effective_personal.get("model_id") and effective_personal.get("base_url")
                              and effective_personal.get("has_api_key"))
        configured = profile_ready or personal_ready
        if profile_ready:
            config_source = "model_profile"
        elif personal_ready:
            config_source = "user_provider"
        else:
            config_source = "incomplete"

        missing = []
        if not configured:
            if has_live_profile and not model_id:
                missing.append("model_profile.json 的 modelId")
            if has_live_profile and not base_url:
                missing.append("model_profile.json 的 provider.baseUrl")
            if has_live_profile and not _profile_has_usable_provider(profile):
                missing.append("model_profile.json 中真实的模型名与 provider.baseUrl（不能使用示例占位值）")
            if has_live_profile and profile_usable and profile.get("isolate", True) and not api_key_present:
                missing.append(f"环境变量 {env_key or 'provider.apiKeyEnv'} 或匹配 providerId 的本机 ZCode provider 配置")
                if personal.get("has_api_key") and not personal_for_profile.get("has_api_key"):
                    missing.append("model_profile.json 的 providerId 与本机 ZCode provider 不匹配")
            if not has_live_profile:
                if profile and not _profile_has_usable_provider(profile):
                    missing.append("model_profile.json.example 含示例占位值，需要保存真实模型档案或配置本机 ZCode provider")
                else:
                    missing.append("真实 model_profile.json 与凭据，或可复用的本机 ZCode provider 配置")

        return {
            "configured": configured,
            "source": config_source,
            "profile_source": source or None,
            "api_key_env": env_key or None,
            "api_key_present": api_key_present or bool(
                effective_personal.get("has_api_key")),
            "credential_source": "model_profile" if api_key_present and profile_ready
            else "user_provider" if effective_personal.get("has_api_key") else None,
            "has_user_provider": personal_ready,
            "provider_id": str(provider.get("providerId") or "") if profile_ready
            else str(effective_personal.get("provider_id") or ""),
            "provider_name": str(provider.get("providerName") or "") if profile_ready
            else str(effective_personal.get("provider_name") or ""),
            "api_type": str(provider.get("apiType") or "") if profile_ready
            else str(effective_personal.get("api_type") or ""),
            "context_window": profile.get("contextWindow") if profile_ready
            else effective_personal.get("context_window"),
            "reasoning_level": profile.get("reasoningLevel") if profile_ready
            else str(effective_personal.get("reasoning_level") or ""),
            "model": model_id if profile_ready else str(effective_personal.get("model_id") or ""),
            "base_url": base_url if profile_ready else str(effective_personal.get("base_url") or ""),
            "missing": missing,
        }

    def api_base_url(self, spec: base.CallSpec) -> str:
        """Read the prepared isolated provider when available, otherwise the active user config."""
        if self._profile_for_spec(spec).get("isolate", True):
            path = self._home_dir(spec) / ".zcode" / "v2" / "provider_config.json"
            configured = _provider_base_url(path)
            if configured:
                return configured
        profile = self._profile_for_spec(spec)
        provider = profile.get("provider") if isinstance(profile.get("provider"), dict) else {}
        env_key = str(provider.get("apiKeyEnv") or "").strip()
        has_key = bool((os.environ.get(env_key) or "").strip()) if env_key else False
        personal = _provider_configuration_for_profile(_personal_provider_config_path(), profile)
        if (Path(str(profile.get("_source") or "")).name == "model_profile.json"
                and _profile_has_usable_provider(profile)
                and (has_key or personal.get("has_api_key"))):
            return str(provider.get("baseUrl") or "").strip()
        return self.configured_api_base_url(spec.root)

    # ── 配置物化 ──
    def prepare(self, spec: base.CallSpec, *, api_key_override: str = "") -> None:
        """把模型/运行配置写进**本阶段独立的**数据目录。

        为什么必须隔离：ZCode 的个人配置在 `~/.zcode/v2/provider_config.json`、运行配置在
        `~/.zcode/cli/config.json`（`docs/usage/03-config.md`）。不隔离就会改到用户全局配置，
        而「按阶段配模型 / 上下文窗口」正是本项目的核心诉求（成本清单 P0-2）。

        隔离靠三件一起设（同文档）：`HOME`、`USERPROFILE`、`ZCODE_DATA_BASE_DIR`。
        只设 `ZCODE_STORAGE_DIR` 不够（它只控制部分存储路径）。
        """
        profile = self._profile_for_spec(spec)
        self._usage = None
        self._session_id = spec.session_id or ""
        if not profile or not profile.get("isolate", True):
            return None
        provider = profile.get("provider") or {}
        api_key = str(api_key_override or "").strip()
        env_key = (provider.get("apiKeyEnv") or "").strip()
        if not api_key and env_key:
            api_key = (os.environ.get(env_key) or "").strip()
        if not api_key or not _profile_has_usable_provider(profile):
            # model_profile 里没给密钥 ⇒ **借用用户自己的 provider 配置**：
            #   把真实那份 provider_config.json 原样复制进隔离目录，既保住凭据、又保住隔离。
            #   为什么必须隔离：不隔离会继承用户级的 skills / plugins / memory ——
            #   实测（runtime/kernel_probe.py）本机发现 **110** 个用户技能，
            #   而本项目硬纪律是「阶段只读仓库 skills/<name>/SKILL.md」。
            #   复制的是同一台机器上用户自己的文件，不打印、不外传；目录在 runtime/ 下（gitignore）。
            user_pc = _personal_provider_config_path()
            if not user_pc.is_file():
                if _profile_requires_provider_match(profile) and _profile_has_usable_provider(profile):
                    raise RuntimeError("模型档案没有密钥，且找不到可复用的本机 ZCode provider")
                return None
            home = self._home_dir(spec)
            if _profile_allows_provider_override(profile) and _profile_has_usable_provider(profile):
                if self._reuse_user_provider_config(spec, home, profile, provider, api_key):
                    self._write_cli_config(home, spec)
                    return None
                if _profile_requires_provider_match(profile):
                    raise RuntimeError("模型档案指定的 providerId 不存在于本机 ZCode provider 配置")
            try:
                data = json.loads(user_pc.read_text(encoding="utf-8"))
            except Exception:
                return None
            self._write_json(home / ".zcode" / "v2" / "provider_config.json", data)
            self._write_cli_config(home, spec)
            return None
        home = self._home_dir(spec)
        (home / ".zcode" / "v2").mkdir(parents=True, exist_ok=True)
        (home / ".zcode" / "cli").mkdir(parents=True, exist_ok=True)
        # 有密钥时也**优先复制用户的 provider 配置**，只覆盖「选择 + 上下文窗口」。
        #   为什么不从零合成：真机验过（2026-12-10）—— 合成的配置里没有该模型的
        #   optionSpecs / inputFormat，CLI 于是判「模型不在 registry」⇒ 静默退回内置
        #   provider；而复用用户那份（含完整模型规则）时，同一个模型 exit 0、真出回合。
        #   隔离的语义没变：两个 env 仍指向隔离目录，用户全局文件一个字节不动。
        reused = self._reuse_user_provider_config(spec, home, profile, provider, api_key)
        if reused:
            self._write_cli_config(home, spec)
            return None

        model_id = str(profile.get("modelId") or spec.model or "").strip()
        provider_id = str(provider.get("providerId") or "fma").strip()
        base_url = _normalize_base_url(provider.get("baseUrl") or "")
        if not model_id or not base_url:
            # 缺 modelId 或 baseUrl 时**不要**隔离：写出来的 provider 配置里模型选不到，
            #   真机症状就是 CLI 直接报 "Select a model before sending a message"（实测）。
            #   这种情况下宁可退回用户自己的登录态，也不要造一份半截配置。
            return None
        api_type = str(provider.get("apiType") or "anthropic-messages").strip() or "anthropic-messages"
        ctx = profile.get("contextWindow")
        # 推理档：先看按阶段的覆盖表，再看全局值，再看 spec.effort，最后按模型声明归一化。
        by_stage = profile.get("reasoningByStage") or {}
        wanted = str(by_stage.get(spec.sid)
                     or profile.get("reasoningLevel")
                     or spec.effort or "").strip()
        level = self._resolve_reasoning_level(
            model_id=model_id, api_type=api_type, base_url=base_url, wanted=wanted)
        # ⚠️ `options` **不能是空对象**（省略或 `{}` 会被 ZCode 静默丢弃），
        #   且 reasoningLevel 必须落在模型合法值集合内（如 deepseek-v4.1-flash 仅支持
        #   disabled/low/high/max，未知自定义模型仅支持 disabled/enabled —— 两者都没有 medium）。
        options = {"reasoningLevel": level}
        # ⚠️ 上下文窗口必须写入稀疏覆盖桶 `providerModelRules`（`modelConfigDataSchema`，所有字段可选）。
        #   `manualProviderModelRules` 使用的是全字段必填且 `.strict()` 的 `manualModelConfigSchema`
        #   （packages/provider/src/config/manual-model-config.ts），写入残缺对象会导致
        #   `decodeProviderConfigFile()` Zod 校验失败，整份隔离 provider_config.json 被清空丢弃！
        provider_model_rules = []
        if model_id and isinstance(ctx, (int, float)) and ctx > 0:
            provider_model_rules.append({
                "providerId": provider_id,
                "modelId": model_id,
                "config": {
                    "properties": {"contextWindow": int(ctx)},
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
                                "type": api_type,
                                "baseUrl": base_url,
                            },
                            "personalModelIds": [model_id] if model_id else [],
                        },
                    }],
                },
                "modelConfigRules": {
                    "providerModelRules": provider_model_rules,
                    "manualProviderModelRules": [],
                },
                "defaultModelSelection": {
                    "providerId": provider_id,
                    "modelId": model_id,
                    "options": options,
                },
            },
        }
        self._write_json(home / ".zcode" / "v2" / "provider_config.json", provider_config)

        self._write_cli_config(home, spec)

    def _write_cli_config(self, home: Path, spec: base.CallSpec) -> None:
        """写隔离目录里的运行配置（两个分支共用：自造 provider / 借用用户 provider）。"""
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
        # 权限：注册层已经用 --disallowed-tools 摘过一次，这里再兜一层（配置文件口径）。
        cli_config["permission"] = {
            "disallowedTools": [x for x in DISALLOWED_DEFAULT.split() if x],
        }
        hooks = self._hook_config(spec)
        if hooks:
            cli_config["hooks"] = hooks
        # 工具并发上限（成本清单 P0-6：面板一次 spawn N 个子 agent 会把成本乘以 N）。
        #   为什么不改 SKILL 里的「并行 spawn N 个」：那是作者的评审纪律（多视角独立），
        #   动它等于改判据；而 ZCode 自己有 toolConcurrency.maxConcurrency，
        #   在**执行层**给个上限更稳，也不影响「几个视角」这件事。
        conc = (os.environ.get("FMA_TOOL_CONCURRENCY") or "").strip()
        if conc.isdigit() and int(conc) > 0:
            cli_config["toolConcurrency"] = {"maxConcurrency": int(conc)}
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

    def _hook_config(self, spec: base.CallSpec) -> dict:
        """把 fma_hook.py 挂成 ZCode 的事件钩子。

        为什么写在「用户级」配置（隔离 HOME 的 cli/config.json）而不是项目级：
        项目级 Hook 必须过工作区信任（review + grant），而 -p 无人值守没有交互客户端
        ⇒ 信任没建立时 Hook 静默不执行。源码依据：
        core/src/hooks/configured-runner.ts:75-113 —— 只有 workspace（项目）快照出来的
        registration 带 admission（信任闸门），用户配置里的 hook 不带。
        无人值守场景下这是唯一能保证「Hook 一定会跑」的放法。

        ZCode 支持 PreToolUse / PostToolUse / Stop 事件（docs/usage/09-hooks.md），
        但不提供 SubagentStop 事件（事件集只有 7 个，见 adapters/src/config/schema.ts:282-293）。
        子 agent 结束的观测因此退化：改用 subagent_spawned / subagent_message 事件流，
        不再有「子 agent 结束就补一条上下文」这个能力。这是真退化，写在这里免得以后
        有人以为 Hook 迁移是 1:1 的。

        用 type=process + 绝对解释器路径，不用 type=command：后者走 shell，Windows 上
        要处理 .cmd / 引号 / 空格，且 PATH 里的 python 不一定是本项目 venv。
        """
        hook_script = spec.root / "runtime" / "hooks" / "fma_hook.py"
        if not hook_script.is_file():
            return {}
        interp = sys.executable or "python"
        def entry():
            return {"type": "process", "command": interp, "args": [str(hook_script)],
                    "timeoutMs": 10000}
        return {
            "enabled": True,
            "timeoutMs": 10000,
            "events": {
                "PreToolUse": [{"matcher": "Write|Edit|MultiEdit|PowerShell|Bash",
                                "hooks": [entry()]}],
                "PostToolUse": [{"matcher": "Write|Edit|MultiEdit", "hooks": [entry()]}],
                "Stop": [{"hooks": [entry()]}],
            },
        }

    @staticmethod
    def _hook_config_static(spec: base.CallSpec) -> dict:
        return ZCodeKernel()._hook_config(spec)

    @staticmethod
    def _read_mcp(path) -> dict:
        """把 `{"mcpServers": {...}}` 配置转成 ZCode 形态 `{"name": {type,...}}`。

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

    def _reuse_user_provider_config(self, spec, home, profile, provider, api_key):
        """复制用户自己的 provider 配置并应用档案中的选项。成功返回 True。

        真机依据（2026-12-10，v0.18.3）：
          · 合成一份最小 provider 配置 ⇒ CLI 报 "Select a model before sending a message"；
          · 复制用户那份 + 只改 defaultModelSelection（**options 非空**）⇒ exit 0、
            turn_end + result 齐全，usage 里 inputTokens=29956 真实存在。
        所以正确做法是「复用它已有的 provider/模型规则」，而不是替它重新发明。
        档案显式提供的端点/API 类型/名称覆盖在副本上，用户原文件保持不变。
        """
        user_pc = _personal_provider_config_path()
        if not user_pc.is_file():
            return False
        try:
            data = json.loads(user_pc.read_text(encoding="utf-8"))
        except Exception:
            return False
        conf = data.get("config")
        if not isinstance(conf, dict):
            return False
        rules = ((conf.get("providerConfigRules") or {}).get("providerRules") or [])
        provider_id = str(provider.get("providerId") or "").strip()
        model_id = str(profile.get("modelId") or spec.model or "").strip()
        if provider_id:
            known = [r for r in rules if str(r.get("providerId")) == provider_id]
        else:
            # 没指定 providerId ⇒ 退一步用配置里第一个「有 key 且列了模型」的普通 provider。
            known = [r for r in rules
                     if (r.get("config") or {}).get("access", {}).get("apiKey")
                     and (r.get("config") or {}).get("personalModelIds")
                     and "bigmodel" not in str(r.get("providerId"))
                     and not str(r.get("providerId")).startswith("account:")]
        if not known:
            return False
        rule = known[0]
        provider_id = str(rule.get("providerId"))
        if not model_id:
            ids = (rule.get("config") or {}).get("personalModelIds") or []
            model_id = str(ids[0]) if ids else ""
        if not model_id:
            return False
        # 保留用户规则中的 model options、input format 等 registry 元数据，同时使
        # model_profile.json 里明确配置的 provider 字段在隔离副本中生效。
        # `.example` 是未配置模板，里面的 example.com 不能覆盖本机已有的真实端点。
        provider_config = rule.setdefault("config", {})
        api_config = provider_config.setdefault("api", {})
        original_host = _url_host(api_config.get("baseUrl") or "")
        switched_host = False
        if _profile_allows_provider_override(profile):
            provider_name = str(provider.get("providerName") or "").strip()
            if provider_name:
                rule["providerName"] = provider_name
            api_type = str(provider.get("apiType") or "").strip()
            base_url = _normalize_base_url(provider.get("baseUrl") or "")
            if api_type:
                api_config["type"] = api_type
            if base_url:
                new_host = _url_host(base_url)
                switched_host = bool(original_host and new_host and new_host != original_host)
                api_config["baseUrl"] = base_url
            # 切换了不同模型时，必须把新 model_id 登记进 personalModelIds；
            # 否则 ZCode ProviderRegistry 查不到该模型，直接报 model-not-found。
            personal_ids = list(provider_config.get("personalModelIds") or [])
            builtin_ids = list(provider_config.get("builtinModelIds") or [])
            if model_id not in personal_ids and model_id not in builtin_ids:
                personal_ids.append(model_id)
                provider_config["personalModelIds"] = personal_ids
            # 换到了不同域名的中转站时，清除旧厂商模板绑定，避免旧 templateModelRules 错配。
            if switched_host:
                rule.pop("templateId", None)
                provider_config["group"] = "standard-personal"
        if api_key:
            # 环境里给了密钥就以它为准（隔离配置里不沿用文件里的旧 key）。
            access = provider_config.setdefault("access", {})
            if switched_host or not access.get("type"):
                access["type"] = "api-key"
            access["apiKey"] = api_key
        # 选择必须带**非空 options**，且档位必须按「该模型的模型规则 + builtin 规则」归一化
        # （旧代码传的是 providerRule，它永远没有 optionSpecs）。
        by_stage = profile.get("reasoningByStage") or {}
        wanted = str(by_stage.get(spec.sid) or profile.get("reasoningLevel")
                     or spec.effort or "").strip()
        model_rule = _find_personal_model_rule(conf, provider_id, model_id)
        level = self._resolve_reasoning_level(
            model_id=model_id,
            api_type=str(api_config.get("type") or ""),
            base_url=str(api_config.get("baseUrl") or ""),
            wanted=wanted,
            personal_model_rule=model_rule,
        )
        conf["defaultModelSelection"] = {"providerId": provider_id, "modelId": model_id,
                                        "options": {"reasoningLevel": level}}
        # 上下文窗口：先看现有手动桶 / 智能桶（互斥，绝不双写）；都没有时写进稀疏桶 providerModelRules。
        ctx = profile.get("contextWindow")
        if isinstance(ctx, (int, float)) and ctx > 0 or (
                "contextWindow" in profile and ctx is None):
            # ⚠️ 同一个 provider/model **不能同时**出现在智能桶与手动桶（rule-data-schema.ts）；
            #   且 `manualProviderModelRules` 要求全部能力字段必填，不能往里追加残缺对象。
            mc = conf.setdefault("modelConfigRules", {})
            buckets = (("manualProviderModelRules", mc.get("manualProviderModelRules") or []),
                       ("providerModelRules", mc.get("providerModelRules") or []))
            patched = False
            for key, rows in buckets:
                hit = next((m for m in rows
                            if str(m.get("providerId")) == provider_id
                            and str(m.get("modelId")) == model_id), None)
                if hit is not None:
                    properties = hit.setdefault("config", {}).setdefault("properties", {})
                    if isinstance(ctx, (int, float)) and ctx > 0:
                        properties["contextWindow"] = int(ctx)
                    elif key == "providerModelRules":
                        # manualProviderModelRules 的 properties.contextWindow 是必填正整数，不能删空。
                        properties.pop("contextWindow", None)
                    patched = True
                    break
            if not patched and isinstance(ctx, (int, float)) and ctx > 0:
                smart = mc.get("providerModelRules") or []
                smart.append({"providerId": provider_id, "modelId": model_id,
                              "config": {"properties": {"contextWindow": int(ctx)}}})
                mc["providerModelRules"] = smart
        self._write_json(home / ".zcode" / "v2" / "provider_config.json", data)
        return True

    def _resolve_builtin_provider_config_path(self) -> Optional[Path]:
        """定位 ZCode 的 `zcode-builtin.json`（兼容环境变量、桌面版与单独提取的 CLI 布局）。"""
        configured = (os.environ.get(BUILTIN_ENV) or "").strip()
        if configured:
            cand = Path(configured)
            if cand.is_file():
                return cand
        candidates = []
        for item in self._resolve_launcher():
            p = Path(item)
            low = str(item).lower()
            if low.endswith(".cjs") or "zcode" in p.name.lower():
                if len(p.parents) >= 3:
                    candidates.append(p.parents[2] / DESKTOP_BUILTIN_REL)
                if len(p.parents) >= 2:
                    candidates.append(p.parents[1] / "config" / "provider" / "zcode-builtin.json")
                candidates.append(p.parent / "config" / "provider" / "zcode-builtin.json")
                candidates.append(p.parent / "provider" / "zcode-builtin.json")
        for cand in candidates:
            try:
                if cand.is_file():
                    return cand
            except OSError:
                continue
        return None

    def _resolve_reasoning_level(
        self, *, model_id: str, api_type: str = "", base_url: str = "",
        wanted: str = "", personal_model_rule: Optional[dict] = None,
    ) -> str:
        personal_values = _extract_reasoning_values(personal_model_rule)
        if personal_values:
            return self._pick_reasoning_level(personal_values, wanted)
        builtin_values = _load_builtin_reasoning_values(
            self._resolve_builtin_provider_config_path(),
            model_id=model_id, api_type=api_type, base_url=base_url,
        )
        if builtin_values:
            return self._pick_reasoning_level(builtin_values, wanted)
        return self._pick_reasoning_level(personal_model_rule or {}, wanted)

    @staticmethod
    def _pick_reasoning_level(rule, wanted):
        """把「想要的档位」调成**这个模型真支持**的档位。

        为什么必须调：档位不被支持时，CLI 不是报「档位不支持」，而是把整个选择**丢掉**，
        然后按 registry 顺序去打内置 provider —— 表现成「模型选不到 / 套餐到期」，
        完全看不出根因。
          · deepseek-v4.1-flash 只声明 ["disabled","low","high","max"]（没有 medium）；
          · 未知自定义模型命中兜底 `.*` 只声明 ["disabled","enabled"]（既无 medium 也无 max）；
          · qwen4-max 只声明 ["high","xhigh","max"]。

        规则：有合法值集合时按意图就近匹配（避免把开启推理映射成 disabled）；
              完全无声明时用 wanted，wanted 为空则用 "max"。
        """
        values = _extract_reasoning_values(rule)
        wanted_norm = str(wanted or "").strip()
        if values:
            if wanted_norm and wanted_norm in values:
                return wanted_norm
            pref_map = {
                "": ("medium", "high", "enabled", "max", "low"),
                "medium": ("high", "enabled", "low", "max"),
                "high": ("high", "max", "enabled", "medium", "low"),
                "xhigh": ("xhigh", "max", "high", "enabled", "medium"),
                "max": ("max", "xhigh", "high", "enabled", "medium", "low"),
                "low": ("low", "medium", "enabled", "high", "max"),
                "disabled": ("disabled", "none", "low"),
                "none": ("disabled", "none", "low"),
                "off": ("disabled", "none", "low"),
            }
            for pref in pref_map.get(wanted_norm.lower(), ("high", "enabled", "medium", "max", "low")):
                if pref in values:
                    return pref
            non_disabled = [v for v in values if v.lower() not in ("disabled", "none", "off")]
            return non_disabled[0] if non_disabled else values[0]
        return wanted_norm or "max"

    # ── 环境变量 ──
    def env_overrides(self, spec: base.CallSpec) -> dict:
        profile = self._profile_for_spec(spec)
        env = {}
        if profile and profile.get("isolate", True):
            # 判据是「隔离目录里真的有一份 provider 配置」，不是「有没有密钥」：
            #   prepare() 有两条路（自造 / 借用用户那份），两条都会落同一个文件。
            #   用密钥判会漏掉借用那条（实测：skills 仍发现 110 个用户技能）。
            if (self._home_dir(spec) / ".zcode" / "v2" / "provider_config.json").is_file():
                home = self._home_dir(spec)
                home.mkdir(parents=True, exist_ok=True)
                env["HOME"] = str(home)
                env["USERPROFILE"] = str(home)
                env["ZCODE_DATA_BASE_DIR"] = str(home)
                # 个人 provider 配置也要**显式指过去**：ZCode 的 runtime-paths 规定
                #   ZCODE_BUILTIN_PROVIDER_CONFIG_FILE 与 ZCODE_PERSONAL_PROVIDER_CONFIG_FILE
                #   必须同时给，只给一个会 throw（provider-node/src/runtime-paths.ts:21-30）。
                #   实测症状：只给 builtin 时 CLI 报「Select a model before sending a message」
                #   —— 因为它退回了真实用户配置，而那份没有默认选择。
                personal = home / ".zcode" / "v2" / "provider_config.json"
                if personal.is_file():
                    env["ZCODE_PERSONAL_PROVIDER_CONFIG_FILE"] = str(personal)
        # 与 FMA_STAGE 配套：让 hook 侧脚本能按阶段归档（ZCode 的 hook stdin 也带 session 信息）。
        # builtin provider 配置：桌面版或提取的 .cjs CLI 旁边没有 provider/zcode-builtin.json 时
        # 必须显式指过去，否则 CLI 直接以 1 退出并打印「无法定位 CLI ZCode Built-in Provider Config」。
        if not (os.environ.get(BUILTIN_ENV) or "").strip():
            launcher = self._resolve_launcher()
            if any(str(item).lower().endswith(".cjs") for item in launcher):
                builtin_path = self._resolve_builtin_provider_config_path()
                if builtin_path is not None:
                    env[BUILTIN_ENV] = str(builtin_path)
        env["FMA_STAGE"] = spec.sid
        return env

    # ── argv ──
    def build_argv(self, spec: base.CallSpec) -> list:
        cmd = list(self._resolve_launcher()) or ["zcode"]
        cmd += ["--prompt", spec.prompt, "--cwd", str(spec.cwd)]
        # yolo 跳过普通提示，但 alwaysAsk 与 Hook 仍能拦，所以它不等于「无条件执行」。
        cmd += ["--mode", spec.mode]
        cmd += ["--output-format", "stream-json", "--no-color"]
        if spec.stream_detail:
            cmd += ["--verbose"]
        disallowed = (spec.disallowed_tools if spec.disallowed_tools is not None
                      else (os.environ.get("FMA_ZCODE_DISALLOWED") or DISALLOWED_DEFAULT)).strip()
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
            msg = str(err.get("message") or payload.get("turnPhase") or "turn.failed")[:200]
            data["failed"] = True
            data["failure_message"] = msg
            if payload.get("turnPhase"):
                data["turn_phase"] = str(payload["turnPhase"])[:100]
            if err.get("type"):
                data["failure_type"] = str(err["type"])[:100]
            return base.StreamNote(base.KIND_TURN_FAILED,
                                   log="  ✗ 回合失败: " + msg, data=data)

        if typ == "result":
            # 终止行（`packages/cli/src/prompt-command.ts:397-415`）。
            # `projection` 在**顶层**（prompt-command.ts:407-413），不在 payload 里。
            #   这里别写反：先看顶层，再看 payload（兼容旧构建把 projection 塞进 payload 的形态）。
            top_proj = obj.get("projection")
            proj = top_proj if isinstance(top_proj, dict) else (payload.get("projection") or {})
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
            # catch-all：未映射的内部事件都落这里（`session-mapper.ts:1556-1557`）。
            #   实测确认（2026-12，真 CLI）：hook 运行事件也是 session.updated。
            # 两类有用载荷依次判：
            #   1) 子 agent 事件（subagent_spawned / subagent_message / subagent_stopped）
            #      —— 它们没有独立 type，只能靠载荷特征认（core/src/subagent/runner.ts:2161-2186
            #      发的是 Record<string, unknown>，字段随入口变，所以按出现即认定）；
            #   2) model_complete：缓存命中率 + 上下文窗口 + 本步用量。
            sub = _as_subagent(payload)
            if sub is not None:
                return base.StreamNote(base.KIND_SUBAGENT, data=sub)
            if payload.get("cacheHit") or payload.get("contextWindow"):
                return base.StreamNote(base.KIND_USAGE, data={
                    "cache_hit": payload.get("cacheHit"),
                    "context_window": payload.get("contextWindow"),
                    "query_source": payload.get("querySource"),
                    "stop_reason": payload.get("stopReason"),
                })
            return None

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
