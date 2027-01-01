"""Batch 2 P2 regression tests for Figure Subsystem (Track B2-1)."""

from __future__ import annotations

import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pymupdf
import pytest

from core.contracts.app_paths import AppPaths
from core.figures import (
    figure_history,
    figure_regen,
    redraw,
    studio_prompts,
    table_studio,
    workbench_service,
)
from core.figures.checker import FigureCheckResult
from core.figures.color_context import resolve_effective_color_context
from core.figures.custody import SandboxRedrawHandle
from core.figures.palette_engine import order_colors_for_diagram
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
# Fix 1: table_studio._latex_escape single-pass escaping
# ---------------------------------------------------------------------------


def test_fix1_latex_escape_single_pass_no_double_escape_and_covers_caret_tilde() -> None:
    assert table_studio._latex_escape(r"a\b") == r"a\textbackslash{}b"
    assert r"\textbackslash\{\}" not in table_studio._latex_escape(r"a\b")
    assert table_studio._latex_escape("x^2 ~ y_1") == r"x\textasciicircum{}2 \textasciitilde{} y\_1"
    assert table_studio._latex_escape(r"\ { } & % $ # _ ^ ~") == (
        r"\textbackslash{} \{ \} \& \% \$ \# \_ \textasciicircum{} \textasciitilde{}"
    )
    assert table_studio._latex_escape("Model A (95.2)") == "Model A (95.2)"
    assert table_studio._latex_escape("") == ""
    assert table_studio._latex_escape(None) == ""  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Fix 2: figure_regen reuses _format_user_regen_directives safely
# ---------------------------------------------------------------------------


def test_fix2_format_user_regen_directives_handles_none_coords_box_label_and_text() -> None:
    out = studio_prompts._format_user_regen_directives(
        "调整箭头与注释",
        [
            {
                "x": 20,
                "y": 15,
                "width": 35,
                "height": 25,
                "region_label": "气隙剖面区",
                "note": "放大气隙厚度标注",
            },
            {
                "x": None,
                "y": None,
                "regionLabel": "全局图例",
                "text": "改成单行底置图例",
            },
            {
                "x": True,
                "y": False,
                "region_label": "异常布尔坐标",
                "note": "不应格式化为坐标",
            },
            {
                "x": 45,
                "y": 60,
                "note": "定点说明",
            },
        ],
    )
    assert "调整箭头与注释" in out
    assert "1. 📍 气隙剖面区 [框选 x=20%..55%, y=15%..40%]: 放大气隙厚度标注" in out
    assert "2. 📍 全局图例: 改成单行底置图例" in out
    assert "3. 📍 异常布尔坐标: 不应格式化为坐标" in out
    assert "4. 📍 指定区域 [定点 x=45%, y=60%]: 定点说明" in out


def test_fix2_tikz_and_python_mechanism_regen_reuse_shared_directive_formatter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_regen")
    ws.ensure_dirs()
    app_paths = AppPaths(root=tmp_path / "app")
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)
    profile = SimpleNamespace(proxy=None)
    fake_route = SimpleNamespace(provider=SimpleNamespace(model_id="mock-model"))

    captured_prompts: list[str] = []

    def _fake_turn(**kw: Any) -> dict[str, Any]:
        captured_prompts.append(kw["prompt"])
        out_pdf = kw["wdir"] / "picture.pdf"
        _make_pdf(out_pdf, "regenerated")
        (kw["wdir"] / "picture.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 16)
        return {
            "geom": {"ok": True, "issues": [], "min_font_pt": 9.0, "drawing_count": 40},
            "stray_numbers": [],
            "model_id": "mock-model",
        }

    monkeypatch.setattr(figure_regen, "resolve_figure_artist_route", lambda *a, **kw: fake_route)
    monkeypatch.setattr(figure_regen, "_route_supports_vision_image", lambda _r: False)
    monkeypatch.setattr(figure_regen, "_run_persistent_artist_turn", _fake_turn)
    monkeypatch.setattr(figure_regen, "_pick_optional_mechanism_reference", lambda **kw: (None, None))

    regions = [
        {
            "x": 10,
            "y": 20,
            "width": 30,
            "height": 40,
            "region_label": "左子图控制体",
            "note": "加粗边界通量箭头",
        },
        {
            "x": None,
            "y": None,
            "region_label": "右侧剖切说明",
            "text": "修正符号方向",
        },
    ]

    tikz_res = figure_regen._regenerate_tikz_mechanism_version(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech_tikz",
        ver_id="v2",
        ver_num=2,
        topic="热湿耦合机理",
        section="model_formulation",
        caption="热湿耦合机理示意图",
        context_text="cylindrical PDE",
        width_mm=160.0,
        height_mm=96.0,
        color_ctx=color_ctx,
        base_artifacts={"artist_id": "v1"},
        profile=profile,  # type: ignore[arg-type]
        api_key="sk-test",
        instruction="",
        regions=regions,
    )
    assert tikz_res["ok"] is True

    py_res = figure_regen._regenerate_python_mechanism_version(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech_py",
        ver_id="v2",
        ver_num=2,
        topic="热湿耦合机理",
        section="model_formulation",
        caption="热湿耦合机理示意图",
        context_text="cylindrical PDE",
        width_mm=160.0,
        height_mm=96.0,
        color_ctx=color_ctx,
        base_artifacts={"artist_id": "v1"},
        existing=[],
        profile=profile,  # type: ignore[arg-type]
        api_key="sk-test",
        instruction="",
        regions=[{"x": None, "y": None, "region_label": "全局标注", "text": "仅使用 text 字段触发定向优化"}],
    )
    assert py_res["ok"] is True
    assert "定向优化" in py_res["artist_title"]

    assert len(captured_prompts) == 2
    tikz_prompt, py_prompt = captured_prompts
    assert "左子图控制体 [框选 x=10%..40%, y=20%..60%]: 加粗边界通量箭头" in tikz_prompt
    assert "右侧剖切说明: 修正符号方向" in tikz_prompt
    assert "全局标注: 仅使用 text 字段触发定向优化" in py_prompt


# ---------------------------------------------------------------------------
# Fix 3: build_regenerate_diagram_prompt uses diagram_role_order=True
# ---------------------------------------------------------------------------


def test_fix3_regenerate_diagram_prompt_uses_diagram_role_order() -> None:
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)
    raw_colors = list(color_ctx.raw_colors)
    diag_colors = order_colors_for_diagram(raw_colors)
    assert diag_colors[0] != raw_colors[0]

    diag_prompt = studio_prompts.build_regenerate_diagram_prompt(
        topic="总体研究路线",
        section="problem_analysis",
        caption="总体建模技术路线",
        context_text="context",
        width_mm=160.0,
        height_mm=104.0,
        color_ctx=color_ctx,
        ver_num=2,
    )
    assert f"slot-1: var(--c1)={diag_colors[0]}" in diag_prompt
    assert f"slot-1: var(--c1)={raw_colors[0]}" not in diag_prompt

    # Matplotlib regeneration prompt stays in data-chart order
    mpl_prompt = studio_prompts.build_regenerate_matplotlib_prompt(
        topic="灵敏度对比",
        section="results",
        caption="灵敏度对比",
        width_mm=160.0,
        height_mm=96.0,
        color_ctx=color_ctx,
        ver_num=2,
        work_dir_str="C:/tmp/work",
    )
    assert f"slot-1: var(--c1)={raw_colors[0]}" in mpl_prompt


# ---------------------------------------------------------------------------
# Fix 4: workbench_service historical overlay isolation & rerun color fallback
# ---------------------------------------------------------------------------


def test_fix4_historical_artist_does_not_bleed_active_overlay(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_wb_hist")
    ws.ensure_dirs()
    fig_id = "fig_hist_ov"

    svg_v1 = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 180"><rect width="40" height="40" fill="#0072B2"/></svg>'
    svg_v2 = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 180"><circle cx="60" cy="60" r="30" fill="#D55E00"/></svg>'
    (ws.figures_dir / f"{fig_id}.svg").write_text(svg_v2, encoding="utf-8")
    (ws.figures_dir / f"{fig_id}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 16)
    (ws.figures_dir / f"{fig_id}.overlay.json").write_text(
        json.dumps(
            {
                "annotations": [{"id": "a1", "text": "Active-only callout", "x": 10, "y": 20}],
                "style_opts": {"grid": False},
                "custom_colors": ["#112233", "#445566"],
                "custom_cmap_stops": ["#111111", "#EEEEEE"],
                "alpha_pct": 15,
            }
        ),
        encoding="utf-8",
    )

    sroot = figure_history.studio_root(ws, fig_id)
    (sroot / "v1").mkdir(parents=True, exist_ok=True)
    (sroot / "v2").mkdir(parents=True, exist_ok=True)
    (sroot / "v1" / "picture.svg").write_text(svg_v1, encoding="utf-8")
    (sroot / "v2" / "picture.svg").write_text(svg_v2, encoding="utf-8")
    (sroot / "studio.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "fig_id": fig_id,
                "selected_candidate": "v2",
                "candidates": [
                    {"artist_id": "v1", "ok": True, "artist_title": "版本 1"},
                    {"artist_id": "v2", "ok": True, "artist_title": "版本 2"},
                ],
            }
        ),
        encoding="utf-8",
    )

    # 1) Active default load preserves overlay.json
    active_default = workbench_service.load_workbench_figure(ws, "proj", fig_id)
    assert len(active_default["annotations"]) == 1
    assert active_default["annotations"][0]["text"] == "Active-only callout"
    assert active_default["style_opts"] == {"grid": False}
    assert active_default["custom_colors"] == ["#112233", "#445566"]
    assert active_default["alpha_pct"] == 15

    # 2) Explicit active artist_id="v2" ALSO preserves overlay.json
    active_explicit = workbench_service.load_workbench_figure(ws, "proj", fig_id, artist_id="v2")
    assert len(active_explicit["annotations"]) == 1
    assert active_explicit["custom_colors"] == ["#112233", "#445566"]

    # 3) Historical non-active artist_id="v1" MUST NOT inherit active overlay.json
    hist_v1 = workbench_service.load_workbench_figure(ws, "proj", fig_id, artist_id="v1")
    assert hist_v1["annotations"] == []
    assert hist_v1["style_opts"] == {}
    assert hist_v1["custom_colors"] is None
    assert hist_v1["custom_cmap_stops"] is None
    assert hist_v1["alpha_pct"] == 0
    assert "<rect " in hist_v1["svg_content"]

    # 4) Registry-only fallback (no studio.json): non-active artist_id still isolated
    (sroot / "studio.json").unlink()
    ws.figures_registry_json.write_text(
        json.dumps({"schema_version": 1, "figures": {fig_id: {"fig_id": fig_id, "selected_candidate": "v2"}}}),
        encoding="utf-8",
    )
    hist_reg_only = workbench_service.load_workbench_figure(ws, "proj", fig_id, artist_id="v1")
    assert hist_reg_only["annotations"] == []
    assert hist_reg_only["custom_colors"] is None


def test_fix4_workbench_save_rerun_resolves_effective_colors_when_custom_colors_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_wb_rerun")
    ws.ensure_dirs()
    fig_id = "fig_data_rerun"
    py_path = ws.figures_dir / f"gen_{fig_id}.py"
    py_path.write_text("# stub\n", encoding="utf-8")

    expected_ctx = resolve_effective_color_context(
        palette_id="cur_npg", cmap_id="parula", ws=ws, fig_id=fig_id, respect_env=False
    )
    npg_c1 = expected_ctx.raw_colors[0]
    fresh_svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><rect width="40" height="40" fill="{npg_c1}"/></svg>'

    def _fake_rerun(_ws: WorkspacePaths, **kw: Any) -> bool:
        _make_pdf(kw["out_pdf"], "rerun")
        kw["out_pdf"].with_suffix(".svg").write_text(fresh_svg, encoding="utf-8")
        return True

    param_calls: list[dict[str, Any]] = []
    orig_param = workbench_service.parameterize_svg_palette

    def _spy_param(svg_text: str, **kw: Any) -> tuple[str, dict[str, Any]]:
        param_calls.append(kw)
        return orig_param(svg_text, **kw)

    def _fake_svg_exp(svg: str, pdf: Path, png: Path, **kw: Any) -> Any:
        _make_pdf(pdf, "exported")
        png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 16)
        return SimpleNamespace(ok=True, width_mm=160.0)

    monkeypatch.setattr(workbench_service, "_rerun_python_data_chart", _fake_rerun)
    monkeypatch.setattr(workbench_service, "parameterize_svg_palette", _spy_param)
    monkeypatch.setattr(workbench_service, "export_svg_to_pdf_and_png", _fake_svg_exp)
    monkeypatch.setattr(workbench_service, "inspect_figure", lambda *a, **kw: None)
    monkeypatch.setattr(workbench_service, "record_workbench_history_version", lambda *a, **kw: {})

    res = workbench_service.save_workbench_figure(
        ws,
        "proj",
        fig_id=fig_id,
        mode="data",
        palette_id="cur_npg",
        custom_colors=None,
        cmap_id="parula",
        custom_cmap_stops=None,
        rerun_script=True,
    )
    assert res["ok"] is True
    assert len(param_calls) == 1
    assert tuple(param_calls[0]["palette_colors"]) == expected_ctx.raw_colors
    assert tuple(param_calls[0]["cmap_stops"]) == expected_ctx.cmap_stops
    assert f"var(--c1, {npg_c1})" in res["svg_content"]


# ---------------------------------------------------------------------------
# Fix 5: redraw.py custom_colors forwarding, dead branch removal, fence strip
# ---------------------------------------------------------------------------


def test_fix5_redraw_render_python_forwards_custom_colors_and_no_dead_bracket_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_redraw")
    ws.ensure_dirs()
    sandbox = tmp_path / "sb"
    sandbox.mkdir()
    src = sandbox / "fig_a.py"
    src.write_text("print('ok')\n", encoding="utf-8")
    handle = SandboxRedrawHandle(
        fig_id="fig_a",
        sandbox_dir=sandbox,
        sandbox_src=src,
        sandbox_pdf=sandbox / "fig_a.pdf",
        sandbox_png=sandbox / "fig_a.png",
        original_src=ws.figures_dir / "fig_a.py",
        original_pdf=ws.figures_dir / "fig_a.pdf",
        original_png=ws.figures_dir / "fig_a.png",
    )

    seen_envs: list[dict[str, str]] = []

    def _fake_subproc(cmd: Any, **kw: Any) -> tuple[int, str, str]:
        seen_envs.append(dict(kw["env"]))
        _make_pdf(handle.sandbox_pdf, "py")
        return 0, "", ""

    monkeypatch.setattr(redraw, "run_cancellable_subprocess", _fake_subproc)
    monkeypatch.setenv("NMA_FIG_CUSTOM_COLORS", '["#000000", "#FFFFFF"]')

    redraw._render_python(
        ws,
        handle,
        "cur_npg",
        "update title",
        custom_colors=["#123456", "#ABCDEF"],
        alpha_pct=12.5,
    )
    assert json.loads(seen_envs[0]["NMA_FIG_CUSTOM_COLORS"]) == ["#123456", "#ABCDEF"]
    assert seen_envs[0]["NMA_FIG_PALETTE"] == "cur_npg"
    assert seen_envs[0]["NMA_FIG_PALETTE_ALPHA"] == "12.5"

    # When custom_colors is None, stale NMA_FIG_CUSTOM_COLORS in os.environ must be cleared
    sandbox2 = tmp_path / "sb2"
    sandbox2.mkdir()
    src2 = sandbox2 / "fig_a.py"
    src2.write_text("print('ok')\n", encoding="utf-8")
    handle2 = SandboxRedrawHandle(
        fig_id="fig_a",
        sandbox_dir=sandbox2,
        sandbox_src=src2,
        sandbox_pdf=sandbox2 / "fig_a.pdf",
        sandbox_png=sandbox2 / "fig_a.png",
        original_src=ws.figures_dir / "fig_a.py",
        original_pdf=ws.figures_dir / "fig_a.pdf",
        original_png=ws.figures_dir / "fig_a.png",
    )
    redraw._render_python(ws, handle2, "cur_npg", "", custom_colors=None)
    assert "NMA_FIG_CUSTOM_COLORS" not in seen_envs[1]

    # Verify the unreachable palette.startswith("[") dead branch is gone
    src_code = inspect.getsource(redraw._render_python)
    assert 'startswith("[")' not in src_code

    # Verify redraw_figure forwards custom_colors into _render_python
    orig_py = ws.figures_dir / "fig_b.py"
    orig_py.write_text("print('hi')\n", encoding="utf-8")
    forwarded: list[dict[str, Any]] = []

    def _spy_render_python(
        _ws: WorkspacePaths,
        h: SandboxRedrawHandle,
        pal: str,
        instr: str,
        **kw: Any,
    ) -> None:
        forwarded.append({"palette": pal, **kw})
        _make_pdf(h.sandbox_pdf, "new-py")
        h.sandbox_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 16)

    monkeypatch.setattr(redraw, "_render_python", _spy_render_python)
    monkeypatch.setattr(redraw, "make_vision_callback", lambda **kw: None)
    monkeypatch.setattr(
        redraw,
        "inspect_figure",
        lambda *a, **kw: FigureCheckResult(
            fig_id="fig_b",
            exit_code=0,
            pdf_path=str(ws.figures_dir / "fig_b.pdf"),
            png_path=str(ws.figures_dir / "fig_b.png"),
            width_mm=160.0,
            min_font_pt=10.0,
            sha256="abc123",
            cached=False,
            mechanical_passed=True,
        ),
    )

    out = redraw.redraw_figure(
        ws,
        AppPaths(root=tmp_path / "app"),
        "proj",
        {
            "fig_id": "fig_b",
            "palette": "cur_npg",
            "custom_colors": ["#114488", "#CC3311"],
            "alpha_pct": 10,
        },
        SimpleNamespace(proxy=None),  # type: ignore[arg-type]
        "",
    )
    assert out["accepted"] is True
    assert forwarded and forwarded[0]["custom_colors"] == ["#114488", "#CC3311"]
    assert forwarded[0]["alpha_pct"] == 10.0


def test_fix5_strip_code_fence_handles_trailing_code_prose_and_nested_fences() -> None:
    # 1) Plain unfenced code untouched
    plain = "import matplotlib.pyplot as plt\nplt.plot([1, 2])"
    assert redraw._strip_code_fence(plain) == plain

    # 2) Standard backtick and tilde fences
    assert redraw._strip_code_fence("```python\nimport os\nprint(1)\n```") == "import os\nprint(1)"
    assert redraw._strip_code_fence("~~~html\n<div>hi</div>\n~~~") == "<div>hi</div>"

    # 3) Missing closing fence must NOT drop the final line of code
    unclosed = "```python\nimport os\nplt.savefig('out.pdf')"
    assert redraw._strip_code_fence(unclosed) == "import os\nplt.savefig('out.pdf')"

    # 4) Trailing prose after closing fence must not leave ``` inside source
    trailing_prose = "```python\nimport os\nplt.savefig('out.pdf')\n```\nUpdated label color."
    assert redraw._strip_code_fence(trailing_prose) == "import os\nplt.savefig('out.pdf')"

    # 5) Outer 4-backtick fence wrapping inner 3-backtick block
    nested_4 = '````python\ndoc = """\n```\nhello\n```\n"""\nplt.savefig("out.pdf")\n````'
    assert redraw._strip_code_fence(nested_4) == 'doc = """\n```\nhello\n```\n"""\nplt.savefig("out.pdf")'

    # 6) Outer 3-backtick fence wrapping inner 3-backtick pair + trailing code + outer close
    nested_3 = '```python\ndoc = """\n```md\nhello\n```\n"""\nplt.savefig("out.pdf")\n```'
    assert redraw._strip_code_fence(nested_3) == 'doc = """\n```md\nhello\n```\n"""\nplt.savefig("out.pdf")'

    # 7) Outer 3-backtick fence wrapping inner 3-backtick pair + trailing code WITHOUT outer close
    nested_3_unclosed = '```python\ndoc = """\n```\nhello\n```\n"""\nplt.savefig("out.pdf")'
    assert redraw._strip_code_fence(nested_3_unclosed) == 'doc = """\n```\nhello\n```\n"""\nplt.savefig("out.pdf")'

    # 8) Single-line inline fenced snippet
    assert redraw._strip_code_fence("```<div>ok</div>```") == "<div>ok</div>"


def test_fix5_edit_source_accepts_fenced_response_with_trailing_prose_or_missing_close(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = tmp_path / "plot_demo.py"
    original = (
        "import matplotlib.pyplot as plt\n"
        "fig, ax = plt.subplots()\n"
        "ax.plot([1, 2], [3, 4], color='#112233')\n"
        "ax.set_xlabel('Old X')\n"
        "fig.savefig('out.pdf')\n"
    )
    revised_body = original.replace("Old X", "New X").strip()

    fake_route = SimpleNamespace(
        provider=SimpleNamespace(api_type="openai-chat-completions", base_url="https://mock/v1")
    )
    monkeypatch.setattr(redraw, "resolve_unit_route", lambda *a, **kw: fake_route)
    monkeypatch.setattr(redraw, "resolve_route_credential", lambda *a, **kw: "sk-test")

    responses = [
        f"```python\n{revised_body}\n```\nUpdated x-axis label to New X.",
        f"```python\n{revised_body}",
    ]
    idx = {"i": 0}

    class _FakeRunner:
        engine_mode = "custom"

        def __init__(self, *_a: Any, **_kw: Any) -> None:
            pass

        def run_turn(self, **_kw: Any) -> Any:
            resp = responses[idx["i"]]
            idx["i"] += 1
            return SimpleNamespace(cancelled=False, failed=False, exit_code=0, response_text=resp)

    monkeypatch.setattr(redraw, "ZCodeRunner", _FakeRunner)

    for _ in range(2):
        src.write_text(original, encoding="utf-8")
        redraw._edit_source(
            src,
            "Rename x label",
            SimpleNamespace(proxy=None),  # type: ignore[arg-type]
            AppPaths(root=tmp_path / "app"),
            "sk-test",
        )
        updated = src.read_text(encoding="utf-8")
        assert "New X" in updated
        assert "fig.savefig('out.pdf')" in updated
        assert "```" not in updated


# ---------------------------------------------------------------------------
# Fix 6: figure_history handles legacy list-shaped registry.json gracefully
# ---------------------------------------------------------------------------


def test_fix6_figure_history_handles_legacy_list_shaped_registry_json(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_legacy_reg")
    ws.ensure_dirs()
    custom_py = ws.figures_dir / "custom_solver_plot.py"
    custom_py.write_text("print('plot')\n", encoding="utf-8")
    _make_pdf(ws.figures_dir / "fig_legacy.pdf", "Legacy Fig")

    # Top-level JSON list (legacy registry.json shape)
    ws.figures_registry_json.write_text(
        json.dumps(
            [
                {
                    "fig_id": "fig_legacy",
                    "title": "Legacy Title",
                    "caption": "Legacy Caption",
                    "src_path": "work/figures/custom_solver_plot.py",
                    "track": "matplotlib",
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    rec = figure_history._read_registry_record(ws, "fig_legacy")
    assert rec["title"] == "Legacy Title"
    assert figure_history._read_registry_record(ws, "fig_missing") == {}

    resolved_py = figure_history._resolve_figure_python_script(ws, "fig_legacy")
    assert resolved_py == custom_py.resolve()

    state = figure_history.ensure_initial_history_snapshot(ws, "fig_legacy")
    assert state["selected_candidate"] == "v1"
    assert state["topic"] == "Legacy Title"
    assert state["caption"] == "Legacy Caption"

    # _install_candidate_into_figures must also tolerate and normalize top-level list registry.json
    adir = tmp_path / "cand_v2"
    adir.mkdir()
    _make_pdf(adir / "picture.pdf", "Installed V2")
    (adir / "picture.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 16)
    (adir / "plot.py").write_text("print('v2')\n", encoding="utf-8")
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)
    cand_meta = {
        "artist_id": "v2",
        "artist_title": "版本 2",
        "emphasis": "test",
        "score": 95.0,
        "mechanical_passed": True,
        "min_font_pt": 10.0,
        "drawing_count": 20,
        "render_engine": "python",
        "png_path": "work/figures/candidates/fig_legacy/v2/figure.png",
    }
    # Rewrite legacy top-level list right before _install_candidate_into_figures to ensure it handles it cleanly
    ws.figures_registry_json.write_text(
        json.dumps([{"fig_id": "fig_legacy", "title": "Legacy Title"}]),
        encoding="utf-8",
    )
    installed = figure_history._install_candidate_into_figures(
        ws,
        fig_id="fig_legacy",
        artist_dir=adir,
        cand_meta=cand_meta,
        all_candidates=[cand_meta],
        caption="Legacy Caption V2",
        title="Legacy Title",
        color_ctx=color_ctx,
        width_mm=160.0,
        reference_template_id="",
        kind="experiment",
        create_snapshot=False,
    )
    assert installed["record"]["selected_candidate"] == "v2"
    normalized_reg = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
    assert isinstance(normalized_reg, dict)
    assert isinstance(normalized_reg["figures"], dict)
    assert "fig_legacy" in normalized_reg["figures"]

    # Non-dict / non-list JSON (e.g. JSON null or scalar) returns {} cleanly
    ws.figures_registry_json.write_text("null", encoding="utf-8")
    assert figure_history._read_registry_record(ws, "fig_legacy") == {}
