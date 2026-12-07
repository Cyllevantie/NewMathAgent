---
name: figure-director
description: "论文图导演：claim → figure map → panel plan → atlas 原子图库 → 组合/计划。含 142 张原子图、受控颜色家族、bundle/spec/lock、合成图与图计划。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Bash, Agent
---

# figure-director

> 本 skill 是绘图工具，不是工作流阶段。数据与 claim 归 ④，画布与构图归 ⑦，审查归 ⑧。

## 先路由

| 任务 | 读什么 | 主要工具 |
|---|---|---|
| 142 张原子图、panel 入口 | [`atlas/SKILL.md`](atlas/SKILL.md) | `atlas/atlas_runtime/studio.py`（共享实现来自 `data-figures/scripts/studio.py`）、`panel_registry.py`、`panel_context.py`、`panel_layout.py` |
| claim → 图 → 面板 → 组合 | [`director/README.md`](director/README.md) | `director/build_specs.py`、`render_panels.py`、`gate.py`、`page.py` |
| 自写几何场景（Scene JSON） | [`director/scenes/README.md`](director/scenes/README.md) | `director/check_scene.py`、`render_scene.py`；面板用 `custom:scene` |
| 数据契约、bundle/spec/lock、图计划 | [`data-figures/README.md`](data-figures/README.md) | `data-figures/scripts/figure_lock.py`、`render_specs.py`、`build_specs.py` |
| draw.io 示意图、手写 XML、复刻 | [`diagrams/README.md`](diagrams/README.md) | `diagrams/scripts/check_layout.py`、`export_figure.py` |

- **原子图**：先读 `atlas/SKILL.md`；142 张模板大多有 `draw(ax|fig, data)` 入口，
  70+ 张可直接当 panel，其余用 subfigure 或 figure-only；D98–D108 的 `draw`
  是逐参签名（`R/L/angle/labels` 等），调用时按 data 列传参。
- **组合图**：先读 `director/README.md`；AI 决定 claim 分组、面板数、图型、布局和颜色；
  不设固定视觉家族配额。
- **subfigure + panel 混排**：subfigure 模板自带 `axes_rect`（标签边距）。同一张图里
  既有 subfigure 又有 panel 时，`render_panels` 会按 `axes_rect` 扩展子图，让内部
  axes 与 panel 的 rect 对齐；不要靠手调 `panel_plan` 的 x 去补这个差。扩展后超出
  画布会直接报错，改 panel rect 或拆图。
- **轴编码提醒**：渲染后对自定义面板补两条只提示、不拦截的检查——对数轴上的柱状图、
  色标范围未覆盖数据。看到 `轴编码提醒` 就改面板选项或图注，不要靠手改 PNG。
- **证据图缺口**：同条件消融、上下界阶梯、时间预算、结论不变性分别用
  `custom:ablation`、`custom:bracket`、`custom:time_budget`、`custom:invariance`；
  精度–代价、观测/代理/预测、实验台账、条件化主表用 `custom:table`；2×2 对照用
  `custom:contrast2x2`。数据键见 `director/README.md`，不要为这几类另写 `figure.py`。
- **几何关系**：claim 需要覆盖/交集/切线/最远对这类关系，而候选池的 preset 与
  原子图都不贴合时，直接写 `custom:scene`（对象 + 关系，不写像素），写
  `off_pool_reason`，先跑 `check_scene.py` 再渲染；写法见
  [`director/scenes/README.md`](director/scenes/README.md)。
- **旧 recipe 迁移**：`data-figures/assets/recipe_atlas_map.json` 逐条给出
  旧 recipe / 别名 → atlas D（60 + 48 + 31 + 9 条）；`check_recipe_atlas.py --table`
  打印全表，`studio.atlas_target(recipe)` 返回同一条解析。
- **旧 spec 迁移**：`data-figures/scripts/atlas_adapter.py` + `render.atlas="auto"`
  把支持的旧 panel 翻译成 atlas `data`；已覆盖 44/44 个 `medium=panel` recipe；
  `schematic_cylinder` / `cylinder_schematic` 由 D109 承载。subfigure / figure /
  composite 不走它。未覆盖的 recipe 直接报错，不回退旧 renderer。
- **draw.io**：主产物是可编辑 `.drawio`，PNG/PDF 是导出件；技术路线图仍按
  `../7Route-diagram/references/route-diagram.md` 生成。

## 主链路（figure_map 在 spec 之前）

```text
reports/CLAIMS.json
  -> reports/panel_candidates.json（recommend_panels.py：全库候选池）
  -> reports/figure_map.json
  -> director/build_specs.py --claims ... --map ... --out figures/spec
  -> director/build_panel_plan.py --claims ... --map ... --out reports/panel_plan.json
  -> reports/VISUAL_REVIEW.md（build_visual_review.py 生成骨架后填 _待填_）
  -> figures/make_figures.py 调 director/render_panels.py::render_bound
  -> 保存前 director/page.py::assert_fit
  -> ⑧ 跑 director/gate.py .
```

没有 figure_map 归属的 spec 不许存在；图谱契约见
[`PHASE1C_CONTRACT.md`](PHASE1C_CONTRACT.md)。

## 共用纪律

- 图内语言、宽度、字体先由 `reports/FIGURE_CONTEXT.json` 解析；中文模板用中文标签，
  英文模板用英文标签；方法名/模型名可保留原文。
- 每个数必须能回溯到 `figures/data/*.npz`、`results/*.json` 或 `code/`；
  不重算数值、不伪造区间或配对。
- 交付图必须登记、导出 PDF/PNG（需要时 SVG）、打开 PNG 目检；不能只看 XML 或脚本。
- 连续量色阶按 `quantity_cmap` 选；同一物理量全篇同 cmap。分类色/字体/字号/线宽
  以每图 `STYLE` + `styles/typography.json` 为准。
- 图例是编码的一部分：多序列必须有图例或逐序列直接标注，不写 `legend: false`。
  `build_specs` 会移除关闭项；图例始终放在对应面板上方（>4 条用紧凑多列，
  不画整图级全局图例），`render_panels`/`build_panel_plan` 负责留出上方空间；
  `lib.visualization.quality.missing_legend` 会把"多序列无键"挡在登记前。
- 同一坐标区承载多个物理量/组时按分类字段着色（D72/D141 的 `color_by`），
  不要全部落回默认蓝。散点/配对模板按点数缩放 marker 与线宽。
- 图内只写面板短描述；3+ 个异质面板按顺序用大写 A/B/C… 角标，2 个对比或同 claim 同字段的面板不加字母；小写 a/b/c 面板字母、整图标题、来源注脚由
  `figure_text_guard`（数据图/主图）和 `roadmap_style.validate_vertices`（路线图）在保存前拦截；标题和图注交 LaTeX。
- **KPI 条不默认**；只有 claim 确实需要时才加。
- **单图富集与单轴融合（`director/panel_addons.py`）**：面板 `options` 支持直接挂载 `zoom_inset`（`xlim` + `bounds="auto"` 自动避让最空象限局部放大）、`threshold_band` / `threshold_bands`（淡色阈值带 + 虚线 + 贴边直标）、`stat_note`（无框统计摘要）、`callouts`（关键点细引线标注）、`color_mode: "sequential"` / `sequential_ramp` / `highlight_items`（排序柱图平滑渐变色阶与高亮），以及 `ci_band` / `secondary_overlay`（单轴置信带与次轴线/柔底柱融合）。`panel_shortlist.json` 同步输出 `ready` / `adapted` / `custom_evidence` / `adaptation_hints` 四桶，量纲或数量不匹配时优先在模板内适配；优先高信息密度单图或 1×2 并排对比，禁止异质 2×2 四合一大仪表盘。

## 模块边界

| 模块 | 负责 | 不负责 |
|---|---|---|
| `atlas` | 142 张原子图、panel 入口、panel context/layout、颜色家族 | 论文排版、claim 分组 |
| `director` | claim → figure map → panel plan → composite/figure plan | 改数据、改 claim |
| `data-figures` | bundle/spec/lock、source data、图计划、数据门禁 | 论文排版、模型求解 |
| `diagrams` | draw.io XML、版式体检、导出/预览 | 数据图、3D 物理立体 |

## 相关阶段

- 数据层与 claim：`../4Coding-and-computation/SKILL.md`
- 数据图渲染与非数据图：`../7Route-diagram/SKILL.md`
- 绘图门禁：`../8Figure-gate/SKILL.md`
- 物理立体/3D 剖切：`../7Route-diagram/references/physical-3d.md`
- 论文版式：`../14Layout-and-format/SKILL.md`
