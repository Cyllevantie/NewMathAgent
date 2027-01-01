"""Tests for the U5 writing-craft lint (skills/_references/writing_craft.md rules)."""

from __future__ import annotations

import json
from pathlib import Path

from lib.gate.checks import u5_checks
from lib.validators import prose_lint


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _clean_workspace(tmp_path: Path) -> Path:
    root = tmp_path / "work"
    _write(root, "paper/structure.json", json.dumps({
        "template": "cumcm", "language": "zh", "problem_count": 2,
    }))
    _write(root, "paper/blocks/abstract.tex", r"""\abstractcn{%
本文研究两阶段调度问题，在需求与供给约束下建立线性规划模型，依次求解基准调度与需求扰动两个递进问题。

\textbf{针对问题一，}以调度量为决策变量建立线性规划，最优费用为 \textbf{\ResultValue{q1_cost} 元}。需求为 12 件时调度量恰好等于需求量。

\textbf{针对问题二，}在需求增加 1 件的条件下重算最优费用，结果较基准增加 \textbf{10 元}，变化量与需求增量呈线性关系。该关系只在供应上限内成立。

在 ±5\% 扰动下结论方向一致，主要结论在供应上限以内成立；未获得上限外的可行数据，故只报告可行区间内的结果。模型可用于同类单资源调度，并可迁移到带时间窗的派工问题。
}{调度；线性规划；灵敏度}
""")
    _write(root, "paper/sections/1_restatement.tex", r"""\section{问题重述}
\subsection{问题背景}
单资源调度需要在需求与供给之间取得平衡，本问题要求给出最低费用方案。
\subsection{问题提出}
\textbf{问题 1：}给出基准需求下的最低费用与调度量。
\textbf{问题 2：}需求增加 1 件时重算最低费用并说明变化原因。
""")
    _write(root, "paper/sections/2_analysis.tex", r"""\section{问题分析}
\subsection{问题一的分析}
问题一要求给出基准需求下的最低费用，难点在于需求与供给上限同时约束可行域。常规做法直接按平均成本分摊，但单位成本随调度量分档，故改用线性规划。本文以调度量为决策变量，费用最小为目标，约束为需求下界与供给上界。
\subsection{问题二的分析}
问题二要求给出需求增加后的最低费用，难点在于可行域边界可能发生移动。直接沿用基准解会违反需求约束，故需要重新求解并比较两次费用之差。本文在同一模型上改变需求约束右端项，用差分刻画费用变化。
\subsection{本文主要创新点}
\textbf{创新点一：}把需求扰动写成约束右端变化，使费用变化可由两次最优值相减直接得到，共计算两次线性规划，避免重复枚举候选调度量。
""")
    _write(root, "paper/sections/3_assumptions.tex", r"""\section{模型假设}
\noindent 为刻画单资源调度的核心机理并保证模型适定，本文作如下合理简化：
\begin{enumerate}[label=\textbf{假设\chinese{enumi}：}]
  \item 每个调度单元费用相同，不随批次变化。该约定对应题面给出的单价口径，其影响见假设二与灵敏度分析。
  \item 需求为确定性常数且不超过供给上限。该约定使可行域非空，放宽后需引入缺口变量。
  \item 调度量与费用均为连续量。该约定使模型为线性规划，离散化误差在灵敏度分析中检验。
\end{enumerate}
""")
    _write(root, "paper/sections/4_symbols.tex", r"""\section{符号说明}
\begin{longtable}{@{}L{0.19\textwidth}C{0.57\textwidth}R{0.19\textwidth}@{}}
\toprule
符号 & 含义 & 单位 \\
\midrule
$x$ & 调度量 & 件 \\
$c$ & 单位调度费用 & 元 \\
$d$ & 需求量 & 件 \\
\bottomrule
\end{longtable}
""")
    _write(root, "paper/sections/5_problem1.tex", r"""\subsection{问题一：基于线性规划的单资源调度模型}
\subsubsection{目标函数与决策变量约束}
将单位费用与目标函数定义为：
\begin{equation}
\min f = c x
\label{eq:q1:objective}
\end{equation}
其中，$c$ 为单位调度费用（元），$x$ 为调度量（件）。
\subsubsection{最优解复算与答案}
由假设一与假设二，最优调度量等于需求量，基准费用为 \textbf{120 元}。
""")
    _write(root, "paper/sections/5_problem2.tex", r"""\subsection{问题二：需求边界扰动的边际成本模型}
\subsubsection{目标函数与决策变量约束}
需求约束改为 $x \ge d+1$，目标函数与式\eqref{eq:q1:objective}相同，费用增量为 \textbf{10 元}。
\subsubsection{最优解复算与答案}
由式\eqref{eq:q1:objective}与约束，新需求下的最优费用为 130 元，较基准增加 10 元。
""")
    _write(root, "paper/sections/6_check.tex", r"""\section{模型检验与分析}
\subsection{误差分析}
约束残差为 0，目标函数与解析解相差不超过 1e-12 元。
\subsection{灵敏度分析}
单位费用在 ±5\% 扰动下目标值同向变化，变化率在 4.8\% 至 5.2\% 之间。图\ref{fig:sensitivity}表明费用随单位费用线性上升，说明结论在给定区间内保持一致。
\paperfigure[0.8\textwidth]{fig_sensitivity}{单位费用灵敏度}{sensitivity}
""")
    _write(root, "paper/sections/7_evaluation.tex", r"""\section{模型的评价与推广}
\subsection{模型的优点}
\textbf{优点一：}线性规划结构使最优值可在 0.01 秒内得到，残差为 0。
\subsection{模型的缺点}
模型未刻画需求随机波动，需求超过供给上限时无可行解。
\subsection{模型的改进与推广}
加入缺口变量后可处理供给不足；替换成本参数后可迁移到同类的派工问题。
""")
    _write(root, "paper/references.tex", r"""\begin{thebibliography}{99}
\bibitem{ref1} 张三. 单资源调度研究[J]. 运筹学报, 2024.
\bibitem{ref2} 李四. 线性规划灵敏度分析[J]. 应用数学, 2023.
\bibitem{ref3} 王五. 调度模型综述[J]. 管理科学, 2022.
\bibitem{ref4} A. Smith. Dispatch Optimization[J]. Operations Research, 2023.
\bibitem{ref5} DeepSeek, DeepSeek-V4.1-Flash, 深度求索, 2026-10-26.
\end{thebibliography}
""")
    return root


def test_clean_paper_passes_all_hard_rules(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    report = prose_lint.lint(root)
    assert report["issues"] == []


def test_formula_trailing_punctuation_without_explanation_fails(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    _write(root, "paper/sections/5_problem1.tex", r"""\subsection{问题一：基于线性规划的单资源调度模型}
\begin{equation}
\min f = c x.
\label{eq:q1:objective}
\end{equation}
基准费用为 120 元。
""")
    report = prose_lint.lint(root)
    codes = {item.split("]")[0][1:] for item in report["issues"]}
    assert "WRITE-01" in codes
    advisories = {item.split("]")[0][1:] for item in report["advisories"]}
    assert "WRITE-03" in advisories


def test_abstract_structure_formula_and_bold_rules(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    _write(root, "paper/blocks/abstract.tex", r"""\abstractcn{%
本文研究两阶段调度问题，使用公式 $f=cx$ 说明目标函数。

\textbf{针对问题一，}\textbf{\ResultValue{q1_cost}}\textbf{\ResultValue{q2_cost}}\textbf{\ResultValue{q3_cost}}\textbf{\ResultValue{q4_cost}}\textbf{\ResultValue{q5_cost}}\textbf{\ResultValue{q6_cost}}。

\textbf{针对问题二，}费用增加 10 元。
}{调度；线性规划}
""")
    report = prose_lint.lint(root)
    codes = [item.split("]")[0][1:] for item in report["issues"]]
    assert "WRITE-05" in codes
    assert "WRITE-06" in codes
    # 4 paragraphs for n=2 is still within recommended n+2.. relaxed set (n+1..n+2? 4 for n=2 is outside -> advisory)
    # And non-label bold 4 > 3 is advisory now, not FAIL
    adv_codes = [item.split("]")[0][1:] for item in report["advisories"]]
    assert "WRITE-07" in adv_codes


def test_language_and_internal_terms_are_rejected(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    _write(root, "paper/sections/6_check.tex", r"""\section{模型检验与分析}
\subsection{误差分析}
结果工作簿按模板列位置写入 144 个时段，结果表明模型效果良好，众所周知误差很小。
\subsection{灵敏度分析}
灵敏度分析表明结论稳定。
""")
    report = prose_lint.lint(root)
    codes = [item.split("]")[0][1:] for item in report["issues"]]
    assert "WRITE-09" in codes
    assert "WRITE-10" in codes


def test_figures_and_references_emit_advisories(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    _write(root, "paper/sections/6_check.tex", r"""\section{模型检验与分析}
\subsection{误差分析}
约束残差为 0。
\subsection{灵敏度分析}
\paperfigure[0.8\textwidth]{fig_unused}{未引用图}{unused}
""")
    _write(root, "paper/references.tex", r"""\begin{thebibliography}{99}
\bibitem{ref1} 张三. 单资源调度研究[J]. 运筹学报, 2024.
\end{thebibliography}
""")
    report = prose_lint.lint(root)
    codes = {item.split("]")[0][1:] for item in report["advisories"]}
    assert "WRITE-13" in codes
    assert "WRITE-16" in codes


def test_gate_handler_reports_pass_fail_and_advisory(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    import io
    import contextlib

    def run() -> dict:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            u5_checks.check_prose_lint(root)
        return json.loads(buf.getvalue())

    payload = run()
    assert payload["check"] == "prose_lint"
    assert payload["status"] in ("PASS", "ADVISORY")
    _write(root, "paper/sections/6_check.tex", "\\section{模型检验与分析}\n众所周知结果很好。\n")
    payload = run()
    assert payload["status"] == "FAIL" and any("WRITE-09" in i for i in payload["issues"])


def test_template_placeholders_fail_closed(tmp_path: Path) -> None:
    """A paper still containing <...> placeholders must FAIL, not silently pass (MCM A02/E01, CUMCM F06)."""
    root = tmp_path / "work"
    _write(root, "paper/structure.json", json.dumps({"template": "cumcm", "language": "zh", "problem_count": 3}))
    _write(root, "paper/blocks/abstract.tex",
           r"\abstractcn{<摘要正文：总起句。> \textbf{针对问题一，}<结果>}{<关键词1>；<关键词2>}")
    _write(root, "paper/sections/1_restatement.tex", "\\section{问题重述}\n<占位>")
    report = prose_lint.lint(root)
    codes = {item.split("]")[0][1:] for item in report["issues"]}
    assert "WRITE-22" in codes
    assert any("模板占位符未替换" in item for item in report["issues"])


def test_bare_percent_after_number_fails(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    p = root / "paper" / "sections" / "5_problem1.tex"
    text = p.read_text(encoding="utf-8").replace("120 元", "120 元，误差 0.0817% 且结论成立")
    p.write_text(text, encoding="utf-8")
    codes = {item.split("]")[0][1:] for item in prose_lint.lint(root)["issues"]}
    assert "WRITE-22" in codes
    # Escaped percent is fine.
    p.write_text(text.replace("0.0817%", r"0.0817\%"), encoding="utf-8")
    codes2 = {item.split("]")[0][1:] for item in prose_lint.lint(root)["issues"]}
    assert "WRITE-22" not in codes2


def test_bare_pointer_sentence_fails(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    lines = [
        r"\section{模型检验与分析}",
        r"\subsection{灵敏度分析}",
        r"如图\ref{fig:sensitivity}所示。",
        r"\paperfigure[0.8\textwidth]{fig_sensitivity}{图}{sensitivity}",
    ]
    _write(root, "paper/sections/6_check.tex", "\n".join(lines) + "\n")
    report = prose_lint.lint(root)
    codes = {item.split("]")[0][1:] for item in report["issues"]}
    assert "WRITE-12" in codes


def test_formula_explanation_and_lead_in_advisories(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    lines = [
        r"\subsection{问题一：基于线性规划的单资源调度模型}",
        "根据上面的讨论得到",
        r"\begin{equation}",
        r"f = c x",
        r"\label{eq:q1:objective}",
        r"\end{equation}",
        "费用为 120 元。",
    ]
    _write(root, "paper/sections/5_problem1.tex", "\n".join(lines) + "\n")
    report = prose_lint.lint(root)
    codes = {item.split("]")[0][1:] for item in report["advisories"]}
    assert {"WRITE-02", "WRITE-03"} <= codes


def _clean_english_workspace(tmp_path: Path) -> Path:
    root = tmp_path / "work_en"
    _write(root, "paper/structure.json", json.dumps({
        "template": "mcm", "language": "en", "problem_count": 2,
    }))
    _write(root, "paper/blocks/summary.tex", r"""\noindent\textbf{Keywords:} scheduling; linear programming; sensitivity

We formulate a two-stage dispatch problem as a linear program that minimizes total cost under demand and capacity constraints. For Task 1, the baseline model achieves a cost of \ResultValue{q1_cost} with zero residual and satisfies every capacity bound. For Task 2, increasing demand by 10\% raises cost by \ResultValue{q2_delta}, and the same baseline remains feasible. Under a cost perturbation of 5\%, the optimal schedule changes cost by at most 4.2\%, which supports the validity of the recommended plan within the tested range. The model is limited to deterministic demand; the boundary and extension are stated in the evaluation section.
""")
    _write(root, "paper/sections/1_introduction.tex", r"""\BodyStart
\section{Introduction}
\subsection{Problem Background}
Dispatch planners face a concrete tension between demand coverage and limited capacity.
\subsection{Restatement of the Problem}
For Task 1, we determine the minimum-cost schedule under demand constraints.
\subsection{Our Work}
We formulate a linear program and compare it with a baseline on identical constraints.
""")
    _write(root, "paper/sections/2_assumptions.tex", r"""\section{Assumptions and Justifications}
\begin{enumerate}
  \item Demand is constant within each day because the records are hourly aggregates, so daily totals remain consistent with the data.
  \item Unit cost is linear over the tested range because the observed cost data show no breakpoint below the capacity limit.
  \item Capacity is fixed during the horizon because no maintenance record reports a capacity change in the sample.
\end{enumerate}
""")
    _write(root, "paper/sections/4_model.tex", r"""\section{Model Development}
We define the objective as:
\begin{equation}
\min f = c x
\label{eq:q1:objective}
\end{equation}
where $c$ is unit cost in currency units and $x$ is the scheduled quantity.
For Task 1, the solver reaches zero residual and the cost is \ResultValue{q1_cost}.
""")
    _write(root, "paper/sections/5_evaluation.tex", r"""\section{Model Evaluation and Further Discussion}
\subsection{Strengths}
The linear program achieves zero residual and a 12\% cost reduction against the baseline.
\subsection{Limitations}
The model neglects demand variability, which may underestimate cost by 5\% during peak weeks.
\subsection{Further Discussion}
A stochastic extension could add scenario constraints using the observed weekly dispersion.
""")
    return root


def test_english_clean_paper_passes_hard_rules(tmp_path: Path) -> None:
    root = _clean_english_workspace(tmp_path)
    report = prose_lint.lint(root)
    assert report["lang"] == "en"
    assert report["issues"] == []


def test_english_rules_catch_summary_chinglish_and_assumption_gaps(tmp_path: Path) -> None:
    root = _clean_english_workspace(tmp_path)
    _write(root, "paper/blocks/summary.tex", r"""\noindent\textbf{Keywords:} model; method; result

We did sensitivity analysis and the model is very robust. Our formula is $\alpha$. The workbook lists all values. Unfortunately, due to time constraints, we omit details.
""")
    _write(root, "paper/sections/2_assumptions.tex", r"""\section{Assumptions and Justifications}
\begin{enumerate}
  \item Demand is constant.
  \item Cost is linear.
  \item Capacity is fixed.
\end{enumerate}
""")
    _write(root, "paper/sections/4_model.tex", r"""\section{Model Development}
<TODO: write this section>
""")
    report = prose_lint.lint(root)
    issue_codes = {item.split("]")[0][1:] for item in report["issues"]}
    advisory_codes = {item.split("]")[0][1:] for item in report["advisories"]}
    assert {"WRITE-E02", "WRITE-E04", "WRITE-E05", "WRITE-E07"} <= issue_codes
    assert {"WRITE-E01", "WRITE-E06", "WRITE-E08", "WRITE-E10"} <= advisory_codes


def test_abstract_problem_paragraph_requires_number_bold_and_keywords(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    _write(root, "paper/blocks/abstract.tex", r"""\abstractcn{%
本文研究两阶段调度问题，在需求与供给约束下建立线性规划模型，依次求解基准调度与需求扰动两个递进问题。

\textbf{针对问题一，}以调度量为决策变量建立线性规划，求得最优费用。该方案满足需求约束。

\textbf{针对问题二，}在需求增加 1 件的条件下重算最优费用，结果较基准增加 10 元。该关系只在供应上限内成立。

在 ±20\% 扰动下结论方向一致，主要结论在供应上限以内成立；模型可用于同类单资源调度。
}{调度；线性规划}
""")
    report = prose_lint.lint(root)
    issue_codes = {item.split("]")[0][1:] for item in report["issues"]}
    advisory_codes = {item.split("]")[0][1:] for item in report["advisories"]}
    assert "WRITE-06" in issue_codes
    assert "WRITE-07" not in issue_codes  # missing bold number is no longer a hard FAIL
    assert "WRITE-18" in advisory_codes


def test_assumption_count_and_reason_are_advisory(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    # 3 short assumptions are within the 3-6 target (no count advisory)
    report = prose_lint.lint(root)
    codes = [item for item in report["advisories"] if "模型假设" in item]
    assert codes == []
    # A long "理由/依据/若放宽" block triggers the WRITE-15 advisory (short assumptions do not)
    ap = root / "paper" / "sections" / "3_assumptions.tex"
    ap.write_text(ap.read_text(encoding="utf-8").replace(
        r"\end{enumerate}",
        r"\item 额外一条。\par 理由：这一条的理由写得很长，用于检验长段假设会被提示压缩为一句限制。 \end{enumerate}",
    ), encoding="utf-8")
    report2 = prose_lint.lint(root)
    advisory_codes = {item.split("]")[0][1:] for item in report2["advisories"]}
    assert "WRITE-15" in advisory_codes


def test_validation_and_ai_phrase_thresholds_emit_advisories(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    _write(root, "paper/sections/6_check.tex", r"""\section{模型检验与分析}
\subsection{误差分析}
由此可见结果稳定。由此可见模型有效。由此可见方案可行。
\subsection{灵敏度分析}
只做了 +1\% 的单向扰动，没有给出误差指标。
""")
    report = prose_lint.lint(root)
    advisory_codes = {item.split("]")[0][1:] for item in report["advisories"]}
    assert "WRITE-19" in advisory_codes
    assert "WRITE-09" in advisory_codes


def test_unescaped_percent_and_escaped_slash_and_format_caption(tmp_path: Path) -> None:
    root = _clean_workspace(tmp_path)
    # 1) Unescaped inline % truncating abstract prose -> WRITE-22 FAIL
    ab = root / "paper/blocks/abstract.tex"
    ab.write_text(
        ab.read_text(encoding="utf-8").replace(r"±5\% 扰动", "0.8642%；后续整句被注释吞掉。"),
        encoding="utf-8",
    )
    # 2) Escaped slash \/ in table unit header -> WRITE-22 FAIL, plus (表1 格式) caption -> WRITE-12 advisory
    _write(root, "paper/sections/5_problem2.tex", r"""\subsection{问题二：需求边界扰动的边际成本模型}
\subsubsection{目标函数与决策变量约束}
\begin{tableblock}
{\bfseries 表 4\quad 指标汇总（表 1 格式）\par}
\begin{tabular}{cc}\toprule 指标 & 单位面积功率\/(kW/m$^2$) \\ \midrule A & 0.50 \\ \bottomrule\end{tabular}
\end{tableblock}
% 合法的整行注释 100% 不应误报
\begin{lstlisting}[language=Python]
print("ratio=%.2f" % 0.5)
\end{lstlisting}
\subsubsection{最优解复算与答案}
由式\eqref{eq:q1:objective}与约束，新需求下的最优费用为 130 元，较基准增加 10 元。
""")
    report = prose_lint.lint(root)
    w22 = [i for i in report["issues"] if i.startswith("[WRITE-22]")]
    assert len(w22) == 2, w22
    assert any("abstract.tex" in i and "未转义 `%`" in i for i in w22)
    assert any("5_problem2.tex" in i and r"`\/`" in i for i in w22)
    assert any(a.startswith("[WRITE-12]") and "表 N 格式" in a for a in report["advisories"])

