"""Tests for Flat-3D (2.5D isometric HTML+SVG+KaTeX) mechanism capability, routing, physics audit, regen, and live recoloring."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from core.contracts.app_paths import AppPaths
from core.figures.color_context import resolve_effective_color_context
from core.figures.figure_history import _load_studio_state
from core.figures.figure_regen import (
    _classify_figure_kind,
    _compute_mechanism_drawing_floor,
    _pick_optional_mechanism_reference,
    _resolve_mechanism_regen_engine,
)
from core.figures.html_export import check_pdf_geometry, export_html_to_pdf, find_headless_browser
from core.figures.mechanism_studio import (
    _BARREN_MECHANISM_TEMPLATE_IDS,
    _SVG25D_CHART_IDS,
    choose_mechanism_engine_pair,
    prefers_svg25d_mechanism,
    run_mechanism_parallel,
)
from core.figures.studio_prompts import build_mechanism_svg25d_prompt, load_svg25d_craft_guide
from core.figures.workbench_service import load_workbench_figure
from core.figures.vision_client import (
    VisionEndpointConfig,
    review_mechanism_physics_with_vision,
    score_figure_candidate_with_vision,
    select_vision_prompt,
)
from core.workspace.paths import WorkspacePaths

_SAMPLE_SVG25D_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --c1: #2563EB; --c1-light: #93C5FD; --c1-mid: #60A5FA; --c1-soft: #EFF6FF; --c1-dark: #1E3A8A; --c1-ink: #1E3A8A;
    --c2: #E64B35; --c2-light: #FCA5A5; --c2-mid: #F87171; --c2-soft: #FEF2F2; --c2-dark: #991B1B; --c2-ink: #991B1B;
    --c3: #0D9488; --c3-light: #5EEAD4; --c3-mid: #2DD4BF; --c3-soft: #F0FDFA; --c3-dark: #115E59; --c3-ink: #115E59;
    --cmap-2: #2B6CB0; --cmap-5: #38B99E; --cmap-8: #F9FB0E;
    --ink: #0F172A; --muted: #475569;
  }
  html, body { background: #FFFFFF; font-family: "Lexend", "Microsoft YaHei", sans-serif; color: var(--ink); }
  .fig { position: relative; width: 960px; height: 500px; background: #FFFFFF; overflow: hidden; }
  svg.scene { position: absolute; inset: 0; width: 960px; height: 500px; display: block; }
  .lbl { position: absolute; font-size: 17px; line-height: 1.32; font-weight: 500; color: var(--ink); white-space: nowrap; }
  .lbl .sub { display: block; font-size: 16.5px; font-weight: 400; color: var(--muted); margin-top: 2px; }
  .lbl.c1 { color: var(--c1-ink); }
  .lbl.c2 { color: var(--c2-ink); }
  .lbl.c3 { color: var(--c3-ink); }
  .katex { font-size: 1.05em !important; }
</style>
</head>
<body>
<div class="fig">
  <svg class="scene" viewBox="0 0 960 500" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="cylShell" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" style="stop-color: var(--c1-light, #93C5FD)"/>
        <stop offset="35%" style="stop-color: var(--c1-soft, #EFF6FF)"/>
        <stop offset="75%" style="stop-color: var(--c1-mid, #60A5FA)"/>
        <stop offset="100%" style="stop-color: var(--c1-dark, #1E3A8A)"/>
      </linearGradient>
      <linearGradient id="coreField" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" style="stop-color: var(--cmap-2, #2B6CB0)"/>
        <stop offset="55%" style="stop-color: var(--cmap-5, #38B99E)"/>
        <stop offset="100%" style="stop-color: var(--cmap-8, #F9FB0E)"/>
      </linearGradient>
      <linearGradient id="heatFace" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" style="stop-color: var(--c2-light, #FCA5A5)"/>
        <stop offset="100%" style="stop-color: var(--c2-dark, #991B1B)"/>
      </linearGradient>
    </defs>
    <!-- Soft ground shadow and isometric platform -->
    <polygon points="360,330 620,400 360,468 100,400" fill="#94A3B8" opacity="0.16"/>
    <polygon points="108,392 360,456 360,468 108,404" fill="#DCE4EE"/>
    <polygon points="612,392 360,456 360,468 612,404" fill="#CBD5E1"/>
    <polygon points="360,322 612,392 360,456 108,392" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1"/>
    <polyline points="108,392 360,456 612,392" fill="none" stroke="#FFFFFF" stroke-width="1.2" opacity="0.8"/>

    <!-- 2.5D Quarter-cutaway cylinder -->
    <ellipse cx="360" cy="378" rx="126" ry="44" fill="#94A3B8" opacity="0.18"/>
    <path d="M 234,132 L 234,366 A 126,44 0 0,0 360,410 L 360,176 A 126,44 0 0,1 234,132 Z"
          fill="url(#cylShell)" style="stroke: var(--c1, #2563EB)" stroke-width="1.2"/>
    <path d="M 360,176 L 486,132 L 486,366 L 360,410 Z" fill="url(#coreField)" opacity="0.9"/>
    <line x1="360" y1="176" x2="360" y2="410" stroke="#FFFFFF" stroke-width="1.4" opacity="0.85"/>
    <ellipse cx="360" cy="132" rx="126" ry="44" style="fill: var(--c1-soft, #EFF6FF); stroke: var(--c1, #2563EB)" stroke-width="1.2"/>
    <line x1="360" y1="74" x2="360" y2="424" stroke="#64748B" stroke-width="1.2" stroke-dasharray="5 4"/>

    <!-- Control-volume shell rings on cut face -->
    <line x1="392" y1="165" x2="392" y2="398" stroke="#FFFFFF" stroke-width="1" stroke-dasharray="3 3" opacity="0.8"/>
    <line x1="424" y1="154" x2="424" y2="387" stroke="#FFFFFF" stroke-width="1" stroke-dasharray="3 3" opacity="0.8"/>
    <line x1="456" y1="143" x2="456" y2="376" stroke="#FFFFFF" stroke-width="1" stroke-dasharray="3 3" opacity="0.8"/>

    <!-- Inward heat flux arrows (c2) -->
    <g style="stroke: var(--c2, #E64B35); fill: var(--c2, #E64B35)" stroke-width="2.4">
      <line x1="152" y1="196" x2="220" y2="196"/>
      <polygon points="224,196 214,191 214,201"/>
      <line x1="152" y1="246" x2="220" y2="246"/>
      <polygon points="224,246 214,241 214,251"/>
      <line x1="152" y1="296" x2="220" y2="296"/>
      <polygon points="224,296 214,291 214,301"/>
    </g>

    <!-- Outward moisture flux arrows (c3) -->
    <g style="stroke: var(--c3, #0D9488); fill: var(--c3, #0D9488)" stroke-width="2.4">
      <line x1="496" y1="196" x2="566" y2="196"/>
      <polygon points="570,196 560,191 560,201"/>
      <line x1="496" y1="246" x2="566" y2="246"/>
      <polygon points="570,246 560,241 560,251"/>
      <line x1="496" y1="296" x2="566" y2="296"/>
      <polygon points="570,296 560,291 560,301"/>
    </g>

    <!-- 3-face control volume highlight block -->
    <polygon points="520,86 558,100 520,114 482,100" style="fill: var(--c2-soft, #FEF2F2); stroke: var(--c2, #E64B35)" stroke-width="1"/>
    <polygon points="482,100 520,114 520,148 482,134" fill="url(#heatFace)" style="stroke: var(--c2, #E64B35)" stroke-width="1"/>
    <polygon points="558,100 520,114 520,148 558,134" style="fill: var(--c2-dark, #991B1B); stroke: var(--c2, #E64B35)" stroke-width="1"/>
    <polyline points="482,100 520,114 558,100" fill="none" stroke="#FFFFFF" stroke-width="1.1" opacity="0.75"/>

    <!-- Hairline leaders -->
    <line x1="150" y1="138" x2="250" y2="156" stroke="#64748B" stroke-width="1.1"/>
    <circle cx="250" cy="156" r="3" fill="#64748B"/>
    <line x1="598" y1="118" x2="558" y2="118" stroke="#64748B" stroke-width="1.1"/>
    <circle cx="558" cy="118" r="3" fill="#64748B"/>
  </svg>

  <!-- Independent flat-draggable inset mini-plot -->
  <svg data-edit="illustration" viewBox="0 0 260 156"
       style="position:absolute; left:664px; top:300px; width:260px; height:156px;">
    <rect x="2" y="2" width="256" height="152" rx="10" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.1"/>
    <line x1="36" y1="126" x2="236" y2="126" stroke="#475569" stroke-width="1.3"/>
    <line x1="36" y1="126" x2="36" y2="24" stroke="#475569" stroke-width="1.3"/>
    <path d="M 42,102 C 98,96 168,78 228,36" fill="none" style="stroke: var(--c2, #E64B35)" stroke-width="2.4"/>
    <path d="M 42,40 C 102,44 170,66 228,108" fill="none" style="stroke: var(--c3, #0D9488)" stroke-width="2.4" stroke-dasharray="5 3"/>
  </svg>

  <!-- Flat-editable HTML + KaTeX labels -->
  <div class="lbl c1" data-edit="text" style="left:28px; top:112px;">
    圆柱外壳剖面
    <span class="sub">对称轴 $r = 0$</span>
  </div>
  <div class="lbl c2" data-edit="formula" style="left:28px; top:222px;">
    对流热流
    <span class="sub">$h(T_\infty - T_s)$</span>
  </div>
  <div class="lbl c3" data-edit="formula" style="left:584px; top:222px;">
    表面水分蒸发
    <span class="sub">$h_m(C_s - C_\infty)$</span>
  </div>
  <div class="lbl c2" data-edit="formula" style="left:610px; top:94px;">
    微元控制体 $\Delta V_i$
    <span class="sub">径向网格 $r_i \in [0, R]$</span>
  </div>
  <div class="lbl" data-edit="text" style="left:672px; top:268px;">
    径向剖面分布趋势
  </div>
</div>
</body>
</html>
"""


def test_mechanism_3engine_smart_routing_preserves_2d_and_enables_svg25d() -> None:
    # Spatial / optical / cutaway topics trigger Python + Flat-2.5D pair (still max 2 slots)
    assert prefers_svg25d_mechanism(topic="定日镜场太阳锥光线追踪与圆柱集热器截断机理")
    assert prefers_svg25d_mechanism(topic="圆柱体径向热湿耦合传质与收缩边界控制体剖切机理", matched_chart_id="cylinder_field_cutaway")
    assert prefers_svg25d_mechanism(topic="Coastal storm surge levee defense and flood coupling mechanism")

    roles_3d, engines_3d = choose_mechanism_engine_pair(
        topic="定日镜场太阳锥光线追踪与吸收塔集热器机理",
        render_engine="auto",
        has_xelatex=True,
        has_browser=True,
    )
    assert len(roles_3d) == 2
    assert list(engines_3d.values()) == ["python", "svg25d"]

    # Pure 2D mechanics / 1D finite-volume strips keep classic Python + TikZ (never forced to 2.5D)
    assert not prefers_svg25d_mechanism(topic="斜面物块重力摩擦与支持力分解示意图", matched_chart_id="inclined_plane_forces")
    assert not prefers_svg25d_mechanism(topic="径向一维有限体积展开网格", matched_chart_id="radial_fv_strip")

    roles_2d, engines_2d = choose_mechanism_engine_pair(
        topic="斜面物块静力平衡受力分析",
        matched_chart_id="inclined_plane_forces",
        render_engine="auto",
        has_xelatex=True,
        has_browser=True,
    )
    assert len(roles_2d) == 2
    assert list(engines_2d.values()) == ["python", "tikz"]

    # Explicit engine overrides work cleanly
    _, eng_svg = choose_mechanism_engine_pair(topic="受力分析", render_engine="svg25d", has_browser=True)
    assert list(eng_svg.values()) == ["svg25d"]
    _, eng_fb = choose_mechanism_engine_pair(topic="受力分析", render_engine="svg25d", has_browser=False)
    assert list(eng_fb.values()) == ["python"]
    _, eng_tk = choose_mechanism_engine_pair(topic="定日镜场", render_engine="tikz", has_xelatex=True)
    assert list(eng_tk.values()) == ["tikz"]


def test_svg25d_craft_guide_and_prompt_builder() -> None:
    guide = load_svg25d_craft_guide()
    assert "积木 1" in guide and "积木 5" in guide
    assert "var(--c1-light" in guide and "var(--cmap-2" in guide
    assert 'data-edit="illustration"' in guide
    assert "公式墙" in guide and "2D 正交局部放大剖面" in guide
    assert "一上一下" in guide and "反压" in guide

    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula")
    prompt = build_mechanism_svg25d_prompt(
        topic="定日镜太阳锥光线追踪与圆柱集热器截断机理",
        section="model_formulation",
        caption="定日镜太阳锥反射与截断机理示意图",
        context_text="塔高 z=80m，镜面 6m×6m，太阳锥半角 4.65 mrad。",
        width_mm=160.0,
        color_ctx=color_ctx,
        has_svg25d_guide=True,
    )
    assert "SVG_25D_CRAFT_GUIDE.md" in prompt
    assert "var(--c1-light)" in prompt
    assert "data-edit=\"illustration\"" in prompt
    assert "Painter's Order" in prompt
    assert "Formula Walls ANYWHERE" in prompt
    assert "2D Orthographic Zoomed Cross-Section" in prompt
    assert "z`-elevation" in prompt


def test_mechanism_physics_vision_review_and_scoring(tmp_path: Path) -> None:
    phys_prompt = select_vision_prompt(mode="mechanism_physics")
    assert "physics_direction_error" in phys_prompt
    assert "formula_wall_clutter" in phys_prompt
    assert "geometry_occlusion_error" in select_vision_prompt(mode="figure", track="svg25d")

    from PIL import Image

    png = tmp_path / "mech.png"
    Image.new("RGB", (640, 360), (255, 255, 255)).save(png)
    cfg = VisionEndpointConfig(
        api_type="openai-chat-completions",
        base_url="https://mock.vision/v1",
        model_id="mock-vl",
        api_key="test-key",
    )

    captured_prompts: list[str] = []

    def _mock_fail(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_prompts.append(str(body["messages"][0]["content"][0]["text"]))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {
                                    "verdict": "fail",
                                    "issues": [
                                        {
                                            "code": "physics_direction_error",
                                            "severity": "major",
                                            "location": "left mirror",
                                            "description": "Mirror normal is tilted away from perpendicular.",
                                            "fix_hint": "Rotate normal line to bisect incident and reflected rays.",
                                        }
                                    ],
                                    "notes": [],
                                }
                            )
                        },
                    }
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(_mock_fail)) as client:
        code, issues = review_mechanism_physics_with_vision(
            png,
            topic="定日镜反射机理",
            paper_excerpt="入射角等于反射角，法线垂直于镜面。",
            render_engine="svg25d",
            config=cfg,
            http_client=client,
        )
    assert code == 1
    assert any(i["code"] == "physics_direction_error" for i in issues)
    assert "入射角等于反射角" in captured_prompts[0]

    def _mock_score_veto(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_prompts.append(str(body["messages"][0]["content"][0]["text"]))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {
                                    "score": 88,
                                    "verdict": "fail",
                                    "hard_defects": ["Cutaway core floats outside cylinder shell"],
                                    "notes": ["Nice palette"],
                                }
                            )
                        },
                    }
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(_mock_score_veto)) as client:
        scored = score_figure_candidate_with_vision(
            png,
            topic="圆柱热湿耦合机理",
            kind="mechanism",
            render_engine="svg25d",
            paper_excerpt="径向传热由外向内，水分由内向外蒸发。",
            config=cfg,
            http_client=client,
        )
    assert scored["available"] is True
    assert scored["passed"] is False
    assert scored["visual_score"] <= 58.0
    assert "Mechanism Physical & Geometric Plausibility Gate" in captured_prompts[-1]


def test_mechanism_regen_engine_resolution() -> None:
    # 1. Legacy spatial/cutaway mechanism (only python/tikz tried so far) + plain click "重新生成" -> auto-tries svg25d!
    old_py = [{"artist_id": "artist_1", "render_engine": "python", "ok": True}]
    base_py = {"artist_id": "artist_1", "html_path": None, "py_path": Path("a.py"), "tex_path": None}
    assert (
        _resolve_mechanism_regen_engine(
            instruction="",
            base_artifacts=base_py,
            existing=old_py,
            topic="定日镜场太阳锥光线追踪与圆柱集热器截断机理",
        )
        == "svg25d"
    )

    # 2. Targeted edit (user instruction or pinned region without engine switch) -> strictly locks current engine!
    existing_svg = [{"artist_id": "artist_2", "render_engine": "svg25d", "ok": True}]
    base_svg = {"artist_id": "artist_2", "html_path": Path("a.html"), "py_path": None, "tex_path": None}
    assert (
        _resolve_mechanism_regen_engine(
            instruction="把吸收塔标注字号加大一点",
            base_artifacts=base_svg,
            existing=existing_svg,
            topic="定日镜场太阳锥光线追踪机理",
        )
        == "svg25d"
    )
    assert (
        _resolve_mechanism_regen_engine(
            instruction="",
            regions=[{"x": 40, "y": 30, "note": "这里箭头方向反了"}],
            base_artifacts=base_py,
            existing=old_py,
            topic="定日镜场太阳锥光线追踪机理",
        )
        == "python"
    )

    # 3. Plain "重新生成" rotates across untried engines (svg25d -> python -> tikz -> svg25d)
    tried_py_svg = [
        {"artist_id": "artist_1", "render_engine": "python", "ok": True},
        {"artist_id": "artist_2", "render_engine": "svg25d", "ok": True},
    ]
    assert (
        _resolve_mechanism_regen_engine(
            instruction="",
            base_artifacts=base_svg,
            existing=tried_py_svg,
            topic="圆柱径向热湿耦合剖切机理",
            has_xelatex=True,
            has_browser=True,
        )
        == "tikz"
    )

    # 4. Pure 2D mechanics rotates Python <-> TikZ on plain "重新生成", without forcing 2.5D
    assert (
        _resolve_mechanism_regen_engine(
            instruction="",
            base_artifacts=base_py,
            existing=old_py,
            topic="斜面物块静力平衡受力分析",
            matched_chart_id="inclined_plane_forces",
            has_xelatex=True,
            has_browser=True,
        )
        == "tikz"
    )

    # 5. Explicit engine switch instructions always win
    assert _resolve_mechanism_regen_engine(instruction="换成 TikZ 矢量重新画", base_artifacts=base_svg, existing=existing_svg) == "tikz"
    assert _resolve_mechanism_regen_engine(instruction="改成 Matplotlib 二维正交剖面", base_artifacts=base_svg, existing=existing_svg) == "python"
    assert _resolve_mechanism_regen_engine(instruction="改成平面 3D 扁平 2.5D 立体剖切", base_artifacts=base_py, existing=old_py) == "svg25d"


def test_maglev_engineering_system_routes_to_svg25d_and_never_picks_barren_block_forces() -> None:
    # Regression for real maglev bogie mechanism figure whose historical template_id was 'spring_mass':
    # 1) Engineering equipment topic MUST trigger Flat-2.5D capability even if old template_id was 'spring_mass'
    assert prefers_svg25d_mechanism(
        topic="抱轨式磁浮悬浮系统几何与受力机理",
        caption="车体—空气弹簧—悬浮架—电磁铁垂向受力与间隙定义",
        section="problem_analysis",
        matched_chart_id="spring_mass",
    )

    # 2) Plain "重新生成" on legacy maglev figure (python + tikz already tried) MUST auto-select svg25d!
    existing_maglev = [
        {"artist_id": "artist_1", "render_engine": "python", "drawing_count": 377, "ok": True},
        {"artist_id": "artist_2", "render_engine": "tikz", "drawing_count": 127, "ok": True},
    ]
    base_py = {"artist_id": "artist_1", "html_path": None, "py_path": Path("gen_fig.py"), "tex_path": None}
    assert (
        _resolve_mechanism_regen_engine(
            instruction="",
            base_artifacts=base_py,
            existing=existing_maglev,
            topic="抱轨式磁浮悬浮系统几何与受力机理",
            caption="车体—空气弹簧—悬浮架—电磁铁垂向受力与间隙定义",
            matched_chart_id="spring_mass",
            has_xelatex=True,
            has_browser=True,
        )
        == "svg25d"
    )

    # 3) Optional mechanism reference selector MUST NEVER return barren toy diagrams like block_forces/spring_mass
    opt_recipe, _opt_script = _pick_optional_mechanism_reference(
        topic="抱轨式磁浮悬浮系统几何与受力机理",
        caption="车体—空气弹簧—悬浮架—电磁铁垂向受力与间隙定义",
        section="problem_analysis",
    )
    if opt_recipe is not None:
        assert opt_recipe["id"] not in _BARREN_MECHANISM_TEMPLATE_IDS
        assert opt_recipe["id"] in _SVG25D_CHART_IDS

    # 4) Anti-degradation vector path floor protects a 377-path engineering cross-section from collapsing to 45 paths
    floor = _compute_mechanism_drawing_floor(existing_maglev)
    assert floor is not None and 50 <= floor <= 90


def test_workbench_loads_active_svg25d_html_even_with_legacy_py_and_svg_on_disk(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_wb_switch")
    ws.ensure_dirs()
    fig_id = "fig_mechanism_em_gain"

    # Simulate legacy Python artifacts left behind in work/figures/ + a brand-new active svg25d HTML version
    (ws.figures_dir / f"gen_{fig_id}.py").write_text("# legacy python script\n", encoding="utf-8")
    (ws.figures_dir / f"{fig_id}.svg").write_text("<svg viewBox='0 0 200 100'><rect width='200' height='100'/></svg>", encoding="utf-8")
    (ws.figures_dir / f"{fig_id}.html").write_text(_SAMPLE_SVG25D_HTML, encoding="utf-8")
    (ws.figures_dir / "registry.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": {
                    fig_id: {
                        "fig_id": fig_id,
                        "title": "电磁铁磁路与功率放大系数机理",
                        "track": "html_katex",
                        "studio_kind": "mechanism",
                        "render_engine": "svg25d",
                        "workbench_mode": "html_live",
                        "src_path": f"work/figures/{fig_id}.html",
                        "selected_candidate": "v4",
                    }
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    # Also seed an older Python historical version under studios/<fig_id>/artist_1
    old_dir = ws.figures_dir / "studios" / fig_id / "artist_1"
    old_dir.mkdir(parents=True, exist_ok=True)
    (old_dir / "plot.py").write_text("# old python\n", encoding="utf-8")
    (old_dir / "picture.svg").write_text("<svg viewBox='0 0 300 150'><circle cx='50' cy='50' r='30'/></svg>", encoding="utf-8")

    # Opening active figure MUST load the new 2.5D HTML (html_live), NOT the stale legacy .svg!
    active_wb = load_workbench_figure(ws, "proj_demo", fig_id)
    assert active_wb["mode"] == "html_live"
    assert "cylShell" in active_wb["html_content"]

    # Opening historical artist_1 explicitly MUST load that Python version's SVG (data), NOT leak active .html!
    old_wb = load_workbench_figure(ws, "proj_demo", fig_id, artist_id="artist_1")
    assert old_wb["mode"] == "data"
    assert "<circle" in old_wb["svg_content"]
    assert old_wb["html_content"] == ""


@pytest.mark.skipif(find_headless_browser() is None, reason="Headless Chrome/Edge required for HTML->PDF export")
def test_svg25d_e2e_install_classification_and_live_recolor(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_svg25d")
    ws.ensure_dirs()
    app_paths = AppPaths(root=tmp_path / "app")
    seen_guide = {"exists": False}

    def _mock_executor(role: Any, prompt: str, sdir: Path) -> str:
        seen_guide["exists"] = (sdir / "SVG_25D_CRAFT_GUIDE.md").is_file()
        assert "SVG_25D_CRAFT_GUIDE.md" in prompt
        return _SAMPLE_SVG25D_HTML

    out = run_mechanism_parallel(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech_cyl25d",
        topic="圆柱径向热湿耦合传质与控制体剖切机理",
        caption="圆柱径向热湿耦合传质机理示意图",
        context_text="中心对称 r=0，外表面对流换热 h(T_inf - T_s) 与水分蒸发 h_m(C_s - C_inf)。",
        palette_id="cur_npg",
        cmap_id="parula",
        width_mm=160.0,
        render_engine="svg25d",
        artist_executor=_mock_executor,
        max_repair_rounds=0,
    )
    assert out["ok"] is True
    assert seen_guide["exists"] is True
    assert (ws.figures_dir / "fig_mech_cyl25d.html").is_file()
    assert (ws.figures_dir / "fig_mech_cyl25d.pdf").is_file()

    reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
    rec = reg["figures"]["fig_mech_cyl25d"]
    assert rec["studio_kind"] == "mechanism"
    assert rec["render_engine"] == "svg25d"
    assert rec["workbench_mode"] == "html_live"
    assert rec["track"] == "html_katex"

    # Crucial: regen classifier must classify svg25d HTML mechanism as "mechanism", NEVER flowchart "diagram"!
    state = _load_studio_state(ws, "fig_mech_cyl25d")
    assert _classify_figure_kind(ws, "fig_mech_cyl25d", state) == "mechanism"

    # Crucial: live palette recoloring changes rendered RGB pixels cleanly without regenerating HTML!
    html_src = ws.figures_dir / "fig_mech_cyl25d.html"
    pdf_a = tmp_path / "recolor_npg.pdf"
    png_a = tmp_path / "recolor_npg.png"
    pdf_b = tmp_path / "recolor_teal_orange.pdf"
    png_b = tmp_path / "recolor_teal_orange.png"

    res_a = export_html_to_pdf(html_src, pdf_a, width_mm=160.0, height_mm=None, palette="cur_npg", cmap_id="parula", out_png=png_a, preserve_html_height=True, run_dom_audit=True)
    res_b = export_html_to_pdf(html_src, pdf_b, width_mm=160.0, height_mm=None, palette="cur_teal_orange", cmap_id="inferno", out_png=png_b, preserve_html_height=True, run_dom_audit=True)
    assert res_a.ok and res_b.ok
    geom_a = check_pdf_geometry(pdf_a, expected_width_mm=160.0)
    geom_b = check_pdf_geometry(pdf_b, expected_width_mm=160.0)
    assert not [i for i in geom_a.get("issues", []) if i.get("severity", "major") != "info"]
    assert not [i for i in geom_b.get("issues", []) if i.get("severity", "major") != "info"]

    from PIL import Image, ImageChops

    with Image.open(png_a).convert("RGB") as ia, Image.open(png_b).convert("RGB") as ib:
        raw = ImageChops.difference(ia, ib).tobytes()
        changed = sum(
            1
            for i in range(0, len(raw), 3)
            if (raw[i] + raw[i + 1] + raw[i + 2]) > 24
        )
        assert changed > 5000, f"Expected live palette recoloring to recolor 2.5D scene, got only {changed} changed pixels"


def test_svg25d_physics_vision_recheck_and_backup_ranking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from types import SimpleNamespace
    import core.figures.mechanism_studio as ms

    ws = WorkspacePaths(tmp_path / "ws_recheck")
    ws.ensure_dirs()
    app_paths = AppPaths(root=tmp_path / "app")
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula")

    fake_route = SimpleNamespace(
        provider=SimpleNamespace(
            model_id="deepseek-flash",
            provider_id="p1",
            api_type="openai-chat-completions",
            base_url="https://mock.llm/v1",
        ),
        profile_name="default",
    )
    fake_vcfg = VisionEndpointConfig(
        api_type="openai-chat-completions",
        base_url="https://mock.vision/v1",
        model_id="gpt-4o",
        api_key="sk-test",
    )
    monkeypatch.setattr(ms, "resolve_figure_artist_route", lambda *a, **kw: fake_route)
    monkeypatch.setattr(ms, "resolve_route_credential", lambda *a, **kw: "sk-test")
    monkeypatch.setattr(ms, "resolve_vision_config", lambda *a, **kw: fake_vcfg)
    monkeypatch.setattr(ms, "_model_id_supports_vision", lambda _m: True)
    monkeypatch.setattr(ms, "_route_has_strong_vision", lambda _r: False)

    # Scenario A: Round 0 passes mechanical (higher raw score) but fails physics vision (2 blockers);
    # Round 1 fixes physics -> 2nd vision audit runs and PASSES (slightly lower raw score) -> Round 1 MUST win!
    wdir_a = tmp_path / "turn_a"
    hdir_a = wdir_a / "home"
    wdir_a.mkdir(parents=True)
    hdir_a.mkdir(parents=True)
    state_a = {"turn": 0, "vision_calls": 0, "deltas": []}

    class _FakeRunnerA:
        engine_mode = "zcode"

        def __init__(self, *_a: Any, **_kw: Any) -> None:
            pass

        def run_turn(self, **kw: Any) -> Any:
            state_a["turn"] = 0
            (kw["work_dir"] / "picture.html").write_text("<html>round-0-clipped</html>", encoding="utf-8")
            return SimpleNamespace(session_id="sess-a", response_text="", timed_out=False, cancelled=False, error_message="", stderr_tail="")

        def resume_turn(self, **kw: Any) -> Any:
            state_a["turn"] += 1
            state_a["deltas"].append(kw["delta_prompt"])
            (kw["work_dir"] / "picture.html").write_text(f"<html>round-{state_a['turn']}-fixed</html>", encoding="utf-8")
            return SimpleNamespace(session_id="sess-a", response_text="", timed_out=False, cancelled=False, error_message="", stderr_tail="")

    def _fake_export_a(src: Path, out_pdf: Path, **kw: Any) -> Any:
        out_pdf.write_bytes(b"%PDF-1.4\n" + src.read_bytes())
        if kw.get("out_png"):
            Path(kw["out_png"]).write_bytes(b"PNG-" + src.read_bytes())
        return SimpleNamespace(ok=True, dom_audit={"issues": []}, error="")

    def _fake_geom_a(pdf: Path, **_kw: Any) -> dict[str, Any]:
        is_r0 = b"round-0" in pdf.read_bytes()
        return {
            "issues": [],
            "drawing_count": 240 if is_r0 else 110,  # Round 0 looks richer mechanically
            "min_font_pt": 7.5,
            "blank_bottom_ratio": 0.05,
            "recommended_height_mm": 86.0,
        }

    def _fake_phys_a(png: Path, **_kw: Any) -> tuple[int, list[dict[str, Any]]]:
        state_a["vision_calls"] += 1
        if b"round-0" in png.read_bytes():
            return 1, [
                {"code": "geometry_occlusion_error", "severity": "blocker", "location": "center", "description": "Air spring drawn on top of car body.", "fix_hint": "Move <g id='air-spring'> before <g id='car-body'>."},
                {"code": "formula_wall_clutter", "severity": "major", "location": "right", "description": "6 stacked formulas on right.", "fix_hint": "Replace with 2D zoomed cross-section."},
            ]
        return 0, []

    monkeypatch.setattr(ms, "ZCodeRunner", _FakeRunnerA)
    monkeypatch.setattr(ms, "export_html_to_pdf", _fake_export_a)
    monkeypatch.setattr(ms, "check_pdf_geometry", _fake_geom_a)
    monkeypatch.setattr(ms, "review_mechanism_physics_with_vision", _fake_phys_a)

    res_a = ms._run_persistent_artist_turn(
        artist_id="artist_1",
        prompt="draw 2.5d",
        wdir=wdir_a,
        hdir=hdir_a,
        ws=ws,
        ref_texts=[],
        width_mm=160.0,
        color_ctx=color_ctx,
        render_engine="svg25d",
        kind="mechanism",
        profile=SimpleNamespace(proxy=None),
        app_paths=app_paths,
        api_key="sk-test",
        topic="抱轨式磁浮悬浮系统几何与受力机理",
        paper_excerpt="车体在空气弹簧上方",
        max_repair_rounds=2,
    )
    assert res_a["error"] == ""
    assert state_a["vision_calls"] == 2  # Round 0 failed -> Round 1 re-checked and passed!
    assert "round-1-fixed" in (wdir_a / "picture.html").read_text(encoding="utf-8")
    assert "z-elevation order" in state_a["deltas"][0]

    # Scenario B: Round 0 has 2 physics blockers -> Round 1 reduces to 1 physics blocker ->
    # Round 2 breaks DOM (mechanical failure, unaudited) -> rollback MUST restore Round 1 (NOT Round 0)!
    wdir_b = tmp_path / "turn_b"
    hdir_b = wdir_b / "home"
    wdir_b.mkdir(parents=True)
    hdir_b.mkdir(parents=True)
    state_b = {"turn": 0, "vision_calls": 0}

    class _FakeRunnerB:
        engine_mode = "zcode"

        def __init__(self, *_a: Any, **_kw: Any) -> None:
            pass

        def run_turn(self, **kw: Any) -> Any:
            state_b["turn"] = 0
            (kw["work_dir"] / "picture.html").write_text("<html>b-round-0</html>", encoding="utf-8")
            return SimpleNamespace(session_id="sess-b", response_text="", timed_out=False, cancelled=False, error_message="", stderr_tail="")

        def resume_turn(self, **kw: Any) -> Any:
            state_b["turn"] += 1
            (kw["work_dir"] / "picture.html").write_text(f"<html>b-round-{state_b['turn']}</html>", encoding="utf-8")
            return SimpleNamespace(session_id="sess-b", response_text="", timed_out=False, cancelled=False, error_message="", stderr_tail="")

    def _fake_export_b(src: Path, out_pdf: Path, **kw: Any) -> Any:
        raw = src.read_bytes()
        out_pdf.write_bytes(b"%PDF-1.4\n" + raw)
        if kw.get("out_png"):
            Path(kw["out_png"]).write_bytes(b"PNG-" + raw)
        dom_issues = [{"code": "text_overlap", "severity": "major", "description": "Broken DOM in round 2"}] if b"b-round-2" in raw else []
        return SimpleNamespace(ok=True, dom_audit={"issues": dom_issues}, error="")

    def _fake_geom_b(_pdf: Path, **_kw: Any) -> dict[str, Any]:
        return {"issues": [], "drawing_count": 120, "min_font_pt": 7.5, "blank_bottom_ratio": 0.05, "recommended_height_mm": 86.0}

    def _fake_phys_b(png: Path, **_kw: Any) -> tuple[int, list[dict[str, Any]]]:
        state_b["vision_calls"] += 1
        raw = png.read_bytes()
        if b"b-round-0" in raw:
            return 1, [
                {"code": "geometry_occlusion_error", "severity": "blocker", "location": "center", "description": "Clip 1", "fix_hint": "Fix 1"},
                {"code": "formula_wall_clutter", "severity": "major", "location": "right", "description": "Wall", "fix_hint": "Fix 2"},
            ]
        return 1, [
            {"code": "symbol_callout_mismatch", "severity": "major", "location": "left", "description": "Minor arrow flip", "fix_hint": "Flip arrow"},
        ]

    monkeypatch.setattr(ms, "ZCodeRunner", _FakeRunnerB)
    monkeypatch.setattr(ms, "export_html_to_pdf", _fake_export_b)
    monkeypatch.setattr(ms, "check_pdf_geometry", _fake_geom_b)
    monkeypatch.setattr(ms, "review_mechanism_physics_with_vision", _fake_phys_b)

    res_b = ms._run_persistent_artist_turn(
        artist_id="artist_1",
        prompt="draw 2.5d",
        wdir=wdir_b,
        hdir=hdir_b,
        ws=ws,
        ref_texts=[],
        width_mm=160.0,
        color_ctx=color_ctx,
        render_engine="svg25d",
        kind="mechanism",
        profile=SimpleNamespace(proxy=None),
        app_paths=app_paths,
        api_key="sk-test",
        topic="抱轨式磁浮悬浮系统几何与受力机理",
        paper_excerpt="车体在空气弹簧上方",
        max_repair_rounds=2,
    )
    assert state_b["vision_calls"] == 2
    assert "b-round-1" in (wdir_b / "picture.html").read_text(encoding="utf-8")
    assert len(res_b["vision_issues"]) == 1
    assert res_b["vision_issues"][0]["code"] == "symbol_callout_mismatch"
