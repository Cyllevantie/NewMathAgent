"""Unit tests for WorkspaceStore unified state facade, health summaries, and chat/memory IO."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.contracts.schemas import DecisionEntry, DecisionsLedger, DepGraph, DepNode
from core.contracts.state_io import CorruptStateFileError
from core.workspace.paths import WorkspacePaths
from core.workspace.store import WorkspaceStore


def test_workspace_store_roundtrip_and_health(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "proj_a")
    ws.ensure_dirs()
    store = WorkspaceStore(ws)

    # Empty workspace starts clean and healthy.
    health = store.health_snapshot()
    assert health.degraded is False
    assert health.corrupt_files == []
    assert health.unreconciled_run is False

    # Roundtrip decisions & dep_graph via store.
    ledger = DecisionsLedger(
        entries=[DecisionEntry(id="dec_1", unit="U2", user_raw_text="采用鲁棒优化", accepted=["采用鲁棒优化"])]
    )
    store.save_decisions(ledger)
    assert len(store.load_decisions().entries) == 1

    graph = DepGraph(nodes={"model:q1": DepNode(paths=["reports/models/q1.md"])})
    store.save_dep_graph(graph)
    assert "model:q1" in store.load_dep_graph().nodes

    # Corrupt ledger is reported as degraded in health_snapshot and fails closed in preflight.
    ws.unit_ledger_json.write_text("{corrupt-json", encoding="utf-8")
    degraded = store.health_snapshot()
    assert degraded.degraded is True
    assert len(degraded.corrupt_files) == 1
    assert degraded.corrupt_files[0].file == "unit_ledger.json"
    with pytest.raises(CorruptStateFileError):
        store.preflight_validate()


def test_workspace_store_chat_history_and_rolling_memory(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "proj_b")
    ws.ensure_dirs()
    store = WorkspaceStore(ws)

    store.append_chat_event({"role": "user", "text": "模型假设能不能放松？"})
    store.append_chat_event({"role": "assistant", "text": "可以放松为线性松弛约束。"})
    hist = store.read_chat_history()
    assert len(hist) == 2
    assert hist[0]["role"] == "user"
    assert hist[1]["role"] == "assistant"
    assert store.read_chat_history(limit=1)[0]["role"] == "assistant"

    # Rolling memory enforces max_chars by dropping oldest epochs.
    for i in range(6):
        store.append_chat_memory_summary(
            epoch_id=f"ep_{i}",
            reason="commit",
            bullets=[f"结论 {i}: " + ("细节" * 40), f"偏好 {i}: 保留深蓝配色"],
            max_chars=450,
        )
    mem = store.read_chat_memory()
    assert len(mem) <= 460
    assert "ep_5" in mem
    assert "ep_0" not in mem

    # Epoch metadata roundtrip + clear.
    store.save_chat_epoch_raw({"epoch_id": "ep_live", "base_unit": "U2"})
    assert store.load_chat_epoch_raw() == {"epoch_id": "ep_live", "base_unit": "U2"}
    store.clear_chat_epoch()
    assert store.load_chat_epoch_raw() is None
