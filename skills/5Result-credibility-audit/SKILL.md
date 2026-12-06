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

## 实现保真（第一必做项）

若驱动提示有「⑩ 留给⑤的上游疑点」，先读 `reports/UPSTREAM_REVIEW_REQUESTS.json`，按请求编号和现有契约项核对。
在本轮 `IMPLEMENTATION_AUDIT.json` 的 `upstream_review_dispositions` 中按请求 ID 写处置。
每项填写 `status`、`conclusion`、`code_fingerprint`、`contract_sha256`，版本值取驱动提示。
已接手但证据不足填 `acknowledged`。有当前版本独立探针和明确 `PASS` 或 `FAIL` 的契约复核结论时填 `closed`，
并在 `conclusion` 解释该结论如何回答疑点。实际实现缺陷仍按本阶段现有正式裁决处理。

这一项与下面的数据审计**分开做**：先判“算的对象对不对”，再判“这个数可不可信”。

### 读什么

1. `reports/IMPLEMENTATION_CONTRACT.json`：④ 从 `ANALYSIS_MODELING_REPORT.md` 提取的中心公式/规则。
   每条有 `id / problem / label / statement / invariant / check_kind / tolerance / model_anchor`。
2. `reports/IMPLEMENTATION_EVIDENCE.json`：④ 的 `code_anchor`、`probe`、`passed`、`evidence`、
   `code_fingerprint`。**这是 ④ 的自证，只能当线索**；你必须自己重写探针。
3. 建模报告原文：契约的 `model_anchor.quote` 只是入口，判定时仍要读该公式的上下文、前提和符号。
   **先做覆盖检查**：按建模报告每问的中心公式/选择规则过一遍，确认 ④ 没有漏登记会进论文的
   关键项（例如只登记了容易对的那条、漏了实际决定结果的 OT 映射/Top-3 规则）；漏项记
   `contract_gap`，按“④ 补契约 + 证据”回 ④（若公式本身错则回 ②），不要只审已登记项。

### 协议覆盖：按“数据驱动量”列全，不按契约条目数

先把建模报告里**会进论文、且依赖数据拟合/选择**的量列成清单：系数与稳健权重、正则/平滑/
超参数、阈值、特征集、插补/归一化统计量、模型选择与停止规则。每个量都要写清它在哪个集合上
拟合/选择（全量 / 训练 / 留出 / 折内）。

- 只要某个量进入留出、交叉验证、bootstrap 或任何重采样，它就必须在**该 split 的训练掩膜内**
  重新拟合/选择；把全量值带进重拟合，按 `implementation_fidelity` FAIL 处理
  （`category=implementation` → ④），不因“屏蔽后结果没变”降成建议。
- 契约项存在但 `statement`/`invariant` 漏了上述某个量，同样记 `contract_gap`
  （→ ④ 补契约 + 证据），不要只审已写进契约的那部分，也不要改记成 `report_wording`。
- `scope` 证据必须逐量报：拟合集合、留出/训练掩膜、以及“屏蔽留出前后该量是否改变”。
  只报最终指标、不报选择量，按 UNVERIFIED 处理。

### 设计 vs 代码冲突：预注册协议是规范

设计里写成“只用/必须/不得/写死”的拟合、选择、重采样、评价规则，是**预注册协议**。代码没照做，
就是 `implementation_fidelity` FAIL（`category=implementation`、`severity=hard`、进 `issues` → ④）。
不要用 `report_wording` 把设计句改成“实际用了全量/实际只在训练集上选”来迁就代码——那是改协议，
不是改措辞；只有 ② 出新版设计并经 ③ 复评才能改。反过来，代码是规范、报告只是自述/登记写错，
才走 `report_wording`（→ ②）。

一条建议只要会让**按设计写进论文的**方法/协议句变成假话，就必须进 `issues`（→ 对应的生产
阶段），不能留在 `advisories`。`why_not_blocking` 要回答“哪条论文声明不会受影响”；答不上来
就不是 advisory。

### 怎么判（逐条，不得抽审）

对每个契约项：

1. **找到代码实际表达式**：从 `code_anchor` 进入，读到真正生成结果的函数；不要只看函数名或注释。
   若 `code_anchor` 指向的函数并不是结果里实际调用的那个（包装层/两个同名实现），记 FAIL。
2. **自己写独立探针**，放 `_tmp/audit_impl_<id>.py`，在**当前 code/** 上重跑
   （交付代码是平铺裸 import：探针里先 `sys.path.insert(0, "code")`，不要改 code/ 的 import 写法）：
   - `identity`：独立构造两侧矩阵/向量，算相对残差；同时检查等式两边用的是不是同一个对象
     （例如 OT 映射必须把**源**协方差映到**目标**协方差，不能把逆映射当作正映射）。
   - `selection_min`：把代码选出的集合与该维**穷举最小**的 k 元集对照；并列规则按契约写死
     （例如 AggRank 并列再按 π 降序、名称），不能只看“集合大小是 3”。
   - `space`：检查插值/变换所在空间与契约文字一致；至少验 λ=0 是恒等、λ=1 是完整变换，
     并抽查一个中间 λ 的端点/单调性。论文说 latent、代码在浓度空间，就是 FAIL（除非设计本身就这么写）。
   - `scope`：检查阈值/拟合/统计口径的来源与作用域（全量拟合、折内拟合、训练/测试）是否与契约声明一致；
     共享预处理若被契约写成“无泄漏”，要查它到底在哪个集合上拟合。
   - `equation` / `inequality`：独立重算两边或界，报实际数值与容差；不能只引用 ④ 的 `passed`。
   - `threshold_backsub` / `ranking_consistency`：把推荐方案或门槛标量代回原硬约束表达式、按目标方向重排候选分值，确认无违约与排序倒挂。
   - `custom`：按 `statement`/`invariant` 写清的判据独立重算；判据本身含糊 → target=analysis。
3. **判定**：
   - `PASS`：代码实际表达式满足契约，独立探针在容差内；
   - `FAIL` + `target=code`：代码实现错/反向/选错集合/空间不对/scope 不符；
   - `FAIL` + `target=analysis`：建模报告公式本身错、前提不成立、或契约把两种口径写成一种。
     **侧车要挂 `task_fidelity`（category=`task_interpretation`）**，不能挂
     `implementation_fidelity`——后者在反推表里会把你掰回 ④ 重算；
   - `UNVERIFIED`：探针缺输入/跑不起来。**UNVERIFIED 不能当 PASS**；写清缺什么，按 NEEDS_FIX 处理。
4. **写 `reports/IMPLEMENTATION_AUDIT.json`**：

```json
{"schema_version": 1, "stage": "audit", "code_fingerprint": "<当前 code/ 指纹>",
 "entries": {
   "Q3-OT-MAP": {
     "verdict": "FAIL",
     "independent_probe": "_tmp/audit_impl_q3_ot.py",
     "evidence": "独立重算：代码返回 A_s Σ_S^{-1/2}…（源基逆映射），||A Σ_S A^T-Σ_t||=9.29；目标基公式应为 1.1e-13",
     "target": "code"
   }}}
```

`code_fingerprint` 抄驱动注入的当前值（与 ④ 证据里的同一口径：`code/` 源码，排除 `code/outputs/`）。
`target` 只能是 `none`（PASS）/`code`/`analysis`（FAIL 或 UNVERIFIED；UNVERIFIED 也要写根因在哪，
不能写 none）。每个契约项必须出现一次。
若发现 ④ **漏登记**了会进论文的中心公式/规则，或契约项存在但 `statement`/`invariant` 漏了
某个数据驱动量/作用域，另写
`"gaps": [{"id": "Q3-...", "evidence": "建模报告 §… 的公式未进契约，或契约只写了系数、漏了同一次拟合的选择量；代码在 …", "target": "code"}]`，
不要硬塞进 `entries`（`entries` 必须与契约逐项对应；漏项由 gaps 单独交回）。

5. **写进报告与侧车**：`RESULT_AUDIT_REPORT.md` 加一节「实现保真」，逐条给
   `契约项 / 代码锚点 / 独立探针 / 实测 / 判定 / 修法`。侧车 `implementation_fidelity`
   必须与 audit 一致：任何 FAIL/UNVERIFIED → `failed`，整题 `NEEDS_FIX`，不能写 `CLEAN/PASS`。
   **target=analysis 的项**：侧车要有一条 `task_fidelity` 检查为 `failed`，issue 的
   `check_ids` 指向它、`category=task_interpretation`；否则 `enforce` 会判“failed 检查
   未关联返修 issue”/反推回 code，回不到 ②。
6. **收尾自检**：`python lib/web/check_implementation_contract.py --stage audit --probe-plan`。
   对 ④ 标 `strength: "primary"` 或 `"strong"` 且本轮判 PASS 的条目，在同一条 `IMPLEMENTATION_AUDIT.entries[id]` 中声明
   `probe_inputs`，列出探针实际使用的数据或结果文件的项目相对路径。只使用代码和合成小输入时填 `[]`。
   探针读取当前代码，输出可复核的数值、集合或边界结果，并在断言不符时以非零状态退出。用最小输入复核，保留数值尽量复用。
   回交后驱动执行声明的短探针，在同一条写 `probe_execution`。人工判定仍由⑤负责。
   `[FINDING]` 开头的是**你的审计发现**，不是 JSON 格式错；按 target 回 ④/②。
   结构错误（锚点失效、漏项、指纹不一致）才是要当场修的格式问题。

### 边界

- ⑤ **不修改** `code/`、`results/`、`figures/DATA_MANIFEST.json`、`figures/spec`、
  `IMPLEMENTATION_CONTRACT.json`；只判、只写自己的审计。`figures/spec` 是 ⑦ 的视觉契约，
  ⑤ 只把它当旁证，不在数据审计里改它。
- 实现错回 ④；公式错/含糊回 ②；**论文措辞**不在这里判——那是 ⑨/⑩ 的事。
- 代码与设计冲突时先定规范：预注册协议在设计中 → ④ 改代码；报告自述与代码冲突 → ② 改报告。
  ⑤ 不以“改设计句”关闭实现类缺陷。
- 若代码实现的公式与论文最终写法不同，⑤ 只判“代码 vs 建模报告”；“论文 vs 认证代码/设计”由 ⑩ 判。

## 结果层数学一致性（⑤ 的硬项）

⑩ 默认结果已经由 ⑤ 认证过；设计里的恒等式、边界、端点、数值上界和逐 split 口径，必须在结果层先验证，不能留到论文门禁。逐条核对：

- **恒等/端点/覆盖**：箱平均闭合、积分/累计曲线端点、守恒、单调性、覆盖比例等，用当前 `results/` 独立复算；端点写错（例如闭合相对 `T` 而不是 covered end）就是 `result_proof` failed。
- **数值上界/舍入**：论文会引用的 `maximum`、`below`、`at most`、区间端点，逐项对存储值核；上界被实际最大值超过、严格界不成立、舍入方向错，都记 `result_proof` failed。
- **逐 split 口径**：留出/CV/bootstrap 的每个 split 记录必须带实际拟合/选择量（λ、阈值、权重、超参数）；复用全量值或只报最终指标，记 `result_proof` failed。
- **结果 vs 设计**：结果是否满足设计的协议和恒等式；若结果本身正确、只是设计规则写错/含糊，把 `result_proof` 标 `not_applicable`（写明“设计规则不可作为判据”），另开 `task_fidelity` + `task_interpretation`（回 ②），不要用 `result_proof` 回 ④ 重算。若结果确实不满足一个有效的设计规则，则 `result_proof` failed + `validation`（回 ④）。
- 本题没有数值恒等/边界可核对时，`result_proof` 标 `not_applicable` 并给实际依据。

`result_proof` failed 默认 `category=validation`（回 ④）；证据必须落在 `RESULT_AUDIT_REPORT.md` 的「结果层数学一致性」节，并在侧车里与 failed 检查关联。常见六类严谨性反模式与复核处置对照见 `references/rigor-antipatterns.md`。

## 返修收敛纪律（必读）

- 边际改进门槛：若被审方案的最优性等级是 best-known/启发式，且**已知残余可行增益 < 1e-3 s 或 < 0.01%**，
  只在报告里核对"是否如实披露了该残余"——披露了就 PASS；**不得**以"被支配/非局部最优"判 FAIL/NEEDS_FIX，
  也不得要求退回重优化（对连续/黑箱问题残余为零不可达）。判据是证据与措辞自洽，不是残余为零。
- 报告一致性缺陷的 category：同一数字多处不一致、口径标注矛盾、表与正文不符、pp/区间前后不一 →
  category 只能填 `claim`/`presentation`（→write）或 `validation`/`implementation`（→code）。
  **禁止**填 `task_interpretation`/`constraint_model`/`stochastic_model`——那会把整链拽回建模设计（小时级代价）。

## 审计项（每一项都要过）

0. **实现保真（第一必做项）**：按上节逐条独立复核 `IMPLEMENTATION_CONTRACT.json`，写
   `IMPLEMENTATION_AUDIT.json`；任何 FAIL/UNVERIFIED 先挡在这里，不要带着错实现去查下面的
   数据可信度（下面的扰动/稳定性都是在错误实现上做的白工）。
1. 指标异常乐观审查：判别类问题，报告性能 vs 样本量与阳性数是否合理。经验校准：阳性数很少（如 <50）时 AUC/准确率 >0.95 必须主动怀疑；并要求核对是否同时报了 PR-AUC（类别不平衡下 ROC-AUC 会虚高）、灵敏度/特异度是否与混淆矩阵自洽。
2. 泄漏回查：训练/测试是否按个体/孕妇分层；特征是否混入"结果/事后"变量（即把本应预测的最终结果/事后标签当成了输入特征）；归一化/填补/特征选择是否只在训练折上做。查代码确认，不只查报告措辞。
3. 分析单位复核：性能是按"记录"还是按"个体"算？有没有把记录级数字当个体级结论（或反之）？每个用到数字的结论都要能说出单位。标记不一致并给正确口径。
4. 小样本稳定性：阳性极少的分组/类别，波动范围多大（留一或小 bootstrap）；波动过大要求降级为"仅描述/需更多样本"，禁止确定结论。
5. 标签口径：用哪个标签、报告是否一致；多标签（若存在两个口径不同的结果标签）差异是否处理并披露；结论对标签选择是否敏感。
6. 可复现性抽查：结果能否由 code/ 复现（seed 是否固定、随机状态是否记录）；若报告的数字代码里找不到来源，标记。
   若异常或缺失处理会影响主答案，从本题原始数据独立复点关键字段，核对处理前后计数及统计单位。
   对未知编码先核对字段定义及来源。在本项记录实际输入、计数和结论。
7. 创新增量核验：逐个 `status=adopted` 的台账项（含 `kind="contribution"`），按 `measurement.source`
   打开结果文件：定量项核对 `baseline_value / intervention_value / delta` 是否真实存在、单位是否
   一致，定性项核对 `evidence` 是否指到具体结果；baseline 与 intervention 是否只差声明的那一处；
   `passed=false` 的项是否仍 `adopted`
   （是则判 NEEDS_FIX，回 ④ 改 `downgraded`，⑤ 不代改）。
   **主答案护栏（只对 kind=innovation）**：`measurement.primary` 是否真的报了主答案（不是只挑
   次要指标），检查局部护栏版本、尺度、单位与限额；v2 的 `change_value` 按声明的 `mode`
   独立重算，ratio 才可作 `relative`，任意零点量不按原始值算百分比；reference_scale 为差值尺度。
   无局部版本且不含 v2 字段的记录按 `relative_change` 核对；未知版本和缺失的新字段不降级。
   核对 `guard_passed` 是否自洽；`guard_passed=false` 时是否有 `independent_evidence`，该证据是否
   独立于本模型（实验/文献/题面给定值/多模型一致/解析极限）。
   主答案大幅偏离又拿不出独立证据 → 不是“创新”，按模型没闭合判 NEEDS_FIX（回 ④/②），
   不能只改措辞放行。
   **contribution（关键处理）**：不要求 `primary_guard`；核对 ① `baseline_is_naive` 写的朴素基线
   是否真的错/不完整（不是把主模型当基线）；② `contribution_evidence` 与 `measurement.source`
   是否支持“贡献成立”（一致性残差/干物质漂移/判据差值）；③ 建模报告（若已有论文草稿则一并看）
   是否只把它写成“模型特点与关键处理”，没有包装成性能创新；论文最终措辞由 ⑨/⑫ 把关。
   做不到就判 NEEDS_FIX，不能只改措辞。
   查不到来源、数字对不上、或把失败项继续叫“创新/贡献” → NEEDS_FIX，
   侧车挂 `implementation_fidelity`（回 ④）；若数值真实、只是正文措辞过强 →
   `claim_scope` + `claim`（交 ⑨）。
8. 图数据契约（④ 的责任，本阶段**必须核对**；只核对、不替 ④ 改）。
   **同一个 `implementation_fidelity` 检查项覆盖两类**：第 0 项是代码实现 vs 建模公式；
   本项是 `DATA_MANIFEST.json` 的 claims/structures/fields(unit,roles)/statistics vs
   代码/结果。两类都要过，任一失败都挂
   `implementation_fidelity`（实现类 → 回 ④；图数据层同样回 ④）。
   **这是 ⑤ 的专属 owner 职责（相对 ⑦/⑧；⑦ 只作图，⑧ 只判图）**：`DATA_MANIFEST.json` 的
   claim/statistics/字段/单位/可用编码与 `code/`、`RESULTS_REPORT` 不一致，或 claim 所需的
   字段/网格在 bundle 里根本不存在，都在这里回 ④，不要留到 ⑦/⑧。robustness 依赖的
   κ/敏感性 claim 若盘上已有**能对应当前 run/结果**的 `ROBUSTNESS_REPORT.md`（返修轮）也要
   在这里对，对不上当前版本就只当线索、交 ⑥ 判；首轮没有该报告时由 ⑥ 的图数据契约检查兜底。
   先对 ④ 的命题表跑 `python skills/research-figures/director/check_claim_quality.py --claims reports/CLAIMS.json`。
   命题硬问题回 ④ 修生成源，⑤ 只判；不需要 ⑦ 的 figure_map。驱动也会独立跑这条检查。
   再跑 `python skills/research-figures/data-figures/scripts/figure_lock.py verify --root . --no-meta`
   与 `python skills/research-figures/data-figures/scripts/check_spec_claims.py --root . --stage audit`。
   `figure_lock` 的 `[lock:data]` 是 ④ 的锁内契约（`--no-meta`：meta/manifest 是 ⑦ 的渲染
   产物，上一轮的值不算 ④ 的错）；`[lock:advisory]` 不拦链。`[lock:contract]` 若只是 spec
   自己改错（spec 是 ⑦ 的），记给 ⑦/⑧；若 manifest 的 claim/statistics/字段/可用编码与锁
   不一致，那是数据契约，回 ④。
   例外：若 `[lock:contract]` 只说「`有 figures/data/ 产物但没有 lock`」而**没有对应的
   `figures/DATA_MANIFEST.json` 条目**，该 bundle 可能由 ⑦ 的主图渲染器直接读取（首轮 ⑤ 时
   `figures/make_figures.py` 还没生成），不判 ④ 失败；**有 manifest 条目却没有 lock** 才是硬失败。
   `check_spec_claims` 有 manifest 时查 `DATA_MANIFEST.json` 的 claims/structures/
   fields.roles/statistics 与 `reports/CLAIMS.json`、lock 是否一致：claim statement 里 p 值
   不能混用两个口径；「第 1 名/名次」必须说明是 π 名次还是交付 AggRank；`structures` 只能引用
   bundle 里真实存在的字段；manifest/CLAIMS/lock 三处的 claim 集合逐字相同；manifest 里出现
   `panels`/`recipe`/`supported_encodings` 等视觉键即判失败。
   **机械检查之外必须做数据充分性 + 语义对照**：每条 claim 的 statement、字段单位、
   `statistics.unit` 要与 `code/` 里生成该字段的实际表达式
   （通常在 `code/figures_data.py`）、`reports/RESULTS_REPORT.md` 里同名图数据口径（如 FIG-06）
   对一遍；并逐条确认 claim 需要的数组确实在 `figures/data/<id>.npz` 里（字段名/shape/dtype
   与 manifest 一致，不是只有名字、没有数据）。claim 说要画响应面/场/配对差，而 bundle
   只有轨迹或缺少第二维网格 → **NEEDS_FIX，回 ④ 补数据并重签 lock**，不能留给 ⑦ 去“想办法画”。
   `figures/<id>.meta.json` 的 caption 只在它存在且能对应当前 bundle 时作旁证；量名或分母
   不一致（例如 manifest 写「列级删失率」，代码算「每列最小值细胞占比」，caption 写
   「不是删失率」）→ **NEEDS_FIX，回 ④**。manifest/lock/spec 三处一起写错时
   `check_spec_claims` 会 PASS，不能只靠它。
   权威顺序：**代码实际表达式 + 结果报告里的数值/复算结果 > manifest/lock/spec > meta.caption**；
   报告里的口径措辞不作数（措辞与代码冲突时以代码计算为准）。若代码本身与题意/
   结果报告数值不符，回 ④ 修代码并重算，不能让 manifest 迁就错误代码。meta 是 ⑦ 的产物，
   可能是上一轮遗留的版本；先确认它对应当前 bundle，不能拿旧 meta 反过来判当前 manifest 错。
   若代码/结果经题意核对无误、且 manifest 与代码/结果一致，只有当前 meta caption 相反，
   这是 ⑦ 的图注登记问题，在报告里标给 ⑦/⑧，不要回 ④。若代码/结果经题意核对无误、且
   manifest 与代码/结果一致，但 `figures/source_data/<id>__<panel>.csv` 表头或
   `figures/make_figures.py` 的硬编码轴题仍是旧词，这是 ⑦ 的交付文字问题，记给 ⑦/⑧，也不回 ④。
   **只有 manifest/代码/结果之间的量名、分母或数据充分性不一致才走下面的回 ④ 路径；
   meta-only 或 ⑦ 硬编码旧词不算 ④ 的失败。**
   失败 → **NEEDS_FIX，侧车挂 `implementation_fidelity`，回 ④ 重出 manifest + lock**；
   若根因在代码/数值，回 ④ 先修代码并重算，不能只改 manifest 文字。
   不要在 ⑤ 改 manifest/spec，也不要等到 ⑧ 图门禁。⑧ 若把 `data_integrity` 转回 ⑤（它在
   ⑧ 才暴露的漏检），按同一套判据复核并交 ④，不要再往后推。
   这是 ⑤ 的**必做**检查，不是可选建议；它不取代 ④ 交付前的同一检查。

## 执行方式

1. 先落骨架（§六·6.1）：开工第一步就写 `RESULT_AUDIT_REPORT.md`、`.verdict.json` 与
   `IMPLEMENTATION_AUDIT.json` 的占位（`status=UNVERIFIED`/`entries: {}`），**不要等审完再写**。
   复算脚本极容易吃光整段时间；产物留到最后写，一旦跑到没气现场就是一片空白——驱动只报
   「阶段未成功完成：failed」，读不出任何结论。骨架是占位不是结论，每审完一项必须回填。
2. **先做实现保真**：按上节逐条独立复推，写满 `IMPLEMENTATION_AUDIT.json`；有 FAIL 就先按
   target 回 ④/②，不要继续把下面的数据审计做完（错误实现上的数据审计是白工）。
3. 按审计项逐项读报告 + 查对应代码/结果文件核对（不只看报告措辞）。
4. 对可疑点做小脚本复核（如重新分层 CV、算 PR-AUC、查特征列）——审计要落到代码与数字，不是感觉。脚本要几分钟内跑得完：本阶段是门禁，核心产物是报告、`IMPLEMENTATION_AUDIT.json` 与侧车，复算有替代品（审不动就如实写"待核实"，别把时间全烧在自己的脚本上）。
5. 汇总定稿 `RESULT_AUDIT_REPORT.md`；跑
   `python lib/web/check_implementation_contract.py --stage audit --probe-plan`。
6. 把第 7 项的结论写到**独立文件** `reports/INNOVATION_AUDIT.json`（不要改台账）：
   ```json
   {"schema_version": 1,
    "items": {"INN-1": {"verdict": "PASS",
                        "evidence": "按 measurement.source（results/innovation_checks.json）复算，两列与代码输出一致"}}}
   ```
   `verdict` 只能是 `PASS / FAIL / REVISE / UNVERIFIED`。**非 PASS 时不要改台账**：
   ⑤ 是门禁，台账是它的输入；门禁改自己的输入会被驱动判成“执行期间输入变更”。
   非 PASS 由本阶段的门禁裁决写进 `RESULT_AUDIT_REPORT.verdict.json`，路由回 ④/②；
   设计台账的 `status=downgraded` 只有 ② 能按回执修改；④ 的降级只写
   `INNOVATION_MEASUREMENT.json` 的 sidecar，不改设计台账。
   收尾跑 `python lib/web/check_innovation.py --stage audit`（该命令允许审计文件里出现
   FAIL/REVISE；它只校验格式，不替门禁做裁决）。

### 审计面板（3–4 个子 agent，按维度拆）

审计项多、彼此独立时（≥3 项且证据源不同），用 Agent 工具并行 3–4 个子 agent，每个只盯一组。
**实现保真必须单独一个子 agent**：它要做独立复推，不能和“指标是否乐观/是否泄漏”混在同一个
上下文里；混在一起最容易变成“看了 ④ 的 evidence 觉得对”而不是自己重算。
开工先按 `../_references/stage_discipline.md` 八建 `.fma_panel_lock`，收齐后删锁再写报告/裁决。

| 子 agent | 只负责 |
|---|---|
| `audit-implementation` | 审计项 0（实现保真）：逐条独立复推契约，写 `_tmp/audit_impl_<id>.py` 证据；不采信 ④ 的 passed |
| `audit-metrics` | 审计项 1（指标异常乐观）、3（分析单位）、4（小样本稳定性） |
| `audit-leakage` | 审计项 2（泄漏回查）、5（标签口径）、特征时序 |
| `audit-repro` | 审计项 6（可复现性）、同一数字多处不一致、代码里找不到来源的数字 |

硬规则：

- 子 agent 只写 `_tmp/audit_panel/<lens>.md`：每条给 `PASS/FAIL + 证据（文件:行/数字）+ 修法`；
  **不得**改 `code/`、`results/`、`figures/data`，**不得**写 `RESULT_AUDIT_REPORT.md` / `.verdict.json`；
- 主 agent 收齐后抽查关键证据（几分钟内跑得完的短脚本），再写报告与唯一裁决；
- `audit-implementation` 必须返回**每条契约项**的 `verdict/target/evidence/independent_probe`；
  缺项或只写“与代码一致”不算复核，主 agent 要自己补跑或判 UNVERIFIED；
- 任一维度 FAIL 且有具体证据 → 整题 NEEDS_FIX/REVISE_CLAIM，写清是哪一维、卡在哪一条；
- 审计项不足 3 项、证据源单一，或子 agent 不可用 → 主 agent 顺序审，不要为并行而拆。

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
