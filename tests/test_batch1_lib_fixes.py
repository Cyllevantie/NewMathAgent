"""Batch 1 Track 4 regression tests covering P0-3/4/5 and E1-E11."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pymupdf
import pytest

from lib import check_coverage
from lib.delivery import core as delivery_core
from lib.delivery import smoke as delivery_smoke
from lib.delivery import support as delivery_support
from lib.gate import report as gate_report
from lib.gate import specs as gate_specs
from lib.gate.checks import u4_checks, u5_checks
from lib.latex_packages import build_latex_package_guidance
from lib.paper_structure import assemble, check as structure_check
from lib.paper_structure.outline import RECIPES, validate_outline_data
from lib.publication import layout_review
from lib.validators import (
    caption_inventory,
    check_comment_style,
    check_skeleton,
    make_ai_tools_pdf,
    mcm_structure_checks,
    measure_layout,
)

REPO = Path(__file__).resolve().parents[1]
MCM_LATEX = REPO / "templates" / "mcm" / "latex"
APMCM_LATEX = REPO / "templates" / "apmcm" / "latex"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _sample_outline(requested_docs: list[dict] | None = None) -> dict:
    docs = requested_docs or []
    return {
        "schema_version": 1,
        "contest": "MCM/ICM",
        "contest_year": 2027,
        "problem": "B",
        "template": "mcm",
        "language": "en",
        "title_candidates": [
            "Dispatch Costs Under Fuel Shocks: A Linear Margin Model",
            "Regional Fleet Margins Under Demand Shifts: A Linear Model",
        ],
        "chosen_title": "Dispatch Costs Under Fuel Shocks: A Linear Margin Model",
        "requested_documents": docs,
        "page_budget": {
            "summary": 1,
            "contents": 1,
            "body_target": 16,
            "sensitivity": 2,
            "evaluation": 1,
            "memo": 1 if docs else 0,
            "references": 1,
            "appendix": 0,
            "total_counted_max": 25,
            "references_policy": "project policy",
        },
        "tasks": [
            {
                "id": "T1",
                "prompt_verb": "design_optimize",
                "recipe": "design_optimization",
                "section_title": "Task 1: Linear Fleet Optimization Model for Dispatch",
                "model_name": "Linear Fleet Optimization Model",
                "data_owner": True,
                "subsections": list(RECIPES["design_optimization"]),
                "result_keys": ["obj_opt"],
                "figures": [],
                "tables": [],
                "equation_budget": 3,
            }
        ],
        "sensitivity": {
            "placement": "separate_section",
            "section_title": "Sensitivity, Robustness, and Error Analysis",
            "perturbations": ["demand +/-10%"],
            "result_keys": [],
        },
        "evaluation": {
            "section_title": "Model Evaluation and Further Discussion",
            "required_subsections": ["Strengths", "Limitations", "Further Discussion"],
        },
        "summary_plan": {
            "opening_tension": "Fuel spikes compress fleet margins across urban corridors.",
            "task_claims": {"T1": ["obj_opt"]},
            "closing_boundary": "Findings hold while regional demand stays within fleet capacity.",
            "keywords": ["Fleet Dispatch", "Linear Optimization", "Fuel Cost"],
        },
    }


# ---------------------------------------------------------------------------
# P0-3 & E2: deliverable .tex lookup + 6_letter.tex placeholder cleanup
# ---------------------------------------------------------------------------


def test_p0_3_and_e2_deliverable_lookup_and_placeholder_cleanup(tmp_path: Path) -> None:
    roles = json.loads((REPO / "templates/mcm/roles.json").read_text(encoding="utf-8"))
    assert roles["roles"]["letter"]["file"] == "sections/6_letter.tex"

    work = tmp_path / "work"
    paper = work / "paper"
    shutil.copytree(MCM_LATEX, paper)
    assert (paper / "sections/6_letter.tex").is_file()

    docs = [{"id": "memo1", "type": "memo", "audience": "City Council", "min_pages": 1, "max_pages": 1}]
    _write(paper / "outline.json", json.dumps(_sample_outline(docs), indent=2))
    _write(work / "reports/INTAKE.json", json.dumps({"problem": {"subquestions": ["Q1"]}}))
    plan = assemble(work, template="mcm", out_dir=paper)

    # Template placeholder 6_letter.tex must be cleaned up once 6_doc_memo1.tex is generated.
    assert (paper / "sections/6_doc_memo1.tex").is_file()
    assert not (paper / "sections/6_letter.tex").exists()
    assert "sections/6_doc_memo1" in plan["inputs"]

    # P0-3: structure_check must locate `sections/6_doc_memo1` even though d["file"] ends with `.tex`.
    res = structure_check(work)
    assert not any("未在 paper-structure.tex 中被" in issue for issue in res["issues"]), res["issues"]


# ---------------------------------------------------------------------------
# P0-4: outline.py mixed(a, b) regex and unpacking
# ---------------------------------------------------------------------------


def test_p0_4_mixed_recipe_with_whitespace_does_not_crash() -> None:
    outline = _sample_outline()
    outline["tasks"][0]["recipe"] = "mixed(prediction, evaluation_policy)"
    outline["tasks"][0]["subsections"] = list(RECIPES["prediction"]) + list(RECIPES["evaluation_policy"])
    issues = validate_outline_data(outline)
    assert issues == [], issues

    # Identical or generic mixed recipe must report a validation error cleanly (not ValueError).
    bad_outline = _sample_outline()
    bad_outline["tasks"][0]["recipe"] = "mixed(prediction, generic)"
    bad_issues = validate_outline_data(bad_outline)
    assert any("mixed" in msg for msg in bad_issues)


# ---------------------------------------------------------------------------
# P0-5: check_coverage.py removes dangling lib.problem_contract import
# ---------------------------------------------------------------------------


def test_p0_5_check_coverage_has_no_dangling_import_and_keeps_primitives() -> None:
    assert not hasattr(check_coverage, "_expected")
    assert not hasattr(check_coverage, "gate")
    src = (REPO / "lib/check_coverage.py").read_text(encoding="utf-8")
    assert "problem_contract" not in src

    with check_coverage.capture() as rows:
        item = check_coverage.row("checker_a", "c1", "PASS", "ok", required=True)
        check_coverage.record(item)
        check_coverage.record_many([check_coverage.row("checker_b", "c2", "FAIL", "bad")])
    assert ("checker_a", "c1") in rows and ("checker_b", "c2") in rows


# ---------------------------------------------------------------------------
# E1: English \threelinetable bare label docs + XeLaTeX tab: deduplication
# ---------------------------------------------------------------------------


def test_e1_threelinetable_docs_and_xelatex_label_dedup(tmp_path: Path) -> None:
    guide = build_latex_package_guidance(["threeparttable"], lang="en")
    assert r"\threelinetable{Caption}{colspec}{Header & Row}{Body & Row}{label}" in guide
    assert r"\threelinetable{Caption}{colspec}{Header & Row}{Body & Row}{tab:label}" not in guide

    ref_doc = (REPO / "skills/_references/english/sentence_layout_gates.md").read_text(encoding="utf-8")
    assert "{caption}{colspec}{header}{body}{label}" in ref_doc

    if not shutil.which("xelatex"):
        pytest.skip("xelatex not installed")

    for tpl_dir in (MCM_LATEX, APMCM_LATEX):
        build_dir = tmp_path / tpl_dir.parent.name
        shutil.copytree(tpl_dir, build_dir)
        sample_tex = build_dir / "test_threelinetable.tex"
        sample_tex.write_text(
            "\\documentclass[12pt,a4paper]{article}\n"
            "\\newcommand{\\TeamNumber}{2600001}\n"
            "\\newcommand{\\PageTotal}{1}\n"
            "\\input{base/preamble.tex}\n"
            "\\input{base/macros.tex}\n"
            "\\begin{document}\n"
            "\\threelinetable{Bare Label}{cc}{A & B}{1 & 2}{bare_one}\n"
            "\\threelinetable{Prefixed Label}{cc}{A & B}{3 & 4}{tab:prefixed_one}\n"
            "\\threelinetable{Colon Label}{cc}{A & B}{5 & 6}{q1:metric}\n"
            "Refs: \\ref{tab:bare_one}, \\ref{tab:prefixed_one}, \\ref{tab:q1:metric}.\n"
            "\\end{document}\n",
            encoding="utf-8",
        )
        for _ in range(2):
            proc = subprocess.run(
                ["xelatex", "-interaction=nonstopmode", "-halt-on-error", sample_tex.name],
                cwd=str(build_dir),
                capture_output=True,
                text=True,
                timeout=90,
            )
            assert proc.returncode == 0, proc.stdout[-1200:]
        aux = (build_dir / "test_threelinetable.aux").read_text(encoding="utf-8", errors="replace")
        assert "{tab:bare_one}" in aux
        assert "{tab:prefixed_one}" in aux
        assert "{tab:tab:prefixed_one}" not in aux
        assert "{tab:q1:metric}" in aux


# ---------------------------------------------------------------------------
# E3: Escaped currency \$ does not trip [MCM-O-05] zero-formula check
# ---------------------------------------------------------------------------


def test_e3_escaped_currency_allowed_while_inline_math_still_blocked(tmp_path: Path) -> None:
    work = tmp_path / "work"
    paper = work / "paper"
    shutil.copytree(MCM_LATEX, paper)
    docs = [{"id": "memo1", "type": "memo", "audience": "City Council", "min_pages": 1, "max_pages": 1}]
    _write(paper / "outline.json", json.dumps(_sample_outline(docs), indent=2))
    _write(work / "reports/INTAKE.json", json.dumps({"problem": {"subquestions": ["Q1"]}}))
    assemble(work, template="mcm", out_dir=paper)

    memo_path = paper / "sections/6_doc_memo1.tex"
    currency_body = (
        "\\clearpage\n\\DocumentStart{memo1}\n"
        "\\section*{Memorandum: Budget Plan for City Council}\n"
        "Estimated annual savings range from \\$1.2M to \\$2.5M across all City Council districts.\n"
        "\\DocumentEnd{memo1}\n"
    )
    memo_path.write_text(currency_body, encoding="utf-8")

    st = json.loads((paper / "structure.json").read_text(encoding="utf-8"))
    assert u5_checks.check_deliverable_documents(work) == 0
    mcm_issues = mcm_structure_checks.mcm_role_heading_problems(work, st, include_outline_gates=True)
    assert not any("MCM-O-05" in msg for msg in mcm_issues), mcm_issues

    # Real inline math $x + y$ must still fail in both validators.
    memo_path.write_text(currency_body.replace("districts.", "districts with $x + y = 1$."), encoding="utf-8")
    assert u5_checks.check_deliverable_documents(work) == 1
    mcm_issues_math = mcm_structure_checks.mcm_role_heading_problems(work, st, include_outline_gates=True)
    assert any("MCM-O-05" in msg for msg in mcm_issues_math), mcm_issues_math


# ---------------------------------------------------------------------------
# E4 + E11: make_ai_tools_pdf, APMCM AI filename fallback, delivery smoke & support
# ---------------------------------------------------------------------------


def test_e4_ai_tools_pdf_unicode_ensuremath_and_wo_filtering(tmp_path: Path) -> None:
    data = {
        "competition": "全国大学生数学建模竞赛（2026 年）",
        "problem": "C 题：我国农作物种植策略与生产优化问题",
        "tools": [
            {
                "name": "DeepSeek",
                "version": "V4.1",
                "developer": "DeepSeek",
                "access": "命令行工具",
                "purpose": "公式排版与代码调试",
            }
        ],
        "records": [
            {
                "title": "约束方程排版",
                "prompt": "请帮我们把如下目标函数改写为标准 LaTeX，并保留自我校核备注。",
                "equation": r"\alpha \ge 0 \quad \text{且}\quad α ≤ 1",
                "ai": "返回了标准化的 LaTeX 方程代码。",
                "member": "队员逐项核对符号与量纲后确认无误。",
                "adoption": "约 80%",
                "check": "与手工推导一致",
            }
        ],
        "code_rows": [{"part": "主求解器", "ai": "队员编写，AI 仅辅助调试"}],
    }
    tex = make_ai_tools_pdf.build_tex(data)
    assert r"\newunicodechar{α}{\ensuremath{\alpha}}" in tex
    assert r"\newunicodechar{≤}{\ensuremath{\leq}}" in tex
    assert r"\newunicodechar{α}{$\alpha$}" not in tex

    # First-person narrative in member/purpose fields must still be rejected.
    bad = json.loads(json.dumps(data, ensure_ascii=False))
    bad["records"][0]["member"] = "我认为结果收敛良好，于是采纳了该公式。"
    with pytest.raises(ValueError, match="禁用表述"):
        make_ai_tools_pdf.build_tex(bad)

    bad_prompt = json.loads(json.dumps(data, ensure_ascii=False))
    bad_prompt["records"][0]["prompt"] = "我用线性规划求解了本题，请润色。"
    with pytest.raises(ValueError, match="禁用表述"):
        make_ai_tools_pdf.build_tex(bad_prompt)

    # Verify XeLaTeX compiles Unicode math characters inside \[...\].
    if shutil.which("xelatex"):
        work = tmp_path / "ai_work"
        _write(work / "reports/AI_TOOL_USAGE.json", json.dumps(data, ensure_ascii=False))
        assert make_ai_tools_pdf.main(["--root", str(work)]) == 0
        assert (work / "paper/ai_tools/AI工具使用详情.pdf").is_file()


def test_e4_e11_delivery_apmcm_fallback_smoke_and_support(tmp_path: Path) -> None:
    # 1) APMCM no-team-number fallback aligns with make_ai_tools_pdf DEFAULT_EN_NAME.
    work_apmcm = tmp_path / "apmcm_work"
    _write(
        work_apmcm / "paper/structure.json",
        json.dumps({"template": "apmcm", "language": "en", "team_number": "", "problem_chosen": "A"}),
    )
    assert delivery_core.ai_pdf_name(work_apmcm) == "AI_Usage_Statement.pdf"
    assert make_ai_tools_pdf._output_name(work_apmcm, "en", None) == "AI_Usage_Statement.pdf"

    # 2) support_sources deduplicates 运行说明.md and builds archive via atomic replace.
    work_sup = tmp_path / "sup_work"
    _write(
        work_sup / "paper/structure.json",
        json.dumps(
            {
                "template": "apmcm",
                "team_number": "2600001",
                "problem_chosen": "A",
                "submission": {"support": "{problem}{team}fj.zip"},
            }
        ),
    )
    _write(work_sup / "运行说明.md", "Run `python solve.py`.\n")
    _write(work_sup / "code/solve.py", "print(1)\n")
    sources, warnings = delivery_support.support_sources(work_sup)
    assert warnings == []
    assert sources.count("运行说明.md") == 1
    res_sup = delivery_support.build_support_archive(work_sup)
    assert res_sup["status"] == "PASS" and res_sup["files"] == 2
    assert (work_sup / res_sup["path"]).is_file()

    # 3) smoke() works on flat 产物/ directory AND when passed 产物/支持材料 directly.
    out_dir = tmp_path / "产物"
    _write(out_dir / "支持材料/运行说明.md", "Run command:\npython run_case.py\n")
    _write(
        out_dir / "支持材料/run_case.py",
        "import json\nfrom pathlib import Path\nPath('out.json').write_text(json.dumps({'ans': 42}), encoding='utf-8')\n",
    )
    manifest = {
        "schema_version": 1,
        "items": [],
        "smoke": {
            "schema_version": 1,
            "manual": {"file": "运行说明.md", "quote": "python run_case.py"},
            "command": ["{python}", "run_case.py"],
            "expected": [{"artifact": "out.json", "pointer": "/ans", "value": 42}],
            "timeout": 15,
        },
    }
    _write(out_dir / "其他/内部报告/SUBMISSION_MANIFEST.json", json.dumps(manifest, ensure_ascii=False))

    rep_flat = delivery_smoke.smoke(out_dir, python=sys.executable)
    assert rep_flat["status"] == "PASS", rep_flat
    rep_support = delivery_smoke.smoke(out_dir / "支持材料", python=sys.executable)
    assert rep_support["status"] == "PASS", rep_support


# ---------------------------------------------------------------------------
# E5: layout_review.py + caption_inventory.py V3 registry.json support
# ---------------------------------------------------------------------------


def test_e5_layout_review_and_caption_inventory_v3_registry(tmp_path: Path) -> None:
    work = tmp_path / "work_e5"
    _write(
        work / "figures/registry.json",
        json.dumps(
            {
                "figures": [
                    {
                        "fig_id": "fig_q1",
                        "pdf_path": "work/figures/fig_q1.pdf",
                        "png_path": "figures/fig_q1.png",
                        "src_path": "figures/gen_fig_q1.py",
                        "caption": "Q1 cost breakdown",
                    },
                    {
                        "fig_id": "fig_app1",
                        "pdf_path": "figures/fig_app1.pdf",
                        "caption": "Appendix diagnostic",
                    },
                ]
            }
        ),
    )
    entries = layout_review._load_figure_registry_entries(work)
    assert "fig_q1" in entries
    arts = entries["fig_q1"]["artifacts"]
    assert "figures/fig_q1.pdf" in arts and "figures/fig_q1.png" in arts and "figures/gen_fig_q1.py" in arts

    _write(
        work / "paper/sections/5_problem1.tex",
        "\\paperfigurehere[0.9\\textwidth]{fig_q1}{图 1 成本分解}{fig_q1}\n",
    )
    # CUMCM 2-arg \appfigure followed by next section should not misparse or crash.
    _write(
        work / "paper/sections/A1_appendix.tex",
        "\\appfigure[0.9\\textwidth]{fig_app1}{附图 A1 诊断图}\n\\subsection*{A.2 代码}\n",
    )
    inv = caption_inventory.build(work)
    assert {item["figure"] for item in inv["tex"]} == {"fig_q1", "fig_app1"}
    assert inv["duplicates"] == []
    assert caption_inventory.main(["--root", str(work)]) == 0

    # Duplicate label causes main() to return exit code 1.
    _write(
        work / "paper/sections/5_problem2.tex",
        "\\paperfigure{fig_q1}{图 1 重复图号}{fig_q1}\n",
    )
    inv_dup = caption_inventory.build(work)
    assert inv_dup["duplicates"]
    assert caption_inventory.main(["--root", str(work)]) == 1


# ---------------------------------------------------------------------------
# E6: check_skeleton multiline \paperfigure, template normalization, assumption docs
# ---------------------------------------------------------------------------


def test_e6_check_skeleton_multiline_figures_template_id_and_docs(tmp_path: Path) -> None:
    tex = (
        "\\paperfigure[0.85\\textwidth]\n"
        "  % comment between args\n"
        "  {fig_roadmap}\n"
        "  {分析流程图}\n"
        "  {fig_roadmap}\n"
    )
    figs = check_skeleton._paperfigures(tex)
    assert len(figs) == 1
    assert figs[0]["file"] == "fig_roadmap"
    assert figs[0]["caption"] == "分析流程图"
    assert figs[0]["label"] == "fig_roadmap"

    # Normalized template id ("en/mcm-latex" -> "mcm") resolves roles.json from repo templates.
    roles = check_skeleton._template_roles(tmp_path, {"template": "en/mcm-latex"})
    assert "roles" in roles and "letter" in roles["roles"]

    # _skeletons fallback uses _templates_base(root) even when tmp_path has no templates/ dir.
    skels = check_skeleton._skeletons(tmp_path)
    assert isinstance(skels, dict) and any("cumcm" in k for k in skels)

    # Stale 3-8 assumption docs aligned to 3-6 ceiling.
    idx_txt = (REPO / "knowledge/INDEX.json").read_text(encoding="utf-8")
    assert "假设 3–8 条" not in idx_txt
    ded_txt = (REPO / "knowledge/pitfalls/review_deductions.md").read_text(encoding="utf-8")
    assert "3–8 条硬限" not in ded_txt


# ---------------------------------------------------------------------------
# E7: Gate specs pdf_fonts exit 3, u4_checks FAIL over pending, report enforced verdict
# ---------------------------------------------------------------------------


def test_e7_gate_specs_u4_fail_precedence_and_report_enforced(tmp_path: Path) -> None:
    spec = gate_specs.spec_by_name("pdf_fonts", "U5")
    assert spec.exit_map.get(3) == "unavailable"

    # u4_checks: mechanical FAIL + pending vision review -> must return FAIL (1), not UNVERIFIED (2).
    work = tmp_path / "u4_work"
    (work / "figures").mkdir(parents=True)
    bad_pdf = work / "figures/fig_tiny.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=453.5, height=220.0)
        page.insert_text((36, 72), "Tiny font", fontsize=4.5)
        doc.save(bad_pdf)
    good_pdf = work / "figures/fig_pending.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=453.5, height=220.0)
        page.insert_text((36, 72), "Normal font", fontsize=11.0)
        doc.save(good_pdf)
    _write(
        work / "figures/registry.json",
        json.dumps(
            {
                "figures": [
                    {
                        "fig_id": "fig_tiny",
                        "pdf_path": "figures/fig_tiny.pdf",
                        "width_mm": 160.0,
                        "vision_status": "passed",
                    },
                    {
                        "fig_id": "fig_pending",
                        "pdf_path": "figures/fig_pending.pdf",
                        "width_mm": 160.0,
                        "vision_status": "unavailable",
                    },
                ]
            }
        ),
    )
    assert u4_checks.check_figure_pdf_quality(work) == 1

    # report.summarize: non-blocking unavailable row must NOT yield contradictory pass=True + halt_repair=True.
    summary = gate_report.summarize(
        [
            {"name": "core_ok", "status": "pass", "blocking": True, "reason": "ok"},
            {"name": "opt_tool", "status": "unavailable", "blocking": False, "reason": "optional tool missing"},
        ]
    )
    assert summary["pass"] is True
    assert summary["halt_repair"] is False
    assert summary["verdict_state"] == "pass"


# ---------------------------------------------------------------------------
# E8: measure_layout closes PDF handle, emits `issues`, and does not close stdout FD 1
# ---------------------------------------------------------------------------


def test_e8_measure_layout_handle_issues_and_stdout(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pdf_path = tmp_path / "single_line.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=595, height=842)
        page.insert_text((100, 100), "Only one title line", fontsize=14)
        doc.save(pdf_path)

    res = measure_layout.measure(pdf_path)
    assert res["status"] == "FAIL"
    assert res["issues"] == [res["reason"]]

    # On Windows, an unclosed PyMuPDF document prevents deletion; verify unlink succeeds.
    json_out = tmp_path / "layout.json"
    argv_backup = sys.argv
    try:
        sys.argv = ["measure_layout.py", str(pdf_path), "--json", str(json_out)]
        rc = measure_layout.main()
    finally:
        sys.argv = argv_backup
    assert rc == 1
    out_text = capsys.readouterr().out
    assert json.loads(out_text)["issues"] == [res["reason"]]
    assert json.loads(json_out.read_text(encoding="utf-8"))["issues"] == [res["reason"]]
    pdf_path.unlink()
    assert not pdf_path.exists()


# ---------------------------------------------------------------------------
# E9: check_comment_style regex precision, shebang/coding cookie, UTF-8 BOM
# ---------------------------------------------------------------------------


def test_e9_check_comment_style_precision_and_bom(tmp_path: Path) -> None:
    work = tmp_path / "work_e9"
    clean = work / "code/clean_solver.py"
    clean.parent.mkdir(parents=True)
    clean.write_bytes(
        (
            "#!/usr/bin/env python3\n"
            "# -*- coding: utf-8 -*-\n"
            "import math\n"
            "# 控制变量 u1, u2 在第一阶段迭代步骤中使用 2023年气象数据（2020-2024）并写入临时缓存\n"
            "u1 = math.sqrt(2.0)\n"
        ).encode("utf-8-sig")
    )
    assert check_comment_style.find_issues(work, strict=True, language="zh") == []

    noisy = work / "code/noisy_solver.py"
    noisy.write_text(
        "import math\n"
        "# U3阶段 TODO: 本次修复 2026-09-05 遗留缺陷\n"
        "x = math.pi\n",
        encoding="utf-8",
    )
    issues = check_comment_style.find_issues(work, strict=True, language="zh")
    assert any(it["file"] == "code/noisy_solver.py" and it["kind"] == "process_comment" for it in issues)

    dated = work / "code/dated_solver.py"
    dated.write_text("import math\n# 2026-09-05 调试记录\nx = 1\n", encoding="utf-8")
    issues_dated = check_comment_style.find_issues(work, strict=True, language="zh")
    assert any(it["file"] == "code/dated_solver.py" and it["kind"] == "narrative" for it in issues_dated)


# ---------------------------------------------------------------------------
# E10: Skill/guide `lib.gate run` subcommand & APMCM continuous page numbering
# ---------------------------------------------------------------------------


def test_e10_gate_run_subcommand_and_apmcm_continuous_paging() -> None:
    skill = (REPO / "skills/u5_write_en/SKILL.md").read_text(encoding="utf-8")
    assert "python -m lib.gate run --root <work> --step U5 --phase write" in skill
    guide = (REPO / "templates/mcm/writing_guide.md").read_text(encoding="utf-8")
    assert "python -m lib.gate run --step U5 --phase write" in guide

    apmcm_main = (REPO / "templates/apmcm/latex/main.tex").read_text(encoding="utf-8")
    assert r"\newcommand{\BodyStart}{\clearpage\pagestyle{mainmatterstyle}}" in apmcm_main
    assert r"\setcounter{page}{1}" not in apmcm_main
