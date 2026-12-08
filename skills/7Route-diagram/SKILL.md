---
name: 7Route-diagram
description: "数学建模图示与渲染阶段。读取 4Coding-and-computation 交付的 figures/data + DATA_MANIFEST + figure lock，自行选择视觉编码并写 figures/spec，渲染所有数据图；同时读取 ②/④ 的方法事实，合并 METHOD_INVENTORY 并做唯一的机理图 draw/integrate/merge/skip 决策，生成技术路线图、子问题求解流程图、模型结构图、数据处理流程图等非数据图示，并导出论文可引用 PDF。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 数据图渲染与非数据图示

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

本 skill 承接 `4Coding-and-computation`。④/⑦ 已解耦：④ 只交数据与事实层
（`figures/data/<id>.npz` + `figures/DATA_MANIFEST.json` + `figures/<id>.lock.json`），
**本阶段是数据图视觉编码与渲染的唯一拥有者**，同时负责论文中的非数据型图示（技术路线图、
求解流程图、模型结构图、数据处理流程图、变量关系图、指标体系图等）。

## 速查：输入 / 产物 / 检查命令 / 失败归属

| 环节 | 核心输入 | 本阶段产物 | 必跑检查命令 | 失败归属 |
|---|---|---|---|---|
| 0. 跨阶段叙事分镜 | `ANALYSIS_MODELING_REPORT.md`、`RESULTS_REPORT.md`、`ROBUSTNESS_REPORT.md`、`CLAIMS.json`、`METHODS.json`、`IMPLEMENTATION_NOTES.json` | `reports/FIGURE_STORYBOARD.md` | 运行 `director/mechanism_select.py --root . --markdown`，核对 5 类理解摩擦触发器并把主动机理图写入 `MECHANISM_DECISIONS.json` | 漏掉代码新引入方法/几何机理图由 **⑦ 补齐** |
| 1. 环境与选型链 | `figures/DATA_MANIFEST.json`、`figures/*.lock.json`、`reports/CLAIMS.json`、`reports/FIGURE_TASKS.md` | `reports/FIGURE_CONTEXT.json`、`reports/panel_candidates.json`、`reports/panel_shortlist.json`、`reports/figure_map.json`、`reports/color_plan.json`、`figures/spec/*.json`、`reports/panel_plan.json`、`reports/VISUAL_REVIEW.md` | `figure_lock.py verify --root .`、`director/check_figure_map.py`、`director/gate.py .` | `[lock:data]` 停并挂起等人工确认；`[lock:contract]` 或 `figure_map` 错由 **⑦ 就地修** |
| 2. 单图试画与独立登记 | `reports/figure_map.json`、`reports/panel_plan.json`、`figures/spec/*.json`、`figures/data/*.npz` | `figures/design/<id>.json`、`tmp/figures/<id>/preview.png`、`figures/<id>.{pdf,svg,png}`、`figures/source_data/*`、`figures/<id>.meta.json`、`figures/manifest.json`、`reports/FIGURE_LAYOUT_<id>.json` | `director/preview_panels.py`、`director/render_figure.py --root . --figure <id> --final`、`python -m lib.visualization audit`、`audit_studio.py --root .`、`check_figure_mix.py --root .` | 画法/图例/字号/配色/`figures/spec` 与 manifest 图注文字由 **⑦ 就地修，不许往上交**；缺数先 `derive_views` / 换编码 / `limited` |
| 3. 合成图与机理/3D 图 | `reports/METHODS.json`、`reports/IMPLEMENTATION_NOTES.json`、`figures/composite_plan.json`、`docs/GEOMETRY.md` | `reports/METHOD_INVENTORY.json`、`reports/MECHANISM_DECISIONS.json`、`figures/make_composites.py`、`figures/fig_geometry_<part>.*`、`reports/FIG_GEOMETRY_3D_QA.json` | `render_composites.py --root .`、`check_mechanism_decisions.py --root . --stage drawio`、`check_geometry_decisions.py --root .`、`qa_physical3d.py` | 机理决策/场景几何/3D 标签越界由 **⑦ 就地修** |
| 4. 路线图与图计划 | `reports/ANALYSIS_MODELING_REPORT.md`、`reports/RESULTS_REPORT.md`、`figures/manifest.json` | `reports/ROADMAP_DESIGN.md`、`figures/fig_roadmap.{drawio,pdf,png}`、`reports/FIGURE_PLAN.md`、`reports/DRAWIO_REPORT.md` | `check_layout.py figures/fig_roadmap.drawio --flow`、`check_renderer.py --root .`、`check_roadmap_design.py --root .`、`check_figure_plan.py --root . --stage drawio`、`python -m lib.problem_contract --root . --stage drawio` | 路线图/图计划/`absorbed_by`/轴标题问题由 **⑦ 修**；论文 `\paperfigure` caption 或正文措辞标 `write` 交 **⑨** |

## 阶段边界

- 本阶段负责：**所有数据图的视觉编码、合成与渲染**（`figures/spec/<id>.json`、
  `figures/composite_plan.json`、`figures/make_figures.py`、`figures/make_composites.py`、
  PDF/SVG/PNG、`figures/source_data/*`、`figures/<id>.meta.json`），以及 DrawIO 源文件、
  非数据图 PDF、图示生成记录。
- ④ 交 `figures/data` + `figures/DATA_MANIFEST.json` v2（claims/structures/fields.roles）+
  `reports/CLAIMS.json` + `figures/*.lock.json`；本阶段**不重算、不改**数据包，也不改
  manifest 的 claims/structures/fields/statistics。
- 本阶段的视觉权限：从 `reports/panel_candidates.json` 的候选池选 atlas；写/改
  `reports/figure_map.json` 的 `atlas` / `bundle` / `field_map` / `why` / `alternatives`，
  以及 `figures/spec` 的布局、面板顺序、`axes_mm`、`legend(loc=)`、`bbox=`、`xlim`·`ylim`、
  `clip_on`、色标档界 `levels`、`gamma`、字号、线宽、`edgecolor`、抽稀 `ccount`·`rcount`、
  caption 与标题文字。
- 本阶段**不许**：改 `figures/data`、manifest 的 claims/structures/fields/statistics、
  `figures/*.lock.json`、`code/`、`results/`、任何 `*.npz`、
  `figures/manifest.json` 的 `sources` 字段、claim 的语义（那是 `4Coding-and-computation`
  的事）、`reports/RESULTS_REPORT.md` 的数值结论、重跑模型。
- 改完的硬判据（逐条都要满足，缺一条就说明这次要动的是"数值或口径来源"⇒ 那才走交回）：
  ① `figures/data`、`figures/DATA_MANIFEST.json`、`figures/*.lock.json`、`code/`、`results/`、
  所有 `*.npz`、`figures/manifest.json` 的 `sources` 与改动逐字节相同（`figure_lock verify`
  会替你核前两项）；spec 是你自己的产物，可以改，但 claim/statistics 必须与 manifest 一致；
  ② 重跑渲染脚本（`figures/make_figures.py` / `figures/make_composites.py`）重渲 +
  重新登记 + 重新目检（自述要写实际看到的，别照抄旧 note）；
  ③ `python -m lib.visualization audit` PASS + `figure_lock.py verify` PASS。
- 按 ⑧ 回执就地修画法、图注、选型和图计划。⑤⑥在开画前验收数据。若⑧查到冻结输入异常，
  驱动保留证据并挂起等人工确认。图面返修用现有数值。

## 解释设计与局部精修

先确认项目 Python 能启动。若权限或进程启动失败，至多试一次已配置的等价工具。仍失败时，
在 `DRAWIO_REPORT.md` 记录实际错误、缺失成品和未验证项，保留冻结输入。

解释方程、边界、离散或坐标变换的关键机理图，选模板前按 `references/explanation.md` 定本图要讲清的计算关系。先在 `explanation` 写出模型依据和对应图元，再选视图、组件与布局。
候选的 `adapt.mode` 表示适配策略；`readiness` 表示已核实的执行条件。先看分层 `panel_shortlist.json`（`ready` / `adapted` / `custom_evidence` / `adaptation_hints`），量纲或序列数量不匹配时按 `adaptation_hints` 在现有模板内适配（双轴 `D111`/`D78`、`secondary_overlay` 或 `based_on: Dxx`），不平地重造；必要时展开全池。
compose 草稿默认只规划；决定采用后用 `--execute-plan` 执行同一份计划，再建 spec。派生与来源认证沿已有协议，⑥来源仅按 `docs/ROBUSTNESS_SOURCES.md` 使用已认证标量。
首轮从最难读的主证据或关键机理中选 1–2 张重点图，按 `references/explanation.md` 比较构图、精修首选并在 `VISUAL_REVIEW.md` 留样。交审前查看全篇图集。已有 polish queue 先用 `python -m lib.visualization.polish_queue --root .` 校验；无效请求不执行，结构有效不等于已被应用。

### 高分视觉构图范式与四类硬伤拦截

- **四类优先采用的高分构图范式**（重点图与机理主图优先选用，细则见 `references/figure-paradigms.md`）：
  1. **多视图共坐标解耦**：含几何/机理锚点或双向对比的图，优先共享空间轴或时间轴并排/上下对齐（`pair`/`stack`），不让读者跨页脑补对应关系；
  2. **视觉主次与工程阈值红线**：背景参考线/基线退灰，响应面或参数扫描仅用单一高亮符号标最优/推荐点，并直接绘出工程上下界或切换阈值线；
  3. **速览结构与精确分量分离**：结构/机制图负责拓扑与因果流向，另配同尺度条形图或点区间图给出精确分量数值；
  4. **不确定性与灵敏度并置**：预测主线配置信/预测带（不画裸均值线），多参数敏感性合并为同尺度对比面板，不拆成零碎单线图。
- **四类交付前必拦硬伤**（⑦ 自检拦截，⑧ 发现即判 FAIL）：① **空图体/白框图**（核 `review-packet` 的 `empty_body` 并目检 PNG）；② **最优点符号或趋势与正文相反**（核 `source_data` `[min, max]` 与图内高亮标注/结论）；③ **轴单位缺失或柱图截断零点夸大差异**；④ **跨图同实体异色、标签出框或图号重复**（核 `color_plan.json`、`FIGURE_LAYOUT_<id>.json` 与 `caption_inventory.py`）。

## 必须产出

在当前工作目录创建或更新：

```text
figures/
  make_figures.py                    # 声明式/custom 渲染器（本阶段拥有）
  make_composites.py                 # 合成图入口（本阶段拥有）
  composite_plan.json                # 合成图清单与 absorbed_bundles
  design/<id>.json                   # 单图设计锁（build_panel_plan --write-designs / render_figure 维护）
  <id>.pdf / <id>.svg / <id>.png     # 数据图成品
  source_data/<id>__<panel>.csv      # 逐面板来源数据
  <id>.meta.json                     # language/width/counts/intervals/exclusions
  fig_roadmap.drawio
  fig_roadmap.pdf
  fig_flow_q1.drawio
  fig_flow_q1.pdf
  fig_geometry_<part>.pdf / .png     # 第五类，按需；Route A/B 成品（每部分一张）
  fig_geometry_<part>.scene.json     # Route B 的投影/相机/标签记录（Route A 可无）
  make_geometry_3d.py                # 第五类可复现源脚本（本阶段拥有）
  ...
reports/CLAIMS.json               # ④ 写的 claim 命题表（figure_map 的输入；⑦ 只读）
reports/METHODS.json              # ② 写的方法事实（只读）
reports/IMPLEMENTATION_NOTES.json # ④ 写的实现差异（只读）
reports/METHOD_INVENTORY.json     # 本阶段合并后的方法事实（不写决策）
reports/MECHANISM_DECISIONS.json  # 本阶段唯一决策：draw/integrate/merge/skip
reports/figure_map.json           # figure ↔ claim ↔ panel 路由表
reports/panel_plan.json           # 每面板 role/atlas/fields/rect_mm/布局签名
reports/FIGURE_LAYOUT_<id>.json   # 文本包围盒实测遥测（render_figure --final 自动写）
reports/VISUAL_REVIEW.md          # 构图/配色/重复理由（无 _待填_）
reports/DRAWIO_REPORT.md
reports/FIGURE_PLAN.md            # 本阶段定稿：放置/body_must/absorbed_by/尺寸/章节
```

数据图清单 = `figures/spec/*.json` + `figures/composite_plan.json`：声明式 spec 每张
都要有成品与 meta；合成图按 `composite_plan.json` 的 id 登记。`[lock:advisory]` 的旧图
可以暂缺，但本轮新交的图不能缺。

**构图纪律（高信息密度单图与同尺度并排优先，禁止 4 合 1 仪表盘）**：数据图默认优先使用**高信息密度单图**（通过 `options` 声明式挂载 `zoom_inset` 局部放大、`threshold_band` 阈值带、`stat_note` 无框统计摘要、`callouts` 关键点引线与 `color_mode: "sequential"` 渐进色阶）或 **1×2 同尺度并排对比**（`side_by_side` / `stack`）；2×2 仅允许用于同质多情景 Small Multiples，禁止把 3–4 个异质面板硬塞进 2×2 仪表盘，也禁止默认添加底部 KPI 卡片条。`render_specs.py` 渲染声明式单图/并排图，`render_composites.py` 仅在确实需要异质联动时把 2 个（极少 3 个）互补面板合成为一张图。场图 claim 至少给一张 `field_contour`/`field_heatmap`，不要退化成多条折线。
在开始画图前，先按 `references/execution-and-report-template.md` 的 **Step 0a** 读取 ②/④/⑥ 报告与 `IMPLEMENTATION_NOTES.json`（含 `added_methods`）产出 `reports/FIGURE_STORYBOARD.md`，并用 `references/mechanism-decisions.md` 的 **5 类理解摩擦触发器**主动识别需要解释的几何、边界、坐标系或新算法结构图。

**数量纪律（图 1 必出，其余少而精）**：

- `fig_roadmap`（论文里的图 1「分析流程图」）是硬性要求，不是可选 ——
  「（可选）流程图/架构图」那种说法不适用。`python lib/web/check_skeleton.py` 会核它
  有没有出现在 `paper/sections/1_restatement.tex`、栏宽是否 ≥0.85。本阶段必出这一张。
- 除此之外，竞赛论文**只需要 2–4 张**非数据图，流程图最多再 1 张。这些是按需：
  要画才说明它解释了哪个别处讲不清的东西。
- `fig_pipeline`/`fig_model`/`fig_index_system`/`fig_decision_tree` 等只在本题真有对应结构时才画，
  没有就在 `reports/DRAWIO_REPORT.md` 写一句"本题无独立数据处理链路/无分层指标体系，故不画"即可——
  不需要为没画的图编理由。宁可少而精，也不要凑数量。

**什么才算流程图**：有判断/分支/循环/迭代的求解过程（如"是否收敛→否→回到第 3 步"）。
"输入 → 模型 → 输出"三格直串不是流程图，那是把正文一句话画成了图，不要画。

**单图规模上限（防"把整题塞成一张巨长的图"）**：
- `fig_roadmap` 按 `references/route-diagram.md` §5 的 **20–35 个框、层级 ≤ 4 层**（不是 ≤ 12；每个框仍只放一个事实）；其余非数据图按小图口径 **节点 ≤ 8 个、层级 ≤ 3 层**。横向展开宽度不超过版面宽（≈160mm）。
- 超了就拆成两张（按子问题或按阶段），或把可枚举的细节改成论文里的表格——
  表格读起来比一张塞满字的巨图快得多，也更专业。
- 流程框文字 ≤10 字/行、最多 2 行；长解释和推导留正文。流程节点上限不用于离散网格节点；几何对象的必要短数学标注按 `references/explanation.md` 绑定用途与模型来源。

## 渐进式参考手册（按步骤按需加载）

> 主文件只保留速查表、阶段边界与质量护栏；画图前按任务类型按需加载参考文档：

| 触发时机 / 场景 | 必读参考文档 |
|---|---|
| 动手前必读：当前定稿样式（图宽、配色、字体、图例） | [references/locked-style-spec.md](references/locked-style-spec.md) |
| 渲染与优化数据图（`render_figure.py`、选图决策、5 分自评） | [references/data-figure-workflow.md](references/data-figure-workflow.md) |
| 画非数据图示（技术路线图/架构图/流程图）与一张大图多小图规则 | [references/non-data-and-layout.md](references/non-data-and-layout.md) |
| ⑦ 标准执行步骤与 `DRAWIO_REPORT.md` 报告骨架 | [references/execution-and-report-template.md](references/execution-and-report-template.md) |
| 绘制技术路线图 / 机制决策 / 3D 物理立体图 / 解释设计 | [references/route-diagram.md](references/route-diagram.md) · [references/mechanism-decisions.md](references/mechanism-decisions.md) · [references/physical-3d.md](references/physical-3d.md) · [references/explanation.md](references/explanation.md) |
| 图面范式库与论文图自检清单 | [references/figure-paradigms.md](references/figure-paradigms.md) · [references/paper-figure-checklist.md](references/paper-figure-checklist.md) |

## 出图后立刻验

- **图有没有被登记与目检**：`python -m lib.visualization audit`。按
  `_references/gate_reporting.md` 的口径报：零图零清单不是「图没问题」，是 `NA`。
- **字体嵌入在源头设**：出图脚本照 `lib/visualization/charts.py:78` 设
  `pdf.fonttype=42` / `svg.fonttype=none`；终件 PDF 的字体嵌入由 ⑭/⑮ 的
  `pdf_fonts` 统一验（它只查 paper/、paper_appendix/、产物/，不查 figures/）。

## 质量要求

- 图示服务论文论证，不为装饰而画。
- 每张图必须能对应到`reports/ANALYSIS_MODELING_REPORT.md` 中的真实方法。
- 数据图由本阶段按 `figures/spec/*.json` 渲染，不得另起一套数据、另算一份结果。
- 论文阶段引用的非数据图都应有 `.drawio` 源文件和 PDF，或者在 `reports/DRAWIO_REPORT.md` 说明导出失败。

## 数据问题：本阶段只记账，不直接交回

> **画法与 `figures/spec`/manifest 图注文字类的缺陷，一律就地修，不许往上交**：色标档界读不出、
> 标注被轴裁掉、图例压线、`figures/spec`/manifest 的 caption 数字写错 —— 都在本阶段授权里
> （见「阶段边界」）。论文 `\paperfigure` 的 caption 或正文措辞仍归 ⑨。

本阶段是**作图环节，不是数据审计环节**：claim 需要的字段/网格是否真的存在、manifest 的
claim 是否被 bundle 支撑，由 **⑤ 结果可信度审计 / ⑥ 稳健性** 负责。⑦ 不做数据充分性
判定，也不写 `reports/HANDBACK_REQUEST.md`。遇到以下情况：

- `figure_lock verify` 报 `[lock:data]`，或 manifest 的 claims/structures/fields 与锁
  不一致：停止数据图渲染，在 `reports/DRAWIO_REPORT.md` 记下 `figure_id`、锁前缀和原始
  报错，保留冻结证据等人工确认，并记 `KNOWN_DATA_ISSUES`（严重时 withheld）。
- 某个编码画不出来但候选池里还有别的模板：换编码，不交回。
- 所有编码都撑不起 claim：先用 `derive_views.py` 的 allowed op 切视图；仍不够就照最好的
  可用编码作图，写图级 `claim_support: limited` + `limitation`。**不要编造数据充数。**

这样 ⑦ 的失败面只有"图没画好"，数据对错不会被混进画图阶段。
## 数学建模规范参考

如需领域判断，读取 `../_references/math_modeling_norms.md` 中的“图表与可视化”和“非数据图工具选择”小节。该文件只作为规范知识库，不要求为了凑数量生成额外图示。
