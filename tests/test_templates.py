"""Tests for M3.3 self-contained contest packages (cumcm, mcm, apmcm), paper_structure, and XeLaTeX."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from core.contracts.app_paths import AppPaths
from core.workspace.manager import WorkspaceManager
from lib.paper_structure import assemble


def test_all_three_contest_packages_profiles_and_writing_guides() -> None:
    """Verify cumcm, mcm, and apmcm packages load valid ContestProfiles and <=6 KB writing guides."""
    paths = AppPaths.default()
    mgr = WorkspaceManager(paths)

    expected = {
        "cumcm": ("zh", 160.0, "standalone_pdf", "zh"),
        "mcm": ("en", 159.3, "in_paper", "en"),
        "apmcm": ("en", 146.3, "standalone_pdf", "en"),
    }
    for cid, (lang, width_mm, ai_mode, comment_lang) in expected.items():
        pkg = paths.contest_template_dir(cid)
        assert (pkg / "profile.json").is_file()
        assert (pkg / "writing_guide.md").is_file()
        assert (pkg / "roles.json").is_file()
        assert (pkg / "structure.default.json").is_file()
        assert (pkg / "latex" / "main.tex").is_file()

        guide_bytes = (pkg / "writing_guide.md").stat().st_size
        assert 200 <= guide_bytes <= 6 * 1024

        prof = mgr.resolve_contest_profile(cid)
        assert prof.lang == lang
        assert prof.page_width_mm == width_mm
        assert prof.ai_statement_mode == ai_mode
        assert prof.code_comment_lang == comment_lang


@pytest.mark.parametrize("contest_id", ["cumcm", "mcm", "apmcm"])
def test_paper_structure_assembles_all_contest_packages(contest_id: str, tmp_path: Path) -> None:
    """Verify lib.paper_structure builds paper-structure.tex and structure.json for each contest."""
    work_dir = tmp_path / "work"
    (work_dir / "reports").mkdir(parents=True)
    (work_dir / "reports" / "INTAKE.json").write_text(
        json.dumps({"problem": {"subquestions": ["Q1", "Q2", "Q3"], "file": "Problem B"}}),
        encoding="utf-8",
    )

    out_dir = work_dir / "paper"
    out_dir.mkdir(parents=True)
    plan = assemble(work_dir, template=contest_id, out_dir=out_dir)

    assert plan["template"] == contest_id
    assert plan["problem_count"] == 3
    tex_path = out_dir / "paper-structure.tex"
    json_path = out_dir / "structure.json"
    assert tex_path.is_file()
    assert json_path.is_file()
    tex = tex_path.read_text(encoding="utf-8")
    assert "\\input{" in tex


@pytest.mark.parametrize("contest_id", ["cumcm", "mcm"])
def test_xelatex_compiles_starter_contest_templates(contest_id: str, tmp_path: Path) -> None:
    """Verify real XeLaTeX compiles both CUMCM (zh) and MCM (en) starter packages into PDF."""
    xelatex = shutil.which("xelatex")
    if not xelatex:
        pytest.skip("xelatex not installed on PATH")

    paths = AppPaths.default()
    src_latex = paths.contest_template_dir(contest_id) / "latex"
    paper_dir = tmp_path / f"paper_{contest_id}"
    shutil.copytree(src_latex, paper_dir)

    proc = subprocess.run(
        [xelatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
        cwd=str(paper_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
    )
    assert proc.returncode == 0, f"xelatex failed for {contest_id}:\n{proc.stdout[-1200:]}\n{proc.stderr[-600:]}"
    pdf = paper_dir / "main.pdf"
    assert pdf.is_file() and pdf.stat().st_size > 2_000
