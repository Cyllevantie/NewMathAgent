# 出版级科研绘图工艺手册

本手册为 U4 阶段与图工作台的统一工艺规范，遵循「语义注册（Layer 1）× 模板与拓扑骨架（Layer 2）× 全篇统一视觉语言与色板（Layer 3）」三层正交体系。

## 1. 自主配色与真源解耦 (`EffectiveColorContext`)

- **图集预览与 U4 自主作图解耦**：图集前端的色板点击（`config/figure_color_prefs.json`）仅用于模板预览、收藏与图工作台手动调色，**不会劫持 U4 自动作图配色**；只有当用户或 Agent 在单图/工作区显式指定色板时才覆盖。
- **Agent 自主选色与高对比鲜明节奏**：U4 / Display Planner 依论文学科与各图数据语义自主挑选色板与色带——优先采用鲜明、高辨识度顶刊色板（`cur_npg`、`cur_science`、`cur_okabe`、`cur_tol_vibrant`、`cur_cobalt_coral`、`cur_nejm`、`cur_lancet`、`cur_teal_orange`），同时允许按语义分色（差值/相关用 `rdbu`/`coolwarm`/`rdylbu`，二维连续场/热力/三维曲面用 `ylorrd`/`inferno`/`parula`/`viridis`/`mako`，相邻概念图轮换主色槽位避免单调）。严禁把主柱、甘特条或主曲线大面积冲淡泛白（`lighten_hex` ≤ 0.20 或直接使用高饱和主色；浅色底/低透明度仅用于置信带与背景区间）。
- **工作区生效优先级**：单图显式参数 > 显式环境变量 > `FIGURE_PLAN.json` 单图/全篇规划 > `house_style.json` > 工作区种子自动选定学术色板。
- **离散分类与架构分层（`scope=live`）**：HTML/SVG 一律使用 `:root` 语义变量 `--c1..--c6` 及其派生的 `solid / tint / soft / ink`（WCAG 文字对比度 ≥ 4.5:1），确保图集与图工作台实时换色零损耗。
- **连续与发散物理场（`scope=cmap`）**：热力图、等值线、相关性矩阵、3D 曲面与渐变色阶条统一使用 `get_colormap()` 或 `--cmap-1..--cmap-8` / `--cmap-grad`。

## 2. 三层正交协作纪律与版位分层

1. **第 1 层：语义与数据形态（`core/figures/archetypes.json`）**
   - 所有图型由声明式注册表统一驱动（`conceptual_flow`、`statistical_data`、`spatial_3d_field`、`physical_mechanism`、`composite_multi_panel`、`network_relation` 等，可无限扩展），按载体选择对应渲染引擎与视觉自检标准。
   - **总图专走多画手 + 领域标志图优先**：仅全篇 1 张总技术路线图（`fig_roadmap`，`kind="first_figure"`）调用 `mcp_paperdraw_parallel` 4 画手并行探索并锁定 House Style；不为每个子问题机械套画流程框图，子问题动态/算法机制优先使用真实数据驱动的 Matplotlib 空间路径、甘特排程、收敛轨迹与分布图。
   - **全篇密度与正文/附录分层**：面向 25/30 页赛事论文规划 10–14 张高信息密度多联图，通过 `placement="main"`（约 7–9 张正文主图）与 `placement="appendix"`（约 3–5 张附录诊断/详细排程/扩展敏感性图，配合 `\appfigure` 写入同一 PDF 的附录 `sections/A1_appendix.tex`）在守住正文页数上限的同时充分保留高粒度定量证据。
2. **第 2 层：模板与拓扑骨架（颜色无关、画风无关）**
   - 模板与构图语法只决定空间逻辑骨架（如分阶段管线、时间脊柱、双轨耦合、真实坐标路径、甘特+装载阶梯、断轴柱散点、云雨分布、双向龙卷风、多联评估等），不写死颜色与卡片皮肤。
   - 工作区 `work/figures/house_style.json` 与 `display_planner.py` 自动执行跨家族去重，确保全篇 `分类对比` 柱状图不超过 2–3 张，禁止将所有结果塌缩成单调平铺柱状图。
3. **第 3 层：全篇统一视觉语言（`core/figures/house_styles.json`）**
   - 内置多套可扩展出版级视觉语言（白纸虚线编辑部风、顶刊极简墨线建筑风、无框浅色带叙事流、工程机理剖切线稿风、结构化微图定量画报风、经典黑白印刷风等）。
   - **一篇论文锁定 1 套 House Style + 协调色板**：首图初次 4 画手并行时探索不同「视觉语言 × 拓扑骨架」方向，作者采用某稿即自动锁定全篇 House Style。
   - 单图点击「重新生成」时，保持原论文版面尺寸不变，按新骨架重新构图并追加到「历史绘图」。

## 3. 实验数据图极简出版与六项精修铁律

- **零图内主标题 / 副标题**：严禁调用 `plt.title()`（单图）或 `fig.suptitle()`（多联图）放置居中主标题；完整图题与释义全部交由 LaTeX `\caption{}` 排版。
- **子图角标规范**：仅多联图（`nrows * ncols > 1`）使用 `label_panels(axes, panel_titles=[...])`（通过 `ax.set_title(..., loc='left')`）贴紧子图左上角标 `(a) ...`、`(b) ...`，避免 `transAxes` 在等比例坐标下漂移；单联图顶部彻底干净留白。
- **图内文字最小化，用几何层表达信息**：严禁彩色圆角 KPI 胶囊、仪表盘卡片外框、多行结论摘要框；改用判据/约束参考线（`threshold_band`）、置信/分位区间带（`uncertainty_band`）、双向差值箭头（`annotate_gap`）表达关键信息；每张子图最多 2 条单行短标注（深墨色 `#1E293B`）。
- **六项出版级视觉细节**：① **正文同款衬线字体与 STIX 数学排版**：`plot_utils` 与 `figkit` 默认统一采用中文宋体（`SimSun`/`STSong`）+ 英文 `Times New Roman` + `mathtext.fontset="stix"`，与论文正文无缝一致，物理变量一律使用 LaTeX 数学排版（`$C^*$`, `$h_m$`, `$t^*$`，严禁裸 ASCII）；② **多物理量语义分色与色条去重**：同一多联图展示不同物理量（如温度 $T$ 与含水率 $C$）时必须使用语义区分色带（热/温用暖色带 `inferno`/`ylorrd`，水分/浓度用冷色带 `parula`/`mako`/`viridis`），而共享同一物理量与量程的联图只保留 1 条 `shared_colorbar()`；主柱/主曲线保持高饱和对比（`lighten_hex(c, <=0.18)`）；③ **1–6 联自由拼图、单图密度门槛与空间场上限**：全宽 160mm 单图仅限二维连续场/等高线相图、三维响应曲面、空间网络与机理剖面，稀疏单图收窄至 `115–135mm` 或配对拼图，全篇二维连续场 ≤ 3 张并主动混搭 3D 曲面、龙卷风敏感性图（`tornado_sensitivity()` 附直接数值与基准线）、残差闭合图、相轨迹与云雨分布；④ **亮度自适应等高线与零冲白**：`contour_field()` 自动按局部色带亮度切换黑白 `clabel` 与圆整刻度，严禁暗色背景写黑字或大片冲白；⑤ **零压线与零拥挤机械硬门禁**：`check_pdf_geometry()` 将 `line_through_text`、`text_overlap` 与 `text_crowding` 全部列为 `major` 硬阻断；机理图融合 XeLaTeX/TikZ 矢量几何与无衬线白底光晕标注，且严格单图出稿、停用直接生图 API；⑥ `save_academic_figure()` 自动附带可直编矢量 `.svg` 并执行画布压线/重叠审计。
- **去卡片化清洗**：重绘历史遗留仪表盘/卡片风数据图时，彻底剥离圆角外框、底纹卡片与 KPI 徽章，还原为纯白底细轴（`0.75–0.85pt`、`declutter_axes`）出版级 Matplotlib 图表。

## 4. 质量门禁与图工作台互通红线

- 严禁图内出现“图 X / Fig. X”外标题、严禁内部管线词（`TASK_CONTRACT` / `DATA_FREEZE` / `台账` / `修正项`）、严禁末尾省略号截断（`…`）与中圆点（`·`）串词。
- 自由 HTML+SVG 保留零视觉代价的 `data-edit="card|badge|text|formula|illustration|arrow"` 与 `:root` 色板变量，支持在图工作台无损直编并自动同步至「历史绘图」。
