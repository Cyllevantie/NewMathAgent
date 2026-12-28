# 论文写作工艺与语言规范（CUMCM 总纲）

本文件是中文赛（CUMCM）写作规范的唯一总纲，U5 撰写、双波审修与验收均以本文件（含下文内联的子规范）为准；与 2026 国赛官方规则冲突时一律以官方为准。英文赛（MCM/ICM、APMCM）使用各自独立的英文写作 Skill 与英文写作规范，不适用本文件的摘要与中文语体规则。

各章节细则按模块拆分为以下文件（加载本文件时自动一并加载，内容同属一套契约，禁止相互抵触）：

- 摘要规范：`skills/_references/writing/abstract.md`
- 重述与问题分析：`skills/_references/writing/analysis.md`
- 假设与符号说明：`skills/_references/writing/assumptions_symbols.md`
- 每问建模与求解（内容节点与 `paper-plan.json`）：`skills/_references/writing/modeling.md`
- 模型检验与稳健性（验证矩阵）：`skills/_references/writing/validation.md`
- 评价推广、语言与图表公式规范、契约清单：`skills/_references/writing/evaluation_language.md`

## 0. 官方硬规则（不可被任何写作技巧覆盖）

- 页面与页数：A4 电子版第 1 页为摘要专用页（题目 + 摘要 + 关键词 ≤ 1 页），不要目录、无承诺书/编号页；第 2 页起正文（含参考文献与 AI 声明）≤ 30 页；附录不限页数。
- 页数是上限不是 KPI：正文自然成稿建议 18–28 页（按题量与复杂度），不强制 65% 建模占比或固定字数下限；低于 28 页无需“补页”，严禁灌水、重复论证、堆图或放大字号行距。
- 页边距与版式：由模板 `_base/preamble.tex` 统一给定，U5 不得改动 `geometry`、字号或行距。
- 匿名与体积：论文、文件名、PDF 元数据、支撑材料不得出现姓名/学校/赛区；PDF/Word ≤ 20 MB，支撑材料 ZIP/RAR ≤ 20 MB。
- 附录与支撑材料：附录必须包含支撑材料文件列表与全部完整可运行源程序（无程序时写官方规定说明），并在正文标注对应章节。
- AI 工具使用声明（2026 起）：必须位于参考文献之前，标题固定“AI工具使用声明”；使用官方句式“本参赛队在竞赛过程中使用了AI工具，主要用于【简要用途】，详细使用情况见支撑材料。”（未使用 AI 写“本参赛队在竞赛过程中未使用任何 AI 工具。”）；使用过 AI 须在支撑材料中提供《AI工具使用详情.pdf》，核心建模由参赛队主导并逐项人工核验。
- 不可禁用的合规角色：`ai_statement`、`appendix`、`materials_list` 在 `roles.json` 中为 `disablable: false`；结构计划或门禁若发现禁用，直接判 FAIL。

## 1. 顶层章节骨架（固定顺序）与契约单一事实源

顶层顺序固定为：摘要页 → 一、问题重述 → 二、问题分析 → 三、模型假设 → 四、符号说明 → 五、模型的建立与求解 → 六、模型检验与稳健性分析 → 七、模型的评价与推广 → AI工具使用声明 → 参考文献 → 附录 → 支撑材料清单。顶层章节顺序与标题不得重排；第二节末与第六节内小节标题可按内容从允许候选或 plan 中确定。

**唯一结构事实源是 `work/paper/paper-plan.json`**：
- 每问的 `\subsection` 标题、2–5 个 `\subsubsection` 标题与顺序、`deliverables`、`type`、`validation_owner` 和全篇验证矩阵都由它声明；`.tex` 必须与它一致，`check_skeleton` 按它逐项核对。
- 任何其他文档中的示例标题都只是示例，不得当作必须逐字复制的固定小节模板；plan 之外不得新增未声明的 `\subsubsection`。

## 2. 交稿前契约自检（合并自各子规范，均以此为准）

- [ ] `paper/paper-plan.json` 合法：每问 2–5 个节点且顺序为 preprocessing→formulation→solution→results→validation；必含 `formulation` 与 `results`，题型要求的 `solution`/`preprocessing` 不缺；`deliverables` 非空；`validation_owner` 已指定。
- [ ] 每问标题为“问题N：<核心方法/模型名>”，不是通用工序名；`.tex` 的 `\subsection` 与 `\subsubsection` 和 plan 一一对应；旧固定五小节未出现；plan 外小节不存在。
- [ ] 每个 `results` 小节末尾有明确答案收口（数值 + 单位 + 方案/表/文件）直接回答 `deliverables`，并配加粗关键数字或 `\ResultValue`。
- [ ] 摘要 ≤1 页，每问有方法名与 1–2 个带单位定量结果，末段写检验与成立条件/适用范围（不写时间有限/笼统不足）。
- [ ] 第六章按验证矩阵全篇 ≥2 种不同检验且全部量化；预测题有误差/残差；优化题不硬套 R²；每问检验归属与 plan 一致、不两边重复。
- [ ] 假设 3–8 条均有依据与影响、被正文引用；符号表三列且单位独立成列；评价优缺点有证据、改进具体。
- [ ] 官方合规角色全部启用；AI 声明在参考文献前且为官方句式；附录含完整可运行源程序与支撑材料清单；无匿名违规；正文 ≤30 页、摘要 ≤1 页。
