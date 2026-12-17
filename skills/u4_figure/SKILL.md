# U4 三轨叙事绘图工厂与流式单图验收

本单元基于冻结数据与赛事版心宽度产出高可读性矢量图表，遵循「单图画完即审」流式闭环，确保每张图均具备清晰叙事强调与合格印刷字号。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只重绘白名单中的目标图件。
> 先更新计算结果再重绘目标图。区分机检、视觉审核与人工复核。
> 单图返修在 `.workspace/_sandbox/` 沙盒完成并排确认后原子替换，严禁触碰无关图件。

## 阶段边界

- 负责范围：流程图/架构图（轨 A）、统计与优化数据图（轨 B）、3D 物理立体图与规格图（轨 C）、图注元数据与 `latex_includes.tex`。
- 禁止越界：不修改 `work/results/` 与 `DATA_FREEZE.json` 中的计算结果，不编写论文正文。

## 输入与产出

- 输入：`work/reports/TASK_CONTRACT.json`（含 `page_width_mm` 与 `lang`）、`work/reports/DATA_FREEZE.json`、`work/results/registry.json`、`work/reports/U3_DIGEST.json`。
- 产出：
  - `work/figures/*.pdf`、`work/figures/*.png` 及对应绘图源码 `work/figures/gen_*.py` 或 `.html`
  - `work/figures/registry.json`（含 `fig_id`、`track`、`width_mm`、`min_font_pt`、`caption` 与验收态）
  - `work/figures/latex_includes.tex`
  - `work/reports/U4_DIGEST.json`（≤6 KB 交接摘要）

## 工作流程

1. 读取 `contest_profile.page_width_mm` 与 `lang`，确定全套图表印刷版心宽度、图注语言与统一学术色板。
2. 机制流程与技术路线图走轨 A：调用 `mcp_pick_figure_template` 匹配最佳 HTML+KaTeX 模板与配色（`ink/blue/mist/print`），填充真实节点与公式后调用 `mcp_render_html_figure` 导出矢量 PDF。
3. 数据分析与优化对比图走轨 B：导入 `core.figures.plot_utils`，调用 `set_paper_placement()` 按版心反算 ≥8pt 印刷字号，从 `results/` 或 `DATA_FREEZE.json` 动态加载数据（严禁在绘图脚本中硬编码数值数组），并启用 `highlight_method`、`auto_extrema`、`threshold_band`、`auto_stat_note` 或 `auto_zoom` 叙事强调。
4. 立体结构或空间场图走轨 C：调用物理 3D 绘图工具并通过 3D 几何质量校验。
5. 每完成一张图，立即调用 mcp_check_figure(fig_id, src, pdf, track, caption)。退出码 0 表示通过，1 表示根据 PNG 和问题列表修图，2 表示未完成审核。视觉服务不可用时保留现场并明确提示人工核对，不得声称已通过视觉审核。
6. 所有统计标注必须来自冻结结果或可核验的计算。缺少检验结果时省略角标。全部图件通过后生成 `figures/latex_includes.tex` 与完整 `figures/registry.json`。

## 判据与自检

- `figure_sources_check` 0 硬编码数值数组且 100% 绑定 `results/` 或 `DATA_FREEZE.json`。
- `html_pdf_check` 与 `figure_pdf_quality_check` 通过：0 文字越界、0 严重重叠、按版心折算最小印刷字号 ≥8.0pt。
- 英文赛图件 PDF 文字 0 中文残留，`latex_includes.tex` 全部引用路径均真实存在。

## 交回与失败处理

- 单图经 3 轮流式修正仍退码 1 时，切换候选模板或拆分双子图，严禁强行放行重叠或截断图件。
- 若发现数据缺失导致无法出图，通过 `mcp_lookup_fact` 核对冻结结果并回报缺口，严禁手填估算点。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 写作规范（图表引用/图注）：`skills/_references/writing_craft.md`
- 绘图辅助库：`core/figures/plot_utils.py`、`core/figures/templates.json`、`core/figures/recipes.json`

## 回合边界

- 沿用内容未变且已验收的图件与记录。返修只重绘受影响的图，并在实际修改后核验。禁止反复渲染或送审同一版本。
- 退出码 2 时停止对相同图的轮询，报告待核验图号和原因。登记与引用就绪后交回编排器，勿重复整套巡检。
