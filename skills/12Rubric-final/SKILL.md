---
name: 12Rubric-final
description: "成稿风味门禁（原评分标终审）。只读 ③/⑤/⑥/⑩/⑪ 的最终裁决并信任，不重做模型/结果/证据/结构审计；只判 AI 痕迹、论文呈现与论文侧合规红线。论文侧判词交 13Repair-by-rubric-verdict 定点改写，版式项延后给 14；任何需要回生产阶段的问题只记「前序门禁漏检」并交人，不回退。"
allowed-tools: PowerShell, Read, Write, Grep, Glob, Agent
---

# 成稿风味门禁

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）、六·6.1（先落骨架再深挖）、六·6.2（裁决侧车自检）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。
> 豁免：二（缩比预估）、三（分段落盘）、四（方法标记）—— 本阶段不跑长计算，只读稿与报告。

本阶段位于 11Cross-question-check 之后、13Repair-by-rubric-verdict 之前：
… → 9Paper-writing → 10Math-proof-gate → 11Cross-question-check → **12Rubric-final**
→ 13Repair-by-rubric-verdict → 14Layout-and-format → 15Verification。

**它不是第二个内容审计。** 模型是否适配题意、结果是否可信、创新是否成立、证据是否充分、
证明是否闭合、跨问是否一致，分别由 ③/⑤/⑥/⑩/⑪ 负责；这些门禁 PASS 后才轮到 ⑫。
⑫ 读它们的最终裁决并**信任**，只做三件风味/呈现/合规的事：
AI 痕迹、论文呈现、论文侧合规红线。

## 阶段边界

| 做 | 不做 |
|---|---|
| 读 ③/⑤/⑥/⑩/⑪ 的最终报告与 `.verdict.json`，把 PASS 当作已认证 | 不重跑结果契约、创新台账、问题契约、结构/骨架、出版/交付预检 |
| 判 AI 痕迹（`rubric_trace`）：只改表达，不改内容 | 不重新判断模型/结果/证据/证明/跨问一致性 |
| 判论文呈现（`rubric_paper_adaptation`）：题目、摘要、假设、符号、结论表述 | 不独立取证模型是否适配、结果是否最优、检验是否做过 |
| 判论文侧合规红线（`rubric_redline`）：AI 说明、匿名、模板/页数、引用格式 | 不用 `validation`/`constraint_model` 等生产类别拦链或回退 |
| 论文侧 `claim` → ⑬ 定点改写；`presentation` → ⑭ 延后处理 | 不把 ⑬ 当内容返修工；不写 HANDBACK 交回生产阶段 |
| 发现上游明显漏检时，记 `prior_gate_miss` advisory 并交人 | 不因为“我觉得模型错了”就回退 ②/④/⑤/⑥/⑩/⑪ |

**上游结论读取（先做，不再审）**：

| 上游门禁 | 它已经判过什么 | ⑫ 怎么用 |
|---|---|---|
| ③ 建模评审门禁 | 题意、假设、约束、设计证明、创新候选 | 只读 `MODELING_REVIEW_REPORT.md` / `.verdict.json` |
| ⑤ 结果可信度审计 | 实现保真、可行性、最优性、比较、结果证明、结果契约 | 只读 `RESULT_AUDIT_REPORT.md` / `.verdict.json` |
| ⑥ 稳健性 | 扰动/重抽样/口径对照、创新是否 survives | 只读 `ROBUSTNESS_REPORT.md`（该阶段无门禁侧车） |
| ⑩ 数学论证门禁 | 论文公式/命题/证明是否闭合 | 只读 `MATH_PROOF_REPORT.md` / `.verdict.json` |
| ⑪ 跨问一致性 | 符号、口径、结论、数值量级是否自洽 | 只读 `CROSS_QUESTION_REVIEW.md` / `.verdict.json` |

⑨ 已自检结构、骨架、摘要填充、结果引用、创新点小节与交付清单；⑭ 将在本关之后自检
版式与图件副本（此刻报告还不存在）。它们的问题不由 ⑫ 重判；版式项照判 `presentation`
并延后给 ⑭。

## 三条必查项与路由

| 检查项 | 判什么 | 允许的 category | 去向 |
|---|---|---|---|
| `rubric_trace` | AI 生成痕迹：模板化文风、空泛套话、机械排比、过度连接词、无个性化论证 | `claim` / `presentation` | claim→⑬；presentation→⑭ 延后 |
| `rubric_paper_adaptation` | 论文呈现：题目/摘要/假设/符号/结论表述是否写清、写一致、贴着本题；图表标题是否点明对象/对比（不是泛泛的「结果」） | `claim` / `presentation` | claim→⑬；presentation→⑭ 延后 |
| `rubric_redline` | 论文侧合规：AI 使用说明、匿名、模板/页数、引用格式 | `claim` / `presentation` | 普通 claim→⑬；presentation→⑭。中文稿 fatal 由 `validation` 反推、转人工；英文模板例外，合规 claim 交 ⑬ |

**只允许这三项。** 审查者若把模型/结果/实现/证明问题塞进 ⑫，`content_quality.enforce`
不会把它路由到生产阶段：它会判 `prior_gate_miss_requires_human`，停下交人。这是有意的 ——
⑫ 无权回退，⑬ 也无权改事实；真要回退，说明该由前面的门禁自己重开。

- `fatal`：一票否决，必须带 `basis`；论文侧适配 `claim` 交 ⑬；`rubric_redline` 的中文
  fatal 由 `validation` 反推、转人工（英文模板例外，合规 claim 交 ⑬）；版式 `presentation` 转人工。
- `must`：必须带 `basis`；按上表路由。
- `optional`：只进报告与 advisory，必须写成本估计，不拦链。

## 判词纪律：AI 痕迹只改表达，判词必须三对照

### AI 痕迹（`rubric_trace`）只判表达，不判内容

`rubric_trace` 的判词只能改措辞、句式、段落组织、过渡与口语化表达；
**不得改**：题目里的取舍（例如「A 不行所以 B」不能改成「写 A 不写 B」）、因果方向、
A/B 选项、数值、公式、模型逻辑、结论、声称强度（不得为了「像人」把确定性结论改成
「可能/似乎」）。`references/rubric_trace.md` 附录 C 的
「只改表达方式，不改内容；数据、公式、结论、逻辑都不能改」是硬边界。

如果审查者确实认为题目的取舍/逻辑写错了：**不要写成 ⑫ 的判词**。记一条
`prior_gate_miss` advisory，写清依据（题面/模型/结果），交人决定是否重开 ③/⑤/⑥/⑩/⑪。
不能写成 `claim` 让 ⑬ 去改 —— 那会把「内容错误」洗成「措辞问题」；也不能在 ⑫ 回退生产阶段。

### 三对照（每条 `fatal` / `must` 必做）

在「先证伪」之后，再对每条 `fatal`/`must` 做三对照：

1. **论文原句**：issue 的 `evidence` 必须逐字引到当前论文；
2. **题面/模型/结果依据**：引用 `request/problem.md`、`ANALYSIS_MODELING_REPORT.md`、
   `PROBLEM_CONTRACT.json` 或 `RESULTS_REPORT.md` 的原文，说明题目要求的是什么；
3. **改动性质**：这条建议是「只换说法」还是「换事实」？
   - 只换说法 → `claim` / `presentation`；
   - 换事实（改取舍、因果、数值、模型、结论）→ 不是 ⑫ 的判词，记 `prior_gate_miss`
     advisory，交人；**不得写进 `fix` 让 ⑬ 照改**。

**会换事实的内容判词没有第 2 条依据的 `fatal`/`must` 不许报**；可降类最多降为 `optional`
并写成本估计。纯措辞 / AI 痕迹 / 文献格式类可用评分标、norms 或论文自身作第 2 条依据
（记 `not_applicable`），不要因为题面/模型里没有对应原文就把合法判词降掉。
第 1、2 条依据都要写进 issue 的 **`basis`**（锚点列表：
`[{"file": "request/problem.md", "quote": "原文"}]`，机器会逐条核 quote 是否存在）
与 `evidence`（论文原句），不要只写在报告散文里 —— ⑬ 是按交接的判词/侧车处置的。
**⑫ 的 `fatal`/`must` 不带 `basis` 会被 `content_quality.enforce` 判 `verdict_malformed`**；
只有最终 `tier=optional` 可以省。判词 `fix` 写「要求」，不要写整句成品；更不要写与题面依据
相反的要求。

## 执行方式（两路，不堆上下文）

开工第一步：先落骨架（§六·6.1）—— 写 `RUBRIC_REVIEW.md` 与 `.verdict.json`
（`status=UNVERIFIED`、`issues: []`），再开始判。

**仅首轮**用 Agent 工具 spawn **2 个独立子 agent**；复评轮由主 agent 逐条复核，不重开面板：

| 子 agent | 读哪几份 | 判什么 |
|---|---|---|
| `rubric-wording` | `rubric_trace.md` + `rubric_official.md` 的写作维度 + 全文 + 题面/模型/结果依据 | `rubric_trace`（AI 痕迹）+ `rubric_paper_adaptation`（论文呈现） |
| `rubric-redline` | `rubric_redline.md`（25 条）+ 论文 | `rubric_redline`（论文侧合规） |

英文模板改用 `rubric_en.md` 的两路：`rubric-en-writing`（Summary/英文/图表/引用/论文侧
题意假设符号 → `rubric_trace` + `rubric_paper_adaptation`）与 `rubric-en-compliance`
（页数/匿名/AI 交付 → `rubric_redline`）。

中文两路都必须先读 `references/precedence.md`，再读依据文件：
`request/problem.md`、`ANALYSIS_MODELING_REPORT.md`、`PROBLEM_CONTRACT.json`、
`RESULTS_REPORT.md`。英文两路读 `references/rubric_en.md` 与本节，不套 precedence 的 R1–R17。
`precedence.md` 的「判词三对照 / AI 痕迹只改表达」对所有 lens 生效。

每个子 agent 只输出它那一维的「结论 + 证据（文件:行/页）+ 判词」，禁止越界评其它维度。
子 agent 极容易吃光整段时间；主 agent 只做汇总、分级与写报告。

### 复评轮（第 2+ 轮）：不重开风味面板

驱动把 ⑬ 的返修改完交回 ⑫ 时，会注入上一轮判词 id 与摘要。这一轮**不是首评**：

- 只逐条复核 `fix_required` 里的判词是否关闭，并对照 `reports/_REVISION_DIFF.md`
  看有没有**由本轮改动直接引入**的新矛盾；没有 diff 就对照上一轮判词的证据锚点。
- 上一轮未点名的维度沿用上一轮结论；首轮没扫完的面不在复评轮补扫
  （记 `advisories`，下一轮首轮全量）。
- 同一问题必须沿用原 ID。清单内 hard 未关闭照旧拦链；清单外新 soft/claim 只进
  `advisories`，不拦链。
- `reports/FIX_REPORT.json` 里 `disposition=not_reproduced` 的判词：先复核 ⑬ 的反证；
  反证成立就**撤销原判词**（不写进新一轮 `issues`），不能因为「论文没改」就原样再报。
  这正是防「判词本身错了，下一轮又拿同一句错判词去逼 ⑬ 改」的回路。

> 依据：`skills/_references/stage_discipline.md` 十一「首轮全量、复评增量」；
> 驱动侧 `_rubric_recheck_hint` 只在这类复评轮注入，首轮不会出现。

**不要自己造重算脚本去验证子 agent 的结论**——那是子 agent 的活，而且它会串行烧掉你在
关键路径上的时间。抽查只验子 agent 给出的具体数字，用几分钟内跑得完的短脚本。

## 先证伪再报（硬性动作，不是建议）

**每一条 `fatal` / `must` 判词在判 failed 之前，必须先走一遍反驳**。至少回答：

1. 论文里是不是已经有了？（换了个名字？写在附录里？在表格里？在图注里？）
2. 是不是在 `ROBUSTNESS_REPORT.md` / `ANALYSIS_MODELING_REPORT.md` 里做了但没写进正文？
3. 是不是评分标的过时口径（对照 `references/precedence.md` 的冲突清单）？

反驳不掉的才算数。**反驳不掉的必须附证据锚点**：`content_quality._evidence()` 的格式
（引用项目内文本文件的原文），不能只写「第 5 节」这种位置描述；也不能引用
`RUBRIC_REVIEW.md` / `.verdict.json` 自身（判词自证，机器会判 `verdict_malformed`）。

> 反例（真实教训的类型）：判「全文无灵敏度分析」，而附录 B 有一整节 —— 这类误报会让
> `13Repair-by-rubric-verdict` 去改本来正确的地方。**宁可不报，也不要报一条证伪不掉的**。

## 分级与去向

| tier | 判据 | 去向 |
|---|---|---|
| `fatal` | 致命问题一票否决：摘要严重不合格 / 论文侧题意、假设、符号整节缺失 / 合规红线 | 不可降级；论文侧适配 claim 交 ⑬；中文合规红线转人工（英文模板例外 claim→⑬）；版式项转人工 |
| `must` | 严重 + 一般 | 按 category → ⑬ 或延后 ⑭ |
| `optional` | 轻微/可选（「加个对比会更好」这类） | 不进返修；报告里列明，**必须附成本估计** |

**`optional` 项必须写清「要动哪个阶段、大概多久」** —— 判据是「值不值得为它多跑一轮」，
不是「它对不对」。这段话要落进裁决 JSON 的 `cost` 字段（字符串），驱动会把它显示在黄灯
面板的「轻微建议」一块里。

**模型/数据/实现类判词不许出现在 ⑫**：它们不是风味问题。若确实发现，记
`prior_gate_miss` advisory，交人决定重开哪一关；不要标 `optional`、不要塞 `issues`。
侧车 `advisories` 里的形状：

```json
{"id": "PGM-1", "severity": "hard", "category": "validation",
 "prior_gate_miss": true,
 "why_not_blocking": "由 ⑤ 负责；⑫ 不回退生产阶段，交人决定是否重开",
 "evidence": "论文 §4 与 RESULT_AUDIT_REPORT 的结论不一致",
 "fix": "人工决定是否重开 ⑤", "recheck": "读 ⑤ 的最终裁决"}
```

## 报告与侧车

1. `reports/RUBRIC_REVIEW.md`：

```markdown
# 成稿风味门禁报告

## 使用评分标
（CUMCM：`rubric_trace.md` / `rubric_redline.md` / `rubric_official.md` 的写作维度；
或 `references/rubric_en.md`（APMCM / MCM））

## 整题结论：PASS / NEEDS_FIX
## 上游认证读取
（逐项：③/⑤/⑥/⑩/⑪ 的最终裁决；本关只读、不重审）
## 风味审查
（AI 痕迹 / 论文呈现 / 合规红线；每项 PASS/FAIL + 证据 + 对应判词 id）
## 优势与核心短板
（只写论文呈现与表达层；模型/结果优势引上游结论，不重新打分）
## 致命问题一票否决
（逐条列 fatal；无则写「无」）
## 判词清单
| # | tier | category | 位置(页/节) | 判词 | 证据(原文摘录) | 依据(basis，文件:行+原文) | 证伪尝试与结论 | 成本估计(optional 必填) |
|---|---|---|---|---|---|---|---|---|
## 前序门禁漏检（advisory，不拦链）
（若发现只读上游时对不上的内容问题：写清是哪一关、证据、为何本关不处理）
## 未处理项
（为何不在本阶段处理；属 optional 的写成本）
```

2. `reports/RUBRIC_REVIEW.verdict.json`（v2 侧车）。本阶段必查 ID 由驱动注入：
`rubric_paper_adaptation` / `rubric_trace` / `rubric_redline`。
结构、category 路由与锚点要求见 `docs/CONTENT_QUALITY.md`。
每条 issue 除通用字段外多一个 `tier`（`fatal` / `must` / `optional`），
只对 `claim` / `presentation` 认 `optional`。

报告末尾裁决行与 JSON `status` 必须一致。

## 阶段边界与交回

本阶段只审不改。判词只走两条路：论文侧 `claim` → `13Repair-by-rubric-verdict`；
版式 `presentation` → 驱动投递给 `14Layout-and-format`。**不写
`HANDBACK_REQUEST.md`，不回退任何生产阶段。**
运行中若发现某个上游报告与盘面明显对不上，照实写进报告，记 `prior_gate_miss`
advisory 并交人；不要在本阶段自行修，也不要把它变成 ⑫ 的拦链判词。
