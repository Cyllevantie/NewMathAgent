#!/usr/bin/env python3
"""Launch an MCP stdio server through uvx with a package-index fallback.

The wrapper keeps the MCP stdio stream clean: all of its own messages go to
stderr.  It first installs the pinned package with the default index (PyPI);
if that fails, it retries the Tsinghua mirror.  Only after a successful
install does it exec the server, so a failed download cannot emit partial
protocol output.

Usage:
    python runtime/mcp/launch_uvx.py \
        --package arxiv-mcp-server==0.8.2 \
        --entry arxiv-mcp-server \
        -- --storage-path runtime/mcp/arxiv-papers
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from collections.abc import Sequence

DEFAULT_MIRROR = "https://pypi.tuna.tsinghua.edu.cn/simple"


def _base_command(uvx: str, package: str, with_packages: Sequence[str],
                  index: str | None) -> list[str]:
    command = [uvx]
    if index:
        command += ["--default-index", index]
    command += ["--from", package]
    for dependency in with_packages:
        command += ["--with", dependency]
    return command


def _install(uvx: str, package: str, with_packages: Sequence[str],
             index: str | None) -> subprocess.CompletedProcess:
    """Download/resolve the package without starting the MCP server."""
    command = _base_command(uvx, package, with_packages, index)
    command += ["python", "-c", "import sys"]
    return subprocess.run(
        command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace",
    )


def _server_command(uvx: str, package: str, with_packages: Sequence[str],
                    index: str | None, entry: str,
                    server_args: Sequence[str]) -> list[str]:
    command = _base_command(uvx, package, with_packages, index)
    command += [entry, *server_args]
    return command


def _tail(text: str, limit: int = 800) -> str:
    text = (text or "").strip()
    return text[-limit:] if len(text) > limit else text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True,
                        help="uvx --from package spec, e.g. name==version")
    parser.add_argument("--entry", required=True,
                        help="console script/entry point to run")
    parser.add_argument("--with", dest="with_packages", action="append",
                        default=[], help="extra uvx --with dependency")
    parser.add_argument("--mirror", default=os.environ.get("FMA_MCP_MIRROR", DEFAULT_MIRROR),
                        help="fallback package index")
    parser.add_argument("--label", default="", help="stderr log prefix")
    parser.add_argument("server_args", nargs=argparse.REMAINDER,
                        help="server args after --")
    args = parser.parse_args(argv)

    server_args = list(args.server_args)
    if server_args and server_args[0] == "--":
        server_args = server_args[1:]

    uvx = shutil.which("uvx")
    if not uvx:
        print("[mcp] uvx not found; install uv or disable config/mcp/literature.json",
              file=sys.stderr)
        return 2

    prefix = f"[mcp:{args.label}] " if args.label else "[mcp] "
    attempts = [(None, "PyPI"), (args.mirror, "mirror")]
    installed = False
    selected_index: str | None = None
    for index, label in attempts:
        result = _install(uvx, args.package, args.with_packages, index)
        if result.returncode == 0:
            installed = True
            selected_index = index
            if index:
                print(prefix + f"using fallback index {index}", file=sys.stderr)
            break
        detail = _tail(result.stderr)
        print(prefix + f"{label} install failed (rc={result.returncode})", file=sys.stderr)
        if detail:
            print(prefix + detail, file=sys.stderr)

    if not installed:
        print(prefix + "package install failed on both indexes; "
              "stage falls back to WebSearch/public APIs", file=sys.stderr)
        return 2

    command = _server_command(
        uvx, args.package, args.with_packages, selected_index,
        args.entry, server_args,
    )
    return subprocess.run(command).returncode


if __name__ == "__main__":
    raise SystemExit(main())
