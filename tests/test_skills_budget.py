"""M4.5 verification: Skill byte/line/skeleton budgets and synthetic 2-question U1->U5 E2E gate."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pymupdf
from test_contract_flow import seed_freeze, seed_intake, seed_results
from test_orchestrator_engine import seed_derivations, seed_layout

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.orchestrator.dep_graph import DepGraphManager, default_problem_dep_graph
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult, run_mechanical_gate
from core.patch.focus_patch import FocusPatchEngine
from core.patch.versions import VersionStore
from core.runner.zcode_runner import TurnResult
from core.workspace.manager import UploadedFile, WorkspaceManager

REPO_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_SECTIONS = (
    "## 阶段边界",
    "## 输入与产出",
    "## 工作流程",
    "## 判据与自检",
    "## 交回与失败处理",
    "## 参考",
)
UNIT_SKILLS = (
    ("u1_intake", 8192),
    ("u2_model", 8192),
    ("u3_solve", 8192),
    ("u4_figure", 8192),
    ("u5_write", 6144),
    ("u5_write_en", 8192),
)


def _prompt_bytes(raw: bytes) -> int:
    """Byte budget is about prompt text, so measure LF-normalized size.

    A Windows checkout with core.autocrlf adds one CR per line, which pushed
    u5_write over 6144 B in CI although the repo blob is well under it.
    """
    return len(raw.replace(b"\r\n", b"\n"))


def test_all_unit_skills_obey_budget_skeleton_and_focus_header() -> None:
    ref = REPO_ROOT / "skills" / "_references" / "stage_discipline.md"
    assert ref.is_file()
    assert _prompt_bytes(ref.read_bytes()) <= 8192

    for folder, max_bytes in UNIT_SKILLS:
        path = REPO_ROOT / "skills" / folder / "SKILL.md"
        assert path.is_file(), f"Missing skill file: {path}"
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        lines = text.splitlines()

        size = _prompt_bytes(raw)
        assert size <= max_bytes, f"{folder}/SKILL.md is {size} B > {max_bytes} B"
        assert len(lines) <= 200, f"{folder}/SKILL.md has {len(lines)} lines > 200"

        # 3-line FOCUS_PATCH_SCOPE declaration near top.
        quote_lines = [ln for ln in lines[:12] if ln.startswith("> ")]
        assert len(quote_lines) >= 3, f"{folder}/SKILL.md must have a 3-line FOCUS_PATCH_SCOPE header"
        assert "FOCUS_PATCH_SCOPE" in "\n".join(quote_lines)

        # Standard 6-section skeleton + shared discipline pointer.
        for heading in REQUIRED_SECTIONS:
            assert heading in text, f"{folder}/SKILL.md missing section {heading}"
        assert "skills/_references/stage_discipline.md" in text


def test_loaded_unit_skill_includes_shared_discipline_content() -> None:
    engine = object.__new__(OrchestratorEngine)
    engine.app_paths = AppPaths.default()

    prompt_text = engine._load_skill_text("U5")

    assert "严禁编造计算结果" in prompt_text


def test_u1_to_u4_do_not_inline_u5_writing_craft_and_stay_compact() -> None:
    """U1-U4 must only inline explicit @include directives and never pull in U5 writing_craft."""
    engine = object.__new__(OrchestratorEngine)
    engine.app_paths = AppPaths.default()

    for unit, max_expanded in (("U1", 12_000), ("U2", 12_000), ("U3", 20_000), ("U4", 32_000)):
        text, files = engine._read_skill(unit)
        assert "_references/stage_discipline.md" in files
        assert not any(
            "writing_craft" in f or f.startswith("_references/writing/") or f.startswith("_references/english/")
            for f in files
        ), f"{unit} leaked U5 writing craft files: {files}"
        expanded_bytes = _prompt_bytes(text.encode("utf-8"))
        assert expanded_bytes <= max_expanded, f"{unit} expanded skill is {expanded_bytes} B > {max_expanded} B"


def test_synthetic_two_question_e2e_u1_to_u5_and_q2_focus_patch(tmp_path: Path) -> None:
    app_paths = AppPaths(root=tmp_path / "app")
    # Point skills/templates to real repo assets while isolating workspaces inside tmp_path.
    real_paths = AppPaths.default()
    mgr = WorkspaceManager(app_paths)
    meta = mgr.create_workspace(
        name="Synthetic 2Q Dispatch",
        contest="cumcm",
        u1_confirm_mode="manual",
        uploaded_files=[
            UploadedFile(relative_path="problem.txt", content="问题1：求最小运输成本。问题2：多目标调度。\n".encode("utf-8")),
            UploadedFile(relative_path="demand.csv", content=b"node,demand\nA,120\nB,85\n"),
        ],
    )
    ws = mgr.workspace_paths(meta.project_id)
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com",
            model_id="claude-sonnet-5",
            context_window=500_000,
        )
    )

    u3_attempt = {"n": 0}
    raw_csv = ws.deliverable_raw_data_dir / "demand.csv"
    original_csv = raw_csv.read_bytes()

    def synthetic_executor(**kw: Any) -> TurnResult:
        unit = kw["unit"]
        if kw.get("read_only"):
            return TurnResult(0, f"j_{unit}", ws.tmp_dir / "hj", "custom", '{"status":"PASS","issues":[]}', 0.05)

        if unit == "U1":
            seed_intake(ws, {
                "template": "cumcm", "lang": "zh", "page_width_mm": 160.0,
                "ai_statement_mode": "standalone_pdf", "code_comment_lang": "zh",
            }, "problem.txt", "问题1：求最小运输成本。问题2：多目标调度。")
            (ws.reports_dir / "DATA_PROFILE.json").write_text(
                json.dumps({"datasets": [{"file": "demand.csv", "rows": 2}]}),
                encoding="utf-8",
            )
            ws.literature_ledger_json.write_text(
                json.dumps(
                    {
                        "entries": [
                            {"cite_key": f"ref{i}", "title": ("调度模型研究" if i % 2 == 0 else "Dispatch Opt"), "verified": True, "lang": ("zh" if i % 2 == 0 else "en")}
                            for i in range(1, 11)
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
        elif unit == "U2":
            (ws.models_dir / "q1.md").write_text("# Q1 LP Model\n", encoding="utf-8")
            (ws.models_dir / "q2.md").write_text("# Q2 Heuristic Model\n", encoding="utf-8")
            (ws.reports_dir / "MODEL_DESIGN.md").write_text(
                "| Symbol | Meaning | Unit |\n|---|---|---|\n| `c_i` | unit cost | CNY |\n",
                encoding="utf-8",
            )
            seed_derivations(ws)
        elif unit == "U3" and kw.get("role_key") == "U3:robustness":
            seed_freeze(ws)
        elif unit == "U3":
            u3_attempt["n"] += 1
            if u3_attempt["n"] == 1:
                # Deliberate tamper on 产物/原始数据/ to verify UpstreamGuard restores it automatically!
                raw_csv.write_bytes(b"TAMPERED")
            seed_results(ws)
            (ws.code_dir / "problem_2.py").write_text(
                "import sys\nsys.dont_write_bytecode = True\n# 问题2求解\nprint(85)\n", encoding="utf-8")
            (ws.results_dir / "q1.json").write_text(json.dumps({"cost": 120.0}), encoding="utf-8")
            (ws.results_dir / "q2.json").write_text(json.dumps({"cost": 85.0}), encoding="utf-8")
        elif unit == "U4":
            for q in ("q1", "q2"):
                (ws.figures_dir / f"gen_fig_{q}_main.py").write_text(
                    f"import json\nfrom pathlib import Path\nimport pymupdf\n"
                    f"d = json.loads(Path('results/{q}.json').read_text(encoding='utf-8'))\n"
                    f"doc = pymupdf.open()\np = doc.new_page(width=453.5, height=220)\n"
                    f"p.insert_text((36, 80), f'{q.upper()} Cost={{d[\"cost\"]}}', fontsize=10.5)\n"
                    f"doc.save('figures/fig_{q}_main.pdf')\ndoc.close()\n",
                    encoding="utf-8",
                )
                doc = pymupdf.open()
                p = doc.new_page(width=453.5, height=220)
                p.insert_text((36, 80), f"{q.upper()} Cost Baseline", fontsize=10.5)
                doc.save(ws.figures_dir / f"fig_{q}_main.pdf")
                doc.close()
            (ws.figures_dir / "registry.json").write_text(
                json.dumps(
                    {
                        "figures": [
                            {"fig_id": "fig_q1_main", "track": "matplotlib", "src_path": "figures/gen_fig_q1_main.py", "pdf_path": "figures/fig_q1_main.pdf", "width_mm": 160.0, "caption": "Q1 cost breakdown"},
                            {"fig_id": "fig_q2_main", "track": "matplotlib", "src_path": "figures/gen_fig_q2_main.py", "pdf_path": "figures/fig_q2_main.pdf", "width_mm": 160.0, "caption": "Q2 schedule trade-off"},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (ws.figures_dir / "latex_includes.tex").write_text(
                "\\includegraphics{figures/fig_q1_main.pdf}\n\\includegraphics{figures/fig_q2_main.pdf}\n",
                encoding="utf-8",
            )
        elif unit == "U5" and kw.get("role_key") == "U5:layout":
            seed_layout(ws)
        elif unit == "U5":
            (ws.paper_sections_dir / "5_problem1.tex").write_text("Q1 model cites \\cite{ref1} with cost 120.\n", encoding="utf-8")
            (ws.paper_sections_dir / "5_problem2.tex").write_text("Q2 model cites \\cite{ref2} with cost 85.\n", encoding="utf-8")
            (ws.paper_dir / "blocks").mkdir(parents=True, exist_ok=True)
            (ws.paper_dir / "blocks" / "abstract.tex").write_text("Abstract summary.\n", encoding="utf-8")

        return TurnResult(0, f"sess_{unit}", ws.tmp_dir / f"h_{unit}", "custom", f"{unit} ok", 0.05, context_used=30_000)

    # Run real subprocess `python -m lib.gate` on the focused subset of deterministic V2 checks per unit.
    unit_specs: dict[tuple[str, str | None], list[str]] = {
        ("U1", None): ["intake_probes", "data_profile"],
        ("U2", None): ["derivation_ledger_schema"],
        ("U4", None): ["figure_sources_check", "figure_pdf_quality_check", "latex_includes"],
        ("U5", "write"): ["citation_ledger_check", "unregistered_proof_claim_scan", "defensive_writing_scan"],
        ("U5", "verify"): ["layout_drift_diff"],
    }

    def real_subset_gate(ws_arg: Any, unit: str, **kw: Any) -> MechanicalGateResult:
        phase = kw.get("phase")
        chosen = unit_specs.get((unit, phase))
        return run_mechanical_gate(ws_arg, unit, app_paths=real_paths, phase=phase, specs=chosen)

    engine = OrchestratorEngine(
        ws,
        profile,
        "test-key",
        project_id=meta.project_id,
        app_paths=real_paths,
        turn_executor=synthetic_executor,
        gate_runner=real_subset_gate,
    )

    # 1. Manual mode pauses at U1 confirmation card.
    res_manual = engine.run_pipeline(start_unit="U1", confirm_mode="manual")
    assert len(res_manual) == 1 and res_manual[0].unit == "U1" and res_manual[0].status == "paused_confirm"

    # 2. Confirm U1, then run U2->U5 in auto mode (proving both modes work end-to-end).
    engine.confirm_unit("U1", approved=True)
    res_rest = engine.run_pipeline(start_unit="U2", confirm_mode="auto")
    details = [(r.unit, r.message, r.gate_result.requires_action if r.gate_result else []) for r in res_rest]
    assert [r.unit for r in res_rest] == ["U2", "U3", "U4", "U5"], details
    assert all(r.status == "passed" for r in res_rest), details
    assert ws.data_freeze_json.is_file() and (ws.paper_dir / "page-map.json").is_file()
    assert list((ws.deliverables_dir / "论文").glob("*.pdf"))
    assert list((ws.deliverables_dir / "AI使用说明").glob("*.pdf"))

    # Verify UpstreamGuard restored the tampered raw data file during U3.
    assert raw_csv.read_bytes() == original_csv

    # 3. Seed dep_graph and run focus_patch on model:q2 -> Q1 completely untouched & fig:q2_main 0-token!
    dep_mgr = DepGraphManager(ws)
    dep_mgr.save(default_problem_dep_graph(2))
    dep_mgr.refresh_hashes()

    fpe = FocusPatchEngine(ws)
    prop = fpe.propose(["model:q2"], instruction="Switch Q2 from heuristic to MILP")
    assert "model:q1" in prop.locked_nodes
    assert "code:q1" in prop.locked_nodes
    assert "tex:q1" in prop.locked_nodes

    q1_before = (ws.models_dir / "q1.md").read_text(encoding="utf-8")
    patched_units: list[str] = []

    def patch_unit_cb(unit_id: str, scope: list[str], locked: list[str], instr: str) -> bool:
        patched_units.append(unit_id)
        if unit_id == "U2":
            (ws.models_dir / "q2.md").write_text("# Q2 MILP Model\n", encoding="utf-8")
        elif unit_id == "U3":
            (ws.results_dir / "q2.json").write_text(json.dumps({"cost": 79.5}), encoding="utf-8")
        elif unit_id == "U5":
            (ws.paper_sections_dir / "5_problem2.tex").write_text("Q2 MILP cites \\cite{ref2} with cost 79.5.\n", encoding="utf-8")
        return True

    fp_res = fpe.execute(
        target_nodes=["model:q2"],
        instruction="Switch Q2 from heuristic to MILP",
        expected_revision=prop.proposal_revision,
        unit_executor=patch_unit_cb,
    )
    assert fp_res.ok is True
    assert patched_units == ["U2", "U3", "U5"]
    assert "fig:q2_main" in fp_res.zero_token_figures_passed
    assert (ws.models_dir / "q1.md").read_text(encoding="utf-8") == q1_before

    # Undo rolls Q2 back atomically.
    undo = VersionStore(ws).undo_patch(fp_res.patch_id)
    assert undo.ok is True
    assert (ws.models_dir / "q2.md").read_text(encoding="utf-8") == "# Q2 Heuristic Model\n"


def test_u5_english_workspace_loads_english_skill_and_wave2_rubric(tmp_path: Path) -> None:
    from core.orchestrator.gates import IndependentJudgeRunner
    from core.workspace.paths import WorkspacePaths

    ws = WorkspacePaths(tmp_path / "ws_english")
    ws.ensure_dirs("in_paper")
    ws.project_json.write_text(json.dumps({
        "contest_profile": {"contest_id": "mcm", "template": "mcm", "lang": "en"},
    }), encoding="utf-8")
    engine = object.__new__(OrchestratorEngine)
    engine.app_paths = AppPaths.default()
    engine.ws = ws
    text, files = engine._read_skill("U5")
    assert "u5_write_en/SKILL.md" in files
    assert "_references/english_writing_craft.md" in files
    assert "Direct-English rule" in text

    (ws.paper_dir / "structure.json").write_text(json.dumps({
        "template": "mcm", "language": "en", "problem_count": 2,
    }), encoding="utf-8")
    runner = object.__new__(IndependentJudgeRunner)
    runner.ws = ws
    runner.app_paths = AppPaths.default()
    captured: dict[str, Any] = {}

    def fake_execute(**kwargs: Any) -> str:
        captured.update(kwargs)
        return "captured"

    runner._execute_guarded_tracks = fake_execute
    assert runner.run_u5_judge_wave2() == "captured"
    prompt = captured["tracks"][0][1]
    assert "WRITE-E-01" in prompt
    assert "english_writing_craft.md" in prompt
    assert "do NOT apply Chinese-contest rules" in prompt
    assert "n+2 paragraph count" in prompt
