# U5 论文写作、双波审修与排版交付

按赛事模板采用国赛**归纳推导·工科严密答卷**逻辑完成撰写、双波审修、排版微调与交付打包，公式与数值严格照抄上游冻结真源。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只修改白名单章节 `.tex` 并仅重编受影响文档。
> 严禁改动锁定章节或上游计算结果，否则会触发字节守卫还原。
> 局部改写完成后同步复核摘要与结论中的对应数值引用。

## 阶段边界

- 负责范围：章节撰写、`paper/paper-plan.json`、引用绑定、双波审修、XeLaTeX 编译、抽页调版、`产物/` 打包。
- 禁止越界：不发明定理，不改冻结数据；`figures/**` 锁定，只用 `paper/figures/` 副本或改图注。
- 结构契约：由 `paper/paper-plan.json` 声明 `modeling_layout`（单大章 `unified_section` / 分问大章 `per_problem_sections`）、`validation_layout`（全内嵌 `inline` / 紧凑独立章 `standalone_compact` / `hybrid`）、`appendix_mode`（2026 默认 `external_supporting` 0 页内置附录，或 `embedded`）及每问 2–5 个内容节点。
- 页数红线：摘要 1 页；主 PDF（含 AI 声明与文献）≤30 页；前置 ≤5.0 页、核心建模 ≥58%、独立检验 **≤2.5 页且 ≤2 表 ≤2 图**、评价 ≤1.3 页；禁改字号/行距/页边距。

## 输入与产出

- 输入：`templates/<contest>/writing_guide.md`、`profile.json`、`TASK_CONTRACT.json`、`DERIVATION_LEDGER.md`、`DATA_FREEZE.json`、`LITERATURE_LEDGER.json`、`figures/registry.json`、`U1..U4_DIGEST.json`。
- 产出：`paper/` 源码与 `main.pdf`（含 `paper-plan.json`、`figure_narrative.md`）、独立《AI工具使用详情.pdf》、《SUBMISSION_MANIFEST.json》、《U5_DIGEST.json》、《产物/》。

## 工作流程

1. 读 `writing_guide.md` 与 `roles.json`。**先写 `paper/paper-plan.json`** 再跑 `python -m lib.paper_structure assemble`：选定 `modeling_layout`、`validation_layout` 与 `appendix_mode`（2026 默认 `external_supporting` 0 页内置附录；旧赛/衍生赛可设 `embedded`），每问填 `type`、`title`（`问题N：<方法/模型名>`）、2–5 个有序 `sections`、非空 `deliverables`、`validation_owner`；≥2 问共用基础才开 `shared_base`；`ai_statement` 全模式必启。
2. **正文优先排图**：读 `figures/registry.json`，高价值核心图/机理图放正文（窄图用 `\paperfigurepair` 并排），写 `paper/figure_narrative.md`；`fig_roadmap` 推荐非强制（用则 ≥0.85\textwidth）。
3. **归纳推导工科流逐章写**（细则见 `writing_craft.md` 及内联子规范）：
   - 摘要最后写：`总-分(-总)` 方法先行→精确结果压轴（`n+2`/`n+1` 段），逐问方法名+1–2 个精确结果+结论；末段给检验与成立条件；严格 1 页、克制加粗、无公式/图表/引用/自我否定。
   - 前置 ≤5.0 页：重述留数字不照抄；分析每问 150–320 字（>480 FAIL），末节 `2.(N+1)` 可选；假设 **3–8 条（≤260 字，自然写依据，≤1 页）** 且正文引用；符号三列单位独立。
   - 建模 ≥58%：纯净白底学术风（禁花哨彩色框，可选极简 `\chaptertakeaway`）；`机理 → 编号方程（无末尾标点）+ 其中 → 求解步骤 → 精确数值与答案收口` 答复 `deliverables`。
   - 检验防写炸（≤2.5 页且 ≤2 表 ≤2 图）：只测 2–4 个外推参数、多参合一图一表、内嵌部分写“见 §5.x，此处从略”；**禁确定性 `CV=0 / 10次重跑` 凑数**，**禁优化/机理题套 `R²/MAPE/Ljung-Box`**。
   - 评价 ≤1.3 页（目标 0.5–0.9 页），带数值证据与具体改法。
   - **禁内部审计黑话**（刀刃快筛/保守探针/受控探针/治理性陈述/生产口径/报送结果/工作簿/台账/返修/门禁/管线）；`%` 转义 `\%`，禁 `\/`（`WRITE-22` FAIL）。
4. **AI 声明与文献**：`blocks/ai_statement.tex` 用 `\clearpage` 置于参考文献前、官方句式；文献 5–15 篇 GB/T 7714 闭环；独立《AI工具使用详情.pdf》填 `AI_TOOL_USAGE.json` 后跑 `make_ai_tools_pdf` 生成。
5. 过 `--phase write` → 交回 Wave 1/2 → 排版 `mcp_compile_tex(precompile_fix=True)` + `python -m lib.publication.preflight --root .` + `mcp_check_pdf_page` → 过 `--phase verify` 并打包至 `产物/`。`embedded` 附录仅排核心求解中文清单（禁排 `validate_results`/`audit_constraints`/`knife_edge`/`compute_receipts`/`register_metrics`/`freeze_results` 等内部脚本）。

## 判据与自检

- `paper-plan.json`、`check_skeleton`、`prose_lint`（含 `WRITE-19` 与 `WRITE-22`）、`preflight` 分阶段页码预算 0 FAIL；`ai_statement` 必启在文献前。
- `citation_ledger_check`、`unregistered_proof_claim_scan`、`defensive_writing_scan`、`layout_drift_diff`、`publication`、`pdf_fonts`、`delivery_check` 全绿；冻结指标 ≥20 用 `\ResultValue{}`。

## 交回与失败处理

- Wave 1 检出推导或结果矛盾严禁改数圆谎，回报编排器发起上游 `focus_patch`。
- `prose_lint`/`preflight`/Wave 2 缺陷按定位在源头修订，改结构先改 `paper-plan.json` 再重跑 `assemble`，不得绕过检查。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 写作工艺：`skills/_references/writing_craft.md`、`skills/_references/writing/ai_tools_pdf.md`
- 赛事写作包：`templates/<contest>/writing_guide.md`、`templates/<contest>/profile.json`

<!-- @include: skills/_references/stage_discipline.md -->
<!-- @include: skills/_references/writing_craft.md -->
