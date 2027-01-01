"""Check the real shipped CLI with local SSE replies, including deliberately lossy summaries."""
import json
from pathlib import Path

import pytest
from test_zcode_runtime_smoke import (
    _MockAnthropicServer, _anthropic_sse_text, _anthropic_sse_tool_use, _run_zcode, _write_isolated_zcode_home,
)

from core.runner.stream_parser import parse_stream_event


def _probe(root: Path, *, hard=False, broken=False, unit="U3", marker="objective=94171"):
    work, home, shadow = root / "work", root / "home", root / "shadows"
    work.mkdir(parents=True)
    pin_file = root / "pin.json"
    anchors = {
        "task_contract_numbers": ["PAGE_BOUND_160MM"],
        "user_decisions_rejected": ["NO_GA_842"],
        "active_repair_ticket": ["FIX_402"],
        "current_scope_allowlist": ["patch_only_420.py"],
        "artifact_manifest_head": ["manifest_910d"],
    }
    pin_file.write_text("{" if broken else json.dumps(dict(anchors, unit=unit)), encoding="utf8")
    files = [work / name for name in ("old.txt", "recent.txt")]
    files[0].write_text("data 1.2345 6.78\n" * 740 + marker + "\n", encoding="utf8")
    files[1].write_text("keep_recent_724", encoding="utf8")
    summaries = []

    def respond(step, body):
        if hard and "MANDATORY PINNED ANCHORS" in json.dumps(body) and not summaries:
            summaries.append(step)
            return _anthropic_sse_text("<summary>No constraints listed.</summary>", input_tokens=600)
        if step < 2:
            return _anthropic_sse_tool_use("read_" + str(step), "Read", {"file_path": str(files[step])},
                                           input_tokens=2500 if step else 800, msg_id=f"m_{step}")
        return _anthropic_sse_text("done", input_tokens=300)

    with _MockAnthropicServer(respond) as server:
        _write_isolated_zcode_home(home, server.base_url, compact_cfg={
            "mode": "live_plus_hard", "enabled": True, "hardThresholdTokens": 1200 if hard else 450000,
            "liveCutMinTokens": 50000 if hard else 1000, "keepRounds": 1, "pointerTokens": 2000,
            "shadowDir": str(shadow), "pinAnchorsFile": str(pin_file),
        })
        proc, events = _run_zcode(home, work, "Read old.txt then recent.txt.")
    assert proc.returncode == 0, proc.stderr[-500:]
    parsed = [ev for item in events if (ev := parse_stream_event(item))]
    if hard and broken:
        assert any(ev.kind == "compact_failed" for ev in parsed)
        assert not any(ev.compact_kind == "hard" for ev in parsed)
    cuts = [ev.compact_payload for ev in parsed if ev.compact_kind == "live_cut"]
    reasons = [ev.live_cut_skip_reason for ev in parsed if ev.live_cut_skip_reason]
    last = json.dumps(server.requests[-1]["messages"], ensure_ascii=False)
    tokens = [values[0] for values in anchors.values()]
    print(unit, "requests", len(server.requests), "hard_requests", summaries, "pins", sum(x in last for x in tokens),
          "cuts", [(c["preTokens"], c["postTokens"]) for c in cuts], "skip", reasons,
          "shadows", len(list(shadow.rglob("cut_*.json"))), "marker", marker in last)
    return last, cuts, reasons, tokens, summaries, len(server.requests)


def test_bad_anchor_preserves_original_history(tmp_path):
    last, cuts, reasons, _, _, _ = _probe(tmp_path, broken=True)
    assert not cuts and "pin_anchors_unavailable" in reasons
    assert not list((tmp_path / "shadows").rglob("cut_*.json"))
    assert last.count("data 1.2345") >= 735


def test_bad_anchor_blocks_hard_summary(tmp_path):
    last, _, _, _, summaries, count = _probe(tmp_path, hard=True, broken=True)
    assert not summaries and count == 3
    assert last.count("data 1.2345") >= 735


def test_missing_anchors_restored_after_hard_summary(tmp_path):
    last, _, _, pins, summaries, count = _probe(tmp_path, hard=True)
    assert summaries and summaries[0] < count - 1
    assert "No constraints listed." in last
    assert all(x in last for x in pins)


@pytest.mark.parametrize(("unit", "marker"), [
    ("U1", "缺失附件清单甲"), ("U2", "符号定义甲"), ("U3", "objective 94171"),
    ("U4", "图例定位甲"), ("U5", "引用登记甲"),
])
def test_stage_specific_pointer(tmp_path, unit, marker):
    last, cuts, _, pins, _, _ = _probe(tmp_path, unit=unit, marker=marker)
    assert len(cuts) == 1 and marker in last and "keep_recent_724" in last
    assert all(x in last for x in pins) and f"[Live Compact Extract] {unit}" in last
    path = Path(cuts[0]["shadowFile"])
    assert path.name in last and str(path) not in last
    payload = json.loads(path.read_text(encoding="utf8"))
    assert payload["unit"] == unit and payload["rewriteTokens"] > 0
    assert json.dumps(payload["messages"]).count("data 1.2345") >= 735
