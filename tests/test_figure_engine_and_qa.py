"""Tests for upgraded plot_utils engine, text budget gate, bitmap/layout wiring, and track-aware vision client."""

from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

import httpx
import numpy as np
import pymupdf
import pytest
from PIL import Image

from core.figures.checker import inspect_figure
from core.figures.plot_utils import (
    auto_legend,
    bar_compare,
    consolidate_shared_legends,
    declutter_axes,
    distribution_plot,
    dynamic_limits,
    forest_plot,
    get_palette,
    highlight_method,
    label_panels,
    residual_diagnostic,
    resolve_aspect_fraction,
    save_academic_figure,
    select_workspace_palette,
    set_paper_placement,
    uncertainty_band,
    vector_heatmap,
)
from core.figures.vision_client import (
    VisionEndpointConfig,
    _extract_json_verdict,
    encode_image_for_vision,
    review_image_with_vision,
    select_vision_prompt,
)
from core.workspace.paths import WorkspacePaths
from lib.gate.checks import u4_checks
from lib.visualization.quality import legend_data_overlap, read_pdf_figure_metadata
from lib.visualization.text_budget import (
    evaluate_axis_or_legend_label,
    evaluate_inplot_text,
    scan_script_text_budget,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_workspace_palette_determinism_and_aspect_tiered_placement(tmp_path: Path) -> None:
    p1 = select_workspace_palette("project_alpha")
    p2 = select_workspace_palette("project_alpha")
    assert p1 == p2 and p1 != "ink_print"
    assert len(get_palette("auto")) >= 6

    assert resolve_aspect_fraction(0.60) == pytest.approx(0.94)
    assert resolve_aspect_fraction(1.00) == pytest.approx(0.74)
    assert resolve_aspect_fraction(1.50) == pytest.approx(0.58)

    fig, ax = set_paper_placement(width_mm=160.0, aspect=1.0, nrows=2, ncols=2, lang="en")
    for idx, sub in enumerate(np.ravel(ax)):
        sub.plot([0, 1, 2], [idx, idx + 1, idx + 0.5], label="Proposed")
    label_panels(ax)
    pdf_path, png_path = save_academic_figure(fig, tmp_path / "fig_grid.pdf")
    assert pdf_path.is_file() and png_path.is_file()

    meta = read_pdf_figure_metadata(pdf_path)
    assert meta["placed_width_mm"] == pytest.approx(160.0 * 0.74, abs=0.2)
    assert meta.get("layout_issues") in (None, [])


def test_auto_legend_relocates_away_from_curves_and_shared_legend_consolidates(tmp_path: Path) -> None:
    # Curve occupies the upper-right and upper-left bands; auto_legend should pick a clear spot or outside.
    fig, ax = set_paper_placement(width_mm=160.0, aspect=0.60, lang="en")
    declutter_axes(ax)
    x = np.linspace(0.0, 10.0, 80)
    highlight_method(ax, x, np.full_like(x, 0.92), label="Upper Bound Curve", is_primary=True)
    highlight_method(ax, x, 0.85 - 0.01 * x, label="Secondary High Curve", is_primary=False, series_index=1)
    ax.set_ylim(0.0, 1.0)
    leg = auto_legend(ax, loc="upper right")
    assert leg is not None
    assert legend_data_overlap(fig) == []
    pdf, _ = save_academic_figure(fig, tmp_path / "fig_auto_leg.pdf")
    meta = read_pdf_figure_metadata(pdf)
    assert not meta.get("layout_issues")

    # Multi-panel shared legend consolidation removes per-panel duplicates.
    fig2, (a1, a2) = set_paper_placement(width_mm=160.0, aspect=0.48, ncols=2, lang="en")
    for ax_i, mult in ((a1, 1.0), (a2, 1.5)):
        highlight_method(ax_i, x, mult * np.sin(x), label="Model A", is_primary=True)
        highlight_method(ax_i, x, mult * np.cos(x), label="Baseline B", is_primary=False, series_index=1)
        ax_i.legend()
    shared = consolidate_shared_legends(fig2, (a1, a2), loc="top")
    assert shared is not None
    assert a1.get_legend() is None and a2.get_legend() is None
    save_academic_figure(fig2, tmp_path / "fig_shared.pdf")


def test_publication_plot_primitives_render_cleanly(tmp_path: Path) -> None:
    # 1. uncertainty_band + dynamic_limits
    fig1, ax1 = set_paper_placement(width_mm=160.0, aspect=0.58, lang="en")
    declutter_axes(ax1)
    t = np.linspace(0, 10, 30)
    mean = np.exp(-0.2 * t) + 1.0
    uncertainty_band(ax1, t, mean, mean - 0.15, mean + 0.15, label="Forecast", band_label="95% CI")
    lo, hi = dynamic_limits(ax1, np.concatenate([mean - 0.15, mean + 0.15]), include_zero=False)
    assert lo < float((mean - 0.15).min()) and hi > float((mean + 0.15).max())
    auto_legend(ax1)
    p1, _ = save_academic_figure(fig1, tmp_path / "fig_band.pdf")
    assert p1.is_file()

    # 2. bar_compare
    fig2, ax2 = set_paper_placement(width_mm=160.0, aspect=0.58, lang="en")
    bar_compare(
        ax2,
        ["Q1", "Q2", "Q3"],
        {"Proposed": [12.4, 18.2, 15.6], "Baseline": [10.1, 14.5, 13.0]},
        errors={"Proposed": [0.8, 1.1, 0.9], "Baseline": [0.7, 1.0, 0.8]},
        show_values=True,
    )
    auto_legend(ax2)
    p2, _ = save_academic_figure(fig2, tmp_path / "fig_bar.pdf")
    assert p2.is_file()

    # 3. forest_plot
    fig3, ax3 = set_paper_placement(width_mm=160.0, aspect=0.58, lang="en")
    forest_plot(ax3, ["Factor A", "Factor B", "Factor C"], [1.35, 0.82, 1.72], [1.05, 0.61, 1.25], [1.74, 1.10, 2.31])
    p3, _ = save_academic_figure(fig3, tmp_path / "fig_forest.pdf")
    assert p3.is_file()

    # 4. distribution_plot (raincloud)
    rng = np.random.default_rng(7)
    fig4, ax4 = set_paper_placement(width_mm=160.0, aspect=0.58, lang="en")
    distribution_plot(ax4, [rng.normal(0.0, 1.0, 60), rng.normal(1.2, 0.8, 60)], labels=["Ctrl", "Treat"])
    p4, _ = save_academic_figure(fig4, tmp_path / "fig_rain.pdf")
    assert p4.is_file()

    # 5. residual_diagnostic + vector_heatmap
    fig5, _ = residual_diagnostic(rng.normal(0.0, 0.5, 40), lang="en")
    p5, _ = save_academic_figure(fig5, tmp_path / "fig_res.pdf")
    assert p5.is_file()

    fig6, ax6 = set_paper_placement(width_mm=160.0, aspect=0.68, lang="en")
    vector_heatmap(ax6, np.array([[1.0, 0.4, -0.2], [0.4, 1.0, 0.7], [-0.2, 0.7, 1.0]]), row_labels=["A", "B", "C"], col_labels=["A", "B", "C"], annotate="auto")
    p6, _ = save_academic_figure(fig6, tmp_path / "fig_hm.pdf")
    assert p6.is_file()


def test_text_budget_allows_anchors_and_rejects_inplot_prose(tmp_path: Path) -> None:
    # Allowed concise labels & numeric anchors.
    assert evaluate_inplot_text("a") is None
    assert evaluate_inplot_text("(b)") is None
    assert evaluate_inplot_text("Gain: +18.4%\nMIPGap: 0.21%") is None
    assert evaluate_inplot_text("ROI 下限 3.0") is None
    assert evaluate_inplot_text(r"$\pm 1$ mm") is None
    assert evaluate_axis_or_legend_label("峰值冲击力 $F_{peak}$ (BW)") is None

    # Disallowed prose/conclusions inside figures.
    assert evaluate_inplot_text("因此最优解取 8 个点，明显优于基线。") is not None
    assert evaluate_inplot_text("Therefore this model proves that cost drops sharply.") is not None
    assert evaluate_inplot_text("全区间贴死下限；详见正文分析", is_figtext=True) is not None
    assert evaluate_axis_or_legend_label("相对基线的改进百分比；此处误差棒为两端 95% CI 保守组合，详见正文第 3 节。") is not None

    # AST script scan catches direct literals, variables, and f-strings.
    good_py = tmp_path / "gen_good.py"
    good_py.write_text(
        'import json\n'
        'data = json.load(open("results/metrics.json"))\n'
        'ax.set_xlabel("Iteration")\n'
        'ax.text(0.5, 0.5, f"RMSE={data[\'rmse\']:.2f}")\n'
        'fig.text(0.01, 0.96, "a")\n',
        encoding="utf-8",
    )
    assert scan_script_text_budget(good_py) == []

    bad_py = tmp_path / "gen_bad.py"
    bad_py.write_text(
        'note = "综上所述，模型在所有测试集上均显著优于基线方案。"\n'
        'ax.text(0.2, 0.8, note)\n'
        'ax.annotate(f"因此最优成本为 {val:.1f} 元。", xy=(1, 2))\n'
        'fig.text(0.1, 0.02, "注：本图汇总了三组不同场景下的全部实验参数与完整结论说明")\n',
        encoding="utf-8",
    )
    bad_findings = scan_script_text_budget(bad_py)
    assert len(bad_findings) == 3
    assert all(f["code"] == "figure_prose_overflow" for f in bad_findings)


def test_checker_and_u4_gates_catch_blank_pdf_layout_occlusion_and_text_budget(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_qa")
    ws.ensure_dirs("standalone_pdf")

    # 1. Completely blank PDF fails both inspect_figure and u4_checks.
    blank_pdf = ws.figures_dir / "fig_blank.pdf"
    doc = pymupdf.open()
    doc.new_page(width=453.5, height=240.0)
    doc.save(blank_pdf)
    doc.close()

    blank_res = inspect_figure(ws, fig_id="fig_blank", pdf_path=blank_pdf, vision_fn=lambda *_: (0, []))
    assert blank_res.exit_code == 1 and not blank_res.mechanical_passed
    assert any(i["code"] == "bitmap_quality_error" for i in blank_res.issues)
    assert u4_checks.check_figure_pdf_quality(ws.work_dir) == 1
    blank_pdf.unlink()

    # 2. Intentional legend-on-curve occlusion (bypassing auto_legend) is captured in PDF metadata and flagged.
    fig, ax = set_paper_placement(width_mm=160.0, aspect=0.58, lang="en")
    x = np.linspace(0.0, 10.0, 100)
    ax.plot(x, np.full_like(x, 0.5), label="Flat Center Curve", linewidth=2.0)
    ax.set_ylim(0.0, 1.0)
    ax.legend(loc="center")
    occ_pdf, _ = save_academic_figure(fig, ws.figures_dir / "fig_occ.pdf", check_layout=True)

    occ_res = inspect_figure(ws, fig_id="fig_occ", pdf_path=occ_pdf, vision_fn=lambda *_: (0, []))
    assert occ_res.exit_code == 1 and not occ_res.mechanical_passed
    assert any(i["code"] == "layout_occlusion" for i in occ_res.issues)
    assert u4_checks.check_figure_pdf_quality(ws.work_dir) == 1

    # 3. U4 CLI runs figure_text_budget check properly.
    prose_src = ws.figures_dir / "gen_fig_prose.py"
    prose_src.write_text('ax.text(0.5, 0.5, "因此模型收敛速度显著优于全部对比算法。")\n', encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-m", "lib.gate", "--root", str(ws.work_dir), "one", "figure_text_budget", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert proc.returncode == 1
    assert json.loads(proc.stdout)["summary"]["verdict_state"] == "fail"


def test_vision_client_track_prompts_compression_notes_edges_and_retry(tmp_path: Path) -> None:
    # 1. Track-specific prompt routing.
    assert "DATA FIGURE" in select_vision_prompt("figure", "matplotlib")
    assert "DIAGRAM / FLOWCHART" in select_vision_prompt("figure", "html_katex")
    assert "paper page" in select_vision_prompt("pdf_page", "")

    # 2. Notes remain info (exit 0); dangling edges auto-escalate (exit 1); truncated JSON -> exit 2.
    code_ok, items_ok = _extract_json_verdict('{"verdict":"pass","issues":[],"notes":["Slightly wider margin possible"]}')
    assert code_ok == 0 and any(i["severity"] == "info" and i["code"] == "vision_polish_note" for i in items_ok)

    code_edge, items_edge = _extract_json_verdict(
        '{"verdict":"pass","edges":[{"from":"A","to":"B","connected":false}],"issues":[]}'
    )
    assert code_edge == 1 and any(i["code"] == "dangling_connector" for i in items_edge)

    code_trunc, items_trunc = _extract_json_verdict('{"verdict":"pass"', truncated=True)
    assert code_trunc == 2 and items_trunc[0]["code"] == "vision_truncated"

    # 3. Large image compression triggers JPEG downscaling.
    big_png = tmp_path / "huge.png"
    Image.fromarray(np.zeros((2600, 2600, 3), dtype=np.uint8)).save(big_png)
    b64, mime = encode_image_for_vision(big_png, max_side=1200)
    assert mime == "image/jpeg"
    assert base64.b64decode(b64)[:2] == b"\xff\xd8"

    # 4. OpenAI reasoning_effort 400 fallback + transient 502 retry recovery.
    small_png = tmp_path / "small.png"
    Image.fromarray(np.full((200, 300, 3), 240, dtype=np.uint8)).save(small_png)

    seen_payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        seen_payloads.append(body)
        if len(seen_payloads) == 1:
            return httpx.Response(502, text="bad gateway")
        if len(seen_payloads) == 2 and "reasoning_effort" in body:
            return httpx.Response(400, text='{"error":"unsupported field: reasoning_effort"}')
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": '{"verdict":"pass","issues":[],"notes":[]}'},
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    cfg = VisionEndpointConfig(
        api_type="openai-chat-completions",
        base_url="https://vision.example/v1",
        model_id="vision-test",
        api_key="sk-test",
        reasoning_effort="low",
    )
    try:
        rc, issues = review_image_with_vision(
            small_png,
            {"fig_id": "fig_arch", "track": "html_katex"},
            config=cfg,
            http_client=client,
            sleep_fn=lambda _: None,
        )
    finally:
        client.close()

    assert rc == 0 and issues == []
    assert len(seen_payloads) == 3
    assert seen_payloads[0]["reasoning_effort"] == "low"
    assert "reasoning_effort" not in seen_payloads[2]
    assert "DIAGRAM / FLOWCHART" in seen_payloads[2]["messages"][0]["content"][0]["text"]
