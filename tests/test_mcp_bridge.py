"""Unit tests for M3.1 unified narrow stdio MCP bridge framework."""

from __future__ import annotations

import asyncio
import base64
import io
import json
import threading
import time
from pathlib import Path
from typing import Any

import mcp.types as types
import pytest
from PIL import Image

from core.mcp_bridge.protocol import (
    MAX_TOOLS_PER_UNIT,
    UNIT_TOOL_ALLOWLIST,
    ToolSpec,
    image_and_json_result,
)
from core.mcp_bridge.server import MCPBridgeServer, build_zcode_mcp_entry


def test_unit_allowlist_counts_and_strict_filtering(tmp_path: Path) -> None:
    """Verify exact 5-6 tool caps per unit and rejection of unlisted tool calls."""
    expected_counts = {"U1": 5, "U2": 6, "U3": 6, "U4": 5, "U5": 6}
    assert set(UNIT_TOOL_ALLOWLIST.keys()) == set(expected_counts.keys())
    for unit, count in expected_counts.items():
        assert len(UNIT_TOOL_ALLOWLIST[unit]) == count
        assert count <= MAX_TOOLS_PER_UNIT

    all_names = sorted({n for tools in UNIT_TOOL_ALLOWLIST.values() for n in tools})
    dummy_specs = [
        ToolSpec(
            name=name,
            description=f"Dummy {name}",
            input_schema={"type": "object", "properties": {}},
            handler=lambda _ctx, args, n=name: {"ok": True, "tool": n, "args": args},
        )
        for name in all_names
    ]

    for unit, count in expected_counts.items():
        bridge = MCPBridgeServer(unit=unit, workspace_root=tmp_path, tools=dummy_specs)
        try:
            assert len(bridge.active_tool_names) == count
            names = [f"mcp_nma_{unit}_{key[4:]}" for key in UNIT_TOOL_ALLOWLIST[unit]]
            assert bridge.active_tool_names == names
            assert [t.name for t in asyncio.run(bridge._handle_list_tools(None, None)).tools] == names
            assert not asyncio.run(bridge.dispatch_tool(names[0], {})).is_error
            old = f"mcp__nma_{unit.lower()}__{UNIT_TOOL_ALLOWLIST[unit][0]}"
            assert not asyncio.run(bridge.dispatch_tool(old, {})).is_error
            assert asyncio.run(bridge.dispatch_tool(names[0].replace(unit, "U9"), {})).is_error
        finally:
            bridge.close()

    # Calling a U5 tool on a U1 bridge must be rejected.
    u1 = MCPBridgeServer(unit="U1", workspace_root=tmp_path, tools=dummy_specs)
    try:
        res = asyncio.run(u1.dispatch_tool("compile_tex", {}))
        assert res.is_error is True
    finally:
        u1.close()

    with pytest.raises(ValueError):
        MCPBridgeServer(unit="U9", workspace_root=tmp_path, tools=dummy_specs)
    with pytest.raises(ValueError):
        MCPBridgeServer(unit="assistant", workspace_root=tmp_path, tools=dummy_specs)


def test_read_concurrency_write_serialization_and_image_block(tmp_path: Path) -> None:
    """Verify read tools run concurrently, write tools serialize per key, and PNG image blocks encode cleanly."""
    active_reads = 0
    max_concurrent_reads = 0
    read_lock = threading.Lock()

    write_overlap = False
    writing = False

    def ro_handler(_ctx: Any, _args: dict[str, Any]) -> dict[str, Any]:
        nonlocal active_reads, max_concurrent_reads
        with read_lock:
            active_reads += 1
            max_concurrent_reads = max(max_concurrent_reads, active_reads)
        time.sleep(0.08)
        with read_lock:
            active_reads -= 1
        return {"ok": True}

    def wr_handler(_ctx: Any, _args: dict[str, Any]) -> dict[str, Any]:
        nonlocal writing, write_overlap
        if writing:
            write_overlap = True
        writing = True
        time.sleep(0.05)
        writing = False
        return {"ok": True}

    def img_handler(_ctx: Any, _args: dict[str, Any]) -> types.CallToolResult:
        buf = io.BytesIO()
        Image.new("RGB", (8, 8), color=(10, 120, 220)).save(buf, format="PNG")
        return image_and_json_result({"ok": True, "exit_code": 1}, [buf.getvalue()])

    specs = [
        ToolSpec("mcp_lookup_fact", "ro", {"type": "object"}, ro_handler, is_write=False),
        ToolSpec(
            "mcp_render_html_figure",
            "wr",
            {"type": "object"},
            wr_handler,
            is_write=True,
            lock_key_fn=lambda a: str(a.get("out", "default")),
        ),
        ToolSpec("mcp_check_figure", "img", {"type": "object"}, img_handler, is_write=False),
    ]
    registered = {spec.name for spec in specs}
    for name in UNIT_TOOL_ALLOWLIST["U4"]:
        if name not in registered:
            specs.append(ToolSpec(name, name, {"type": "object"}, lambda _ctx, _args: {"ok": True}))
    bridge = MCPBridgeServer(unit="U4", workspace_root=tmp_path, tools=specs)
    try:
        async def _run() -> None:
            await asyncio.gather(*(bridge.dispatch_tool("mcp_lookup_fact", {}) for _ in range(4)))
            await asyncio.gather(
                *(bridge.dispatch_tool("mcp_render_html_figure", {"out": "fig1.pdf"}) for _ in range(3))
            )
            img_res = await bridge.dispatch_tool("mcp_check_figure", {})
            assert len(img_res.content) == 2
            assert isinstance(img_res.content[0], types.TextContent)
            assert json.loads(img_res.content[0].text)["exit_code"] == 1
            assert isinstance(img_res.content[1], types.ImageContent)
            assert img_res.content[1].mime_type == "image/png"
            assert base64.b64decode(img_res.content[1].data).startswith(b"\x89PNG")

        asyncio.run(_run())
        assert max_concurrent_reads >= 2
        assert write_overlap is False
    finally:
        bridge.close()

    cfg = build_zcode_mcp_entry(unit="U4", workspace_root=tmp_path)
    assert "nma_u4" in cfg
    assert cfg["nma_u4"]["type"] == "stdio"
    assert cfg["nma_u4"]["alwaysLoad"] is True


def test_server_rejects_incomplete_required_tool_registry(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="allowlisted MCP tools are not registered"):
        MCPBridgeServer(unit="U2", workspace_root=tmp_path, tools=[])


def test_prompt_names_match_advertised_tools_and_keep_foreign_names():
    from core.mcp_bridge.protocol import UNIT_TOOL_ALLOWLIST, model_tool_names

    for unit, keys in UNIT_TOOL_ALLOWLIST.items():
        for key in keys:
            action = key.removeprefix("mcp_")
            public = f"mcp_nma_{unit}_{action}"
            for spelling in (key, public, f"mcp__nma_{unit.lower()}__{key}", f"mcp__nma_{unit.lower()}__{action}"):
                assert model_tool_names(unit, f"调用 {spelling}()") == f"调用 {public}()"
        assert model_tool_names(unit, "mcp__other__mcp_view_figure") == "mcp__other__mcp_view_figure"
