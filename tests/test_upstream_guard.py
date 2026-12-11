"""Tests for out-of-process UpstreamGuard byte snapshot restoration."""

from __future__ import annotations

from pathlib import Path

from core.orchestrator.upstream_guard import UpstreamGuard
from core.workspace.paths import WorkspacePaths


def test_upstream_guard_restores_tampered_upstream_and_raw_data(tmp_path: Path) -> None:
    """Verify UpstreamGuard detects tampering, deletions, and extra raw files and restores exact bytes."""
    ws = WorkspacePaths(tmp_path / "ws_guard")
    ws.ensure_dirs("standalone_pdf")

    locked_model = ws.models_dir / "q1.md"
    locked_model.write_text("# Original Q1 Model\n", encoding="utf-8")
    raw_file = ws.deliverable_raw_data_dir / "data.csv"
    raw_file.write_text("id,val\n1,100\n", encoding="utf-8")

    guard = UpstreamGuard(ws)
    snap = guard.prepare_unit("U3", protected_work_paths=["reports/models/q1.md"])

    # Clean pass when untouched.
    assert guard.verify_and_restore(snap).ok is True

    # Simulate out-of-scope tampering: corrupt locked model, delete raw file, drop rogue raw file.
    locked_model.write_text("# Tampered!\n", encoding="utf-8")
    raw_file.unlink()
    rogue = ws.deliverable_raw_data_dir / "rogue.txt"
    rogue.write_text("unauthorized", encoding="utf-8")

    report = guard.verify_and_restore(snap)
    assert report.ok is False
    assert "work/reports/models/q1.md" in report.restored
    assert "产物/原始数据/data.csv" in report.restored
    assert "产物/原始数据/rogue.txt" in report.removed_extra_raw
    assert locked_model.read_text(encoding="utf-8") == "# Original Q1 Model\n"
    assert raw_file.read_text(encoding="utf-8") == "id,val\n1,100\n"
    assert not rogue.exists()
