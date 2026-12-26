# U5 论文写作、双波审修与排版交付

按赛事模板包完成论文撰写、独立双波审修、版式微调与交付打包，公式与数值严格照抄上游冻结真源。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只修改白名单章节 `.tex` 并仅重编受影响文档。
> 严禁改动锁定章节或上游计算结果，否则会触发字节守卫还原。
> 局部改写完成后同步复核摘要与结论中的对应数值引用。

## 阶段边界

- 负责范围：章节撰写、引用绑定、双波只读审修返修、预编译与 XeLaTeX 编译、抽页视觉调版、扁平 `产物/` 交付打包。
- 禁止越界：不发明未验真定理，不改冻结数据，不在排版阶段偷改结论与数值；`work/figures/**` 属 U4 且被 upstream_guard 锁定，只能通过 `work/paper/figures/` 副本或图注修订符号差异。
- 写作规范：工艺与文风以 `skills/_references/writing_craft.md` 为准，赛事官方要求优先。

## 输入与产出

- 输入：`templates/<contest>/writing_guide.md` 与 `profile.json`、`work/reports/DERIVATION_LEDGER.md`、`work/reports/DATA_FREEZE.json`、`work/reports/LITERATURE_LEDGER.json`、`work/figures/registry.json`、`work/reports/U1..U4_DIGEST.json`。
- 产出：
  - `work/paper/` 完整 LaTeX 源码与编译产物 `work/paper/main.pdf`
  - `work/paper/figure_narrative.md`（写前图表叙事计划：每图/表一行：章节、结论、引出句、解读要点）
  - `work/reports/SUBMISSION_MANIFEST.json` 与 `work/reports/U5_DIGEST.json`
  - 工作区根目录 `产物/`（`论文/`、条件 `AI使用说明/`、`原始数据/`、`支持材料/`、`其他/`）

## 工作流程

1. 先按 `contest_profile.template` 或 `contest_id` 从环境变量 `NMA_TEMPLATES` 对应目录读取 `<contest>/writing_guide.md` 与 `roles.json`，仅加载当前赛事规范。
   - 按 `TASK_CONTRACT.json` 的 `problems` 数量装配章节。只复制已启用角色的分问文件，禁止新增未被实际引用的分问文件。保留 `paper/result-values.tex` 与同名 JSON。
   - 英文赛检查图表英文覆盖。`in_paper` 模式在文末使用 `blocks/ai_report.tex` 并填写真实 `reports/AI_TOOL_USAGE.json`，`standalone_pdf` 模式在交付清单中登记独立 PDF。
2. 写前按 `figures/registry.json` 的 `placement` 区分正文主图（`main`）与附录图（`appendix`，用 `\appfigure` 写入同一 PDF 的 `sections/A1_appendix.tex`），落盘 `fig_id | 版位 | 章节 | 结论 | 引出句 | 要点` 到 `work/paper/figure_narrative.md`。
3. 按 `writing_craft.md` 逐章撰写：
   - 问题分析逐问写“难点 → 常规做法为何失效 → 本文结构性选择”，不堆结果数字；假设 3～6 条、各一句话并在正文被引用；符号表三列（符号/含义/单位）。
   - 公式先“将其定义为：/满足”，末尾不加标点，紧跟“其中，……”解释段；公式与数值照抄 `DERIVATION_LEDGER.md`，经 `mcp_lookup_fact` 取值，严禁手填或编造证明。
   - 结论边界严守实测证据：单向扰动不写双向 ±，阈值翻转须限缩稳健范围，硬编码区间不写自动识别，机理图公式符号须与正文方程同号。
   - 摘要最后写，按 `n+2` 段：总起段 → 逐问段（“针对问题N，”开头，方法 + 1～2 个带口径关键结果 + 结论）→ 末段（检验/边界/意义/价值）；无公式图表文献，每段加粗 ≤3 处。
   - 图表引用带论点或数字解读，不只写“如图 X 所示”；删空话套话、内部工作流话语与无证据评价。
   - 每处定理、引理和证明声明同行给出 `\eqref{eq:q1:...}` 指向已验证公式。
4. 需补充背景文献时调 `mcp_search_papers` 与 `mcp_register_citation` 入账，`\cite{}` 100% 命中 `LITERATURE_LEDGER.json`（中文赛 5–10 篇、中文优先、英文 2–4 篇，含 AI 工具条目与四要素说明）。
5. 初稿过写后机械门禁（`--phase write`，含 `prose_lint`）与 Wave 1 并行只读裁判（公式数值照抄 ∥ 跨节一致），修复后过 Wave 2 文风合规裁判（按 `writing_craft.md` rubric，保留 `not_reproduced` 反证权）。
6. 排版切低思考档位：`mcp_compile_tex(precompile_fix=True)` 编译并查 `layout_drift_diff`，`mcp_check_pdf_page` 抽页验收，只调间距与浮体，不改数值结论。
7. 过终验（`--phase verify`）并由 `lib.delivery` 打包至 `产物/`。计页规则与 `paper/page-map.json` 由编排器生成；边界识别失败时补写 `paper/page-spec.json`（`schema_version=1` 与无重叠全页 `spans`）。

## 判据与自检

- `citation_ledger_check` 100% 命中已验真账本；`unregistered_proof_claim_scan`、`defensive_writing_scan`、`prose_lint` 0 FAIL（ADVISORY 逐条清零或说明豁免）。
- 英文赛 `en_coverage_ai_report` 0 中文残留且 AI 报告合规。
- 冻结指标数 ≥20 时，正文与表格逐项使用 `\ResultValue{指标名}`，摘要只选每问 1～2 个主结果。
- `layout_drift_diff` 无正文/数值漂移；`publication`、`pdf_fonts`、`delivery_check` 全绿。

## 交回与失败处理

- Wave 1 检出推导或结果矛盾时，严禁改数圆谎，回报编排器发起上游 `focus_patch`。
- `prose_lint` 或 Wave 2 报告写作缺陷时按工单逐条修订，不得删规则或绕过检查。
- `mcp_compile_tex` 遇 Windows 文件占用时提示关闭预览器后重试，严禁绕过字体与页数终验。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 写作工艺：`skills/_references/writing_craft.md`
- 赛事写作包：`templates/<contest>/writing_guide.md`、`templates/<contest>/profile.json`

## 回合边界

- 初稿和引用就绪后立即交回编排器调度双波评审。返修按工单核对位置、证据与交叉引用，勿自行反复通审。
- 收到排版指令后才编译与抽页。相同错误先定位再修改并重编受影响文件；未改动页面沿用有效记录，工具不可用时报阻碍。排版完成后交回编排器打包与终验。
