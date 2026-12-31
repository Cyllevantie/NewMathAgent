# U5 论文写作、双波审修与排版交付

按赛事模板完成论文撰写、独立双波审修、版式微调与交付打包，公式与数值严格照抄上游冻结真源。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只修改白名单章节 `.tex` 并仅重编受影响文档。
> 严禁改动锁定章节或上游计算结果，否则会触发字节守卫还原。
> 局部改写完成后同步复核摘要与结论中的对应数值引用。

## 阶段边界

- 负责范围：章节撰写、`paper/paper-plan.json`、引用绑定、双波审修、XeLaTeX 编译、抽页调版、`产物/` 打包。
- 禁止越界：不发明定理，不改冻结数据；`work/figures/**` 被 upstream_guard 锁定，只用 `work/paper/figures/` 副本或改图注。
- 结构契约：顶层章节顺序与标题以当前赛事模板（`structure.json`）为准不得重排；国赛第五节每问按 `paper/paper-plan.json` 写 2–5 个内容节点小节，禁用固定“四小节/五小节”切分。
- 页数原则：页数是上限不是 KPI。国赛正文（含参考文献与 AI 声明）≤30 页、摘要 ≤1 页、附录不限；建议 18–28 页自然成稿，禁止灌水凑页或改字号行距。

## 输入与产出

- 输入：`templates/<contest>/writing_guide.md`、`profile.json`、`TASK_CONTRACT.json`、`DERIVATION_LEDGER.md`、`DATA_FREEZE.json`、`LITERATURE_LEDGER.json`、`work/figures/registry.json`、`U1..U4_DIGEST.json`。
- 产出：`work/paper/` 源码与 `main.pdf`；国赛必须有 `work/paper/paper-plan.json` 与 `figure_narrative.md`；`SUBMISSION_MANIFEST.json`、`U5_DIGEST.json`；根目录 `产物/`。

## 工作流程

1. 按 `contest_profile.template` 读 `writing_guide.md` 与 `roles.json`。**国赛先写 `work/paper/paper-plan.json`**：依 `TASK_CONTRACT.json` 问题数与交付物、`DERIVATION_LEDGER.md`、`reports/models/` 为每问声明 `type`、`title`（`问题N：基于<方法>的<对象>模型`）、2–5 个有序 `sections`（`node` + 内容化 `title`）、非空 `deliverables`、`validation_owner`（`chapter6` 或 `problem`）与 `global_validation.checks` 验证矩阵；≥2 问真共用基础才启用 `shared_base`（并在 `blocks/model_section.tex` 写 `\subsection{共用建模基础}`）。随后运行 `python -m lib.paper_structure assemble` 生成 `paper/structure.json` 与 `paper-structure.tex`。官方合规角色 `ai_statement`、`appendix`、`materials_list` 一律启用（不可禁用）。
2. 按 `figures/registry.json` 的 `placement` 区分主图与附录图，绑定到 `paper-plan.json` 的问题/节点，写 `work/paper/figure_narrative.md`（`fig_id | 版位 | 章节 | 结论 | 引出句 | 要点`）。
3. 先读 plan 再逐章写（细则见 `writing_craft.md` 及其内联子规范）：
   - 摘要最后写：默认 `n+2`（允许紧凑 `n+1`），逐问段用“针对/对于问题N”等自然标签，含方法名 + 1–2 个带单位定量结果 + 结论；末段写检验、成立条件/适用范围与价值；≤1 页，不强制每段加粗，不写时间有限/笼统不足。
   - 重述保留原题数字/单位/约束、不整句照抄、不写方法；分析逐问写“交付物→难点→路线理由→接口”（建议每问 200–450 字，无 190 字硬上限），不写“具体分析”；假设 3–8 条带依据并在正文引用；符号三列不设 ≤15 行；评价给有证据的优缺点与具体改法。
   - 每问按 plan 的 `sections` 顺序写 `\subsubsection`，标题照抄 `title`；`formulation` 给方程与“其中”解释，`results` 给数值/表图与明确答案收口句直接回答 `deliverables`。
   - 第六章按验证矩阵写检验设计/分问题结果/稳健边界：全篇 ≥2 种题型适配量化检验（优化题用可行性/复算/基线，预测题必有误差/残差，机理题用守恒/收敛），不强求 ±20% 或 R²。
4. 文献建议 5–15 篇、GB/T 7714，`\cite{}` 100% 命中 `LITERATURE_LEDGER.json`；AI 声明置于参考文献之前、用官方固定句式。
5. 初稿过 `--phase write` 机械门禁（`check_skeleton` + `prose_lint`）与 Wave 1（公式数值 ∥ 跨节一致），修复后过 Wave 2（按 plan 与验证矩阵审）。旧五段式、plan 外小节、缺 `results`、泛词标题会被判 FAIL；结构调整先改 `paper-plan.json` 再改 `.tex` 保持一致。
6. 按宏包指南用封装宏（未选包禁用，向量 `\bm`）；排版：`mcp_compile_tex(precompile_fix=True)` 查 `layout_drift_diff`，`mcp_check_pdf_page` 抽页验收，只调间距浮体不改数值。
7. 过终验（`--phase verify`）由 `lib.delivery` 打包至 `产物/`，核对正文 ≤30 页、摘要 ≤1 页、附录含源程序、清单一致。

## 判据与自检

- 国赛：`paper-plan.json` 通过契约校验；`check_skeleton` 与 `prose_lint` 0 FAIL；每问标题含方法/模型名、每个 `results` 回答 `deliverables`；合规角色全部启用且 AI 声明在参考文献前。
- 通用：`citation_ledger_check` 全命中；`unregistered_proof_claim_scan`、`defensive_writing_scan` 0 FAIL；`layout_drift_diff`、`publication`、`pdf_fonts`、`delivery_check` 全绿。
- 冻结指标 ≥20 时正文与表格逐项用 `\ResultValue{指标名}`，摘要每问只选 1–2 个主结果。

## 交回与失败处理

- Wave 1 检出推导或结果矛盾时严禁改数圆谎，回报编排器发起上游 `focus_patch`。
- `prose_lint` 或 Wave 2 报缺陷时按工单修订，不得删规则或绕过检查。
- `mcp_compile_tex` 遇 Windows 文件占用时提示关闭预览器后重试，严禁绕过字体与页数终验。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 写作工艺：`skills/_references/writing_craft.md`
- 赛事写作包：`templates/<contest>/writing_guide.md`、`templates/<contest>/profile.json`

## 回合边界

- 初稿和引用就绪后立即交回编排器调度双波评审，返修按工单核对位置、证据与交叉引用，勿自行反复通审。
- 收到排版指令后才编译与抽页；排版完成后交回编排器打包与终验。
