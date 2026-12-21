"""Regression tests for U4/U5 gate fidelity, layout drift hygiene, MCP work-relative paths, and vision proxy."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf
import pytest

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.figures.html_export import export_html_to_pdf, find_headless_browser
from core.figures.vision_client import _build_httpx_kwargs, resolve_vision_config
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.bg_task_tools import handle_start_bg_task, handle_wait_task
from core.mcp_bridge.tools.data_fact_tools import handle_profile_data
from core.mcp_bridge.tools.latex_build_tools import _run_precompile_fixes
from core.mcp_bridge.tools.math_verify_tools import handle_verify_derivation
from core.workspace.paths import WorkspacePathViolationError, WorkspacePaths
from lib.gate.checks import cjk_quotes, u4_checks, u5_checks
from lib.publication import layout_review


def _write_pdf(path: Path, text: str, fontsize: float = 10.5) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        page = doc.new_page(width=453.5, height=220.0)
        page.insert_text((36, 72), text, fontsize=fontsize)
        doc.save(path)


def test_u4_gates_accept_real_html_katex_pdfs_and_reject_tiny_text(tmp_path: Path) -> None:
    """Export bundled HTML+KaTeX templates via headless browser and verify U4 gates pass them."""
    if not find_headless_browser():
        pytest.skip("Headless browser unavailable")

    ws = WorkspacePaths(tmp_path / "ws_html")
    ws.ensure_dirs("standalone_pdf")
    (ws.reports_dir / "TASK_CONTRACT.json").write_text(
        json.dumps({"contest_profile": {"template": "cumcm", "lang": "zh", "page_width_mm": 160.0}}),
        encoding="utf-8",
    )

    tpl_dir = AppPaths.default().root / "core" / "figures" / "html_templates"
    entries = []
    for tpl_name in ("flow-c013", "flow-c015"):
        out_pdf = ws.figures_dir / f"{tpl_name}.pdf"
        res = export_html_to_pdf(
            tpl_dir / f"{tpl_name}.html",
            out_pdf,
            width_mm=160.0,
            height_mm=None,
            palette="blue",
            preserve_html_height=True,
        )
        assert res.ok and not [i for i in res.geometry_issues if i.get("severity") != "info"], res
        entries.append(
            {
                "fig_id": tpl_name,
                "track": "html_katex",
                "pdf_path": f"work/figures/{tpl_name}.pdf",
                "width_mm": 160.0,
                "caption": f"{tpl_name} schematic",
            }
        )
    ws.figures_registry_json.write_text(json.dumps({"figures": entries}), encoding="utf-8")

    assert u4_checks.check_html_pdf(ws.work_dir) == 0
    assert u4_checks.check_figure_pdf_quality(ws.work_dir) == 0

    # Non-KaTeX tiny text must still fail printed typography checks.
    _write_pdf(ws.figures_dir / "tiny_bad.pdf", "Too small label", fontsize=5.0)
    assert u4_checks.check_figure_pdf_quality(ws.work_dir) == 1


def test_u4_figure_sources_allows_plot_config_literals_and_catches_data_arrays(tmp_path: Path) -> None:
    """Allow axis ticks/bins/levels/layout ratios while blocking hardcoded result arrays."""
    ws = WorkspacePaths(tmp_path / "ws_src")
    ws.ensure_dirs("in_paper")
    good_src = ws.figures_dir / "gen_good.py"
    good_src.write_text(
        "import csv\n"
        "def render(ax):\n"
        "    rows = list(csv.DictReader(open('results/q1.csv')))\n"
        "    bins = [0, 10, 20, 30, 40, 50, 60]\n"
        "    levels = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]\n"
        "    ax.set_xticks([0, 1, 2, 3, 4, 5])\n"
        "    ax.contourf(rows, levels=[1, 2, 3, 4, 5, 6])\n"
        "    cfg = {'width_ratios': [1, 1, 1, 1, 1, 1]}\n"
        "    return bins, levels, cfg\n",
        encoding="utf-8",
    )
    ws.figures_registry_json.write_text(
        json.dumps(
            {
                "figures": {
                    "fig_ok": {
                        "fig_id": "fig_ok",
                        "track": "matplotlib",
                        "src_path": "work/figures/gen_good.py",
                        "pdf_path": "work/figures/fig_ok.pdf",
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    assert u4_checks.check_figure_sources(ws.work_dir) == 0

    # Hardcoded negative data array fails.
    bad_signed = ws.figures_dir / "gen_bad_signed.py"
    bad_signed.write_text(
        "import json\n"
        "data = json.load(open('results/q1.json'))\n"
        "fabricated = [-3.2, -1.5, 0.0, 1.4, 2.8, 4.1]\n",
        encoding="utf-8",
    )
    ws.figures_registry_json.write_text(
        json.dumps({"figures": {"fig_bad": {"fig_id": "fig_bad", "track": "matplotlib", "src_path": "work/figures/gen_bad_signed.py"}}}),
        encoding="utf-8",
    )
    assert u4_checks.check_figure_sources(ws.work_dir) == 1

    # Hardcoded inline plot coordinates fail.
    bad_call = ws.figures_dir / "gen_bad_call.py"
    bad_call.write_text(
        "import json\n"
        "data = json.load(open('results/q1.json'))\n"
        "def f(ax):\n"
        "    ax.plot([1, 2, 3, 4, 5, 6], [10.1, 20.2, 30.3, 40.4, 50.5, 60.6])\n",
        encoding="utf-8",
    )
    ws.figures_registry_json.write_text(
        json.dumps({"figures": {"fig_bad2": {"fig_id": "fig_bad2", "track": "matplotlib", "src_path": "work/figures/gen_bad_call.py"}}}),
        encoding="utf-8",
    )
    assert u4_checks.check_figure_sources(ws.work_dir) == 1


def test_u5_precompile_hygiene_passes_layout_drift_and_rejects_content_edits(tmp_path: Path) -> None:
    """Verify deterministic precompile quote/path/table fixes satisfy both cjk_quotes and layout_drift_diff."""
    ws = WorkspacePaths(tmp_path / "ws_layout")
    ws.ensure_dirs("standalone_pdf")
    sec = ws.paper_sections_dir / "s1.tex"
    sec.write_text(
        '本文构建"自适应调度"模型。\n'
        "\\includegraphics[width=0.8\\textwidth]{figures\\fig1.pdf}\n"
        "\\begin{tabular}{cc}\n"
        "\\toprule\n"
        "指标 & 120.5\n"
        "\\bottomrule\n"
        "\\end{tabular}\n",
        encoding="utf-8",
    )
    layout_review.begin(ws.work_dir, source_digest="abc123", author_receipts=[])

    fixed = _run_precompile_fixes(ws.paper_dir, lang="zh")
    assert "sections/s1.tex" in fixed
    assert cjk_quotes.main(["--root", str(ws.work_dir), "--dry-run"]) == 0
    assert u5_checks.check_layout_drift_diff(ws.work_dir) == 0

    # Any numeric or prose mutation after layout baseline must still fail.
    sec.write_text(sec.read_text(encoding="utf-8").replace("120.5", "125.0"), encoding="utf-8")
    assert u5_checks.check_layout_drift_diff(ws.work_dir) == 1


def test_u5_proof_claims_support_multiline_latex_environments(tmp_path: Path) -> None:
    """Verify multiline theorem/proof blocks pass when backed by verified equations and fail otherwise."""
    ws = WorkspacePaths(tmp_path / "ws_proof")
    ws.ensure_dirs("in_paper")
    ws.derivation_ledger_md.write_text(
        "# Derivations\n\neq:q1:convex\n$$x^2 + 2x + 1 = (x+1)^2$$\n",
        encoding="utf-8",
    )
    res = handle_verify_derivation(
        MCPBridgeContext(unit="U2", workspace_root=ws.root),
        {"eq_id": "eq:q1:convex", "lhs": "x**2 + 2*x + 1", "rhs": "(x + 1)**2", "vars": ["x"]},
    )
    assert res["verified"]

    sec = ws.paper_sections_dir / "s1.tex"
    sec.write_text(
        "\\begin{theorem}\n"
        "\\label{eq:q1:convex}\n"
        "定理 1：目标函数在可行域上严格凸。\n"
        "\\end{theorem}\n\n"
        "\\begin{proof}\n"
        "由式 \\eqref{eq:q1:convex} 可直接推得二阶导数恒正。\n"
        "\\end{proof}\n\n"
        "证明如下：\n"
        "由式 \\eqref{eq:q1:convex} 知驻点唯一。\n",
        encoding="utf-8",
    )
    assert u5_checks.check_unregistered_proof_claims(ws.work_dir) == 0

    # Unbacked theorem environment must fail.
    sec.write_text("\\begin{theorem}\nEvery feasible schedule is optimal.\n\\end{theorem}\n", encoding="utf-8")
    assert u5_checks.check_unregistered_proof_claims(ws.work_dir) == 1

    # Blank-line separated reference cannot satisfy an earlier unanchored claim.
    sec.write_text("证明如下：\n\n另起一段才提及 \\eqref{eq:q1:convex}。\n", encoding="utf-8")
    assert u5_checks.check_unregistered_proof_claims(ws.work_dir) == 1


def test_mcp_profile_data_and_bg_task_support_work_relative_paths_and_block_escapes(tmp_path: Path) -> None:
    """Verify work-relative paths (../产物/原始数据/ and results/) resolve safely while blocking traversal."""
    ws = WorkspacePaths(tmp_path / "ws_paths")
    ws.ensure_dirs("standalone_pdf")
    ctx = MCPBridgeContext(unit="U3", workspace_root=ws.root)

    (ws.deliverable_raw_data_dir / "orders.csv").write_text("x,y\n1,2\n3,4\n", encoding="utf-8")
    (ws.results_dir / "q1.json").write_text(json.dumps({"objective": 42}), encoding="utf-8")

    # Both workspace-relative and work-relative paths succeed.
    p_rel = handle_profile_data(ctx, {"path": "../产物/原始数据/orders.csv"})
    assert p_rel["ok"] is True and p_rel["rows"] == 2
    p_work = handle_profile_data(ctx, {"path": "results/q1.json"})
    assert p_work["ok"] is True and p_work["kind"] == "json_object"

    with pytest.raises(WorkspacePathViolationError):
        handle_profile_data(ctx, {"path": "../../outside.txt"})

    # start_bg_task with cwd='.' and work-relative checkpoint runs inside work/.
    started = handle_start_bg_task(
        ctx,
        {
            "command": [
                sys.executable,
                "-c",
                "import json, pathlib; pathlib.Path('results/ckpt.json').write_text(json.dumps({'ok': True}))",
            ],
            "cwd": ".",
            "checkpoint_path": "results/ckpt.json",
            "label": "rel_cwd",
        },
    )
    assert started["ok"] is True
    assert Path(started["checkpoint_path"]).resolve() == (ws.results_dir / "ckpt.json").resolve()
    waited = handle_wait_task(ctx, {"task_id": started["task_id"], "timeout_s": 10})
    assert waited["status"] == "completed" and waited["checkpoint"] == {"ok": True}

    with pytest.raises(WorkspacePathViolationError):
        handle_start_bg_task(ctx, {"command": [sys.executable, "-c", "pass"], "cwd": "../../outside"})


def test_vision_config_propagates_proxy_policy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure ModelProfile.proxy direct/custom modes propagate to VisionEndpointConfig httpx settings."""
    from api.services.provider_credentials import save_provider_credential

    for name in ("VISION_DISABLE", "VISION_API_BASE", "VISION_API_TYPE", "VISION_MODEL", "VISION_API_KEY", "ZCODE_API_KEY", "NMA_ZCODE_API_KEY_SCOPE"):
        monkeypatch.delenv(name, raising=False)

    paths = AppPaths(root=tmp_path / "app_proxy")
    profile = ModelProfile()
    profile.provider.base_url = "https://api.example.invalid/v1"
    profile.provider.model_id = "vision-model"
    profile.proxy.mode = "direct"
    paths.model_profile_file.parent.mkdir(parents=True, exist_ok=True)
    paths.model_profile_file.write_text(profile.model_dump_json(), encoding="utf-8")
    save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "test-key")

    cfg = resolve_vision_config(paths)
    assert cfg is not None and cfg.proxy is not None and cfg.proxy.mode == "direct"
    assert _build_httpx_kwargs(cfg)["trust_env"] is False

    profile.proxy.mode = "custom"
    profile.proxy.https_proxy = "http://127.0.0.1:7890"
    paths.model_profile_file.write_text(profile.model_dump_json(), encoding="utf-8")
    cfg_custom = resolve_vision_config(paths)
    assert cfg_custom is not None
    kwargs = _build_httpx_kwargs(cfg_custom)
    assert kwargs["trust_env"] is False and "https://" in kwargs["mounts"]
