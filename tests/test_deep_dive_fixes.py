"""Regression tests for deep-dive findings on run_n logs and contestant UX."""

from __future__ import annotations

import json
from pathlib import Path

from api.services import team_number_service
from core.contracts.app_paths import AppPaths
from core.workspace.manager import UploadedFile, WorkspaceManager
from lib.delivery.core import body_pdf_name, flat_destination


def test_flat_destination_renames_stale_body_pdf_item(tmp_path: Path) -> None:
    work = tmp_path / "work"
    (work / "paper").mkdir(parents=True)
    (work / "paper/structure.json").write_text(
        json.dumps({
            "template": "mcm",
            "team_number": "7654321",
            "problem_chosen": "A",
            "submission": {"paper_name": "{team}.pdf"},
            "title": "Stair Wear",
        }),
        encoding="utf-8",
    )
    assert body_pdf_name(work) == "7654321.pdf"
    dest = flat_destination(work, "paper/main.pdf", "0000000.pdf", include_ai_dir=False)
    assert dest == "论文/7654321.pdf"


def test_copy_entry_excludes_latex_build_artifacts(tmp_path: Path) -> None:
    from lib.delivery.core import _copy_entry
    src = tmp_path / "paper"
    src.mkdir()
    (src / "main.tex").write_text("tex", encoding="utf-8")
    for junk in ("main.aux", "main.log", "main.out", "main.toc", "main.synctex.gz", ".main.pdf.sync-backup"):
        (src / junk).write_text("build", encoding="utf-8")
    dst = tmp_path / "out" / "其他" / "正文"
    _copy_entry(src, dst)
    names = sorted(p.name for p in dst.iterdir())
    assert names == ["main.tex"]


def test_team_number_service_syncs_existing_paper_and_project_meta(tmp_path: Path, monkeypatch) -> None:
    mgr = WorkspaceManager(AppPaths(root=tmp_path))
    meta = mgr.create_workspace(
        name="Existing MCM",
        contest="mcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem A")],
        team_number="",
    )
    ws = mgr.workspace_paths(meta.project_id)
    ws.paper_dir.mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "main.tex").write_text(
        r"\newcommand{\TeamNumber}{0000000}" + "\n" + r"\newcommand{\ContestYear}{2025}" + "\n",
        encoding="utf-8",
    )
    (ws.paper_dir / "structure.json").write_text(
        json.dumps({
            "template": "mcm",
            "team_number": "0000000",
            "problem_chosen": "A",
            "submission": {"paper_name": "{team}.pdf"},
            "title": "Stair Wear",
        }),
        encoding="utf-8",
    )
    # Minimal main.tex without structure assembly dependencies: patch assemble for unit isolation.
    def _fake_assemble(root, template=None, out_dir=None):
        target = Path(out_dir) / "main.tex"
        text = target.read_text(encoding="utf-8").replace("0000000", "6543210")
        target.write_text(text, encoding="utf-8")
        st_path = Path(out_dir) / "structure.json"
        st = json.loads(st_path.read_text(encoding="utf-8"))
        st["team_number"] = "6543210"
        st_path.write_text(json.dumps(st), encoding="utf-8")
        return st

    monkeypatch.setattr("lib.paper_structure.assemble", _fake_assemble)
    monkeypatch.setattr("lib.paper_structure.core.resolve_template", lambda root, template=None, profile_path=None: "mcm")
    monkeypatch.setattr(team_number_service, "_run_xelatex", lambda paper_dir: (True, ""))
    monkeypatch.setattr(team_number_service, "_republish_deliverables", lambda ws_arg: [])

    res = team_number_service.sync_team_number_to_paper(ws, mgr, meta.project_id, "6543210")
    assert res["paper_synced"] is True
    assert res["pdf_name"] == "6543210.pdf"
    assert mgr.get_workspace(meta.project_id).team_number == "6543210"
    assert r"\TeamNumber}{6543210}" in (ws.paper_dir / "main.tex").read_text(encoding="utf-8")
