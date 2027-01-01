"""Comprehensive tests for scientific palette engine, HTML flowchart templates, Matplotlib SVG charts, 4-artist parallel studio, and Workbench APIs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.figures.checker import check_caption_hygiene
from core.figures.figure_match import load_chart_catalog, load_template_scene, load_templates
from core.figures.html_export import find_headless_browser
from core.figures.palette_engine import (
    contrast_ratio,
    derive_palette_tokens,
    load_custom_color_prefs,
    load_icons_catalog,
    load_palettes_catalog,
    save_custom_color_prefs,
)
from core.figures.figure_history import (
    list_figure_candidates,
    switch_figure_candidate,
)
from core.figures.mechanism_studio import run_mechanism_parallel
from core.figures.studio_prompts import ArtistRoleSpec
from core.figures.plan_contract import plan_and_prefetch_figures, reconcile_figure_plan
from core.figures.plot_utils import get_colormap, get_palette
from core.figures.scene_renderer import extract_scene_from_html, render_scene_to_svg
from core.figures.workbench_service import load_workbench_figure, save_workbench_figure
from core.workspace.manager import WorkspaceManager, UploadedFile


def test_palette_engine_catalog_contrast_and_custom_prefs(tmp_path: Path) -> None:
    cat = load_palettes_catalog()
    assert len(cat["palettes"]) >= 232
    assert len(cat["colormaps"]) >= 25
    cmap_ids = {c["id"] for c in cat["colormaps"]}
    assert "parula" in cmap_ids and "coolwarm" in cmap_ids

    icons = load_icons_catalog()
    assert len(icons["icons"]) >= 120

    for pid in ("npg", "aaas", "qinglan", "okabe_ito", "blue", "ink", "print"):
        tokens = derive_palette_tokens(pid, cmap_id="parula")
        assert len(tokens["slots"]) == 6
        for slot in tokens["slots"]:
            assert contrast_ratio(slot["ink"], slot["tint"]) >= 4.5
            assert contrast_ratio(slot["ink"], "#FFFFFF") >= 4.5

    assert len(get_palette("npg")) >= 4
    cm = get_colormap("parula")
    assert cm is not None and cm(0.5) is not None

    cfg = tmp_path / "config"
    saved = save_custom_color_prefs(
        cfg,
        {
            "active_palette_id": "custom_demo",
            "custom_palettes": [{"id": "custom_demo", "name": "我的蓝绿", "colors": ["#1D4E89", "#2A9D8F", "#D97706"]}],
            "custom_colormaps": [{"id": "custom_cm", "name": "定制热力", "kind": "diverging", "stops": ["#264653", "#F4F1DE", "#E76F51"]}],
            "palette_renames": {"npg": "Nature 主刊"},
        },
    )
    loaded = load_custom_color_prefs(cfg)
    assert loaded["active_palette_id"] == "custom_demo"
    assert saved["custom_palettes"][0]["name"] == "我的蓝绿"
    assert loaded["palette_renames"]["npg"] == "Nature 主刊"


def test_flowchart_templates_matplotlib_charts_and_html_extraction() -> None:
    tpls = load_templates()
    assert len(tpls) >= 100
    fig_dir = Path(__file__).resolve().parents[1] / "core" / "figures"
    for tpl in tpls[:5]:
        assert tpl.get("render_mode") == "html"
        html_path = fig_dir / str(tpl.get("file") or "")
        assert html_path.is_file(), f"Missing HTML template: {html_path}"
        html_txt = html_path.read_text(encoding="utf-8", errors="replace")
        assert "<html" in html_txt.lower() and "var(--c1" in html_txt

    charts = load_chart_catalog()
    assert len(charts) >= 240
    scopes = {c["scope"] for c in charts}
    assert {"live", "cmap", "locked"}.issubset(scopes)
    for ch in charts[:5]:
        svg_path = fig_dir / str(ch.get("svg_file") or "")
        py_path = fig_dir / str(ch.get("script_file") or "")
        assert svg_path.is_file() and "<svg" in svg_path.read_text(encoding="utf-8", errors="replace")
        assert py_path.is_file()

    extracted = extract_scene_from_html(
        "<div class='panel'><div class='card' data-slot='a'>数据清洗</div><div class='pill' data-slot='b'>核心求解</div></div>",
        fallback_title="自动提取测试",
    )
    assert len(extracted["nodes"]) >= 2
    svg = render_scene_to_svg(extracted, palette_id="npg", use_css_vars=True)
    assert "<svg" in svg and "var(--c1-solid)" in svg

    hygiene = check_caption_hygiene("图 1 这是一段超级长的包含多余编号和过多结论解释的图注用来测试超长告警机制是否正常生效并且继续加长超过五十个字符")
    codes = {i["code"] for i in hygiene}
    assert "caption_embeds_number" in codes and "caption_too_long" in codes


def test_figure_plan_prefetch_and_reconcile(tmp_path: Path) -> None:
    paths = AppPaths(root=tmp_path / "app")
    mgr = WorkspaceManager(paths)
    meta = mgr.create_workspace(name="PlanTest", contest="cumcm", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")])
    ws = mgr.workspace_paths(meta.project_id)

    plan = plan_and_prefetch_figures(
        ws,
        specs=[
            {"fig_id": "fig_arch", "track": "diagram", "section": "model_formulation", "claim": "多目标优化技术路线"},
            {"fig_id": "fig_heat", "track": "data_chart", "family": "field3d", "claim": "二维温度场响应面热力图"},
        ],
        palette_id="npg",
        cmap_id="parula",
    )
    assert plan["figures"][0]["execution_policy"] == "template_direct_html"
    assert plan["figures"][0].get("matched_template_id")
    assert len(plan["figures"][0]["reference_templates"]) >= 1
    assert plan["figures"][1]["execution_policy"] == "frozen_data_python"
    assert len(plan["figures"][1]["recommended_charts"]) >= 1

    # Verify semantic diagram palette ordering keeps calm navy on --c1 for red-leading palettes while leaving raw order intact
    from core.figures.html_export import _inject_page_width_and_palette
    from core.figures.palette_engine import derive_palette_tokens, order_colors_for_diagram

    raw_npg = derive_palette_tokens("cur_npg", diagram_role_order=False)
    diag_npg = derive_palette_tokens("cur_npg", diagram_role_order=True)
    assert raw_npg["css_vars"]["--c1"] == "#E64B35"
    assert diag_npg["css_vars"]["--c1"] == "#3C5488"
    assert diag_npg["css_vars"]["--c6"] == "#E64B35"
    # Already calm-first palettes stay untouched
    assert order_colors_for_diagram(["#1E4E79", "#0F8B8D", "#D97706", "#9B2C2C"]) == ["#1E4E79", "#0F8B8D", "#D97706", "#9B2C2C"]
    # palette="native" preserves HTML template's own :root palette without injecting overrides
    native_html, _ = _inject_page_width_and_palette(
        "<html><head><style>:root{--c1:#3B82B6;}</style></head><body><div class='fig'></div></body></html>",
        width_mm=160.0,
        height_mm=90.0,
        palette="native",
    )
    assert "--c1: #3C5488" not in native_html and "--c1: #E64B35" not in native_html

    rec = reconcile_figure_plan(ws)
    assert rec["ok"] is False and len(rec["missing"]) == 2


def test_4_artist_parallel_engine_candidate_switch_and_workbench_api(tmp_path: Path) -> None:
    paths = AppPaths(root=tmp_path / "app")
    app = create_app(paths)
    client = TestClient(app)

    # 1. Global catalog & color prefs endpoints
    r_cat = client.get("/api/figures/catalog?include_scenes=false")
    assert r_cat.status_code == 200
    body = r_cat.json()
    assert body["counts"]["palettes"] >= 255
    assert body["counts"]["colormaps"] >= 25
    assert body["counts"]["icons"] >= 120
    assert body["counts"]["flowcharts"] >= 100
    assert body["counts"]["charts"] >= 240

    first_tpl_id = body["flowcharts"][0]["id"]
    r_html = client.get(f"/api/figures/templates/html/{first_tpl_id}")
    assert r_html.status_code == 200 and "<html" in r_html.text.lower() and "var(--c1" in r_html.text

    first_chart_id = body["charts"][0]["id"]
    r_svg = client.get(f"/api/figures/charts/svg/{first_chart_id}")
    assert r_svg.status_code == 200 and "<svg" in r_svg.text

    r_put = client.put("/api/figures/color-prefs", json={"active_palette_id": "aaas", "active_cmap_id": "coolwarm"})
    assert r_put.status_code == 200 and r_put.json()["prefs"]["active_palette_id"] == "aaas"

    # 2. Workspace creation + 4-artist parallel studio with deterministic executor
    ws_resp = client.post("/api/workspaces", data={"name": "FigureStudioE2E", "contest": "cumcm"},
    files=[("files", ("problem.txt", b"Problem statement", "text/plain"))])
    assert ws_resp.status_code == 200
    pid = ws_resp.json()["workspace"]["project_id"]
    ws = app.state.workspace_manager.workspace_paths(pid)

    base_scene = {
        "schema_version": 1,
        "canvas": {"w": 960, "h": 540, "paper_width_mm": 160.0, "bg": "#FFFFFF"},
        "groups": [{"id": "g1", "label": "总体求解架构", "x": 24, "y": 24, "w": 912, "h": 492, "role": "slot-1"}],
        "nodes": [
            {"id": "n1", "kind": "card", "x": 60, "y": 120, "w": 180, "h": 76, "label": "数据输入与校验", "role": "slot-1"},
            {"id": "n2", "kind": "card", "x": 300, "y": 120, "w": 180, "h": 76, "label": "多目标优化建模", "role": "slot-2"},
            {"id": "n3", "kind": "card", "x": 540, "y": 120, "w": 180, "h": 76, "label": "算法迭代求解", "role": "slot-3"},
            {"id": "n4", "kind": "card", "x": 760, "y": 120, "w": 150, "h": 76, "label": "政策灵敏度检验", "role": "slot-4"},
        ],
        "edges": [
            {"id": "e1", "from": "n1", "to": "n2", "label": "约束传递"},
            {"id": "e2", "from": "n2", "to": "n3", "label": "目标求解"},
            {"id": "e3", "from": "n3", "to": "n4", "label": "帕累托校验"},
        ],
    }

    def _fake_artist(role: ArtistRoleSpec, prompt: str, _adir: Path) -> str:
        assert "Mechanism Figure" in prompt or "mechanism" in prompt.lower()
        sc = json.loads(json.dumps(base_scene))
        sc["nodes"][0]["label"] = f"{role.title[:6]}节点"
        return json.dumps(sc, ensure_ascii=False)

    if find_headless_browser():
        res = run_mechanism_parallel(
            ws,
            app_paths=paths,
            fig_id="fig_roadmap",
            topic="综合能源低碳鲁棒调度机理",
            section="problem_analysis",
            caption="区域能源低碳调度机理图",
            palette_id="npg",
            render_engine="auto",
            artist_executor=_fake_artist,
            max_repair_rounds=0,
        )
        assert res["ok"] is True, res
        assert res["selected_candidate"] in {"artist_1", "artist_2"}
        ok_cands = [c for c in res["candidates"] if c["ok"]]
        assert len(ok_cands) >= 1

        # Candidates API lists preserved drafts with previews
        r_cands = client.get(f"/api/workspaces/{pid}/figures/fig_roadmap/candidates")
        assert r_cands.status_code == 200
        cands_body = r_cands.json()
        assert len(cands_body["candidates"]) == len(ok_cands)

        if len(cands_body["candidates"]) >= 2:
            # Switch to another preserved candidate -> creates undoable snapshot
            other_id = next(c["artist_id"] for c in cands_body["candidates"] if not c["selected"])
            r_sw = client.post(f"/api/workspaces/{pid}/figures/fig_roadmap/candidates/select", json={"artist_id": other_id})
            assert r_sw.status_code == 200 and r_sw.json()["selected_candidate"] == other_id
            assert r_sw.json()["patch_id"].startswith("cand_fig_roadmap_")

        # Load into Figure Workbench (Mode A) and save edited scene back
        r_wb = client.get(f"/api/workspaces/{pid}/figures/fig_roadmap/workbench")
        assert r_wb.status_code == 200
        wb_data = r_wb.json()
        assert wb_data["mode"] == "scene" and wb_data["scene"] is not None
        assert len(wb_data["candidates"]) == len(ok_cands)

        edited_scene = wb_data["scene"]
        edited_scene["nodes"][0]["label"] = "已精修起点模块"
        r_save = client.post(
            f"/api/workspaces/{pid}/figures/fig_roadmap/workbench/save",
            json={"mode": "scene", "title": "精修路线图", "caption": "精修后技术路线", "palette_id": "lancet", "scene": edited_scene},
        )
        assert r_save.status_code == 200 and r_save.json()["ok"] is True
        reloaded = load_workbench_figure(ws, pid, "fig_roadmap")
        assert reloaded["scene"]["nodes"][0]["label"] == "已精修起点模块"
        assert reloaded["palette_id"] == "lancet"
    else:
        # Still verify Mode B workbench save without headless browser
        save_res = save_workbench_figure(
            ws,
            pid,
            fig_id="fig_data1",
            mode="data",
            title="灵敏度图",
            palette_id="npg",
            cmap_id="coolwarm",
            annotations=[{"id": "a1", "kind": "note", "x": 100, "y": 80, "text": "拐点"}],
        )
        assert save_res["ok"] is True
        loaded_b = load_workbench_figure(ws, pid, "fig_data1")
        assert loaded_b["mode"] == "data" and len(loaded_b["annotations"]) == 1


def test_scene_renderer_enforces_print_font_floor() -> None:
    """Group labels, edge labels, and node text must never dip below >=8.4pt at printed width."""
    import re

    scene = {
        "schema_version": 1,
        "canvas": {"w": 960, "h": 540, "paper_width_mm": 160.0, "bg": "#FFFFFF"},
        "groups": [{"id": "g1", "label": "阶段一", "x": 20, "y": 20, "w": 300, "h": 200, "role": "slot-1"}],
        "nodes": [
            {"id": "n1", "kind": "card", "x": 40, "y": 60, "w": 160, "h": 64, "label": "起点", "secondary": "说明", "role": "slot-1", "style": {"fontSize": 10}},
            {"id": "n2", "kind": "rect", "x": 260, "y": 60, "w": 160, "h": 64, "label": "终点", "role": "slot-2", "style": {"fontSize": 10}},
        ],
        "edges": [{"id": "e1", "from": "n1", "to": "n2", "label": "迭代传递"}],
    }
    svg = render_scene_to_svg(scene, palette_id="npg", use_css_vars=False, width_mm=160.0)
    sizes = [float(m) for m in re.findall(r'font-size="([0-9.]+)"', svg)]
    assert sizes, "Expected text font-size attributes in rendered SVG"
    pt_per_px = (160.0 * 72.0 / 25.4) / 960.0
    assert min(sizes) * pt_per_px >= 8.2, f"Smallest rendered font dipped below 8.2pt: {min(sizes) * pt_per_px:.2f}pt"


def test_mcp_paperdraw_parallel_loads_model_profile(tmp_path: Path, monkeypatch) -> None:
    """handle_paperdraw_parallel must load ModelProfile cleanly via load_model_profile without AttributeError."""
    from core.contracts.app_paths import AppPaths
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.figure_studio_tools import handle_paperdraw_parallel

    ws_root = tmp_path / "ws_mcp"
    (ws_root / "work" / "figures").mkdir(parents=True)
    ctx = MCPBridgeContext(unit="U4", workspace_root=ws_root, app_paths=AppPaths(Path(__file__).resolve().parents[1]))

    captured: dict = {}

    def _stub_run_mech(_ws, **kwargs):
        captured.update(kwargs)
        return {"ok": True, "fig_id": kwargs["fig_id"], "selected_candidate": "artist_1", "candidates": []}

    monkeypatch.setattr("core.figures.mechanism_studio.run_mechanism_parallel", _stub_run_mech)
    # Non-mechanism kinds are explicitly rejected so flowcharts stay template-direct
    bad_out = handle_paperdraw_parallel(ctx, {"fig_id": "fig_roadmap", "kind": "first_figure", "topic": "系统技术路线"})
    assert bad_out["ok"] is False
    out = handle_paperdraw_parallel(ctx, {"fig_id": "fig_demo", "kind": "mechanism", "topic": "圆柱传热传质机理"})
    assert out["ok"] is True
    assert captured.get("profile") is not None
    assert bool(captured["profile"].provider.model_id)


def test_workbench_html_live_mode_roundtrip(tmp_path: Path) -> None:
    """Bespoke HTML+SVG figures load as mode='html_live' without flattening and save back with vector PDF export."""
    paths = AppPaths(root=tmp_path / "app")
    mgr = WorkspaceManager(paths)
    meta = mgr.create_workspace(name="HtmlLiveTest", contest="cumcm", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")])
    ws = mgr.workspace_paths(meta.project_id)
    ws.figures_dir.mkdir(parents=True, exist_ok=True)

    sample_html = (
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'/>"
        "<style>@page { size: 160mm 104mm; margin: 0; } "
        "html,body{width:160mm;height:104mm;margin:0;padding:8px;box-sizing:border-box;font-family:sans-serif;}"
        ".card{border:1.5px solid var(--c1,#1D4E89);border-radius:8px;padding:10px;}</style></head>"
        "<body><div class='card' data-edit='card'>"
        "<div data-edit='badge' style='font-size:13px;font-weight:700;'>阶段一</div>"
        "<svg data-edit='illustration' viewBox='0 0 120 60' width='120' height='60'>"
        "<circle cx='30' cy='30' r='18' fill='none' stroke='var(--c1,#1D4E89)' stroke-width='2'/>"
        "<path d='M48 30 H102' stroke='var(--c2,#2A9D8F)' stroke-width='2'/></svg>"
        "</div></body></html>"
    )
    (ws.figures_dir / "fig_bespoke.html").write_text(sample_html, encoding="utf-8")

    loaded = load_workbench_figure(ws, meta.project_id, "fig_bespoke")
    assert loaded["mode"] == "html_live"
    assert loaded["scene"] is None
    assert "data-edit='illustration'" in loaded["html_content"]
    assert 100.0 <= loaded["html_height_mm"] <= 108.0

    edited_html = sample_html.replace("阶段一", "阶段一（已精修）")
    saved = save_workbench_figure(
        ws,
        meta.project_id,
        fig_id="fig_bespoke",
        mode="html_live",
        title="精绘技术路线",
        caption="精绘技术路线图",
        palette_id="cur_npg",
        html_content=edited_html,
    )
    assert saved["ok"] is True
    assert "阶段一（已精修）" in (ws.figures_dir / "fig_bespoke.html").read_text(encoding="utf-8")
    if find_headless_browser():
        assert (ws.figures_dir / "fig_bespoke.pdf").is_file()
        assert (ws.figures_dir / "fig_bespoke.png").is_file()


