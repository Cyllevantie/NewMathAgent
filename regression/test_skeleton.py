# -*- coding: utf-8 -*-
"""骨架对账：正文小节的标题必须还是模板给定的那一套。

模板 `sections/*.tex` 的 `\\subsection{}`/`\\subsubsection{}` 是**给定的骨架**，但约束
只写在 LaTeX 注释里，没有任何东西强制它 —— 写手容易把它当"参考"自行重排（问题分析丢了
「本文主要创新点」、模型建立与求解前面插了两节把 5.1 挤走、检验与分析两节改名、
评价与推广多了「结论汇总」、模型假设每条写到 177–322 字）。这些用例把那五处形状各取一个。

纯离线：造一份最小模板 + 一份正文，直接调 `lib/web/check_skeleton.py`。
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "lib" / "web"))
import check_skeleton as cs  # noqa: E402

# 符号表：**三列「符号 / 含义 / 单位」，单位单独成列**（要求的形制，
# 参考件 `基于变物性耦合传热传质与动域模型的.pdf` 即此形制）。下面是合规的那一份。
SPEC3 = "@{}L{0.19\\textwidth}C{0.57\\textwidth}R{0.19\\textwidth}@{}"
INTRO = ("\\section{模型假设}\n"
         "\\noindent 为了适当地对模型进行合理简化，本文给出如下假设：\n")

SYMBOLS_OK = ("\\section{符号说明}\n"
              "\\begin{longtable}{" + SPEC3 + "}\n"
              "\\toprule\n符号 & 含义 & 单位 \\\\\n\\midrule\n"
              "$\\rho$ & 湿基密度 & kg/m$^3$ \\\\\n"
              "$\\xi$ & 径向物理坐标（$\\xi = r/R(t)$） & m \\\\\n"
              "$Bi$ & 传热 Biot 数 & 无量纲 \\\\\n"
              "\\end{longtable}\n")

# 最小骨架：两个节文件，一个带选加小节、一个用于 5_problemN 的展开
SKEL = {
    # 图 1（分析流程图）排在问题重述之后、问题分析之前，整栏 —— 见 `_roadmap_placement_problems`
    "1_restatement.tex": "\\section{问题重述}\n\\subsection{问题背景}\n"
                         "\\subsection{问题提出}\n"
                         "\\paperfigure[0.85\\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}\n",
    "2_analysis.tex": "\\section{问题分析}\n"
                      "\\subsection{问题一的分析}\n\\subsection{本文主要创新点}\n",
    "5_problem1.tex": "\\section{模型的建立与求解}\n"
                      "\\subsection{问题一的模型的建立和求解}\n"
                      "\\subsubsection{具体分析}\n\\subsubsection{模型建立}\n",
    "3_assumptions.tex": "\\section{模型假设}\n"
                         "\\noindent 为了适当地对模型进行合理简化，本文给出如下假设：\n"
                         "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n"
                         "  \\item 甲。放宽影响：一。\n"
                         "  \\item 乙。放宽影响：二。\n"
                         "  \\item 丙。放宽影响：三。\n\\end{enumerate}\n",
    "3_symbols.tex": SYMBOLS_OK,
}


def tbl(num, spec="cccccc", nrows=3):
    """造一个**独立**的 table 浮动体：标题里带表号 `num`，列格式 `spec`，nrows 行数据。"""
    body = "".join(f"      {i} & a & b & c & d & e \\\\\n" for i in range(nrows))
    return (f"\\begin{{table}}[htbp]\n  \\centering\n"
            f"  {{\\bfseries 表 {num}\\quad 标题{num}}}\n"
            f"  \\begin{{tabular}}{{{spec}}}\n    \\toprule\n"
            f"    时间/s & 0 & 1 & 2 & 3 & 4 \\\\\n    \\midrule\n"
            f"{body}    \\bottomrule\n  \\end{{tabular}}\n\\end{{table}}\n")


def analysis(n):
    """造一份 `2_analysis.tex`：n 节「问题N的分析」+ 创新点（子问题数由题面定）。"""
    cn = "一二三四五六七八九十"
    body = "".join(f"\\subsection{{问题{cn[i]}的分析}}\n" for i in range(n))
    return "\\section{问题分析}\n" + body + "\\subsection{本文主要创新点}\n"


def symbols(rows, spec=SPEC3, header="符号 & 含义 & 单位"):
    """造一份符号表：`rows` 是若干行的原文（不带结尾的 `\\\\`）。"""
    body = "".join(f"    {r} \\\\\n" for r in rows)
    return ("\\section{符号说明}\n\\begin{longtable}{" + spec + "}\n"
            "\\toprule\n" + header + " \\\\\n\\midrule\n" + body + "\\end{longtable}\n")


class SkeletonTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        tpl = self.tmp / cs.TEMPLATES_REL / "zh" / "fam" / "sections"
        tpl.mkdir(parents=True)
        (tpl.parent / "main.tex").write_text("\\input{sections/2_analysis}\n", encoding="utf-8")
        for name, text in SKEL.items():
            (tpl / name).write_text(text, encoding="utf-8")
        self.paper = self.tmp / cs.PAPER_SECTIONS_REL
        self.paper.mkdir(parents=True)
        for name, text in SKEL.items():          # 起点：与骨架完全一致
            (self.paper / name).write_text(text, encoding="utf-8")

    def write(self, name, text):
        (self.paper / name).write_text(text, encoding="utf-8")

    def check(self):
        return cs.skeleton_issues(self.tmp)

    # 通过基线


    def test_a_paper_that_matches_the_skeleton_passes(self):
        self.assertEqual(self.check(), [])

    def test_a_contribution_heading_is_accepted_in_the_legacy_skeleton(self):
        """2.5 的三种标题按台账三选一；legacy 对账也不能只认「本文主要创新点」。"""
        self._analysis_with_contributions(130)
        self.assertEqual(self.check(), [])

    def test_body_text_under_a_heading_is_not_a_new_heading(self):
        """往骨架的小节里**填正文**不算改结构 —— 这正是该做的。

        创新点那条要写到下限（3 行 ≈114 字）以上，否则它会因为"太短"被报 —— 那是另一条规则，
        会把这条用例想验的东西（填正文不改结构）淹掉。
        """
        self.write("2_analysis.tex", "\\section{问题分析}\n"
                                     "几句总结性话语。\n"
                                     "\\subsection{问题一的分析}\n"
                                     "这里是一大段分析，含 \\textbf{粗体} 与 $x^2$。\n"
                                     "\\subsection{本文主要创新点}\n"
                                     "\\textbf{创新点一：}做了什么，带来什么实质改进。常规做法是把两个场"
                                     "联立迭代，每一步都要来回扫几遍；本文先判定其中一个场自封闭，"
                                     "于是拆成先后两步走，外层那层迭代整个省掉，单次推进的代价也随之"
                                     "降下来。实测在这一档参数下把某量从一万多降到几百，误差仍在同一个"
                                     "量级内，口径与对照见第五节的表。\n")
        self.assertEqual(self.check(), [])

    # 五处典型形状，各一个


    def test_a_renamed_subsection_is_reported(self):
        """二、问题分析：丢了「本文主要创新点」，换成自有一节。"""
        self.write("2_analysis.tex", "\\section{问题分析}\n"
                                     "\\subsection{问题一的分析}\n"
                                     "\\subsection{求解方案的总体考虑}\n")
        probs = self.check()
        self.assertTrue(any("缺" in p and "本文主要创新点" in p for p in probs), probs)
        self.assertTrue(any("多出" in p and "求解方案的总体考虑" in p for p in probs), probs)

    def test_a_heading_inserted_before_the_required_one_is_reported(self):
        """五、在骨架节前面插「四问共用…」两节，把问题一挤走。"""
        self.write("5_problem1.tex", "\\section{模型的建立与求解}\n"
                                     "\\subsection{四问共用的模型框架}\n"
                                     "\\subsubsection{控制方程}\n"
                                     "\\subsection{问题一的模型的建立和求解}\n"
                                     "\\subsubsection{具体分析}\n\\subsubsection{模型建立}\n")
        probs = self.check()
        self.assertTrue(any("四问共用的模型框架" in p and "多出" in p for p in probs), probs)
        self.assertTrue(any("控制方程" in p and "多出" in p for p in probs), probs)

    def test_reordering_is_reported_as_order_not_as_missing(self):
        self.write("2_analysis.tex", "\\section{问题分析}\n"
                                     "\\subsection{本文主要创新点}\n"
                                     "\\subsection{问题一的分析}\n")
        probs = self.check()
        self.assertTrue(any("顺序" in p for p in probs), probs)
        self.assertFalse(any("缺" in p for p in probs), probs)

    def test_an_extra_file_is_reported(self):
        self.write("9_bonus.tex", "\\section{额外一章}\n")
        self.assertTrue(any("多出文件" in p and "9_bonus" in p for p in self.check()))

    # 放宽的两处（别误报）


    def test_a_fourth_problem_file_is_allowed_even_if_the_skeleton_has_three(self):
        """模板注释：「题目不止三问时按同样的命名往后加 5_problem4…」。不许当多出。"""
        self.write("5_problem4.tex", "\\section{模型的建立与求解}\n"
                                     "\\subsection{问题四的模型的建立和求解}\n"
                                     "\\subsubsection{具体分析}\n\\subsubsection{模型建立}\n")
        # 四问就得有四节分析 —— 分析节跟着子问题数走，不是固定三节
        self.write("2_analysis.tex", analysis(4))
        self.assertEqual(self.check(), [])

    # 问题分析的节数 = 子问题数（模板里的三节只是举例）


    def test_a_fourth_analysis_section_is_not_reported_as_extra(self):
        """写到「问题四的分析」不该被判「多出骨架里没有的标题」。"""
        self.write("5_problem4.tex", "\\section{模型的建立与求解}\n"
                                     "\\subsection{问题四的模型的建立和求解}\n"
                                     "\\subsubsection{具体分析}\n\\subsubsection{模型建立}\n")
        self.write("2_analysis.tex", analysis(4))
        probs = self.check()
        self.assertFalse(any("多出" in p and "问题" in p for p in probs), probs)

    def test_a_missing_question_analysis_is_reported(self):
        """题面四问、正文只写到「问题三的分析」时，问题四整节漏掉必须报出来。

        骨架两边都是三节，逐条比对看不出问题 —— 靠子问题数才抓得住。
        """
        self.write("5_problem4.tex", "\\section{模型的建立与求解}\n"
                                     "\\subsection{问题四的模型的建立和求解}\n"
                                     "\\subsubsection{具体分析}\n\\subsubsection{模型建立}\n")
        probs = self.check()
        self.assertTrue(any("问题四 的分析" in p for p in probs), probs)

    def test_the_analysis_count_may_be_three_when_there_are_three_questions(self):
        self.assertEqual(cs._question_count_problems(self.tmp), [])

    def test_the_analysis_count_may_be_five(self):
        for n in (4, 5):
            self.write(f"5_problem{n}.tex",
                       f"\\section{{模型的建立与求解}}\n"
                       f"\\subsection{{问题{'四五'[n - 4]}的模型的建立和求解}}\n"
                       f"\\subsubsection{{具体分析}}\n\\subsubsection{{模型建立}}\n")
        self.write("2_analysis.tex", analysis(5))
        self.assertEqual(cs._question_count_problems(self.tmp), [])

    def test_the_optional_result_subsection_may_appear_or_not(self):
        """模板写的是「(选加5.x.5 结果分析)」—— 出现或不出现都不该报。"""
        self.write("5_problem1.tex", "\\section{模型的建立与求解}\n"
                                     "\\subsection{问题一的模型的建立和求解}\n"
                                     "\\subsubsection{具体分析}\n\\subsubsection{模型建立}\n"
                                     "\\subsubsection{结果分析}\n")
        self.assertEqual(self.check(), [])

    # 模型假设：条数 3–5（最多 5 条）、每条不长


    def test_an_overlong_assumption_is_reported(self):
        """一条 322 字的假设必须报出来。参考件 `框架模板.pdf` 是 40–70 字。"""
        long_item = "药材视为无限长圆柱，" + "因为题面给定的长度远大于半径，" * 20
        self.write("3_assumptions.tex", INTRO + "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n"
                                        f"  \\item {long_item}\n"
                                        "  \\item 乙。放宽影响：二。\n"
                                        "  \\item 丙。放宽影响：三。\n\\end{enumerate}\n")
        self.assertTrue(any("每条不长" in p for p in self.check()))

    def test_too_many_assumptions_are_reported(self):
        """模型假设 3–6 条：6 条通过，写到第 7 条必须报出上限。"""
        items6 = "".join(f"  \\item 第{i}条。放宽影响：{i}。\n" for i in range(1, 7))
        self.write("3_assumptions.tex", INTRO + "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n" + items6 + "\\end{enumerate}\n")
        self.assertEqual(self.check(), [])
        items7 = "".join(f"  \\item 第{i}条。放宽影响：{i}。\n" for i in range(1, 8))
        self.write("3_assumptions.tex", INTRO + "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n" + items7 + "\\end{enumerate}\n")
        self.assertTrue(any("3–6 条" in p for p in self.check()),
                        f"7 条应当报「3–6 条」，实际 {self.check()}")

    def test_a_missing_intro_sentence_is_reported(self):
        """标题下必须先写顶格引入语再出列表（允许自然引入语，不强制逐字照抄）。"""
        self.write("3_assumptions.tex", "\\section{模型假设}\n\\begin{enumerate}\n"
                                        "  \\item 甲。放宽影响：一。\n\\end{enumerate}\n")
        self.assertTrue(any("引入语" in p for p in self.check()),
                        f"缺引入语应当被报出，实际 {self.check()}")
        natural = ("\\section{模型假设}\n"
                   "\\noindent 为便于模型建立与求解，本文作如下合理假设：\n"
                   "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n"
                   "  \\item 甲。放宽影响：一。\n"
                   "  \\item 乙。放宽影响：二。\n"
                   "  \\item 丙。放宽影响：三。\n\\end{enumerate}\n")
        self.write("3_assumptions.tex", natural)
        self.assertEqual(self.check(), [])

    def test_the_symbols_section_must_not_open_with_a_summary_paragraph(self):
        """符号说明标题下允许 1–2 句约定导语（≤65 字），仍拦截长篇总述段。"""
        self.write("3_symbols.tex", SYMBOLS_OK.replace(
            "\\begin{longtable}",
            "除特别说明外，温度用摄氏度，时间用小时。\n\\begin{longtable}", 1))
        self.assertEqual(self.check(), [])
        self.write("3_symbols.tex", SYMBOLS_OK.replace(
            "\\begin{longtable}",
            "除特别说明外，温度用摄氏度（物性经验式在求值处换算为开尔文），长度用米，"
            "结果文件的时间列用秒；论文表格的时间列按表头注明用秒或小时。各问共用同一套符号"
            "与同一套单位，全文所用符号的含义与单位汇总于表 1，供后文各节统一查阅与对照。\n\\begin{longtable}", 1))
        self.assertTrue(any("开头总述" in p for p in self.check()),
                        f"超长总述段应当被报出，实际 {self.check()}")

    # 符号表：三列、单位单独成列

    #
    # 写成两列 `\textbf{符号} & \textbf{含义（单位）}`、把单位塞进含义的括号里，
    # 与参考件 `基于变物性耦合传热传质与动域模型的.pdf` 的三列形制不符。
    # 下面把「对/两列/塞括号/列头不对/单位留空」各钉一个用例。

    def test_a_three_column_symbol_table_passes(self):
        self.write("3_symbols.tex", SYMBOLS_OK)
        self.assertEqual(self.check(), [])

    def test_a_two_column_symbol_table_is_reported(self):
        """`p{0.17\\textwidth}p{0.73\\textwidth}` 加
        `\\textbf{符号} & \\textbf{含义（单位）}` —— 单位没有自己的列，必须报。"""
        self.write("3_symbols.tex", symbols(
            ["$\\rho$ & 湿基密度（kg/m$^3$）"],
            spec="p{0.17\\textwidth}p{0.73\\textwidth}", header="符号 & 含义（单位）"))
        probs = self.check()
        self.assertTrue(any("2 列" in p for p in probs), probs)

    def test_a_header_that_does_not_match_the_column_spec_is_reported(self):
        self.write("3_symbols.tex", symbols(["$\\rho$ & 湿基密度 & kg/m$^3$"],
                                            header="符号 & 含义"))
        self.assertTrue(any("对不上" in p for p in self.check()))

    def test_a_unit_in_the_meaning_parens_is_reported_even_in_three_columns(self):
        """列数对了，但单位还塞在含义的括号里 —— 同样要报。"""
        self.write("3_symbols.tex", symbols(["$\\rho$ & 湿基密度（kg/m$^3$） & "]))
        self.assertTrue(any("写进了含义列的括号里" in p for p in self.check()))

    def test_a_unit_column_left_empty_is_reported(self):
        self.write("3_symbols.tex", symbols(["$\\rho$ & 湿基密度 & "]))
        self.assertTrue(any("单位列为空" in p for p in self.check()))

    def test_dimensionless_must_be_written_out_not_left_blank(self):
        self.write("3_symbols.tex", symbols(["$Bi$ & 传热 Biot 数 & 无量纲"]))
        self.assertEqual(self.check(), [])

    def test_a_meaning_paren_that_is_not_a_unit_is_not_reported(self):
        """`（$\\xi = r/R(t)$）` 是含义的一部分，不是单位 —— 不许误报。"""
        self.write("3_symbols.tex", symbols(["$\\xi$ & 径向物理坐标（$\\xi = r/R(t)$） & m"]))
        self.assertEqual(self.check(), [])

    def test_a_third_header_that_is_not_the_unit_column_is_reported(self):
        self.write("3_symbols.tex", symbols(["$\\rho$ & 湿基密度 & kg/m$^3$"],
                                            header="符号 & 含义 & 备注"))
        self.assertTrue(any("列头" in p for p in self.check()))

    def test_a_third_header_naming_the_unit_among_others_is_accepted(self):
        """`单位/取值` 仍是**单位自己那一列** —— 只在列数上计较，不在列名上吹毛求疵。"""
        self.write("3_symbols.tex", symbols(["$\\rho$ & 湿基密度 & kg/m$^3$"],
                                            header="符号 & 含义 & 单位/取值"))
        self.assertEqual(self.check(), [])

    def test_a_symbols_problem_is_reported_even_when_the_skeleton_matches(self):
        """骨架对得上时也要报符号表问题 —— 不能因为标题对了就整体放行。"""
        self.write("3_symbols.tex", symbols(["$\\rho$ & 湿基密度（kg/m$^3$） & "]))
        probs = self.check()
        self.assertTrue(any("写进了含义列的括号里" in p for p in probs), probs)
        self.assertFalse(any("对不上" in p for p in probs), probs)   # 骨架是好消息，不该报

    def test_the_reference_papers_rows_pass(self):
        """参考件 `基于变物性…动域模型的.pdf` 的原样几行 —— 检查器不得比参考件更严。"""
        self.write("3_symbols.tex", symbols([
            r"$r,\ \xi$      & 径向物理坐标；材料坐标 $\xi = r/R(t)$ & m；无量纲",
            r"$t,\ t_s$      & 时间；预热段与恒温段的切换时刻 & s；s",
            r"$T,\ T_\infty$ & 药材温度、烘房温度 & $^\circ$C",
            r"$C_0$          & 初始干基含水率，$C_0=2.55$ & kg/kg",
            r"$C_{lo}$       & 环境含湿量的下确界，$C_{lo}=\inf_{t\ge0}C_\infty(t)$ & kg/kg",
            r"$c_p,\ k$      & 比热容、热传导系数 & J/(kg$\cdot$K)、W/(m$\cdot$K)",
            r"$\mu_1,\ \lambda_1$ & Robin 特征方程 $\mu J_1(\mu)=Bi_mJ_0(\mu)$ 的首个正根"
            r" & 无量纲；m$^{-2}$",
            r"$\varepsilon_C$ & 扩散系数求值前的含水率下限保护 & kg/kg",
        ]))
        self.assertEqual(self.check(), [])

    def test_the_plain_p_column_spec_is_counted_correctly(self):
        """列型换成 `p{}` 也要数对（老写法，三列仍算合规）。"""
        self.write("3_symbols.tex", symbols(["$\\rho$ & 湿基密度 & kg/m$^3$"],
                                            spec="p{2.8cm}p{9.2cm}p{2.4cm}"))
        self.assertEqual(self.check(), [])

    # 同构的两张表要并排

    #
    # 判据照参考件 `基于变物性耦合传热传质与动域模型的.pdf` 反推：**列格式与数据行数
    # 完全相同**的两张表（表 2/表 3 温度与水分浓度、表 4/表 5 同）并排放在同一个 table
    # 浮动体里（两个 minipage 各占半栏）；而列格式不同的（表 6/表 7、表 8/表 9）分开排。
    # 生成稿若把 4 对全拆成独立浮动体，白占约一页高度。

    def pairs(self):
        return cs._table_pairing_problems(self.tmp)

    def test_two_identical_tables_each_in_its_own_float_are_reported(self):
        self.write("7_tables.tex", tbl("1") + "\n正文一句。\n\n" + tbl("2"))
        probs = self.pairs()
        self.assertEqual(len(probs), 1, probs)
        self.assertIn("表1", probs[0])
        self.assertIn("表2", probs[0])
        self.assertIn("并排", probs[0])

    def test_tables_with_different_column_specs_are_not_paired_reported(self):
        """参考件的「主要结果表 + 水分浓度表」就是这一情形 —— 不许报。"""
        self.write("7_tables.tex",
                   tbl("6", spec="@{}L{0.38\\textwidth}L{0.58\\textwidth}@{}") + tbl("7"))
        self.assertEqual(self.pairs(), [])

    def test_tables_with_different_row_counts_are_not_reported(self):
        self.write("7_tables.tex", tbl("1", nrows=3) + tbl("2", nrows=5))
        self.assertEqual(self.pairs(), [])

    def test_tables_split_by_a_heading_are_not_reported(self):
        """中间隔了小标题 —— 不是同一处，并排反而错。"""
        self.write("7_tables.tex",
                   tbl("1") + "\n\\subsection{另一件事}\n\n" + tbl("2"))
        self.assertEqual(self.pairs(), [])

    def test_tables_already_side_by_side_are_not_reported(self):
        """已经并排过的浮动体含两张 tabular —— 自动跳过。"""
        half = ("  \\begin{minipage}[t]{0.49\\textwidth}\n"
                "    \\begin{tabular}{cccccc}\n      \\toprule\n"
                "      时间/s & 0 & 1 & 2 & 3 & 4 \\\\\n      \\midrule\n"
                "      1 & a & b & c & d & e \\\\\n      \\bottomrule\n"
                "    \\end{tabular}\n  \\end{minipage}\\hfill\n")
        self.write("7_tables.tex",
                   "\\begin{table}[htbp]\n  \\centering\n" + half + half + "\\end{table}\n")
        self.assertEqual(self.pairs(), [])

    def test_a_single_table_is_not_reported(self):
        self.write("7_tables.tex", tbl("1"))
        self.assertEqual(self.pairs(), [])

    def test_two_three_line_tables_are_reported(self):
        """稿子实际是这么建的：`\\threelinetable` 产出 center+tabular、没有浮动体。

        只扫 `\\begin{table}` 会整片漏掉（正文里可能一个 table 浮动体都没有，
        表全靠这个宏），所以要按「表单元」而不是「浮动体」来找。
        """
        def tl(num):
            return (f"\\threelinetable{{表 {num}\\quad 标题{num}}}{{@{{}}c*{{5}}{{c}}@{{}}}}\n"
                    f"{{ 时间/s & 0 & 1 & 2 & 3 & 4 }}\n"
                    f"{{ 100 & a & b & c & d & e \\\\\n  300 & f & g & h & i & j }}\n\n")
        self.write("5_problem1.tex", tl("1") + tl("2"))
        probs = self.pairs()
        self.assertEqual(len(probs), 1, probs)
        self.assertIn("表1", probs[0])
        self.assertIn("表2", probs[0])

    def test_a_three_line_table_and_a_float_are_compared_too(self):
        """混用两种建表方式也要能比到一起（`@{}c*{5}{c}@{}` 与 `cccccc` 是同一件事）。

        行数与 `tbl()` 对齐（1 行表头 + 3 行数据），否则比的是「行数不同」而不是列格式。
        """
        tl = ("\\threelinetable{表 1\\quad 标题1}{@{}cccccc@{}}\n"
              "{ 时间/s & 0 & 1 & 2 & 3 & 4 }\n"
              "{ 100 & a & b & c & d & e \\\\\n  200 & f & g & h & i & j \\\\\n"
              "  300 & k & l & m & n & o }\n\n")
        self.write("5_problem1.tex", tl + tbl("2"))
        self.assertTrue(any("表1" in p and "表2" in p for p in self.pairs()))

    # 图 1（分析流程图）的位置与栏宽

    #
    # 图 1 该放在问题重述之后、问题分析之前，而且**只该有那一个**。两种放错要报：
    # ① 整张漏掉；② 塞进 2_analysis.tex 并缩到 0.7\textwidth（954×1297 的竖版大图
    # 缩七成，节点字糊掉）。

    def roadmap(self):
        return cs._roadmap_placement_problems(self.tmp)

    def test_the_roadmap_in_the_right_place_at_full_width_passes(self):
        self.assertEqual(self.roadmap(), [])

    def test_a_missing_roadmap_is_reported(self):
        self.write("1_restatement.tex", "\\section{问题重述}\n\\subsection{问题背景}\n")
        probs = self.roadmap()
        self.assertTrue(any("图 1 缺失" in p for p in probs), probs)

    def test_a_roadmap_shrunk_below_the_width_floor_is_reported(self):
        """缩到 `0.7\\textwidth` 必须报出来。

        下限 0.85 是**照参考件定的**，不是"整栏" —— 参考件 `1_restatement.tex:40`
        写的就是 `[0.85\\textwidth]`。检查器不许比参考件更严。
        """
        self.write("1_restatement.tex",
                   "\\section{问题重述}\n\\subsection{问题背景}\n"
                   "\\paperfigure[0.7\\textwidth]{fig_roadmap}{流程图}{fig_roadmap}\n")
        self.assertTrue(any("0.70" in p or "缩不得" in p for p in self.roadmap()),
                        self.roadmap())

    def test_the_reference_width_0_85_is_accepted(self):
        """参考件用的就是 0.85 —— 它必须通过。"""
        self.write("1_restatement.tex",
                   "\\section{问题重述}\n\\subsection{问题背景}\n"
                   "\\paperfigure[0.85\\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}\n")
        self.assertEqual(self.roadmap(), [])

    def test_a_roadmap_in_the_analysis_section_is_allowed_and_problem_section_is_reported(self):
        """图 1 允许放在 1_restatement.tex 或 2_analysis.tex；放到 5_problem1.tex 则报错。"""
        self.write("1_restatement.tex", "\\section{问题重述}\n\\subsection{问题背景}\n")
        self.write("2_analysis.tex",
                   "\\section{问题分析}\n\\subsection{问题一的分析}\n"
                   "\\subsection{本文主要创新点}\n"
                   "\\paperfigure[\\textwidth]{fig_roadmap}{流程图}{fig_roadmap}\n")
        self.assertEqual(self.roadmap(), [])
        self.write("2_analysis.tex",
                   "\\section{问题分析}\n\\subsection{问题一的分析}\n"
                   "\\subsection{本文主要创新点}\n")
        self.write("5_problem1.tex",
                   "\\section{模型的建立与求解}\n\\subsection{问题一的模型的建立和求解}\n"
                   "\\paperfigure[\\textwidth]{fig_roadmap}{流程图}{fig_roadmap}\n")
        probs = self.roadmap()
        self.assertTrue(any("1_restatement.tex" in p and "2_analysis.tex" in p for p in probs), probs)

    def test_a_duplicated_roadmap_is_reported(self):
        self.write("1_restatement.tex",
                   "\\section{问题重述}\n\\subsection{问题背景}\n"
                   "\\paperfigure[\\textwidth]{fig_roadmap}{流程图}{fig_roadmap}\n"
                   "\\paperfigure[\\textwidth]{fig_roadmap}{又一张}{fig_roadmap2}\n")
        self.assertTrue(any("只该出现一次" in p for p in self.roadmap()))

    # 两张同宽非整栏的图该并排


    def test_two_figures_of_equal_partial_width_are_reported(self):
        """两张同宽、非整栏、相邻 → 该并成一个 `\\paperfigurepair`。"""
        self.write("7_figs.tex",
                   "\\paperfigure[0.7\\textwidth]{q1_a}{左}{qa}\n"
                   "\\paperfigure[0.7\\textwidth]{q1_b}{右}{qb}\n")
        probs = cs._figure_pairing_problems(self.tmp)
        self.assertEqual(len(probs), 1, probs)
        self.assertIn("paperfigurepair", probs[0])

    def test_the_caption_rule_truth_table(self):
        """图题判据的**误报/漏报对照表** —— 一遍说清这条规则认什么、不认什么。

        判据是"数字**带单位**才算读数"：只按"数字出现 ≥2 次就报"来判，会把
        「问题 3 与问题 4 的烘干时长对比」这种**两个编号**的合规图题误报，
        而那正是 `q4_effects` 的正确写法。这张表把它钉住。
        冒号那条同理：写手把分号换成冒号接小句就能把被点名的小作文图题原样写回来，
        所以两样都要判。
        """
        cases = [
            (True, "分析流程图"),
            (True, "问题 1 的温度场与水分浓度场"),
            (True, "问题 3 与问题 4 的烘干时长对比"),        # ← 两个编号，不是读数
            (True, r"基于文献 \cite{wang2024} 的两模型对比"),  # ← 引用键里的年份
            (False, r"分析流程图；图中结果框标注的结果时长为 $N=320$、$\Delta t=60$ s "
                    r"对照档，与正文主档的 57.1661 h 与 50.8238 h 不同档"),
            (False, r"问题 1 的温度场与水分浓度场：1800 s 时表面 36.79 $^\circ$C、"
                    r"中心 33.58 $^\circ$C"),
            (False, r"收敛曲线：这条曲线说明网格加密之后时长趋于稳定不再变化"),   # 冒号接小句
        ]
        for should_pass, cap in cases:
            self.write("7_figs.tex", "\\paperfigure{a}{" + cap + "}{qa}\n")
            probs = cs._caption_problems(self.tmp)
            if should_pass:
                self.assertEqual(probs, [], f"这条是合规图题，不该报：{cap}")
            else:
                self.assertTrue(probs, f"这条必须报（用户 2026-09-28 明确不要）：{cap}")

    def test_the_symbols_head_judge_ignores_layout_code(self):
        """标题下的「开头总述」判据只该数**散文**，不该把排版代码当散文。

        若按"非注释行**总字数** > 40"来判 ⇒ **按模板写的任何一份都判不过**：那一段里必须放
        `\\setlength{\\LTleft}{\\fill}`、居中表题行、`\\nopagebreak`、`\\vspace`（表题放进表内
        会被压成 5.5pt）⇒ 每轮 ⑨ 都会在这里卡住，还诱导人去删那些补丁（会把符号表压坏）。
        两边都要钉住：模板自己**通过**，而真加一段总述**必须报**。
        """
        tpl = PROJECT / "skills/9Paper-writing/templates/zh/cumcm-latex/sections/4_symbols.tex"
        self.write("4_symbols.tex", tpl.read_text(encoding="utf-8"))
        self.assertEqual([p for p in cs._symbols_problems(self.tmp) if "开头总述" in p], [],
                         "模板自己被判成有开头总述 —— 排版代码又被当成散文了")
        # 对照组：真写一段超过 65 字的长总述
        body = tpl.read_text(encoding="utf-8").replace(
            "\\section{符号说明}",
            "\\section{符号说明}\n\n除特别说明外，温度用摄氏度、时间用秒，所有几何参数均采用国际单位制，"
            "各子问题共用同一套物理符号体系与量纲基准，下表对全文核心变量、参数及无量纲准数进行统一汇总说明。")
        self.write("4_symbols.tex", body)
        self.assertTrue([p for p in cs._symbols_problems(self.tmp) if "开头总述" in p],
                        "真有一段总述却不报了 —— 判据被改废了")

    def test_a_sentence_like_caption_is_reported(self):
        """图题被写成小作文时必须报。例：「图 1：分析流程图；图中结果框标注的结果时长为
        N=320、Δt=60 s 对照档，与正文主档的 57.1661 h 与 50.8238 h 不同档」。

        成因是**两条规矩打架**（合规项要求披露档位 × 图注要一行），写手只好都塞进图题。
        判据：含 `；` / 出现 ≥2 处数字 / 去命令后 > 40 字，任一即报，并且要说清该挪去哪。
        """
        self.write("7_figs.tex",
                   "\\paperfigure{a}{分析流程图；图中结果框标注的结果时长为 $N=320$、"
                   "$\\Delta t=60$ s 对照档，与正文主档的 57.1661 h 与 50.8238 h 不同档}{qa}\n")
        probs = cs._caption_problems(self.tmp)
        self.assertEqual(len(probs), 1, probs)
        self.assertIn("分号", probs[0])
        self.assertIn("图内标注或正文", probs[0], "只说'不合格'不够 —— 得说清该挪去哪")

    def test_numbers_in_a_caption_are_reported(self):
        """报读数也不许进图题（读数属于正文）。"""
        self.write("7_figs.tex",
                   "\\paperfigure{a}{问题 1 的温度场与水分浓度场：1800 s 时表面 36.79 "
                   "$^\\circ$C、中心 33.58 $^\\circ$C}{qa}\n")
        self.assertEqual(len(cs._caption_problems(self.tmp)), 1)

    def test_a_short_noun_phrase_caption_passes(self):
        """合规的图题：短名词短语（带一个编号数字不算读数）。"""
        self.write("7_figs.tex",
                   "\\paperfigure{a}{分析流程图}{qa}\n"
                   "\\paperfigure{b}{问题 1 的温度场与水分浓度场}{qb}\n")
        self.assertEqual(cs._caption_problems(self.tmp), [])

    # 双图命令里的图注同样要查


    def test_captions_inside_a_pair_or_stack_are_checked_too(self):
        """写在 `\\paperfigurepair` / `\\paperfigurestack` 里的图注**也**受图题规矩管。

        若只有 `\\paperfigure` 被解析 ⇒ 换个命令就能把"小作文图题"原样塞回去。
        双图的**两半各有一条图注**，所以两边都要报（下面 `D` 那条是另一半的）。
        """
        bad = r"问题 1 的温度场：1800 s 时表面 36.79 $^\circ$C"     # 冒号接小句 + 报读数
        self.write("7_figs.tex",
                   "\\paperfigurepair{A}{" + bad + "}{la}{B}{左图题}{lb}\n")
        probs = cs._caption_problems(self.tmp)
        self.assertEqual(len(probs), 1, f"pair 里的坏图注没被查：{probs}")
        self.assertIn("A", probs[0])
        self.write("7_figs.tex",
                   "\\paperfigurestack{C}{上图题}{lc}{D}{" + bad + "}{ld}\n")
        probs = cs._caption_problems(self.tmp)
        self.assertEqual(len(probs), 1, f"stack 里**第二半**的坏图注没被查：{probs}")
        self.assertIn("D", probs[0])

    def test_good_captions_inside_a_pair_pass(self):
        """对照组：双图里写的合规图题（短名词短语）不许报 —— 免得"能查"变成"逢双图必报"。"""
        self.write("7_figs.tex",
                   "\\paperfigurepair{q1_a}{数值解与级数解的剖面对照}{la}"
                   "{q1_b}{温度场的径向分布}{lb}\n")
        self.assertEqual(cs._caption_problems(self.tmp), [])

    def test_the_pairw_arguments_line_up(self):
        """8 个实参的 `\\paperfigurepairw` 不许串位（先宽、再图、再题、再标签 ×2）。

        串位的症状很隐蔽：图注检查会拿**宽度**去当图题、把 `0.42\\textwidth` 当文件名 ——
        于是既报不出真问题，又报出一堆不存在的。这条直接钉解析结果。
        """
        figs = cs._paperfigures(
            r"\paperfigurepairw{0.42\textwidth}{qa}{左图题}{la}"
            r"{0.55\textwidth}{qb}{右图题}{lb}")
        self.assertEqual([f["width"] for f in figs], [r"0.42\textwidth", r"0.55\textwidth"])
        self.assertEqual([f["file"] for f in figs], ["qa", "qb"])
        self.assertEqual([f["caption"] for f in figs], ["左图题", "右图题"])
        self.assertEqual([f["label"] for f in figs], ["la", "lb"])

    def test_a_deliberate_stack_is_not_told_to_go_side_by_side(self):
        """误报对照：`\\paperfigurestack` 是**故意**上下排的，别拿"同宽就该并排"去报它。

        宏自己写死两半都是 `0.85\\textwidth` ⇒ 正好落进「相邻、同宽、非整栏」那条判据里。
        它的存在理由写在 `macros.tex`：两块宽高比差得大，并排会压成又宽又扁的条。
        """
        self.write("7_figs.tex",
                   "\\paperfigurestack{c}{上图题}{lc}{d}{下图题}{ld}\n")
        self.assertEqual(cs._figure_pairing_problems(self.tmp), [],
                         "把故意上下排的 stack 判成「该并排」了 —— 拿设计当缺陷")
        # 对照组：两张独立的同宽小图**仍然**要报（别把判据整个关掉）
        self.write("7_figs.tex",
                   "\\paperfigure[0.7\\textwidth]{q1_a}{左}{qa}\n"
                   "\\paperfigure[0.7\\textwidth]{q1_b}{右}{qb}\n")
        self.assertEqual(len(cs._figure_pairing_problems(self.tmp)), 1)

    def test_full_width_figures_are_not_reported(self):
        """整栏图本来就该独占一行。"""
        self.write("7_figs.tex",
                   "\\paperfigure{a}{左}{qa}\n\\paperfigure{b}{右}{qb}\n")
        self.assertEqual(cs._figure_pairing_problems(self.tmp), [])

    def test_figures_of_different_widths_are_not_reported(self):
        self.write("7_figs.tex",
                   "\\paperfigure[0.7\\textwidth]{a}{左}{qa}\n"
                   "\\paperfigure[0.5\\textwidth]{b}{右}{qb}\n")
        self.assertEqual(cs._figure_pairing_problems(self.tmp), [])

    def test_figures_split_by_a_heading_are_not_reported(self):
        self.write("7_figs.tex",
                   "\\paperfigure[0.7\\textwidth]{a}{左}{qa}\n"
                   "\\subsection{另一件事}\n"
                   "\\paperfigure[0.7\\textwidth]{b}{右}{qb}\n")
        self.assertEqual(cs._figure_pairing_problems(self.tmp), [])

    def test_an_already_paired_figure_pair_is_not_counted_as_two(self):
        """`\\paperfigurepair` 不能被当成两个 `\\paperfigure`（前缀相同，容易误匹配）。"""
        self.write("7_figs.tex",
                   "\\paperfigurepair{a}{左图题}{qa}{b}{右图题}{qb}\n"
                   "\\paperfigurepair{c}{左图题}{qc}{d}{右图题}{qd}\n")
        self.assertEqual(cs._figure_pairing_problems(self.tmp), [])
        self.assertEqual(cs._roadmap_placement_problems(self.tmp), [])

    # 配置类失败要和内容类失败分开


    def test_missing_template_is_its_own_kind_of_problem(self):
        shutil.rmtree(self.tmp / cs.TEMPLATES_REL)
        probs = self.check()
        self.assertTrue(any("找不到模板骨架" in p for p in probs), probs)

    def test_comments_are_not_headings(self):
        """骨架的约束写在 LaTeX 注释里 —— 注释不能被当成标题。"""
        self.write("2_analysis.tex", "% \\subsection{这是注释，不是标题}\n"
                                     "\\section{问题分析}\n"
                                     "\\subsection{问题一的分析}\n"
                                     "\\subsection{本文主要创新点}\n")
        self.assertEqual(self.check(), [])

    # 问题分析：**全节 ≤ 一页半**、**每个问题的分析 ≤ 3 行

    #
    # 三个上限都按参考件 `基于变物性耦合传热传质与动域模型的.pdf` 量出来：它的 2.1~2.4
    # 各占 3 行、创新点每条 3 行、全节 1.23 页。本模板排版下 1 行 ≈ 38 字、1 页 ≈ 989 字。
    # 这条约束若只写在模板注释与 SKILL.md 里、没有任何抓手，交付稿就可以把四问分析
    # 各写成 400+ 字、全节 2205 字 = 2.23 页，而所有机械检查都是绿的。

    def _analysis_filled(self, per_q, head=0, innovation=0, questions=4, items=3):
        """每个「问题N的分析」正好 `per_q` 字；创新点写成 `items` 条，每条 `innovation` 字。"""
        cn = "一二三四五六七八"
        for n in range(2, questions + 1):
            self.write(f"5_problem{n}.tex",
                       f"\\section{{模型的建立与求解}}\n"
                       f"\\subsection{{问题{cn[n - 1]}的模型的建立和求解}}\n"
                       f"\\subsubsection{{具体分析}}\n\\subsubsection{{模型建立}}\n")
        body = "".join(f"\\subsection{{问题{cn[i]}的分析}}\n{'字' * per_q}\n"
                       for i in range(questions))
        inno = "".join(f"\\textbf{{创新点{cn[i]}：}}{'字' * innovation}\n"
                       for i in range(items))
        self.write("2_analysis.tex",
                   "\\section{问题分析}\n" + "字" * head + "\n" + body
                   + "\\subsection{本文主要创新点}\n" + inno + "\n")

    def test_a_section_within_the_limits_passes(self):
        """各节都落在上下限之间：4×90 + 总述 60 + 创新点 3×130 ≈ 810 字。"""
        self._analysis_filled(per_q=90, head=60, innovation=130)
        self.assertEqual([p for p in self.check() if "2_analysis.tex" in p], [])

    def test_an_overlong_per_question_analysis_is_reported(self):
        """每一问的分析上限 5 行（≈190 字）：150 字通过，210 字报超限。"""
        self._analysis_filled(per_q=150, head=60, innovation=120)
        self.assertEqual([p for p in self.check() if "2_analysis.tex" in p], [])
        self._analysis_filled(per_q=210, head=60, innovation=120)
        probs = [p for p in self.check() if "2_analysis.tex" in p]
        self.assertTrue(any(f"超 {cs.ANALYSIS_MAX_LINES} 行上限" in p for p in probs), probs)
        self.assertTrue(any("问题一的分析" in p for p in probs), probs)

    def test_the_reference_shape_is_accepted(self):
        """参考件的形状必须能过 —— 否则写手照参考件写反而被判错。

        参考件实测：每问 3 行（96/113/75/105 非空白字符）、创新点每条 4~5 行
        （120~165 字）、全节 1.23 页。这里取它的中间尺寸，全节落在 989 字以内。
        """
        self._analysis_filled(per_q=110, head=100, innovation=178, items=3)
        self.assertEqual([p for p in self.check() if "2_analysis.tex" in p], [])

    def test_an_innovation_point_is_measured_item_by_item(self):
        """创新点整节装的是多条 —— 要**逐条**量，不能因为"这一节有 12 行"就判超。

        参考件里创新点每条 4~5 行（比问题分析长），所以逐条的上限也放宽到 5 行。
        """
        self._analysis_filled(per_q=50, head=50, innovation=185, items=3)
        self.assertEqual([p for p in self.check() if "2_analysis.tex" in p], [])

    def test_a_too_short_innovation_point_is_reported(self):
        """★ 下限才是关键那条：只写一句时**所有上限都满足**，于是"按新要求改过"与
        "把上一版原样拿来用"在机械上分不出来 —— 重跑几遍都发现不了。"""
        self._analysis_filled(per_q=90, head=60, innovation=55, items=3)   # 每条 ≈57 字 ≈1.5 行
        probs = [p for p in self.check() if "2_analysis.tex" in p]
        self.assertTrue(any("不足" in p and "行" in p for p in probs), probs)
        self.assertTrue(any("第一条" in p for p in probs), probs)

    def test_an_overlong_innovation_point_is_reported(self):
        """但创新点也不能无限长：一条写到 250 字（≈6.6 行）就该报，并点名是第几条。"""
        self._analysis_filled(per_q=60, head=60, innovation=250, items=3)
        probs = [p for p in self.check() if "2_analysis.tex" in p]
        self.assertTrue(any(f"超 {cs.ANALYSIS_INNO_MAX_LINES} 行上限" in p for p in probs), probs)
        self.assertTrue(any("创新点" in p and "第一条" in p for p in probs), probs)

    def _analysis_with_contributions(self, each, items=3, title="模型特点与关键处理"):
        """2.5 里装 contribution：每个 `\\textbf{关键处理X：}` 一条，每条 `each` 字。"""
        cn = "一二三"
        for n in range(2, 4):
            self.write(f"5_problem{n}.tex",
                       f"\\section{{模型的建立与求解}}\n"
                       f"\\subsection{{问题{cn[n - 1]}的模型的建立和求解}}\n"
                       f"\\subsubsection{{具体分析}}\n\\subsubsection{{模型建立}}\n")
        body = "".join(f"\\subsection{{问题{cn[i]}的分析}}\n{'字' * 50}\n" for i in range(3))
        contrib = "".join(f"\\textbf{{关键处理{cn[i]}：}}{'字' * each}\n"
                          for i in range(items))
        self.write("2_analysis.tex",
                   "\\section{问题分析}\n" + body + f"\\subsection{{{title}}}\n" + contrib)

    def test_contribution_points_are_measured_item_by_item(self):
        """模型特点与关键处理也装多条；不能按普通小节的 3 行上限把整节卡死。"""
        self._analysis_with_contributions(130)
        self.assertEqual(cs._analysis_length_problems(self.tmp), [])

    def test_a_too_short_contribution_point_is_reported(self):
        self._analysis_with_contributions(55)
        probs = cs._analysis_length_problems(self.tmp)
        self.assertTrue(any("不足" in p and "第一条" in p for p in probs), probs)

    def test_mixed_innovation_and_contribution_markers_are_both_measured(self):
        """2.5 同时有 innovation 与 contribution 时，两种标记都要逐条计量。"""
        self._analysis_with_contributions(
            130, items=1, title="本文主要创新点与模型特点")
        text = (self.tmp / "paper/sections/2_analysis.tex").read_text(encoding="utf-8")
        text = text.replace("\\subsection{本文主要创新点与模型特点}\n",
                            "\\subsection{本文主要创新点与模型特点}\n"
                            + "\\textbf{创新点一：}" + "字" * 130 + "\n")
        (self.tmp / "paper/sections/2_analysis.tex").write_text(text, encoding="utf-8")
        self.assertEqual(cs._analysis_length_problems(self.tmp), [])

    def test_a_section_over_the_cap_is_reported(self):
        """全节 2000 字是硬上限；明细要点出每一节的字数，写手才知道砍哪一段。"""
        self._analysis_filled(per_q=170, head=150, innovation=215, questions=6, items=4)
        probs = [p for p in self.check() if "2_analysis.tex" in p]
        self.assertTrue(any("超上限" in p for p in probs), probs)
        self.assertTrue(any("问题一的分析" in p and "问题六的分析" in p for p in probs), probs)

    def test_a_slightly_long_section_is_a_nudge_not_a_breach(self):
        """提醒线之上、硬上限之下：进 warnings 且不判 FAIL。"""
        self._analysis_filled(per_q=160, head=100, innovation=200, questions=6)
        probs = [p for p in self.check() if "2_analysis.tex" in p]
        self.assertEqual(probs, [], probs)
        rep = cs.report(self.tmp)
        self.assertEqual(rep["status"], "PASS", rep)
        self.assertTrue(any("偏长" in w for w in rep["warnings"]), rep["warnings"])

    def test_a_bare_backslash_percent_is_not_a_comment(self):
        """`\\%` 是转义百分号（`31\\%` 这种），不是注释 —— 按裸 `%` 切行会**少算**字数。

        按裸 `%` 切行会把两行 `\\%` 后面的正文全丢掉：算出 1954 字（真值 2205），
        页↔字的换算因此差 12%。尺子得先跟真值对账。
        """
        head, tail = "水分下降约 31\\% 与 47\\%，", "两处都带转义百分号。"
        self.assertEqual(cs._prose_len(head + tail), cs._prose_len(head) + cs._prose_len(tail),
                         "转义百分号后面的字被当成注释截掉了")


class WritingStyleChecksTests(unittest.TestCase):
    """2026-10-27：摘要局限、表格/表题解释括号、`\\paragraph` 段首标签。"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        (self.tmp / "paper" / "sections").mkdir(parents=True)
        (self.tmp / "paper" / "blocks").mkdir(parents=True)

    def _write(self, rel, text):
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def test_paragraph_heading_is_rejected(self):
        self._write(
            "paper/sections/5_problem2.tex",
            "\\section{模型的建立与求解}\n\n"
            "\\paragraph{相关矩阵与名称映射}化合物相关矩阵为 $231\\times231$。\n")
        probs = cs._topic_label_problems(self.tmp)
        self.assertTrue(any("\\paragraph" in p for p in probs), probs)

    def test_explanatory_parentheses_in_table_and_caption_are_rejected(self):
        self._write(
            "paper/sections/5_problem1.tex",
            "\\begin{tableblock}\n"
            "{\\bfseries 表 5\\quad 四组敏感性（平均Spearman）}\n"
            "226 列（主） & 0.4068 \\\\\n"
            "\\end{tableblock}\n")
        probs = cs._wording_problems(self.tmp)
        self.assertTrue(any("（主）" in p or "（平均Spearman）" in p
                            for p in probs), probs)

    def test_numeric_and_appendix_parentheses_are_allowed(self):
        self._write("paper/sections/5_problem1.tex",
                    "精度为 $0.4$（$n=21$），见附录（附录3）。\n")
        self.assertEqual(cs._wording_problems(self.tmp), [])

    def test_generic_chinese_explanatory_parentheses_are_rejected(self):
        self._write(
            "paper/sections/5_problem2.tex",
            "由 0.682 降到 0.440（若只控制风格则为 0.519）；"
            "主表含 226 个单列特征（215 个化合物与 11 个基础理化参数）。\n")
        shown = " ".join(cs._wording_problems(self.tmp))
        self.assertIn("若只控制风格", shown)
        self.assertIn("215 个化合物", shown)

    def test_units_acronyms_and_numeric_units_are_allowed(self):
        self._write(
            "paper/sections/5_problem1.tex",
            "单位（kg/m$^3$）、（无量纲）、（50 维）、（MSE）、（附录3）。\n")
        self.assertEqual(cs._wording_problems(self.tmp), [])

    def test_subfigure_and_academic_parentheses_are_allowed(self):
        """放行子图 (a)/(b)、短范围 (0～1)、短交叉引用 (见图 3) 及简洁学术注，仍拦审计标签与长分句。"""
        self._write(
            "paper/sections/5_problem1.tex",
            "如图（a）与（b）所示（见图 3），权重取（0～1），结果以（均值±标准差）表示；“风味指纹”有效。\n")
        self.assertEqual(cs._wording_problems(self.tmp), [])
        self._write("paper/sections/5_problem1.tex", "内部测试「直角引号」不可用。\n")
        self.assertTrue(any("直角引号" in p for p in cs._wording_problems(self.tmp)))

    def test_implementation_words_are_rejected(self):
        self._write("paper/sections/2_analysis.tex", "三问只读同一份登记表，按结果契约执行。\n")
        self._write("paper/blocks/abstract.tex",
                    "\\abstractcn{%\n先统一 231 列存储底数。\n}{关键词}\n")
        shown = " ".join(cs._implementation_word_problems(self.tmp))
        self.assertIn("登记表", shown)
        self.assertIn("存储底数", shown)
        self.assertIn("结果契约", shown)

    def test_clean_column_definition_wording_passes(self):
        self._write("paper/sections/2_analysis.tex",
                    "三问共用一套列定义：附件 1（1.csv）中的字段与缺失处理按 Gurobi 求解流程定义一次。\n")
        self._write("paper/blocks/abstract.tex",
                    "\\abstractcn{%\n先统一 231 列的存储形式，代价为耗时略增。\n}{关键词}\n")
        self.assertEqual(cs._implementation_word_problems(self.tmp), [])
        self.assertEqual(cs._abstract_limit_problems(self.tmp), [])

    def test_materials_manifest_is_exempt_from_implementation_words(self):
        self._write("paper/sections/A1_materials.tex",
                    "transform_base.csv、registry.json & 支撑材料。\n")
        self.assertEqual(cs._implementation_word_problems(self.tmp), [])

    def test_emphasis_requires_a_result_number_in_prose(self):
        self._write(
            "paper/sections/5_problem1.tex",
            "\\section{模型的建立与求解}\n"
            "结果如表 1。\n"
            "\\begin{tableblock}\n"
            "\\textbf{0.1} & \\textbf{0.2} & \\textbf{0.3} \\\\\n"
            "\\end{tableblock}\n"
            "结果为 0.4058。\\textbf{关键处理一：}方法。\n")
        self.assertTrue(any("关键加粗" in p for p in cs._emphasis_problems(self.tmp)),
                        cs._emphasis_problems(self.tmp))
        self._write(
            "paper/sections/5_problem1.tex",
            "\\section{模型的建立与求解}\n"
            "主结果为 \\textbf{0.4058}。\n"
            "\\begin{tableblock}\n"
            "\\textbf{0.1} & \\textbf{0.2} \\\\\n"
            "\\end{tableblock}\n")
        self.assertEqual(cs._emphasis_problems(self.tmp), [])

    def test_supporting_numeric_paragraphs_have_no_bold_quota(self):
        self._write(
            "paper/sections/5_problem1.tex",
            "主结果为 \\textbf{0.4058}，差值为 \\textbf{0.05}，区间端点为 \\textbf{0.42}，"
            "对照为 \\textbf{0.1153}，方向为 \\textbf{未达线}，另一组为 \\textbf{稳健}，"
            "第三组为 \\textbf{显著}，第四组为 \\textbf{稳定}。\n\n"
            "第二段给出 0.24 与 0.86，但没有加粗。\n")
        self.assertEqual(cs._emphasis_problems(self.tmp), [])

    def test_emphasis_has_no_direction_word_quota(self):
        self._write("paper/sections/5_problem1.tex",
                    "\\textbf{0.1}、\\textbf{0.2}、\\textbf{0.3}、\\textbf{0.4}、"
                    "\\textbf{0.5}、\\textbf{0.6}、\\textbf{0.7}、\\textbf{0.8}。\n")
        self.assertEqual(cs._emphasis_problems(self.tmp), [])
        self._write("paper/sections/5_problem1.tex",
                    "结果为 0.4058。\\textbf{未达线}、\\textbf{稳健}、\\textbf{显著}、"
                    "\\textbf{稳定}、\\textbf{成立}、\\textbf{不成立}、\\textbf{优于}、"
                    "\\textbf{低于}。\n")
        shown = " ".join(cs._emphasis_problems(self.tmp))
        self.assertIn("没有强调任何结果数字", shown)

    def test_abstract_limitation_is_rejected(self):
        self._write(
            "paper/blocks/abstract.tex",
            "\\abstractcn{%\n方法。结果。主要局限是有效单位是风格。\n}{关键词}\n")
        probs = cs._abstract_limit_problems(self.tmp)
        self.assertTrue(any("主要局限" in p for p in probs), probs)

    def test_clean_abstract_passes(self):
        self._write(
            "paper/blocks/abstract.tex",
            "\\abstractcn{%\n方法。结果 0.4058。\n}{关键词}\n")
        self.assertEqual(cs._abstract_limit_problems(self.tmp), [])

    def test_abstract_preserves_conditions_and_measured_failure_metrics(self):
        cases = (
            "500场均无失败。",
            "500场均未出现失败。",
            r"500场均\textbf{无失败}。",
            "500场均无\n失败。",
            r"失败率由12\%降至3\%。",
            r"失败概率为\textbf{0.03}。",
            r"失败率由\ResultValue{baseline}降至\ResultValue{treatment}。",
            "在给定旧布局下，最多新增146台；该增幅仅能作模型预测。",
            "在限定区间内，两类预测值不可比，不宣称观测增益。",
        )
        for body in cases:
            with self.subTest(body=body):
                self._write("paper/blocks/abstract.tex", "\\abstractcn{" + body + "}{关键词}")
                self.assertEqual(cs._abstract_limit_problems(self.tmp), [])

    def test_abstract_does_not_exempt_uncertain_or_nested_negative_claims(self):
        cases = (
            "存在失败案例。", "该方法失败。", "未证明无失败。",
            "并非没有失败。", "不是所有测试都无失败。",
            r"未证明\textbf{无失败}。", "500场无失败尚未证明。",
            "无法保证没有失败。", r"未证明失败率降至3\%。",
            "500场均无失败，但存在失败案例。",
            r"失败率由12\%降至3\%，仍存在失败案例。",
            "由于数据不足本文未能完成问题四。",
        )
        for body in cases:
            with self.subTest(body=body):
                self._write("paper/blocks/abstract.tex", "\\abstractcn{" + body + "}{关键词}")
                self.assertTrue(cs._abstract_limit_problems(self.tmp), body)

    def test_abstract_reports_the_non_exempt_occurrence_line(self):
        self._write("paper/blocks/abstract.tex",
                    "\\abstractcn{\n500场均无失败。% 失败不应计数\n存在失败案例。\n}{关键词}")
        self.assertIn("「失败」L3", " ".join(cs._abstract_limit_problems(self.tmp)))

    def test_emph_counts_only_when_the_paper_defines_it_as_bold(self):
        self._write("paper/sections/5_problem1.tex", r"主结果为\emph{0.4058}。")
        self.assertTrue(cs._emphasis_problems(self.tmp))
        self._write("paper/main.tex", r"\input{_base/preamble.tex}")
        template = PROJECT / "skills/9Paper-writing/templates/_base/preamble.tex"
        self._write("paper/_base/preamble.tex", template.read_text(encoding="utf-8"))
        self.assertEqual(cs._emphasis_problems(self.tmp), [])
        self._write("paper/main.tex", r"% \input{_base/preamble.tex}")
        self.assertTrue(cs._emphasis_problems(self.tmp))
        self._write("paper/main.tex", r"\input{_base/preamble.tex}" + "\n"
                    + r"\renewcommand{\emph}[1]{\textit{#1}}")
        self.assertTrue(cs._emphasis_problems(self.tmp))

    def test_bold_starting_with_biao_or_wenti_is_content_not_a_label(self):
        """`\\textbf{表面…}`/`\\textbf{问题一…}` 是正文结论，不能按条目标签丢掉。"""
        self._write(
            "paper/sections/5_problem1.tex",
            "结果 0.4058。\\textbf{表面温度显著升高}，"
            "\\textbf{问题一的平均 Spearman 为 0.4058}，\\textbf{0.42}，"
            "\\textbf{0.05}，\\textbf{0.24}，\\textbf{0.1153}，"
            "\\textbf{稳健}，\\textbf{稳定}。\n")
        self.assertEqual(cs._emphasis_problems(self.tmp), [])

    def test_resultvalue_bold_counts_as_a_number(self):
        """`\\textbf{\\ResultValue{ID}}` 展开后是主指标数字，检查器要认。"""
        self._write(
            "paper/sections/5_problem1.tex",
            "主结果 \\textbf{\\ResultValue{q1_spearman}}，"
            "差值 \\textbf{\\ResultValue{q1_delta}}，"
            "区间 \\textbf{\\ResultValue{q1_ci_low}}，"
            "上界 \\textbf{\\ResultValue{q1_ci_high}}，"
            "端点 \\textbf{0.05}，"
            "方向 \\textbf{稳健}，"
            "对照 \\textbf{显著}，"
            "第三组 \\textbf{稳定}。\n")
        self.assertEqual(cs._emphasis_problems(self.tmp), [])

    def test_resultvalue_without_bold_is_still_checked(self):
        """没有字面数字、只有 `\\ResultValue` 时也不能跳过加粗检查。"""
        self._write(
            "paper/sections/5_problem1.tex",
            "主结果 \\ResultValue{q1_spearman}，方向稳健。\n")
        self.assertTrue(any("关键加粗" in p for p in cs._emphasis_problems(self.tmp)),
                        cs._emphasis_problems(self.tmp))

    def test_paragraph_not_at_line_start_is_rejected(self):
        self._write(
            "paper/sections/5_problem2.tex",
            "正文。\\paragraph{相关矩阵与名称映射}后文。\n")
        probs = cs._topic_label_problems(self.tmp)
        self.assertTrue(any("\\paragraph" in p for p in probs), probs)

    def test_abstract_falls_back_to_main_tex_when_block_is_a_placeholder(self):
        self._write("paper/blocks/abstract.tex", "% 只有模板占位，没有摘要环境\n")
        self._write(
            "paper/main.tex",
            "\\begin{document}\\abstractcn{主要局限是有效单位是风格}{关键词}\\end{document}\n")
        probs = cs._abstract_limit_problems(self.tmp)
        self.assertTrue(any("主要局限" in p for p in probs), probs)

    def test_ai_statement_and_references_are_exempt_from_implementation_words(self):
        self._write("paper/blocks/ai_statement.tex", "主要用于代码调试。\n")
        self._write("paper/blocks/references.tex",
                    "\\bibitem{x} 代码生成方法[J]. 2024.\n")
        self.assertEqual(cs._implementation_word_problems(self.tmp), [])

    def test_internal_criterion_words_are_rejected(self):
        self._write(
            "paper/sections/5_problem2.tex",
            "成员占比 24\\%，远低于预注册的 70\\% 门槛；"
            "最大模块占比 11.2\\%，低于 30\\% 的软判据。\n")
        shown = " ".join(cs._meta_word_problems(self.tmp))
        self.assertIn("预注册", shown)
        self.assertIn("软判据", shown)

    def test_project_criterion_and_synonym_words_are_rejected(self):
        self._write(
            "paper/sections/6_check.tex",
            "该项在创新台账中为未跑项，不宣称创新；三者同源；主口径下为 0.78；"
            "风格族预先声明为四组。\n")
        shown = " ".join(cs._meta_word_problems(self.tmp))
        for w in ("创新台账", "未跑项", "不宣称创新", "同源", "主口径", "预先声明"):
            self.assertIn(w, shown)
        self._write(
            "paper/sections/6_check.tex",
            "结果未达要求且负控制失败；参见 L0约定。\n")
        shown2 = " ".join(cs._meta_word_problems(self.tmp))
        for w in ("未达要求", "负控制", "L0约定"):
            self.assertIn(w, shown2)

    def test_domain_threshold_is_not_flagged_as_project_word(self):
        self._write(
            "paper/sections/5_problem1.tex",
            "迭代满足收敛判据且存在显著门槛效应，区间保持 4 位有效位；数据缺失区间的覆盖区间由问题三承载，无需单独求解。\n")
        self.assertEqual(cs._meta_word_problems(self.tmp), [])

    def test_soft_criterion_is_shown_even_after_plain_criterion_hits(self):
        """同页先出现同源与软判据时，`软判据` 必须被报出。"""
        self._write(
            "paper/sections/5_problem2.tex",
            "三者同源；最大模块占比 11.2\\%，低于 30\\% 的软判据。\n")
        shown = " ".join(cs._meta_word_problems(self.tmp))
        self.assertIn("软判据", shown)

    def test_threshold_reader_language_passes(self):
        self._write(
            "paper/sections/5_problem2.tex",
            "成员占比 24\\%，低于预设的 70\\% 参考线；"
            "最大模块占比 11.2\\%，模块规模较均衡。\n")
        self.assertEqual(cs._meta_word_problems(self.tmp), [])

    def test_project_delivery_and_scope_meta_are_rejected(self):
        cases = (
            ("交付窗口是 3 h 内的表值。", "交付窗口"),
            ("披露性对照使时长增加。", "披露性"),
            ("结果文件与正文表值一一对应。", "结果文件"),
            ("提交清单另行说明。", "提交清单"),
            ("验收记录另行说明。", "验收"),
            ("题面提供的数据已足够。", "题面提供"),
            ("题面只给出一套参数。", "题面只给"),
            ("题面没有给出轴向位移。", "题面没有给出"),
            ("附件给出全部参数。", "附件给出"),
        )
        for text, needle in cases:
            self._write("paper/sections/5_problem2.tex", text + "\n")
            shown = " ".join(cs._meta_word_problems(self.tmp))
            self.assertIn(needle, shown, (text, shown))

    def test_scope_meta_does_not_reject_normal_negation(self):
        self._write(
            "paper/sections/5_problem2.tex",
            "这个问题在给定参数下不需要额外假设即可求解。\n")
        self.assertEqual(cs._meta_word_problems(self.tmp), [])

    def test_model_compliance_phrases_are_rejected(self):
        self._write(
            "paper/sections/5_problem3.tex",
            "这组数字是描述性参照，不套绝对阈值判合规。\n"
            "这 3 个源样本在迁移前就不合规；迁移路径的缺陷合规按四类计数分列；"
            "检出限合规比例为 19.5\\%。\n")
        shown = " ".join(cs._jargon_phrase_problems(self.tmp))
        for phrase in ("判合规", "不合规", "缺陷合规", "检出限合规", "套绝对阈值"):
            self.assertIn(phrase, shown)

    def test_appendix_compliance_phrase_is_rejected_too(self):
        self._write(
            "paper_appendix/sections/A_appendix.tex",
            "这与正文对生成路径不计算缺陷合规的处理一致。\n")
        shown = " ".join(cs._jargon_phrase_problems(self.tmp))
        self.assertIn("缺陷合规", shown)

    def test_legal_compliance_word_is_not_flagged(self):
        """只收窄固定搭配：法律/监管语境里单独一个“合规”不误伤。"""
        self._write(
            "paper/sections/7_evaluation.tex",
            "方案满足合同条款与监管合规要求。\n")
        self.assertEqual(cs._jargon_phrase_problems(self.tmp), [])

    def test_attachment_inventory_sentences_are_rejected(self):
        self._write(
            "paper/sections/1_restatement.tex",
            "评分卡本身是空白模板，已填写的标签在标准化评分表中。\n")
        shown = " ".join(cs._attachment_word_problems(self.tmp))
        self.assertIn("空白模板", shown)
        self.assertIn("已填写", shown)
        self.assertIn("标准化评分表", shown)

    def test_restatement_file_inventory_words_are_rejected(self):
        self._write(
            "paper/sections/1_restatement.tex",
            "主表实为 250 行；另有一份消费者描述符表和一份校准参考表；"
            "评分卡是空白模板，已填写的标签在标准化评分表中。\n")
        shown = " ".join(cs._attachment_word_problems(self.tmp))
        for word in ("主表", "描述符表", "校准参考表",
                     "空白模板", "已填写", "标准化评分表"):
            self.assertIn(word, shown)

    def test_file_table_names_in_body_are_rejected(self):
        self._write(
            "paper/sections/5_problem2.tex",
            "231 个全部映射到主表；97 个经阈值表的名称字典转写。\n")
        shown = " ".join(cs._attachment_word_problems(self.tmp))
        self.assertIn("主表", shown)
        self.assertIn("阈值表", shown)

    def test_data_wording_without_attachment_inventory_passes(self):
        self._write(
            "paper/sections/5_problem1.tex",
            "数据只给标准化后的连续评分，因此分级只能作相对比较。\n")
        self.assertEqual(cs._attachment_word_problems(self.tmp), [])

    def test_figure_caption_bold_does_not_count_as_body_emphasis(self):
        self._write(
            "paper/sections/5_problem1.tex",
            "结果 0.4058。\\begin{figure}\\caption{\\textbf{0.4058} 显著}"
            "\\end{figure}\\textbf{稳健}。\n")
        probs = cs._emphasis_problems(self.tmp)
        self.assertTrue(any("没有强调任何结果数字" in p for p in probs), probs)

    def test_paperfigure_caption_bold_does_not_count_as_body_emphasis(self):
        self._write(
            "paper/sections/5_problem1.tex",
            "结果 0.4058。\\paperfigure{fig_a}{\\textbf{0.4058} 显著}{fig_a}"
            "\\textbf{稳健}。\n")
        probs = cs._emphasis_problems(self.tmp)
        self.assertTrue(any("没有强调任何结果数字" in p for p in probs), probs)

    def test_paperfigurepair_caption_bold_does_not_count_either(self):
        """pair 的两个子图共用宏起点；逐子图删区间会切错正文。"""
        self._write(
            "paper/sections/5_problem1.tex",
            "结果 0.4058。"
            "\\paperfigurepair{fig_a}{\\textbf{0.4058} 显著}{a}"
            "{fig_b}{\\textbf{0.24} 稳健}{b}"
            "\\textbf{稳健}。\n")
        probs = cs._emphasis_problems(self.tmp)
        self.assertTrue(any("没有强调任何结果数字" in p for p in probs), probs)

    def test_problem_emphasis_is_measured_in_the_result_subsection(self):
        """模型建立里的常数加粗不能替模型求解的结果交差。"""
        self._write(
            "paper/sections/5_problem1.tex",
            "\\section{模型的建立与求解}\n"
            "\\subsection{问题一的模型的建立和求解}\n"
            "\\subsubsection{模型建立}\n"
            "常数取 0.5，\\textbf{0.5}、\\textbf{显著}、\\textbf{稳健}。\n"
            "\\subsubsection{模型求解}\n"
            "结果 0.4058 但没有加粗。\n")
        probs = cs._emphasis_problems(self.tmp)
        self.assertTrue(any("没有强调任何结果数字" in p for p in probs), probs)

    def test_qualitative_contribution_without_numbers_is_exempt(self):
        """contribution 可以只有定性证据；2.4 自己没实数值时别硬要数字加粗。"""
        self._write(
            "paper/sections/2_analysis.tex",
            "\\section{问题分析}\n"
            "\\subsection{问题一的分析}\n"
            "\\textbf{0.4058}、\\textbf{显著}、\\textbf{稳健}。\n"
            "\\subsection{模型特点与关键处理}\n"
            "\\textbf{关键处理一：}用一致性证据说明闭合，没有可报的数值。\n")
        self.assertEqual(cs._emphasis_problems(self.tmp), [])

    def test_analysis_emphasis_is_measured_in_the_innovation_subsection(self):
        """2.1 的加粗不能替 2.4 创新点小节交差。"""
        self._write(
            "paper/sections/2_analysis.tex",
            "\\section{问题分析}\n"
            "\\subsection{问题一的分析}\n"
            "\\textbf{0.4058}、\\textbf{显著}、\\textbf{稳健}。\n"
            "\\subsection{模型特点与关键处理}\n"
            "这里有 0.4058 但没有加粗。\n")
        probs = cs._emphasis_problems(self.tmp)
        self.assertTrue(any("2_analysis.tex" in p and "没有强调任何结果数字" in p
                            for p in probs), probs)

    def test_assumption_warn_goes_to_warnings_not_issues(self):
        """120 < 字数 <= 220 进 warnings 且状态仍 PASS；> 220 进 issues。"""
        mid_item = "甲" * 150
        self._write(
            "paper/sections/3_assumptions.tex",
            "\\section{模型假设}\n"
            "\\noindent 为便于模型求解，本文给出如下假设：\n"
            "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n"
            f"  \\item {mid_item}\n"
            "  \\item 乙假设。\n"
            "  \\item 丙假设。\n\\end{enumerate}\n")
        self.assertEqual(cs._assumption_problems(self.tmp), [])
        warns = cs._assumption_warnings(self.tmp)
        self.assertTrue(any("偏长" in w for w in warns), warns)
        over_item = "甲" * 240
        self._write(
            "paper/sections/3_assumptions.tex",
            "\\section{模型假设}\n"
            "\\noindent 为便于模型求解，本文给出如下假设：\n"
            "\\begin{enumerate}[label=\\textbf{假设\\chinese{enumi}：}]\n"
            f"  \\item {over_item}\n"
            "  \\item 乙假设。\n"
            "  \\item 丙假设。\n\\end{enumerate}\n")
        self.assertTrue(any("每条不长" in p for p in cs._assumption_problems(self.tmp)))

    def test_citation_closure_catches_uncited_and_undefined_and_allows_ai_single(self):
        self._write(
            "paper/references.tex",
            "\\begin{thebibliography}{99}\n"
            "\\bibitem{smith2024} Smith J. Drying kinetics. 2024.\n"
            "\\bibitem{lee2025} Lee K. Heat transfer. 2025.\n"
            "\\end{thebibliography}\n")
        self._write("paper/sections/1_restatement.tex", "如文献 \\cite{smith2024,ghost2026} 所示。\n")
        probs = " ".join(cs._citation_closure_problems(self.tmp))
        self.assertIn("ghost2026", probs)
        self.assertIn("lee2025", probs)
        self._write("paper/sections/1_restatement.tex", "如文献 \\cite{smith2024,lee2025} 所示。\n")
        self.assertEqual(cs._citation_closure_problems(self.tmp), [])
        # 单条 AI 工具参考文献豁免
        self._write("paper/references.tex", "\\begin{thebibliography}{99}\n\\bibitem{chatgpt} OpenAI. 2026.\n\\end{thebibliography}\n")
        self._write("paper/sections/1_restatement.tex", "无引用正文。\n")
        self.assertEqual(cs._citation_closure_problems(self.tmp), [])

    def test_math_exposition_catches_shell_ranking_and_internal_codes(self):
        self._write(
            "paper/sections/5_problem1.tex",
            "采用 ExtraTrees 回归模型：\n"
            "\\[\\min \\mathcal{L}(\\Theta) + \\gamma \\Omega(\\Theta)\\]\n"
            "\\[\\text{Top3} = \\text{AggRank}\\]\n"
            "按 L0 约定取 U5 趋势。\n")
        probs = " ".join(cs._math_exposition_problems(self.tmp))
        self.assertIn("空壳正则项", probs)
        self.assertIn("AggRank", probs)
        self.assertIn("内部工程代号", probs)
        self._write(
            "paper/sections/5_problem1.tex",
            "采用 ExtraTrees 回归模型：\n"
            "\\[\\hat{y}(x) = \\frac{1}{M}\\sum_{m=1}^{M} T_m(x)\\]\n"
            "\\[\\min_{S \\subset \\mathcal{C}, |S|=3} \\sum_{i \\in S} \\bar{r}_i\\]\n")
        self.assertEqual(cs._math_exposition_problems(self.tmp), [])

    def test_prose_rhythm_warns_on_wall_and_figureless_check_section(self):
        self._write("paper/sections/6_check.tex", "\\section{模型检验与分析}\n" + "检验文本" * 70 + "\n")
        self._write("paper/sections/5_problem1.tex", "\\section{模型}\n" + "长段文字" * 160 + "\n")
        warns = " ".join(cs._prose_rhythm_warnings(self.tmp))
        self.assertIn("未检测到配图", warns)
        self.assertIn("超长连续文字墙", warns)

    def test_symbol_unit_drift_emits_warning_not_issue(self):
        self._write("paper/sections/4_symbols.tex", symbols([r"$t_{\mathrm{dry}}$ & 烘干时长 & s"]))
        self._write("paper/sections/5_problem1.tex", r"求解得 $t_{\mathrm{dry}} = 57.16\ \mathrm{h}$。")
        self.assertEqual(cs._symbols_problems(self.tmp), [])
        warns = cs._symbol_unit_warnings(self.tmp)
        self.assertTrue(any("t_{\\mathrm{dry}}" in w and "`s`" in w and "`h`" in w for w in warns), warns)
        self._write("paper/sections/4_symbols.tex", symbols([r"$t_{\mathrm{dry}}$ & 烘干时长 & h"]))
        self.assertEqual(cs._symbol_unit_warnings(self.tmp), [])


if __name__ == "__main__":
    unittest.main()
