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
   - **两轨极简分工（模板直改直出 vs 按题现画机理图）**：
     - **总技术路线图（`fig_roadmap`）与全部数据图完全同构**：由 `plan_displays` 从 258 套按排布×画风分类的美赛 O 奖/顶刊 HTML 流程图模板与 1,965 套 Matplotlib 数据图模板中自动匹配并预取源码（含 `ICONS_GUIDE.md` 120 枚内置矢量图标）至 `figures/_template_refs/`；U4 继承预取模板的视觉画风、按本篇论文真实模块自由增删重构框体与矢量小图标（**总路线图不调 `mcp_paperdraw_parallel`**），本地导出矢量 PDF/PNG 后立即 `mcp_check_figure` 核验。全篇仅 1 张总技术路线图，不为每个子问题机械套画流程框图。
     - **几何/物理机理图（`kind="mechanism"`）**：因每道题的几何剖面与物理过程独一无二，单独调用 `mcp_paperdraw_parallel(kind="mechanism")` 走三引擎能力池按题双槽现画择优——空间/剖切/光路/多层场景题自动配对 `Python 物理机理精绘 + 扁平 2.5D 矢量机理图 (svg25d, HTML+SVG+KaTeX, 支持工作台平面直编与实时换色)`，纯二维力学/一维网格题仍走 `Python + XeLaTeX/TikZ`，并附带物理合理性视觉专审（规划 2 张机理图时**逐张串行调用**，严禁同回合并发两组触发排队超时）；**严禁退化成 3–5 张并排圆角卡片连箭头的流程图**，版式排布自由（不限左右/上下/中心剖切），但必须同时包含具象几何/场景剖面（如风暴云雨、涌浪堤坝、受损建筑、径向控制体与通量箭头）与核心定量微图/耦合反馈要素。
     - **MCM/ICM Section 1.1 背景实景图（`track="web_photo"`，严格限美赛英文题，国赛/国内赛严禁使用）**：当 U1 通过 `mcp_fetch_background_image` 在 `work/figures/_bg_candidates/candidates.json` 暂存了开源授权（CC0/CC-BY/Public Domain）实景候选图时，U4 先用 `mcp_view_figure` 视觉核验候选图清晰度、无水印与题意强相关性；选定 1–2 张后调用 `mcp_render_html_figure(bg_candidate_ids=[...], out_pdf="figures/fig_background.pdf")` 合成为出版级矢量边框 PDF+PNG，再调用 `mcp_check_figure(..., track="web_photo")` 登记入台账，并将 `suggested_cite_key` 与 `suggested_ieee_bibitem` 透传给 U5 写入 Section 1.1 图注与 `references.tex`。若候选图均不合适或题目为抽象/离线场景，则无缝降级为 2.5D 概念机理示意（`mcp_paperdraw_parallel(kind="mechanism", render_engine="svg25d")`），绝不编造图片或硬塞低质网图。
   - **全篇密度与“正文优先、超页才下放”动态分层**：面向 25/30 页赛事论文规划 10–14 张高信息密度多联图，**取消“必须凑满 3–5 张附录图”的静态配额**，改为按信息价值分级标注 `priority` 与 `placement`：
     - **P1 核心主图（必须 `placement="main"`）**：总技术路线图、几何/物理机理图、以及**每一道子问题的核心结果主图**（严禁把某道题唯一的结果图或机理图发配附录、导致正文该问无专属图）；
     - **P2 重要分析图（默认 `placement="main"`）**：重要敏感性、多方案对比、收敛/误差诊断图；先安排进正文，仅当 U5 编译后正文逼近或超过 25/30 页硬上限时，再由 U5 顺位下放至附录 `\appfigure`；
     - **P3 纯辅助扩展图（`placement="appendix"`，0–2 张硬上限）**：仅对超密细分过程图、整页原始排程或次要补充对照图预先标为 `appendix`（配合 `\appfigure` 写入 `sections/A1_appendix.tex`）。
2. **第 2 层：模板与拓扑骨架（颜色无关、画风无关）**
   - 模板与构图语法只决定空间逻辑骨架（如分阶段管线、时间脊柱、双轨耦合、真实坐标路径、甘特+装载阶梯、断轴柱散点、云雨分布、双向龙卷风、多联评估等），不写死颜色与卡片皮肤。
   - 工作区 `work/figures/house_style.json` 与 `display_planner.py` 自动执行跨家族去重，确保全篇 `分类对比` 柱状图不超过 2–3 张，禁止将所有结果塌缩成单调平铺柱状图。
3. **第 3 层：全篇统一视觉语言（`core/figures/house_styles.json`）**
   - 内置多套可扩展出版级视觉语言（白纸虚线编辑部风、顶刊极简墨线建筑风、无框浅色带叙事流、工程机理剖切线稿风、结构化微图定量画报风、经典黑白印刷风等）。
   - **一篇论文锁定 1 套 House Style + 协调色板**：首图初次 4 画手并行时探索不同「视觉语言 × 拓扑骨架」方向，作者采用某稿即自动锁定全篇 House Style。
   - 单图点击「重新生成」时，保持原论文版面尺寸不变，按新骨架重新构图并追加到「历史绘图」。

## 2.5 流程图与总技术路线图工艺红线（画风继承 · 框体按论文重构 · 壳饰可拆 · 矢量图标 · 公式克制）

- **模板是“画风语言”而非“死板填空表” + 双保底不封顶**：总技术路线图从 `figures/_template_refs/<template_id>.html` 预取的 1:1 美赛 O 奖/顶刊模板起步，**严格继承原模板的视觉画风**（配色变量、柔和渐变、细边框/虚实线、微阴影、卡片圆角与字号层次，严禁调 PaperDraw 压扁成简陋虚线框），同时全篇总路线图**打印高度保底 ≥ 80mm**（`<75mm` 扁条触发机检拦截）、**全图保底 ≥ 10 个独立内容框且每个核心问题/阶段至少拆出 2–3 个递进小方框**（**不设上限**，按本篇真实建模脉络自由扩展）——**框多了直接删、若命中模板本身较扁较小则按同款画风自然拉高画布并展开关键子步骤**，杜绝凑数废框。
- **果断剥离无关外壳与原题插画 + 矢量图标重配**：若模板带有拟物外框（如显示器窗口壳、货架、装饰画框）或与本题无关的图案，改写时**直接拆掉外壳与无关插画**，改为从 `figures/_template_refs/ICONS_GUIDE.md`（120 枚内置矢量 SVG 图标）挑取契合本题的小图标，或手写 10–30 行简洁内联 `<svg>` 微示意（全走 `var(--c1)..var(--c6)` 实时换色）。
- **语义护色与原色保留**：通过 `mcp_render_html_figure` 导出时，引擎自动对高饱和红首色板（如 `cur_npg`/`cur_nejm`）执行流程图语义槽位重排（将深海蓝/沉稳冷色排入 `--c1` 主框架，珊瑚红留作 `--c5`/`--c6` 点睛强调，同时保持数据图色板不变）；若模板原配 `:root` 色系最契合，也可显式传 `palette="native"` 原样保留。
- **箭旁说明防压框线 & SVG 排坑铁律**：箭旁文字优先使用**水平小胶囊**置箭头上/下方；若必须用竖排文字（`rotate(-90)`/`writing-mode: vertical-rl`）放在列间，**列间隙必须 ≥52px（≥2.2×字号）且设 `dominant-baseline="central"`**，严禁塞进 24–36px 窄缝压到卡片边线（`svg_text_border_overlap` / `dom_text_border_overlap` 硬阻断）。SVG 徽章严禁 CSS 类写 `fill:#fff` 覆盖标签 `fill` 属性造成白底白字（`svg_invisible_text` 硬阻断）；下标须用 HTML `<sub>`/KaTeX/SVG `<tspan>` 或 Unicode（禁裸 `T_c`/`C_s`/`max_r`/`ρc_p`）；卡片 `<g>` 避免整组套 `<feDropShadow>` 防止 PDF 文字栅格化。
- **只减“公式墙”，不减视觉细节**：整张流程图最多保留 **1–3 处最核心的主控方程、目标函数或关键判据**（单个方框内绝不超过 1 个单行短公式）；其余方程组与约束压缩为简短方法短语或紧凑变量符号，把完整推导留给正文。

## 3. 实验数据图极简出版与六项精修铁律

- **零图内主标题 / 副标题**：严禁调用 `plt.title()`（单图）或 `fig.suptitle()`（多联图）放置居中主标题；完整图题与释义全部交由 LaTeX `\caption{}` 排版。
- **子图角标规范**：仅多联图（`nrows * ncols > 1`）使用 `label_panels(axes, panel_titles=[...])`（通过 `ax.set_title(..., loc='left')`）贴紧子图左上角标 `(a) ...`、`(b) ...`，避免 `transAxes` 在等比例坐标下漂移；单联图顶部彻底干净留白。
- **图内文字最小化，用几何层表达信息**：严禁彩色圆角 KPI 胶囊、仪表盘卡片外框、多行结论摘要框；改用判据/约束参考线（`threshold_band`）、置信/分位区间带（`uncertainty_band`）、双向差值箭头（`annotate_gap`）表达关键信息；每张子图最多 2 条单行短标注（深墨色 `#1E293B`）。
- **标注无白框三层避让铁律（严禁白色矩形框压图挖洞）**：① **90% 优先放留白区 + 细引线**：用 `add_clean_callout(ax, text, xy, xytext, mode="leader")`（TikZ 用透明 `lbl` + `leader`）把透明文字放在空白通道并用 `0.65–0.8pt` 细引线指向目标，不碰图元、不加白框；② **极短 1–4 字符号贴线时用贴字描边**：如 `$\theta$`、`$r$`、`$n$`、`$d_{HR}$` 必须紧贴线条时，Matplotlib 用 `add_clean_callout(..., mode="outline")`（`patheffects.withStroke` 贴笔画外缘柔和白边，无矩形切口），TikZ 用超紧 `symlbl`（`inner sep=0.6pt`）；③ **长公式与多参数说明严禁入图**：完整拟合方程留给正文或图注，图内只标简短物理名+符号（如 `大气透射 $\eta_{\mathrm{at}}(d_{HR})$`）；`check_pdf_geometry()` 对压盖光束/曲线的多行或超宽无边框白块触发 `opaque_label_patch` 硬拦截。
- **任意多联网格对称锁定与轴内留顶（解耦适用于 `1×2`/`1×3`/`2×2`/`2×3`/`3×2`/`1+2`/`3+2` 等一切组合图）**：通过 `subplot_grid` / `GridSpec` + `constrained_layout=True` 保证同行/同列等跨子图物理宽高严格对齐；**严禁在多联图中让个别子图向轴外伸出 `clip_on=False` 标注或外挂侧边图例**（否则 `bbox_inches="tight"` 会把整张网格撑歪）；折线/柱状/散点子图较满时，调用 `reserve_headroom(ax, top=0.18)` 在**坐标轴内部**腾出干净顶部留白区落字（**满幅连续热图/等高线场 `contourf`/`pcolormesh`/`imshow` 严禁留顶部白条，须贴满坐标框**），公共图例/色条统一收口至全图顶/底/侧通栏（`consolidate_shared_legends` / `shared_colorbar`）。
- **六项出版级视觉细节**：① **正文同款衬线字体与 STIX 数学排版**：`plot_utils` 与 `figkit` 默认统一采用中文宋体（`SimSun`/`STSong`）+ 英文 `Times New Roman` + `mathtext.fontset="stix"`，与论文正文无缝一致，物理变量一律使用 LaTeX 数学排版（`$C^*$`, `$h_m$`, `$t^*$`，严禁裸 ASCII）；② **多物理量语义分色与色条去重**：同一多联图展示不同物理量（如温度 $T$ 与含水率 $C$）时必须使用语义区分色带（热/温用暖色带 `inferno`/`ylorrd`，水分/浓度用冷色带 `parula`/`mako`/`viridis`），而共享同一物理量与量程的联图只保留 1 条 `shared_colorbar()`；主柱/主曲线保持高饱和对比（`lighten_hex(c, <=0.18)`）；③ **1–6 联自由拼图、全题型标志图与空间场上限**：全宽 160mm 单图仅限离线矢量地理地图（调 `core.figures.geo_basemap`，2–5 研究区用世界定位+放大框+嵌入模型对比，多地区用分级/气泡地图，绝不编造未建模国家数值）、二维连续场/等高线相图、三维响应曲面、空间网络与机理剖面，稀疏单图收窄至 `115–135mm` 或配对拼图，全篇二维连续场 ≤ 3 张并按题型主动混搭 3D 曲面、龙卷风敏感性、桑基/和弦/网络、斜率/森林/哑铃、SHAP/ROC/泰勒/STL/生存曲线与云雨/山脊分布；④ **亮度自适应等高线与零冲白**：`contour_field()` 自动按局部色带亮度切换黑白 `clabel` 与圆整刻度，严禁暗色背景写黑字或大片冲白；⑤ **零压线与零拥挤机械硬门禁与多矢量机理图**：`check_pdf_geometry()` 将 `line_through_text`、`text_overlap` 与 `text_crowding` 全部列为 `major` 硬阻断；机理图采用 `Python` / `TikZ` / `扁平 2.5D (svg25d)` 三引擎按题材双槽并行择优并做物理合理性视觉专审（停用直接生图 API），几何剖面与多层通量箭头占画幅 ≥85%，严禁底部大块公式墙框；⑥ `save_academic_figure()` 自动附带可直编矢量 `.svg` 并执行画布压线/重叠审计。
- **去卡片化清洗**：重绘历史遗留仪表盘/卡片风数据图时，彻底剥离圆角外框、底纹卡片与 KPI 徽章，还原为纯白底细轴（`0.75–0.85pt`、`declutter_axes`）出版级 Matplotlib 图表。
- **逐图强制先读模板与 AST 视觉保真硬门禁**：`RECIPES_FOR_THIS_PAPER.md` 保持为精干索引目录（<15 KB），不再堆砌全量源码；画每张数据图前**必须先调用 `mcp_pick_figure_template(mode="read_template", fig_id="<fig_id>")`** 随画随读对应单文件 `sci_*.py` 源码并写入已读台账。`gen_fig_*.py` 须以该模板的图层与复合视觉编码（如误差棒+散点+显著性、热图+侧边曲线、双视角 3D、内嵌局部放大等）为主体骨架替换冻结数据，`plot_utils` 仅作配色/留顶/无白框引线/落盘辅助；`mcp_check_figure` 对未读模板（`template_not_read`）或退化为裸素图（`template_visual_drift`）执行硬阻断。
- **大复合图按需现拆纪律**：当 `RECIPES_FOR_THIS_PAPER.md` 匹配到 ≥5 联顶刊大复合图而本图规划为 1–4 联时，按照自动生成的「子面板模块导航（含精确行号与 `★ 推荐抽取` 标记）」仅拆取与本题冻结数据高度契合的 1–4 个子面板绘制函数与视觉样式并用 `subplot_grid` 重组，直接舍弃无关子面板——既严禁为了凑齐原模板联数去编造废话子图，也严禁因模板代码较长而整份弃用回退成极简默认图。

## 4. 质量门禁与图工作台互通红线

- 严禁图内出现“图 X / Fig. X”外标题、严禁内部管线词（`TASK_CONTRACT` / `DATA_FREEZE` / `台账` / `修正项`）、严禁末尾省略号截断（`…`）与中圆点（`·`）串词。
- 自由 HTML+SVG 保留零视觉代价的 `data-edit="card|badge|text|formula|illustration|arrow"` 与 `:root` 色板变量，支持在图工作台无损直编并自动同步至「历史绘图」。
