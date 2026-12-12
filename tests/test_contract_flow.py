"""Exercise the complete intake, numerical validation, and freeze contracts offline."""
from __future__ import annotations

import json
import csv
from pathlib import Path
import subprocess
import sys

import pymupdf
import pytest

from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.data_fact_tools import handle_register_result
from core.orchestrator.gates import run_mechanical_gate
from core.workspace.paths import WorkspacePaths
from lib.gate.checks import u3_checks, u5_checks
from lib.publication import prepare
from lib.publication.checks import inspect
from lib.result_contract.core import report
from lib.validators.check_robustness_handoff import write_freeze
from lib.validators.facts_audit import audit_facts
from lib.visualization.evidence import write_json


def seed_intake(ws: WorkspacePaths, profile: dict, filename: str, quote: str) -> None:
    """Bind a verbatim problem statement to an intake report."""
    text_path = ws.reports_dir / "INTAKE_REPORT.md"
    text_path.write_text(quote, encoding="utf-8")
    semantics = dict(quantifier="all", scope="dispatch", unit="CNY", time_reference="daily")
    requirement = {
        "id": "Q1", "status": "mapped",
        "source": {"file": "../产物/原始数据/" + filename, "quote": quote},
        "model_anchor": {"file": "reports/INTAKE_REPORT.md", "quote": quote},
        "source_semantics": semantics, "model_semantics": semantics,
    }
    write_json(ws.task_contract_json, {
        "schema_version": 1, "contest_profile": profile, "requirements": [requirement],
        "problems": [{"id": "Q1"}, {"id": "Q2"}],
    })


def seed_results(ws: WorkspacePaths) -> None:
    """Build an objective from a solver output and independently check its feasibility."""
    ctx = MCPBridgeContext(unit="U3", workspace_root=ws.root)
    script = ws.code_dir / "problem_1.py"
    script.write_text(
        'import sys\nsys.dont_write_bytecode = True\nimport json\nfrom pathlib import Path\n'
        'root = Path(__file__).resolve().parents[1]\n'
        'problem = json.loads((root / "results/problem.json").read_text())\n'
        'x = problem["constraints"][0]["rhs"]\n'
        '(root / "results/solution.json").write_text(json.dumps(dict(x=[x], objective=x*problem["c"][0])))\n',
        encoding="utf-8",
    )
    price, demand = 10, 12
    source = ws.deliverable_raw_data_dir / "orders.csv"
    if source.is_file():
        with source.open(encoding="utf-8") as file:
            order = next(csv.DictReader(file))
        price, demand = int(order["price"]), int(order["demand"])
    write_json(ws.results_dir / "problem.json", {
        "c": [price], "lower": [0], "upper": [20],
        "constraints": [{"id": "demand", "a": [1], "sense": "ge", "rhs": demand}],
    })
    subprocess.run([sys.executable, "-B", str(script)], cwd=ws.work_dir, check=True)
    solution = json.loads((ws.results_dir / "solution.json").read_text(encoding="utf-8"))
    write_json(ws.results_dir / "validation-spec.json", {
        "schema_version": 1, "kind": "linear", "inputs": ["results/problem.json"],
        "problem": "results/problem.json", "solution": "results/solution.json",
        "checks_required": ["constraint.demand", "objective"],
    })
    result = handle_register_result(ctx, {
        "key": "q1_cost", "value": solution["objective"], "unit": "CNY", "source": "code/problem_1.py",
        "artifact": "results/solution.json", "pointer": "/objective",
        "inputs": ["results/problem.json"], "problem_id": "dispatch", "run_id": "one",
    })
    assert result.get("audited"), result
    write_json(ws.reports_dir / "CONSTRAINT_AUDIT.json", {
        "constraints": [{"id": "demand", "residual": solution["x"][0] - demand, "tolerance": 1e-6}],
    })
    perturbed = [price * demand * factor for factor in (0.95, 1.05)]
    drop = 100 * (1 - min(perturbed) / solution["objective"])
    write_json(ws.reports_dir / "KNIFE_EDGE_SCREEN.json", {
        "cases": [{"id": "demand", "cliff_drop_pct": drop}],
    })


def seed_freeze(ws: WorkspacePaths) -> None:
    """Sign the frozen values after the independent review."""
    problem = json.loads((ws.results_dir / "problem.json").read_text(encoding="utf-8"))
    demand = problem["constraints"][0]["rhs"]
    costs = [problem["c"][0] * x for x in range(demand - 1, demand + 2)]
    write_json(ws.reports_dir / "CLAIMS.json", {
        "claims": [{"claim_id": "daily_cost", "metric_ids": ["q1_cost"]}],
    })
    (ws.reports_dir / "ROBUSTNESS_REPORT.md").write_text(
        f"Demand from {demand-1} to {demand+1} gives costs from {min(costs)} to {max(costs)} CNY.",
        encoding="utf-8")
    assert write_freeze(ws.work_dir)["ok"]
    assert ws.data_freeze_json.is_file()


def test_intake_and_solve_freeze_contract(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    profile = dict(template="cumcm", lang="zh", page_width_mm=160.0,
                   ai_statement_mode="standalone_pdf", code_comment_lang="zh")
    quote = "Minimize total dispatch cost."
    raw = ws.deliverable_raw_data_dir / "problem.txt"
    raw.write_text(quote, encoding="utf-8")
    seed_intake(ws, profile, raw.name, quote)
    intake = run_mechanical_gate(ws, "U1")
    assert intake.passed, intake.rows
    raw.write_text("Unrelated problem", encoding="utf-8")
    assert not run_mechanical_gate(ws, "U1").passed
    raw.write_text(quote, encoding="utf-8")
    seed_results(ws)
    solve = run_mechanical_gate(ws, "U3", phase="solve")
    assert solve.passed and len(solve.rows) == 11, solve.rows
    assert not run_mechanical_gate(ws, "U3", phase="freeze").passed
    seed_freeze(ws)
    freeze = run_mechanical_gate(ws, "U3", phase="freeze")
    assert freeze.passed and len(freeze.rows) == 2, freeze.rows
    reg = json.loads(ws.results_registry_json.read_text(encoding="utf-8"))
    reg["metrics"]["q1_cost"]["display"] = "12000"
    write_json(ws.results_registry_json, reg)
    assert not run_mechanical_gate(ws, "U3", phase="freeze").passed
    assert not run_mechanical_gate(ws, "U3", phase="solve").passed


def test_bad_reports_and_missing_evidence_cannot_pass(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    assert u3_checks.check_constraint_audit(ws.work_dir) == 2
    assert u3_checks.check_knife_edge_screen(ws.work_dir) == 2
    for row in ({}, {"residual": 0, "tolerance": -1}, {"residual": True, "tolerance": 1}):
        write_json(ws.reports_dir / "CONSTRAINT_AUDIT.json", {"constraints": [row]})
        assert u3_checks.check_constraint_audit(ws.work_dir) == 1
    for case in ({}, {"cliff_drop_pct": False}, {"cliff_drop_pct": float("nan")}, "bad"):
        write_json(ws.reports_dir / "KNIFE_EDGE_SCREEN.json", {"cases": [case]})
        assert u3_checks.check_knife_edge_screen(ws.work_dir) == 1
    (ws.paper_dir / "main.tex").write_text(r"\cite{test} Theorem 1. Theorem 2.", encoding="utf-8")
    write_json(ws.literature_ledger_json, {"entries": [{"cite_key": "test", "title": "Test"}]})
    assert u5_checks.check_citation_ledger(ws.work_dir) == 1
    write_json(ws.reports_dir / "DERIVATION_INDEX.json", {"equations": {
        "eq:q1:thm1": {"sympy_verified": True}, "eq:q1:volume": {"dimensions_verified": True},
    }})
    assert u5_checks.check_unregistered_proof_claims(ws.work_dir) == 1
    assert u5_checks.check_layout_drift_diff(ws.work_dir) == 2


def test_registration_rollback_and_three_way_reconciliation(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    seed_results(ws)
    saved = ws.results_registry_json.read_bytes()
    ctx = MCPBridgeContext(unit="U3", workspace_root=ws.root)
    result = handle_register_result(ctx, {
        "key": "q1_cost", "value": 112, "unit": "CNY", "source": "code/problem_1.py",
        "artifact": "results/solution.json", "pointer": "/objective",
    })
    assert not result["ok"] and saved == ws.results_registry_json.read_bytes()
    seed_freeze(ws)
    assert report(ws.work_dir, rendered=True)["status"] == "FAIL"
    tex = ws.paper_dir / "main.tex"
    tex.write_text(r"Cost \ResultValue{q1_cost}.", encoding="utf-8")
    assert report(ws.work_dir, rendered=True)["status"] == "PASS"
    tex.write_text(r"Cost \ResultValue{unregistered}.", encoding="utf-8")
    assert report(ws.work_dir, rendered=True)["status"] == "FAIL"
    tex.write_text("Cost 120.", encoding="utf-8")
    freeze = json.loads(ws.data_freeze_json.read_text(encoding="utf-8"))
    freeze["metrics"]["q1_cost"]["value"] = "121"
    write_json(ws.data_freeze_json, freeze)
    assert report(ws.work_dir, rendered=True)["status"] == "FAIL"


def test_claims_and_signed_outputs_remain_bound_to_the_result(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    seed_results(ws)
    seed_freeze(ws)
    (ws.paper_dir / "main.tex").write_text(r"Cost \ResultValue{q1_cost}.", encoding="utf-8")
    previous = ws.data_freeze_json.read_bytes()
    write_json(ws.reports_dir / "CLAIMS.json", {
        "claims": [{"claim_id": "daily_cost", "metric_ids": ["unknown"]}],
    })
    with pytest.raises(ValueError, match="unknown"):
        write_freeze(ws.work_dir)
    assert ws.data_freeze_json.read_bytes() == previous
    assert report(ws.work_dir, rendered=True)["status"] == "FAIL"


def test_publication_uses_actual_physical_pages(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    structure = {
        "template": "mcm", "language": "en", "enabled": ["summary", "body", "ai_statement"],
        "page_kinds": {"summary": ["summary"], "body": ["body"], "ai_statement": ["ai_statement"]},
        "page_markers": {"body": ["Introduction"], "ai_statement": ["Report on Use of AI"]},
    }
    write_json(ws.paper_dir / "structure.json", structure)
    with pytest.raises(ValueError):
        prepare(ws.work_dir)
    with pymupdf.open() as doc:
        for text in ("Summary", "Introduction", "Report on Use of AI"):
            doc.new_page().insert_text((72, 85), text)
        doc.save(ws.paper_dir / "main.pdf")
    prepare(ws.work_dir)
    report_data = inspect(ws.work_dir)
    assert report_data["status"] == "PASS", report_data
    assert report_data["total_pages"] == 3 and report_data["counted_pages"] == 2
    with (ws.paper_dir / "main.pdf").open("ab") as stream:
        stream.write(b"\n")
    assert inspect(ws.work_dir)["status"] != "PASS"


@pytest.mark.parametrize("count", [19, 20])
def test_high_parameter_reconciliation_requires_explicit_metric_references(tmp_path, count):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    metrics = {f"cost{i}": {"value": str(i + 10)} for i in range(count)}
    write_json(ws.results_registry_json, {"metrics": metrics})
    write_json(ws.data_freeze_json, {"metrics": metrics})
    tex = ws.paper_dir / "main.tex"
    contents = "\n".join(r"\ResultValue{" + key + "}" for key in metrics)
    tex.write_text(contents, encoding="utf-8")
    assert audit_facts(ws.work_dir)["status"] == "PASS"
    tex.write_text(contents.splitlines()[0], encoding="utf-8")
    result = audit_facts(ws.work_dir)
    assert result["strict"] is (count >= 20)
    assert result["status"] == ("FAIL" if count >= 20 else "ADVISORY")
