"""Tests for VersionStore, intervention ledger, FocusPatchEngine, assistant MCP (5 tools), and API hooks."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.mcp_bridge.server import create_bridge_server
from core.orchestrator.dep_graph import DepGraphManager, default_problem_dep_graph
from core.patch.assistant import WorkspaceAssistant
from core.patch.focus_patch import FocusPatchEngine, RevisionMismatchError
from core.patch.intervention import load_decisions, record_intervention
from core.patch.versions import VersionStore
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths


def _seed_two_question_workspace(ws: WorkspacePaths) -> None:
    ws.ensure_dirs()
    (ws.reports_dir / "TASK_CONTRACT.json").write_text(
        json.dumps({"contest_profile": {"template": "cumcm", "lang": "zh", "page_width_mm": 160.0}}),
        encoding="utf-8",
    )
    (ws.models_dir / "q1.md").write_text("# Q1 Model v1\n", encoding="utf-8")
    (ws.models_dir / "q2.md").write_text("# Q2 Model v1\n", encoding="utf-8")
    (ws.code_dir / "problem_1.py").write_text("print('Q1_OK')\n", encoding="utf-8")
    (ws.code_dir / "problem_2.py").write_text("print('Q2_OK')\n", encoding="utf-8")
    (ws.results_dir / "q1.json").write_text(json.dumps({"val": 10}), encoding="utf-8")
    (ws.results_dir / "q2.json").write_text(json.dumps({"val": 20}), encoding="utf-8")
    (ws.paper_sections_dir / "5_problem1.tex").write_text("Q1 original.\n", encoding="utf-8")
    (ws.paper_sections_dir / "5_problem2.tex").write_text("Q2 original.\n", encoding="utf-8")
    (ws.paper_dir / "blocks").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "blocks" / "abstract.tex").write_text("Abstract v1.\n", encoding="utf-8")

    # Data figure generator script for Q2 that produces a clean >=10pt PDF via pymupdf at 0 LLM cost.
    (ws.figures_dir / "gen_fig_q2_main.py").write_text(
        "import json\n"
        "from pathlib import Path\n"
        "import pymupdf\n"
        "data = json.loads(Path('results/q2.json').read_text(encoding='utf-8'))\n"
        "doc = pymupdf.open()\n"
        "page = doc.new_page(width=453.5, height=220)\n"
        "page.insert_text((40, 80), f\"Q2 Metric: {data['val']}\", fontsize=11)\n"
        "Path('figures').mkdir(exist_ok=True)\n"
        "doc.save('figures/fig_q2_main.pdf')\n"
        "doc.close()\n",
        encoding="utf-8",
    )

    graph = default_problem_dep_graph(2)
    mgr = DepGraphManager(ws)
    mgr.save(graph)
    mgr.refresh_hashes()


def test_version_store_snapshot_and_atomic_undo(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_ver")
    ws.ensure_dirs()
    existing = ws.models_dir / "q2.md"
    existing.write_text("BEFORE_V1", encoding="utf-8")

    store = VersionStore(ws)
    snap = store.create_snapshot("p_001", ["reports/models/q2.md", "reports/models/q2_extra.md"], label="test")
    assert snap.snapshot_dir.is_dir()

    existing.write_text("AFTER_V2", encoding="utf-8")
    extra = ws.models_dir / "q2_extra.md"
    extra.write_text("NEW_FILE", encoding="utf-8")

    res = store.undo_patch("p_001")
    assert res.ok is True
    assert existing.read_text(encoding="utf-8") == "BEFORE_V1"
    assert not extra.exists()
    assert len(store.list_snapshots()) == 1


def test_intervention_splits_accepted_rejected_and_updates_pin_anchors(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_int")
    ws.ensure_dirs()

    entry = record_intervention(
        ws,
        unit="U2",
        scope=["model:q2"],
        user_raw_text="不要用遗传算法，改用 MILP 整数规划；保留 Q1 思路",
    )
    assert any("遗传算法" in r for r in entry.rejected)
    assert any("MILP" in a for a in entry.accepted)
    assert len(load_decisions(ws).entries) == 1

    anchors = json.loads(ws.pin_anchors_json.read_text(encoding="utf-8"))
    assert any("遗传算法" in line for line in anchors["user_decisions_rejected"])


def test_focus_patch_revision_guard_zero_token_fig_and_q1_isolation(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_fp")
    _seed_two_question_workspace(ws)

    fpe = FocusPatchEngine(ws)
    proposal = fpe.propose(["model:q2"], instruction="Switch Q2 to MILP")
    assert "model:q2" in proposal.dirty_nodes
    assert "code:q2" in proposal.dirty_nodes
    assert "fig:q2_main" in proposal.dirty_nodes
    assert "tex:q2" in proposal.dirty_nodes
    assert "model:q1" in proposal.locked_nodes
    assert "code:q1" in proposal.locked_nodes
    assert "fig:q2_main" in proposal.zero_token_fig_candidates

    # Mutating a tracked file invalidates proposal_revision (race protection).
    (ws.models_dir / "q2.md").write_text("# Concurrent edit\n", encoding="utf-8")
    with pytest.raises(RevisionMismatchError):
        fpe.execute(
            target_nodes=["model:q2"],
            instruction="Switch Q2 to MILP",
            expected_revision=proposal.proposal_revision,
        )

    # Fresh proposal -> execute with 0-token figure rerun (U4 must NOT be invoked!).
    proposal2 = fpe.propose(["model:q2"], instruction="Switch Q2 to MILP")
    ran_units: list[str] = []

    def scoped_runner(unit_id: str, scope: list[str], locked: list[str], instr: str) -> bool:
        ran_units.append(unit_id)
        if unit_id == "U2":
            (ws.models_dir / "q2.md").write_text("# Q2 Model MILP\n", encoding="utf-8")
        elif unit_id == "U3":
            (ws.results_dir / "q2.json").write_text(json.dumps({"val": 99}), encoding="utf-8")
        elif unit_id == "U5":
            (ws.paper_sections_dir / "5_problem2.tex").write_text("Q2 updated with 99.\n", encoding="utf-8")
        return True

    result = fpe.execute(
        target_nodes=["model:q2"],
        instruction="Switch Q2 to MILP",
        expected_revision=proposal2.proposal_revision,
        unit_executor=scoped_runner,
    )
    assert result.ok is True
    assert "fig:q2_main" in result.zero_token_figures_passed
    assert "U4" not in ran_units
    assert ran_units == ["U2", "U3", "U5"]
    assert (ws.figures_dir / "fig_q2_main.pdf").is_file()
    assert (ws.models_dir / "q1.md").read_text(encoding="utf-8") == "# Q1 Model v1\n"

    # Undo restores Q2 model & section cleanly.
    undo = VersionStore(ws).undo_patch(result.patch_id)
    assert undo.ok is True
    assert (ws.models_dir / "q2.md").read_text(encoding="utf-8") == "# Concurrent edit\n"


def test_assistant_mcp_allowlist_and_isolation_from_production_units(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_mcp")
    _seed_two_question_workspace(ws)

    assistant_srv = create_bridge_server(unit="assistant", workspace_root=ws.root)
    assert assistant_srv.active_tool_names == [
        "propose_focus_patch",
        "remember_decision",
        "rerun_script",
        "undo_patch",
        "tell_task",
    ]
    for prod_unit in ("U1", "U2", "U3", "U4", "U5"):
        prod_srv = create_bridge_server(unit=prod_unit, workspace_root=ws.root)
        assert set(prod_srv.active_tool_names).isdisjoint(set(assistant_srv.active_tool_names))
        prod_srv.close()

    # Exercise propose_focus_patch and rerun_script through MCP dispatch.
    async def _call_all() -> tuple[dict[str, Any], dict[str, Any]]:
        r1 = await assistant_srv.dispatch_tool("propose_focus_patch", {"target_nodes": ["model:q2"], "instruction": "tune"})
        r2 = await assistant_srv.dispatch_tool("rerun_script", {"script_path": "code/problem_2.py"})
        return json.loads(r1.content[0].text), json.loads(r2.content[0].text)

    p1, p2 = asyncio.run(_call_all())
    assistant_srv.close()
    assert p1["ok"] is True and p1["requires_user_confirmation"] is True
    assert p2["ok"] is True and "Q2_OK" in p2["stdout_tail"]


def test_assistant_chat_and_fastapi_workflow_hooks(tmp_path: Path) -> None:
    app_paths = AppPaths(root=tmp_path / "app")
    app = create_app(app_paths)
    client = TestClient(app)

    create_resp = client.post(
        "/api/workspaces",
        json={"name": "Hook Test", "contest": "cumcm", "u1_confirm_mode": "manual"},
    )
    assert create_resp.status_code == 200
    body = create_resp.json()
    pid = (body.get("workspace") or body)["project_id"]
    ws = app.state.workspace_manager.workspace_paths(pid)
    _seed_two_question_workspace(ws)

    # Proposal via FastAPI /focus-patch works out of the box via default hooks.
    fp_resp = client.post(
        f"/api/workspaces/{pid}/focus-patch",
        json={"target_nodes": ["model:q2"], "instruction": "refine Q2", "confirmed": False},
    )
    assert fp_resp.status_code == 200
    assert fp_resp.json()["mode"] == "proposal"
    assert "model:q2" in fp_resp.json()["proposal"]["dirty_nodes"]

    # Status endpoint returns units + snapshots.
    st_resp = client.get(f"/api/workspaces/{pid}/status")
    assert st_resp.status_code == 200
    assert st_resp.json()["project_id"] == pid

    # WorkspaceAssistant mounts assistant-only MCP config and tracks warm session.
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com",
            model_id="claude-sonnet-5",
        )
    )
    seen_mcp: list[dict[str, Any]] = []

    def fake_exec(**kw: Any) -> TurnResult:
        seen_mcp.append(kw["mcp_servers"])
        return TurnResult(0, "asst_s1", ws.tmp_dir / "ha", "custom", "Proposed focus_patch for Q2.", 0.1)

    asst = WorkspaceAssistant(ws, profile, "k", turn_executor=fake_exec)
    reply = asst.chat("把第二问改用 MILP")
    assert reply.ok is True
    assert "nma_assistant" in seen_mcp[0]
