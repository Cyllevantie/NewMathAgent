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
候选的 `adapt.mode` 表示适配策略；`readiness` 表示已核实的执行条件。先看已就绪 shortlist，必要时展开全池；未覆盖的配方按待确认处理，不把策略当作就绪认证。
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

**支撑图先走合成图层**：`render_composites.py` 把 1–4 个面板拼成一张图；`render_specs.py`
只画单面板或 recipe 能完整表达的图。只有图库和自由组合都覆盖不到的 claim，才在
`figures/make_figures.py` 的 custom 分支里写。场图 claim 至少给一张
`field_contour`/`field_heatmap`，不要退化成多条折线。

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

## 0. 当前定稿样式（先看这一节，再看后面的通用规则）

- **论文主图**：每个问一张主图，走 **claim → 候选池 → figure_map → spec → 渲染** 的 director 链。
  先读 ④ 已写的 `reports/CLAIMS.json`、`figures/DATA_MANIFEST.json` 与
  `reports/FIGURE_TASKS.md`（不重写 CLAIMS）：每条 claim 一个命题，`claim_type` 取
  trend/spatial_structure/distribution_shift/contrast/ranking/composition/
  relationship/response_surface/threshold_event/sensitivity/convergence/mechanism，
  `evidence_refs` 指向 bundle 字段或 results，`falsifier` 写可证伪条件。写 figure_map
  前先跑
  `python skills/research-figures/director/recommend_panels.py --claims reports/CLAIMS.json --out reports/panel_candidates.json --shortlist-out reports/panel_shortlist.json --quiet`。
  先读 `panel_shortlist.json`。每条 claim 最多三项，含通过真实数据试绑的
  `atlas / bundle / fields / field_map`。选其中最能表达结论的一项，复用其绑定并先出一张小样。
  某条 claim 的短名单为空或没有合适画法时，再查完整候选池里该 claim 的
  `readiness / when / avoid`，只核对计划选用的模板。
  `--pool-mode applicability` / `family` 只作对照或调试，不是默认流程。家族表仍参与
  排序、覆盖统计和多样性检查。
  hero 的**角色门禁**仍要求 `applicable="hero"`（或用 `hero_exception` 说明），
  但这是成图后的检查，不是候选池的先验过滤；有合适的 `support` 级候选时优先给
  hero 配一个，不要拿 hero 级模板硬当 support；确实没有合适 support 才留空。
  **support 面板必须从该 claim 的候选池里选**；池外 support 直接 FAIL，
  `off_pool_reason` 不再豁免。池内没有合适编码时改用 `custom:<primitive>` + `based_on`，
  不许退回 D16 这类旧 figure_map 的默认柱图。
  如果候选池里没有能承载的 atlas（典型是 series 型 threshold claim 只剩 D95），
  生成器会给出 `custom:threshold_timeline` / `custom:ecdf`；它们是 `studio` 基元的
  声明式面板，`render_panels` 直接画，不用手写 figure.py。field_map 写
  `series`（x/y/label）和 `level`，见 `director/custom_panels.py`。
  所有 `custom:*` 面板优先写 `based_on: Dxx`：选同家族、候选池里分数最高的原子模板，
  先从该模板的 `figure.py` 抄坐标轴、图例、标注和配色，再改数据绑定；
  **不要从零手写一套画法**。确实没有模板/基元可复用的极特殊情况才允许自写，
  写 `custom_reason` 或 `single_encoding_reason` 记录原因即可，**不设人工复核门**。
  `build_specs` 缺 `based_on` 时按候选池自动补；有 `custom_reason` /
  `single_encoding_reason` 时按自写处理，不强制补 `based_on`。
  **同一图族（如 `fig_q3*`）的多张 support 图尽量不跨图重复同一 atlas / 同一 visual encoding**
  （例如 `fig_q3_h_m`、`fig_q3_c_air`、`fig_q3_ident` 都用 D71 的 `dot_rank`）。
  同一张图内部的 Q3/Q4 配对面板可以共用模板；跨图优先换池内另一个可绑定模板。
  池里没有第二个可绑定模板时，优先改用 `custom:synth` / custom 基元
  生成不同 mark type（dot / bar / lollipop / interval / line …），并写
  `based_on`。生成器给的 `balanced_pick` 是同题分散的起点：如果它给出了同题不同的
  可绑定模板，跨图重复直接 FAIL，`why_repeated` 不能豁免；只有 `balanced_pick`
  为空或与已选模板相同（确实没有第二个可绑定编码）时，才允许写 `why_repeated`
  保留。仍要按 `when/avoid` 和数据可绑定性复核。
  literal 的类型、来源和单位按 `docs/VISUALIZATION.md`「数据图契约」登记；实证结果不能改称标签或题给常量。
  已有 figure_map 时重跑候选加 `--used reports/figure_map.json`，已用模板降权；
  要一份多样性草稿加 `--diverse`（`diverse_picks` 只是按未用优先的分数贪心，
  仍需按 `when/avoid` 复核，不能盲用；D43/D33/D30 这类容易语义错位）。
  同一模板在同一图族（如 `fig_q3*`）的多张 support 图之间尽量不重复；池内没有备选时用 `custom:synth`
  换 mark type。`balanced_pick` 有不同可绑定模板时跨图重复直接 FAIL；只有
  `balanced_pick` 为空/相同才允许写 `why_repeated`。同一张图内部的配对面板
  重复（如 Q3/Q4 两列）也写 `why_repeated`。
  D30/D32/D33/D50/D61/D79/D80/D81 是 figure-only，只能整图使用，不能当面板。
  再写 `reports/figure_map.json`：`figures[]` 写
  `figure_id`、`figure_level=main|support`、`section`、`primary_claim`、
  `supporting_claim_ids`、`width_mm`、`height_mm`、`absorbed_bundles`；`panels[]` 写
  `panel_id`、`role`（hero/comparison/distribution/diagnostic/mechanism/robustness/
  support）、`claim_id`、`atlas`（见 `skills/research-figures/atlas/INDEX.md`）、`fields`、`why`。选定面板后先跑
  `python skills/research-figures/director/check_figure_map.py --claims reports/CLAIMS.json --map reports/figure_map.json`。
  `panel_binding_failed` 时按图 ID、面板和模板字段格式修 `field_map` 或换画法，再试绑定。
  绑定通过后，把已确认的选型及几何决策表写入 `reports/DRAWIO_REPORT.md`。完成导出和目检后补记录。
  再跑
  `python skills/research-figures/director/plan_colors.py --root . --map reports/figure_map.json`
  更新 `reports/color_plan.json`。同题返修沿用已有色样，只给新系列或场变量配色。再跑
  `python skills/research-figures/director/build_specs.py --claims reports/CLAIMS.json --map reports/figure_map.json --out figures/spec`。该入口同时核对并登记当前合成 IR。
  再跑
  `python skills/research-figures/director/build_panel_plan.py --claims reports/CLAIMS.json --map reports/figure_map.json --out reports/panel_plan.json`。
  写 `reports/VISUAL_REVIEW.md`（可先跑 `build_visual_review.py --map ... --plan ... --out ...`
  生成骨架，再把 `_待填_` 全部换成具体理由；`figures/OUTSIDE_WARNINGS.json` 有记录时
  还会生成 `## 框外警告` 表，重渲后跑 `--refresh-design` 刷新）；跑
  `python skills/research-figures/director/check_visual_repetition.py --map reports/figure_map.json --plan reports/panel_plan.json`，
  重复视觉家族/同一模板写 `why_repeated`，重复布局写 `layout_exception`；同一模板
  重复时先看 advisory 里的 `unused_pool` 备选，能换就换（D95 这类高频模板尤其）。
  **figure_map 必须在 spec 之前**：没有 figure_map 归属的 spec 不许存在；盘上遗留的旧
  bundle 名 spec 要先删除或迁移到新 figure_id，不能留成 orphan。主图在
  `figures/make_figures.py` 里用 `director/render_panels.py::render_bound`（spec 带
  `bundle` + `field_map`）或 `render`（面板已带 `data`）按 spec 的 panels
  渲染，panel 的 `rect_mm` 取 `reports/panel_plan.json`（由
  `director/build_panel_plan.py` 按 layout 策略生成）。figure_map 用
  `layout: {mode: single|side_by_side|stack|grid|mosaic}` 声明版式；`grid` 用
  `columns`+`last_row_full`，`mosaic` 用 `slots=[row,col,rowspan,colspan]` 表达
  上1下2/左1右2/左2右1/2×2；`stack` 由生成器读模板
  `STYLE.axes_rect` 反算 rect，保证上下排 axes 左右边对齐、x 轴标题共中心，
  不要手改 `panel_plan.json`。保留 spec 生成的 `options`：分类图按系列名称分配颜色，
  场图用量名和单位选色阶。手工指定颜色时，跨图可比较的同名系列保持同色。
  **槽位按图型选**：场图/机理图给宽槽；分布图（云雨/小提琴/直方图）给小槽，不占满宽；
  单序列折线不放进 3:1 以上的扁条；3 面板优先上1下2（场图+两张分布）或上2下1
  （两张线图+宽场图）。跑
  `python skills/research-figures/director/check_panel_aspect.py --map reports/figure_map.json --plan reports/panel_plan.json`，
  按 advisory 改版式。hero 面板承担该问
  主 claim，每张 1–4 个 atlas 面板。**问数由题目决定，不固定四问**：这里指数据主图，
  每问一张、有几问画几张；几何图另行按需判断，不要求每问一张。不要为了凑“四张”把两问
  硬拆成四张，也不要少画数据主图。画布默认 **160×100 mm**，
  内容多时最高 **120 mm**；超过先拆面板/拆图，不要靠加高画布。保存前调
  `director/page.py::assert_fit(width,height)`（A4 210×297 mm、正文实测内容框
  163.2×259.3 mm），超框直接报错。图内语言=模板语言（`reports/FIGURE_CONTEXT.json`；
  例如 CUMCM 当前模板解析为中文）；图内只写面板短描述（如「三时刻截面」），3+ 个异质面板按顺序用大写 A/B/C… 角标；
  `figure_text_guard` 在保存前拦截整图标题、小写 a/b/c 面板字母、`Panel a: …` 说明句和来源脚注。主图只走 figure_map，
  不新增 `figures/plate_*.py` 或旧的模板目录；本阶段最后跑
  `python skills/research-figures/director/gate.py .`（四个契约检查 + panel_plan +
  VISUAL_REVIEW + 孤儿 spec + `check_visual_quality` 的图例/配色/密度/版式自检）。
- **技术路线图**：参照 `references/route-diagram.md` 的 **flow1 问题路由树语法**
  （输入带 → 共用模型容器 → 条件菱形链 → 各问支链 → 结果文档/胶囊），但**不是照抄
  某一张参考图的坐标**。每题的输入、真实分支、支链数量和结果文档都不同，**构图要由
  你按本题的证据链自己设计**——就像 director 主图模块那样：模板只给语法和阅读
  顺序，不给固定骨架。`skills/7Route-diagram/assets/roadmap_templates/flow1.png` /
  `flow2.png` 是两张已生成的参考实现；`scripts/flow1_roadmap.py` 是**示例（2026A）
  的参考实现**，不是必选模板。可以改它的内容槽位、列数、支链顺序、结果文档排布，甚至另写
  生成器；但必须满足 `references/route-diagram.md` §5 的硬规则和 §6 的 8 条自检。
  每个问优先用 `config/visualization.json` 的 `roadmap_question_palette`（低饱和；没有才
  回退 `question_palette`）对应项上色；问数不是固定四问，超过现有 Q1–Q4 时按同一语义
  色阶补色，不要硬凑四个问题。图内方法名以本题 `code/` 与结果文档为准；不要写代码里
  不存在的方法/积分器名（例如把实际用的显式格式写成未实现的 Radau/Newton）。生成后先跑
  `python skills/research-figures/diagrams/scripts/check_layout.py figures/fig_roadmap.drawio --flow`，
  再按 §6 打开 PNG 逐框量；**不许出现悬空箭头、缺入口的支链、没有「是/否」标签的
  菱形出口**。
  **不要直接 `python figures/make_roadmap.py` 就交**：先在
  `reports/ROADMAP_DESIGN.md` 写本题的结构清单——题面有几个问、每个真实二选一是
  什么、每支链几步、结果文档几个、哪些框可以合并；再按这份清单画。参考实现的
  节点数量/顺序/列数只是某一份历史解法的形态，不能当作填空模板；本题结构不同就必须
  改列数/支链顺序/结果文档排布，甚至另写生成器。`DRAWIO_REPORT.md` 再写
  「结构选择 + 真实分支清单」和「逐框自检 8 条」；只放大画布不算修排版。
- **几何图**：按需画，不按问数凑。几何关系值得解释才画；几何不同的模型可以各一张
  （共用域一张、动域另起一张；文件名是命名示例，实际数量由本题模型决定）。同一模型
  需要拆成多张时，每张必须回答不同问题（整体/局部/剖面/参数化），不强制合并；没有
  几何/物理对象的问不配图。二维局部、截面与尺寸关系用等比例矢量图。物理立体图每张用
  180 mm 多视角画布，正文按 163.2 mm 置入检查字号。真正重复（同一问题/同一视图）的旧图
  删掉 PDF/SVG/PNG/scene.json 并从 manifest 移除。仅物理立体图逐张跑 `qa_physical3d.py`，
  并把结果合并写
  `reports/FIG_GEOMETRY_3D_QA.json`（`ok=true`，`parts` 用本题的 part 名；每个 part 里
  保留 qa_physical3d 的原始 `report`（嵌套 `pdf`/`png`/`scene`），交付层会递归读
  `errors`/`warnings`，只写顶层空数组会漏掉真实 QA 问题）。
- **支撑图不是“不进论文”图**：`FIGURE_TASKS.md` 里的 `support` 只说明它是支撑面板，
  最终放正文还是附录由本阶段的 `FIGURE_PLAN.md` 决定（`body_must=false` 的可选图两边
  都可以）。不要用 `included=false` 把一张有独立 claim 的支撑图藏掉，也不要因为一个
  panel 与主图重复就删整张 spec。同一 bundle 与主图同源时，先看能不能在
  它未用的编码家族重画（例如 3D 曲面换成带数字的 2D 矩阵热力图、散点换成配对区间/云雨图）；
  能重画就登记成独立图。只有**全部 panel 都被主图或合成图覆盖、且没有新 claim** 时，才写
  `absorbed_by=<承载图 id>`（保留 bundle/spec/lock，不单独出图）。不要硬编码某题图 id 的
  跳过名单——每轮用 `director/gate.py` 的 `check_evidence_registry` 现算证据键。
- **图级判重（主 agent 收尾必做；按 panel，不按整张 spec）**：同一 claim 的同一证据键
  `(claim_id, atlas, fields)` 只出现一次。主图 hero 已画的 3D 曲面/矩阵热力图/网络图/
  观测-预测平面对照（scatter/hexbin），以及被合成图 `absorbed` 的 bundle，不得再出同源同图型。

  **遇到重复不要先删，按顺序处理**：
  1. **优先补新图/新 claim**：从结果报告里找还没出图的独立证据（模型对照/消融、
     TSTR/负控制、敏感性汇总）——这是首选，既保留原图又增加信息；
  2. **换编码**：同一 claim 改到主图未用的家族（如 bar → profiles/dot_interval、
     scatter → paired_dumbbell/raincloud）；⑦ 直接在 `figures/spec/<id>.json` 里
     改 recipe/options/layout，但不得改 manifest 的 fields/claim/statistics；
  3. **全量覆盖才吸收**：只有一张 spec 的所有 panel 都被主图/合成图覆盖、且没有新 claim
     时，才按 `absorbed_by` 处理（保留 bundle/spec，不单独出 PDF），不要删 spec/panel。

  **不要因为一个 panel 重复就删整张多面板 spec**：
  `check_evidence_registry` 按 `(claim_id, atlas, fields)` 点名重复面板。部分重复时保留
  其余 panel（它们有自己的 claim），只处理重复的那个 panel。若 claim 依赖被改的 panel，
  交 ⑤ 复核、由 ⑤ 回 ④ 拆分 manifest 条目，不要自行改 claim。多 agent 的图全部回来后
  主 agent 跑 `python skills/research-figures/director/gate.py .` 直到无 issue；
  `render_specs.py` 只用于未被主图吸收的支撑 spec，`--include-duplicates` 只用于诊断。
- **全篇数据矩阵热力图只保留 1 张**：主图里的大矩阵也算；2×2/3×3 的因子对照表
  （如 q4_factor）按“表”处理，不占这个名额。第二张优先改成点图/柱/折线，或与同族面板
  合并；确无独立信息才按 absorbed 处理，不要只因为想压图量删图。
- **图内语言 = `reports/FIGURE_CONTEXT.json`**：所有主图/支撑图/流程图/SCI 模板拼图，
  解释性文字必须是模板语言；方法名/单位符号可保留拉丁写法，数据名/化学名/风格名/模块名
  按 `reports/FIGURE_LABELS.json` 翻译（`ctx.data_label` / `P.data_label`，见 ⑧ 的语言判据）。
  英文模板的数据显示名用 `FIGURE_LABELS.json:labels_en` / `labels.en.json`，不在图脚本里
  临时翻译中文句子。主 agent 汇总后跑 `audit_studio.py` / `check_roadmap_design.py`，
  英文说明句会被打回。
- **混排按 claim 选型，不设固定张数**：按候选池的 `when/avoid` 和
  `director/check_visual_repetition.py` 的 `family_panels`/`field_figures` 判断。
  连续轨迹/相轨迹/需要读斜率或交点的历史序列保留折线；分布怎么移动/变窄用
  `field_raincloud`/`raincloud`；只在少数检查点比较时用 `sampled_bars`/
  `grouped_bars`/`dot_interval`。敏感性优先并入承载它的主图，不按指标拆成多张。
  不要把所有图压成热力图或雨云，也不要全删折线。检查：
  `python skills/research-figures/data-figures/scripts/check_figure_mix.py --root .`
  （atlas 家族计数）与 `python skills/research-figures/director/check_visual_repetition.py`。
- **图计划落盘 `reports/FIGURE_PLAN.md`（本阶段必写）**：所有主图 / 支撑图 / 路线图
  都渲染、登记、复核完之后，先跑
  `python skills/7Route-diagram/scripts/build_figure_plan.py --root . --write`
  生成初稿；若盘上已有上一版 `FIGURE_PLAN.md`，用 `--write --force` 重建（旧 plan
  的 `absorbed_by` 会过期，不能直接沿用），再按实际复核结果修 `章节` / `放置` / `备注`。表头固定：
  `| id | 类型 | claim | 放置 | 章节 | 尺寸 | body_must | absorbed_by | 备注 |`。
  `类型` 取 `main`（figure_map 的 main 图）/`support`/`roadmap`/`schematic`/`data`；`plate` 只保留旧工作区兼容。
  - `放置`：`body` / `appendix`，是**推荐位置**，不是硬约束；`body_must`：`true` / `false`。
  - `body_must=true`：路线图、每一问的主图、题意/几何/求解流程示意图。它们**必须出现在
    正文、永远不能迁进附录**；⑭ 只有这一条是硬闸。
  - `body_must=false` 的附加图：**正文和附录都可以**，由 ⑨/⑭ 按版面决定；但同一张图
    不能同时出现在两个 PDF 里。`放置` 只是默认建议（`appendix` 表示优先附录），不是限制。
  - `absorbed_by`：该 spec 的**全部** panel 都没有单独出图、claim 由哪张主图或合成图
    承载（写承载它的 figure_map 的 main 图 id 或合成图 id；不要拿部分重复、仍单独渲染的图当例子）。
    被吸收的 spec 也要占一行，`body_must=false`、`尺寸=—`；**不要把它的 PDF 再插进论文**。
  - **部分 panel 重复**的 spec 不算吸收：`build_figure_plan.py` 会写 `absorbed_by=—` 并警告
    “有 panel 未被主图覆盖”。⑦ 必须渲染保留的 panel（或交 ⑤/④ 拆分 manifest 条目），
    不能整张跳过；
    渲染后 manifest 有它，计划下一版才会变成独立行。
  - `章节` 写预计插入的论文节（如「问题二结果」）；`备注` 写为什么在正文/附录/被吸收。
  - 图面预算：正文图按 `Σ(W×H)` 计，版心按 163.2×259.3 mm 折算；图注、上下留白另计。
    这张表是 ⑨ 留图面、⑭ 判「能不能迁」的唯一依据，不能只写在 `DRAWIO_REPORT.md` 里。
    若你改了 `放置`，顶部「成品图/正文图面」两行汇总也要同步改；检查器以表为准。
  - 写完必须跑
    `python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage drawio`，
    直到 PASS；⑧ 的机械地板也会跑它。缺 `FIGURE_PLAN.md`、漏登记 manifest 图/ spec、
    `body_must` 图没进正文/进了附录、同一张图正文和附录各出现一次、
    `absorbed_by` 指向不存在的图，都会被打回；`placement=appendix` 的附加图出现在正文**不判错**。
  - 图语义也要跑 `python -m lib.problem_contract --root . --stage drawio`：
    `PROBLEM_CONTRACT.json` 的 `figures` 会核对面板字段绑定、轴标题/色标、
    空间剖面横轴是否为空间坐标、可加量是否被画成百分比。`drawio` 目标的问题回本阶段；
    轴标题、`figures/spec`/manifest 的 caption 或图内文字问题回本阶段改；论文
    `\paperfigure` 的 caption 或正文措辞问题标 `write`，留给 ⑨。
- **`reports/FIGURE_TASKS.md` 是 ④ 的输入清单，不是本阶段的产物**：读它拿 claim/候选/
  非数据图改动项；不要覆盖它。最终计划写 `reports/FIGURE_PLAN.md`。
- 参考图都已在项目内：面板配色预览看
  `skills/research-figures/atlas/assets/color_previews/<Dxx>/*.png`；路线图模板看
  `skills/7Route-diagram/assets/roadmap_templates/flow1.png` / `flow2.png`。
  只看 hero 面积、面板短描述、语义色、间距和 KPI 条（图内标题归 ⑨），不抄内容/数值；不要依赖
  项目外路径（用户后续会删掉项目外的参考图）。

## 数据图渲染（第一优先，先做这一块）

开工先盘点数据层与 manifest，再动 draw.io：

```powershell
python skills/research-figures/data-figures/scripts/figure_lock.py verify --root .
```

- PASS（或只有 `[lock:advisory]`）⇒ 读 `figures/DATA_MANIFEST.json`、`reports/CLAIMS.json`、
  `figures/data/*.npz` 与已有的 `figures/spec/*.json`。
- 选型链：`director/recommend_panels.py` 生成 `reports/panel_candidates.json` →
  本阶段写 `reports/figure_map.json`（每个面板：`atlas` + `bundle` + `field_map` +
  `why`；主图另写 `alternatives`）→ `director/build_specs.py` 生成 `figures/spec`。
  ④ 交的是 `structures` / `fields.roles`；候选池按 claim 的**用途描述**展开
  （`claim_type/evidence_shape` 只给标签和先验），模板按 `name/when/description/primitives`
  打分；数据适配由 `adapt_panel` 判 `bind/degrade/derive/synthesize`，只有 `blocked` 出池。
  你只能在池内选（池外要写 `off_pool_reason`）。
  ④ 的 `../4Coding-and-computation/references/evidence-derivation.md` 是数据结构与派生规则；
  manifest 里的包由本阶段选编码/换家族/`absorbed_by` 处理，
  **不要反过来要求 ④ 删 bundle/claim**。主图承担每问的场/矩阵主视觉，
  support 用合成图把折线/柱/点/云雨/3D 组合起来（§5.4）。具体每张放几个面板、谁和谁拼，
  由你按 claim 和视觉重量决定，不套固定清单。
- **合成图层**：支撑图不是「一个 bundle 一张单面板」，而是 1–4 个异质面板合成一张图
  （柱 + 剖面、矩阵 + 剖面、时程 + 尾段、点图组）。在
  `figures/composite_plan.json` 写 `schema_version: 2` 的 `composites`：每张 1–4 个面板，
  每个面板写 `bundle / recipe / fields / field_mapping / options / axes_mm`，来源包可以不同；
  并写 `absorbed`（本图完整承载的 bundle 列表；只用了一部分就写 `[]`）。
  渲完 `render_specs.py` 后跑
  `python skills/research-figures/data-figures/scripts/render_composites.py --root .`；
  它会写 `figures/composite_plan.json`（含 `absorbed_bundles`）。被吸收的 bundle **保留**
  bundle/spec/lock，`render_specs.py` 会自动跳过，不要删 spec 或 panel。
  统计按**图**计：一张合成图里四个同类型面板只算一张图；同一张图里出现不同类型时，
  每种类型各算一次（`check_figure_mix` 已按这个口径统计）。
  没有 v2 计划时不生成合成图；不存在固定图库，也不存在“九张默认图”。
  超过 4 个面板会被拒绝——多出来的证据另起一张合成图，不要塞成一张巨图。
  面板按论证顺序排，主面板先画；自由组合仍受同一套图型/字号/文字规则约束。
  下面是**默认参考，不是硬闸**；实际排版、配比、数量由你按 claim、数据和版面自己定，
  目标是画面美观、种类多、颜色协调——不要为了守参考把图做丑。
  默认参考：线/柱/点/哑铃这类轻面板可以 4 个挤一张；场图、矩阵、3D、瀑布这类重面板
  建议一张只放 1 个并占大块（约 ≥28% 画布），最多再配 2 个轻面板；云雨算轻面板，
  建议 ≤3 个面板一起放。2 个面板建议两边都有内容（线 ≥2 条、柱/点 ≥3 类，或重面板/对比）；
  2 个面板左右并排，3 个面板“左大 + 右侧两叠”，4 个轻面板 2×2。画面尽量填满，
  不要只放一张大图旁边留大片空白。3D 响应面用 `quantity=response_surface`
  （coolwarm，蓝-白-红，参照 `rf_tpe_surface_replica`）。写计划时可省略 `axes_mm`
  用自动排版；有更好的构图就自己给 `axes_mm`。主图不受这些限制，由 ⑦ 按证据链自己决定。
- `[lock:data]` ⇒ 数据层在锁之后变了，**不要画**。本阶段不判定数据充分性、也不写
  `HANDBACK_REQUEST`：在 `reports/DRAWIO_REPORT.md` 记下锁失败，停止受影响的数据图渲染。
  驱动保留证据等待人工确认，图阶段只读冻结数据。
- `[lock:contract]` ⇒ 若只是 spec 自己改了 claim/statistics 或用了未声明的编码，改回
  manifest 的值/集合；若 manifest 的 claim/statistics/字段/可用编码与锁不一致，那是数据层
  问题，同样停止并记进 `DRAWIO_REPORT.md`，按冻结后输入异常处理。
  若只是 `meta.claim` 与锁不一致，**直接重渲**（`render_specs.py` 渲染前用
  `check_meta=False`，本来就允许用重渲修 meta）。

渲染规则：

1. 选型链：读 `reports/CLAIMS.json` + `figures/DATA_MANIFEST.json` → 跑
   `python skills/research-figures/director/recommend_panels.py --claims reports/CLAIMS.json
   --manifest figures/DATA_MANIFEST.json --out reports/panel_candidates.json
   --shortlist-out reports/panel_shortlist.json --quiet`
   生成候选池 → 先读短名单 → 写 `reports/figure_map.json`（每个面板写 `atlas` / `bundle` /
   `field_map` / `why`；主图写 `alternatives`）→ 运行上文 `plan_colors.py` →
   `python skills/research-figures/director/build_specs.py --claims reports/CLAIMS.json
   --map reports/figure_map.json --out figures/spec` 生成 spec。
2. `figures/spec` 是**本阶段的产物**；**不许改** `figures/data`、
   `DATA_MANIFEST.json` 的 claims/structures/fields/statistics、`reports/CLAIMS.json`、`lock`。
3. 每个面板用候选池里的 atlas（support 不允许池外）；同一图族（如 `fig_q3*`）的多张 support 图要按
   `balanced_pick` 优先换不同模板；`balanced_pick` 有不同模板时跨图重复直接 FAIL，
   只有它为空/相同才写 `why_repeated`。`custom:*` 面板优先写
   `based_on: Dxx`，从该模板的 `figure.py` 抄改坐标轴/图例/标注/配色，不从零手写；
   确实没有模板/基元时写 `custom_reason` / `single_encoding_reason` 自写，不复核。
   `figures/make_figures.py` 用
   `director/render_panels.py::render_bound`（spec 带 `bundle` + `field_map`）或
   `render`（面板已带 `data`），渲染后调 `studio.save_figure(...)`，
   sources 传 `studio.lock_sources(root, id)`。`save_figure` 会先验锁，锁不过直接拒绝。
4. 声明式 spec 可跑 `render_specs.py --root .`；它逐图验锁，一张失败只跳过该图。
   `render.mode="custom"` 的图由 `figures/make_figures.py` 用 `studio` 排。
5. 渲完按原判据：`python -m lib.visualization audit` PASS +
   `audit_studio.py --root .` PASS + 打开 PNG 目检 + review 签名；`audit_studio` 已内置
   `figure_lock`，锁/语言/来源数据/meta 一次查完。

**不要在数据层之外重算数值**：`figures/make_figures.py` 只能读 bundle；发现 bundle 里没有
需要的量，不要从 `code/outputs` 另取，也不要在 ⑦ 里重新求解。缺数据时按顺序处理：
① 用 `derive_views.py` 的 allowed op 切视图；② 换候选池里数据能支撑的编码；
③ 仍不够就图级 `claim_support: limited` + `limitation`，把图降为 support。
**不回 ④、不写数据/实验 backlog。**

## 出图工作流：先选图，再自评，再优化

不要拿到 spec 就一张张硬画。按下面五步走，把“丑图/废图”挡在登记之前。
选图时同时按 `references/paper-figure-checklist.md` 定面板短标题与颜色语义：每个面板先写结论式短标题，再定图型；同图同实体同色，跨图重复实体同色；热图与分类图各用适合的色板。

### 1. 数据驱动选图（triage）

先读 `figures/DATA_MANIFEST.json`、`reports/CLAIMS.json`、`reports/panel_shortlist.json`、
`figures/data/*.npz` 与 `reports/FIGURE_TASKS.md`（④ 的任务清单；返修时看
`DRAWIO_REPORT.md` / `FIGURE_POLISH_QUEUE.json`，不要读旧 `FIGURE_PLAN.md` 当输入），
对每张图回答：

- 它支持哪条 claim？claim 的 statement / `claim_type` / `evidence_shape` 分别给出什么用途标签？
- 候选池里该 claim 的 `adapt.mode` 是 `bind/degrade/derive/synthesize` 哪些？
  `missing/drop/fallback` 怎么处理？只有 `blocked` 出池；`required_fields` 只在
  `build_specs`/渲染阶段核对 `field_map`，不用来先验砍池。
- 选中的 atlas 是否在池内？**support 必须在池内**；池外 support 直接 FAIL。
  只有主图 hero 允许写 `off_pool_reason` 后留在池外；support 若要池外编码，改用
  `custom:<primitive>` + `based_on`，不要继续用旧的默认柱图。
- 同一图族（如 `fig_q3*`）的多张 support 图是否重复了 atlas / visual encoding？
  按 `balanced_pick` 优先换池内模板；如果 `balanced_pick` 给出了不同模板而仍跨图重复，直接 FAIL；
  只有 `balanced_pick` 为空/相同（确实没有第二个可绑定编码）才写 `why_repeated` 保留。
- 一张图只有 2 个面板、每个 ≤8 个 marks、同指标同 x 轴时，默认合并成一个面板
  用颜色/线型区分两条序列；同一 bundle 的两条序列必须合并，不能写例外。
  只有两个面板来自不同 bundle（不同单位/不同参照线/必须独立轴）才写
  `sparse_panel_exception`；`layout_exception` 不算。不要用“颜色块大/模板复杂”
  替代构图判断；优先单面板的信息密度、参考线和直接标注。
- `claim_type=convergence` 的面板必须编码**相对差/误差/GCI**，不能画绝对 t_dry 的
  平柱；没有现成相对字段时先 `derive_views` 派生，或用结果表里的 GCI 值。
- 有多个问题组（Q3/Q4）或多分面模板（D140/D139/D68）的图要写
  `color_semantics: question|metric|series|single`；非 single 还要写 `color_map`
  （标签→颜色）。模板 D72/D140/D141 支持 `color`/`color_map`，不要靠默认蓝。
  其他模板没有 `color/colors/color_map` 接口时，非 single 会被
  `template_color_unsupported` 拦住；换可配色模板或降为 single，不要硬套。
- 图例是编码的一部分，不是装饰：多序列面板不要写 `legend: false`。
  每个图例必须放在**对应面板的上方**，不能画在整张图顶部做全局图例；
  `render_panels` 会把模板里画在 Axes 内的图例抬到该 Axes 上方，并拒绝
  多面板的 `fig.legend`。
  超过 4 条时用紧凑多列（D16 为 3 列 × 3 行），`build_panel_plan` 会为
  底行图例增加行距、为顶行图例增加上边距。直接标注可以替代图例，但必须
  每个 series 都有标注；`build_specs` 会拒绝把 `legend` 关掉的 spec。
- 同一坐标区里若有多个物理量/组（`target`、`gas`、`variant` 等），
  不要全画默认蓝。D72/D141 会从未被 `field_map` 使用的分类字段自动生成
  `color_by` 并配图例；显式写 `color_by`/`color_map` 时按它生效。
- D49/D122/D07 等散点/配对模板按点数自动缩小 marker；显式 `point_size`
  只用于确实更空的稀疏面板，不要用它把稠密云的默认尺寸放大。
- hero 是否落在该 claim 的首发家族？不匹配就写 `hero_exception`。

把结论写进 `reports/DRAWIO_REPORT.md` 的「选图决策」表：
`figure_id | claim | claim_type/shape | 候选家族 | 选中 atlas | 淘汰理由`。

主图至少记录 **2 个不同家族的 alternatives**（带淘汰理由），并写进
`reports/figure_map.json`；`director/check_figure_map.py` 与
`director/check_figure_diversity.py` 会机械核对。
只有一个合理编码时写 `single_encoding_reason`；池外选择写 `off_pool_reason`，主图 hero 仍须满足角色适用性。编码已合适时，在既有候选预算内比较视图组织和主辅比例，不做候选全排列。

### 2. 候选生成（落 `tmp/`，不登记）

每个主图至少比较 **2 个不同家族的候选**（不是 2 个配色）。候选图一律渲染到
`tmp/figures/<figure_id>/cand_<n>.png`，**不要**写 `figures/`、不要 `save_figure`；
首次试画用
`python skills/research-figures/director/preview_panels.py --root . --figure <图ID>`，
打开 `tmp/figures/<图ID>/preview.png` 检查标注、留白和主辅层级。失败时按终端报错只修该图，
重建 spec 与 panel_plan 后再预览。
需要换编码时沿用同一冻结证据试画。已经选好面板时，重点图按 `references/explanation.md`
用 `preview_panels.py --candidate` 比较构图。选定后再把构图写回 `figure_map` 并重建 spec、panel_plan。
`fig_roadmap` 不适用「2 个配色」——按 §5A 生成 3–4 个**不同结构**的候选（路由树 / 泳道 / 变体）。

### 3. 自评（打开实际 PNG，在最终物理尺寸看）

逐张按下面六条打分（1–5），写进 `reports/DRAWIO_REPORT.md` 的「自评」表：

| 维度 | 判据 | 典型失败 |
|---|---|---|
| claim 支持 | 图一眼能看出 claim；没有多余信息 | 图画得很漂亮，但和 claim 无关 |
| 信息密度 | 有效绘图区占画布的大部分；没有“一大片空白只用上很小一块” | 右侧 55% 空白、9 宫格只用了 1 格 |
| 可读性 | 图例不压线、文字不压文字、字号 ≥ 最小字号 | 图例盖住曲线、标签跑出画布 |
| 灰度 | 黑白打印仍能区分 ≥5 条序列 | 只靠红/绿区分 |
| 语言/统计 | 图内语言=模板语言；n/区间/排除规则写清 | 中文图里整句英文；假 p 值 |
| 冗余 | 没有和另一张图重复讲同一件事 | 同一数据画了折线又画柱状 |

任一项 ≤2 分就回第 2 步换候选；不要“先登记再说”。

### 3.1 渲染后自检：⑦ 先判，不等 ⑧

⑧ 的机械地板会再跑同一批检查，但**它不能是第一次发现图例/配色/密度/版式问题的地方**。
`python skills/research-figures/director/gate.py .` 现在会额外跑
`check_visual_quality`；登记后再打开一次成品 PNG，在最终印刷尺寸逐张看：

- 多序列必须有图例或逐序列直接标注；spec 里不允许 `legend: false`。
- 同一坐标区里若有多个物理量/组（`target`、`gas`、`variant` 等），不得全部落成默认蓝；
  D72/D141 要写 `color_by`，或写 `color_map`/`colors`。
- 稠密散点（D49/D122/D07 等，通常 >200 点）不得再显式写大 marker 或粗线；
  模板会按点数缩放，确实要覆盖时给更小的值。
- grid 的不完整末行必须居中；图例、轴标签和上方/下方面板不能互相压住。
- 登记后 `figures/manifest.json` 的 `auto_issues` 必须为空（缺图例、文字互压、位图过小
  都会进这里）。

任一 FAIL 就回第 2/4 步改 spec 或生成器，**重渲染 + 重登记**后再交 ⑧；
在 `DRAWIO_REPORT.md` 的「渲染后自检」表写清改了什么、复验结果，不许写
“留给 ⑧ 看”。

### 4. 优化与定稿（串行登记）

选定候选后，用 `studio.save_figure(...)` 写成品、source data、meta 并登记 manifest。
**登记必须串行**：`figures/manifest.json` 是整份读—改—写，多个进程同时登记会丢条目
（`lib/visualization/evidence.py` 的进程内锁挡不住跨进程写）。定稿后再打开一次 PNG，
确认优化没有引入新的遮挡/裁切。

- **单图设计锁与独立登记**：
  - 跑 `director/build_panel_plan.py --claims reports/CLAIMS.json --map reports/figure_map.json --out reports/panel_plan.json --write-designs` 为每张图写入设计锁 `figures/design/<fid>.json`。
  - 预览不登记：`python skills/research-figures/director/render_figure.py --root . --figure <fid>`（输出到 `tmp/figures/<fid>/preview.png`，不改 `figures/` 与 `manifest.json`）。
  - 定稿或局部返修只重渲被改图：`python skills/research-figures/director/render_figure.py --root . --figure <fid> --final --caption "..."`（校验 `figures/design/<fid>.json`，调用 `studio.save_figure` 独立登记，并写 `reports/FIGURE_LAYOUT_<fid>.json`，不连带重渲未改图）。
  - 高分视觉范式与四类高频硬伤拦截清单见 `references/figure-paradigms.md`。

### 5. 多 agent 并行（默认：`fig_roadmap` 3–4 个结构候选）

**A. `fig_roadmap` 的候选面板（默认，不再可选）**

0. **先看用户参考模板**：`references/route-diagram.md` §0.0 的 `flow1` / `flow2`
   是**语法参考**，不是固定骨架。flow1 的“输入带 → 共用模型 → 条件菱形 → 各问支链 →
   结果文档”阅读顺序优先；本题如果分支数、支链长度、结果文档数量不同，就按本题重排，
   不要为了“像模板”把节点塞进不合适的列。flow1 装不下或各问没有真实路由条件时才用
   flow2 泳道。候选仍要比较，但不必逐像素复刻模板。
1. 主 agent 先按 `references/route-diagram.md` 定结构（flow1/flow2/混合）和内容清单；
   写清本题的真实分支（每个菱形二选一是什么）和各问支链长度；
   按 `../_references/stage_discipline.md` 八建 `.fma_panel_lock`。
2. 并行启动 3 个（最多 4 个）子 agent（优先 `config/agents.json` 的 `fig-candidate`；
   不可用时 general-purpose），每个画一个**不同结构/阅读方向**的候选：
   - C1 问题路由树（自上而下）；
   - C2 X 问泳道（共享上/下母线）；
   - C3 路由树的另一分组（按问分组 / 按方法分组 / 左→右）或泳道的变体；
   - 第 4 个只在 C1–C3 有明显缺口时加。
   **不允许只换配色/字号**；候选必须是不同结构或不同阅读方向。
3. 子 agent 只写 `tmp/figures/fig_roadmap/cand_<n>.{drawio,png}`（或 `.svg/.png`），
   自己跑 `check_layout.py` + `references/route-diagram.md` 的 8 条自检，返回：
   候选路径、结构、自检结果、已知缺陷。
4. 主 agent 收齐后**先删 `.fma_panel_lock`**，再在最终物理尺寸看 3–4 张 PNG，按 claim 支持 / 信息密度 / 可读性 /
   灰度 / 语言 / 冗余打分，选 1 个（可嫁接其他候选的局部），由主 agent 自己重画/合并定稿；
   **登记、导出、5.1 自检只由主 agent 做**。
5. 子 agent 不可用 → 主 agent 串行画 3 个结构候选，不许只画一个就交。
6. 成本：3 个候选约 1–2 分钟、约 3 倍绘图 token；比 ⑧ 打回一次便宜。

**B. 数据图 / 其他非数据图（按 `figure_id` 并行）**

图多（>4 张）或候选多时，按 `figure_id` 分组并行。硬规则同上：

- 每个子 agent 只碰自己那组 `figure_id`，只读 spec/bundle；
- 候选图只写 `tmp/figures/<figure_id>/`，不得调用 `save_figure`、不得写 `figures/`、
  `figures/manifest.json`、`source_data`、`meta`；
- 子 agent 返回：候选路径、推荐 recipe/layout、自评表、需要主 agent 执行的最终参数；
- **主 agent 收齐所有子 agent 的图后，先在候选阶段判重，再登记**：在 figure_map 里查
  `(claim_id, atlas, fields)` 证据键重复（`director/gate.py .` 会点名），再看同 bundle +
  同编码的支撑 spec；有重复按「新 claim → 换编码 → 全量覆盖才 absorbed」处理，不要删
  panel。**不要在登记前跑 `audit_studio.py` 当硬闸**：
  它读 manifest 登记、`meta.json` 与 source_data，这些要 `save_figure` 才存在；
  登记前跑只会得到「manifest 未登记」的假失败。
- 主 agent 收齐后**串行**跑 `save_figure` 登记，避免 manifest 丢更新。
  并行省的是“看图和试错”，不是“写登记”。
- **登记完再跑全局硬检查**：`director/gate.py .`（claim/figure_map/panel/重复证据 + 孤儿
  spec）、`check_figure_mix.py`（atlas 家族计数）、
  `audit_studio.py`（渲染后语言/source_data/meta）。
  有重复、英文说明句或图型堆叠失衡，打回对应子 agent 重做后重新登记；
  ⑧ 的机械地板跑的是同一批。

### 6. ⑧ 回执：按 figure_id 返修，不全量重渲

⑧ 判 FAIL 回来时，先读 `reports/FIGURE_REVIEW_REPORT.verdict.json` 的 `issues`：

- 按 `figure_id` 分组；**只重渲被点名的图**，其余图的 PDF/SVG/PNG、source data、
  meta 保持逐字节不变（自检：改前/改后对未点名图算 sha256，应完全相同）。
- 每条 issue 按 `fix` 执行（换图型/改 loc/裁 xlim/拆面板/改 caption），不要顺手改别的图。
- 数据层 `[lock:data]` 不是 ⑦ 能修的：不要重画，也不要写 `HANDBACK_REQUEST`；在
  `DRAWIO_REPORT.md` 记下锁失败，等待人工确认。
- `reports/FIGURE_POLISH_QUEUE.json` 里**没打回但可优化**的项：本轮只改点名的图，
  改完在 `DRAWIO_REPORT.md` 写“按 polish queue 改了哪些图”；没点名的图不动。
- 在 `DRAWIO_REPORT.md` 写一张「本轮改动面」表：`figure_id | 原问题 | 改法 | 复验`。
  ⑧ 下一轮只看这张表和它点过的图，不从头怀疑全部。

### 7. 返修编排：按 figure_id 只读诊断，主 agent 串行写

⑧ 回执按 `figure_id` 分组后，若 **≥2 张图互不依赖**，可以让子 agent 并行做**只读诊断**：

- 每个子 agent 只负责一个/一组 `figure_id`，读该图的 issue、PNG、spec 与
  `figures/make_figures.py` 的对应段，可在 `tmp/figures/<figure_id>/diag/` 写探针或局部截图；
- 返回：问题证据、拟写的 spec recipe/options/layout/caption、精确 patch
  （文件+位置+旧→新）、重渲命令、风险；
- 子 agent **不得**调用 `save_figure`，不得写 `figures/`、`source_data`、`meta`、
  `figures/manifest.json`，也不得改 spec/bundle；
- 主 agent 串行应用改动并 `save_figure` 登记；`manifest.json` 永远只有一个写者；
- 涉及数据层 `[lock:data]`、claim/统计口径或**多张图共用的布局/图注**时，不并行：
  数据层停止受影响的图并记账，布局/图注由主 agent 单改；
- 复验命令由主 agent 跑；未被点名的图的 PDF/SVG/PNG、source data、meta 保持逐字节不变
  （改前/改后算 sha256 对照）。

`fig_roadmap` 的 3–4 个结构候选仍按 §5A 并行生成，但**选型、合并、登记、导出**只由主 agent 做。

## 非数据图示：几何表达与篇幅排版

对于数学物理或空间关系问题，先阅读 docs/GEOMETRY.md（相对项目根），判断是否需要整体几何图与截面/投影配图。

**题意示意图：从题面出发，不要从"库里有哪个函数"出发。**
数理类题（运动/几何/受力/光学/空间结构/流程演化）几乎都能靠一张示意图把题意讲清楚，
它往往比多画两张流程图有用得多。做法是：

1. 先读题面，把题里真实存在的对象与关系列出来：有哪些实体、什么形状/位置、哪些量标在哪、
   什么在动/受力/受约束、哪些关系是题面给定的（只画已确认的关系，不画猜想）。
2. 为这些对象选图元——`lib.visualization.schematic` 提供通用图元，只负责画你给的东西：
   - `scene2d(xlim=..., ylim=...)` / `scene3d(azimuth=..., elevation=..., limits=...)` 建场景
   - `point` 标点、`segment` 连线（`arrow=True` 表走向）、`arrow` 画矢量（力/速度/方向）
   - `region` 画多边形区域/截面/可行域、`dimension` 标尺寸、`path` 画轨迹、`axes` 画坐标轴
   - `Scene.project()` 可把三维坐标投到视平面（正交投影，不计算遮挡）
   - 画完用 `lib.visualization.export.export(...)` 导出并登记来源
   - **`scene3d` 只适合点/线/箭头级的简单三维示意**；实体剖切、隐藏面、内部结构
     改用第五类 `fig_geometry_<part>`（见下文与 `references/physical-3d.md`）
3. 每张示意图只讲一件事，标签用题面/论文里的符号（与符号表一致），
   不要在一张图里叠三层含义；辅助线细而弱、主对象粗而深。

**数量按需分配，但先判重**：不是"全题只准画一张"，也不是"每问各画一张"。
先问这一问的几何是否真的与前面不同：只差时间窗/参数/输出、几何同构且回答同一个
问题 ⇒ **合并**成一张（同相机、同比例的双面板，或共用模型 + 参数标注）；同一模型
要讲不同问题 ⇒ 可以拆成多张，每张回答不同问题。所有问共用的方法细节通常只画一张；
若局部边界/参数化确实需要另讲，可再画一张局部图。没有几何/物理对象的子问题不配图。
判据是"这张图能不能让读者少读一段文字就懂"，而不是"总共几张"。

**演化与对比类必须用多面板，不要硬塞进一张**：
- 有"动起来"的过程（运动/传播/演化/收敛），用同一场景的两个（或多个）时刻并排表达：
  t₁ 与 t₂、初始态与终止态、迭代前与迭代后——各面板共享同一坐标范围与视角，否则读者无法比较。
- 对比类（不同参数/不同方案/优化前后）同理并排；面板标题写清各自状态（如「左：初始时刻」「右：终止时刻」）。
- 用 `schematic.scene2d_panels` / `scene3d_panels` 建共享画布，各面板按同一套坐标画；
  3D 多面板**必须共用同一 `camera` 与 `limits`**，否则形变会让对比失效。

**figure_map 里的几何面板走 research-figures 的 Scene IR**：如果几何关系是某条
claim 的面板证据（不是本节的整图示意图），先在 figure_map 面板写
`atlas: "custom:scene"` + `scene: {...}`（对象 + 关系，不写像素），用
`python skills/research-figures/director/check_scene.py --scene ... --width-mm <面板宽>`
校验；有硬的 `label_*`/几何缺陷时渲染会被拒绝。先查
`director/scenes/index.json` 的预设与机制 schematic，都不贴合才自写，
并写 `off_pool_reason`。环状站点/责任区分区直接用 `ring_voronoi`
（中心站 + n 个环向站，输出真 Voronoi 胞）；真圆弧和弧交点用
`arc`/`line_arc`/`arc_arc`；等距线用 `offset`（圆、凸多边形、折线）；
简单立体用 `extrude`（2.5D 斜投影，真相机 3D 走 `physical3d`）。图例要
放到坐标框外时用 scene 顶层 `legend_bbox` + `legend_loc`，框外注记用
`text.coords: "axes"`，并在 panel rect 留出空间。写法见
`skills/research-figures/director/scenes/README.md`。
draw.io 整图（技术路线、流程）仍走本节的 schematic/流程图路径。

**不要套现成形状**：`geometry.py` 里的 `sphere_section` 等是布局示例，不是"每道题都画球"的模板；
按本题几何选图元。若题面是纯数据/统计/优化问题（没有几何或物理对象），就不画示意图，别硬凑。

**物理立体 / 3D 剖切图不要用 `schematic.scene3d` 硬画**：它只做正交投影、
不计算遮挡，也不支持实心剖切。按第五类 `fig_geometry_<part>` 的 Route A/B 走
（见 `references/physical-3d.md`）：透明线框用 `style3d`，实心剖切用 `solid3d`，
计算结果场用 Route C（读 `figures/data`）。

## 通用绘图协议

读取项目根目录 `docs/VISUALIZATION.md` 的自定义图登记与视觉复核协议。根据本题实际方法选择图示，并登记来源、可编辑源和导出资产；目检后单独记录复核。

图中文字写成面向论文读者的方法、输入与输出；绘图报告不能用流程完成状态代替正文采用状态。

### 所有图共用数据图模块的画风与语言

数据图先读 `../research-figures/data-figures/README.md`；非数据图（**`fig_roadmap` 除外**，它按
`references/route-diagram.md` 生成）仍以 `research-figures/diagrams` 为主，只借用
`research-figures/data-figures` 的语言/画风 tokens。共同规则：

- 语言/宽度/字体以 `reports/FIGURE_CONTEXT.json` 的 `language` / `width_mm` / `font` 为准
  （例如 CUMCM 常解析为中文/160 mm/微软雅黑，英文模板常为 English/183 mm/Arial）；
  先跑 `python skills/research-figures/data-figures/scripts/resolve_context.py --write`，不要凭习惯写中文或英文标题。
- 数据图的图型、构图、配色、面板、图注文字，按 `skills/research-figures/data-figures/references/catalog.md` 与
  `composition.md` 选；`studio.py` 里已有的 recipe 直接用，不要从零手写。
- 允许把 2×2 折线改成场图/云雨/点区间/3D 曲面+投影；允许拆面板、重排、换色、改图注文字。
- **仍然不许**改 `figures/data/*`、`figures/DATA_MANIFEST.json` 的
  claims/structures/fields/statistics、`figures/*.lock.json`、`reports/CLAIMS.json`、
  `code/`、`results/`、`*.npz`、`figures/manifest.json` 的 `sources`、claim 的语义。
  spec 的布局/options/caption 归本阶段。必须动数值或口径来源时，停止并记账；
  机械地板报的 `[lock:data]` 由驱动挂起等待人工确认。⑧ 自己复核发现的数据疑点
  记入 `KNOWN_DATA_ISSUES`。
- 非数据图继续走 `research-figures/diagrams`（`fig_roadmap` 除外，见 `references/route-diagram.md`）；
  `research-figures/data-figures` 只管数据图/拼版图/机制示意，不替代 draw.io 路线图。

改完仍按原判据：重跑 `figures/make_figures.py` 重渲 + 重新登记 + 重新目检 +
`python -m lib.visualization audit` PASS；再跑
`python skills/research-figures/data-figures/scripts/figure_lock.py verify --root .` 与
`python skills/research-figures/data-figures/scripts/audit_studio.py --root .` 查锁、语言、来源数据、脚本静态项。

## 一张大图，其余一律小图（配色同源）

全文只留一张"大图"：`fig_roadmap`（论文里的图 1「分析流程图」）。它仍然破例：
可以宽、可以信息密度高；**配色不再是它独有的** —— 其余非数据图也可以沿用同一套
语义色，但尺寸仍守小图。它的位置是「问题重述」之后、「问题分析」之前
（参考件就是排在 图 1，然后才进第二节）—— 由 `9Paper-writing` 放进 `1_restatement.tex` 末尾。

### 别在登记路径之外渲染交付图（诊断用的渲染一律落 `tmp/`）

⑧ 绘图门禁会在本阶段启动时直接判 `figure_evidence_failed` ——
`env_drive: 数据、脚本、配置或图片已改变`，而逐条比对下来变的只有 `.pdf`/`.svg` 两个文件
（PNG、配置、脚本都没变）。原因：这两种格式内嵌渲染元数据（时间戳等），任何重跑都换字节 ——
只要渲染没走 `export()`/`register()`，manifest 的快照就对不上，审计必然判过期。
（⑧ 自己的探针把 `export` 换成真实现、写进交付目录，也会撞同一类。）

**规矩**：要重渲交付图就走脚本（`figures/make_figures.py` / `figures/make_flow_figures.py` ——
它们渲染完会自己登记）；只为看一眼/做对比而渲染的，输出落 `tmp/`，别碰 `figures/`。
判据：渲完之后 `python -m lib.visualization audit` 仍应为 PASS。

### `fig_roadmap` 的配色/语言：脚本一次生成对，不靠出图后再改

**唯一来源**：`skills/7Route-diagram/scripts/roadmap_style.py`。自定义
`figures/make_roadmap.py` 必须 `import roadmap_style`；
换配色只改这一个文件，所有路线图/流程图一起变。`flow1_roadmap.py` 已经这样做。

**语义色**（`roadmap_style` 封装）：输入：蓝底蓝边；共用模型：浅紫底紫边；
处理/问色：`roadmap_question_palette`；检验/校核：青绿底青绿边；
输出/结果：问色文档；判断：浅琥珀底琥珀边；开始/结束：绿底绿边。
**灰色不是语义色**：有文字的节点一律用上述语义色，灰色只允许虚线容器/箭头/辅助线。
`check_roadmap_design.py` 会把灰色节点判 FAIL，不要等出图后再手改 XML。

**语言**：图内固定词（开始/输入/共用模型/检验/结果/是/否）用
`roadmap_style.T("中文", "English")`；它和字体一起读 `reports/FIGURE_CONTEXT.json`
的 `language`/`font`。题目专有文字（指标名、工况名）仍要在生成时按模板语言写，
脚本不负责自动翻译。
**图内节点/标签不写 `x=y`**（`k=15`、`κ=5`、`迁移后 = 源值` 都不行）；用冒号/文字或
`k 15`、`κ 5`，等式留给正文（论文图注由 ⑨ 按短名词短语写）。**写完 `verts`、写 `.drawio` 之前先跑
`roadmap_style.assert_vertices(verts)`**：它会在生成阶段就拦住等号/`·`/内部文件名/
面板字母/来源注脚/灰框；`check_roadmap_design.py` 只是渲染后的第二道。

**小图同源**：`fig_flow_*` / `fig_pipeline` / `fig_model` / `fig_geometry*` 等
非数据图沿用同一套语义色；同类节点同色、同语义同色，只做语义区分，不做装饰色。
`fig_geometry*` 的物理立体图用自己的低饱和材质色，但仍不许用中性灰冒充“有配色”。

**规矩**：
1. 先生成、后登记：`figures/make_roadmap.py` 产出 `.drawio` 后直接导出 PNG/PDF；
   颜色/语言在脚本里已经是终态，不需要再改 XML 或事后翻译。
2. 换配色/换模板语言时改 `roadmap_style.py`（或 `FIGURE_CONTEXT.json` 的输入），
   重跑生成器并重出 PNG/PDF、重登记、重新目检。光重跑导出命令没用
   （导出只是把同一批旧颜色再转一遍）。
3. 判据：打开 `figures/fig_roadmap.png`，若任一有文字的节点是中性灰，或图内仍有
   与模板语言不符的说明句，说明这道没做；`check_roadmap_design.py` 会先拦一次。

栏宽照参考件写 `0.85\textwidth`，别缩到 0.7 栏（缩到七成栏宽会让节点字直接糊掉：
一张 954×1297 的竖版大图就是这么放错的）。下限由
`python lib/web/check_skeleton.py` 机械核。

**除它之外的非数据图（流程图、示意图）仍守：**

- 配色同源 —— 流程图、结构图、数据流图**沿用 `roadmap_style` 的同一套语义色**
  （输入蓝、模型紫、检验青绿、输出/起止绿、判断琥珀、问色取
  `roadmap_question_palette`），只做语义区分，不做装饰，
  且必须经得起灰度打印（明度/线型可区分，不能只靠红绿）。同类节点同色，
  跨图同一语义同色；`fig_geometry*` 物理立体图沿用低饱和材质色
  （热/湿/固体/剖面/箭头），不做高饱和装饰色。
- 几何/物理示意可以画三维（轴测） —— 圆柱、球、多层介质、
  空间坐标与方位这类本身就有三维结构的对象，用轴测图比硬压成二维剖切清楚得多。
  透视/正交要注明，遮挡要交代，投影有歧义时配一张二维剖切或投影。
  三维图的具体后端与自检见下面的「第五类非数据图」和
  `references/physical-3d.md`。
- 小 —— 普通小图（流程/结构/数据流）半栏以内（≈80mm）；**第五类物理立体图例外**：
  按 `references/physical-3d.md` 的物理立体图口径，按问题判重、不同模型分开，
  每张 **180 mm 设计画布、多视角**，正文按 163.2 mm 置入检查字号。
  小图的作用是"把一句话讲清楚"，不是第二个展台。两张同构的小图并排放
  （`9Paper-writing` 用 `\paperfigurepair`），别各占一个整栏位置。
- **节点更少**：小图节点 ≤ 8 个、层级 ≤ 3 层。节点超标的流程图应按此精简
  （核心迭代回路与终点判断保留；其余细节进正文）。

### 第五类非数据图：物理立体 / 3D 剖切示意图（`fig_geometry_<part>`）

本阶段的非数据图按用途分五类（前四类沿用原规范）：

| # | 类型 | 典型文件 | 回答的问题 |
|---|---|---|---|
| 1 | 技术路线图 | `fig_roadmap` | 整题怎么走、各问怎么分流 |
| 2 | 子问题求解流程图 | `fig_flow_q*` | 这一问的算法/判断/循环 |
| 3 | 数据处理/模型结构/指标体系/决策树 | `fig_pipeline` / `fig_model` / `fig_index_system` / `fig_decision_tree` | 数据怎么流、模块怎么连、指标怎么分层 |
| 4 | 二维几何/物理示意 | `fig_geometry_<part>` / `fig_flow_<q>`（命名模式，非固定清单） | 截面、角度、投影、二维关系 |
| 5 | **物理立体 / 3D 剖切** | `fig_geometry_<part>`（如 `fig_geometry_shared` / `fig_geometry_q4`；只有一张时可用 `fig_geometry_3d`） | 对象长什么样、内部怎么分层、边界加在哪、哪一问的几何变了 |

第五类不是给现有流程图换皮，也不是“每问一张”的装饰图。**文件名按几何部分命名**：
Q1–Q3 共用固定域就一张 `fig_geometry_shared`，Q4 动域另起 `fig_geometry_q4`；只有全题
共用一张时才用 `fig_geometry_3d` 这个单图默认名。已拆分后还留着的 `fig_geometry_3d`
是重复图，`make_geometry_split.py` 会删掉它。完整规范见 `references/physical-3d.md`。

**先决定这一问要不要画（按问判重）**：

1. 这一问有独立的几何对象吗？没有（纯判定/查表/统计）⇒ 不画。
2. 和前面某一问的几何差得多吗？只差时间窗/参数/输出、几何同构 ⇒ **合并**：
   同一相机、同一比例的双面板，或“共用模型 + 参数标注”；不要重复画。
3. 是所有问共用的方法细节吗（如有限体积控制体）⇒ 通常只画一张小图，不放进每一问；
   局部边界/参数化确实需要另讲时，可再画一张局部图。
4. 画出来能讲清一个别处讲不清的关系吗？不能 ⇒ 不画，在
   `reports/MECHANISM_DECISIONS.json` 对应 `method_id` 写 `skip:<reason>`，并在
   `reports/DRAWIO_REPORT.md` 写一句“本题无独立几何对象/与 Qx 同构，故不画”。

**方法事实与机理图决策（单一决策点）**：机理图不是“⑦ 凭感觉补一张”，也不是
②/④ 提前决定画什么。分工固定为：

- **② 提供事实**：`reports/METHODS.json` 列模型对象、变换、边界、中心数值方案、事件判据、
  数据处理链或算法回路；只写 `method_id/name/kind/problem/statement/equations/objects/relations/where_used`，
  **不写** `draw/skip/merge/integrate/figure_id/target/necessity`、`why_diagram`、
  `visual_kind` 等图决策字段。
- **④ 补充实现差异**：`reports/IMPLEMENTATION_NOTES.json` 逐 `method_id` 写
  `status/implemented_as/where/note`；只说明“模型说 X、代码实际 Y”，不做图决策。
- **⑦ 唯一决策**：先合并成 `reports/METHOD_INVENTORY.json`（仍是事实，不写决策），
  再写 `reports/MECHANISM_DECISIONS.json`：每个 `method_id` 恰好一条
  `draw` / `integrate:<figure_id>` / `merge:<figure_id>` / `skip:<reason>`。
  无配额，0 张机理图合法；`necessity=low` 不得出图；同一问题只画一次。

schema、字段与示例见 `references/mechanism-decisions.md`。已有几何/机理图必须在 inventory 里
有对应方法并在 decisions 里写 `draw`，不能留无主图；② 清单漏了它时，⑦ 可补一条 inventory
（`source_status.methods="supplemented"` + `fallback_reason`，该条 `source` 含
`reports/DRAWIO_REPORT.md`）。决策落地硬要求：`draw` 的图必须进 `FIGURE_PLAN.md` +
`figures/manifest.json`，人读 `DRAWIO_REPORT.md` 的几何/机理表或非数据图示清单至少一处有记录；
`integrate` 目标必须是正文数据图，且在 `figure_map.json` / `figures/spec/*.json` 里真有
`role=mechanism` / `role=inset` / `custom:scene` / `mechanism_inset` 面板，并写
`where_in_figure`；`merge` 目标必须在正文；`draw/integrate/merge` 目标都不能是
`absorbed_by` 的非独立 spec，也不能 `included=false`；
`skip` 写清不画代价（≥8 字）。`MECHANISM_DECISIONS.json` 是机读权威，
`DRAWIO_REPORT.md` 的表是同一轮的人读视图，draw 行必须与 JSON 对齐；同一张图多个视图写 `chain`。

**论证表与门禁**：在 `reports/DRAWIO_REPORT.md` 写「几何/机理图决策」表，
一行一个视图：`id | 类型 | 模型 | 问题 | 视图 | 回答什么 | 与谁互补 | 不画会怎样 |
符号 | 比例 | claim | 决策`。决策只能是 `draw` / `merge:<figure_id>` / `skip:<理由>`；
多视图图另写 `chain <id>: 整体→截面→…`。同一张图里两个视图回答同一个问题就是堆图，
必须删一个或合并。渲染后跑
`python skills/7Route-diagram/scripts/check_geometry_decisions.py --root .` 和
`python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage drawio`，
删图、删理由、造重复视图、写空决策都会被门禁打回。`integrate` 决策不在这张几何/机理表里
（它并进已有数据图）；在 `MECHANISM_DECISIONS.json` 写 `target` 与 `where_in_figure`，
并在对应图的 spec/figure_map 里落 mechanism 面板。

**四条渲染路线，由 agent 按内容选，不是固定模板**：

| 路线 | 适用 | 入口 |
|---|---|---|
| A 透明线框 + 2D 剖切 | 讲内部径向分层、坐标映射、边界；实体不透明会挡住内部 | `assets/physical3d/style3d.py` |
| B 实心剖切 | 实体圆柱/球/多层介质的楔形/半剖；隐藏面与剖面填充重要 | `assets/physical3d/solid3d.py` |
| C 数据场曲面/切片 | 计算结果场 $T(r,t)$ / $C(r,t)$；必须读 `figures/data`，不重算 | `research-figures` 数据图模块 + `solid3d.surface()` |
| D 交互 3D | 网页 demo / 答辩演示，不是论文静态图；交 ⑯ | ⑯ 用 `skills/16Web-demo/assets/scene3d.js` 整段内联实现（见 `skills/16Web-demo/SKILL.md`「动态三维模型」） |

同一内容可以 A/B 各做一个候选，主 agent 选一张，**不要两张都进论文**。
重要 3D 图默认 2–3 个结构候选（A 透明线框 / B 实心剖切 / 合并版）；
优先 `config/agents.json` 的 `fig-3d-candidate`，不可用时用 general-purpose。
子 agent 只写 `tmp/figures/<id>/`，主 agent 选一张定稿并串行导出/登记。

**字体 / 语言 / 宽度**：先跑
`python skills/research-figures/data-figures/scripts/resolve_context.py --write`；
从 `FIGURE_CONTEXT.json` 的 `language` / `font` 取：中文模板通常微软雅黑、英文模板通常 Arial，正文 ≥8 pt。3D 图**不得另起一套 rcParams**，与数据图、路线图放在一起时字体字号必须看不出差别。

**强制自检 10 条**（打开实际 PNG 在最终印刷尺寸看，逐条复验）：

1. 投影/遮挡写清楚；多面板共用同一相机与比例。
2. 剖面有填充/剖面线/边线，不是空壳。
3. 内部线不穿出实体；被挡住的部分不画；透明面不混成脏灰。
4. 标签不压文字/不压实体/不穿几何；引线从锚点到文字；白描边不是白底框。
5. 箭头物理方向正确（热流入、水分流出、收缩向内、通量正方向）。
6. 字体/语言/字号与其他图一致。
7. 文字完整落在画布内，最小字号 ≥8 pt。
8. 半径/长度/角度按比例；截取段注明；单位齐全。
9. 按模型合并/拆分：同模型默认合并；回答不同问题时可以拆成多张；不同模型分开。每张 **180 mm 设计画布、多视角**，正文按 163.2 mm 置入并确认字号可读；没有大片空白。
10. 同一问题不在两问各画一张；不同问题可以多张；一张图只讲一件事；图内没有解释性长句。

生成后跑 QA 并把结果写进 `reports/DRAWIO_REPORT.md`：

```bash
python skills/7Route-diagram/assets/physical3d/qa_physical3d.py \
    --pdf figures/fig_geometry_shared.pdf \
    --png figures/fig_geometry_shared.png \
    --scene figures/fig_geometry_shared.scene.json \
    --width-mm 180 --font "Microsoft YaHei" \
    --report reports/FIG_GEOMETRY_3D_QA.json
```

**每张 `fig_geometry_<part>` 都要跑一次**，`parts` 按 `shared`/`q4`/… 分别记录，
合并写进同一份 `reports/FIG_GEOMETRY_3D_QA.json`；只跑其中一张会让 ⑧ 的
`physical3d_issues` 认为报告缺项。

Route A（mplot3d）没有 `.scene.json` 时只查 PDF/PNG；标签仍按上面 10 条目检。

读取这些文件的目的不是提取数据作图，而是理解论文方法、章节结构、子问题关系和已有图表，避免重复。

## 工作流程

### Step 0: 先渲染数据图（本阶段是唯一渲染者）

按上面「数据图渲染」与「出图工作流」两节：验锁 → 先跑 `render_specs.py` 与
`render_composites.py`（composite_plan v2）→ 再按 FIGURE_TASKS 补 custom → 自评 →
定稿串行 `save_figure`。**数据图没渲完，不要开始画 draw.io** —— ⑧ 的一等公民是数据图，
非数据图是配角。

### Step 1: 盘点已有图表和需求

先读取以下文件（存在则读取）：`reports/ANALYSIS_MODELING_REPORT.md`、`reports/RESULTS_REPORT.md`、
**`reports/FIGURE_TASKS.md`**（④ 的任务清单）、`reports/METHODS.json`（② 的方法事实）、
`reports/IMPLEMENTATION_NOTES.json`（④ 的实现差异）、`figures/` 目录列表。
若本轮是返修，不要读旧 `reports/FIGURE_PLAN.md` 当输入（它是本阶段输出）；最终用
`build_figure_plan.py --root . --write --force` 从 manifest/spec 重建，再按本轮复核结果
修 `章节`/`放置`/`备注`，不要沿用旧 `placement`/`absorbed_by`。

> `FIGURE_TASKS.md` 是本阶段的任务清单来源之一：`4Coding-and-computation` 会在里面
> 点名「本轮哪些非数据图资产需要重画、画成什么样」（尤其**换配色时受影响的 `.drawio`** ——
> 那些图的颜色烤在文件里，`config/visualization.json` 碰不到它们）。不读它就会漏活：
> 全局换现代配色时，三张示意图会自动跟上，而 `fig_roadmap` 一个色都不会换 ——
> 不是不想做，是任务清单里没有这一项。

然后从前序文档提取非数据图需求，输出一个清单：

```text
DRAWIO PLAN CHECKLIST:
[ ] fig_roadmap      技术路线图，放在问题重述/绪论
[ ] fig_flow_q1      问题一求解流程图
[ ] fig_flow_q2      问题二求解流程图
[ ] fig_flow_q3      问题三求解流程图
[ ] fig_pipeline     数据处理流程图
[ ] fig_model        模型结构/变量关系图
```

清单不是固定模板，要根据题目实际删减或增补。不要为了凑图生成无意义图示。

### Step 2: 判定图类型

常见图示选择：

| 图类型 | 文件名建议 | 适用场景 |
| --- | --- | --- |
| 技术路线图 | `fig_roadmap` | 展示整体解题路线、章节逻辑、方法串联 |
| 子问题求解流程图 | `fig_flow_q1`, `fig_flow_q2` | 展示单个子问题的输入、判断、算法、输出 |
| 数据处理流程图 | `fig_pipeline` | 展示数据清洗、特征构造、建模输入 |
| 模型结构图 | `fig_model` | 展示模块关系、变量关系、模型层次 |
| 指标体系图 | `fig_index_system` | 展示目标层、准则层、指标层 |
| 决策树/规则图 | `fig_decision_tree` | 展示分类规则、设备选择、策略分支 |
| 物理立体/3D 剖切示意图 | `fig_geometry_<part>`（单图可用 `fig_geometry_3d`） | 对象本身有三维结构（圆柱/球/多层/空间机构），需要表达内部结构、剖面、层位或三维场 |

`fig_roadmap` 按 `references/route-diagram.md` 的结构规范生成，**首选「问题路由树」**：
共用输入/模型 → 真实条件（菱形，出口标「是 / 否」或真实工况）→ 各问分支 → 每支方法小框与结果文档。
若题目各问是并列关系、没有真实路由条件，改用 **「X 问泳道」**：顶部共享输入/模型母线，
每问一条纵向泳道（窗口 → 方法小框 → 真实判据 → 输出），底部检验母线汇合。
**禁止时间轴版式**（技术路线图不按时间推进）；图内不出现解释性旁白、图例、注、脚注、总结条。
**字体 / 语言 / 宽度跟数据图走**：先跑 `python skills/research-figures/data-figures/scripts/resolve_context.py --write`，
按 `language` / `font` / `width_mm` 画（中文模板通常微软雅黑/160 mm，英文模板通常 Arial/183 mm；
以 `FIGURE_CONTEXT.json` 实际值为准），字体字号跟数据图走，不因换结构就单独换字体。

**旧产物一律重画**：`figures/fig_roadmap.drawio` 若与 `references/route-diagram.md`
的结构规范不一致，改名留档后重画；不许在旧 XML 上改两笔交差。
重画后重新导出 PDF/PNG、`python -m lib.visualization register` 重登记、重新目检 ——
只换 `.drawio` 不重导出不算。

不要用 DrawIO 画这些图：

- 结果对比柱状图
- 预测误差曲线
- 灵敏度曲线
- 相关性热力图
- 分布图和箱线图

### Step 3: 生成 DrawIO 源文件

每张图一个 `.drawio` 文件，放在 `figures/`。

DrawIO 内容要求：

- 文字语言与论文语言一致。
- 节点文字短，必要时双行，不堆长句。
- 同类节点样式统一。
- 箭头方向清晰，避免交叉。
- 图中不写大段解释，解释留给论文正文。
- 不使用装饰性阴影和过度渐变。

生成大 XML 时，分段写入，避免截断。示例：

```bash
mkdir -p figures
cat << 'XMLEOF' > figures/fig_roadmap.drawio
<mxfile>
  <diagram name="Page-1">
    <mxGraphModel>
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <!-- nodes and edges -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
XMLEOF
```

### Step 4: 导出 PDF（本机无 DrawIO CLI 时，用 matplotlib 兜底画图，见 Step 4b）

优先用可用的 DrawIO 命令导出 PDF：

```bash
DRAWIO_BIN="$(command -v drawio 2>/dev/null || command -v draw.io 2>/dev/null || command -v draw.io.exe 2>/dev/null || true)"
if [ -n "$DRAWIO_BIN" ]; then
  "$DRAWIO_BIN" --export --format pdf --crop --output figures/fig_roadmap.pdf figures/fig_roadmap.drawio
else
  echo "DrawIO command not found; use matplotlib fallback (Step 4b)."
fi
```

如果无法导出 PDF，且没有 DrawIO，**必须走 Step 4b 的 matplotlib 兜底**，不得只留 `.drawio` 源文件就收尾。

### Step 4b: matplotlib 兜底绘制（本机默认路径，DrawIO 不可用时必走）

DrawIO 导出不可用时，用 Matplotlib 生成矢量 PDF。解释器从 config/runtime.local.json 读取。

根据 Step 1 已确认的清单生成，子问题数量和节点内容均取自本题报告。没有独立解释价值的流程不单独画图。

节点形状与配色按"节点类型"定，而不是随手挑（这样读者不看文字也能认出这是输入还是判断）：

本表只是语义映射，色值一律从 `config/visualization.json` 现取，与「小图同源」同一套，不是 Step 4b 专属配色。

| 节点类型 | 形状 | 填充/边框（语义键） |
| --- | --- | --- |
| 输入数据 / 已知条件 | 平行四边形 | `grid` 浅底 / `line` 边 |
| 过程 / 处理步骤 | 圆角矩形 | `grid` 浅底 / `palette[0]` 边 |
| 判断 / 条件分支 | 菱形 | `#FFF7E6` 浅琥珀底 / `#B45309` 琥珀边（不用红色；红只给失败/告警） |
| 模型 / 算法模块 | 矩形 | `box` / `line` |
| 输出 / 结论 | 圆角矩形（加粗边框） | `grid` / `ink` |
| 反馈 / 迭代回路 | 虚线箭头 | `line` / `aux` |

其余纪律：
- **分区**：用虚线圆角矩形把图分 2–3 个区（如"数据输入 / 模型构建 / 结果输出"），每区一个淡色底 —— 别把所有节点摊成一个平面。
- **主色 ≤ 5 种**；同类节点必须同色同框。
- 箭头要带语义（输入/输出/反馈/迭代），不做纯连线。
- 方向全图统一（自上而下 或 自左向右），不要一半横一半竖。
- 判断分支的"是/否"标注在箭头旁。

matplotlib 画流程图要点：

- 用 `matplotlib.patches.FancyBboxPatch` 或 `Rectangle` 画节点框，`annotate` 画箭头；`fig.add_artist` 布局。
- 字体/语言按 `reports/FIGURE_CONTEXT.json`：`language=zh` 用配置的中文字体并设 `axes.unicode_minus=False`；`language=en` 用 `font` 指定的英文字体。不要在图脚本里默认中文字体。
- 矢量输出：`plt.savefig('figures/fig_roadmap.pdf', bbox_inches='tight')`，不写图内大标题（标题交论文 caption）。
- 节点文字短（≤10 字/行，必要时双行），同类节点同色同框，箭头单向清晰、避免交叉。
- 颜色按 `config/visualization.json` 的语义键取（低饱和、灰度可读），不用装饰性阴影/渐变；风格与 4Coding-and-computation 数据图一致（引用 `../_references/math_modeling_norms.md` 图表规范）。

写一个 `figures/make_flow_figures.py` 统一生成已选图（分段写，别一个超长脚本），执行后自检每个 PDF 非空且 `pdfinfo`/文件大小 > 1KB。生成失败就修脚本重跑，不要在报告里空口说明。

### Step 5: 自检和修复

每张图必须检查：

- DrawIO 路径保留非空 `.drawio`；Matplotlib 兜底保留可复现源脚本。
- **渲染器必须落盘**：`reports/DRAWIO_REPORT.md` 的「导出与自检记录」写一行
  `renderer: drawio` 或 `renderer: matplotlib`。**只写 `渲染器：make_roadmap.py`
  这类脚本名不算** —— 脚本本身不说明它最终走的是哪条渲染路线。走 matplotlib 时同时写清
  “为什么没有 DrawIO”、生成脚本路径、以及 PDF/PNG 的复核结果 ——
  不允许“静默换一条渲染路线”而不留痕迹（换机时这一条决定图会不会长得不一样）。
  收尾跑 `python skills/7Route-diagram/scripts/check_renderer.py --root .`，
  非零就是报告没写清，补完再交。
- 若导出成功，`.pdf` 文件非空。
- 节点没有明显重叠。
- 箭头不穿过核心节点。
- 字号、颜色、边框风格一致。
- **文本不许溢出它所在的框、也不许压到框线**。在脚本里量、不靠目测：文本的 `get_window_extent()`（matplotlib）
  或 drawio 里的文本几何，与所在框的矩形比一遍；越界就缩字号 / 改短文案 / 加宽框，别把字塞出去。
  位图层没有这条判据（`quality.texts_overlap` 只查字压字，见 `docs/KNOWN_GAPS.md` 附录里的「待办 8」）⇒ 生成期自检是唯一防线。
- 文件名和图意一致。
- 没有与 `4Coding-and-computation` 的数据图重复。

发现问题要修 `.drawio` 并重新导出，不要只在报告里解释。

### 5.1 大流程图（fig_roadmap）的强制自检回路

`fig_roadmap` 生成/导出后，必须打开实际 PNG 逐框检查，发现问题就改脚本/XML 再渲染，
直到下面 8 条全过；每轮把「第几轮、改了哪些框、复验结果」写进 `reports/DRAWIO_REPORT.md`。
**不许只跑 `check_layout.py` 就收尾** —— 它不查文字是否居中，也不查框是否比文字大太多。

1. **文字居中**：每个框内文字块的水平中心与框中心偏差 ≤ 4 px（或 ≤5% 框宽），
   垂直中心偏差 ≤ 4 px（或 ≤5% 框高）。不居中就改 anchor/坐标，或把框缩到文字大小。
   按框坐标与文字包围盒量，不要靠目测「差不多」。
2. **文字不溢出**：每行都落在框线内，左右留白 ≥ 4 px；长句换行，字号不低于 9 pt。
3. **起止居中**：开始对准第一个框的中心，结束对准最后一个框的中心；箭头垂直进入/离开。
4. **菱形真分支**：每个菱形都有真实出口标签（是/否或真实工况）；没有「按题切片」这类伪判断。
5. **箭头连接**：从框边到框边，不悬空、不穿过**实体框**（容器虚线边允许穿过）、不绕圈、不在框内拐弯。
6. **无解释性文字**：图内没有整句解释、图例、注、脚注、总结条；只有节点事实和分支标签。
7. **并列拆框**：一个框里不塞并列项；大框只做容器，容器内每项有自己的小框。
8. **空白与对齐**：同列同宽、同行同高、间距统一；没有大片空白或明显偏心。

### Step 6: 写生成记录

创建 `reports/DRAWIO_REPORT.md`，至少包含：

```markdown
# 数据图与非数据图示生成报告

## 数据图清单
| figure_id | claim | recipe | 宽度 | 锁定状态 | 状态 |
| --- | --- | --- | --- | --- | --- |

## 选图决策
| figure_id | claim | 数据形态 | 候选 recipe | 淘汰理由 |
| --- | --- | --- | --- | --- |

## 自评（1–5 分）
| figure_id | claim 支持 | 信息密度 | 可读性 | 灰度 | 语言/统计 | 冗余 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- |

## 渲染后自检（⑦ 先判）
| figure_id | 图例/直标 | 物理量配色 | 密度/线宽 | 末行居中 | auto_issues | 结论 |
| --- | --- | --- | --- | --- | --- | --- |

## 本轮改动面（返修时）
| figure_id | 原问题 | 改法 | 复验 |
| --- | --- | --- | --- |

## 非数据图示清单
| 文件 | 类型 | 来源依据 | 用途 | 状态 |
| --- | --- | --- | --- | --- |

## 3D 物理立体图自检（有 fig_geometry* 时）
| figure_id | 路线 | 投影 | 标签越界/压实体 | 剖面/隐藏面 | 与同构问是否合并 | QA 报告 |
| --- | --- | --- | --- | --- | --- | --- |

## 未生成图示及原因

## 导出与自检记录

## 给论文阶段的嵌入建议
```

方法清单与机理决策以 `reports/METHOD_INVENTORY.json` / `reports/MECHANISM_DECISIONS.json` 为准；
`DRAWIO_REPORT.md` 的几何/机理表是其中 draw 决策的人读视图，不能与 JSON 冲突。
嵌入建议只说明每张图适合放入哪个章节和建议 caption。最终的图表插入代码（LaTeX 的 `\paperfigure` / `\paperfigurehere` 宏）由 `9Paper-writing` 根据论文结构决定。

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
