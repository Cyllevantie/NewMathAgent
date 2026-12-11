"""Tests for DepGraphManager SHA256 hashing and BFS dirty-subgraph derivation."""

from __future__ import annotations

from pathlib import Path

from core.orchestrator.dep_graph import DepGraphManager, default_problem_dep_graph
from core.workspace.paths import WorkspacePaths


def test_dep_graph_bfs_marks_only_q2_chain_dirty_and_locks_q1_q3(tmp_path: Path) -> None:
    """Modifying model:q2 must dirty only Q2 model/code/fig/tex + abstract while locking Q1 and Q3."""
    ws = WorkspacePaths(tmp_path / "ws_dg")
    ws.ensure_dirs("standalone_pdf")
    mgr = DepGraphManager(ws)
    graph = default_problem_dep_graph(problem_count=3)
    mgr.save(graph)

    (ws.models_dir / "q2.md").write_text("# Q2 Model\nMILP formulation.\n", encoding="utf-8")
    refreshed = mgr.refresh_hashes(["model:q2"])
    assert refreshed.nodes["model:q2"].hash.startswith("sha256:")

    dirty, locked = mgr.dirty_subgraph(["model:q2"])
    assert dirty == ["model:q2", "code:q2", "fig:q2_main", "tex:q2", "tex:abstract"]
    assert "model:q1" in locked and "code:q1" in locked and "fig:q1_main" in locked
    assert "model:q3" in locked and "code:q3" in locked
    assert "shared:contract" in locked

    paths = mgr.paths_for_nodes(dirty)
    assert "reports/models/q2.md" in paths
    assert "figures/gen_fig_q2_main.py" in paths
