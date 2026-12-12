# U1 审题、文献检索与规格锁定

本单元解析原始赛题与附件数据，锁定赛事模板与版心规格，并建立经过验真的参考文献账本。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只修改白名单路径并仅执行对应子集检查。
> 严禁修改白名单外的锁定文件，否则会触发字节守卫还原。
> 若修改涉及 `shared:contract` 或 `shared:literature`，仅刷新受影响契约字段并保留未变更锚点。

## 阶段边界

- 负责范围：题目解析、附件探查、赛事模板与版心锁定、文献检索与验真登记。
- 禁止越界：不编写正式求解模型、不执行重型数值求解、不撰写正式论文正文。
- 确认机制：`manual` 模式在机械自检通过后暂停输出确认卡供人工核对；`auto` 模式仅在原始文件损坏、加密或关键契约缺失时停卡。

## 输入与产出

- 输入：`产物/原始数据/` 下的题面文本、PDF、图片与数据表；`templates/<contest>/profile.json`；`knowledge/INDEX.json`。
- 产出：
  - `work/reports/TASK_CONTRACT.json`（含原文 `quote` 锚点、题号序列、`contest_profile` 锁定字段）
  - `work/reports/INTAKE_REPORT.md`（题意拆解、边界条件与歧义清单）
  - `work/reports/DATA_PROFILE.json`（存在表格附件时输出紧凑字段与量纲摘要）
  - `work/reports/FIGURE_MANIFEST.json`（存在图像附件时输出非裸图说明清单）
  - `work/reports/LITERATURE_LEDGER.json`（约 10 篇已验真文献台账）
  - `work/reports/U1_DIGEST.json`（≤6 KB 交接摘要）

## 工作流程

1. 扫描 `产物/原始数据/`，对大表格调用 `profile_data` 获取紧凑结构，避免一次性读入全表撑爆上下文。
2. 逐问提取目标、已知条件、隐含约束与原文数字，写入 `TASK_CONTRACT.json` 并附原文锚点，否则下游无法复核题意一致性。
   - 填写 `schema_version=1`、`problems`（按顺序登记 Q1、Q2 等）和非空 `requirements`。每项含唯一 `id`、`status=mapped`、`source` 和 `model_anchor`。
   - 两类锚点都填写 `file` 与逐字 `quote`。`source.file` 形如 `产物/原始数据/problem.txt`，`model_anchor.file` 用 `reports/INTAKE_REPORT.md`。
   - `source_semantics`、`model_semantics` 逐一核对 `quantifier`、`scope`、`unit`、`time_reference`。无对应概念写 `not_applicable`。
3. 读取选定赛事包的 `profile.json`，将 `template`、`lang`、`page_width_mm`、`ai_statement_mode`、`code_comment_lang` 写入 `contest_profile`。
4. 调用 `search_knowledge` 检索匹配题型与赛事评审要点卡片，记录关键建模风险。
5. 调用 `search_papers` 与 `register_citation` 检索并验真文献，目标 8–12 篇（中文赛中英文约 5:5，英文赛以英文为主 8–10 篇），全部写入 `LITERATURE_LEDGER.json`。
6. 若存在附件图片，为每张图写入清晰语义说明至 `FIGURE_MANIFEST.json`，禁止空描述或占位词。

## 判据与自检

- `TASK_CONTRACT.json` 通过 `check_contract` 与 `task_contract_issues` 检查，题号连续且关键数字覆盖完整。
- `contest_profile` 五项必填字段完整且 `page_width_mm` 在合法版心范围内。
- 所有登记文献均含 `verified: true` 且无撤稿记录。
- 存在表格或图片附件时，`DATA_PROFILE.json` 与 `FIGURE_MANIFEST.json` 均已落盘且非空。

## 交回与失败处理

- 机械自检报 `needs_input` 时补齐缺失契约文件或字段，不跳过输入校验。
- 机械自检报 `unavailable` 时保留现场并上报环境或文件物理故障。
- 文献检索接口限流时记录剩余待查关键词并切换备用学术源，严禁手动伪造 DOI 或条目标题。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 赛事模板配置：`templates/<contest>/profile.json`
- 知识库索引：`knowledge/INDEX.json`
