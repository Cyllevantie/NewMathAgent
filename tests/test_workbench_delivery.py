import zipfile
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest

from core.contracts.app_paths import AppPaths
from core.figures import workbench_service
from core.workspace.manager import UploadedFile, WorkspaceManager

BASE_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 600"><rect width="20" height="20"/></svg>'
ARTWORK = BASE_SVG.replace(
    "</svg>",
    '<svg id="nma-workbench-annotations"><text x="12" y="40">验收批注</text></svg></svg>',
)


def test_data_workbench_installs_the_composite_and_restores_editable_annotations(tmp_path, monkeypatch):
    manager = WorkspaceManager(AppPaths(root=tmp_path))
    meta = manager.create_workspace("Workbench test", uploaded_files=[
        UploadedFile(relative_path="problem.txt", content=b"Test fixture"),
    ])
    ws = manager.workspace_paths(meta.project_id)
    annotations = [{"id": "badge", "kind": "badge", "x": 12, "y": 40, "text": "验收批注"}]
    calls = []
    with pymupdf.open() as document:
        document.new_page(width=454, height=284)
        pdf_bytes = document.tobytes()

    def render(svg, pdf, png, **options):
        calls.append((svg, options["annotations"]))
        pdf.write_bytes(pdf_bytes)
        png.write_bytes(b"new png")
        return SimpleNamespace(ok=True, width_mm=160)

    monkeypatch.setattr(workbench_service, "export_svg_to_pdf_and_png", render)
    monkeypatch.setattr(workbench_service, "inspect_figure", lambda *args, **kwargs: None)
    monkeypatch.setattr(workbench_service, "record_workbench_history_version", lambda *args, **kwargs: None)

    submit = dict(
        fig_id="fig_test", mode="data", title="验收图表",
        svg_content=BASE_SVG, rendered_svg=ARTWORK, annotations=annotations,
        custom_colors=["#123456", "#654321"], custom_cmap_stops=["#221122", "#E4F3AE"],
    )
    result = workbench_service.save_workbench_figure(ws, meta.project_id, **submit)
    assert calls == [(ARTWORK, None)]
    assert result["files"] == {"pdf": True, "png": True, "svg": True}
    assert (ws.figures_dir / "fig_test.svg").read_text(encoding="utf-8") == ARTWORK
    loaded = workbench_service.load_workbench_figure(ws, meta.project_id, "fig_test")
    assert loaded["annotations"] == annotations
    assert "验收批注" not in loaded["svg_content"]
    assert loaded["custom_colors"] == submit["custom_colors"]

    def fail(svg, pdf, png, **options):
        pdf.write_bytes(b"incomplete replacement")
        return SimpleNamespace(ok=False)

    monkeypatch.setattr(workbench_service, "export_svg_to_pdf_and_png", fail)
    with pytest.raises(ValueError, match="原图已保留"):
        workbench_service.save_workbench_figure(ws, meta.project_id, **submit)
    assert (ws.figures_dir / "fig_test.svg").read_text(encoding="utf-8") == ARTWORK
    assert (ws.figures_dir / "fig_test.pdf").read_bytes() == pdf_bytes


def test_zip_workspace_keeps_team_number_and_output_directory(tmp_path):
    manager = WorkspaceManager(AppPaths(root=tmp_path / "app"))
    archive = tmp_path / "problem.zip"
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr("problem.txt", "Fixture statement")
    destination = tmp_path / "output"
    destination.mkdir()
    meta = manager.import_workspace_zip(
        archive, "ZIP Team", contest="mcm", team_number="1234567", output_dir=str(destination),
    )
    from_disk = manager.get_workspace(meta.project_id)
    assert from_disk.team_number == "1234567"
    assert Path(from_disk.output_dir) == destination
