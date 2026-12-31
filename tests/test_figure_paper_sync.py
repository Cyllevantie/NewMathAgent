"""Regression tests for syncing figure versions into the compiled paper and workspace upload rules."""

from __future__ import annotations

import os
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.services.figure_paper_sync import match_paper_includes, sync_figure_to_paper
from core.contracts.app_paths import AppPaths
from core.workspace.manager import UploadedFile, WorkspaceManager
from core.workspace.paths import WorkspacePaths
from lib.utils.upload_guard import UploadRejected


def _make_pdf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        doc.new_page(width=453.5, height=220).insert_text((36, 60), text, fontsize=11)
        doc.save(path)


def _workspace(tmp_path: Path) -> WorkspacePaths:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    ws.paper_dir.mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "figures").mkdir(parents=True, exist_ok=True)
    return ws


def test_match_paper_includes_resolves_renamed_local_copy_and_ignores_macros(tmp_path: Path) -> None:
    ws = _workspace(tmp_path)
    (ws.paper_dir / "base").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "base" / "macros.tex").write_text(
        r"\newcommand{\paperfigure}[4][\textwidth]{\includegraphics{figures/#2.pdf}}",
        encoding="utf-8",
    )
    (ws.paper_dir / "sections").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "sections" / "intro.tex").write_text(
        "\n".join(
            [
                r"\paperfigure[0.8\textwidth]{fig_roadmap_workflow}{Caption}{roadmap}",
                r"% \paperfigure{fig_other}{commented out}{other}",
                r"\includegraphics[width=0.5\textwidth]{figures/fig_house_style.pdf}",
            ]
        ),
        encoding="utf-8",
    )
    assert match_paper_includes(ws, "fig_roadmap") == ["fig_roadmap_workflow"]
    assert match_paper_includes(ws, "fig_house_style") == ["fig_house_style.pdf"]
    assert match_paper_includes(ws, "fig_missing") == []


def test_sync_copies_selected_version_into_renamed_include_and_skips_when_unchanged(tmp_path: Path, monkeypatch) -> None:
    ws = _workspace(tmp_path)
    _make_pdf(ws.figures_dir / "fig_roadmap.pdf", "selected artist_2 version")
    _make_pdf(ws.figures_dir / "fig_roadmap.png", "png placeholder")
    _make_pdf(ws.paper_dir / "figures" / "fig_roadmap_workflow.pdf", "old artist_3 version")
    (ws.paper_dir / "sections").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "sections" / "intro.tex").write_text(
        r"\paperfigure{fig_roadmap_workflow}{Caption}{roadmap}", encoding="utf-8"
    )

    calls: list[int] = []

    def fake_compile(paper_dir: Path):
        calls.append(1)
        with pymupdf.open() as doc:
            doc.new_page()
            doc.save(paper_dir / "main.pdf")
        return True, ""

    monkeypatch.setattr("api.services.figure_paper_sync._run_xelatex", fake_compile)
    monkeypatch.setattr("api.services.figure_paper_sync._republish_deliverables", lambda _ws: [])

    result = sync_figure_to_paper(ws, "fig_roadmap")
    assert result["paper_synced"] is True
    assert "fig_roadmap_workflow.pdf" in result["changed"]
    assert (ws.paper_dir / "figures" / "fig_roadmap_workflow.pdf").read_bytes() == (
        ws.figures_dir / "fig_roadmap.pdf"
    ).read_bytes()
    assert len(calls) == 1

    # Second sync with no new bytes must not recompile the paper.
    again = sync_figure_to_paper(ws, "fig_roadmap")
    assert again["paper_synced"] is True and again["changed"] == []
    assert len(calls) == 1

    section = ws.paper_dir / "sections" / "intro.tex"
    compiled = (ws.paper_dir / "main.pdf").stat().st_mtime_ns
    os.utime(section, ns=(compiled + 1_000_000_000, compiled + 1_000_000_000))
    updated = sync_figure_to_paper(ws, "fig_roadmap")
    assert updated["paper_synced"] is True and updated["changed"] == []
    assert len(calls) == 2


def test_sync_rebuilds_local_corrected_variant_with_generator(tmp_path: Path, monkeypatch) -> None:
    ws = _workspace(tmp_path)
    _make_pdf(ws.figures_dir / "fig_mechanism_signal.pdf", "upstream alpha labels")
    target = ws.paper_dir / "figures" / "fig_mechanism_signal_mu.pdf"
    _make_pdf(target, "old local copy")
    generator = ws.paper_dir / "figures" / "gen_fig_mechanism_signal_mu.py"
    generator.write_text(
        "\n".join(
            [
                "from pathlib import Path",
                "import pymupdf",
                "here = Path(__file__).resolve().parent",
                "up = here.parent.parent / 'figures' / 'fig_mechanism_signal.pdf'",
                "with pymupdf.open(up) as src:",
                "    doc = pymupdf.open()",
                "    page = doc.new_page()",
                "    page.insert_text((36, 60), src[0].get_text().strip() + ' rebuilt-with-mu', fontsize=11)",
                "    doc.save(here / 'fig_mechanism_signal_mu.pdf')",
                "    doc.close()",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (ws.paper_dir / "main.tex").write_text(r"\documentclass{article}", encoding="utf-8")
    (ws.paper_dir / "sections").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "sections" / "model.tex").write_text(
        r"\paperfigure{fig_mechanism_signal_mu}{Caption}{mechanism}", encoding="utf-8"
    )

    def fake_compile(paper_dir: Path):
        with pymupdf.open() as doc:
            doc.new_page()
            doc.save(paper_dir / "main.pdf")
        return True, ""

    monkeypatch.setattr("api.services.figure_paper_sync._run_xelatex", fake_compile)
    monkeypatch.setattr("api.services.figure_paper_sync._republish_deliverables", lambda _ws: [])

    result = sync_figure_to_paper(ws, "fig_mechanism_signal")
    assert result["paper_synced"] is True
    with pymupdf.open(target) as doc:
        assert "rebuilt-with-mu" in doc[0].get_text()


def test_sync_restores_previous_pdf_when_compile_fails(tmp_path: Path, monkeypatch) -> None:
    ws = _workspace(tmp_path)
    _make_pdf(ws.figures_dir / "fig_q1.pdf", "new selected version")
    _make_pdf(ws.paper_dir / "figures" / "fig_q1.pdf", "old version")
    (ws.paper_dir / "main.tex").write_text(r"\documentclass{article}", encoding="utf-8")
    _make_pdf(ws.paper_dir / "main.pdf", "previous compiled pdf")
    previous = (ws.paper_dir / "main.pdf").read_bytes()
    (ws.paper_dir / "sections").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "sections" / "model.tex").write_text(
        r"\paperfigure{fig_q1}{Caption}{q1}", encoding="utf-8"
    )
    monkeypatch.setattr(
        "api.services.figure_paper_sync._run_xelatex", lambda _paper: (False, "XeLaTeX 重编译失败：boom")
    )
    result = sync_figure_to_paper(ws, "fig_q1")
    assert result["paper_synced"] is False
    assert (ws.paper_dir / "main.pdf").read_bytes() == previous
    assert not (ws.paper_dir / ".main.pdf.sync-backup").exists()


def test_workspace_creation_requires_uploaded_problem_files(tmp_path: Path) -> None:
    paths = AppPaths(root=tmp_path / "app")
    client = TestClient(create_app(paths))
    r_json = client.post("/api/workspaces", json={"name": "No Upload JSON", "contest": "mcm"})
    assert r_json.status_code == 400
    assert "必须上传题目附件" in r_json.json()["detail"]["message"]
    # Multipart form with no `files` entries must also be rejected.
    r_form = client.post(
        "/api/workspaces",
        data={"name": "No Upload Form", "contest": "mcm"},
        files=[("unrelated", ("x.txt", b"x", "text/plain"))],
    )
    # Multipart with a non-file field still counts as an upload attempt only when named `files`.
    assert r_form.status_code == 400
    assert "必须上传题目附件" in r_form.json()["detail"]["message"]
    assert client.get("/api/workspaces").json()["items"] == []

    mgr = WorkspaceManager(paths)
    with pytest.raises(UploadRejected):
        mgr.create_workspace(name="No Upload Direct", contest="mcm")
    meta = mgr.create_workspace(
        name="With Upload",
        contest="mcm",
        uploaded_files=[UploadedFile(relative_path="problem.pdf", content=b"%PDF-1.4 sample")],
    )
    assert meta.raw_data_manifest and meta.raw_data_manifest[0].relative_path == "problem.pdf"
