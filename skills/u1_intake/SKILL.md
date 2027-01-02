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

- 路径基准：工具命令 cwd 是 `work/`。Bash/Python 读写原始文件用 `../产物/原始数据/`，写入报告用 `reports/...`（不要写 `work/reports`）；下文 `work/reports/...` 与 `产物/原始数据/...` 均为工作区根相对路径，用于 `mcp_profile_data`、登记与交付核对。
- 输入：`产物/原始数据/` 下的题面文本、PDF、图片与数据表；`templates/<contest>/profile.json`；`knowledge/INDEX.json`。
- 产出：
  - `work/reports/TASK_CONTRACT.json`（含原文 `quote` 锚点、题号序列、`contest_profile` 锁定字段）
  - `work/reports/INTAKE_REPORT.md`（题意拆解、边界条件与歧义清单）
  - `work/reports/DATA_PROFILE.json`（存在表格附件时输出紧凑字段与量纲摘要）
  - `work/reports/FIGURE_MANIFEST.json`（存在图像附件时输出非裸图说明清单）
  - `work/reports/LITERATURE_LEDGER.json`（约 10 篇已验真文献台账）
  - `work/reports/U1_DIGEST.json`（≤6 KB 交接摘要）

## 工作流程

1. 扫描 `产物/原始数据/`，对大表格调用 `mcp_profile_data` 获取紧凑结构，避免一次性读入全表撑爆上下文。
   - 题面为 PDF 时先用 mcp_profile_data(path, page=1) 核对总页数，按需换页或用 next_offset 续读。公式歧义或扫描页再定点查原图。接口不支持 PDF 或图片时，用本地 PyMuPDF 按页提取正文。若扫描页无法辨认，明确标记缺失内容，禁止猜测。
   - CSV、Excel、Parquet 按文件和工作表各探查一次，max_rows 仅调整展示行数。若 sampled=true，明确报告样本范围，需要全表结论时再指定 full_scan=true。题面提及的附件未上传时如实记录，不反复扫描目录或编造数据。
   - 若赛题本身属于**无附表开放式建模题**（题面未提供任何实测数据表，区别于“题面提及附件但未上传”），在 `INTAKE_REPORT.md` 明确标注 `data_regime: open_no_attachment`，并整理题面物理/工程常数量级与待标定参数先验区间，供 U2/U3 构建显式标注为合成/基准（synthetic/benchmark）的可复现仿真与参数扫描实验。
   - 若附件含时序、离散采样或物理观测数据，在 `INTAKE_REPORT.md` 同步记录采样间隔、首尾突变/阶跃特征、正负号约定及题面未明说的建模歧义（如采样点间输入保持方式、未给定碰撞/松弛/滤波参数），供 U2 核验数据生成机制。
2. 逐问提取目标、已知条件、隐含约束与原文数字（数字、单位、文件名、硬约束原样保留），写入 `TASK_CONTRACT.json` 并附原文锚点，否则下游无法复核题意一致性。
   - 填写 `schema_version=1`、`problems`（按顺序登记 Q1、Q2 等）和非空 `requirements`。每项含唯一 `id`、`status=mapped`、`source` 和 `model_anchor`。
   - 两类锚点都填写 `file` 与逐字 `quote`。`source.file` 形如 `产物/原始数据/problem.txt`，`model_anchor.file` 用 `reports/INTAKE_REPORT.md`。
   - `source_semantics`、`model_semantics` 逐一核对 `quantifier`、`scope`、`unit`、`time_reference`。无对应概念写 `not_applicable`。
3. 读取选定赛事包的 `profile.json`，将 `template`、`lang`、`page_width_mm`、`ai_statement_mode`、`code_comment_lang` 写入 `contest_profile`。
4. 调用 `mcp_search_knowledge` 检索匹配题型与赛事评审要点卡片，记录关键建模风险。
5. 调用 `mcp_search_papers` 与 `mcp_register_citation` 检索并验真文献：中文赛 5–15 篇（期刊 ≥60%、中文优先、英文 2–4 篇，模型原典单列），英文赛 8–12 篇，全部写入 `LITERATURE_LEDGER.json`；中文赛需登记 AI 工具条目（工具名称、版本型号、开发机构、使用日期）。
   - 先核对现有台账。按题意缺口分组搜索，每组先筛选、排除无关结果并验真，再决定是否补搜。不要连续换近义词扩搜，数量和语言占比只是目标，不能冒充验真。相同 DOI 沿用已有引用键。
   - 区分 empty、partial 和 unavailable。服务限流或不可用时尊重冷却时间，记录待核验项，禁止把未检索到等同于文献不存在。撤稿、无匹配或题录冲突时核对来源再更正，勿原样重试。
6. 若存在附件图片，为每张图写入清晰语义说明至 `FIGURE_MANIFEST.json`，禁止空描述或占位词。
7. **仅美赛（MCM/ICM，国赛严禁调用）**：若赛题聚焦真实世界场景/工程实体（如地理地标、历史石阶、水利/能源设施、生态物种），可调用 `mcp_fetch_background_image` 检索零 Key 开源图库（Wikimedia Commons / NASA / Openverse，仅筛 CC0/CC-BY/Public Domain）并暂存 2–3 张候选实景图至 `work/figures/_bg_candidates/`（附归属引文），供 U4 视觉审核后用于 Section 1.1；纯抽象题或离线返回 `fallback_to_25d` 时无需重试，交由 U4 自动降级为 2.5D 概念机理图。

完成上述产物后立即交回编排器。机械检查由编排器运行，收到返修单时只修对应条目。不要反复打开门禁源码、执行整套自检或重扫已分析的数据。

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

<!-- @include: skills/_references/stage_discipline.md -->
