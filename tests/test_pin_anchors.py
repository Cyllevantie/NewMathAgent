"""Unit tests for pin_anchors, static-prefix prompt_builder, unit digest budgets, and <=4KB handoff."""

from __future__ import annotations

import json
from pathlib import Path

from core.context.digest import MAX_DIGEST_BYTES, MAX_U2_DIGEST_BYTES, build_unit_digest, load_unit_digest, save_unit_digest
from core.context.handoff import MAX_HANDOFF_BYTES, build_handoff_packet, save_handoff_packet
from core.context.pin_anchors import load_pin_anchors, refresh_pin_anchors
from core.context.prompt_builder import assemble_unit_prompt, prefixes_match
from core.contracts.schemas import (
    ContestProfile,
    DecisionEntry,
    DecisionsLedger,
    DepGraph,
    DepNode,
    ProjectMeta,
    RepairIssue,
    RepairTicket,
)
from core.workspace.paths import WorkspacePaths


def test_pin_anchors_collects_all_five_categories(tmp_path: Path) -> None:
    """Verify refresh_pin_anchors populates all 5 anchor groups cleanly from workspace state."""
    ws = WorkspacePaths(tmp_path / "ws_pin")
    ws.ensure_dirs("standalone_pdf")

    meta = ProjectMeta(
        project_id="ws_pin",
        name="Pin Test",
        contest="cumcm",
        contest_profile=ContestProfile(
            contest_id="cumcm",
            name="CUMCM",
            lang="zh",
            page_width_mm=160.0,
            page_limit=20,
            ai_statement_mode="standalone_pdf",
            code_comment_lang="zh",
        ),
    )
    ws.project_json.write_text(meta.model_dump_json(indent=2), encoding="utf-8")
    ws.task_contract_json.write_text(
        json.dumps({"title": "Optimization Problem", "problem_count": 3, "hard_constraints": ["budget <= 500"]}),
        encoding="utf-8",
    )
    ledger = DecisionsLedger(
        entries=[
            DecisionEntry(
                id="d1",
                unit="U2",
                user_raw_text="Avoid genetic algorithm; use MILP",
                accepted=["Use MILP for Q1"],
                rejected=["Do not use naive GA"],
            )
        ]
    )
    ws.decisions_json.write_text(ledger.model_dump_json(indent=2), encoding="utf-8")
    ws.derivation_ledger_md.write_text("# Derivations\neq_1: x + y = 1\n", encoding="utf-8")
    graph = DepGraph(nodes={"model:q1": DepNode(paths=["reports/models/q1.md"], hash="abcdef1234567890")})
    ws.dep_graph_json.write_text(graph.model_dump_json(indent=2), encoding="utf-8")

    ticket = RepairTicket(
        ticket_id="tk_001",
        source_unit="U4",
        target_unit="U4",
        target_files=["figures/fig1.py"],
        summary="Fix label overlap",
        issues=[RepairIssue(code="OVERLAP", location="fig1", description="Legend clips curve")],
    )

    out_path = refresh_pin_anchors(ws, active_ticket=ticket, scope_allowlist=["work/figures/fig1.py"])
    assert out_path == ws.pin_anchors_json
    loaded = load_pin_anchors(ws)
    assert any("160.0" in x for x in loaded.task_contract_numbers)
    assert any("REJECTED" in x and "naive GA" in x for x in loaded.user_decisions_rejected)
    assert any("tk_001" in x for x in loaded.active_repair_ticket)
    assert loaded.current_scope_allowlist == ["work/figures/fig1.py"]
    assert any("DERIVATION_LEDGER.md" in x for x in loaded.artifact_manifest_head)


def test_prompt_builder_keeps_static_prefix_byte_identical_and_caps_snapshot(tmp_path: Path) -> None:
    """Verify volatile metadata sits strictly in dynamic tail and workspace snapshot obeys 160-file cap."""
    ws = WorkspacePaths(tmp_path / "ws_prompt")
    ws.ensure_dirs("in_paper")
    for idx in range(175):
        (ws.code_dir / f"script_{idx:03d}.py").write_text(f"x = {idx}\n", encoding="utf-8")

    p1 = assemble_unit_prompt(
        ws,
        unit="U3",
        unit_skill_text="# U3 Solve\nExecute solver scripts.",
        task_instruction="Solve Q1",
        runtime_metadata={"driver_pid": 1001, "timestamp": "2026-12-11T10:00:00Z"},
    )
    p2 = assemble_unit_prompt(
        ws,
        unit="U3",
        unit_skill_text="# U3 Solve\nExecute solver scripts.",
        task_instruction="Repair Q2 ticket",
        runtime_metadata={"driver_pid": 9999, "timestamp": "2026-12-11T10:05:00Z"},
    )
    assert prefixes_match(p1, p2)
    assert p1.snapshot_file_count <= 160
    assert p1.snapshot_truncated is True
    assert "driver_pid" not in p1.static_prefix
    assert "driver_pid: 9999" in p2.dynamic_tail


def test_digest_and_handoff_strict_byte_budgets(tmp_path: Path) -> None:
    """Keep U2 complete while retaining the ordinary 6 KiB digest and 4 KiB packet limits."""
    ws = WorkspacePaths(tmp_path / "ws_budget")
    ws.ensure_dirs("in_paper")
    (ws.reports_dir / "DERIVATION_LEDGER.md").write_text("eq_1: a = b\n", encoding="utf-8")

    huge_digest = build_unit_digest(
        unit="U2",
        status="completed",
        methods_by_question={f"Q{i}": "Detailed method " + ("X" * 600) for i in range(25)},
        open_risks=["Risk " + ("R" * 400) for _ in range(30)],
        notes="N" * 4000,
    )
    digest_path = save_unit_digest(ws, "U2", huge_digest)
    assert MAX_DIGEST_BYTES < digest_path.stat().st_size <= MAX_U2_DIGEST_BYTES
    assert load_unit_digest(ws, "U2") == huge_digest
    assert len(huge_digest["methods_by_question"]) == 25
    assert len(huge_digest["open_risks"]) == 30
    assert huge_digest["notes"] == "N" * 4000
    other = build_unit_digest(unit="U1", status="completed", notes="N" * 10000)
    assert save_unit_digest(ws, "U1", other).stat().st_size <= MAX_DIGEST_BYTES

    huge_handoff = build_handoff_packet(
        ws,
        unit="U3",
        reason="rapid_refill rollover",
        completed_artifacts=["reports/DERIVATION_LEDGER.md"] + [f"code/mod_{i}.py" for i in range(40)],
        scope_allowlist=[f"work/code/q{i}.py" for i in range(30)],
        diagnostics=[f"diag_{i}: " + ("E" * 500) for i in range(30)],
    )
    handoff_path = save_handoff_packet(ws, "U3", huge_handoff)
    assert handoff_path.stat().st_size <= MAX_HANDOFF_BYTES
    assert "DERIVATION_LEDGER.md" in handoff_path.read_text(encoding="utf-8")
