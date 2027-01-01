"""Batch 2 Track 4 (lib/, English templates, skills, knowledge) regression tests."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest
from PIL import Image

from lib import paper_profile
from lib.gate.checks import cjk_quotes, u4_checks, u5_checks
from lib.paper_structure import assemble, check as structure_check, code_listings, sync_title
from lib.publication import checks as pub_checks
from lib.publication import preflight
from lib.publication.prepare import contest_profile as prepare_contest_profile
from lib.validators import (
    check_citations,
    check_robustness_handoff,
    placeholders,
    problem_plan_checks,
    prose_lint,
    skeleton_tex,
)
from lib.validators.physical3d import qa_physical3d
from tests import test_skills_budget

REPO = Path(__file__).resolve().parents[1]


def _write(path: Path, text: str, *, encoding: str = "utf-8") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=encoding)


# ---------------------------------------------------------------------------
# 1. qa_physical3d handle safety + 0-page guard + u4_checks UNAVAILABLE status
# ---------------------------------------------------------------------------


def test_qa_physical3d_zero_page_pdf_and_handle_cleanup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Fake 0-page fitz document via context manager to verify no IndexError and proper __exit__.
    closed = {"flag": False}

    class _ZeroPageDoc:
        page_count = 0

        def __len__(self) -> int:
            return 0

        def __enter__(self) -> "_ZeroPageDoc":
            return self

        def __exit__(self, *args: object) -> None:
            closed["flag"] = True

    fake_fitz = SimpleNamespace(open=lambda _p: _ZeroPageDoc())
    monkeypatch.setattr(qa_physical3d, "fitz", fake_fitz)

    rep = qa_physical3d.check_pdf(tmp_path / "empty.pdf", None, None)
    assert rep["ok"] is False
    assert closed["flag"] is True
    assert any("0" in err for err in rep["errors"])


def test_qa_physical3d_pdf_and_png_release_windows_handles(tmp_path: Path) -> None:
    pdf_path = tmp_path / "cube.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=453.5, height=300.0)
        page.insert_text((40, 80), "Axis X", fontsize=11.0)
        doc.save(pdf_path)

    pdf_rep = qa_physical3d.check_pdf(pdf_path, None, 160.0, placed_width_mm=160.0)
    assert pdf_rep["ok"] is True, pdf_rep
    pdf_path.unlink()
    assert not pdf_path.exists()

    png_path = tmp_path / "cube.png"
    img = Image.new("RGB", (400, 400), color=(255, 255, 255))
    for x in range(50, 150):
        for y in range(50, 150):
            img.putpixel((x, y), (30, 60, 120))
    img.save(png_path)
    img.close()

    png_rep = qa_physical3d.check_png(png_path)
    assert png_rep["ok"] is True, png_rep
    png_path.unlink()
    assert not png_path.exists()


def test_u4_check_qa_physical3d_reports_unverified_when_pymupdf_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    work = tmp_path / "work"
    pdf_path = work / "figures/fig_3d.pdf"
    pdf_path.parent.mkdir(parents=True)
    pdf_path.write_bytes(b"%PDF-1.4\n")
    _write(
        work / "figures/registry.json",
        json.dumps({"figures": [{"fig_id": "fig_3d", "track": "physical3d", "pdf_path": "figures/fig_3d.pdf"}]}),
    )

    monkeypatch.setattr(qa_physical3d, "fitz", None)
    rc = u4_checks.check_qa_physical3d(work)
    payload = json.loads(capsys.readouterr().out)
    assert rc == 2
    assert payload["status"] == "UNVERIFIED"
    assert any("[CHECK_UNAVAILABLE]" in msg for msg in payload["issues"])

    # Deterministic missing PDF still fails (rc == 1) even when PyMuPDF is missing.
    pdf_path.unlink()
    rc_missing = u4_checks.check_qa_physical3d(work)
    payload_missing = json.loads(capsys.readouterr().out)
    assert rc_missing == 1
    assert payload_missing["status"] == "FAIL"


# ---------------------------------------------------------------------------
# 2. cjk_quotes multiline \[...\], % comment protection, UTF-8 BOM read
# ---------------------------------------------------------------------------


def test_cjk_quotes_protects_multiline_display_math_comments_and_reads_bom(tmp_path: Path) -> None:
    src = (
        "\\[\n"
        '  f(x) = "中文公式标签" % 数学内注释 "引号"\n'
        "  + g(x)\n"
        "\\]\n"
        '效率提高 50\\% 的"主方法" \\\\% 行尾注释里的"直引号"\n'
        '% 整行注释里的"直引号"不应触发\n'
    )
    out, count = cjk_quotes.normalize_document(src)
    assert count == 2
    assert 'f(x) = "中文公式标签" % 数学内注释 "引号"' in out
    assert '50\\% 的\u201c主方法\u201d \\\\% 行尾注释里的"直引号"' in out
    assert '% 整行注释里的"直引号"不应触发' in out

    # UTF-8 BOM file via CLI main()
    work = tmp_path / "bom_work"
    sec = work / "paper/sections/s1.tex"
    _write(sec, '效率提高 50\\% 的"方法"。\n', encoding="utf-8-sig")
    assert cjk_quotes.main(["--root", str(work), "--dry-run"]) == 1
    assert cjk_quotes.main(["--root", str(work), "--write"]) == 0
    assert "\u201c方法\u201d" in sec.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# 3. skeleton_tex escaped braces, placeholders \\%, check_citations comments+BOM
# ---------------------------------------------------------------------------


def test_skeleton_tex_balanced_skips_escaped_braces(tmp_path: Path) -> None:
    tex_path = tmp_path / "sec.tex"
    _write(tex_path, r"\section{集合 $\{x_1, x_2\}$ 的最优划分}" + "\n")
    heads = skeleton_tex.headings_of(tex_path)
    assert heads == [(1, r"集合 $\{x_1, x_2\}$ 的最优划分")]

    # Escaped \\} (line break followed by closing brace) closes the group properly.
    assert skeleton_tex._balanced(r"alpha\\}trailing", 0) == r"alpha\\"


def test_placeholders_strip_tex_comment_even_odd_backslashes(tmp_path: Path) -> None:
    assert placeholders.strip_tex_comment(r"95\% <keep> % <drop>") == r"95\% <keep> "
    assert placeholders.strip_tex_comment(r"row end \\% <commented placeholder>") == r"row end \\"
    assert placeholders.strip_tex_comment(r"triple \\\% <keep>") == r"triple \\\% <keep>"
    assert placeholders.strip_tex_comment(r"quad \\\\% <drop>") == r"quad \\\\"

    tex = tmp_path / "p.tex"
    _write(tex, "row end \\\\% <IgnoredPlaceholder>\n95\\% <RealPlaceholder>\n", encoding="utf-8-sig")
    hits = placeholders.scan_files([tex], root=tmp_path)
    assert hits == [("p.tex", 2, "<RealPlaceholder>")]


def test_check_citations_strips_comments_and_reads_utf8_bom(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw_bib = (
        "\\begin{thebibliography}{9}\n"
        "% \\bibitem{commented_out} Ghost Author. Fake Paper, 2020.\n"
        "\\bibitem{real_one} Smith A. Efficiency improves by 50\\% in dispatch \\\\% trailing comment\n"
        "  Journal of Modeling, 2024.\n"
        "\\end{thebibliography}\n"
    )
    items = check_citations.parse_bibitems(raw_bib)
    assert [k for k, _ in items] == ["real_one"]
    assert "trailing comment" not in items[0][1]
    assert r"50\%" in items[0][1]

    work = tmp_path / "cit_work"
    _write(
        work / "paper/references.tex",
        "\\begin{thebibliography}{9}\n"
        "% \\bibitem{ghost} Commented entry.\n"
        "\\bibitem{ai_tool_1} DeepSeek, DeepSeek-V4.1, DeepSeek, 2026-10-26.\n"
        "\\end{thebibliography}\n",
        encoding="utf-8-sig",
    )
    assert check_citations.main(["--root", str(work)]) == 0
    report_md = (work / "reports/CITATION_CHECK.md").read_text(encoding="utf-8")
    assert "`ai_tool_1`" in report_md
    assert "`ghost`" not in report_md


# ---------------------------------------------------------------------------
# 4. preflight NEEDS_INPUT exit code + u5_checks ADVISORY & JSONDecodeError
# ---------------------------------------------------------------------------


def test_preflight_main_returns_nonzero_on_needs_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    work = tmp_path / "no_pdf_work"
    work.mkdir()
    rc = preflight.main(["--root", str(work)])
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "NEEDS_INPUT"
    assert rc == 2

    rc_opt = preflight.main(["--root", str(work), "--optional"])
    capsys.readouterr()
    assert rc_opt == 0


def test_u5_checks_preflight_advisory_and_corrupt_structure_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    work = tmp_path / "mcm_work"
    _write(
        work / "reports/TASK_CONTRACT.json",
        json.dumps({"contest_profile": {"template": "mcm", "lang": "en"}}),
    )
    _write(work / "paper/outline.json", json.dumps({"template": "mcm", "requested_documents": []}))
    # Corrupt structure.json -> clean FAIL, no unhandled JSONDecodeError.
    _write(work / "paper/structure.json", "{not valid json")
    rc_bad = u5_checks.check_deliverable_documents(work)
    payload_bad = json.loads(capsys.readouterr().out)
    assert rc_bad == 1
    assert payload_bad["status"] == "FAIL"
    assert any("structure.json" in msg for msg in payload_bad["issues"])

    # mcm_pdf_preflight with warnings and no hard issues -> status == "ADVISORY" (exit 0).
    _write(work / "paper/structure.json", json.dumps({"template": "mcm", "language": "en"}))
    monkeypatch.setattr(
        preflight,
        "run_preflight",
        lambda _root: {
            "status": "ADVISORY",
            "issues": [],
            "warnings": ["[FIG-PLACE-02] 附录放图警告"],
        },
    )
    rc_adv = u5_checks.check_mcm_preflight(work)
    payload_adv = json.loads(capsys.readouterr().out)
    assert rc_adv == 0
    assert payload_adv["status"] == "ADVISORY"
    assert payload_adv["advisories"] == ["[FIG-PLACE-02] 附录放图警告"]


# ---------------------------------------------------------------------------
# 5. prose_lint Chinese abstract failure-rate metric exemption
# ---------------------------------------------------------------------------


def test_prose_lint_abstract_failure_rate_exemption_aligned_with_skeleton_wording(tmp_path: Path) -> None:
    root = tmp_path / "zh_abs"
    _write(root / "paper/structure.json", json.dumps({"template": "cumcm", "language": "zh", "problem_count": 1}))
    _write(
        root / "paper/blocks/abstract.tex",
        r"""\abstractcn{%
本文围绕高可靠任务调度建立联合优化模型，给出基准方案与边界检验结论。

\textbf{针对问题一，}采用多阶段规划求解，任务失败率由 12.5\% 降至 3.2\%，失败次数控制在 2 次以内，设备失效率低于 0.5\%，满足任务约束。

灵敏度检验下失败率降至 \ResultValue{fail_rate}，仿真中未观察到失败，结论在供给上限以内成立。
}{任务调度；联合优化；可靠性；灵敏度}
""",
    )
    rep_ok = prose_lint.lint(root)
    assert not any("WRITE-07" in i for i in rep_ok["issues"]), rep_ok["issues"]

    # Uncertain or self-negating failure phrasing must still fail WRITE-07.
    _write(
        root / "paper/blocks/abstract.tex",
        r"""\abstractcn{%
本文围绕高可靠任务调度建立联合优化模型，给出基准方案与边界检验结论。

\textbf{针对问题一，}采用多阶段规划求解，成本为 120 元，但尚未证明无失败，且求解出现失败。

结论在供给上限以内成立。
}{任务调度；联合优化；可靠性；灵敏度}
""",
    )
    rep_bad = prose_lint.lint(root)
    assert any("WRITE-07" in i for i in rep_bad["issues"]), rep_bad["issues"]


# ---------------------------------------------------------------------------
# 6. normalize_template_id in paper_profile.py and publication/prepare.py
# ---------------------------------------------------------------------------


def test_template_id_alias_normalization_in_profile_and_prepare(tmp_path: Path) -> None:
    work = tmp_path / "alias_work"
    _write(
        work / "paper/structure.json",
        json.dumps({"template": "cumcm", "language": "zh", "problem_count": 3, "marker": "from_paper"}),
    )
    _write(
        work / "runtime/effective_profile.json",
        json.dumps({"template": "zh/cumcm-latex", "language": "zh", "marker": "from_effective"}),
    )
    # Same canonical template -> paper/structure.json stays active.
    assert paper_profile.active_profile(work)["marker"] == "from_paper"

    # Truly different template -> runtime/effective_profile.json takes precedence.
    _write(
        work / "runtime/effective_profile.json",
        json.dumps({"template": "en/mcm-latex", "language": "en", "marker": "from_effective_mcm"}),
    )
    assert paper_profile.active_profile(work)["marker"] == "from_effective_mcm"

    # prepare.contest_profile accepts slash alias in structure.json and TASK_CONTRACT.json.
    _write(
        work / "reports/TASK_CONTRACT.json",
        json.dumps({
            "contest_profile": {
                "template": "zh/cumcm-latex",
                "lang": "zh",
                "ai_statement_mode": "standalone_pdf",
            }
        }),
    )
    prof = prepare_contest_profile(work, {"template": "zh/cumcm-latex", "language": "zh"})
    assert prof["contest_id"] == "cumcm"
    prof2 = prepare_contest_profile(work, {"template": "cumcm", "language": "zh"})
    assert prof2["contest_id"] == "cumcm"

    # Mismatched template or traversal attempt must still raise ValueError.
    with pytest.raises(ValueError, match="TASK_CONTRACT"):
        prepare_contest_profile(work, {"template": "en/mcm-latex", "language": "en"})
    with pytest.raises(ValueError, match="invalid contest template"):
        prepare_contest_profile(work, {"template": "../cumcm", "language": "zh"})


# ---------------------------------------------------------------------------
# 7. publication/checks.py dynamic body font & NEEDS_INPUT on missing page-map
# ---------------------------------------------------------------------------


def _fake_line(text: str, font: str, y0: float, y1: float, x0: float = 72.0, step: float = 8.0) -> dict:
    chars = []
    cur = x0
    for ch in text:
        chars.append({"c": ch, "bbox": (cur, y0, cur + step - 1.0, y1)})
        cur += step
    return {"spans": [{"font": font, "chars": chars}]}


def test_formula_clearance_detects_non_simsun_cjk_and_simsun_and_english_body_fonts() -> None:
    def _make_fake_pdf(body_font: str, body_text: str, gap_pt: float) -> list[object]:
        # Equation line y: 100..120, next body line y: (120 + gap_pt)..(134 + gap_pt)
        eq_line = {
            "spans": [
                {"font": "CMMI10", "chars": [{"c": c, "bbox": (150 + i * 6, 100.0, 155 + i * 6, 120.0)} for i, c in enumerate("x+y=z")]},
                {"font": body_font, "chars": [{"c": c, "bbox": (480 + i * 6, 104.0, 485 + i * 6, 116.0)} for i, c in enumerate("(1)")]},
            ]
        }
        lines = [
            _fake_line(body_text, body_font, 70.0, 84.0),
            eq_line,
            _fake_line(body_text, body_font, 120.0 + gap_pt, 134.0 + gap_pt),
        ]
        page = SimpleNamespace(get_text=lambda mode="text": {"blocks": [{"type": 0, "lines": lines}]})
        return [page]

    # Non-SimSun CJK font (FandolSong-Regular): cramped -> flagged, airy -> passes.
    assert len(pub_checks.formula_clearance_issues(_make_fake_pdf("FandolSong-Regular", "其中变量表示总成本与约束。", 1.0))) == 1
    assert pub_checks.formula_clearance_issues(_make_fake_pdf("FandolSong-Regular", "其中变量表示总成本与约束。", 12.0)) == []

    # Classic SimSun still works identically.
    assert len(pub_checks.formula_clearance_issues(_make_fake_pdf("SimSun", "其中变量表示总成本与约束。", 1.0))) == 1
    assert pub_checks.formula_clearance_issues(_make_fake_pdf("SimSun", "其中变量表示总成本与约束。", 12.0)) == []

    # English body font (TimesNewRomanPSMT): cramped -> flagged, airy -> passes.
    assert len(pub_checks.formula_clearance_issues(_make_fake_pdf("TimesNewRomanPSMT", "where x denotes the total cost", 1.0))) == 1
    assert pub_checks.formula_clearance_issues(_make_fake_pdf("TimesNewRomanPSMT", "where x denotes the total cost", 12.0)) == []


def test_publication_inspect_returns_needs_input_when_page_map_missing(tmp_path: Path) -> None:
    work = tmp_path / "no_map_work"
    (work / "paper").mkdir(parents=True)
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), "Hello")
        doc.save(work / "paper/main.pdf")

    res = pub_checks.inspect(work)
    assert res["status"] == "NEEDS_INPUT"
    assert any("page-map.json" in msg for msg in res["issues"])


# ---------------------------------------------------------------------------
# 8. English template \ResultValue{\detokenize{#1}} across all 3 byte-identical mirrors
# ---------------------------------------------------------------------------


def test_english_result_value_detokenize_and_byte_identical_mirrors(tmp_path: Path) -> None:
    mirrors = [
        REPO / "templates/_en_base/preamble.tex",
        REPO / "templates/mcm/latex/base/preamble.tex",
        REPO / "templates/apmcm/latex/base/preamble.tex",
    ]
    raws = [p.read_bytes() for p in mirrors]
    assert len({hashlib.sha256(b).hexdigest() for b in raws}) == 1
    text = raws[0].decode("utf-8")
    assert r"\providecommand{\ResultValue}[1]{\textbf{\detokenize{#1}}}" in text

    if shutil.which("xelatex"):
        build_dir = tmp_path / "en_rv"
        shutil.copytree(REPO / "templates/mcm/latex", build_dir)
        sample = build_dir / "test_rv.tex"
        sample.write_text(
            "\\documentclass[12pt,a4paper]{article}\n"
            "\\newcommand{\\TeamNumber}{2600001}\n"
            "\\newcommand{\\PageTotal}{1}\n"
            "\\input{base/preamble.tex}\n"
            "\\begin{document}\n"
            "Metric fallback: \\ResultValue{q1_total_cost_usd}.\n"
            "\\end{document}\n",
            encoding="utf-8",
        )
        proc = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "-halt-on-error", sample.name],
            cwd=str(build_dir),
            capture_output=True,
            text=True,
            timeout=90,
        )
        assert proc.returncode == 0, proc.stdout[-1200:]


# ---------------------------------------------------------------------------
# 9. Atomic writes & utf-8-sig in paper_structure and check_robustness_handoff
# ---------------------------------------------------------------------------


def test_paper_structure_bom_reads_and_atomic_writes(tmp_path: Path) -> None:
    work = tmp_path / "ps_work"
    _write(
        work / "reports/INTAKE.json",
        json.dumps({"problem": {"subquestions": ["Q1", "Q2"], "file": "Problem A"}}),
        encoding="utf-8-sig",
    )
    _write(work / "code/problem_1.py", "print('hello')\n")
    out_dir = work / "paper"
    shutil.copytree(REPO / "templates/apmcm/latex", out_dir)

    plan = assemble(work, template="apmcm", out_dir=out_dir)
    assert plan["problem_count"] == 2
    assert not list(out_dir.glob("*.tmp"))

    # Rewrite structure.json with UTF-8 BOM to verify check() and sync_title() handle utf-8-sig.
    st_path = out_dir / "structure.json"
    st_path.write_bytes(b"\xef\xbb\xbf" + st_path.read_bytes())
    assert structure_check(work, out_dir=out_dir)["status"] == "PASS"

    _write(out_dir / "blocks/title.tex", "\\papertitle{Fleet Routing Under Demand Uncertainty}\n", encoding="utf-8-sig")
    updated = sync_title(work, out_dir=out_dir)
    assert updated["title"] == "Fleet Routing Under Demand Uncertainty"
    assert not list(out_dir.glob("*.tmp"))

    listed = code_listings.render_code_listings(work, out_dir)
    assert listed == ["problem_1.py"]
    assert not list(out_dir.glob("*.tmp"))


def test_robustness_handoff_rollback_uses_atomic_write_without_leftover_tmp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    work = tmp_path / "rh_work"
    freeze_path = work / "reports/DATA_FREEZE.json"
    original_freeze = json.dumps({
        "schema_version": 1,
        "owner": "U3:robustness",
        "metrics": {"m1": {"value": "1"}},
        "claims": ["c1"],
        "derived_entries": {},
        "source_hash": {},
    }).encode("utf-8")
    freeze_path.parent.mkdir(parents=True)
    freeze_path.write_bytes(original_freeze)
    _write(work / "reports/CLAIMS.json", json.dumps({"claims": [{"claim_id": "c1", "metric_ids": ["m1"]}]}))
    _write(work / "reports/ROBUSTNESS_REPORT.md", "Robustness verified.\n")
    _write(work / "results/registry.json", json.dumps({"metrics": {"m1": {"value": "1"}}, "snapshot": []}))
    _write(work / "results/validation.json", json.dumps({"snapshot": []}))

    # Force post-publish check() to fail so rollback path executes.
    monkeypatch.setattr(check_robustness_handoff, "check", lambda _root: {"ok": False, "issues": ["forced failure"]})
    with pytest.raises(ValueError, match="forced failure"):
        check_robustness_handoff.write_freeze(work)

    assert freeze_path.read_bytes() == original_freeze
    assert not list(freeze_path.parent.glob("*.tmp"))


# ---------------------------------------------------------------------------
# 10. Skills, knowledge abstract.md + INDEX.json, problem_plan_checks, skills budget
# ---------------------------------------------------------------------------


def test_group10_u3_skill_abstract_knowledge_subsection_offset_and_u5_en_budget() -> None:
    # 10a. skills/u3_solve/SKILL.md clarifies prediction/fitting scope & range_basis within 8192 B LF budget.
    u3_skill_path = REPO / "skills/u3_solve/SKILL.md"
    u3_raw = u3_skill_path.read_bytes().replace(b"\r\n", b"\n")
    assert len(u3_raw) <= 8192
    u3_text = u3_raw.decode("utf-8")
    assert "range_basis" in u3_text
    assert "预测" in u3_text and "Ljung-Box" in u3_text

    # 10b. knowledge/writing/abstract.md has no stray \t or \r control chars and matches INDEX.json.
    abs_raw = (REPO / "knowledge/writing/abstract.md").read_bytes().replace(b"\r\n", b"\n")
    assert b"\t" not in abs_raw and b"\r" not in abs_raw
    abs_text = abs_raw.decode("utf-8")
    assert r"`\textbf{}`" in abs_text
    assert r"`\ref`/`\eqref`" in abs_text
    index = json.loads((REPO / "knowledge/INDEX.json").read_text(encoding="utf-8"))
    w_abs = next(c for c in index["cards"] if c["id"] == "w_abstract")
    assert w_abs["size_bytes"] == len(abs_raw)
    assert 3 * 1024 <= w_abs["size_bytes"] <= 6 * 1024

    # 10c. problem_plan_checks._subsection_blocks off-by-one fixed.
    tex = r"\subsection{问题一的分析}第一句紧跟标题。\subsection{问题二的分析}\subsubsection{子节点}"
    blocks = problem_plan_checks._subsection_blocks(tex)
    assert blocks == [
        ("问题一的分析", "第一句紧跟标题。"),
        ("问题二的分析", r"\subsubsection{子节点}"),
    ]

    # 10d. test_skills_budget covers u5_write_en.
    names = {name for name, _limit in test_skills_budget.UNIT_SKILLS}
    assert "u5_write_en" in names
