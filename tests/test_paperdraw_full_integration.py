"""Tests for unified color context, reference pool, Live-DOM X-Ray, figkit, table studio, display planner, and Studio modes."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.figures.color_context import pick_recolour_palettes, resolve_effective_color_context
from core.figures.display_planner import get_planned_form_spec, run_display_planner
from core.figures.figkit import Canvas, ramp, use as figkit_use
from core.figures.html_export import audit_html_dom_and_norms, find_headless_browser
from core.figures.illustrate import generate_spot_illustration
from core.figures.palette_engine import save_custom_color_prefs
from core.figures.paperdraw_studio import (
    list_figure_candidates,
    rollback_studio_state,
    run_parallel_artists,
    run_studio_recolour,
)
from core.figures.reference_pool import (
    add_user_reference,
    delete_user_reference,
    list_reference_pool,
    select_artist_references,
)
from core.figures.table_studio import render_designed_table
from core.workspace.manager import WorkspaceManager, UploadedFile
from core.workspace.paths import WorkspacePaths


def _make_png_bytes(color: tuple[int, int, int] = (30, 90, 150)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (120, 80), color).save(buf, format="PNG")
    return buf.getvalue()


def test_color_context_precedence_and_cmap_css_vars(tmp_path: Path) -> None:
    cfg = tmp_path / "config"
    save_custom_color_prefs(
        cfg,
        {
            "active_palette_id": "custom_lab",
            "active_cmap_id": "cmap_lab",
            "active_alpha_pct": 15.0,
            "favorite_palettes": ["custom_lab", "cur_npg", "cur_science", "cur_okabe"],
            "custom_palettes": [
                {"id": "custom_lab", "name": "实验室配色", "colors": ["#112233", "#226688", "#CC5533", "#558844"]}
            ],
            "custom_colormaps": [
                {"id": "cmap_lab", "name": "实验室渐变", "kind": "diverging", "stops": ["#112233", "#FFFFFF", "#CC5533"]}
            ],
        },
    )
    ctx = resolve_effective_color_context(config_dir=cfg, respect_env=False)
    assert ctx.palette_id == "custom_lab"
    assert ctx.cmap_id == "cmap_lab"
    assert ctx.alpha_pct == 15.0
    cv = ctx.tokens["css_vars"]
    assert "--cmap-1" in cv and "--cmap-8" in cv
    assert "linear-gradient(90deg" in cv["--cmap-grad"]

    recolour = pick_recolour_palettes(ctx, count=4)
    assert len(recolour) == 4
    assert len({r.palette_id for r in recolour}) == 4


def test_reference_pool_seeds_rotation_and_user_upload(tmp_path: Path) -> None:
    cfg = tmp_path / "config"
    seeds = list_reference_pool(cfg)
    assert len(seeds) >= 12
    picked = select_artist_references(4, config_dir=cfg, seed_key="paper_alpha")
    assert len(picked) == 4
    assert len({p["id"] for p in picked}) == 4

    added = add_user_reference(cfg, image_bytes=_make_png_bytes(), filename="my_ref.png", name="自定顶刊范例")
    assert added["id"].startswith("user_")
    after = list_reference_pool(cfg)
    assert any(r["id"] == added["id"] for r in after)
    assert delete_user_reference(cfg, added["id"]) is True
    assert all(r["id"] != added["id"] for r in list_reference_pool(cfg))


def test_figkit_and_illustrate_graceful_fallback(tmp_path: Path) -> None:
    cfg = tmp_path / "config"
    info = figkit_use(width_mm=150.0, config_dir=cfg, lang="en")
    assert info["width_mm"] == pytest.approx(150.0, abs=0.2)
    cols = ramp(5)
    assert len(cols) == 5 and all(c.startswith("#") for c in cols)
    c = Canvas(height=120.0)
    ax = c.axes(36, 18, 220, 76)
    ax.plot([0, 1, 2], [1.0, 2.5, 2.0])
    out_pdf = c.save(tmp_path / "figkit_sample.pdf")
    assert out_pdf.is_file() and out_pdf.stat().st_size > 1000

    res = generate_spot_illustration("scientific diagram", tmp_path / "spot.png", app_paths=AppPaths(root=tmp_path))
    assert res.ok is False and res.available is False and res.error == "IMAGE_GEN_UNAVAILABLE"


@pytest.mark.skipif(find_headless_browser() is None, reason="Headless Chrome/Edge required")
def test_live_dom_audit_catches_svg_micro_font_and_jargon(tmp_path: Path) -> None:
    bad_html = tmp_path / "bad.html"
    bad_html.write_text(
        """<!doctype html><html><head><meta charset="utf-8"/><style>
        @page { size: 160mm 90mm; margin: 0; }
        body { width: 160mm; height: 90mm; margin: 0; padding: 8px; font-family: sans-serif; }
        </style></head><body>
          <div style="font-size:12px;">来自 TASK_CONTRACT 的修正项 1 截断测试…</div>
          <svg viewBox="0 0 1200 600" style="width:200px;height:100px;">
            <text x="20" y="60" font-size="14">TinyScaledText</text>
          </svg>
        </body></html>""",
        encoding="utf-8",
    )
    audit = audit_html_dom_and_norms(bad_html, width_mm=160.0)
    assert audit["skipped"] is False
    codes = {i["code"] for i in audit["issues"]}
    assert "svg_viewbox_font_too_small" in codes
    assert "internal_jargon_leak" in codes or "internal_jargon_cn" in codes


@pytest.mark.skipif(find_headless_browser() is None, reason="Headless Chrome/Edge required")
def test_designed_table_display_planner_recolour_and_rollback(tmp_path: Path) -> None:
    app_paths = AppPaths(root=tmp_path)
    mgr = WorkspaceManager(app_paths)
    meta = mgr.create_workspace(name="StudioDemo", contest="cumcm", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")])
    ws = mgr.workspace_paths(meta.project_id)

    # 1) Designed table studio
    tab = render_designed_table(
        ws,
        table_id="tab_ablation",
        title="消融实验对比",
        columns=["方法", "总成本 (元)", "碳排 (kg)", "求解时间 (s)"],
        rows=[
            ["基线启发式", "14520", "318.2", "4.1"],
            ["改进 ALNS", "13180", "286.5", "6.2"],
            ["本文联合模型", "12640", "269.0", "5.4"],
        ],
        higher_is_better=[None, False, False, False],
        inline_bar_cols=[1, 2],
        highlight_rows=[2],
        app_paths=app_paths,
    )
    assert tab["ok"] is True
    assert (ws.root / tab["tex_path"]).is_file()
    assert r"\textbf{12640}" in (ws.root / tab["tex_path"]).read_text(encoding="utf-8")
    assert (ws.root / tab["pdf_path"]).is_file()

    # 2) Display Planner (zero repeated chart forms + first/second)
    dp = run_display_planner(
        ws,
        app_paths=app_paths,
        explicit_figures=[
            {"fig_id": "fig_1", "kind": "first_figure", "title": "总体建模框架", "claim": "三阶段耦合框架"},
            {"fig_id": "fig_exp_1", "kind": "experiment", "title": "成本结构对比", "claim": "成本下降 12.9%"},
            {"fig_id": "fig_exp_2", "kind": "experiment", "title": "灵敏度热力分析", "claim": "关键参数弹性范围"},
        ],
    )
    assert dp["ok"] is True and dp["figure_count"] == 3
    assert (ws.reports_dir / "DISPLAY_PLAN.md").is_file()
    sec = get_planned_form_spec(ws, "fig_exp_1", variant="second")
    assert sec is not None and sec["variant"] == "second"

    # 3) Parallel draw -> recolour -> rollback round-trip
    sample_html = (
        "<!doctype html><html><head><meta charset='utf-8'/><style>"
        "@page { size: 160mm 96mm; margin: 0; }"
        "body { width: 160mm; height: 96mm; margin: 0; padding: 10px; box-sizing: border-box; font-family: sans-serif; background: #fff; }"
        ".box { border: 1.5px solid var(--c1, #1d4e89); background: var(--c1-soft, #eff6ff); padding: 12px; border-radius: 8px; font-size: 13px; color: var(--c1-ink, #0f172a); }"
        "</style></head><body><div class='box' data-edit='card'>核心建模流程图示例节点</div></body></html>"
    )
    draw_res = run_parallel_artists(
        ws,
        app_paths=app_paths,
        fig_id="fig_arch",
        topic="测试架构图",
        artist_count=2,
        artist_executor=lambda _role, _prompt, _adir: sample_html,
    )
    assert draw_res["ok"] is True
    listed = list_figure_candidates(ws, meta.project_id, "fig_arch")
    assert len(listed["candidates"]) == 2
    assert listed["states_by_artist"]["artist_1"][0]["state"] == 1

    rec_res = run_studio_recolour(ws, app_paths=app_paths, fig_id="fig_arch", artist_id="artist_1")
    assert rec_res["ok"] is True and len(rec_res["candidates"]) == 4

    rb_res = rollback_studio_state(ws, fig_id="fig_arch", artist_id="artist_1", state_num=1, app_paths=app_paths)
    assert rb_res["ok"] is True and rb_res["restored_state"] == 1


def test_reference_pool_http_endpoints(tmp_path: Path) -> None:
    app = create_app(AppPaths(root=tmp_path))
    client = TestClient(app)
    r1 = client.get("/api/figures/reference-pool")
    assert r1.status_code == 200
    refs = r1.json()["references"]
    assert len(refs) >= 12
    img_r = client.get(refs[0]["image_url"])
    assert img_r.status_code == 200 and img_r.content.startswith(b"\x89PNG")

    b64 = base64.b64encode(_make_png_bytes()).decode("ascii")
    up = client.post(
        "/api/figures/reference-pool/upload",
        json={"filename": "custom_test.png", "data_base64": b64, "name": "上传测试"},
    )
    assert up.status_code == 200
    uid = up.json()["reference"]["id"]
    dl = client.delete(f"/api/figures/reference-pool/{uid}")
    assert dl.status_code == 200


def test_propose_lenient_json_and_vision_detection() -> None:
    from core.figures.paperdraw_studio import _model_id_supports_vision, _parse_json_lenient

    raw = (
        '{"summary": "整体分区完整", "proposals": ['
        '{"id": "p1", "region": "顶部公式带", "title": "规范角标", '
        r'"detail": "统一使用 \mathrm{CO_2} 与 \kappa_k 样式", "impact": "high"}'
        "]}"
    )
    parsed = _parse_json_lenient(raw)
    assert parsed["summary"] == "整体分区完整"
    assert len(parsed["proposals"]) == 1
    assert "mathrm" in parsed["proposals"][0]["detail"]

    assert _model_id_supports_vision("deepseek-flash") is True
    assert _model_id_supports_vision("deepseek-coder") is False
    assert _model_id_supports_vision("deepseek-vl-2") is True
    assert _model_id_supports_vision("claude-sonnet-4-5") is True
    assert _model_id_supports_vision("gpt-4o") is True


def test_sandbox_script_adaptation_and_base_artifact_resolution(tmp_path: Path) -> None:
    from core.figures.paperdraw_studio import (
        _adapt_script_for_sandbox,
        _resolve_base_version_artifacts,
        ensure_initial_history_snapshot,
    )
    from core.figures.workbench_service import load_workbench_figure

    app_paths = AppPaths(root=tmp_path)
    mgr = WorkspaceManager(app_paths)
    meta = mgr.create_workspace(name="AdaptDemo", contest="cumcm", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")])
    ws = mgr.workspace_paths(meta.project_id)

    raw_py = "from pathlib import Path\nWORK = Path(__file__).resolve().parents[1]\nprint(WORK)\n"
    adapted = _adapt_script_for_sandbox(raw_py, ws)
    assert "import os" in adapted
    assert "NMA_WORK_DIR" in adapted
    assert "parents[1]" not in adapted
    compile(adapted, "<sandbox_adapted>", "exec")

    (ws.figures_dir / "fig_a.png").write_bytes(_make_png_bytes())
    (ws.figures_dir / "fig_a.html").write_text("<html><body><div>v1</div></body></html>", encoding="utf-8")
    st = ensure_initial_history_snapshot(ws, "fig_a", app_paths=app_paths)
    base = _resolve_base_version_artifacts(ws, "fig_a", st, base_artist_id="v1")
    assert base["artist_id"] == "v1"
    assert base["png_path"] is not None and base["png_path"].is_file()
    assert base["html_path"] is not None and base["html_path"].is_file()

    wb = load_workbench_figure(ws, meta.project_id, "fig_a", artist_id="v1", config_dir=app_paths.config_dir)
    assert wb["mode"] == "html_live"
    assert "<div>v1</div>" in wb["html_content"]


def test_append_only_history_and_workbench_version_switching(tmp_path: Path) -> None:
    from core.figures.paperdraw_studio import (
        ensure_initial_history_snapshot,
        list_figure_candidates,
        record_workbench_history_version,
        switch_figure_candidate,
    )

    app_paths = AppPaths(root=tmp_path)
    mgr = WorkspaceManager(app_paths)
    meta = mgr.create_workspace(name="HistDemo", contest="cumcm", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")])
    ws = mgr.workspace_paths(meta.project_id)
    png_bytes = _make_png_bytes()
    (ws.figures_dir / "fig_demo.png").write_bytes(png_bytes)
    (ws.figures_dir / "fig_demo.html").write_text(
        "<!doctype html><html><body><div>Version 1 original</div></body></html>",
        encoding="utf-8",
    )

    # First history read preserves installed figure as v1
    st = ensure_initial_history_snapshot(ws, "fig_demo", app_paths=app_paths)
    assert st["selected_candidate"] == "v1"
    assert len(st["candidates"]) == 1

    # Workbench edit appends wb_1 without overwriting v1
    (ws.figures_dir / "fig_demo.html").write_text(
        "<!doctype html><html><body><div>Workbench edited</div></body></html>",
        encoding="utf-8",
    )
    st2 = record_workbench_history_version(ws, "fig_demo", title="示例图", summary="微调标签", app_paths=app_paths)
    ids = [c["artist_id"] for c in st2["candidates"]]
    assert ids[0] == "v1" and len(ids) == 2 and ids[1].startswith("wb_")
    assert st2["selected_candidate"] == ids[1]

    # API list returns both versions with valid preview URLs
    listed = list_figure_candidates(ws, "p_test", "fig_demo")
    assert len(listed["candidates"]) == 2
    assert all("/preview?v=" in c["preview_url"] for c in listed["candidates"])

    # Switching back to v1 restores v1 HTML cleanly while keeping wb_1 in history
    sw = switch_figure_candidate(ws, fig_id="fig_demo", artist_id="v1", app_paths=app_paths)
    assert sw["ok"] is True and sw["selected_candidate"] == "v1"
    assert "Version 1 original" in (ws.figures_dir / "fig_demo.html").read_text(encoding="utf-8")
    assert len(list_figure_candidates(ws, "p_test", "fig_demo")["candidates"]) == 2


def test_parallel_regenerate_endpoints_instruction_and_chat_persistence(tmp_path: Path, monkeypatch) -> None:
    """Verify parallel /regenerate/start, /regenerate/active, non-blocking /candidates/select, and chat_history persistence."""
    import threading
    import time
    from fastapi.testclient import TestClient

    from api.app import create_app
    import api.routes.figures as figures_route
    from core.figures.color_context import resolve_effective_color_context
    from core.figures.studio_prompts import (
        DEFAULT_ARTIST_ROLES,
        build_regenerate_diagram_prompt,
        build_regenerate_matplotlib_prompt,
    )
    from core.workspace.store import WorkspaceStore

    # 1. Verify user instruction + regions injection in both prompts
    color_ctx = resolve_effective_color_context(palette_id="cur_slate_teal", respect_env=False)
    regions = [{"region_label": "左上模块", "x": 15, "y": 20, "width": 30, "height": 25, "note": "字号放大并改浅底"}]
    diag_p = build_regenerate_diagram_prompt(
        role=DEFAULT_ARTIST_ROLES[0],
        topic="测试流程图",
        section="model_formulation",
        caption="测试流程图",
        context_text="测试上下文",
        width_mm=160.0,
        height_mm=100.0,
        color_ctx=color_ctx,
        ver_num=2,
        user_instruction="改成虚线分组留白风格",
        regions=regions,
    )
    assert "改成虚线分组留白风格" in diag_p
    assert "左上模块" in diag_p and "字号放大并改浅底" in diag_p

    mpl_p = build_regenerate_matplotlib_prompt(
        topic="成本敏感性",
        section="validation",
        caption="成本敏感性",
        width_mm=150.0,
        height_mm=90.0,
        color_ctx=color_ctx,
        ver_num=2,
        work_dir_str="/tmp/work",
        user_instruction="改用清爽双列折线图",
        regions=regions,
    )
    assert "改用清爽双列折线图" in mpl_p
    assert "左上模块" in mpl_p

    # 2. Verify concurrent regeneration of 2 figures + active listing + chat persistence
    paths = AppPaths(root=tmp_path)
    app = create_app(app_paths=paths)
    wm = app.state.workspace_manager
    meta = wm.create_workspace(name="并行配图测试", contest="cumcm", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")])
    pid = meta.project_id
    ws = wm.workspace_paths(pid)

    started_gate = threading.Event()
    release_gate = threading.Event()
    seen_calls: list[dict] = []

    def _fake_regen(ws_arg, **kwargs):
        seen_calls.append({"fig_id": kwargs.get("fig_id"), "instruction": kwargs.get("instruction")})
        started_gate.set()
        release_gate.wait(timeout=3.0)
        return {
            "ok": True,
            "fig_id": kwargs["fig_id"],
            "selected_candidate": "v2",
            "version": {"artist_id": "v2", "artist_title": "版本 2 · 重新生成", "model_id": "test-model"},
        }

    monkeypatch.setattr(figures_route, "regenerate_single_figure_version", _fake_regen)
    monkeypatch.setattr(
        figures_route,
        "list_figure_candidates",
        lambda _ws, _pid, fid: {"fig_id": fid, "selected_candidate": "v2", "candidates": [{"artist_id": "v2", "ok": True}]},
    )

    client = TestClient(app)
    r1 = client.post(
        f"/api/workspaces/{pid}/figures/fig_a/regenerate/start",
        json={"topic": "图A", "instruction": "更清爽", "base_artist_id": "v1", "base_label": "版本 1"},
    )
    r2 = client.post(
        f"/api/workspaces/{pid}/figures/fig_b/regenerate/start",
        json={"topic": "图B", "instruction": "更清爽", "record_user_chat": False},
    )
    assert r1.status_code == 200 and r2.status_code == 200
    j1, j2 = r1.json()["job_id"], r2.json()["job_id"]
    assert j1 != j2
    assert started_gate.wait(timeout=2.0)

    active = client.get(f"/api/workspaces/{pid}/figures/regenerate/active")
    assert active.status_code == 200
    active_fids = {j["fig_id"] for j in active.json()["jobs"]}
    assert {"fig_a", "fig_b"}.issubset(active_fids)

    release_gate.set()
    for fid, jid in (("fig_a", j1), ("fig_b", j2)):
        deadline = time.time() + 4.0
        st_data = {}
        while time.time() < deadline:
            st = client.get(f"/api/workspaces/{pid}/figures/{fid}/regenerate/status/{jid}")
            assert st.status_code == 200
            st_data = st.json()
            if st_data["status"] != "running":
                break
            time.sleep(0.05)
        assert st_data["status"] == "done"

    hist = WorkspaceStore(ws).read_chat_history(limit=50)
    user_events = [e for e in hist if e.get("role") == "user" and e.get("event") == "figure_regenerate_request"]
    asst_events = [e for e in hist if e.get("role") == "assistant" and e.get("event") == "figure_regenerate_result"]
    assert len(user_events) == 1 and user_events[0]["message"] == "更清爽"
    assert len(asst_events) == 2 and all(e.get("ok") is True for e in asst_events)
