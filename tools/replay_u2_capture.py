"""Simulate U2 progress detection on captured tool batches, without running any captured command.

From the repository root: python -m tools.replay_u2_capture <capture.zip>
File changes are approximated from fs.jsonl timestamps and sizes, not reconstructed contents.
"""
from __future__ import annotations

import argparse
import json
import re
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

from core.orchestrator.u2_progress import U2Progress
from core.runner.stream_parser import ParsedStreamEvent
from core.runner.zcode_runner import RepeatedToolLoop
from core.workspace.paths import WorkspacePaths


def _records(archive: ZipFile, name: str):
    with archive.open(name) as stream:
        for raw in stream:
            if raw.strip():
                yield json.loads(raw)


def _file_changes(archive: ZipFile):
    changes = []
    for row in _records(archive, "run/fs.jsonl"):
        for item in row["changed"]:
            rel = item["path"].replace("\\", "/")
            if not re.fullmatch(r"work/reports/(?:models/)?[a-zA-Z0-9_-]+\.(?:json|md)", rel):
                continue
            deleted = item["event"] == "deleted"
            stamp = datetime.fromisoformat(row["ts"]).timestamp()
            if not deleted and item.get("mtime"):
                stamp = float(item["mtime"])
            changes.append((stamp, rel[5:], int(item.get("size") or 0), deleted))
    return sorted(changes)


def _replay(archive, name, sid, role, changes, ws):
    log_dir = name.partition("/rollout/")[0] + "/log/"
    completed = {}
    for member in archive.namelist():
        if member.startswith(log_dir) and member.endswith(".jsonl"):
            for row in _records(archive, member):
                if row.get("sessionId") == sid and row.get("event") in ("tool.call.completed", "tool.call.failed"):
                    completed[row["toolCallId"]] = row["timestamp"]

    cursor = 0

    def advance(timestamp):
        nonlocal cursor
        now = datetime.fromisoformat(timestamp).timestamp()
        while cursor < len(changes) and changes[cursor][0] <= now:
            stamp, rel, size, deleted = changes[cursor]
            cursor += 1
            path = ws.ensure_within_work(rel)
            if deleted:
                path.unlink(missing_ok=True)
            else:
                # Use synthetic bytes only. Never extract or execute archived files.
                path.write_text(f"{stamp} {size}" if size else "", encoding="utf8")

    counts = Counter()
    requests = batches = 0
    trigger = None
    monitor = None
    for row in _records(archive, name):
        if row.get("sessionId") != sid:
            continue
        requests += 1
        if monitor is None:
            advance(row["startedAt"])
            monitor = U2Progress(ws, judge=role == "U2:judge")
        calls = (row.get("response") or {}).get("toolCalls") or []
        counts.update(t["name"] for t in calls)
        if not calls or trigger:
            continue
        ids = [t["id"] for t in calls]
        for call in calls:
            monitor.observe(ParsedStreamEvent(
                kind="tool", raw_type="tool.updated", tool_name=call["name"],
                raw={"payload": {"kind": "scheduled", "toolCallId": call["id"], "input": call.get("input")}},
            ))
        # The capture lacks batch events. Group calls from the same response.
        timestamp = max(completed.get(k, row["completedAt"]) for k in ids)
        advance(timestamp)
        batches += 1
        try:
            monitor.observe(ParsedStreamEvent(
                kind="tool", raw_type="tool.updated", raw={"payload": {"kind": "batch", "toolCallIds": ids}},
            ))
        except RepeatedToolLoop as exc:
            trigger = {"batch": batches, "request": requests, "at": timestamp, "reason": str(exc)}
    return {"session": sid[:13], "role": role, "requests": requests, "tools": dict(counts), "trigger": trigger}


def replay(path: Path) -> list[dict]:
    results = []
    with ZipFile(path) as archive:
        changes = _file_changes(archive)
        sessions = {r["session_id"]: r["role"] for r in _records(archive, "run/steps_raw.jsonl")
                    if r["unit"] == "U2" and r["event_kind"] == "model_step"}
        for sid, role in sessions.items():
            name = next((n for n in archive.namelist() if n.endswith(f"/rollout/model-io-{sid}.jsonl")), None)
            if not name:
                results.append({"session": sid[:13], "role": role, "error": "missing model rollouts"})
                continue
            with tempfile.TemporaryDirectory(prefix="nma-u2-replay-") as tmp:
                ws = WorkspacePaths(tmp)
                ws.ensure_dirs()
                results.append(_replay(archive, name, sid, role, changes, ws))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    print(json.dumps(replay(parser.parse_args().capture), ensure_ascii=False, indent=2))
