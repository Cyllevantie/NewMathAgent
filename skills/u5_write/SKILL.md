# U5 论文写作、双波审修与排版交付

按赛事模板完成论文撰写、独立双波审修、版式微调与交付打包，公式与数值严格照抄上游冻结真源。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只修改白名单章节 `.tex` 并仅重编受影响文档。
> 严禁改动锁定章节或上游计算结果，否则会触发字节守卫还原。
> 局部改写完成后同步复核摘要与结论中的对应数值引用。

## 阶段边界

- 负责范围：章节撰写、引用绑定、双波审修返修、预编译与 XeLaTeX 编译、抽页调版、扁平 `产物/` 交付打包。
- 禁止越界：不发明未验真定理，不改冻结数据，不在排版阶段偷改结论与数值；`work/figures/**` 属 U4 且被 upstream_guard 锁定，只能通过 `work/paper/figures/` 副本或图注修订符号差异。
- 写作规范：以 `skills/_references/writing_craft.md` 与 `templates/<contest>/writing_guide.md` 为准，官方要求优先；模板 `paper/sections/` 的标题层级与顺序不得重排。

## 输入与产出

- 输入：`templates/<contest>/writing_guide.md`、`profile.json`、`work/reports/DERIVATION_LEDGER.md`、`DATA_FREEZE.json`、`LITERATURE_LEDGER.json`、`work/figures/registry.json`、`work/reports/U1..U4_DIGEST.json`。
- 产出：`work/paper/` 完整 LaTeX 源码与 `main.pdf`；`work/paper/figure_narrative.md`（图表叙事计划）；`work/reports/SUBMISSION_MANIFEST.json`、`U5_DIGEST.json`；工作区根目录 `产物/`（`论文/`、条件 `AI使用说明/`、`原始数据/`、`支持材料/`、`其他/`）。

## 工作流程

1. 按 `contest_profile.template` 读取 `writing_guide.md` 与 `roles.json`；按 `TASK_CONTRACT.json` 的 `problems` 数装配章节，只复制已启用角色文件。保留 `paper/result-values.tex` 与同名 JSON；英文赛检查图表英文覆盖。对照 `config/AI_USAGE_FACTS.json` 填 `reports/AI_TOOL_USAGE.json`（机构写模型厂商非 ZCode）；`in_paper` 写 `blocks/ai_report.tex`，`standalone_pdf` 登记独立详情 PDF。
2. 按 `figures/registry.json` 的 `placement` 区分正文主图（`main`）与附录图（`appendix`，`\appfigure` 写入 `sections/A1_appendix.tex`），落盘 `fig_id | 版位 | 章节 | 结论 | 引出句 | 要点` 到 `work/paper/figure_narrative.md`。
3. 按 `writing_craft.md` 逐章撰写（国赛要点）：
   - 摘要最后写：`n+2` 段，每问段含方法名+带单位数字+结论并加粗关键数字；600–900 字且一页内；关键词 4–6 个；无公式/图表/文献/交叉引用。
   - 重述按背景/已知/任务重写且连续 20 字不抄原题；分析逐问“特征→方法对比→选择依据→递进关系”；假设 4–8 条四要素齐全并正文引用；符号三列、无量纲写“—”、≤15 行。
   - 每问按“目标/变量→约束/方程→求解算法→结果分析”展开；公式有引出、编号、无末尾标点、“其中”解释段，求解参数写全；结果用“观察→解释→影响”并回答题意；图表先引出再解释。
   - 检验至少 2 种（±20% 灵敏度、R²/RMSE/MAPE+残差、收敛/10 次 CV/蒙特卡洛 ≥1000）并写量化结论；评价按 3–4 优点（带证据）/2–3 缺点（忽略→偏差→改）/2–3 推广。
   - 结论边界与实测一致；机理图符号与正文同号；定理/证明同行给 `\eqref`。公式数值照抄 `DERIVATION_LEDGER.md`，经 `mcp_lookup_fact` 取值。
4. 补充文献时调 `mcp_search_papers`/`mcp_register_citation` 入账，`\cite{}` 100% 命中 `LITERATURE_LEDGER.json`（5–15 篇、期刊 ≥60%）；AI 声明在参考文献前，用官方句式并 \cite ai_tool 条目。
5. 初稿过写后机械门禁（`--phase write`，含 `prose_lint`）与 Wave 1 并行只读裁判（公式数值照抄 ∥ 跨节一致），修复后过 Wave 2 文风合规裁判（按 `writing_craft.md` rubric）。
6. 排版切低思考档位：`mcp_compile_tex(precompile_fix=True)` 编译并查 `layout_drift_diff`，`mcp_check_pdf_page` 抽页验收，只调间距与浮体，不改数值结论。可选宏包由新会话写入 `work/config/latex_packages.*`，未选不加载；已选逐项评估，能加分才用，不为用而用。
7. 过终验（`--phase verify`）并由 `lib.delivery` 打包至 `产物/`。国赛正文按 30 页写足（≤30 页，目标 28–30 页；摘要另计、附录不限），不足先补实质内容；计页规则与 `paper/page-map.json` 由编排器生成，边界识别失败时补写 `paper/page-spec.json`（`schema_version=1` 与无重叠全页 `spans`）。

## 判据与自检

- `citation_ledger_check` 100% 命中已验真账本；`unregistered_proof_claim_scan`、`defensive_writing_scan`、`prose_lint` 0 FAIL（ADVISORY 逐条清零或说明豁免）。
- 英文赛 `en_coverage_ai_report` 0 中文残留且 AI 报告合规；国赛按 `writing_craft.md` 自检。
- 冻结指标数 ≥20 时，正文与表格逐项使用 `\ResultValue{指标名}`，摘要只选每问 1–2 个主结果。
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
