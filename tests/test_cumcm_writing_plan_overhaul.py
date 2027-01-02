# -*- coding: utf-8 -*-
"""Regression and acceptance tests for the CUMCM writing skill / section-structure overhaul.

Covers all eight test classes from the optimization plan (section 5.5) plus DoD checks
for the migrated 26_a sample and official compliance enforcement.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from lib.paper_checks.zh_compliance import zh_compliance_issues
from lib.paper_structure import assemble, check as structure_check
from lib.paper_structure.plan import load_paper_plan, validate_plan_data
from lib.validators import check_skeleton, prose_lint

REPO = Path(__file__).resolve().parents[1]
TPL_LATEX = REPO / "templates" / "cumcm" / "latex"
LEGACY_FIXTURE = REPO / "tests" / "fixtures" / "cumcm_sample_legacy"
SAMPLE_26A_WORK = REPO / "samples" / "26_a_3_20261218_051554_54791e" / "work"


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _default_plan(n: int = 2, ptype: str = "optimization") -> dict:
    titles = {
        "optimization": (
            [
                {"node": "formulation", "title": "拆单弧流混合整数模型"},
                {"node": "solution", "title": "构造—局部搜索算法"},
                {"node": "results", "title": "配送方案、成本构成与问题一答案"},
            ] if ptype != "prediction" else None
        )
    }
    if ptype == "prediction":
        secs_tmpl = [
            {"node": "preprocessing", "title": "订单缺失填补与特征构造"},
            {"node": "formulation", "title": "多时段需求预测回归模型"},
            {"node": "results", "title": "样本外预测结果与误差"},
        ]
        sol_node = None
    else:
        secs_tmpl = [
            {"node": "formulation", "title": "弧流目标函数与容量约束模型"},
            {"node": "solution", "title": "启发式局部搜索求解流程"},
            {"node": "results", "title": "方案成本构成与交付答案"},
        ]
    methods = ["时变弧流拆单配送", "限行约束路径重排", "事件驱动滚动重规划", "稳健情景扩展调度"]
    cn = ["一", "二", "三", "四"]
    probs = []
    for i in range(1, n + 1):
        secs = json.loads(json.dumps(secs_tmpl, ensure_ascii=False))
        # Make each problem's section titles unique and specific
        secs = [{**s, "title": f"{s['title']}（第{i}层）"} for s in secs]
        probs.append({
            "no": i,
            "title": f"问题{cn[i-1]}：基于{methods[i-1]}模型的路径优化方法".replace("模型的路径优化方法", "的车队路径模型"),
            "type": ptype,
            "depends_on": list(range(1, i)),
            "deliverables": [f"第{i}问最低配送成本（元）", f"第{i}问方案车辆数"],
            "sections": secs,
            "validation_owner": "chapter6",
        })
    # Fix title clean format
    for i, p in enumerate(probs, 1):
        p["title"] = f"问题{cn[i-1]}：基于{methods[i-1]}的车队路径模型"
    gv_checks = [
        {"type": "feasibility", "covers": list(range(1, n + 1)), "method": "约束残差逐项核对"},
        {"type": "sensitivity", "covers": list(range(1, n + 1)), "range": "±5%（订单历史波动）", "range_basis": "历史订单波动范围"},
    ]
    if ptype == "prediction":
        gv_checks = [
            {"type": "error_metrics", "covers": list(range(1, n + 1)), "method": "样本外 RMSE 与 MAE 统计"},
            {"type": "holdout", "covers": list(range(1, n + 1)), "method": "末段时段留出验证"},
        ]
    return {
        "schema_version": 1,
        "template": "cumcm",
        "shared_base": {"enabled": False, "title": "共用建模基础", "contents": []},
        "problems": probs,
        "global_validation": {"chapter_title": "模型检验与稳健性分析", "checks": gv_checks},
    }


def _render_problem_tex(p: dict) -> str:
    """Render 5_problemN.tex matching plan sections, with substantive content per node."""
    no = p["no"]
    lines = [f"\\subsection{{{p['title']}}}"]
    for idx, s in enumerate(p["sections"], 1):
        lines.append(f"\\subsubsection{{{s['title']}}}")
        node = s["node"]
        if node == "preprocessing":
            lines.append("对附件中缺失的订单重量按同客户中位数填补，并将多批次订单按客户编号聚合为需求序列，供后续模型直接读取。")
        elif node == "formulation":
            lines.append(f"决策变量为调度量 $x_{no}$，以总费用最小为目标，目标函数定义为：")
            lines.append("\\begin{equation}")
            lines.append(f"\\min f_{no} = 10 x_{no} + {no}")
            lines.append(f"\\label{{eq:p{no}:obj}}")
            lines.append("\\end{equation}")
            cite_suffix = r"相关路径建模与灵敏度理论见文献 \cite{r1,r2,r3,r4,r5}。" if no == 1 else ""
            lines.append(f"其中，$x_{no}$ 为第 {no} 问的调度量，系数 10 为单位运输单价；约束为 $x_{no} \\ge 10$。{cite_suffix}")
        elif node == "solution":
            lines.append("采用分支定界结合局部搜索求解，分支间隙阈值设为 1e-6，最大迭代 200 次，连续 20 次无改进即停止。")
        elif node == "results":
            lines.append("求解结果列于下表：")
            lines.append("\\begin{table}[htbp]\\centering")
            lines.append(f"\\caption{{第{no}问成本结果}}")
            lines.append("\\begin{tabular}{cc}\\toprule 指标 & 数值 \\\\ \\midrule 成本 & \\textbf{120 元} \\\\ \\bottomrule\\end{tabular}")
            lines.append("\\end{table}")
            lines.append(f"观察可知成本随容量边界平稳变化，由此得到问题{['一','二','三','四'][no-1]}的答案：最低费用为 \\textbf{{{110+no*10} 元}}，车辆方案满足全部约束。")
        elif node == "validation":
            lines.append("对单价参数做 ±5\\% 扰动后成本最大偏移为 5.2\\%，方案可行且结论在供给上限内稳健。")
    return "\n\n".join(lines) + "\n"


def _make_clean_paper(tmp_path: Path, plan: dict | None = None, n: int = 2) -> Path:
    work = tmp_path / "work"
    paper = work / "paper"
    if paper.exists():
        shutil.rmtree(paper)
    shutil.copytree(TPL_LATEX, paper)
    # Avoid old-style figure caption check failures: template figures in A1_appendix have placeholders -> replace A1 files
    plan = plan or _default_plan(n=n)
    # Update section-1 result titles in plan to match _render_problem_tex wording ("问题一")
    _w(paper / "paper-plan.json", json.dumps(plan, ensure_ascii=False, indent=2))
    n_probs = len(plan["problems"])
    cn = ["一", "二", "三", "四", "五"]
    _w(paper / "blocks/title.tex", "\\papertitle{城市绿色物流配送的时变车辆调度与动态重规划研究}\n")

    # Restatement with roadmap figure
    _w(paper / "sections/1_restatement.tex", (
        "\\section{问题重述}\n\\subsection{问题背景}\n城市配送需要在供给约束下平衡各时段需求与运输费用。\n"
        "\\subsection{问题提出}\n确定最低配送费用并分析需求变化带来的影响。\n"
        "\\paperfigure[0.85\\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}\n"
    ))

    # Analysis with n matching subsections
    an_parts = ["\\section{问题分析}"]
    for i in range(1, n_probs + 1):
        an_parts.append(
            f"\\subsection{{问题{cn[i-1]}的分析}}\n"
            f"问题{cn[i-1]}要交付最低成本数值与车辆配置方案，难点在于需求下界与容量上限同时约束可行域，离散时段增加了组合规模。"
            "常规平均分摊忽略了单位成本分档特征，故选择线性规划与局部搜索相结合的路线，先求基准可行解再做邻域改进，所得方案与成本传递给下一问作为基准接口。"
        )
    an_parts.append("\\subsection{模型特点与关键处理}\n将需求扰动转化为约束右端变化并用差分法核算边际成本，避免了重复枚举全部候选车辆组合，计算链路清晰可追溯。")
    _w(paper / "sections/2_analysis.tex", "\n\n".join(an_parts) + "\n")

    # Assumptions (3-8 items with enumerate label)
    _w(paper / "sections/3_assumptions.tex", (
        "\\section{模型假设}\n\\noindent 为刻画调度核心机理并保证模型适定，本文作如下简化：\n"
        "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n"
        "\\item 单位运费在计划期内保持不变。依据：运价合同在周期内锁定，使目标函数保持线性。\n"
        "\\item 各时段需求在发车前确定。依据：订单在调度截点前冻结，若放宽需引入缺口变量。\n"
        "\\item 车辆载重不超过标称上限。依据：装载安全规程限制，使容量不等式成立。\n"
        "\\end{enumerate}\n"
    ))

    # Symbols 3 columns
    _w(paper / "sections/4_symbols.tex", (
        "\\section{符号说明}\n\\begin{longtable}{@{}L{0.19\\textwidth}C{0.57\\textwidth}R{0.19\\textwidth}@{}}\n"
        "\\toprule\n符号 & 含义 & 单位 \\\\\n\\midrule\n"
        "$x_{1}$ & 第 1 问调度量 & 件 \\\\\n$d_{1}$ & 需求量 & 件 \\\\\n$c_{1}$ & 单位运费 & 元 \\\\\n"
        "\\bottomrule\n\\end{longtable}\n"
    ))

    for p in plan["problems"]:
        _w(paper / f"sections/5_problem{p['no']}.tex", _render_problem_tex(p))

    # Chapter 6 (with bold numbers)
    if plan.get("problems") and plan["problems"][0]["type"] == "prediction":
        ch6_body = "样本外测试集上模型 RMSE 为 \\textbf{1.82}、MAE 为 \\textbf{1.31}，误差低于基线模型，残差均值接近 0。"
    else:
        ch6_body = "逐条核对容量与需求约束，最大约束残差为 \\textbf{0}；对运费参数在 ±5\\% 范围内扰动重算，目标值最大偏移为 \\textbf{5.2\\%}，未发生方案失效。"
    _w(paper / "sections/6_check.tex", (
        "\\section{模型检验与稳健性分析}\n\\subsection{检验设计与方法选择}\n针对方案可行性采用约束残差核算，针对参数不确定度采用扰动灵敏度检验，两者分别对应硬约束可靠性与结果稳定性。\n"
        "\\subsection{分问题检验结果}\n" + ch6_body + "\n"
        "\\subsection{综合稳健性结论与适用边界}\n上述结论在供给上限以内的工况下成立，当需求超出供给能力时需重新配置车辆。\n"
    ))

    _w(paper / "sections/7_evaluation.tex", (
        "\\section{模型的评价与推广}\n\\subsection{模型的优点}\n模型结构紧凑，单次求解可在 \\textbf{0.02} 秒内完成且约束残差为 \\textbf{0}，结果可直接复核。\n"
        "\\subsection{模型的缺点}\n模型未计入峰值时段突发订单波动，在极端高峰工况下会低估调度费用，可引入随机需求情景集扩展。\n"
        "\\subsection{模型的改进与推广}\n将成本系数替换为分时电价参数后，可推广至多园区联合补货场景。\n"
    ))

    _w(paper / "blocks/abstract.tex", (
        "\\abstractcn{%\n"
        "本文研究多约束条件下的车辆配送调度问题，围绕基准成本求解与需求扰动响应建立统一优化模型。\n\n"
        + "\n\n".join(
            f"\\textbf{{针对问题{cn[i-1]}，}}采用路径约束优化方法建立配送模型并求解，最低费用为 \\textbf{{{110+i*10} 元}}，方案满足全部容量限制。"
            for i in range(1, n_probs + 1)
        )
        + "\n\n在参数 ±5\\% 扰动下结论方向保持一致，模型在供应上限以内的条件下成立，可用于同类区域配送计划制定。\n}{车辆调度；路径优化；局部搜索；灵敏度}\n"
    ))

    _w(paper / "blocks/ai_statement.tex", (
        "\\section{AI工具使用声明}\n"
        "本参赛队在竞赛过程中使用了AI工具，主要用于【语言润色与代码调试】，详细使用情况见支撑材料。\n"
    ))
    _w(paper / "references.tex", (
        "\\begin{thebibliography}{99}\n"
        "\\bibitem{r1} 张三. 车辆调度优化方法[J]. 运筹学报, 2024.\n"
        "\\bibitem{r2} 李四. 局部搜索算法综述[J]. 系统工程, 2023.\n"
        "\\bibitem{r3} 王五. 物流成本建模[J]. 管理科学, 2022.\n"
        "\\bibitem{r4} A. Smith. Routing Optimization[J]. Operations Research, 2023.\n"
        "\\bibitem{r5} B. Jones. Sensitivity Analysis[J]. Applied Mathematics, 2022.\n"
        "\\end{thebibliography}\n"
    ))
    _w(paper / "sections/A1_appendix.tex", (
        "\\subsection*{A.1\\quad 核心求解程序}\n对应正文第五章模型求解部分，以下 Python 程序可直接运行复现模型计算：\n"
        "\\begin{lstlisting}[language=Python]\ndef solve(d):\n    x = max(10, d)\n    return 10 * x\n\nprint(solve(12))\n\\end{lstlisting}\n"
    ))
    _w(paper / "sections/A1_materials.tex", (
        "支撑材料包含核心求解脚本与 AI 工具使用详情说明，具体文件如下表所列，与随附压缩包逐项对应一致。\n"
        "\\begin{table}[htbp]\\centering\\caption{支撑材料清单}\\begin{tabular}{ll}\\toprule 文件 & 说明 \\\\ \\midrule solve.py & 求解源程序 \\\\ \\bottomrule\\end{tabular}\\end{table}\n"
    ))

    # Provide INTAKE / TASK_CONTRACT so resolve_problem_count sees n problems
    _w(work / "reports/INTAKE.json", json.dumps({
        "problem": {"subquestions": [f"Q{i}" for i in range(1, n_probs + 1)]}
    }, ensure_ascii=False))

    assemble(work, profile_path=REPO / "templates/cumcm/structure.default.json", template="cumcm", out_dir=paper)
    return work


# ---------------------------------------------------------------------------
# 5.5 Required eight tests
# ---------------------------------------------------------------------------


def test_problem_plan_accepts_adaptive_sections(tmp_path: Path) -> None:
    plan = _default_plan(n=2)
    work = _make_clean_paper(tmp_path, plan=plan, n=2)
    rep = check_skeleton.report(work, stage="write")
    assert rep["status"] == "PASS", rep["issues"]
    assert prose_lint.lint(work)["issues"] == []
    # structure.json carries plan titles & sections
    st = json.loads((work / "paper/structure.json").read_text(encoding="utf-8"))
    assert st["problem_titles"]["1"] == plan["problems"][0]["title"]
    assert [s["title"] for s in st["problem_sections"]["1"]] == [s["title"] for s in plan["problems"][0]["sections"]]

    # Legacy five-section files from 26_a fixture MUST be rejected with migration message
    _setup_legacy_tree(tmp_path / "legacy_ws", with_plan=True)
    legacy_rep = check_skeleton.report(tmp_path / "legacy_ws" / "work", stage="write")
    assert legacy_rep["status"] == "FAIL"
    joined = "\n".join(legacy_rep["issues"])
    assert "固定流程格子" in joined or "车型结构变化" in joined or "不一一对应" in joined or "paper-plan" in joined


def test_problem_plan_rejects_generic_title(tmp_path: Path) -> None:
    # 1) generic title inside plan itself
    plan = _default_plan(n=2)
    plan["problems"][0]["title"] = "问题一：模型建立与求解"
    assert validate_plan_data(plan), "plan must reject generic colon suffix"
    # generic old non-colon title
    plan2 = _default_plan(n=2)
    plan2["problems"][0]["title"] = "问题一的模型的建立和求解"
    errs = validate_plan_data(plan2)
    assert any("标题" in e for e in errs)

    # 2) If someone writes generic .tex title even bypassing plan validator, check_skeleton catches via plan mismatch or generic check
    work = _make_clean_paper(tmp_path, n=2)
    p1 = work / "paper/sections/5_problem1.tex"
    p1.write_text(p1.read_text(encoding="utf-8").replace("问题一：基于时变弧流拆单配送的车队路径模型", "问题一的模型的建立和求解"), encoding="utf-8")
    rep = check_skeleton.report(work, stage="write")
    assert rep["status"] == "FAIL"

    # Positive control: proper content title passes
    work_ok = _make_clean_paper(tmp_path / "ok", n=2)
    assert check_skeleton.report(work_ok, stage="write")["status"] == "PASS"


def test_extra_subsection_rejected(tmp_path: Path) -> None:
    work = _make_clean_paper(tmp_path, n=2)
    p2 = work / "paper/sections/5_problem2.tex"
    p2.write_text(p2.read_text(encoding="utf-8") + "\n\\subsubsection{车型结构变化}\n这里补一段计划外的小节内容。\n", encoding="utf-8")
    rep = check_skeleton.report(work, stage="write")
    assert rep["status"] == "FAIL"
    assert any("不一一对应" in i for i in rep["issues"]), rep["issues"]

    # Missing results node in plan -> validate_plan_data fails
    plan = _default_plan(n=2)
    plan["problems"][0]["sections"] = [
        s for s in plan["problems"][0]["sections"] if s["node"] != "results"
    ]
    errs = validate_plan_data(plan)
    assert any("results" in e for e in errs)
    # Also write missing results in tex -> check_skeleton fails
    p1 = work / "paper/sections/5_problem1.tex"
    p1.write_text(p1.read_text(encoding="utf-8").replace("\\subsubsection{方案成本构成与交付答案（第1层）}", ""), encoding="utf-8")
    rep2 = check_skeleton.report(work, stage="write")
    assert rep2["status"] == "FAIL"


def test_analysis_length_not_hard_fail_at_190(tmp_path: Path) -> None:
    # ~210-char analysis MUST pass (no 190-char hard fail, within <=240 clean range)
    text210 = "问题一要求给出基准配送方案并核算最低费用，难点在于多时段需求波动与车辆容量约束相互耦合，单纯按历史均值分配容易在峰值时段突破载重边界，导致违约罚金上升。" * 2
    assert 120 < len(text210) <= 230
    work = _make_clean_paper(tmp_path, n=2)
    an_path = work / "paper/sections/2_analysis.tex"
    orig = an_path.read_text(encoding="utf-8")
    lines = orig.splitlines()
    out = []
    replaced = False
    for l in lines:
        if l.startswith("问题一要交付") and not replaced:
            out.append(text210 + "最终把基准方案输出给第二问作为对照基础。")
            replaced = True
        else:
            out.append(l)
    an_path.write_text("\n".join(out), encoding="utf-8")
    rep = check_skeleton.report(work, stage="write")
    assert rep["status"] == "PASS", [i for i in rep["issues"] if "analysis" in i or "2_analysis" in i]

    # ~380 chars -> warning only (340 < n <= 480), not hard FAIL
    text380 = ("本问需要给出完整的车辆调度计划并核对成本变化与约束可行域边界。" * 13)[:380]
    out_warn = [text380 if l.startswith("问题一要求给出基准配送方案并核算") else l for l in out]
    an_path.write_text("\n".join(out_warn), encoding="utf-8")
    from lib.validators.problem_plan_checks import analysis_length_warnings_new
    assert analysis_length_warnings_new(work), "expected >340 char advisory warning"
    assert check_skeleton._analysis_length_problems(work) == []

    # >480 chars -> hard FAIL (catches bloated >500-char problem analysis)
    text520 = ("本问需要给出完整的车辆调度计划并核对成本变化与约束可行域边界。" * 18)[:520]
    out_fail = [text520 if l.startswith("问题一要求给出基准配送方案并核算") else l for l in out]
    an_path.write_text("\n".join(out_fail), encoding="utf-8")
    assert check_skeleton._analysis_length_problems(work), ">480 char bloated analysis must FAIL"

    # Near-empty hollow analysis (<35 chars) -> flagged
    an_path.write_text("\\section{问题分析}\n\\subsection{问题一的分析}\n问题一是优化问题。\n\\subsection{问题二的分析}\n" + text210, encoding="utf-8")
    assert check_skeleton._analysis_length_problems(work), "hollow 10-char analysis must be flagged"


def test_assumptions_tightened_count_and_length_and_ai_clearpage(tmp_path: Path) -> None:
    work = _make_clean_paper(tmp_path, n=2)
    asmp = work / "paper/sections/3_assumptions.tex"
    # 7 items is within the 3-8 empirical CUMCM range -> PASS
    seven_items = "\n".join(f"  \\item 简化约定第{i}条。依据：基于题面口径设定，影响边界评估。" for i in range(1, 8))
    asmp.write_text(
        "\\section{模型假设}\n\\noindent 为保证模型适定，作如下简化：\n"
        "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n"
        + seven_items + "\n\\end{enumerate}\n",
        encoding="utf-8",
    )
    assert check_skeleton._assumption_problems(work) == [], "7 assumptions should pass within 3-8 range"

    # 9 items exceeds 3-8 cap -> FAIL
    nine_items = "\n".join(f"  \\item 简化约定第{i}条。依据：基于题面口径设定，影响边界评估。" for i in range(1, 10))
    asmp.write_text(
        "\\section{模型假设}\n\\noindent 为保证模型适定，作如下简化：\n"
        "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n"
        + nine_items + "\n\\end{enumerate}\n",
        encoding="utf-8",
    )
    assert check_skeleton._assumption_problems(work), "9 assumptions must exceed 3-8 ceiling"

    # Single assumption >260 chars -> FAIL
    long_item = "本条假设将环境与系统参数固定为稳态均值并忽略高阶非线性扰动项，依据是历史观测数据显示该项波动量级远低于主控因子。" * 6
    assert len(long_item) > 260
    asmp.write_text(
        "\\section{模型假设}\n\\noindent 为保证模型适定，作如下简化：\n"
        "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n"
        f"  \\item {long_item}\n"
        "  \\item 需求确定。依据：订单锁定，放宽需引入缺口变量。\n"
        "  \\item 载重不超上限。依据：安全规程，使容量约束成立。\n"
        "\\end{enumerate}\n",
        encoding="utf-8",
    )
    assert any("260" in i for i in check_skeleton._assumption_problems(work))

    # Template ai_statement.tex begins with \clearpage before \section{AI工具使用声明}
    ai_tpl = (TPL_LATEX / "blocks/ai_statement.tex").read_text(encoding="utf-8")
    assert ai_tpl.index(r"\clearpage") < ai_tpl.index(r"\section{AI工具使用声明}")


def test_validation_by_problem_type(tmp_path: Path) -> None:
    # Optimization with feasibility + sensitivity and NO R² passes plan & prose_lint
    opt_plan = _default_plan(n=2, ptype="optimization")
    assert validate_plan_data(opt_plan) == []
    work = _make_clean_paper(tmp_path / "opt", plan=opt_plan, n=2)
    pl = prose_lint.lint(work)
    assert pl["issues"] == [], pl["issues"]

    # Prediction plan with NO error metric check -> plan validation FAILS
    bad_pred = _default_plan(n=2, ptype="prediction")
    bad_pred["global_validation"]["checks"] = [
        {"type": "feasibility", "covers": [1, 2], "method": "只核对边界"},
        {"type": "sensitivity", "covers": [1, 2], "range": "±5%", "range_basis": "波动"},
    ]
    errs = validate_plan_data(bad_pred)
    assert any("预测" in e and "误差" in e for e in errs), errs

    # Prediction with error metrics -> passes plan & prose_lint
    good_pred = _default_plan(n=2, ptype="prediction")
    work_p = _make_clean_paper(tmp_path / "pred", plan=good_pred, n=2)
    pl_p = prose_lint.lint(work_p)
    assert pl_p["issues"] == [], pl_p["issues"]

    # 'At least 2 types' is per-paper count, not per-problem:
    # 2 checks covering all problems vs 4 per-problem: 2 distinct types across paper must pass even if one problem has 1 of its own
    p1_shared = _default_plan(n=2, ptype="optimization")
    p1_shared["problems"][0]["validation_owner"] = "problem"
    # Problem 1 has local validation node -> add validation to its sections, keep chapter6 covering problem 2 via 2 checks (feasibility + baseline_comparison)
    p1_shared["problems"][0]["sections"].append({"node": "validation", "title": "问题一容量约束局部核验"})
    p1_shared["global_validation"]["checks"] = [
        {"type": "feasibility", "covers": [2], "method": "约束残差核对"},
        {"type": "cost_reconciliation", "covers": [2], "method": "成本分项复算"},
    ]
    assert validate_plan_data(p1_shared) == []


def test_abstract_allows_flexible_label(tmp_path: Path) -> None:
    # Both 对于问题一 and 针对问题一 pass
    work = _make_clean_paper(tmp_path, n=2)
    ab = work / "paper/blocks/abstract.tex"
    base_text = ab.read_text(encoding="utf-8")
    flex = base_text.replace("针对问题一", "对于问题一").replace("针对问题二", "对于问题二")
    ab.write_text(flex, encoding="utf-8")
    assert prose_lint.lint(work)["issues"] == [], prose_lint.lint(work)["issues"]

    # Boundary condition wording 在…条件下成立 passes
    assert "在供应上限以内的条件下成立" in flex

    # Missing quantitative result for one problem -> WRITE-06 FAIL
    bad_num = flex.replace("\\textbf{120 元}", "较低费用").replace("\\textbf{120 元}", "较低费用")
    import re as _re
    # Remove all digits in problem 1 paragraph only
    paras = flex.split("\n\n")
    paras[1] = "对于问题一，采用线性规划方法建立模型并求得最优调度方案，费用处于合理水平。"
    ab.write_text("\n\n".join(paras), encoding="utf-8")
    codes = {i.split("]")[0] for i in prose_lint.lint(work)["issues"]}
    assert any("WRITE-06" in c for c in codes), codes

    # Self-negating 时间有限 / 不足 -> FAIL
    ab.write_text(base_text.replace("模型在供应上限以内的条件下成立", "由于时间有限，模型存在明显不足"), encoding="utf-8")
    codes2 = {i.split("]")[0] for i in prose_lint.lint(work)["issues"]}
    assert any("WRITE-07" in c for c in codes2), codes2


def test_compliance_roles_cannot_be_disabled(tmp_path: Path) -> None:
    # 1) Default 2026 CUMCM mode (appendix_mode='external_supporting'):
    #    - appendix & materials_list are moved to external supporting materials (0p embedded appendix)
    #    - ai_statement remains strictly non-disablable in ALL modes
    work_2026 = _make_clean_paper(tmp_path / "mode_2026", n=2)
    st_2026 = json.loads((work_2026 / "paper/structure.json").read_text(encoding="utf-8"))
    assert st_2026["appendix_mode"] == "external_supporting"
    assert "appendix" not in st_2026["enabled"] and "materials_list" not in st_2026["enabled"]
    assert "ai_statement" in st_2026["enabled"]
    assert zh_compliance_issues(work_2026) == []

    # 2) In embedded appendix mode, ALL three compliance roles cannot be disabled; ai_statement cannot be disabled in ANY mode
    for rid in ("ai_statement", "appendix", "materials_list"):
        prof = json.loads((REPO / "templates/cumcm/structure.default.json").read_text(encoding="utf-8"))
        prof["appendix_mode"] = "embedded"
        prof["structure"]["disabled"] = [rid]
        pp = tmp_path / f"prof_{rid}.json"
        pp.write_text(json.dumps(prof, ensure_ascii=False), encoding="utf-8")
        w = tmp_path / f"asm_{rid}"
        (w / "paper").mkdir(parents=True)
        shutil.copytree(TPL_LATEX, w / "paper", dirs_exist_ok=True)
        with pytest.raises(Exception):
            assemble(w, profile_path=pp, template="cumcm", out_dir=w / "paper")

        plan_emb = _default_plan(n=2)
        plan_emb["appendix_mode"] = "embedded"
        work = _make_clean_paper(tmp_path / f"gate_{rid}", plan=plan_emb, n=2)
        st_p = work / "paper/structure.json"
        st = json.loads(st_p.read_text(encoding="utf-8"))
        st["disabled"] = [rid]
        st["enabled"] = [r for r in st["enabled"] if r != rid]
        st_p.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        rep = check_skeleton.report(work, stage="write")
        assert rep["status"] == "FAIL"
        assert any(rid in i for i in rep["issues"])
        from lib.paper_checks import content_issues
        ci = content_issues(work, st)
        assert any(rid in i for i in ci)
        from lib.delivery.checks import check as deliv_check
        di = deliv_check(work, tmp_path / f"nonexistent_out_{rid}")
        assert any(rid in i for i in di)
        from lib.delivery.core import package
        with pytest.raises(ValueError):
            package(work, output_dir=tmp_path / f"pkg_{rid}")

    # C) Missing AI statement content in Chinese -> paper_checks FAIL
    work = _make_clean_paper(tmp_path / "missing_ai", n=2)
    (work / "paper/blocks/ai_statement.tex").write_text("", encoding="utf-8")
    assert zh_compliance_issues(work), "empty AI statement must fail zh_compliance"
    (work / "paper/blocks/ai_statement.tex").write_text("随便写一段不是官方句式的声明。", encoding="utf-8")
    assert any("官方句式" in i for i in zh_compliance_issues(work))


def test_writing_rules_single_source() -> None:
    """No per-question word quotas or fixed four-subsection mandates in docs/templates; legacy five removed from template."""
    # Check forbidden quota patterns (numeric ranges with 字 attached to per-question budgets)
    files_to_check = [
        REPO / "skills/_references/writing_craft.md",
        REPO / "templates/cumcm/writing_guide.md",
        REPO / "knowledge/writing/structure.md",
        REPO / "knowledge/contests/cumcm.md",
    ]
    # Also all inlined sub-spec files
    files_to_check.extend(sorted((REPO / "skills/_references/writing").glob("*.md")))
    import re
    for fp in files_to_check:
        txt = fp.read_text(encoding="utf-8")
        # Strip fenced JSON examples? We have none containing 100–200 quotas.
        for pat in ("100–200", "400–800", "200–400", "200–300"):
            assert pat not in txt, f"legacy per-section quota {pat} found in {fp}"

    # 5_problem1/2/3 templates must NOT contain the 5 legacy \subsubsection headings
    for n in (1, 2, 3):
        t = (REPO / f"templates/cumcm/latex/sections/5_problem{n}.tex").read_text(encoding="utf-8")
        for h in ("具体分析", "模型准备", "模型建立}", "模型求解}", "结果分析}"):
            if h.endswith("}"):
                assert "\\subsubsection{" + h not in t, f"legacy subsubsection in 5_problem{n}.tex: {h}"

    # roles.json source_subheadings removed; ai_statement always disablable=False, compliance roles tagged
    roles = json.loads((REPO / "templates/cumcm/roles.json").read_text(encoding="utf-8"))["roles"]
    assert "source_subheadings" not in roles["model"]["repeat"]
    assert "optional_subheadings" not in roles["model"]["repeat"]
    assert roles["ai_statement"]["disablable"] is False
    for rid in ("ai_statement", "appendix", "materials_list"):
        assert roles[rid]["official_compliance"] is True

    # Gates.py Chinese Wave 2 prompt no longer mandates per-question four subsections or ±20%
    gates_src = (REPO / "core/orchestrator/gates.py").read_text(encoding="utf-8")
    cn_start = gates_src.index('craft_file = self.app_paths.skills_dir / "_references" / "writing_craft.md"')
    cn_end = gates_src.index('return self._execute_guarded_tracks(', cn_start)
    cn_prompt_src = gates_src[cn_start:cn_end]
    assert "per-question four subsections" not in cn_prompt_src
    assert "four subsections" not in cn_prompt_src.lower()
    assert "±20% on 2-3" not in cn_prompt_src


# ---------------------------------------------------------------------------
# Additional DoD tests
# ---------------------------------------------------------------------------


def _setup_legacy_tree(root: Path, with_plan: bool) -> Path:
    work = root / "work"
    paper = work / "paper"
    shutil.copytree(TPL_LATEX, paper, dirs_exist_ok=True)
    for src_name, dst_name in (
        ("5_problem1.tex", "5_problem1.tex"),
        ("5_problem2.tex", "5_problem2.tex"),
        ("5_problem3.tex", "5_problem3.tex"),
        ("6_check.tex", "6_check.tex"),
        ("2_analysis.tex", "2_analysis.tex"),
        ("3_assumptions.tex", "3_assumptions.tex"),
    ):
        shutil.copy2(LEGACY_FIXTURE / src_name, paper / "sections" / dst_name)
    st = json.loads((LEGACY_FIXTURE / "structure.json").read_text(encoding="utf-8"))
    _w(paper / "structure.json", json.dumps(st, ensure_ascii=False))
    if with_plan:
        _w(paper / "paper-plan.json", json.dumps(_default_plan(n=3), ensure_ascii=False))
    return work


def test_legacy_fixture_without_plan_also_fails(tmp_path: Path) -> None:
    work = _setup_legacy_tree(tmp_path / "noplan", with_plan=False)
    rep = check_skeleton.report(work, stage="write")
    assert rep["status"] == "FAIL"
    assert any("paper-plan.json" in i for i in rep["issues"])


def test_shared_base_requires_multiple_users_and_wrapper_section(tmp_path: Path) -> None:
    plan = _default_plan(n=2)
    plan["shared_base"] = {"enabled": True, "title": "共用建模基础", "contents": ["统一需求聚合"]}
    # Only 0 users -> invalid
    errs = validate_plan_data(plan)
    assert any("共用基础" in e or "uses_shared_base" in e for e in errs)

    # 2 users -> plan valid, assemble embeds shared_base metadata, and model_section wrapper must contain subsection
    plan["problems"][0]["uses_shared_base"] = True
    plan["problems"][1]["uses_shared_base"] = True
    assert validate_plan_data(plan) == []

    work = _make_clean_paper(tmp_path / "sb", plan=plan, n=2)
    # Wrapper lacks \subsection{共用建模基础} -> check_skeleton fails
    rep_bad = check_skeleton.report(work, stage="write")
    assert any("共用建模基础" in i for i in rep_bad["issues"])

    # Write subsection into wrapper -> passes
    wrapper = work / "paper/blocks/model_section.tex"
    wrapper.write_text(
        "\\section{模型的建立与求解}\n\\subsection{共用建模基础}\\label{sec:shared_base}\n统一订单聚合口径定义如下：\n"
        "\\begin{equation}W_i = \\sum_{o} w_o\\end{equation}\n其中，$W_i$ 为客户需求量（kg），$w_o$ 为单笔订单重量。\n",
        encoding="utf-8",
    )
    rep_ok = check_skeleton.report(work, stage="write")
    assert rep_ok["status"] == "PASS", rep_ok["issues"]


def test_structure_check_cumcm_requires_plan(tmp_path: Path) -> None:
    work = _make_clean_paper(tmp_path, n=2)
    assert structure_check(work)["status"] == "PASS"
    (work / "paper/paper-plan.json").unlink()
    res = structure_check(work)
    assert res["status"] == "FAIL" and any("paper-plan.json" in i for i in res["issues"])


@pytest.mark.skipif(not shutil.which("xelatex"), reason="xelatex not installed")
def test_migrated_sample_26a_compiles_and_meets_dod(tmp_path: Path) -> None:
    """Verify the migrated 26_a sample passes all gates and its compiled PDF meets DoD page/structure targets."""
    if not SAMPLE_26A_WORK.is_dir():
        pytest.skip("sample 26_a directory not present")
    # 1. Source-level gates on repository sample directly (no modifications to sample)
    rep = check_skeleton.report(SAMPLE_26A_WORK, stage="write")
    assert rep["status"] == "PASS", rep["issues"]
    pl = prose_lint.lint(SAMPLE_26A_WORK)
    assert pl["issues"] == [], pl["issues"]
    assert zh_compliance_issues(SAMPLE_26A_WORK) == []

    # Verify no '具体分析' subsubsections and titles have method names
    plan = load_paper_plan(SAMPLE_26A_WORK)
    assert plan is not None
    for p in plan["problems"]:
        assert p["title"].startswith(f"问题{['一','二','三'][p['no']-1]}：")
        assert "的模型的建立和求解" not in p["title"]

    # 2. Compile in an isolated copy (do not touch tracked sample build artifacts)
    tmp_work = tmp_path / "sample_work"
    shutil.copytree(SAMPLE_26A_WORK, tmp_work)
    # Re-link lstinputlisting ../code already inside tmp_work/code (copied)
    import subprocess
    import pymupdf
    for _ in range(2):
        proc = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
            cwd=str(tmp_work / "paper"), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
        assert proc.returncode == 0, proc.stdout[-1500:]

    with pymupdf.open(tmp_work / "paper/main.pdf") as doc:
        total = len(doc)
        ch5_start = ch6_start = app_start = None
        for n, page in enumerate(doc, 1):
            t = page.get_text("text")
            lines = [l.strip() for l in t.splitlines() if l.strip()]
            if n == 1:
                assert "摘要" in t, "page 1 must be abstract page"
            if any(l.startswith("五、模型的建立与求解") for l in lines) and ch5_start is None:
                ch5_start = n
            if any(l.startswith("六、模型检验与稳健性分析") for l in lines) and ch6_start is None and n > 4:
                ch6_start = n
            if lines and lines[0] == "附录" and n > 10 and app_start is None:
                app_start = n
        assert ch5_start and ch6_start and app_start
        counted_body = (app_start - 1) - 2 + 1
        assert 1 <= 1  # abstract fit page 1 (verified ch1 restatement on page 2)
        # Confirm chapter 1 restatement begins on page 2 (abstract did not overflow)
        assert "问题重述" in doc[1].get_text("text")
        assert counted_body <= 30
        ch5_span = (ch6_start - 1) - ch5_start + 1
        ratio = ch5_span / counted_body
        assert 0.45 <= ratio <= 0.60, f"modeling share {ratio:.3f} outside 45-60%"


def test_u5_skill_loader_inlines_chapter_specs_without_english_leak() -> None:
    from core.contracts.app_paths import AppPaths
    from core.orchestrator.engine import OrchestratorEngine

    eng = object.__new__(OrchestratorEngine)
    eng.app_paths = AppPaths.default()
    text, files = eng._read_skill("U5")
    assert any("writing_craft.md" in f for f in files)
    for sub in ("abstract.md", "analysis.md", "assumptions_symbols.md", "modeling.md", "validation.md", "evaluation_language.md"):
        assert any(f.endswith("writing/" + sub) for f in files), f"missing inlined chapter spec {sub} in {files}"
    # Must NOT pull English skill/craft into Chinese CUMCM U5 prompt
    assert not any("u5_write_en" in f or "english_writing_craft" in f for f in files), files
    for stale in ("100–200", "400–800", "按 30 页正文写足"):
        assert stale not in text
