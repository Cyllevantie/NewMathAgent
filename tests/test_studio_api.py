"""Tests for Studio APIs: app settings, local dir browser, open-location guard, run logs, documents, revisions, and output_dir."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from core.context.run_log import RunLogStore
from core.contracts.app_paths import AppPaths
from core.orchestrator.ledger import UnitLedger
from core.patch.versions import VersionStore


def _make_app(tmp_path: Path):
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    paths.workspaces_dir.mkdir(parents=True, exist_ok=True)
    return create_app(paths), paths


def test_explorer_title_matching_handles_win11_tabbed_and_fullpath_titles(tmp_path: Path) -> None:
    from api.services.studio_service import _explorer_title_matches

    folder = tmp_path / "cumcm_demo" / "产物"
    assert _explorer_title_matches("产物 - 文件资源管理器", folder) is True
    assert _explorer_title_matches("产物 - File Explorer", folder) is True
    assert _explorer_title_matches("产物", folder) is True
    assert _explorer_title_matches(f"{folder} - 文件资源管理器", folder) is True
    assert _explorer_title_matches("NewMathAgent - 文件资源管理器", folder) is False


def test_studio_settings_and_dir_browser_and_open_location_guard(tmp_path: Path) -> None:
    app, paths = _make_app(tmp_path)
    out_dir = tmp_path / "custom_outputs"
    out_dir.mkdir()
    (out_dir / "sub_a").mkdir()

    with TestClient(app) as client:
        # 1. Default settings read & persist atomically.
        r0 = client.get("/api/studio/settings")
        assert r0.status_code == 200
        assert r0.json()["settings"]["default_contest"] == "mcm"

        r_save = client.post(
            "/api/studio/settings",
            json={
                "default_output_dir": str(out_dir),
                "default_contest": "cumcm",
                "default_confirm_mode": "auto",
            },
        )
        assert r_save.status_code == 200
        assert r_save.json()["settings"]["default_contest"] == "cumcm"
        assert r_save.json()["settings"]["default_confirm_mode"] == "auto"
        assert paths.app_settings_file.is_file()

        # UNC path rejected cleanly.
        assert client.post("/api/studio/settings", json={"default_output_dir": r"\\server\share"}).status_code == 400

        # 2. Local directory browser lists real subdirectories and rejects UNC paths.
        r_dirs = client.get("/api/studio/dirs", params={"path": str(out_dir)})
        assert r_dirs.status_code == 200
        dbody = r_dirs.json()
        assert dbody["current"] == str(out_dir.resolve())
        assert any(d["name"] == "sub_a" for d in dbody["dirs"])
        assert client.get("/api/studio/dirs", params={"path": r"\\evil\share"}).status_code == 400

        # 3. Create workspace with custom output_dir and verify open-location boundary guard.
        ws_resp = client.post(
            "/api/workspaces",
            data={"name": "Studio Parity", "contest": "mcm", "output_dir": str(out_dir)},
            files=[("files", ("problem.txt", b"Problem statement", "text/plain"))])
        assert ws_resp.status_code == 200
        pid = ws_resp.json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        report = ws.reports_dir / "01_intake.md"
        report.write_text("# Intake\n\nAll good.\n", encoding="utf-8")

        # Allowed path inside workspace resolves cleanly (dry_run avoids spawning Explorer in CI).
        r_open = client.post(
            "/api/studio/open-location",
            json={"project_id": pid, "path": "work/reports/01_intake.md", "dry_run": True},
        )
        assert r_open.status_code == 200
        assert r_open.json()["opened"] is True
        assert r_open.json()["is_file"] is True
        assert r_open.json()["resolved_path"] == str(report.resolve())

        # Missing file falls back to nearest existing ancestor inside workspace.
        r_open_missing = client.post(
            "/api/studio/open-location",
            json={"project_id": pid, "path": "work/reports/not_yet.md", "dry_run": True},
        )
        assert r_open_missing.status_code == 200
        assert r_open_missing.json()["fallback_dir"] is True
        assert r_open_missing.json()["resolved_path"] == str(ws.reports_dir.resolve())

        # App-root relative workspace path (e.g. from portfolio list fallback) resolves cleanly without double-nesting.
        r_open_rel_ws = client.post(
            "/api/studio/open-location",
            json={"project_id": pid, "path": f"workspaces\\{pid}\\产物", "dry_run": True},
        )
        assert r_open_rel_ws.status_code == 200
        assert r_open_rel_ws.json()["resolved_path"] == str(ws.deliverables_dir.resolve())
        assert r_open_rel_ws.json()["fallback_dir"] is False

        # Empty project_id + empty path opens configured default_output_dir cleanly (e.g. demo fallback).
        r_open_default = client.post(
            "/api/studio/open-location",
            json={"project_id": "", "path": "", "dry_run": True},
        )
        assert r_open_default.status_code == 200
        assert r_open_default.json()["resolved_path"] == str(out_dir.resolve())

        # Outside path blocked with 403.
        outside = tmp_path / "outside_secret"
        outside.mkdir()
        r_forbid = client.post(
            "/api/studio/open-location",
            json={"project_id": pid, "path": str(outside), "dry_run": True},
        )
        assert r_forbid.status_code == 403


def test_studio_logs_include_latest_stage_todos_outside_the_log_window(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    with TestClient(app) as client:
        workspace = client.post(
            "/api/workspaces",
            data={"name": "Todo logs", "contest": "mcm"},
            files=[("files", ("problem.txt", b"Problem statement", "text/plain"))],
        )
        assert workspace.status_code == 200
        pid = workspace.json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        store = RunLogStore(ws.run_log_jsonl)
        prefix = "[primary] 工具参数 · TodoWrite "
        store.append(unit="U4", tag="tool_detail", message=prefix + '{"todos":["旧清单"]}')
        todos = [{"content": f"任务 {i} " + "核对底图和公式细节" * 10, "status": "pending"} for i in range(20)]
        message = prefix + json.dumps({"todos": todos}, ensure_ascii=False)
        assert 2000 < len(message) < 4000
        latest = store.append(unit="U4", tag="tool_detail", message=message)
        del store  # Reopen the file without the writer's cached sequence.
        store = RunLogStore(ws.run_log_jsonl)
        review = store.append(unit="U4", tag="tool_detail", message='[judge/figure] 工具参数 · TodoWrite {"todos":["评审待办"]}')
        assert review["seq"] == latest["seq"] + 1
        store.append(unit="U4", message="后续日志")
        cursor = store.append(unit="U5", tag="tool_detail", message=prefix + '{"todos":["撰写论文"]}')["seq"]
        url = f"/api/workspaces/{pid}/logs"
        params = {"unit_limit": 2, "limit": 2}
        snapshot = client.get(url, params=params).json()
        assert [row["seq"] for row in snapshot["by_unit"]["U4"]] == [review["seq"], review["seq"] + 1]
        assert snapshot["latest_todo_by_unit"]["U4"]["text"] == message
        assert snapshot["latest_todo_by_unit"]["U5"]["seq"] == cursor

        cleared = store.append(unit="U4", tag="tool_detail", message=prefix + '{"todos":[]}')
        delta = client.get(url, params={**params, "after_seq": cursor}).json()
        assert set(delta["latest_todo_by_unit"]) == {"U4"}
        assert delta["latest_todo_by_unit"]["U4"]["seq"] == cleared["seq"]
        assert delta["latest_todo_by_unit"]["U4"]["text"].endswith('{"todos":[]}')


def test_studio_logs_documents_revisions_undo_durations_and_mirror(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    mirror_dir = tmp_path / "mirror_out"
    mirror_dir.mkdir()

    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Full Flow", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)

        # 1. Stage durations tracked via UnitLedger.
        ledger = UnitLedger(ws)
        ledger.update("U1", status="running")
        ledger.update("U1", status="passed")
        st = client.get(f"/api/workspaces/{pid}/status").json()
        assert "stage_durations" in st
        assert isinstance(st["stage_durations"]["U1"], int)

        # 2. Structured run logs persist and group by unit.
        log_store = RunLogStore(ws.run_log_jsonl)
        log_store.append(unit="U1", message="解析赛题 PDF 完成")
        log_store.append(unit="U2", message="构建两阶段鲁棒优化模型")
        r_logs = client.get(f"/api/workspaces/{pid}/logs")
        assert r_logs.status_code == 200
        lbody = r_logs.json()
        assert len(lbody["entries"]) == 2
        assert lbody["by_unit"]["U1"][0]["text"] == "解析赛题 PDF 完成"
        assert lbody["by_unit"]["U2"][0]["text"] == "构建两阶段鲁棒优化模型"

        # 3. Documents API returns reports + deliverables + parsed stage_docs & content preview.
        model_md = ws.reports_dir / "02_model.md"
        model_md.write_text("# 建模推导报告\n\n## 目标函数\nmin c^T x\n", encoding="utf-8")
        paper_txt = ws.deliverable_paper_dir / "summary.md"
        paper_txt.write_text("# 论文摘要\n\n最终结果汇总。\n", encoding="utf-8")

        r_docs = client.get(f"/api/workspaces/{pid}/documents")
        assert r_docs.status_code == 200
        dbody = r_docs.json()
        rels = {d["rel_path"] for d in dbody["documents"]}
        assert "work/reports/02_model.md" in rels
        assert "产物/论文/summary.md" in rels
        assert dbody["stage_docs"]["U2"]["title"] == "建模推导报告"
        assert any(s["heading"] == "目标函数" for s in dbody["stage_docs"]["U2"]["sections"])

        r_content = client.get(
            f"/api/workspaces/{pid}/documents/content",
            params={"path": "work/reports/02_model.md"},
        )
        assert r_content.status_code == 200
        assert "min c^T x" in r_content.json()["content"]

        # 4. Revisions API returns real before/after text diff and rolls back cleanly via /undo.
        vs = VersionStore(ws)
        vs.create_snapshot(
            "patch_test_01",
            ["reports/02_model.md"],
            label="更新目标函数约束",
            metadata={"unit": "U2", "source_file": "work/reports/02_model.md"},
        )
        model_md.write_text("# 建模推导报告\n\n## 目标函数\nmin c^T x + lambda * y\n", encoding="utf-8")

        r_revs = client.get(f"/api/workspaces/{pid}/revisions")
        assert r_revs.status_code == 200
        revs = r_revs.json()["revisions"]
        assert len(revs) == 1
        assert revs[0]["id"] == "patch_test_01"
        assert "min c^T x\n" in revs[0]["before_content"]
        assert "lambda * y" in revs[0]["after_content"]
        assert revs[0]["undone"] is False

        r_undo = client.post(f"/api/workspaces/{pid}/undo", json={"patch_id": "patch_test_01"})
        assert r_undo.status_code == 200
        assert r_undo.json()["accepted"] is True
        assert "lambda * y" not in model_md.read_text(encoding="utf-8")

        revs_after = client.get(f"/api/workspaces/{pid}/revisions").json()["revisions"]
        assert revs_after[0]["undone"] is True

        # 5. Output directory update and immediate deliverables mirroring.
        r_out = client.post(
            f"/api/workspaces/{pid}/output-dir",
            json={"output_dir": str(mirror_dir), "sync_now": True},
        )
        assert r_out.status_code == 200
        assert (mirror_dir / pid / "论文" / "summary.md").is_file()
