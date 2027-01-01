"""Batch 3 Track B3-2 regression tests: policy SSOT, artist_session extraction, figure_regen unification, display_planner cleanup."""

from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pymupdf
import pytest

from core.contracts.app_paths import AppPaths
from core.figures import (
    artist_session,
    checker,
    display_planner,
    figure_history,
    figure_regen,
    mechanism_studio,
    policy,
    studio_prompts,
    workbench_service,
)
from core.figures.color_context import resolve_effective_color_context
from core.workspace.paths import WorkspacePaths

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_pdf(path: Path, text: str = "Batch 3 Test", *, w: float = 453.5, h: float = 280.0) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    pg = doc.new_page(width=w, height=h)
    pg.insert_text((36, 60), text, fontsize=11)
    doc.save(str(path))
    doc.close()
    return path.read_bytes()


# ---------------------------------------------------------------------------
# 1. core/figures/policy.py: leaf SSOT, canonical constants, registry normalization
# ---------------------------------------------------------------------------


def test_policy_is_leaf_module_with_zero_project_imports() -> None:
    policy_path = REPO_ROOT / "core" / "figures" / "policy.py"
    tree = ast.parse(policy_path.read_text(encoding="utf-8-sig"), filename=str(policy_path))
    forbidden_roots = {"lib", "core", "api", "runtime"}
    bad: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".", 1)[0] in forbidden_roots:
                    bad.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0:
                bad.append(f"relative:{node.module}")
            elif node.module and node.module.split(".", 1)[0] in forbidden_roots:
                bad.append(node.module)
    assert bad == [], f"policy.py must stay leaf-level; found imports: {bad}"


def test_policy_canonical_exports_and_consumers_share_single_source() -> None:
    assert policy.FIG_ID_RE.fullmatch("fig_01-demo")
    assert not policy.FIG_ID_RE.fullmatch("../escape")
    assert policy.ARTIST_ID_RE.fullmatch("artist_2")
    assert policy.ARTIST_ID_RE.fullmatch("v12")
    assert policy.ARTIST_ID_RE.fullmatch("wb_3")
    assert not policy.ARTIST_ID_RE.fullmatch("artist_9")
    assert "mechanism" in policy.VALID_FIGURE_TRACKS
    assert "tikz" in policy.VALID_FIGURE_TRACKS
    assert policy.VALID_FIGURE_PLACEMENTS == ("main", "appendix")
    assert policy.MIN_DATA_FIGURE_FONT_PT == 8.0
    assert policy.MIN_HTML_DIAGRAM_FONT_PT == 6.5
    assert policy.DEFAULT_PAGE_WIDTH_MM == 160.0

    # Consumers share canonical compiled regex instances rather than redefining duplicates
    assert figure_history._FIG_ID_RE is policy.FIG_ID_RE
    assert figure_history._ARTIST_ID_RE is policy.ARTIST_ID_RE
    assert workbench_service._FIG_ID_RE is policy.FIG_ID_RE
    assert workbench_service._ARTIST_ID_RE is policy.ARTIST_ID_RE
    assert mechanism_studio._FIG_ID_RE is policy.FIG_ID_RE
    assert figure_regen._FIG_ID_RE is policy.FIG_ID_RE
    assert figure_regen._ARTIST_ID_RE is policy.ARTIST_ID_RE


def test_normalize_registry_payload_handles_all_legacy_and_edge_shapes(tmp_path: Path) -> None:
    # 1) Legacy top-level list
    payload, figs = policy.normalize_registry_payload(
        [
            {"fig_id": "fig_1", "title": "图一"},
            {"missing_id": True},
            "junk",
        ]
    )
    assert payload["schema_version"] == 1
    assert list(figs.keys()) == ["fig_1"]
    assert payload["figures"] is figs

    # 2) Dict with list-shaped figures and extra top-level metadata
    payload2, figs2 = policy.normalize_registry_payload(
        {"schema_version": 2, "extra": "keep", "figures": [{"fig_id": "fig_a", "track": "tikz"}]}
    )
    assert payload2["schema_version"] == 2
    assert payload2["extra"] == "keep"
    assert figs2["fig_a"]["track"] == "tikz"

    # 3) Dict with dict-shaped figures filtering non-dict values
    payload3, figs3 = policy.normalize_registry_payload(
        {"figures": {"fig_ok": {"title": "OK"}, "fig_bad": "corrupt"}}
    )
    assert payload3["schema_version"] == 1
    assert list(figs3.keys()) == ["fig_ok"]

    # 4) Invalid / null / scalar payloads return clean empty structures
    for bad in (None, "null", 42, True):
        p_empty, f_empty = policy.normalize_registry_payload(bad)
        assert p_empty == {"schema_version": 1, "figures": {}}
        assert f_empty == {}

    # 5) read_figure_registry & lookup_registry_record on disk + checker.update_figure_registry on legacy list file
    ws = WorkspacePaths(tmp_path / "ws_reg")
    ws.ensure_dirs()
    assert policy.read_figure_registry(ws.figures_registry_json) == ({"schema_version": 1, "figures": {}}, {})
    assert policy.lookup_registry_record(ws.figures_registry_json, "fig_1") == {}

    ws.figures_registry_json.write_text(
        json.dumps([{"fig_id": "fig_legacy", "title": "旧列表格式图", "caption": "旧图注"}], ensure_ascii=False),
        encoding="utf-8",
    )
    rec = policy.lookup_registry_record(ws.figures_registry_json, "fig_legacy")
    assert rec["title"] == "旧列表格式图"

    pdf_path = ws.figures_dir / "fig_legacy.pdf"
    _make_pdf(pdf_path, "Legacy List Registry")
    res = checker.inspect_figure(
        ws,
        fig_id="fig_legacy",
        pdf_path=pdf_path,
        track="matplotlib",
        vision_fn=None,
        require_vision=False,
        update_registry=True,
    )
    assert res.exit_code == 0
    saved = json.loads(ws.figures_registry_json.read_text(encoding="utf-8-sig"))
    assert isinstance(saved, dict) and isinstance(saved["figures"], dict)
    assert saved["figures"]["fig_legacy"]["title"] == "旧列表格式图"


# ---------------------------------------------------------------------------
# 2. core/figures/artist_session.py extraction & backward-compatible re-exports
# ---------------------------------------------------------------------------


def test_artist_session_exports_and_mechanism_studio_backward_reexports() -> None:
    assert mechanism_studio.ARTIST_DISALLOWED_TOOLS is artist_session.ARTIST_DISALLOWED_TOOLS
    assert mechanism_studio._model_id_supports_vision is artist_session.model_id_supports_vision
    assert mechanism_studio._model_id_has_strong_vision is artist_session.model_id_has_strong_vision
    assert mechanism_studio._route_supports_vision_image is artist_session.route_supports_vision_image
    assert mechanism_studio._route_has_strong_vision is artist_session.route_has_strong_vision
    assert mechanism_studio._resolve_artist_route_and_key is artist_session.resolve_artist_route_and_key
    assert mechanism_studio._resolve_workspace_lang is artist_session.resolve_workspace_lang
    assert mechanism_studio._stage_sandbox_files is artist_session.stage_sandbox_files
    assert mechanism_studio._score_candidate is artist_session.score_candidate
    assert callable(mechanism_studio._run_persistent_artist_turn)

    # Verify figure_regen imports session engine directly from artist_session (NOT mechanism_studio)
    regen_src = (REPO_ROOT / "core" / "figures" / "figure_regen.py").read_text(encoding="utf-8-sig")
    tree = ast.parse(regen_src)
    from_mech_studio: set[str] = set()
    from_artist_session: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module == "core.figures.mechanism_studio":
                from_mech_studio.update(a.name for a in node.names)
            elif node.module == "core.figures.artist_session":
                from_artist_session.update(a.name for a in node.names)
    assert {"run_persistent_artist_turn", "stage_sandbox_files", "route_supports_vision_image"}.issubset(from_artist_session)
    assert "_run_persistent_artist_turn" not in from_mech_studio
    assert "_stage_sandbox_files" not in from_mech_studio
    assert "_route_supports_vision_image" not in from_mech_studio


def test_artist_session_backup_rank_and_fallback_extraction(tmp_path: Path) -> None:
    # 1) Turn ranking prioritizes fewer total blockers, then fewer vision blockers, then higher score
    clean_rank = artist_session.compute_turn_rank(
        {"issues": [], "min_font_pt": 9.0, "drawing_count": 50},
        {"issues": []},
        [],
        [],
        vis_blocking=0,
        kind_tag="python",
    )
    vis_fail_rank = artist_session.compute_turn_rank(
        {"issues": [], "min_font_pt": 9.0, "drawing_count": 90},
        {"issues": []},
        [],
        [],
        vis_blocking=1,
        kind_tag="python",
    )
    mech_fail_rank = artist_session.compute_turn_rank(
        {"issues": [{"code": "clip", "severity": "major"}], "min_font_pt": 9.0, "drawing_count": 90},
        {"issues": []},
        [],
        [],
        vis_blocking=1,
        kind_tag="python",
    )
    assert clean_rank > vis_fail_rank > mech_fail_rank

    # 2) ArtistArtifactBackup saves best snapshot, refuses worse rank, restores & cleans up
    wdir = tmp_path / "artist_wdir"
    wdir.mkdir()
    (wdir / "picture.html").write_text("<html>v1-best</html>", encoding="utf-8")
    bk = artist_session.ArtistArtifactBackup(wdir)
    assert bk.maybe_save(clean_rank, {"tag": "v1"}) is True
    (wdir / "picture.html").write_text("<html>v2-worse</html>", encoding="utf-8")
    assert bk.maybe_save(vis_fail_rank, {"tag": "v2"}) is False
    bk.restore()
    assert (wdir / "picture.html").read_text(encoding="utf-8") == "<html>v1-best</html>"
    bk.cleanup()
    assert not bk.backup_dir.exists()

    # 3) Fallback source extraction writes plot.py / diagram.tex / picture.html from fenced responses
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)
    py_dir = tmp_path / "ext_py"
    py_dir.mkdir()
    artist_session.extract_fallback_source_from_response(
        "```python\nimport matplotlib.pyplot as plt\nplt.plot([1, 2])\n```",
        artist_id="artist_1",
        render_engine="python",
        wdir=py_dir,
        width_mm=160.0,
        color_ctx=color_ctx,
        ref_texts=[],
    )
    assert (py_dir / "plot.py").is_file() and "matplotlib" in (py_dir / "plot.py").read_text(encoding="utf-8")

    tex_dir = tmp_path / "ext_tex"
    tex_dir.mkdir()
    artist_session.extract_fallback_source_from_response(
        "```latex\n\\begin{tikzpicture}\\draw (0,0)--(1,1);\\end{tikzpicture}\n```",
        artist_id="artist_2",
        render_engine="tikz",
        wdir=tex_dir,
        width_mm=160.0,
        color_ctx=color_ctx,
        ref_texts=[],
    )
    assert (tex_dir / "diagram.tex").is_file() and r"\begin{tikzpicture}" in (tex_dir / "diagram.tex").read_text(encoding="utf-8")


def test_artist_session_direct_run_persistent_turn(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ws = WorkspacePaths(tmp_path / "ws_direct")
    ws.ensure_dirs()
    app_paths = AppPaths(root=tmp_path / "app")
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)
    wdir = tmp_path / "wdir_direct"
    wdir.mkdir()

    fake_route = SimpleNamespace(
        provider=SimpleNamespace(model_id="claude-sonnet-4-5", api_type="anthropic-messages", base_url="https://mock/v1")
    )

    class _FakeRunner:
        engine_mode = "custom"

        def __init__(self, *_a: Any, **_kw: Any) -> None:
            pass

        def run_turn(self, **kw: Any) -> Any:
            (kw["work_dir"] / "diagram.tex").write_text(r"\begin{tikzpicture}\draw (0,0)--(2,1);\end{tikzpicture}", encoding="utf-8")
            return SimpleNamespace(session_id="sess-direct", response_text="", timed_out=False, cancelled=False, error_message="", stderr_tail="")

    monkeypatch.setattr(artist_session, "ZCodeRunner", _FakeRunner)
    monkeypatch.setattr(artist_session, "resolve_figure_artist_route", lambda *a, **kw: fake_route)
    monkeypatch.setattr(artist_session, "resolve_route_credential", lambda *a, **kw: "sk-direct")
    monkeypatch.setattr(artist_session, "resolve_vision_config", lambda *a, **kw: None)
    monkeypatch.setattr(
        artist_session,
        "export_tikz_to_pdf",
        lambda _tex, out_pdf, **kw: (
            _make_pdf(out_pdf, "TikZ direct"),
            Path(kw["out_png"]).write_bytes(b"PNG"),
            SimpleNamespace(ok=True, error=""),
        )[2],
    )
    monkeypatch.setattr(
        artist_session,
        "check_pdf_geometry",
        lambda _p, **_kw: {"ok": True, "issues": [], "min_font_pt": 9.5, "drawing_count": 42},
    )

    res = artist_session.run_persistent_artist_turn(
        artist_id="artist_1",
        prompt="draw tikz",
        wdir=wdir,
        hdir=wdir / "home",
        ws=ws,
        ref_texts=[],
        width_mm=160.0,
        color_ctx=color_ctx,
        render_engine="tikz",
        kind="mechanism",
        profile=SimpleNamespace(proxy=None),  # type: ignore[arg-type]
        app_paths=app_paths,
        api_key="sk-direct",
        max_repair_rounds=1,
    )
    assert res["error"] == ""
    assert res["kind"] == "tikz"
    assert res["session_id"] == "sess-direct"
    assert res["geom"]["drawing_count"] == 42


# ---------------------------------------------------------------------------
# 3. figure_regen unification: TikZ prompt delegation, shared commit, dead branch removal
# ---------------------------------------------------------------------------


def test_regenerate_tikz_delegates_to_build_mechanism_tikz_prompt_for_targeted_and_fresh(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_tikz_regen")
    ws.ensure_dirs()
    app_paths = AppPaths(root=tmp_path / "app")
    color_ctx = resolve_effective_color_context(palette_id="cur_teal_orange", cmap_id="parula", respect_env=False)
    profile = SimpleNamespace(proxy=None)
    fake_route = SimpleNamespace(provider=SimpleNamespace(model_id="mock-tikz-model"))

    base_tex = ws.figures_dir / "fig_mech_tk.tex"
    base_tex.write_text(r"\begin{tikzpicture}\draw (0,0)--(3,0);\end{tikzpicture}", encoding="utf-8")

    prompt_builder_calls: list[dict[str, Any]] = []
    orig_builder = studio_prompts.build_mechanism_tikz_prompt

    def _spy_tikz_prompt(**kw: Any) -> str:
        prompt_builder_calls.append(kw)
        return orig_builder(**kw)

    turn_records: list[dict[str, Any]] = []

    def _fake_turn(**kw: Any) -> dict[str, Any]:
        wdir: Path = kw["wdir"]
        turn_records.append(
            {
                "prompt": kw["prompt"],
                "has_base_tex": (wdir / "base_diagram.tex").is_file(),
            }
        )
        _make_pdf(wdir / "picture.pdf", "TikZ regenerated")
        (wdir / "picture.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 16)
        return {
            "geom": {"ok": True, "issues": [], "min_font_pt": 9.2, "drawing_count": 55},
            "stray_numbers": [],
            "model_id": "mock-tikz-model",
        }

    monkeypatch.setattr(figure_regen, "build_mechanism_tikz_prompt", _spy_tikz_prompt)
    monkeypatch.setattr(figure_regen, "resolve_figure_artist_route", lambda *a, **kw: fake_route)
    monkeypatch.setattr(figure_regen, "_route_supports_vision_image", lambda _r: True)
    monkeypatch.setattr(figure_regen, "_run_persistent_artist_turn", _fake_turn)

    # Case A: Targeted revision with instruction + pinned region
    res_targeted = figure_regen._regenerate_tikz_mechanism_version(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech_tk",
        ver_id="v2",
        ver_num=2,
        topic="圆柱热湿耦合机理",
        section="model_formulation",
        caption="圆柱热湿耦合机理示意图",
        context_text="cylindrical heat and mass transfer",
        width_mm=155.0,
        height_mm=92.0,
        color_ctx=color_ctx,
        base_artifacts={"artist_id": "v1", "tex_path": base_tex},
        profile=profile,  # type: ignore[arg-type]
        api_key="sk-test",
        instruction="加粗对流传热红色箭头",
        regions=[{"x": 20, "y": 30, "region_label": "边界层", "note": "增加边界公式标注"}],
    )
    assert res_targeted["ok"] is True
    assert "定向优化" in res_targeted["artist_title"]
    assert len(prompt_builder_calls) == 1
    assert prompt_builder_calls[0]["fresh_redesign"] is False
    assert prompt_builder_calls[0]["has_base_tex"] is True
    assert prompt_builder_calls[0]["ver_num"] == 2
    assert turn_records[0]["has_base_tex"] is True
    p0 = turn_records[0]["prompt"]
    assert "加粗对流传热红色箭头" in p0
    assert "边界层 [定点 x=20%, y=30%]: 增加边界公式标注" in p0
    assert "cur_teal_orange" in p0
    assert "panelt" in p0 and "symlbl" in p0 and "base_diagram.tex" in p0

    # Case B: Plain fresh redesign (no instruction, no regions)
    res_fresh = figure_regen._regenerate_tikz_mechanism_version(
        ws,
        app_paths=app_paths,
        fig_id="fig_mech_tk",
        ver_id="v3",
        ver_num=3,
        topic="圆柱热湿耦合机理",
        section="model_formulation",
        caption="圆柱热湿耦合机理示意图",
        context_text="cylindrical heat and mass transfer",
        width_mm=155.0,
        height_mm=92.0,
        color_ctx=color_ctx,
        base_artifacts={"artist_id": "v1", "tex_path": base_tex},
        profile=profile,  # type: ignore[arg-type]
        api_key="sk-test",
    )
    assert res_fresh["ok"] is True
    assert "TikZ 机理重绘" in res_fresh["artist_title"]
    assert len(prompt_builder_calls) == 2
    assert prompt_builder_calls[1]["fresh_redesign"] is True
    assert prompt_builder_calls[1]["has_base_tex"] is False
    assert turn_records[1]["has_base_tex"] is False
    assert "BRAND-NEW XeLaTeX/TikZ" in turn_records[1]["prompt"]


def test_figure_regen_commit_error_packaging_and_dead_branch_removed(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_commit")
    ws.ensure_dirs()
    app_paths = AppPaths(root=tmp_path / "app")
    color_ctx = resolve_effective_color_context(palette_id="cur_npg", cmap_id="parula", respect_env=False)

    err_out = figure_regen._commit_regen_candidate(
        ws,
        app_paths=app_paths,
        fig_id="fig_err",
        ver_id="v2",
        new_cand={"ok": False, "error": "模拟渲染失败"},
        existing=[],
        state={},
        install_kind="experiment",
        topic="测试图",
        section="results",
        caption="测试图",
        color_ctx=color_ctx,
        width_mm=160.0,
        height_mm=96.0,
    )
    assert err_out == {"ok": False, "fig_id": "fig_err", "error": "模拟渲染失败"}

    # Dead unreachable `is_mechanism` parameter was removed from _regenerate_standard_matplotlib_version
    sig = inspect.signature(figure_regen._regenerate_standard_matplotlib_version)
    assert "is_mechanism" not in sig.parameters


# ---------------------------------------------------------------------------
# 4. display_planner.py cleanup: zero stale/unused imports & clean page budget
# ---------------------------------------------------------------------------


def test_display_planner_has_no_stale_imports_and_preserves_public_api() -> None:
    dp_path = REPO_ROOT / "core" / "figures" / "display_planner.py"
    tree = ast.parse(dp_path.read_text(encoding="utf-8-sig"), filename=str(dp_path))
    imported_modules: set[str] = set()
    imported_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module)
            for alias in node.names:
                imported_names.add(alias.asname or alias.name)

    assert "math" not in imported_modules
    assert "pathlib" not in imported_modules
    assert "core.figures.figure_match" not in imported_modules
    assert "EffectiveColorContext" not in imported_names
    assert "_CATEGORICAL_FAMILY_MAX" not in imported_names

    # Public & tested entry points preserved
    assert callable(display_planner.run_display_planner)
    assert callable(display_planner.get_planned_form_spec)
    assert callable(display_planner._enrich_planned_figures)

    # Merged _page_budget_targets behavior preserved across thresholds
    assert display_planner._page_budget_targets(25)["app_max"] == 1
    assert display_planner._page_budget_targets(30)["total_max"] == 14
    assert display_planner._page_budget_targets(40)["app_max"] == policy.MAX_APPENDIX_FIGURES
    assert display_planner._page_budget_targets(40)["total_max"] == 16
