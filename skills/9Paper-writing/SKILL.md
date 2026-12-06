---
name: 9Paper-writing
description: "论文撰写阶段（LaTeX/xelatex）：根据 ANALYSIS_MODELING_REPORT.md、RESULTS_REPORT.md 与 figures/*.pdf 选择模板、组织章节并插入图表；收尾产出提交清单、末页支撑材料清单表、运行说明.md、AI工具使用详情.pdf。14Layout-and-format 负责对账与版式修补。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 竞赛论文撰写（LaTeX）

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

本 skill 承接 `4Coding-and-computation` 和 `7Route-diagram`。前序阶段只提供真实数据、图表 PDF 和记录文件；本阶段负责选择比赛模板、组织论文结构，并决定每张图表放入哪个章节。

论文一律用 LaTeX（xelatex）排版，语法与排版要点参考本文件末尾的「LaTeX 写作要点」小节。

> **示例边界**：本 SKILL 里的具体题号、图 id、数值与物理量都是示例，规则以「抽象要求」为准；换题时按本题重写，**不要照抄上一份论文的题号、图 id、数值或物理量**。标了「示例（2026A，仅示意）」的段落只作示意，不作通用要求。

## 速查：环节 / 输入 / 产物 / 检查命令 / 失败归属

| 环节 | 核心输入 | 本阶段产物 | 必跑检查命令 | 失败归属 |
|---|---|---|---|---|
| 1. 模板与结构装配 | `reports/INTAKE.json`、`ANALYSIS_MODELING_REPORT.md`、`TASK_CONTRACT.json` | `paper/paper-structure.tex`、`paper/structure.json`、`paper/code-listings.tex`（APMCM） | `python -m lib.paper_structure assemble/check` | 结构或 `problem_count` 错由 **⑨ 修输入重装配**；不手改生成物 |
| 2. 英文计划与术语 | `CLAIMS.json`、`DATA_MANIFEST.json`、`PAPER_TERMS.json` | `reports/PAPER_CONTENT_PLAN.json`、`reports/PAPER_TERMS.json` | `python -m lib.paper_content scaffold/terms/check --root . --stage write` | 未解析术语或计划未 `final` 由 **⑨ 补齐** |
| 3. 写作与图表/骨架 | `RESULTS_REPORT.md`、`FIGURE_PLAN.md`、`IMPLEMENTATION_AUDIT.json`、`INNOVATION_*.json` | `reports/WRITING_PLAN.md`、`paper/sections/*.tex`、`paper/blocks/*.tex`、`reports/INNOVATION_PAPER.json` | `check_skeleton.py --stage write`、`check_figure_plan.py --stage write`、`check_innovation.py --stage write`、`lib.result_contract audit --rendered`、`lib.problem_contract --stage write` | 骨架/用词/图计划/台账漏记由 **⑨ 就地修**；上游数值错写 `HANDBACK` |
| 4. 摘要与写后审稿 | 正文全稿、`results/registry.json`、`config/publication.json` | `paper/blocks/abstract.tex` 或 `summary.tex`、`reports/PAPER_QA_REVIEW.md`、`reports/CITATION_CHECK.md` | `python -m lib.publication map`、`python -m lib.publication report` | 摘要填充率 `< hard` 由 **⑨ 补实质内容** |
| 5. 交付层收尾 | 全部提交文件、`reports/AI_TOOL_USAGE.json` | `reports/SUBMISSION_MANIFEST.json`、`paper/sections/A1_materials.tex`、`运行说明.md`、`paper/ai_tools/*.pdf` | `python -m lib.delivery precheck --groups manifest,items,required,checklist` | 清单/末页表不一致由 **⑨ 修**；版式溢出交 **⑭** |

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


## 工作流

### 步骤 0：确认排版引擎

本阶段一律使用 LaTeX（xelatex） 排版，不做引擎选择，不重复确认。若与用户当前明确要求冲突，以用户要求为准并说明原因。

模板族与编译方式：使用 `templates/<lang>/<竞赛>-latex/main.tex`，xelatex 编译（中文和英文均需跑两遍解决交叉引用），编译命令 `xelatex -interaction=nonstopmode main.tex`（执行两次）。

**后续步骤中的所有代码示例、文件扩展名、图片插入语法一律使用 LaTeX 版本。**

### 步骤 1：选择语言和模板


MCM/ICM/COMAP 一律使用英文（赛事强制，用户要求中文时应说明并拒绝改语言）；所有中文竞赛使用中文。

模板键：

```text
全国赛/国赛/CUMCM -> zh/cumcm-latex
其他中文赛事       -> zh/cumcm-latex（中文默认族）
亚太杯/APMCM      -> en/apmcm-latex（英文）
MCM/ICM/COMAP     -> en/mcm-latex（英文）
```

### 步骤 2：准备模板

用以下命令检查捆绑模板是否可访问（`SKILL_DIR` 为本 skill 所在目录）：

```bash
TEMPLATE="en/apmcm-latex"   # 用步骤 1 选定的模板键，如 zh/cumcm-latex / en/apmcm-latex / en/mcm-latex
ls "$SKILL_DIR/templates/$TEMPLATE/main.tex" 2>/dev/null && echo "OK" || echo "MISSING"
```

- **文件存在（OK）**：按模板族准备工程。

  **中文族（CUMCM）**：建正文 + 独立附录两个工程——
  ```bash
  # ① 正文工程
  cp -r "$SKILL_DIR/templates/zh/cumcm-latex/." paper/
  cp -r "$SKILL_DIR/templates/_base" paper/_base        # 别漏这行，否则 main.tex 编译不了
  rm -rf paper/appendix                                 # 附录工程不属于正文工程
  # ② 附录工程（独立编译成 附录A.pdf）
  mkdir -p paper_appendix
  cp -r "$SKILL_DIR/templates/zh/cumcm-latex/appendix/." paper_appendix/
  cp -r "$SKILL_DIR/templates/_base" paper_appendix/_base
  cp paper/references.tex paper_appendix/ 2>/dev/null || true   # 附录里也要引文献时用
  ```

  **英文族（APMCM / MCM）**：只有一个正文工程；`en/base/` 随族复制——
  ```bash
  # 以 APMCM 为例；MCM 把 en/apmcm-latex 换成 en/mcm-latex
  cp -r "$SKILL_DIR/templates/en/apmcm-latex/." paper/
  cp -r "$SKILL_DIR/templates/en/base" paper/base
  rm -rf paper/appendix                                 # 默认附录已在主 PDF 内
  # APMCM 的签字 Control Sheet 由用户自行找表、签字和上传；
  # MCM 的 AI 报告在论文末尾
  # APMCM 默认在正文 PDF 末尾启用 appendix 角色，顺序固定为
  #   A.1 Interactive Demo（demo 截图）→ A.2 补充图 → A.3 补充表
  #   → A.4 Software and Source Code（软件/入口/源码位置）→ A.5 Source Code Listings；
  # 只有显式关闭 appendix 角色、并把 publication.require_appendix 改成 false 后，
  # 才改走独立 appendix 工程：
  #   mkdir -p paper_appendix
  #   cp -r "$SKILL_DIR/templates/en/apmcm-latex/appendix/." paper_appendix/
  #   cp -r "$SKILL_DIR/templates/en/base" paper_appendix/base
  #   附录图若有：cp -r paper/figures paper_appendix/figures
  #   cd paper_appendix && xelatex main.tex && xelatex main.tex
  # 二选一：默认附录进主 PDF；另编 paper_appendix 时先关掉 appendix 角色。
  ```
  > CUMCM / APMCM 的提交件根都按用途分组：根目录放论文 PDF（正文、`附录A.pdf`
  > 与 AI 使用说明）和 `其余文件/`；代码、结果、`figures/data/`、`demo.html`、
  > `运行说明.md` 进 `支撑材料/`，题目原始附件/数据进 `原始数据/`。用户从
  > `支撑材料/` 选择文件打 `fj.zip` 包；Control Sheet 由用户自行找表、签字并上传。
  > 英文 MCM 只提交一个 PDF（含 Summary/TOC/参考文献/附录，AI 报告在 25 页后）。
  模板族按步骤 1 的映射选择，不要因为目录名不匹配就走重建分支。
- **文件不存在（MISSING）**：说明 skill 未完整安装或在沙箱中，此时按同一个 `TEMPLATE` 的
  `roles.json` / `sections/` 结构重建最小可编译 LaTeX 框架，并在 `paper/` 内注明重建来源；
  不要默认退回 CUMCM 结构。

> **复制语义（P1）**：上面是**首次初始化**的整目录复制。重跑 ⑨ 时
> `paper/main.tex`（⑭ 的稳定外壳）与 `paper/_base/` 或 `paper/base/` 已存在就**不要覆盖**——
> 只重新生成结构文件并写内容；模板源更新由 ⑭ 显式刷新。要覆盖 `sections/`/`blocks/`
> 里的旧内容先归档到 `_tmp/`。

复制完先空跑一次编译（CUMCM 两个工程；英文一个 `paper/`，有 `paper_appendix/` 再编），
确认模板层是好的再开始写正文：

```bash
cd paper && xelatex -interaction=nonstopmode main.tex && xelatex -interaction=nonstopmode main.tex
```

编译不过说明 `_base/` 没复制全或本机缺字体 —— 那是环境问题，别开始写论文。
自检：`paper/blocks/` 与 `paper/paper-structure.tex` 必须存在（模板族自带）；缺一是复制不完整。

### 步骤 2.5：生成论文结构（角色化，必须在写正文前）

复制模板后、步骤 3/4 之前运行：

```bash
python -m lib.paper_structure assemble --root . --template <模板族> --out paper
# 例：--template zh/cumcm-latex / en/apmcm-latex / en/mcm-latex
```

- 输入：所选模板的 `roles.json`、模板默认 `structure.default.json`、
  `reports/INTAKE.json`、`reports/ANALYSIS_MODELING_REPORT.md`；
- 输出：`paper/paper-structure.tex`（角色顺序）与 `paper/structure.json`（启用角色、顺序、N、页标记、交付物）；
- 英文题面的 `TASK_CONTRACT.requirements[].paper_document` 有声明时，根据
  [指定文书与物理页](../../docs/PUBLICATION.md#指定文书与物理页) 启用 `letter` 并装配，再做内容计划。
- **题面没有分问时，`problem_count` 以 ② 建模设计在 `ANALYSIS_MODELING_REPORT.md §子问题` 的记录为准**；
  `INTAKE.json` 的读数是审计字段，不强行决定论文问数；
- 生成物**不许手改**；`paper/main.tex` 是 ⑭ 的稳定外壳，不要改；
- 装配后跑 `python -m lib.paper_structure check --root . --out paper`，确认
  `paper-structure.tex` / `structure.json` 与生成时同源；失败不要手改，修输入后重新装配；
- 失败（例如 `problem_count` 无法确定，退出码 5）就停下修输入，**不要猜 N**。

### 步骤 3：构建图表规划与图面预算

在写正文各节之前，根据 `figures/*.pdf`、`reports/RESULTS_REPORT.md`，以及
**`reports/FIGURE_PLAN.md`**（⑦ 定稿的图计划）构建图表规划。`FIGURE_PLAN.md` 是
「哪张图放正文、哪张放附录、哪张已被主图/figure_map 吸收」的唯一依据；没有它或它与
`figures/manifest.json` 对不上，先写 `reports/HANDBACK_REQUEST.md` 交回 ⑦，不要自己猜。

先把图计划读成三组：

```text
正文必插 (body_must=true) : fig_roadmap + 每一问的主图 + 题意/几何/流程示意图
可选图   (body_must=false): 支撑图、全量/细节图、备选编码；正文或附录都可以
被吸收   (absorbed_by≠—) : 不单独插入；claim 由承载它的主图或合成图负责
```

`placement` 只是 ⑦ 给的**推荐位置**，不是硬约束：`placement=appendix` 的可选图如果
正文需要，可以放正文；`placement=body` 的可选图如果版面紧，也可以进附录。**唯一的硬规则是
`body_must=true` 必须进正文、绝不能进附录**；同一张图不能正文和附录各放一次。

在 `reports/WRITING_PLAN.md` 里写一张「图面预算」表：

```text
| 图 id | 正文/附录 | 章节 | 尺寸 W×H mm | 图面 mm² | 正文承载 | 备注 |
```

**`正文承载` 是每张附录图的必填项**（正文图可写 `—`）：它回答“这张图的结论在正文哪里”。四种写法：

- `正文句：<章节>｜<正文原句>`：正文里逐字存在这句话；最稳，限制性结论必须用这种。
- `正文图：<正文图 id>`：同一 claim 已由正文图承载（且该图确实插在正文）。
- `正文表：<表号/章节>`：同一 claim 已由正文表承载。
- `细节补充：<章节>`：只是细节/备选编码，正文已有主结论；**不能用于限制性结论**。

“限制性结论”指 claim 含 `不能把/不能当作/不能作为/不能宣称/不能据此/不能作/不足/方向相反/未达/失效/不可识别/不成立/负结果/代价/偏离/未通过/失败`
之一（不收泛化的“不能”，如“预测值不能超过 6”是方法约束）。这类结论**不能只放附录**：必须在正文补一句，并把那句话逐字写进 `正文句`；否则读者不翻附录
就看不到这个限制。普通细节图写 `细节补充：5.2.4` 即可，不强制搬进正文。
`check_figure_plan.py --stage write` 会校验这一列（附录图缺列/缺承载/引文在正文找不到都会 FAIL）。

并给出两行汇总：

- **正文图面** = 你实际决定放正文、且 `absorbed_by=—` 的图的 `W×H` 之和；按当前模板
  实际版心折算成页数（CUMCM 163.2×259.3 mm；英文模板按 `figure_width_mm` 与实际版心，
  图注、上下留白另计）。
- **正文可用文字页** = `paper/structure.json.publication` 的 `max_counted_pages` 减去
  policy 计入的前置页（CUMCM 摘要 1 页；APMCM Summary/Contents 不计；MCM 计入）再减
  正文图面页数。先扣图，再分配文字额度；不要把上限全算成文字。

规则：

- `body_must=true` 的图必须在正文；`absorbed_by` 非 `—` 的 spec 不单独插入，不要为它
  生成 `\paperfigure`。可选图放正文用 `\paperfigure`，放附录用 `\appfigure`，
  但不要两边都放。
- 每张附录图必须在 `正文承载` 里留痕；claim 含限制性结论时，`正文承载` 必须是
  `正文句：<章节>｜<正文原句>`，不能是 `细节补充`。不要求每张附录图都搬进正文。
- 正文图面不够/太空时，**不要**为了凑面积把附录图硬搬回正文，也不要拆回重复图；
  正文页数明显低于当前 policy 的可用额度时补实质内容（建模过程、求解细节、结果分析、
  对照与检验、局限），不是补装饰图。
- 正文图面过密（超过约 5–6 页）时，先把 `body_must=false` 的可选图迁到附录（保留
  `body_must=true` 的主图），再考虑删逐字重复段落；`body_must=true` 永远不迁。
- **正文插完图之后**（不要在本步骤刚写计划时）跑
  `python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage write`；
  它会把「body_must 图没进正文/进了附录」「同一张图两边都有」「被吸收的 spec 又单独出现」
  以及「附录图缺 `正文承载` / 限制性结论没有正文原句」逐条列出来；可选图的正文/附录归属本身不判错。

```text
图表规划（示例，按本题实际填）
fig_roadmap.pdf  -> 「问题重述」之后、「问题分析」之前（= 图 1，整栏，全文唯一大图）
其余非数据图      -> 半栏以内，挨着它讲的那节（两张同构的并排放；第五类物理立体图按 180 mm 多视角，例外）
结果图           -> 对应的结果节
补充/细节图       -> 附录 A，用 \appfigure，不占正文计页额度
```

图 1 的位置是硬要求。参考件 `1_restatement.tex` 第 40 行就是这句，
**照它写**：

```latex
\paperfigure[0.85\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}
```

排在问题重述之后、问题分析之前（即 `1_restatement.tex` 末尾），图注就叫分析流程图。
栏宽别小于 0.85 —— 放错有两种形态：一是整张漏掉，二是塞进 `2_analysis.tex`
且缩到 `0.7\textwidth`，一张 954×1297 的竖版大图缩到七成栏宽，节点字就糊了。

它是全文唯一的“总览大图”。其余流程图/结构图/示意图半栏以内；**第五类物理立体图
`fig_geometry_<part>` 例外**：按 `skills/7Route-diagram/references/physical-3d.md` 的物理立体图
口径每张 180 mm 设计画布、多视角，正文按 `\textwidth`（163.2 mm）置入并确认字号仍可读，
不算“第二张总览大图”。配色可沿用图 1 的
同一套语义色（低饱和、灰度可读，见 `7Route-diagram`）；
看图的人只需要一个"总览"，第二个大图只会稀释它。

两张同构的图并排放（像并排表一样）—— 参考件通篇如此，`\paperfigurepair` 用了五处
（`5_problem1` 的剖面与解析对照、`6_problem2` 的干燥曲线与剖面、`7_problem3` 的阈值穿越、
`8_problem4` 的动域几何），`\paperfigurepairw` 一处在 `7_problem3`。别各发一张整栏的，
那会白占一页高度（与表的并排同一条道理）。

特别地：数值解 / 级数解对照要拆成并排的两块，别把两个解法的四个时刻共 8 条线
塞进一张 —— 8 条线的图例会挤成"数值解 t₁ 级数解 t₁"这样连在一起读不出来。
参考件的写法是
`\paperfigurepair{q1_analytic_a}{数值解与圆柱扩散级数解的剖面对照}{…}`。

LaTeX 图片路径相对于编译工作目录：在 paper/ 内编译 main.tex 时，即使图片代码位于 sections/ 中，也使用 ../figures/xxx.pdf。

图片插入（**用宏，不要手写 `figure` 环境** —— format 阶段会核对）：

```latex
\paperfigure[0.85\textwidth]{fig_example}{问题一预测误差分布}{fig_example}
```

图内文字与图注都使用模板语言（同一 `reports/FIGURE_CONTEXT.json` 的 `language`；英文模板英文，中文模板中文）。

### 步骤 4：撰写各节

在对应小节写清每问主方法，让读者从正文复述「给定什么 → 按什么规则 → 得到什么」。
按②已确认的模型分支和⑤认证证据落笔。选择或判定时给出实际分值含义、比较方向与影响答案的边界或并列条件。
有优化时写出实际目标和可行条件。估计或推演时写明决定输出的拟合准则、控制关系或输入输出变换。
共用方法可以引用正文已有的小节，再交代本问的差异。影响主结论的数据处理在方法或表注交代实测计数与判定依据。

**结论落地决策卡（推荐/决策/优化/预测/判定类题必备，竞赛加分项）**：凡某子问题给出了"方案/时点/阈值/分组/推荐/判定"等可执行结论，就在该问题节末尾（或 `7_evaluation` 的"推广"处）用一张速查决策卡（表格式，条件/输入 → 建议/输出）把结论浓缩成可直接操作的一张卡，让评委一眼看到"结论能直接用"。通用按题型对应：推荐/分组类给"条件→分组/时点/方案"，判定/分类类给"输入→判定/转介"，优化类给"约束→最优解"。决策卡必须只引用正文已给出的数值，不新增结论；它是"落地展示"而非"新的分析"。若本题结论天然不是"条件→建议"式的（如纯机理推导、纯证明题），可略去，但须在写作记录里说明原因。

**以下章节文件名一律使用 `.tex` 扩展名。** 例如 `1_restatement.tex`。

> **`templates/<语言>/<族名>/sections/*.tex` 是「骨架」，不是「参考」。**
> `\section{}` / `\subsection{}` / `\subsubsection{}` 的名称、层级、顺序都是给定的 ——
> 你只能往它们里面填正文，**不得新增、删除、改名、换顺序**。唯一例外是创新点小节的标题
> （三问为 2.4、四问为 2.5）：按台账三选一（本文主要创新点 / 模型特点与关键处理 /
> 本文主要创新点与模型特点），见下表。
> 骨架注释里写的「每个问题的分析 ≤ 3 行、全节 ≤ 一页半」「条数 3--5 条（最多 5 条），每条不长」
> 一律是硬约束，不是建议。
> **英文模板**不套 2.4/2.5：创新点标题用 `Model Features and Key Treatments`，标签用
> `\textbf{Key Treatment X:}`；`check_innovation` 按 `paper/structure.json.language` 选
> 英文标题/标记，不再要求 CUMCM 的 2.x 小节编号。
>
> 骨架给定的结构如下，一律照办：
>
> | 节 | 骨架给定（除创新点小节标题外不得改动） |
> |---|---|
> | 二、问题分析 | 问题一/二/三的分析 + 创新点小节（三问为 2.4、四问为 2.5；标题按台账三选一：本文主要创新点 / 模型特点与关键处理 / 本文主要创新点与模型特点） |
> | 三、模型假设 | **3–5 条（最多 5 条）**、每条不长 |
> | 五、模型建立与求解 | 5.1 = 问题一（具体分析/模型准备/模型建立/模型求解） |
> | 六、模型检验与分析 | 误差分析 / 灵敏度分析 |
> | 七、模型的评价与推广 | 优点 / 缺点 / 改进与推广 |
>
> **有内容放不进骨架时，把它并进骨架已有的小节，而不是另开一节。** 例：四问共用的控制方程
> 进 5.1.3 模型建立（问题一里写全），5.2.3/5.3.3/5.4.3 只写「沿用 5.1 的控制方程，仅 X 不同」；
> 而「四问共用同一套框架」这件事本身是创新点，放创新点小节（三问为 2.4、四问为 2.5；标题按台账三选一）
> （每条 **3~5 行**（参考件 4~5 行）、按 `INNOVATION_LEDGER.json` 写「基线 → 干预 → 实测 delta」并引一个
> 带单位的关键数字 —— 不是每条一句，那只有 2 行、撑不起这一节；只写台账里
> `adopted + passed + audit PASS` 的项，篇幅与判据见下面「二、问题分析 的篇幅」那段）。
>
> **二、问题分析 的篇幅：全节 ≤ 一页半，每个问题的分析 ≤ 3 行，每条创新点/关键处理 ≤ 5 行。**
> 这一节是全篇最容易写胖的地方 —— 四问分析各写成 400+ 字、加创新点就到 2205 字
> = **2.23 页**，是所有机械检查都不拦的那一类超限。
> 标尺是参考件 `基于变物性耦合传热传质与动域模型的.pdf`：它的 2.1~2.4 **各占 2~3 行**、
> 创新点**每条 4~5 行**、全节 **1.23 页**。
> 硬指标（本模板排版下 **1 行 ≈ 38 字**、**1 页 ≈ 989 字**、**一页半 ≈ 1480 字**）：
> · 每个「问题N的分析」 **≤ 3 行（≈114 字）**；
> · 每条「创新点X：」 **3~5 行（≈114~190 字）** —— 比问题分析长是对的：它要写
>   「做了什么 + 带来什么实质改进」，并引一个关键数字当证据（参考件每条都带一个）；
>   逐条量，不合并算（三条各 5 行合起来 15 行是正确写法）。
> **下限同样是硬的，别只写一句**：只写一句时所有上限都满足，于是"按新要求重写过"
>     与"把上一版原样拿来用"在机械上分不出来 —— 重跑几遍都发现不了。参考件每条 4~5 行。
>   参考件是 3 条（每条 ≈178 字）；4 条时全节约 1215 字 ≈ 1.23 页，仍在一页半以内
>   所以 **4~5 条也放得下，不必为省页数把每条压成一句**。
> · 全节 **≤ 1480 字（一页半）**，1250 字以上开始提醒。
> `python lib/web/check_skeleton.py` 会逐条核，并列出分节明细。
> **「一个数字都不写」只约束「问题N的分析」** —— 特征时间、下降百分比、倍数、量级、
> 参数明细全是结果，归第五节求解与第六节检验；写在那里既超页、又和后面重复。
> 这里只回答三件事：这一问要什么、难在哪（与其它问不同的那一处）、走什么路线。
> —— 注意 5.1 会因此变长，模板明写「**问题一不要写得特别特别长**」：只放方程与条件，
> 推导细节与实现陷阱留给 5.1.4 模型求解或第六节。
>
> **模型假设的样式**：**最多 5 条**；每条一句话
> （假设什么 + 一句依据/放宽影响），**40–70 字为宜、200 字判超**。敏感性数字、量级论证
> **不进假设节**，移到第六节检验与讨论。
>
> **排面四条（参照 `框架模板.pdf` 第 3 页「三、模型假设」，模板已按此写、照抄即可）**：
> ① 标题下先写一句引入语「为了适当地对模型进行合理简化，本文给出如下假设：」再出列表；
>    这句顶格（以 `\noindent` 开头）；
> ② 条目编号用 「假设一：/假设二：…」（中文数字），标签与冒号加粗（与「优点一：」同款），**不要项目符号**
>    （不许写成「• 假设 1」）—— 模板写的是
>    `\begin{enumerate}[label=\textbf{假设\chinese{enumi}：}]`；
> ③ 标签缩进两格、折行顶格（与正文段落同款，不是悬挂缩进）—— 缩进由 `_base/preamble.tex`
>    的全局 `\setlist[enumerate,1]` 保证（`leftmargin=0pt,itemindent=2em,labelsep=0.5em`）；
> ④ 条目之间不加空距（与正文段落一致）—— 全局 `\setlist` 已把 itemsep/parsep 清零，
>    不要自己写 `\vspace`，也不要写成「每条形如独立段落」。
>    参考件量得：引入句 x0=94.9、条目 x0=102.7、折行 x0=88.9、条目间距 19.8pt（= 正文行距）。

**各模板的章节文件名一律以 `roles.json` 的角色映射和 `paper/paper-structure.tex` 为准**；复制模板后照角色表建节即可，不必背清单。两个常用示例：

- 国赛（`zh/cumcm-latex`）正文工程：`1_restatement` `2_analysis` `3_assumptions` `4_symbols` `5_problem1…` `6_check` `7_evaluation` `A1_materials`
- 国赛附录工程（`zh/cumcm-latex/appendix/`）：只有 `A_appendix`，复制到 `paper_appendix/` 后单独编译成 `附录A.pdf`

> 两个工程、两个 PDF。正文末页是「支撑材料清单」表（`A1_materials`，**由本阶段收尾生成** —— 见「交付层」节；⑭ 排版对其对账与版式修补）；
> 详细的补充推导/图表进附录工程；论文只排补充材料，代码以散装 `.py` 提交，在清单表里逐项登记。
- 其他中文赛事：当前复用 `zh/cumcm-latex`；新增族后以自己的 `roles.json` / `paper-structure.tex` 为准
- 英文 APMCM/MCM：各自使用 `en/apmcm-latex` / `en/mcm-latex`，共享 `en/base/`；只有一个正文工程
- APMCM 默认在正文 PDF 末尾启用附录且不限页；只有显式关掉
  appendix 角色时才另编 `paper_appendix/main.pdf`，在根目录生成 `附录A.pdf`；
  MCM 附录计入 25 页，AI 报告在 25 页之后另起节。
  APMCM 附录顺序固定：**A.1 Interactive Demo**（demo 首屏截图在前）→
  **A.2 Supplementary Figures** → **A.3 Supplementary Tables** →
  **A.4 Software and Source Code**（软件名/版本、运行入口、源码位置）→
  **A.5 Source Code Listings**（全部实际源码）；模板 `sections/A1_appendix.tex` 已按此排好。
  APMCM 附录附全部实际源码（源码范围就是 `code/**/*.py`）。第 2.5 步的
  `assemble` 从 `code/**/*.py` 生成 `paper/code-listings.tex`，`A1_appendix.tex` 用
  `\input{code-listings.tex}` 引入；改代码后重跑
  `python -m lib.paper_structure code-listings --root . --out paper` 重新生成。
  每条 listing 自带用途说明和 `caption`，生成官方式的 `Listing N: ...`；代码注释和
  docstring 在 APMCM 英文模板中用英文，避免 `\lstinputlisting` 缺字。

子问题数不同时按 `ANALYSIS_MODELING_REPORT.md` 的子问题数量增删 `5_problemN` 节（本段第 5 章内，编号 `5.x`）。

**正文写作应使用连贯的学术段落。避免在最终论文中出现工作流内部名称，如 `reports/`、`figures/` 或 `CLAUDE.md`。**

**写作用词规范（防"软件工程/harness 术语"泄漏，必读）**：论文必须读起来是大学生数学建模竞赛论文，不是软件工程报告或流水线说明。下列 harness/内部流程概念**不得原样出现**，一律换成学术用语：

| 禁用（harness 词） | 换成（学术表达） |
|---|---|
| 速查卡 / 决策卡 | 查用表 / 结果汇总表 / 方案速查表 |
| 审计 / 门禁 / 关卡 / 回执 | 复核 / 验证 / 检验 / 讨论 |
| 交付 / 输出契约 / 交付口径 | 输出 / 给出 / 提交结果 / 计算约定 |
| 口径 | 定义 / 约定 / 统计口径（仅统计语境用"口径"） |
| 主口径 | 主方案 / 主判定条件 |
| 红线 / 底线条款 / 降级放行 / 披露项 | 限制条件 / 需注意点 / 如实说明 |
| 判据 / 门槛（含软/硬判据） | 判定条件 / 参考线 / 阈值 |
| 判合规 / 缺陷合规 / 检出限合规 | 判定是否合格 / 缺陷约束满足情况 / 缺陷不恶化 / 检出限达标（“合规”仅限法律、监管语境） |
| 不合规 | 不满足绝对阈值 / 已超阈 |
| 套绝对阈值 / 不套绝对阈值判合规 | 按绝对阈值 / 以绝对阈值为标准 / 不以绝对阈值判定是否合格 |
| 预注册 / 预先声明 | 预设 / 事先设定 |
| 同源 | 由同一套计算得到 / 一致 |
| 附件清单 / 空白模板 / 已填写 / 标准化评分表 / 主表 / 阈值表 / 数据说明 | 删；只写建模输入与影响（数据只给…） |
| 阶段 / 链 / 编排 / 工作流 / 会话 | （不要出现——直接写"问题一…问题五"） |
| RESULT_AUDIT_REPORT / REVIEW_REPORT 等内部文件名 | 已核验 / 见复核记录（不点名内部文件） |

**括号自检（定稿前必做）：括号只有重要才要，解释性质的一律不要**。

**唯一判据**：把括号连同内容一并删掉，若句子仍然成立、且不产生歧义 → 就该删。
除「括号只装两类东西」已允许的**数字/误差**与**附录引用**外，只有**单位/缩写**可以进括号
（`（kg/m$^3$）`、`（MSE）`、`（无量纲）`）；**首次定义写进正文**（“均方误差 MSE”），
不要写成 `（均方误差）`。其余一切 —— 解释、补充、限定、对比、点名、换算、举例、免责 —— 都不是。

| 不要这样（注水） | 改成 |
|---|---|
| 800 档（交付档） | 删「（交付档）」—— 档位含义在表注或首次出现处说一次 |
| 预测与实算之差仅 0.026%（该线性化只在 ±0.001 kg/kg 尺度上成立） | 限定若影响结论，写成正文独立一句；不影响就删。括号里塞限定 = 让评委替你判断要不要信 |
| 穿越阈值（而非相切） | 「穿越阈值」已经说了是穿越不是相切 —— 删 |
| 2.93×10⁻⁷（问题三）与 5.17×10⁻⁷（问题四） | 上下文已说明是哪一问 —— 删；或两值并进同一张表 |
| 方向一致（一律更快） | 同一件事的两种说法，留一个 |
| 某阶段（0$\sim$T） | 时间区间在数据/符号节给一次，之后提到该阶段不必重挂 |
| 某过程（一般持续若干天） | 删 —— 题面原话不重复；复述题面要判返修 |
| 所需时间（单位：h） | 列头写 `$t$ / h`（标准量/单位写法），不另起括号加「单位：」 |
| 距离网格的浓度（末列为当前表面值） | 表注一句写清；列头只留名称 + 单位 |
| 57.1620 h（2.38 天） | 只留一个单位；全文统一，不在正文里随手换算 |

四条硬判据：**① 括号里不出现「问题一/二/三/四」（上下文已说明）；② 不出现「单位：」**
（改用 `量 / 单位` 的标准写法）；③ 同一数字不在括号里再换算一遍（"X h（Y 天）"）；
**④ 括号里不出现「而非…」「一律…」「只在…成立」「…档」这类补充/限定/对比小句**。
另外 —— **不得复述题面已给的条件**（"一般持续 2~3 天"是题面原话），那是「问题重述」的活。

**别用"改成正文一句"当作偷懒的出口**：限定条件与免责话术的默认处置是删，
只有它真的会改变读者对结论的信任度时才升格为正文句子 —— 否则正文也会被注水。

自检：`grep -n '（[^）]*(而非|一律|只在|档|单位：)[^）]*）' paper/sections/*.tex` 应零命中；
再通读一遍，凡不属于**数字/误差、附录引用、单位或首次定义**的括号，逐个删。

**全文不要引号**：中文论文里**一律不用引号** ——
`"…"`、`“…”`、`` ``…'' ``、直角引号 `「…」` 与 `『…』` 全在内。
要强调概念用粗体或直接写；术语首次出现直接写、不加引号点缀；确需引用原件题名用书名号
（书名号只给真实文献/文件题名，不是强调工具）。例：`「两个阶段的参数有所不同」`
—— 写成 两个阶段的参数有所不同 即可。

交付前扫一遍，两条都该零命中：

```bash
grep -n '["“”]' paper/sections/*.tex
grep -n '[「」『』]' paper/sections/*.tex
```

**写作用词自检（定稿前必做）**：全文扫一遍，若出现 `速查卡|决策卡|审计|门禁|关卡|回执|交付|口径|主口径|判据|门槛|预注册|预先声明|判合规|缺陷合规|不合规|检出限合规|套绝对阈值|红线|降级|编排|工作流|harness|ReAct|SUBMIT|REVIEW` 等词，逐一判断是否属"非学术/内部流程"用法——是则按上表改写；数学/统计天然语境（如"置信区间口径"）可保留。宁可多用"计算得""验证一致""符合预期"，也不要让评委读到像流水线日志的句子。

**数学断言闭环自检（定稿前必做）**：扫全文（含摘要）的 `定理|命题|引理|推论|证明|证明了|严格相同|正交|无偏|恒成立` 字样处，逐条确认同小节内有等式级推导+前提显式+（理想化时）一致余项上界；数值/仿真/图表**不得**充当证明。改法按序：补推导 → 内核正确但字面过强则修复为带修正项与前提的精确命题 → 仅当内核确无可挽救才降级为数值观测并披露。回执给出的替换句/式逐字采纳，禁意译；改后核镜像一致性（命题/图注/摘要/后文/代码回归的斜率·系数·符号·方向·量级同步）。**中心公式再对一遍 `IMPLEMENTATION_CONTRACT.json` + `IMPLEMENTATION_AUDIT.json` 的 PASS 项**：论文写的公式/选择规则必须与 ⑤ 认证的代码/设计一致；不一致的条目按认证代码改写；若认证代码本身不符合设计，写 HANDBACK 回 ④/②，不能把设计句直接搬进论文，也不能把 FAIL/UNVERIFIED 的公式写成已成立结论。完整口径见 norms「证明-措辞契约」。

**方法句先对认证与建议**：写“用了什么估计/选择/验证协议”之前，除 `IMPLEMENTATION_CONTRACT`/
`IMPLEMENTATION_AUDIT` 的 PASS 项外，还要读 `RESULT_AUDIT_REPORT.verdict.json` 的 `advisories`。
论文写的是**实际执行**的协议，不是设计里希望执行的协议；设计句与代码不一致时，按实际实现写，
或在 HANDBACK 里交回 ④/②，不能把设计句直接搬进论文。`report_wording` 里“改设计句”是给 ② 的
建议，不是论文照抄的授权；设计句是否已改，看当前设计文件。

**骨架对账（定稿前必做，一条命令）**：

```bash
python lib/web/check_skeleton.py --stage write   # 标题骨架 + 符号表三列 + 假设条数≤5/有引入语 + 问题分析≤一页半/每问≤3行 + 符号说明无开头总述 + 表并排 + **摘要必要条件与不足叙述核对** + **表格/表题不许解释括号** + **正文不许 \\paragraph 段首标签** + **正文不写代码话语/内部判据/合规口语/附件清单/关键加粗** + **附录图的正文承载**
python -m lib.paper_structure check --root . --out paper   # structure.json / paper-structure.tex 与生成时同源
python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage write   # 图计划 vs 正文/附录放置；body_must 图不能缺；附录图的“正文承载”与限制性结论必须过
```

它逐文件比对 `paper/sections/*.tex` 与模板骨架，报出多了哪个标题、少了哪个、哪个改了名、
顺序哪里不对，并核「模型假设 **3–5 条（最多 5 条）**、每条不长、条目之间无空距」、
「**问题分析全节 ≤ 1480 字（一页半）、每个问题的分析 ≤ 3 行**，并给出分节明细告诉你哪一段最胖」，以及符号表是不是三列（见下）。
不过就改回骨架（把自有结构并进已有小节），不要改骨架 —— 骨架是给定的格式口径，
不是可以商量的默认值。

符号说明表：三列，单位单独成列（照 `4_symbols.tex` 模板写，
它就是参考件 `基于变物性耦合传热传质与动域模型的.pdf` 的形制）。列头依次为
符号 / 含义 / 单位，对齐是左 / 中 / 右：

> **本节不写开头总述段**：
> 标题下直接出表。"除特别说明外，温度用摄氏度…全文所用符号的含义与单位汇总于
> 表 1。"这类总述/元话语一律不写；单位口径若确要交代，写进表注或正文该量出现处，
> 不在这里铺一段。（模板 `4_symbols.tex` 即此种形制，照抄即可。）

```latex
$\rho$        & 湿基密度                 & kg/m$^3$ \\
$c_p,\ k$     & 比热容、热传导系数       & J/(kg$\cdot$K)、W/(m$\cdot$K) \\
$Bi_h,\ Bi_m$ & 传热 Biot 数、传质 Biot 数 & 无量纲 \\
```

三条硬规矩：**① 单位单独成列，不写进含义的括号里** ——
`$\rho$ & 湿基密度（kg/m$^3$）` 是错的，必须拆成两格；
② 含义列只写「是什么」，不写单位、不写公式推导；
③ 无量纲也写明「无量纲」，单位列不留空。一格里有多个量时，含义与单位用顿号逐项对齐。

`ANALYSIS_MODELING_REPORT.md` §符号说明 是四列（符号/含义/单位/备注），照它填时要加工：

- **备注列不进表** —— 有价值的一句并进含义列（如「初始状态量，取题给初值」），
  其余（取证脚本名、口径争论、修订记录）**不进论文**。
- 单位列里的括注不逐行照抄 —— 报告里写的是 `cm（计算用 m）`、`°C（Arrhenius 处用 K）`
  这种「交付单位 + 计算单位」双写法。表内只留实际使用的那个单位（长度用 m、温度用 °C），
  换算约定不单独成段：确要交代的写进表注或正文该量首次出现处（如「温度用摄氏度
  （经验式在求值处换算为开尔文），长度用米」），约定只写一次，后文不再逐处重挂括号。
表用 `longtable`（不作浮动体，否则会漂到下一节
标题后面），表标题放在表外（`表 1\quad 符号说明`）—— 模板里都写好了，照抄骨架别自创。

**写作完整性定稿自检（对照 norms）**：①假设节是否只收"建模约定"、判据口径已移正文、**条数 ≤5**、有引入语、条目之间无空距；②用了元启发/迭代算法的，正文或附录是否给了真实超参与复杂度（抄代码，别写默认值）；③CUMCM 摘要 ≤1 页**且版心填充 ≥ target**（`min_kind_fill.abstract`：当前 `target 0.90 / hard 0.80`，以 `config/publication.json` 为准；量法见步骤 6）、关键词 ≤6 且末行不是寡行；④灵敏度章节是否有 ≥1 张可视化（非纯数字表）；⑤正文/附录表格有无内部代号/阶段名/版本串（对照 `../_references/internal_leak_words.md`）；⑥符号表闭环：正文每个符号都在符号表、符号表每条都在正文出现；⑦定义式复算：凡给出指标定义式（如 gap=(UB−π)/UB），按该式复算表中至少一个数字，不符就改。⑧公式间距三条净空（文字→公式 / 公式→公式 / 公式→文字）抽查 2–3 页，三者应落在同一条带（≈20pt，跨度 ≤3pt）；超了先查"公式前面有没有空行""多个公式是不是写成了多个 equation"（见「公式写法纪律」），而不是去调排版参数。⑨数学断言闭环自检：凡正文出现「定理/命题/引理/推论/证明/恒成立/全局最优/无偏/正交」等强断言，须核对同小节有等式级推导、显式前提与适用边界（或标量采样/误差界证书），禁止拿仿真曲线、图表或局部启发式搜索充当证明，并排查自身结果表是否存在击穿全称量词的局部反例。以上都是写作期就应满足的，不等后续门禁兜底（本阶段收尾自检 / ⑭ 版式）。

### 步骤 5：参考文献

只使用真实存在的参考文献。参考文献写在 `paper/references.tex`。
**References 最多 1 页（所有模板）**：字号跟模板；模板未指定时与正文同字号。
超页时先收紧条目间距，仍超再删低价值条目，直到 1 页。

**全表 8–12 条**（与项目写作口径一致）。超过 12 条就停手：
剩下的引用需求靠合并同类项或改写成本句直接陈述（口径、定义、常识性结论不必逐条给文献），
不要为凑覆盖面加条目、更不要拆条凑数；不足 8 条则说明调研确实不够，回去补真文献（不许补造）。
**每条都必须被正文 `\cite` 引用**，没被引的删掉；正文也不许出现文献表里没有的引用。

**每条带 DOI 或可访问链接**：从 1Literature-orientation 的检索记录继承 DOI/URL，无 DOI 的给期刊/会议官网（含页码），**禁止裸条目**；拿不到可核验信息就删/换，**不许补造 DOI**。写完用 norms「算法可复现细节」核对一遍：凡引了元启发/迭代算法（DE 等），正文或附录是否给了超参与复杂度（从提交代码抄真实值）。

**真实性抽查（本阶段自检）**：非经典、非网址、非标准/规范类条目做 Crossref 抽查（每条 1 次请求）；命中且题名/期刊/年份一致记「已核验 DOI」；解析不到记「待人工核验」，不要凭「标题像定制」自动删；无网络整项跳过并注明。参考文献真实性归本阶段，不再留到 ⑮。

**参考文献表**：

```latex
\begin{thebibliography}{99}
  \bibitem{ref1} 作者. 题名[J]. 期刊名, 年份, 卷(期): 页码.
  \bibitem{ref2} Author. "Title." Journal, year.
\end{thebibliography}
```

正文引用用 `\cite{ref1}` 或 `\cite{ref1,ref2}`。

### 步骤 6：最后撰写摘要或总结

在所有章节完成后撰写中文摘要或英文 Summary Sheet。按主问交代方法及主答案，有认证数值时给出单位与必要条件。只有定性判断或只能识别可行范围时，直接写该结论及其适用边界。

**英文模板（APMCM/MCM）**：摘要写在 `paper/blocks/summary.tex` 的 `Summary` 段里，标题由
`paper/blocks/title.tex` 的 `\papertitle{...}` 提供；Summary 后写 `Keywords:`。英文摘要不套
CUMCM 的 `min_kind_fill.abstract`（0.90/0.80）口径，按所选模板的 publication policy 执行。
在 `PAPER_CONTENT_PLAN` 的 `summary` 里，从每个已审计主问选一条足以回答它的 primary claim，
把实际使用的证据 bundle 写进 `results`。其他 primary claims 留在正文对应段。正文、摘要和文书引用同一
结果 ID，已登记的数使用 `\ResultValue{指标ID}`，并带上基线、样本范围或情景等会改变结论含义的条件。
论文正文、图内文字、表格单元格、图注/表题全部英文；`reports/` 内部报告继续中文。
- **摘要与文书「数值—子集条件—实体」三元强绑定**：进入摘要或独立文书的每条核心数值，必须同时可核对三要素——① **数值与单位**（来自 `RESULTS_REPORT.md` / `results/registry.json`，英文稿用 `\ResultValue{指标ID}`）；② **子集/情景条件**（明确全样本、分组、时间窗或假设情景，不把局部结论写成全集）；③ **对应实体**（明确方案/区域/模型对象，不张冠李戴）；收尾由 `python -m lib.paper_content check --root . --stage write` 校验。
- **独立文书四维分离**（题面 `TASK_CONTRACT.requirements[].paper_document` 要求的 Letter/Memo/Brief/Press Release）：① **受众与语气独立**（按真实决策者/公众/媒体立意，不照搬学术正文推导）；② **行动结论先行**（前两段直接给推荐方案、触发条件与量化收益）；③ **去公式留边界**（不堆砌公式但必须交代阈值、预算/人群范围与执行前提）；④ **物理页锚点守页幅**（用 `fma-doc-<id>-start/end` 标定并守住 `min_pages`/`max_pages`）。跨赛事交付边界展开表见 `references/audience-documents.md`。

**中文模板（CUMCM）**：摘要写在 `paper/blocks/abstract.tex` 的 `\abstractcn{…}` 里（不在 `sections/`，也不在 `main.tex` —— 返修轮次只改 `sections/` 时最容易把摘要整个漏掉）。**写完必须量**：`cd paper && xelatex -interaction=nonstopmode main.tex` 两遍 → `python -m lib.publication report` → 读 `min_kind_fill` 的 `fill` 与 `rows`（`rows` = 还差几行），不够就按行数补实质内容再量一遍，直到 ≥ target（`min_kind_fill.abstract`，当前 `target 0.90 / hard 0.80`）或确认已经写无可写（写无可写时把差值写进 `WRITING_PLAN` 的说明，别默默收工）。

**公式写法纪律 · 第三条**：**多行 display 一律 `gather`，禁止 `equation` 套 `aligned`**：`aligned` 把整块包成一个盒子 ⇒ 公式后的净空被吃到 **−8.4pt**（压下一行正文）；换 `gather` 为 **+13.8pt**，末行再改平（别带 `\frac`）**+19.0pt**。**别按环境名一刀切**（三行的 `aligned` 是 +11.1/+13.3pt 正常）—— 收尾用 `python -m lib.publication check` 量几何净空（判据已机械化为「< 3pt 判失败」）。手改治横向超栏时改成 aligned 的式子，修回 gather 时会被漏下（见 `reports/EDITORIAL_CHANGES.md`）⇒ 别再手改写法，按纪律写。

公式写法纪律（两条硬规矩，成因与量测见 `docs/WRITING_QUALITY.md`「公式的三种间距」）：① 公式紧跟引出它的那句话，中间不留空行 —— 空一行公式就自成一段，`\abovedisplayskip` 完全失效，净空从 13pt 变成 23pt 以上；② 连着写的多个公式合成一个 `gather`（每行一条、`\\` 换行、`\label` 留在自己那行），不要写成多个 `equation`、更不要在它们之间留空行 —— 公式↔公式的净空：三个 equation 加空行 53.5/45.9pt，删空行 26.0/33.5pt，**合成一个 gather 21.6/18.7pt**（与"公式↔文字"的 20pt 同档）。gather 逐行编号，编号与原来逐个 equation 相同，引用不受影响。

摘要与关键词纪律：CUMCM 摘要页**限 1 页、而且必须写满这一页**。**硬指标 = 版心填充率 ≥ target**（`min_kind_fill.abstract`：当前 `target 0.90 / hard 0.80`，以 `config/publication.json` 为准），用 `python -m lib.publication report` 的 `min_kind_fill` 核（它按本文实际版心量，不靠字数估算）；**< hard 会被本阶段收尾自检判死并重写；⑭/⑮ 只报版式层结果**。标尺：参考稿 92.7%，78.4% 即判"少"。按本模板版面，target ≈ 整页 1050 个非空白字符。写满的办法是加实质内容（每问的方法要点 + 结论数字 + 该问通过的检验/灵敏度），不是放大字号/加行距；**摘要写方法、结果、结论，保留主结果必要条件、适用范围及观测/预测性质**；笼统不足与内部流程瑕疵移至第七节，不为避开负面词而省略结论条件，未证明的结论不得写成成功。每问的主数字用 `\textbf{...}` 加粗（模板 `blocks/abstract.tex` 的占位已按此写）。关键词 ≤6 个、单独一行，别让最后一行只剩一两个字，且每个都要"本题特有"：题面对象 / 本文模型特征 / 本文真用的关键方法。拒绝"任何论文都能写"的通用词（灵敏度分析、数值模拟、优化分析、数学建模 之类，属凑数）；优选具体短语（`动域与材料坐标` > `材料坐标`、`阈值求根` > `事件定位`）。示例（2026A，仅示意）：热风干燥；变物性耦合传热传质；有限体积法；动域与材料坐标；阈值求根。字数/内容规范见 norms「摘要写作要点」。

假设节纪律见 norms「假设节编制纪律」——假设只收"建模约定"（题面给定与物理必然不放节），**最多 5 条**，**且每条控制在 1.5–2 行（约 55–80 字）**：一句话"假设什么" + 一句话"为什么可以"，量化影响（"放宽后位移 3 h"这类）挪到正文或附录。**6 条全是 3 行的写法不合格，每条要压到 1.5–2 行。**

### 步骤 6.5：写后审稿面板（1 主笔 + 2 审稿）

> **仅完整首写使用。** 若本阶段是带回执（⑩ mathproof / ⑪ cross / ⑫ rubric / ⑮ verify）的返修轮，
> **跳过这两个审稿子 agent**：只按回执**点名段落**逐条落地、保留其余段落原样、批量编译、
> 跑机械检查；**不要重写全文**，也不要为几句判词再开 claims/format 面板
> （判词已经由门禁独立审过，重复审只会拖慢）。

正文**只由主笔写**；不要并行写章节——文风、术语、公式编号和交叉引用会撕裂。参考文献与摘要都写完后（Step 5–6 完成），按 `../_references/stage_discipline.md` 八建 `.fma_panel_lock`，用 Agent 工具并行 2 个审稿子 agent；收齐后删锁再改正文：

| 子 agent | 只负责 |
|---|---|
| `paper-claims` | 先对每问主方法做正文冷读，再查每条结论能否回到 `reports/RESULTS_REPORT.md` / 图 / 表；有没有过度声明、把相关性写成因果；决策卡是否只引用正文数值；章节间数字/口径是否一致；**创新点小节每条是否能在 `INNOVATION_LEDGER.json` 找到 adopted+passed 的对应项、并在 `INNOVATION_AUDIT.json` 找到 PASS；innovation 的 delta、contribution 的贡献证据是否与台账一致** |
| `paper-format` | 模板骨架/章节顺序、术语一致、图题表题、引用与参考文献、字数/页数硬限、LaTeX 命令泄漏、占位符 |

**主方法冷读**：`paper-claims` 先仅读正文及正文引用的小节。每问复述核心规则，给一个读者能执行的小输入或候选对照，写出依正文得到的输出。
关键方向、成立条件或符号含义无法从正文确定时，写明缺口和原文位置。随后打开②的设计、⑤已认证的规则和结果，
核对正文是否改变方向、适用范围或增加未经认证的项。主笔按冷读清单定点修稿，并在既有 `_tmp/paper_review/claims.md` 复核。

硬规则：

- 审稿子 agent **只读** `paper/` 与 reports，只写 `_tmp/paper_review/<lens>.md`；
  **不得**改 `paper/`、不得改 `reports/RESULTS_REPORT.md`、不得重跑数值；
- 每条给 `PASS/FAIL + 位置（文件:行/节）+ 改法`，禁止越界评另一维；
- 主笔按清单修改；结构性问题改完再让对应审稿复查一次；
- 子 agent 不可用 → 主笔按上面两张清单自查，不跳过；
- 审稿面板不等于 ⑨ 的收尾自检：这里改的是写作层；⑨ 在交稿前查文本/结构/数值/引用，
  ⑮ 只做终件确认，不替代这一步。
- 创新点小节定稿前跑 `python lib/web/check_innovation.py --stage write`；并给每个 adopted 项在
  **`reports/INNOVATION_PAPER.json`** 写 `items[<id>].paper = {"section": "2.4", "claim_id": "..."}`
  （`section` 填正文实际编号：三问 2.4、四问 2.5；台账槽位名 2.5 也收。不要改设计台账）。
  检查不过先分侧：**论文侧**（2.4/2.5 没写关键处理、sidecar 缺登记）回 ⑨ 补正文；
  只有**设计台账**缺 contribution/降级证据（design blocker）才回 ②/③/④/⑥，不在写作层编数字。

### 步骤 6.6：成稿只读 QA（英文文字审稿 + 文献核验）

完整首写和最终定稿轮，在 Step 6.5 之后、Step 7 之前按 `references/paper-qa.md` 跑一次只读 QA：
英文文字审稿建议 + 项目内 `scripts/check_citations.py` 的文献真伪/元数据/撤稿状态 + 可选的引用支持性抽查。
输出 `reports/PAPER_QA_REVIEW.md` 与 `reports/CITATION_CHECK.md`；QA 本身不改稿。采纳的文字/文献修正由本阶段落地，
claim/数值/公式不动；数字不一致只报告，交 ⑩/⑪ 判。带回执的局部返修轮只核被改段落和新增/改动文献。

### 步骤 7：交付层收尾（提交清单、末页清单表、运行说明、AI 使用详情）

正文与摘要定稿后，按「交付层：提交清单与正文末页清单表」一节的规则收尾。顺序有讲究：

> **交付形状（CUMCM / APMCM）**：根目录放论文 PDF（正文、`附录A.pdf`、AI 使用说明）
> 与 `其余文件/`；代码、结果、`figures/data/`、`demo.html`、`运行说明.md` 进
> `支撑材料/`；`request/attachments/**` 与 `data/**` 进 `原始数据/`。
> 签字 Control Sheet 与支撑材料压缩包由用户自行找表、签字、从 `支撑材料/`
> 选择文件打包并上传。MCM 只提交一个 PDF，`Report on Use of AI` 写在正文块里。
> `SUBMISSION_MANIFEST.json` 声明提交件里实际交付的文件（`path` 仍是平铺文件名，
> 由 `lib.delivery` 按来源分到 `支撑材料/` 或 `原始数据/`）。清单默认列：论文 PDF、
> `<problem><team>ai.pdf`、`附录A.pdf`（存在 `paper_appendix/main.pdf` 时必须列）、
> `code/*.py`、`results/result*.xlsx`、`figures/data/` 下的数据文件，以及题目附件/
> 数据。`python -m lib.delivery support` 是可选的手工打包助手。APMCM 的 AI 说明为
> 独立英文 PDF；MCM 的 AI 报告在正文块内。
> 分派规则见 `templates/en/*/structure.default.json` 的 `submission` 和 `lib/delivery`。

1. 写 `reports/SUBMISSION_MANIFEST.json`（**全量声明**，含要等 ⑯ 才产出的 `demo.html` —— 校验端按 `LATE_ITEMS` 跳过它）；
2. 写一个幂等生成脚本（读清单 → 渲染表体），落 `paper/sections/A1_materials.tex`；
3. 写 `reports/AI_TOOL_USAGE.json`，按模板运行生成器：
   - CUMCM：`python skills/9Paper-writing/scripts/make_ai_tools_pdf.py`
     → `paper/ai_tools/AI工具使用详情.pdf`（中文）；
   - APMCM：同一脚本加 `--language en`（或直接跑，`auto` 读
     `paper/structure.json.language`），英文数据写入同一 JSON
     → `paper/ai_tools/<problem><team>ai.pdf`（如 `Bapmcm26316189ai.pdf`）；
   - MCM：AI 报告写在 `paper/blocks/ai_report.tex`，由论文块承载。
   再产出项目根的 `运行说明.md`；
4. 写标题后运行 `python -m lib.paper_structure sync-title --root . --out paper`，
   把 `paper/blocks/title.tex` 的 `\papertitle` 回填 `paper/structure.json.title`
   （交付层据此命名正文 PDF）；然后重编译两个工程（各两遍）→
   `python -m lib.publication map <页面区段JSON>` 重绑
   `paper/page-map.json` → `python -m lib.publication report` 复核页数口径
   （末页清单表要落进正文工程最后一页，别把总页数顶出去）；
5. 自检三方对账：清单里**除 `demo.html` 外**的每个 `path` 在盘上有源（`demo.html` 要等 ⑯，
   按 `LATE_ITEMS` 跳过 —— **不许**因为「盘上没有」就删清单里那一行）；末页表逐项能在
   清单里找到；末页表覆盖全部支撑材料（`.py` 不许漏、`AI工具使用详情.pdf` 在第 1 行、
   正文 PDF 不入表）。跑
   `python -m lib.delivery precheck --groups manifest,items,required,checklist`
   做机械对账；输出非空就修清单/末页表，不要把问题留到链尾。

## 结构化数值与独立校验

本阶段：`python -m lib.result_contract export`（引用结构化结果）；只读，不补写被审结果。
导出后跑 `python -m lib.result_contract audit --rendered` 对账 `paper/result-values.*`
与 `results/registry.json`；旧了就重新 export，不要手改数值文件。

## 问题契约的论文侧核对

本阶段：`python -m lib.problem_contract --root . --stage write`。它只核对
`reports/PROBLEM_CONTRACT.json` 里声明的**论文侧**内容：

- 坐标表的表注必须解释列义/换算（如变换坐标、时变边界），尤其是 `header_ambiguous=true` 的表；
- 事件方法段必须写出契约要求的粗步长/细化步长；
- 交付窗口必须写明“表覆盖哪个时间窗 / 全过程由哪一问承载”；
- claim 的单位、绝对/相对口径、精度与误差依据（GCI/误差带），以及禁止把“四位小数”写成精度；
- 图注/轴标题与图的字段绑定一致。

`write` 目标的问题在本阶段改；`code` 目标的结果/契约问题回 ④。不要为了通过检查
改契约锚点或删掉真实声明；契约的 `model_anchor` 必须仍指向建模报告。
英文模板的论文侧锚点读 `_en` 字段（`paper_tokens_en` / `paper_required_tokens_en` /
`paper_forbidden_patterns_en` / `paper_caption_contains_en`）；没有 `_en` 时只核对
数字/单位/符号，⑨ 不应为了满足中文 token 往英文稿里写中文。

## 正文用词：不写工具名与元话语

- **正文与摘要不出现工具名**：Excel、Python、MATLAB、Lingo、draw.io、Origin、SPSS、Word 等。
  结果文件一律写“结果表 / 完整网格 / 按题面模板”；生成方式放附录或 AI 使用详情。
  （AI 使用详情是赛事要求的单独文件，可列 AI 工具，不算正文。）
- **不写元话语**：`同源`、`口径`（统计语境除外，见下方用词表）、`主口径`、`格式位/有效位`、`未舍入`、`脚本分工`、`复核记录`、
  `审计/门禁/回执`、`判据/门槛`（含 `软判据/硬判据`）、`预注册/预先声明`、`关卡/降级放行/披露项` 等。数据条件集中在表注或该量首次出现处，其余位置引用；摘要保留主结果必要条件、适用范围及观测/预测性质，笼统不足与内部流程瑕疵写第七节「模型的评价与推广」。
- **不写范围解释/免责声明**：`不在交付范围`、`不需要`、`超出范围`、`未要求`、`不属于本题` 这类 meta 一律不写；只写实际给了什么（例如“表 3/4 给某时间窗内结果，完整序列见结果表”），不解释为什么没给。
- **不写题目/附件的数据覆盖说明**：`题面提供/给出/只给/没有给出`、`附件提供/给出`、`数据只覆盖…`、`全部落在数据覆盖区间内`、`只覆盖/仅覆盖` 这类说明一律不写；数据只作为建模输入，正文只写输入对模型的影响，不写“题目给了什么、覆盖到哪”。改法：`题面给出 X` 写成 `X 为…`；`题面没有给出 X` 写成 `缺少 X 数据，因此…`——重要限制保留，题面口径删掉。
- **不写项目/交付/登记/披露话术**：`交付/交付窗口/交付范围`、`披露/披露项/披露性`、`结果文件`、`随附程序`、`结果追溯`、`逐项复核`、`图不符合交付`、`门禁/回执/清单/manifest/spec` 等一律不写；图、表、程序只按学术对象描述。
- **判断标准**：逐句问“删掉这句话，读者对模型、结果或限制的理解会不会变差？”不会变差就删。项目怎么做、题目给了什么、数据覆盖到哪、为什么没做、图/文件是否交付，都不改变读者对模型的理解，不属于论文。
- **接受并披露只写重要项**：若存在 `reports/_KNOWN_WRITING_RESIDUALS.md`，只把影响模型结论、适用范围或读者判断的项写成学术限制；项目/交付/门禁/图登记类问题不进论文，小问题不写；正文不出现“接受并披露”“waivers.json”这类原词。
- **不写代码/实现层话语**：`登记表`、`登记`、`只读`、`存储底数`、`T0`、`CSV`/`.csv`、
  `transform_base`、`字段`、`变量名`、`脚本`、`代码`、`工作流`/`pipeline`、`台账` 等。
  正文用读者语言：`列定义表`/`列定义`、`共用`、`存储形式`、`数据准备`、`支撑材料表`。
  逐列定义作为支撑材料提交时，写“逐列定义表随支撑材料提交”，不要写“逐列登记表随支撑材料提交”。
  常见改写：`三问只读同一份登记表` → `三问共用同一套列定义`；`分开登记` → `分别处理`；
  `存储底数` → `存储形式`；`另表登记` → `另表列出`；`逐格登记` → `逐格标明`。
- **不写建模阶段/项目流程话术**：`判据`/`门槛` 是 ② 内部 QC 的过程词，正文写“判定条件/参考线/阈值”；
  `预注册`/`预先声明` 写“预设/事先设定”；`审计/门禁/回执/关卡` 写“复核/检查/修改说明”；
  `同源` 写“由同一套计算得到/一致”。例：`最大模块占比 11.2%，低于 30% 的软判据` →
  `最大模块占比 11.2%，低于 30% 的参考线`，或直接写“最大模块占比 11.2%，模块规模较均衡”。
  `软阈值`/`硬阈值` 是方法术语，保留；题目本身的实体门槛（如门框高度）按题目语言保留。
- **不写附件/文件清单**（正文；A1 支撑材料清单表与 AI 使用说明里的“文件清单见表 N”不受此限）：
  `附件`、`空白模板`、`已填写`、`标准化评分表`、`主表`、`阈值表`、`数据说明`、`描述符表`、`校准参考表` 等一律不写。
  附件是给定的，读者手里有；正文只写建模输入与它对模型的影响（如“标签只给标准化值，因此分级只能作相对比较”），
  不写“哪个文件里有什么”。反例：`评分卡本身是空白模板，已填写的标签在标准化评分表中。` —— 删；
  这句话不改变任何模型选择。问题重述只写任务与建模输入，不列附件/文件清单。
- **本 SKILL 自己用“判据/口径”指检查规则或统计范围**，那是给写手的说明；论文正文按上表写成
  “判定条件/参考线/统计口径”，不要把 SKILL 的说明词原样抄进正文。
- 自检：`grep -rnE "Excel|Python|MATLAB|draw\\.io|同源|口径|主口径|未舍入|格式位|复核记录|登记表|登记|只读|存储底数|T0|transform_base|CSV|\\.csv|字段|变量名|脚本|代码|工作流|pipeline|台账|判据|门槛|审计|门禁|回执|关卡|降级放行|披露项|脚本分工|预注册|预先声明|判合规|缺陷合规|不合规|检出限合规|套[^。；，]{0,8}绝对阈值|附件|空白模板|已填写|标准化评分表|主表|阈值表|数据说明|描述符表|校准参考表|交付|披露|不需要|超出范围|未要求|不属于本题|结果文件|随附程序|结果追溯|逐项复核|数据覆盖区间|只覆盖|题面(?:提供|给出|只给|没有给出)|附件(?:提供|给出)|提交清单|验收|豁免|由问题[一二三四1-4].*承载" paper --include=*.tex`，
  命中逐条改写（数学/统计定义本身、LaTeX 注释行、`A1_materials.tex` 的支撑材料清单、`ai_statement.tex` 的 AI 工具说明、`paper/ai_tools/` 与 `paper/references.tex` 的文献条目除外）。

## 正文强调：关键数字与结论词加粗

- 每个**承载结论的正文节/文件**（`2_analysis.tex` 的创新点/关键处理小节——三问为 2.4、四问为 2.5；`5_problemN.tex` 的结果；`6_check.tex` 的检验；`7_evaluation.tex` 的评价）突出读者要判断的主指标、关键差值或区间。方向性结论按需要强调，不强加某类词。
- **不设固定处数、数字或方向词配额**，不要求逐个数字段落加粗；按结论重要程度选重点，不为凑数拆段，也不将每个数字或整段加粗。
- 不加粗方法名、表号、章节名、普通术语（核心术语首次出现除外）。`\textbf{创新点X：}` / `\textbf{关键处理X：}` / `\textbf{优点X：}` 这类标签和表格、图注可以加粗，但不能代替正文结果强调。
- 用 `\ResultValue{<指标ID>}` 写数值时，主指标写成 `\textbf{\ResultValue{<指标ID>}}`；检查器把这种写法计为数字加粗。
- 表格里的主方案用加粗行/单独列，不写 `（主）`；表格标题不加粗。
- 摘要每问的主数字继续加粗（见步骤 6；模板 `blocks/abstract.tex` 已按此写）。
- 自检：`python lib/web/check_skeleton.py` 报告有数值结果但完全没有结果数字强调的承载节；纯方法、无实数值的小节不要求。`\emph` 仅在当前论文定义为 `\textbf` 时计作粗体，通用 LaTeX 斜体不计入。
- 检查范围：`2_analysis` 只看创新点/关键处理小节；`5_problemN` 只看 `模型求解`/`结果分析` 小节（模型建立里的常数不算）；`6_check`、`7_evaluation` 看整节。

## 创新台账：创新点小节只写“测过且审计通过”的项

读 `reports/INNOVATION_LEDGER.json`、`reports/INNOVATION_MEASUREMENT.json`、
`reports/INNOVATION_ROBUSTNESS.json` 与 `reports/INNOVATION_AUDIT.json`。

> **编号**：这一节在论文里的实际编号 = `2.(问题数+1)`：三问为 2.4，四问为 2.5。
> 下文为与台账和旧文案一致，把这一节统称「创新点小节」（旧槽位名 2.5）；正文按实际编号写。
> `INNOVATION_PAPER.json` 的 `paper.section` 填实际编号或槽位名 `2.5` 都可以
> （检查器两者都收；三问写 `2.4` 更清楚）。

论文的创新点小节不是自由创作。标题按台账内容三选一（这是骨架里唯一允许按内容改名的标题）：

- 只有 `kind=innovation`：「本文主要创新点」；
- 只有 `kind=contribution`：「模型特点与关键处理」；
- 两者都有：「本文主要创新点与模型特点」。

- `kind="innovation"`：只有 `status="adopted"` + `measurement.passed=true` + `audit.verdict="PASS"`
  + `robustness.survives=true` + 主答案守住护栏的项，才能写进创新点小节。
- `kind="contribution"`：`status="adopted"` + `measurement.passed=true` + `audit.verdict="PASS"`
  + `contribution / baseline_is_naive / contribution_evidence` 齐全即可写进创新点小节的
  「模型特点与关键处理」；不要求 `robustness.survives`，也不套 `primary_guard`。
- 创新点小节的条目用固定标记逐条起头：innovation 用 `\textbf{创新点X：}`，contribution 用
  `\textbf{关键处理X：}`。`check_skeleton` 按标记逐条计量；没有标记的整段按普通小节
  3 行卡，贡献写不下。
- 每条创新点按三份台账写：**基线 → 干预 → delta**，并引 `measurement` 里的数字（带单位）；
  正文用 `INNOVATION_PAPER.json` 里的 `paper.claim_id` 可回查，不能另编一个“提升 XX%”。
- **主答案护栏（仅 innovation）**：若 `measurement.primary.guard_passed=false`，该项**不得写进创新点小节**；即使有
  `independent_evidence`，也只能放在正文其他节作为“条件性结果/模型层级对照”（写 `claim_scope`），
  不能放进“本文主要创新点”。典型反例：加了潜热后中心温度 5 ℃、空气 41 ℃——这不是创新，
  是能量没闭合；应写进「七、模型的评价与推广」的局限，说明为什么当前数据/闭合不足以支持该模型。
- **主结果先报 baseline**：正文的题定表/主结论用基线（简单、可辩护）的数；创新作为
  “改进后/条件性”结果并列，写清差多少、为什么。不要让复杂模型单独覆盖主答案，除非
  独立证据已证明基线错。
- 每条 3–5 行（见步骤 4 的篇幅硬指标），必须能看出“没有它会错在哪、有了它哪个数字变了”；
  contribution 同样逐条计量，写“朴素基线 → 本文处理 → 证据/差值”，不能只写一句方法名。
- `kind=contribution` 同样要在 `INNOVATION_PAPER.json` 登记 `paper.section`
  （实际编号：三问 2.4、四问 2.5；旧槽位名 2.5 也收）与 `claim_id`；
  正文写“朴素基线 → 本文处理 → 证据/差值”，不要写成性能创新。
- `rejected` / `downgraded` / `passed=false` 的项，**不得冒充 adopted 创新**；可以写进
  「七、模型的评价与推广」的局限/改进，标明是负结果或未验证方向。
- **数据局限（O4）**：只为 `claim_support: limited` 的图写一句短局限性；`KNOWN_DATA_ISSUES`
  里 `major` 的才进正文/附录，`minor` 不强调（优先页数）。`withheld` 的图**不得引用**；
  正文不出现 `bundle`/`npz`/`derived`/`manifest` 等内部词，用读者能懂的量名与口径。
- 没有 `kind=innovation` 的 adopted 时，创新点小节写 `kind=contribution` 的项（节名「模型特点与
  关键处理」），每条用 `\textbf{关键处理X：}` 起头，写“朴素基线 → 本文处理 → 证据/差值”；
  不要为了凑节数把 L0 包装成创新。
- **合并 ④/⑤/⑥ 后没有任何 adopted（innovation 或 contribution）时**：⑨ 不能把 §2.4/2.5
  留空，但也不许把降级项改回 adopted。二选一：
  1. **首选**：在 `reports/INNOVATION_PAPER.json` 的 `items[<id>]` 里为**已降级的
     contribution** 写 `key_processing = {"section": "2.4", "claim_id": "..."}`
     （四问写 2.5；`section/claim_id` 都非空，且 id 必须 `status=downgraded` 并有
     ④/⑥ 的失败证据 `measurement.passed=false` 或 `robustness.survives=false`）；
  2. **退路**：顶层 `note`/`unregistered_because` ≥60 字，点名小节编号、至少两处
     「关键处理X」或降级项 id，并带一个读数或 `results/` 等证据 token。
  `check_innovation --stage write` 还会回正文核：§2.4/2.5 必须真有
  `\textbf{关键处理X：}` 小节（至少 2 条，且覆盖所有降级 contribution），
  **只在 sidecar 里补一段话不算**。`key_processing` 只在 adopted 为空时合法；
  有 adopted 时不得混用。禁止写「九项候选均未通过/本文不宣称创新/创新台账/硬门槛」——
  那是研发过程，不是论文内容。`no_adoption_reason` 留在台账里，不进论文。
- 若 §2.4 确实没有关键处理、侧车也拿不出证据，`check_innovation` 会打回 ⑨ 补正文；
  不要再回 ② 做 post-hoc 收窄 kill_if。
- `--stage write` 不过时按原因回退：台账/基线/`measurement` 缺 → ②/③/④；
  `INNOVATION_AUDIT.json` **缺失** → ⑤（补齐复核）；verdict **非 PASS** → 回 ④/② 修
  （改 `measurement`，或把该项改为 `downgraded` + `downgrade_reason`），修完由 ⑤ 复审；
  `robustness` 缺/不稳 → ⑥。不要在本阶段编创新点，也不要为了过检查把 FAIL 改成 PASS。

收尾自检：

```bash
python lib/web/check_innovation.py --stage write
```

## 交付层：提交清单与正文末页清单表（收尾产出）

**这四件在收尾（「工作流」步骤 7）产出**：提交清单、正文末页（P32）的支撑材料清单表、
`运行说明.md`、`AI工具使用详情.pdf`。停在 ⑨ 就应是完整稿；⑭ 排版阶段对其**对账与版式层修补**
（塞不下/叠印/合并行仍是它的活），整套规则以本节为单一出处，那边不再复制。

**① `reports/SUBMISSION_MANIFEST.json` —— 提交清单，也是打包依据。**

为可执行结果添加 `smoke` 小算例声明，按最终包布局写运行命令、输入与独立期望结果；字段和验收规则见 `docs/PUBLICATION.md`「提交包独立复现」。链尾正式打包后运行，阶段性打包不执行。

```json
{"schema_version": 1, "stage": "write",
 "items": [{"path": "正文.pdf", "desc": "本文正文"},
           {"path": "run_all.py", "desc": "主程序入口，依次完成附件读取、四问求解、收支核对、结果导出与检验。"}],
 "exclude": [{"path": "request/attachments/某中间表.xlsx", "why": "中间产物；交付结果表以题面要求为准"}]}
```

**结果文件格式以题面为准。** 题面只要求“给出评分结果/结果表”、没有指定 `resultN.xlsx`
模板时，CSV/JSON 就是合法交付（例如本题的 `q1_grades.csv` + `q1_predictions.csv`）；
**不要为了“看起来正式”额外造 xlsx**，也不要把题目给的评分卡 `3.xlsx` 当成输出模板
（它是 Aroma/Flavour 维度定义/输入，不是要填的 250 款啤酒结果表）。只有题面明确给出
`resultN.xlsx` 模板或要求按模板填表时，才导出 xlsx，并在清单/末页表里逐项登记。

- `path` 是**平铺文件名**（不带目录前缀，也不带 `提交作品/` 之类的上层目录名）；
  `desc` 一句话说清它做什么。APMCM 打包时由 `lib.delivery` 按来源分到
  `支撑材料/` 或 `原始数据/`，`path` 本身不用写目录。
- **题目附件必须**每件都有交代（`lib/delivery/checks.py` 会逐件核）：
  `request/attachments/` 与 `data/` 下的每个文件，要么进 `items`、要么在 `exclude` 里
  声明一句为什么不用交 —— 漏一件都会被 `delivery check` 报出来。
  - 附件常有子目录（**仅当题面确实给了这个附件时**，如 `request/attachments/附件3/result1.xlsx`）：
    `items` 的 `path` 只能是平铺文件名，所以用 `source` 指真实相对路径
    （`{"path": "附件3_result1.xlsx", "source": "request/attachments/附件3/result1.xlsx"}`）；
    不写 `source` 时驱动按基名递归找，只在唯一命中时采用，同名两处会报错让你写清楚。
  - `request/problem.md` / `problem.pdf` 是链的输入、不算附件，不必进清单。
- 正文 PDF 的 `path` = 论文标题 + `.pdf`（对齐参考稿 `基于变物性耦合传热传质与动域模型的.pdf`）；
  工作区里那份仍叫 `paper/main.pdf`，只在打包时改名 —— 驱动按 `paper/main.tex` 的
  `\papertitle{}` 推出这个名字（`lib/delivery/core.py:body_pdf_name()`，取不到回落
  `正文.pdf`，两种名字都能打包）。
- 逐项核对：每个 `.py` 读它的文件头注释来写 `desc`，不要凭空编。
- 这份清单同时是正文末页清单表的来源，两边必须**逐项一致**（名字集合另有机检：`lib/delivery` 的清单表核对，链尾终检必跑；⑨ 收尾自检在启用交付配置（`config/delivery.local.json`）的工作区里跑；`desc` ↔「说明」的文字对应仍需人核）。

**② `paper/sections/A1_materials.tex` —— 正文末页（P32）的清单表**，照清单逐行生成。
**表内必须重置行距**（模板里已写好）；行距复位与外壳的叠印事故见模板头注释。写法口径：

- 粒度：一行一个提交件；同类可合并成一行 —— 样板里 `附件1.xlsx、附件2.xlsx` 合一行、
  `q1.py、q2.py、q3.py、q4.py` 合一行，其余各占一行。
- **`说明` 必须带读者能用的信息，不许只写空话**。样板的写法可直接套：
  - **题面明确给了 `resultN.xlsx` 模板时**：`resultN.xlsx` ⇒ 行数 / 时间间隔 / 径向位置数 /
    列语义。例：「问题二的<物理量>结果，分为两个工作表；每表 10800 个数据行，
    时间间隔 1 s，包含 21 个径向位置。」；`export_xlsx.py`「按题目模板导出 result1.xlsx 至 result4.xlsx。」
  - **题面没有 xlsx 模板、只要求结果表时**：按实际交付的 CSV/JSON 写，例如
    `q1_grades.csv`「250 款啤酒 × 50 个感官维度的 0–6 分级」。
  - 源程序 ⇒ 它实现什么。例：`core.py`「实现传热传质方程的有限体积离散、隐式时间推进、
    非线性迭代和达标时刻求根。」
  - `附录A.pdf` ⇒ 它补充了什么。例：「补充推导、误差与守恒检验、补充图表，以及二维端面效应和灵敏度分析的详细结果。」
  - `附件*.xlsx` ⇒ 「题目给定的输入数据，分别记录…」。
  - `AI工具使用详情.pdf` ⇒ 「说明论文研究与写作过程中 AI 工具的使用情况。」。
- 覆盖要全：**支撑材料**里每一个要提交的文件都要有一行（`.py` 也不许漏）——
  这张表空着或只剩占位符是最严重的形态问题（只剩模板占位符时这一页只有几十个字符；
  样板那页 1022 字符）。
- 登记范围 = 「支撑材料」，不含论文本身：样板没有 `正文.pdf` 那行 —— 论文是论文，不是"支撑材料"
  （`SUBMISSION_MANIFEST.json` 是打包清单，照样要含正文，两者口径不同，别混）。
- **生成而不是手抄**：写一个幂等生成脚本（读清单 → 渲染表体 → 落盘），改清单后重跑它；
  不要让两边各抄一次，更不要手改表体。脚本放 `_tmp/`（⑭ 修补时去那里找它重跑），
  但**别把 `_tmp/` 路径写进产物文件头** —— ⑨/⑬ 的内部词扫描对 `A1_` 文件不过豁免，会误报。
  表题号 `表 N` 在生成时按正文已有的表数重算（模板里的 `表 10` 只是占位）。

**③ `运行说明.md`（项目根）** —— 四段：文件准备（哪些是输入、哪些由程序生成）/
安装依赖（从 `requirements.lock.txt` 抄精确版本，不写"最新版"）/ 运行程序（入口命令）/
补充计算（灵敏度、二维对照这类不进主流程的脚本）。**文件清单必须是平铺后的名字** ——
提交件里没有 `code/` 前缀，写成 `code/run_all.py` 就与实际对不上。

**④ AI 使用说明（独立 PDF）** —— 统一由 `scripts/make_ai_tools_pdf.py` 从
`reports/AI_TOOL_USAGE.json` 生成（schema 与示例见 `references/ai-tools-pdf.md`）：

```bash
# CUMCM（中文）
python skills/9Paper-writing/scripts/make_ai_tools_pdf.py
# APMCM（英文；自动读 paper/structure.json.language，也可显式 --language en）
python skills/9Paper-writing/scripts/make_ai_tools_pdf.py --language en
```

- CUMCM 输出 `paper/ai_tools/AI工具使用详情.pdf`：12pt 宋体、行距 1.375、
  页边距与正文模板一致；内容写赛事、题号、工具、访问方式、用途、使用记录与人工核验；
  记录用 `提示词：` / `AI：` / `队员：`；末尾写“人工主导说明”。
  视觉参考：`assets/ai_tools/AI工具使用详情_示例.pdf`。
- APMCM 输出 `paper/ai_tools/<problem><team>ai.pdf`（如 `Bapmcm26316189ai.pdf`）：
  英文，章节与国赛一致（AI Tools and Scope / Principles and Scope /
  Representative Usage Records / Adoption and Human Verification /
  Code and Data Statement / Human-Led Work and Responsibility）；内容写工具、
  访问方式、用途、使用记录与人工核验。文件名由
  `paper/structure.json.submission.ai_name` 决定，模板默认
  `"{problem}{team}ai.pdf"`。
- MCM 的 AI 报告写在 `paper/blocks/ai_report.tex`。

源路径由 `lib/delivery/core.py` 按 `submission.ai_name` 解析：CUMCM 固定
`paper/ai_tools/AI工具使用详情.pdf`，APMCM 为 `paper/ai_tools/<problem><team>ai.pdf`，
产出后自动进提交件根。CUMCM 正文 §八 只写一句摘要 +「详细使用情况见支撑材料（文件清单见
表 N）」；末页表第 1 行就是它。APMCM 的 AI 声明集中在独立 PDF，由清单声明。

**与 ⑭ 的边界**：塞不下 / 表题表头叠印 / 行数太长把表体顶出 P32 —— 版式事故归 ⑭
（它优先重跑本阶段留下的生成脚本调行粒度）。本阶段只保证**内容与清单逐项一致**。

> 循环依赖：清单表在 `正文.pdf` 里，而 `正文.pdf` 又在产物里。解法是清单是**声明** ——
> 本阶段先声明、驱动按声明打包、`delivery check` 再逐项对账。
> 声明的那一刻 `demo.html` 还不存在（⑯ 排在链尾）—— `lib/delivery/checks.py` 的
> `LATE_ITEMS = {"demo.html"}` 让早期校验先跳过它；驱动在**⑨ 及之后的每个阶段收尾**都会
> 重打包一次（`_maybe_collect_outputs`），⑯ 跑完那次它已就位，链尾 `final=True` 的
> `package() + check()` 才逐项对账。

## 两个"盘上本来就有一份"的登记文件：**先复用，别从零重出**

⑨ 与 ⑭ 的"章节标题 → 物理页码"映射脚本不必手写（同功能脚本重复手写会泛滥：20 份 `page-map`
归一化后只剩 2 种内容）。这两份登记都有现成工具：

| 文件 | 谁维护 | 怎么用（**别手写**） |
|---|---|---|
| `paper/page-map.json` | `python -m lib.publication map <页面区段JSON>` | 重编译后只跑这一条就重绑（按 `main.pdf` 的 SHA256）。盘上通常已有一份：`python -m lib.publication check` 说"已绑定"就直接用；说"未绑定当前PDF"就跑一次 map。**不要自己写"标题→页码"的爬取脚本** —— ⑭ 已把工具列在它的「工具」表里。硬约束一：区段按内容实际归属声明 —— 一页横跨两个类别时归前一类（或让后一类别另起一页）。声明成"整页判给后一类"会被拒绑/判 FAIL：一份 `正文 2–30` 的声明会藏住"正文实际到 31 页"，算出 30 页判 PASS、超限静默放行。**硬约束二：判据是"上一类必须真正收在自己那一页"** —— 某类别的起始页上，它的起始标记必须就是这一页最上面那块文字（`boundary_top_tol`，6pt）。只要求"落在页面前 30%"不够，**会放过漏 2–3 行的情形**（「八、」在 14.9% 处也会判过，正文仍到 31 页）—— 所以正文真的要收在自己的最后一页，别指望"差不多就行"。顺带：这条也是页数超限唯一的机械抓手 —— 字数/填充率那几条量的是"写得够不够"，量不出"多了几页"。 |
| `paper/formula-review.json` | 由本阶段与 ⑭ 共同维护 | 先看盘上那份是否仍匹配（`python -m lib.publication check` 会报）；只有公式改动过才需要更新，且在上一版的行号基准上改（别从零重新定位每个公式的物理页）。 |

## 正文编辑复核

逐项检查问题重述、材料到位状态、约束逐行排版和高密度图；按成稿页码记录证据——模板加载不代表排版合格。

### 行文用词：不用「故」，按语境写「所以／即／则」

「故」是文言式单字连词，现代技术写作按语境改：因果 → 所以；等价/换言之 → 即；推出 → 则。
（词的一部分不动：事故、缘故、无故、故事。）

### 括号只装两类东西，不许拿括号做"顺带解释"

解释类括号极易泛滥：一篇论文 **300 个括号里 226 个属解释类** —— 几乎每句都挂一个。

**允许的只有两类**：

1. 数字 / 误差：`$57.16 \pm 0.03$ h`、`（$n = 21$）`、`（$p < 0.01$）` 这类读者要用来判断的数值；
2. 附录引用：`（附录3）`、`（附表 A2）`、`（附图 A10）`。

**不许写**（逐条删或改写进句子）：

| 类型 | 反例 | 该写成 |
|---|---|---|
| 同义重复 | `末列（当前表面）最先达标` | `末列最先达标` |
| 状态说明 | `（都不变化）`、`（都用附录3）`、`（h）` | 删（需要就写进句子） |
| 单位换算 | `极差 2.05 s（0.0006 h）` | `极差 2.05 s`（只留一个单位） |
| 指路语 | `（各式的具体形式在 5.1 中给出）` | 删（或写进正文句子） |
| 范围 / 窗口 | `（0$\sim$T）`、`（一般持续若干天）` | 写进句子，别塞括号 |
| 坐标说明 | `用物质坐标（初始几何距离）` | `用物质坐标` |
| 表格/表题标签 | `226 列（主）`、`表 5 …（平均Spearman）` | 主方案用加粗行或单独一列；指标名放列头 |

**判据一句话**：括号里的内容删掉后，句子仍然完整、信息不减 ⇒ 就该删。
剩下那些"删了会丢事实"的（如 `（240 个区间中温度有 95 段下降）`）去括号、把内容并进句子，
不要用括号打包 —— 括号是给读者核对用的数值留的位置，不是给作者省句子用的。

同一条也适用于图注（见「模板族与 `_base` 共享层」里那条：图注只写主体与要点），
也适用于**表题、表注与表格单元格**：`（主）`、`（平均Spearman）`、`（对照档）` 这类标签
不是“首次定义”，是选择/口径标签 —— 主方案用加粗行或单独一列，指标名放列头。

### 示意图必须在正文，不许往附录塞

- **正文必须有**：题意示意图（几何/边界/坐标系/机制）、求解流程图、每问的关键结果图；
- **附录只放**：写不下的推导与证明、数据表、支撑性图（完整场图、残差、收敛细节等）；
- 判据：读者不翻附录就能看懂"模型是什么、怎么解的、结论是什么"。
  三维几何示意图是"模型准备"那节的正文内容，不是附录材料。

### 数据表的两行表头：`时间` 纵跨两行 + 标题行下有局部横线

参考件的形态是：

```
                        到中心的距离/cm      ← 跨数据列的合并标题
时间/s   ────────────────────────────────      ← 局部横线：只走数据列，不走"时间/s"
            0     0.5     1     1.5     2      ← 子表头；"时间/s"纵跨这两行、竖直居中
──────────────────────────────────────────      ← 通栏横线
 100     28.0001 ...
```

即：两行表头（合并标题 + 子表头），标题与子表头之间有一条只覆盖数据列的横线，
行标签（`时间/s`）纵跨两行、其中心落在那条横线上。模板已为此加载 `multirow`
（见 `_base/preamble.tex` 第 92 行的注释：「时间/h 表头跨两行表头竖直居中，使其中心落在
`\cmidrule` 上」）—— 也就是说这本来就是设计意图，实现时必须做到。

**这里有个已知坑，必须按下面这个顺序试**：booktabs 的 `\cmidrule` 走 `\noalign`，在本模板的
`\fontsize{10.5pt}{12.6pt}` 下会把两行表头的行间胶一并吃掉 —— 基线距由数据行的
21.45pt 塌到 5.41pt，「到中心的距离/cm」与紧下的 `0/0.5/1/1.5/2` 整行叠印
（表 1～表 6 全中）。直接撤掉横线是错的：那样等于把要求的形态丢掉。

正确做法：`\multirow{2}{*}{时间/s}` + `\cmidrule(lr){2-6}`，并在 `\cmidrule` 前后
显式补出行高（`\\[2pt]` / `\addlinespace` 之类），逐页目检确认
两行表头的基线距与数据行一致、无叠印。隔离试验放 `tmp/tbltest/`。

**判据**：两行表头不叠印、行标签竖直居中、标题行下只有一条覆盖数据列的横线。
机器查不出叠印 —— 必须打开渲染出的页面亲眼看。

### 段落不要用「（一）……。」这种概括句开头

- **不许**：把段落要点先概括成一句、再加序号。两种坏法：结论式标签
  （`\textbf{（一）不是刀刃解。}`、`\textbf{（二）强稳健的结论。}`）与同义重复
  （标签那句话就是下段的内容）。
- **正文不用 `\paragraph{}` / `\subparagraph{}` 起头**：`\paragraph{相关矩阵与名称映射}…`
  是同一类段首总结。要分段就空行分段；要层级就用模板给定的
  `\subsubsection`，不要自己加段首标签。`_topic_label_problems` 会逐处拦。
- **编号一律写成「词 + 中文序号 + 冒号」**：
  `\textbf{优点一：}`、`\textbf{缺点二：}`、`\textbf{分析一：}`、`\textbf{控制方程：}`。
  **次要的小点允许写成 `1.` `2.`** ——
  即：主要层级用「词+中文序号+冒号」，更细的并列条目用阿拉伯数字加点。
  **不许用「（一）（二）」括号编号** —— 一处都不许（`5_problem1`、`5_problem2/3/4`、
  `6_check`、`7_evaluation` 均为高发文件）。
  **标签后面不许有空格**：典型是全角空格（`\textbf{优点一　四问共用…}`，U+3000）——
  屏幕上就是「优点一」后面莫名空一块；而同一篇的「创新点一：」用的却是冒号 ⇒ 两种写法打架。
  实在想不出语义词（如灵敏度分析那几段），**干脆不写标签**也比写「（一）」强。
  改编号时先 grep 一遍按编号指路的引用（`第（三）项`、`见（二）` 这类）：
  把标签从「（四）」改成「缺点四：」之后，「由第（四）项的对照给出」就指向不存在的编号。
  引用要按内容指路，别按编号指路。
- **标签用名词短语、不带句号**：`\textbf{时间方向的离散误差：}` 可以；
  `\textbf{（一）不是刀刃解。}` 不行（那是判断句，读者要读完下一句才知道你在说什么）。
  **判据是符号，不是感觉**：段首 `\textbf{...}` /
  `\emph{...}` 的**终止符必须是全角冒号 `：`**；**以句号 `。` 收尾的一律违规** —— 那正是要禁的
  「总结的一句话」。反例：`\textbf{守恒校核。}` / `\textbf{网格与步长收敛。}` /
  `\textbf{离散化误差的量化。}`；正例：`\textbf{守恒校核：}`。
  本条已由 `python lib/web/check_skeleton.py`（`_topic_label_problems`）机械拦，写完全文跑一遍。
- **模型评价一节（优点/缺点）用中文序号的语义词**：`\textbf{优点一}`、`\textbf{优点二}` …
  然后 `\textbf{缺点一}`、`\textbf{缺点二}` …。
  写成「（一）几何约化。」…「（六）问题四的四条结构约定。」这类 ——
  全文没有一处「优点一」，读者看不出这节在讲优点还是缺点。
- 段落开头直接进入内容：结论 → 证据 → 数值，不写"这一小节说明…"。

同一条也适用于图注（见「模板族与 `_base` 共享层」里那条：图注只写主体与要点）。

## 几何表达与篇幅排版

写作前读取项目根目录 `docs/PUBLICATION.md` 和 `paper/structure.json.publication`
指向的 policy，创建 WRITING_PLAN，分配正文预算。编译后登记全部物理页类别，执行
`python -m lib.publication report`；超限按删重复、迁附录、调整布局的顺序返修。应用公式
样式并逐项核对数学语义，EDITORIAL_CHANGES 记录删移依据。

**篇幅目标按当前 policy 的 `target_counted_pages` 写满、宁多不少**（CUMCM 30 个计页 =
摘要 1 + 正文 29；APMCM 正文+References 25；MCM 全包 25）。超了能压，少了是真少 ——
压缩是可逆的，写薄了没法补。低于 policy 的提示线时补的是实质内容：建模过程、求解细节、
结果分析、对照与检验、失败结果与局限。**不许用重复段落、同一张图换角度再放一次、拆句
凑行来凑页数** —— 那是灌水，评审一眼看得出来。反过来，若实在写不满，在 `WRITING_PLAN`
里写明为什么（题面本身简单/数据量小/结论集中），不要靠排版花活填。

**但"写满 policy 的计页额度"是给文字的预算，不是给"文字页数"的预算 —— 先给图留位。** 正文必须有的
图（题意示意图、求解流程图、每问的关键结果图，清单见 `14Layout-and-format` 的分配表）先按
预计占用扣掉，剩下的页数才是文字的额度。连锁反应是：文字把计页额度填满 ⇒
⑭ 超页 ⇒ 机械迁移把示意图赶进附录，
而示意图一旦被赶走，附录就成了它们唯一的去处。留位这一步做在写作阶段，⑭ 才不会只剩
"赶图"这一条歪路。

## 通用绘图协议

读取并执行项目根目录 `docs/VISUALIZATION.md` 的视觉复核与验收步骤：核对正文实际引用与 manifest 的 included 标记，检查每张图在论文中的实际宽度和可读性。过密图拆分或重绘，并重新登记和目检；完成前运行 `python -m lib.visualization audit`。

## 国赛提交规范

国赛电子版：不要目录、摘要首张连续编号、附录为支撑材料清单（源码不排进论文；代码以散装 `.py` 提交并在清单表逐项登记）、论文与支撑包分别限 20MB、身份匿名化。其他赛事依据明确规则另设口径。

## 返修只动清单内（被门禁退回时必读）

按回执返修时，**改动范围必须严格等于回执清单**。四条硬纪律的权威表述见
`../_references/stage_discipline.md` 第五节 —— 此处不复制正文（复制必然漂移：
同一条纪律在不同阶段措辞不同，新加的阶段直接没有）。

论文尤其危险 —— 同一个量在摘要/正文/图注/表/后文引用里反复出现，改一处不改其余就成新硬错误。改完核镜像一致性（斜率/系数/符号/方向/量级同步）。

## LaTeX 写作要点

以下要点供论文写作使用。

### 编译命令

```bash
# 中文模板（xelatex，跑两遍解决交叉引用）
xelatex main.tex && xelatex main.tex

# 英文模板（xelatex，同样跑两遍）
xelatex main.tex && xelatex main.tex
```

### 文档结构

```latex
\documentclass[a4paper,12pt]{article}   % 英文
\documentclass[a4paper,12pt]{ctexart}   % 中文

\usepackage{...}   % 宏包加载
\usepackage{graphicx}   % 图片支持
\usepackage{booktabs}   % 三线表
\usepackage{amsmath,amssymb}   % 数学公式
\usepackage{hyperref}   % 交叉引用（需两遍编译）
```

### 图表插入

正文一律用 `_base/macros.tex` 的宏，不手写 `figure`/`table` 环境：

```latex
\paperfigure[0.85\textwidth]{fig_q1}{图注}{q1}

\threelinetable{表 1\quad 表注}{@{}L{0.3\textwidth}L{0.6\textwidth}@{}}
  {列1 & 列2 \\}{数据 & 数据 \\}
```

### 交叉引用

```latex
如图~\ref{fig:q1}所示，...   % 图片引用
式~(\ref{eq:objective}) 给出...   % 公式引用
见第~\pageref{fig:q1} 页   % 页码引用
```

### 数学公式

```latex
行内公式：$f(x) = \sum_{i=1}^n \theta_i \phi_i(x)$

行间公式：
\begin{equation}
  \mathcal{L}(\theta) = \frac{1}{N}\sum_{i=1}^N (y_i - \hat{y}_i)^2
  \label{eq:objective}
\end{equation}
```

### 章节和强调

```latex
\section{问题重述}
\subsection{问题背景}
\textbf{问题一：} xxx   % 加粗强调
```

## 数学建模规范参考

如需领域判断，读取 `../_references/math_modeling_norms.md` 中的“论文写作”“图表与可视化”和“非数据图工具选择”小节。该文件只作为规范知识库，论文结构仍按比赛模板和当前赛题内容决定。

## 附：图与排版风格参考（可选遵循）

> 以下图风格与论文排版要点供本阶段遵循。可先按此组织，后期微调。

图风格：
- 全篇配色统一、克制（一组协调色板，避免每张图各自为政）；标题/坐标轴/图例字号一致。
- 关键图要能独立看懂：坐标和图例清晰，图题交给论文 caption，避免内外双标题。
- 对生成的每张图可附 `质量标记`（如分辨率/是否通过检查），便于验收阶段核对。
- 图按"问题-用途"命名（如 `fig_<question>_<purpose>`），代码路径与图一一对应、可复现。

论文排版（写作与版面）：
- 公式用真实排版（LaTeX 数学），不把公式当图片或纯文本塞。
- 结果用表承载（参数表/对比表/稳健性表），正文叙述只挑重点，不罗列全部中间数。
- 页数口径与上限以 config/publication.json 和当前明确要求为准；正文/附录分工与实际页数检查执行 docs/PUBLICATION.md。
- 各问依次写清所用模型、求解与结果分析。优化模型明列其决策变量、目标方向和约束，其余模型按步骤 4 说明。
- 数值必须来自 `RESULTS_REPORT.md`/`ROBUSTNESS_REPORT.md`，禁止编造；引用真实文献（来自 LITERATURE_DIRECTION 可核验条目）。

### 动态交回规则（当写作中发现前序阶段错了）
写作过程若发现代码结果与建模结论不一致、缺关键数值、或明显是 4Coding-and-computation/6Robustness 的产物错了（而不是单纯排版问题），禁止编造数值硬写。此时：
1. 创建 `reports/HANDBACK_REQUEST.md`，内容格式：
   ```
   target: <回退目标：code / robustness / audit / analysis>
   reason: <一句话说清不一致在哪、缺什么、期望修什么>
   ```
2. 停止当前写作阶段并结束本轮（不要继续写下去）。
编排器会把它作为回退建议交给用户决策（黄灯面板），确认后才补跑。

若只是措辞/结构问题或数值已在报告中可查，直接使用，不触发交回。
