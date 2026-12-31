"""Unit-filtered stdio MCP server with 8-worker read pool and per-resource write locks."""

from __future__ import annotations

import asyncio
import json
import logging
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Iterable

import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from core.contracts.app_paths import AppPaths
from core.contracts.tool_names import normalize_tool_names, public_tool_name
from core.runner.custom_mcp import workflow_servers
from core.runner.matlab_mcp import solver_server
from core.mcp_bridge.protocol import MAX_TOOLS_PER_UNIT, UNIT_TOOL_ALLOWLIST, ToolSpec, json_result
from core.mcp_bridge.read_memo import ReadMemo
from core.workspace.paths import WorkspacePaths

logger = logging.getLogger(__name__)
READ_POOL_WORKERS = 8
_DEDUPE_TOOL_NAMES = frozenset({
    "mcp_verify_derivation",
    "mcp_check_dimensions",
    "mcp_check_property",
    "mcp_lookup_fact",
    "mcp_search_knowledge",
})
_FILE_MEMO_TOOLS = frozenset({
    "mcp_check_figure",
    "mcp_check_pdf_page",
    "mcp_profile_data",
})


def _file_memo_fingerprint(ctx: "MCPBridgeContext", args: dict[str, Any]) -> str:
    """Attach target file size/mtime so repeated checks are memoized only while files are unchanged."""
    parts: list[str] = []
    for key in ("pdf", "pdf_path", "src", "src_path", "path", "file_path"):
        value = args.get(key)
        if not isinstance(value, str) or not value.strip():
            continue
        raw = value.strip().replace("\\", "/")
        candidates = [ctx.ws.root / raw, ctx.ws.work_dir / raw]
        stat_sig = "missing"
        for cand in candidates:
            try:
                if cand.is_file():
                    st = cand.stat()
                    stat_sig = f"{st.st_size}:{st.st_mtime_ns}"
                    break
            except OSError:
                continue
        parts.append(f"{key}={raw}@{stat_sig}")
    return "|".join(parts)


class MCPBridgeContext:
    """Shared execution context injected into every MCP tool handler."""

    def __init__(
        self,
        *,
        unit: str,
        workspace_root: Path | str,
        app_paths: AppPaths | None = None,
    ) -> None:
        self.unit = unit
        self.ws = WorkspacePaths(workspace_root)
        self.app_paths = app_paths or AppPaths.default()
        self.read_memo = ReadMemo()
        self.seen_papers: set[str] = set()
        self._meta_lock = threading.Lock()
        self._write_locks: dict[str, threading.Lock] = {}

    def lock_for(self, key: str) -> threading.Lock:
        """Return a stable mutex for one logical write target path or ledger key."""
        with self._meta_lock:
            lock = self._write_locks.get(key)
            if lock is None:
                lock = threading.Lock()
                self._write_locks[key] = lock
            return lock


class MCPBridgeServer:
    """Single-process stdio MCP bridge exposing strictly the active unit's allowlisted tools."""

    def __init__(
        self,
        *,
        unit: str,
        workspace_root: Path | str,
        tools: Iterable[ToolSpec],
        app_paths: AppPaths | None = None,
    ) -> None:
        normalized_unit = unit.upper()
        if normalized_unit not in UNIT_TOOL_ALLOWLIST:
            raise ValueError(
                f"Unknown MCP unit {unit!r}; expected one of {sorted(UNIT_TOOL_ALLOWLIST.keys())}"
            )
        self.unit = normalized_unit
        self.allowlist = UNIT_TOOL_ALLOWLIST[self.unit]
        catalog: dict[str, ToolSpec] = {}
        for spec in tools:
            if spec.name in catalog:
                raise RuntimeError(f"Duplicate MCP tool registration: {spec.name}")
            catalog[spec.name] = spec
        missing = [name for name in self.allowlist if name not in catalog]
        if missing:
            raise RuntimeError(f"The following allowlisted MCP tools are not registered: {missing}")
        self._active_tools = {name: catalog[name] for name in self.allowlist}
        self._public_keys = {public_tool_name(self.unit, name): name for name in self.allowlist}
        self.ctx = MCPBridgeContext(unit=self.unit, workspace_root=workspace_root, app_paths=app_paths)
        self._read_pool = ThreadPoolExecutor(max_workers=READ_POOL_WORKERS, thread_name_prefix="mcp-ro")
        self._memo_lock = threading.Lock()
        self._result_memo: dict[str, types.CallToolResult] = {}

        assert len(self._active_tools) <= MAX_TOOLS_PER_UNIT, (
            f"Active tool count {len(self._active_tools)} exceeds hard limit {MAX_TOOLS_PER_UNIT}"
        )

        self.server = Server(
            f"nma-{self.unit.lower()}",
            on_list_tools=self._handle_list_tools,
            on_call_tool=self._handle_call_tool,
        )

    @property
    def active_tool_names(self) -> list[str]:
        """Return the ordered list of exposed tool names for this unit."""
        return list(self._public_keys)

    async def _handle_list_tools(
        self, _ctx: Any, _params: Any
    ) -> types.ListToolsResult:
        return types.ListToolsResult(
            tools=[spec.to_mcp_tool(self.unit) for spec in self._active_tools.values()]
        )

    async def _handle_call_tool(
        self, _ctx: Any, params: types.CallToolRequestParams
    ) -> types.CallToolResult:
        name = params.name
        arguments = dict(params.arguments or {})
        return await self.dispatch_tool(name, arguments)

    async def dispatch_tool(self, name: str, arguments: dict[str, Any]) -> types.CallToolResult:
        """Execute an allowlisted tool on the read pool or serialized write lock."""
        key = self._public_keys.get(normalize_tool_names(name), name)
        spec = self._active_tools.get(key)
        if spec is None:
            return json_result(
                {"ok": False, "error": f"Tool '{name}' is not allowlisted for unit '{self.unit}'."},
                is_error=True,
            )
        public_name = public_tool_name(self.unit, spec.name)
        memo_key = ""
        if spec.name in _DEDUPE_TOOL_NAMES or spec.name in _FILE_MEMO_TOOLS:
            memo_key = spec.name + ":" + json.dumps(arguments, ensure_ascii=False, sort_keys=True, default=str)
            if spec.name in _FILE_MEMO_TOOLS:
                memo_key += "|" + _file_memo_fingerprint(self.ctx, arguments)
            with self._memo_lock:
                cached = self._result_memo.get(memo_key)
            if cached is not None:
                logger.info("MCP duplicate call served from memo: %s", public_name)
                return cached

        def _invoke() -> types.CallToolResult:
            try:
                if spec.is_write:
                    key = spec.lock_key_fn(arguments) if spec.lock_key_fn else f"tool:{spec.name}"
                    with self.ctx.lock_for(key):
                        raw = spec.handler(self.ctx, arguments)
                else:
                    raw = spec.handler(self.ctx, arguments)
            except Exception as exc:
                logger.exception("MCP tool %s failed for unit %s", public_name, self.unit)
                return json_result(
                    {"ok": False, "tool": public_name, "error": f"{exc.__class__.__name__}: {exc}"},
                    is_error=True,
                )
            if isinstance(raw, types.CallToolResult):
                return raw
            if isinstance(raw, dict):
                return json_result(raw, is_error=not bool(raw.get("ok", True)))
            return json_result({"ok": True, "result": raw})

        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(self._read_pool, _invoke)
        if memo_key and not result.is_error:
            with self._memo_lock:
                if len(self._result_memo) >= 512:
                    self._result_memo.clear()
                self._result_memo[memo_key] = result
        return result

    async def run_stdio(self) -> None:
        """Run the MCP server over standard input/output until EOF."""
        try:
            async with stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    self.server.create_initialization_options(),
                )
        finally:
            self.close()

    def close(self) -> None:
        """Release the internal read thread pool."""
        self._read_pool.shutdown(wait=False)


def _discover_registered_tools(unit: str) -> list[ToolSpec]:
    """Load only modules needed before the CLI takes its initial tool snapshot."""
    collected: list[ToolSpec] = []
    modules = {
        "bg_task_tools": ("U2", "U3"),
        "math_verify_tools": ("U2", "U3"),
        "literature_tools": ("U1", "U5"),
        "data_fact_tools": tuple(UNIT_TOOL_ALLOWLIST),
        "latex_build_tools": ("U5",),
        "figure_studio_tools": ("U4", "U5"),
    }
    for module, units in modules.items():
        if unit not in units:
            continue
        mod_name = f"core.mcp_bridge.tools.{module}"
        try:
            mod = __import__(mod_name, fromlist=["get_tool_specs"])
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                f"Required MCP tool module {mod_name} could not be imported; missing {exc.name}."
            ) from exc
        getter = getattr(mod, "get_tool_specs", None)
        if callable(getter):
            collected.extend(getter())
    return collected


def create_bridge_server(
    *,
    unit: str,
    workspace_root: Path | str,
    app_paths: AppPaths | None = None,
    extra_tools: Iterable[ToolSpec] | None = None,
) -> MCPBridgeServer:
    """Instantiate an MCPBridgeServer wired with all registered domain tools filtered for `unit`."""
    specs = _discover_registered_tools(unit.upper())
    if extra_tools:
        specs.extend(extra_tools)
    return MCPBridgeServer(
        unit=unit,
        workspace_root=workspace_root,
        tools=specs,
        app_paths=app_paths,
    )


def build_zcode_mcp_entry(
    *,
    unit: str,
    workspace_root: Path | str,
    python_exe: str | None = None,
    app_paths: AppPaths | None = None,
    include_custom: bool = True,
) -> dict[str, Any]:
    """Build the stage-specific MCP server entries injected into ZCode's isolated cli/config.json."""
    paths = app_paths or AppPaths.default()
    normalized_unit = unit.upper()
    if normalized_unit not in UNIT_TOOL_ALLOWLIST:
        raise ValueError(f"Invalid unit for MCP entry: {unit!r}")
    work_dir = Path(workspace_root) / "work"
    solver = solver_server(paths, work_dir) if normalized_unit == "U3" else None
    custom = workflow_servers(paths, normalized_unit, work_dir) if include_custom else {}
    return {
        **custom,
        **({"matlab": solver} if solver else {}),
        f"nma_{normalized_unit.lower()}": {
            "type": "stdio",
            "command": python_exe or sys.executable,
            "args": [
                "-m",
                "core.mcp_bridge",
                "--unit",
                normalized_unit,
                "--workspace",
                str(Path(workspace_root).resolve()),
            ],
            "cwd": str(paths.root.resolve()),
            "env": {"PYTHONUTF8": "1"},
            "enabled": True,
            "alwaysLoad": True,
            # Long-running tools need explicit headroom: U4 parallel drafting/vision, U5 multi-pass
            # XeLaTeX, and U1/U2/U3 tools such as verify_derivation/search_papers/mcp_wait_task that
            # can exceed the 30s CLI default (mcp_wait_task may wait up to 240s).
            **{
                "timeoutMs": {
                    "U4": 1_800_000,
                    "U5": 420_000,
                }.get(normalized_unit, 300_000)
            },
        }
    }
