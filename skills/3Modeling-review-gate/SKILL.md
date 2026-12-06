---
name: 3Modeling-review-gate
description: "建模评审与机理校验门禁（建模定稿前）：独立复核 2Modeling-design 的数学正确性、设计数学/证明义务（恒等式/前提/端点覆盖/协议 well-defined）、题意权衡、领域机理、数据严谨性与创新台账（基线/失败模式/可证伪 test/主答案护栏/朴素基线）。输出 PASS/FAIL，FAIL 附修改清单退回建模；只有 PASS 才进代码阶段。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 建模评审与机理校验（门禁）

> **第一原则：主答案优先（仅 `kind=innovation`）。** 评审创新时先看它有没有把主答案带偏；
> 主答案大幅偏离基线、又拿不出独立证据，先判模型没闭合，不要因为“方法更精细”放行。
> `kind=contribution` 的基线是朴素/不完整模型，不套主答案护栏；改查朴素基线是否真错、
> 贡献证据是否成立。详见 ⑤ 创新审计。

> 评审对照清单见 `../_references/math_modeling_norms.md` 末尾「建模决策评审 A / 机理选择评审 B / 数据严谨性预检 C / 建模验证与证据尺度 D」四节；本 SKILL 的数学/题意/机理/数据/创新五查中，A→②、B→③、C→④、D 跨①②③⑤，⑤ 创新审计另读 `INNOVATION_LEDGER.json`。
> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、六·6.1（先落骨架再深挖）、六·6.2（裁决侧车自检）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。


本阶段是阶段 ③（`STAGES` 下标 3），位于建模设计（2Modeling-design）之后、代码实现（4Coding-and-computation）之前。它是这套融合 agent 区别于普通建模助手的关键门禁：在建模方案"写死成代码"之前，先由独立视角把住数学、题意、机理、数据、创新五道关。

**为什么必须有这一关（背景）**：纯自动建模工具常见的失败不是"公式算错"，而是"在错误的目标/约束下算出数学上自洽但违背题意或机理的解"。典型症状：

- 题目要求"分组并给每组的检测时点"，模型却因目标函数权重失衡给出"K=1 不分组、全体一个时点"的退化解（把 12 周后的惩罚设得过陡、把"过早检测失败"惩罚设得过软，优化器便全体缩到 12 周）。
- 医学题要求以"常染色体三体"为判定对象，纯数据驱动模型却把某个衍生/辅助量（如 X 染色体浓度）捧成最强预测因子，把机理主变量（常染色体 Z 值）挤成"不显著"，被领域专家判定为机理倒错。

本门禁的数学/题意/机理/数据/创新五查正是为了拦截这两类错误。它读取 1Literature-orientation 的机理基线与 2Modeling-design 的建模报告/创新台账，做独立判定。

## 适用性守则（防"把示例当硬性要求"——重要）

上面的背景例子（K=1 时点、Z 值/c_X）只用于说明"这类失败长什么样"，不是对每道题的硬性要求。评审与建模都必须按本题决定适用性：

- "保障率/覆盖率约束"只在题面隐含"对某群体/批次的保证"时才应要求（如要求某比例个体达标/满足某指标、或方案须保证不漏某类人）。若本题无此隐含，**不得**以"没加 ≥95% 约束"为由判 FAIL——那会误伤其它题型。
- "以某机理变量为主"的判断必须来自本题的 LITERATURE_DIRECTION 与题面机理，**绝不套用其它题的主变量**（不存在"某类题就该用某变量"的固定答案）。
- 评审第一步：判定每个子问题属于哪种题型（优化 / 预测 / 评价 / 机理 / 图论网络 / 统计判别 / …），先按 `../_references/math_modeling_norms.md` 对应题型的"防错速查"小节逐项核对，再叠加本 SKILL 的通用纪律 A/B/C。
- 这些通用纪律是：优化核对目标与约束的题面依据；边界解或单组解需检查原因与敏感性，合理时保留；判别的主变量要合机理、测量噪声要按领域惯例去偏；数据要分清单位、分层防泄漏、小样本降级。

## 输入

1. `reports/ANALYSIS_MODELING_REPORT.md`（② 产出，含每问主方法、求解算法和代码契约）。核对题意时同读 `request/problem.md`。
2. `reports/LITERATURE_DIRECTION.md`（literature 产出，机理基线 + 推荐方向）。
3. `reports/INNOVATION_LEDGER.json`（② 产出：基线卡 + 全部创新候选 + 采用/淘汰理由）。
   缺这份台账 = ② 没做创新面板，不是“本题没有创新”；先退回补台账，不要凭报告里
   一句“创新点一/二/三”放行。

## 必须产出

在当前工作目录的 `reports/` 下创建/更新 `MODELING_REVIEW_REPORT.md`：

- 逐子问题的评审结论（每问给 PASS / FAIL / PASS_WITH_REVISION）
- 每条结论附证据与具体修改清单（明确到"目标函数第几项应改成什么""应加哪条约束""哪个特征不该作主变量、应改用什么"）
- **创新审计表**：`ID / kind / 基线 / 失败模式 / 可证伪命题 / 预测增量 / 主答案护栏（innovation）/ 贡献证据（contribution）/ test / 状态 / 判定`；
  逐条说明“这个候选是核心创新、supporting、模型贡献，还是应该淘汰”，并给证据。
- **语义闭合表**：至少列出每个负控制/反演/消融、回退或优先级、模型选择/组合、配对评价的
  `规则 / 触发或分支 / 回退或选择 / 对照或控制 / 能失败的探针 / 评价支撑 / 结论`；
  没有对照或评价支撑的行不能记 PASS。通用判据见 `references/semantic-closure.md`。
- 末尾给整题总体结论：APPROVED（放行进代码）/ REVISE（退回建模手）
- 收尾必写（防 no_report 白跑）：全部结论确定后，**最后一动必须是 Write/更新 `reports/MODELING_REVIEW_REPORT.md`**，写完即结束；不要"想好结论就停"。若这是 no_report 重试轮（上一轮已做主体分析只是没落报告），**直接续着汇总写报告，不要重做审查**。落盘后可自查 `test -s reports/MODELING_REVIEW_REPORT.md`。


## 参考索引（按需阅读）

| 主题 | 参考文档 |
|---|---|
| 设计数学与证明义务、Web 裁决侧车与 issues/advisories 通道纪律 | [references/proof-and-verdict-channels.md](references/proof-and-verdict-channels.md) |
| 评审检查 ①–④（数学正确性 / 题意权衡 / 领域机理 / 数据严谨性预检） | [references/review-checks-math-intent-data.md](references/review-checks-math-intent-data.md) |
| 评审检查 ⑤–⑥（创新审计与语义闭合、可证伪控制） | [references/innovation-and-semantic-closure.md](references/innovation-and-semantic-closure.md) |
| 语义闭合通用判据与反例说明 | [references/semantic-closure.md](references/semantic-closure.md) |


## 执行方式（关键：职责拆开、各用独立子 agent，防上下文稀释）

设计原则：**不要在一个上下文里同时审"数学 + 题意 + 机理 + 数据 + 创新"五件事**——审查维度堆在一起会互相稀释，每个都审不深。正确做法是每个维度 spawn 一个只盯该维度的独立子 agent，各写各的结论，最后汇总。

1. 先落骨架（§六·6.1）：开工第一步就写 `MODELING_REVIEW_REPORT.md` 与 `.verdict.json`（`status=UNVERIFIED`、`issues: []`），**不要等查完再写**。子 agent + 复算极容易吃光整段时间；产物留到最后写，一旦跑到没气现场就是一片空白——驱动只报「阶段未成功完成：failed」，读不出任何结论，人也没法据此决策。骨架是占位不是结论，每查完一维必须回填。
2. 当前会话只做汇总与裁决，不亲自逐问深审（避免"写模型的人审自己"+ 上下文过载）。**尤其不要自己造求解器/复算脚本去验证子 agent 的结论**——那是子 agent 的活，而且它会在关键路径上串行烧时间：报告只有你能写，你的复算却有替代品。反例：主 agent 自写 ODE 求解器并反复调试，吃掉本阶段大半时间，四个维度一个都没定稿。要抽查就用几分钟内跑得完的短脚本，只验子 agent 给出的具体数字（如 `ROUND_HALF_UP(0.14995,4)` 这种一行式），不重做它的推导。
3. 按 `../_references/stage_discipline.md` 八建 `.fma_panel_lock`，按 §八.6 的并发上限分批 spawn **5 个**独立子 agent（每批 ≤4，前一批收齐再开下一批；内存不足再按内存档位降），每个只领一个维度；收齐后删锁再写最终报告/裁决：
   - `review-math`：只审 ①数学正确性（公式/量纲/边界/可解/符号一致 + 数值方案/事件/守恒/降维验证）
     以及 ⑥ 的负控制可失败性/恒等式检查；每个控制必须给出错误实现下会失败的探针
   - `review-intent`：只审 ②题意权衡（目标/约束/退化解/保障率是否硬约束 + 事件/输出/坐标/全程语义）
     以及 ⑥ 的回退顺序、选择/组合规则、配对评价口径，返回主规则小例的输入和输出
   - `review-mechanism`：只审 ③领域机理（对照 LITERATURE_DIRECTION 的主变量/因果/去偏 + 单因子归因/负控制）
   - `review-data-design`：只审 ④数据严谨性预检（分析单位/样本量/标签口径/泄漏设计/缺失）
   - `review-innovation`：只审 ⑤创新审计（kind 分流：innovation 的基线/失败模式/test/delta/核心数量；
     contribution 的朴素基线/证据/护栏误用；两类都查公平对照与证据尺度、报告是否一致）
   给每个子 agent：对应那条检查的原文 + ANALYSIS_MODELING_REPORT.md +（mechanism 那个还需）LITERATURE_DIRECTION.md +（innovation 那个还需）INNOVATION_LEDGER.json；要求只输出该维度的 PASS/FAIL/修改清单，**禁止越界评其它维度**。
4. 每回来一维就回填一次骨架报告（§六·6.1），别等五份齐了再一起写。五份齐了再定稿裁决：任一维度判 FAIL 且有具体证据 → 整题 REVISE（把对应维度的修改清单作为回执）。
5. 复查仍 FAIL 的维度：写明分歧，转黄灯由用户选「再试一次 / 回退到某阶段 / 接受并披露」——本阶段不再自动重试。
6. **复评轮不能只复述旧回执**：只要 ② 改动了设计块，就必须对改动块重跑 ⑥ 语义闭合表；
   上一轮 R-01…R-17 全部关闭，不等于新改的 Q3 控制/回退/选择/评价支撑已经闭合。

## 门禁动作

- APPROVED：在 `MODELING_REVIEW_REPORT.md` 写整题 APPROVED，然后放行建模报告里的「代码实现任务清单」给 `4Coding-and-computation`；不修改 `ANALYSIS_MODELING_REPORT.md`。
- REVISE：把 MODELING_REVIEW_REPORT.md 的修改清单作为回执，退回 2Modeling-design 修改 → 重新跑本门禁。本阶段一个阶段只跑一次：这一轮仍 FAIL 就转黄灯（`awaiting_user`），由用户在面板上选「再试一次 / 回退到某阶段 / 接受并披露」。把无法调和的分歧写清楚，供用户判断。

## 阶段边界

- 只评审建模方案与机理，不写代码、不跑数、不改论文。
- 判定必须给"具体怎么改"，不允许只写"模型不行"。
- 不擅自改 2Modeling-design 的产出文件；修改由 2Modeling-design 阶段按回执执行。
