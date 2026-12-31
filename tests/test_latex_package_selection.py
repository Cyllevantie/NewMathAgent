"""Per-workspace optional LaTeX package selection: API, config files, and conditional template loading."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.runner.latex_runtime import find_xelatex, xelatex_command, xelatex_environment
from core.workspace.latex_packages import (
    LATEX_PACKAGE_OPTIONS,
    latex_package_options_payload,
    normalize_latex_packages,
)
from core.workspace.manager import UploadedFile, WorkspaceManager

_XELATEX = find_xelatex()


def _compile(paper: Path, file: str, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    assert _XELATEX is not None
    return subprocess.run(
        xelatex_command(_XELATEX, file), cwd=paper,
        env=xelatex_environment(_XELATEX, cache_root=tmp_path / "fonts"),
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )


def _upload() -> UploadedFile:
    return UploadedFile(relative_path="problem.txt", content=b"Q1: minimize cost.\n")


def test_latex_package_registry_defaults_off_and_validates_ids() -> None:
    payload = latex_package_options_payload()
    assert payload and all(item["default"] is False for item in payload)
    ids = [item["id"] for item in payload]
    assert {"microtype", "setspace", "siunitx", "tcolorbox", "natbib", "unicode-math", "multirow", "gradbars", "diagbox", "tabularray", "rotating", "cancel", "mhchem"} <= set(ids)
    for removed in ("tikz", "forest", "subcaption", "pgfplots"):
        assert removed not in ids, removed
    assert normalize_latex_packages(None) == []
    assert normalize_latex_packages("") == []
    assert normalize_latex_packages('["siunitx", "microtype", "siunitx"]') == ["microtype", "siunitx"]
    assert normalize_latex_packages("tcolorbox,siunitx") == ["siunitx", "tcolorbox"]
    with pytest.raises(ValueError, match="未知的 LaTeX 宏包"):
        normalize_latex_packages(["not-a-package"])


def test_workspace_creation_writes_selected_latex_package_config(tmp_path: Path) -> None:
    mgr = WorkspaceManager(AppPaths(root=tmp_path))
    meta = mgr.create_workspace(
        name="Package Selection",
        contest="mcm",
        uploaded_files=[_upload()],
        latex_packages=["tcolorbox", "siunitx", "microtype"],
    )
    assert meta.latex_packages == ["microtype", "siunitx", "tcolorbox"]
    ws = mgr.workspace_paths(meta.project_id)
    payload = json.loads((ws.work_dir / "config" / "latex_packages.json").read_text(encoding="utf-8"))
    assert payload["selected"] == ["microtype", "siunitx", "tcolorbox"]
    tex = (ws.work_dir / "config" / "latex_packages.tex").read_text(encoding="utf-8")
    assert r"\NMAmicrotypetrue" in tex and r"\NMAsiunitxtrue" in tex and r"\NMAtcolorboxtrue" in tex
    assert r"\NMAmicrotypefalse" not in tex
    assert r"\NMAmathtoolstrue" not in tex
    assert (ws.paper_dir / "base" / "latex_packages.tex").read_text(encoding="utf-8") == tex

    default_meta = mgr.create_workspace(
        name="Package Selection Default", contest="mcm", uploaded_files=[_upload()],
    )
    assert default_meta.latex_packages == []
    default_ws = mgr.workspace_paths(default_meta.project_id)
    default_payload = json.loads((default_ws.work_dir / "config" / "latex_packages.json").read_text(encoding="utf-8"))
    assert default_payload["selected"] == []
    assert "true" not in (default_ws.work_dir / "config" / "latex_packages.tex").read_text(encoding="utf-8")


def test_latex_packages_api_and_workspace_create_rejects_unknown(tmp_path: Path) -> None:
    client = TestClient(create_app(AppPaths(root=tmp_path)))
    r = client.get("/api/latex-packages")
    assert r.status_code == 200
    data = r.json()
    assert data["default_selected"] == []
    assert len(data["packages"]) == len(LATEX_PACKAGE_OPTIONS)
    assert all(item["default"] is False for item in data["packages"])

    created = client.post(
        "/api/workspaces",
        data={
            "name": "API Package Selection",
            "contest": "mcm",
            "u1_confirm_mode": "auto",
            "latex_packages": json.dumps(["siunitx", "microtype"]),
        },
        files=[("files", ("problem.txt", b"Q1: minimize cost.\n", "text/plain"))],
    )
    assert created.status_code == 200, created.text
    ws = created.json()["workspace"]
    assert ws["latex_packages"] == ["microtype", "siunitx"]
    assert (tmp_path / "workspaces" / ws["project_id"] / "work/config/latex_packages.tex").is_file()

    bad = client.post(
        "/api/workspaces",
        data={"name": "Bad Package", "contest": "mcm", "u1_confirm_mode": "auto", "latex_packages": '["bogus"]'},
        files=[("files", ("problem.txt", b"Q1\n", "text/plain"))],
    )
    assert bad.status_code == 400
    assert "未知的 LaTeX 宏包" in bad.json()["detail"]


@pytest.mark.skipif(not _XELATEX, reason="XeLaTeX is required")
def test_selected_packages_load_and_unselected_do_not(tmp_path: Path) -> None:
    mgr = WorkspaceManager(AppPaths(root=tmp_path))
    meta = mgr.create_workspace(
        name="Conditional Packages",
        contest="mcm",
        uploaded_files=[_upload()],
        latex_packages=["siunitx", "tcolorbox", "unicode-math", "bm", "gradbars", "cancel"],
    )
    ws = mgr.workspace_paths(meta.project_id)
    shutil.copytree(AppPaths.default().contest_template_dir("mcm") / "latex", ws.paper_dir, dirs_exist_ok=True)
    sample = r"""\documentclass[12pt,a4paper]{article}
\newcommand{\TeamNumber}{0000000}
\newcommand{\ProblemChosen}{A}
\newcommand{\ContestYear}{2026}
\newcommand{\ContestName}{MCM/ICM}
\newcommand{\PageTotal}{\pageref{LastPage}}
\newcommand{\BodyStart}{}
\input{base/preamble.tex}
\input{base/macros.tex}
\begin{document}
Selected: $\bm{x}$ and \qty{12.5}{\meter\per\second}.
\begin{keyfinding}
Selected callout works.
\end{keyfinding}
\gradbar[max=100,width=3cm,precision=1]{72.4}
$\cancel{x}+y$
\end{document}
"""
    (ws.paper_dir / "sample.tex").write_text(sample, encoding="utf-8")
    proc = _compile(ws.paper_dir, "sample.tex", tmp_path)
    assert proc.returncode == 0, proc.stdout[-1500:]
    log = (ws.paper_dir / "sample.log").read_text(encoding="utf-8", errors="replace")
    from lib.latex_packages import check_latex_package_availability

    has_gradbars = bool(check_latex_package_availability().get("gradbars"))
    assert "siunitx.sty" in log and "tcolorbox.sty" in log and "cancel.sty" in log
    if has_gradbars:
        assert "gradbars.sty" in log
    else:
        import pymupdf

        with pymupdf.open(ws.paper_dir / "sample.pdf") as doc:
            assert "72.4" in doc[0].get_text("text")
    assert "microtype.sty" not in log and "algorithm2e.sty" not in log
    assert "forest.sty" not in log

    default_meta = mgr.create_workspace(
        name="Conditional Packages Default", contest="mcm", uploaded_files=[_upload()],
    )
    default_ws = mgr.workspace_paths(default_meta.project_id)
    shutil.copytree(AppPaths.default().contest_template_dir("mcm") / "latex", default_ws.paper_dir, dirs_exist_ok=True)
    (default_ws.paper_dir / "default.tex").write_text(sample.split("Selected:")[0] + "\\end{document}\n", encoding="utf-8")
    proc_default = _compile(default_ws.paper_dir, "default.tex", tmp_path)
    assert proc_default.returncode == 0, proc_default.stdout[-1500:]
    default_log = (default_ws.paper_dir / "default.log").read_text(encoding="utf-8", errors="replace")
    for package in ("siunitx.sty", "tcolorbox.sty", "gradbars.sty", "cancel.sty", "microtype.sty", "unicode-math.sty"):
        assert package not in default_log, package


@pytest.mark.skipif(not _XELATEX, reason="XeLaTeX is required")
def test_cumcm_selected_packages_compile_and_assemble_preserves_config(tmp_path: Path) -> None:
    from lib.paper_structure import assemble

    mgr = WorkspaceManager(AppPaths(root=tmp_path))
    meta = mgr.create_workspace(
        name="CUMCM Packages",
        contest="cumcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content="问题1：求最小成本。\n".encode("utf-8"))],
        latex_packages=["microtype", "setspace", "unicode-math", "bm", "multirow", "gradbars", "diagbox", "tabularray", "rotating", "cancel", "mhchem", "siunitx", "tcolorbox", "algorithm2e", "natbib"],
    )
    ws = mgr.workspace_paths(meta.project_id)
    local_config = ws.paper_dir / "_base" / "latex_packages.tex"
    assert local_config.is_file()
    assert r"\NMAsiunitxtrue" in local_config.read_text(encoding="utf-8")
    shutil.copytree(AppPaths.default().contest_template_dir("cumcm") / "latex", ws.paper_dir, dirs_exist_ok=True)
    # simulate a template recopy losing the mirrored config, then restore via assemble
    local_config.unlink(missing_ok=True)
    ws.reports_dir.mkdir(parents=True, exist_ok=True)
    (ws.reports_dir / "INTAKE.json").write_text(
        json.dumps({"problem": {"subquestions": ["Q1", "Q2"]}}, ensure_ascii=False), encoding="utf-8",
    )
    assemble(ws.work_dir, template="cumcm")
    assert local_config.is_file()
    assert r"\NMAtcolorboxtrue" in local_config.read_text(encoding="utf-8")
    proc = _compile(ws.paper_dir, "main.tex", tmp_path)
    assert proc.returncode == 0, proc.stdout[-1500:]
    log = (ws.paper_dir / "main.log").read_text(encoding="utf-8", errors="replace")
    from lib.latex_packages import check_latex_package_availability

    has_gradbars = bool(check_latex_package_availability().get("gradbars"))
    for package in ("microtype", "setspace", "unicode-math", "multirow", "diagbox", "tabularray", "rotating", "cancel", "mhchem", "siunitx", "tcolorbox", "algorithm2e", "natbib"):
        assert package in log, package
    if has_gradbars:
        assert "gradbars" in log
        # gradbars renders inline bars via TikZ internally; forest.sty must stay absent.
        assert "tikz.sty" in log
    assert "forest.sty" not in log

@pytest.mark.skipif(not _XELATEX, reason="XeLaTeX is required")
def test_cumcm_default_does_not_load_optional_packages(tmp_path: Path) -> None:
    mgr = WorkspaceManager(AppPaths(root=tmp_path))
    meta = mgr.create_workspace(
        name="CUMCM Packages Default",
        contest="cumcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content="问题1：求最小成本。\n".encode("utf-8"))],
    )
    ws = mgr.workspace_paths(meta.project_id)
    shutil.copytree(AppPaths.default().contest_template_dir("cumcm") / "latex", ws.paper_dir, dirs_exist_ok=True)
    proc = _compile(ws.paper_dir, "main.tex", tmp_path)
    assert proc.returncode == 0, proc.stdout[-1500:]
    log = (ws.paper_dir / "main.log").read_text(encoding="utf-8", errors="replace")
    for package in ("microtype.sty", "setspace.sty", "unicode-math.sty", "multirow.sty", "gradbars.sty", "diagbox.sty", "tabularray.sty", "rotating.sty", "cancel.sty", "mhchem.sty", "siunitx.sty", "tcolorbox.sty", "algorithm2e.sty", "subcaption.sty", "pgfplots.sty"):
        assert package not in log, package
