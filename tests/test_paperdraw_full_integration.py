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
from core.figures.figure_history import list_figure_candidates, switch_figure_candidate
from core.figures.html_export import audit_html_dom_and_norms, find_headless_browser
from core.figures.mechanism_studio import run_mechanism_parallel
from core.figures.palette_engine import save_custom_color_prefs
from core.figures.reference_pool import CONTENT_SHAPE_GRAMMARS
from core.figures.table_studio import render_designed_table
from core.workspace.manager import WorkspaceManager, UploadedFile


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


def test_content_shape_grammars_and_migrated_catalog_endpoints(tmp_path: Path) -> None:
    assert len(CONTENT_SHAPE_GRAMMARS) == 17
    app = create_app(AppPaths(root=tmp_path))
    client = TestClient(app)
    r = client.get("/api/figures/catalog?include_scenes=false")
    assert r.status_code == 200
    body = r.json()
    assert "reference_pool" not in body
    assert body["counts"]["flowcharts"] == 258
    assert body["counts"]["charts"] == 1965
    flow_ids = {t["id"] for t in body["flowcharts"]}
    assert "flow-m001" in flow_ids and "flow-m172" in flow_ids
    chart_ids = {c["id"] for c in body["charts"]}
    for i in (93, 94, 95, 96, 98, 100, 101):
        assert f"flow-s{i:03d}" in flow_ids
    assert "sci_1715_spatial_map_network" in chart_ids
    assert "sci_1716_mechanism_donut" in chart_ids


def test_figkit_vector_export_and_icons_catalog_markdown(tmp_path: Path) -> None:
    from core.figures.palette_engine import render_icons_catalog_markdown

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

    icons_md = render_icons_catalog_markdown()
    assert "120 枚" in icons_md and "`memo`" in icons_md and "`database`" in icons_md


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

    # 2) Display Planner (zero repeated chart forms + ICONS_GUIDE.md staging + style-first roadmap rules)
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
    assert (ws.figures_dir / "_template_refs" / "ICONS_GUIDE.md").is_file()
    recipes_txt = (ws.figures_dir / "_template_refs" / "RECIPES_FOR_THIS_PAPER.md").read_text(encoding="utf-8")
    assert "模板充当画风与排版语言" in recipes_txt and "ICONS_GUIDE.md" in recipes_txt
    sec = get_planned_form_spec(ws, "fig_exp_1", variant="second")
    assert sec is not None and sec["variant"] == "second"

    # 3) Mechanism dual-vector parallel draw + candidate switch round-trip
    sample_html = (
        "<!doctype html><html><head><meta charset='utf-8'/><style>"
        "@page { size: 160mm 96mm; margin: 0; }"
        "body { width: 160mm; height: 96mm; margin: 0; padding: 10px; box-sizing: border-box; font-family: sans-serif; background: #fff; }"
        ".box { border: 1.5px solid var(--c1, #1d4e89); background: var(--c1-soft, #eff6ff); padding: 12px; border-radius: 8px; font-size: 13px; color: var(--c1-ink, #0f172a); }"
        "</style></head><body><div class='box' data-edit='card'>物理机理剖面示意图示例</div></body></html>"
    )
    draw_res = run_mechanism_parallel(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech",
        topic="测试机理图",
        artist_executor=lambda _role, _prompt, _adir: sample_html,
    )
    assert draw_res["ok"] is True
    listed = list_figure_candidates(ws, meta.project_id, "fig_mech")
    assert len(listed["candidates"]) >= 1
    assert listed["states_by_artist"]["artist_1"][0]["state"] == 1
    sw = switch_figure_candidate(ws, fig_id="fig_mech", artist_id=listed["candidates"][0]["artist_id"], app_paths=app_paths)
    assert sw["ok"] is True


def test_layout_renamed_catalog_and_removable_shell_metadata() -> None:
    from core.figures.figure_match import get_template_by_id, load_templates

    tpls = load_templates()
    assert len(tpls) == 258
    titles = [t["title"] for t in tpls]
    assert len(set(titles)) == 258
    assert all(t.get("layout_pattern") and t.get("visual_style") for t in tpls)
    m042 = get_template_by_id("flow-m042")
    assert m042 is not None
    assert m042.get("removable_shell") is True
    assert "显示器" in str(m042.get("shell_note") or "")


def test_vision_capability_detection() -> None:
    from core.figures.mechanism_studio import _model_id_supports_vision

    assert _model_id_supports_vision("deepseek-flash") is True
    assert _model_id_supports_vision("deepseek-coder") is False
    assert _model_id_supports_vision("deepseek-vl-2") is True
    assert _model_id_supports_vision("claude-sonnet-4-5") is True
    assert _model_id_supports_vision("gpt-4o") is True


def test_sandbox_script_adaptation_and_base_artifact_resolution(tmp_path: Path) -> None:
    from core.figures.figure_history import ensure_initial_history_snapshot
    from core.figures.figure_regen import (
        _adapt_script_for_sandbox,
        _resolve_base_version_artifacts,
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
        build_regenerate_diagram_prompt,
        build_regenerate_matplotlib_prompt,
    )
    from core.workspace.store import WorkspaceStore

    # 1. Verify user instruction + regions + style-first template injection in both prompts
    color_ctx = resolve_effective_color_context(palette_id="cur_slate_teal", respect_env=False)
    regions = [{"region_label": "左上模块", "x": 15, "y": 20, "width": 30, "height": 25, "note": "字号放大并改浅底"}]
    diag_p = build_regenerate_diagram_prompt(
        topic="测试流程图",
        section="model_formulation",
        caption="测试流程图",
        context_text="测试上下文",
        width_mm=160.0,
        height_mm=100.0,
        color_ctx=color_ctx,
        ver_num=2,
        template_meta={
            "id": "flow-m042",
            "title": "非对称双栏与四角辐射闭环枢纽 · 拟物窗口卡片风",
            "layout_pattern": "非对称双栏枢纽",
            "visual_style": "绘本插画拟物风",
            "shell_note": "外层显示器与窗口标题栏为可选拟物外壳，改写时可整体剥离",
        },
        has_template_base_html=True,
        has_icons_guide=True,
        user_instruction="改成虚线分组留白风格",
        regions=regions,
    )
    assert "改成虚线分组留白风格" in diag_p
    assert "左上模块" in diag_p and "字号放大并改浅底" in diag_p
    assert "STYLE LOCKED, BOX COUNT FREE" in diag_p and "ICONS_GUIDE.md" in diag_p and "显示器" in diag_p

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


def test_diagram_regenerate_rotates_layout_style_and_avoids_reskinning_old_dom(
    tmp_path: Path, monkeypatch
) -> None:
    """Plain regeneration must rotate across diverse layout+style templates and omit current_source.html."""
    import shutil
    from core.figures.color_context import resolve_effective_color_context
    from core.figures.figure_match import load_templates
    import core.figures.figure_regen as fr
    from core.figures.studio_prompts import build_regenerate_diagram_prompt
    from core.contracts.schemas import ModelProfile

    all_tpls = load_templates()
    tpl_by_id = {str(t["id"]): t for t in all_tpls}
    assert "flow-c039" in tpl_by_id

    # 1. Consecutive plain regenerations rotate template_id, layout_pattern, AND visual_style,
    #    even if a stale client echoes back the already-used template_id.
    existing = [{"artist_id": "v1", "ok": True, "template_id": "flow-c039"}]
    state = {"reference_template_id": "flow-c039"}
    picked_ids = ["flow-c039"]
    picked_pats = [tpl_by_id["flow-c039"]["layout_pattern"]]
    picked_stys = [tpl_by_id["flow-c039"]["visual_style"]]

    for v in range(2, 6):
        tid, meta, explicit_new = fr._pick_fresh_regen_template(
            all_tpls,
            existing,
            state,
            section="problem_analysis",
            topic="全篇建模与求解技术路线",
            caption="四问递进建模与故障诊断技术路线",
            instruction="",
            seed=f"ws_test:fig_roadmap:v{v}",
            explicit_template_id="flow-c039",  # simulate stale frontend echo
            has_user_edit_intent=False,
        )
        assert tid and tid not in picked_ids and meta is not None
        assert explicit_new is False
        assert meta["layout_pattern"] not in picked_pats
        assert meta["visual_style"] not in picked_stys
        picked_ids.append(tid)
        picked_pats.append(meta["layout_pattern"])
        picked_stys.append(meta["visual_style"])
        existing.append({"artist_id": f"v{v}", "ok": True, "template_id": tid})
        state["reference_template_id"] = tid

    # 2. Explicit brand-new template from Atlas is honored strictly
    exp_tid, exp_meta, exp_new = fr._pick_fresh_regen_template(
        all_tpls,
        [{"artist_id": "v1", "ok": True, "template_id": "flow-c039"}],
        {"reference_template_id": "flow-c039"},
        section="problem_analysis",
        topic="全篇建模与求解技术路线",
        caption="技术路线",
        instruction="",
        seed="ws_test:fig_roadmap:v2",
        explicit_template_id="flow-m038",
        has_user_edit_intent=False,
    )
    assert exp_tid == "flow-m038" and exp_meta is not None and exp_new is True

    # 3. Fresh redesign prompt builds from template_base.html without instructing to copy current_source.html
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", respect_env=False)
    fresh_prompt = build_regenerate_diagram_prompt(
        topic="全篇技术路线",
        section="problem_analysis",
        caption="技术路线",
        context_text="Q1-Q4 建模内容",
        width_mm=160.0,
        height_mm=110.0,
        color_ctx=color_ctx,
        ver_num=2,
        has_current_png=False,
        has_current_html=False,
        template_meta=tpl_by_id["flow-m038"],
        has_template_base_html=True,
        has_icons_guide=True,
        fresh_redesign=True,
    )
    assert "TRUE REDESIGN FROM THIS TEMPLATE'S TOPOLOGY" in fresh_prompt
    assert "current_source.html" not in fresh_prompt
    assert "STYLE LOCKED, BOX COUNT FREE" in fresh_prompt

    # 4. End-to-end staging check: plain regenerate omits current_source.html & current_before.png,
    #    while targeted edit stages both so user instructions can edit surgically.
    paths = AppPaths(root=tmp_path)
    from core.workspace.manager import WorkspaceManager
    wm = WorkspaceManager(paths)
    meta_ws = wm.create_workspace(
        name="重生成分流测试",
        contest="cumcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem")],
    )
    ws = wm.workspace_paths(meta_ws.project_id)
    ws.figures_dir.mkdir(parents=True, exist_ok=True)

    # Seed an initial v1 HTML flowchart with a valid tiny PDF
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page(width=453.5, height=300.0)
    page.insert_text((40, 60), "Q1 Q2 Q3 Q4", fontsize=12)
    doc.save(str(ws.figures_dir / "fig_roadmap.pdf"))
    page.get_pixmap(dpi=150).save(str(ws.figures_dir / "fig_roadmap.png"))
    doc.close()
    (ws.figures_dir / "fig_roadmap.html").write_text(
        "<!doctype html><html><body><div class='fig'>old v1 dom</div></body></html>",
        encoding="utf-8",
    )
    (ws.figures_registry_json).write_text(
        '{"schema_version":1,"figures":{"fig_roadmap":{"fig_id":"fig_roadmap","title":"全篇技术路线","track":"html_katex","reference_template_id":"flow-c039"}}}',
        encoding="utf-8",
    )

    observed_runs: list[dict] = []

    def _fake_artist_turn(**kwargs):
        wdir: Path = kwargs["wdir"]
        observed_runs.append(
            {
                "has_cur_html": (wdir / "current_source.html").is_file(),
                "has_cur_png": (wdir / "current_before.png").is_file(),
                "has_tpl_base": (wdir / "template_base.html").is_file(),
                "prompt": kwargs["prompt"],
            }
        )
        shutil.copy2(ws.figures_dir / "fig_roadmap.pdf", wdir / "picture.pdf")
        shutil.copy2(ws.figures_dir / "fig_roadmap.png", wdir / "picture.png")
        (wdir / "picture.html").write_text("<!doctype html><html><body><div class='fig'>new</div></body></html>", encoding="utf-8")
        return {
            "ok": True,
            "model_id": "test-model",
            "geom": {"ok": True, "width_mm": 160.0, "height_mm": 108.0, "min_font_pt": 9.0, "drawing_count": 48, "issues": []},
            "dom_audit": {"issues": []},
            "stray_numbers": [],
            "ast_issues": [],
        }

    monkeypatch.setattr(fr, "_run_persistent_artist_turn", _fake_artist_turn)
    monkeypatch.setattr(fr, "_refresh_regenerated_figure_vision", lambda _ws, _ap, _fid, inst: inst)

    profile = ModelProfile()
    # (a) Plain regenerate (even if stale flow-c039 passed) -> fresh redesign, NO old HTML/PNG staged!
    res_v2 = fr.regenerate_single_figure_version(
        ws,
        app_paths=paths,
        fig_id="fig_roadmap",
        topic="全篇建模与求解技术路线",
        section="problem_analysis",
        caption="四问递进建模技术路线",
        reference_template_id="flow-c039",
        profile=profile,
        api_key="test-key",
    )
    assert res_v2["ok"] is True
    assert res_v2["version"]["template_id"] != "flow-c039"
    assert res_v2["version"]["emphasis"] == "template_style_regen"
    assert "·" in res_v2["version"]["artist_title"]
    assert observed_runs[0]["has_tpl_base"] is True
    assert observed_runs[0]["has_cur_html"] is False
    assert observed_runs[0]["has_cur_png"] is False

    # (b) Targeted edit with instruction -> stages current_source.html & current_before.png
    res_v3 = fr.regenerate_single_figure_version(
        ws,
        app_paths=paths,
        fig_id="fig_roadmap",
        topic="全篇建模与求解技术路线",
        section="problem_analysis",
        caption="四问递进建模技术路线",
        instruction="把左上角模块字号调大并加粗",
        profile=profile,
        api_key="test-key",
    )
    assert res_v3["ok"] is True
    assert res_v3["version"]["emphasis"] == "targeted_edit_regen"
    assert "定向优化" in res_v3["version"]["artist_title"]
    assert observed_runs[1]["has_cur_html"] is True
    assert observed_runs[1]["has_cur_png"] is True


def test_unified_chart_selector_legacy_upgrade_and_matplotlib_regen_rotation(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """Verify (1) unified selector syncs family caps + upgrades legacy atlas_py shortcuts + drops legacy recipes noise,
    and (2) Matplotlib plain regeneration prioritizes second_chart_id then rotates distinct sub-archetypes without reskinning."""
    import json
    import shutil

    from core.contracts.app_paths import AppPaths
    from core.contracts.schemas import ModelProfile
    from core.figures.display_planner import _enrich_planned_figures
    from core.figures.figure_match import chart_sub_archetype, get_chart_by_id
    import core.figures.figure_regen as fr
    from core.figures.plan_contract import plan_and_prefetch_figures, save_figure_plan
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.figure_studio_tools import handle_pick_figure_template
    from core.workspace.manager import UploadedFile, WorkspaceManager

    paths = AppPaths(root=tmp_path)
    wm = WorkspaceManager(paths)
    meta_ws = wm.create_workspace(
        name="数据图选型与换型测试",
        contest="cumcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem")],
    )
    ws = wm.workspace_paths(meta_ws.project_id)

    # 1) Legacy generic atlas_py IDs passed explicitly into planner/plan_contract upgrade to sci_topjournal_1to1
    legacy_specs = [
        {
            "fig_id": "fig_q1",
            "kind": "experiment",
            "track": "matplotlib",
            "family": "折线趋势",
            "matched_chart_id": "annotated_line",
            "title": "温度随时间演化曲线",
            "keywords": "温度 曲线 趋势 演化 时序 line curve",
        },
        {
            "fig_id": "fig_q2",
            "kind": "experiment",
            "track": "matplotlib",
            "family": "折线趋势",
            "matched_chart_id": "profiles",
            "title": "径向剖面多时刻曲线",
            "keywords": "径向 剖面 曲线 含水率 timeseries profile",
        },
        {
            "fig_id": "fig_q3",
            "kind": "experiment",
            "track": "matplotlib",
            "family": "矩阵关系",
            "matched_chart_id": "dual_heatmap",
            "title": "温度与含水率双变量热力图",
            "keywords": "热力图 矩阵 温度 含水率 heatmap",
        },
        {
            "fig_id": "fig_q4",
            "kind": "experiment",
            "track": "matplotlib",
            "family": "分类对比",
            "matched_chart_id": "faceted_bars",
            "title": "多方案分面柱状对比",
            "keywords": "分组 柱状 对比 显著性 bar compare",
        },
        {
            "fig_id": "fig_custom_hero",
            "kind": "experiment",
            "track": "matplotlib",
            "panel_spec": "single",
            "matched_chart_id": "custom",
            "title": "自定义二维连续相图",
        },
    ]
    dp_res = _enrich_planned_figures(legacy_specs, full_w=160.0, seed_prefix="sync_test")
    pc_plan = plan_and_prefetch_figures(ws, specs=legacy_specs, palette_id="cur_npg", cmap_id="parula")
    pc_res = pc_plan["figures"]

    # Both entrypoints agree on legacy upgrades, custom preservation, and zero legacy recommended_recipes noise
    for entry in dp_res[:4]:
        ch = get_chart_by_id(entry["matched_chart_id"])
        assert ch is not None and ch.get("source_group") == "sci_topjournal_1to1", (
            f"Expected legacy shortcut {entry.get('upgraded_from_legacy_chart_id')} to upgrade to sci_*, got {entry['matched_chart_id']}"
        )
        assert entry.get("upgraded_from_legacy_chart_id")
    assert dp_res[4]["matched_chart_id"] == "custom"
    assert pc_res[4]["matched_chart_id"] == "custom"
    assert all("recommended_recipes" not in e for e in pc_res)

    # Space-family cap synced in plan_and_prefetch_figures too (6 spatial queries -> <=3 空间与3D场)
    spatial_specs = [
        {
            "fig_id": f"fig_sp_{i}",
            "track": "matplotlib",
            "title": f"温度含水率二维连续场等高线分布 {i}",
            "keywords": "contourf 连续场 空间分布 等高线 热力图",
        }
        for i in range(1, 7)
    ]
    sp_plan = plan_and_prefetch_figures(ws, specs=spatial_specs, palette_id="cur_npg", cmap_id="parula")
    sp_fams = [e.get("matched_chart_family") for e in sp_plan["figures"]]
    assert sp_fams.count("空间与3D场") <= 3

    # handle_pick_figure_template default match mode no longer returns legacy "recipes" noise
    ctx = MCPBridgeContext(unit="U4", workspace_root=ws.root, app_paths=paths)
    matched = handle_pick_figure_template(ctx, {"scene": "chart", "keywords": "成本结构 堆叠对比", "top_k": 3})
    assert matched["ok"] is True
    assert "recipes" not in matched
    assert len(matched["chart_catalog"]) == 3

    # 2) Matplotlib data-figure single-figure regeneration: second_chart_id -> fresh rotation -> explicit -> targeted edit
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page(width=453.5, height=270.0)
    page.insert_text((36, 54), "Verified data plot v1", fontsize=11)
    doc.save(str(ws.figures_dir / "fig_cost.pdf"))
    page.get_pixmap(dpi=150).save(str(ws.figures_dir / "fig_cost.png"))
    doc.close()
    (ws.figures_dir / "gen_fig_cost.py").write_text(
        "import os\nfrom pathlib import Path\nprint('data loader')\n",
        encoding="utf-8",
    )
    (ws.figures_registry_json).write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": {
                    "fig_cost": {
                        "fig_id": "fig_cost",
                        "title": "多方案成本构成与敏感性对比",
                        "track": "matplotlib",
                        "src_path": "work/figures/gen_fig_cost.py",
                        "template_id": "sci_001_heatmap_line_curve",
                    }
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    save_figure_plan(
        ws,
        {
            "palette_id": "cur_npg",
            "cmap_id": "parula",
            "figures": [
                {
                    "fig_id": "fig_cost",
                    "kind": "experiment",
                    "track": "matplotlib",
                    "family": "分类对比",
                    "keywords": "成本结构 堆叠 对比 敏感性 stacked bar comparison",
                    "matched_chart_id": "sci_001_heatmap_line_curve",
                    "second_chart_id": "rc_094_sensitivity",
                    "second": {
                        "chart_type": "双向龙卷风敏感性分解",
                        "design_note": "改用正负扰动排序龙卷风展示关键驱动因素",
                    },
                }
            ],
        },
    )

    observed_mpl: list[dict] = []

    def _fake_mpl_turn(**kwargs):
        wdir: Path = kwargs["wdir"]
        observed_mpl.append(
            {
                "has_base_py": (wdir / "base_draft.py").is_file(),
                "has_cur_png": (wdir / "current_before.png").is_file(),
                "has_tpl_ref": (wdir / "chart_template_ref.py").is_file(),
                "prompt": kwargs["prompt"],
            }
        )
        shutil.copy2(ws.figures_dir / "fig_cost.pdf", wdir / "picture.pdf")
        shutil.copy2(ws.figures_dir / "fig_cost.png", wdir / "picture.png")
        (wdir / "plot.py").write_text("import matplotlib.pyplot as plt\n", encoding="utf-8")
        return {"ok": True, "model_id": "test-model"}

    monkeypatch.setattr(fr, "_run_persistent_artist_turn", _fake_mpl_turn)
    monkeypatch.setattr(fr, "_refresh_regenerated_figure_vision", lambda _ws, _ap, _fid, inst: inst)

    profile = ModelProfile()

    # (a) First plain regenerate (even with stale v1 ID echoed) -> uses pre-planned second_chart_id (rc_094_sensitivity)
    r_v2 = fr.regenerate_single_figure_version(
        ws,
        app_paths=paths,
        fig_id="fig_cost",
        topic="多方案成本构成与敏感性对比",
        section="validation",
        caption="多方案成本构成与敏感性对比",
        reference_template_id="sci_001_heatmap_line_curve",
        profile=profile,
        api_key="test-key",
    )
    assert r_v2["ok"] is True
    assert r_v2["version"]["chart_id"] == "rc_094_sensitivity"
    assert r_v2["version"]["emphasis"] == "chart_form_regen"
    assert observed_mpl[0]["has_base_py"] is True
    assert observed_mpl[0]["has_tpl_ref"] is True
    assert observed_mpl[0]["has_cur_png"] is False
    assert "双向龙卷风敏感性分解" in observed_mpl[0]["prompt"]
    assert "MANDATORY NEW VISUAL FORM" in observed_mpl[0]["prompt"]

    # (b) Second plain regenerate (even with stale v2 ID echoed) -> rotates to a 3rd distinct chart & sub-archetype
    r_v3 = fr.regenerate_single_figure_version(
        ws,
        app_paths=paths,
        fig_id="fig_cost",
        topic="多方案成本构成与敏感性对比",
        section="validation",
        caption="多方案成本构成与敏感性对比",
        reference_template_id="rc_094_sensitivity",
        profile=profile,
        api_key="test-key",
    )
    assert r_v3["ok"] is True
    cid_v3 = r_v3["version"]["chart_id"]
    assert cid_v3 and cid_v3 not in {"sci_001_heatmap_line_curve", "rc_094_sensitivity"}
    sub_v3 = chart_sub_archetype(get_chart_by_id(cid_v3))
    assert sub_v3 not in {
        chart_sub_archetype(get_chart_by_id("sci_001_heatmap_line_curve")),
        chart_sub_archetype(get_chart_by_id("rc_094_sensitivity")),
    }
    assert observed_mpl[1]["has_tpl_ref"] is True
    assert observed_mpl[1]["has_cur_png"] is False

    # (c) Explicit brand-new chart template dragged from Atlas -> strictly honored in fresh redesign mode
    r_v4 = fr.regenerate_single_figure_version(
        ws,
        app_paths=paths,
        fig_id="fig_cost",
        topic="多方案成本构成与敏感性对比",
        section="validation",
        caption="多方案成本构成与敏感性对比",
        reference_template_id="raincloud",
        profile=profile,
        api_key="test-key",
    )
    assert r_v4["ok"] is True
    assert r_v4["version"]["chart_id"] == "raincloud"
    assert r_v4["version"]["emphasis"] == "chart_form_regen"
    assert observed_mpl[2]["has_tpl_ref"] is True
    assert observed_mpl[2]["has_cur_png"] is False

    # (d) Targeted edit with user instruction -> stages current_before.png & base_draft.py for surgical edit
    r_v5 = fr.regenerate_single_figure_version(
        ws,
        app_paths=paths,
        fig_id="fig_cost",
        topic="多方案成本构成与敏感性对比",
        section="validation",
        caption="多方案成本构成与敏感性对比",
        instruction="把 y 轴刻度改为百分比并放大图例",
        profile=profile,
        api_key="test-key",
    )
    assert r_v5["ok"] is True
    assert r_v5["version"]["emphasis"] == "targeted_edit_regen"
    assert "定向优化" in r_v5["version"]["artist_title"]
    assert observed_mpl[3]["has_base_py"] is True
    assert observed_mpl[3]["has_cur_png"] is True
    assert "把 y 轴刻度改为百分比并放大图例" in observed_mpl[3]["prompt"]


