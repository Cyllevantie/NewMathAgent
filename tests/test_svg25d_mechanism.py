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


def test_maglev_interlocking_assembly_defaults_to_2d_orthographic_and_honors_explicit_25d() -> None:
    # Tightly interlocking mechanical/electromagnetic assemblies default to crisp 2D orthographic Python + TikZ
    # rather than forcing 2.5D, while explicit 2.5D requests still route straight to svg25d (powered by iso_kit.py).
    assert not prefers_svg25d_mechanism(
        topic="抱轨式磁浮悬浮系统几何与受力机理",
        caption="车体—空气弹簧—悬浮架—电磁铁垂向受力与间隙定义",
        section="problem_analysis",
        matched_chart_id="spring_mass",
    )
    assert not prefers_svg25d_mechanism(
        topic="电磁铁磁路与功率放大系数机理",
        caption="单台电磁铁磁路、气隙磁密与功率放大系数定义",
        section="problem_analysis",
    )
    assert prefers_svg25d_mechanism(
        topic="抱轨式磁浮悬浮系统 2.5D 等轴测剖切机理",
        caption="车体—空气弹簧—悬浮架—电磁铁垂向受力与间隙定义",
    )

    # Plain "重新生成" on legacy maglev figure rotates cleanly between 2D Python <-> TikZ without forcing 2.5D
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
        == "tikz"
    )
    # Explicit user request to switch to 2.5D ALWAYS routes to svg25d
    assert (
        _resolve_mechanism_regen_engine(
            instruction="换成 2.5D 等轴测视图",
            base_artifacts=base_py,
            existing=existing_maglev,
            topic="抱轨式磁浮悬浮系统几何与受力机理",
            has_xelatex=True,
            has_browser=True,
        )
        == "svg25d"
    )

    # Optional mechanism reference selector MUST NEVER return barren toy diagrams like block_forces/spring_mass
    opt_recipe, _opt_script = _pick_optional_mechanism_reference(
        topic="抱轨式磁浮悬浮系统几何与受力机理",
        caption="车体—空气弹簧—悬浮架—电磁铁垂向受力与间隙定义",
        section="problem_analysis",
    )
    if opt_recipe is not None:
        assert opt_recipe["id"] not in _BARREN_MECHANISM_TEMPLATE_IDS
        assert opt_recipe["id"] in _SVG25D_CHART_IDS

    # Anti-degradation vector path floor protects a 377-path engineering cross-section from collapsing to 45 paths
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


def test_iso_kit_primitives_painters_order_and_static_3d_auditor(tmp_path: Path) -> None:
    from core.figures import iso_kit as iso

    # 1) Clean heliostat + cutaway cylinder + wrapped coil + symmetric OrthoPanel passes 100% cleanly
    scene = iso.IsoScene(width=960, height=520, azimuth=45, elevation=30)
    scene.fit_region([(-85, -85, 0), (85, 85, 110)], region=(30, 48, 530, 420), pad=20)
    scene.cylinder("field", 0, 0, radius=76, z=0, h=6, tone="neutral", shadow=True, role="fixed")
    scene.cylinder("tower", 36, -18, radius=7, z=6, h=66, tone="slate", support="field")
    scene.cylinder("receiver", 36, -18, radius=10, z=72, h=22, tone="c1", cutaway_deg=(0, 90), core_tone="cmap", support="tower")
    scene.coil("tower_coil", 36, -18, radius=11, z0=20, z1=56, turns=5, tone="c2", core_name="tower")
    scene.tilted_plate("mirror", center=(-34, 24, 14), width=22, height=18, normal=(0.55, -0.35, 0.76), tone="c1", show_normal=True, role="fixed")
    tips = scene.ray_fan(
        "reflected_cone",
        apex=(-34, 24, 14),
        direction=(70, -42, 69),
        half_angle_deg=5.0,
        length=92,
        count=5,
        tone="c3",
        attach_apex="mirror",
        allow_through=("mirror", "receiver"),
    )
    # Verify rays are strictly equal-length from apex
    lens = [((p[0] + 34) ** 2 + (p[1] - 24) ** 2 + (p[2] - 14) ** 2) ** 0.5 for p in tips]
    assert max(lens) - min(lens) < 1e-6

    # Verify coil wraps core: back -> tower -> front in rendered SVG order
    svg_out = scene.render_svg()
    idx_back = svg_out.index('data-iso-part="tower_coil_back"')
    idx_core = svg_out.index('data-iso-part="tower"')
    idx_front = svg_out.index('data-iso-part="tower_coil_front"')
    assert idx_back < idx_core < idx_front

    # Verify vertical stacking order: field -> tower -> receiver
    assert svg_out.index('data-iso-part="field"') < idx_core < svg_out.index('data-iso-part="receiver"')

    # 1b) 3-axis (X + Y + Z) separating-plane Painter's Order:
    # A long rail along X MUST paint AFTER a back riser (y < y_rail_min) and BEFORE a front riser (y > y_rail_max),
    # even when the rail's centroid has higher scalar depth than the off-center front riser!
    sc_rail = iso.IsoScene(width=960, height=520, azimuth=45, elevation=30)
    sc_rail.fit_region([(-130, -60, 0), (130, 60, 120)], region=(60, 40, 500, 420), pad=16)
    sc_rail.box("rail_flange", -120, -36, 240, 72, 62, 6, tone="neutral", role="fixed")
    sc_rail.box("riser_back", -44, -48, 8, 8, 20, 64, tone="c1", role="fixed")
    sc_rail.box("riser_front", -44, 40, 8, 8, 20, 64, tone="c1", role="fixed")
    rail_svg = sc_rail.render_svg()
    assert rail_svg.index('data-iso-part="riser_back"') < rail_svg.index('data-iso-part="rail_flange"')
    assert rail_svg.index('data-iso-part="rail_flange"') < rail_svg.index('data-iso-part="riser_front"')

    panel_c = iso.OrthoPanel("panel_c", left=610, top=270, width=320, height=200)
    panel_c.rect(20, 148, 280, 10, tone="slate", role="light")
    panel_c.reflect_pair(apex=(160, 148), incident_angle_from_normal_deg=35, cone_half_angle_deg=10, length=92)
    assert panel_c.to_global(160, 148) == (770.0, 418.0)

    out_html = tmp_path / "picture.html"
    report = iso.write_svg25d_html(
        out_html,
        scene,
        panels=[panel_c],
        labels=[{"text": "(a) 光路与集热器剖切", "left": 24, "top": 12, "kind": "panel"}],
        legend_items=[("c3", "反射光锥"), ("c1", "集热器")],
    )
    assert report.ok, report.summary()
    assert iso.load_matching_iso_audit(out_html) == []
    html_text = out_html.read_text(encoding="utf-8")
    assert "var(--c1-soft" in html_text
    assert "var(--cmap-5" in html_text
    assert 'data-edit="illustration"' in html_text

    # 2) Concave U-core cavity must NOT trigger false overlap for a bar inside its empty slot
    sc_u = iso.IsoScene(width=960, height=520)
    sc_u.fit_region([(-50, -50, 0), (50, 50, 60)], region=(40, 40, 500, 420))
    u_ring = [(-30, -20), (30, -20), (30, 20), (14, 20), (14, -4), (-14, -4), (-14, 20), (-30, 20)]
    sc_u.extrude("u_core", u_ring, z=0, h=40, tone="c1", role="fixed")
    sc_u.box("inner_sensor", -6, 4, 12, 10, z=0, h=30, tone="c3", role="fixed")
    assert sc_u.audit().ok

    # 3) Auditor MUST catch every broken-geometry class observed in real figures:
    #    - solid_overlap (sunk), unsupported_solid (floating), cantilever_instability (desk-lamp),
    #      ray_through_solid (ray cutting receiver), loose_line_end (mid-air ray), out_of_viewbox (858px in 326px panel)
    bad = iso.IsoScene(width=960, height=520)
    bad.fit_region([(-100, -100, 0), (100, 100, 120)], region=(40, 40, 500, 420))
    bad.box("base", -50, -50, 100, 100, z=0, h=10, role="fixed")
    bad.box("corner_post", -48, -48, 12, 12, z=10, h=30)
    bad.box("cantilever_slab", -50, -50, 100, 100, z=40, h=12)  # off-center on corner_post!
    bad.box("sunk_block", -45, -45, 20, 20, z=20, h=30)  # interpenetrates corner_post AND cantilever_slab!
    bad.box("floating_rail", 10, 10, 30, 20, z=80, h=10)  # floats in mid-air!
    bad.cylinder("target_cyl", 20, 0, radius=14, z=10, h=50, support="base")
    bad.arrow3d("piercing_ray", (-40, 0, 35), (60, 0, 35), attach_start="floating_rail")  # pierces target_cyl + loose start!
    bad_panel = iso.OrthoPanel("panel_b", left=618, top=38, width=326, height=205)
    bad_panel.line(858, 68, 215, 122)  # exact global-in-local bug from fig_mechanism_optics.html!

    bad_html = tmp_path / "bad.html"
    bad_rep = iso.write_svg25d_html(bad_html, bad, panels=[bad_panel])
    codes = {i["code"] for i in bad_rep.issues}
    assert not bad_rep.ok
    assert "iso_solid_overlap" in codes
    assert "iso_unsupported_solid" in codes
    assert "iso_cantilever_instability" in codes
    assert "iso_ray_through_solid" in codes
    assert "iso_loose_line_end" in codes
    assert "iso_out_of_viewbox" in codes

    # Hash-bound sidecar loads when HTML matches, and auto-invalidates if HTML is hand-edited later
    assert len(iso.load_matching_iso_audit(bad_html)) == len(bad_rep.issues)
    bad_html.write_text(bad_html.read_text(encoding="utf-8") + "\n<!-- manual edit -->", encoding="utf-8")
    assert iso.load_matching_iso_audit(bad_html) == []


def test_dom_audit_catches_svg_primitive_out_of_viewbox_and_ignores_clipped_shapes(tmp_path: Path) -> None:
    from core.figures.html_export import audit_html_dom_and_norms, find_headless_browser

    if not find_headless_browser():
        pytest.skip("Headless Chromium/Edge not installed")

    # Reproduce the exact global-in-local bug from fig_mechanism_optics.html: x1="858" inside viewBox="0 0 326 205"
    bad_svg_html = tmp_path / "bad_subpanel.html"
    bad_svg_html.write_text(
        """<!doctype html>
<html><head><meta charset="utf-8"><style>
body { margin: 0; background: #fff; }
.fig { position: relative; width: 960px; height: 480px; background: #fff; overflow: hidden; }
</style></head><body>
<div class="fig">
  <svg class="scene" viewBox="0 0 960 480" style="position:absolute; left:0; top:0; width:960px; height:480px;">
    <defs><clipPath id="slabClip"><polygon points="100,260 500,320 300,420 60,340"/></clipPath></defs>
    <g clip-path="url(#slabClip)">
      <ellipse cx="280" cy="340" rx="420" ry="180" fill="none" stroke="#93C5FD" stroke-width="1.5"/>
    </g>
  </svg>
  <svg data-edit="illustration" data-panel-id="panel_b" viewBox="0 0 326 205"
       style="position:absolute; left:618px; top:38px; width:326px; height:205px;">
    <rect x="180" y="60" width="60" height="70" fill="#CBD5E1" stroke="#334155" stroke-width="1.2"/>
    <line x1="858" y1="68" x2="215" y2="122" stroke="#E64B35" stroke-width="2"/>
  </svg>
</div></body></html>""",
        encoding="utf-8",
    )
    audit_bad = audit_html_dom_and_norms(bad_svg_html, width_mm=160.0)
    assert not audit_bad.get("skipped")
    bad_codes = [i["code"] for i in audit_bad["issues"]]
    assert "svg_primitive_out_of_viewbox" in bad_codes
    assert not audit_bad["ok"]
    # Clipped decorative ellipse inside slabClip must NOT be flagged
    assert all("scene" not in str(i.get("description", "")) for i in audit_bad["issues"] if i["code"] == "svg_primitive_out_of_viewbox")

    # Clean sub-panel with local coordinates passes with zero svg_primitive_out_of_viewbox issues
    good_svg_html = tmp_path / "good_subpanel.html"
    good_svg_html.write_text(
        bad_svg_html.read_text(encoding="utf-8").replace('x1="858"', 'x1="280"'),
        encoding="utf-8",
    )
    audit_good = audit_html_dom_and_norms(good_svg_html, width_mm=160.0)
    assert not any(i["code"] == "svg_primitive_out_of_viewbox" for i in audit_good["issues"])


def test_svg25d_sandbox_stages_iso_kit_and_prompt_references_it(tmp_path: Path) -> None:
    from core.figures.artist_session import stage_sandbox_files

    ws = WorkspacePaths(tmp_path / "ws_iso_stage")
    ws.ensure_dirs()
    wdir = tmp_path / "sandbox"
    wdir.mkdir()
    cctx = resolve_effective_color_context(palette_id="npg")

    flags = stage_sandbox_files(
        wdir,
        ws=ws,
        context_text="Heliostat field with 80m receiver tower.",
        ref_texts=[],
        width_mm=160.0,
        color_ctx=cctx,
        kind="mechanism",
        include_svg25d_guide=True,
    )
    assert flags["has_svg25d_guide"] is True
    assert flags["has_iso_kit"] is True
    assert (wdir / "iso_kit.py").is_file()

    prompt = build_mechanism_svg25d_prompt(
        topic="定日镜场太阳锥反射机理",
        section="model_formulation",
        caption="太阳锥光线追踪与圆柱集热器截断",
        context_text="z_R=80m, r=3.5m, h=8m",
        width_mm=160.0,
        color_ctx=cctx,
        has_svg25d_guide=True,
        has_iso_kit=True,
    )
    assert "iso_kit.py" in prompt
    assert "build_svg.py" in prompt
    assert "svg_primitive_out_of_viewbox" in prompt
    assert "S.P.A.C.E." in prompt
    assert "--draft" in prompt
    assert "skeleton -> solids -> fields -> forces -> leaders" in prompt


def test_iso_kit_ps_layers_shared_anchors_and_clay_draft_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess
    import sys

    from core.figures import iso_kit as iso
    from core.figures.vision_client import review_mechanism_draft_with_vision

    # 1) Build a layered scene using Layer 1 skeleton anchors -> Layer 2 solids -> Layer 3/4 fields & forces -> Layer 5 leaders
    scene = iso.IsoScene(width=960, height=520, azimuth=45, elevation=30)
    scene.fit_region([(-120, -60, 0), (120, 60, 130)], region=(30, 44, 530, 430), pad=20)
    rail_c = scene.anchor("rail_c", (0, 0, 65))
    assert rail_c == (0.0, 0.0, 65.0)
    scene.skeleton_line("guide_hidden", "rail_c", (0, 0, 130), visible_in_final=False)
    scene.skeleton_line("guide_axis", (0, 0, 0), (0, 0, 128), visible_in_final=True)
    scene.skeleton_box("envelope_box", -115, -50, 230, 100, 10, 115, visible_in_final=False)

    scene.box("rail", -110, -24, 220, 48, z=60, h=10, tone="neutral", role="fixed", group="guideway")
    scene.box("bogie", -46, -42, 92, 84, z=20, h=14, tone="c1", role="fixed", group="bogie")
    scene.cylinder("spring_l", -30, 0, radius=9, z=70, h=22, tone="c3", support="rail", group="suspension")
    scene.cylinder("spring_r", 30, 0, radius=9, z=70, h=22, tone="c3", support="rail", group="suspension")
    scene.box("car_body", -52, -32, 104, 64, z=92, h=20, tone="c1", support=("spring_l", "spring_r"), group="body")

    # Shared dotted solid anchors (zero manual re-typing of coordinates)
    assert scene.pt("car_body.top") == (0.0, 0.0, 112.0)
    assert scene.pt("car_body.bottom") == (0.0, 0.0, 92.0)
    assert scene.pt("rail_c", dx=-30, dz=5) == (-30.0, 0.0, 70.0)

    scene.arrow3d("mc_g", scene.pt("car_body.top", dz=16), "car_body.top", tone="c2", attach_end="car_body")
    scene.flux_loop(
        "mag_loop",
        [(-30, 0, 34), (-30, 0, 60), (30, 0, 60), (30, 0, 34)],
        tone="c3",
        allow_through=("rail", "bogie"),
    )
    scene.leader("lbl_body", "car_body.top", (110, 64))

    panel_b = iso.OrthoPanel("panel_b", left=610, top=60, width=320, height=200)
    panel_b.rect(40, 30, 240, 24, tone="slate", role="light")
    panel_b.arrow(160, 130, 160, 62, tone="c2")

    # 2) Final mode SVG exposes explicit PS layer groups in exact back-to-front order and hides construction-only guides
    final_html, final_rep = iso.build_svg25d_html(
        scene,
        panels=[panel_b],
        labels=[{"text": "(a) 抱轨装配", "left": 24, "top": 14, "kind": "panel"}],
        legend_items=[("c1", "车体"), ("c3", "空气弹簧")],
        draft=False,
    )
    assert final_rep.ok, final_rep.summary()
    assert 'class="fig"' in final_html and 'draft-clay' not in final_html
    assert final_html.index('data-layer="skeleton"') < final_html.index('data-layer="solids"')
    assert final_html.index('data-layer="solids"') < final_html.index('data-layer="fields"')
    assert final_html.index('data-layer="fields"') < final_html.index('data-layer="forces"')
    assert final_html.index('data-layer="forces"') < final_html.index('data-layer="leaders"')
    assert 'data-iso-part="guide_hidden"' not in final_html
    assert 'data-iso-part="envelope_box"' not in final_html
    assert 'data-iso-part="guide_axis"' in final_html
    assert 'data-layer="draft_overlay"' not in final_html
    assert "(a) 抱轨装配" in final_html

    # 3) Draft clay mode shows ALL skeleton guides + anchor crosshairs + part-ID badges + clay CSS, suppressing prose labels & leaders
    draft_html, draft_rep = iso.build_svg25d_html(
        scene,
        panels=[panel_b],
        labels=[{"text": "(a) 抱轨装配", "left": 24, "top": 14, "kind": "panel"}],
        legend_items=[("c1", "车体"), ("c3", "空气弹簧")],
        draft=True,
    )
    assert draft_rep.ok, draft_rep.summary()
    assert 'class="fig draft-clay"' in draft_html
    assert 'data-iso-part="guide_hidden"' in draft_html
    assert 'data-iso-part="envelope_box"' in draft_html
    assert 'data-draft-anchor="rail_c"' in draft_html
    assert 'data-draft-part-id="car_body"' in draft_html
    assert 'data-layer="draft_overlay"' in draft_html
    assert 'data-layer="leaders"' not in draft_html
    assert "(a) 抱轨装配" not in draft_html
    assert "DRAFT CLAY" in draft_html

    # 4) CLI auto-routing: write_svg25d_html("picture.html", ...) with --draft writes draft.html + draft_iso_audit.json without touching picture.html
    out_dir = tmp_path / "cli_draft"
    out_dir.mkdir()
    pic_path = out_dir / "picture.html"
    iso.write_svg25d_html(pic_path, scene, panels=[panel_b], labels=[{"text": "FINAL", "left": 20, "top": 20}], draft=False)
    monkeypatch.setattr(sys, "argv", ["build_svg.py", "--draft"])
    iso.write_svg25d_html(pic_path, scene, panels=[panel_b], labels=[{"text": "FINAL", "left": 20, "top": 20}])
    assert (out_dir / "draft.html").is_file()
    assert (out_dir / "draft_iso_audit.json").is_file()
    assert "FINAL" in pic_path.read_text(encoding="utf-8")
    assert 'draft-clay' not in pic_path.read_text(encoding="utf-8")
    assert 'draft-clay' in (out_dir / "draft.html").read_text(encoding="utf-8")
    assert iso.load_matching_iso_audit(out_dir / "draft.html") == []
    assert iso.load_matching_iso_audit(pic_path) == []

    # 5) Dedicated clay-draft vision reviewer prompt & API contract
    draft_prompt = select_vision_prompt(mode="mechanism_draft")
    assert "GREY-BOX CLAY DRAFT" in draft_prompt
    assert "clay_occlusion_error" in draft_prompt

    from PIL import Image

    fake_png = tmp_path / "draft.png"
    Image.new("RGB", (640, 360), (245, 245, 245)).save(fake_png)
    cfg = VisionEndpointConfig(
        api_type="openai-chat-completions",
        base_url="https://mock.vision/v1",
        model_id="mock-vl",
        api_key="test-key",
    )

    def _mock_draft_fail(request: httpx.Request) -> httpx.Response:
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
                                            "code": "clay_occlusion_error",
                                            "severity": "blocker",
                                            "location": "rail vs riser_front",
                                            "description": "Rail cuts across foreground riser.",
                                            "fix_hint": "Verify Y separating plane between rail and riser.",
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

    with httpx.Client(transport=httpx.MockTransport(_mock_draft_fail)) as client:
        v_code, v_issues = review_mechanism_draft_with_vision(
            fake_png, topic="抱轨式磁浮", paper_excerpt="导轨被抱轨夹持", config=cfg, http_client=client
        )
    assert v_code == 1
    assert any(i["code"] == "clay_occlusion_error" for i in v_issues)

    # 6) End-to-end printpage.py --draft PASS + final picture.html guard rejecting accidental clay HTML
    if find_headless_browser() is not None:
        from core.figures.studio_prompts import PRINTPAGE_SCRIPT

        (out_dir / "printpage.py").write_text(PRINTPAGE_SCRIPT, encoding="utf-8")
        (out_dir / "printpage_cfg.json").write_text(
            json.dumps({"width_mm": 160.0, "palette_id": "cur_npg", "draft_vision_assist": False}),
            encoding="utf-8",
        )
        repo_root = str(Path(__file__).resolve().parents[1])
        env = {"PYTHONPATH": repo_root, "VISION_DISABLE": "1", "PYTHONUTF8": "1"}
        import os as _os

        full_env = {**_os.environ, **env}
        proc_draft = subprocess.run(
            [sys.executable, str(out_dir / "printpage.py"), "draft.html", "--draft"],
            cwd=str(out_dir),
            env=full_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc_draft.returncode == 0, proc_draft.stdout + proc_draft.stderr
        assert "MODE: DRAFT_CLAY" in proc_draft.stdout
        assert "STATUS: PASS" in proc_draft.stdout
        assert (out_dir / "draft.png").is_file()

        # If clay HTML is mistakenly left in picture.html, final printpage.py MUST block it!
        accidental_pic = out_dir / "picture.html"
        accidental_pic.write_text((out_dir / "draft.html").read_text(encoding="utf-8"), encoding="utf-8")
        proc_bad_final = subprocess.run(
            [sys.executable, str(out_dir / "printpage.py"), "picture.html"],
            cwd=str(out_dir),
            env=full_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert "draft_mode_left_on" in proc_bad_final.stdout
        assert "STATUS: NEEDS_FIX" in proc_bad_final.stdout
