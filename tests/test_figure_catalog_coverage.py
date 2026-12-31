"""Regression tests for offline vector basemap, full-catalog matcher coverage, UMAP/geo separation, and basemap recipe collapsing."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pytest

from core.figures.figure_match import (
    _niche_domain_penalty,
    chart_sub_archetype,
    get_chart_by_id,
    load_chart_catalog,
    rank_chart_catalog,
)
from core.figures.geo_basemap import (
    draw_region_inset,
    draw_world_basemap,
    load_world_lonlat,
    project_robinson,
)
from core.figures.html_export import check_pdf_geometry
from core.figures.plan_contract import _extract_recipe_code_for_bundle, stage_plan_template_references
from core.figures.plot_utils import save_academic_figure, subplot_grid
from core.figures.template_ast import extract_template_panel_outline
from core.workspace.paths import WorkspacePaths
from lib.gate.checks import u4_checks


def test_offline_geo_basemap_renders_cleanly_and_passes_figure_sources_check(tmp_path: Path) -> None:
    world = load_world_lonlat()
    assert len(world) >= 170
    assert "USA" in world and "ITA" in world
    rx, ry = project_robinson([-80.19, 12.34], [25.76, 45.43])
    assert rx.shape == (2,) and ry.shape == (2,)

    # Render an equirectangular world map with a regional inset + Robinson projection panel
    fig, axes = subplot_grid("1x2", width_mm=160.0, palette="cur_npg")
    layers_eq = draw_world_basemap(
        axes[0],
        projection="equirectangular",
        xlim=(-130, 60),
        ylim=(5, 65),
        highlight_iso={"USA": "#D6E4F0", "ITA": "#FADBD8"},
    )
    assert "land" in layers_eq and "highlight" in layers_eq
    axes[0].scatter([-80.19, 12.34], [25.76, 45.43], s=36, c=["#E64B35", "#3C5488"], zorder=5)
    inset = draw_region_inset(
        axes[0],
        [0.04, 0.06, 0.30, 0.34],
        lon_range=(-86.0, -76.0),
        lat_range=(22.0, 30.0),
        highlight_iso={"USA": "#D6E4F0"},
    )
    inset.scatter([-80.19], [25.76], s=24, c="#E64B35", zorder=8)

    layers_rob = draw_world_basemap(axes[1], projection="robinson", highlight_iso={"JPN": "#FDEBD0"})
    assert "land" in layers_rob and "highlight" in layers_rob
    out_pdf, out_png = save_academic_figure(fig, tmp_path / "geo_map_test.pdf", placed_width_mm=160.0, check_layout=False)
    assert out_pdf.is_file() and out_png.is_file() and out_pdf.with_suffix(".svg").is_file()
    geom = check_pdf_geometry(out_pdf, expected_width_mm=160.0)
    assert geom["ok"] is True, geom

    # A workspace figure script importing core.figures.geo_basemap and reading lon/lat from results/ passes figure_sources_check
    ws = WorkspacePaths(tmp_path / "ws_geo")
    ws.ensure_dirs()
    (ws.results_dir / "geo.json").write_text(
        json.dumps({"sites": [{"name": "Miami-Dade", "lon": -80.19, "lat": 25.76}, {"name": "Veneto", "lon": 12.34, "lat": 45.43}]}),
        encoding="utf-8",
    )
    gen_py = ws.figures_dir / "gen_geo_map.py"
    gen_py.write_text(
        "import json\n"
        "from pathlib import Path\n"
        "from core.figures.geo_basemap import draw_world_basemap\n"
        "from core.figures.plot_utils import subplot_grid, save_academic_figure\n"
        "data = json.loads(Path('results/geo.json').read_text(encoding='utf-8'))\n"
        "fig, (ax,) = subplot_grid('single', width_mm=159.3)\n"
        "draw_world_basemap(ax)\n"
        "lons = [s['lon'] for s in data['sites']]\n"
        "lats = [s['lat'] for s in data['sites']]\n"
        "ax.scatter(lons, lats, s=40, zorder=5)\n"
        "save_academic_figure(fig, Path('figures/fig_geo_map.pdf'))\n",
        encoding="utf-8",
    )
    ws.figures_registry_json.write_text(
        json.dumps(
            {
                "figures": {
                    "fig_geo_map": {
                        "fig_id": "fig_geo_map",
                        "track": "matplotlib",
                        "src_path": "figures/gen_geo_map.py",
                        "pdf_path": "figures/fig_geo_map.pdf",
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    assert u4_checks.check_figure_sources(ws.work_dir) == 0


def test_niche_penalty_word_boundaries_fix_rna_in_journal_bug() -> None:
    # 'rna' must NOT match 'journal' and 'rag' must NOT match 'average'/'storage'/'coverage'
    assert _niche_domain_penalty("top-journal heatmap line curve (nature)", "成本结构 对比", penalty=2.0) == 0.0
    assert _niche_domain_penalty("average storage coverage comparison", "成本结构 对比", penalty=2.0) == 0.0
    # Real bio/RAG titles MUST still trigger niche penalty on unrelated queries
    assert _niche_domain_penalty("single-cell rna-seq clustering", "成本结构 对比", penalty=2.0) == 2.0
    assert _niche_domain_penalty("rag retrieval agent workflow", "成本结构 对比", penalty=2.0) == 2.0

    # Verify the vast majority of sci_topjournal_1to1 templates are no longer falsely penalized
    sci_charts = [c for c in load_chart_catalog() if c.get("source_group") == "sci_topjournal_1to1"]
    assert len(sci_charts) == 1716
    unpenalized = sum(
        1
        for c in sci_charts
        if _niche_domain_penalty(f"{c.get('name', '')} {c.get('en', '')}".lower(), "通用数学建模分析", penalty=2.0) == 0.0
    )
    assert unpenalized >= 1630, f"Expected >=1630 unpenalized sci_* templates, got {unpenalized}"


def test_umap_and_geographic_map_separation_and_basemap_bundle_collapse() -> None:
    # UMAP templates with spatial_map slug map to embedding/network, while real world maps stay spatial_map
    assert chart_sub_archetype(get_chart_by_id("sci_035_spatial_map_embedding")) == "embedding"
    assert chart_sub_archetype(get_chart_by_id("sci_037_network_spatial_map")) == "network"
    assert chart_sub_archetype(get_chart_by_id("sci_333_spatial_map")) == "spatial_map"
    assert chart_sub_archetype(get_chart_by_id("sci_370_spatial_map_embedding")) == "spatial_map"

    # Real geographic map query returns true geographic maps in top 3 (zero UMAP intrusion)
    geo_hits = rank_chart_catalog(
        family="空间与3D场",
        keywords="跨洲 世界地图 区域定位 局部放大 保险风险 全球 spatial_map",
        top_k=3,
    )
    assert geo_hits and all(chart_sub_archetype(h) == "spatial_map" for h in geo_hits)

    # _WORLD_B85 in large world map templates collapses cleanly to a core.figures.geo_basemap import
    fig_dir = Path(__file__).resolve().parents[1] / "core" / "figures"
    for tid in ("sci_139_spatial_map_bar", "sci_370_spatial_map_embedding"):
        raw = (fig_dir / "chart_templates" / f"{tid}.py").read_text(encoding="utf-8-sig")
        assert "_WORLD_B85" in raw
        compacted, was_compacted = _extract_recipe_code_for_bundle(raw)
        assert was_compacted is True
        assert "_WORLD_B85 =" not in compacted
        assert "from core.figures.geo_basemap import" in compacted
        assert len(compacted) <= 15_000


@pytest.mark.parametrize(
    ("family", "keywords", "expected_substrings"),
    [
        ("空间与3D场", "全球 气候风险 分级 地图 条形对比 choropleth spatial_map", ("spatial_map",)),
        ("空间与3D场", "空间自相关 莫兰散点图 moran", ("moran",)),
        ("环形与网络", "多级 资金 分配流 桑基图 sankey", ("sankey",)),
        ("环形与网络", "区域 贸易 流向 和弦图 chord", ("chord",)),
        ("环形与网络", "节点 边 加权 关联网络 拓扑 network", ("network",)),
        ("空间与3D场", "三目标 优化 帕累托前沿 三维 曲面 pareto 3d", ("pareto", "surface3d")),
        ("折线趋势", "多车辆 任务 排程 甘特图 载荷 gantt", ("gantt",)),
        ("折线趋势", "多权重方案 排名变化 斜率图 排序稳健 slope", ("slope", "bump")),
        ("统计分布", "多结局 效应量 置信区间 森林图 forest", ("forest",)),
        ("空间与3D场", "三维度 构成份额 三元相图 ternary", ("ternary", "phase_diagram")),
        ("统计分布", "机器学习 特征贡献 SHAP 蜂群图 特征重要性", ("shap", "beeswarm")),
        ("折线趋势", "交叉验证 分类评估 ROC 曲线 置信带", ("roc",)),
        ("环形与网络", "多模型 标准差 相关性 泰勒图 taylor", ("taylor",)),
        ("折线趋势", "时间序列 趋势 季节 残差 STL 分解", ("stl",)),
        ("折线趋势", "生存分析 Kaplan-Meier 生存曲线 survival", ("survival",)),
        ("折线趋势", "政策评估 双重差分 平行趋势 事件研究 did", ("did",)),
        ("统计分布", "蒙特卡洛 抽样 多组分布 云雨图 raincloud", ("raincloud",)),
        ("分类对比", "多条件 集合交集 UpSet sets", ("upset", "sets", "sci_219", "sci_290", "sci_335")),
        ("矩阵关系", "行列 层次聚类 树状图 相关热力图 dendrogram", ("dendrogram", "cluster")),
        ("空间与3D场", "高维样本 UMAP 降维 聚类散点图", ("umap", "embedding", "spatial_map_contour")),
    ],
)
def test_full_catalog_domain_matcher_coverage(family: str, keywords: str, expected_substrings: tuple[str, ...]) -> None:
    hits = rank_chart_catalog(family=family, keywords=keywords, top_k=3)
    assert hits, f"No matches for {keywords}"
    top_id = str(hits[0]["id"]).lower()
    assert any(s in top_id for s in expected_substrings), f"Query={keywords!r} got top1={hits[0]['id']} ({hits[0]['name']})"


def test_u3_and_u4_skills_cover_geo_and_multi_domain_data_landing() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    u3 = (repo_root / "skills" / "u3_solve" / "SKILL.md").read_text(encoding="utf-8")
    u3_ref = (repo_root / "skills" / "_references" / "u3_viz_data_contract.md").read_text(encoding="utf-8")
    u4 = (repo_root / "skills" / "u4_figure" / "SKILL.md").read_text(encoding="utf-8")
    for tok in ("lon, lat", "geo_basemap", "pareto_front", "SHAP", "u3_viz_data_contract.md"):
        assert tok in u3, f"Missing {tok!r} in u3_solve/SKILL.md"
    for tok in ("桑基图", "斜率", "Moran", "UpSet", "Kaplan-Meier"):
        assert tok in u3_ref, f"Missing {tok!r} in u3_viz_data_contract.md"
    for tok in ("geo_basemap", "spatial_map", "帕累托", "SHAP", "泰勒", "子面板模块导航"):
        assert tok in u4, f"Missing {tok!r} in u4_figure/SKILL.md"


def test_ast_catalog_enrichment_panel_outline_and_smart_excerpting(tmp_path: Path) -> None:
    charts = load_chart_catalog()
    assert len(charts) == 1965
    assert all("ast_primitives" in c and "layout_shape" in c and "panel_count_ast" in c for c in charts)

    # Hidden sub-panel primitives inside large composites are indexed accurately
    sci5 = get_chart_by_id("sci_005_violin")
    assert sci5 is not None
    assert "violin" in sci5["ast_primitives"] and "survival_km" in sci5["ast_primitives"]

    sci64 = get_chart_by_id("sci_064_spatial_map_stacked_bar")
    assert sci64 is not None
    assert "world_map" in sci64["ast_primitives"] and "stacked_bar" in sci64["ast_primitives"]

    # Panel outline ranks the query-relevant sub-panel highest
    fig_dir = Path(__file__).resolve().parents[1] / "core" / "figures"
    code5 = (fig_dir / "chart_templates" / "sci_005_violin.py").read_text(encoding="utf-8-sig")
    outline5 = extract_template_panel_outline(code5, query_hint="生存分析 Kaplan-Meier 生存曲线 survival")
    top_panel = max(outline5, key=lambda it: float(it.get("relevance") or 0.0))
    assert top_panel["name"] == "_draw_survival_panel" and top_panel["relevance"] > 0.0

    # Smart function-boundary excerpting keeps the relevant sub-panel intact & syntactically valid under 15 KB
    import ast as _ast

    bundled5, was_comp = _extract_recipe_code_for_bundle(
        code5,
        query_hint="生存分析 Kaplan-Meier 生存曲线 survival",
        staged_work_path="figures/_template_refs/sci_005_violin.py",
    )
    assert was_comp is True and len(bundled5) <= 15_000
    assert "def _draw_survival_panel" in bundled5
    assert "按需拆用：可舍弃无关子面板" in bundled5
    _ast.parse(bundled5)

    # Staging a large composite template for a compact 1x2 figure emits the Panel Map and dynamic-excerpt guidance
    ws = WorkspacePaths(tmp_path / "ws_excerpt")
    ws.ensure_dirs()
    plan = {
        "palette_id": "cur_npg",
        "palette_name": "NPG",
        "palette_colors": ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"],
        "cmap_id": "parula",
        "cmap_stops": ["#352A87", "#0F5CDD", "#06A9C1", "#F8FA0D"],
        "figures": [
            {
                "fig_id": "fig_geo_excerpt",
                "track": "matplotlib",
                "placement": "main",
                "panel_spec": "1x2",
                "title": "全球风险地图与区域构成对比",
                "claim": "展示两处高风险区域的全球区位与成本堆叠",
                "keywords": "全球 世界地图 堆叠柱状图 spatial_map stacked",
                "matched_chart_id": "sci_064_spatial_map_stacked_bar",
                "excerpt_recommended": True,
            }
        ],
    }
    staged = stage_plan_template_references(ws, plan)
    recipes_md = (ws.root / staged["recipes_bundle_md"]).read_text(encoding="utf-8")
    assert "大模板按需现拆模式" in recipes_md
    assert "子面板模块导航" in recipes_md
    assert "_draw_world_map" in recipes_md and "★ 推荐抽取" in recipes_md


def test_panel_spec_fit_and_workspace_seeded_rotation() -> None:
    # Compact panel_spec nudges compact templates ahead of giant 6+ panel composites on broad queries
    compact_hits = rank_chart_catalog(
        family="折线趋势",
        keywords="多工况 时间演化 曲线 置信带",
        panel_spec="1x2",
        top_k=5,
    )
    assert compact_hits and int(compact_hits[0]["effective_panel_count"]) <= 4

    # Default seed="" is strictly deterministic, while distinct workspace seeds diversify broad tied pools
    a1 = [h["id"] for h in rank_chart_catalog(family="统计分布", keywords="多组 分布 小提琴 箱线 散点 对比", panel_spec="1x2", top_k=3)]
    a2 = [h["id"] for h in rank_chart_catalog(family="统计分布", keywords="多组 分布 小提琴 箱线 散点 对比", panel_spec="1x2", top_k=3)]
    assert a1 == a2

    seeded_top1s = {
        rank_chart_catalog(
            family="统计分布",
            keywords="多组 分布 小提琴 箱线 散点 对比",
            panel_spec="1x2",
            seed=f"paper_{i}:fig_dist",
            top_k=1,
        )[0]["id"]
        for i in range(12)
    }
    assert len(seeded_top1s) >= 3, f"Expected workspace-seeded rotation to diversify tied pool, got {seeded_top1s}"


def test_flowchart_upgrade_english_matching_skeleton_and_dom_box_overflow(tmp_path: Path) -> None:
    from core.figures.figure_match import load_templates, rank_templates
    from core.figures.html_export import audit_html_dom_and_norms, find_headless_browser
    from core.figures.template_ast import build_flow_template_skeleton

    # 1) All 258 curated pure flowcharts (104 base + 154 MCM O-award 1:1) enriched with layout_type & html_bytes; retained new flow-s093..flow-s101 present; legacy reference_pool deleted
    fig_dir = Path(__file__).resolve().parents[1] / "core" / "figures"
    assert not (fig_dir / "reference_pool").exists()
    tpls = load_templates(fig_dir)
    assert len(tpls) == 258
    assert all("layout_type" in t and "html_bytes" in t for t in tpls)
    assert all(int(t.get("width_px") or 0) >= 300 and int(t.get("height_px") or 0) >= 200 for t in tpls)
    ids = {t["id"] for t in tpls}
    assert "flow-m001" in ids and "flow-m172" in ids
    for i in (93, 94, 95, 96, 98, 100, 101):
        assert f"flow-s{i:03d}" in ids

    # 2) English MCM modeling query must NOT fall into LatentMAS (flow-s001)
    en_hits = rank_templates(
        scene="diagram",
        section="problem_analysis",
        keywords="Four-question coupled property-insurance underwriting and preservation decision framework",
        top_k=5,
    )
    assert en_hits and en_hits[0].id != "flow-s001"
    assert en_hits[0].semantic_hits >= 2 and en_hits[0].score >= 8.0

    # 3) Workspace-seeded rotation diversifies flowchart recommendations across papers
    rot_ids = {
        rank_templates(
            scene="diagram",
            section="problem_analysis",
            keywords="多阶段综合评价与耦合优化总体技术路线图",
            seed=f"paper_{i}:fig_roadmap",
            top_k=1,
        )[0].id
        for i in range(12)
    }
    assert len(rot_ids) >= 2

    # 4) Bulky flow-s* template distills into compact (<4KB) skeleton guide
    s56 = (fig_dir / "html_templates" / "flow-s056.html").read_text(encoding="utf-8")
    skel = build_flow_template_skeleton(s56, {"id": "flow-s056", "title": "大语言模型鲁棒后缀对齐与四阶段安全优化框架"})
    assert len(skel) < 4500 and "按需拆用指引" in skel

    # 5) Live-DOM audit catches visible-box text overflow & raw ASCII subscripts (p_req / S_b / k_req)
    if find_headless_browser() is not None:
        bad_box = tmp_path / "overflow_box.html"
        bad_box.write_text(
            "<!doctype html><html><head><meta charset='utf-8'/><style>"
            "@page{size:160mm 80mm;margin:0;}body{width:160mm;height:80mm;margin:0;padding:10px;font-family:sans-serif;}"
            ".card{width:120px;height:68px;border:1px solid #334155;background:#ECF8FB;padding:6px;}"
            ".line{font-size:14px;white-space:nowrap;}</style></head><body>"
            "<div class='card'><div class='line'>Q3 preservation plan overflowing right border</div>"
            "<div class='line'>p_req + k_req + S_b</div></div></body></html>",
            encoding="utf-8",
        )
        dom = audit_html_dom_and_norms(bad_box, width_mm=160.0)
        codes = {i["code"] for i in dom["issues"]}
        assert "dom_text_overflow" in codes
        assert "raw_ascii_math" in codes


def test_geo_map_isolation_read_template_ledger_and_ast_fidelity_gate(tmp_path: Path) -> None:
    import pymupdf

    from core.contracts.app_paths import AppPaths
    from core.figures.checker import inspect_figure
    from core.figures.figure_match import rank_chart_catalog
    from core.figures.plan_contract import save_figure_plan, stage_plan_template_references
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.figure_studio_tools import handle_pick_figure_template

    # 1) Non-geographic English queries (containing 'heatmap', 'state', 'relative', 'simulation', 'landmark')
    # must NOT accidentally hit China PM2.5 map (sci_475) or US 48-state hexmap (sci_210).
    h_frontier = rank_chart_catalog(
        family="折线趋势",
        keywords="Budget-weight frontier and preservation allocation contour heatmap",
        top_k=5,
    )
    assert all(h["id"] != "sci_475_contour_heatmap" for h in h_frontier)

    h_weights = rank_chart_catalog(
        family="统计分布",
        keywords="Significance weights, building scores, and incremental benefit-cost heatmap density",
        top_k=5,
    )
    assert all(h["id"] != "sci_210_heatmap_density" for h in h_weights)

    # Genuine geographic query still retrieves world/spatial map templates at the top
    h_geo = rank_chart_catalog(
        family="空间与3D场",
        keywords="全球风险区域定位与跨洲对比 世界地图 spatial_map",
        top_k=3,
    )
    assert h_geo and "spatial_map" in h_geo[0]["id"]

    # 2) Compact RECIPES_FOR_THIS_PAPER.md + read_template hard gate + AST visual fidelity gate
    app_paths = AppPaths(root=tmp_path / "app")
    ws = WorkspacePaths(tmp_path / "ws_fidelity")
    ws.ensure_dirs("standalone_pdf")
    plan = {
        "palette_id": "cur_npg",
        "palette_name": "NPG",
        "palette_colors": ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"],
        "cmap_id": "parula",
        "cmap_stops": ["#352A87", "#0F5CDD", "#06A9C1", "#F8FA0D"],
        "figures": [
            {
                "fig_id": "fig_bar_rich",
                "track": "matplotlib",
                "kind": "experiment",
                "placement": "main",
                "panel_spec": "1x3",
                "title": "分组对比与误差散点显著性",
                "claim": "对比多组方案的均值、误差与个体散点分布",
                "matched_chart_id": "sci_1661_bar_scatter_fit",
            }
        ],
    }
    staged = stage_plan_template_references(ws, plan)
    save_figure_plan(ws, plan)
    recipes_md = (ws.root / staged["recipes_bundle_md"]).read_text(encoding="utf-8")
    assert len(recipes_md) < 12_000
    assert 'mode="read_template"' in recipes_md and "必继承视觉编码" in recipes_md

    # Build a valid sample PDF and a degenerate bare-line script (ignoring sci_1661's bar/scatter/errorbar/sig)
    pdf_path = ws.figures_dir / "fig_bar_rich.pdf"
    doc = pymupdf.open()
    pg = doc.new_page(width=453.5, height=240.0)
    pg.insert_text((36, 60), "Group comparison axis", fontsize=10.5)
    doc.save(str(pdf_path))
    doc.close()

    bare_py = ws.figures_dir / "gen_fig_bar_rich.py"
    bare_py.write_text(
        "import json\nimport matplotlib.pyplot as plt\n"
        "data = json.loads(open('results/q1.json').read())\n"
        "fig, ax = plt.subplots()\nax.plot(data['x'], data['y'])\nfig.savefig('figures/fig_bar_rich.pdf')\n",
        encoding="utf-8",
    )

    # Before calling read_template -> MUST fail with BOTH template_not_read AND template_visual_drift
    res_unread = inspect_figure(
        ws,
        fig_id="fig_bar_rich",
        pdf_path=pdf_path,
        src_path=bare_py,
        track="matplotlib",
        require_vision=False,
        template_id="sci_1661_bar_scatter_fit",
    )
    unread_codes = {i["code"] for i in res_unread.issues if i.get("severity") != "info"}
    assert res_unread.exit_code == 1
    assert "template_not_read" in unread_codes
    assert "template_visual_drift" in unread_codes

    # Now call MCP mode="read_template" -> returns source code & marks read in .read_ledger.json
    ctx = MCPBridgeContext(unit="U4", workspace_root=ws.root, app_paths=app_paths)
    read_res = handle_pick_figure_template(ctx, {"mode": "read_template", "fig_id": "fig_bar_rich"})
    assert read_res["ok"] is True
    assert read_res["read_recorded"] is True
    assert read_res["chart_id"] == "sci_1661_bar_scatter_fit"
    assert "grouped_bar" in read_res["required_visual_primitives"]
    assert "matplotlib" in read_res["code"]

    # After read_template, bare script clears template_not_read, but STILL fails template_visual_drift
    res_bare = inspect_figure(
        ws,
        fig_id="fig_bar_rich",
        pdf_path=pdf_path,
        src_path=bare_py,
        track="matplotlib",
        require_vision=False,
        template_id="sci_1661_bar_scatter_fit",
    )
    bare_codes = {i["code"] for i in res_bare.issues if i.get("severity") != "info"}
    assert "template_not_read" not in bare_codes
    assert "template_visual_drift" in bare_codes

    # Upgrade script to genuinely inherit bar + yerr + scatter from sci_1661 -> passes both template gates!
    bare_py.write_text(
        "import json\nimport matplotlib.pyplot as plt\n"
        "data = json.loads(open('results/q1.json').read())\n"
        "fig, ax = plt.subplots()\n"
        "ax.bar(data['x'], data['mean'], yerr=data['se'])\n"
        "ax.scatter(data['jx'], data['pts'])\n"
        "fig.savefig('figures/fig_bar_rich.pdf')\n",
        encoding="utf-8",
    )
    res_ok = inspect_figure(
        ws,
        fig_id="fig_bar_rich",
        pdf_path=pdf_path,
        src_path=bare_py,
        track="matplotlib",
        require_vision=False,
        template_id="sci_1661_bar_scatter_fit",
    )
    ok_codes = {i["code"] for i in res_ok.issues if i.get("severity") != "info"}
    assert "template_not_read" not in ok_codes
    assert "template_visual_drift" not in ok_codes


def test_roadmap_ranking_avoids_shallow_strips_and_svg_dom_audit_catches_vertical_border_overlap(tmp_path: Path) -> None:
    """Full-paper roadmap ranking must avoid flat strips, and live-DOM audit must catch SVG vertical-text border collisions, white-on-white badges, and raw ASCII subscripts."""
    from core.figures.figure_match import _inspect_html_template_metrics, get_template_by_id, rank_templates
    from core.figures.html_export import audit_html_dom_and_norms, find_headless_browser

    # 1) Full-paper roadmap queries across multiple seeds should pick generous overview templates (not w/h > 2.15 strips)
    for idx in range(5):
        hits = rank_templates(
            scene="diagram",
            section="model_formulation",
            keywords="四问递进技术路线 径向热湿耦合 PDE 总体技术路线图",
            seed=f"roadmap_size_seed_{idx}:fig_roadmap",
            top_k=3,
        )
        assert hits
        top_tpl = get_template_by_id(hits[0].id) or {}
        tw, th, _cnt = _inspect_html_template_metrics(top_tpl)
        if tw > 0 and th > 0:
            assert (tw / th) <= 2.05, f"Shallow strip selected for roadmap: {hits[0].id} ({tw}x{th})"
            assert th >= 500.0, f"Too short template selected for roadmap: {hits[0].id} ({tw}x{th})"

    if not find_headless_browser():
        return

    # 2) Broken SVG flowchart: rotated vertical label crossing card border + CSS fill overriding white-on-white badge + raw ASCII subscripts
    bad_svg_html = tmp_path / "bad_roadmap.html"
    bad_svg_html.write_text(
        """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><style>
        .fig { width: 1320px; height: 600px; background: #fff; }
        svg { display: block; width: 1320px; height: 600px; }
        .badge { font-size: 25px; font-weight: 700; fill: #ffffff; }
        .lbl { font-size: 25px; font-weight: 600; fill: #334155; }
        </style></head><body><div class="fig"><svg viewBox="0 0 1320 600">
        <rect x="24" y="80" width="294" height="420" rx="16" fill="#ffffff" stroke="#506C99" stroke-width="1.5"/>
        <circle cx="56" cy="112" r="18" fill="#ffffff"/>
        <text class="badge" x="56" y="120" text-anchor="middle" fill="#506C99">Q1</text>
        <text class="lbl" x="48" y="210">T_c = 33.58 °C</text>
        <text class="lbl" x="48" y="250">C_s = 1.512 kg/kg</text>
        <text class="lbl" x="48" y="290">ρc_p 与 max_r 更新</text>
        <line x1="320" y1="340" x2="348" y2="340" stroke="#334155" stroke-width="2"/>
        <text class="lbl" x="334" y="320" text-anchor="start" transform="rotate(-90 334 320)">边界延拓</text>
        <rect x="350" y="80" width="294" height="420" rx="16" fill="#ffffff" stroke="#2EAB66" stroke-width="1.5"/>
        </svg></div></body></html>""",
        encoding="utf-8",
    )
    bad_audit = audit_html_dom_and_norms(bad_svg_html, width_mm=150.0, preserve_html_height=True)
    bad_codes = {i["code"] for i in bad_audit.get("issues") or [] if i.get("severity") != "info"}
    assert "svg_text_border_overlap" in bad_codes, bad_audit
    assert "svg_invisible_text" in bad_codes, bad_audit
    assert "raw_ascii_math" in bad_codes, bad_audit

    # 3) Clean SVG flowchart: widened 68px gap + dominant-baseline="central" + inline style fill + clean Unicode subscripts
    good_svg_html = tmp_path / "good_roadmap.html"
    good_svg_html.write_text(
        """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><style>
        .fig { width: 1320px; height: 860px; background: #fff; }
        svg { display: block; width: 1320px; height: 860px; }
        .badge { font-size: 25px; font-weight: 700; }
        .lbl { font-size: 25px; font-weight: 600; fill: #334155; }
        </style></head><body><div class="fig"><svg viewBox="0 0 1320 860">
        <rect x="24" y="80" width="294" height="680" rx="16" fill="#ffffff" stroke="#506C99" stroke-width="1.5"/>
        <circle cx="56" cy="112" r="18" fill="#ffffff" stroke="#506C99" stroke-width="1.2"/>
        <text class="badge" x="56" y="120" text-anchor="middle" style="fill:#506C99">Q1</text>
        <text class="lbl" x="48" y="210">中心温度 33.58 °C</text>
        <text class="lbl" x="48" y="250">表面含水 1.512 kg/kg</text>
        <line x1="322" y1="420" x2="382" y2="420" stroke="#334155" stroke-width="2"/>
        <text class="lbl" x="352" y="380" text-anchor="start" dominant-baseline="central" transform="rotate(-90 352 380)">边界延拓</text>
        <rect x="386" y="80" width="294" height="680" rx="16" fill="#ffffff" stroke="#2EAB66" stroke-width="1.5"/>
        </svg></div></body></html>""",
        encoding="utf-8",
    )
    good_audit = audit_html_dom_and_norms(good_svg_html, width_mm=150.0, preserve_html_height=True)
    good_major = [i for i in good_audit.get("issues") or [] if i.get("severity") != "info"]
    assert good_major == [], good_major
