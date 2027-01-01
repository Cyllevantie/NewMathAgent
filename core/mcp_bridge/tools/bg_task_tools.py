"""Background task lifecycle and 240-second prompt-cache keepalive MCP tools."""

from __future__ import annotations

import shlex
import threading
from pathlib import Path
from typing import Any

from core.mcp_bridge.protocol import ToolSpec
from core.mcp_bridge.server import MCPBridgeContext
from core.runner.runtime_config import runtime_python
from core.runner.keepalive import MAX_KEEPALIVES, MAX_WAIT_SECONDS, wait_for_task
from core.runner.task_registry import TaskRegistry

_REGISTRIES: dict[Path, TaskRegistry] = {}
_REGISTRIES_LOCK = threading.Lock()


def _registry_for(ctx: MCPBridgeContext) -> TaskRegistry:
    state_dir = (ctx.ws.tmp_dir / "bg_tasks").resolve()
    with _REGISTRIES_LOCK:
        reg = _REGISTRIES.get(state_dir)
        if reg is None:
            reg = TaskRegistry(state_dir)
            _REGISTRIES[state_dir] = reg
        return reg


def _strip_matching_quotes(token: str) -> str:
    if len(token) >= 2 and token[0] == token[-1] and token[0] in ('"', "'"):
        return token[1:-1]
    return token


def _parse_command(raw_cmd: Any, python: str | None = None) -> list[str]:
    if isinstance(raw_cmd, list):
        parts = [str(x) for x in raw_cmd if str(x).strip()]
    elif isinstance(raw_cmd, str) and raw_cmd.strip():
        parts = shlex.split(raw_cmd, posix=False)
        parts = [_strip_matching_quotes(p) for p in parts if p]
    else:
        raise ValueError("command must be a non-empty string or argument list.")
    if not parts:
        raise ValueError("command must not be empty.")
    # Route bare 'python' to the configured interpreter so background scripts use the active environment.
    if parts[0].lower() in ("python", "python3", "python.exe"):
        parts[0] = python or runtime_python()
    return parts


def _resolve_task_path(ctx: MCPBridgeContext, raw: str) -> Path:
    """Resolve work-relative or workspace-relative paths strictly inside the workspace boundary."""
    cleaned = raw.strip().replace("\\", "/")
    if not cleaned or cleaned in (".", "./", "work", "work/"):
        return ctx.ws.work_dir
    if Path(raw).is_absolute() or raw.startswith(("\\\\", "//")):
        return ctx.ws.ensure_within_workspace(raw)
    if cleaned == ".." or cleaned.startswith("../"):
        return ctx.ws.ensure_within_workspace(ctx.ws.work_dir / cleaned)
    if cleaned in (".workspace", "产物") or cleaned.startswith(("work/", ".workspace/", "产物/")):
        return ctx.ws.ensure_within_workspace(cleaned)
    return ctx.ws.ensure_within_work(cleaned)


def handle_start_bg_task(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Launch a managed background solver script inside the workspace."""
    cmd = _parse_command(args.get("command"), runtime_python(ctx.app_paths))
    cwd_rel = str(args.get("cwd") or "work").strip()
    cwd = _resolve_task_path(ctx, cwd_rel)
    cwd.mkdir(parents=True, exist_ok=True)

    ckpt_arg = str(args.get("checkpoint_path") or "").strip()
    ckpt_path = _resolve_task_path(ctx, ckpt_arg) if ckpt_arg else None
    label = str(args.get("label") or "")

    registry = _registry_for(ctx)
    if ctx.unit.upper() == "U3":
        # A lost tool response or stalled heartbeat must not start a competing
        # solver writing the same checkpoints. Completed runs may be rerun.
        for current in registry.list_tasks():
            if (current.status in ("running", "stalled") and current.command == cmd
                    and Path(current.cwd) == cwd
                    and (ckpt_path is None or Path(current.checkpoint_path) == ckpt_path)):
                return {
                    "ok": current.status == "running", "reused": True, "task_id": current.task_id, "pid": current.pid,
                    "status": current.status, "log_path": current.log_path,
                    "checkpoint_path": current.checkpoint_path,
                    "hint": "相同求解任务仍在运行，请检查进度，勿重复启动。",
                }
    rec = registry.start_task(
        cmd,
        cwd=cwd,
        label=label,
        checkpoint_path=ckpt_path,
    )
    return {
        "ok": True,
        "task_id": rec.task_id,
        "pid": rec.pid,
        "status": rec.status,
        "log_path": rec.log_path,
        "checkpoint_path": rec.checkpoint_path,
    }


def handle_wait_task(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Wait up to 240 seconds for a background task, returning a compact keepalive heartbeat."""
    task_id = str(args.get("task_id") or "").strip()
    if not task_id:
        return {"ok": False, "error": "task_id is required."}
    timeout_s = min(float(args.get("timeout_s") or MAX_WAIT_SECONDS), float(MAX_WAIT_SECONDS))
    max_ka = min(int(args.get("max_keepalives") or MAX_KEEPALIVES), MAX_KEEPALIVES)

    try:
        res = wait_for_task(
            _registry_for(ctx),
            task_id,
            timeout_s=timeout_s,
            max_keepalives=max_ka,
            mailbox_dir=ctx.ws.mailbox_dir,
        )
    except (KeyError, ValueError) as exc:
        return {
            "ok": False,
            "task_id": task_id,
            "error": str(exc),
            "hint": "该 task_id 不存在或已过期，请核对 mcp_start_bg_task 返回的真实 task_id。",
        }
    response = {"ok": True, **res.to_compact_dict()}
    if res.status in ("stalled", "interrupted"):
        response.update(ok=False, hint="停止轮询，核对进程、日志和断点后再决定是否恢复。")
    return response


def handle_kill_task(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Terminate one managed background task's PID tree."""
    task_id = str(args.get("task_id") or "").strip()
    if not task_id:
        return {"ok": False, "error": "task_id is required."}
    try:
        rec = _registry_for(ctx).kill_task(task_id)
    except (KeyError, ValueError) as exc:
        return {
            "ok": False,
            "task_id": task_id,
            "error": str(exc),
            "hint": "该 task_id 不存在或已清理，请核对任务 ID。",
        }
    return {"ok": rec.status not in ("running", "stalled"), "task_id": rec.task_id,
            "status": rec.status, "exit_code": rec.exit_code}


def get_tool_specs() -> list[ToolSpec]:
    """Return MCP ToolSpecs for mcp_start_bg_task, mcp_wait_task, and mcp_kill_task."""
    return [
        ToolSpec(
            name="mcp_start_bg_task",
            description="Launch a long-running solver or probe script in the background inside the workspace.",
            input_schema={
                "type": "object",
                "properties": {
                    "command": {"description": "Command string or argv list to execute."},
                    "cwd": {"type": "string", "default": "work"},
                    "checkpoint_path": {"type": "string"},
                    "label": {"type": "string"},
                },
                "required": ["command"],
            },
            handler=handle_start_bg_task,
            is_write=True,
            lock_key_fn=lambda _a: "bg_task_registry",
        ),
        ToolSpec(
            name="mcp_wait_task",
            description="Wait up to 240s for a background task and return a compact heartbeat plus mailbox messages.",
            input_schema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "string"},
                    "timeout_s": {"type": "number", "default": 240, "maximum": 240},
                    "max_keepalives": {"type": "integer", "default": 10, "maximum": 10},
                },
                "required": ["task_id"],
            },
            handler=handle_wait_task,
            is_write=False,
        ),
        ToolSpec(
            name="mcp_kill_task",
            description="Terminate a specific background task and its child PID tree.",
            input_schema={
                "type": "object",
                "properties": {"task_id": {"type": "string"}},
                "required": ["task_id"],
            },
            handler=handle_kill_task,
            is_write=True,
            lock_key_fn=lambda a: f"bg_task:{a.get('task_id', '')}",
        ),
    ]
