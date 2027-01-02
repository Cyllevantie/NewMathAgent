"""MCP bridge tool specification, strict unit allowlists, and native image/JSON response helpers."""

from __future__ import annotations

import base64
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

import mcp.types as types

from core.contracts.tool_names import normalize_tool_names, public_tool_name

MAX_TOOLS_PER_UNIT = 6

UNIT_TOOL_ALLOWLIST: dict[str, tuple[str, ...]] = {
    "U1": (
        "mcp_search_papers",
        "mcp_register_citation",
        "mcp_web_read",
        "mcp_profile_data",
        "mcp_search_knowledge",
        "mcp_fetch_background_image",
    ),
    "U2": (
        "mcp_verify_derivation",
        "mcp_check_dimensions",
        "mcp_check_property",
        "mcp_search_knowledge",
        "mcp_start_bg_task",
        "mcp_wait_task",
    ),
    "U3": (
        "mcp_start_bg_task",
        "mcp_wait_task",
        "mcp_kill_task",
        "mcp_profile_data",
        "mcp_register_result",
        "mcp_verify_derivation",
    ),
    "U4": (
        "mcp_pick_figure_template",
        "mcp_render_html_figure",
        "mcp_paperdraw_parallel",
        "mcp_check_figure",
        "mcp_view_figure",
        "mcp_lookup_fact",
    ),
    "U5": (
        "mcp_search_papers",
        "mcp_register_citation",
        "mcp_lookup_fact",
        "mcp_compile_tex",
        "mcp_check_pdf_page",
        "mcp_view_figure",
    ),
}

for _unit_name, _tools in UNIT_TOOL_ALLOWLIST.items():
    assert 1 <= len(_tools) <= MAX_TOOLS_PER_UNIT, (
        f"Unit {_unit_name} exceeds hard MCP tool cap ({len(_tools)} > {MAX_TOOLS_PER_UNIT})"
    )


def model_tool_names(unit: str, text: str) -> str:
    """Qualify the active stage's internal action keys in model instructions."""
    allowed = UNIT_TOOL_ALLOWLIST[unit]
    return re.sub(r"(?<![a-zA-Z0-9_])mcp_[a-z][a-z0-9_]*",
                  lambda m: public_tool_name(unit, m[0]) if m[0] in allowed else m[0],
                  normalize_tool_names(text))


@dataclass(frozen=True)
class ToolSpec:
    """Declarative descriptor for one MCP tool handler."""

    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[[Any, dict[str, Any]], types.CallToolResult | dict[str, Any]]
    is_write: bool = False
    lock_key_fn: Callable[[dict[str, Any]], str] | None = None

    def to_mcp_tool(self, unit: str) -> types.Tool:
        """Convert this descriptor into an MCP Tool definition."""
        return types.Tool(
            name=public_tool_name(unit, self.name),
            description=model_tool_names(unit, self.description),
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
