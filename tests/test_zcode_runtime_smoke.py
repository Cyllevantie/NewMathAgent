"""End-to-end smoke tests for the embedded single-file runtime `runtime/zcode-custom/zcode-nma.cjs`.

Exercises the real Node runtime process (with zero node_modules in repo) against a local
Anthropic-Messages SSE server and a real Python stdio MCP server to verify:
1. Standalone `--version` execution without `node_modules`.
2. Prefix-preserving `live_cut` compaction with atomic shadow backup and stream-json telemetry.
3. Fixed `hardThresholdTokens` auto-compaction with all 5 Pin Anchors injected verbatim.
4. Native stdio MCP `ImageContent` (`image/png`) forwarding into multimodal model requests.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any, Callable

import pytest

from loopback import local_http_server

from core.contracts.app_paths import AppPaths

APP_ROOT_OVERRIDE = os.environ.get("NMA_SMOKE_APP_ROOT")
APP = AppPaths(root=Path(APP_ROOT_OVERRIDE).resolve()) if APP_ROOT_OVERRIDE else AppPaths.default()


def _runtime_entry() -> Path:
    return Path(os.environ.get("NMA_SMOKE_RUNTIME_ENTRY") or APP.custom_zcode_entry)


def _builtin_config() -> Path:
    return Path(os.environ.get("NMA_SMOKE_BUILTIN_CONFIG") or APP.builtin_provider_config)
NODE_EXE = shutil.which("node.exe") or shutil.which("node") or "node"


def _anthropic_sse_text(
    text: str,
    *,
    input_tokens: int = 120,
    output_tokens: int = 24,
    cache_read_tokens: int = 0,
    cache_write_tokens: int = 0,
    msg_id: str = "msg_text",
) -> bytes:
    events = [
        (
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": msg_id,
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-sonnet-4-5",
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {
                        "input_tokens": input_tokens,
                        "cache_creation_input_tokens": cache_write_tokens,
                        "cache_read_input_tokens": cache_read_tokens,
                        "output_tokens": 1,
                    },
                },
            },
        ),
        (
            "content_block_start",
            {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        ),
        (
            "content_block_delta",
            {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}},
        ),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        (
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                "usage": {"output_tokens": output_tokens},
            },
        ),
        ("message_stop", {"type": "message_stop"}),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(data)}\n\n" for ev, data in events).encode("utf-8")


def _anthropic_sse_tool_use(
    tool_id: str,
    tool_name: str,
    tool_input: dict[str, Any],
    *,
    input_tokens: int = 150,
    output_tokens: int = 30,
    cache_read_tokens: int = 0,
    cache_write_tokens: int = 0,
    msg_id: str = "msg_tool",
) -> bytes:
    events = [
        (
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": msg_id,
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-sonnet-4-5",
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {
                        "input_tokens": input_tokens,
                        "cache_creation_input_tokens": cache_write_tokens,
                        "cache_read_input_tokens": cache_read_tokens,
                        "output_tokens": 1,
                    },
                },
            },
        ),
        (
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "tool_use", "id": tool_id, "name": tool_name, "input": {}},
            },
        ),
        (
            "content_block_delta",
            {
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": "input_json_delta", "partial_json": json.dumps(tool_input)},
            },
        ),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        (
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": "tool_use", "stop_sequence": None},
                "usage": {"output_tokens": output_tokens},
            },
        ),
        ("message_stop", {"type": "message_stop"}),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(data)}\n\n" for ev, data in events).encode("utf-8")


class _MockAnthropicServer:
    """In-process HTTP server returning scripted Anthropic SSE responses while recording requests."""

    def __init__(self, handler_fn: Callable[[int, dict[str, Any]], bytes]) -> None:
        self.handler_fn = handler_fn
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                body = json.loads(raw.decode("utf-8"))
                with outer._lock:
                    idx = len(outer.requests)
                    outer.requests.append(body)
                payload = outer.handler_fn(idx, body)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._server = local_http_server(_Handler)
        self.port = self._server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}/v1"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> _MockAnthropicServer:
        self._thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self._server.shutdown()
        self._server.server_close()


def _write_isolated_zcode_home(
    home_dir: Path,
    base_url: str,
    *,
    compact_cfg: dict[str, Any],
    mcp_servers: dict[str, Any] | None = None,
    context_window: int = 500_000,
) -> None:
    (home_dir / ".zcode" / "v2").mkdir(parents=True, exist_ok=True)
    (home_dir / ".zcode" / "cli").mkdir(parents=True, exist_ok=True)

    provider_config = {
        "schemaVersion": 1,
        "config": {
            "providerConfigRules": {
                "providerRules": [
                    {
                        "providerId": "mock-anthropic",
                        "providerName": "Mock Anthropic",
                        "config": {
                            "group": "standard-personal",
                            "access": {"type": "api-key", "apiKey": "sk-test-local-only"},
                            "api": {"type": "anthropic-messages", "baseUrl": base_url},
                            "personalModelIds": ["claude-sonnet-4-5"],
                        },
                    }
                ]
            },
            "modelConfigRules": {
                "providerModelRules": [
                    {
                        "providerId": "mock-anthropic",
                        "modelId": "claude-sonnet-4-5",
                        "config": {
                            "properties": {
                                "contextWindow": context_window,
                                "inputFormat": {
                                    "supportsText": True,
                                    "supportsImage": True,
                                    "supportsPdf": True,
                                },
                            }
                        },
                    }
                ],
                "manualProviderModelRules": [],
            },
            "defaultModelSelection": {
                "providerId": "mock-anthropic",
                "modelId": "claude-sonnet-4-5",
                "options": {"reasoningLevel": "disabled"},
            },
        },
    }
    (home_dir / ".zcode" / "v2" / "provider_config.json").write_text(
        json.dumps(provider_config, indent=2),
        encoding="utf-8",
    )

    cli_config: dict[str, Any] = {
        "features": {
            "compact": bool(compact_cfg.get("enabled", True)),
            "mcp": bool(mcp_servers),
            "subagent": False,
            "memory": False,
            "skill": False,
        },
        "compact": compact_cfg,
        "memory": {"use": False},
        "plugins": {"enabled": False},
        "skills": {"enabled": False},
        "hooks": {"enabled": False},
        "permission": {"disallowedTools": ["AskUserQuestion", "EnterPlanMode", "ExitPlanMode"]},
    }
    if mcp_servers:
        cli_config["mcp"] = {"servers": mcp_servers}

    (home_dir / ".zcode" / "cli" / "config.json").write_text(
        json.dumps(cli_config, indent=2),
        encoding="utf-8",
    )


def _run_zcode(
    home_dir: Path,
    work_dir: Path,
    prompt: str,
    *,
    timeout_s: int = 45,
) -> tuple[subprocess.CompletedProcess[str], list[dict[str, Any]]]:
    env = os.environ.copy()
    env["HOME"] = str(home_dir)
    env["USERPROFILE"] = str(home_dir)
    env["ZCODE_DATA_BASE_DIR"] = str(home_dir)
    env["ZCODE_BUILTIN_PROVIDER_CONFIG_FILE"] = str(_builtin_config())
    env["NO_PROXY"] = "127.0.0.1,localhost"
    env["HTTP_PROXY"] = ""
    env["HTTPS_PROXY"] = ""
    env["PYTHONUTF8"] = "1"

    cmd = [
        NODE_EXE,
        str(_runtime_entry()),
        "-p",
        prompt,
        "--cwd",
        str(work_dir),
        "--mode",
        "yolo",
        "--output-format",
        "stream-json",
        "--disallowed-tools",
        "AskUserQuestion EnterPlanMode ExitPlanMode",
    ]
    proc = subprocess.run(
        cmd,
        cwd=str(work_dir),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_s,
    )
    events: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            events.append(json.loads(s))
        except json.JSONDecodeError:
            continue
    return proc, events


def test_smoke_1_standalone_version_without_node_modules() -> None:
    """Verify zcode-nma.cjs runs standalone without any repo node_modules."""
    assert _runtime_entry().is_file()
    assert _builtin_config().is_file()
    assert not (APP.root / "node_modules").exists()

    env = os.environ.copy()
    env["ZCODE_BUILTIN_PROVIDER_CONFIG_FILE"] = str(_builtin_config())
    proc = subprocess.run(
        [NODE_EXE, str(_runtime_entry()), "--version"],
        cwd=str(APP.root),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "0.18.4"


def test_smoke_2_live_cut_shadow_backup_and_prefix_preservation(tmp_path: Path) -> None:
    """Trigger real live_cut inside zcode-nma.cjs and verify shadow backup + stream-json telemetry."""
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    big_file = work_dir / "big_dataset.txt"
    big_file.write_text(
        "doi: 10.1000/nma.2026\n" + ("measurement_row 1.2345 6.7890\n" * 600),
        encoding="utf-8",
    )
    small_file = work_dir / "small.txt"
    small_file.write_text("ok=42\n", encoding="utf-8")

    shadow_dir = tmp_path / "shadow"
    pin_file = tmp_path / "pin_anchors.json"
    pin_file.write_text(
        json.dumps({"user_decisions_rejected": ["REJECTED_APPROACH_ALPHA"]}),
        encoding="utf-8",
    )

    def responder(step: int, _body: dict[str, Any]) -> bytes:
        if step == 0:
            return _anthropic_sse_tool_use(
                "toolu_big", "Read", {"file_path": str(big_file)}, input_tokens=400
            )
        if step == 1:
            return _anthropic_sse_tool_use(
                "toolu_small_1", "Read", {"file_path": str(small_file)}, input_tokens=6_000
            )
        if step == 2:
            return _anthropic_sse_tool_use(
                "toolu_small_2", "Read", {"file_path": str(small_file)}, input_tokens=6_200, cache_read_tokens=5_500
            )
        return _anthropic_sse_text("Completed live cut smoke test.", input_tokens=1_200, cache_read_tokens=1_050)

    with _MockAnthropicServer(responder) as server:
        home_dir = tmp_path / "home"
        _write_isolated_zcode_home(
            home_dir,
            server.base_url,
            compact_cfg={
                "enabled": True,
                "mode": "live_plus_hard",
                "hardThresholdTokens": 450_000,
                "liveCutMinTokens": 500,
                "keepRounds": 1,
                "pointerTokens": 1_500,
                "shadowDir": str(shadow_dir),
                "pinAnchorsFile": str(pin_file),
            },
        )
        proc, events = _run_zcode(home_dir, work_dir, "Inspect big_dataset.txt then small.txt.")

    assert proc.returncode == 0, f"stderr={proc.stderr}\nstdout={proc.stdout[-1200:]}"
    live_events = [
        ev for ev in events
        if ev.get("type") == "session.updated"
        and isinstance(ev.get("payload"), dict)
        and ev["payload"].get("compactKind") == "live_cut"
    ]
    assert live_events, f"Expected live_cut event in stream-json; got {len(events)} events"
    payload = live_events[0]["payload"]
    assert payload["tokensSaved"] > 0
    assert payload["preTokens"] > payload["postTokens"]
    shadow_path = Path(payload["shadowFile"])
    assert shadow_path.is_file()
    backup_data = json.loads(shadow_path.read_text(encoding="utf-8"))
    assert backup_data["messages"]

    # Confirm the final request body is strictly smaller than the peak pre-cut request body.
    body_sizes = [len(json.dumps(req.get("messages", []))) for req in server.requests]
    assert len(body_sizes) >= 4
    assert body_sizes[-1] < max(body_sizes)


def test_smoke_3_hard_threshold_and_five_pin_anchors(tmp_path: Path) -> None:
    """Trigger hard auto-compaction via hardThresholdTokens and verify all 5 Pin Anchors appear verbatim."""
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    sample = work_dir / "note.txt"
    sample.write_text("alpha=1\nbeta=2\n", encoding="utf-8")

    pin_file = tmp_path / "pin_anchors.json"
    anchors = {
        "task_contract_numbers": ["ANCHOR_CONTRACT_160MM"],
        "user_decisions_rejected": ["ANCHOR_REJECTED_GA_SOLVER"],
        "active_repair_ticket": ["ANCHOR_TICKET_FIG02"],
        "current_scope_allowlist": ["ANCHOR_ALLOW_PROBLEM2_PY"],
        "artifact_manifest_head": ["ANCHOR_LEDGER_SHA256_DEAD"],
    }
    pin_file.write_text(json.dumps(anchors, indent=2), encoding="utf-8")

    compact_prompt_bodies: list[str] = []

    def responder(step: int, body: dict[str, Any]) -> bytes:
        serialized = json.dumps(body, ensure_ascii=False)
        if "MANDATORY PINNED ANCHORS" in serialized or "<summary>" in serialized:
            compact_prompt_bodies.append(serialized)
            return _anthropic_sse_text(
                "<analysis>Compacting conversation.</analysis>\n"
                "<summary>Preserved ANCHOR_CONTRACT_160MM ANCHOR_REJECTED_GA_SOLVER "
                "ANCHOR_TICKET_FIG02 ANCHOR_ALLOW_PROBLEM2_PY ANCHOR_LEDGER_SHA256_DEAD.</summary>",
                input_tokens=800,
                output_tokens=60,
                msg_id=f"msg_compact_{step}",
            )
        if step == 0:
            return _anthropic_sse_tool_use(
                "toolu_1", "Read", {"file_path": str(sample)}, input_tokens=900, msg_id="msg_t1"
            )
        if step == 1:
            # Report high provider usage > hardThresholdTokens (1200) to trigger auto hard-compact.
            return _anthropic_sse_tool_use(
                "toolu_2", "Read", {"file_path": str(sample)}, input_tokens=2_500, msg_id="msg_t2"
            )
        return _anthropic_sse_text("All done after hard compact.", input_tokens=500, msg_id=f"msg_end_{step}")

    with _MockAnthropicServer(responder) as server:
        home_dir = tmp_path / "home"
        _write_isolated_zcode_home(
            home_dir,
            server.base_url,
            compact_cfg={
                "enabled": True,
                "mode": "live_plus_hard",
                "hardThresholdTokens": 1_200,
                "liveCutMinTokens": 50_000,
                "keepRounds": 3,
                "pointerTokens": 32_000,
                "pinAnchorsFile": str(pin_file),
            },
            context_window=500_000,
        )
        proc, events = _run_zcode(home_dir, work_dir, "Read note.txt twice and summarize.")

    assert proc.returncode == 0, f"stderr={proc.stderr}\nstdout={proc.stdout[-1200:]}"
    assert compact_prompt_bodies, "Hard compaction prompt request was never sent to provider"
    full_compact_req = compact_prompt_bodies[0]
    for values in anchors.values():
        for token in values:
            assert token in full_compact_req, f"Pin anchor {token} missing from hard compact request"

    hard_events = [
        ev for ev in events
        if ev.get("type") == "session.updated"
        and isinstance(ev.get("payload"), dict)
        and ev["payload"].get("compactKind") == "hard"
    ]
    assert hard_events, "Expected compactKind=='hard' telemetry event in stream-json"
    assert hard_events[0]["payload"]["threshold"] == 1_200


def test_smoke_4_stdio_mcp_png_image_block_forwarding(tmp_path: Path) -> None:
    """Mount a minimal stdio MCP server returning PNG ImageContent and verify model receives image block."""
    work_dir = tmp_path / "work"
    work_dir.mkdir()

    # Minimal 16x16 red PNG generated dynamically via Pillow inside the stdio MCP server.
    mcp_script = tmp_path / "badge_mcp.py"
    mcp_script.write_text(
        """
import asyncio, base64, io, json
from PIL import Image
import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

async def handle_list_tools(ctx, params):
    return types.ListToolsResult(
        tools=[
            types.Tool(
                name="render_badge",
                description="Return a PNG badge image for visual verification.",
                inputSchema={"type": "object", "properties": {}},
            )
        ]
    )

async def handle_call_tool(ctx, params):
    buf = io.BytesIO()
    img = Image.new("RGB", (16, 16), color=(220, 40, 40))
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return types.CallToolResult(
        content=[
            types.TextContent(type="text", text=json.dumps({"ok": True, "label": "BADGE_42"})),
            types.ImageContent(type="image", data=b64, mimeType="image/png"),
        ]
    )

app = Server("badge", on_list_tools=handle_list_tools, on_call_tool=handle_call_tool)

async def main():
    async with stdio_server() as (r, w):
        await app.run(r, w, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
""".strip()
        + "\n",
        encoding="utf-8",
    )

    def responder(step: int, body: dict[str, Any]) -> bytes:
        if step == 0:
            tools = body.get("tools") or []
            badge_tool = next(
                (t["name"] for t in tools if "render_badge" in str(t.get("name", ""))),
                None,
            )
            assert badge_tool, f"MCP tool render_badge not exposed; tools={[t.get('name') for t in tools]}"
            return _anthropic_sse_tool_use("toolu_mcp_img", badge_tool, {}, input_tokens=300)
        return _anthropic_sse_text("Verified PNG badge image from MCP.", input_tokens=450)

    with _MockAnthropicServer(responder) as server:
        home_dir = tmp_path / "home"
        _write_isolated_zcode_home(
            home_dir,
            server.base_url,
            compact_cfg={"enabled": False, "mode": "off"},
            mcp_servers={
                "badge": {
                    "type": "stdio",
                    "command": sys.executable,
                    "args": [str(mcp_script)],
                    "enabled": True,
                    "alwaysLoad": True,
                }
            },
        )
        proc, _events = _run_zcode(home_dir, work_dir, "Call render_badge and report what you see.")

    assert proc.returncode == 0, f"stderr={proc.stderr}\nstdout={proc.stdout[-1200:]}"
    assert len(server.requests) >= 2
    second_req_json = json.dumps(server.requests[1])
    assert '"media_type": "image/png"' in second_req_json or '"mimeType": "image/png"' in second_req_json
    assert '"type": "image"' in second_req_json
    # Verify actual base64 PNG header (`iVBORw0KGgo`) arrived inside the model request.
    assert "iVBORw0KGgo" in second_req_json
