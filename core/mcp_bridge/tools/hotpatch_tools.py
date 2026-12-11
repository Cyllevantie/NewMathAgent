"""Assistant-only MCP tool handlers (5 tools) isolated from production units U1-U5."""

from __future__ import annotations

import os
import subprocess
import sys
from typing import Any

from core.mcp_bridge.protocol import ToolSpec
from core.patch.focus_patch import FocusPatchEngine
from core.patch.intervention import record_intervention
from core.patch.versions import VersionStore
from core.runner.keepalive import post_mailbox_message


def _propose_focus_patch(ctx: Any, args: dict[str, Any]) -> dict[str, Any]:
    targets = args.get("target_nodes") or []
    instruction = str(args.get("instruction") or "")
    if not isinstance(targets, list) or not targets:
        return {"ok": False, "error": "target_nodes must be a non-empty list of graph node ids."}
    engine = FocusPatchEngine(ctx.ws)
    proposal = engine.propose(targets, instruction=instruction)
    return {
        "ok": True,
        "requires_user_confirmation": True,
        "proposal": proposal.__dict__,
    }


def _remember_decision(ctx: Any, args: dict[str, Any]) -> dict[str, Any]:
    unit = str(args.get("unit") or "U2")
    raw_text = str(args.get("user_raw_text") or "").strip()
    if not raw_text:
        return {"ok": False, "error": "user_raw_text is required."}
    entry = record_intervention(
        ctx.ws,
        unit=unit,
        user_raw_text=raw_text,
        scope=args.get("scope") or [],
        accepted=args.get("accepted") or [],
        rejected=args.get("rejected") or [],
    )
    return {"ok": True, "entry": entry.model_dump(mode="json")}


def _rerun_script(ctx: Any, args: dict[str, Any]) -> dict[str, Any]:
    rel = str(args.get("script_path") or "").strip()
    timeout_s = max(5, min(600, int(args.get("timeout_s") or 120)))
    if not rel:
        return {"ok": False, "error": "script_path is required."}
    cleaned = rel[len("work/") :] if rel.startswith("work/") else rel
    script = ctx.ws.ensure_within_work(cleaned)
    if not script.is_file() or script.suffix.lower() != ".py":
        return {"ok": False, "error": f"Python script not found under work/: {cleaned}"}

    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(ctx.ws.work_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"Script timed out after {timeout_s}s: {cleaned}"}

    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "script_path": cleaned,
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-1200:],
    }


def _undo_patch(ctx: Any, args: dict[str, Any]) -> dict[str, Any]:
    patch_id = str(args.get("patch_id") or "").strip()
    if not patch_id:
        return {"ok": False, "error": "patch_id is required."}
    res = VersionStore(ctx.ws).undo_patch(patch_id)
    return {
        "ok": res.ok,
        "patch_id": res.patch_id,
        "restored_files": res.restored_files,
        "removed_new_files": res.removed_new_files,
        "message": res.message,
    }


def _tell_task(ctx: Any, args: dict[str, Any]) -> dict[str, Any]:
    task_id = str(args.get("task_id") or "").strip()
    message = str(args.get("message") or "").strip()
    sender = str(args.get("sender") or "assistant")
    if not task_id or not message:
        return {"ok": False, "error": "task_id and message are required."}
    mailbox = post_mailbox_message(
        ctx.ws.mailbox_dir,
        task_id,
        {"sender": sender, "message": message},
    )
    return {"ok": True, "task_id": task_id, "mailbox_path": str(mailbox)}


def get_tool_specs() -> list[ToolSpec]:
    """Return the 5 assistant-only hotfix and intervention MCP tools."""
    return [
        ToolSpec(
            name="propose_focus_patch",
            description="Compute minimal dirty dependency subgraph and generate a revision-guarded hotfix proposal card.",
            input_schema={
                "type": "object",
                "properties": {
                    "target_nodes": {"type": "array", "items": {"type": "string"}},
                    "instruction": {"type": "string"},
                },
                "required": ["target_nodes"],
            },
            handler=_propose_focus_patch,
            is_write=True,
            lock_key_fn=lambda _a: "focus_patch:propose",
        ),
        ToolSpec(
            name="remember_decision",
            description="Record a user preference or rejection into decisions.json and refresh pin_anchors.json.",
            input_schema={
                "type": "object",
                "properties": {
                    "unit": {"type": "string"},
                    "user_raw_text": {"type": "string"},
                    "scope": {"type": "array", "items": {"type": "string"}},
                    "accepted": {"type": "array", "items": {"type": "string"}},
                    "rejected": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["user_raw_text"],
            },
            handler=_remember_decision,
            is_write=True,
            lock_key_fn=lambda _a: "ledger:decisions",
        ),
        ToolSpec(
            name="rerun_script",
            description="Re-execute a workspace Python script inside work/ at zero LLM cost.",
            input_schema={
                "type": "object",
                "properties": {
                    "script_path": {"type": "string"},
                    "timeout_s": {"type": "integer"},
                },
                "required": ["script_path"],
            },
            handler=_rerun_script,
            is_write=True,
            lock_key_fn=lambda a: f"script:{a.get('script_path', '')}",
        ),
        ToolSpec(
            name="undo_patch",
            description="Atomically rollback a localized patch snapshot from .workspace/versions/.",
            input_schema={
                "type": "object",
                "properties": {"patch_id": {"type": "string"}},
                "required": ["patch_id"],
            },
            handler=_undo_patch,
            is_write=True,
            lock_key_fn=lambda a: f"undo:{a.get('patch_id', '')}",
        ),
        ToolSpec(
            name="tell_task",
            description="Deliver a non-blocking message into a running background task mailbox.",
            input_schema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "string"},
                    "message": {"type": "string"},
                    "sender": {"type": "string"},
                },
                "required": ["task_id", "message"],
            },
            handler=_tell_task,
            is_write=True,
            lock_key_fn=lambda a: f"mailbox:{a.get('task_id', '')}",
        ),
    ]
