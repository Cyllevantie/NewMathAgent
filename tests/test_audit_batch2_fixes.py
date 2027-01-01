"""Regression tests for Full Similar-Bug Audit — Batch 2 (P1-7..P1-21, P2-1..P2-12)."""
from __future__ import annotations

import ast
import json
import subprocess
from pathlib import Path
from typing import Any

import httpx
import pytest

from core.workspace.paths import WorkspacePaths

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# P1-7: math_verify_tools (SymPy dims, property validation, keywords, BOM)
# ---------------------------------------------------------------------------


def test_p1_7_dimensions_constants_fractional_powers_and_functions(tmp_path: Path) -> None:
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.math_verify_tools import handle_check_dimensions

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    ctx = MCPBridgeContext(unit="U2", workspace_root=ws.root)

    # pi & E dimensionless, fractional power x**(1/2) & x**0.5 & Rational(1,2)
    r1 = handle_check_dimensions(
        ctx,
        {
            "expr": "2 * pi * (L / g)**(1/2)",
            "unit_map": {"L": "m", "g": "m/s^2"},
            "expected_unit": "s",
        },
    )
    assert r1["verified"] is True, r1

    r2 = handle_check_dimensions(
        ctx,
        {
            "expr": "(2 * g * L)**0.5 * E**0",
            "unit_map": {"L": "m", "g": "m/s^2"},
            "expected_unit": "m/s",
        },
    )
    assert r2["verified"] is True, r2

    r3 = handle_check_dimensions(
        ctx,
        {
            "expr": "Max(x, Abs(y)) + Min(x, y) * atan2(x, y)",
            "unit_map": {"x": "m", "y": "m"},
            "expected_unit": "m",
        },
    )
    assert r3["verified"] is True, r3


def test_p1_7_property_typo_does_not_stamp_and_nonsmooth_convex_and_keywords(tmp_path: Path) -> None:
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.math_verify_tools import (
        _stamp_derivation_index,
        handle_check_property,
        handle_verify_derivation,
    )

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    ctx = MCPBridgeContext(unit="U2", workspace_root=ws.root)

    # Invalid property typo must NOT poison DERIVATION_INDEX.json
    bad = handle_check_property(
        ctx,
        {"eq_id": "eq:q1:obj", "expr": "x**2", "property": "convx_typo", "bounds": {"x": [0, 1]}},
    )
    assert bad.get("verified") is not True
    derivation_index = ws.reports_dir / "DERIVATION_INDEX.json"
    assert not derivation_index.exists()

    # Non-smooth Max/Abs convex check uses midpoint sampling without DiracDelta NameError
    conv = handle_check_property(
        ctx,
        {"eq_id": "eq:q1:obj", "expr": "Max(x, -x) + x**2", "property": "convex", "bounds": {"x": [-2, 2]}},
    )
    assert conv["verified"] is True, conv

    # Constant derivative of complex expression must not pass real-valued check or crash TypeError
    cplx = handle_check_property(
        ctx,
        {"expr": "x + I", "property": "monotone_increasing", "wrt": "x", "bounds": {"x": [0, 1]}},
    )
    assert cplx["verified"] is False, cplx

    # Modeling keywords beyond lambda (yield, return, in, from)
    kw = handle_verify_derivation(
        ctx,
        {"lhs": "(yield + return) * in", "rhs": "yield * in + return * in", "vars": ["yield", "return", "in"]},
    )
    assert kw["verified"] is True, kw

    # BOM reading & corrupt file preservation in _stamp_derivation_index
    derivation_index.write_bytes(
        b"\xef\xbb\xbf" + json.dumps({"equations": {"eq:q1:existing": {"checks": {"verify_derivation": {"verified": True}}}}}).encode("utf-8")
    )
    _stamp_derivation_index(ctx, "eq:q1:new", "verify_derivation", {"verified": True})
    data = json.loads(derivation_index.read_text(encoding="utf-8"))
    assert "eq:q1:existing" in data["equations"]
    assert "eq:q1:new" in data["equations"]

    # Corrupt non-empty file must NOT be wiped
    corrupt_bytes = b"{not valid json"
    derivation_index.write_bytes(corrupt_bytes)
    _stamp_derivation_index(ctx, "eq:q1:after_corrupt", "verify_derivation", {"verified": True})
    assert derivation_index.read_bytes() == corrupt_bytes


# ---------------------------------------------------------------------------
# P1-8 & P1-9: latex_build_tools (layout_metrics.ok, APMCM profile, paths)
# ---------------------------------------------------------------------------


def test_p1_8_and_p1_9_latex_build_path_normalization_and_layout_ok(tmp_path: Path) -> None:
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.latex_build_tools import (
        _detect_contest_identity,
        _resolve_tex_path,
        _resolve_workspace_pdf_path,
    )

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    ctx = MCPBridgeContext(unit="U5", workspace_root=ws.root)
    (ws.paper_dir / "main.tex").write_text("\\documentclass{article}\n", encoding="utf-8")
    (ws.paper_dir / "main.pdf").write_bytes(b"%PDF-1.4\n")
    ws.project_json.write_text(
        json.dumps({"contest_profile": {"template": "apmcm"}}),
        encoding="utf-8",
    )

    tpl_id, lang = _detect_contest_identity(ctx)
    assert tpl_id == "apmcm"
    assert lang == "en"

    # Backslash and work/-relative paths resolve inside paper/work
    for raw in ("main.tex", "paper/main.tex", "paper\\main.tex", "work/paper/main.tex", "work\\paper\\main.tex"):
        resolved = _resolve_tex_path(ctx, raw)
        assert resolved == (ws.paper_dir / "main.tex").resolve(), (raw, resolved)

    for raw in ("paper/main.pdf", "paper\\main.pdf", "work/paper/main.pdf", "work\\paper\\main.pdf"):
        resolved = _resolve_workspace_pdf_path(ctx, raw)
        assert resolved == (ws.paper_dir / "main.pdf").resolve(), (raw, resolved)

    # Verify handle_compile_tex uses status == "PASS" instead of nonexistent mrep.get("ok")
    src = (REPO_ROOT / "core" / "mcp_bridge" / "tools" / "latex_build_tools.py").read_text(encoding="utf-8")
    assert 'mrep.get("ok"' not in src
    assert "profile_for(" in src


# ---------------------------------------------------------------------------
# P1-10 & P2-8a: literature_tools (LaTeX escaping & Retry-After cap)
# ---------------------------------------------------------------------------


def test_p1_10_and_p2_8a_literature_escaping_and_retry_after_cap(tmp_path: Path) -> None:
    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools.literature_tools import _parse_retry_after_seconds, handle_register_citation

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    ctx = MCPBridgeContext(unit="U1", workspace_root=ws.root)

    def _resp(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "message": {
                    "DOI": "10.1000/a_b&c",
                    "title": ["50% Optimization of A & B #1 with $x_0$"],
                    "container-title": ["Journal of Math & Physics_2025"],
                    "author": [{"given": "A.", "family": "Smith_Jr"}],
                    "issued": {"date-parts": [[2025]]},
                }
            },
        )

    with httpx.Client(transport=httpx.MockTransport(_resp)) as client:
        res = handle_register_citation(ctx, {"cite_key": "smith2025", "doi": "10.1000/a_b&c"}, http_client=client)
    assert res["verified"] is True
    bib = res["bibitem"]
    assert r"\&" in bib and r"\%" in bib and r"\#" in bib and r"\_" in bib and r"\$" in bib

    # Absurd Retry-After values are capped safely (while preserving 120s compatibility)
    assert _parse_retry_after_seconds("999999999", 60.0) <= 300.0
    assert _parse_retry_after_seconds("120", 60.0) == 120.0


# ---------------------------------------------------------------------------
# P1-11: data_fact_tools (multi-RG parquet, duplicate cols, corrupt xlsx, GBK)
# ---------------------------------------------------------------------------


def test_p1_11_data_fact_tools_edge_cases(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import pandas as pd
    import pyarrow as pa
    import pyarrow.parquet as pq

    from core.mcp_bridge.server import MCPBridgeContext
    from core.mcp_bridge.tools import data_fact_tools
    from core.mcp_bridge.tools.data_fact_tools import _profile_dataframe, handle_profile_data

    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    raw_dir = ws.deliverable_raw_data_dir
    raw_dir.mkdir(parents=True, exist_ok=True)
    ctx = MCPBridgeContext(unit="U1", workspace_root=ws.root)

    # Multi-row-group Parquet exceeding _TABLE_LIMIT reports sampled=True
    monkeypatch.setattr(data_fact_tools, "_TABLE_LIMIT", 500)
    pq_path = raw_dir / "multi_rg.parquet"
    t1 = pa.table({"x": list(range(300))})
    t2 = pa.table({"x": list(range(300, 650))})
    with pq.ParquetWriter(pq_path, t1.schema) as writer:
        writer.write_table(t1)
        writer.write_table(t2)
    pq_res = handle_profile_data(ctx, {"path": str(pq_path)})
    assert pq_res.get("sampled") is True, pq_res
    assert pq_res.get("total_rows") == 650, pq_res

    # Duplicate column names must not crash with AttributeError
    dup_df = pd.DataFrame([[1, 2], [3, 4]], columns=["dup", "dup"])
    prof = _profile_dataframe(dup_df, 100)
    assert len(prof["columns"]) == 2

    # Corrupt .xlsx returns structured error instead of unhandled exception
    bad_xlsx = raw_dir / "corrupt.xlsx"
    bad_xlsx.write_bytes(b"not a valid zip xlsx")
    xlsx_res = handle_profile_data(ctx, {"path": str(bad_xlsx)})
    assert xlsx_res.get("error"), xlsx_res

    # GB18030 text file decodes cleanly
    gbk_txt = raw_dir / "gbk_note.txt"
    gbk_txt.write_bytes("数学建模测试说明：温度阈值 37.5 度".encode("gb18030"))
    txt_res = handle_profile_data(ctx, {"path": str(gbk_txt)})
    assert "数学建模测试说明" in str(txt_res), txt_res


# ---------------------------------------------------------------------------
# P1-12: result_contract UTF-8 subprocess handling
# ---------------------------------------------------------------------------


def test_p1_12_result_contract_subprocess_utf8_env() -> None:
    prim = (REPO_ROOT / "lib" / "result_contract" / "primitives.py").read_text(encoding="utf-8")
    exec_src = (REPO_ROOT / "lib" / "result_contract" / "execution.py").read_text(encoding="utf-8")
    for src in (prim, exec_src):
        assert "PYTHONUTF8" in src
        assert 'errors="replace"' in src or "errors='replace'" in src


# ---------------------------------------------------------------------------
# P1-13 & P2-10b: u5_checks (summary textbf unwrap & cref/autoref)
# ---------------------------------------------------------------------------


def test_p1_13_and_p2_10b_u5_checks_summary_textbf_and_cref() -> None:
    from lib.gate.checks.u5_checks import _proof_anchors, _strip_summary_latex

    raw = r"We present \textbf{Task 1} using \textit{coupled dynamics} achieving \emph{98.4\%} accuracy."
    stripped = _strip_summary_latex(raw)
    assert "Task 1" in stripped
    assert "coupled dynamics" in stripped
    assert "98.4" in stripped

    assert _proof_anchors(r"See \cref{eq:a, eq:b}.", {"eq:a", "eq:b"}) is True
    assert _proof_anchors(r"See \Cref{eq:main}.", {"eq:main"}) is True
    assert _proof_anchors(r"See \autoref{eq:1}.", {"eq:1"}) is True
    assert _proof_anchors(r"See \cref{eq:a, eq:b}.", {"eq:b"}) is False


# ---------------------------------------------------------------------------
# P1-14: u1_u2_checks (symbol table scoping & $...$ stripping)
# ---------------------------------------------------------------------------


def test_p1_14_symbol_table_scoping_and_math_wrapper_stripping() -> None:
    from lib.gate.checks.u1_u2_checks import _extract_symbol_table_rows

    generic_table = (
        "## Model Comparison\n\n"
        "| Method | Metric | Notes |\n"
        "| --- | --- | --- |\n"
        "| Baseline | 0.85 | fast |\n"
        "| Q1 | 0.91 | accurate |\n"
    )
    assert _extract_symbol_table_rows(generic_table) == []

    sym_table = (
        "## 符号说明\n\n"
        "| 符号 | 含义 | 单位 |\n"
        "| --- | --- | --- |\n"
        "| $x_i$ | 第 $i$ 个位置 | m |\n"
        "| x_i | 重复定义 | m |\n"
    )
    rows = _extract_symbol_table_rows(sym_table)
    syms = [sym for sym, _ in rows]
    assert syms == ["x_i", "x_i"], rows


# ---------------------------------------------------------------------------
# P1-15: cjk_quotes multiline verbatim/lstlisting protection across blank lines
# ---------------------------------------------------------------------------


def test_p1_15_cjk_quotes_protects_multiline_lstlisting_with_blank_lines() -> None:
    from lib.gate.checks.cjk_quotes import normalize_document

    doc = (
        "\\begin{lstlisting}[language=Python]\n"
        'label = "温度分布"\n'
        "\n"
        'title = "时间序列"\n'
        "\\end{lstlisting}\n"
    )
    out, changed = normalize_document(doc)
    assert out == doc and changed == 0


# ---------------------------------------------------------------------------
# P1-16: publication/checks (duplicate captions prose filter & formula gap)
# ---------------------------------------------------------------------------


def test_p1_16_publication_checks_prose_caption_and_inline_formula_gap() -> None:
    from lib.publication.checks import duplicate_caption_issues, formula_clearance_issues

    def _chars(text: str, x0: float, y0: float, y1: float, font: str = "SimSun") -> list[dict[str, Any]]:
        out = []
        x = x0
        for ch in text:
            out.append({"c": ch, "bbox": (x, y0, x + 8.0, y1)})
            x += 8.0
        return out

    class _MockPage:
        def __init__(self, text: str, rawdict: dict[str, Any] | None = None) -> None:
            self._text = text
            self._rawdict = rawdict or {"blocks": []}

        def get_text(self, mode: str = "text") -> Any:
            if mode == "rawdict":
                return self._rawdict
            return self._text

    # Body prose referencing "表 1 汇总了..." must NOT trigger duplicate caption
    pages = [
        _MockPage("表 1 关键参数设置\n表 1 汇总了各模型的误差指标，结果表明改进模型更优。\n"),
    ]
    assert duplicate_caption_issues(pages) == []

    # Inline "由前文推导的式 (1)" separated by tiny horizontal gap (<=12pt) must not trigger clearance FAIL
    rawdict = {
        "blocks": [
            {
                "type": 0,
                "lines": [
                    {
                        "bbox": (72.0, 200.0, 200.0, 212.0),
                        "spans": [
                            {"font": "SimSun", "chars": _chars("由前文推导的式", 72.0, 200.0, 212.0)},
                            {"font": "SimSun", "chars": _chars("(1)", 132.0, 200.0, 212.0)},
                        ],
                    },
                    {
                        "bbox": (72.0, 213.0, 260.0, 225.0),
                        "spans": [
                            {"font": "SimSun", "chars": _chars("紧随其后的正常正文行内容。", 72.0, 213.0, 225.0)},
                        ],
                    },
                ],
            }
        ]
    }
    assert formula_clearance_issues([_MockPage("", rawdict)]) == []


# ---------------------------------------------------------------------------
# P1-17: gate/specs exit code 2 & publication/preflight fail-closed
# ---------------------------------------------------------------------------


def test_p1_17_gate_specs_exit_code_2_and_preflight_fail_closed(tmp_path: Path) -> None:
    from lib.gate.specs import spec_by_name
    from lib.publication.preflight import run_preflight

    for spec_name in ("caption_inventory", "md_formula_wrap", "md_formula_wrap_u5", "cjk_quotes", "check_citations"):
        spec = spec_by_name(spec_name)
        assert spec is not None, spec_name
        exit_map = dict(spec.exit_meaning)
        assert exit_map.get(2) not in ("pass", "skipped"), (spec_name, exit_map)

    # Corrupt PDF must FAIL preflight rather than passing with summary_pages=0
    work = tmp_path / "work"
    (work / "paper").mkdir(parents=True)
    bad_pdf = work / "paper" / "main.pdf"
    bad_pdf.write_bytes(b"corrupt-pdf-bytes")
    rep = run_preflight(work, pdf_path=bad_pdf)
    assert rep["status"] == "FAIL"
    assert rep["issues"]


# ---------------------------------------------------------------------------
# P1-18 & P2-12: placeholders, ai_report, ai_usage, citations, prose_lint,
#                skeleton_wording, package_integration
# ---------------------------------------------------------------------------


def test_p1_18_and_p2_12_validators_and_ai_usage(tmp_path: Path) -> None:
    from lib.paper_checks.ai_report import _has_institution_leak
    from lib.utils.ai_usage import is_ai_tool_bibitem
    from lib.validators import check_citations, prose_lint
    from lib.validators.package_integration import package_usage_problems
    from lib.validators.placeholders import PLACEHOLDER_RE
    from lib.validators.skeleton_wording import _abstract_result_context

    # P1-18: multiline + backslash placeholder caught; normal math/C++ ignored
    assert PLACEHOLDER_RE.search("<Report on Use of AI:\nTeam #\\TeamNumber.>") is not None
    assert PLACEHOLDER_RE.search("$x < 5$ and $y > 2$ and vector<int>") is None

    # P2-12: ai_report high school / college not flagged; real university flagged
    assert _has_institution_leak("The model evaluates high school and college attendance rates.") is False
    assert _has_institution_leak("Completed at Tsinghua University.") is True

    # P1-18: multi-vendor & EN AI tool bibitems
    assert is_ai_tool_bibitem(r"\bibitem{ai_tool_deepseek} DeepSeek-R1. AI Tool Entry.") is True
    assert is_ai_tool_bibitem(r"\bibitem{openai_o3} OpenAI o3-mini. Large Language Model.") is True
    assert is_ai_tool_bibitem(r"\bibitem{vaswani2017} Vaswani et al. Attention Is All You Need[C]. NeurIPS, 2017.") is False

    # P2-12: check_citations skips Crossref lookup for [S] and [D]
    cit_src = (REPO_ROOT / "lib" / "validators" / "check_citations.py").read_text(encoding="utf-8")
    assert "[?:P|S|D|" in cit_src or "(?:P|S|D|" in cit_src
    refs_dir = tmp_path / "cit_ws" / "paper" / "blocks"
    refs_dir.mkdir(parents=True)
    refs_file = refs_dir / "references.tex"
    refs_file.write_text(
        "\\begin{thebibliography}{9}\n"
        "\\bibitem{std1} GB/T 7714-2015[S]. 北京: 中国标准出版社, 2015.\n"
        "\\bibitem{thesis1} 张三. 磁浮系统建模[D]. 北京: 示例大学, 2024.\n"
        "\\end{thebibliography}\n",
        encoding="utf-8",
    )
    called_query = []
    orig_query = check_citations.check_query
    try:
        check_citations.check_query = lambda *a, **kw: (called_query.append(a) or ("NOT_FOUND", "", "called"))  # type: ignore[assignment]
        rc = check_citations.main(["--root", str(tmp_path / "cit_ws"), "--references", "paper/blocks/references.tex"])
        assert rc == 0 and not called_query
    finally:
        check_citations.check_query = orig_query  # type: ignore[assignment]

    # P2-12: prose_lint ignores escaped \$ in Chinese abstract
    abs_root = tmp_path / "abs_ws"
    (abs_root / "paper" / "blocks").mkdir(parents=True)
    (abs_root / "paper" / "blocks" / "abstract.tex").write_text(
        "\\begin{abstract}\n模型将年度成本降至 \\$120 万，综合误差小于 1.5\\%。\n\\end{abstract}\n",
        encoding="utf-8",
    )
    abs_issues: list[str] = []
    abs_advisories: list[str] = []
    prose_lint._abstract_rules(abs_root, abs_issues, abs_advisories)
    assert not any("美元" in str(i) or "数学" in str(i) or "公式" in str(i) for i in abs_issues), abs_issues

    # P2-12: skeleton_wording exempts "失败率低至"
    import re as _re

    sample_body = "方案使通信失败率低至 0.2%。"
    hit = _re.search(r"失败", sample_body)
    assert hit is not None and _abstract_result_context(sample_body, hit) is True

    # P2-12: package_integration flags \setstretch even when setspace not chosen
    pkg_root = tmp_path / "pkg_ws"
    (pkg_root / "paper" / "sections").mkdir(parents=True)
    (pkg_root / "paper" / "sections" / "1_intro.tex").write_text(
        "\\section{Intro}\n\\setstretch{1.5}\nBody text.\n",
        encoding="utf-8",
    )
    problems = package_usage_problems(pkg_root, selected=[])
    assert any("行距" in str(p) or "setstretch" in str(p) for p in problems), problems


# ---------------------------------------------------------------------------
# P1-19, P1-20, P1-21, P2-1, P2-3, P2-4: Figure pipeline fixes
# ---------------------------------------------------------------------------


def test_p1_19_to_p2_4_figure_pipeline_fixes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from core.contracts.schemas import FigureRecord
    from core.figures import html_export, plan_enrich
    from core.figures.figure_history import _find_artist_dir
    from core.figures.studio_prompts import PRINTPAGE_SCRIPT

    # P1-19: draft DOM filter uses real html_export codes, not dead names
    for dead in ("canvas_overflow", "horizontal_overflow", "svg_clipped", "element_out_of_bounds", "clipped_text"):
        assert dead not in PRINTPAGE_SCRIPT
    for real_code in ("dom_edge_clipping", "dom_text_overflow", "svg_primitive_out_of_viewbox", "dom_audit_failed"):
        assert real_code in PRINTPAGE_SCRIPT

    # P1-19: audit_html_dom_and_norms fails closed on missing file / timeout
    missing_res = html_export.audit_html_dom_and_norms(tmp_path / "does_not_exist.html")
    assert missing_res["ok"] is False
    assert any(i.get("code") == "dom_audit_failed" for i in missing_res.get("issues", []))

    dummy_html = tmp_path / "dummy.html"
    dummy_html.write_text("<html><body><p>hi</p></body></html>", encoding="utf-8")
    monkeypatch.setattr(html_export, "find_headless_browser", lambda *_a, **_kw: Path("/fake/chromium"))

    def _raise_timeout(*_a: Any, **_kw: Any) -> Any:
        raise subprocess.TimeoutExpired(cmd=["chromium"], timeout=1)

    monkeypatch.setattr(html_export.subprocess, "run", _raise_timeout)
    to_res = html_export.audit_html_dom_and_norms(dummy_html)
    assert to_res["ok"] is False
    assert any(i.get("code") == "dom_audit_failed" for i in to_res.get("issues", []))

    # P1-20: @page px size gets zoom-scaled cleanly without clipping
    px_html = "<html><head><style>@page { size: 960px 560px; } body { width: 960px; height: 560px; }</style></head><body>ok</body></html>"
    injected_html, _eff_h = html_export._inject_page_width_and_palette(px_html, width_mm=160.0, height_mm=95.0, palette="")
    assert "zoom:" in injected_html

    # P1-21: plan_enrich normalizes "python" -> valid FigureRecord track
    raw_figs = [
        {"id": "fig_data", "title": "Data", "kind": "data_chart", "track": "python"},
        {"id": "fig_mech", "title": "Mech", "kind": "mechanism", "track": "python"},
    ]
    enriched = plan_enrich.enrich_figure_specs(raw_figs, full_w=160.0)
    tracks = {f["id"]: f["track"] for f in enriched}
    assert tracks["fig_data"] == "matplotlib"
    assert tracks["fig_mech"] == "mechanism"
    for fid, tr in tracks.items():
        FigureRecord(fig_id=fid, title=fid, pdf_path=f"figures/{fid}.pdf", track=tr)

    # P2-1: zero raw os.replace in html_export.py
    he_src = (REPO_ROOT / "core" / "figures" / "html_export.py").read_text(encoding="utf-8")
    tree = ast.parse(he_src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            assert not (
                node.func.attr == "replace"
                and len(node.args) == 2
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "os"
            )

    # P2-3: figkit does not stamp Subject: nma:width_mm=
    figkit_src = (REPO_ROOT / "core" / "figures" / "figkit.py").read_text(encoding="utf-8")
    assert "nma:width_mm=" not in figkit_src

    # P2-4: _find_artist_dir backfills figure.svg -> picture.svg
    ws = WorkspacePaths(tmp_path / "ws_svg")
    ws.ensure_dirs()
    cand_dir = ws.figures_dir / "candidates" / "fig_a" / "v1"
    cand_dir.mkdir(parents=True)
    (cand_dir / "figure.pdf").write_bytes(b"%PDF-1.4\n")
    (cand_dir / "figure.svg").write_text("<svg/>", encoding="utf-8")
    (cand_dir / "figure.py").write_text("print(1)\n", encoding="utf-8")
    artist_dir = _find_artist_dir(ws, "fig_a", "v1")
    assert artist_dir is not None and (artist_dir / "picture.svg").is_file()


# ---------------------------------------------------------------------------
# P2-2, P2-5, P2-7, P2-8b, P2-9, P2-10a, P2-11
# ---------------------------------------------------------------------------


def test_p2_2_u4_checks_physical3d_and_skipped_with_reason(tmp_path: Path) -> None:
    from lib.gate.checks.u4_checks import _required_plan_fig_ids, _skipped_plan_fig_ids, check_figure_sources

    work = tmp_path / "work"
    (work / "reports").mkdir(parents=True)
    (work / "figures").mkdir(parents=True)
    plan = {
        "figures": [
            {"fig_id": "fig_3d", "kind": "physical3d", "track": "physical3d"},
            {"fig_id": "fig_skip", "kind": "data_chart", "status": "skipped", "reason": "No field data"},
        ],
        "skipped_with_reason": [{"fig_id": "fig_skip2", "reason": "Merged into fig_3d"}],
    }
    (work / "reports" / "FIGURE_PLAN.json").write_text(json.dumps(plan), encoding="utf-8")
    (work / "figures" / "registry.json").write_text(json.dumps({"figures": []}), encoding="utf-8")

    assert {"fig_skip", "fig_skip2"}.issubset(_skipped_plan_fig_ids(work))
    assert "fig_skip" not in _required_plan_fig_ids(plan["figures"], _skipped_plan_fig_ids(work))
    rc = check_figure_sources(work)
    assert rc == 0, rc


def test_p2_5_cancel_track1_breaks_immediately_and_prompt_anchors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.orchestrator.formula_review import _prompt as formula_review_prompt
    from test_pipeline_continuity import CROSS, TRACK, Pipeline

    ws = WorkspacePaths(tmp_path / "ws_cancel")
    ws.ensure_dirs()
    state = Pipeline(ws)
    monkeypatch.setattr("core.orchestrator.lifecycle.publication.prepare", lambda root: None)
    monkeypatch.setattr(
        "core.orchestrator.engine.OrchestratorEngine._package_deliverables_zero_token",
        lambda e, v, c: state.package(v, c),
    )
    state.cancel_track = TRACK
    stop = state.run()[-1]
    assert stop.status == "cancelled" and stop.unit == "U5"
    # Track 2 (CROSS) must NOT launch after Track 1 (TRACK) cancelled!
    assert state.calls[TRACK] == 1
    assert state.calls[CROSS] == 0

    # formula_review prompt carries absolute workspace boundary anchor
    monkeypatch.setattr("core.orchestrator.formula_review.locate_formula_pages", lambda *_a, **_kw: [])
    fr_prompt = formula_review_prompt(ws.work_dir, [], 1)
    assert ws.work_dir.resolve().as_posix() in fr_prompt


def test_p2_7_and_p2_8b_server_json_error_lock_key_and_bom_checkpoint(tmp_path: Path) -> None:
    from core.mcp_bridge.server import MCPBridgeContext, MCPBridgeServer, ToolSpec
    from core.mcp_bridge.tools.figure_studio_tools import _normalize_fig_lock_key, handle_render_html_figure
    from core.runner.task_registry import TaskRegistry

    # P2-7: lock key normalization
    assert _normalize_fig_lock_key({"out_pdf": "figures/a.pdf"}) == _normalize_fig_lock_key(
        {"out_pdf": "work\\figures\\a.pdf"}
    )

    # P2-7: height_mm=0 must return validation error instead of silently turning into 62.0
    ws = WorkspacePaths(tmp_path / "ws_fig")
    ws.ensure_dirs()
    ctx = MCPBridgeContext(unit="U4", workspace_root=ws.root)
    bad_h = handle_render_html_figure(ctx, {"html_path": "figures/x.html", "out_pdf": "figures/x.pdf", "height_mm": 0})
    assert bad_h.get("ok") is False, bad_h

    # P2-7: server dispatch_tool catches non-serializable tool result cleanly
    import asyncio
    from core.mcp_bridge.server import UNIT_TOOL_ALLOWLIST

    stub_tools = [
        ToolSpec(
            name=tname,
            description=tname,
            input_schema={},
            handler=(lambda _c, _a: {"bad": object()}) if tname == "mcp_lookup_fact" else (lambda _c, _a: {"ok": True}),
        )
        for tname in UNIT_TOOL_ALLOWLIST["U4"]
    ]
    srv = MCPBridgeServer(unit="U4", workspace_root=ws.root, tools=stub_tools)
    resp = asyncio.run(srv.dispatch_tool("mcp_lookup_fact", {}))
    assert resp.is_error is True, resp

    # P2-8b: TaskRegistry.read_checkpoint handles UTF-8 BOM
    from types import SimpleNamespace

    bg_dir = ws.tmp_dir / "bg_tasks"
    bg_dir.mkdir(parents=True, exist_ok=True)
    reg = TaskRegistry(bg_dir)
    cp_path = bg_dir / "t_bom.checkpoint.json"
    cp_path.write_bytes(b"\xef\xbb\xbf" + json.dumps({"progress": 0.5, "stage": "running"}).encode("utf-8"))
    reg.poll_task = lambda _tid: SimpleNamespace(checkpoint_path=str(cp_path))  # type: ignore[method-assign]
    cp = reg.read_checkpoint("t_bom")
    assert cp is not None and cp["progress"] == 0.5


def test_p2_9_to_p2_11_mcm_structure_problem_plan_and_template_normalization(tmp_path: Path) -> None:
    from lib.validators.check_comment_style import _language
    from lib.validators.mcm_structure_checks import _eval_subsection_matches, _strip_layout_directives
    from lib.validators.problem_plan_checks import _DISPLAY_MATH_RE, _EQ_REF_RE

    # P2-9: clearpage ignored & Further Discussion matches discussion stem
    assert _strip_layout_directives("\\clearpage\n\\newpage\n\\FloatBarrier\n").strip() == ""
    assert _eval_subsection_matches("further discussion", "discussion") is True

    # P2-10a: empheq, corebox, modelconstraints, \[...\], \cref/\autoref
    assert _DISPLAY_MATH_RE.search("\\begin{empheq}{align} x=1 \\end{empheq}") is not None
    assert _DISPLAY_MATH_RE.search("\\corebox{x = 1}") is not None
    assert _DISPLAY_MATH_RE.search("\\[ x = 1 \\]") is not None
    assert _EQ_REF_RE.search(r"By \cref{eq:1} and \autoref{eq:2}") is not None

    # P2-11: check_comment_style normalizes template IDs like en/mcm-latex & ICM
    work = tmp_path / "work_icm"
    (work / ".workspace").mkdir(parents=True)
    (work / ".workspace" / "project.json").write_text(
        json.dumps({"contest_profile": {"template": "en/mcm-latex"}}),
        encoding="utf-8",
    )
    assert _language(work) == "en"
