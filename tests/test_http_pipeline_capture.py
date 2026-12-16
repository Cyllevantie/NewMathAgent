"""Exercise the actual workspace HTTP lifecycle with local, deterministic model turns."""
from __future__ import annotations

import io
from pathlib import Path
import shutil
import time
import zipfile

from fastapi.testclient import TestClient
import pytest

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.orchestrator.engine import OrchestratorEngine
from lib.delivery import PAPER_DIR, RAW_DATA_DIR
from test_dual_contest_e2e import _offline_turns
from test_run_lock_and_cancel import _app_paths


@pytest.mark.skipif(not shutil.which("xelatex"), reason="requires XeLaTeX")
def test_zip_import_to_final_paper_and_export(tmp_path: Path):
    app = create_app(_app_paths(tmp_path))
    quote = "Q1: Minimize daily dispatch cost. Q2: Measure the cost of a one-unit increase."
    data = b"demand,price\n12,10\n"
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("problem.txt", quote)
        z.writestr("orders.csv", data)
    tracks = []

    class OfflineEngine(OrchestratorEngine):
        def __init__(self, ws, *args, **kwargs):
            meta = app.state.workspace_manager.get_workspace(kwargs["project_id"])
            kwargs["turn_executor"] = _offline_turns(ws, meta, "cumcm", quote, tracks)
            kwargs["app_paths"] = AppPaths.default()  # Use the installed skills and contest templates.
            super().__init__(ws, *args, **kwargs)

    app.state.workflow_service._engine_factory = lambda: OfflineEngine
    with TestClient(app) as client:
        imported = client.post(
            "/api/workspaces/import", data={"contest": "cumcm", "u1_confirm_mode": "auto"},
            files={"archive": ("Dispatch.zip", archive.getvalue(), "application/zip")},
        )
        assert imported.status_code == 200, imported.text
        base = "/api/workspaces/" + imported.json()["workspace"]["project_id"]
        before = client.get(base + "/versions").json()
        started = client.post(base + "/run", json={"start_unit": "U1", "u1_confirm_mode": "auto"})
        assert started.status_code == 200 and started.json()["accepted"], started.text
        end = time.monotonic() + 180
        while time.monotonic() < end:
            state = client.get(base + "/status").json()
            if not state["running"]:
                break
            time.sleep(0.25)
        assert not state["running"], state
        assert [state["units"][f"U{i}"]["status"] for i in range(1, 6)] == ["passed"] * 5, state
        assert len(tracks) == 7
        after = client.get(base + "/versions").json()
        for category in ("workflow", "logs", "documents", "figures"):
            assert before[category] != after[category], category
        assert client.get(base + "/logs").json()["by_unit"]["U5"]
        figures = client.get(base + "/figures").json()
        assert figures["count"] == 2
        for fig in figures["figures"]:
            assert client.get(fig["preview_url"]).content.startswith(b"\x89PNG")
        documents = client.get(base + "/documents").json()["documents"]
        with zipfile.ZipFile(io.BytesIO(client.get(base + "/export").content)) as result:
            assert result.testzip() is None
            assert result.read(f"{RAW_DATA_DIR}/orders.csv") == data
            pdf = next(n for n in result.namelist() if n.startswith(PAPER_DIR + "/") and n.endswith(".pdf"))
            path = "产物/" + pdf
            row = next(doc for doc in documents if doc["rel_path"] == path)
            assert "草稿" not in row["kind"]
            preview = client.get(base + "/documents/raw", params={"path": path})
            assert preview.content.startswith(b"%PDF") and preview.content == result.read(pdf)
