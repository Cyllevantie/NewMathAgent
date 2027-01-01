"""Unit tests for single-source path resolution, boundary guards, and frozen schemas."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import (
    BusMessage,
    CacheAlert,
    CompactRuntimeConfig,
    CompactUserSettings,
    ContestProfile,
    DecisionEntry,
    DepGraph,
    DepNode,
    FigureRecord,
    LiteratureEntry,
    ModelProfile,
    PinAnchors,
    ProjectMeta,
    RepairIssue,
    RepairTicket,
    SessionRecord,
    TelemetryStep,
    compute_hard_threshold,
    compute_stock_virtual_window,
)
from core.workspace.paths import (
    WorkspacePathViolationError,
    WorkspacePaths,
    requires_standalone_ai_statement_dir,
)


def test_app_paths_resolution_and_guard(tmp_path: Path) -> None:
    app = AppPaths(root=tmp_path)
    assert app.custom_zcode_entry == tmp_path / "runtime" / "zcode-custom" / "zcode-nma.cjs"
    assert app.builtin_provider_config == (
        tmp_path / "runtime" / "zcode-custom" / "provider" / "zcode-builtin.json"
    )
    assert app.contest_template_dir("CUMCM") == tmp_path / "templates" / "cumcm"
    assert app.workspace_root("proj_01") == (tmp_path / "workspaces" / "proj_01").resolve()

    with pytest.raises(ValueError):
        app.workspace_root("../escape")
    with pytest.raises(ValueError):
        app.contest_template_dir("../etc")


def test_workspace_paths_boundary_and_conditional_ai_dir(tmp_path: Path) -> None:
    ws_in_paper = WorkspacePaths(tmp_path / "mcm_demo")
    ws_in_paper.ensure_dirs(ai_statement_mode="in_paper")
    assert ws_in_paper.deliverable_paper_dir.is_dir()
    assert ws_in_paper.deliverable_raw_data_dir.is_dir()
    assert not ws_in_paper.deliverable_ai_statement_dir.exists()
    assert not requires_standalone_ai_statement_dir("in_paper")

    ws_standalone = WorkspacePaths(tmp_path / "cumcm_demo")
    ws_standalone.ensure_dirs(ai_statement_mode="standalone_pdf")
    assert ws_standalone.deliverable_ai_statement_dir.is_dir()
    assert requires_standalone_ai_statement_dir("standalone_pdf")
    assert requires_standalone_ai_statement_dir("both")

    inside = ws_standalone.ensure_within_workspace("work/code/main.py")
    assert inside == (ws_standalone.root / "work" / "code" / "main.py").resolve()

    with pytest.raises(WorkspacePathViolationError):
        ws_standalone.ensure_within_workspace("../outside.txt")
    with pytest.raises(WorkspacePathViolationError):
        ws_standalone.ensure_within_workspace(r"\\server\share\file.txt")
    with pytest.raises(WorkspacePathViolationError):
        ws_standalone.ensure_within_work("../.workspace/project.json")


def test_hard_threshold_and_stock_virtual_window_formulas() -> None:
    # Custom runtime fixed thresholds
    assert compute_hard_threshold("500k", 500_000, max_output_tokens=32_768) == 450_000
    assert compute_hard_threshold("500k", 500_000, max_output_tokens=65_536) == 447_000
    assert compute_hard_threshold("1m", 1_000_000, max_output_tokens=32_768) == 550_000
    assert compute_hard_threshold("1m", 1_000_000, max_output_tokens=65_536) == 550_000
    assert compute_hard_threshold("model_default", 200_000, max_output_tokens=32_768) == 166_000
    assert compute_hard_threshold("model_default", 1_000_000, max_output_tokens=32_768) == 550_000

    # Stock fallback virtual window formulas
    assert compute_stock_virtual_window("500k", 500_000, max_output_tokens=32_000) == 500_000
    assert compute_stock_virtual_window("1m", 1_000_000, max_output_tokens=32_000) == 595_000
    assert compute_stock_virtual_window("1m", 1_000_000, max_output_tokens=16_000) == 579_000
    w_64k = compute_stock_virtual_window("1m", 1_000_000, max_output_tokens=64_000)
    effective_64k = w_64k - min(64_000, max(21_000, int(w_64k * 0.08))) - 13_000
    assert abs(effective_64k - 550_000) <= 40


def test_model_profile_example_and_forbid_custom_hard_threshold() -> None:
    app = AppPaths.default()
    data = json.loads(app.model_profile_example_file.read_text(encoding="utf-8"))
    profile = ModelProfile.model_validate(data)
    assert profile.context_window_preset == "500k"
    assert profile.effort_by_unit["U2"] == "max"
    assert profile.effort_by_unit["U5"] == "medium"

    with pytest.raises(ValidationError):
        CompactUserSettings.model_validate({"enabled": True, "hardThresholdTokens": 300_000})


def test_telemetry_billing_and_cache_status_invariants() -> None:
    reported = TelemetryStep(
        project_id="p1",
        unit="U2",
        input_tokens=100_000,
        cache_read_tokens=85_000,
        cache_write_tokens=5_000,
        cache_status="reported",
    )
    assert reported.uncached_input_tokens == 10_000
    assert reported.cache_hit_rate == pytest.approx(0.85)

    unknown = TelemetryStep(
        project_id="p1",
        unit="U2",
        input_tokens=50_000,
        cache_read_tokens=0,
        cache_write_tokens=0,
        cache_status="unknown",
    )
    assert unknown.uncached_input_tokens == 50_000
    assert unknown.cache_hit_rate is None


def test_all_frozen_contract_models_roundtrip() -> None:
    contest = ContestProfile(
        contest_id="mcm",
        name="MCM/ICM",
        lang="en",
        page_width_mm=159.3,
        page_limit=25,
        ai_statement_mode="in_paper",
        code_comment_lang="en",
    )
    meta = ProjectMeta(project_id="p1", name="Demo", contest="mcm", contest_profile=contest)
    dep = DepGraph(nodes={"shared:contract": DepNode(paths=["reports/TASK_CONTRACT.json"])})
    dec = DecisionEntry(id="DEC-1", unit="U2", user_raw_text="Use MILP", accepted=["MILP"], rejected=["GA"])
    pin = PinAnchors(user_decisions_rejected=["GA"])
    sess = SessionRecord(agent_id="u2_main", session_id="s1", unit="U2")
    ticket = RepairTicket(
        ticket_id="T1",
        source_unit="U4",
        target_unit="U4",
        summary="Fix overlap",
        issues=[RepairIssue(description="Legend overlaps curve")],
    )
    msg = BusMessage(
        message_id="M1",
        sender_agent="check_figure",
        recipient_agent="u4_main",
        unit="U4",
        kind="figure_feedback",
    )
    fig = FigureRecord(fig_id="fig_01", track="html_katex", title="Roadmap")
    lit = LiteratureEntry(cite_key="smith2025", title="Optimization", doi="10.1000/demo", verified=True)
    alert = CacheAlert(code="cache_not_effective", severity="red", message="No cache hit", step_index=2)
    compact_rt = CompactRuntimeConfig(hard_threshold_tokens=450_000)

    for obj in (contest, meta, dep, dec, pin, sess, ticket, msg, fig, lit, alert, compact_rt):
        dumped = obj.model_dump_json()
        reloaded = type(obj).model_validate_json(dumped)
        assert reloaded == obj
