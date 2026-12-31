# U4 出版级三层正交绘图工厂

本单元基于冻结数据、自主学术配色、预取模板代码包与赛事版心/页数预算产出顶刊级矢量图表，遵循「统筹预取模板 → 语义定载体 → 跨家族防重复 → 正文/附录分层 + 单图画完即审」原则。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只重绘白名单中的目标图件。
> 先更新计算结果再重绘目标图。区分机检、视觉审核与人工复核。
> 单图返修在隔离沙盒完成确认后原子替换，严禁触碰无关图件。

## 阶段边界

- 负责范围：产出全篇矢量图表——1 张总技术路线图（`fig_roadmap`）+ 物理/几何题配 1–2 张机理图（`kind="mechanism"`，Python + TikZ 双矢量并行择优）+ 多张高密度数据/空间/诊断图（跨 7 图族、子图型不重复），并产出 `figures/latex_includes.tex`。
- 禁止越界：不修改 `results/` 与 `reports/DATA_FREEZE.json`，不写论文正文；实验表格由 U5 用 LaTeX `booktabs` 排版。

## 输入与产出

- 输入：`reports/TASK_CONTRACT.json`（版心宽与 `page_limit`）、`reports/MODEL_DESIGN.md`、`reports/DATA_FREEZE.json`、`results/` 明细、`reports/U3_DIGEST.json`、科研色板/色带目录、`figures/house_style.json`。
- 产出：
  - `reports/FIGURE_PLAN.json`、`reports/DISPLAY_PLAN.md`、`figures/_template_refs/RECIPES_FOR_THIS_PAPER.md` 及预取模板源码
  - `figures/*.pdf`、`figures/*.png`、`figures/gen_*.py` / `.html` / `.tex`、历史版本 `figures/candidates/<fig_id>/`、`figures/house_style.json`
  - `figures/registry.json`（含中文 `title`、`caption`、`placement`、`template_id`）、`figures/latex_includes.tex`、`reports/U4_DIGEST.json`（≤6 KB）

## 工作流程

0. **全篇统筹、版位分层与模板预取（必先执行）**：
   - 通读 `TASK_CONTRACT.json`、`MODEL_DESIGN.md`、`U3_DIGEST.json` 并扫描 `results/` 明细数组；全量重跑时**严禁 grep 残留 `paper/sections/*.tex`** 沿用历史图号。
   - **数量、版位与机理图预算**：按 `page_limit`（25/30 页）规划 **10–14 张高密度图**（1 张总技术路线图 + 物理/PDE/几何题配 **1–2 张 `kind="mechanism"` 机理图** + 8–12 张多联数据/空间/诊断图），标注 `placement`：正文优先，核心证据/检验/灵敏度图一律 `main`（国赛正文 10–12 张）；仅整页原始大表、完整推导或逐时段完整排程可放 `appendix`（0–1 张，硬上限 2 张，入 `\appfigure`）。
   - **领域标志图与密度红线**：按题型选标志图（物理/PDE：圆柱径向控制体机理图、高分辨率二维等高线相图、三维响应曲面、残差闭合图、龙卷风；运筹：路径、甘特、置信带曲线、收敛、云雨、哑铃）。`分类对比` ≤ 25%（≤3 张）、`空间与3D场` ≤ 3 张（避免全篇重复同一二维等高线场）、`折线趋势` ≤ 40%；**全宽 `single`（160mm）仅限连续场/三维曲面/机理图/空间网络/矩阵**，稀疏柱/线图改为多联图或收窄至 `115–135mm`，禁止连续 3 张机械重复同一 `panel_spec`。
   - 调用 `mcp_pick_figure_template(mode="plan_displays", figure_plan=[...], palette=..., cmap=...)` 自动去重并预取源码至 `figures/_template_refs/RECIPES_FOR_THIS_PAPER.md`。
   - **自主高对比配色与多物理量分色**：离散选 `cur_npg`/`cur_science`/`cur_okabe`/`cur_tol_vibrant`/`cur_cobalt_coral`/`cur_nejm`/`cur_teal_orange`；同一多联图展示**不同物理量**（如温度 $T$ 与含水率 $C$）严禁共用同一色带，应区分暖冷色带（温度用 `inferno`/`ylorrd`，水分/浓度用 `parula`/`mako`/`viridis`）；展示**同一物理量与同量程**的子图合并为 1 条共享色条（`shared_colorbar`）。
1. **总技术路线图与机理图（严禁直接调用生图 API 整图生成）**：
   - 仅 1 张总路线图（`fig_roadmap`，`kind="first_figure"`）调 `mcp_paperdraw_parallel(action="draw", kind="first_figure", ...)` 4 画手纯矢量 HTML/SVG 并行择优并锁定 `house_style.json`。**流程图铁律**：精致轻量小方框总结 + 顺滑有向箭头（禁丑陋纯框 PPT，保留细线边框/左色条/虚线分区、内嵌 `<svg>` 微型示意/曲线/图标与箭旁白底标注）；**严控公式密度**——全图限 1–3 处核心公式，其余凝练为简短方法词，禁公式墙。
   - `kind="mechanism"` 调 `mcp_paperdraw_parallel(action="draw", kind="mechanism", ...)` **双矢量并行择优**（`Python 物理机理精绘` + `XeLaTeX/TikZ`，无 TeX 回退 Python，禁生图 API）；几何剖面/多层通量箭头占画幅 ≥85%，禁底部大块公式墙；标注带白底光晕且符号方向须与 `MODEL_DESIGN.md`/`DERIVATION_LEDGER.md` 同号一致。
2. **数据图 / 空间 3D 场（正文同款衬线字体 + 严守预取模板骨架）**：
   - 先读 `RECIPES_FOR_THIS_PAPER.md` 与 `<chart_id>.py`（含 `sci_*`），**沿用匹配模板的多联布局、内嵌窗/色标与视觉编码**（禁抛弃 `sci_*` 模板而把多张场图全画成 `contour_field()`；多场图须错开 3D 曲面、热图+剖面、相图/前沿）。
   - 用 `core.figures.plot_utils`（宋体/Times New Roman + `STIX` 数学字体；需二维等高线时用 `contour_field(..., levels>=44, clabel=True)` + `shared_colorbar`，敏感性用 `tornado_sensitivity()`，变量用 `$C^*$`/`$h_m$`/`$t^*$` 禁裸 ASCII），配合 `subplot_grid`、`get_palette('auto')`、`get_colormap()`、`declutter_axes`、`uncertainty_band`、`threshold_band`、`annotate_gap`、`auto_legend`、`consolidate_shared_legends`、`label_panels`、`save_academic_figure`，100% 读冻结数据。
   - **出版红线与防压字硬门禁**：禁用 `plt.title`/`fig.suptitle`；多联图用 `label_panels`；禁用 KPI 胶囊；严禁线条压字（`line_through_text`）与文字拥挤（`text_crowding`），`printplot.py`/`printtikz.py` 机检硬拦截。
3. **全量质检与强制登记**：**每张**图（总图/机理图/数据图）完成后立即调 `mcp_check_figure(fig_id, src, pdf, track, title=..., caption=..., placement=..., template_id=...)` 入账 `registry.json`。退码 0 通过，1 修图，2 视觉不可用保留现场。
4. **分层收尾**：短名词短语图注（中文 ≤30 字、英文 ≤16 词，无“图 X”）。分 `% === 正文主图 (main) ===` 与 `% === 附录补充图 (appendix · \appfigure，写入同一 PDF 的 sections/A1_appendix.tex) ===` 输出 `figures/latex_includes.tex` 与 `reports/U4_DIGEST.json`。

## 判据与自检

- `FIGURE_PLAN.json` 与 `RECIPES_FOR_THIS_PAPER.md` 就绪；全篇 10–14 张图且正文优先（`main` 为主，`appendix` ≤1 且硬上限 2）、跨家族不重复（分类柱状图 ≤3 张）、`registry.json` 含中文 `title`、`placement` 与 `template_id`。
- `figure_sources_check` 0 硬编码数组且 100% 绑定 `results/` 或 `DATA_FREEZE.json`。
- 矢量几何 + Live-DOM 通过：0 溢出/碰撞/越界、印刷字号 ≥8.0pt、无内部工程词或省略号截断。
- 英文赛 PDF 0 中文残留，`latex_includes.tex` 路径 100% 存在，`FIGURE_PLAN.json` 全部规划项已产出或登记跳过原因。

## 交回与失败处理

- 单图 3 轮修正仍退码 1 时，换用备选模板或拆分子图重构，严禁放行重叠或截断图件。
- 发现数据缺口调用 `mcp_lookup_fact` 核对并回报，严禁编造数据。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 出版绘图工艺手册：`skills/_references/figure_craft.md`
- 写作规范：`skills/_references/writing_craft.md`
- 引擎模块：`core/figures/archetypes.json`、`core/figures/house_styles.json`、`core/figures/plot_utils.py`、`core/figures/display_planner.py`、`core/figures/paperdraw_studio.py`

## 回合边界

- 局部返修可沿用已验收版本；U4 全量重跑须忽略残留 `paper/sections/*.tex`，从 `MODEL_DESIGN.md` 与 `results/` 重新规划重绘。退出码 2 时停止轮询并报告待核验图号。
