"""Backend tests for the live HTML-to-PNG export endpoint added for the Figure Workbench PNG export fix."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.figures.html_export import HtmlExportResult
from core.workspace.manager import UploadedFile, WorkspaceManager


def _client(tmp_path: Path) -> tuple[TestClient, str]:
    paths = AppPaths(root=tmp_path / "app")
    app = create_app(paths)
    client = TestClient(app)
    mgr = WorkspaceManager(paths)
    meta = mgr.create_workspace(
        name="WB Export Test",
        contest="mcm",
        uploaded_files=[UploadedFile(relative_path="q.txt", content=b"problem")],
    )
    return client, meta.project_id


def test_export_png_endpoint_returns_png_bytes(tmp_path: Path) -> None:
    client, pid = _client(tmp_path)

    def fake_export(html_path: Path, out_pdf: Path, *, out_png: Path | None = None, **kwargs) -> HtmlExportResult:
        import pymupdf

        out_pdf.parent.mkdir(parents=True, exist_ok=True)
        with pymupdf.open() as doc:
            page = doc.new_page(width=200, height=100)
            page.insert_text((20, 40), "hello wb", fontsize=14)
            doc.save(str(out_pdf))
            target = out_png or out_pdf.with_suffix(".png")
            doc[0].get_pixmap(dpi=150).save(str(target))
        return HtmlExportResult(
            ok=True,
            pdf_path=str(out_pdf),
            png_path=str(out_png) if out_png else "",
            width_mm=kwargs.get("width_mm", 100.0),
            height_mm=50.0,
            min_font_pt=10.0,
        )

    with patch("core.figures.html_export.export_html_to_pdf", side_effect=fake_export):
        resp = client.post(
            f"/api/workspaces/{pid}/figures/export/png",
            json={
                "html_content": "<!doctype html><html><body><div class='fig'>hello</div></body></html>",
                "width_px": 720,
                "height_px": 360,
                "palette_id": "cur_npg",
            },
        )
    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"].startswith("image/png")
    assert resp.content[:4] == b"\x89PNG"


def test_export_png_rejects_empty_html(tmp_path: Path) -> None:
    client, pid = _client(tmp_path)
    resp = client.post(f"/api/workspaces/{pid}/figures/export/png", json={"html_content": "  "})
    assert resp.status_code == 400
