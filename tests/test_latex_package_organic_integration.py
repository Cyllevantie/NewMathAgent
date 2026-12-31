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
    normalize_latex_packages,
    write_latex_package_config,
)
from core.workspace.paths import WorkspacePaths
from lib.validators import prose_lint
from lib.validators.package_integration import (
    extract_empheq_bodies,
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
