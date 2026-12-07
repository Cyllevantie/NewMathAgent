---
name: 2Modeling-design
description: "数学建模赛题分析与建模设计合并阶段。用于读取题面和附件，完成子问题拆解、数据理解、假设预检、变量定义、模型公式、目标函数、约束条件、求解策略和可交给代码实现的建模报告，并交付只含事实、不含图决策的方法清单（METHODS.json）。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 赛题分析与建模设计

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）、六·6.2（收尾自检题意契约）、**六·6.3（返修台账不许自证）**。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

> **创新第一原则：主答案优先。** 任何创新默认只能让主答案在 `primary_guard` 内变化；
> 主答案大幅偏离基线（例如主指标 33 → 5）又拿不出独立证据，先按模型没闭合
> 处理，不是“方法更精细”。先保住简洁模型的答案，再谈改进；复杂模型不能单独覆盖主结果。

## 几何表达与篇幅排版

建模报告完成时，初步列出每问必须解释的几何/空间关系与核心推导，交给 7Route-diagram 和 9Paper-writing。区分正文必需证据与可放附录的细节（篇幅预算见 config/publication.json），不改变模型以迁就篇幅。

## 数学建模规范参考

如需领域判断，读取 `../_references/math_modeling_norms.md` 中的“赛题理解与子问题识别”“假设与模型建立”“题型防错速查”等小节。该文件只作为规范知识库，不替代本阶段的分析报告结构。

## 返修只动清单内（被门禁退回时必读）

按回执返修时，**改动范围必须严格等于回执清单**。四条硬纪律的权威表述见
`../_references/stage_discipline.md` 第五节 —— 此处不复制正文（复制必然漂移：
同一条纪律在不同阶段措辞不同，新加的阶段直接没有）。

本阶段的典型踩坑点：同一个量会在多处重复（验算表、判据汇总、口径表、必报字段），**改一处必须同步全部引用处**，且不得把已独立验证正确的邻处改坏（如 `4.14×10⁻³`）。

## 输入（前序阶段产物）

- 题面 `request/problem.md` 与附件/数据。
- `reports/LITERATURE_DIRECTION.md`（1Literature-orientation 产出）：每问推荐建模方向 + 领域机理基线。本阶段的建模设计应尽量与该方向对齐；若你认为文献方向不适用于本题数据，须在报告里写明理由，供 3Modeling-review-gate 裁决。

## 输出与后续门禁

产出 `reports/ANALYSIS_MODELING_REPORT.md`（见下）。本阶段产出是"建模候选"，随后**必须**过 `3Modeling-review-gate` 门禁；评审回执（`MODELING_REVIEW_REPORT.md`）判 REVISE 时，回到本阶段按修改清单修订并更新本报告版本号。本阶段只跑一次：这一轮仍不过就转黄灯，由用户决定再试 / 回退 / 接受并披露。

## 必须产出

在当前工作目录的 `reports/` 子目录中创建或更新：

- `reports/ANALYSIS_MODELING_REPORT.md`：
  - 赛题分析、子问题拆解、数据与附件理解、评价标准、关键歧义和假设预检。
  - 逐子问题给出变量与符号、模型假设、主方法、求解算法、机理依据、实现口径和代码阶段任务清单。主方法按步骤 4 说明。
  - 求解算法选型：黑箱/非凸/不可导/组合优化类子问题，可标注"用 `metaheuristic-optimization` skill（MEALPY：GA/PSO/DE/GWO/WOA）"；线性/凸/可精确求解的问题优先用专用求解器（scipy/Gurobi），不强行套用元启发式。
  - 每个关键假设/建模决策附一行"为什么"，让评审员能据以判断是否偏离题意/机理。
  - 「创新点与取舍」小节：基线卡、候选表、六项硬门槛评分、采用/不用的理由；只把 `kind=innovation` 且有实测/可证伪增量、主答案守住护栏的叫“核心创新”；其余 innovation 叫 `supporting`，contribution 叫「模型特点与关键处理」。schema 与反模式见 `references/innovation-ledger.md`。
  - 报告带版本号与修订历史（评审回执如何被吸收）。
- `reports/METHODS.json`（本阶段的**方法事实清单**，供 ⑦ 判断是否需要机理图）：
  只列需要图/机理判断的模型对象、变换、边界、中心数值方案、事件判据、数据处理链或算法回路
  （通常 3–8 条），写 `method_id/name/kind/problem/statement/equations/objects/relations/where_used`；
  **不写** `draw/skip/merge/integrate/figure_id/target/necessity`、`why_diagram`、
  `visual_kind` 等图决策字段。schema 与示例见
  `../7Route-diagram/references/mechanism-decisions.md`。没有方法级对象时写空
  `methods` + `no_methods_reason`；收尾跑
  `python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage analysis`。
- `reports/INNOVATION_LEDGER.json`（本阶段必写的**设计台账**；③ 只读它。
  ④⑥⑨ 分别写 `INNOVATION_MEASUREMENT.json` / `INNOVATION_ROBUSTNESS.json` /
  `INNOVATION_PAPER.json`，**不得回写设计台账**）：
  - 记全部候选（含 rejected），不是只记采用项；至少 3 条，`panel.lenses` 至少 4 个不同视角，
    且 `closure` 与 `adversarial` 各至少要有一个（纯优化/决策题可用 `optimization` 顶替其中
    一项；不能两项都靠同一个 optimization 顶替，否则凑不满 4 个不同视角）。另两条从
    mechanism/data 里取。
  - `kind="innovation"` 的 adopted 最多 2 条（1 core + 1 supporting），每条必须有
    `core（true/false）/ baseline_id / failure_mode / intervention / claim / predicted_delta /
    test / kill_if / primary_guard`；全篇最多 1 个 `core=true`。
  - `primary_guard` 只属于 innovation，声明主答案、量纲尺度、比较方式、容许变化与依据；
    主答案超出护栏且无独立证据 → 不能 adopted。区间尺度或近零主指标优先采用 `primary_guard` v2（`schema_version=2`）；负控制与 `kill_if` 须在定稿前完成可证伪性与数据尺度自检（见 `references/innovation-and-preregistration.md`）。
  - `kind="contribution"` 的 adopted 最多 3 条、`core` 必须 false；必须有
    `contribution / baseline_is_naive / contribution_evidence`，不要求 `primary_guard`。
  - 没有 adopted 时写 `no_adoption_reason`（为什么本题没有值得做的增量），不许空着。
    这时**不要**为了填满 2.4/2.5 把降级项改回 adopted：⑨ 会用已降级 contribution 的
    `key_processing`（或满足条件的 note）在正文写成「关键处理X」收口（见 Step 3.7）。
    只有台账本身缺 contribution/证据（design blocker）才会回 ②，不是“2.4 为空”就回 ②。
  - 收尾自检：`python lib/web/check_innovation.py --stage design`。
- `reports/TASK_CONTRACT.json`（启用 content-quality 时必写：项目根存在 `docs/CONTENT_QUALITY.md` / `config/content_quality.json`；schema 见前者「题意契约」）：
  - 把题面每条硬条件与交付要求映射为一个 requirement：`{id, source:{file,quote}, source_semantics, model_semantics, model_anchor:{file,quote}, status:"mapped"}`。
  - `source.quote` 必须是 `request/` 下文件（题面/附件说明）中逐字存在的原文（子串匹配，照抄含标点，别改简繁/空格）；`model_anchor.quote` 指向本报告里对应模型定义的原文。
  - `source_semantics`/`model_semantics` 各含 `quantifier/scope/unit/time_reference`，如实写"题面语义"与"你模型实际语义"并保证一致；程序只查两端一致，评审会独立对照原文，不许两端一起填错蒙混。
  - **禁止弱化**：题面"所有子单元/覆盖全部面积"不得写成"至少一个/发生过一次"；累计面积不等价于空间覆盖。随机量写清基期、是水平还是增量、是否逐年累积、跨期依赖（例：题面"每年相对 2023 约 ±5%"是固定基期波动，不是上一年连乘）。
  - status 填 `mapped` 的项其锚点必须真实有效；变化时更新锚点，不得保留失效原文引用。
  - 题面明确要求将独立备忘录、信函、传单或指南编入英文解答 PDF 时，在该 requirement 的 `paper_document` 登记文书角色、真实受众及有依据的页幅。字段见 `docs/CONTENT_QUALITY.md`。其他交付仍在原条目写明提交渠道和验收条件。

### 任务覆盖与证据边界

逐项回答题面明确要求，并区分“有数据支持的结果”“附带假设的情景方案”“当前无法识别的量”。不得为了凑交付粒度编造阈值、强行分组或夸大统计证据。

- 从每条硬交付的 `model_anchor` 直接读出成品形式、必须覆盖的对象和成立条件。同一问的图投影、全维输出、代表对象和全对象分别写明。缺数据或模板时写可完成的部分和证据限制。只在现有建模报告及题意契约登记。
- 证据不足时，说明原因；能够给出条件方案时明确假设、适用范围和验证限制。确实不可识别时允许报告不可识别及需要补充的数据，不能给无依据的确定结论。
- 简单模型、不分组、负结果或边界解不自动视为失败。与适当基线比较，核对题面约束和实现；符合题意且证据支持就保留。
- 主结论依赖比较时，在现有基线卡里指定一个可信主对照、共同信息时点/对象/指标及可能推翻结论的条件。若结论用于选择动作，指出哪个实际条件变化会改变选择。执行尺度见 `docs/RESULT_CONTRACT.md` 的「主结论与强声明的执行证据」。
- 对未覆盖的题面要求给出具体原因和补救方式，评审区分“遗漏/未尝试”和“经分析确有证据限制”。

不要在本阶段写论文正文，不要生成最终 `paper/`，不要把图表排版任务提前到这里。


## 工作流程


### Step 0（前置）：题面硬约束与交付契约清单

动手拆题前，先在 `ANALYSIS_MODELING_REPORT.md` 开头写一小节”题面硬约束与交付契约”，逐条列出**任何模型都不得违反**的边界 + **必须交付**的东西，建模全程以此为锚、防漂移：

- 硬约束（候选不得破坏）：题面给定的物理定律/几何关系/数值常量（如速度范围、间隔下限、尺寸/半径）、数据给定条件、格式/单位要求、可行性要求。
- 不可违反项：不允许通过绕过题意、忽略数据、改口径来”做出来”。
- 交付边界：本题要求交什么（如特定模板/表/文件、指定格式的数值），哪些研究材料留内部不进论文。
- 事件/结果契约：这一问的“达标/触发/最优解”是连续根、首个严格合格输出，还是固定输出网格上的点？三者必须分开写，不能互相代替。
- 坐标/域契约：结果用物理坐标还是变换坐标；若两种坐标都有读者价值，主表给物理坐标、附图/附表给变换坐标，至少给两者映射；不能把变换坐标的图直接叫物理剖面。域外点留空、外插还是禁止输出；表面值按哪个面取。
- 全程/表契约：题面要全过程还是某个时间窗；正文表、附表、完整结果文件各自覆盖什么范围。
- 附一行”为什么”给每类约束（为什么它是硬的、违了会怎样），供评审核对。

每个子问题建模时都对照本清单自查：模型/解是否仍满足硬约束、是否覆盖了交付项。发现题面某处理解有歧义、需放宽某约束时，在假设预检里显式记录并给依据，而不是悄悄忽略。

### Step 1: 子问题拆解

只把题面中明确编号的顶层问题当作子问题，例如”问题一/二/三””Problem 1/2/3”。不要把小问、背景描述、数据说明、提交要求误当成独立子问题。

在 `ANALYSIS_MODELING_REPORT.md` 开头明确写：

根据题目动态调整问题数量

本赛题共 X 个子问题。

每个子问题要说明：

- 输入数据和已知条件。
- 本问要交付的量或决策，以及用于拟合、选择或评价的指标。涉及择优时标明指标方向与可行条件。
- 与其它子问题的依赖关系。
- 绘制哪些图像或表格来展示结果。

### Step 2: 假设敏感性预检

列出关键歧义，不要急着定模型。对影响结果的歧义至少给出两种解释，并用简单验算或逻辑递进判断选择（模板要求见 [references/sensitivity-and-baselines.md](references/sensitivity-and-baselines.md)）。

## 渐进式参考手册（按步骤按需加载）

> 主文件只保留阶段边界与总控流程；涉及以下环节时按需读取对应参考文档（100% 细则均在此）：

| 触发时机 / 场景 | 必读参考文档 |
|---|---|
| 构思多套候选建模思路（Step 3 之前） | [references/ideation-lenses.md](references/ideation-lenses.md) |
| 出现模糊假设、数据理解、基线卡或数值路线卡（ODE/耦合/刚性） | [references/sensitivity-and-baselines.md](references/sensitivity-and-baselines.md) |
| 创新分级、4 视角创新面板、预注册与写进报告（Step 3.5–4） | [references/innovation-and-preregistration.md](references/innovation-and-preregistration.md) |
| 填写 `INNOVATION_LEDGER.json` 台账字段与判据 | [references/innovation-ledger.md](references/innovation-ledger.md) |
| 落盘 `ANALYSIS_MODELING_REPORT.md` 骨架与交出前收尾自检 | [references/report-template-and-checklist.md](references/report-template-and-checklist.md) |

## 质量要求

- 所有结论都能回到题面或数据。
- 不编造数据字段和数值。
- 不跳过歧义分析。
- 模型既要有数学表达，也要能被代码实现。
- 创新点必须能落到 `INNOVATION_LEDGER.json` 的可证伪增量（基线 → 失败模式 → 干预 → 实测 delta）；
  不为创新而创新，不把模型堆复杂；方法名（PSO/机器学习/材料坐标）不是创新。
- 数值结论必须标证据层；网格收敛、结果接近、净作用不得越级写成物理正确、实验一致或机制分解。
- 若数据不足或题面不清，要明确记录风险和替代方案。

### 数学结构与理论精简（进代码前先"找结构"，避免纯蛮力/纯枚举）

竞赛高分常来自一个能缩小搜索/证明结论的结构性观察，而不仅是"枚举完整、数值对上"。每个子问题在设计数值方法前，先做一轮数学结构挖掘，在建模报告里给"理论精简"小节：

1. 找可证结构：单调性（最优解随参数单调 → 可二分/单调栈）、凸性/凹性、可分性（多目标能否解耦成子问题）、对称性、对偶、或题目域上的已知结论。能证的写成一两条引理/命题 + 证明要点，并说明它如何被用到（缩小搜索、保证全局最优、或给出剪枝依据）——"没被用到的定理"是装饰，不算数。
2. 几何/物理判据给解析依据：判据若用离散采样/枚举判定，给一个"为何采样充分/为何检查这些边界点就够"的解析论证（凸体、单调性、最坏情形），而不是只堆采样档数。
3. 诚实标注不可约处：若某子部分确无结构可挖掘、只能枚举/启发式，显式说明"为何不可被结构简化"，并给出你已利用的剪枝/上界依据。
4. 每个理论声明标"确定性"：哪些是可证命题（给证明要点）、哪些是数值发现的规律（标为观察/经验，不作定理宣称）——防"编一个看似定理的假命题"。证明要点必须步骤自洽、能被 3Modeling-review-gate 的 review-math 逐行复核。


## 项目运行环境

用 config/runtime.local.json 指定的解释器运行代码与依赖检查；缺包先执行 `runtime/doctor.py`，记录缺少内容，不凭旧环境清单换解释器。
