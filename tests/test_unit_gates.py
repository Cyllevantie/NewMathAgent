"""Verification tests for deduplicated U1-U5 mechanical gates and five-state normalization."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pymupdf

from lib.gate import classify as gate_classify
from lib.gate import report as gate_report
from lib.gate import runner as gate_runner
from lib.gate import specs as gate_specs

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run_gate_cli(work_root: Path, *args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, "-m", "lib.gate", "--root", str(work_root), *args, "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, json.loads(proc.stdout)


def _write_sample_pdf(path: Path, text: str, fontsize: float = 11.0, width_pt: float = 453.5, height_pt: float = 240.0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    page = doc.new_page(width=width_pt, height=height_pt)
    page.insert_text((36, 80), text, fontsize=fontsize)
    doc.save(path)
    doc.close()


def test_registry_self_consistent_and_deprecated_non_blocking() -> None:
    assert gate_specs.validate(REPO_ROOT) == []
    assert set(gate_specs.steps()) >= {"U1", "U2", "U3", "U4", "U5", "tool"}

    disabled = [s for s in gate_specs.CHECKER_SPECS if not s.enabled]
    assert len(disabled) >= 5
    for spec in disabled:
        assert "candidate_deprecated" in spec.notes

    u5_write = gate_specs.specs_for_step("U5", phase="write")
    u5_verify = gate_specs.specs_for_step("U5", phase="verify")
    assert len(u5_write) >= 12
    assert len(u5_verify) >= 7
    assert {s.name for s in u5_write}.isdisjoint({s.name for s in u5_verify})


def test_five_state_normalization_and_halt_repair() -> None:
    rows = [
        {"name": "ok", "status": "pass", "blocking": True, "reason": "ok"},
        {"name": "warn", "status": "advisory", "blocking": True, "reason": "ratio"},
        {"name": "na", "status": "skipped", "skip_kind": "not-applicable", "blocking": True, "reason": "none"},
    ]
    summary = gate_report.summarize(rows)
    assert summary["pass"] is True
    assert summary["verdict_state"] == "advisory"
    assert summary["halt_repair"] is False
    assert summary["five_state_counts"] == {"pass": 2, "advisory": 1, "fail": 0, "unavailable": 0, "needs_input": 0}

    unavail_rows = [
        {"name": "broken", "status": "unavailable", "blocking": True, "reason": "missing tool"},
        {"name": "bad", "status": "fail", "blocking": True, "reason": "bad"},
    ]
    unavail_summary = gate_report.summarize(unavail_rows)
    assert unavail_summary["pass"] is False
    assert unavail_summary["verdict_state"] == "unavailable"
    assert unavail_summary["halt_repair"] is True

    needs_rows = [
        {"name": "missing", "status": "skipped", "skip_kind": "needs-input", "blocking": True, "reason": "no file"},
    ]
    needs_summary = gate_report.summarize(needs_rows)
    assert needs_summary["pass"] is False
    assert needs_summary["verdict_state"] == "needs_input"
    assert gate_classify.five_state_of(needs_rows[0]) == "needs_input"


def test_u1_and_u2_gates_detect_defects_and_pass_clean_workspace(tmp_path: Path) -> None:
    ws = tmp_path / "ws_u12"
    work = ws / "work"
    (work / "reports").mkdir(parents=True)
    raw = ws / "产物" / "原始数据"
    raw.mkdir(parents=True)
    (raw / "data.csv").write_text("x,y\n1,2\n", encoding="utf-8")

    # Missing contract triggers needs_input without crashing.
    rc, payload = _run_gate_cli(work, "one", "intake_probes")
    assert rc == 1
    assert payload["summary"]["verdict_state"] == "needs_input"

    # Populate valid U1 artifacts.
    (work / "reports" / "TASK_CONTRACT.json").write_text(
        json.dumps(
            {
                "contest_profile": {
                    "template": "cumcm",
                    "lang": "zh",
                    "page_width_mm": 160.0,
                    "ai_statement_mode": "standalone_pdf",
                    "code_comment_lang": "zh",
                },
                "problems": [{"id": "Q1"}, {"id": "Q2"}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (work / "reports" / "DATA_PROFILE.json").write_text(
        json.dumps({"datasets": [{"file": "data.csv", "rows": 1}]}, ensure_ascii=False),
        encoding="utf-8",
    )

    rc_in, p_in = _run_gate_cli(work, "one", "intake_probes")
    assert rc_in == 0 and p_in["summary"]["verdict_state"] == "pass"
    rc_dp, p_dp = _run_gate_cli(work, "one", "data_profile")
    assert rc_dp == 0 and p_dp["summary"]["verdict_state"] == "pass"

    # U2 symbol collision detection.
    (work / "reports" / "MODEL_DESIGN.md").write_text(
        "| Symbol | Meaning | Unit |\n|---|---|---|\n"
        "| `alpha` | thermal diffusivity | m2/s |\n"
        "| `alpha` | discount rate | 1/yr |\n",
        encoding="utf-8",
    )
    rc_mp, p_mp = _run_gate_cli(work, "one", "modeling_probes")
    assert rc_mp == 1 and p_mp["summary"]["verdict_state"] == "fail"

    # U2 derivation ledger verification.
    (work / "reports" / "DERIVATION_LEDGER.md").write_text(
        "# Derivation Ledger\n\neq:q1:energy $$E = mc^2$$\n" + ("details " * 8),
        encoding="utf-8",
    )
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.math_verify_tools import handle_verify_derivation

    result = handle_verify_derivation(
        MCPBridgeContext(unit="U2", workspace_root=work.parent),
        {"eq_id": "eq:q1:energy", "lhs": "m*c*c", "rhs": "m*c**2", "vars": ["m", "c"]},
    )
    assert result["verified"]
    rc_dl, p_dl = _run_gate_cli(work, "one", "derivation_ledger_schema")
    assert rc_dl == 0 and p_dl["summary"]["verdict_state"] == "pass"


def test_u3_preflight_checkpoint_and_knife_edge(tmp_path: Path) -> None:
    work = tmp_path / "ws_u3" / "work"
    (work / "code").mkdir(parents=True)
    (work / "reports").mkdir(parents=True)
    (work / "results").mkdir(parents=True)

    # English contest code with Chinese comment should fail preflight_code.
    (work / "reports" / "TASK_CONTRACT.json").write_text(
        json.dumps({"contest_profile": {"template": "mcm", "lang": "en", "code_comment_lang": "en"}}),
        encoding="utf-8",
    )
    (work / "code" / "run_all.py").write_text(
        "import sys\nsys.dont_write_bytecode = True\n# 中文注释在英文赛应失败\nx = 1\n",
        encoding="utf-8",
    )
    rc_pf, p_pf = _run_gate_cli(work, "one", "preflight_code")
    assert rc_pf == 1 and p_pf["summary"]["verdict_state"] == "fail"

    # Fix comment to English -> passes.
    (work / "code" / "run_all.py").write_text(
        "import sys\nsys.dont_write_bytecode = True\n# Compute baseline energy balance\nx = 1\n",
        encoding="utf-8",
    )
    rc_pf2, _ = _run_gate_cli(work, "one", "preflight_code")
    assert rc_pf2 == 0

    # Long run >300s without checkpoint fails checkpoint_enforcer.
    (work / "reports" / "COMPUTE_RECEIPTS.json").write_text(
        json.dumps({"runs": [{"script": "code/run_all.py", "elapsed_s": 420.0}]}),
        encoding="utf-8",
    )
    rc_ck, _ = _run_gate_cli(work, "one", "checkpoint_enforcer")
    assert rc_ck == 1

    # Knife-edge cliff drop >50% fails knife_edge_screen.
    (work / "reports" / "KNIFE_EDGE_SCREEN.json").write_text(
        json.dumps({"cases": [{"id": "q1_opt", "cliff_drop_pct": 62.5}]}),
        encoding="utf-8",
    )
    rc_ke, _ = _run_gate_cli(work, "one", "knife_edge_screen")
    assert rc_ke == 1

    # Claim-to-code provenance check.
    (work / "results" / "registry.json").write_text(
        json.dumps({"metrics": {"q1_opt": {"value": 42.0, "source": "code/run_all.py"}}}),
        encoding="utf-8",
    )
    rc_cc, _ = _run_gate_cli(work, "one", "claim_code_check")
    assert rc_cc == 0


def test_u4_figure_sources_pdf_quality_and_includes(tmp_path: Path) -> None:
    work = tmp_path / "ws_u4" / "work"
    (work / "figures").mkdir(parents=True)
    (work / "reports").mkdir(parents=True)
    (work / "code").mkdir(parents=True)
    (work / "reports" / "TASK_CONTRACT.json").write_text(
        json.dumps({"contest_profile": {"template": "cumcm", "lang": "zh", "page_width_mm": 160.0}}),
        encoding="utf-8",
    )

    # Hardcoded numeric array fails figure_sources_check.
    (work / "code" / "plot_bad.py").write_text("ys = [1, 2, 3, 4, 5, 6]\n", encoding="utf-8")
    _write_sample_pdf(work / "figures" / "fig_good.pdf", "Throughput Comparison (9.5pt)", fontsize=10.0)
    (work / "figures" / "registry.json").write_text(
        json.dumps(
            {
                "figures": [
                    {
                        "fig_id": "fig_good",
                        "track": "matplotlib",
                        "src_path": "code/plot_bad.py",
                        "pdf_path": "figures/fig_good.pdf",
                        "width_mm": 160.0,
                        "caption": "Comparison of baseline vs optimized schedule.",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (work / "figures" / "latex_includes.tex").write_text("\\includegraphics{figures/fig_good.pdf}\n", encoding="utf-8")

    rc_src, _ = _run_gate_cli(work, "one", "figure_sources_check")
    assert rc_src == 1
    rc_pdf, _ = _run_gate_cli(work, "one", "figure_pdf_quality_check")
    assert rc_pdf == 0
    rc_inc, _ = _run_gate_cli(work, "one", "latex_includes")
    assert rc_inc == 0

    # Tiny font (<8pt printed) fails figure_pdf_quality_check.
    _write_sample_pdf(work / "figures" / "fig_tiny.pdf", "Unreadable tiny axis label", fontsize=5.0)
    rc_tiny, _ = _run_gate_cli(work, "one", "figure_pdf_quality_check")
    assert rc_tiny == 1


def test_u5_citation_proof_defensive_and_layout_drift(tmp_path: Path) -> None:
    ws = tmp_path / "ws_u5"
    work = ws / "work"
    (work / "paper" / "sections").mkdir(parents=True)
    (work / "reports").mkdir(parents=True)
    snap_paper = ws / ".workspace" / "versions" / "precompile" / "20261211_000001" / "paper" / "sections"
    snap_paper.mkdir(parents=True)

    original_tex = "\\section{Model}\nWe cite \\cite{smith2024}.\nTheorem 1 holds.\n"
    (snap_paper / "s1.tex").write_text(original_tex, encoding="utf-8")
    # Pure layout spacing tweak -> layout_drift_diff must pass!
    (work / "paper" / "sections" / "s1.tex").write_text(
        original_tex + "\\vspace{4pt}\n",
        encoding="utf-8",
    )
    (work / "reports" / "LITERATURE_LEDGER.json").write_text(
        json.dumps(
            {
                "entries": [
                    {"cite_key": "smith2024", "title": "Optimization Methods", "verified": True, "lang": "en"}
                ]
            }
        ),
        encoding="utf-8",
    )
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.math_verify_tools import handle_verify_derivation

    proof = work / "reports" / "DERIVATION_LEDGER.md"
    proof.write_text("eq:q1:thm1\n$$c(x+h)-cx=ch$$\n", encoding="utf-8")
    result = handle_verify_derivation(
        MCPBridgeContext(unit="U2", workspace_root=ws),
        {"eq_id": "eq:q1:thm1", "lhs": "c*(x+h)-c*x", "rhs": "c*h", "vars": ["x", "c", "h"]},
    )
    assert result["verified"]

    rc_cite, p_cite = _run_gate_cli(work, "one", "citation_ledger_check")
    assert rc_cite == 0
    assert p_cite["summary"]["verdict_state"] == "advisory"  # < 6 citations advisory

    rc_pf, _ = _run_gate_cli(work, "one", "unregistered_proof_claim_scan")
    assert rc_pf == 0
    proof.write_text("eq:q1:thm1\n$$c(x+h)-cx=2ch$$\n", encoding="utf-8")
    rc_stale, _ = _run_gate_cli(work, "one", "unregistered_proof_claim_scan")
    assert rc_stale == 1
    rc_def, _ = _run_gate_cli(work, "one", "defensive_writing_scan")
    assert rc_def == 0
    rc_drift, _ = _run_gate_cli(work, "one", "layout_drift_diff")
    assert rc_drift == 0

    # Sneak a numeric prose edit + TODO during typesetting -> both defensive & drift fail.
    (work / "paper" / "sections" / "s1.tex").write_text(
        original_tex + "Total profit is 999.9. TODO fix later.\n",
        encoding="utf-8",
    )
    rc_def2, _ = _run_gate_cli(work, "one", "defensive_writing_scan")
    assert rc_def2 == 1
    rc_drift2, _ = _run_gate_cli(work, "one", "layout_drift_diff")
    assert rc_drift2 == 1


def test_run_step_skips_disabled_candidate_deprecated_specs(tmp_path: Path) -> None:
    work = tmp_path / "ws_dep" / "work"
    work.mkdir(parents=True)
    ctx = gate_runner.context(work)
    rows, _ = gate_runner.run_step("U4", ctx)
    names = {r["name"] for r in rows}
    assert "visualization_legacy_audit" not in names
    assert "director_legacy_bundle" not in names
    assert "visualization_legacy_audit" in gate_runner.candidate_deprecated_for_step("U4")
