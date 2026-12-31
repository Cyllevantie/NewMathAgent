"""Organic integration tests for optional LaTeX packages (guidance, wrappers, gates, API)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.workspace.latex_packages import (
    LATEX_PACKAGE_OPTIONS,
    build_latex_package_guidance,
    ensure_paper_latex_packages_config,
    normalize_latex_packages,
    write_latex_package_config,
)
from core.workspace.paths import WorkspacePaths
from lib.validators import prose_lint
from lib.validators.package_integration import (
    extract_empheq_bodies,
    latex_packages_used_in_paper,
    package_usage_problems,
    package_usage_warnings,
)


def test_registry_contains_new_packages_and_requires_expansion() -> None:
    ids = [o.id for o in LATEX_PACKAGE_OPTIONS]
    assert "adjustbox" in ids and "colortbl" in ids
    assert len(ids) == len(set(ids)) == 22
    assert normalize_latex_packages(["empheq"]) == ["mathtools", "empheq"]
    assert normalize_latex_packages("empheq") == ["mathtools", "empheq"]
    with pytest.raises(ValueError):
        normalize_latex_packages(["tikz"])  # excluded from selectable ids by contract


def test_guidance_scenario_filtering_zh_and_en(tmp_path: Path) -> None:
    g = build_latex_package_guidance(["empheq", "gradbars", "natbib"], lang="zh")
    assert "\\corebox" in g and "\\scorebar" in g
    assert "citet" in g and "author?" in g
    # siunitx is NOT selected -> no usage line for siunitx
    assert "qty{" not in g
    assert "未勾选" in g or "natbib" in g

    en = build_latex_package_guidance(["threeparttable"], lang="en")
    assert "\\notedtable" in en and "5 arguments" in en
    assert "\\corebox" not in en  # empheq not selected


def test_package_usage_problems_flags_unselected_and_passes_selected(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path)
    sec = ws.paper_sections_dir
    sec.mkdir(parents=True, exist_ok=True)
    (sec / "4_results.tex").write_text(
        "结果如 \\notedtable{题}{tab:a}{cc}{A & B}{1 & 2}{注：来源。} 所示，"
        "\\begin{algorithm}\\KwIn{$x$}\\KwOut{$y$}\\end{algorithm}\n",
        encoding="utf-8",
    )
    # No config -> legacy behavior returns []
    assert package_usage_problems(ws.work_dir) == []

    write_latex_package_config(ws, [], contest="cumcm")
    problems = package_usage_problems(ws.work_dir)
    joined = "\n".join(problems)
    assert "notedtable" in joined and "threeparttable" in joined and "algorithm2e" in joined

    write_latex_package_config(ws, ["threeparttable", "algorithm2e"], contest="cumcm")
    assert package_usage_problems(ws.work_dir) == []


def test_prose_lint_recognizes_corebox_tblr_and_xian_tou(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path)
    sec = ws.paper_sections_dir
    sec.mkdir(parents=True, exist_ok=True)
    body = (
        "\\section{结果分析}\n"
        "目标函数值由 \\corebox{\\min_x\\; & f(x) \\\\ \\text{s.t.}\\; & Ax=b} 给出。\n"
        "其中，$A$ 为约束矩阵。\n"
        "\\begin{table}[htbp]\\centering\\caption{斜线表头对比矩阵}\\label{tab:a}\n"
        "\\begin{tblr}{colspec={cc}}\\toprule A & B \\\\ \\bottomrule\\end{tblr}\n"
        "\\end{table}\n"
        "如表~\\ref{tab:a} 所示结果稳定。\n"
    )
    (sec / "4_results.tex").write_text(body, encoding="utf-8")
    res = prose_lint.lint(ws.work_dir)
    joined = "\n".join(res["issues"])
    assert "WRITE-10" not in joined, joined  # 斜线表头 is valid typography wording
    assert "WRITE-01" not in joined, joined  # trailing punctuation inside corebox is checked cleanly


def test_empheq_body_extraction_and_quota_warnings(tmp_path: Path) -> None:
    bodies = extract_empheq_bodies(r"\corebox{\max_x f(x) \\ x\ge 0} and \begin{empheq}{align} y=1 \end{empheq}")
    assert len(bodies) == 2

    ws = WorkspacePaths(tmp_path)
    sec = ws.paper_sections_dir
    sec.mkdir(parents=True, exist_ok=True)
    (sec / "4_results.tex").write_text("\n".join(r"\corebox{x=1}" for _ in range(6)), encoding="utf-8")
    write_latex_package_config(ws, ["empheq"], contest="cumcm")
    warnings = package_usage_warnings(ws.work_dir)
    assert len(warnings) == 1 and "corebox" in warnings[0]


def test_workspace_latex_packages_get_put_api(tmp_path: Path) -> None:
    paths = AppPaths(root=tmp_path / "app")
    paths.root.mkdir(parents=True, exist_ok=True)
    app = create_app(paths)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    with TestClient(app) as client:
        r = client.post(
            "/api/workspaces",
            data={"name": "Pkg WS", "contest": "cumcm", "output_dir": str(out_dir)},
            files=[("files", ("problem.txt", b"Problem", "text/plain"))],
        )
        assert r.status_code == 200, r.text
        pid = r.json()["workspace"]["project_id"]

        r0 = client.get(f"/api/workspaces/{pid}/latex-packages")
        assert r0.status_code == 200
        assert r0.json()["selected"] == []

        r1 = client.put(f"/api/workspaces/{pid}/latex-packages", json={"selected": ["empheq", "colortbl"]})
        assert r1.status_code == 200, r1.text
        assert r1.json()["selected"] == ["mathtools", "empheq", "colortbl"]
        assert r1.json()["workspace"]["latex_packages"] == ["mathtools", "empheq", "colortbl"]

        ws = app.state.workspace_manager.workspace_paths(pid)
        tex = (ws.paper_dir / "_base" / "latex_packages.tex").read_text(encoding="utf-8")
        assert "\\NMAempheqtrue" in tex and "\\NMAcolortbltrue" in tex
        md = (ws.work_dir / "config" / "latex_packages.md").read_text(encoding="utf-8")
        assert "corebox" in md

        r_bad = client.put(f"/api/workspaces/{pid}/latex-packages", json={"selected": ["forest"]})
        assert r_bad.status_code == 400


def test_current_flags_restore_from_selection_beside_the_active_preamble(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path)
    write_latex_package_config(ws, ["empheq", "unicode-math"], contest="cumcm")
    (ws.work_dir / "config" / "latex_packages.tex").write_text(r"\NMAbmtrue", encoding="utf-8")
    (ws.paper_dir / "main.tex").write_text(r"\input{base/preamble.tex}", encoding="utf-8")

    flags = ensure_paper_latex_packages_config(ws, contest="cumcm")
    assert flags == ws.paper_dir / "base" / "latex_packages.tex"
    assert r"\NMAmathtoolstrue" in flags.read_text(encoding="utf-8")
    assert r"\NMAbmtrue" not in flags.read_text(encoding="utf-8")
    guide = build_latex_package_guidance(["empheq", "unicode-math"])
    assert r"\symbf{\theta}" in guide and r"\bm{x}" not in guide


def test_macro_usage_finds_active_commands_and_ignores_verbatim_and_comments(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path)
    write_latex_package_config(ws, ["siunitx", "colortbl"], contest="cumcm")
    nested = ws.paper_sections_dir / "results" / "metrics.tex"
    nested.parent.mkdir(parents=True)
    nested.write_text(r"""
\qty{16}{\second} and \num{1.25}
% \bm{\theta}
\verb|\cancel{x}|
\begin{lstlisting}
\KwIn{Do not parse this listing}
\end{lstlisting}
\rowcolor{black!5} proposed result
""", encoding="utf-8")
    used = latex_packages_used_in_paper(ws.work_dir)
    assert used == {"siunitx": ["sections/results/metrics.tex"], "colortbl": ["sections/results/metrics.tex"]}
    assert package_usage_problems(ws.work_dir) == []
    problems = package_usage_problems(ws.work_dir, selected=["siunitx"])
    assert len(problems) == 1 and "colortbl" in problems[0] and "metrics.tex" in problems[0]


def test_siunitx_columns_and_makecell_headers_are_counted_as_table_cells() -> None:
    from lib.validators.skeleton_tex import _column_count, _table_rows

    assert _column_count(r"@{}lS[table-format=3.1]Q[l]p{0.25\linewidth}@{}") == 4
    assert _table_rows(r"\makecell{Mean\\time} & {s} \\ Baseline & 1.24 \\") == [
        [r"\makecell{Mean\\time}", "{s}"], ["Baseline", "1.24"],
    ]


def test_english_contest_detection_and_rerunfilecheck_and_appendix_placement_gate(tmp_path: Path) -> None:
    from core.figures.display_planner import _enrich_planned_figures
    from lib.latex_packages import is_english_contest
    from lib.publication.preflight import inspect_appendix_figure_placement
    from lib.validators.latex_references import reference_warnings

    # 1) Contest language detection must cover en/mcm-latex without misclassifying cumcm
    assert is_english_contest("mcm") is True
    assert is_english_contest("apmcm") is True
    assert is_english_contest("en/mcm-latex") is True
    assert is_english_contest("en/apmcm-latex") is True
    assert is_english_contest("cumcm") is False
    assert is_english_contest("zh/cumcm-latex") is False

    ws_en = WorkspacePaths(tmp_path / "en_ws")
    write_latex_package_config(ws_en, ["empheq"], contest="en/mcm-latex")
    md_en = (ws_en.work_dir / "config" / "latex_packages.md").read_text(encoding="utf-8")
    assert "Optional LaTeX packages enabled" in md_en

    # 2) rerunfilecheck / outlines rerun trigger detected for TOC & bookmark stability
    assert reference_warnings("Package rerunfilecheck Warning: File `main.out' has changed.")
    assert reference_warnings("LaTeX Warning: Rerun to get outlines right.")

    # 3) Main-body-first hard locks in display planner (P1 roadmap/mechanism locked, appendix capped at 2)
    enriched = _enrich_planned_figures(
        [
            {"fig_id": "fig_roadmap", "kind": "first_figure", "track": "html_katex", "placement": "appendix", "title": "路线图"},
            {"fig_id": "fig_mech_1", "kind": "mechanism", "track": "mechanism", "placement": "appendix", "title": "物理机理"},
            {"fig_id": "fig_app_1", "kind": "experiment", "placement": "appendix", "title": "附1"},
            {"fig_id": "fig_app_2", "kind": "experiment", "placement": "appendix", "title": "附2"},
            {"fig_id": "fig_app_3", "kind": "experiment", "placement": "appendix", "title": "附3"},
        ],
        full_w=160.0,
    )
    by_id = {f["fig_id"]: f for f in enriched}
    assert by_id["fig_roadmap"]["placement"] == "main" and by_id["fig_roadmap"]["priority"] == "P1"
    assert by_id["fig_mech_1"]["placement"] == "main" and by_id["fig_mech_1"]["priority"] == "P1"
    assert by_id["fig_app_1"]["placement"] == "appendix"
    assert by_id["fig_app_2"]["placement"] == "appendix"
    assert by_id["fig_app_3"]["placement"] == "main"

    # 4) Post-compile appendix figure placement gate
    work = tmp_path / "gate_work"
    sec = work / "paper" / "sections"
    sec.mkdir(parents=True)
    (sec / "5_problem1.tex").write_text(
        r"\paperfigure{fig_q1}{结果}{q1}" "\n"
        r"\paperfigurepair{fig_a}{含 $\alpha_{1}$ 的 \textbf{左图}}{a}{fig_b}{含 $\beta_{2}$ 的右图}{b}" "\n",
        encoding="utf-8",
    )
    (sec / "A1_appendix.tex").write_text(
        r"\appfigure{fig_demo}{Demo}{demo}" "\n"
        r"\appfigure{fig_mechanism_flow}{机理}{mech}" "\n"
        r"\appfigure{fig_extra_1}{补充}{ex1}" "\n",
        encoding="utf-8",
    )
    res_headroom = inspect_appendix_figure_placement(work, counted_pages=24, page_limit=30)
    assert res_headroom["main_figure_count"] == 3
    assert res_headroom["appendix_figure_count"] == 2  # fig_demo excluded
    joined = "\n".join(res_headroom["warnings"])
    assert "FIG-PLACE-01" in joined and "FIG-PLACE-02" in joined

    # Near page limit with 1 non-P1 figure -> clean
    (sec / "A1_appendix.tex").write_text(r"\appfigure{fig_extra_1}{补充}{ex1}", encoding="utf-8")
    res_tight = inspect_appendix_figure_placement(work, counted_pages=29, page_limit=30)
    assert res_tight["warnings"] == []
