"""Unit tests for the 3-layer orthogonal figure architecture (Archetypes L1, Topology L2, House Style L3)."""

from __future__ import annotations

from pathlib import Path

from core.figures.color_context import resolve_effective_color_context
from core.figures.house_style import (
    extract_semantic_outline_from_html,
    get_house_style,
    load_archetypes,
    load_house_styles,
    load_workspace_house_style,
    lock_workspace_house_style,
    record_used_family,
    resolve_archetype,
    select_orthogonal_draft_specs,
)
from core.figures.palette_engine import derive_palette_tokens, load_palettes_catalog
from core.figures.studio_prompts import (
    ArtistRoleSpec,
    build_regenerate_diagram_prompt,
    build_regenerate_matplotlib_prompt,
)
from core.workspace.paths import WorkspacePaths


def test_archetypes_and_house_styles_registries_are_extensible_and_complete() -> None:
    archetypes = load_archetypes()
    assert len(archetypes) >= 6
    a_ids = {a["id"] for a in archetypes}
    assert {"conceptual_flow", "statistical_data", "spatial_3d_field"}.issubset(a_ids)

    flow_arch = resolve_archetype(kind="first_figure", topic="总体技术路线")
    assert flow_arch["id"] == "conceptual_flow"

    data_arch = resolve_archetype(kind="experiment", topic="参数敏感性对比柱状图")
    assert data_arch["id"] != "conceptual_flow"

    styles = load_house_styles()
    assert len(styles) >= 6
    s_ids = {s["id"] for s in styles}
    assert {"editorial_dashed_serif", "minimal_ink_hairline", "borderless_ribbon_flow"}.issubset(s_ids)
    assert get_house_style("editorial_dashed_serif")["id"] == "editorial_dashed_serif"
    assert get_house_style("nonexistent_style")["id"] == styles[0]["id"]


def test_paper_level_house_style_lock_and_topology_anti_repeat(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_house")
    ws.ensure_dirs("standalone_pdf")

    # Before lock: 4 parallel drafts get 4 distinct House Styles AND 4 distinct Topologies
    initial_specs = select_orthogonal_draft_specs(ws, fig_id="fig_1", count=4)
    assert len(initial_specs) == 4
    assert len({sp["house_style"]["id"] for sp in initial_specs}) == 4
    assert len({sp["grammar"]["id"] for sp in initial_specs}) == 4

    # Lock House Style after adopting Figure 1
    chosen_style = initial_specs[0]["house_style"]["id"]
    chosen_grammar = initial_specs[0]["grammar"]["id"]
    locked = lock_workspace_house_style(
        ws,
        house_style_id=chosen_style,
        fig_id="fig_1",
        palette_id="cur_npg",
        cmap_id="parula",
        grammar_id=chosen_grammar,
    )
    assert locked["house_style_id"] == chosen_style
    assert load_workspace_house_style(ws)["grammars_used"]["fig_1"] == chosen_grammar

    # Record a used data chart family too
    record_used_family(ws, fig_id="fig_2", family_id="compare_bar")
    assert load_workspace_house_style(ws)["families_used"]["fig_2"] == "compare_bar"

    # Subsequent figure inherits the paper's locked House Style while avoiding Figure 1's topology grammar
    next_specs = select_orthogonal_draft_specs(ws, fig_id="fig_3", count=2)
    assert all(sp["house_style"]["id"] == chosen_style for sp in next_specs)
    assert next_specs[0]["grammar"]["id"] != chosen_grammar
    assert chosen_grammar in next_specs[0]["avoid_grammars"]


def test_semantic_outline_extractor_strips_legacy_bento_css_skins() -> None:
    legacy_html = """<!doctype html><html><head><style>
      .bento-card { background: #1e293b; border-radius: 14px; box-shadow: 0 4px 12px rgba(0,0,0,0.2); }
      .dark-footer { background: #0f172a; color: #fff; }
    </style></head><body>
      <div class="bento-card"><h3>阶段一：时变路网建模</h3><p>目标函数 min C_tot</p></div>
      <svg><text>depot</text><text>split delivery</text></svg>
    </body></html>"""
    outline = extract_semantic_outline_from_html(legacy_html)
    assert "阶段一：时变路网建模" in outline
    assert "目标函数 min C_tot" in outline
    assert "depot" in outline
    assert "bento-card" not in outline
    assert "box-shadow" not in outline
    assert "dark-footer" not in outline


def test_palettes_expanded_and_64_stop_cmap_tokens_and_publication_prompts() -> None:
    cat = load_palettes_catalog()
    assert len(cat["palettes"]) >= 255
    assert len(cat["colormaps"]) >= 25

    tokens = derive_palette_tokens("cur_npg", cmap_id="parula")
    css_vars = tokens["css_vars"]
    for idx in range(64):
        assert f"--cmap-s{idx}" in css_vars
        assert str(css_vars[f"--cmap-s{idx}"]).startswith("#")

    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)
    diag_prompt = build_regenerate_diagram_prompt(
        topic="异质车队滚动重规划总体路线",
        caption="总体技术路线",
        section="model_formulation",
        context_text="测试论文上下文",
        width_mm=160.0,
        height_mm=104.0,
        color_ctx=color_ctx,
        ver_num=2,
        template_meta={
            "id": "flow-t001",
            "title": "横向三区虚线分栏总览 · 淡彩学术衬线风",
            "layout_pattern": "多区虚线分栏",
            "visual_style": "淡彩虚线卡片风",
        },
        has_template_base_html=True,
        has_icons_guide=True,
    )
    assert "STYLE LOCKED, BOX COUNT FREE" in diag_prompt
    assert "template_base.html" in diag_prompt and "ICONS_GUIDE.md" in diag_prompt

    mpl_prompt = build_regenerate_matplotlib_prompt(
        topic="Q1 与 Q2 成本构成对比",
        caption="成本构成对比",
        section="experiments",
        width_mm=160.0,
        height_mm=96.0,
        color_ctx=color_ctx,
        ver_num=2,
        work_dir_str="work",
    )
    assert "plt.title" in mpl_prompt or "suptitle" in mpl_prompt
    assert "KPI" in mpl_prompt


def test_bilingual_chinese_matching_and_niche_domain_guard() -> None:
    """Verify Chinese n-gram + synonym matching across all 591 templates with zero LLM-agent hijack."""
    import json

    from core.figures.figure_match import is_standalone_chart_script, load_chart_catalog, rank_chart_catalog, rank_templates

    cat_path = Path(__file__).resolve().parents[1] / "core" / "figures" / "chart_catalog.json"
    cat_raw = json.loads(cat_path.read_text(encoding="utf-8-sig"))
    charts = load_chart_catalog()
    assert cat_raw["count"] == len(charts) == 1965
    assert all(is_standalone_chart_script(c) for c in charts), "All 1931 chart templates must be standalone runnable Matplotlib"
    assert all("richness_tier" in c and "panel_count" in c for c in charts), "All charts must carry structural richness metadata"

    cost_hits = rank_chart_catalog(keywords="成本结构 固定成本 碳排放 堆叠对比", top_k=3)
    assert cost_hits[0]["score"] > 5.0
    assert cost_hits[0]["standalone_matplotlib"] is True
    assert any("stacked" in str(c["id"]) or "bar" in str(c["id"]) for c in cost_hits)

    sens_hits = rank_chart_catalog(keywords="参数敏感性 龙卷风 扰动 目标成本", top_k=3)
    assert sens_hits[0]["score"] > 7.0
    assert sens_hits[0]["standalone_matplotlib"] is True
    assert sens_hits[0]["id"] in {"sensitivity_tornado", "rc_094_sensitivity"}

    route_hits = rank_chart_catalog(keywords="空间 配送 路径 客户坐标 分布", top_k=3)
    assert route_hits[0]["id"] in {"rc_085_route", "route_map"}

    flow_vrp = rank_templates(
        scene="diagram",
        section="model_formulation",
        keywords="异质车队 拆单配送 滚动重规划 路径优化 总体技术路线",
        top_k=4,
    )
    assert flow_vrp
    assert flow_vrp[0].id != "flow-t080"
    assert all("大模型" not in m.title and "智能体" not in m.title for m in flow_vrp[:3])
    assert flow_vrp[0].semantic_hits >= 2

    flow_mpc = rank_templates(
        scene="diagram",
        section="model_formulation",
        keywords="动态事件驱动的滚动重规划流程",
        top_k=3,
    )
    assert flow_mpc[0].id == "flow-t168"


def test_workspace_template_code_prefetch_fetch_and_provenance(tmp_path: Path) -> None:
    """Verify RECIPES_FOR_THIS_PAPER.md + .py/.html staging, on-demand fetch, and registry template_id tracking."""
    import json

    from core.contracts.app_paths import AppPaths
    from core.figures.checker import inspect_figure
    from core.figures.display_planner import run_display_planner
    from core.figures.plan_contract import lookup_planned_template_id, plan_and_prefetch_figures
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.figure_studio_tools import handle_pick_figure_template

    app_paths = AppPaths(root=tmp_path / "app")
    ws = WorkspacePaths(tmp_path / "ws_prefetch")
    ws.ensure_dirs("standalone_pdf")

    plan = plan_and_prefetch_figures(
        ws,
        specs=[
            {"fig_id": "fig_roadmap", "track": "diagram", "section": "model_formulation", "claim": "异质车队拆单配送总体技术路线"},
            {"fig_id": "fig_cost", "track": "data_chart", "section": "validation", "claim": "成本结构固定成本碳排放堆叠对比"},
            {"fig_id": "fig_sens", "track": "data_chart", "section": "validation", "claim": "参数敏感性龙卷风扰动目标成本"},
        ],
        palette_id="cur_npg",
        cmap_id="parula",
    )
    bundle = ws.root / plan["recipes_bundle_md"]
    assert bundle.is_file()
    bundle_text = bundle.read_text(encoding="utf-8")
    assert "RECIPES_FOR_THIS_PAPER" in bundle_text
    assert "```python" in bundle_text
    assert "get_palette" in bundle_text

    cost_entry = plan["figures"][1]
    sens_entry = plan["figures"][2]
    assert cost_entry["matched_chart_id"] != sens_entry["matched_chart_id"]
    assert (ws.root / cost_entry["staged_script_path"]).is_file()
    assert (ws.root / sens_entry["staged_script_path"]).is_file()
    assert len(plan["figures"][0]["staged_template_paths"]) >= 1
    assert (ws.root / plan["figures"][0]["staged_template_paths"][0]).is_file()

    # Verify staged planned scripts are standalone runnable Matplotlib (no broken atlas_runtime import)
    cost_code = (ws.root / cost_entry["staged_script_path"]).read_text(encoding="utf-8-sig")
    sens_code = (ws.root / sens_entry["staged_script_path"]).read_text(encoding="utf-8-sig")
    assert "matplotlib" in cost_code and "atlas_runtime" not in cost_code
    assert "matplotlib" in sens_code and "atlas_runtime" not in sens_code

    # On-demand fetch by chart_id & single match staging via MCP tool
    ctx = MCPBridgeContext(unit="U4", workspace_root=ws.root, app_paths=app_paths)
    fetched = handle_pick_figure_template(ctx, {"mode": "fetch", "chart_id": "rc_094_sensitivity"})
    assert fetched["ok"] is True
    assert fetched["chart"]["chart_id"] == "rc_094_sensitivity"
    assert fetched["chart"]["standalone_matplotlib"] is True
    assert (ws.root / fetched["chart"]["staged_script_path"]).is_file()
    assert "matplotlib" in fetched["chart"]["code"]

    matched = handle_pick_figure_template(ctx, {"scene": "chart", "keywords": "成本结构 堆叠对比", "top_k": 3})
    assert matched["ok"] is True
    assert matched["chart_catalog"][0].get("staged_script_path")
    assert (ws.root / matched["chart_catalog"][0]["staged_script_path"]).is_file()

    # Display Planner stages RECIPES_FOR_THIS_PAPER.md with matched flowchart HTML template (same workflow as data charts)
    dp = run_display_planner(
        ws,
        app_paths=app_paths,
        explicit_figures=[
            {"fig_id": "fig_arch", "kind": "first_figure", "title": "总体技术路线", "claim": "异质车队配送滚动重规划"},
            {"fig_id": "fig_exp_cost", "kind": "experiment", "title": "成本构成对比", "claim": "堆叠分解展示分项成本"},
        ],
    )
    assert dp["ok"] is True
    assert dp["recipes_bundle_md"]
    assert (ws.root / dp["recipes_bundle_md"]).is_file()
    assert dp["plan"]["figures"][0].get("matched_template_id")
    assert dp["plan"]["figures"][0].get("staged_template_work_path")
    assert lookup_planned_template_id(ws, "fig_arch") == dp["plan"]["figures"][0]["matched_template_id"]
    assert lookup_planned_template_id(ws, "fig_exp_cost") == dp["plan"]["figures"][1]["matched_chart_id"]

    # Provenance recorded in registry.json when inspect_figure receives template_id
    import pymupdf

    pdf_path = ws.figures_dir / "fig_exp_cost.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=453.5, height=280.0)
    page.insert_text((36, 60), "Sample chart axis", fontsize=11)
    doc.save(str(pdf_path))
    doc.close()

    inspect_figure(
        ws,
        fig_id="fig_exp_cost",
        pdf_path=pdf_path,
        track="matplotlib",
        require_vision=False,
        caption="成本分项堆叠对比",
        template_id="stacked_composition",
    )
    reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
    assert reg["figures"]["fig_exp_cost"]["template_id"] == "stacked_composition"


def test_mechanism_sandbox_staging_and_dual_vector_selection(tmp_path: Path) -> None:
    """Verify sandbox staging (template_base.html + ICONS_GUIDE.md + chart_template_ref.py) and mechanism dual-vector execution."""
    from core.contracts.app_paths import AppPaths
    from core.figures.html_export import find_headless_browser
    from core.figures.mechanism_studio import _stage_sandbox_files, run_mechanism_parallel
    from core.figures.studio_prompts import build_mechanism_python_prompt

    app_paths = AppPaths(root=tmp_path / "app")
    ws = WorkspacePaths(tmp_path / "ws_split")
    ws.ensure_dirs("standalone_pdf")
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)

    # 1) Direct unit check of chart_template_ref.py + template_base.html + ICONS_GUIDE.md staging
    chart_py = Path(__file__).resolve().parents[1] / "core" / "figures" / "chart_templates" / "rc_101_stacked_bar.py"
    sdir = tmp_path / "exp_sandbox"
    sdir.mkdir(parents=True)
    flags = _stage_sandbox_files(
        sdir,
        ws=ws,
        context_text="测试论文上下文",
        ref_texts=[],
        width_mm=160.0,
        color_ctx=color_ctx,
        kind="mechanism",
        template_id="flow-t001",
        chart_template_script=chart_py,
        include_icons_guide=True,
    )
    assert flags["has_chart_template_ref"] is True and (sdir / "chart_template_ref.py").is_file()
    assert flags["has_template_base"] is True and (sdir / "template_base.html").is_file()
    assert flags["has_icons_guide"] is True and (sdir / "ICONS_GUIDE.md").is_file()
    mech_prompt = build_mechanism_python_prompt(
        topic="圆柱径向传热传质机理",
        section="model_formulation",
        caption="圆柱径向传热传质机理",
        context_text="测试上下文",
        width_mm=160.0,
        color_ctx=color_ctx,
        has_chart_template_ref=True,
        matched_chart_recipe={"id": "radial_cutaway", "name": "径向剖面"},
    )
    assert "chart_template_ref.py" in mech_prompt

    # 2) Mechanism parallel runner with deterministic executor
    if not find_headless_browser():
        return
    sample_html = (
        "<!doctype html><html><head><meta charset='utf-8'/><style>"
        "@page { size: 160mm 96mm; margin: 0; }"
        "body { width: 160mm; height: 96mm; margin: 0; padding: 10px; box-sizing: border-box; font-family: sans-serif; background: #fff; }"
        ".box { border: 1.5px solid var(--c1, #1d4e89); background: var(--c1-soft, #eff6ff); padding: 12px; font-size: 13px; color: var(--c1-ink, #0f172a); }"
        "</style></head><body><div class='box' data-edit='card'>物理机理双矢量测试</div></body></html>"
    )
    res = run_mechanism_parallel(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech_demo",
        topic="物理机理双矢量剖面图",
        section="model_formulation",
        caption="物理机理剖面图",
        artist_executor=lambda _role, _prompt, _adir: sample_html,
        max_repair_rounds=0,
    )
    assert res["ok"] is True
    assert res["kind"] == "mechanism"
    assert res["selected_candidate"] in {"artist_1", "artist_2"}


def test_display_planner_honors_keywords_diversity_single_roadmap_and_registry_titles(tmp_path: Path) -> None:
    """Verify Display Planner honors keywords/family/chart_id, caps bar monoculture, keeps 1 PaperDraw roadmap, and records Chinese titles + placement."""
    import json

    import pymupdf

    from core.contracts.app_paths import AppPaths
    from core.figures.checker import inspect_figure
    from core.figures.display_planner import run_display_planner
    from core.figures.figure_match import rank_chart_catalog
    from core.figures.plot_utils import (
        annotate_gap,
        auto_legend,
        label_panels,
        lighten_hex,
        make_sequential_cmap,
        save_academic_figure,
        set_paper_placement,
    )
    from core.mcp_bridge.server import build_zcode_mcp_entry

    # 1) Generic data queries containing "结构" must never be hijacked by 3D physical tube `gradient_solid_structure`.
    for q in ("限行前后成本结构对比", "限行前后车型结构变化"):
        hits = rank_chart_catalog(keywords=q, top_k=3)
        assert hits and hits[0]["id"] != "gradient_solid_structure", f"{q} mis-matched {hits[0]}"

    # 2) U4 MCP timeout must provide headroom for 4-artist parallel drafting.
    entry_u4 = build_zcode_mcp_entry(unit="U4", workspace_root=tmp_path)
    assert entry_u4["nma_u4"]["timeoutMs"] >= 720_000

    # 3) Display Planner honors keywords/family/matched_chart_id, enforces single PaperDraw roadmap, and preserves placement.
    app_paths = AppPaths(root=tmp_path / "app")
    ws = WorkspacePaths(tmp_path / "ws_planner_v4")
    ws.ensure_dirs("standalone_pdf")
    ws.task_contract_json.write_text(
        json.dumps({"contest_profile": {"template": "cumcm", "lang": "zh", "page_width_mm": 160.0, "page_limit": 25}}),
        encoding="utf-8",
    )

    dp = run_display_planner(
        ws,
        app_paths=app_paths,
        explicit_figures=[
            {"fig_id": "fig_roadmap", "kind": "first_figure", "track": "html_katex", "placement": "main", "title": "总体技术路线图", "claim": "全流程框架"},
            {"fig_id": "fig_extra_flow", "kind": "flowchart", "track": "html_katex", "placement": "appendix", "title": "动态重排流程", "claim": "滚动调度逻辑"},
            {"fig_id": "fig_routes", "kind": "experiment", "placement": "main", "panel_spec": "2-panel", "family": "空间与3D场", "keywords": "配送路径 空间分布 绿色配送区", "title": "绿色配送区路径空间分布"},
            {"fig_id": "fig_fleet", "kind": "experiment", "placement": "main", "panel_spec": "2-panel", "keywords": "限行前后车型使用结构 哑铃 发散", "matched_chart_id": "rc_043_dumbbell", "title": "限行前后车型结构变化"},
            {"fig_id": "fig_conv", "kind": "experiment", "placement": "appendix", "panel_spec": "2-panel", "family": "折线趋势", "keywords": "局部搜索 迭代 收敛曲线", "title": "局部搜索收敛轨迹"},
        ],
    )
    assert dp["ok"] is True
    figs = {f["fig_id"]: f for f in dp["plan"]["figures"]}
    assert figs["fig_roadmap"]["execution_policy"] == "template_direct_html"
    assert figs["fig_roadmap"].get("matched_template_id")
    assert figs["fig_roadmap"].get("staged_template_work_path")
    assert figs["fig_extra_flow"]["execution_policy"] == "template_direct_html"
    bundle_txt = (ws.figures_dir / "_template_refs" / "RECIPES_FOR_THIS_PAPER.md").read_text(encoding="utf-8")
    assert "预取流程图 HTML 模板参考" in bundle_txt
    assert figs["fig_roadmap"]["matched_template_id"] in bundle_txt
    assert figs["fig_routes"]["matched_chart_id"] in {"rc_085_route", "route_map"}
    assert figs["fig_fleet"]["matched_chart_id"] == "rc_043_dumbbell"
    assert figs["fig_conv"]["placement"] == "appendix"
    assert figs["fig_conv"]["matched_chart_id"] in {"convergence", "rc_110_training", "annotated_line"}

    # 4) Registry stores Chinese title (never raw fig_id) and placement synced from FIGURE_PLAN.json.
    pdf_path = ws.figures_dir / "fig_conv.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=453.5, height=260.0)
    page.insert_text((36, 60), "Iteration convergence", fontsize=10.5)
    doc.save(str(pdf_path))
    doc.close()

    inspect_figure(
        ws,
        fig_id="fig_conv",
        pdf_path=pdf_path,
        track="matplotlib",
        require_vision=False,
        caption="局部搜索迭代收敛轨迹",
        template_id="convergence",
    )
    reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
    assert reg["figures"]["fig_conv"]["title"] == "局部搜索收敛轨迹"
    assert reg["figures"]["fig_conv"]["placement"] == "appendix"

    # 5) Upgraded plot_utils craft helpers render cleanly without errors.
    assert lighten_hex("#1f4e79", 0.5).startswith("#")
    cmap = make_sequential_cmap("#1f4e79")
    assert cmap is not None
    fig, axes = set_paper_placement(width_mm=160.0, aspect=0.48, ncols=2, lang="en")
    axes[0].plot([0, 1, 2], [1.0, 2.0, 1.5], label="Model A")
    annotate_gap(axes[0], 0.5, 1.5, 1.8, "+0.5")
    leg = auto_legend(axes[0])
    assert leg is not None and leg.get_frame_on() is False
    axes[1].plot([0, 1, 2], [2.0, 1.2, 0.8], label="Model B")
    label_panels(axes, panel_titles=["Route", "Load"])
    assert axes[0].get_title(loc="left") == "(a) Route"
    assert axes[1].get_title(loc="left") == "(b) Load"
    out_pdf, out_png = save_academic_figure(fig, tmp_path / "craft_check.pdf")
    assert out_pdf.is_file() and out_png.is_file()


def test_figure_redesign_v5_mechanism_tikz_serif_contour_density_and_vision_cred(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify all 6 redesign modules: mechanism matching, family/density/layout gates, serif+STIX+contour, TikZ, and vision key priority."""
    import numpy as np
    import matplotlib.pyplot as plt

    from core.contracts.app_paths import AppPaths
    from core.contracts.schemas import ModelProfile, ProviderConfig, VisionConfig
    from core.figures.checker import backfill_unregistered_figures
    from core.figures.display_planner import run_display_planner
    from core.figures.figure_match import rank_chart_catalog
    from core.figures.plot_utils import contour_field, save_academic_figure, set_paper_placement
    from core.figures.tikz_engine import export_tikz_to_pdf, find_xelatex
    from core.figures.vision_client import resolve_vision_config
    from core.runner.provider_credentials import API_KEY_NAME, API_SCOPE_NAME
    from core.runner.provider_scope import provider_credential_scope
    from lib.visualization.quality import text_curve_occlusion

    # 1) PDE / physical mechanism query ranks true engineering mechanism templates in top 3 (not suppressed!)
    mech_hits = rank_chart_catalog(family="物理机理", keywords="圆柱体 径向 传热传质 有限体积 控制体 剖面", top_k=5)
    assert mech_hits
    assert any(
        c["id"] in {"cylinder_radial_pair", "radial_fv_pair", "cylinder_field_cutaway", "radial_control_volumes", "concentric_layers_section"}
        for c in mech_hits[:3]
    ), mech_hits[:3]

    # 2) Display Planner: dedicated mechanism track, single-hero density gate, and 3-in-a-row layout anti-monotony
    app_paths = AppPaths(root=tmp_path / "app_v5")
    ws = WorkspacePaths(tmp_path / "ws_v5")
    ws.ensure_dirs("standalone_pdf")
    dp = run_display_planner(
        ws,
        app_paths=app_paths,
        explicit_figures=[
            {"fig_id": "fig_roadmap", "kind": "first_figure", "track": "html_katex", "title": "总体技术路线"},
            {"fig_id": "fig_mech_cyl", "kind": "mechanism", "family": "物理机理", "keywords": "圆柱 径向 控制体 传热传质", "title": "圆柱干燥径向控制体机理图"},
            {"fig_id": "fig_sparse_bar", "kind": "experiment", "panel_spec": "single", "family": "分类对比", "keywords": "消融 实验 对比柱状图", "title": "五模型汇总对比", "width_mm": 160.0},
            {"fig_id": "fig_m1", "kind": "experiment", "panel_spec": "2x2", "family": "折线趋势", "keywords": "时序 曲线 置信带", "title": "实验一"},
            {"fig_id": "fig_m2", "kind": "experiment", "panel_spec": "2x2", "family": "统计分布", "keywords": "云雨 分布", "title": "实验二"},
            {"fig_id": "fig_m3", "kind": "experiment", "panel_spec": "2x2", "family": "矩阵关系", "keywords": "相关 矩阵 热力图", "title": "实验三"},
        ],
    )
    assert dp["ok"] is True
    figs = {f["fig_id"]: f for f in dp["plan"]["figures"]}
    assert figs["fig_mech_cyl"]["kind"] == "mechanism"
    assert figs["fig_mech_cyl"]["execution_policy"] == "mechanism_dual_vector_scored"
    assert set(figs["fig_mech_cyl"]["eligible_engines"]) == {"python", "tikz", "svg25d"}
    assert figs["fig_sparse_bar"]["width_mm"] < 140.0  # Single-hero density gate shrunk sparse single bar
    assert figs["fig_m3"]["panel_spec"] != "2x2"  # Broke 3-in-a-row 2x2 monotony

    # 3) Body-matched serif typography (SimSun / Times New Roman + STIX math) & anti-washout contour_field
    fig, ax = set_paper_placement(width_mm=160.0, aspect=0.6, lang="zh")
    assert plt.rcParams["font.family"] == ["serif"]
    assert plt.rcParams["mathtext.fontset"] == "stix"
    gx, gy = np.meshgrid(np.linspace(0, 1, 30), np.linspace(0, 1, 30))
    gz = np.sin(np.pi * gx) * np.cos(np.pi * gy) + 0.5 * gx
    contour_field(ax, gx, gy, gz, colorbar_label="温度 $T$ (K)")
    ax.set_xlabel(r"径向坐标 $r/R$")
    ax.set_ylabel(r"无量纲时间 $\tau$")
    c_pdf, c_png = save_academic_figure(fig, ws.figures_dir / "fig_field_test.pdf")
    assert c_pdf.is_file() and c_png.is_file()

    # Backfill unregistered figure into registry.json
    added = backfill_unregistered_figures(ws)
    assert "fig_field_test" in added

    # 4) Opaque text bbox cutting across curve is detected deterministically
    occ_fig, occ_ax = set_paper_placement(width_mm=160.0, aspect=0.55, lang="en")
    occ_ax.plot(np.linspace(0, 10, 80), np.full(80, 5.0), label="Primary")
    occ_ax.text(5.0, 5.0, "Blocking white box", ha="center", va="center", bbox={"facecolor": "white", "alpha": 0.95})
    occ_issues = text_curve_occlusion(occ_fig)
    plt.close(occ_fig)
    assert occ_issues and "压断曲线" in occ_issues[0]

    # 5) Vision credential resolution: use_primary_provider=True uses primary credential, NOT stale VISION_API_KEY
    for k in ("VISION_DISABLE", "VISION_API_KEY", "VISION_API_BASE", "VISION_MODEL", "VISION_API_TYPE"):
        monkeypatch.delenv(k, raising=False)
    app_paths.model_profile_file.parent.mkdir(parents=True, exist_ok=True)
    app_paths.env_file.parent.mkdir(parents=True, exist_ok=True)
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.deepseek.com/anthropic",
            model_id="deepseek-flash",
        ),
        vision=VisionConfig(enabled=True, use_primary_provider=True),
    )
    app_paths.model_profile_file.write_text(profile.model_dump_json(indent=2), encoding="utf-8")
    scope_val = provider_credential_scope("anthropic-messages", "https://api.deepseek.com/anthropic")
    app_paths.env_file.write_text(
        f"VISION_API_KEY=sk-stale-wrong-key\n{API_KEY_NAME}=sk-real-primary-key\n{API_SCOPE_NAME}={scope_val}\n",
        encoding="utf-8",
    )
    v_cfg = resolve_vision_config(app_paths)
    assert v_cfg is not None
    assert v_cfg.api_key == "sk-real-primary-key"

    # 6) Standalone XeLaTeX/TikZ vector compilation smoke test (when xelatex is installed)
    if find_xelatex():
        tk = export_tikz_to_pdf(
            r"\begin{tikzpicture}\draw[c1,thick,fill=c1soft] (0,0) rectangle (3,1.5) node[midway,ink] {控制体 $V_i$};\end{tikzpicture}",
            ws.figures_dir / "fig_tikz_smoke.pdf",
            width_mm=120.0,
            lang="zh",
        )
        assert tk.ok is True, tk.error
        assert Path(tk.pdf_path).is_file() and Path(tk.png_path).is_file()


def test_migrated_sci_topjournal_726_templates_and_flowchart_formula_restraint() -> None:
    """Verify all 726 migrated 1:1 scientific templates (92 flow + 634 data) and flowchart formula-restraint upgrades."""
    import re

    from core.figures.figure_match import is_standalone_chart_script, load_chart_catalog, load_templates, rank_chart_catalog, rank_templates
    from core.figures.vision_client import select_vision_prompt

    repo_root = Path(__file__).resolve().parents[1]
    fig_dir = repo_root / "core" / "figures"

    # 1) 35 curated top-journal + 43 curated_1to1 + 26 MCM-upgraded topological_original + 154 MCM Our Work 1:1 = 258
    tpls = load_templates(fig_dir)
    assert len(tpls) == 258
    mcm_flows = [t for t in tpls if t.get("source_group") == "mcm_ourwork_1to1"]
    assert len(mcm_flows) == 154
    sci_flows = [t for t in tpls if t.get("source_group") == "sci_topjournal_1to1"]
    assert len(sci_flows) == 35
    valid_flow_cats = {"研究路线", "系统架构", "算法流程", "模型机理", "耦合决策", "评价验证"}
    for t in mcm_flows:
        assert str(t["id"]).startswith("flow-m")
        assert t["category"] in valid_flow_cats
        assert "美赛O奖" in (t.get("tags") or [])
        hp = fig_dir / str(t["file"])
        assert hp.is_file(), f"Missing MCM Our Work flowchart HTML: {hp}"
    for t in sci_flows:
        assert str(t["id"]).startswith("flow-s")
        assert t["category"] in valid_flow_cats
        assert "科研绘图" in (t.get("tags") or [])
        assert not re.match(r"^f\d{5}\b", str(t.get("title") or ""), flags=re.I)
        hp = fig_dir / str(t["file"])
        assert hp.is_file(), f"Missing migrated flowchart HTML: {hp}"

    # 2) 1716 migrated top-journal data charts (sci_001_*..sci_1716_*)
    charts = load_chart_catalog(fig_dir)
    assert len(charts) == 1965
    sci_charts = [c for c in charts if c.get("source_group") == "sci_topjournal_1to1"]
    assert len(sci_charts) == 1716
    valid_chart_fams = {"折线趋势", "统计分布", "分类对比", "矩阵关系", "空间与3D场", "环形与网络", "物理机理"}
    for c in sci_charts:
        assert str(c["id"]).startswith("sci_")
        assert c["family"] in valid_chart_fams
        assert "科研绘图" in (c.get("tags") or [])
        assert is_standalone_chart_script(c, fig_dir)
        assert (fig_dir / str(c["svg_file"])).is_file(), f"Missing migrated SVG: {c['svg_file']}"
        assert (fig_dir / str(c["script_file"])).is_file(), f"Missing migrated PY: {c['script_file']}"

    # 3) Matcher finds migrated templates cleanly on domain queries
    phase_hits = rank_chart_catalog(family="空间与3D场", keywords="高压多区相态演化 二维相图 相界", top_k=5)
    assert any(str(h["id"]).startswith("sci_") for h in phase_hits)
    flow_hits = rank_templates(scene="diagram", section="algorithm", keywords="滤波 FFT 频域重建 流程图", top_k=5)
    assert any(str(h.id).startswith("flow-s") for h in flow_hits)

    # 4) Flowchart skill & prompts enforce style-first template-direct workflow + free box adaptation + icons + formula restraint
    u4_skill = (repo_root / "skills" / "u4_figure" / "SKILL.md").read_text(encoding="utf-8")
    assert "模板充当画风与排版语言" in u4_skill and "ICONS_GUIDE.md" in u4_skill and "mcp_render_html_figure" in u4_skill and "禁公式墙" in u4_skill
    craft_md = (repo_root / "skills" / "_references" / "figure_craft.md").read_text(encoding="utf-8")
    assert "公式墙" in craft_md and "小方框" in craft_md and "不调" in craft_md and "ICONS_GUIDE.md" in craft_md

    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)
    regen_p = build_regenerate_diagram_prompt(
        topic="总体技术路线图",
        section="problem_analysis",
        caption="总体技术路线",
        context_text="测试建模上下文",
        width_mm=160.0,
        height_mm=104.0,
        color_ctx=color_ctx,
        ver_num=2,
        template_meta={
            "id": "flow-t001",
            "title": "横向三区虚线分栏总览 · 淡彩学术衬线风",
            "layout_pattern": "多区虚线分栏",
            "visual_style": "淡彩虚线卡片风",
        },
        has_template_base_html=True,
        has_icons_guide=True,
    )
    assert "STYLE LOCKED, BOX COUNT FREE" in regen_p and "1–3" in regen_p and "<svg>" in regen_p

    diag_review = select_vision_prompt("diagram_figure")
    assert "formula_overload" in diag_review

    # 5) Mechanism prompts forbid bottom formula walls
    from core.figures.studio_prompts import build_mechanism_python_prompt, build_mechanism_tikz_prompt
    mech_py_p = build_mechanism_python_prompt(
        topic="圆柱径向控制体机理", section="model", caption="机理图", context_text="PDE", width_mm=160.0, color_ctx=color_ctx
    )
    mech_tk_p = build_mechanism_tikz_prompt(
        topic="圆柱径向控制体机理", section="model", caption="机理图", context_text="PDE", width_mm=160.0, color_ctx=color_ctx
    )
    assert ("formula-wall" in mech_py_p.lower() or "formula wall" in mech_py_p.lower()) and "equation walls" in mech_py_p.lower()
    assert "formula walls" in mech_tk_p.lower() and "equation walls" in mech_tk_p.lower()

    # 6) AST recipe extractor keeps build_figure/main layout code on long sci_* scripts
    from core.figures.plan_contract import _extract_recipe_code_for_bundle
    sci001_code = (fig_dir / "chart_templates" / "sci_001_heatmap_line_curve.py").read_text(encoding="utf-8-sig")
    compacted, was_compacted = _extract_recipe_code_for_bundle(sci001_code)
    assert was_compacted is True
    assert "def build_figure" in compacted and "fig.add_axes" in compacted and "def main" in compacted

    # 7) Geographic map niche guard + sub-archetype & second_chart_id deduplication
    from core.figures.display_planner import _enrich_planned_figures
    from core.figures.figure_match import chart_sub_archetype
    pde_hits = rank_chart_catalog(family="空间与3D场", keywords="温度 含水率 时空场 径向剖面 干燥", top_k=5)
    assert all("spatial_map" not in str(h["id"]) for h in pde_hits[:3])
    assert chart_sub_archetype("sci_001_heatmap_line_curve") == chart_sub_archetype("sci_007_heatmap_line_curve") == "heatmap_line_curve"

    dedup_raw = [
        {"fig_id": "fig_q1", "kind": "experiment", "family": "空间与3D场", "matched_chart_id": "sci_001_heatmap_line_curve", "title": "预热温度场", "keywords": "时空场 温度 含水率 径向剖面"},
        {"fig_id": "fig_q2", "kind": "experiment", "family": "空间与3D场", "matched_chart_id": "sci_007_heatmap_line_curve", "title": "三小时变物性场", "keywords": "时空场 温度 含水率 变物性"},
        {"fig_id": "fig_q3", "kind": "experiment", "family": "空间与3D场", "title": "干燥全过程含水率场与首达前沿", "keywords": "含水率 连续场 前沿 干壳"},
    ]
    dedup_res = _enrich_planned_figures(dedup_raw, full_w=160.0)
    assert dedup_res[0]["matched_chart_id"] == "sci_001_heatmap_line_curve"
    assert dedup_res[1]["matched_chart_id"] != "sci_007_heatmap_line_curve"
    assert len({r["matched_sub_archetype"] for r in dedup_res}) == 3
    assert len({r["second_chart_id"] for r in dedup_res}) == 3




