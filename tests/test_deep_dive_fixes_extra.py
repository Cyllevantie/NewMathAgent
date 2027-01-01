"""Additional regression tests for run_n deep-dive findings (AI disclosure, gates, tools, locks)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.contracts.app_paths import AppPaths


def test_ai_usage_facts_and_declaration_advisories(tmp_path: Path) -> None:
    from core.ai_usage import describe_model, write_usage_facts, ai_usage_declaration_advisories
    ws_root = tmp_path / "ws_ai"
    tdir = ws_root / ".workspace" / "telemetry"
    tdir.mkdir(parents=True)
    rows = (
        [{"model_id": "LongCat-2.6-Flash-Preview"}] * 15
        + [{"model_id": "token-sensenova/sensenova-6.8-flash-lite"}] * 3
        + [{"model_id": "group/hy4.1flash"}] * 2
    )
    (tdir / "steps.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    work = ws_root / "work"
    (work / "reports").mkdir(parents=True)

    desc = describe_model("deveco/DeepSeek-V4.1-Flash-1214")
    assert desc["tool_name"] == "DeepSeek" and "深度求索" in desc["developer"]
    facts_path = write_usage_facts(ws_root, work)
    facts = json.loads(facts_path.read_text(encoding="utf-8"))
    assert facts["models"][0]["tool_name"] == "LongCat"
    assert facts["models"][0]["developer"].startswith("美团")

    (work / "reports" / "AI_TOOL_USAGE.json").write_text(
        json.dumps({"tools": [{"name": "ZCode", "version": "DeepSeek-V4.1", "developer": "ZCode", "purpose": "建模"}]}),
        encoding="utf-8",
    )
    adv = ai_usage_declaration_advisories(work)
    assert len(adv) >= 2
    assert any("ZCode" in a for a in adv)
    assert any("LongCat" in a for a in adv)


def test_ai_bibitem_exempt_from_crossref_and_uncited_but_not_journal_denominator(tmp_path: Path, capsys) -> None:
    from lib.gate.checks import u5_checks
    from lib.validators.check_skeleton import _citation_closure_problems

    root = tmp_path
    (root / "paper").mkdir()
    (root / "reports").mkdir()
    lines = [r"\begin{thebibliography}{99}"]
    for i in range(1, 6):
        lines.append(rf"\bibitem{{cite{i}}} 张三. 药材热湿耦合模型研究{i}[J]. 科学学报, 2023.")
    lines.append(r"\bibitem{ai_tool_main} LongCat，LongCat-2.6-Flash-Preview，美团，2026-12-28。")
    lines.append(r"\end{thebibliography}")
    (root / "paper" / "references.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    sec = root / "paper" / "sections"
    sec.mkdir()
    (sec / "1_a.tex").write_text("正文引用" + "".join(rf"\cite{{cite{i}}}" for i in range(1, 6))
                                 + r"\cite{ai_tool_main}", encoding="utf-8")
    entries = [
        {"cite_key": f"cite{i}", "title": f"研究{i}", "lang": "zh", "verified": True, "retracted": False}
        for i in range(1, 6)
    ]
    entries.append({"cite_key": "ai_tool_main", "title": "AI工具条目", "category": "ai_tool", "lang": "zh", "verified": True, "retracted": False})
    (root / "reports" / "LITERATURE_LEDGER.json").write_text(json.dumps({"entries": entries}), encoding="utf-8")
    (root / "reports" / "TASK_CONTRACT.json").write_text(json.dumps({"contest_profile": {"lang": "zh"}}), encoding="utf-8")

    assert _citation_closure_problems(root) == []
    capsys.readouterr()
    rc = u5_checks.check_citation_ledger(root)
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["status"] == "PASS", out
    assert out["total"] == 5

    # AI tool bibitem is no longer exempt from being cited in the body (MCM D01/D07).
    uncited_ai = root / "paper" / "sections" / "1_a.tex"
    uncited_ai.write_text(uncited_ai.read_text(encoding="utf-8").replace(r"\cite{ai_tool_main}", ""), encoding="utf-8")
    assert any("ai_tool_main" in p for p in _citation_closure_problems(root))


def test_register_result_accepts_uppercase_letters_in_key(tmp_path: Path) -> None:
    from core.mcp_bridge.tools.data_fact_tools import handle_register_result
    from core.mcp_bridge.server import MCPBridgeContext
    ctx = MCPBridgeContext(unit="U3", workspace_root=tmp_path, app_paths=AppPaths(root=tmp_path))
    ctx.ws.results_registry_json.parent.mkdir(parents=True, exist_ok=True)
    (ctx.ws.work_dir / "code").mkdir(parents=True, exist_ok=True)
    (ctx.ws.work_dir / "code/s.py").write_text("# test solver\n", encoding="utf-8")
    (ctx.ws.work_dir / "results").mkdir(parents=True, exist_ok=True)
    (ctx.ws.work_dir / "results/a.json").write_text('{"t": 33.5764}', encoding="utf-8")
    ok_res = handle_register_result(
        ctx,
        {
            "key": "q1_T_center_C", "value": 33.5764, "unit": "degC", "description": "center temp",
            "source": "code/s.py", "artifact": "results/a.json", "pointer": "/t", "inputs": ["code/s.py"],
            "problem_id": "q1", "run_id": "run_test_1",
        },
    )
    # Key pattern must be accepted by both MCP handler and result_contract ID validator; it now reaches
    # the normal downstream audit preconditions (no "Invalid result key" / "Invalid/duplicate metric id").
    assert "Invalid result key" not in str(ok_res.get("error"))
    assert "Invalid/duplicate metric id" not in str(ok_res.get("error"))
    bad_res = handle_register_result(ctx, {"key": "1 bad#key", "value": 1.0})
    assert bad_res["ok"] is False and "Suggested key:" in bad_res["error"]


def test_rollout_activity_reports_is_error_tool_results() -> None:
    from core.runner.rollout_activity import _activity_from_line
    rec = {
        "completedAt": "2026-12-28T00:00:00Z",
        "requestId": "req1",
        "durationMs": 100,
        "request": {
            "messageOffset": 1,
            "messages": [
                {"role": "tool", "toolName": "old_tool", "toolCallId": "old1", "isError": True, "content": "old failure"},
                {"role": "tool", "toolName": "mcp_register_result", "toolCallId": "t2", "isError": True, "content": "Invalid result key"},
                {"role": "tool", "toolName": "Read", "toolCallId": "t3", "isError": False, "content": "ok"},
            ],
        },
        "response": {"toolCalls": [], "usage": {}},
    }
    acts = _activity_from_line(json.dumps(rec))
    errs = [a for a in acts if a.kind == "tool_error"]
    assert len(errs) == 1
    assert errs[0].tool == "mcp_register_result" and "Invalid result key" in errs[0].text


def test_rollout_activity_sliding_window_never_replays_old_tool_error() -> None:
    """Real ZCode sliding-window rollouts must emit each tool error once and still catch errors when messageOffset >= 64."""
    from core.runner.rollout_activity import _activity_from_line

    seen: set[str] = set()
    # Step 1: old assistant + failed Bash at the tail of the sliding window
    step1 = {
        "completedAt": "2026-12-31T06:36:56Z",
        "requestId": "req1",
        "request": {
            "messageOffset": 3,
            "messages": [
                {"role": "assistant", "content": "check palettes"},
                {"role": "tool", "toolName": "Bash", "toolCallId": "call_err_1", "isError": True, "content": "Exit code 1 AttributeError"},
            ],
        },
        "response": {"toolCalls": [], "usage": {}},
    }
    errs1 = [a for a in _activity_from_line(json.dumps(step1), seen_error_ids=seen) if a.kind == "tool_error"]
    assert len(errs1) == 1 and errs1[0].call_id == "call_err_1"

    # Step 2: later turn still carries call_err_1 earlier in the rolling window, followed by a newer assistant + healthy tool
    step2 = {
        "completedAt": "2026-12-31T06:37:32Z",
        "requestId": "req2",
        "request": {
            "messageOffset": 6,
            "messages": [
                {"role": "assistant", "content": "check palettes"},
                {"role": "tool", "toolName": "Bash", "toolCallId": "call_err_1", "isError": True, "content": "Exit code 1 AttributeError"},
                {"role": "assistant", "content": "read plan_contract"},
                {"role": "tool", "toolName": "Bash", "toolCallId": "call_ok_2", "isError": False, "content": "ok"},
            ],
        },
        "response": {"toolCalls": [], "usage": {}},
    }
    errs2 = [a for a in _activity_from_line(json.dumps(step2), seen_error_ids=seen) if a.kind == "tool_error"]
    assert errs2 == []

    # Step 3: long turn with messageOffset=90 (> len(messages)) must STILL catch a genuinely new trailing tool error
    step3 = {
        "completedAt": "2026-12-31T06:45:00Z",
        "requestId": "req3",
        "request": {
            "messageOffset": 90,
            "messages": [
                {"role": "assistant", "content": "run check"},
                {"role": "tool", "toolName": "mcp_check_figure", "toolCallId": "call_err_new", "isError": True, "content": "missing pdf"},
            ],
        },
        "response": {"toolCalls": [], "usage": {}},
    }
    errs3 = [a for a in _activity_from_line(json.dumps(step3), seen_error_ids=seen) if a.kind == "tool_error"]
    assert len(errs3) == 1 and errs3[0].call_id == "call_err_new"


def test_figure_mutation_endpoints_reject_active_workspace_run() -> None:
    from api.routes.figures import _reject_if_workspace_running
    from fastapi import HTTPException

    class _Lock:
        locked = True
        stale = False
        unit = "U4"

    import core.orchestrator.run_lock as rl
    orig = rl.inspect_run_lock
    rl.inspect_run_lock = lambda ws: _Lock()
    try:
        with pytest.raises(HTTPException) as ei:
            _reject_if_workspace_running(object())
        assert ei.value.status_code == 409
    finally:
        rl.inspect_run_lock = orig


def test_preserve_explicit_model_id_on_hydrate_slot_cards() -> None:
    from api.services.model_cards_service import _apply_card_endpoint_to_profile_slot
    from core.contracts.schemas import ModelCard, ModelProfile
    card = ModelCard(id="c1", name="Card1", api_type="openai-chat-completions", base_url="http://a/v1", model_id="model-A")
    prof = ModelProfile()
    prof.provider.model_id = "model-B-custom"
    prof.provider.base_url = "http://a/v1"
    _apply_card_endpoint_to_profile_slot(prof, "primary", card, preserve_explicit=True)
    assert prof.provider.model_id == "model-B-custom"
    _apply_card_endpoint_to_profile_slot(prof, "primary", card, preserve_explicit=False)
    assert prof.provider.model_id == "model-A"


def test_copy_entry_skips_paper_ai_tools_duplicate(tmp_path: Path) -> None:
    from lib.delivery.core import _copy_entry
    paper = tmp_path / "paper"
    (paper / "ai_tools").mkdir(parents=True)
    (paper / "ai_tools" / "AI工具使用详情.pdf").write_bytes(b"pdf")
    (paper / "main.tex").write_text("tex", encoding="utf-8")
    dst = tmp_path / "out"
    _copy_entry(paper, dst)
    assert (dst / "main.tex").is_file()
    assert not (dst / "ai_tools").exists()


def test_ledger_reset_elapsed_on_fresh_unit_start(tmp_path: Path) -> None:
    from core.contracts.app_paths import AppPaths as AP
    from core.workspace.manager import UploadedFile, WorkspaceManager
    from core.orchestrator.ledger import UnitLedger
    mgr = WorkspaceManager(AP(root=tmp_path))
    meta = mgr.create_workspace(name="ElapsedTest", contest="mcm", uploaded_files=[UploadedFile(relative_path="q.txt", content=b"Q")])
    ws = mgr.workspace_paths(meta.project_id)
    ledger = UnitLedger(ws)
    ledger.update("U5", status="running")
    ledger.update("U5", status="failed")
    assert ledger.get("U5").elapsed_seconds >= 0
    # Force non-zero accumulated value to simulate prior 17504s cumulative run
    data = ledger.load()
    data.units["U5"].elapsed_seconds = 17504.0
    ledger.save(data)
    ledger.update("U5", status="running", reset_elapsed=True)
    assert ledger.get("U5").elapsed_seconds == 0.0


def test_document_listing_hides_base_templates_and_build_junk(tmp_path: Path) -> None:
    from api.services.studio_service import list_documents_payload
    from core.workspace.paths import WorkspacePaths
    ws = WorkspacePaths(tmp_path / "ws_doc")
    ws.ensure_dirs()
    (ws.reports_dir / "U1_DIGEST.json").write_text('{"unit":"U1"}', encoding="utf-8")
    base_dir = ws.paper_dir / "_base"
    base_dir.mkdir(parents=True)
    (base_dir / "latex_packages.tex").write_text("% pkgs", encoding="utf-8")
    (ws.paper_dir / "main.aux").write_text("aux", encoding="utf-8")
    (ws.paper_dir / "sections" / "1_a.tex").parent.mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "sections" / "1_a.tex").write_text("content", encoding="utf-8")
    docs = list_documents_payload("p_doc", ws)["documents"]
    names = [d["name"] for d in docs]
    assert "U1_DIGEST.json" in names and "1_a.tex" in names
    assert "latex_packages.tex" not in names and "main.aux" not in names
