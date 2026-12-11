"""CLI entrypoint: `python -m core.mcp_bridge --unit <U1..U5|assistant> --workspace <ws>`."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from core.mcp_bridge.server import create_bridge_server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run unit-scoped stdio MCP bridge.")
    parser.add_argument("--unit", required=True, help="Target unit: U1, U2, U3, U4, U5, or assistant")
    parser.add_argument("--workspace", required=True, help="Absolute path to the project workspace root")
    args = parser.parse_args(argv)

    bridge = create_bridge_server(unit=args.unit, workspace_root=Path(args.workspace))
    asyncio.run(bridge.run_stdio())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
