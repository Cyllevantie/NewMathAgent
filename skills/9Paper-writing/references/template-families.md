# 模板族与 _base 共享层说明

## 模板族与 `_base` 共享层

**本阶段写 `sections/`、`blocks/`（内容）与 `paper/paper-structure.tex`（生成物），不碰 `paper/_base/`、`paper/base/` 与 `main.tex` 外壳** ——
后者是 14Layout-and-format 的领地（见 `../14Layout-and-format/SKILL.md` 的「阶段边界」小节）。复制模板后先按步骤 2.5 生成结构计划，再按宏写作。

磁盘上现有的模板族：

```text
templates/zh/cumcm-latex/main.tex     # 全国大学生数学建模竞赛（电子版，中文）
templates/en/apmcm-latex/main.tex     # 亚太杯 APMCM（英文）
templates/en/mcm-latex/main.tex       # 美赛 MCM/ICM（英文）
```

中文赛事用 `zh/cumcm-latex`；APMCM 用 `en/apmcm-latex`；MCM/ICM 用 `en/mcm-latex`。
要新增中文族，在 `templates/zh/` 下复制 `cumcm-latex/`，只改封面/标题编号/摘要页等赛事差异；
要新增英文族，在 `templates/en/` 下复制 `apmcm-latex/` 或 `mcm-latex/`，共用 `templates/en/base/`。

**中文族共享 `templates/_base/`**（ctexart、宋体/黑体、中文编号）；复制时把 `_base/` 复制到 `paper/_base/`。
**英文族共享 `templates/en/base/`**（article、Times、英文编号/页眉）；复制时把 `en/base/` 复制到 `paper/base/`。
不要把中文 `_base/` 复制进英文模板。

```text
templates/_base/preamble.tex    中文页面/字体/行距/标题/caption/表格/浮动体/代码/断行
templates/_base/macros.tex      \papertitle \abstractcn \referencescn \appendixAcn
                                \threelinetable \papertablehalf \paperfigure
                                \paperfigurepair \paperfigurepairw
                                \paperfigurestack \appfigure
templates/_base/math-style.tex  数学字体与环境
templates/en/base/preamble.tex  英文 article/Times/页眉/caption/图表
templates/en/base/macros.tex    英文 summary/references/AI report/paperfigure 宏
templates/en/base/math-style.tex 英文数学环境
```

`main.tex` 只保留稳定外壳：`\documentclass` + `_base` 输入 + 结果登记/断行/孤行/附录 labels + `\input{paper-structure.tex}`；标题、摘要、AI 段、参考文献、末页清单在 `blocks/`。模板族还带 `roles.json`（角色 → 文件/block 的实现表）与默认 `paper-structure.tex`；结构由本阶段步骤 2.5 生成，⑭ 只读。

**英文模板（APMCM/MCM）先读 `references/english-writing.md`；`en/apmcm-latex` 再读
`references/apmcm-format.md`**（参考文献 `[M]`/`[J]` 与附录软件/源码段只按 APMCM 这份执行，
不套 MCM）：先运行
`python -m lib.paper_content scaffold --root .` 生成 `reports/PAPER_CONTENT_PLAN.json`
（语言中立的事实/claim/图表计划），再直接写英文；不要先写中文论文再翻译。
重开旧计划时，scaffold 会保留人工正文编排，将首页与指定文书补成新版待确认计划。
核对正文证据后把计划 `status` 改成 `final`。术语先跑
`python -m lib.paper_content terms --root .`（从英文 Notations、`config/paper_terms_vocabulary.json`
的术语种子与 `DATA_MANIFEST` 补候选；种子表归本题所有，可按学科扩充；手写优先，不翻译）；
输出里的 `unresolved` 是生成器不认识的字段/中文描述，作为 ⑨ 的
核对清单。按 `reports/` 与 `DATA_MANIFEST` 的实际含义和学科惯用英文名直接生成
`id/english`，需要时补 `definition/source`，再跑一次 `terms` 合并。专业名词按领域
用法写，不要因为生成器没识别就空着或逐字直译。统一后按
`reports/PAPER_TERMS.json` 取词；图内显示名用
`labels.en.json` / `FIGURE_LABELS.json:labels_en`。收尾跑
`python -m lib.paper_content check --root . --stage write` 与 `python lib/web/check_skeleton.py`。
前者逐项核图注/表题/表头/表体单元格英文、图文件与渲染 PDF、计划图是否插入；
MCM 的 AI 报告以 `reports/AI_TOOL_USAGE.json` 为事实源，写在
`paper/blocks/ai_report.tex`；工具名/用途/query/output/人工核验缺项、含中文或身份信息、
位置不在最后、或 `publication` 把 `ai_statement` 计入 25 页都会被判失败。

**用宏写作，不要手写环境**（format 阶段会核对）：

```latex
\paperfigure[0.85\textwidth]{fig_example}{问题一预测误差分布}{fig_example}   % 单图
\paperfigurepair{a}{左图题}{lblA}{b}{右图题}{lblB}                        % 并排双图，各自编号
\paperfigurestack{a}{上图题}{tA}{b}{下图题}{tB}                           % 上下双图
\threelinetable{表 1\quad 标题}{@{}L{0.3\textwidth}L{0.6\textwidth}@{}}{表头}{表体}
```

图注只写主体与要点，一行。需要字母区分的多面板图，正文引用用 A/B/C… 指代面板；2 个并排对比或同 claim 同字段的面板不加字母。图注仍只写主体，不列面板。
证据表（精度–代价、观测/代理/预测、实验台账、
条件化主表、全链对账、参数继承、被否决方案）的列/行写法见
`references/evidence-tables.md`；不要在正文手写 `table`/`tabular` 环境。
需要“主张—证据—核验”表时，先跑
`python -m lib.problem_contract.matrix --root .`，用 `reports/EVIDENCE_MATRIX.md`
的数字和缺口。

参考件风格：

```
图2：圆柱形样品的几何、边界条件与轴向穿透尺度比
图3：某阶段温度的径向剖面演化
图4：某阶段浓度的径向剖面演化
```

即：图注说清"这张图画的是什么物理内容"，**不写图上自明的东西** ——
`左图/右图分别是什么`、`与表 N 同源`、`横轴是到中心的距离`、`色标截到多少`、
`每 180 s 一行 / 每 0.2 cm 一列` 一律不写（读者看得见图）。这些信息该去正文或表注。

`figures/manifest.json` 里登记图的 `caption` 是图的规格记录（给复核与追溯用，可以长），
不等于论文图注 —— 别把它整段抄进 `\paperfigure` 的第 3 个参数（那样会长出上百字的图注）。
判据：图注超过一行（约 40 字）就该拆。

### 图题只能是短名词短语 —— 口径披露与读数**一律不进图题**

示例（2026A，仅示意）：下面反例/正例里的题号、图 id、数值与物理量只用于说明规则，不是通用要求；换成本题时按本题内容重写。

下面是两条要求同时成立时的口径：

| 要求方 | 要什么 |
|---|---|
| 合同类/合规检查 | 「图内数字必须与正文主档区分开」——口径必须披露，不能让人误读 |
| 本节上面那条 | 图注只写主体，一行，别写图上自明的 |

两条都要满足时，容易把口径说明塞进图题，写成这种句子（反例）：

```
图 1：分析流程图；图中结果框标注的结果时长为 N=320、Δt=60 s 对照档，
       与正文主档的 57.1661 h 与 50.8238 h 不同档
图 4：问题 1 的温度场与水分浓度场：1800 s 时表面 36.79 °C、中心 33.58 °C
图 fig_q4_effects：问题 3 与问题 4 的时长对比，同为 N=320、Δt=60 s 档；
       第四档 72 h 内未达标，未入图
```

正确口径（两边都满足，不靠图题）：

```
图 1：分析流程图
图 4：问题 1 的温度场与水分浓度场
图 fig_q4_effects：问题 3 与问题 4 的时长对比
```

- **口径怎么披露**：写进图内标注（图里那条 `主档 / 对照` 文字改成实际档位，那是 ⑦ 的产物）
  或正文那一句（例如"图 4 的读数为 1800 s 时刻"）。**不写进图题**。
- **读数怎么给**：正文里给（"1800 s 时表面 36.79 °C、中心 33.58 °C，见图 4"）。
- **机械判据**：`python lib/web/check_skeleton.py` 会拦 —— 图题出现 `；`、出现 ≥2 处数字、
  或去命令后超过 40 字，一律报错并指出该挪去哪。交稿前跑一遍，别等 ⑨ 收尾/⑭ 打回。
- **门禁的判词也不许反过来要求**："把档位/读数写进图题以便区分"这种 `fix` 是错的 ——
  要披露就按上面两条走（图内标注或正文）。判词给的是要求，不是范文，落地措辞服从本节。

同构的两张表要并排（参考件里的同构表即如此）。

判据不是窄，而是列结构与行数完全相同 —— 典型就是同构的两张表（同一批时刻 / 同一批位置）：
只是数值与单位不同，读起来是同一张网格的两种量。
各占一个浮动体是白占约一页高度（把 4 对全拆开，足以把正文顶到超页）。

```latex
\begin{table}[htbp]
  \centering
  \begin{papertablehalf}{表 2\quad 30 分钟内样品的温度（单位：$^\circ$C）}
    \begin{tabular}{cccccc} ... \end{tabular}
  \end{papertablehalf}\hfill
  \begin{papertablehalf}{表 3\quad 30 分钟内样品的浓度（单位：kg/kg）}
    \begin{tabular}{cccccc} ... \end{tabular}
  \end{papertablehalf}
\end{table}
```

两半装在同一个 `table` 里、各自独立编号、各自有表题；表体直接写在环境里
（不像 `\paperfigurepair` 那样当参数传 —— 并排表的表头常是 `\multirow` + `\cmidrule`
的两行结构，塞进宏参数既难写又易错）。**列结构或行数不同的表不要并排**（会挤）——
参考件的「主要结果表 + 浓度表」列格式不同，就是分开排的。
这条由 `python lib/web/check_skeleton.py` 机械核。

**不要在每个 section 里手工 `\vspace` 调间距** —— 正文所有东西的间距、距离上下行、
大小必须一样，这条由 `preamble.tex` 机械保证；手工调一处就破坏一处。真需要调，交 format。

论文中的所有数值图表结论必须来自 `reports/RESULTS_REPORT.md` 或 `figures/*`。不得编造、估算或使用不同的四舍五入方式。

**经验结论必须对照最终代码输出（防"旧假设当事实抄"）**：凡论文里写的是"由代码/数据算出才知道"的结论——如某配对可行/不可行、某窗口有/无、某组能/不能达到某阈值、谁更优——在动笔前必须**对照 `code/outputs/*.json` 或 `RESULTS_REPORT.md` 的实际结果**核实，并只按最终结果写。**不得沿用建模报告（2Modeling-design）里建模前阶段的"可能/推测/预期"句作为已定事实**；建模报告中的假设性表述若被代码结果推翻或更新，论文必须写更新后的结论（或改写为"经求解确认"），必要时删除过时推测。写完后抽查几处此类"由算才知"的断言与 outputs 一致。

**中心公式必须来自 ⑤ 已认证的实现契约（防"论文写了一个代码没实现的式子"）**：定稿前读 `reports/IMPLEMENTATION_CONTRACT.json` 与 `reports/IMPLEMENTATION_AUDIT.json`，逐条把论文里的中心公式/选择规则与 `verdict=PASS` 的契约项对齐（`statement`/`invariant`/`space`/`scope`）。认证为 FAIL/UNVERIFIED 的条目**不得**写成已成立结论；论文想写一个与认证代码不同的公式，先写 `reports/HANDBACK_REQUEST.md` 回 `audit` 或 `analysis`，不要自创“论文里好看”的式子。⑩ 会按这张对照表检查；论文写错由 ⑩ 判 NEED_REPAIR 回 ⑨，不会替你重算代码。
