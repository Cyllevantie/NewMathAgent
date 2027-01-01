"""Pure ZCode CLI executor with isolated home materialization and stream-json parsing."""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import tempfile
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ProxyConfig
from core.runner.runtime_config import runtime_node, runtime_python
from core.runner.awake_clock import AwakeClock
from core.runner.profile_router import EngineMode, ResolvedUnitRoute, apply_proxy_env
from core.runner.rollout_activity import RolloutActivityTail
from core.runner.stream_parser import ParsedStreamEvent, parse_stream_event
from core.runner.task_registry import register_owned_process_group, terminate_pid_tree
from lib.utils.atomic_write import atomic_write_json, replace_with_retry
from lib.utils.safe_walk import windows_long_path

DEFAULT_TURN_TIMEOUT_S = 14_400.0
PROGRESS_INTERVAL_S = 60.0
# A stuck shell command (observed: `find /` ran 20+ minutes with only heartbeats) must not hold a
# unit open until DEFAULT_TURN_TIMEOUT_S. Legitimate observed Bash calls stay under 5 minutes,
# U4 paperdraw calls up to ~25 minutes (20m artist + repair/scoring), and model/judge waits up to ~40 minutes.
BASH_IDLE_TIMEOUT_S = 600.0
MCP_IDLE_TIMEOUT_S = 1_920.0
MODEL_IDLE_TIMEOUT_S = 2_400.0


def _idle_timeout_for_tools(active_tools: Any) -> float:
    """Longest timeout needed by any active tool.

    Observed run_o2: a turn held Bash + mcp_nma_U4_paperdraw_parallel and was killed at the
    600s Bash fuse while the MCP call was still legitimately running. An active MCP tool
    therefore wins over a parallel Bash call.
    """
    names = []
    try:
        names = [str(name or "").strip().lower() for name in active_tools if str(name or "").strip()]
    except (RuntimeError, TypeError):
        names = []
    if not names:
        return MODEL_IDLE_TIMEOUT_S
    local_tools = {
        "bash", "read", "write", "edit", "multiedit", "glob", "grep", "todowrite",
        "task", "webfetch", "websearch", "skill", "notebookedit",
    }
    if any(name not in local_tools for name in names):
        return MCP_IDLE_TIMEOUT_S
    return BASH_IDLE_TIMEOUT_S


_TERMINAL_TOOL_STATES = frozenset(
    {"completed", "finished", "failed", "error", "result", "succeeded", "cancelled", "canceled"}
)
_POST_TOOL_EVENT_KINDS = frozenset(
    {"model_request_started", "model_step", "thinking_start", "text_delta", "text", "result", "turn_completed"}
)


def _update_active_tool_calls(
    active_tool_calls: dict[str, str],
    tool_call_names: dict[str, str],
    parsed: ParsedStreamEvent,
) -> None:
    """Track in-flight tool calls accurately and clear completed tool batches on the next model step."""
    if parsed.kind == "tool":
        payload_obj = parsed.raw.get("payload") if isinstance(parsed.raw, dict) else None
        payload = payload_obj if isinstance(payload_obj, dict) else {}
        payload_kind = str(payload.get("kind") or "").strip().lower()
        payload_status = str(payload.get("status") or "").strip().lower()
        cid = parsed.tool_call_id
        is_terminal = bool(
            parsed.error_message
            or payload_kind in _TERMINAL_TOOL_STATES
            or payload_status in _TERMINAL_TOOL_STATES
            or "result" in payload
            or "output" in payload
        )
        if parsed.tool_name:
            if cid:
                tool_call_names[cid] = parsed.tool_name
                if not is_terminal and payload_kind in ("scheduled", "started", "running", ""):
                    active_tool_calls[cid] = parsed.tool_name
            if is_terminal and cid:
                active_tool_calls.pop(cid, None)
        elif parsed.error_message:
            if cid and cid in tool_call_names:
                parsed.tool_name = tool_call_names[cid]
                active_tool_calls.pop(cid, None)
            elif len(active_tool_calls) == 1:
                only_cid, only_name = next(iter(active_tool_calls.items()))
                parsed.tool_name = only_name
                parsed.tool_call_id = parsed.tool_call_id or only_cid
                active_tool_calls.pop(only_cid, None)
        elif is_terminal and cid:
            active_tool_calls.pop(cid, None)
    elif parsed.kind in _POST_TOOL_EVENT_KINDS:
        # Once the model starts the next request or streams assistant output, the prior tool batch has finished.
        active_tool_calls.clear()


def _redact_secret(text: str, secret: str) -> str:
    """Mask only credential-like occurrences; a short or word-like key must not redact prose."""
    if not text or not secret:
        return text
    cleaned = str(secret).strip()
    if len(cleaned) < 12:
        return text
    return text.replace(cleaned, "[REDACTED]")

DEFAULT_DISALLOWED_TOOLS: tuple[str, ...] = ("AskUserQuestion", "EnterPlanMode", "ExitPlanMode")
READ_ONLY_DISCUSSION_DISALLOWED_TOOLS: tuple[str, ...] = (
    *DEFAULT_DISALLOWED_TOOLS,
    "Bash",
    "Write",
    "Edit",
    "MultiEdit",
    "NotebookEdit",
    "Task",
    "Agent",
    "Skill",
    "TaskStop",
    "CreateSession",
    "ForkSession",
    "SendToSession",
    "InterruptSession",
    "RenameSession",
)
TEXT_ONLY_DISALLOWED_TOOLS = (
    *DEFAULT_DISALLOWED_TOOLS, "Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Glob",
    "Grep", "Task", "Agent", "WebFetch", "WebSearch", "Skill", "TaskStop", "TodoRead", "TodoWrite",
    "ListSessions", "ReadSession", "CreateSession", "ForkSession", "SendToSession", "WaitSessions",
    "InterruptSession", "RenameSession", "ListModels",
)


@dataclass(frozen=True)
class RuntimeDetection:
    """Resolved ZCode runtime command, mode, and companion builtin provider config path."""

    command: list[str]
    engine_mode: EngineMode
    builtin_provider_config: Path | None
    source: str


@dataclass(frozen=True)
class IsolatedHomeFiles:
    """Paths and environment variables materialized for one isolated ZCode execution home."""

    home_dir: Path
    provider_config_path: Path
    cli_config_path: Path
    env_overrides: dict[str, str]


class RepeatedToolLoop(RuntimeError):
    """An event consumer requested a controlled stop at a completed tool batch."""

    def __init__(self, message: str, *, blocked: bool = False) -> None:
        super().__init__(message)
        self.blocked = blocked


@dataclass
class TurnResult:
    """Aggregated outcome of one ZCode turn or resumed turn."""

    exit_code: int
    session_id: str
    home_dir: Path
    engine_mode: EngineMode
    response_text: str
    elapsed_s: float
    timed_out: bool = False
    cancelled: bool = False
    failed: bool = False
    error_message: str = ""
    context_used: int = 0
    context_window: int = 0
    events: list[ParsedStreamEvent] = field(default_factory=list)
    stderr_tail: str = ""
    rapid_refill: bool = False
    repeated_tool_loop: bool = False
    tool_blocked: bool = False
    loop_handoff: str = ""


def detect_zcode_runtime(
    app_paths: AppPaths | None = None,
    env: Mapping[str, str] | None = None,
) -> RuntimeDetection:
    """Resolve ZCode CLI in order: WEBDRIVER_ZCODE -> embedded custom bundle -> system stock CLI."""
    paths = app_paths or AppPaths.default()
    environ = env if env is not None else os.environ

    try:
        node_bin = runtime_node(paths) or "node"
    except (OSError, ValueError) as exc:
        raise FileNotFoundError("请在设置中检查 Node.js 路径。") from exc
    override = str(environ.get("WEBDRIVER_ZCODE") or "").strip()
    if override:
        override_path = Path(override)
        mode_override = str(environ.get("NMA_ZCODE_ENGINE_MODE") or "").strip().lower()
        is_custom = mode_override == "custom" or "zcode-nma" in override_path.name.lower()
        mode: EngineMode = "custom" if is_custom else "stock_fallback"
        cmd = [node_bin, str(override_path)] if override_path.suffix.lower() in (".cjs", ".mjs", ".js") else [str(override_path)]
        builtin = paths.builtin_provider_config if paths.builtin_provider_config.is_file() else None
        return RuntimeDetection(command=cmd, engine_mode=mode, builtin_provider_config=builtin, source="env:WEBDRIVER_ZCODE")

    if paths.custom_zcode_entry.is_file():
        builtin = paths.builtin_provider_config if paths.builtin_provider_config.is_file() else None
        return RuntimeDetection(
            command=[node_bin, str(paths.custom_zcode_entry)],
            engine_mode="custom",
            builtin_provider_config=builtin,
            source="embedded:zcode-nma.cjs",
        )

    stock = shutil.which("zcode.cmd") or shutil.which("zcode.exe") or shutil.which("zcode")
    if stock:
        builtin = paths.builtin_provider_config if paths.builtin_provider_config.is_file() else None
        return RuntimeDetection(
            command=[stock],
            engine_mode="stock_fallback",
            builtin_provider_config=builtin,
            source="system:stock-zcode",
        )

    raise FileNotFoundError(
        "No ZCode runtime found: expected runtime/zcode-custom/zcode-nma.cjs, WEBDRIVER_ZCODE, or system zcode CLI."
    )


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    atomic_write_json(path, data, mode=None if os.name == "nt" else 0o600)


def clone_session_home(source_home_dir: Path, target_home_dir: Path, *, unpublished: bool = False) -> Path:
    """Clone a home atomically, or fill a unique private directory published later by an index."""
    src = Path(source_home_dir).resolve()
    if not src.is_dir():
        raise FileNotFoundError(f"Source ZCode session home not found: {src}")
    dst = Path(target_home_dir).resolve()
    if dst == src or src in dst.parents or dst in src.parents:
        raise ValueError("Target cloned session home must not overlap source home.")
    dst.parent.mkdir(parents=True, exist_ok=True)
    staging = dst.parent / f".clone_{uuid.uuid4().hex[:12]}"
    previous = dst.parent / f".previous_{uuid.uuid4().hex[:12]}"

    def _ignore_transient(_directory: str, names: list[str]) -> set[str]:
        return {
            name
            for name in names
            if name.endswith((".tmp", ".lock")) or name in ("__pycache__",)
        }

    if unpublished:
        # A checkpoint is invisible until its index is committed. Avoid renaming a tree
        # while a Windows file scanner may still have one of the new files open.
        dst.mkdir(exist_ok=False)
        try:
            shutil.copytree(windows_long_path(src), windows_long_path(dst),
                            ignore=_ignore_transient, dirs_exist_ok=True)
        except BaseException:
            shutil.rmtree(windows_long_path(dst), ignore_errors=True)
            raise
        return dst

    try:
        shutil.copytree(windows_long_path(src), windows_long_path(staging), ignore=_ignore_transient)
        if dst.exists():
            if not dst.is_dir():
                raise NotADirectoryError(dst)
            replace_with_retry(dst, previous)
        try:
            replace_with_retry(staging, dst)
        except OSError:
            if previous.exists() and not dst.exists():
                replace_with_retry(previous, dst)
            raise
        if previous.exists():
            shutil.rmtree(windows_long_path(previous), ignore_errors=True)
        return dst
    finally:
        if staging.exists():
            shutil.rmtree(windows_long_path(staging), ignore_errors=True)


def materialize_isolated_home(
    home_dir: Path,
    route: ResolvedUnitRoute,
    api_key: str,
    *,
    builtin_provider_config: Path | None = None,
    provider_dir: Path | None = None,
    mcp_servers: dict[str, Any] | None = None,
    disallowed_tools: tuple[str, ...] | list[str] | None = None,
    proxy: ProxyConfig | None = None,
) -> IsolatedHomeFiles:
    """Write CLI state under home and optionally keep credentials in a turn-scoped directory."""
    resolved_home = home_dir.resolve()
    provider_path = (provider_dir or resolved_home / ".zcode" / "v2") / "provider_config.json"
    cli_path = resolved_home / ".zcode" / "cli" / "config.json"

    provider_id = route.provider.id or "primary"
    model_id = route.provider.model_id
    if not model_id:
        raise ValueError("ProviderConfig.model_id must be non-empty before running ZCode.")

    levels = route.capabilities.supported_levels
    selected_level = route.effort.effective
    if selected_level == "disabled" and selected_level not in levels and "none" in levels:
        selected_level = "none"
    provider_config = {
        "schemaVersion": 1,
        "config": {
            "providerConfigRules": {
                "providerRules": [
                    {
                        "providerId": provider_id,
                        "providerName": provider_id,
                        "config": {
                            "group": "standard-personal",
                            "access": {"type": "api-key", "apiKey": api_key},
                            "api": {
                                "type": route.provider.api_type,
                                "baseUrl": route.provider.base_url.rstrip("/"),
                            },
                            "personalModelIds": [model_id],
                        },
                    }
                ]
            },
            "modelConfigRules": {
                # Use sparse providerModelRules bucket; manualProviderModelRules requires full strict fields.
                "providerModelRules": [
                    {
                        "providerId": provider_id,
                        "modelId": model_id,
                        "config": {
                            "optionSpecs": {
                                "maxOutputTokens": {"max": route.capabilities.output_limit(route.provider)},
                                "reasoningLevel": {"values": levels},
                            },
                            "properties": {
                                "contextWindow": route.effective_context_window,
                                "inputFormat": {
                                    "supportsText": True,
                                    "supportsImage": route.capabilities.supports_image if route.provider.api_type == "openai-responses" else True,
                                    "supportsPdf": route.capabilities.supports_pdf,
                                },
                            }
                        },
                    }
                ],
                "manualProviderModelRules": [],
            },
            "defaultModelSelection": {
                "providerId": provider_id,
                "modelId": model_id,
                "options": {"reasoningLevel": selected_level},
            },
        },
    }
    # Windows ZCode needs inherited permissions. Do not strip the ACL on this file.
    atomic_write_json(provider_path, provider_config, mode=None if os.name == "nt" else 0o600)

    tools_denied = list(disallowed_tools if disallowed_tools is not None else DEFAULT_DISALLOWED_TOOLS)
    compact_dict = route.compact.model_dump(by_alias=True, mode="json", exclude_none=True)
    if route.pin_snapshot is not None:
        # The ephemeral provider directory is unique even across concurrent judges / resume.
        # The standalone materializer falls back to the caller's isolated home in tests.
        snapshot_path = provider_path.with_name("turn_pins.json")
        snapshot = json.loads(route.pin_snapshot)
        snapshot.update(unit=route.unit, role=route.role)
        atomic_write_json(snapshot_path, snapshot, mode=None if os.name == "nt" else 0o600)
        compact_dict["pinAnchorsFile"] = str(snapshot_path.resolve())
    cli_config: dict[str, Any] = {
        "features": {
            "compact": bool(route.compact.enabled),
            "mcp": bool(mcp_servers),
            "subagent": False,
            "memory": False,
            "skill": False,
        },
        "compact": compact_dict,
        "memory": {"use": False},
        "plugins": {"enabled": False},
        "skills": {"enabled": False},
        "hooks": {"enabled": False},
        "modelStream": {"idleTimeoutMs": 600_000},
        "permission": {"disallowedTools": tools_denied},
    }
    if mcp_servers:
        normalized_mcp: dict[str, Any] = {}
        for name, spec in mcp_servers.items():
            entry = dict(spec)
            entry.setdefault("enabled", True)
            entry.setdefault("alwaysLoad", True)
            normalized_mcp[name] = entry
        cli_config["mcp"] = {"servers": normalized_mcp}
    _atomic_write_json(cli_path, cli_config)

    # ZCODE_DATA_BASE_DIR must point to the isolated home root itself because ZCode appends .zcode/.
    env_overrides: dict[str, str] = {
        "HOME": str(resolved_home),
        "USERPROFILE": str(resolved_home),
        "ZCODE_DATA_BASE_DIR": str(resolved_home),
        "ZCODE_PERSONAL_PROVIDER_CONFIG_FILE": str(provider_path),
        "PYTHONUTF8": "1",
    }
    if builtin_provider_config and builtin_provider_config.is_file():
        env_overrides["ZCODE_BUILTIN_PROVIDER_CONFIG_FILE"] = str(builtin_provider_config.resolve())
    if proxy is not None:
        env_overrides = apply_proxy_env(env_overrides, proxy)

    return IsolatedHomeFiles(
        home_dir=resolved_home,
        provider_config_path=provider_path,
        cli_config_path=cli_path,
        env_overrides=env_overrides,
    )


class ZCodeRunner:
    """Run fresh or resumed turns against the ZCode CLI with isolated state and live event streaming."""

    def __init__(self, app_paths: AppPaths | None = None, env: Mapping[str, str] | None = None) -> None:
        self.app_paths = app_paths or AppPaths.default()
        self.detection = detect_zcode_runtime(self.app_paths, env=env)

    @property
    def engine_mode(self) -> EngineMode:
        return self.detection.engine_mode

    def run_turn(
        self,
        *,
        prompt: str,
        work_dir: Path,
        route: ResolvedUnitRoute,
        api_key: str,
        home_dir: Path | None = None,
        mcp_servers: dict[str, Any] | None = None,
        disallowed_tools: tuple[str, ...] | list[str] | None = None,
        proxy: ProxyConfig | None = None,
        timeout_s: float = DEFAULT_TURN_TIMEOUT_S,
        on_event: Callable[[ParsedStreamEvent], None] | None = None,
        extra_env: Mapping[str, str] | None = None,
        cancel_event: threading.Event | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
    ) -> TurnResult:
        """Start a fresh ZCode session turn in an isolated home directory."""
        target_home = home_dir or (work_dir.parent / ".workspace" / "_tmp" / "zcode_home" / f"run_{uuid.uuid4().hex[:10]}")
        return self._execute(
            prompt=prompt,
            work_dir=work_dir,
            route=route,
            api_key=api_key,
            home_dir=target_home,
            session_id=None,
            mcp_servers=mcp_servers,
            disallowed_tools=disallowed_tools,
            proxy=proxy,
            timeout_s=timeout_s,
            on_event=on_event,
            extra_env=extra_env,
            cancel_event=cancel_event,
            on_process_start=on_process_start,
            on_process_exit=on_process_exit,
        )

    def resume_turn(
        self,
        *,
        session_id: str,
        delta_prompt: str,
        work_dir: Path,
        route: ResolvedUnitRoute,
        api_key: str,
        home_dir: Path,
        mcp_servers: dict[str, Any] | None = None,
        disallowed_tools: tuple[str, ...] | list[str] | None = None,
        proxy: ProxyConfig | None = None,
        timeout_s: float = DEFAULT_TURN_TIMEOUT_S,
        on_event: Callable[[ParsedStreamEvent], None] | None = None,
        extra_env: Mapping[str, str] | None = None,
        cancel_event: threading.Event | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
    ) -> TurnResult:
        """Resume an existing ZCode session by ID within its materialized isolated home."""
        if not session_id.strip():
            raise ValueError("session_id must be non-empty for resume_turn.")
        return self._execute(
            prompt=delta_prompt,
            work_dir=work_dir,
            route=route,
            api_key=api_key,
            home_dir=home_dir,
            session_id=session_id.strip(),
            mcp_servers=mcp_servers,
            disallowed_tools=disallowed_tools,
            proxy=proxy,
            timeout_s=timeout_s,
            on_event=on_event,
            extra_env=extra_env,
            cancel_event=cancel_event,
            on_process_start=on_process_start,
            on_process_exit=on_process_exit,
        )

    def _execute(
        self,
        *,
        prompt: str,
        work_dir: Path,
        route: ResolvedUnitRoute,
        api_key: str,
        home_dir: Path,
        session_id: str | None,
        mcp_servers: dict[str, Any] | None,
        disallowed_tools: tuple[str, ...] | list[str] | None,
        proxy: ProxyConfig | None,
        timeout_s: float,
        on_event: Callable[[ParsedStreamEvent], None] | None,
        extra_env: Mapping[str, str] | None,
        cancel_event: threading.Event | None = None,
        on_process_start: Callable[[int], None] | None = None,
        on_process_exit: Callable[[int], None] | None = None,
    ) -> TurnResult:
        if cancel_event is not None and cancel_event.is_set():
            return TurnResult(
                exit_code=-1,
                session_id=session_id or "",
                home_dir=home_dir.resolve(),
                engine_mode=self.detection.engine_mode,
                response_text="",
                elapsed_s=0.0,
                cancelled=True,
                failed=True,
                error_message="ZCode turn cancelled.",
                context_window=route.effective_context_window,
            )
        work_dir.mkdir(parents=True, exist_ok=True)
        # A resume reuses the session database, never the previous turn's credentials.
        # On Windows the CLI/provider may still hold turn_pins.json briefly after exit; a failed
        # TemporaryDirectory cleanup must not mask the actual turn result with PermissionError.
        provider_ctx = tempfile.TemporaryDirectory(prefix="nma-provider-", ignore_cleanup_errors=True)
        provider_dir = Path(provider_ctx.name)
        isolated = None
        custom_names = {
            name for name in (mcp_servers or {})
            if not name.startswith("nma_") and name != "matlab"
        }
        try:
            isolated = materialize_isolated_home(
                home_dir,
                route,
                api_key,
                provider_dir=provider_dir,
                builtin_provider_config=self.detection.builtin_provider_config,
                mcp_servers=mcp_servers,
                disallowed_tools=disallowed_tools,
                proxy=proxy,
            )
            return self._run_cli(
                isolated=isolated, prompt=prompt, work_dir=work_dir, route=route, api_key=api_key,
                session_id=session_id, disallowed_tools=disallowed_tools, timeout_s=timeout_s,
                on_event=on_event, extra_env=extra_env, cancel_event=cancel_event,
                on_process_start=on_process_start, on_process_exit=on_process_exit,
            )
        finally:
            if isolated is not None and custom_names:
                # A session archive can outlive the local configuration and is cloned for repair turns.
                # Drop custom entries (including resolved headers/env) after the CLI exits.
                path = isolated.cli_config_path
                try:
                    config = json.loads(path.read_text(encoding="utf-8"))
                    for name in custom_names:
                        config["mcp"]["servers"].pop(name, None)
                    _atomic_write_json(path, config)
                except (OSError, ValueError, KeyError, TypeError):
                    try:
                        path.unlink(missing_ok=True)
                    except OSError:
                        logging.getLogger(__name__).warning("Could not clear per-turn MCP configuration: %s", path)
            provider_ctx.cleanup()
            if provider_dir.exists():
                # ignore_cleanup_errors keeps the turn result, but never leave credentials behind.
                for name in ("provider_config.json", "turn_pins.json", "prompt.txt"):
                    try:
                        (provider_dir / name).unlink()
                    except OSError:
                        pass
                try:
                    provider_dir.rmdir()
                except OSError:
                    logging.getLogger(__name__).warning("Provider temp dir remained after cleanup: %s", provider_dir)

    def _run_cli(
        self,
        *,
        isolated: IsolatedHomeFiles,
        prompt: str,
        work_dir: Path,
        route: ResolvedUnitRoute,
        api_key: str,
        session_id: str | None,
        disallowed_tools: tuple[str, ...] | list[str] | None,
        timeout_s: float,
        on_event: Callable[[ParsedStreamEvent], None] | None,
        extra_env: Mapping[str, str] | None,
        cancel_event: threading.Event | None,
        on_process_start: Callable[[int], None] | None,
        on_process_exit: Callable[[int], None] | None,
    ) -> TurnResult:
        tools_denied = " ".join(disallowed_tools if disallowed_tools is not None else DEFAULT_DISALLOWED_TOOLS)
        cmd = [
            *self.detection.command,
            "--prompt",
            prompt,
            "--cwd",
            str(work_dir.resolve()),
            "--mode",
            "yolo",
            "--output-format",
            "stream-json",
            "--no-color",
        ]
        if tools_denied:
            cmd += ["--disallowed-tools", tools_denied]
        if session_id:
            cmd += ["--resume", session_id]

        # CreateProcess counts UTF-16 code units including quotes, escapes and the final NUL.
        # A full U2 digest plus the workspace snapshot can exceed this before ZCode starts.
        # On Unix a single argument can hit the kernel's per-string limit as well.
        node_entry = len(self.detection.command) == 2 and Path(cmd[1]).suffix.lower() in (".cjs", ".mjs", ".js")
        windows_limit = os.name == "nt" and len(subprocess.list2cmdline(cmd).encode("utf-16-le")) >= 32767 * 2
        # Always materialize the exact prompt bytes for the external capture/support tooling;
        # run_l reported prompt_files=0 because prompt.txt existed only for oversized prompts.
        prompt_path = isolated.provider_config_path.with_name("prompt.txt")
        prompt_path.write_bytes(prompt.encode("utf-8"))
        if windows_limit or (os.name != "nt" and node_entry and len(prompt.encode("utf-8")) >= 128 * 1024):
            if not node_entry:
                raise ValueError("完整提示词超过 Windows 命令行上限，请使用内置 ZCode 运行时。")
            # This directory is private to the turn and removed even on cancellation or launch failure.
            preload = Path(__file__).with_name("long_prompt.cjs").resolve()
            cmd = [cmd[0], "--require", str(preload), cmd[1], "--nma-prompt-file", str(prompt_path), *cmd[4:]]

        child_env = os.environ.copy()
        child_env.update(isolated.env_overrides)
        # Shell tools start in work/, outside the application package and its Python environment.
        python = runtime_python(self.app_paths)
        search = (str(Path(python).parent), child_env.get("PATH"))
        child_env["PATH"] = os.pathsep.join(filter(None, search))
        imports = (str(self.app_paths.root.resolve()), child_env.get("PYTHONPATH"))
        child_env["PYTHONPATH"] = os.pathsep.join(filter(None, imports))
        child_env["NMA_TEMPLATES"] = str(self.app_paths.templates_dir.resolve())
        child_env["NMA_PYTHON"] = python
        child_env["PYTHONDONTWRITEBYTECODE"] = "1"
        if extra_env:
            child_env.update({str(k): str(v) for k, v in extra_env.items()})

        popen_kwargs: dict[str, Any] = {
            "cwd": str(work_dir.resolve()),
            "env": child_env,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "stdin": subprocess.DEVNULL,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "bufsize": 1,
        }
        if os.name == "nt":
            popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            popen_kwargs["start_new_session"] = True

        clock = AwakeClock()
        proc = subprocess.Popen(cmd, **popen_kwargs)
        if os.name != "nt":
            register_owned_process_group(proc.pid)
        if on_process_start is not None:
            on_process_start(int(proc.pid))
        activity_tail = RolloutActivityTail(isolated.home_dir)
        stderr_chunks: list[str] = []
        events: list[ParsedStreamEvent] = []
        observed_session_id = session_id or ""
        response_parts: list[str] = []
        final_response = ""
        context_used = 0
        context_window = route.effective_context_window
        failed = False
        error_message = ""
        timed_out = False
        cancelled = False
        rapid_refill = False
        repeated_tool_loop = tool_blocked = False
        cache_reported: bool | None = None
        done_event = threading.Event()
        last_activity = 0.0
        last_kind = "startup"
        tool_call_names: dict[str, str] = {}
        active_tool_calls: dict[str, str] = {}
        tool_state_lock = threading.Lock()

        def _publish_activity(activity: Any) -> None:
            """Expose real reasoning/tool/timing captured from this turn's rollout files."""
            if getattr(activity, "call_id", "") and getattr(activity, "tool", ""):
                from core.contracts.tool_names import normalize_tool_names

                tool_call_names[str(activity.call_id)] = normalize_tool_names(str(activity.tool))
            if on_event is None:
                return
            try:
                on_event(
                    ParsedStreamEvent(
                        kind=activity.kind,
                        raw_type="rollout.activity",
                        session_id=observed_session_id,
                        text=activity.text,
                        tool_name=activity.tool,
                        tool_call_id=str(getattr(activity, "call_id", "") or ""),
                        usage={"output_tokens": activity.output_tokens} if activity.output_tokens else {},
                        elapsed_s=(activity.duration_ms / 1000.0) if activity.duration_ms else 0.0,
                        raw={
                            "arguments": activity.arguments,
                            "tps": activity.tps,
                            "output_tokens": activity.output_tokens,
                            "duration_ms": activity.duration_ms,
                            "ts": activity.ts,
                            "request_id": activity.request_id,
                        },
                    )
                )
            except Exception:  # noqa: BLE001 - activity capture must not break the turn
                logging.getLogger(__name__).warning("Cannot publish rollout activity", exc_info=True)

        activity_tail.start(_publish_activity)

        def _read_stderr() -> None:
            if proc.stderr is None:
                return
            for line in proc.stderr:
                stderr_chunks.append(line)

        def _watchdog() -> None:
            nonlocal timed_out, cancelled, failed, error_message
            while not done_event.wait(0.1):
                if cancel_event is not None and cancel_event.is_set():
                    cancelled = True
                    terminate_pid_tree(proc.pid)
                    return
                now = clock.elapsed()
                if now >= timeout_s:
                    timed_out = True
                    terminate_pid_tree(proc.pid)
                    return
                with tool_state_lock:
                    active_names = list(active_tool_calls.values())
                idle_limit = _idle_timeout_for_tools(active_names)
                if now - last_activity >= idle_limit:
                    timed_out = True
                    failed = True
                    if active_names:
                        tools = "、".join(dict.fromkeys(active_names))
                        error_message = (
                            f"ZCode tool call ({tools}) produced no progress for {idle_limit:.0f}s; turn terminated."
                        )
                    else:
                        error_message = (
                            f"ZCode model request produced no progress for {idle_limit:.0f}s; turn terminated."
                        )
                    terminate_pid_tree(proc.pid)
                    return

        def _heartbeat() -> None:
            # Log I/O or a blocked event subscriber must not delay the cancellation watchdog.
            if not on_event:
                return
            last_heartbeat = 0.0
            while not done_event.wait(min(1.0, PROGRESS_INTERVAL_S)):
                now = clock.elapsed()
                if now - max(last_activity, last_heartbeat) >= PROGRESS_INTERVAL_S:
                    last_heartbeat = now
                    try:
                        on_event(ParsedStreamEvent(
                            kind="heartbeat", raw_type=last_kind, session_id=observed_session_id,
                            elapsed_s=now - last_activity,
                        ))
                    except Exception:
                        # Failure to publish a progress message must never disable process cancellation.
                        logging.getLogger(__name__).warning("Cannot publish ZCode progress", exc_info=True)

        stderr_thread = threading.Thread(target=_read_stderr, daemon=True)
        watchdog_thread = threading.Thread(target=_watchdog, daemon=True)
        heartbeat_thread = threading.Thread(target=_heartbeat, daemon=True)
        stderr_thread.start()
        watchdog_thread.start()
        heartbeat_thread.start()

        try:
            assert proc.stdout is not None
            for raw_line in proc.stdout:
                if cancel_event is not None and cancel_event.is_set():
                    cancelled = True
                    terminate_pid_tree(proc.pid)
                    break
                stripped = raw_line.strip()
                if not stripped.startswith("{"):
                    continue
                try:
                    obj = json.loads(stripped)
                except ValueError:
                    continue
                parsed = parse_stream_event(obj, tool_call_names=tool_call_names)
                if parsed is None:
                    continue
                with tool_state_lock:
                    _update_active_tool_calls(active_tool_calls, tool_call_names, parsed)
                last_activity = clock.elapsed()
                last_kind = parsed.kind
                if parsed.kind == "model_step" and parsed.usage:
                    if self.engine_mode == "stock_fallback" and not any(
                        parsed.usage.get(key) for key in ("cache_read_tokens", "cache_write_tokens")
                    ):
                        # Aggregated zero counts cannot establish whether a field was present.
                        parsed.cache_reported = False
                    cache_reported = bool(cache_reported) or parsed.cache_reported
                elif parsed.kind in ("turn_completed", "result") and cache_reported is not None:
                    parsed.cache_reported = cache_reported
                events.append(parsed)
                if parsed.session_id:
                    observed_session_id = parsed.session_id
                if parsed.kind == "text_delta" and parsed.text:
                    response_parts.append(parsed.text)
                elif parsed.kind == "text" and parsed.text:
                    final_response = parsed.text
                elif parsed.kind == "result":
                    if parsed.text:
                        final_response = parsed.text
                    if parsed.context_used is not None:
                        context_used = parsed.context_used
                    if parsed.context_window is not None:
                        context_window = parsed.context_window
                elif parsed.kind == "model_step":
                    if parsed.context_used is not None:
                        context_used = parsed.context_used
                    if parsed.context_window is not None:
                        context_window = parsed.context_window
                elif parsed.kind == "turn_failed":
                    failed = True
                    rapid_refill = rapid_refill or parsed.rapid_refill
                    error_message = parsed.error_message
                if on_event is not None:
                    on_event(parsed)
        except RepeatedToolLoop as exc:
            # This turn alone has stalled. Leave the workflow cancellation event untouched.
            failed = repeated_tool_loop = True
            tool_blocked = exc.blocked
            error_message = str(exc)
            if proc.poll() is None:
                terminate_pid_tree(proc.pid)
        finally:
            done_event.set()
            activity_tail.stop()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                terminate_pid_tree(proc.pid)
                proc.wait(timeout=5)
            stderr_thread.join(timeout=3)
            watchdog_thread.join(timeout=2)
            heartbeat_thread.join(timeout=1)
            if on_process_exit is not None:
                on_process_exit(int(proc.pid))

        if cancel_event is not None and cancel_event.is_set():
            cancelled = True
        exit_code = int(proc.returncode if proc.returncode is not None else -1)
        raw_stderr = "".join(stderr_chunks)
        if api_key:
            raw_stderr = _redact_secret(raw_stderr, api_key)
            if error_message:
                error_message = _redact_secret(error_message, api_key)
        if cancelled:
            failed = True
            error_message = "ZCode turn cancelled."
        elif timed_out and not error_message:
            failed = True
            error_message = f"ZCode turn timed out after {timeout_s:.1f}s awake time."
        elif exit_code != 0 and not error_message:
            failed = True
            error_message = raw_stderr[-600:].strip() or f"ZCode exited with code {exit_code}"

        return TurnResult(
            exit_code=exit_code,
            session_id=observed_session_id,
            home_dir=isolated.home_dir,
            engine_mode=self.detection.engine_mode,
            response_text=final_response or "".join(response_parts),
            elapsed_s=clock.elapsed(),
            timed_out=timed_out,
            cancelled=cancelled,
            rapid_refill=rapid_refill,
            repeated_tool_loop=repeated_tool_loop,
            tool_blocked=tool_blocked,
            failed=failed,
            error_message=error_message,
            context_used=context_used,
            context_window=context_window,
            events=events,
            stderr_tail=raw_stderr[-1200:],
        )
