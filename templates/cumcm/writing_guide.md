# CUMCM 写作与排版速查指南

本文件是一页速查表，详细细则见 `skills/_references/writing_craft.md`（含内联子规范）与 **`work/paper/paper-plan.json`**；与官方规则冲突时以官方为准。

## 1. 2026 官方硬规则（机械门禁拦截）

- 中文撰写、代码注释中文；A4 版式由 `_base/preamble.tex` 统一设定（禁改 `geometry`/字号/行距）。
- 第 1 页为摘要专用页（题目+摘要+关键词 ≤1 页），无目录/承诺书/编号页；第 2 页起正文（含独立起页 AI 声明与参考文献）≤30 页，建议自然写到 **26–29 页**（靠高价值主图留正文与深化分析，禁灌水凑页）；附录不限。
- 匿名与体积：论文、文件名、PDF 元数据与支撑材料不得含姓名/学校/赛区；PDF/Word 与支撑材料 ZIP/RAR 均 ≤20 MB。
- AI 声明与详情 PDF：`blocks/ai_statement.tex` 以 `\clearpage` 与参考文献合占独立新页且在参考文献**前**，标题固定“AI工具使用声明”，用官方句式，`ai_statement` 不可禁用；用过 AI 须按 `ai_tools_pdf.md` 写 `reports/AI_TOOL_USAGE.json` 并运行 `python -m lib.validators.make_ai_tools_pdf` 生成六节三线表版《AI工具使用详情.pdf》（禁手写简陋一页 `.tex`），并在参考文献列真实 AI 工具 `\bibitem`。
- 附录与清单：附录仅排核心建模/算法/求解源程序并标注对应章节（禁排 `validate_results`/`audit_constraints`/`knife_edge`/`compute_receipts`/`register_metrics`/`freeze_results` 等内部校验/门禁脚本）；`materials_list` 与压缩包一致；`ai_statement`、`appendix`、`materials_list` 均 `disablable: false`。

## 2. 顶层骨架与核心契约

| 章节 | 结构契约 | 硬性 / 建议 |
|---|---|---|
| 摘要 | 默认 n+2（允许 n+1），逐问标明问题号+方法名+1–2 个带单位结果+结论；末段检验+成立条件+价值 | 硬：≤1 页、无公式/图表/文献/交叉引用；建议 650–950 字、关键词 4–6 |
| 一、问题重述 | 背景 → 已知条件（编号）→ 逐问交付物；保留原题数字/单位/约束，自己语言改写、不写方法 | 400–700 字建议；不整句照抄原题 |
| 二、问题分析 | 逐问“问题N的分析”：交付物→难点→路线理由→前后问接口；末节可选“模型特点与关键处理” | 每问 **≤4–5 行（约 140–200 字，全节 ≤1.5 页；>240 提醒，>320 FAIL）**；禁“具体分析”、不搬公式与结果数 |
| 三、模型假设 | 载荷假设：简洁限制与简要依据；正文引用；`enumerate` + 加粗“假设一：”标签 | **3–6 条、每条 2–3 行（约 60–110 字，全节 ≤1 页；>140 提醒，>200 FAIL）** |
| 四、符号说明 | `longtable` 三列（符号/含义/单位），单位独立成列，无量纲写“—”；按集合→变量→参数分组 | 一页左右，表前至多一句口径说明 |
| 五、模型的建立与求解 | **按 `paper/paper-plan.json` 写**：可选 5.1 共用建模基础 → 每问 `\subsection{问题N：方法/对象模型名}` + 2–5 个 `\subsubsection` | **硬**：含 `formulation` 与 `results`，顺序 `preprocessing→formulation→solution→results→validation`；禁泛词与旧五格子；每问 results 回答 `deliverables`；高价值核心图与机理图优先放正文，仅逼近/超 30 页才下放附录 |
| 六、模型检验与稳健性分析 | **验证矩阵**（`plan.global_validation`）：检验设计→分问题结果→综合稳健性与适用边界 | **上限 ≤2 页**；全篇 ≥2 种题型适配量化检验；禁重复第五章结果表、禁同一数据既画大图又列全表；预测题缺误差或无量化证据 FAIL |
| 七、模型的评价与推广 | 模型的优点 / 模型的缺点（不足）/ 模型的改进与推广 | 优点 2–4 条带证据、不足 1–3 条“忽略→偏差→改法”、推广 1–3 条具体场景 |
| AI 声明 / 参考文献 / 附录 / 清单 | `\clearpage` 独立起页：AI 声明 + 参考文献（GB/T 7714，5–15 篇）→ 附录 → 清单 | 顺序不可换、合规角色不可禁；文献与正文 `\cite` 闭环；AI 详情 PDF 由 `make_ai_tools_pdf` 生成 |

## 3. `paper-plan.json` 快速契约

- 每问字段：`no`、`title`（`问题N：<方法/模型名>`）、`type`（`optimization|prediction|evaluation|mechanism|simulation|data|hybrid`）、`deliverables`（非空）、`sections`（2–5 个 `{node, title}` 内容化标题）、`validation_owner`（`chapter6`/`problem`）。
- 题型节点：优化/机理/仿真/数据需 `solution`（数据还需 `preprocessing`）；预测需 `preprocessing`；评价至少 `formulation + results`；改结构先改 plan 再重跑 `assemble` 与改 `.tex`。

## 4. 语言与图表底线（机械 FAIL）

- 禁公式末尾标点；禁未转义 `%` 截断正文与 `\/` 误转义斜杠（`WRITE-22` FAIL）；禁“如图/见表 X 所示”纯指路句；表题写短名词短语（≤50 字），禁“（表N 格式）/按模板/result*.xlsx/如下”。
- 禁无指标评价词与套话（效果良好/众所周知/显而易见等）、禁“时间有限/受条件限制”、禁内部过程词（工作簿/模板列/台账/返修/门禁/管线等）、不用直角引号「」『』；公式先引出再“其中”解释；图表先 `\ref` 引出再解读。
- 宏包按提示词指南；未选包命令禁用；`\corebox`/`\notedtable`（6 参）/`\scorebar` 按包可用；`\threelinetable` 4 参；向量按已选包统一（选 bm 用 `\bm`，仅选 unicode-math 用 `\symbf`，默认 `\boldsymbol`），无 natbib 用 `\cite`。
