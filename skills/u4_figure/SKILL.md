# U4 出版级三层正交绘图工厂

本单元基于冻结数据、自主学术配色、预取模板代码包与赛事版心/页数预算产出顶刊级矢量图表，遵循「统筹预取模板 → 语义定载体 → 跨家族防重复 → 正文/附录分层 + 单图画完即审」原则。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只重绘白名单中的目标图件。
> 先更新计算结果再重绘目标图。区分机检、视觉审核与人工复核。
> 单图返修在隔离沙盒完成确认后原子替换，严禁触碰无关图件。

## 阶段边界

- 负责范围：产出全篇矢量图表——1 张总路线图（`fig_roadmap`）+ 物理/几何题配 1–2 张机理图（`kind="mechanism"`，Python+TikZ 双矢量择优）+ 多张高密度数据/空间/诊断图（跨 7 图族不重复），并产出 `figures/latex_includes.tex`。
- 禁止越界：不修改 `results/` 与 `reports/DATA_FREEZE.json`，不写正文；表格由 U5 用 LaTeX `booktabs` 排版。

## 输入与产出

- 输入：`reports/TASK_CONTRACT.json`（版心宽与 `page_limit`）、`reports/MODEL_DESIGN.md`、`reports/DATA_FREEZE.json`、`results/` 明细、`reports/U3_DIGEST.json`、科研色板/色带目录、`figures/house_style.json`。
- 产出：
  - `reports/FIGURE_PLAN.json`、`reports/DISPLAY_PLAN.md`、`figures/_template_refs/RECIPES_FOR_THIS_PAPER.md` 及预取模板源码
  - `figures/*.pdf`、`figures/*.png`、`figures/gen_*.py` / `.html` / `.tex`、历史版本 `figures/candidates/<fig_id>/`、`figures/house_style.json`
  - `figures/registry.json`（含中文 `title`、`caption`、`placement`、`template_id`）、`figures/latex_includes.tex`、`reports/U4_DIGEST.json`（≤6 KB）

## 工作流程

0. **全篇统筹、版位分层与模板预取（必先执行）**：
   - 通读 `TASK_CONTRACT.json`、`MODEL_DESIGN.md`、`U3_DIGEST.json` 与 `results/` 明细；全量重跑**严禁 grep 残留 `paper/sections/*.tex`**。
   - **预算与主图优先分层（取消静态附录配额）**：按 `page_limit` 规划 **10–14 张高密度图**（1 张总路线图 + 物理/几何题 **1–2 张 `kind="mechanism"`** + 8–12 张多联数据/空间/诊断图），按价值分级：`P1`（总路线图、机理图、每问核心结果图，**必标 `main`**，禁任何问正文零主图）、`P2`（重要对比/诊断图，默认 `main`，仅 U5 编译逼近 25/30 页上限才下放附录）、`P3`（纯辅助扩展图才标 `appendix`，0–2 张硬上限，入 `\appfigure`）。
   - **题型标志图与密度红线**：按题型匹配标志图（详表见 `figure_craft.md`）：地理/跨洲题优先 1 张离线地图（`keywords` 含 `地图 spatial_map`，调 `geo_basemap`，禁编未建模国家值）；物理/PDE 选机理/等高线/3D/龙卷风；优化选路径/帕累托/甘特/瀑布；评价/政策选斜率/桑基/森林/哑铃/DID；预测/ML 选 SHAP/ROC/泰勒/云雨/聚类热图。`分类对比` ≤25%（≤3 张）、`空间与3D场` ≤3 张、`折线趋势` ≤40%；全宽 `single`(160mm) 仅限地图/连续场/3D/机理/网络/矩阵，稀疏单图改多联或收窄至 `115–135mm`，禁连 3 张同 `panel_spec`。
   - 调 `mcp_pick_figure_template(mode="plan_displays", figure_plan=[...], palette=..., cmap=...)` 去重并预取源码与 `ICONS_GUIDE.md` 至 `figures/_template_refs/`（数据图留空 `matched_chart_id`，只传 `family`/`keywords`/`panel_spec` 自动命中顶刊 `sci_*` 库，勿手写旧短名绕过）。
   - **高对比配色与多物理量分色**：离散选 `cur_npg`/`cur_science`/`cur_okabe`/`cur_tol_vibrant`/`cur_cobalt_coral`/`cur_nejm`/`cur_teal_orange`；同图不同物理量（如温度 $T$ 与含水率 $C$）禁共用色带，分暖冷色带（`inferno`/`ylorrd` vs `parula`/`mako`/`viridis`）；同量程子图共用 `shared_colorbar`。
1. **总技术路线图（画风优先·嵌套扩框，不调 PaperDraw）与几何机理图（双矢量逐张串行）**：
   - **总路线图（`fig_roadmap`, `html_katex`）**：读预取 `<template_id>.html` 与 `ICONS_GUIDE.md` 改写为 `figures/fig_roadmap.html`——**模板充当画风与排版语言**：印高**保底 ≥80mm**（`<75mm` 拦截）、**全图保底 ≥10 个内容框且每问至少拆 2–3 个递进子框，不设上限**（模板偏小则按同画风拉高画布扩框，不凑数）；拆掉无关外壳/图案并重配矢量图标；箭旁优先水平胶囊，竖排文字须列间隙 ≥52px 且 `dominant-baseline="central"` 防压框线；禁 CSS `fill` 覆盖白底白字、禁裸 `T_c`/`max_r`、禁公式墙与 `mcp_paperdraw_parallel`。调 `mcp_render_html_figure` 导出并过 `dom_audit`。
   - **物理/几何机理图（`kind="mechanism"`）**：**逐张串行**调 `mcp_paperdraw_parallel(action="draw", kind="mechanism", ...)`（2 张机理图禁同回合并发），双矢量（Python+TikZ）择优；几何/场景剖面占 ≥85%，**严禁画成卡片连箭头的流程图**与公式墙；标注用 `add_clean_callout` 留白引线，极短符号用 `withStroke`，严禁白框压图。
2. **数据图 / 空间 3D 场（逐图必先 `read_template` · 以模板编码为主体骨架）**：
   - **强制随画随读**：`RECIPES_FOR_THIS_PAPER.md` 为精干索引；**画每张数据图前必先调 `mcp_pick_figure_template(mode="read_template", fig_id=...)`** 完整阅读该图 `sci_*.py` 源码并记入已读台账（`mcp_check_figure` 强校验已读台账与 AST 视觉编码保真度，未读或退化为裸 `ax.plot`/`ax.bar` 直接退码 1 打回）。
   - **以模板骨架为主体改数据**：完整继承模板的图层结构、复合编码（误差棒/散点/显著性/内嵌窗/双轴/3D/云雨等）、色带与层次，仅将合成数组替换为 `results/` 冻结真值（≥5 联大模板按「子面板模块导航」拆取 1–4 契合面板重组）；辅助调用 `plot_utils`（`get_palette('auto')`/`get_colormap`/`add_clean_callout`/`reserve_headroom`/`shared_colorbar`/`tornado_sensitivity`/`save_academic_figure`）与 `geo_basemap`，**严禁抛弃模板裸写素图**。
   - **出版红线与多联网格对称**：禁 `plt.title`/`fig.suptitle`/KPI 胶囊；任意多联图（`1×2`/`1×3`/`2×2`/`2×3`/`3×2` 等）锁定等跨子图对称尺寸，**禁单子图向轴外挂字/图例撑歪网格**，密集折线/柱/散点轴调 `reserve_headroom(ax)` 留顶（热图/等高线保持满幅禁留白顶条），用 `add_clean_callout` 无白框引线标注；禁压线、白框挖洞（`opaque_label_patch`）与拥挤。
3. **质检登记与分层收尾**：每张图画完即调 `mcp_check_figure(..., placement=..., template_id=...)` 入账 `registry.json`（0 通过/1 修图/2 留现场）。短名词短语图注（中 ≤30 字、英 ≤16 词），分 `% === 正文主图 (main) ===` 与 `% === 附录补充图 (appendix · \appfigure) ===` 写入 `figures/latex_includes.tex` 与 `reports/U4_DIGEST.json`。

## 判据与自检

- `FIGURE_PLAN.json` 与 `RECIPES_FOR_THIS_PAPER.md` 就绪；10–14 张图、`main` 为主（`appendix` ≤2）、跨家族不重复、`registry.json` 含中文 `title`/`placement`/`template_id`。
- `figure_sources_check` 0 硬编码且 100% 绑定 `results/` 或 `DATA_FREEZE.json`；矢量几何 + Live-DOM 0 溢出/碰撞/截断，字号 ≥8.0pt，英文赛 0 中文残留，`latex_includes.tex` 路径全存在。

## 交回与失败处理

- 单图 3 轮仍退码 1 时换备选模板或拆分子图重构，禁放行重叠/截断图；数据缺口调 `mcp_lookup_fact` 核对，禁编造。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 工艺手册：`skills/_references/figure_craft.md`；写作规范：`skills/_references/writing_craft.md`
- 引擎：`core/figures/plot_utils.py`、`display_planner.py`、`mechanism_studio.py`、`figure_regen.py`、`icons.json`

## 回合边界

- 局部返修沿用已验收版本；全量重跑忽略残留 `paper/sections/*.tex` 重建；退出码 2 停轮询并回报待核验图号。
