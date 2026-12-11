"""MCP bridge tool specification, strict unit allowlists, and native image/JSON response helpers."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

import mcp.types as types

MAX_TOOLS_PER_UNIT = 6

UNIT_TOOL_ALLOWLIST: dict[str, tuple[str, ...]] = {
    "U1": (
        "search_papers",
        "register_citation",
        "web_read",
        "profile_data",
        "search_knowledge",
    ),
    "U2": (
        "verify_derivation",
        "check_dimensions",
        "check_property",
        "search_knowledge",
        "start_bg_task",
        "wait_task",
    ),
    "U3": (
        "start_bg_task",
        "wait_task",
        "kill_task",
        "profile_data",
        "register_result",
        "verify_derivation",
    ),
    "U4": (
        "pick_figure_template",
        "render_html_figure",
        "check_figure",
        "view_figure",
        "lookup_fact",
    ),
    "U5": (
        "search_papers",
        "register_citation",
        "lookup_fact",
        "compile_tex",
        "check_pdf_page",
        "view_figure",
    ),
    "assistant": (
        "propose_focus_patch",
        "remember_decision",
        "rerun_script",
        "undo_patch",
        "tell_task",
    ),
}

for _unit_name, _tools in UNIT_TOOL_ALLOWLIST.items():
    assert 1 <= len(_tools) <= MAX_TOOLS_PER_UNIT, (
        f"Unit {_unit_name} exceeds hard MCP tool cap ({len(_tools)} > {MAX_TOOLS_PER_UNIT})"
    )


@dataclass(frozen=True)
class ToolSpec:
    """Declarative descriptor for one MCP tool handler."""

    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[[Any, dict[str, Any]], types.CallToolResult | dict[str, Any]]
    is_write: bool = False
    lock_key_fn: Callable[[dict[str, Any]], str] | None = None

    def to_mcp_tool(self) -> types.Tool:
        """Convert this descriptor into an MCP Tool definition."""
        return types.Tool(
            name=self.name,
            description=self.description,
            input_schema=self.input_schema,
        )


def json_result(payload: dict[str, Any], *, is_error: bool = False) -> types.CallToolResult:
    """Encode a structured dictionary into a standard MCP TextContent CallToolResult."""
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=json.dumps(payload, ensure_ascii=False))],
        is_error=is_error,
    )


def image_and_json_result(
    payload: dict[str, Any],
    images: Sequence[Path | bytes],
    *,
    mime_type: str = "image/png",
    is_error: bool = False,
) -> types.CallToolResult:
    """Return structured JSON text paired with native base64 MCP ImageContent blocks."""
    blocks: list[types.TextContent | types.ImageContent] = [
        types.TextContent(type="text", text=json.dumps(payload, ensure_ascii=False))
    ]
    for item in images:
        if isinstance(item, Path):
            if not item.is_file():
                continue
            raw = item.read_bytes()
        else:
            raw = bytes(item)
        if not raw:
            continue
        blocks.append(
            types.ImageContent(
                type="image",
                data=base64.b64encode(raw).decode("ascii"),
                mime_type=mime_type,
            )
        )
    return types.CallToolResult(content=blocks, is_error=is_error)
