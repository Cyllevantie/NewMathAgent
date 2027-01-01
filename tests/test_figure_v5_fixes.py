"""Regression tests for TikZ track schema, garbled-SVG auto-heal, MiKTeX/TinyTeX lookup, collision hard-gate,
single fused mechanism policy, plot_utils shared_colorbar/tornado_sensitivity, and fast tail log loading."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pymupdf
import pytest

from api.services.studio_service import read_workspace_logs
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import FigureRecord
from core.figures.display_planner import _enrich_planned_figures
from core.figures.html_export import check_pdf_geometry
from core.figures.paperdraw_studio import run_parallel_artists
from core.figures.plot_utils import (
    contour_field,
    save_academic_figure,
    shared_colorbar,
    subplot_grid,
    tornado_sensitivity,
)
from core.figures.svg_live_utils import extract_editable_svg_from_pdf, svg_has_garbled_fonts
from core.runner.latex_runtime import _iter_candidate_xelatex_paths, find_xelatex
from core.figures.workbench_service import load_workbench_figure
from core.workspace.paths import WorkspacePaths


def test_figure_record_accepts_tikz_track() -> None:
    rec = FigureRecord(
        fig_id="fig_mechanism_grid",
        track="tikz",
        title="表面加密网格与收缩材料坐标映射机理",
        pdf_path="work/figures/fig_mechanism_grid.pdf",
        png_path="work/figures/fig_mechanism_grid.png",
    )
    assert rec.track == "tikz"


def test_xelatex_candidates_include_miktex_and_tinytex(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake_local = tmp_path / "LocalApp"
    fake_roam = tmp_path / "RoamApp"
    monkeypatch.setenv("LOCALAPPDATA", str(fake_local))
    monkeypatch.setenv("APPDATA", str(fake_roam))
    cands = [str(p).replace("\\", "/") for p in _iter_candidate_xelatex_paths()]
    assert any("MiKTeX" in c and c.endswith("xelatex.exe") for c in cands)
    assert any("TinyTeX" in c and c.endswith("xelatex.exe") for c in cands)
    # Also verify find_xelatex picks up a TinyTeX binary when PATH has no xelatex
    tiny_bin = fake_roam / "TinyTeX" / "bin" / "windows" / "xelatex.exe"
    tiny_bin.parent.mkdir(parents=True, exist_ok=True)
    tiny_bin.write_text("", encoding="utf-8")
    monkeypatch.setattr("core.runner.latex_runtime.shutil.which", lambda _name: None)
    monkeypatch.setattr("core.runner.latex_runtime._COMMON_XELATEX_PATHS", ())
    monkeypatch.setattr("core.runner.latex_runtime._windows_drive_candidates", lambda: [])
    found = find_xelatex()
    assert found is not None and Path(found).resolve() == tiny_bin.resolve()


def test_svg_garbled_tex_font_detection_and_workbench_auto_heal(tmp_path: Path) -> None:
    broken_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 200">'
        '<text font-family="Computer Modern" font-size="10">x = &#xfffd; y</text></svg>'
    )
    assert svg_has_garbled_fonts(broken_svg) is True
    clean_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 200"><text font-family="Arial">OK</text></svg>'
    assert svg_has_garbled_fonts(clean_svg) is False

    # Create a real single-page PDF and verify load_workbench_figure heals a broken .svg from the PDF
    ws = WorkspacePaths(tmp_path / "ws")
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = ws.figures_dir / "fig_mech.pdf"
    doc = pymupdf.open()
    pg = doc.new_page(width=320, height=180)
    pg.insert_text((30, 60), "Mechanism Label r = R0", fontsize=11)
    doc.save(str(pdf_path))
    doc.close()

    svg_path = ws.figures_dir / "fig_mech.svg"
    svg_path.write_text(broken_svg, encoding="utf-8")
    ws.figures_registry_json.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": {
                    "fig_mech": {
                        "fig_id": "fig_mech",
                        "track": "tikz",
                        "title": "机理图",
                        "pdf_path": "work/figures/fig_mech.pdf",
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    healed = load_workbench_figure(ws, "ws", "fig_mech")
    assert healed["svg_content"]
    assert not svg_has_garbled_fonts(healed["svg_content"])
    assert "&#xfffd;" not in healed["svg_content"]
    # Also ensure extract_editable_svg_from_pdf produces valid SVG
    extracted = extract_editable_svg_from_pdf(pdf_path)
    assert "<svg" in extracted.lower()


def test_geometry_gate_blocks_line_through_text_and_allows_white_halo(tmp_path: Path) -> None:
    # 1. Dark stroke crossing right through unmasked text -> MUST fail as major line_through_text
    bad_pdf = tmp_path / "bad_line_text.pdf"
    doc = pymupdf.open()
    pg = doc.new_page(width=400, height=200)
    pg.draw_line((40, 95), (260, 95), color=(0.1, 0.2, 0.5), width=1.4)
    pg.insert_text((100, 99), "Important Label", fontsize=11, color=(0.1, 0.1, 0.1))
    doc.save(str(bad_pdf))
    doc.close()

    bad_res = check_pdf_geometry(bad_pdf, expected_width_mm=140.0)
    bad_codes = [i["code"] for i in bad_res["issues"] if i["severity"] != "info"]
    assert bad_res["ok"] is False
    assert "line_through_text" in bad_codes

    # 2. Same stroke behind an opaque white halo rect drawn AFTER the stroke -> MUST pass!
    good_pdf = tmp_path / "halo_line_text.pdf"
    doc = pymupdf.open()
    pg = doc.new_page(width=400, height=200)
    pg.draw_line((40, 95), (260, 95), color=(0.1, 0.2, 0.5), width=1.4)
    pg.draw_rect(pymupdf.Rect(92, 84, 210, 106), fill=(1.0, 1.0, 1.0), color=None)
    pg.insert_text((100, 99), "Important Label", fontsize=11, color=(0.1, 0.1, 0.1))
    doc.save(str(good_pdf))
    doc.close()

    good_res = check_pdf_geometry(good_pdf, expected_width_mm=140.0)
    good_codes = [i["code"] for i in good_res["issues"] if i["severity"] != "info"]
    assert "line_through_text" not in good_codes


def test_mechanism_dual_vector_candidates_and_no_auto_ai_image(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ws = WorkspacePaths(tmp_path / "ws_mech")
    ws.reports_dir.mkdir(parents=True, exist_ok=True)
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    app_paths = AppPaths(root=tmp_path)

    # Display planner policy: dual vector mechanism (Python + TikZ, no ai_image) + spatial field diversity
    raw = [
        {"fig_id": "fig_roadmap", "kind": "first_figure", "track": "html_katex", "title": "总路线图"},
        {"fig_id": "fig_mech", "kind": "mechanism", "title": "圆柱径向传热传质机理"},
        *[
            {
                "fig_id": f"fig_field_{i}",
                "kind": "experiment",
                "track": "matplotlib",
                "title": f"温度含水率二维连续场等高线分布 {i}",
                "keywords": "contourf 连续场 空间分布 等高线",
            }
            for i in range(1, 7)
        ],
    ]
    enriched = _enrich_planned_figures(raw, full_w=160.0)
    mech = next(x for x in enriched if x["fig_id"] == "fig_mech")
    assert mech["execution_policy"] == "mechanism_dual_vector_scored"
    assert set(mech["eligible_engines"]) == {"python", "tikz", "svg25d"}
    assert "ai_image" not in mech["eligible_engines"]

    # Running parallel artists for mechanism produces 2 vector candidates (smart 2-slot pairing, zero ai_image):
    # - 3D/cutaway cylinder heat-moisture mechanism pairs Python + Flat-2.5D SVG
    # - Pure 2D mechanics schematic pairs Python + XeLaTeX/TikZ
    monkeypatch.setattr("core.figures.mechanism_studio.find_xelatex", lambda: "/usr/bin/xelatex")
    monkeypatch.setattr("core.figures.mechanism_studio.find_headless_browser", lambda *_a, **_kw: "/usr/bin/chrome")
    seen_roles: list[tuple[str, str]] = []

    def fake_exec(role, _prompt, _wdir):
        seen_roles.append((role.artist_id, role.title))
        return json.dumps(
            {
                "canvas": {"w": 640, "h": 360, "paper_width_mm": 150},
                "nodes": [{"id": "n1", "x": 60, "y": 80, "w": 180, "h": 64, "label": "径向控制体"}],
                "edges": [],
                "groups": [],
            }
        )

    res = run_parallel_artists(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech",
        topic="圆柱径向传热传质机理",
        kind="mechanism",
        artist_executor=fake_exec,
    )
    assert len(seen_roles) == 2
    assert len(res["candidates"]) == 2
    titles = {c["artist_title"] for c in res["candidates"]}
    assert titles == {"Python 物理机理精绘", "扁平 2.5D 矢量机理图"}

    seen_roles.clear()
    res_2d = run_parallel_artists(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech_2d",
        topic="斜面物块静力平衡受力分析",
        reference_template_id="inclined_plane_forces",
        kind="mechanism",
        artist_executor=fake_exec,
    )
    assert len(seen_roles) == 2
    assert {c["artist_title"] for c in res_2d["candidates"]} == {"Python 物理机理精绘", "XeLaTeX / TikZ 矢量机理图"}

    # Fallback to 1 Python candidate when neither xelatex nor headless browser is available
    monkeypatch.setattr("core.figures.mechanism_studio.find_xelatex", lambda: None)
    monkeypatch.setattr("core.figures.mechanism_studio.find_headless_browser", lambda *_a, **_kw: None)
    seen_roles.clear()
    res_no_tex = run_parallel_artists(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech_notex",
        topic="圆柱径向传热传质机理",
        kind="mechanism",
        artist_executor=fake_exec,
    )
    assert len(seen_roles) == 1
    assert res_no_tex["candidates"][0]["artist_title"] == "Python 物理机理精绘"


def test_plot_utils_shared_colorbar_and_tornado_sensitivity(tmp_path: Path) -> None:
    x = np.linspace(0, 10, 30)
    y = np.linspace(0, 2, 20)
    X, Y = np.meshgrid(x, y)
    Z1 = 25.0 + 35.0 * (1.0 - np.exp(-X / 4.0)) * (0.4 + 0.3 * Y)
    Z2 = 25.0 + 35.0 * (1.0 - np.exp(-X / 3.0)) * (0.4 + 0.3 * Y)

    fig, axes = subplot_grid("1x2", width_mm=160.0, palette="cur_npg")
    m1 = contour_field(axes[0], X, Y, Z1, cmap="inferno", colorbar=False, vmin=25, vmax=60)
    contour_field(axes[1], X, Y, Z2, cmap="inferno", colorbar=False, vmin=25, vmax=60)
    cbar = shared_colorbar(fig, m1, axes, label="温度 $T$ ($^\\circ\\mathrm{C}$)")
    assert cbar is not None
    pdf1, png1 = save_academic_figure(fig, tmp_path / "shared_cb.pdf", check_layout=False)
    assert pdf1.is_file() and png1.is_file()

    fig2, (ax2,) = subplot_grid("single", width_mm=130.0, palette="cur_npg")
    tornado_sensitivity(
        ax2,
        labels=["对流传质系数 $h_m$", "导热系数 $k$", "热风温度 $T_\\infty$", "目标含水率 $C^*$"],
        low_deltas=[-8.2, -2.4, 9.5, 4.1],
        high_deltas=[7.6, 2.1, -6.8, -3.5],
        unit="h",
        baseline_note="基准 $t^* = 57.18$ h",
    )
    pdf2, png2 = save_academic_figure(fig2, tmp_path / "tornado.pdf", check_layout=False)
    assert pdf2.is_file() and png2.is_file()
    geom = check_pdf_geometry(pdf2, expected_width_mm=130.0)
    assert geom["ok"] is True


def test_read_workspace_logs_fast_tail_mode(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_logs")
    ws.run_log_jsonl.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps(
            {
                "seq": i,
                "timestamp": "2026-12-21T12:00:00Z",
                "unit": "U5",
                "level": "info",
                "tag": "think",
                "message": f"log row #{i} " + ("x" * 120),
            }
        )
        for i in range(1, 2001)
    ]
    ws.run_log_jsonl.write_text("\n".join(lines) + "\n", encoding="utf-8")

    fast = read_workspace_logs("ws_logs", ws, after_seq=0, limit=400, full=False, unit_limit=400)
    assert len(fast["by_unit"]["U5"]) == 400
    assert len(fast["entries"]) == 400
    assert fast["total_by_unit"]["U5"] == 2000
    assert fast["truncated_by_unit"]["U5"] is True

    default_window = read_workspace_logs("ws_logs", ws, after_seq=0, limit=400, full=False)
    assert len(default_window["by_unit"]["U5"]) == 1000
    assert len(default_window["entries"]) == 400
    assert default_window["truncated_by_unit"]["U5"] is True

    full = read_workspace_logs("ws_logs", ws, after_seq=0, limit=0, full=True)
    assert len(full["by_unit"]["U5"]) == 2000
    assert full["truncated_by_unit"]["U5"] is False


def test_workbench_loads_gen_prefixed_html_flowcharts_in_html_live_mode(tmp_path: Path) -> None:
    from core.figures.workbench_service import load_workbench_figure

    ws = WorkspacePaths(tmp_path / "ws_flow")
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    html_src = ws.figures_dir / "gen_roadmap.html"
    html_src.write_text(
        "<!doctype html><html><head><style>@page{size:160mm 80mm;margin:0;}</style></head>"
        "<body><div class='node' data-edit='card'>阶段一</div></body></html>",
        encoding="utf-8",
    )
    ws.figures_registry_json.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": {
                    "fig01_roadmap": {
                        "fig_id": "fig01_roadmap",
                        "title": "总体技术路线",
                        "track": "html_katex",
                        "src_path": "figures/gen_roadmap.html",
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    payload = load_workbench_figure(ws, "ws_flow", "fig01_roadmap")
    assert payload["mode"] == "html_live"
    assert "阶段一" in payload["html_content"]


def test_workbench_history_version_preserves_editable_svg(tmp_path: Path) -> None:
    from core.figures.paperdraw_studio import (
        candidates_root,
        ensure_initial_history_snapshot,
        record_workbench_history_version,
        studio_root,
    )
    from core.figures.workbench_service import load_workbench_figure

    ws = WorkspacePaths(tmp_path / "ws_wb_svg")
    ws.figures_dir.mkdir(parents=True, exist_ok=True)
    # Create a tiny valid PNG + PDF + editable SVG
    svg_text = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="420" height="240" viewBox="0 0 420 240">'
        '<g id="text_1"><text x="20" y="30" fill="#1e293b">表面加密网格映射</text></g>'
        '<g id="line2d_1"><path d="M10 100 L300 100" stroke="#0072B2" fill="none"/></g>'
        "</svg>"
    )
    (ws.figures_dir / "fig_mech.svg").write_text(svg_text, encoding="utf-8")
    (ws.figures_dir / "fig_mech.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    ws.figures_registry_json.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": {
                    "fig_mech": {
                        "fig_id": "fig_mech",
                        "title": "表面加密网格映射",
                        "track": "tikz",
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    init_state = ensure_initial_history_snapshot(ws, "fig_mech")
    assert init_state["selected_candidate"] == "v1"
    assert (studio_root(ws, "fig_mech") / "v1" / "picture.svg").is_file()
    assert (candidates_root(ws, "fig_mech") / "v1" / "figure.svg").is_file()

    # Simulate edited SVG written by workbench save, then recorded to history
    edited_svg = svg_text.replace("表面加密网格映射", "已修改表面加密网格")
    (ws.figures_dir / "fig_mech.svg").write_text(edited_svg, encoding="utf-8")
    wb_state = record_workbench_history_version(ws, "fig_mech", title="表面加密网格映射", summary="修改文字颜色")
    wb_ver = wb_state["selected_candidate"]
    assert wb_ver.startswith("wb_")
    assert (studio_root(ws, "fig_mech") / wb_ver / "picture.svg").is_file()
    assert (candidates_root(ws, "fig_mech") / wb_ver / "figure.svg").is_file()

    loaded = load_workbench_figure(ws, "ws_wb_svg", "fig_mech", artist_id=wb_ver)
    assert loaded["mode"] == "data"
    assert "已修改表面加密网格" in loaded["svg_content"]
    assert "<text " in loaded["svg_content"]


def test_geometry_gate_blocks_opaque_white_cutout_patches_and_allows_clean_callouts(tmp_path: Path) -> None:
    from core.figures.plot_utils import add_clean_callout, reserve_headroom
    from core.figures.tikz_engine import wrap_tikz_document
    from core.figures.color_context import resolve_effective_color_context

    # 1. Multi-line borderless white rectangle punching a cutout through underlying rays -> MUST fail as opaque_label_patch
    bad_patch_pdf = tmp_path / "bad_white_patch.pdf"
    doc = pymupdf.open()
    pg = doc.new_page(width=420, height=220)
    pg.draw_line((40, 80), (360, 120), color=(0.75, 0.25, 0.2), width=1.6)
    pg.draw_line((40, 92), (360, 132), color=(0.75, 0.25, 0.2), width=1.6)
    pg.draw_rect(pymupdf.Rect(140, 82, 235, 118), fill=(1.0, 1.0, 1.0), color=None)
    pg.insert_text((148, 96), "Solar Cone", fontsize=10, color=(0.1, 0.1, 0.1))
    pg.insert_text((148, 110), "sigma = 4.65 mrad", fontsize=9.5, color=(0.1, 0.1, 0.1))
    doc.save(str(bad_patch_pdf))
    doc.close()

    res_patch = check_pdf_geometry(bad_patch_pdf, expected_width_mm=150.0)
    patch_codes = [i["code"] for i in res_patch["issues"] if i["severity"] != "info"]
    assert res_patch["ok"] is False
    assert "opaque_label_patch" in patch_codes

    # 2. Clean Matplotlib leader callout + contour-outline short symbol -> MUST pass with zero white-box cutouts
    fig, (ax,) = subplot_grid("single", width_mm=140.0, palette="cur_npg")
    x = np.linspace(0.0, 10.0, 80)
    ax.plot(x, np.sin(x) + 2.0, color="#1f4e79", lw=1.8, label="Flux")
    reserve_headroom(ax, top=0.25)
    add_clean_callout(ax, "Peak flux", xy=(1.57, 3.0), xytext=(3.6, 3.45), mode="leader")
    add_clean_callout(ax, r"$\theta$", xy=(5.0, np.sin(5.0) + 2.0), mode="outline")
    clean_pdf, _ = save_academic_figure(fig, tmp_path / "clean_callouts.pdf", check_layout=True)
    res_clean = check_pdf_geometry(clean_pdf, expected_width_mm=140.0)
    clean_codes = [i["code"] for i in res_clean["issues"] if i["severity"] != "info"]
    assert "opaque_label_patch" not in clean_codes
    assert "line_through_text" not in clean_codes

    # 3. TikZ shared styles keep `lbl` transparent (no white cutout box) and provide tight `symlbl`
    wrapped = wrap_tikz_document(r"\begin{tikzpicture}\node[lbl] {A};\end{tikzpicture}", color_ctx=resolve_effective_color_context())
    lbl_line = next(ln for ln in wrapped.splitlines() if "lbl/.style=" in ln and "symlbl" not in ln)
    assert "fill=white" not in lbl_line
    assert "symlbl/.style=" in wrapped


def test_multipanel_grid_symmetry_and_headroom_decoupled_across_layouts() -> None:
    from core.figures.plot_utils import add_clean_callout, auto_legend, reserve_headroom
    from lib.visualization.quality import multipanel_outer_stretch

    # Verify decoupled support across arbitrary multi-panel grids (e.g., 3x2, 2x2, 1x3)
    for layout in ("3x2", "2x2", "1x3"):
        fig, axes = subplot_grid(layout, width_mm=160.0, palette="cur_npg")
        x = np.linspace(0, 6, 40)
        for idx, ax in enumerate(axes):
            y = np.linspace(0.1, 1.0, 40) + 0.08 * idx
            ax.plot(x, y, label="Series A")
            ax.plot(x, 1.1 - 0.8 * y, label="Series B")
            ax.set_title(f"({chr(97 + idx)}) Panel {idx + 1}", loc="left", fontsize=9.0, fontweight="bold")
            reserve_headroom(ax, top=0.22)
            auto_legend(ax)
            add_clean_callout(ax, "Opt", xy=(3.0, float(y[20])), xytext=(4.2, float(y.max()) * 1.08), mode="leader")
        issues = multipanel_outer_stretch(fig)
        plt.close(fig)
        assert issues == [], f"Unexpected stretch/asymmetry in {layout}: {issues}"

    # Runaway unclipped text outside a 3x2 grid panel MUST be caught by multipanel_outer_stretch
    fig_bad, axes_bad = subplot_grid("3x2", width_mm=160.0, palette="cur_npg")
    for ax in axes_bad:
        ax.plot([0, 1], [0, 1])
    axes_bad[1].text(1.55, 0.5, "Runaway outside annotation stretching grid", transform=axes_bad[1].transAxes, clip_on=False)
    bad_issues = multipanel_outer_stretch(fig_bad)
    plt.close(fig_bad)
    assert any("外溢文字" in msg for msg in bad_issues)
