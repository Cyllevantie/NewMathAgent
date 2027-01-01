"""Bounded, read-only evidence search within one NMA session, for a local operator."""
from __future__ import annotations

import argparse
import json
import re
import stat
from pathlib import Path
from typing import Iterator

from core.workspace.paths import WorkspacePaths

_MAX_BYTES = 8 * 1024 * 1024
_FILE = re.compile(r"cut_[0-9a-fA-F-]{36}\.json")


def _visible_lines(payload: object) -> Iterator[tuple[str, int, str]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("messages"), list):
        raise ValueError("Missing message list")
    for msg in payload["messages"]:
        if not isinstance(msg, dict) or msg.get("role") != "tool":
            continue
        content = msg.get("content")
        blocks = content if isinstance(content, list) else [{"type": "text", "text": content}]
        for block in blocks:
            if not isinstance(block, dict) or block.get("type") != "text":
                continue
            text = block.get("text")
            if isinstance(text, str):
                for index, line in enumerate(text.splitlines(), 1):
                    yield str(msg.get("toolCallId", "")), index, line


def search_shadow(ws: WorkspacePaths, session: str, keyword: str, *, card: str | None = None,
                  limit: int = 10) -> dict:
    """Search exact text in visible tool results. No provider calls, recursive scans or writes."""
    if not session.strip() or not keyword.strip() or not 1 <= limit <= 50:
        raise ValueError("Specify session, keyword and a limit between 1 and 50")
    if card is not None and not _FILE.fullmatch(card):
        raise ValueError("Expected a cut UUID filename")
    folder = ws.compact_shadow_for_session(session)
    expected = ws.compact_shadow_segment(session)
    if folder != ws.compact_shadow_dir / expected or ws.ensure_within_workspace(folder) != folder:
        raise ValueError("Unexpected session folder")
    result = {"scanned": 0, "skipped": 0, "truncated": False, "matches": []}
    if not folder.is_dir():
        return result
    for path in sorted(folder.glob("cut_*.json")):
        if not _FILE.fullmatch(path.name) or card is not None and card != path.name:
            continue
        try:
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1 or info.st_size > _MAX_BYTES:
                result["skipped"] += 1
                continue
            with path.open("rb") as stream:
                data = stream.read(_MAX_BYTES + 1)
            if len(data) > _MAX_BYTES:
                raise ValueError("Oversized backup")
            payload = json.loads(data)
            result["scanned"] += 1
            for tool, number, line in _visible_lines(payload):
                start = line.find(keyword)
                if start < 0:
                    continue
                if len(result["matches"]) == limit:
                    result["truncated"] = True
                    return result
                result["matches"].append({"card": path.name, "tool": tool, "line": number,
                                          "text": line[max(0, start - 80):start + 200]})
        except (OSError, ValueError, RecursionError):
            result["skipped"] += 1
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("session")
    parser.add_argument("keyword")
    parser.add_argument("--card")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    print(json.dumps(search_shadow(WorkspacePaths(args.workspace), args.session, args.keyword,
                                   card=args.card, limit=args.limit), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
