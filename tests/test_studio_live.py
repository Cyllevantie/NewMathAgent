"""Regressions for versioned Studio panels, archive members and PDF worker delivery."""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import zipfile

from fastapi.testclient import TestClient
import pytest

from api.app import create_app
from core.context.run_log import RunLogStore
from core.contracts.app_paths import AppPaths
from core.orchestrator.ledger import UnitLedger
from runtime.launch import _web_build_needed
from test_studio_api import _make_app

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")


@pytest.fixture
def studio(tmp_path):
    app, _ = _make_app(tmp_path)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Live", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        yield client, "/api/workspaces/" + pid, app.state.workspace_manager.workspace_paths(pid)


def test_versions_track_independent_panels_including_overwrite_and_delete(studio):
    client, base, ws = studio

    def get(endpoint):
        r = client.get(base + "/" + endpoint)
        assert r.status_code == 200, r.text
        return r.json()

    before = get("versions")
    assert get("versions") == before
    report = ws.reports_dir / "04_figure.md"
    report.write_text("# 图表\n\n版本一", encoding="utf8")
    image = ws.figures_dir / "成本 & 效益.png"
    image.write_bytes(PNG)
    snap = get("versions")
    assert {k for k in snap if snap[k] != before[k]} == {"documents", "figures"}
    first = get("documents")["documents"]
    first_url = get("figures")["figures"][0]["preview_url"]
    assert client.get(first_url).content == PNG
    report.write_text("# 图表\n\n版本二", encoding="utf8")
    # A same-size overwrite must be distinguishable even on a coarse test clock.
    for path in (report, image):
        t = path.stat().st_mtime_ns + 2_000_000_000
        os.utime(path, ns=(t, t))
    newer = get("versions")
    assert all(newer[k] != snap[k] for k in ("documents", "figures"))
    assert get("documents")["documents"] != first
    assert get("figures")["figures"][0]["preview_url"] != first_url
    UnitLedger(ws).update("U4", status="running")
    logs = RunLogStore(ws.run_log_jsonl)
    for _ in range(2):
        logs.append(unit="U4", message="调用 mcp__nma_u4__mcp_check_figure")
    live = get("versions")
    assert {k for k in live if live[k] != newer[k]} == {"workflow", "logs"}
    assert get("status")["units"]["U4"]["status"] == "running"
    lobby = client.get("/api/workspaces").json()["items"][0]
    assert lobby["unit_states"]["U4"]["status"] == "running"
    assert lobby["stage_durations"]["U4"] >= 0
    assert "raw_data_integrity" not in client.get(base, params={"summary_only": True}).json()
    assert client.get(base).json()["raw_data_integrity"]["ok"]
    entries = get("logs")["by_unit"]["U4"]
    assert [row["seq"] for row in entries] == [1, 2]
    assert {row["text"] for row in entries} == {"调用 mcp_nma_U4_check_figure"}
    image.unlink()
    report.unlink()
    assert get("figures")["count"] == 0
    assert all(doc["name"] != report.name for doc in get("documents")["documents"])
    assert get("versions")["documents"] == before["documents"]


def test_stage_log_snapshot_preserves_early_skills_and_tagged_delta(studio):
    client, base, ws = studio
    logs = RunLogStore(ws.run_log_jsonl)
    first = logs.append(unit="U2", tag="skill_loaded", message="载入 u2_model/SKILL.md")
    with ws.run_log_jsonl.open("a", encoding="utf8") as f:
        for n in range(2, 1669):
            f.write(json.dumps(dict(seq=n, timestamp=first["timestamp"], unit="U2", level="info",
                                    tag="tool:Read", message="read")) + "\n")
    response = client.get(base + "/logs").json()
    rows = response["by_unit"]["U2"]
    assert len(rows) == 1000 and rows[0]["seq"] == 1 and rows[0]["milestone"]
    assert rows[0]["tag"] == "skill_loaded" and rows[-1]["seq"] == response["next_seq"] == 1668
    logs.append(unit="U2", tag="judge_verdict", message="未通过", level="warn")
    delta = client.get(base + "/logs", params={"after_seq": 1668}).json()
    assert [(row["seq"], row["tag"], row["level"]) for row in delta["by_unit"]["U2"]] == [
        (1669, "judge_verdict", "warn")]


def test_archive_directory_paths_encoding_and_download(studio):
    client, base, ws = studio
    archive = ws.deliverable_paper_dir / "中文 & #1.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(r"数据 A\测试 & 图#3+%.PNG", PNG)
        z.writestr("aa.png", PNG)
        z.writestr("数据 A/说明.md", "# 结果")
    archive.write_bytes(archive.read_bytes().replace(b"aa.png", "图.png".encode("gbk")))
    params = {"path": archive.relative_to(ws.root).as_posix()}
    url = base + "/documents/"
    roots = client.get(url + "archive", params=params).json()["entries"]
    assert [e["name"] for e in roots] == ["数据 A", "图.png"]
    entries = client.get(url + "archive", params=dict(params, prefix="数据 A")).json()["entries"]
    for entry in ("图.png", "数据 A/测试 & 图#3+%.PNG"):
        if "/" in entry:
            assert entry in [e["path"] for e in entries]
        for inline in (True, False):
            r = client.get(url + "raw", params=dict(params, entry=entry, inline=inline))
            assert r.content == PNG and r.headers["content-type"] == "image/png"
            disposition = "inline" if inline else "attachment"
            assert r.headers["content-disposition"].startswith(disposition + "; filename*=utf-8''")
    assert client.get(url + "archive/text", params=dict(params, entry="数据 A/说明.md")).json()["content"] == "# 结果"
    assert client.get(url + "raw", params=dict(params, entry="不存在.png")).status_code == 404
    archive.write_bytes(archive.read_bytes().replace(PNG, b"?" + PNG[1:]))
    assert client.get(url + "raw", params=dict(params, entry="图.png")).status_code == 400


def test_mixed_probe_and_solver_files_and_unregistered_roadmap(studio):
    client, base, ws = studio
    for name in ("mirror_geometry.py", "view_chain.py", "problem_2.py"):
        (ws.code_dir / name).write_text("# simulation", encoding="utf8")
    (ws.reports_dir / "MODEL_PROBES.json").write_text(
        json.dumps({"source_scripts": ["work/code/mirror_geometry.py"]}), encoding="utf8")
    ws.unit_digest_json("U2").write_text(json.dumps({"artifact_paths": [r"code\view_chain.py"]}), encoding="utf8")
    rows = client.get(base + "/documents").json()["documents"]
    assert {r["name"]: r["unit"] for r in rows if r["source"] == "code"} == {
        "mirror_geometry.py": "U2", "view_chain.py": "U2", "problem_2.py": "U3",
    }
    (ws.figures_dir / "_src_p1.png").write_bytes(PNG)
    (ws.figures_dir / "fig_roadmap.png").write_bytes(PNG)
    row = client.get(base + "/figures").json()["figures"][0]
    assert row["registered"] is False and "路线图" in row["title"]
    assert "尚未登记" in row["caption"]
    ws.figures_registry_json.write_text(json.dumps({"figures": {"route": {
        "title": "研究设计", "caption": "路线与假设", "png_path": "figures/fig_roadmap.png",
    }}}), encoding="utf8")
    figures = client.get(base + "/figures").json()["figures"]
    assert len(figures) == 1 and figures[0]["title"] == "研究设计" and figures[0]["registered"]


def test_pdf_worker_mime_and_stale_dist(tmp_path: Path):
    paths = AppPaths(root=tmp_path)
    assets = paths.web_dist_dir / "assets"
    assets.mkdir(parents=True)
    worker = assets / "pdf.worker.min.mjs"
    worker.write_text("export default 1", encoding="utf8")
    web = paths.web_dist_dir.parent
    assert _web_build_needed(web)
    index = paths.web_dist_dir / "index.html"
    index.write_text("ok", encoding="utf8")
    assert not _web_build_needed(web)
    (web / "src").mkdir()
    source = web / "src" / "test.ts"
    source.touch()
    t = index.stat().st_mtime_ns + 2_000_000_000
    os.utime(source, ns=(t, t))
    assert _web_build_needed(web)
    with TestClient(create_app(paths)) as client:
        response = client.get("/assets/" + worker.name)
        assert response.status_code == 200
        assert "javascript" in response.headers["content-type"]
