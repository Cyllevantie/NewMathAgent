# 设计数学与证明义务、裁决侧车与通道纪律

## 设计数学与证明义务（③ 的硬项）

⑩ 默认设计已经由 ③ 认证过；设计层的数学/证明问题必须在进入代码前解决，不能留到论文门禁。对每个会进论文的定理、命题、引理、恒等式、选择规则、阈值或协议，逐条填：

| ID | 设计条目（公式/规则） | 前提 | 推导或反例 | 端点/覆盖/适用范围 | well-defined？ | 可证伪探针 | 判定 |
|---|---|---|---|---|---|---|---|

- **推导/反例**：设计声称的恒等式、端点关系、单调性、最优性、可加性等，必须有等式级推导；找不到证明就主动找反例，不许只写“显然”。
- **端点/覆盖**：箱平均、积分、窗口、留出、分箱等对象，写清起点/终点/覆盖比例；`T` 与 `T_cov` 这类区别必须在设计里定义。
- **协议 well-defined**：凡是“只用/必须/不得/写死”的拟合、选择、重采样、阈值、基线规则，写清数据作用域（全量/训练/留出/折内）和可执行判据；只写在论文里不算。
- **可证伪探针**：每条给出一个能失败的检查（数值恒等、边界反例、留出重估、端点对照）；没有探针的“证明”不算认证。
- 任何一行不通过 → 侧车 `design_proof` failed，`category=task_interpretation`，回 ② 建模设计；不要把设计数学问题留给 ⑩ 的论文措辞。
- 本题确实没有强数学对象时，`design_proof` 标 `not_applicable` 并给实际依据，不能空白。

Web 裁决侧车（content-quality 启用时）：另写 `reports/MODELING_REVIEW_REPORT.verdict.json`（v2；本阶段必查 ID 由驱动注入：task_fidelity/quantifiers/stochastic_semantics/model_assumptions/design_proof）。结构、category 路由与锚点要求见 `docs/CONTENT_QUALITY.md`「问题分类与机器裁决」——**题意/约束/随机过程/实现缺陷即使标 soft 也回 analysis/code，不得写成措辞问题**；必须独立对照 request/problem.md 原文复核量词（所有 vs 至少一个）、覆盖语义（全部面积 vs 发生过一次）、时间基期（固定基期 vs 连乘）。 报告末尾裁决行与 JSON `status` 必须一致；程序校验不通过一律 UNVERIFIED，重试或披露不构成放行。

侧车里只有两条通道，选错通道 = 白写。 先把机制看准（下面三条是机制事实，不是推测）：

1. `issues` 是拦链通道，而且在这个门禁里 `severity` 写什么都等于 `hard`。
   侧车的 `issues` 每条都必须挂 `check_ids`（指向确已 failed 的必查项），而本阶段的五个必查项
   `task_fidelity` / `quantifiers` / `stochastic_semantics` / `model_assumptions` / `design_proof`
   全部在驱动的 `RESULT_CHECK_CATEGORY` 反推表里 —— 于是每条 issue 的 `category` 都会被反推成
   实质类（`task_interpretation` / `constraint_model` / `stochastic_model`），`severity` 一律 `hard`。
   写 `severity: "soft"` 或 `"info"` 完全不起作用，只是把「自认为它不重」写进去了而已。
   （本阶段是七个门禁里唯一所有必查项都被锁死的；别的门禁有未锁的检查项，soft 才可能作数。）
2. `advisories` 是不拦链通道 —— 这才是不改数值的登记类问题的去处（见下）。
3. 别拿通道当挡箭牌：实质缺陷塞进 `advisories` 就是洗白，驱动会按 category 判它不合规。

哪些进 `issues`、哪些进 `advisories`——判据是缺陷的实质，不是"感觉它重不重"：

| 缺陷的实质 | 去哪 | 后果 |
|---|---|---|
| 判据/约束/量词/随机过程/实现/前提/证明本身的缺陷 | `issues`（category 填实质类） | 拦链 → 退回 analysis 改 |
| 建模报告自身的登记数不符、自述与正文不符、命名前后不一、证据摘录陈旧、编号串位、交叉引用指错、措辞过强 | `advisories` + category `report_wording` | 不拦链，且路由回 ② 建模设计（写那份报告的阶段）—— 下次回退到 ② 时会随回执交给它。预注册协议/判据/阈值/选择规则与代码不符除外：那类是 `implementation` → ④ |
| 论文侧（写成稿之后的）措辞/版式/图 | `advisories` + category `claim` / `presentation` / `diagram` | 不拦链，分别转给 write / format / drawio |

报告层 vs 论文侧别填混：建议说的是建模报告（`reports/ANALYSIS_MODELING_REPORT.md`）里的话
→ `report_wording`（回 analysis，那句错话才真的被改掉）；说的是论文（`paper/`）里的话
→ `claim`/`presentation`。填错方向的代价：拿 `claim` 送它去 write，而 write 不改编报告 ⇒
报告里那句错话留着，下一轮门禁重新记一遍。

写 `advisories` 的要求（两条驱动都在校验，不合规整份裁决判 `verdict_malformed`）：

```json
{"id": "adv-xxx", "category": "presentation",
 "evidence": "§17.5(r) 要点③ 写『逐位一致』，而脚本 stdout 打印 `⇒ 一致 ? False`",
 "fix": "把该句改为…",
 "why_not_blocking": "只动 §17.5(r) 的一句自述措辞，不改任何数值、方程、判据或交付件"}
```

- `category` 只能是 `claim` / `presentation` / `diagram` / `report_wording`（这条守卫与 `12Rubric-final` 的轻微项同源）。
- `why_not_blocking` 必填：一句话说清"为什么不影响交付"（哪个数值/方程/判据不会变）。
  写不出来，说明它其实是实质缺陷 —— 那就该进 `issues`。

代价：把登记/自述类塞进 `issues`（哪怕它自己在
evidence 里写着「本身不构成回退理由」），会被升成 must 拦链 —— 真正该拦的只有一条，
白拖一轮。"捎带"这类项时，走 `advisories` 才是捎带；
塞进 `issues` 是把它升级成拦链项。
