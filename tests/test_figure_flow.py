"""Offline integration checks for figure review, registry, sandbox, and model preview."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.figures.checker import inspect_figure
from core.figures.vision_client import resolve_vision_config
from core.mcp_bridge.tools.figure_studio_tools import handle_check_figure
from core.mcp_bridge.tools.latex_build_tools import handle_check_pdf_page
from lib.gate.checks import u4_checks


def make_pdf(pdf: Path) -> None:
    with pymupdf.open() as doc:
        doc.new_page(width=453.5, height=220).insert_text((36, 60), "Sample academic figure with readable labels", fontsize=11)
        doc.save(pdf)


@pytest.fixture
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VISION_DISABLE", "1")
    monkeypatch.delenv("ZCODE_API_KEY", raising=False)
    app_paths = AppPaths(root=tmp_path / "demo")
    app = create_app(app_paths)
    client = TestClient(app)
    pid = client.post("/api/workspaces", data={"name": "Demo", "contest": "cumcm"},
    files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
    ws = app.state.workspace_manager.workspace_paths(pid)
    return client, f"/api/workspaces/{pid}", ws, app_paths


def test_missing_vision_and_registry_round_trip(isolated):
    _, _, ws, paths = isolated
    pdf = ws.figures_dir / "one.pdf"
    make_pdf(pdf)
    (ws.figures_dir / "one.py").write_text('import json\ndata=json.load(open("results/facts.json"))\n')
    (ws.figures_dir / "latex_includes.tex").write_text(r"\includegraphics{figures/one.pdf}")
    entry = {"fig_id": "one", "track": "matplotlib", "caption": "Existing caption", "title": "Existing title",
             "src_path": "figures/one.py", "pdf_path": "figures/one.pdf"}
    ws.figures_registry_json.write_text(json.dumps({"figures": {"one": entry}}))
    ctx = SimpleNamespace(ws=ws, app_paths=paths)
    checked = handle_check_figure(ctx, {"fig_id": "one", "src": "figures/one.py", "pdf": "figures/one.pdf"})
    data = json.loads(checked.content[0].text)
    assert data["exit_code"] == 2 and data["mechanical_passed"] and not data["passed"]
    assert data["vision_status"] == "unavailable"
    rec = json.loads(ws.figures_registry_json.read_text(encoding="utf-8"))["figures"]["one"]
    assert rec["title"] == entry["title"] and rec["caption"] == entry["caption"]
    assert rec["status"] == "checked" and rec["vision_exit_code"] == 2
    assert u4_checks.check_figure_sources(ws.work_dir) == 0
    assert u4_checks.check_latex_includes(ws.work_dir) == 0
    pages = handle_check_pdf_page(ctx, {"pdf_path": "work/figures/one.pdf", "pages": "1"})
    info = json.loads(pages.content[0].text)
    assert info["exit_code"] == 2 and info["mechanical_passed"] and info["vision_status"] == "unavailable"


def test_source_correction_no_stale_mechanical_failure(isolated):
    _, _, ws, _ = isolated
    pdf = ws.figures_dir / "one.pdf"
    make_pdf(pdf)
    src = ws.figures_dir / "one.py"
    src.write_text("values = [1,2,3,4,5,6]\n")
    args = dict(fig_id="one", pdf_path=pdf, src_path=src, vision_fn=lambda *_: (0, []))
    first = inspect_figure(ws, **args)
    assert first.exit_code == 1 and not first.mechanical_passed
    src.write_text('import json\ndata=json.load(open("results/facts.json"))\n')
    second = inspect_figure(ws, **args)
    assert second.exit_code == 0 and second.mechanical_passed
    rec = json.loads(ws.figures_registry_json.read_text(encoding="utf-8"))["figures"]["one"]
    assert rec["status"] == "approved"


def test_vision_profile_controls(isolated, monkeypatch):
    *_, paths = isolated
    for name in ["VISION_DISABLE", "VISION_API_BASE", "VISION_API_TYPE", "VISION_MODEL"]:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VISION_API_KEY", "test")
    profile = ModelProfile()
    profile.vision.enabled = False
    profile.vision.use_primary_provider = False
    profile.vision.base_url = "https://vision.invalid"
    profile.vision.model_id = "image-model"
    profile.vision.api_type = "openai-chat-completions"
    paths.model_profile_file.parent.mkdir(parents=True, exist_ok=True)
    paths.model_profile_file.write_text(profile.model_dump_json())
    assert resolve_vision_config(paths) is None
    profile.vision.enabled = True
    paths.model_profile_file.write_text(profile.model_dump_json())
    assert resolve_vision_config(paths).model_id == "image-model"


def test_primary_vision_key_is_not_reused_with_environment_endpoint_override(isolated, monkeypatch):
    from api.services.provider_credentials import save_provider_credential
    from core.runner.profile_router import save_model_profile

    _, _, _, paths = isolated
    profile = ModelProfile()
    profile.provider.api_type = "openai-chat-completions"
    profile.provider.base_url = "https://primary.example/v1"
    profile.provider.model_id = "model-a"
    profile.vision.enabled = True
    profile.vision.use_primary_provider = True
    save_model_profile(profile, paths)
    save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "primary-key")

    monkeypatch.delenv("VISION_API_KEY", raising=False)
    monkeypatch.setenv("VISION_API_BASE", "https://attacker.example/v1")
    monkeypatch.setenv("VISION_API_TYPE", "openai-chat-completions")
    monkeypatch.setenv("VISION_MODEL", "vision-model")

    assert resolve_vision_config(paths) is None


def test_chart_notes_require_real_values(tmp_path: Path):
    recipes = json.loads((Path(__file__).parents[1] / "core/figures/recipes.json").read_text(encoding="utf-8"))["recipes"]
    assert not any("data.get('stat_note', '" in r["code"] for r in recipes)
    context = {}
    exec(recipes[7]["code"], context)
    groups = [{"name": n, "t": [0, 1, 2], "s": [1, .9, .7]} for n in ("A", "B")]
    pdf = tmp_path / "same.pdf"
    context["plot_figure"]({"groups": groups}, str(pdf), lang="en")
    with pymupdf.open(pdf) as doc:
        assert "Log-Rank" not in doc[0].get_text()


def test_unsupported_and_stale_figures_are_not_adoptable(isolated):
    client, base, ws, _ = isolated
    url = base + "/figures/one/redo"
    assert not client.post(url, json={"instruction": "move title"}).json()["accepted"]
    pdf = ws.figures_dir / "one.pdf"
    make_pdf(pdf)
    (ws.figures_dir / "one.py").write_text("pass\n")
    assert not client.post(url, json={"instruction": "move title"}).json()["accepted"]
    unchanged = client.post(url, json={}).json()
    assert not unchanged["accepted"] and "PDF" in unchanged["error"]
    assert not client.post(url, json={"adopt": True}).json()["accepted"]


def test_profile_preview_does_not_save_or_call_provider(isolated):
    client, _, _, paths = isolated
    current = client.get("/api/model_profile").json()
    before = paths.model_profile_file.read_bytes() if paths.model_profile_file.is_file() else None
    profile = current["profile"]
    profile["effortByUnit"]["U2"] = "low"
    result = client.post("/api/model_profile/preview", json=profile)
    assert result.status_code == 200
    assert result.json()["effort_resolutions"]["U2"]["configured"] == "low"
    assert (paths.model_profile_file.read_bytes() if paths.model_profile_file.is_file() else None) == before


def test_real_connection_uses_selected_model_not_catalog(isolated, monkeypatch):
    client, _, _, paths = isolated
    import api.routes.model_config as model_api

    def catalog(*args, **kwargs):
        return SimpleNamespace(to_dict=lambda: {"ok": True, "count": 3})

    class Runner:
        engine_mode = "custom"
        def __init__(self, **kwargs):
            pass

        def run_turn(self, **kwargs):
            assert kwargs["route"].provider.model_id == "chosen"
            assert "Bash" in kwargs["disallowed_tools"]
            assert not kwargs.get("mcp_servers")
            return SimpleNamespace(failed=True, exit_code=1, response_text="", error_message="failed")

    monkeypatch.setattr(model_api, "discover_models", catalog)
    monkeypatch.setattr("core.runner.zcode_runner.ZCodeRunner", Runner)
    payload = {"modelId": "chosen", "apiKey": "mock", "baseUrl": "https://model.invalid", "apiType": "openai-chat-completions"}
    response = client.post("/api/model_config/test", json=payload)
    assert response.status_code == 200 and not response.json()["ok"]
    assert not paths.env_file.exists() and not paths.model_profile_file.exists()


def test_text_edit_uses_isolated_turn_and_binds_review(isolated, monkeypatch):
    client, base, ws, _ = isolated
    src = ws.figures_dir / "one.py"
    src.write_text("""import os
import pymupdf
doc = pymupdf.open()
doc.new_page(width=453.5, height=220).insert_text((36, 60), "Original Label", fontsize=11)
doc.save(os.environ["NMA_FIG_OUT_PDF"])
""")
    make_pdf(ws.figures_dir / "one.pdf")
    url = base + "/figures/one/redo"
    assert not client.post(url, json={"instruction": "change title"}).json()["accepted"]

    class Runner:
        engine_mode = "custom"
        def __init__(self, **kwargs):
            pass
        def run_turn(self, **kwargs):
            assert kwargs["route"].unit == "U4"
            kwargs["home_dir"].mkdir(parents=True, exist_ok=True)
            (kwargs["home_dir"] / "transient").write_text("temporary session config")
            assert ws.sandbox_dir in kwargs["work_dir"].parents
            assert "Bash" in kwargs["disallowed_tools"] and "Write" in kwargs["disallowed_tools"]
            new = src.read_text().replace("Original Label", "Revised Label")
            return SimpleNamespace(failed=False, exit_code=0, response_text=new)

    monkeypatch.setattr("core.figures.redraw.ZCodeRunner", Runner)
    profile = ModelProfile()
    profile.provider.base_url = "https://vision-test.example/v1"
    profile.provider.api_type = "openai-chat-completions"
    profile.provider.model_id = "vision-test"
    saved = client.post("/api/model_profile", json={"profile": profile.model_dump(by_alias=True, mode="json"), "apiKey": "test"})
    assert saved.status_code == 200, saved.text
    draft = client.post(url, json={"instruction": "change title"}).json()
    assert draft["accepted"] and draft["after_preview_url"], draft
    with pymupdf.open(draft["sandbox_pdf"]) as doc:
        assert "Revised Label" in doc[0].get_text()
    assert "Original Label" in src.read_text()
    assert not list(Path(draft["sandbox_dir"]).rglob("transient"))
    Path(draft["sandbox_pdf"]).write_bytes(b"changed")
    response = client.post(url, json={"adopt": True, "sandbox_dir": draft["sandbox_dir"],
                                      "manual_reviewed": True, "caption": "Test"})
    assert not response.json()["accepted"]
    assert "Original Label" in src.read_text()


def test_visual_response_requires_explicit_verdict():
    from core.figures.vision_client import _extract_json_verdict
    for text in ["{}", '{"verdict":"unknown"}', '{"verdict":"pass","issues":"invalid"}']:
        assert _extract_json_verdict(text)[0] == 2
    assert _extract_json_verdict('{"verdict":"fail","issues":[]}')[0] == 1


def test_dynamic_placement_and_knee(isolated, monkeypatch):
    from core.figures.plot_utils import auto_extrema, set_paper_placement
    from matplotlib import pyplot as plt
    _, _, ws, _ = isolated
    ws.task_contract_json.write_text(json.dumps({"contest_profile": {"page_width_mm": 145.0, "lang": "en"}}))
    monkeypatch.chdir(ws.work_dir)
    fig, ax = set_paper_placement()
    try:
        assert fig.get_figwidth() == pytest.approx(145 * .94 / 25.4)
        assert auto_extrema(ax, [0, .2, 1], [1, .2, 0], mode="knee") == pytest.approx((.2, .2))
        assert ax.texts[0].get_text() == "0.2"
    finally:
        plt.close(fig)
