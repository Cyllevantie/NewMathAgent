# 写作工作流（步骤 0–3：引擎、模板、角色结构与图表预算）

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
