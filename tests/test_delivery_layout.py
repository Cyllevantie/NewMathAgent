"""Tests for flat `产物/` delivery layout and conditional `AI使用说明/` generation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import pymupdf

from core.contracts.schemas import ContestProfile, ProjectMeta
from core.workspace.paths import WorkspacePaths
from lib.delivery import (
    AI_STATEMENT_DIR,
    OTHER_DIR,
    PAPER_DIR,
    RAW_DATA_DIR,
    SUPPORT_DIR,
    CandidateRejected,
    check,
    package,
    report,
    require_compliant,
)


def _setup_sample_workspace(tmp_path: Path, name: str, contest_profile: ContestProfile) -> WorkspacePaths:
    ws = WorkspacePaths(tmp_path / name)
    ws.ensure_dirs(ai_statement_mode=contest_profile.ai_statement_mode)

    meta = ProjectMeta(
        project_id=name,
        name=f"Demo {name}",
        contest=contest_profile.contest_id,
        contest_profile=contest_profile,
    )
    ws.project_json.write_text(meta.model_dump_json(indent=2), encoding="utf-8")

    # Immutable raw data placed at workspace creation.
    raw_file = ws.deliverable_raw_data_dir / "attachment1.csv"
    raw_file.write_text("x,y\n1,2\n", encoding="utf-8")

    # Production files inside work/.
    def write_pdf(path, title):
        path.parent.mkdir(parents=True, exist_ok=True)
        with pymupdf.open() as doc:
            doc.new_page().insert_text((60, 100), title)
            doc.save(path)
    write_pdf(ws.paper_dir / "main.pdf", "demo paper")
    (ws.paper_dir / "main.tex").write_text("\\documentclass{article}\n", encoding="utf-8")
    (ws.code_dir / "solve_q1.py").write_text("print('ok')\n", encoding="utf-8")
    (ws.results_dir / "result1.xlsx").write_bytes(b"PK\x03\x04demo")
    (ws.paper_dir / "structure.json").write_text(
        json.dumps(
            {
                "title": "Demo Modeling Paper",
                "template": "en/mcm-latex" if contest_profile.contest_id == "mcm" else "zh/cumcm-latex",
                "submission": {"single_pdf": contest_profile.contest_id == "mcm"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    items = [
        {"path": "Demo Modeling Paper.pdf", "desc": "Paper", "source": "paper/main.pdf"},
        {"path": "solve_q1.py", "desc": "Solver", "source": "code/solve_q1.py"},
        {"path": "result1.xlsx", "desc": "Results", "source": "results/result1.xlsx"},
    ]
    if contest_profile.ai_statement_mode in ("standalone_pdf", "both"):
        ai_dir = ws.paper_dir / "ai_tools"
        ai_dir.mkdir(parents=True, exist_ok=True)
        write_pdf(ai_dir / "AI工具使用详情.pdf", "ai statement")
        write_pdf(ws.work_dir / "paper_appendix/main.pdf", "Appendix A")
        items.append({"path": "附录A.pdf", "source": "paper_appendix/main.pdf"})
        items.append(
            {
                "path": "AI工具使用详情.pdf",
                "desc": "AI usage statement",
                "source": "paper/ai_tools/AI工具使用详情.pdf",
            }
        )

    (ws.reports_dir / "SUBMISSION_MANIFEST.json").write_text(
        json.dumps({"schema_version": 1, "items": items}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return ws


def test_mcm_in_paper_omits_standalone_ai_dir(tmp_path: Path) -> None:
    profile = ContestProfile(
        contest_id="mcm",
        name="MCM/ICM",
        lang="en",
        page_width_mm=159.3,
        page_limit=25,
        ai_statement_mode="in_paper",
        code_comment_lang="en",
    )
    ws = _setup_sample_workspace(tmp_path, "mcm_case", profile)
    out = package(
        ws.work_dir,
        workspace_root=ws.root,
        validate_candidate=lambda cand: require_compliant(ws.work_dir, cand, workspace_root=ws.root),
    )

    assert out == ws.deliverables_dir
    assert (out / PAPER_DIR / "Demo Modeling Paper.pdf").is_file()
    assert (out / RAW_DATA_DIR / "attachment1.csv").read_text(encoding="utf-8") == "x,y\n1,2\n"
    assert (out / SUPPORT_DIR / "solve_q1.py").is_file()
    assert (out / OTHER_DIR / "正文" / "main.tex").is_file()
    assert not (out / AI_STATEMENT_DIR).exists()

    rep = report(ws.work_dir, out, workspace_root=ws.root)
    assert rep["status"] == "PASS"
    assert rep["ai_statement_mode"] == "in_paper"

    # A stray AI statement directory must fail compliance under MCM.
    (out / AI_STATEMENT_DIR).mkdir()
    issues = check(ws.work_dir, out, workspace_root=ws.root)
    assert any(AI_STATEMENT_DIR in issue for issue in issues)
    with pytest.raises(CandidateRejected):
        require_compliant(ws.work_dir, out, workspace_root=ws.root)


def test_cumcm_standalone_pdf_creates_ai_dir(tmp_path: Path) -> None:
    profile = ContestProfile(
        contest_id="cumcm",
        name="CUMCM",
        lang="zh",
        page_width_mm=160.0,
        page_limit=25,
        ai_statement_mode="standalone_pdf",
        code_comment_lang="zh",
    )
    ws = _setup_sample_workspace(tmp_path, "cumcm_case", profile)
    out = package(
        ws.work_dir,
        workspace_root=ws.root,
        validate_candidate=lambda cand: require_compliant(ws.work_dir, cand, workspace_root=ws.root),
    )

    assert (out / PAPER_DIR / "Demo Modeling Paper.pdf").is_file()
    assert (out / AI_STATEMENT_DIR / "AI工具使用详情.pdf").is_file()
    assert (out / RAW_DATA_DIR / "attachment1.csv").is_file()
    assert (out / SUPPORT_DIR / "solve_q1.py").is_file()
    assert not (out / OTHER_DIR / "辅助脚本" / "solve_q1.py").exists()

    rep = report(ws.work_dir, out, workspace_root=ws.root)
    assert rep["status"] == "PASS"
    assert rep["ai_statement_mode"] == "standalone_pdf"
