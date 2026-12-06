# 问题契约、实现保真契约与方法实现说明

## 问题契约（通用，必交）

除了实现保真契约，还要从 `ANALYSIS_MODELING_REPORT.md` 提取**本题的产物语义**，写
`reports/PROBLEM_CONTRACT.json`。它只放数据，不放检查逻辑：

- `coordinates`：结果表的坐标系（physical/material/index）、符号、换算、定义域、表头/表注要求；
- `events`：事件阈值、bracket、细化步长、输出网格、论文必须出现的步长词；
- `delivery`：交付窗口、行数、全程序列、模型覆盖范围。长表被明确要求逐实体交付时，用 `entity_coverage` 核对实际对象 ID；
- `claims`：会进论文的指标 id、单位、绝对/相对、精度、误差依据；
- `benchmarks`：外部参考值、来源、口径与容差；
- `red_team`：针对每条 claim 的攻击、证据与裁决（survived/refuted/open）；
- `physical`：守恒/边界/热力学/非负等可求值约束（`expr` + `inputs`）；
- `figures`：关键面板的字段绑定、轴标题、空间剖面横轴、可加量不得画百分比。

不适用的家族写 `[]`，不能整份缺省；`model_anchor.quote` 必须逐字指向建模报告。
英文模板还要给论文侧锚点补 `_en` 字段：`paper_tokens_en`、`paper_required_tokens_en`、
`paper_forbidden_patterns_en`、`paper_caption_contains_en`；没有 `_en` 时英文稿只核对
数字/单位/符号等语言中立锚点，中文语义词不会硬套到英文论文上。
新契约用 `schema_version=2`，按题面显式声明可执行坐标 `transform`、交付 `time_grid` 和逐时刻 `domain_by_time`；未声明项不当作已验证。时间轴用途与网格类型分开写，`strict` 默认关闭，只对题目要求的交付网格启用；图的 `unit/xlabel_equals` 与实际绑定、来源单位和轴标题一致。兼容与迁移规则见 `docs/PROBLEM_CONTRACT.md`。
写完运行：

```bash
python -m lib.problem_contract --root . --stage code
```

有 hard 问题先修结果或契约；检查器不会替你判断物理/建模是否正确，只核对声明与产物是否一致。
字段与示例见 `docs/PROBLEM_CONTRACT.md`。换题只改这份 JSON，不改 `lib/problem_contract/`。

## 实现保真契约（必交）

⑤ 现在负责“代码实现是否等于建模报告的中心公式/选择规则”。它要逐条独立复核，所以本阶段必须先把**可核对的契约**交出来；否则 ⑤ 只能读散文，会漏掉“代码算的是另一个量”的错。

1. 从 `reports/ANALYSIS_MODELING_REPORT.md` 提取**会进论文、且代码可能悄悄实现错**的中心公式/选择规则，写 `reports/IMPLEMENTATION_CONTRACT.json`：

```json
{"schema_version": 1,
 "entries": [{
   "id": "Q3-OT-MAP",
   "problem": "Q3",
   "label": "高斯 OT 映射",
   "statement": "A=...，T(z)=mu_t+A(z-mu_S)",
   "invariant": "A Sigma_S A^T = Sigma_t",
   "check_kind": "identity",
   "tolerance": 1e-8,
   "model_anchor": {"file": "reports/ANALYSIS_MODELING_REPORT.md",
                    "quote": "建模报告里逐字存在的该公式原文"}
 }]}
```

- 每问至少登记一条中心公式或规则。直接决定主答案的契约项标 `strength: "primary"`，
  支撑主要结论的强声明标 `"strong"`。辅助条目可标 `"supporting"` 或省略此字段。
  ⑤ 对声明为 `primary` 或 `strong` 且待认证的契约项执行独立短探针。
- `check_kind`：`identity`（矩阵/向量恒等式）、`selection_min`（Top-k = 指标最小的 k 个，含并列规则）、
  `space`（λ 插值/变换所在空间）、`scope`（阈值/拟合/统计口径的作用域）、`equation`/`inequality`、
  `threshold_backsub`（推荐方案/门槛回代硬约束自洽）、`ranking_consistency`（排序/Top-k 选型与目标分值一致）、
  `custom`。`identity/selection_min/equation/inequality` 必须给正数 `tolerance`。
  探针要按类型给出**可复核的实际值**，不是只打印 `True`：

  | check_kind | 探针至少证明 |
  |---|---|
  | `identity` | 两侧独立构造后的相对残差；OT 映射要验 `A Σ_S A^T = Σ_t`（目标协方差），不是逆映射 |
  | `selection_min` | 代码选出的 k 元集 == 该维穷举最小的 k 元集；并列规则按契约写死（如 π 降序、名称） |
  | `space` | λ=0 恒等、λ=1 完整变换，且中间 λ 的插值空间与声明一致（latent vs 浓度） |
  | `scope` | 阈值/拟合/统计口径实际在哪个集合上算（全量/折内/训练/测试）；与契约声明一致 |
  | `equation`/`inequality` | 两边独立重算的数值与残差/界；给出容差内/外的实际数 |
  | `threshold_backsub` | 将推荐方案/门槛标量代回全部硬约束表达式，确认无违约项并输出残差余量 |
  | `ranking_consistency` | 按目标函数方向重排候选集合，确认推荐方案名次/Top-k 选型与分值单调一致 |
- `model_anchor.quote` 必须是建模报告里**逐字存在**的原文；报告改写后契约锚点要同步更新。
- **协议量必须全登记**：设计里每个依赖数据拟合/选择的量（系数与权重、正则/平滑/超参数、阈值、
  特征集、插补/归一化统计量、模型选择与停止规则）都要在对应契约项的 `statement`/`invariant`
  写明，并写清拟合集合（全量/训练/留出/折内）。这些量可以并入该条中心规则的同一句，不必为每个
  中间量单开契约；只登记最终公式、不登记选择量，⑤ 会按 `contract_gap` 退回。
- **重采样内重估**：留出/CV/bootstrap 的重拟合必须在该 split 的训练掩膜内重新估计上述每一个量，
  不得复用全量值；`IMPLEMENTATION_EVIDENCE.json` 要落每个 split 的实际值/记录，不能只写
  “已重拟合”。设计要求了但代码做不到 → HANDBACK ②，不要用“看起来等价”的写法跳过。
- 公式在代码里实现不出来、或与题面/设计矛盾 → 写 `reports/HANDBACK_REQUEST.md` 回 `analysis`，
  **不要**用一个“看起来像”的公式糊过去（这正是 ⑩ 之前漏掉 Q3 反向 OT 的那类错）。

2. 实现后写 `reports/IMPLEMENTATION_EVIDENCE.json`：

```json
{"schema_version": 1, "stage": "code", "code_fingerprint": "<驱动注入的 code/ 指纹>",
 "entries": {
   "Q3-OT-MAP": {
     "code_anchor": {"file": "code/q3.py", "symbol": "gaussian_ot"},
     "probe": "code/verify_implementation.py",
     "passed": true,
     "evidence": "code/verify_implementation.py: ||A Sigma_S A^T - Sigma_t||_F/||Sigma_t||_F=1.1e-13",
     "tolerance": 1e-8
   }}}
```

- `probe` 放 `code/verify_implementation.py`（或分问的 `code/verify_*.py`），必须能在**当前 code/** 上重跑
  （交付代码是平铺裸 import：探针里先 `sys.path.insert(0, "code")`，不要改 code/ 的 import 写法）；
  输出实际残差/集合/端点，不要只打印 `True`。
- `code_fingerprint` 抄驱动注入的 `code/` 指纹（与 `.meta.json` 的 `_code_fp` 同口径，排除 `code/outputs/`）。
  代码改了必须重跑探针并重写本文件；旧指纹会被 ⑤/⑩ 判成“拿旧认证给新代码背书”。
- `passed=false` 就是本轮没修完的代码 bug：先修代码，不要靠把 `evidence` 写成“基本一致”过自检。

3. 收尾跑 `python lib/web/check_implementation_contract.py --stage code` 到 PASS。
   失败项是**代码 bug**，不是措辞问题；⑤ 会独立重跑同样的契约，别指望它采信你的 `passed`。

## 方法实现说明（IMPLEMENTATION_NOTES.json，事实层）

② 的 `reports/METHODS.json` 是模型方法事实；本阶段只回答“代码实际怎么实现”，不做图决策。
逐 `method_id` 写 `reports/IMPLEMENTATION_NOTES.json`：`status` 取
`implemented|equivalent|deviates|not_implemented`，前三种给 `implemented_as` 与 `where`
（如 `code/q1.py:solve`），`not_implemented` 在 `note` 写原因。**不写**
`draw/skip/merge/integrate/figure_id/target/necessity/why_diagram/visual_kind`
等图决策字段。`METHODS.json` 不存在时写空
`notes` + `no_methods_reason`；存在时必须逐条覆盖。schema 与示例见
`../7Route-diagram/references/mechanism-decisions.md`；收尾跑
`python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage code`。
