"""Verification tests for vivid color defaults, 1-6 panel asymmetric grids, PaperDraw hardening, SVG Workbench splitting, and illustrate.py E2E."""

from __future__ import annotations

import base64
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import matplotlib.pyplot as plt
import pytest
from PIL import Image

from core.contracts.app_paths import AppPaths
from core.figures.color_context import CURATED_AGENT_CMAPS, CURATED_AGENT_PALETTES, DEFAULT_PALETTE_ID
from core.figures.display_planner import _enrich_planned_figures
from core.figures.html_export import export_html_to_pdf, inline_local_images_in_html
from core.figures.illustrate import (
    ImageGenEndpoint,
    generate_spot_illustration,
    probe_image_gen_connection,
    resolve_image_gen_config,
)
from core.figures.paperdraw_studio import (
    _ILLUSTRATE_WRAPPER,
    _model_id_has_strong_vision,
    run_parallel_artists,
)
from core.figures.plot_utils import lighten_hex, save_academic_figure, subplot_grid
from core.figures.svg_live_utils import (
    normalize_html_hardcoded_svg_colors,
    parameterize_svg_palette,
    parse_svg_pixel_dimensions,
)
from core.figures.workbench_service import load_workbench_figure, save_workbench_figure
from core.workspace.paths import WorkspacePaths


def _make_sample_png_bytes(color: tuple[int, int, int] = (30, 120, 210)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (96, 96), color).save(buf, format="PNG")
    return buf.getvalue()


def test_vivid_palette_defaults_and_anti_washout() -> None:
    assert DEFAULT_PALETTE_ID == "cur_npg"
    assert "cur_npg" in CURATED_AGENT_PALETTES
    assert "cur_tol_vibrant" in CURATED_AGENT_PALETTES
    assert "cur_slate_teal" not in CURATED_AGENT_PALETTES
    assert "ylorrd" in CURATED_AGENT_CMAPS and "inferno" in CURATED_AGENT_CMAPS
    # Default lighten_hex should keep colors crisp rather than washing to near-white
    tinted = lighten_hex("#E64B35")
    assert tinted != "#FFFFFF"
    r = int(tinted[1:3], 16)
    g = int(tinted[3:5], 16)
    assert r - g > 100


@pytest.mark.parametrize(
    ("layout", "expected_count"),
    [
        ("single", 1),
        ("1x2", 2),
        ("1+2", 3),
        ("2x2", 4),
        ("1+3", 4),
        ("3+2", 5),
        ("2+3", 5),
        ("2x3", 6),
        ("3x2", 6),
    ],
)
def test_subplot_grid_symmetric_and_asymmetric_layouts(tmp_path: Path, layout: str, expected_count: int) -> None:
    fig, axes = subplot_grid(layout, width_mm=160.0, palette="cur_npg")
    assert len(axes) == expected_count
    for idx, ax in enumerate(axes):
        ax.plot([0, 1, 2], [idx, idx + 1, idx + 0.5])
    out_pdf, out_png = save_academic_figure(fig, tmp_path / f"grid_{layout}.pdf", check_layout=False)
    assert out_pdf.is_file()
    assert out_png.is_file()
    # Companion editable SVG must be written with live <text> (not converted to paths)
    out_svg = out_pdf.with_suffix(".svg")
    assert out_svg.is_file()
    svg_txt = out_svg.read_text(encoding="utf-8")
    assert "<svg" in svg_txt and "<text" in svg_txt


def test_display_planner_allows_custom_hero_and_free_panel_specs() -> None:
    raw = [
        {"fig_id": "fig_roadmap", "kind": "first_figure", "track": "html_katex", "title": "总技术路线图"},
        {
            "fig_id": "fig_phase_hero",
            "kind": "experiment",
            "track": "matplotlib",
            "panel_spec": "single",
            "matched_chart_id": "custom",
            "cmap_id": "ylorrd",
            "title": "二维残差连续场相图",
            "first": {"chart_type": "2D Continuous Residual Field"},
        },
        {
            "fig_id": "fig_multi_5",
            "kind": "experiment",
            "track": "matplotlib",
            "panel_spec": "3+2",
            "title": "五联动态敏感性对比",
        },
    ]
    enriched = _enrich_planned_figures(raw, full_w=160.0)
    by_id = {f["fig_id"]: f for f in enriched}
    assert by_id["fig_phase_hero"]["panel_spec"] == "single"
    assert by_id["fig_phase_hero"]["matched_chart_id"] == "custom"
    assert by_id["fig_multi_5"]["panel_spec"] == "3+2"


def test_weak_vision_detection_and_broken_draft_filtering(tmp_path: Path) -> None:
    assert _model_id_has_strong_vision("deepseek-flash") is False
    assert _model_id_has_strong_vision("claude-sonnet-4-5") is True
    assert _model_id_has_strong_vision("gpt-4o") is True

    ws = WorkspacePaths(tmp_path / "ws_filter")
    ws.ensure_dirs()
    app_paths = AppPaths(root=tmp_path / "app")
    app_paths.config_dir.mkdir(parents=True, exist_ok=True)

    def _mock_artist(role, _prompt, _adir):
        if role.artist_id == "artist_1":
            return (
                "<!doctype html><html><head><style>@page{size:160mm 90mm;margin:0;}"
                "body{width:160mm;height:90mm;margin:0;padding:10px;box-sizing:border-box;font-family:'Microsoft YaHei',sans-serif;}"
                "</style></head><body>"
                "<div style='font-size:13px;color:var(--c1-ink);border:1.5px solid var(--c1);padding:10px;'>核心调度流程</div>"
                "<svg width='260' height='120' viewBox='0 0 260 120'>"
                "<rect x='10' y='10' width='240' height='90' fill='var(--c1-soft)' stroke='var(--c1)' stroke-width='2'/>"
                "<circle cx='60' cy='55' r='22' fill='#E64B35'/>"
                "</svg></body></html>"
            )
        # artist_2 intentionally produces tiny clipped text so it gets low score
        return (
            "<!doctype html><html><head><style>@page{size:160mm 90mm;margin:0;}"
            "body{width:160mm;height:90mm;margin:0;font-size:4px;}</style></head>"
            "<body><div style='position:absolute;left:580px;top:330px;width:200px;'>Overflowing tiny text</div></body></html>"
        )

    res = run_parallel_artists(
        ws,
        app_paths=app_paths,
        fig_id="fig_roadmap",
        topic="测试总流程图",
        kind="first_figure",
        artist_count=2,
        artist_executor=_mock_artist,
        max_repair_rounds=0,
    )
    assert res["ok"] is True
    assert res["selected_candidate"] == "artist_1"
    # Installed HTML should have normalized hardcoded SVG hex #E64B35 -> var(--c...)
    installed_html = (ws.figures_dir / "fig_roadmap.html").read_text(encoding="utf-8")
    assert "var(--c" in installed_html


def test_svg_workbench_parameterize_load_and_live_save(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_wb")
    ws.ensure_dirs()

    # Create a real Matplotlib chart with companion SVG
    fig, ax = subplot_grid("1x2", width_mm=160.0, palette="cur_npg")
    ax[0].bar(["A", "B", "C"], [12, 25, 19], color="#E64B35", edgecolor="#E64B35")
    ax[0].set_ylabel("成本 / 元")
    ax[1].plot([1, 2, 3, 4], [4, 7, 6, 9], color="#4DBBD5", linewidth=2.0, label="方案二")
    ax[1].legend(frameon=False)
    save_academic_figure(fig, ws.figures_dir / "fig_demo.pdf", check_layout=False)

    ws.figures_registry_json.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": {
                    "fig_demo": {
                        "fig_id": "fig_demo",
                        "title": "示例双联数据图",
                        "caption": "示例双联数据图",
                        "track": "matplotlib",
                        "palette": "cur_npg",
                        "cmap_id": "parula",
                        "pdf_path": "work/figures/fig_demo.pdf",
                        "png_path": "work/figures/fig_demo.png",
                    }
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    loaded = load_workbench_figure(ws, "demo_proj", "fig_demo")
    assert loaded["mode"] == "data"
    assert "<svg" in loaded["svg_content"]
    assert "var(--c" in loaded["svg_content"]
    w_px, h_px = parse_svg_pixel_dimensions(loaded["svg_content"])
    assert w_px > 200 and h_px > 100

    # Edit text inside SVG and save with a different palette -> exports updated vector PDF + PNG
    edited_svg = loaded["svg_content"].replace("方案二", "优化策略")
    saved = save_workbench_figure(
        ws,
        "demo_proj",
        fig_id="fig_demo",
        mode="data",
        title="示例双联数据图",
        caption="示例双联数据图",
        palette_id="cur_science",
        custom_colors=["#3B4992", "#EE0000", "#008B45", "#631879"],
        svg_content=edited_svg,
    )
    assert saved["ok"] is True
    assert saved["check"]["exported_svg"] is True
    assert "优化策略" in (ws.figures_dir / "fig_demo.svg").read_text(encoding="utf-8")
    assert (ws.figures_dir / "fig_demo.pdf").stat().st_size > 1000
    assert (ws.figures_dir / "fig_demo.png").stat().st_size > 1000

    # Also test HTML hardcoded SVG hex normalizer directly
    sample_html = '<div><svg width="40" height="40"><rect fill="#E64B35" stroke="#00A087"/></svg></div>'
    norm_html = normalize_html_hardcoded_svg_colors(sample_html, palette_colors=["#E64B35", "#4DBBD5", "#00A087"])
    assert "var(--c1" in norm_html and "var(--c3" in norm_html


def test_illustrate_end_to_end_openai_gpt_image_fallback_gemini_and_html_inlining(tmp_path: Path) -> None:
    png_b64 = base64.b64encode(_make_sample_png_bytes((22, 110, 185))).decode("ascii")

    # 1. Test OpenAI gpt-image-1 retry without response_format on HTTP 400
    seen_payloads: list[dict] = []

    def _openai_handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        seen_payloads.append(body)
        if "response_format" in body:
            return httpx.Response(400, json={"error": {"message": "Unknown parameter: 'response_format'"}})
        return httpx.Response(200, json={"data": [{"b64_json": png_b64}]})

    ep_openai = ImageGenEndpoint(
        api_type="openai-images",
        base_url="https://api.example.com/v1",
        model_id="gpt-image-1",
        api_key="sk-test-dummy",
    )
    with httpx.Client(transport=httpx.MockTransport(_openai_handler)) as client:
        out_spot = tmp_path / "artist_1" / "spot_1.png"
        res = generate_spot_illustration("delivery truck icon", out_spot, endpoint=ep_openai, http_client=client)
        assert res.ok is True and out_spot.is_file() and res.width == 96
        assert len(seen_payloads) == 2 and "response_format" not in seen_payloads[1]

        probe = probe_image_gen_connection(ep_openai, http_client=client)
        assert probe["ok"] is True and probe["width"] == 96

    # 2. Test Google Gemini Image generateContent protocol
    def _gemini_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": png_b64}}]}}
                ]
            },
        )

    ep_gemini = ImageGenEndpoint(
        api_type="google-gemini-image",
        base_url="https://generativelanguage.googleapis.com",
        model_id="gemini-2.5-flash-image",
        api_key="gm-test-dummy",
    )
    with httpx.Client(transport=httpx.MockTransport(_gemini_handler)) as client:
        out_gem = tmp_path / "artist_1" / "spot_gemini.png"
        res_g = generate_spot_illustration("city map pin", out_gem, endpoint=ep_gemini, http_client=client)
        assert res_g.ok is True and out_gem.is_file()

    # 3. Test wrapper script launched from isolated artist subdir finds repo_root + config/.env cleanly
    artist_dir = tmp_path / "artist_1"
    repo_root = Path(__file__).resolve().parents[1]
    (artist_dir / "printpage_cfg.json").write_text(
        json.dumps({"repo_root": str(repo_root), "config_dir": str(tmp_path / "empty_cfg")}),
        encoding="utf-8",
    )
    (artist_dir / "illustrate.py").write_text(_ILLUSTRATE_WRAPPER, encoding="utf-8")
    clean_env = {k: v for k, v in os.environ.items() if not k.startswith("IMAGE_GEN_")}
    proc = subprocess.run(
        [sys.executable, "illustrate.py", "minimal icon", "spot_sub.png"],
        cwd=str(artist_dir),
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    # Without configured key it exits cleanly (0) with IMAGE_GEN_UNAVAILABLE instead of ModuleNotFoundError!
    assert proc.returncode == 0
    assert "ModuleNotFoundError" not in (proc.stderr or "")

    # 4. Test local <img src="spot_1.png"> auto-inlining into base64 data URI + Chromium PDF export
    raw_html = (
        "<!doctype html><html><head><style>@page{size:160mm 80mm;margin:0;}"
        "body{width:160mm;height:80mm;margin:0;padding:8px;box-sizing:border-box;}</style></head>"
        "<body><img src='spot_1.png' width='64' height='64' /><div>微插画内联测试</div></body></html>"
    )
    inlined = inline_local_images_in_html(raw_html, artist_dir)
    assert "data:image/png;base64," in inlined
    html_file = artist_dir / "picture.html"
    html_file.write_text(raw_html, encoding="utf-8")
    exp = export_html_to_pdf(html_file, artist_dir / "picture.pdf", width_mm=160.0, height_mm=80.0, out_png=artist_dir / "picture.png")
    assert exp.ok is True and (artist_dir / "picture.pdf").is_file() and (artist_dir / "picture.png").is_file()
