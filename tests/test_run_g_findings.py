"""Regression tests for defects observed in run_g (26华中杯A测试3) logs."""

from __future__ import annotations

import json
from pathlib import Path

from core.contracts.schemas import ModelProfile
from core.orchestrator.engine import OrchestratorEngine
from core.runner.zcode_runner import TurnResult
from core.workspace.manager import is_workspace_self_mirror, mirror_deliverables_to_output_dir
from core.workspace.paths import WorkspacePaths
from test_contract_flow import seed_freeze, seed_results
from test_orchestrator_engine import _pass_gate


def test_u3_skips_redundant_robustness_turn_when_freeze_is_already_valid(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    seed_results(ws)
    seed_freeze(ws)
    observed: list[str] = []

    def execute(**kw):
        observed.append(str(kw.get("role_key")))
        if kw.get("read_only"):
            return TurnResult(0, "s", ws.tmp_dir, "custom", '{"status":"PASS","issues":[]}', 0.1)
        return TurnResult(0, "s", ws.tmp_dir, "custom", "U3_READY", 0.1)

    engine = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=execute, gate_runner=_pass_gate)
    outcome = engine.run_unit("U3", confirm_mode="auto", force=True)
    assert outcome.status == "passed", outcome.message
    assert "U3:robustness" not in observed


def test_u3_still_requires_robustness_turn_without_valid_freeze(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    seed_results(ws)
    observed: list[str] = []

    def execute(**kw):
        observed.append(str(kw.get("role_key")))
        if kw.get("role_key") == "U3:robustness":
            seed_freeze(ws)
        if kw.get("read_only"):
            return TurnResult(0, "s", ws.tmp_dir, "custom", '{"status":"PASS","issues":[]}', 0.1)
        return TurnResult(0, "s", ws.tmp_dir, "custom", "U3_READY", 0.1)

    engine = OrchestratorEngine(ws, ModelProfile(), "", turn_executor=execute, gate_runner=_pass_gate)
    outcome = engine.run_unit("U3", confirm_mode="auto", force=True)
    assert outcome.status == "passed", outcome.message
    assert "U3:robustness" in observed


def test_self_mirror_directory_is_detected_and_not_mirrored(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "26_a_3_demo")
    ws.ensure_dirs()
    # The Studio default output_dir is the workspaces root; <output_dir>/<project_id> == ws.root.
    assert is_workspace_self_mirror(ws, str(tmp_path))
    assert not is_workspace_self_mirror(ws, str(tmp_path / "external"))
    try:
        mirror_deliverables_to_output_dir(ws, str(tmp_path))
    except ValueError:
        pass
    else:
        raise AssertionError("self mirror must not run the directory copy")


def test_view_figure_accepts_workspace_relative_page_image(tmp_path: Path) -> None:
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.figure_studio_tools import handle_view_figure

    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    page = ws.tmp_dir / "pdf_pages" / "main_p07.png"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_bytes(b"\x89PNG\r\n\x1a\n")
    ctx = MCPBridgeContext(unit="U5", workspace_root=ws.root)
    by_path = handle_view_figure(ctx, {"path": ".workspace/_tmp/pdf_pages/main_p07.png"})
    assert len(by_path.content) == 2
    by_id = handle_view_figure(ctx, {"fig_id": "main_p07"})
    assert len(by_id.content) == 2


def test_u2_repair_prompt_requires_syncing_all_occurrences() -> None:
    from core.context.prompt_builder import _format_dynamic_tail
    from core.contracts.schemas import BusMessage, RepairIssue, RepairTicket
    from core.orchestrator.message_bus import format_repair_delta_prompt

    ticket = RepairTicket(
        ticket_id="tkt_1", source_unit="u2_gate1", target_unit="U2", summary="judge",
        issues=[RepairIssue(code="X", description="d")], round_index=2,
    )
    cold = _format_dynamic_tail(unit="U2", repair_ticket=ticket)
    assert "Sync rule" in cold and "shared_symbols" in cold
    msg = BusMessage(
        message_id="m1", sender_agent="u2_gate1", recipient_agent="u2_primary", unit="U2",
        kind="repair_ticket", payload={"summary": "fix", "issues": [{"code": "X", "description": "d"}]},
    )
    warm = format_repair_delta_prompt(msg)
    assert "同步要求" in warm and "多个位置" in warm
