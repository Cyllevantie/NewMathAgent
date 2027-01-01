"""Regression tests for Batch 2 Track B2-3 (Core Runtime, Orchestrator, Workspace, Patch & MCP)."""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import pymupdf
import pytest

from core.context.handoff import build_handoff_packet
from core.context.live_thinking import LiveThinkingStore
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import (
    DecisionEntry,
    DecisionsLedger,
    ModelProfile,
    ProviderConfig,
    VisionConfig,
)
from core.contracts.state_io import CorruptStateFileError
from core.figures.vision_ledger import VisionLedger
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools import bg_task_tools, data_fact_tools, latex_build_tools
from core.orchestrator import checkpoints
from core.orchestrator.dep_graph import DepGraphManager, default_problem_dep_graph
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.session_registry import SessionRegistry
from core.patch.discussion_agent import DiscussionRequest, DiscussionSubAgent
from core.patch.focus_patch import FocusPatchEngine
from core.runner import keepalive, runtime_config, task_registry
from core.runner.profile_router import resolve_figure_artist_route
from core.runner.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    effective_slot_provider,
    route_env_var_names,
)
from core.runner.provider_scope import provider_credential_scope
from core.runner.zcode_runner import TurnResult
from core.workspace.locks import workspace_lock_for
from core.workspace.manager import UploadedFile, WorkspaceManager
from core.workspace.paths import WorkspacePaths
from core.workspace.store import WorkspaceStore


def _make_pdf(path: Path, text: str = "Sample academic paper page with sufficient text content.", pages: int = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        for i in range(pages):
            page = doc.new_page(width=595, height=842)
            page.insert_text((72, 100), f"{text} Page {i + 1}", fontsize=12)
        doc.save(path)


# ---------------------------------------------------------------------------
# 1. core/workspace/manager.py
# ---------------------------------------------------------------------------


def test_manager_deletes_corrupt_workspace_skips_dot_dirs_and_locks_updates(tmp_path: Path) -> None:
    app_paths = AppPaths(root=tmp_path / "app")
    mgr = WorkspaceManager(app_paths)

    meta = mgr.create_workspace(
        name="Valid Case",
        contest="cumcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"problem statement")],
    )
    corrupt_meta = mgr.create_workspace(
        name="Corrupt Case",
        contest="mcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"problem statement")],
    )
    ws_valid = mgr.workspace_paths(meta.project_id)
    ws_corrupt = mgr.workspace_paths(corrupt_meta.project_id)

    # Create a dot-prefixed temporary staging directory with a valid project.json inside.
    dot_dir = app_paths.workspaces_dir / ".creating_staged_temp"
    (dot_dir / ".workspace").mkdir(parents=True, exist_ok=True)
    (dot_dir / ".workspace" / "project.json").write_text(meta.model_dump_json(indent=2), encoding="utf-8")

    listed_ids = {m.project_id for m in mgr.list_workspaces()}
    assert meta.project_id in listed_ids
    assert corrupt_meta.project_id in listed_ids
    assert ".creating_staged_temp" not in listed_ids

    # Dot-prefixed directories must remain rejected by delete_workspace.
    with pytest.raises(ValueError):
        mgr.delete_workspace(".creating_staged_temp")

    # Corrupt project.json on a real workspace can still be safely deleted.
    ws_corrupt.project_json.write_text("{corrupt truncated json", encoding="utf-8")
    mgr.delete_workspace(corrupt_meta.project_id)
    assert not ws_corrupt.root.exists()

    # Valid project.json with a mismatched project_id is still rejected.
    mismatch_dir = app_paths.workspaces_dir / "mismatch_ws"
    (mismatch_dir / ".workspace").mkdir(parents=True, exist_ok=True)
    (mismatch_dir / ".workspace" / "project.json").write_text(meta.model_dump_json(indent=2), encoding="utf-8")
    with pytest.raises(ValueError, match="mismatch"):
        mgr.delete_workspace("mismatch_ws")

    # Concurrent update_workspace_meta calls serialize cleanly via workspace_lock_for(ws.root).
    def _update_team(idx: int) -> None:
        mgr.update_workspace_meta(meta.project_id, team_number=f"T{idx:03d}")

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(_update_team, range(12)))
    final_meta = mgr.get_workspace(meta.project_id)
    assert final_meta.team_number.startswith("T")

    # Verify update_workspace_meta blocks while workspace_lock_for(ws.root) is held externally.
    entered = threading.Event()
    finished = threading.Event()
    lock = workspace_lock_for(ws_valid.root)
    with lock:
        def _blocked_update() -> None:
            entered.set()
            mgr.update_workspace_meta(meta.project_id, team_number="LOCKED1")
            finished.set()

        t = threading.Thread(target=_blocked_update)
        t.start()
        assert entered.wait(timeout=2.0)
        time.sleep(0.08)
        assert not finished.is_set()
    t.join(timeout=2.0)
    assert finished.is_set()
    assert mgr.get_workspace(meta.project_id).team_number == "LOCKED1"


# ---------------------------------------------------------------------------
# 2. core/patch/discussion_agent.py
# ---------------------------------------------------------------------------


def test_discussion_model_override_epoch_reuse_lock_and_live_thinking_finally(tmp_path: Path) -> None:
    app_paths = AppPaths(root=tmp_path / "app")
    ws = WorkspacePaths(tmp_path / "ws_disc")
    ws.ensure_dirs()
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com",
            model_id="claude-sonnet-5",
        ),
        chat_subagent_model="claude-sonnet-5",
    )

    seen_models: list[str] = []

    def _turn_exec(**kw: Any) -> TurnResult:
        route = kw["route"]
        seen_models.append(route.provider.model_id)
        home_dir = Path(kw["home_dir"])
        home_dir.mkdir(parents=True, exist_ok=True)
        return TurnResult(0, f"sess_{len(seen_models)}", home_dir, "custom", "ok reply", 0.01)

    sub = DiscussionSubAgent(ws, profile, "sk-test-primary-123456", app_paths=app_paths, turn_executor=_turn_exec)

    # Turn 1: default model creates epoch A.
    r1 = sub.chat(DiscussionRequest(message="first question"))
    assert r1.ok is True and r1.reused_epoch is False and r1.model_id == "claude-sonnet-5"

    # Turn 2: different model_override must NOT reuse epoch A.
    r2 = sub.chat(DiscussionRequest(message="second question", model_override="claude-opus-5"))
    assert r2.ok is True and r2.reused_epoch is False and r2.epoch_id != r1.epoch_id and r2.model_id == "claude-opus-5"

    # Turn 3: same model_override MUST reuse epoch B.
    r3 = sub.chat(DiscussionRequest(message="third question", model_override="claude-opus-5"))
    assert r3.ok is True and r3.reused_epoch is True and r3.epoch_id == r2.epoch_id

    # Direct _is_epoch_reusable check with model_override.
    epoch_now = sub.load_epoch()
    assert epoch_now is not None
    assert sub._is_epoch_reusable(epoch_now, "U1", "claude-sonnet-5", model_override="claude-opus-5") is True
    assert sub._is_epoch_reusable(epoch_now, "U1", "claude-sonnet-5", model_override="other-model") is False

    # LiveThinkingStore.finish() MUST run in finally even if turn executor raises.
    live_key = LiveThinkingStore.key(sub.project_id, "chat")

    def _boom_exec(**kw: Any) -> TurnResult:
        LiveThinkingStore.begin(live_key)
        LiveThinkingStore.delta(live_key, "thinking before crash")
        raise RuntimeError("simulated transport crash")

    sub_boom = DiscussionSubAgent(ws, profile, "sk-test-primary-123456", app_paths=app_paths, turn_executor=_boom_exec)
    with pytest.raises(RuntimeError, match="simulated transport crash"):
        sub_boom.chat(DiscussionRequest(message="trigger error"))
    snap = LiveThinkingStore.snapshot(live_key)
    assert snap["active"] is False

    # Concurrent recycle_epoch waits cleanly for workspace_lock_for(ws.root).
    lock = workspace_lock_for(ws.root)
    recycle_done = threading.Event()
    with lock:
        def _bg_recycle() -> None:
            sub.recycle_epoch(reason="concurrent_test")
            recycle_done.set()

        t = threading.Thread(target=_bg_recycle)
        t.start()
        time.sleep(0.08)
        assert not recycle_done.is_set()
    t.join(timeout=2.0)
    assert recycle_done.is_set()
    assert sub.load_epoch() is None


# ---------------------------------------------------------------------------
# 3. core/patch/focus_patch.py
# ---------------------------------------------------------------------------


def test_focus_patch_preserves_preexisting_node_locks_on_success(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_fp_locks")
    ws.ensure_dirs()
    (ws.models_dir / "q1.md").write_text("# Q1\n", encoding="utf-8")
    (ws.models_dir / "q2.md").write_text("# Q2\n", encoding="utf-8")
    (ws.code_dir / "problem_1.py").write_text("print(1)\n", encoding="utf-8")
    (ws.code_dir / "problem_2.py").write_text("print(2)\n", encoding="utf-8")
    (ws.results_dir / "q1.json").write_text("{}", encoding="utf-8")
    (ws.results_dir / "q2.json").write_text("{}", encoding="utf-8")
    (ws.paper_sections_dir / "5_problem1.tex").write_text("Q1\n", encoding="utf-8")
    (ws.paper_sections_dir / "5_problem2.tex").write_text("Q2\n", encoding="utf-8")

    mgr = DepGraphManager(ws)
    graph = default_problem_dep_graph(2)
    graph.nodes["model:q1"].locked = True
    graph.nodes["code:q1"].locked = True
    graph.nodes["model:q2"].locked = False
    mgr.save(graph)
    mgr.refresh_hashes()

    fpe = FocusPatchEngine(ws)
    proposal = fpe.propose(["model:q2"], instruction="Update Q2")

    res = fpe.execute(
        target_nodes=["model:q2"],
        instruction="Update Q2",
        expected_revision=proposal.proposal_revision,
        unit_executor=lambda unit_id, scope, locked, instr: True,
    )
    assert res.ok is True
    after = mgr.load()
    assert after.nodes["model:q1"].locked is True
    assert after.nodes["code:q1"].locked is True
    assert after.nodes["model:q2"].locked is False
    assert after.nodes["tex:q1"].locked is False


# ---------------------------------------------------------------------------
# 4. core/mcp_bridge/tools/latex_build_tools.py & core/figures/vision_ledger.py
# ---------------------------------------------------------------------------


def test_latex_build_tools_app_paths_vision_disabled_schema_and_concurrent_png_and_ledger(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_paths = AppPaths(root=tmp_path / "app")
    app_paths.config_dir.mkdir(parents=True, exist_ok=True)
    ws = WorkspacePaths(tmp_path / "ws_latex")
    ws.ensure_dirs()
    (ws.paper_dir / "main.tex").write_text("\\documentclass{article}\\begin{document}Hi\\end{document}\n", encoding="utf-8")
    ctx = MCPBridgeContext(unit="U5", workspace_root=ws.root, app_paths=app_paths)

    # 4a. compile_tex passes ctx.app_paths to find_xelatex.
    captured_paths: list[Any] = []

    def _fake_find_xelatex(paths: Any = None) -> str | None:
        captured_paths.append(paths)
        return None

    monkeypatch.setattr(latex_build_tools, "find_xelatex", _fake_find_xelatex)
    comp = latex_build_tools.handle_compile_tex(ctx, {"tex_file": "main.tex"})
    assert comp["ok"] is False and comp["status"] == "unavailable"
    assert captured_paths == [app_paths]

    # 4b. mcp_check_pdf_page tool schema exposes use_vision.
    specs = {s.name: s for s in latex_build_tools.get_tool_specs()}
    assert "use_vision" in specs["mcp_check_pdf_page"].input_schema["properties"]
    assert specs["mcp_check_pdf_page"].input_schema["properties"]["use_vision"]["type"] == "boolean"

    # 4c. vision.enabled == False yields status "disabled" and exit_code == 0 (not "unavailable").
    pdf_path = ws.paper_dir / "main.pdf"
    _make_pdf(pdf_path, pages=2)
    monkeypatch.delenv("VISION_DISABLE", raising=False)
    monkeypatch.delenv("VISION_API_KEY", raising=False)
    monkeypatch.delenv("ZCODE_API_KEY", raising=False)
    prof_disabled = ModelProfile(vision=VisionConfig(enabled=False))
    app_paths.model_profile_file.write_text(prof_disabled.model_dump_json(by_alias=True, indent=2), encoding="utf-8")

    res_disabled = latex_build_tools.handle_check_pdf_page(ctx, {"pages": "1", "pdf_path": "work/paper/main.pdf"})
    payload_disabled = json.loads(res_disabled.content[0].text)
    assert payload_disabled["vision_status"] == "disabled"
    assert payload_disabled["exit_code"] == 0
    assert payload_disabled["passed"] is True
    assert res_disabled.is_error is False

    # When vision.enabled == True but unconfigured, status stays "unavailable" and exit_code == 2.
    prof_enabled = ModelProfile(vision=VisionConfig(enabled=True))
    app_paths.model_profile_file.write_text(prof_enabled.model_dump_json(by_alias=True, indent=2), encoding="utf-8")
    res_unavail = latex_build_tools.handle_check_pdf_page(ctx, {"pages": "1", "pdf_path": "work/paper/main.pdf"})
    payload_unavail = json.loads(res_unavail.content[0].text)
    assert payload_unavail["vision_status"] == "unavailable"
    assert payload_unavail["exit_code"] == 2

    # 4d. Concurrent handle_check_pdf_page calls on the same page succeed without corrupting PNG.
    prof_disabled = ModelProfile(vision=VisionConfig(enabled=False))
    app_paths.model_profile_file.write_text(prof_disabled.model_dump_json(by_alias=True, indent=2), encoding="utf-8")

    def _call_page(dpi: int) -> dict[str, Any]:
        r = latex_build_tools.handle_check_pdf_page(ctx, {"pages": "1", "pdf_path": "work/paper/main.pdf", "dpi": dpi})
        return json.loads(r.content[0].text)

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_call_page, [96, 120, 144, 160, 180, 144]))
    assert all(r["exit_code"] == 0 and r["vision_status"] == "disabled" for r in results)

    # 4e. Concurrent VisionLedger.record() across distinct instances preserves all entries cleanly.
    ledger_file = tmp_path / "vision_ledger.json"

    def _record_entry(idx: int) -> None:
        vl = VisionLedger(ledger_file)
        vl.record(
            digest=f"sha_{idx:03d}",
            fig_id=f"fig_{idx:03d}",
            exit_code=0,
            issues=[],
            reviewer="pdf_vision",
            vision_checked=True,
        )

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(_record_entry, range(24)))

    final_data = json.loads(ledger_file.read_text(encoding="utf-8"))
    assert len(final_data["entries"]) == 24
    assert all(f"sha_{i:03d}" in final_data["entries"] for i in range(24))


# ---------------------------------------------------------------------------
# 5. core/runner/provider_credentials.py & core/runner/profile_router.py
# ---------------------------------------------------------------------------


def test_artist_override_clears_u4_effort_rebuilds_compact_and_honors_explicit_anthropic_api_type() -> None:
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="openai-chat-completions",
            base_url="https://relay.example/v1",
            model_id="gpt-6.2-sol",
            supported_levels_override=["low", "high"],
            effort_mapping={"medium": "low"},
        ),
        context_window_preset="500k",
        unit_model_overrides={
            "U2": ProviderConfig(
                api_type="anthropic-messages",
                model_id="claude-sonnet-5",
            ),
            "U3": ProviderConfig(
                model_id="gpt-6.2-mini",
            ),
            "U4": ProviderConfig(
                id="u4",
                api_type="openai-chat-completions",
                base_url="https://u4.example/v1",
                model_id="claude-opus-5",
                supported_levels_override=["low", "max"],
                effort_mapping={"high": "max"},
            ),
        },
        figure_artist_overrides={
            "artist_1": ProviderConfig(
                api_type="anthropic-messages",
                model_id="glm-4.5",
            ),
            "artist_2": ProviderConfig(
                base_url="https://small.example/v1",
                api_type="openai-chat-completions",
                model_id="moonshot-v1-32k",
            ),
        },
    )

    # Explicit api_type="anthropic-messages" on same base URL must NOT be dropped.
    u2_prov = effective_slot_provider(profile, "U2")
    assert u2_prov.base_url == "https://relay.example/v1"
    assert u2_prov.api_type == "anthropic-messages"
    assert u2_prov.model_id == "claude-sonnet-5"

    # Unset api_type still inherits primary's api_type ("openai-chat-completions").
    u3_prov = effective_slot_provider(profile, "U3")
    assert u3_prov.base_url == "https://relay.example/v1"
    assert u3_prov.api_type == "openai-chat-completions"
    assert u3_prov.model_id == "gpt-6.2-mini"

    # artist_1 explicitly switching api_type="anthropic-messages" and model_id="glm-4.5"
    # on U4's base_url MUST honor api_type, clear U4 effort overrides, and rebuild CompactRuntimeConfig.
    a1_prov = effective_slot_provider(profile, "artist_1")
    assert a1_prov.base_url == "https://u4.example/v1"
    assert a1_prov.api_type == "anthropic-messages"
    assert a1_prov.model_id == "glm-4.5"
    assert a1_prov.supported_levels_override == []
    assert a1_prov.effort_mapping == {}

    a1_route = resolve_figure_artist_route(profile, "artist_1", engine_mode="custom")
    assert a1_route.physical_window == 131_072
    assert a1_route.hard_threshold == 97_072
    assert a1_route.compact.hard_threshold_tokens == 97_072
    assert a1_route.compact.enabled is True

    # artist_2 with small 32k model disables compaction cleanly instead of reusing U4's compact config.
    a2_route = resolve_figure_artist_route(profile, "artist_2", engine_mode="custom")
    assert a2_route.provider.supported_levels_override == []
    assert a2_route.provider.effort_mapping == {}
    assert a2_route.hard_threshold == 0
    assert a2_route.compact.enabled is False
    assert a2_route.compact.mode == "off"
    assert a2_route.compact.hard_threshold_tokens is None


# ---------------------------------------------------------------------------
# 6. core/orchestrator/engine.py
# ---------------------------------------------------------------------------


def test_abort_and_restart_unit_allocates_fresh_cancel_event_and_waits_for_prior_unwind(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_abort_race")
    ws.ensure_dirs()
    turn1_started = threading.Event()
    observed_old_cancelled_after_restart = {"val": False}
    call_count = {"n": 0}

    def _turn_exec(**kw: Any) -> TurnResult:
        call_count["n"] += 1
        idx = call_count["n"]
        if idx == 1:
            old_ev = engine.cancel_event
            turn1_started.set()
            # Wait until abort_and_restart_unit calls cancel(), then hold briefly to simulate unwinding.
            assert old_ev.wait(timeout=3.0)
            time.sleep(0.12)
            observed_old_cancelled_after_restart["val"] = old_ev.is_set() and engine.is_cancelled()
            return TurnResult(1, "s1", ws.zcode_home_dir / "h1", "custom", "", 0.05, cancelled=True)
        (ws.reports_dir / "MODEL_DESIGN.md").write_text("# Restarted Model\n", encoding="utf-8")
        return TurnResult(0, "s2", ws.zcode_home_dir / "h2", "custom", "ok", 0.01)

    engine = OrchestratorEngine(
        ws,
        ModelProfile(),
        "",
        project_id="ws_abort_race",
        turn_executor=_turn_exec,
        gate_runner=lambda w, u, **kw: MechanicalGateResult(u, True, "pass", False),
    )
    initial_cancel_event = engine.cancel_event

    first_result: list[Any] = []
    t1 = threading.Thread(
        target=lambda: first_result.append(engine.run_unit("U2", confirm_mode="auto", skip_ai_judges=True))
    )
    t1.start()
    assert turn1_started.wait(timeout=3.0)

    decision = DecisionEntry(id="dec_race_1", unit="U2", user_raw_text="Switch method")
    restarted = engine.abort_and_restart_unit("U2", decision_entry=decision, confirm_mode="auto", skip_ai_judges=True)
    t1.join(timeout=3.0)

    assert observed_old_cancelled_after_restart["val"] is True
    assert initial_cancel_event.is_set() is True
    assert engine.cancel_event is not initial_cancel_event
    assert engine.judges.cancel_event is engine.cancel_event
    assert engine.cancel_event.is_set() is False
    assert first_result and first_result[0].status == "cancelled"
    assert restarted.status == "passed"


# ---------------------------------------------------------------------------
# 7. core/orchestrator/lifecycle.py
# ---------------------------------------------------------------------------


def test_lifecycle_redacts_all_resolved_route_and_vision_api_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Mirror GitHub Actions CI where VISION_DISABLE=1 is set: configured Vision secrets must still be redacted.
    monkeypatch.setenv("VISION_DISABLE", "1")
    app_paths = AppPaths(root=tmp_path / "app")
    app_paths.config_dir.mkdir(parents=True, exist_ok=True)
    ws = WorkspacePaths(tmp_path / "ws_redact")
    ws.ensure_dirs()

    primary_key = "sk-primary-secret-999999"
    u2_key = "sk-u2-route-secret-888888"
    vision_key = "sk-vision-secret-777777"

    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://primary.example",
            model_id="claude-sonnet-5",
        ),
        unit_model_overrides={
            "U2": ProviderConfig(
                id="u2",
                api_type="openai-chat-completions",
                base_url="https://u2.example/v1",
                model_id="gpt-6.2-sol",
            )
        },
        vision=VisionConfig(
            enabled=True,
            use_primary_provider=False,
            api_type="openai-chat-completions",
            base_url="https://vision.example/v1",
            model_id="vision-pro",
        ),
    )

    u2_key_env, u2_scope_env = route_env_var_names("U2")
    env_lines = [
        f"{API_KEY_NAME}={primary_key}",
        f"{API_SCOPE_NAME}={provider_credential_scope('anthropic-messages', 'https://primary.example')}",
        f"{u2_key_env}={u2_key}",
        f"{u2_scope_env}={provider_credential_scope('openai-chat-completions', 'https://u2.example/v1')}",
        f"VISION_API_KEY={vision_key}",
    ]
    app_paths.env_file.write_text("\n".join(env_lines) + "\n", encoding="utf-8")

    emitted: list[tuple[str, dict[str, Any]]] = []

    def _failing_turn(**kw: Any) -> TurnResult:
        raise RuntimeError(f"auth failed primary={primary_key} u2={u2_key} vis={vision_key}")

    engine = OrchestratorEngine(
        ws,
        profile,
        primary_key,
        app_paths=app_paths,
        turn_executor=_failing_turn,
        gate_runner=lambda w, u, **kw: MechanicalGateResult(u, True, "pass", False),
        event_publisher=lambda pid, ev, data: emitted.append((ev, data)),
    )
    res = engine.run_unit("U2", confirm_mode="auto", skip_ai_judges=True)
    assert res.status == "failed"
    for secret in (primary_key, u2_key, vision_key):
        assert secret not in res.message
        assert secret not in engine.ledger.get("U2").notes
    assert res.message.count("<REDACTED>") == 3
    status_events = [data for ev, data in emitted if ev == "unit_status" and data.get("status") == "failed"]
    assert status_events
    for secret in (primary_key, u2_key, vision_key):
        assert secret not in status_events[-1].get("error", "")


# ---------------------------------------------------------------------------
# 8. core/mcp_bridge/tools/data_fact_tools.py
# ---------------------------------------------------------------------------


def test_data_fact_tools_uppercase_schema_and_bom_corrupt_file_isolation(tmp_path: Path) -> None:
    specs = {s.name: s for s in data_fact_tools.get_tool_specs()}
    pattern = specs["mcp_register_result"].input_schema["properties"]["key"]["pattern"]
    assert pattern == "^[A-Za-z][A-Za-z0-9_.-]*$"
    assert re.fullmatch(pattern, "Q1_TotalCost")
    assert re.fullmatch(pattern, "q1_cost")
    assert not re.fullmatch(pattern, "1_bad")

    ws = WorkspacePaths(tmp_path / "ws_facts")
    ws.ensure_dirs()
    ctx = MCPBridgeContext(unit="U3", workspace_root=ws.root)

    # UTF-8 BOM in results/registry.json + corrupt JSON in DERIVATION_INDEX.json + bad UTF-8 in LITERATURE_LEDGER.json.
    ws.results_registry_json.write_bytes(
        b"\xef\xbb\xbf" + json.dumps({"results": {"Q1_Peak": {"value": 42.5, "unit": "MW"}}}).encode("utf-8")
    )
    (ws.reports_dir / "DERIVATION_INDEX.json").write_text("{broken json", encoding="utf-8")
    ws.literature_ledger_json.write_bytes(b"\xff\xfe\xfd invalid utf8")

    res = data_fact_tools.handle_lookup_fact(ctx, {"query": "q1_peak"})
    assert res["ok"] is True
    assert res["count"] == 1
    assert res["matches"][0]["id"] == "Q1_Peak"


# ---------------------------------------------------------------------------
# 9. Windows BOM & boundary hardening
# ---------------------------------------------------------------------------


def test_runtime_config_reads_utf8_bom(tmp_path: Path) -> None:
    app_paths = AppPaths(root=tmp_path / "app_rt")
    app_paths.config_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = runtime_config.config_file(app_paths)
    cfg_path.write_bytes(b"\xef\xbb\xbf" + json.dumps({"matlab_enabled": True}).encode("utf-8"))

    loaded = runtime_config.load_runtime(app_paths, strict=True)
    assert loaded.matlab_enabled is True


def test_checkpoints_and_handoff_handle_bom_and_fail_closed_on_corrupt_json(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_bom")
    ws.ensure_dirs()

    # Valid BOM-prefixed project.json & decisions.json work cleanly.
    ws.project_json.write_bytes(
        b"\xef\xbb\xbf" + json.dumps({"contest_profile": {"contest_id": "cumcm", "lang": "zh"}}).encode("utf-8")
    )
    dec = DecisionsLedger(entries=[DecisionEntry(id="d1", unit="U2", user_raw_text="Use MILP", accepted=["MILP"], rejected=["GA"])])
    ws.decisions_json.write_bytes(b"\xef\xbb\xbf" + dec.model_dump_json().encode("utf-8"))

    full_h, ev_h = checkpoints.input_fingerprints(ws, "U2", dec)
    assert len(full_h) == 64 and len(ev_h) == 64
    packet = build_handoff_packet(ws, unit="U2", reason="rollover")
    assert "MILP" in packet and "GA" in packet

    # Corrupt project.json fails closed with CorruptStateFileError + backup.
    ws.project_json.write_text("{corrupt project", encoding="utf-8")
    with pytest.raises(CorruptStateFileError) as exc_proj:
        checkpoints.input_fingerprints(ws, "U2", dec)
    assert exc_proj.value.backup_path is not None and exc_proj.value.backup_path.is_file()

    # Corrupt decisions.json fails closed in build_handoff_packet with CorruptStateFileError + backup.
    ws.decisions_json.write_text("{corrupt decisions", encoding="utf-8")
    with pytest.raises(CorruptStateFileError) as exc_dec:
        build_handoff_packet(ws, unit="U2", reason="rollover")
    assert exc_dec.value.backup_path is not None and exc_dec.value.backup_path.is_file()


def test_keepalive_unique_drain_filename_and_permission_error_retry_and_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mailbox_dir = tmp_path / "mailbox"
    keepalive.post_mailbox_message(mailbox_dir, "task_1", {"kind": "ping", "n": 1})

    seen_dests: list[Path] = []
    real_replace = os.replace
    attempts = {"n": 0}

    def _flaky_replace(src: Any, dst: Any) -> None:
        seen_dests.append(Path(dst))
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise PermissionError("WinError 32 transient lock")
        real_replace(src, dst)

    monkeypatch.setattr(keepalive.os, "replace", _flaky_replace)
    monkeypatch.setattr(keepalive.time, "sleep", lambda _s: None)
    msgs = keepalive.consume_mailbox(mailbox_dir, "task_1")
    assert len(msgs) == 1 and msgs[0]["n"] == 1
    assert attempts["n"] == 2
    assert seen_dests[0].name != "task_1.draining.jsonl"
    assert ".draining." in seen_dests[0].name

    # Persistent PermissionError defers gracefully (returns []) without losing messages.
    keepalive.post_mailbox_message(mailbox_dir, "task_2", {"kind": "keep", "n": 2})

    def _always_locked(src: Any, dst: Any) -> None:
        raise PermissionError("WinError 32 persistent lock")

    monkeypatch.setattr(keepalive.os, "replace", _always_locked)
    assert keepalive.consume_mailbox(mailbox_dir, "task_2") == []

    # Once lock clears, the deferred message is still intact and drained cleanly.
    monkeypatch.setattr(keepalive.os, "replace", real_replace)
    msgs2 = keepalive.consume_mailbox(mailbox_dir, "task_2")
    assert len(msgs2) == 1 and msgs2[0]["n"] == 2


def test_task_registry_terminate_pid_tree_handles_taskkill_timeout_and_oserror(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(task_registry.os, "name", "nt")

    def _timeout(*args: Any, **kwargs: Any) -> Any:
        raise subprocess.TimeoutExpired(cmd="taskkill", timeout=15)

    monkeypatch.setattr(task_registry.subprocess, "run", _timeout)
    task_registry.terminate_pid_tree(999999)

    def _oserr(*args: Any, **kwargs: Any) -> Any:
        raise OSError("taskkill missing")

    monkeypatch.setattr(task_registry.subprocess, "run", _oserr)
    task_registry.terminate_pid_tree(999999)


def test_store_update_assistant_chat_event_does_not_overwrite_on_unmatched_patch_job_id(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_store_dp")
    ws.ensure_dirs()
    store = WorkspaceStore(ws)

    # Normal discuss assistant event + already-bound direct patch event.
    store.append_chat_event(
        {
            "role": "assistant",
            "epoch_id": "ep_1",
            "action": "direct_local_patch",
            "reply": "first patch",
            "direct_patch_execution": {"patch_job_id": "dp_job_A", "status": "running"},
        }
    )
    store.append_chat_event(
        {
            "role": "assistant",
            "epoch_id": "ep_1",
            "action": "discuss",
            "reply": "plain Q&A reply",
        }
    )

    # Non-matching patch_job_id MUST return False and leave both events untouched.
    assert (
        store.update_assistant_chat_event(
            patch_job_id="dp_nonexistent",
            updates={"direct_patch_execution": {"patch_job_id": "dp_nonexistent", "status": "completed"}},
        )
        is False
    )
    assert (
        store.update_assistant_chat_event(
            epoch_id="ep_1",
            patch_job_id="dp_nonexistent",
            updates={"direct_patch_execution": {"patch_job_id": "dp_nonexistent", "status": "completed"}},
        )
        is False
    )
    hist = store.read_chat_history()
    assert hist[0]["direct_patch_execution"] == {"patch_job_id": "dp_job_A", "status": "running"}
    assert "direct_patch_execution" not in hist[1]

    # Exact patch_job_id match updates the right row.
    assert (
        store.update_assistant_chat_event(
            epoch_id="ep_1",
            patch_job_id="dp_job_A",
            updates={"direct_patch_execution": {"patch_job_id": "dp_job_A", "status": "completed"}},
        )
        is True
    )
    hist2 = store.read_chat_history()
    assert hist2[0]["direct_patch_execution"]["status"] == "completed"
    assert "direct_patch_execution" not in hist2[1]

    # Initial binding onto an unbound direct_local_patch event of matching epoch_id still works.
    store.append_chat_event(
        {
            "role": "assistant",
            "epoch_id": "ep_1",
            "action": "direct_local_patch",
            "reply": "second patch",
            "direct_patch": {"fig_id": "fig1"},
        }
    )
    assert (
        store.update_assistant_chat_event(
            epoch_id="ep_1",
            patch_job_id="dp_job_B",
            updates={"direct_patch_execution": {"patch_job_id": "dp_job_B", "status": "running"}},
        )
        is True
    )
    hist3 = store.read_chat_history()
    assert hist3[2]["direct_patch_execution"]["patch_job_id"] == "dp_job_B"


def test_bg_task_tools_parse_command_strips_single_and_double_quotes_safely() -> None:
    cmd1 = bg_task_tools._parse_command("python 'code/my solver.py' --tag \"run 1\"", python="/py/bin")
    assert cmd1 == ["/py/bin", "code/my solver.py", "--tag", "run 1"]

    cmd2 = bg_task_tools._parse_command("python -c \"print('hello')\"", python="/py/bin")
    assert cmd2 == ["/py/bin", "-c", "print('hello')"]

    cmd3 = bg_task_tools._parse_command("python -c 'print(\"world\")'", python="/py/bin")
    assert cmd3 == ["/py/bin", "-c", 'print("world")']

    cmd4 = bg_task_tools._parse_command("python solver.py --out=\"a\"", python="/py/bin")
    assert cmd4 == ["/py/bin", "solver.py", '--out="a"']


def test_session_registry_guards_checkpoint_write_and_prune_with_workspace_lock(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_sess_lock")
    ws.ensure_dirs()
    reg = SessionRegistry(ws)

    src_home = ws.zcode_home_dir / "run_source"
    (src_home / ".zcode").mkdir(parents=True, exist_ok=True)
    (src_home / ".zcode" / "session.json").write_text('{"id":"s1"}', encoding="utf-8")

    # Concurrent record_turn_checkpoint calls serialize cleanly with monotonic turn_index.
    def _record(idx: int) -> dict[str, Any] | None:
        return reg.record_turn_checkpoint(
            unit="U2",
            agent_id="u2_primary",
            session_id=f"s_{idx}",
            source_home_dir=src_home,
            max_keep=4,
        )

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        recs = [r for r in pool.map(_record, range(8)) if r is not None]

    assert len(recs) == 8
    assert sorted(r["turn_index"] for r in recs) == list(range(1, 9))
    latest = reg.latest_turn_checkpoint("U2")
    assert latest is not None and latest["turn_index"] == 8

    # prune_unregistered_homes waits for workspace_lock_for(ws.root) so upsert + prune cannot race.
    orphan = ws.zcode_home_dir / "run_orphan"
    orphan.mkdir(parents=True, exist_ok=True)
    prune_done = threading.Event()
    with workspace_lock_for(ws.root):
        def _bg_prune() -> None:
            reg.prune_unregistered_homes()
            prune_done.set()

        t = threading.Thread(target=_bg_prune)
        t.start()
        time.sleep(0.08)
        assert not prune_done.is_set()
        reg.upsert(agent_id="u2_primary", session_id="s_keep", unit="U2", home_dir=src_home)
    t.join(timeout=2.0)
    assert prune_done.is_set()
    assert src_home.is_dir()
    assert not orphan.exists()
