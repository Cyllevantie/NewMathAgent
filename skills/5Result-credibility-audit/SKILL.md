---
name: 5Result-credibility-audit
description: "数据、结果与实现保真独立审查：检查指标是否异常乐观（小样本高 AUC）、泄漏、样本/记录单位、小样本稳定性、标签口径；逐条核对代码实现是否等于建模报告的中心公式/选择规则，并核对结果层数学一致性（恒等/边界/端点/数值上界/逐 split 拟合量），不采信 ④ 自检。每项给 PASS/需修正并附证据；发现不可信、实现不符或结果数学不一致即退回 4Coding-and-computation 修正后重跑。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 数据与结果可信度审计

> 审计清单见 `../_references/math_modeling_norms.md` 末尾「C. 数据严谨性 / 结果可信度」。
> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）、六·6.1（先落骨架再深挖）、六·6.2（裁决侧车自检）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。


本阶段是完整工作流的第 5 步，位于编码（4Coding-and-computation）之后、稳健性（6Robustness）之前。它做两件事，而且**第一件先做**：

1. **实现保真**：代码实际算的，是不是建模报告里那条中心公式/选择规则？这是本阶段第一必做项——⑤ 比 ⑥⑦⑧⑨ 便宜、也更早，代码实现错了在这里就回 ④，不等到论文写完再整链回退。⑤ **独立复推**，不采信 ④ 自检的 `passed`。
2. **结果可信**：判定"这份数据的结论可不可信"——针对自动建模工具在"数据不严谨"上的已知弱点（例如：小样本上宣称 AUC≈0.98、记录级与个体级口径混用、训练/测试泄漏、标签口径错位）做专项审计。

第 2 类问题即使算得对，也可能让结论不可信；第 1 类问题是**算的对象就不对**。两类都查完，才允许进 ⑥。

设计原则（与全工作流一致）：本 skill 只做**审计**（实现保真 + 结果可信），不掺入建模/稳健性/写作，避免上下文过载导致审查变浅。若感觉需要同时盯多个审查维度，用 Agent 工具把它们拆给不同子 agent。

## 结构化数值与独立校验

运行 `python -m lib.result_contract audit` 只读核对数值与执行覆盖；主结论或强声明的分区、case ID、参数变化、回放时点和共同评估器，按 `docs/RESULT_CONTRACT.md` 逐项核对 `registry.execution` 及其声明引用。`UNVERIFIED` 保持未验证，`source_kind` 仍需来源语义审查；证据不足交回生产阶段，不补写被审结果或运行事实。

对题面硬交付读实际表或资产与报告锚点，核对成品形式、实体覆盖、成立条件三者能否合起来回答原题。主比较再查实际时点与可见信息、共同对象及指标单位。对照的回执支持运行忠实。依据实际评价对象分别判定能否支持闭合/重构、独立预测效果或干预效果，有一层缺证据时降级相应主张。

## 问题契约核对（坐标/事件/交付/物理）

本阶段：`python -m lib.problem_contract --root . --stage audit`。它只核对
`reports/PROBLEM_CONTRACT.json` 声明的数据与当前结果是否一致：

- 结果表的坐标系、列定义、表头/表注要求；
- 空白规则（`coordinates[].blank`）：无空白 / 允许 / 指定空白比例，防止域外格被填满；
- 事件阈值、bracket、细化步长与 `result*.xlsx` 输出步长；
- 交付窗口、行数、声明的实体覆盖及模型范围；
- 指标登记的单位/精度；
- 界类型（`claims[].bound.kind`）：数学界/可行界/数值带/经验界及证据文件；
- 守恒/边界/热力学/非负等 `physical.expr`。

`soft` 提示要判断是否影响结论；`hard` 必须写在 `RESULT_AUDIT_REPORT.md` 里并回 ④
（坐标/事件/交付/物理数据错）或 ②（声明本身与建模报告不符）。不要通过改契约
把真实缺陷洗成通过；契约的 `model_anchor` 必须指回建模报告原文。

证据矩阵：`python -m lib.problem_contract.matrix --root .` 生成
`reports/EVIDENCE_MATRIX.md`（`--csv` 另出表）。缺 claim↔metric↔check 链接只报告，
不挡本阶段；但缺口要写进审计报告。

## 输入

- `reports/RESULTS_REPORT.md`（4Coding-and-computation 结果）
- 4Coding-and-computation 的代码目录 `code/` 与结果文件
- 2Modeling-design 报告中的数据口径说明
- `reports/IMPLEMENTATION_CONTRACT.json`（④ 从建模报告提取的**中心公式/选择规则**契约）
- `reports/IMPLEMENTATION_EVIDENCE.json`（④ 的代码锚点/探针/自检证据；**只作线索，不作结论**）
- `reports/INNOVATION_LEDGER.json`（② 设计，只读）
- `reports/INNOVATION_MEASUREMENT.json`（④ 的实测值，只读）
- `figures/DATA_MANIFEST.json` v2、`figures/data/*.npz`、`figures/*.lock.json` 与
  `reports/CLAIMS.json`（④ 的图数据契约/命题/锁，只读）；`figures/spec/*.json` 若已存在
  只作旁证（它是 ⑦ 的视觉契约，不是本阶段的审计对象）

> 本阶段排在 6Robustness 之前，所以 不读 `ROBUSTNESS_REPORT.md` —— 那时它还不存在。
> 换序的理由是成本：本阶段基本只读 + 小脚本复核（便宜），6Robustness 要跑 bootstrap/扰动（贵）。
> 本阶段要审的是「这份结果可不可信」（泄漏/分析单位/样本量/标签口径）——结果不可信时，
> 在它上面做的一切扰动全是白做。便宜的先跑，把废品挡在贵阶段之前。

## 四线审计：本阶段做 A/B，C/D 与冻结归 ⑥

| 子审计 | 审什么 | 本阶段动作 |
|---|---|---|
| **A 数值结果** | `results/`、主答案、统计口径 | 本阶段审；失败回 ④ |
| **B 图数据包** | `figures/data/*.npz`、manifest 的 claims/structures/fields | 本阶段审；失败回 ④ |
| **C 派生与自定义变换** | `figures/derived_manifest.json`、`FIGURE_DATA_CONTRACT` 探针 | ⑥ 收尾复核 |
| **D claim-data 充分性** | `lib/web/check_claim_data_sufficiency.py` | ⑥ 收尾复核 |

A/B 打回回 ④（冻结前的正常回退）。C/D 依赖 ⑥ 新增的稳健性结果与 sidecar，不能在 ⑤
提前执行；由 **6Robustness 收尾**做窄审并签 `figures/DATA_FREEZE.json`（见 ⑥ 的
「数据冻结」节）。本阶段只交 A/B 结论，不签冻结、不跑 `check_data_freeze`。

## 必须产出

在当前工作目录的 `reports/` 下创建 `RESULT_AUDIT_REPORT.md`：

- 逐项审计结论（每项 PASS / 需修正 / 不可信，附证据：哪个文件/哪段代码/哪个数）
- `reports/IMPLEMENTATION_AUDIT.json`（实现保真：每条契约项的独立复核结论；schema 见下）
- `reports/INNOVATION_AUDIT.json`（第 7 项：每个 adopted 项的 `verdict + evidence`）
- 若判"需修正/不可信"：给出具体修法（改划分、改口径、降级表述、补 PR-AUC 等）
- 末尾整题结论：CLEAN（可信，放行到 6Robustness —— 本阶段排在它之前）/ NEEDS_FIX（退回 4Coding-and-computation 修正后重跑 code，再跑本审计）

> 什么时候用 `REVISE_CLAIM`：模型、实现、验证都没错，只是报告里的结论话说满了
> （小样本上称「高精度」、best-known 称「全局最优」、区间估计当点估计报）。
> 这时**必须挂在 `claim_scope` 这个检查项上**并填 `category: "claim"`：
> 它是本阶段唯一不在 `RESULT_CHECK_CATEGORY` 反推表里的必查项，只有它能发出 claim 类 issue。
> 其余 8 个必查项全部在反推表里 —— 无论你填什么 category 都会被按检查项掰回
> `analysis`/`code`，于是「只是措辞」的判定会变成回退重算（小时级），那不是你要的。
> 判定顺序：先问「算错了没有」——错了就是模型/实现问题，正常判 NEEDS_FIX；
> 确实没错、只是表述超出证据，才是 `claim_scope` + `claim`。

Web 裁决侧车（content-quality 启用时）：另写 `reports/RESULT_AUDIT_REPORT.verdict.json`（v2；本阶段必查 ID 由驱动注入：task_fidelity/quantifiers/stochastic_semantics/implementation_fidelity/feasibility/optimality/comparison_validity/result_proof/claim_scope）。结构、category 路由与锚点要求见 `docs/CONTENT_QUALITY.md`「问题分类与机器裁决」——**模型层错误（约束语义/随机过程/题意映射）必须返修 analysis/code，不得靠改措辞或写进局限放行**；只有模型与实现都对、仅剩纯措辞过强时才可 REVISE_CLAIM 交写作。`implementation_fidelity` 现在**首先**指「代码实现 == 建模报告的中心公式/规则」：实现错时填 `failed`、`category=implementation`（回 ④），不能填 `claim`；若根因是建模公式本身错/含糊，改挂 `task_fidelity` + `category=task_interpretation`（回 ②）——`implementation_fidelity` 在反推表里会被掰回 ④，挂它回不了 ②。报告末尾裁决行与 JSON `status` 必须一致；程序校验不通过一律 UNVERIFIED，重试或披露不构成放行。


## 参考索引（按需阅读）

| 主题 | 参考文档 |
|---|---|
| 实现保真（第一必做项）与结果层数学一致性 | [references/implementation-fidelity.md](references/implementation-fidelity.md) |
| 返修收敛纪律与审计项 0–8 | [references/audit-checklist.md](references/audit-checklist.md) |
| 执行方式与审计面板（3–4 个子 agent 分维拆分） | [references/execution-and-panel.md](references/execution-and-panel.md) |
| 常见六类严谨性反模式与复核处置对照 | [references/rigor-antipatterns.md](references/rigor-antipatterns.md) |


## 门禁动作

- CLEAN：放行到 6Robustness（本阶段排在它之前，中间不隔别的阶段）。
- NEEDS_FIX：把审计证据与修法退回 **④ 编码计算**（实现错）或 **② 建模设计**（公式本身错/含糊），
  修完重跑受影响子问题与本审计。本阶段只跑一次：这一轮仍不过就转黄灯由用户决定。
- REVISE_CLAIM：结论必须降级/如实表述才能进写作（在报告写明应如何表述）。**实现保真 FAIL
  不能走这条**——那不是措辞，是算的对象错了。

## 阶段边界

- 不重新建模、不重新做完整稳健性（那属于 2Modeling-design/6Robustness）；但发现建模报告的公式本身错，
  必须按 `task_fidelity` + `task_interpretation` 回 ②，不能在本阶段替它改公式。
- 只审计"实现是否等于设计、数据与结果是否可信、是否如实表述"，不替 3Modeling-review-gate
  审建模方案，也不替 ⑨/⑩ 改论文措辞。
- 实现保真只判"代码 vs 建模报告"；"论文 vs ⑤ 认证的代码/设计"是 ⑩ 的活。


## 项目运行环境

用 config/runtime.local.json 指定的解释器运行代码与依赖检查；缺包先执行 `runtime/doctor.py`，记录缺少内容，不凭旧环境清单换解释器。
