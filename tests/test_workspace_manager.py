"""Unit tests for WorkspaceManager creation, upload guards, zip import, and SHA256 lock."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from core.contracts.app_paths import AppPaths
from core.workspace.manager import UploadedFile, WorkspaceManager
from lib.utils.upload_guard import UploadRejected


def _manager(tmp_path: Path) -> WorkspaceManager:
    return WorkspaceManager(AppPaths(root=tmp_path))


def test_create_workspace_locks_raw_data_and_respects_ai_statement_mode(tmp_path: Path) -> None:
    mgr = _manager(tmp_path)
    meta = mgr.create_workspace(
        name="2026 CUMCM Problem A",
        contest="cumcm",
        u1_confirm_mode="auto",
        uploaded_files=[
            UploadedFile(relative_path="problem.md", content=b"# Problem A\n"),
            UploadedFile(relative_path="data/table1.csv", content=b"a,b\n1,2\n"),
            UploadedFile(relative_path="Thumbs.db", content=b"junk"),
        ],
    )
    ws = mgr.workspace_paths(meta.project_id)

    assert meta.contest == "cumcm"
    assert meta.u1_confirm_mode == "auto"
    assert len(meta.raw_data_manifest) == 2
    assert ws.project_json.is_file()
    assert ws.dep_graph_json.is_file()
    assert ws.session_registry_json.is_file()
    assert ws.decisions_json.is_file()
    assert ws.pin_anchors_json.is_file()
    assert ws.deliverable_ai_statement_dir.is_dir()
    assert (ws.deliverable_raw_data_dir / "data" / "table1.csv").is_file()
    assert not (ws.deliverable_raw_data_dir / "Thumbs.db").exists()

    # SHA256 integrity passes initially, then catches tampering and extra files.
    check_ok = mgr.verify_raw_data_integrity(meta.project_id)
    assert check_ok.ok

    (ws.deliverable_raw_data_dir / "problem.md").write_bytes(b"tampered")
    check_bad = mgr.verify_raw_data_integrity(meta.project_id)
    assert not check_bad.ok
    assert check_bad.tampered == ["problem.md"]

    # MCM workspace must NOT create standalone AI使用说明/ directory.
    mcm_meta = mgr.create_workspace(name="MCM Case", contest="mcm", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")])
    mcm_ws = mgr.workspace_paths(mcm_meta.project_id)
    assert not mcm_ws.deliverable_ai_statement_dir.exists()


def test_upload_guard_blocks_traversal_and_unc_paths(tmp_path: Path) -> None:
    mgr = _manager(tmp_path)
    with pytest.raises(UploadRejected):
        mgr.create_workspace(
            name="Bad Traversal",
            contest="cumcm",
            uploaded_files=[UploadedFile(relative_path="../evil.txt", content=b"x")],
        )
    with pytest.raises(UploadRejected):
        mgr.create_workspace(
            name="Bad UNC",
            contest="cumcm",
            uploaded_files=[UploadedFile(relative_path=r"\\host\share\a.txt", content=b"x")],
        )
    with pytest.raises(UploadRejected):
        mgr.create_workspace(
            name="Bad Case Collision",
            contest="cumcm",
            uploaded_files=[
                UploadedFile(relative_path="Data.csv", content=b"1"),
                UploadedFile(relative_path="data.csv", content=b"2"),
            ],
        )


def test_list_search_delete_and_zip_import(tmp_path: Path) -> None:
    mgr = _manager(tmp_path)
    m1 = mgr.create_workspace(name="Thermal Optimization", contest="cumcm", category="competition", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")])
    m2 = mgr.create_workspace(name="Paper Draft", contest="mcm", category="academic", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")])

    all_ws = mgr.list_workspaces()
    assert {m.project_id for m in all_ws} == {m1.project_id, m2.project_id}
    assert [m.project_id for m in mgr.list_workspaces(q="thermal")] == [m1.project_id]
    assert [m.project_id for m in mgr.list_workspaces(category="academic")] == [m2.project_id]

    # Valid zip import
    good_zip = tmp_path / "good.zip"
    with zipfile.ZipFile(good_zip, "w") as zf:
        zf.writestr("attachments/data.csv", "k,v\n1,9\n")
    imported = mgr.import_workspace_zip(good_zip, name="Imported Case", contest="apmcm")
    assert mgr.verify_raw_data_integrity(imported.project_id).ok

    # Zip-slip archive must be rejected cleanly
    bad_zip = tmp_path / "evil.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../../outside.txt", "boom")
    with pytest.raises(UploadRejected):
        mgr.import_workspace_zip(bad_zip, name="Evil Zip", contest="mcm")

    mgr.delete_workspace(m1.project_id)
    with pytest.raises(FileNotFoundError):
        mgr.get_workspace(m1.project_id)
