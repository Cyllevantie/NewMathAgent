# 数据图渲染与出图工作流（选图、自评与优化）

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
- **构图与合成图层纪律（单图富集 + 1×2 并排优先，禁止异质 2×2 仪表盘）**：
  - 默认版式优先采用 **1 面板高信息密度单图**（`layout.mode: "single"`）或 **1×2 同尺度并排/上下对齐对比**（`side_by_side` / `stack`），在 LaTeX 侧也可自然并排两张半栏单图；
  - **禁止异质 2×2 四合一大仪表盘**，也**禁止默认底部 KPI 卡片条**。`2×2` 只白名单保留给**同质 Small Multiples**（同一物理量、同一模板、4 个不同情景/工况对比）；
  - 赛事节奏参考（读 `reports/FIGURE_CONTEXT.json` 的 `language` / `template`）：CUMCM（中文）常见 1×2 共坐标对比 + 局部放大/阈值单图；MCM/ICM（英文）常见高密度单图 + 同质情景对照组；两者均不堆砌 4 面板异质拼图；
  - `figures/composite_plan.json`（`schema_version: 2`）仅在确实需要异质互补时把 **2 个（极少 3 个）** 面板合成为一张图（如左场图 + 右剖面/分布），并写 `absorbed`；`compose_figures.py` 默认 `--max-panels 2`，不会把单图/双图自动扩成 4 面板；
  - 声明式单图通过 `panel_addons`（见下文速查表）把 `zoom_inset`、`threshold_band`、`stat_note`、`callouts` 与 `color_mode: "sequential"` 直接声明在 `options` 中，无需手写自定义画图脚本。

### 声明式单图富集速查（`options` 挂载，由 `director/panel_addons.py` 自动执行）

| 能力 | `options` 字段 | 适用场景与效果 |
|---|---|---|
| 局部放大窗 | `zoom_inset: {"xlim": [1.4, 2.0], "bounds": "auto", "label": "边界放大"}` | 曲线/散点密集区或边界梯度细节放大；`ylim` 省略时自动按 `xlim` 裁剪，`bounds="auto"` 自动找最空象限落位并带细连接线 |
| 阈值/目标带 | `threshold_band: {"axis": "y", "low": 0, "high": 0.15, "line": 0.15, "label": "达标阈值 C=0.15", "tone": "positive"}` | 可行域/安全区淡色底带 + 0.85 pt 虚线 + 无框贴边直标（多条可用 `threshold_bands: [...]`） |
| 无框统计角标 | `stat_note: {"lines": ["$R^2 = 0.76$", "Slope = 6.18", "$p < 0.001, n = 45$"], "loc": "upper left"}` | 回归/检验图角落无边框统计摘要（`loc` 支持 `"auto"`） |
| 关键点引线标注 | `callouts: [{"x": 0.78, "y": 5.8, "text": "USA 2028", "dx": -12, "dy": 10}]` | 极值/拐点/典型案例高亮标记 + 0.65 pt 细引线 + 无框文本 |
| 渐进色阶柱图 | `color_mode: "sequential", sequential_ramp: "ocean", highlight_items: ["Cyprus"]` | 排序柱图/条形图按数值大小自动映射 `YlGnBu`/`PuBuGn`/`PuBu`/`YlOrRd` 裁白连续渐变色阶 + 细白描边，并可弱化非重点条目 |
| 置信/不确定带 | `ci_band: {"x": "t", "low": "y_lo", "high": "y_hi", "alpha": 0.16, "label": "95% CI"}` | 单图内直接叠加平滑预测/置信带（多条用 `ci_bands`）；字符串字段名由 `render_bound` 自动从 bundle 解析 |
| 单轴融合叠加 | `secondary_overlay: {"x": "t", "y": "flux", "kind": "bar", "ylabel": "Flux", "label": "通量"}` | 在同一坐标框内叠加次轴折线（`kind="line"`）或柔底背景柱（`kind="bar"`），实现真·单图双量纲融合而不拼 4 格仪表盘 |

示例（在 `figure_map.json` 或 `figures/spec/*.json` 的 `panel.options` 中直接写）：

```json
"options": {
  "ci_band": {"x": "r", "low": "C_lo", "high": "C_hi", "label": "95% CI"},
  "threshold_band": {"axis": "y", "low": 0.0, "high": 0.15, "line": 0.15, "label": "达标阈值 0.15", "tone": "positive"},
  "zoom_inset": {"xlim": [1.4, 2.0], "bounds": "auto", "label": "边界梯度放大"},
  "callouts": [{"x": 2.0, "y": 0.06, "text": "表面达标", "dx": -18, "dy": 14}]
}
```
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
   `field_map` / `why`；主图写 `alternatives`）→ 运行上文 `plan_colors.py`（加 `--with-families` 可同步生成整篇 `C1–C10` 颜色家族轮换方案） →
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
  `build_specs`/渲染阶段核对 `field_map`，不用来先验砍池。`panel_shortlist.json` 按四桶输出：`ready`（直接可绑）、`adapted`（`degrade`/`derive`/`synth` 合成与自适应模板）、`custom_evidence`（带 `based_on_hint` 与 `field_map_skeleton` 的专用证据基元）与 `adaptation_hints`（量纲/数量不匹配诊断）。
- **量纲与数量不匹配时优先在模板内适配，不平地重造**：
  - 同 `x` 轴含 2 种不同量纲：优先选 `D111`/`D78` 双轴模板，或在主模板 `options` 挂载 `secondary_overlay`；
  - 同 `x` 轴含 ≥3 种量纲：按量纲拆为共享 `x` 的 `side_by_side` / `stack` 面板，不往单轴硬塞；
  - 序列数 >6：保留原折线/剖面模板（如 `D69`/`D62`），抽 4–6 条代表性分位或关键时刻曲线，其余退灰；
  - 类别数 >12：保留排序条形/棒棒糖模板（如 `D141`/`D72`），先用 `derive_views --op rank` 取 Top-K + 汇总；
  - 必须用 `custom:*` 时优先挂 `based_on: Dxx`，复用该模板的坐标轴、图例与配色逻辑。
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
`lib/visualization/evidence.py` 已内置进程内线程锁与跨进程原子文件锁 `figures/.manifest.lock`，多进程并发出图登记不会丢条目；仍建议在主控脚本汇总状态后打开一次 PNG，确认优化没有引入新的遮挡/裁切。

- **单图设计锁、独立登记与多图并行派卡**：
  - 跑 `director/build_panel_plan.py --claims reports/CLAIMS.json --map reports/figure_map.json --out reports/panel_plan.json --write-designs` 为每张图写入设计锁 `figures/design/<fid>.json`。
  - 预览不登记：`python skills/research-figures/director/render_figure.py --root . --figure <fid>`（输出到 `tmp/figures/<fid>/preview.png`，不改 `figures/` 与 `manifest.json`）。
  - 定稿或局部返修只重渲被改图：`python skills/research-figures/director/render_figure.py --root . --figure <fid> --final --caption "..."`（校验 `figures/design/<fid>.json`，调用 `studio.save_figure` 独立登记，并写 `reports/FIGURE_LAYOUT_<fid>.json`，不连带重渲未改图）。
  - 批量并行出图：`python skills/research-figures/director/render_figure.py --root . --all --workers 4`（预览）或 `--all --final --captions <captions.json> --review-packet`（并发定稿并生成审图证据包），产出 `reports/FIGURE_BOARD.json` 记录每张图的 `done`/`blocked` 状态与耗时（单图失败只阻塞该卡，不阻断其余图）。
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
