"""End-to-end FastAPI tests for M2.3 model_profile, telemetry, workspaces, artifacts, SSE, and SPA hosting."""

from __future__ import annotations

import io
import shutil
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from core.context.telemetry import TelemetryStore
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import TelemetryStep


def _isolated_app_paths(tmp_path: Path) -> AppPaths:
    repo = AppPaths.default()
    paths = AppPaths(root=tmp_path)
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    if repo.model_profile_example_file.is_file():
        shutil.copy2(repo.model_profile_example_file, paths.model_profile_example_file)
    if repo.builtin_provider_config.is_file():
        paths.builtin_provider_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.builtin_provider_config, paths.builtin_provider_config)
    return paths


def test_profile_preview_reports_effective_window_for_primary_model(tmp_path: Path) -> None:
    """Preview the primary window independently of per-unit overrides."""
    client = TestClient(create_app(_isolated_app_paths(tmp_path)))
    for model, window, threshold in (("glm-4.5", 131_072, 97_072), ("moonshot-v1-32k", 32_768, 0)):
        response = client.post("/api/model_profile/preview", json={
            "provider": {"modelId": model},
            "contextWindowPreset": "1m",
            "unitModelOverrides": {"U1": {"modelId": "primary"}},
        })
        assert response.status_code == 200
        data = response.json()
        assert data["physical_window_tokens"] == window
        assert data["hard_threshold_tokens"] == threshold


def test_model_profile_defaults_500k_save_effort_mapping_and_reject_custom_threshold(tmp_path: Path) -> None:
    """Verify GET/POST /api/model_profile default 500K, effort echo, secret isolation, and 422 on custom threshold."""
    paths = _isolated_app_paths(tmp_path)
    client = TestClient(create_app(paths))

    r_get = client.get("/api/model_profile")
    assert r_get.status_code == 200
    data = r_get.json()
    assert data["profile"]["contextWindowPreset"] == "500k"
    assert data["hard_threshold_tokens"] == 450_000
    assert data["recommended_effort_by_unit"]["U2"] == "max"
    assert data["recommended_effort_by_unit"]["U5"] == "medium"

    # Reject custom hardThresholdTokens inside compact user settings.
    bad_payload = dict(data["profile"])
    bad_payload["compact"] = {**bad_payload["compact"], "hardThresholdTokens": 200_000}
    r_bad = client.post("/api/model_profile", json=bad_payload)
    assert r_bad.status_code == 422

    # Save 1M preset + DeepSeek-V4.1-Flash + secret API key.
    good_payload = dict(data["profile"])
    good_payload["contextWindowPreset"] = "1m"
    good_payload["provider"] = {
        **good_payload["provider"],
        "modelId": "deepseek-v4.1-flash",
        "baseUrl": "https://relay.example.com",
    }
    good_payload["apiKey"] = "sk-secret-value-7788"
    r_save = client.post("/api/model_profile", json=good_payload)
    assert r_save.status_code == 200
    saved = r_save.json()
    assert saved["hard_threshold_tokens"] == 550_000
    assert saved["has_api_key"] is True
    assert saved["api_key_bound"] is True
    assert saved["api_key_masked"] == "sk-s...7788"
    assert saved["supported_levels"] == ["disabled", "low", "high", "max"]
    assert saved["effort_resolutions"]["U5"]["mapped"] is True
    assert saved["effort_resolutions"]["U5"]["effective"] == "high"
    # Plaintext key must never be stored in model_profile.json.
    assert "sk-secret-value-7788" not in paths.model_profile_file.read_text(encoding="utf-8")
    assert "ZCODE_API_KEY=sk-secret-value-7788" in paths.env_file.read_text(encoding="utf-8")


def test_workspaces_lobby_zip_import_artifacts_telemetry_intervene_and_sse(tmp_path: Path) -> None:
    """Exercise full workspace lobby, upload/zip import, deliverables download/export, telemetry, intervene, and SSE."""
    paths = _isolated_app_paths(tmp_path)
    app = create_app(paths)
    client = TestClient(app)

    # 1. Create CUMCM workspace with multipart file upload.
    r_cumcm = client.post(
        "/api/workspaces",
        data={"name": "2026 CUMCM Problem A", "contest": "cumcm", "u1_confirm_mode": "manual"},
        files=[("files", ("problem.txt", b"Problem A statement", "text/plain"))],
    )
    assert r_cumcm.status_code == 200
    pid_zh = r_cumcm.json()["workspace"]["project_id"]

    # 2. Create MCM workspace via multipart upload (auto mode) -> verify AI使用说明 omitted.
    r_mcm = client.post(
        "/api/workspaces",
        data={"name": "2026 MCM Problem C", "contest": "mcm", "u1_confirm_mode": "auto"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))])
    assert r_mcm.status_code == 200
    pid_en = r_mcm.json()["workspace"]["project_id"]

    # 3. Search & filter lobby by keyword and exact contest filter.
    r_list = client.get("/api/workspaces", params={"q": "Problem C"})
    assert r_list.status_code == 200
    assert len(r_list.json()["items"]) == 1
    assert r_list.json()["items"][0]["project_id"] == pid_en

    r_contest = client.get("/api/workspaces", params={"contest": "mcm"})
    assert r_contest.status_code == 200
    assert [it["project_id"] for it in r_contest.json()["items"]] == [pid_en]

    # 4. Artifacts folder layout differs cleanly between CUMCM and MCM.
    art_zh = client.get(f"/api/workspaces/{pid_zh}/artifacts").json()
    art_en = client.get(f"/api/workspaces/{pid_en}/artifacts").json()
    assert art_zh["requires_standalone_ai_statement"] is True
    assert "AI使用说明" in art_zh["folders"]
    assert art_en["requires_standalone_ai_statement"] is False
    assert "AI使用说明" not in art_en["folders"]

    # 5. Safe download + path traversal rejection + zip export.
    dl_ok = client.get(f"/api/workspaces/{pid_zh}/artifacts/download", params={"path": "原始数据/problem.txt"})
    assert dl_ok.status_code == 200
    assert dl_ok.content == b"Problem A statement"

    dl_bad = client.get(
        f"/api/workspaces/{pid_zh}/artifacts/download", params={"path": "../.workspace/project.json"}
    )
    assert dl_bad.status_code == 400

    exp = client.get(f"/api/workspaces/{pid_zh}/export")
    assert exp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(exp.content), "r") as zf:
        assert "原始数据/problem.txt" in zf.namelist()

    # 6. Import valid .zip + reject zip-slip .zip.
    good_zip = io.BytesIO()
    with zipfile.ZipFile(good_zip, "w") as zf:
        zf.writestr("data/table1.csv", "a,b\n1,2\n")
    r_imp = client.post(
        "/api/workspaces/import",
        data={"name": "Imported Pack", "contest": "apmcm"},
        files={"archive": ("pack.zip", good_zip.getvalue(), "application/zip")},
    )
    assert r_imp.status_code == 200
    assert r_imp.json()["workspace"]["contest"] == "apmcm"

    evil_zip = io.BytesIO()
    with zipfile.ZipFile(evil_zip, "w") as zf:
        zf.writestr("../../outside.txt", "blocked")
    r_evil = client.post(
        "/api/workspaces/import",
        data={"name": "Evil Pack", "contest": "cumcm"},
        files={"archive": ("evil.zip", evil_zip.getvalue(), "application/zip")},
    )
    assert r_evil.status_code == 400

    # 7. Telemetry cache endpoint returns 3-tier data and alerts.
    ws_zh = app.state.workspace_manager.workspace_paths(pid_zh)
    store = TelemetryStore(ws_zh.telemetry_steps_jsonl, project_id=pid_zh)
    store.append(
        TelemetryStep(
            project_id=pid_zh,
            unit="U2",
            session_id="s1",
            step_index=0,
            input_tokens=50_000,
            output_tokens=400,
            cache_read_tokens=45_000,
            cache_write_tokens=1_000,
            cache_status="reported",
            cost_usd=0.04,
            cache_saved_usd=0.12,
        )
    )
    r_tel = client.get("/api/telemetry/cache", params={"project_id": pid_zh})
    assert r_tel.status_code == 200
    tel = r_tel.json()
    assert tel["tier1_global"]["health_lamp"] == "green"
    assert tel["tier2_by_unit"]["U2"]["step_count"] == 1

    # 8. Intervene updates decisions.json + pin_anchors.json.
    r_int = client.post(
        f"/api/workspaces/{pid_zh}/intervene",
        json={
            "unit": "U2",
            "user_raw_text": "Switch Q2 from heuristic to MILP",
            "accepted": ["MILP for Q2"],
            "rejected": ["Heuristic GA"],
        },
    )
    assert r_int.status_code == 200
    assert "Heuristic GA" in ws_zh.pin_anchors_json.read_text(encoding="utf-8")

    # 9. SSE events endpoint streams initial snapshot cleanly.
    r_sse = client.get(f"/api/workspaces/{pid_zh}/events", params={"once": "true"})
    assert r_sse.status_code == 200
    assert "event: snapshot" in r_sse.text
    assert pid_zh in r_sse.text

    # 10. Figure templates route + delete workspace.
    r_tpl = client.get("/api/figures/templates")
    assert r_tpl.status_code == 200
    assert r_tpl.json()["palettes"] == ["ink", "blue", "mist", "print"]

    r_del = client.delete(f"/api/workspaces/{pid_en}")
    assert r_del.status_code == 200
    assert client.get(f"/api/workspaces/{pid_en}").status_code == 404


def test_single_port_static_spa_hosting(tmp_path: Path) -> None:
    """Verify FastAPI serves web/dist/index.html for SPA routes while preserving 404 on unknown /api paths."""
    paths = _isolated_app_paths(tmp_path)
    paths.web_dist_dir.mkdir(parents=True, exist_ok=True)
    (paths.web_dist_dir / "index.html").write_text("<html><body>NMA V2 SPA</body></html>", encoding="utf-8")

    client = TestClient(create_app(paths))
    r_root = client.get("/")
    assert r_root.status_code == 200
    assert "NMA V2 SPA" in r_root.text

    r_deep = client.get("/workspaces/demo")
    assert r_deep.status_code == 200
    assert "NMA V2 SPA" in r_deep.text

    r_api_404 = client.get("/api/does-not-exist")
    assert r_api_404.status_code == 404
