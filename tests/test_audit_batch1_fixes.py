"""Regression tests for Full Similar Bug Audit — Batch 1 (P0-1..P0-11, P1-1..P1-6, Q2)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import inspect
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pymupdf
import pytest

from core.ai_usage import sync_ai_tool_ledger_entries, write_usage_facts
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig, RepairIssue, RepairTicket, VisionConfig
from core.figures.checker import inspect_figure, is_vision_disabled_for_workspace
from core.figures.color_context import resolve_effective_color_context
from core.figures.display_planner import _DISPLAY_PLANNER_PROMPT, run_display_planner
from core.figures.figure_history import _install_candidate_into_figures
from core.figures.pdf_geometry import check_pdf_geometry
from core.figures.plot_utils import _resolve_contest_placement, tornado_sensitivity
from core.figures.studio_prompts import build_mechanism_svg25d_prompt
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.figure_studio_tools import handle_check_figure, handle_render_html_figure, handle_view_figure
from core.mcp_bridge.tools.math_verify_tools import handle_check_property, handle_verify_derivation
from core.orchestrator import checkpoints
from core.orchestrator.dep_graph import DepGraphManager, default_problem_dep_graph
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import IndependentJudgeRunner, MechanicalGateResult
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.lifecycle import UnitExecution, UnitExecutionResult, _normalized_issue_locations
from core.orchestrator.upstream_guard import UpstreamGuard
from core.patch.focus_patch import FocusPatchEngine
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths
from lib.gate.checks import u1_u2_checks, u3_checks, u4_checks
from lib.paper_profile import extract_contract_contest_year, normalize_template_id
from lib.paper_structure import code_listings, core as paper_core, outline
from lib.publication.prepare import _heading_matches
from lib.result_contract.primitives import build as rc_build
from lib.result_contract.registration import _candidate as rc_candidate
from lib.validators.measure_layout import LAYOUT_PROFILES, profile_for
from lib.validators.prose_lint import lint as prose_lint

REPO_ROOT = Path(__file__).resolve().parents[1]
_CJK_RE = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")


def _make_clean_pdf(path: Path, text: str = "Clean English figure label", *, width: float = 454.0, height: float = 260.0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        page = doc.new_page(width=width, height=height)
        page.draw_rect(pymupdf.Rect(16, 16, width - 16, height - 16), color=(0.2, 0.3, 0.5), width=1.0)
        page.insert_text((36, 90), text, fontsize=11, fontname="helv")
        doc.save(str(path))


# ---------------------------------------------------------------------------
# P0-1: U2 DERIVATION_INDEX.json check_property:* key matching
# ---------------------------------------------------------------------------


def test_p0_1_u2_property_check_suffixed_keys_count_as_verified(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_p0_1")
    ws.ensure_dirs()
    ctx = MCPBridgeContext(unit="U2", workspace_root=ws.root)

    ledger_md = ws.reports_dir / "DERIVATION_LEDGER.md"
    ledger_md.write_text("# Derivations\n\n## eq:q1:energy\n$E = x^2 + 1$\n", encoding="utf-8")

    r1 = handle_verify_derivation(ctx, {"eq_id": "eq:q1:energy", "lhs": "x**2 + 1", "rhs": "1 + x**2", "vars": ["x"]})
    assert r1["ok"] and r1["verified"]
    r2 = handle_check_property(ctx, {"eq_id": "eq:q1:energy", "expr": "x**2 + 1", "property": "positive", "bounds": {"x": [-2, 2]}})
    assert r2["ok"] and r2["verified"]

    idx = json.loads((ws.reports_dir / "DERIVATION_INDEX.json").read_text(encoding="utf-8"))
    eqs = idx.get("equations", idx)
    entry = eqs["eq:q1:energy"]
    assert entry.get("properties_verified") is True
    assert any(k.startswith("check_property:") for k in entry["checks"])

    probes_doc = {"equations_verified": 1, "properties_verified": 1, "probes": []}
    (ws.reports_dir / "MODEL_PROBES.json").write_text(json.dumps(probes_doc), encoding="utf-8")
    issues: list[str] = []
    u1_u2_checks._check_u2_artifact_count_consistency(ws.work_dir, probes_doc, issues)
    assert not any("性质核验" in msg or "properties" in msg.lower() for msg in issues), issues

    # Also verify legacy DERIVATION_INDEX without properties_verified flag still counts check_property:*
    del eqs["eq:q1:energy"]["properties_verified"]
    (ws.reports_dir / "DERIVATION_INDEX.json").write_text(json.dumps(idx), encoding="utf-8")
    issues2: list[str] = []
    u1_u2_checks._check_u2_artifact_count_consistency(ws.work_dir, probes_doc, issues2)
    assert not any("性质核验" in msg or "properties" in msg.lower() for msg in issues2), issues2


# ---------------------------------------------------------------------------
# P0-2: U3 is_degen_meta handles result_contract string "0"/"0.0" + single-question open problem
# ---------------------------------------------------------------------------


def test_p0_2_u3_rejects_string_zero_meta_from_result_contract_and_single_question_empty(tmp_path: Path) -> None:
    work = tmp_path / "work"
    (work / "code").mkdir(parents=True)
    (work / "results").mkdir(parents=True)
    (work / "data").mkdir(parents=True)
    (work / "code" / "solve_problem.py").write_text("print('run')\n", encoding="utf-8")
    (work / "data" / "input.csv").write_text("x\n1\n", encoding="utf-8")

    # Single open-problem result file named problem_1.json with not_identifiable status
    (work / "results" / "problem_1.json").write_text(
        json.dumps(
            {
                "problem": 1,
                "status": "not_identifiable",
                "objective": None,
                "unsupported_numeric_outputs": 0,
                "missing_data_count": 0.0,
            }
        ),
        encoding="utf-8",
    )
    (work / "results" / "metric-spec.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "problem_id": "P1",
                "run_id": "r1",
                "inputs": ["data/input.csv"],
                "scripts": ["code/solve_problem.py"],
                "metrics": [
                    {
                        "id": "unsupported_numeric_outputs",
                        "label": "Unsupported numeric outputs",
                        "unit": "count",
                        "scenario": "base",
                        "source": "results/problem_1.json",
                        "pointer": "/unsupported_numeric_outputs",
                        "script": "code/solve_problem.py",
                        "precision": 0,
                    },
                    {
                        "id": "missing_data_count",
                        "label": "Missing data count",
                        "unit": "count",
                        "scenario": "base",
                        "source": "results/problem_1.json",
                        "pointer": "/missing_data_count",
                        "script": "code/solve_problem.py",
                        "precision": 1,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    # Build registry via real result_contract.build() -> stores value as string "0" / "0.0"
    reg_payload = rc_build(work)
    assert reg_payload["metrics"]["unsupported_numeric_outputs"]["value"] == "0"
    assert reg_payload["metrics"]["missing_data_count"]["value"] == "0.0"
    assert u3_checks.check_claim_code_check(work) == 1

    # Non-zero substantive metric via result_contract.build() + solved problem_1.json passes
    (work / "results" / "problem_1.json").write_text(
        json.dumps({"problem": 1, "status": "solved", "objective": 12.34}),
        encoding="utf-8",
    )
    (work / "results" / "metric-spec.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "problem_id": "P1",
                "run_id": "r1",
                "inputs": ["data/input.csv"],
                "scripts": ["code/solve_problem.py"],
                "metrics": [
                    {
                        "id": "q1_optimal_cost",
                        "label": "Optimal cost",
                        "unit": "USD",
                        "scenario": "base",
                        "source": "results/problem_1.json",
                        "pointer": "/objective",
                        "script": "code/solve_problem.py",
                        "precision": 2,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    rc_build(work)
    assert u3_checks.check_claim_code_check(work) == 0


# ---------------------------------------------------------------------------
# P0-3: U4 check_latex_includes accepts \paperfigure and \appfigure
# ---------------------------------------------------------------------------


def test_p0_3_u4_check_latex_includes_accepts_paperfigure_and_appfigure(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_p0_3")
    ws.ensure_dirs()
    _make_clean_pdf(ws.figures_dir / "fig_main.pdf", "Main model figure")
    _make_clean_pdf(ws.figures_dir / "fig_app.pdf", "Appendix figure")

    (ws.figures_dir / "registry.json").write_text(
        json.dumps(
            {
                "figures": {
                    "fig_main": {
                        "fig_id": "fig_main",
                        "track": "matplotlib",
                        "pdf_path": "work/figures/fig_main.pdf",
                        "caption": "Main figure caption",
                    },
                    "fig_app": {
                        "fig_id": "fig_app",
                        "track": "html_katex",
                        "pdf_path": "work/figures/fig_app.pdf",
                        "caption": "Appendix figure caption",
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    (ws.figures_dir / "latex_includes.tex").write_text(
        "\\paperfigure[0.92\\textwidth]{figures/fig_main.pdf}{Main figure caption}{fig:main}\n"
        "\\appfigure{figures/fig_app.pdf}{Appendix figure caption}{fig:app}\n",
        encoding="utf-8",
    )
    assert u4_checks.check_latex_includes(ws.work_dir) == 0


# ---------------------------------------------------------------------------
# P0-4: Python mechanism schematic registered as track="mechanism" passes checker & gate
# ---------------------------------------------------------------------------


def test_p0_4_python_mechanism_exempt_from_hardcoded_array_and_data_load_checks(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_p0_4")
    ws.ensure_dirs()
    mech_py = ws.figures_dir / "gen_fig_mech.py"
    mech_py.write_text(
        "import numpy as np\n"
        "x = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])\n"
        "y = np.array([0.0, 0.5, 1.0, 1.2, 1.0, 0.5, 0.0, -0.2])\n",
        encoding="utf-8",
    )
    mech_pdf = ws.figures_dir / "fig_mech.pdf"
    _make_clean_pdf(mech_pdf, "Optical ray-tracing schematic")

    # Install via _install_candidate_into_figures as a Python mechanism
    cand_dir = ws.tmp_dir / "cand_mech"
    cand_dir.mkdir(parents=True, exist_ok=True)
    (cand_dir / "plot.py").write_text(mech_py.read_text(encoding="utf-8"), encoding="utf-8")
    (cand_dir / "picture.pdf").write_bytes(mech_pdf.read_bytes())

    color_ctx = resolve_effective_color_context(palette_id="cur_science", app_paths=AppPaths(root=tmp_path / "app"))
    out = _install_candidate_into_figures(
        ws,
        fig_id="fig_mech",
        artist_dir=cand_dir,
        cand_meta={"artist_id": "a1", "artist_title": "Python Mech", "render_engine": "python", "vision_passed": True},
        all_candidates=[
            {
                "artist_id": "a1",
                "artist_title": "Python Mech",
                "emphasis": "geom",
                "score": 95.0,
                "mechanical_passed": True,
                "min_font_pt": 9.0,
                "drawing_count": 30,
                "render_engine": "python",
                "png_path": "",
            }
        ],
        caption="Physical mechanism diagram",
        title="Mechanism",
        color_ctx=color_ctx,
        width_mm=160.0,
        reference_template_id="",
        kind="mechanism",
    )
    assert out["check"]["mechanical_passed"] is True
    reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8"))["figures"]["fig_mech"]
    assert reg["track"] == "mechanism"
    assert reg["vision_status"] == "passed"
    assert u4_checks.check_figure_sources(ws.work_dir) in (0, 3)


# ---------------------------------------------------------------------------
# P0-5: vision.enabled=False does not deadlock U4; preserve_vision_status works
# ---------------------------------------------------------------------------


def test_p0_5_vision_disabled_in_profile_avoids_u4_unverified_deadlock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("VISION_DISABLE", raising=False)
    app_paths = AppPaths(root=tmp_path / "app")
    app_paths.config_dir.mkdir(parents=True, exist_ok=True)
    ws = WorkspacePaths(tmp_path / "ws_p0_5")
    ws.ensure_dirs()

    prof = ModelProfile(vision=VisionConfig(enabled=False))
    ws.model_profile_json.write_text(prof.model_dump_json(indent=2), encoding="utf-8")
    assert is_vision_disabled_for_workspace(ws, app_paths) is True

    pdf = ws.figures_dir / "fig_1.pdf"
    _make_clean_pdf(pdf, "Model comparison plot")
    src = ws.figures_dir / "gen_fig_1.py"
    src.write_text("import json\nd = json.load(open('results/q1.json'))\n", encoding="utf-8")

    ctx = SimpleNamespace(ws=ws, app_paths=app_paths)
    res = handle_check_figure(ctx, {"fig_id": "fig_1", "pdf": "figures/fig_1.pdf", "src": "figures/gen_fig_1.py"})
    payload = json.loads(res.content[0].text)
    assert payload["exit_code"] == 0
    assert payload["vision_status"] == "disabled"
    assert u4_checks.pending_figure_reviews(ws.work_dir) == []
    assert u4_checks.check_figure_pdf_quality(ws.work_dir) == 0


# ---------------------------------------------------------------------------
# P0-6: EN AI_USAGE_FACTS & sync_ai_tool_ledger_entries zero CJK + recheck/continuation safe
# ---------------------------------------------------------------------------


def test_p0_6_en_ai_usage_zero_cjk_and_recheck_immutability(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_p0_6")
    ws.ensure_dirs()
    ws.project_json.write_text(json.dumps({"contest_profile": {"template": "en/mcm-latex", "lang": "en"}}), encoding="utf-8")
    ws.telemetry_steps_jsonl.parent.mkdir(parents=True, exist_ok=True)
    ws.telemetry_steps_jsonl.write_text(
        "\n".join(
            [
                json.dumps({"model_id": "deepseek/deepseek-v3"}),
                json.dumps({"model_id": "qwen/qwen-max"}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    ws.literature_ledger_json.write_text(json.dumps({"schema_version": 1, "entries": []}) + "\n", encoding="utf-8")

    facts_path = write_usage_facts(ws.root, ws.work_dir)
    facts_text = facts_path.read_text(encoding="utf-8")
    assert not _CJK_RE.search(facts_text), f"CJK found in EN AI_USAGE_FACTS: {facts_text}"

    # Idempotent rewrite preserves mtime
    mtime1 = facts_path.stat().st_mtime_ns
    write_usage_facts(ws.root, ws.work_dir)
    assert facts_path.stat().st_mtime_ns == mtime1

    added = sync_ai_tool_ledger_entries(ws)
    assert len(added) == 2
    ledger_text = ws.literature_ledger_json.read_text(encoding="utf-8")
    assert not _CJK_RE.search(ledger_text), f"CJK found in EN LITERATURE_LEDGER: {ledger_text}"


# ---------------------------------------------------------------------------
# P0-7: register_metric_from_args clamps default precision to <= 12
# ---------------------------------------------------------------------------


def test_p0_7_result_contract_registration_clamps_default_precision(tmp_path: Path) -> None:
    work = tmp_path / "work"
    (work / "code").mkdir(parents=True)
    (work / "results").mkdir(parents=True)
    (work / "data").mkdir(parents=True)
    (work / "code" / "q1.py").write_text("print(1)\n", encoding="utf-8")
    (work / "data" / "in.csv").write_text("a\n1\n", encoding="utf-8")
    (work / "results" / "q1.json").write_text(
        json.dumps({"ratio_third": 1.0 / 3.0, "sqrt2": 1.4142135623730951, "tiny": 1e-15}),
        encoding="utf-8",
    )
    base = {
        "problem_id": "P1",
        "run_id": "r1",
        "inputs": ["data/in.csv"],
        "source": "code/q1.py",
        "artifact": "results/q1.json",
        "unit": "1",
    }
    s1 = rc_candidate(work, {**base, "key": "ratio_third", "value": 1.0 / 3.0}, {})
    assert s1["metrics"][0]["precision"] == 12
    s2 = rc_candidate(work, {**base, "key": "sqrt2", "value": 1.4142135623730951, "precision": None}, s1)
    by_id = {m["id"]: m for m in s2["metrics"]}
    assert by_id["sqrt2"]["precision"] == 12
    s3 = rc_candidate(work, {**base, "key": "tiny", "value": 1e-15}, s2)
    by_id3 = {m["id"]: m for m in s3["metrics"]}
    assert 0 <= by_id3["tiny"]["precision"] <= 12


# ---------------------------------------------------------------------------
# P0-8: mcp_view_figure never writes sibling .png beside PDF (UpstreamGuard & concurrency safe)
# ---------------------------------------------------------------------------


def test_p0_8_view_figure_does_not_write_sibling_png_and_is_thread_safe(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_p0_8")
    ws.ensure_dirs()
    raw_pdf = ws.deliverable_raw_data_dir / "problem.pdf"
    _make_clean_pdf(raw_pdf, "Immutable raw problem PDF")
    paper_pdf = ws.paper_dir / "main.pdf"
    _make_clean_pdf(paper_pdf, "Compiled paper PDF")

    ctx = MCPBridgeContext(unit="U5", workspace_root=ws.root)
    guard = UpstreamGuard(ws)
    snap = guard.prepare_unit("U5:formula_review", protected_work_paths=["paper/main.pdf"])

    def _call(path_str: str) -> dict[str, Any]:
        res = handle_view_figure(ctx, {"path": path_str})
        assert not res.is_error
        return json.loads(res.content[0].text)

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_call, ["paper/main.pdf"] * 3 + ["../产物/原始数据/problem.pdf"] * 3))

    assert all(r["ok"] for r in results)
    assert not (ws.paper_dir / "main.png").exists()
    assert not (ws.deliverable_raw_data_dir / "problem.png").exists()
    assert guard.verify_and_restore(snap, read_only=True).ok


# ---------------------------------------------------------------------------
# P0-9: APMCM baselineskip 18.7pt & Roman-numeral VI. References / VII. Appendix
# ---------------------------------------------------------------------------


def test_p0_9_apmcm_layout_profile_and_roman_appendix_headings() -> None:
    prof = profile_for("en/apmcm-latex")
    assert prof["baseline"] == pytest.approx(18.7, abs=0.05)
    assert profile_for("apmcm")["baseline"] == pytest.approx(18.7, abs=0.05)
    assert LAYOUT_PROFILES["en/apmcm-latex"]["baseline"] == pytest.approx(18.7, abs=0.05)

    assert _heading_matches("VI. References", ("references", "bibliography"))
    assert _heading_matches("VII. Appendix", ("appendix", "appendices"))
    assert _heading_matches("Appendix A: Core Modeling Code", ("appendix", "appendices"))
    assert not _heading_matches("Appendix A presents the parameter table in detail.", ("appendix", "appendices"))


# ---------------------------------------------------------------------------
# P0-10: PyMuPDF subset-prefixed math fonts exempt from 8pt floor & overlap
# ---------------------------------------------------------------------------


def test_p0_10_subset_prefixed_math_font_helpers() -> None:
    assert u4_checks._is_math_font("ABCDEF+KaTeX_Main-Regular")
    assert u4_checks._is_math_font("QWERAS+CMMI7")
    assert u4_checks._is_math_font("XYZWAB+STIXGeneral-Italic")
    assert u4_checks._is_math_font("ZZZAAA+DejaVuMathTeXGyre")
    assert not u4_checks._is_math_font("ABCDEF+Helvetica")
    assert not u4_checks._is_math_font("ABCDEF+TimesNewRoman")


# ---------------------------------------------------------------------------
# P0-11: focus_patch ledger fingerprints, UpstreamGuard fragment lock, _load_contest_guide
# ---------------------------------------------------------------------------


def test_p0_11_upstream_guard_fragment_lock_and_contest_guide_normalization(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_p0_11")
    ws.ensure_dirs()
    ledger = ws.reports_dir / "DERIVATION_LEDGER.md"
    ledger.write_text(
        "# Derivations\n\n## Problem 1\n### eq:p1:mass\n$m = 1$\n\n## Problem 2\n### eq:p2:heat\n$Q = 2$\n",
        encoding="utf-8",
    )

    guard = UpstreamGuard(ws)
    # Lock only q1 fragment; editing q2 must NOT be rolled back even when eq_id uses p1/p2
    snap = guard.prepare_unit("focus_patch:test", protected_work_paths=["reports/DERIVATION_LEDGER.md#q1"])
    assert "reports/DERIVATION_LEDGER.md" in snap.fragments
    assert "eq:p1:mass" in snap.fragments["reports/DERIVATION_LEDGER.md"]

    ledger.write_text(
        "# Derivations\n\n## Problem 1\n### eq:p1:mass\n$m = 1$\n\n## Problem 2\n### eq:p2:heat\n$Q = 99$\n",
        encoding="utf-8",
    )
    rep = guard.verify_and_restore(snap)
    assert rep.ok, rep.violations
    assert "$Q = 99$" in ledger.read_text(encoding="utf-8")

    # Modifying locked q1 MUST be detected and restored
    ledger.write_text(
        "# Derivations\n\n## Problem 1\n### eq:p1:mass\n$m = 777$\n\n## Problem 2\n### eq:p2:heat\n$Q = 99$\n",
        encoding="utf-8",
    )
    rep2 = guard.verify_and_restore(snap)
    assert not rep2.ok

    # _load_contest_guide handles un-normalized en/mcm-latex without ValueError
    ws.project_json.write_text(json.dumps({"contest_profile": {"template": "en/mcm-latex"}}), encoding="utf-8")
    engine = OrchestratorEngine(ws, ModelProfile(), "sk-test")
    guide = engine._load_contest_guide("U5")
    assert isinstance(guide, str) and len(guide) > 50


# ---------------------------------------------------------------------------
# P1-1 & P1-2: Template ID normalization, contest year/problem extraction, is_mcm_root
# ---------------------------------------------------------------------------


def test_p1_1_and_p1_2_template_normalization_year_problem_and_is_mcm_root(tmp_path: Path) -> None:
    assert normalize_template_id("MCM") == "mcm"
    assert normalize_template_id("icm") == "mcm"
    assert normalize_template_id("ICM") == "mcm"
    assert normalize_template_id("mcm-icm") == "mcm"
    assert normalize_template_id("en/mcm-latex") == "mcm"
    assert normalize_template_id("APMCM") == "apmcm"

    ws = WorkspacePaths(tmp_path / "ws_p1_1")
    ws.ensure_dirs()
    ws.project_json.write_text(json.dumps({"contest_profile": {"template": "en/mcm-latex"}}), encoding="utf-8")
    assert outline.is_mcm_root(ws.work_dir) is True

    contract = {
        "schema_version": 1,
        "requirements": [{"id": "R1", "source": {"file": "raw/2025_MCM_Problem_C_Data.pdf"}}],
    }
    (ws.reports_dir / "TASK_CONTRACT.json").write_text(json.dumps(contract), encoding="utf-8")
    assert extract_contract_contest_year(ws.work_dir) == "2025"
    assert paper_core.resolve_problem_chosen(ws.work_dir, {})["problem_chosen"] == "C"


# ---------------------------------------------------------------------------
# P1-3: Windows drive path preservation & advisory-immune judge convergence
# ---------------------------------------------------------------------------


def test_p1_3_windows_drive_locations_and_advisory_excluded_from_convergence() -> None:
    issues = [
        RepairIssue(code="A1", location=r"C:\Users\demo\work\paper\sections\01.tex:42", severity="major", description="a"),
        RepairIssue(code="A2", location=r"C:\Users\demo\work\paper\sections\02.tex:15", severity="major", description="b"),
    ]
    locs = _normalized_issue_locations(issues)
    assert "c" not in locs
    assert len(locs) == 2

    # Persistent advisory must NOT defeat renamed-code replacement detection on blocking majors
    ex = UnitExecution.__new__(UnitExecution)
    ex.unit = "U2"
    ex.result = UnitExecutionResult(unit="U2", status="running")
    ex._judge_issue_history = []
    ex._judge_stall_streak = 0
    ex._judge_replacement_streak = 0
    ex._judge_replacement_baseline = None

    stopped = False
    for r_idx in range(1, 7):
        tkt = RepairTicket(
            ticket_id=f"t{r_idx}",
            source_unit="u2_gate",
            target_unit="U2",
            summary="churn with persistent advisory",
            issues=[
                RepairIssue(code=f"NEW_MAJOR_{r_idx}_A", location="reports/MODEL_DESIGN.md:10", severity="major", description="m1"),
                RepairIssue(code=f"NEW_MAJOR_{r_idx}_B", location="reports/MODEL_DESIGN.md:20", severity="major", description="m2"),
                RepairIssue(code="PERSISTENT_ADVISORY", location="reports/TASK_CONTRACT.json:1", severity="advisory", description="adv"),
            ],
            round_index=r_idx,
        )
        try:
            ex._check_judge_convergence(tkt)
        except RuntimeError:
            stopped = True
            break
    assert stopped, "Persistent advisory must not disable judge replacement-churn detector"


# ---------------------------------------------------------------------------
# P1-4 + Q2: Multiline WRITE-20 & APMCM code-listings exclude internal gate scripts
# ---------------------------------------------------------------------------


def test_p1_4_q2_multiline_write20_and_apmcm_code_listings_exclusion(tmp_path: Path) -> None:
    work = tmp_path / "work"
    (work / "code").mkdir(parents=True)
    (work / "paper" / "sections").mkdir(parents=True)
    (work / "code" / "q1_solve.py").write_text("print('core solver')\n", encoding="utf-8")
    (work / "code" / "validate_results.py").write_text("print('gate script')\n", encoding="utf-8")
    (work / "code" / "audit_constraints.py").write_text("print('audit script')\n", encoding="utf-8")
    (work / "code" / "freeze_results.py").write_text("print('freeze script')\n", encoding="utf-8")

    # APMCM source_files excludes internal gate/audit scripts and retains core solver
    kept = [p.name for p in code_listings.source_files(work)]
    assert "q1_solve.py" in kept
    for banned in ("validate_results.py", "audit_constraints.py", "freeze_results.py"):
        assert banned not in kept

    # Multiline \lstinputlisting in appendix AND code-listings.tex caught by WRITE-20
    (work / "paper" / "sections" / "08-appendix.tex").write_text(
        "\\section{Appendix}\n"
        "\\lstinputlisting[\n"
        "  language=Python,\n"
        "  caption={Audit}\n"
        "]{\n"
        "  ../code/validate_results.py\n"
        "}\n",
        encoding="utf-8",
    )
    findings = prose_lint(work)
    all_items = [*(findings.get("errors") or []), *(findings.get("warnings") or []), *(findings.get("issues") or [])]
    assert any(
        (isinstance(f, dict) and f.get("rule") == "WRITE-20") or (isinstance(f, str) and "WRITE-20" in f)
        for f in all_items
    ), findings


# ---------------------------------------------------------------------------
# P1-5: plot_utils NMA_WORK_DIR + tornado_sensitivity EN labels (signature unchanged) + EN prompt locks
# ---------------------------------------------------------------------------


def test_p1_5_plot_utils_env_and_en_tornado_and_svg25d_prompt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Public signature of tornado_sensitivity must remain strictly unchanged
    sig = inspect.signature(tornado_sensitivity)
    assert sig.parameters["low_label"].default == "下调扰动"
    assert sig.parameters["high_label"].default == "上调扰动"

    work = tmp_path / "en_work"
    (work / "reports").mkdir(parents=True)
    (work / "reports" / "TASK_CONTRACT.json").write_text(
        json.dumps({"contest_profile": {"template": "mcm", "lang": "en", "page_width_mm": 165.0}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("NMA_WORK_DIR", str(work))
    w_mm, lang = _resolve_contest_placement(None, "cumcm", "zh")
    assert w_mm == pytest.approx(165.0)
    assert lang == "en"

    fig, ax = plt.subplots()
    tornado_sensitivity(ax, ["Alpha", "Beta"], [-1.2, -0.5], [1.4, 0.8])
    legend_labels = [t.get_text() for t in (ax.get_legend().get_texts() if ax.get_legend() else [])]
    if not legend_labels:
        legend_labels = [h.get_label() for h in ax.containers]
    plt.close(fig)
    assert "Decrease" in legend_labels and "Increase" in legend_labels
    assert not any(_CJK_RE.search(lbl) for lbl in legend_labels)

    # build_mechanism_svg25d_prompt with lang="en" enforces English-only redline
    color_ctx = resolve_effective_color_context(palette_id="cur_science", app_paths=AppPaths(root=tmp_path / "app"))
    prompt_en = build_mechanism_svg25d_prompt(
        topic="Heliostat reflection cone",
        section="model_formulation",
        caption="Heliostat ray reflection",
        context_text="Tower height 80 m.",
        color_ctx=color_ctx,
        width_mm=160.0,
        lang="en",
    )
    assert "English-Only" in prompt_en or "ZERO Chinese" in prompt_en

    # Display planner EN template locks title and visual_tone_summary to {prose_lang}
    assert "{prose_lang}" in _DISPLAY_PLANNER_PROMPT
    assert '"visual_tone_summary": "<2-sentence paper-wide visual coordination rule in {prose_lang}>"' in _DISPLAY_PLANNER_PROMPT
    assert '"title": "<short {prose_lang} title>"' in _DISPLAY_PLANNER_PROMPT
    ws_en_plan = WorkspacePaths(tmp_path / "ws_en_plan")
    ws_en_plan.ensure_dirs()
    (ws_en_plan.reports_dir / "TASK_CONTRACT.json").write_text(
        json.dumps({"contest_profile": {"template": "mcm", "lang": "en", "page_width_mm": 160.0}}),
        encoding="utf-8",
    )
    plan_out = run_display_planner(
        ws_en_plan,
        app_paths=AppPaths(root=tmp_path / "app"),
        explicit_figures=[{"fig_id": "fig_roadmap", "kind": "first_figure", "track": "html_katex", "title": "Roadmap"}],
    )
    assert "discrete palette" in str((plan_out.get("plan") or {}).get("visual_tone_summary") or "")


# ---------------------------------------------------------------------------
# P1-6: SKILL.md byte budgets, gate CLI flexibility, Wave 1/2 prompt boundaries
# ---------------------------------------------------------------------------


def test_p1_6_skills_budget_and_cli_arg_order() -> None:
    for rel in ("skills/u5_write_en/SKILL.md", "skills/u5_write/SKILL.md", "skills/u3_solve/SKILL.md"):
        raw = (REPO_ROOT / rel).read_bytes()
        assert len(raw) <= 8192, f"{rel} exceeds 8192 bytes: {len(raw)}"

    u5_en = (REPO_ROOT / "skills/u5_write_en/SKILL.md").read_text(encoding="utf-8")
    assert "lib/publication/preflight.py" not in u5_en
    assert "python -m lib.publication.preflight" in u5_en
    assert "validate_results.py" in u5_en or "audit_constraints.py" in u5_en

    u5_zh = (REPO_ROOT / "skills/u5_write/SKILL.md").read_text(encoding="utf-8")
    assert "writing/ai_tools_pdf.md" in u5_zh

    # Both `--root . verify` and `verify --root .` parse cleanly
    from lib.gate.cli import main as gate_main

    assert gate_main(["--root", str(REPO_ROOT), "verify"]) == 0
    assert gate_main(["verify", "--root", str(REPO_ROOT)]) == 0
