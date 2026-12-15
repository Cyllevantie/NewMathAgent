"""Replay only captured U1 tool metadata and results. Never extract, run or fetch captured inputs.

Run from the project root with python -m tools.replay_u1_capture path/to/capture.zip
Tool batches are approximated by model responses. File observations use synthetic versions.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

from core.orchestrator.u1_progress import U1Progress, _GATE, _result_data
from core.runner.stream_parser import ParsedStreamEvent
from core.runner.zcode_runner import RepeatedToolLoop
from core.workspace.paths import WorkspacePaths
from tools.replay_u2_capture import _file_changes, _records


def _events(archive, name, sid):
    turns, results = [], {}
    for row in _records(archive, name):
        if row.get("sessionId") != sid:
            continue
        for msg in (row.get("request") or {}).get("messages") or []:
            if not isinstance(msg, dict) or msg.get("role") != "tool":
                continue
            tool = str(msg.get("toolName") or "").split("__")[-1]
            if tool in ("mcp_search_papers", "mcp_register_citation"):
                results.setdefault(msg.get("toolCallId"), {"content": msg.get("content")})
        turns.append((row["startedAt"], row["completedAt"], (row.get("response") or {}).get("toolCalls") or []))
    log = name.partition("/rollout/")[0] + "/log/"
    completed = {}
    for member in archive.namelist():
        if member.startswith(log) and member.endswith(".jsonl"):
            for row in _records(archive, member):
                if row.get("sessionId") == sid and row.get("event") in ("tool.call.completed", "tool.call.failed"):
                    completed[row["toolCallId"]] = row["timestamp"]
    return turns, results, completed


def _simulate(ws, changes, turns, results, completed):
    cursor = 0
    tools, candidates, queries = Counter(), Counter(), set()
    first = trigger = None
    gate_commands = empty = missing = registered = rejected = 0
    monitor = None

    def advance(at):
        nonlocal cursor
        now = datetime.fromisoformat(at).timestamp()
        while cursor < len(changes) and changes[cursor][0] <= now:
            stamp, name, size, deleted = changes[cursor]
            cursor += 1
            if name == "reports/LITERATURE_LEDGER.json":
                continue
            target = ws.ensure_within_work(name)
            if deleted:
                target.unlink(missing_ok=True)
            else:
                target.write_text(f"{stamp} {size}" if size else "", encoding="utf8")

    for step, (started, finished, calls) in enumerate(turns, 1):
        if not monitor:
            advance(started)
            monitor = U1Progress(ws)
        ids = []
        for call in calls:
            name, args = call["name"].split("__")[-1], call.get("input") or {}
            tools[name] += 1
            ids.append(call["id"])
            result = results.get(call["id"], {})
            data = _result_data(result)
            if name == "mcp_search_papers":
                queries.add(json.dumps(args, sort_keys=True))
                papers = data.get("papers")
                if not isinstance(papers, list):
                    missing += 1
                else:
                    empty += int(not papers)
                    candidates.update(str(p.get("doi") or p["title"]).casefold() for p in papers)
            elif name == "mcp_register_citation":
                if first is None:
                    first = {"request": step, "prior_searches": tools["mcp_search_papers"]}
                if data.get("verified") and isinstance(data.get("total_count"), int):
                    registered += 1
                    # Preserve only the returned ledger size. Do not import captured records as trusted data.
                    count = min(1000, data["total_count"])
                    synthetic = [{"cite_key": str(i), "title": f"record {i}", "verified": True} for i in range(count)]
                    ws.literature_ledger_json.write_text(json.dumps({"entries": synthetic}), encoding="utf8")
                elif data.get("verified") is False:
                    rejected += 1
            elif name == "Bash":
                command = str(args.get("command", ""))
                gate_commands += int(bool(_GATE.search(command)) and "--help" not in command)
            if not trigger:
                for payload in ({"kind": "scheduled", "toolCallId": call["id"], "input": args},
                                {"kind": "result", "toolCallId": call["id"], "result": result}):
                    monitor.observe(ParsedStreamEvent(kind="tool", raw_type="tool.updated", tool_name=call["name"],
                                                      raw={"payload": payload}))
        advance(max((completed.get(x, finished) for x in ids), default=finished))
        if ids and not trigger:
            event = {"kind": "batch", "toolCallIds": ids}
            try:
                monitor.observe(ParsedStreamEvent(kind="tool", raw_type="tool.updated", raw={"payload": event}))
            except RepeatedToolLoop as exc:
                trigger = {"request": step, "searches": tools["mcp_search_papers"], "reason": str(exc)}
    return {
        "requests": len(turns), "tools": dict(tools), "distinct_search_arguments": len(queries),
        "candidate_rows": sum(candidates.values()), "unique_by_doi_or_title": len(candidates),
        "repeated_rows": sum(candidates.values()) - len(candidates), "empty_searches": empty,
        "missing_search_responses": missing, "first_registration": first,
        "verified_calls": registered, "rejected_calls": rejected,
        "shell_commands_mentioning_u1_gate_excluding_help": gate_commands, "first_simulated_stop": trigger,
    }


def replay(path: Path) -> list[dict]:
    sessions = []
    with ZipFile(path) as archive, tempfile.TemporaryDirectory(prefix="nma-u1-replay-") as tmp:
        ws = WorkspacePaths(tmp)
        ws.ensure_dirs()
        changes = _file_changes(archive)
        ids = dict.fromkeys(row["session_id"] for row in _records(archive, "run/steps_raw.jsonl")
                            if row["unit"] == "U1" and row["event_kind"] == "model_step")
        for sid in ids:
            name = next((n for n in archive.namelist() if n.endswith(f"/rollout/model-io-{sid}.jsonl")), None)
            if not name:
                sessions.append({"session": sid[:13], "error": "missing model rollout"})
                continue
            result = _simulate(ws, changes, *_events(archive, name, sid))
            sessions.append({"session": sid[:13], **result})
    return sessions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    print(json.dumps(replay(parser.parse_args().capture), ensure_ascii=False, indent=2))
