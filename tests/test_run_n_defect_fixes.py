"""Regression tests for run_n contestant full-flow defects D-n1, D-n4..D-n8 and C2/C3."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from api.services.studio_service import classify_doc_unit, classify_file_kind
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ProviderConfig
from core.orchestrator import checkpoints
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.ledger import UnitLedger
from core.runner.profile_router import resolve_context_limits, resolve_model_capabilities
from core.workspace.manager import UploadedFile, WorkspaceManager
from lib.delivery.core import body_pdf_name
from lib.paper_structure import assemble, check
from lib.publication import layout_review
from lib.publication.layout_review import _tex_normal_form


def _make_ws(tmp_path: Path, *, contest: str = "mcm", team_number: str = ""):
    mgr = WorkspaceManager(AppPaths(root=tmp_path))
    meta = mgr.create_workspace(
        name="Run N Fix Test",
        contest=contest,
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Q1: model it.\n")],
        team_number=team_number,
    )
    return mgr.workspace_paths(meta.project_id)


def _seed_engine(tmp_path: Path, unit: str = "U3") -> tuple[OrchestratorEngine, object]:
    ws = _make_ws(tmp_path)
    engine = object.__new__(OrchestratorEngine)
    engine.ws = ws
    engine.ledger = UnitLedger(ws)
    engine._load_decisions = lambda: type("D", (), {"entries": []})()
    engine._log = lambda *a, **k: None
    engine._emit = lambda *a, **k: None
    class _Dep:
        def refresh_hashes(self):
            pass
    engine.dep_graph = _Dep()
    ws.reports_dir.mkdir(parents=True, exist_ok=True)
    engine.ledger.update(unit, status="running")
    return engine, ws


def test_u3_finalize_handles_dict_artifact_paths_unsigned_and_signed(tmp_path: Path) -> None:
    engine, ws = _seed_engine(tmp_path)
    digest_path = ws.reports_dir / "U3_DIGEST.json"
    payload = {
        "schema_version": 1,
        "unit": "U3",
        "status": "passed",
        "updated_at": "2026-12-28T00:00:00+00:00",
        "artifact_paths": {"code": "code/a.py, code/b.py", "results": "results/r.json"},
        "open_items_for_downstream": ["keep scope explicit"],
        "notes": "Gate: pass",
    }
    digest_path.write_text(json.dumps(payload), encoding="utf-8")

    engine._finalize_unit("U3", input_hash="in1", status="passed", gate_state="pass", judge_state="pass", rounds=0)
    saved = json.loads(digest_path.read_text(encoding="utf-8"))
    assert isinstance(saved["artifact_paths"], list)
    assert "code/a.py" in saved["artifact_paths"]
    assert engine.ledger.get("U3").status == "passed"

    # Signed U3 digest with a dict artifact_paths must be preserved byte-identically.
    engine2, ws2 = _seed_engine(tmp_path / "signed")
    d2 = ws2.reports_dir / "U3_DIGEST.json"
    d2.write_text(json.dumps(payload), encoding="utf-8")
    import hashlib
    from lib.validators.check_data_freeze import SECTIONS
    freeze = {section: {} for section in SECTIONS}
    freeze["source_hash"]["reports/U3_DIGEST.json"] = hashlib.sha256(d2.read_bytes()).hexdigest()
    (ws2.reports_dir / "DATA_FREEZE.json").write_text(json.dumps(freeze), encoding="utf-8")
    before = d2.read_bytes()
    engine2._finalize_unit("U3", input_hash="in2", status="passed", gate_state="pass", judge_state="pass", rounds=0)
    assert d2.read_bytes() == before


def test_u4_checkpoint_hash_ignores_lazy_history_manifest_but_not_figures(tmp_path: Path) -> None:
    ws = _make_ws(tmp_path)
    fig_pdf = ws.figures_dir / "fig_q1.pdf"
    fig_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig_pdf.write_bytes(b"pdf-v1")
    digest = ws.reports_dir / "U4_DIGEST.json"
    digest.write_text('{"unit":"U4","status":"passed"}', encoding="utf-8")

    h1 = checkpoints.output_hash(ws, "U4")
    manifest = ws.figures_dir / "candidates" / "fig_q1" / "manifest.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text('{"candidates":[{"artist_id":"v1"}]}', encoding="utf-8")
    studio = ws.figures_dir / "studios" / "fig_q1" / "studio.json"
    studio.parent.mkdir(parents=True, exist_ok=True)
    studio.write_text('{"selected_candidate":"v1"}', encoding="utf-8")
    assert checkpoints.output_hash(ws, "U4") == h1

    fig_pdf.write_bytes(b"pdf-v2")
    assert checkpoints.output_hash(ws, "U4") != h1


def test_layout_drift_treats_par_and_skip_spacing_as_layout() -> None:
    old = r"\end{thebibliography}" + "\n\n" + r"\noindent\textbf{AI tools used.} Text."
    new = r"\end{thebibliography}" + "\n\n" + r"\par\medskip" + "\n" + r"\noindent\textbf{AI tools used.} Text."
    assert _tex_normal_form(old) == _tex_normal_form(new)
    changed = list(layout_review._source_changes({"paper/references.tex": old}, {"paper/references.tex": new}))
    assert changed and all(c["kind"] == "layout" for c in changed)

    numeric = new.replace("Text.", "Value 42.")
    drift = list(layout_review._source_changes({"paper/references.tex": old}, {"paper/references.tex": numeric}))
    assert drift and all(c["kind"] != "layout" for c in drift)


def test_sensenova_68_flash_lite_window_cap_is_256k() -> None:
    builtin = AppPaths.default().builtin_provider_config
    caps = resolve_model_capabilities(
        "token-sensenova/sensenova-6.8-flash-lite",
        api_type="openai-chat-completions",
        base_url="http://127.0.0.1:3425/v1",
        builtin_path=builtin,
    )
    assert caps.context_window == 262_144
    assert caps.max_output_tokens <= 32_768
    prov = ProviderConfig(id="primary", api_type="openai-chat-completions", base_url="http://127.0.0.1:3425/v1", model_id=caps.model_id)
    window, hard = resolve_context_limits("500k", prov, caps)
    assert window == 262_144
    assert 0 < hard < 240_000


def test_document_unit_and_kind_classification_fixes() -> None:
    assert classify_doc_unit("work/reports/DATA_PROFILE.json") == "U1"
    assert classify_doc_unit("work/reports/FIGURE_MANIFEST.json") == "U1"
    assert classify_doc_unit("work/reports/TASK_CONTRACT.json") == "U1"
    assert classify_file_kind("latex_packages.tex", "work/paper/_base/latex_packages.tex", "paper") == "配置"
    assert classify_file_kind("main.tex", "work/paper/main.tex", "paper") == "论文草稿"
    assert classify_file_kind("正文.pdf", "产物/论文/正文.pdf") == "论文"


def test_mcm_team_number_flows_to_latex_and_pdf_name(tmp_path: Path) -> None:
    ws = _make_ws(tmp_path, contest="mcm", team_number="1234567")
    ws.reports_dir.mkdir(parents=True, exist_ok=True)
    (ws.reports_dir / "TASK_CONTRACT.json").write_text(
        json.dumps({"problem": {"subquestions": ["Q1"]}, "contest": {"id": "mcm", "year": 2025, "problem": "A"}}),
        encoding="utf-8",
    )
    tpl = AppPaths.default().contest_template_dir("mcm") / "latex"
    import shutil
    shutil.copytree(tpl, ws.paper_dir, dirs_exist_ok=True)
    assemble(ws.work_dir, template="mcm")
    main_tex = (ws.paper_dir / "main.tex").read_text(encoding="utf-8")
    assert r"\newcommand{\TeamNumber}{1234567}" in main_tex
    assert r"\newcommand{\ContestYear}{2025}" in main_tex
    # Placeholders now fail closed (MCM-S-11). Fill template guidance so this test checks
    # team-number/year sync rather than the unfilled draft.
    from lib.validators.placeholders import PLACEHOLDER_RE
    for _p in list((ws.paper_dir / "sections").glob("*.tex")) + list((ws.paper_dir / "blocks").glob("*.tex")):
        _p.write_text(PLACEHOLDER_RE.sub("Real content", _p.read_text(encoding="utf-8")), encoding="utf-8")
    assert check(ws.work_dir, out_dir=ws.paper_dir)["status"] == "PASS"
    assert body_pdf_name(ws.work_dir) == "1234567.pdf"

    # Unset team number must not produce 0000000.pdf filename.
    ws2 = _make_ws(tmp_path / "no_team", contest="mcm")
    ws2.reports_dir.mkdir(parents=True, exist_ok=True)
    (ws2.reports_dir / "TASK_CONTRACT.json").write_text(
        json.dumps({"problem": {"subquestions": ["Q1"]}, "contest": {"id": "mcm", "year": 2025, "problem": "A"}}),
        encoding="utf-8",
    )
    shutil.copytree(tpl, ws2.paper_dir, dirs_exist_ok=True)
    assemble(ws2.work_dir, template="mcm")
    assert body_pdf_name(ws2.work_dir) != "0000000.pdf"


def test_cumcm_page_policy_min_floor_and_bundled_skills_vendored() -> None:
    from lib.publication.prepare import _policy
    paths = AppPaths.default()
    profile = json.loads((paths.contest_template_dir("cumcm") / "profile.json").read_text(encoding="utf-8"))
    structure = json.loads((paths.contest_template_dir("cumcm") / "structure.default.json").read_text(encoding="utf-8"))
    policy = _policy(profile, structure)
    assert "min_counted_pages" not in policy  # 页数是官方上限不是下限 KPI，不设低于 28 页提醒
    craft = (paths.root / "skills" / "_references" / "writing_craft.md").read_text(encoding="utf-8")
    assert "≤ 30 页" in craft and "28–30 页" not in craft
    pack = paths.root / "runtime" / "zcode-custom" / "packages" / "bundled-skills" / "skills" / "dynamic-workflows"
    for name in ("SKILL.md", "patterns.md", "examples.md"):
        assert (pack / name).is_file(), name
