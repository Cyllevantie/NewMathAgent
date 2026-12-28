# MCM/ICM 美国大学生数学建模竞赛评分偏好与写作规范

结构单一事实源：`work/paper/outline.json`（写正文前先冻结并通过 `outline_check`）。写作工艺总纲：`english_writing_craft.md`（含自动内联的章节子规范）。

## 直接英文写作与证据邻近

- 全文、Summary、图表与代码注释直接英文写，严禁中文稿翻译；内部报告可中文记事实，成稿围绕冻结方程与数字重新组织。禁止抄历年 O 论文原句。
- O 与 M 的关键差距是主张后紧邻证据（claim-evidence adjacency）：假设后同/下句给理由（60.0% vs 23.7%）、图引用后紧跟数值读图（57.6% vs 47.4%）；摘要小数结果、机理、方法理由、条件限定同理。只有 sensitivity/limitation 字样而无数字范围不加分。

## Summary Sheet（物理第 1 页，一页硬上限）

- 五种组织均可（模型分块、First/Second/Finally、For Task N 直映射、内嵌短标签、命名框架），Keywords 3–6 个。每任务一段：难点 → 模型与理由（方法先于数字）→ 1–2 个带单位/基线结果（`\ResultValue`）→ 验证 → 结论；末段写成立边界与价值。禁 we 外的人称 I，禁公式/图/表/引用，加粗 ≤3 处/段不整句。
- 词数 380–480（或 280–560 宽带）仅 advisory 不判 FAIL；硬约束是一页内并覆盖 `summary_plan.task_claims` 全部任务。

## 章节顺序、任务 Recipe 与标题

- Canonical 功能顺序：`Summary → Contents → Introduction（Background / Restatement / 可选 Literature / Our Work + 路线图）→ Assumptions & Justifications → Notations → 各 Task 独立 \section → Sensitivity, Robustness, and Error Analysis（默认独立）→ Evaluation（Strengths / Limitations / Further Discussion）→ 交付文书（仅题面要求时）→ References → Appendix（计入 25 页）→ Report on Use of AI（25 页后不计页）`。
- 顶层任务数、标题与子节以 `outline.json` 为准；recipe 取 `design_optimization`、`prediction`、`mechanism_dynamics`、`estimation_inverse`、`rule_comparison`、`factor_explanation`、`evaluation_policy` 之一，或 `generic`（须给 `generic_reason`）/`mixed(a,b)`。每问标题形如 `Task n: <Model> for <Object>`，禁用 `Model Development` 及通用三段格子名；层级 ≤3。
- 数据预处理只在 `data_owner=true` 的任务写，后问回指；假设 4–7 条建议区间，写“陈述+同/下句依据+范围”并在正文引用；符号表三列单位独立。
- 公式照抄 `DERIVATION_LEDGER.md`：冒号引出 + 紧跟 `where` 解释符号；末尾标点风格全篇一致（英文 ADVISORY）。区分 feasible / best found / proven optimal；改编文献模型交代为何选、改什么、增量、符号。

## 灵敏度、评价与交付文书

- 灵敏度四步：参数与扰动范围及理由 → 量化输出变化 → 机理/阈值 → 决策后果与适用边界；区分数值误差、估计误差与决策稳健性；如实写失败区域与负结果；至少一张有读数的图。
- 评价：Strengths 有指标/基线证据（**不要求条数多于 Limitations**）；Limitations 写忽略机理→后果/范围→缓解（禁 `due to time constraints`）；Further Discussion 给具体数据或数学扩展。
- 交付文书（memo/letter/article/brief/flyer/guidance）：仅题面要求时启用，放在 Evaluation 后、References 前；独立页、连续页码，首尾 `\DocumentStart{id}` / `\DocumentEnd{id}` 生成 `fma-doc-<id>` 锚点；零公式，面向指定读者，写行动者/阈值/时间线/成本/KPI/回滚，数字一致，匿名 `Team #…`。未要求时零残留。

## 参考文献、附录、AI 报告与规则层级

- 统一一种英文样式（IEEE / APA / Chicago），禁中文 GB/T `[J]/[M]` 标识；8–12 篇为建议，`\cite` 与 `\bibitem` 双向闭环。
- **References ≤1 页是项目策略（project policy），不是 COMAP 官方规则**，APMCM 不套用；写前在 `page_budget` 规划，写后由 `preflight` 提前暴露，超页删低价值文献而不缩字号/行距。
- 附录可选但计入 25 页（须正文引用）；PDF 内允许放 20–40 行关键代码加 caption（不倾倒整库代码或原始数据）。
- AI 报告（美赛 `ai_report.tex`）：6 段骨架（声明与范围 → 工具表 → 阶段总览 → 分阶段记录 → 2–3 个去标识真实交互 → 人工核验），强度分 Light/Moderate/Extensive 三档，25 页后不计页；与 `AI_TOOL_USAGE.json` 一致，不列 NumPy/MATLAB 为 AI 工具，不编造交互。
- 规则分层：`MCM-O`（官方规则，FAIL）、`MCM-S`（outline 结构契约，FAIL）、`MCM-P`（项目策略，前置 FAIL/WARN）、`MCM-C`（工艺风格，ADVISORY）。

## 语言、Title 与年度页眉口径

- 动词强度 `suggest < indicate < show < prove`；区分 percent 与 percentage points、estimated 与 observed、相关与因果；被动语态和 `Firstly` 可接受。
- 去 AI 味不用词黑名单：`delve/robust/only/limited` 在真 O 中都常见；重点查无数字空泛评价（`strong robustness`）、对比强调过密、短断言堆砌、段末套话与行内加粗过密。硬 FAIL 留给中式翻译腔（`based on this basis`、`can be able to` 等）、道歉词（`unfortunately`/`due to time constraints`）与内部过程词（workbook/ledger/返修等）。
- Paper Title 目标 6–14 词：`对象/冲突 + 方法/洞察`，禁 `<Paper Title>`、`A Comprehensive Study of` 和 ≥3 个模型缩写堆叠，须等于 `outline.chosen_title`。
- 年度口径：2027 官方模板 Summary 页空页眉且 TOC 注释可选；本项目默认保留 Contents（project policy），`summary_header_mode: "empty"`（Summary 页无页码页眉），正文页眉显示 `Team #` 与连续 `Page X of Y`（Y 为不计 AI 报告的 `CountedLastPage`）。不要写成“TOC 官方必加”。全文及 PDF metadata（author 留空）严禁姓名、学校、导师或邮箱。
