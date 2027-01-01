"""Batch 1 regression tests for Track 1 figure pipeline fixes (B1, B3, B4, B6, B7, B8)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import matplotlib.pyplot as plt
import pymupdf
import pytest

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.figures import checker, figure_history, figure_regen, html_export, mechanism_studio, svg_live_utils, workbench_service
from core.figures.color_context import resolve_effective_color_context
from core.figures.palette_engine import derive_palette_tokens, mix_hex, order_colors_for_diagram
from core.figures.plot_utils import get_palette, set_paper_placement, subplot_grid
from core.workspace.paths import WorkspacePaths


def _make_pdf(path: Path, text: str = "Test Figure", *, w: float = 453.5, h: float = 280.0) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    pg = doc.new_page(width=w, height=h)
    pg.insert_text((36, 60), text, fontsize=11)
    doc.save(str(path))
    doc.close()
    return path.read_bytes()


# ---------------------------------------------------------------------------
# B1: diagram_role_order bidirectional color mismatch & 2.5D CSS var slots
# ---------------------------------------------------------------------------


def test_b1_svg_export_defaults_diagram_role_order_false_and_normalizer_orders_for_diagram(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: list[dict[str, Any]] = []

    def _fake_export_html_to_pdf(html_path: Path, out_pdf: Path, **kw: Any) -> Any:
        captured.append(kw)
        out_pdf.write_bytes(b"%PDF-1.4\n")
        if kw.get("out_png"):
            Path(kw["out_png"]).write_bytes(b"PNG")
        return SimpleNamespace(ok=True, width_mm=160.0)

    monkeypatch.setattr(svg_live_utils, "export_html_to_pdf", _fake_export_html_to_pdf)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 200"><rect width="40" height="40" fill="#E64B35"/></svg>'
    res = svg_live_utils.export_svg_to_pdf_and_png(
        svg, tmp_path / "a.pdf", tmp_path / "a.png", palette_id="cur_npg"
    )
    assert res.ok is True
    assert captured and captured[0]["diagram_role_order"] is False

    # normalize_html_hardcoded_svg_colors reorders cur_npg colors so red (#E64B35) maps to accent slot, NOT --c1
    npg_raw = list(resolve_effective_color_context(palette_id="cur_npg", respect_env=False).raw_colors)
    ordered = order_colors_for_diagram(npg_raw)
    assert ordered[0] != npg_raw[0]  # cur_npg starts with coral red; diagram_role_order promotes cool anchor to --c1
    c1_light = mix_hex(ordered[0], "#FFFFFF", 0.62)
    c1_dark = mix_hex(ordered[0], "#0F172A", 0.28)
    html_in = (
        f'<html><body><svg viewBox="0 0 100 100">'
        f'<rect fill="{ordered[0]}"/><rect fill="{c1_light}"/><rect fill="{c1_dark}"/><rect fill="{npg_raw[0]}"/>'
        f"</svg></body></html>"
    )
    norm_diag = svg_live_utils.normalize_html_hardcoded_svg_colors(
        html_in, palette_colors=npg_raw, diagram_role_order=True
    )
    assert f'fill="var(--c1, {ordered[0]})"' in norm_diag
    assert f'fill="var(--c1-light, {c1_light})"' in norm_diag
    assert f'fill="var(--c1-dark, {c1_dark})"' in norm_diag
    assert f'fill="var(--c1, {npg_raw[0]})"' not in norm_diag


def test_b1_native_palette_skips_html_svg_normalization(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_native")
    ws.ensure_dirs()
    raw_html = '<!doctype html><html><body><svg viewBox="0 0 100 100"><rect fill="#E64B35" width="50" height="50"/></svg></body></html>'
    (ws.figures_dir / "fig_nat.html").write_text(raw_html, encoding="utf-8")
    ws.figures_registry_json.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": {
                    "fig_nat": {
                        "fig_id": "fig_nat",
                        "title": "Native",
                        "track": "html_katex",
                        "workbench_mode": "html_live",
                        "palette": "native",
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    wb = workbench_service.load_workbench_figure(ws, "proj", "fig_nat")
    assert wb["mode"] == "html_live"
    assert wb["palette_id"] == "native"
    assert 'fill="#E64B35"' in wb["html_content"]
    assert "var(--c" not in wb["html_content"]

    # Also verify _sync_artist_outputs_to_candidates skips normalization when palette_id == "native"
    sdir = tmp_path / "s_nat"
    cdir = tmp_path / "c_nat"
    sdir.mkdir()
    (sdir / "picture.html").write_text(raw_html, encoding="utf-8")
    native_ctx = resolve_effective_color_context(palette_id="native", respect_env=False)
    assert native_ctx.palette_id == "native"
    figure_history._sync_artist_outputs_to_candidates(sdir, cdir, color_ctx=native_ctx)
    assert 'fill="#E64B35"' in (cdir / "figure.html").read_text(encoding="utf-8")
    assert "var(--c" not in (cdir / "figure.html").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# B3: mechanism_studio cross-round stale state, final-round physics audit, process hooks
# ---------------------------------------------------------------------------


def test_b3_mechanism_studio_crashed_final_round_rolls_back_and_final_round_physics_audits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_b3")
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
    fake_vcfg = SimpleNamespace(model_id="gpt-4o")
    monkeypatch.setattr(mechanism_studio, "resolve_figure_artist_route", lambda *a, **kw: fake_route)
    monkeypatch.setattr(mechanism_studio, "resolve_route_credential", lambda *a, **kw: "sk-test")
    monkeypatch.setattr(mechanism_studio, "resolve_vision_config", lambda *a, **kw: fake_vcfg)
    monkeypatch.setattr(mechanism_studio, "_model_id_supports_vision", lambda _m: True)
    monkeypatch.setattr(mechanism_studio, "_route_has_strong_vision", lambda _r: False)

    # Case 1: Round 0 succeeds with 1 physics issue (saved as best backup).
    # Round 1 writes broken HTML and export FAILS (leaving old picture.pdf on disk!).
    # Must NOT overwrite best backup with broken HTML, and MUST roll back to Round 0!
    wdir1 = tmp_path / "b3_c1"
    wdir1.mkdir(parents=True)
    hooks_seen: list[tuple[str, int]] = []

    class _RunnerC1:
        engine_mode = "custom"

        def __init__(self, *_a: Any, **_kw: Any) -> None:
            pass

        def run_turn(self, **kw: Any) -> Any:
            if kw.get("on_process_start"):
                kw["on_process_start"](101)
            (kw["work_dir"] / "picture.html").write_text("<html>valid-r0</html>", encoding="utf-8")
            if kw.get("on_process_exit"):
                kw["on_process_exit"](101)
            return SimpleNamespace(session_id="s1", response_text="", timed_out=False, cancelled=False, error_message="", stderr_tail="")

        def resume_turn(self, **kw: Any) -> Any:
            if kw.get("on_process_start"):
                kw["on_process_start"](102)
            (kw["work_dir"] / "picture.html").write_text("<html>broken-r1</html>", encoding="utf-8")
            if kw.get("on_process_exit"):
                kw["on_process_exit"](102)
            return SimpleNamespace(session_id="s1", response_text="", timed_out=False, cancelled=False, error_message="", stderr_tail="")

    def _export_c1(src: Path, out_pdf: Path, **kw: Any) -> Any:
        raw = src.read_bytes()
        if b"broken-r1" in raw:
            # Export fails while leaving stale r0 out_pdf untouched on disk
            return SimpleNamespace(ok=False, dom_audit={}, error="Chromium crash")
        out_pdf.write_bytes(b"%PDF-1.4\n" + raw)
        if kw.get("out_png"):
            Path(kw["out_png"]).write_bytes(b"PNG-" + raw)
        return SimpleNamespace(ok=True, dom_audit={"issues": []}, error="")

    monkeypatch.setattr(mechanism_studio, "ZCodeRunner", _RunnerC1)
    monkeypatch.setattr(mechanism_studio, "export_html_to_pdf", _export_c1)
    monkeypatch.setattr(
        mechanism_studio,
        "check_pdf_geometry",
        lambda _p, **_kw: {"issues": [], "drawing_count": 80, "min_font_pt": 8.0, "blank_bottom_ratio": 0.05},
    )
    monkeypatch.setattr(
        mechanism_studio,
        "review_mechanism_physics_with_vision",
        lambda _p, **_kw: (1, [{"code": "physics_minor", "severity": "major", "description": "minor arrow"}]),
    )

    res1 = mechanism_studio._run_persistent_artist_turn(
        artist_id="artist_1",
        prompt="draw",
        wdir=wdir1,
        hdir=wdir1 / "home",
        ws=ws,
        ref_texts=[],
        width_mm=160.0,
        color_ctx=color_ctx,
        render_engine="svg25d",
        kind="mechanism",
        profile=SimpleNamespace(proxy=None),
        app_paths=app_paths,
        api_key="sk-test",
        max_repair_rounds=1,
        on_process_start=lambda pid: hooks_seen.append(("start", pid)),
        on_process_exit=lambda pid: hooks_seen.append(("exit", pid)),
    )
    assert "valid-r0" in (wdir1 / "picture.html").read_text(encoding="utf-8")
    assert res1["geom"]["drawing_count"] == 80
    assert hooks_seen == [("start", 101), ("exit", 101), ("start", 102), ("exit", 102)]

    # Case 2: Round 0 fails mechanical check -> Round 1 (final round) passes mechanical check ->
    # FIRST physics vision audit MUST STILL RUN on the final round!
    wdir2 = tmp_path / "b3_c2"
    wdir2.mkdir(parents=True)
    phys_calls = {"n": 0}

    class _RunnerC2:
        engine_mode = "custom"

        def __init__(self, *_a: Any, **_kw: Any) -> None:
            pass

        def run_turn(self, **kw: Any) -> Any:
            (kw["work_dir"] / "picture.html").write_text("<html>mech-fail-r0</html>", encoding="utf-8")
            return SimpleNamespace(session_id="s2", response_text="", timed_out=False, cancelled=False, error_message="", stderr_tail="")

        def resume_turn(self, **kw: Any) -> Any:
            (kw["work_dir"] / "picture.html").write_text("<html>mech-pass-r1</html>", encoding="utf-8")
            return SimpleNamespace(session_id="s2", response_text="", timed_out=False, cancelled=False, error_message="", stderr_tail="")

    def _export_c2(src: Path, out_pdf: Path, **kw: Any) -> Any:
        raw = src.read_bytes()
        out_pdf.write_bytes(b"%PDF-1.4\n" + raw)
        if kw.get("out_png"):
            Path(kw["out_png"]).write_bytes(b"PNG-" + raw)
        dom_issues = [{"code": "dom_text_overflow", "severity": "major", "description": "overflow"}] if b"mech-fail-r0" in raw else []
        return SimpleNamespace(ok=True, dom_audit={"issues": dom_issues}, error="")

    def _phys_c2(_png: Path, **_kw: Any) -> tuple[int, list[dict[str, Any]]]:
        phys_calls["n"] += 1
        return 1, [{"code": "physics_direction_error", "severity": "major", "description": "Flux reversed"}]

    monkeypatch.setattr(mechanism_studio, "ZCodeRunner", _RunnerC2)
    monkeypatch.setattr(mechanism_studio, "export_html_to_pdf", _export_c2)
    monkeypatch.setattr(mechanism_studio, "review_mechanism_physics_with_vision", _phys_c2)

    res2 = mechanism_studio._run_persistent_artist_turn(
        artist_id="artist_1",
        prompt="draw",
        wdir=wdir2,
        hdir=wdir2 / "home",
        ws=ws,
        ref_texts=[],
        width_mm=160.0,
        color_ctx=color_ctx,
        render_engine="svg25d",
        kind="mechanism",
        profile=SimpleNamespace(proxy=None),
        app_paths=app_paths,
        api_key="sk-test",
        max_repair_rounds=1,
    )
    assert phys_calls["n"] == 1
    assert any(i["code"] == "physics_direction_error" for i in res2["vision_issues"])


# ---------------------------------------------------------------------------
# B4: 3-engine stale source cleanup, undo snapshot, active carrier preservation, regen base artifact isolation
# ---------------------------------------------------------------------------


def test_b4_three_engine_carrier_cleanup_undo_and_base_artifact_isolation(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_b4")
    ws.ensure_dirs()
    fig_id = "fig_mech3"
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)

    # Seed an existing Python mechanism on disk + stale .tex & .svg
    _make_pdf(ws.figures_dir / f"{fig_id}.pdf", "Old Python")
    (ws.figures_dir / f"{fig_id}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    (ws.figures_dir / f"gen_{fig_id}.py").write_text("# old py\n", encoding="utf-8")
    (ws.figures_dir / f"{fig_id}.tex").write_text("% old tex\n", encoding="utf-8")
    (ws.figures_dir / f"{fig_id}.svg").write_text("<svg viewBox='0 0 100 100'/>", encoding="utf-8")

    # Install an svg25d HTML candidate -> must remove stale gen_*.py AND *.tex, while snapshotting .tex & .svg!
    cand_svg25d = tmp_path / "cand_svg25d"
    cand_svg25d.mkdir()
    _make_pdf(cand_svg25d / "picture.pdf", "New 2.5D")
    (cand_svg25d / "picture.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    (cand_svg25d / "picture.html").write_text("<html><body><div class='fig'>2.5D</div></body></html>", encoding="utf-8")
    meta_svg25d = {
        "artist_id": "v2",
        "artist_title": "版本 2 · 2.5D",
        "emphasis": "svg25d",
        "score": 95.0,
        "mechanical_passed": True,
        "min_font_pt": 9.0,
        "drawing_count": 40,
        "render_engine": "svg25d",
        "png_path": "",
    }
    inst = figure_history._install_candidate_into_figures(
        ws,
        fig_id=fig_id,
        artist_dir=cand_svg25d,
        cand_meta=meta_svg25d,
        all_candidates=[meta_svg25d],
        caption="机理图",
        title="机理图",
        color_ctx=color_ctx,
        width_mm=160.0,
        reference_template_id="",
        kind="mechanism",
        create_snapshot=True,
    )
    assert (ws.figures_dir / f"{fig_id}.html").is_file()
    assert not (ws.figures_dir / f"gen_{fig_id}.py").exists()
    assert not (ws.figures_dir / f"{fig_id}.tex").exists()
    assert inst["patch_id"]
    from core.patch.versions import VersionStore
    snap_dir = VersionStore(ws).snapshot_dir(inst["patch_id"]) / "files" / "figures"
    assert (snap_dir / f"{fig_id}.tex").is_file()
    assert (snap_dir / f"{fig_id}.svg").is_file()

    # Now install a TikZ candidate -> must remove stale .html AND .py!
    cand_tikz = tmp_path / "cand_tikz"
    cand_tikz.mkdir()
    _make_pdf(cand_tikz / "picture.pdf", "New TikZ")
    (cand_tikz / "picture.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    (cand_tikz / "diagram.tex").write_text(r"\begin{tikzpicture}\draw (0,0)--(1,1);\end{tikzpicture}", encoding="utf-8")
    meta_tikz = {**meta_svg25d, "artist_id": "v3", "render_engine": "tikz"}
    figure_history._install_candidate_into_figures(
        ws,
        fig_id=fig_id,
        artist_dir=cand_tikz,
        cand_meta=meta_tikz,
        all_candidates=[meta_svg25d, meta_tikz],
        caption="机理图",
        title="机理图",
        color_ctx=color_ctx,
        width_mm=160.0,
        reference_template_id="",
        kind="mechanism",
        create_snapshot=False,
    )
    assert (ws.figures_dir / f"{fig_id}.tex").is_file()
    assert not (ws.figures_dir / f"{fig_id}.html").exists()
    assert not (ws.figures_dir / f"gen_{fig_id}.py").exists()

    # ensure_initial_history_snapshot preserves render_engine="svg25d" & studio_kind="mechanism" and ignores stale .py
    ws2 = WorkspacePaths(tmp_path / "ws_b4_init")
    ws2.ensure_dirs()
    fid2 = "fig_25d_only"
    _make_pdf(ws2.figures_dir / f"{fid2}.pdf", "2.5D")
    (ws2.figures_dir / f"{fid2}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    (ws2.figures_dir / f"{fid2}.html").write_text("<html><body>25d</body></html>", encoding="utf-8")
    (ws2.figures_dir / f"gen_{fid2}.py").write_text("# stale py\n", encoding="utf-8")
    ws2.figures_registry_json.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": {
                    fid2: {
                        "fig_id": fid2,
                        "title": "2.5D 机理",
                        "track": "html_katex",
                        "studio_kind": "mechanism",
                        "render_engine": "svg25d",
                        "workbench_mode": "html_live",
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    st_init = figure_history.ensure_initial_history_snapshot(ws2, fid2)
    assert st_init["kind"] == "mechanism"
    assert st_init["candidates"][0]["render_engine"] == "svg25d"
    assert (figure_history.studio_root(ws2, fid2) / "v1" / "picture.html").is_file()
    assert not (figure_history.studio_root(ws2, fid2) / "v1" / "plot.py").exists()

    # _resolve_base_version_artifacts does NOT leak top-level gen_*.py when chosen version has HTML artifacts
    base = figure_regen._resolve_base_version_artifacts(ws2, fid2, st_init, base_artist_id="v1")
    assert base["html_path"] is not None
    assert base["py_path"] is None


# ---------------------------------------------------------------------------
# B6: _next_history_id disk dir scan & no silent old-code fallback on AST/run failure
# ---------------------------------------------------------------------------


def test_b6_next_history_id_scans_disk_and_standard_mpl_no_silent_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_b6")
    ws.ensure_dirs()
    fig_id = "fig_chart"

    # Simulate dirty leftover v2 folder from a previous failed attempt
    dirty_v2 = figure_history.studio_root(ws, fig_id) / "v2"
    dirty_v2.mkdir(parents=True)
    (dirty_v2 / "stale.txt").write_text("dirty", encoding="utf-8")

    existing = [{"artist_id": "v1", "ok": True}]
    ver_id, ver_num = figure_history._next_history_id(existing, prefix="v", ws=ws, fig_id=fig_id)
    assert ver_id == "v3" and ver_num == 3

    # Backward-compatible call without ws/fig_id still works
    ver_legacy, num_legacy = figure_history._next_history_id(existing, prefix="v")
    assert ver_legacy == "v2" and num_legacy == 2

    # _regenerate_standard_matplotlib_version must return ok=False on AST violation (never silently copy orig_code!)
    app_paths = AppPaths(root=tmp_path / "app_b6")
    orig_py = ws.figures_dir / f"gen_{fig_id}.py"
    orig_py.write_text("print('old v1')\n", encoding="utf-8")
    _make_pdf(ws.figures_dir / f"{fig_id}.pdf", "v1")
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)

    def _fake_turn_bad_ast(**kw: Any) -> dict[str, Any]:
        (kw["wdir"] / "plot.py").write_text(
            "import matplotlib.pyplot as plt\nx = [1,2,3,4,5,6,7,8,9,10]\ny = [2,4,6,8,10,12,14,16,18,20]\n",
            encoding="utf-8",
        )
        return {"model_id": "mock", "error": ""}

    monkeypatch.setattr(figure_regen, "_run_persistent_artist_turn", _fake_turn_bad_ast)
    monkeypatch.setattr(
        figure_regen,
        "scan_script_for_hardcoded_arrays",
        lambda _p: [{"code": "hardcoded_numeric_array", "severity": "major", "description": "hardcoded y array"}],
    )
    out_ast = figure_regen._regenerate_standard_matplotlib_version(
        ws,
        app_paths=app_paths,
        fig_id=fig_id,
        ver_id="v4",
        ver_num=4,
        topic="对比图",
        section="validation",
        caption="对比图",
        context_text="ctx",
        width_mm=150.0,
        height_mm=90.0,
        color_ctx=color_ctx,
        base_artifacts={"artist_id": "v1", "py_path": orig_py},
        existing=existing,
        state={},
        profile=ModelProfile(),
        api_key="sk-test",
    )
    assert out_ast["ok"] is False
    assert "AST" in out_ast["error"] or "hardcoded_numeric_array" in out_ast["error"]

    # Also test run failure returns ok=False instead of falling back to orig_code
    def _fake_turn_crashing_py(**kw: Any) -> dict[str, Any]:
        (kw["wdir"] / "plot.py").write_text("raise RuntimeError('boom_new_script')\n", encoding="utf-8")
        return {"model_id": "mock", "error": ""}

    monkeypatch.setattr(figure_regen, "_run_persistent_artist_turn", _fake_turn_crashing_py)
    monkeypatch.setattr(figure_regen, "scan_script_for_hardcoded_arrays", lambda _p: [])
    monkeypatch.setattr(figure_regen, "_run_python_plot_file", lambda *a, **kw: (False, "RuntimeError: boom_new_script"))
    out_run = figure_regen._regenerate_standard_matplotlib_version(
        ws,
        app_paths=app_paths,
        fig_id=fig_id,
        ver_id="v5",
        ver_num=5,
        topic="对比图",
        section="validation",
        caption="对比图",
        context_text="ctx",
        width_mm=150.0,
        height_mm=90.0,
        color_ctx=color_ctx,
        base_artifacts={"artist_id": "v1", "py_path": orig_py},
        existing=existing,
        state={},
        profile=ModelProfile(),
        api_key="sk-test",
    )
    assert out_run["ok"] is False
    assert "boom_new_script" in out_run["error"]


# ---------------------------------------------------------------------------
# B7: NMA_FIG_CUSTOM_COLORS honored in set_paper_placement, subplot_grid, and color_context
# ---------------------------------------------------------------------------


def test_b7_custom_colors_env_honored_in_plot_utils_and_color_context(monkeypatch: pytest.MonkeyPatch) -> None:
    custom = ["#112233", "#445566", "#778899", "#AABBCC"]
    monkeypatch.setenv("NMA_FIG_PALETTE", "cur_npg")
    monkeypatch.setenv("NMA_FIG_CUSTOM_COLORS", json.dumps(custom))

    # 1) Direct resolve_effective_color_context with req_pal == env_pal must preserve NMA_FIG_CUSTOM_COLORS
    ctx = resolve_effective_color_context(palette_id="cur_npg", respect_env=True)
    assert list(ctx.colors) == custom

    # 2) get_palette("auto") AND get_palette("cur_npg") both honor custom colors
    assert list(get_palette("auto")) == custom
    assert list(get_palette("cur_npg")) == custom

    # 3) set_paper_placement(palette="auto") applies custom colors to axes.prop_cycle
    fig1, _ = set_paper_placement(width_mm=160.0, palette="auto")
    try:
        cycle1 = [c["color"] for c in plt.rcParams["axes.prop_cycle"]]
        assert cycle1 == custom
    finally:
        plt.close(fig1)

    # 4) subplot_grid(palette="auto") applies custom colors to axes.prop_cycle
    fig2, _ = subplot_grid("1x2", width_mm=160.0, palette="auto")
    try:
        cycle2 = [c["color"] for c in plt.rcParams["axes.prop_cycle"]]
        assert cycle2 == custom
    finally:
        plt.close(fig2)


# ---------------------------------------------------------------------------
# B8: workbench_service atomic html_live save, overlay persistence, utf-8 subprocess,
#     mechanism track whitelist, checker palette/color forwarding, html_export BOM + browser
# ---------------------------------------------------------------------------


def test_b8_workbench_html_live_atomic_save_overlay_encoding_and_mechanism_track(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_b8")
    ws.ensure_dirs()
    fig_id = "fig_html_wb"
    orig_html = "<!doctype html><html><body><div>original-v1</div></body></html>"
    orig_pdf = _make_pdf(ws.figures_dir / f"{fig_id}.pdf", "orig")
    (ws.figures_dir / f"{fig_id}.png").write_bytes(b"orig-png")
    (ws.figures_dir / f"{fig_id}.html").write_text(orig_html, encoding="utf-8")

    # 1) Export failure in html_live MUST raise ValueError and keep original html/pdf/png intact!
    monkeypatch.setattr(
        workbench_service,
        "export_html_to_pdf",
        lambda *a, **kw: SimpleNamespace(ok=False, error="browser failed", dom_audit={}),
    )
    with pytest.raises(ValueError, match="原图已保留"):
        workbench_service.save_workbench_figure(
            ws,
            "proj",
            fig_id=fig_id,
            mode="html_live",
            html_content="<html><body><div>broken-edit</div></body></html>",
            palette_id="cur_npg",
        )
    assert (ws.figures_dir / f"{fig_id}.html").read_text(encoding="utf-8") == orig_html
    assert (ws.figures_dir / f"{fig_id}.pdf").read_bytes() == orig_pdf
    assert (ws.figures_dir / f"{fig_id}.png").read_bytes() == b"orig-png"

    # 2) Successful html_live save writes overlay even when annotations=[], preserving custom_cmap_stops!
    def _ok_export(staged_html: Path, staged_pdf: Path, **kw: Any) -> Any:
        _make_pdf(staged_pdf, "updated")
        Path(kw["out_png"]).write_bytes(b"updated-png")
        return SimpleNamespace(ok=True, width_mm=160.0, dom_audit={"issues": []})

    monkeypatch.setattr(workbench_service, "export_html_to_pdf", _ok_export)
    monkeypatch.setattr(workbench_service, "record_workbench_history_version", lambda *a, **kw: {})
    stops = ["#111111", "#22AA88", "#FFEE00"]
    saved = workbench_service.save_workbench_figure(
        ws,
        "proj",
        fig_id=fig_id,
        mode="html_live",
        html_content="<html><body><div>updated-v2</div></body></html>",
        palette_id="cur_npg",
        custom_cmap_stops=stops,
        annotations=[],
    )
    assert saved["ok"] is True
    assert "updated-v2" in (ws.figures_dir / f"{fig_id}.html").read_text(encoding="utf-8")
    ov_path = ws.figures_dir / f"{fig_id}.overlay.json"
    assert ov_path.is_file()
    ov_data = json.loads(ov_path.read_text(encoding="utf-8"))
    assert ov_data["annotations"] == []
    assert ov_data["custom_cmap_stops"] == stops

    # 3) _rerun_python_data_chart passes encoding="utf-8", errors="replace"
    sub_kwargs: list[dict[str, Any]] = []

    def _fake_sub_run(cmd: Any, **kw: Any) -> Any:
        sub_kwargs.append(kw)
        Path(kw["env"]["NMA_FIG_OUT_PDF"]).write_bytes(b"%PDF-1.4\n")
        return SimpleNamespace(returncode=0)

    py_script = ws.figures_dir / "gen_fig_x.py"
    py_script.write_text("print('ok')\n", encoding="utf-8")
    monkeypatch.setattr(workbench_service.subprocess, "run", _fake_sub_run)
    ok_re = workbench_service._rerun_python_data_chart(
        ws,
        fig_id="fig_x",
        py_path=py_script,
        out_pdf=tmp_path / "x.pdf",
        out_png=tmp_path / "x.png",
        palette_id="cur_npg",
        custom_colors=None,
        alpha_pct=0.0,
        cmap_id="parula",
        custom_cmap_stops=None,
    )
    assert ok_re is True
    assert sub_kwargs[0]["encoding"] == "utf-8"
    assert sub_kwargs[0]["errors"] == "replace"

    # 4) Data mode track whitelist preserves track="mechanism"
    ws.figures_registry_json.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "figures": {
                    "fig_m": {
                        "fig_id": "fig_m",
                        "title": "机理",
                        "track": "mechanism",
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    seen_tracks: list[str] = []

    def _fake_svg_exp(svg: str, pdf: Path, png: Path, **kw: Any) -> Any:
        _make_pdf(pdf, "mech")
        png.write_bytes(b"png")
        return SimpleNamespace(ok=True, width_mm=160.0)

    monkeypatch.setattr(workbench_service, "export_svg_to_pdf_and_png", _fake_svg_exp)
    monkeypatch.setattr(
        workbench_service,
        "inspect_figure",
        lambda *a, **kw: (seen_tracks.append(kw["track"]), None)[1],
    )
    workbench_service.save_workbench_figure(
        ws,
        "proj",
        fig_id="fig_m",
        mode="data",
        svg_content='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><rect width="20" height="20"/></svg>',
        palette_id="cur_npg",
    )
    assert seen_tracks == ["mechanism"]


def test_b8_checker_forwards_palette_and_color_context_and_html_export_propagates_browser(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_chk")
    ws.ensure_dirs()
    pdf_path = ws.figures_dir / "fig_h.pdf"
    _make_pdf(pdf_path, "HTML fig")
    html_path = ws.figures_dir / "fig_h.html"
    # UTF-8 BOM HTML file
    html_path.write_bytes(b"\xef\xbb\xbf<!doctype html><html><body><div>BOM</div></body></html>")

    dom_calls: list[dict[str, Any]] = []
    monkeypatch.setattr(
        checker,
        "audit_html_dom_and_norms",
        lambda src, **kw: (dom_calls.append(kw), {"ok": True, "issues": [], "content_box_count": 4})[1],
    )
    res = checker.inspect_figure(
        ws,
        fig_id="fig_h",
        pdf_path=pdf_path,
        src_path=html_path,
        track="html_katex",
        expected_width_mm=160.0,
        vision_fn=None,
        require_vision=False,
        update_registry=True,
        palette="cur_teal_orange",
        custom_colors=["#113355", "#DD6622"],
        alpha_pct=10.0,
    )
    assert res.exit_code == 0
    assert dom_calls and dom_calls[0]["palette"] == "cur_teal_orange"
    assert dom_calls[0]["custom_colors"] == ["#113355", "#DD6622"]
    assert dom_calls[0]["alpha_pct"] == 10.0

    reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
    assert reg["figures"]["fig_h"]["palette"] == "cur_teal_orange"

    # Verify audit_html_dom_and_norms accepts browser_executable & handles UTF-8 BOM cleanly
    sub_cmds: list[list[str]] = []

    def _fake_dom_run(cmd: list[str], stdout: Any = None, **kw: Any) -> Any:
        sub_cmds.append(cmd)
        if stdout is not None:
            stdout.write(b'<script id="nma-audit-out">{"overflows":[],"clipping":[],"overlaps":[],"border_overlaps":[],"svg_overlaps":[],"svg_small_text":[],"align_issues":[],"contrast_issues":[],"svg_contrast_issues":[],"text_hygiene":[],"min_html_font_pt":10,"min_svg_font_pt":999,"content_box_count":2}</script>')
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(html_export.subprocess, "run", _fake_dom_run)
    audit_res = html_export.audit_html_dom_and_norms(
        html_path,
        width_mm=160.0,
        browser_executable="/custom/chrome",
    )
    assert audit_res["skipped"] is False
    assert sub_cmds and sub_cmds[0][0] == "/custom/chrome"
