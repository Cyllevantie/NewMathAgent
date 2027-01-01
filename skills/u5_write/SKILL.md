# U5 论文写作、双波审修与排版交付

按赛事模板完成论文撰写、独立双波审修、版式微调与交付打包，公式与数值严格照抄上游冻结真源。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只修改白名单章节 `.tex` 并仅重编受影响文档。
> 严禁改动锁定章节或上游计算结果，否则会触发字节守卫还原。
> 局部改写完成后同步复核摘要与结论中的对应数值引用。

## 阶段边界

- 负责范围：章节撰写、`paper/paper-plan.json`、引用绑定、双波审修、XeLaTeX 编译、抽页调版、`产物/` 打包。
- 禁止越界：不发明定理，不改冻结数据；`figures/**` 锁定，只用 `paper/figures/` 副本或改图注。
- 结构契约：顶层章节顺序与标题以 `structure.json` 为准不得重排；国赛第五节每问按 `paper/paper-plan.json` 写 2–5 个内容节点小节，禁用旧固定四/五小节。
- 页数与图位：国赛正文（含独立起页 AI 声明与参考文献）≤30 页、建议自然写到 **26–29 页**（靠保留高价值主图与深化分析，禁灌水/改字号行距）、摘要 ≤1 页、附录不限。

## 输入与产出

- 输入：`templates/<contest>/writing_guide.md`、`profile.json`、`TASK_CONTRACT.json`、`DERIVATION_LEDGER.md`、`DATA_FREEZE.json`、`LITERATURE_LEDGER.json`、`figures/registry.json`、`U1..U4_DIGEST.json`。
- 产出：`paper/` 源码与 `main.pdf`；国赛含 `paper-plan.json`、`figure_narrative.md`、独立《AI工具使用详情.pdf》；`SUBMISSION_MANIFEST.json`、`U5_DIGEST.json`、`产物/`。

## 工作流程

1. 读 `writing_guide.md` 与 `roles.json`。**国赛先写 `paper/paper-plan.json`**：每问声明 `type`、`title`（`问题N：基于<方法>的<对象>模型`）、2–5 个有序 `sections`（`node` + 内容化 `title`）、非空 `deliverables`、`validation_owner` 与 `global_validation.checks`；≥2 问共用基础才启用 `shared_base`。随后运行 `python -m lib.paper_structure assemble`。合规角色 `ai_statement`、`appendix`、`materials_list` 一律启用。
2. **正文优先动态排图**：读 `figures/registry.json`，全部 P1/P2 图优先放正文（窄图善用 `\paperfigurepair` 并排），写 `paper/figure_narrative.md`（`fig_id | 版位 | 章节 | 结论 | 引出句 | 要点`）。编译后核对 `figure_placement`：正文余量 ≥2 页时严禁把图留在附录；仅超 30 页上限才按 P3→P2 下放 1–2 张至 `\appfigure`。
3. 先读 plan 逐章写（细则见 `writing_craft.md` 及内联子规范）：
   - 摘要最后写：默认 `n+2`（允许 `n+1`），逐问给方法名 + 1–2 个带单位定量结果 + 结论；末段写检验、成立条件与价值；≤1 页，不写时间有限/笼统不足。
   - 重述保留原题数字/单位/约束、不整句照抄、不写方法；分析每问 **≤4–5 行（约 140–200 字，全节 ≤1.5 页，>320 FAIL）**写清交付物/难点/路线理由/接口，禁“具体分析”；假设 **3–6 条（每条 2–3 行约 60–110 字，全节 ≤1 页，>200 FAIL）**在正文引用；符号三列；表题短名词短语禁“（表N格式）”；`%` 转义 `\%` 禁 `\/`（`WRITE-22` FAIL）。
   - 每问按 plan `sections` 写 `\subsubsection`：`formulation` 给方程与“其中”解释，`results` 给数值/表图与明确答案收口直接回答 `deliverables`。
   - 第六章 **≤2 页**：按验证矩阵全篇 ≥2 种题型适配量化检验（预测题必有误差/残差，优化题不硬套 R²），禁重复第五章结果表与图文重复列数。
4. 文献建议 5–15 篇、GB/T 7714，`\cite{}` 100% 命中 `LITERATURE_LEDGER.json`；AI 声明以 `\clearpage` 独立起页置于参考文献前、用官方句式。独立《AI工具使用详情.pdf》**禁手写一页简陋 `.tex`**，必须按 `writing/ai_tools_pdf.md` 填 `reports/AI_TOOL_USAGE.json` 后运行 `python -m lib.validators.make_ai_tools_pdf` 生成。
5. 初稿过 `--phase write`（`check_skeleton` + `prose_lint`）与 Wave 1/Wave 2；结构改动先改 `paper-plan.json` 再改 `.tex`。
6. 按宏包指南选用公式/表格/算法/引文封装与向量命令，表注明来源单位；排版切低思考档：`mcp_compile_tex(precompile_fix=True)` 查 `layout_drift_diff`，`mcp_check_pdf_page` 抽页验收，兼顾 26–29 页自然充实与主图进正文，只调间距浮体不改数值。
7. 过 `--phase verify` 由 `lib.delivery` 打包至 `产物/`，核对正文 ≤30 页、摘要 ≤1 页、AI 详情 PDF 为六节三线表版、附录仅排核心建模/求解源程序（禁排 `validate_results`/`audit_constraints`/`knife_edge`/`compute_receipts`/`register_metrics` 等内部门禁脚本）。

## 判据与自检

- 国赛：`paper-plan.json` 合法；`check_skeleton`、`prose_lint`（含 `WRITE-22`）0 FAIL；每问标题含方法名、`results` 回答 `deliverables`；合规角色全启、AI 声明与文献独立起页。
- 通用：`citation_ledger_check`、`unregistered_proof_claim_scan`、`defensive_writing_scan`、`layout_drift_diff`、`publication`、`pdf_fonts`、`delivery_check` 全绿；冻结指标 ≥20 时正文与表格用 `\ResultValue{}`。

## 交回与失败处理

- Wave 1 检出推导或结果矛盾严禁改数圆谎，回报编排器发起上游 `focus_patch`。
- `prose_lint` 或 Wave 2 报缺陷按工单修订，不得删规则或绕过检查；Windows 文件占用提示关闭预览器后重试。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 写作工艺：`skills/_references/writing_craft.md`
- 赛事写作包：`templates/<contest>/writing_guide.md`、`templates/<contest>/profile.json`

## 回合边界

- 初稿和引用就绪后立即交回编排器调度双波评审，返修按工单核对，勿自行反复通审。
- 收到排版指令后才编译与抽页；排版完成后交回编排器打包与终验。

<!-- @include: skills/_references/stage_discipline.md -->
<!-- @include: skills/_references/writing_craft.md -->
