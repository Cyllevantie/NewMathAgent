# 英文模板评分标（APMCM / MCM）

> 适用：`paper/structure.json.language == "en"`。CUMCM 的 15/16 维与国赛 25 条红线不适用。
> 本文件只给内部评审口径，不预测奖项、排名或获奖概率；权重未经官方分值核验或获奖样本校准。
> 规则优先级：用户当次要求 > 仓库 `config/` + `docs/` + 模板 > 本文件。

## 0. 先锁定规则源

读稿前先读：

- `paper/structure.json`：`template` / `publication` / `submission` / `figure_width_mm`
- 对应 `config/publication.apmcm-2026.json` 或 `config/publication.mcm-icm-2026.json`
- `skills/9Paper-writing/references/english-writing.md`
- `reports/PAPER_CONTENT_PLAN.json`（`status` 必须是 `final`）
- `reports/FIGURE_CONTEXT.json`（`language=en`）与 `reports/FIGURE_LABELS.json:labels_en`
- MCM：`reports/AI_TOOL_USAGE.json` + `paper/blocks/ai_report.tex`

不要用以下 CUMCM 口径判英文稿：

| 不适用 | 英文稿按 |
|---|---|
| 摘要版心填充率 0.90/0.80 | Summary 必须 1 页，但不套中文填充率 |
| 摘要+正文 ≤30 页 | MCM 按 `publication` 的 25 页全包；APMCM 正文+参考文献 ≤25 |
| 不要目录 | MCM 目录鼓励且计页；APMCM 目录第 2 页 |
| 假设 3–5 条 | 英文稿只要求假设有依据、能用于建模，不设中文条数 |
| 关键词 4–6 个 | 按模板/赛事，不套中文个数 |
| 中文 AI 红线 25 条 | MCM 按 AI 使用声明、References、`Report on Use of AI` |
| 源码不排进附录 | APMCM 附录可放源码；MCM 不交代码文件 |

## 1. 内部评分轴与必查 ID

内部参考权重仍是 **假设与题意 15 / 建模创造性 25 / 结果与验证 25 / 表述与合规 35**；
这是本项目的排序工具，不是官方评分表。⑫ 只对**表述与合规**轴打分，前两轴读上游结论，
不重新打分。

⑫ 是**成稿风味门禁**，不是第二个内容审计。模型适配/创造性/结果与验证由
③/⑤/⑥/⑩/⑪ 判；⑫ 只读它们的最终裁决，不重做。

| 轴 | ⑫ 怎么处理 | 必查 ID |
|---|---|---|
| 假设与题意 15 | 只判**论文呈现**（题意重述、假设、符号、单位、适用条件有没有写清写一致）；模型是否适配读 ③ | `rubric_paper_adaptation` |
| 建模创造性 25 | 只读 ③/⑤/⑥ 的创新台账结论，不重新打分 | — |
| 结果与验证 25 | 只读 ⑤/⑥/⑩/⑪ 的结果与验证结论，不重新审计 | — |
| 表述与合规 35 | Summary、英文表达、图表、引用、匿名、页数、AI 报告、交付形状 | `rubric_trace` / `rubric_redline` |

## 2. 逐维检查点

### A. Summary Sheet（计入表述与合规）

- 第 1 页且不超过 1 页；MCM 的 Summary 是独立首页；APMCM 的 Summary 后接 Contents。
- 必须写清：问题、建模路线、每问关键方法与数值结果、结论；数字必须与正文一致。
- 不写未验证的绝对化结论；不把正文内部不足清单搬进 Summary。
- 不允许占位符、中文、空泛套话；MCM 页眉按模板写队号与页数。
- 判据：Summary 缺失、超过 1 页、仍是占位符或与正文主结果矛盾 → `fatal`。

### B. 题意、假设与符号（`rubric_paper_adaptation`）

**B1 模型适配（上游 ③ 已判，只读）**

- 模型是否回答题目本身、假设是否实质合理、有无硬套网红模型，读
  `MODELING_REVIEW_REPORT.md` / `.verdict.json`；⑫ 不重新判断，也不回退 ②。

**B2 论文呈现（`rubric_paper_adaptation`，writing lens）**

- 题意重述用自己的话写清输入、输出和每问要求；不整段抄题面。
- 每条假设说明“假设什么 + 为什么可接受”；假设要服务于模型，不写凑数废话。
- 符号表覆盖正文实际使用的符号；符号、单位、上下标一致；首次出现处有定义。
- 变量/参数/单位/边界条件与 `ANALYSIS_MODELING_REPORT.md`、`PROBLEM_CONTRACT.json` 一致。
- 上述只是写法/缺项/不一致 → `rubric_paper_adaptation`；纯表格排版 → `presentation`。
  整节缺失或导致题意不可理解 → `fatal`。

### C. 模型与实现（上游 ③/⑤ 已判，只读）

- 模型是否针对本题、关键处理/贡献是否有证据、实现是否忠于模型，读
  `MODELING_REVIEW_REPORT.md`、`RESULT_AUDIT_REPORT.md`、`IMPLEMENTATION_AUDIT.json`；
  ⑫ 不重做实现审计，也不回退 ②/④。
- 论文在**表达层**把关键处理写成模型特点、把已认证结论写成已成立，是本关的
  `rubric_paper_adaptation` / `rubric_trace` 范围；模型/结果本身不在这里改。

### D. 结果与验证（上游 ⑤/⑥/⑩/⑪ 已判，只读）

- 每问答案、数值一致、误差/收敛/灵敏度/稳健性、失败与局限，读
  `RESULT_AUDIT_REPORT.md`、`ROBUSTNESS_REPORT.md`、`MATH_PROOF_REPORT.md`、
  `CROSS_QUESTION_REVIEW.md`；⑫ 不重新审计。
- 论文把相关性写成因果、把代理指标写成物理量、用单次试算冒充验证——若属于**措辞**
  层面，走 `rubric_trace` / `rubric_paper_adaptation`；若会改事实，记 `prior_gate_miss`
  advisory 交人，不写成 ⑫ 的 issue。
- 关键数字能从 `RESULTS_REPORT.md`、结果 JSON、图数据或表格回溯。
- 全文是否有检验、结论是否有证据，读 ⑤/⑥ 的最终裁决；发现论文声称与上游不一致只记
  `prior_gate_miss` advisory，不写 ⑫ 的 fatal/must。

### E. 英文表达与组织（`rubric_trace`）

- 论文面全英文；中文只允许留在内部 reports、注释和代码标识符中。
- 学术英语清楚、时态一致、段落有主题句；避免模板化 AI 套话、重复段落、空洞过渡。
- 英文可用 `we/our`；不要套 CUMCM 的中文第一人称禁令，也不要写成口语。
- 美赛修辞与结构参考 `skills/9Paper-writing/references/contest-writing-profiles.md`（Task-Mapped Summary、渐进式建模、假设三元组与后文闭环、建设性优缺点配对 `Transferability`）。
- 不写内部工作流词、脚本名、路径、报告名、审计/门禁话术。
- 章节顺序按模板；MCM 目录与实际标题一致；交叉引用能落到正确节/图/表。
- 明显的机器翻译腔、整段重复、术语前后不一致 → `must`；影响理解或合规 → `fatal`。

### F. 图与表（`rubric_trace` / `rubric_redline`）

- 每张图/表在正文有引用和解释；图注、表题是英文短名词短语，不写读数小作文。
- 图内文字、轴、图例、刻度、表头、每个单元格、表注全部英文；不出现 CJK。
- 图宽不超过模板 `figure_width_mm`；矢量优先；灰度/色盲可读。
- 表格不空列、不把单位塞进含义列、不与正文数字矛盾；图/表不与正文重复同一信息。
- 图内中文、图表引用缺失、表单元格中文 → `must`；整篇图表不可读/格式混乱 → `presentation`
  延后 ⑭。图与数据矛盾属 ⑤/⑧/⑨，记 `prior_gate_miss`，不判 ⑫ fatal。

### G. 参考文献与 AI 声明（`rubric_redline`）

- 正文引用与 References 逐条对应、格式合规；真实性由 ⑨ 收尾自检（Crossref 抽查），
  ⑫ 发现矛盾只记 `prior_gate_miss`，不重判文献真伪。
- MCM 参考文献格式可自由；APMCM 按书/期刊/网络三类格式，条目主体英文。
- 使用 AI 时正文有 inline citation，References 列出每个工具；MCM 另写
  `Report on Use of AI`，包含工具名、用途、query/output（或 translation 说明）、人工核验。
- MCM AI 报告必须在 References/附录之后、25 页之外；APMCM 生成独立英文
  `<problem><team>ai.pdf`，CUMCM 生成中文 `AI工具使用详情.pdf`。
- AI 工具未披露、MCM AI 报告缺失或位置错误、匿名泄漏 → `fatal`；引用真实性由 ⑨ 的
  Crossref 抽查，发现虚构只记 `prior_gate_miss`，不判 ⑫ fatal。

### H. 合规与交付（`rubric_redline`）

按 `paper/structure.json.publication` / `submission` 判，不硬编码：

- MCM：Summary 第 1 页；TOC 计入 25 页；正文/References/附录/代码合计 ≤25；
  AI 报告在 25 页后不计；一个 PDF、队号命名、<25MB、不交 code/results。
- APMCM：Summary 第 1 页、Contents 第 2 页；正文+References ≤25，附录不限；
  电子提交件根分组：论文 PDF（正文、独立附录、AI 说明）、`支撑材料/`、
  `原始数据/` 与 `其余文件/`；AI 说明为独立英文 `<problem><team>ai.pdf`；
  Control Sheet 与支撑包由用户自行找表、签字、选择文件打包并上传。
- 匿名：论文正文/图表/附录不得出现姓名、学校、导师、邮箱、机构名；MCM 只能出现队号。
- 页眉：MCM 按模板 `Team # ..., Page X of 25`；AI 报告页不撑大正文页码。
- 纸面/字号：MCM 用 A4 或 US Letter、可读字号 ≥12pt；APMCM 用 A4、11–12pt。
- 语言：`paper/**` 不得出现 CJK；`PAPER_CONTENT_PLAN.status=final`；
  `FIGURE_CONTEXT.language=en`、`FIGURE_LABELS.json.labels_en` 已就绪。
- 超页、非英文、匿名泄漏、MCM AI 报告缺失/位置错误 → `fatal`；
  APMCM 提交件根缺少论文或默认附加文件 → `must`（交付层可补）；
  Control Sheet 与 `fj.zip` 由用户自行办理，不因流水线未生成判缺失。

## 3. 判词分级与去向

| tier | 英文稿判据 | 去向 |
|---|---|---|
| `fatal` | Summary 严重不合格；论文侧题意/假设/符号整节缺失；超页/非英文/匿名泄漏/AI 报告硬违规 | 不可降级；论文侧 claim 交 ⑬，版式项转人工 |
| `must` | 影响表达或合规的实质问题 | 按 category 路由；claim→⑬，presentation→⑭ |
| `optional` | 加分型改进（补充对照、润色、额外图） | 不返修；必须写成本估计 |

**英文 sidecar 契约**（v2 的每条 issue 都写 `category` 与 `check_ids`）：

- 论文侧措辞 / Summary / 结论表述 / 英文法规合规（超页、非英文、匿名、AI 报告位置）
  → `category=claim`，交给 ⑬；合规项用 `check_ids=["rubric_redline"]`，fatal 也保持 claim。
- 模型适配、结果可信度、实现错误**不写成 ⑫ 的 issue**：记 `prior_gate_miss` advisory，
  交人决定是否重开 ③/④/⑤/⑥/⑩/⑪。
- 图本身画错 → 记 advisory，交 ⑦/⑧；纯版式/浮体 → `presentation`（⑭ 处理）。
- 论文里的题意重述/假设写法/符号表/单位说明若只是呈现问题，用
  `rubric_paper_adaptation` + `claim` 交给 ⑬；纯表格/版式用 `presentation` 交 ⑭。
- `rubric_paper_adaptation` 的 `fatal` 仍用 `claim`，不要填 `presentation` 延后。
- 不写 `precedence_override`：CUMCM 的 30 页/摘要填充/目录/假设条数规则不适用于英文稿，
  它们不是被覆盖，而是不进入本评分标。

## 4. 子 agent 分工（仅首轮）

| 子 agent | 读什么 | 产出 |
|---|---|---|
| `rubric-en-writing` | A/B2/E/F/G；论文、图注、表、References、AI 报告 | Summary/题意假设符号呈现/英文/图表/引用判词；IDs: `rubric_paper_adaptation` / `rubric_trace` |
| `rubric-en-compliance` | H + `publication` / `submission` / `paper/structure.json` | 页数/匿名/AI/交付判词；ID: `rubric_redline` |

两个子 agent 只写各自 lens，不改稿、不重算数值。主 agent 汇总、去重、分级；
每条 `fatal`/`must` 先证伪再报，证据用 `content_quality._evidence()` 的原文格式。
复评轮按 `12Rubric-final/SKILL.md` 的单 agent 增量规则，不重开面板。

## 5. 报告口径

`reports/RUBRIC_REVIEW.md` 开头写：

```text
使用评分标：references/rubric_en.md（APMCM / MCM）
```

报告只写**风味审查**与**上游结论摘要**：模型/创造性/结果与验证轴引 ③/⑤/⑥/⑩/⑪ 的
最终裁决，不重新打分；表述与合规轴按本关三 ID 判。列表达层优势、核心短板与修改优先级，
不把问题数量换算成奖项/排名/获奖概率，也不写“内部参考、未经官方分值核验或获奖样本校准”
之外的评分承诺。
报告不写 `precedence_override`：CUMCM 的 30 页、摘要填充率、目录、假设条数等口径
不进入英文评分标，不是被本文件覆盖。
