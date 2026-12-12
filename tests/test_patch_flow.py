"""Exercise ordered updates, rollback, and undo on a two-question workspace."""

import json

import pymupdf
import pytest

from core.patch.focus_patch import FocusPatchEngine, RevisionMismatchError
from core.patch.versions import VersionStore
from core.workspace.paths import WorkspacePaths
from test_focus_patch import _seed_two_question_workspace


def test_no_unknown_or_unconfirmed_patch(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    engine = FocusPatchEngine(ws)
    with pytest.raises(ValueError):
        engine.propose(["model:q2"])
    _seed_two_question_workspace(ws)
    engine.propose(["model:q2"])
    with pytest.raises(RevisionMismatchError):
        engine.execute(target_nodes=["model:q2"], unit_executor=lambda *_: True)


@pytest.mark.parametrize("tamper", [False, True])
def test_question_patch_order_and_scope(tmp_path, tamper):
    ws = WorkspacePaths(tmp_path)
    _seed_two_question_workspace(ws)
    ledger = ws.reports_dir / "DERIVATION_LEDGER.md"
    result = ws.results_dir / "q2.json"
    figure = ws.figures_dir / "fig_q2_main.pdf"
    delivery = ws.deliverable_paper_dir / "paper.pdf"
    registry = ws.results_registry_json
    ledger.write_text("eq:q1:a x=11\neq:q2:b y=41\n")
    result.write_text(json.dumps({"val": 41}))
    registry.write_text('{"b":41}')
    delivery.write_bytes(b"41")
    fpe = FocusPatchEngine(ws)
    assert fpe._try_zero_token_figure_rerun("fig:q2_main", "figures/gen_fig_q2_main.py",
                                           "figures/fig_q2_main.pdf")
    before = figure.read_bytes()
    proposal = fpe.propose(["model:q2"])
    seen = []

    def execute(unit, scope, locked, instruction):
        if unit == "U2":
            ledger.write_text(f"eq:q1:a x={99 if tamper else 11}\neq:q2:b y=42\n")
        if unit == "U3":
            result.write_text(json.dumps({"val": 42}))
            registry.write_text('{"b":42}')
        if unit == "U5":
            with pymupdf.open(figure) as doc:
                seen.append(doc[0].get_text().strip())
            delivery.write_bytes(figure.read_bytes())
            (ws.reports_dir / "new.json").write_text("{}")
        return True

    outcome = fpe.execute(target_nodes=["model:q2"], expected_revision=proposal.proposal_revision,
                          unit_executor=execute)
    if tamper:
        assert not outcome.ok and outcome.rolled_back
    else:
        assert outcome.ok, outcome.message
        assert seen == ["Q2 Metric: 42"]
        assert delivery.read_bytes() == figure.read_bytes() != before
        assert VersionStore(ws).undo_patch(outcome.patch_id).ok
    assert result.read_text() == json.dumps({"val": 41})
    assert figure.read_bytes() == before
    assert ledger.read_text() == "eq:q1:a x=11\neq:q2:b y=41\n"
    assert registry.read_text() == '{"b":41}'
    assert delivery.read_bytes() == b"41"
    assert not (ws.reports_dir / "new.json").exists()


def test_raw_change_cancels_pending_patch(tmp_path):
    ws = WorkspacePaths(tmp_path)
    _seed_two_question_workspace(ws)
    raw = ws.deliverable_raw_data_dir / "problem.txt"
    raw.write_text("A")
    engine = FocusPatchEngine(ws)
    proposal = engine.propose(["code:q2"])
    raw.write_text("B")
    with pytest.raises(RevisionMismatchError):
        engine.execute(target_nodes=["code:q2"], expected_revision=proposal.proposal_revision,
                       unit_executor=lambda *_: True)
