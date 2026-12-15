# U5 论文写作、双波审修与排版交付

本单元按赛事模板包完成论文撰写、独立双波审修、版式微调与最终产物打包，全部公式与数值严格照抄上游冻结真源。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只修改白名单章节 `.tex` 并仅重编受影响文档。
> 严禁改动锁定章节或上游计算结果，否则会触发字节守卫还原。
> 局部改写完成后同步复核摘要与结论中的对应数值引用。

## 阶段边界

- 负责范围：章节撰写、引用绑定、双波只读审修返修、预编译与 XeLaTeX 编译、抽页视觉调版、扁平 `产物/` 交付打包。
- 禁止越界：不在写作期重新推导或发明未验真数学定理，不改动冻结数据，不在排版阶段偷改正文结论与数值。

## 输入与产出

- 输入：`templates/<contest>/writing_guide.md` 与 `profile.json`、`work/reports/DERIVATION_LEDGER.md`、`work/reports/DATA_FREEZE.json`、`work/reports/LITERATURE_LEDGER.json`、`work/figures/registry.json`、`work/reports/U1..U4_DIGEST.json`。
- 产出：
  - `work/paper/` 完整 LaTeX 源码与编译产物 `work/paper/main.pdf`
  - `work/reports/SUBMISSION_MANIFEST.json` 与 `work/reports/U5_DIGEST.json`
  - 工作区根目录 `产物/`（`论文/`、条件 `AI使用说明/`、`原始数据/`、`支持材料/`、`其他/`）

## 工作流程

1. 先按 `contest_profile.template` 或 `contest_id` 从环境变量 `NMA_TEMPLATES` 对应目录读取 `<contest>/writing_guide.md` 与 `roles.json`，仅加载当前赛事规范。
   - 按 `TASK_CONTRACT.json` 的 `problems` 数量装配章节。只复制已启用角色的分问文件，禁止新增未被实际引用的分问文件。保留 `paper/result-values.tex` 与同名 JSON。
   - 英文赛检查图表英文覆盖。`in_paper` 模式在文末使用 `blocks/ai_report.tex` 并填写真实 `reports/AI_TOOL_USAGE.json`，`standalone_pdf` 模式在交付清单中登记独立 PDF。
2. 撰写正文时直接照抄 `DERIVATION_LEDGER.md` 已验真公式，经 `mcp_lookup_fact` 获取冻结数值与宏，严禁凭记忆手填数字或现场编造证明。
   - 每处定理、引理和证明声明在同一行给出 `\eqref{eq:q1:...}` 指向已验证的对应公式。
3. 需补充背景文献时调用同源 `mcp_search_papers` 与 `mcp_register_citation` 登记入账，确保正文 `\cite{}` 100% 命中 `LITERATURE_LEDGER.json`。
4. 写完初稿后过写后机械门禁（`--phase write`）与 Wave 1 并行只读裁判（公式数值照抄一致 ∥ 论文跨节一致），合并修复后再过 Wave 2 文风合规裁判（保留 `not_reproduced` 证据反证权）。
5. 尾段排版切换低思考档位：调用 `mcp_compile_tex(precompile_fix=True)` 编译并检查 `layout_drift_diff`，再调用 `mcp_check_pdf_page` 抽页视觉验收版式，只做间距与浮体定位微调，不改正文数值与结论。
6. 过尾段终验（`--phase verify`）并由 `lib.delivery` 打包输出至扁平 `产物/`（`in_paper` 赛事不生成独立 `AI使用说明/`）。
   - 编译后由编排器按实际物理页生成计页规则、`paper/page-map.json` 和摘要绑定。若边界标题无法识别，复核后在 `paper/page-spec.json` 填写 `schema_version=1` 与完整 `spans` 数组，每段含 `first`、`last`、`kind`、`title`，从第 1 页起无重叠覆盖所有页。

## 判据与自检

- `citation_ledger_check` 100% 命中已验真账本，`unregistered_proof_claim_scan` 与 `defensive_writing_scan` 0 违规。
- 英文赛 `en_coverage_ai_report` 0 中文残留且 AI 报告符合赛事规范。
- 题面、模型声明的参数量或冻结指标数达到 20 时，逐项使用 `\ResultValue{指标名}`，确保每个登记指标都可在正文或表格中定位。
- `layout_drift_diff` 确认排版阶段无正文与数值漂移，`publication`、`pdf_fonts` 与 `delivery_check` 全绿。

## 交回与失败处理

- 若 Wave 1 发现模型推导或计算结果与上游矛盾，严禁在论文中圆谎改数，立即回报编排器发起上游 `focus_patch`。
- 若 `mcp_compile_tex` 遇到 Windows 文件占用错误，提示关闭预览器后重试，严禁绕过 PDF 字体与页数终验。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 赛事写作包：`templates/<contest>/writing_guide.md`、`templates/<contest>/profile.json`

## 回合边界

- 初稿和引用就绪后立即交回编排器调度双波独立评审。返修按工单核对涉及的位置、证据和交叉引用。勿自行反复通审。
- 收到排版指令后才编译与抽页。遇到相同错误，先定位并修改，再重编受影响的文件。未改动的页面沿用有效核验记录，工具不可用时报告阻碍。排版完成后交回编排器进行打包与终验。
