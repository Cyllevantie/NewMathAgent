# 实现保真与结果层数学一致性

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
