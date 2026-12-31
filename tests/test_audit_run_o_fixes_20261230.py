# -*- coding: utf-8 -*-
"""Regression tests for the 2026-12-30 second log-mine + audit-ledger fixes."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def test_rollout_activity_suppresses_replayed_global_offset_errors() -> None:
    from core.runner.rollout_activity import _activity_from_line

    def rec(call_id: str, error: bool) -> str:
        return json.dumps({
            "completedAt": "2026-12-28T00:00:00Z",
            "requestId": "r",
            "durationMs": 1,
            "request": {
                "messageOffset": 251,
                "messages": [
                    {"role": "tool", "toolName": "Bash", "toolCallId": call_id,
                     "isError": error, "content": "exit 1"},
                ],
            },
            "response": {"toolCalls": [], "usage": {}},
        })

    seen: set[str] = set()
    first = [a for a in _activity_from_line(rec("c1", True), seen_errors=seen) if a.kind == "tool_error"]
    second = [a for a in _activity_from_line(rec("c1", True), seen_errors=seen) if a.kind == "tool_error"]
    other = [a for a in _activity_from_line(rec("c2", True), seen_errors=seen) if a.kind == "tool_error"]
    assert len(first) == 1 and second == [] and len(other) == 1


def test_check_dimensions_accepts_day_alias_and_lists_symbols(tmp_path: Path) -> None:
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.math_verify_tools import handle_check_dimensions

    ctx = MCPBridgeContext(unit="U2", workspace_root=tmp_path)
    ctx.ws.ensure_dirs()
    ok = handle_check_dimensions(ctx, {"expr": "1/d", "unit_map": {"d": "days"}})
    assert ok["ok"] and ok["verified"] is True
    bad = handle_check_dimensions(ctx, {"expr": "x/y", "unit_map": {"x": "m"}})
    assert bad["ok"] and bad["verified"] is False
    assert "'y' 未在 unit_map 中给出单位" in bad["error"]
    assert "['x']" in bad["error"]
    bad_unit = handle_check_dimensions(ctx, {"expr": "x", "unit_map": {"x": "not_a_unit"}})
    assert bad_unit["verified"] is False and bad_unit.get("stage") == "unit_map"


def test_idle_timeout_gives_mcp_priority_over_parallel_bash() -> None:
    from core.runner.zcode_runner import (
        BASH_IDLE_TIMEOUT_S,
        MCP_IDLE_TIMEOUT_S,
        MODEL_IDLE_TIMEOUT_S,
        _idle_timeout_for_tools,
    )

    assert _idle_timeout_for_tools(["Bash", "mcp_nma_U4_paperdraw_parallel"]) == MCP_IDLE_TIMEOUT_S
    assert _idle_timeout_for_tools(["Bash"]) == BASH_IDLE_TIMEOUT_S
    assert _idle_timeout_for_tools([]) == MODEL_IDLE_TIMEOUT_S


def test_profile_data_missing_path_reports_resolved_and_hint(tmp_path: Path) -> None:
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.data_fact_tools import handle_profile_data

    ctx = MCPBridgeContext(unit="U3", workspace_root=tmp_path)
    ctx.ws.ensure_dirs("standalone_pdf")
    res = handle_profile_data(ctx, {"path": "产物/原始数据/missing.csv"})
    assert res["ok"] is False and "resolved" in res and "hint" in res


def test_figure_record_accepts_mechanism_track() -> None:
    from core.contracts.schemas import FigureRecord

    rec = FigureRecord(fig_id="fig_mech", track="mechanism", title="Mechanism")
    assert rec.track == "mechanism"


def test_outline_recipe_mismatch_and_empty_subsections() -> None:
    from lib.paper_structure.outline import RECIPES, validate_outline_data

    base = {
        "schema_version": 1, "template": "mcm", "language": "en",
        "title_candidates": ["A Concrete Dispatch Model Under Demand Shifts",
                             "A Concrete Cost Model for Dynamic Dispatch"],
        "chosen_title": "A Concrete Dispatch Model Under Demand Shifts",
        "page_budget": {"summary": 1, "contents": 1, "body_target": 12, "sensitivity": 2,
                        "evaluation": 1, "memo": 0, "references": 1, "appendix": 0,
                        "total_counted_max": 25, "references_policy": "project policy"},
        "sensitivity": {"placement": "separate_section", "section_title": "Sensitivity",
                        "perturbations": ["unit cost +/-5%"], "result_keys": []},
        "evaluation": {"section_title": "Model Evaluation and Further Discussion",
                       "required_subsections": ["Strengths", "Limitations", "Further Discussion"]},
        "summary_plan": {
            "opening_tension": "Dispatchers face fixed demand under a binding capacity ceiling.",
            "task_claims": {"T1": ["q1_cost"]},
            "closing_boundary": "Results hold while demand stays below the capacity bound.",
            "keywords": ["Dispatch Optimization", "Marginal Cost", "Linear Model"],
        },
        "tasks": [{
            "id": "T1", "prompt_verb": "design_optimize", "recipe": "prediction",
            "section_title": "Task 1: Linear Dispatch Model for Scheduling",
            "model_name": "Linear Dispatch Model", "data_owner": True,
            "subsections": list(RECIPES["prediction"]),
            "result_keys": ["q1_cost"], "figures": [], "tables": [], "equation_budget": 2,
        }],
    }
    issues = validate_outline_data(base)
    assert any("recipe_override_reason" in i for i in issues)

    base["tasks"][0]["recipe_override_reason"] = "Cross-task prediction dominated"
    assert validate_outline_data(base) == []

    base["tasks"][0]["subsections"] = []
    assert validate_outline_data(base) == []


def test_outline_contract_uses_task_contract_count_and_registry_keys(tmp_path: Path) -> None:
    from lib.gate.checks import u5_checks

    work = tmp_path / "work"
    (work / "paper").mkdir(parents=True)
    (work / "reports").mkdir(parents=True)
    (work / "results").mkdir(parents=True)
    (work / "paper/structure.json").write_text(json.dumps({"template": "mcm"}), encoding="utf-8")
    (work / "reports/TASK_CONTRACT.json").write_text(json.dumps({"problems": [{"id": "Q1"}, {"id": "Q2"}]}), encoding="utf-8")
    (work / "results/registry.json").write_text(json.dumps({"metrics": {"q1_cost": {"display": "1"}}}), encoding="utf-8")
    outline = {
        "schema_version": 1, "template": "mcm", "language": "en",
        "title_candidates": ["A Concrete Dispatch Model Under Demand Shifts",
                             "A Concrete Cost Model for Dynamic Dispatch"],
        "chosen_title": "A Concrete Dispatch Model Under Demand Shifts",
        "tasks": [{
            "id": "T1", "prompt_verb": "design_optimize", "recipe": "design_optimization",
            "section_title": "Task 1: Linear Dispatch Model for Scheduling",
            "model_name": "Linear Dispatch Model", "data_owner": True,
            "subsections": ["Problem Statement", "Evaluation Criteria", "Proposed Method",
                            "Feasibility and Trade-offs", "Results"],
            "result_keys": ["missing_key"], "figures": [], "tables": [], "equation_budget": 2,
        }],
        "evaluation": {"section_title": "Model Evaluation and Further Discussion",
                       "required_subsections": ["Strengths", "Limitations", "Further Discussion"]},
    }
    (work / "paper/outline.json").write_text(json.dumps(outline), encoding="utf-8")
    rc = u5_checks.check_outline_contract(work)
    assert rc == 1


def test_pdf_text_forensics_flags_residue_and_xlsx(tmp_path: Path) -> None:
    import pymupdf
    from lib.validators.pdf_text_forensics import check

    work = tmp_path / "work"
    (work / "paper").mkdir(parents=True)
    font = pymupdf.Font("china-ss")
    with pymupdf.open() as doc:
        page = doc.new_page(width=595, height=842)
        page.insert_font(fontname="cjk", fontbuffer=font.buffer)
        page.insert_text((60, 80), "摘要 result1.xlsx", fontsize=12, fontname="cjk")
        page.insert_text((60, 110), "（表1 格式）", fontsize=12, fontname="cjk")
        page2 = doc.new_page(width=1600, height=842)
        page2.insert_font(fontname="cjk", fontbuffer=font.buffer)
        page2.insert_text((20, 80), "表 1 " + "题" * 90, fontsize=10, fontname="cjk")
        doc.save(work / "paper/main.pdf")
    rep = check(work)
    assert rep["status"] == "FAIL"
    joined = "\n".join(rep["issues"])
    assert "PDF-F-03" in joined and "PDF-F-04" in joined and "PDF-F-06" in joined


def test_pdf_text_forensics_exempts_restatement_and_appendix(tmp_path: Path) -> None:
    """CUMCM C06/D07: file names and 表N格式 may appear only in 问题重述 and 附录."""
    import pymupdf
    from lib.validators.pdf_text_forensics import check

    work = tmp_path / "work"
    (work / "paper").mkdir(parents=True)
    font = pymupdf.Font("china-ss")
    with pymupdf.open() as doc:
        p1 = doc.new_page(width=595, height=842)
        p1.insert_font(fontname="cjk", fontbuffer=font.buffer)
        p1.insert_text((60, 80), "摘要", fontsize=12, fontname="cjk")
        p1.insert_text((60, 110), "本文结果见表 1。", fontsize=12, fontname="cjk")

        p2 = doc.new_page(width=595, height=842)
        p2.insert_font(fontname="cjk", fontbuffer=font.buffer)
        p2.insert_text((60, 60), "一、问题重述", fontsize=14, fontname="cjk")
        p2.insert_text((60, 90), "问题2：按表1、表2、表3 格式填表，按模板保存到 result2.xlsx。",
                       fontsize=12, fontname="cjk")

        p3 = doc.new_page(width=595, height=842)
        p3.insert_font(fontname="cjk", fontbuffer=font.buffer)
        p3.insert_text((60, 60), "二、问题分析", fontsize=14, fontname="cjk")
        p3.insert_text((60, 90), "问题二需要交付表2 格式结果并写 result2.xlsx，按模板保存。",
                       fontsize=12, fontname="cjk")

        p4 = doc.new_page(width=595, height=842)
        p4.insert_font(fontname="cjk", fontbuffer=font.buffer)
        p4.insert_text((60, 60), "附录", fontsize=14, fontname="cjk")
        p4.insert_text((60, 90), "def write_result_xlsx(path):  # 按模板列顺序写入 result2.xlsx",
                       fontsize=12, fontname="cjk")

        doc.set_toc([
            [1, "一 问题重述", 2],
            [1, "二 问题分析", 3],
            [1, "附录 A 附录", 4],
        ])
        doc.save(work / "paper/main.pdf")
    rep = check(work)
    joined = "\n".join(rep["issues"])
    assert "问题重述" not in joined and "附录" not in joined
    assert "PDF-F-03" in joined and "表2 格式" in joined and "按模板" in joined
    adv = "\n".join(rep["advisories"])
    assert "PDF-F-05" in adv and "第 3 页" in adv and "第 4 页" not in adv


def test_table_caption_rejects_template_residue_and_overlong(tmp_path: Path) -> None:
    from lib.validators.check_skeleton import _table_caption_problems

    work = tmp_path / "work"
    sections = work / "paper/sections"
    sections.mkdir(parents=True)
    (sections / "5_problem1.tex").write_text(
        "\\begin{tableblock}\n"
        "{\\bfseries 表 2\\quad 问题一逐月平均光学效率、余弦效率、阴影遮挡效率、截断效率与单位面积平均输出热功率（表 1 格式）\\par}\n"
        "\\end{tableblock}\n"
        "\\begin{table}[htbp]\\centering\\caption{问题一逐月评价指标}\\end{table}\n",
        encoding="utf-8",
    )
    probs = _table_caption_problems(work)
    assert len(probs) == 1 and "模板残留" in probs[0]
    (sections / "5_problem1.tex").write_text(
        "\\begin{table}[htbp]\\centering\\caption{" + "表题" * 30 + "}\\end{table}\n",
        encoding="utf-8",
    )
    probs2 = _table_caption_problems(work)
    assert len(probs2) == 1 and "> 50" in probs2[0]


def test_cumcm_policy_has_ai_references_group_cap() -> None:
    from lib.publication.prepare import _policy

    profile = json.loads((REPO / "templates/cumcm/profile.json").read_text(encoding="utf-8"))
    structure = json.loads((REPO / "templates/cumcm/structure.default.json").read_text(encoding="utf-8"))
    policy = _policy(profile, structure)
    assert any(set(g["kinds"]) == {"ai_statement", "references"} for g in policy["max_group_pages"])


def test_caption_hygiene_english_word_threshold_and_lang() -> None:
    from core.figures.checker import check_caption_hygiene

    assert check_caption_hygiene("图 1 温度场", lang="zh")
    long_en = "A very long caption with many words that goes past sixteen words by a lot more than expected right now"
    assert any(f["code"] == "caption_too_long" for f in check_caption_hygiene(long_en, lang="en"))
    assert not any(f["code"] == "caption_too_long" for f in check_caption_hygiene(" ".join(["word"] * 16), lang="en"))


def test_english_preamble_has_barriers_and_widow_penalties() -> None:
    for rel in ("templates/_en_base/preamble.tex", "templates/mcm/latex/base/preamble.tex",
                "templates/apmcm/latex/base/preamble.tex"):
        text = (REPO / rel).read_text(encoding="utf-8")
        assert "placeins" in text and "clubpenalty=10000" in text and "widowpenalty=10000" in text
    for tpl in ("mcm", "apmcm"):
        roles = json.loads((REPO / f"templates/{tpl}/roles.json").read_text(encoding="utf-8"))["roles"]
        assert roles["model"].get("barrier_before") is True
        assert roles["references"].get("barrier_before") is True


def test_knowledge_and_skills_have_no_control_char_corruption() -> None:
    ctrl = re.compile("[" + chr(0) + "-" + chr(8) + chr(11) + chr(12) + chr(14) + "-" + chr(31) + "]")
    bad: list[str] = []
    for base in ("knowledge", "skills", "templates"):
        for path in (REPO / base).rglob("*"):
            if path.is_file() and path.suffix in (".md", ".tex", ".json"):
                text = path.read_text(encoding="utf-8", errors="replace")
                if ctrl.search(text) or re.search(r"(?<!b)ibitem|\rref\{|\nef\{", text):
                    bad.append(str(path.relative_to(REPO)))
    assert bad == []
