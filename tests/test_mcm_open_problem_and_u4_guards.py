import json
from pathlib import Path
from typing import Any

import pymupdf

from core.contracts.app_paths import AppPaths
from core.figures.checker import check_caption_hygiene, inspect_figure, scan_pdf_cjk_leakage
from core.figures.color_context import resolve_effective_color_context
from core.figures.mechanism_studio import run_mechanism_parallel
from core.figures.plan_enrich import enrich_figure_specs
from core.figures.studio_prompts import (
    build_mechanism_python_prompt,
    build_mechanism_svg25d_prompt,
    build_mechanism_tikz_prompt,
    build_regenerate_diagram_prompt,
    build_regenerate_matplotlib_prompt,
)
from core.workspace.paths import WorkspacePaths
from lib.gate.checks import u3_checks, u4_checks


def _make_pdf_with_text(path: Path, text: str, *, use_cjk: bool = False, fontsize: float = 12.0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        page = doc.new_page(width=454, height=280)
        page.draw_rect(pymupdf.Rect(16, 16, 438, 264), color=(0.15, 0.25, 0.45), width=1.2)
        if use_cjk:
            page.insert_text((36, 90), text, fontsize=fontsize, fontname="china-s")
        else:
            page.insert_text((36, 90), text, fontsize=fontsize, fontname="helv")
        doc.save(str(path))


def _write_en_contract(work_dir: Path) -> None:
    reports = work_dir / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "TASK_CONTRACT.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "contest_profile": {
                    "template": "mcm",
                    "lang": "en",
                    "page_width_mm": 160.0,
                    "page_limit": 25,
                    "ai_statement_mode": "in_paper",
                    "code_comment_lang": "en",
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def test_u3_claim_code_check_rejects_all_not_identifiable_open_problem(tmp_path: Path) -> None:
    work = tmp_path / "work"
    (work / "code").mkdir(parents=True)
    (work / "results").mkdir(parents=True)
    solver = work / "code" / "solve_all.py"
    solver.write_text("print('empty')\n", encoding="utf-8")

    for q in range(1, 5):
        (work / "results" / f"q{q}.json").write_text(
            json.dumps({"question": f"Q{q}", "status": "not_identifiable", "objective": None}),
            encoding="utf-8",
        )
    (work / "results" / "registry.json").write_text(
        json.dumps(
            {
                "metrics": {
                    "unsupported_numeric_outputs": {
                        "value": 0,
                        "unit": "count",
                        "source": "code/solve_all.py",
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    assert u3_checks.check_claim_code_check(work) == 1

    # Populating reproducible synthetic benchmark outputs passes.
    (work / "results" / "q1.json").write_text(
        json.dumps({"question": "Q1", "status": "synthetic_benchmark", "objective": 0.42}),
        encoding="utf-8",
    )
    (work / "results" / "registry.json").write_text(
        json.dumps(
            {
                "metrics": {
                    "q1_wear_depth_synthetic_mm": {
                        "value": 12.4,
                        "unit": "mm",
                        "source": "code/solve_all.py",
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    assert u3_checks.check_claim_code_check(work) == 0


def test_u4_gates_enforce_plan_coverage_latex_includes_and_en_cjk_guard(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_en")
    ws.ensure_dirs()
    work = ws.work_dir
    _write_en_contract(work)

    # Plan includes roadmap, mechanism, and 2 P1 data figures.
    (work / "reports" / "FIGURE_PLAN.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": [
                    {"fig_id": "fig_roadmap", "priority": "P1", "placement": "main", "family": "conceptual_flow"},
                    {"fig_id": "fig_mechanism", "priority": "P1", "placement": "main", "family": "physical_mechanism"},
                    {"fig_id": "fig_q1_q2", "priority": "P1", "placement": "main", "family": "composite_multi_panel"},
                    {"fig_id": "fig_q3_q4", "priority": "P1", "placement": "main", "family": "statistical_data"},
                ],
            }
        ),
        encoding="utf-8",
    )

    # Replicate the 6.2sol failure mode: only 2 figures created, Chinese text in mechanism, 0 data figures, no latex_includes.tex.
    _make_pdf_with_text(work / "figures" / "fig_roadmap.pdf", "Four-stage modeling roadmap", use_cjk=False)
    _make_pdf_with_text(work / "figures" / "fig_mechanism.pdf", "踏步本体 概念磨损凹陷", use_cjk=True)
    (work / "figures" / "registry.json").write_text(
        json.dumps(
            {
                "figures": {
                    "fig_roadmap": {
                        "fig_id": "fig_roadmap",
                        "track": "html_katex",
                        "pdf_path": "work/figures/fig_roadmap.pdf",
                        "caption": "Modeling roadmap for stair wear inference",
                        "vision_status": "passed",
                        "mechanical_passed": True,
                    },
                    "fig_mechanism": {
                        "fig_id": "fig_mechanism",
                        "track": "mechanism",
                        "pdf_path": "work/figures/fig_mechanism.pdf",
                        "caption": "楼梯踏步磨损机理图",
                        "vision_status": "passed",
                        "mechanical_passed": True,
                    },
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # 1. figure_sources_check must fail when data figures are planned but 0 matplotlib figures exist.
    assert u4_checks.check_figure_sources(work) == 1
    # 2. figure_pdf_quality_check must fail on missing P1 figures AND CJK text in English-contest PDF.
    assert u4_checks.check_figure_pdf_quality(work) == 1
    # 3. latex_includes must fail on missing latex_includes.tex AND Chinese caption on lang='en'.
    assert u4_checks.check_latex_includes(work) == 1

    # Now fulfill all P1 figures in clean English with valid data script and latex_includes.tex.
    _make_pdf_with_text(work / "figures" / "fig_mechanism.pdf", "Stair tread wear cross-section", use_cjk=False)
    _make_pdf_with_text(work / "figures" / "fig_q1_q2.pdf", "Synthetic wear profile regression", use_cjk=False)
    _make_pdf_with_text(work / "figures" / "fig_q3_q4.pdf", "Occupancy regime sensitivity", use_cjk=False)
    data_script = work / "figures" / "gen_data.py"
    data_script.write_text(
        "import json\nfrom pathlib import Path\nd = json.loads(Path('results/q1.json').read_text())\n",
        encoding="utf-8",
    )
    (work / "figures" / "registry.json").write_text(
        json.dumps(
            {
                "figures": {
                    "fig_roadmap": {
                        "fig_id": "fig_roadmap",
                        "track": "html_katex",
                        "pdf_path": "work/figures/fig_roadmap.pdf",
                        "caption": "Modeling roadmap for stair wear inference",
                        "vision_status": "passed",
                        "mechanical_passed": True,
                    },
                    "fig_mechanism": {
                        "fig_id": "fig_mechanism",
                        "track": "mechanism",
                        "pdf_path": "work/figures/fig_mechanism.pdf",
                        "caption": "Physical wear mechanism of stair tread",
                        "vision_status": "passed",
                        "mechanical_passed": True,
                    },
                    "fig_q1_q2": {
                        "fig_id": "fig_q1_q2",
                        "track": "matplotlib",
                        "src_path": "work/figures/gen_data.py",
                        "pdf_path": "work/figures/fig_q1_q2.pdf",
                        "caption": "Synthetic wear profile recovery across traffic regimes",
                        "vision_status": "passed",
                        "mechanical_passed": True,
                    },
                    "fig_q3_q4": {
                        "fig_id": "fig_q3_q4",
                        "track": "matplotlib",
                        "src_path": "work/figures/gen_data.py",
                        "pdf_path": "work/figures/fig_q3_q4.pdf",
                        "caption": "Occupancy identifiability bounds under synthetic sweep",
                        "vision_status": "passed",
                        "mechanical_passed": True,
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    (work / "figures" / "latex_includes.tex").write_text(
        "\n".join(
            [
                r"\includegraphics{figures/fig_roadmap.pdf}",
                r"\includegraphics{figures/fig_mechanism.pdf}",
                r"\includegraphics{figures/fig_q1_q2.pdf}",
                r"\includegraphics{figures/fig_q3_q4.pdf}",
            ]
        ),
        encoding="utf-8",
    )

    assert u4_checks.check_figure_sources(work) == 0
    assert u4_checks.check_figure_pdf_quality(work) == 0
    assert u4_checks.check_latex_includes(work) == 0


def test_single_figure_checker_catches_cjk_in_en_contest(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_check_en")
    ws.ensure_dirs()
    _write_en_contract(ws.work_dir)

    bad_pdf = ws.figures_dir / "fig_mech_cn.pdf"
    _make_pdf_with_text(bad_pdf, "踏步磨损机理", use_cjk=True)
    assert scan_pdf_cjk_leakage(bad_pdf)

    res = inspect_figure(
        ws,
        fig_id="fig_mech_cn",
        pdf_path=bad_pdf,
        track="mechanism",
        vision_fn=None,
        require_vision=False,
        update_registry=False,
        caption="踏步磨损机理示意图",
    )
    codes = {i["code"] for i in res.issues}
    assert res.exit_code == 1
    assert res.mechanical_passed is False
    assert "cjk_in_en_figure" in codes
    assert "cjk_in_en_caption" in codes

    cap_issues = check_caption_hygiene("Wear mechanism 机理", lang="en")
    assert any(i["code"] == "cjk_in_en_caption" and i["severity"] == "major" for i in cap_issues)

    # Clean English PDF passes mechanical inspection.
    good_pdf = ws.figures_dir / "fig_mech_en.pdf"
    _make_pdf_with_text(good_pdf, "Tread wear mechanism cross-section", use_cjk=False)
    res_ok = inspect_figure(
        ws,
        fig_id="fig_mech_en",
        pdf_path=good_pdf,
        track="mechanism",
        vision_fn=None,
        require_vision=False,
        update_registry=False,
        caption="Stair tread wear cross-section mechanism",
    )
    assert res_ok.exit_code == 0
    assert res_ok.mechanical_passed is True


def test_plan_enrich_routes_english_families_correctly() -> None:
    raw = [
        {"fig_id": "fig_roadmap", "priority": "P1", "placement": "main", "family": "conceptual_flow", "title": "Overall roadmap"},
        {"fig_id": "fig_mechanism", "priority": "P1", "placement": "main", "family": "physical_mechanism", "title": "Stair tread wear cross-section"},
        {"fig_id": "fig_q6", "priority": "P1", "placement": "main", "family": "statistical_data", "title": "Change-point posterior distribution"},
        {"fig_id": "fig_shared_model", "priority": "P2", "placement": "main", "family": "network_relation", "title": "Shared latent exposure graph"},
    ]
    enriched = enrich_figure_specs(raw, full_w=160.0, seed_prefix="mcm_test")
    by_id = {e["fig_id"]: e for e in enriched}

    assert by_id["fig_roadmap"]["kind"] == "first_figure"
    assert by_id["fig_roadmap"]["track"] == "html_katex"
    assert by_id["fig_roadmap"]["execution_policy"] == "template_direct_html"
    assert str(by_id["fig_roadmap"].get("matched_template_id") or "").startswith("flow-")

    assert by_id["fig_mechanism"]["kind"] == "mechanism"
    assert by_id["fig_mechanism"]["track"] == "mechanism"
    assert by_id["fig_mechanism"]["execution_policy"] == "mechanism_dual_vector_scored"
    assert by_id["fig_mechanism"].get("matched_chart_family") == "物理机理"

    assert by_id["fig_q6"]["kind"] == "experiment"
    assert by_id["fig_q6"]["track"] == "matplotlib"
    assert by_id["fig_shared_model"]["kind"] == "experiment"
    assert by_id["fig_shared_model"]["track"] == "matplotlib"


def test_en_language_lock_in_mechanism_and_regen_prompts(tmp_path: Path) -> None:
    app_paths = AppPaths(root=tmp_path / "app")
    color_ctx = resolve_effective_color_context(palette_id="cur_science", app_paths=app_paths)
    common: dict[str, Any] = {
        "topic": "Stairway wear cross-section mechanism",
        "section": "model_formulation",
        "caption": "Cross-sectional wear profile of stone stair treads",
        "context_text": "Stone tread Archard wear model under pedestrian footfall.",
        "width_mm": 160.0,
        "color_ctx": color_ctx,
        "lang": "en",
    }

    p_py = build_mechanism_python_prompt(**common)
    p_tk = build_mechanism_tikz_prompt(**common)
    p_25d = build_mechanism_svg25d_prompt(**common)
    p_diag = build_regenerate_diagram_prompt(height_mm=100.0, ver_num=2, **common)
    p_mpl = build_regenerate_matplotlib_prompt(
        topic=common["topic"],
        section=common["section"],
        caption=common["caption"],
        width_mm=160.0,
        height_mm=96.0,
        color_ctx=color_ctx,
        ver_num=2,
        work_dir_str=str(tmp_path),
        lang="en",
    )

    for prompt in (p_py, p_tk, p_25d, p_diag, p_mpl):
        assert "MANDATORY OUTPUT LANGUAGE LOCK: ENGLISH ONLY" in prompt
        assert "cjk_in_en_figure" in prompt
    assert "中心对称" not in p_py
    assert "大气透射" not in p_py
    assert "先画骨架与锚点" not in p_25d
    assert "先灰模定型" not in p_25d


def test_mechanism_parallel_passes_en_lock_and_triggers_repair_on_cjk(tmp_path: Path) -> None:
    app_paths = AppPaths(root=tmp_path / "app")
    ws = WorkspacePaths(tmp_path / "ws_mech_en")
    ws.ensure_dirs()
    _write_en_contract(ws.work_dir)

    seen_prompts: list[str] = []
    calls = {"n": 0}

    def _fake_artist(_role: Any, prompt: str, sdir: Path) -> str:
        seen_prompts.append(prompt)
        calls["n"] += 1
        if calls["n"] == 1:
            return (
                "import os\n"
                "from pathlib import Path\n"
                "import pymupdf\n"
                "out = Path(os.environ.get('NMA_FIG_OUT_PDF', 'picture.pdf'))\n"
                "with pymupdf.open() as doc:\n"
                "    p = doc.new_page(width=454, height=260)\n"
                "    p.draw_rect(pymupdf.Rect(20, 20, 434, 240), color=(0.1, 0.2, 0.4), width=1.2)\n"
                "    p.insert_text((40, 100), '踏步本体', fontsize=12, fontname='china-s')\n"
                "    doc.save(str(out))\n"
            )
        return (
            "import os\n"
            "from pathlib import Path\n"
            "import pymupdf\n"
            "out = Path(os.environ.get('NMA_FIG_OUT_PDF', 'picture.pdf'))\n"
            "with pymupdf.open() as doc:\n"
            "    p = doc.new_page(width=454, height=260)\n"
            "    p.draw_rect(pymupdf.Rect(20, 20, 434, 240), color=(0.1, 0.2, 0.4), width=1.2)\n"
            "    p.insert_text((40, 100), 'Stair tread wear zone', fontsize=12, fontname='helv')\n"
            "    doc.save(str(out))\n"
        )

    res = run_mechanism_parallel(
        ws,
        app_paths=app_paths,
        fig_id="fig_mechanism",
        topic="Stair tread Archard wear mechanism",
        caption="Stair tread wear profile cross-section",
        render_engine="python",
        artist_count=1,
        artist_executor=_fake_artist,
        max_repair_rounds=2,
    )
    assert res["ok"] is True
    assert calls["n"] == 2
    assert "MANDATORY OUTPUT LANGUAGE LOCK: ENGLISH ONLY" in seen_prompts[0]
    assert "cjk_in_en_figure" in seen_prompts[1]
    assert scan_pdf_cjk_leakage(ws.figures_dir / "fig_mechanism.pdf") == []
