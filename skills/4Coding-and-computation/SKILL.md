---
name: 4Coding-and-computation
description: "数学建模编程实现与数据交付阶段。根据 ANALYSIS_MODELING_REPORT.md 编写可复现代码、运行求解、验证约束、输出 RESULTS_REPORT.md，交付中心公式/规则的实现契约与自检证据（IMPLEMENTATION_CONTRACT/EVIDENCE）、方法实现差异（IMPLEMENTATION_NOTES），并把每张数据图的只读数据包、数据清单（DATA_MANIFEST）与 figure lock 交给 7Route-diagram 选择视觉编码并渲染。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 编程实现与数据交付

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、二（缩比预估）、三（分段落盘）、四（方法标记）、五（返修只动清单内）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

本 skill 承接 `2Modeling-design`。目标是把 `reports/ANALYSIS_MODELING_REPORT.md` 里的模型和算法落实为可复现程序，跑出可信结果，并交付数据型图表所需的只读数据包/清单/锁（成品图由 `7Route-diagram` 渲染）。

## 代码风格：注释简洁，不写装饰横幅

参考 EasyRead / MathModelAgent 的写法：**注释是给维护者解释“为什么”，不是事故复盘，也不是代码复述。**

```python
# ❌ 不要这种
# --------------------------------------------------------------------------- #
# 数据质量
# --------------------------------------------------------------------------- #
# 20xx-xx 之前这里出过事故：……（十行长文）
```

```python
# ✅ 这样即可
# 缺失率按列统计：后续插补只对缺失列启用，避免把全空列当异常。
```

- **文件头**只写 1–2 行模块用途；**函数/类 docstring** 1–3 行，说明输入输出与口径；
  只有非显然时才加一行 `why`。不写 ASCII art、不写长篇设计说明。
- 行内注释只写 **为什么 / 单位 / 口径 / 坑**，不复述代码。
- **禁止装饰性横幅**：`# =====`、`# ****`、`# ---- 标题 ----`、`/** ... **/` 大块框；
  不要每个函数/每段都加装饰分割线。
- **代码里不留历史复盘**：日期戳、版本对比、往事经过放 `docs/` 或阶段报告；
  代码里只留一句可执行的“这里必须 X，否则 Y”。
- 返修时只改判词点名处，**不要为了统一风格重写整份代码**；历史文件里的旧横幅在本轮改动到的文件内顺手清理。
- 收尾自查（至少对本轮新写/改动的文件）：
  `python skills/4Coding-and-computation/scripts/check_comment_style.py --root . --strict --files code/q1.py code/q2.py`
  的 issues 必须为 0；不传 `--files` 会扫整个 `code/`（用于集中清理历史横幅，
  未改到的历史文件可以留到下次返修）。

### 注释语言随模板

- 先看 `runtime/effective_profile.json` 的 `language`（或模板 id 前缀）：`zh` 用中文，
  `en` 用英文。
- 英文模板（APMCM / MCM）的模块/函数 docstring、`#` 注释用英文；APMCM 附录会把
  `code/**/*.py` 直接排进 PDF，中文注释在英文模板里会缺字。会出现在论文/附录里的
  `print`、表头、标签字符串也优先用英文；内部数据键可保留原样。APMCM 收尾检查要扫
  整个 `code/`（不要用 `--files` 只查本轮改动），因为附录收的是全部源码。
- 中文模板（CUMCM）继续用中文。
- 只换自然语言，变量名、输出字段、报告字段和代码逻辑不因注释语言改变。

## 平铺提交件兼容：可选工具必须自降级

提交包是**平铺**的：只带 `code/*.py`（及少量结果/数据），**不带** `skills/`、`lib/`、
`config/`。所以代码不能硬依赖项目里才有的工具。特别是图数据层 `figures_data.py`：
它用 `studio.save_data` / `studio.context`，而 `studio` 又依赖 `lib.visualization`、
`resolve_context` 和 `config/visualization.json` —— 这些都不会进提交包。

写这类**可选工具脚本**时必须自降级，不要伪造一个假 studio，也不要把项目工具塞进包：

```python
try:
    import studio
except ImportError:
    studio = None

def main():
    root = core.find_root()[0]
    if studio is None or not (root / "config" / "visualization.json").is_file():
        return 0          # 静默跳过：数值结果不受影响
    ctx = studio.context(root)
    ...
```

- `run_all.py` 对 `figures_data` 的调用本来就在 `try/except ImportError` 里，可选；
- 数值主链 q1/q2/q3/t0 不依赖 `studio`，跳过图数据层不影响结果；
- 不要为此打印一整段“缺少什么、为什么跳过”的说明，也不要生成假模块占位；
- 如果题目要求提交后还能重建图数据层，那才需要把依赖作为**显式支撑件**打包，
  否则默认按上面的自降级处理。

## 提交包运行不得写 `__pycache__`

提交件根目录是白名单：`python run_all.py` 在包内导入 `core` / `t0` / `q1` … 时
会生成 `__pycache__/`，随后 `lib.delivery check` 会判“根目录出现不该提交的东西”。
生成的 `run_all.py`（以及用户会直接运行的 `figures_data.py` / `validate_results.py` /
`innovation.py`）必须在使用项目模块**之前**关掉字节码写入：

```python
import sys
sys.dont_write_bytecode = True   # 提交包在用户目录运行，不许留下 __pycache__
```

- 不要把 `__pycache__` 当成可提交的“辅助文件”；
- 包内 `其余文件/辅助脚本/` 也会生成缓存，delivery 检查现在会扫嵌套目录；
- 运行说明可同时建议 `PYTHONDONTWRITEBYTECODE=1`，但代码里的这一行才是硬保证。

## 结构化数值与独立校验

普通结果用 `python -m lib.result_contract build` 登记数值，并用 `validate` 独立校验；主结论或强声明需要运行事实时，按 `docs/RESULT_CONTRACT.md` 的 `experiment` 协议用 `execute` 运行生产与共同评估器，保留基线与候选的独立路径。只声明实验设计，由运行器生成实际参数、分区、时间与评估证据；在既有 CLAIMS/manifest/结果报告中引用 `registry.execution`。

按已审的主交付逐一回指当前成品路径或面板/字段。在 `RESULTS_REPORT.md` 就近写出实际成品形式、已覆盖对象和仍成立的条件。只有源数据或代表样例时明确记下完成范围，供⑦补齐实际图件形态。比较结果分别交实际变化项、基准/候选的独立验证来源和同信息预算的评估结果。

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

## 计算后端：CPU 串行 / CPU 并行 / GPU（先量测再选）

> 详细规则与代码模板见 `references/compute-backends.md`；开工先跑
> `python skills/4Coding-and-computation/scripts/detect_compute.py --problem <形态> --batch <规模>`。
> 它只探测 CPU/内存/GPU 与 `torch/cupy/jax` 是否真的可用，不安装、不启动训练。

- **1D 径向 PDE / 三对角时间推进**：CPU 串行。GPU 的 kernel 启动、小数组和顺序依赖
  会让它更慢；A 题主流程十几分钟，不要为它引入 GPU。
- **独立实验**（多问、参数扫描、Monte Carlo、PSO 重启、收敛实验）：CPU 多进程
  `ProcessPoolExecutor`，`max_workers` 按逻辑核与**峰值内存**取，不是越多越好；
  2D 轴对称稀疏 LU 默认 ≤3 路（实测 12 路全部 `MemoryError`）。
- **GPU**：只用于大型稠密线性代数/响应面，或批量足够大且目标函数已整体向量化的
  Monte Carlo/PSO；先用 10% 缩比基准测 CPU vs GPU，**≥2×** 才保留 GPU 内核，并必须有 CPU fallback。
  不要为了“用 GPU”预装大型深度学习环境；SciPy/SuperLU 不会自动上 GPU。
- **单一交付写者**：并行 worker 只写 `_tmp/` 或按任务分开的临时结果，主进程最后串行合并、
  写 `code/`/`results/`/`figures/data`；不要多个 worker 同时写正式产物。
- 下面「默认不并行」说的是**方法对照的子 agent**（避免多个写者改 `code/`），
  不是禁止数值程序内部用多进程/GPU。

## 数值方法对照（按需，不默认）

**默认不并行（写正式产物）**：④ 是单一数据源，`code/`、`results/`、`figures/data`
只能有一个写者。返修时的**只读诊断**可以并行，见下文「返修编排」。
只有同时满足下面两条时才开方法对照：

1. ② 选定的数值路线存在 **≥2 个可行离散/求解方案**（如固定网格 vs 材料坐标、半隐式 vs 全隐式、
   Brent vs 二分、直接法 vs 迭代法）；
2. 选择会**显著影响**精度、成本或稳健性，且看论文/报告无法直接定夺。

做法：

- 用 2–3 个子 agent，在 `_tmp/method_bakeoff/<name>/` 各写一个**最小原型**，跑同一个缩比问题、
  同一套指标（误差/收敛阶、耗时/内存、参数与网格扰动下的稳健性）；
- 子 agent **只写 `_tmp/method_bakeoff/`**，不写 `code/`、`results/`、`figures/data`、`*.lock.json`；
- 主 agent 看结果选 1 个，写进 `code/`，在 `RESULTS_REPORT.md` 记一行「方法对照与选择理由」
  （候选、指标、为什么选它）；
- 方法唯一、或对照只会重复教科书的结论 → 直接实现，不要为对照而对照。

独立复算的「影子计算」优先放 ⑤/⑮ 的审计里，不在 ④ 里重复做。

## 创新台账：baseline vs intervention 必须真跑

② 的 `reports/INNOVATION_LEDGER.json` 里每个 `status=adopted` 项都预注册了
`claim / predicted_delta / test / kill_if`。本阶段的任务不是“让 delta 出现”，而是**按预注册的
test 真跑 baseline 与 intervention，把结果如实写进自己的 sidecar**。

1. 读设计台账；对每条 adopted：
   - `baseline` 用 `baseline_id` 对应的基线方案跑一遍；
   - `intervention` 只改该候选声明的那一处（方程/边界/判据/状态量），其余口径、网格、
     时间步、参数、随机种子与 baseline 完全一致；否则 delta 不可归因。
   - 两边都走同一套结果导出与校验；结果文件写到 `results/`，不得只写 `_tmp/`。
   - 题面给 `resultN.xlsx` 模板时，把行数、首末时间、列义与空白规则写进
     `reports/PROBLEM_CONTRACT.json` 的 `delivery`/`coordinates`；⑤/⑮ 按它核对结果文件，
     不另造第二份清单。
   - 对 `kind="contribution"` 的项：`baseline` 用 `baseline_id` 指向的**朴素基线卡**
     （如朴素基线：固定域或简化判据，不把两个相关输入同时当独立量），
     不是主模型；`intervention` 只换那一处闭合/结构/判据。两边同网格/同参数，报 `delta`
     或一致性证据（守恒残差、主指标变化）。**不写 `primary`/`primary_guard`**
     ——contribution 的基线不是主答案，主答案护栏不适用。
2. 在主 agent（单写者）里把实测值写进 **`reports/INNOVATION_MEASUREMENT.json`** 的
   `items[<id>].measurement`（不要改设计台账）：
   ```json
   {"schema_version": 1,
    "items": {"INN-1": {"measurement": {
     "kind": "quantitative",
     "baseline_value": 50.8333,
     "intervention_value": 52.4,
     "delta": 1.5667,
     "delta_unit": "h",
     "relative": 0.0308,
     "source": "results/innovation_checks.json",
     "passed": true,
     "note": "预测 R(t) 最大相对误差 2.1%",
     "primary": {
       "metric": "主指标",
       "baseline_value": 50.8333,
       "intervention_value": 52.4,
       "unit": "h",
       "change_value": 0.0308,
       "guard_passed": true,
       "independent_evidence": ""
     }
   }}}}
   ```
   - **`kind=innovation` 必须同时报主答案**（`primary`）：baseline 与 intervention 下同一个
     主答案的值、单位、按护栏口径计算的变化与是否通过。不能只报一个对创新有利的次要指标。
   - `delta` 必须等于 `intervention_value - baseline_value`（同一单位）。局部 v2 护栏的
     `primary.change_value` 按 `absolute`、`relative` 或 `task_reference` 重算；两端值与限额使用
     护栏声明的单位。比例比较遇零或声明的近零基线时，交回修改尺度，不截断分母。
     具体字段与版本兼容见 `skills/2Modeling-design/references/innovation-ledger.md`「主答案护栏」。
     无局部版本且不含 v2 字段的记录继续按 `relative_change` 核对；未知版本或 v2 缺字段不降级。
   - 主答案超出护栏时，`guard_passed=false`，并在 `independent_evidence` 写独立证据
     （实验/文献/题面给定值/多模型一致/解析极限）；**没有证据就不要写 `true`**，
     按“创新不成立/模型没闭合”处理：把该项改 `downgraded`，写清原因。
   - **innovation** 的定性结果（如“证明最大值只在中心/表面”）用 `kind="qualitative"` +
     `evidence` + `passed`，不要硬编一个数；`primary` 仍要写能对照的主答案。
   - **contribution 例外**：不写 `primary`；定量写 `baseline_value / intervention_value /
     delta / delta_unit`，定性写 `evidence`（路径 + 数值/一致性结论）；`source` 与 `passed` 必填。
     校验器对 contribution 走独立分支，不会要求主答案护栏。
   - `source` 必须指向真实结果文件；⑤ 会按它复算。
3. 若 test 失败、测不出，或 **`kind=innovation` 的主答案偏离护栏且没有独立证据**：
   - 在 measurement sidecar 里给该项加 `status="downgraded"` 与 `downgrade_reason`；
     不要改设计台账里的 `status`（那是 ② 的字段）；
   - **不许**改 `predicted_delta` / `test` 去迎合结果，也不许把失败项继续叫“创新”；
   - 负结果可以写进 `RESULTS_REPORT.md` 的“与建模报告的一致性说明”，由 ⑨ 放到局限/讨论。
   - innovation 的主答案偏离不是“更精细”，先查能量/边界/口径是否闭合；没有证据就按失败处理。
4. 在 `RESULTS_REPORT.md` 增一张「创新增量核验」表：
   `ID / kind / baseline / intervention / delta / 单位 / 主答案 baseline / 主答案 intervention /
   主答案相对变化 / 护栏 / 贡献证据 / 来源文件 / 是否通过`。
   - `kind=innovation`：主答案列不能空着——它是判断“创新有没有把模型带偏”的第一证据；
     题定结果表与主结论仍以 baseline 为准，intervention 只作为增量对照并列，除非 ③ 已批准
     “主答案变更 + 独立证据”。
   - `kind=contribution`：主答案/护栏列写“—”，填「贡献证据」列（朴素基线 → 本文处理 →
     差值/残差/判据差）；不要为了凑表硬写一个主答案。
5. 收尾自检：
   ```bash
   python lib/web/check_innovation.py --stage code
   ```

并行/多进程时，worker 只写自己的临时结果；`INNOVATION_MEASUREMENT.json` 与
`RESULTS_REPORT.md` 只由主 agent 串行写，避免多个写者把 `measurement` 覆盖掉。

## 数据图交付协议（与 ⑦ 解耦）

数据图先读 `../research-figures/data-figures/README.md`；二维场/时空过程题读
`references/evidence-derivation.md`：按数据**结构**（grid / series / sweep / models /
groups）把视图一次交齐。本阶段只交**事实与结构**，不交视觉方案：

- `figures/data/<id>.npz`：数组；
- `figures/DATA_MANIFEST.json` v2 条目：`claims` / `structures` / `fields.roles`；
- `figures/<id>.lock.json`：数据锁；
- `reports/CLAIMS.json` v2：每条 claim 的 `claim_type` + `evidence_shape`。

视觉编码、面板、布局、宽高、配色全部由 ⑦ 决定；④ 不写 `recipe`、`panels`、
`supported_encodings`、`layout`、`width_mm`、`height_mm`、`render`、`field_mapping`。
manifest 里出现这些键直接判失败。

`studio.save_data(...)` 的调用口径：

```python
studio.save_data(
    root, "q3_dryfront", arrays,
    claims=["Q3.1"],
    sources=["results/q3.json", "code/q3.py"],
    structures=[{"kind": "event", "field": "C", "level": 0.15,
                 "time": "t", "spatial": "r"}],
    statistics={"interval": {"kind": "none", "method": "不适用"},
                "test": {"kind": "none", "p_values": False},
                "unit": "每条曲线是一个确定性时刻", "paired": False},
    field_roles={"r": ["x", "spatial"], "t": ["y", "time"], "C": ["value"]},
    units={"r": "cm", "t": "h", "C": "kg/kg"},
)
```

manifest 条目示例：

```json
{
  "claims": ["Q3.1"],
  "statistics": {"interval": {}, "test": {}, "unit": "每条曲线是一个确定性时刻", "paired": false},
  "data": {"path": "figures/data/q3_dryfront.npz",
           "fields": {"r": {"unit": "cm", "shape": [81]},
                      "t": {"unit": "h", "shape": [3444]},
                      "C": {"unit": "kg/kg", "shape": [3444, 81]}}},
  "fields": {"r": {"unit": "cm", "shape": [81], "roles": ["x", "spatial"]},
             "t": {"unit": "h", "shape": [3444], "roles": ["y", "time"]},
             "C": {"unit": "kg/kg", "shape": [3444, 81], "roles": ["value"]}},
  "structures": [{"kind": "event", "field": "C", "level": 0.15,
                  "time": "t", "spatial": "r"}],
  "sources": ["results/q3.json", "code/q3.py"]
}
```

- `structures` 说明数据是什么形态；`kind` 取 `grid / series / groups / distribution /
  paired / matrix / ranking / composition / response_surface / geometry / event`。
- `fields.roles` 是字段的语义角色（x/y/value/series/category/group/...）；候选池按
  claim 的用途描述打分，`binder` 才用它匹配模板的 `required_fields`（适配/绑定阶段，
  不是候选池的先验砍池）。
- 同一张图的数组放同一 bundle；算过的状态量都进 bundle（T/C 双场、响应面网格等）。
- **证据图 bundle 字段**：⑦ 若用 `custom:ablation` / `bracket` / `time_budget` /
  `invariance` / `table` / `contrast2x2`，④ 必须在 bundle 里直接交下表字段，不能让 ⑦
  现算或手填：

  | 面板 | bundle 字段 |
  |---|---|
  | `custom:ablation` | `categories`、`values`；可选 `baseline`、`low`、`high` |
  | `custom:bracket` | `levels`、`lower`、`upper`；可选 `feasible` |
  | `custom:time_budget` | `stages`、`durations`；可选 `total`（分段之和必须等于它） |
  | `custom:invariance` | `parameters`、`values`、`baseline`；可选 `flip` |
  | `custom:table` | `columns`、`rows`；可选 `highlight`（0-based 行号）、`align`、`col_widths` |
  | `custom:contrast2x2` | `row_labels`、`col_labels`、`values`；可选 `baseline`、`oracle`、`selected`、`capture`、`direction`（`lower`/`higher`，默认 `lower`） |

  数值来自已有结果数组的切片/汇总，不在图数据层重算模型；标签与表格单元格不要写
  `x=y`（`figure_text_guard` 会拦，用「：」或空格）。

`reports/CLAIMS.json` v2 由 `studio.save_claims(...)` 写：每条至少 `claim_id`、`statement`、
`claim_type`（12 类）、`evidence_shape`、`importance`、`evidence_refs`、`falsifier`。
claim_type 由证据结构定，不由句子语法定（例：Q3.1 单值 vs 上界 = `threshold_event(series)`）。
若计划让⑦引用⑥新跑的稳健性标量，按 `docs/ROBUSTNESS_SOURCES.md` 在 supporting claim
预声明字段和单位，并把正式 CLAIMS 作为本阶段 v2 数据锁的来源。

### 数据图任务清单 `reports/FIGURE_TASKS.md`（本阶段必写）

`reports/FIGURE_TASKS.md` 是**交给 ⑦ 的人读索引**，不是最终图计划；最终
`reports/FIGURE_PLAN.md` 由 ⑦ 渲染完成后写（尺寸、正文/附录、被哪张主图/合成图吸收只有 ⑦ 知道）。
本阶段至少写一张表，一行一个 manifest 条目：

```text
| id | 类型 | claim | bundle | structures | 区间/口径 | 备注 |
```

- `类型`：`main`（该问主图）/`support`（支撑面板）/`schematic`（非数据示意图）。
- `structures`：与 `DATA_MANIFEST.json` 的 `structures` 一致（grid / series / ...）。
- `区间/口径`：区间定义、排除规则、n。
- 动过 `config/visualization.json` 配色时，再加一行「受影响的非数据图资产」，
  逐个列 `.drawio` 名与重画判据（见本文件后面「换了配色」那节）。
- **不要**在任务清单里写最终 `placement`/`absorbed_by`：主图/合成图合并与正文/附录分配由 ⑦
  按实际渲染结果定稿；④ 只声明“这张图画什么、claim 是什么、有哪些可用编码”。

### 独立验证图：有证据就必须出图，不能只放表

每问一张主图，但主图不是全部。这里说的“补图”是**补 bundle + draft**，不是补成品；
④ 不按视觉混排删包。结果报告里已有、但当前只有表格的下列**独立证据**，
如果对应结果已经算出来、且现有 manifest 条目没有覆盖同一 claim，必须补一张独立支撑图：

1. **模型对照 / 消融 / 负控制**：如 `q1_metrics.sensitivity.models`、
   `sensitivity.ablation`、`sensitivity.negative_controls`；
2. **生成评价对照 / TSTR / 负控制**：如 `q3_metrics.tstr`、
   `negative_control_*`、`derived_model_residual_*`；
3. **多参数/多阈值敏感性扫描**：只要 ④ 已经算过，且结论不是主图内一个摘要面板能讲清。

规则：

- 每张只回答**一个独立 claim**；同类证据（多个模型/多个指标/多个扰动档）作为一个
  结构交出去，不要一个指标一个 bundle。**④ 不按图型配额砍包**：数据支撑且 claim 独立
  就先交 bundle，视觉混排由 ⑦ 在选编码/吸收时执行，不在数据层删图。
- 先写 CLAIMS/manifest/bundle，再跑 `check_spec_claims`。图级判重/混排
  （`check_figure_mix`）是 ⑦ 选完视觉编码之后的检查，④ 不在数据层做；④ 只保证
  `structures` / `fields.roles` 与真实数据一致。
- **敏感性/龙卷风类面板优先合并**：同类敏感性/多指标对照
  合并到一个多面板条目；若主图已有敏感性摘要面板，就不要再出同 claim 的支撑图
  （主图合并由 ⑦ 执行，④ 不写主图）；其余敏感性面板的可用编码用 `grouped_bars` /
  `paired_dumbbell` / 配对区间或表，不要按指标/模型拆成多张 `sensitivity_dot` 图。
- 这是**有证据才画**：结果不存在、样本量不足或结论只是描述性时，在 `FIGURE_TASKS.md`
  写「不出图：理由」，不要造数据。

> 例：若 `q1_metrics` 有 `sensitivity.models` / `ablation`，`q3_metrics` 有 `tstr` /
> `negative_control_*`，就各补一张独立验证图；没有这些结果块就不要硬造。
> 这两类图与主图的 claim 不同，能补上「主图 + 验证图」的缺口；
> 不要把它们塞进主图的摘要面板。

成品 PDF/SVG/PNG、`figures/make_figures.py`、`figures/source_data/*`、`figures/<id>.meta.json`
全部由 `7Route-diagram` 渲染和写。**论文主图不由 ④ 规划**：④ 只交 claim（manifest 的
`claim` 与 `reports/FIGURE_TASKS.md`）；`reports/CLAIMS.json` 由 ④ 的
`studio.save_claims` 写（每条 claim 一个命题、`claim_type`、`evidence_refs`、`falsifier`），
⑦ 只读它并写 `reports/figure_map.json`（`figure_level=main|support`、`primary_claim`、
`supporting_claim_ids`、`absorbed_bundles`，面板的 `role`/`atlas`/`fields`/`why`），
再跑 `python skills/research-figures/director/build_specs.py --claims reports/CLAIMS.json --map reports/figure_map.json --out figures/spec` 生成 `figures/spec`，并生成 `reports/panel_plan.json` 与 `reports/VISUAL_REVIEW.md`（⑦ 填具体构图/配色理由；有 scene 面板时骨架自动带 `## 设计检查` 表，改 scene 后用 `--refresh-design` 刷新），主图在
`figures/make_figures.py` 里用 `director/render_panels.py::render_bound`（spec 带 `bundle` + `field_map`）渲染；manifest 里的
支撑条目由 ⑦ 渲染成主图面板、合成图或独立支撑图。几何关系面板可由 ⑦ 直接写
`custom:scene`（对象 + 关系，不写像素），④ 只给 claim/字段；场景文件放
`figures/scenes/`，先跑 `director/check_scene.py`，写法见
`skills/research-figures/director/scenes/README.md`。
图内语言随模板（`reports/FIGURE_CONTEXT.json` 的 `language`；例如 CUMCM 当前模板解析为中文），
构图与图内文字由 ⑦ 按 `research-figures/SKILL.md` 执行；④ 只交 claim 和数据。问数=题目实际问数（不固定四问），每问至少一张主图。

1. 解析模板语言与画布（CUMCM → 中文、160 mm、微软雅黑）：

   ```powershell
   python skills/research-figures/data-figures/scripts/resolve_context.py --write
   ```

2. 写 `reports/CLAIMS.json` v2（`studio.save_claims`）与 `figures/DATA_MANIFEST.json` v2
   （`studio.save_data`）。每条 claim 写 `claim_type` + `evidence_shape`；每个 bundle 写
   `structures` + `fields.roles`。不写任何视觉键。

3. 把**图要用的数组**原样存进 bundle，不在这里做“为了好看”的裁剪/平滑/抽稀；
   claim 引用、数据结构、字段角色、统计口径一次性写进 manifest：

   ```python
   import sys
   sys.path.insert(0, "skills/research-figures/data-figures/scripts")
   import studio
   studio.save_claims(".", [
       {"claim_id": "Q3.1",
        "statement": "目标量由表面推进到中心，表面与中心达到阈值相差约 T。",
        "claim_type": "threshold_event", "evidence_shape": "series",
        "section": "Q3", "importance": "primary",
        "evidence_refs": [{"bundle": "q3_front", "structure": "series",
                           "fields": {"x": "t", "series": "front"}}],
        "falsifier": "若设定时间窗内前沿没有推进到中心，则 claim 不成立。"},
   ])
   studio.save_data(
       ".", "q3_dryfront", {"r": r, "t": t, "C": C},
       claims=["Q3.1"],
       sources=["results/q3.json", "code/q3.py"],
       structures=[{"kind": "grid", "x": "r", "y": "t", "value": "C"}],
       statistics={"interval": {"kind": "none", "method": "不适用"},
                   "test": {"kind": "none", "p_values": False},
                   "unit": "每条曲线是一个确定性模拟时刻", "paired": False},
       field_roles={"r": ["x", "spatial"], "t": ["y", "time"], "C": ["value"]},
       units={"r": "cm", "t": "h", "C": "kg/kg"},
   )
   ```

   字段名就是 ⑦ 能用的名字；`field_roles` 决定模板匹配，`structures` 决定候选池。
   只作坐标/索引、不作为绘图目标的序列标 `auxiliary`（如半径列、时间列本身）；
   渲染器不会把它当目标 series。同一张图的所有数组放同一个 bundle，不要跨文件引用。
   **算过的状态量都要进 bundle**：一个问同时解了状态量 A 和 B，就同时存
   `A_field`/`B_field`（含对应的坐标/时间），哪怕本轮只想画 B。只存 B 会让 ⑦
   永远画不出 A/B 双场对照或 3D 响应面，事后为补一个字段回 ④ 重出 bundle + lock 很贵。

4. 交付前跑数据锁、**claim/statistics 与命题质量自检**：

   ```powershell
   python skills/research-figures/data-figures/scripts/figure_lock.py verify --root . --no-meta
   python skills/research-figures/data-figures/scripts/check_spec_claims.py --root . --stage code
   python skills/research-figures/director/check_claim_quality.py --claims reports/CLAIMS.json
   ```

   `check_claim_quality` 只读本阶段的 CLAIMS，无须等 ⑦ 的 figure_map。每个 claim 只写一个
   可证伪的命题，多项独立结论拆开并分别绑证据。修生成源并重新导出；只换标点不能补证据。
   `figure_lock` 应 PASS（旧图迁移期的 `[lock:advisory]` 不算失败）。**必须加 `--no-meta`**：
   `figures/<id>.meta.json` 与 `figures/manifest.json` 的 claim 是 ⑦ 的渲染产物，④ 改了
   claim 后它们仍写着上一轮的值；带 meta 的默认校验留给 ⑦/⑧/⑮。
   例外：若 `[lock:contract]` 只说「`有 figures/data/ 产物但没有 lock`」而**没有对应的
   `figures/DATA_MANIFEST.json` 条目**，这是可能由主图渲染器直接读取的 bundle
   （`figures/make_figures.py` 还没生成时验锁认不出来），不要硬给它编一个条目；**有 manifest 条目却没有 lock** 才是
   ④ 的硬失败。
   **不要**在这里跑 `python -m lib.visualization audit` —— 那是 ⑦ 渲染完之后的检查；
   ④ 交完数据层就结束。

   `check_spec_claims` 是 ④ 的图契约主闸（⑤ 会独立复核，但只判、不替 ④ 改；⑧ 只判图）。
   有 `DATA_MANIFEST.json` 时它查 manifest；旧工作区才回退查 spec。查的是 ⑦ 只能照抄、
   ⑤ 只判不改的事实字段：

   - claim statement 里的 p 值必须在 `statistics.test` 登记，且**一个 claim 不能混用两个 p 口径**
     （例如 226 单列 `p=0.411` 与 73 细胞 `p=0.344` 只能二选一，或分开写清作用域）；
   - `statistics.unit` 必须写出观测单位；多面板图由 ⑦ 决定面板，④ 在 claim 里写清口径
     （需要分面板粒度时用 `statistics.panel_units`，键是数据层可核对的口径名）；
   - claim 写「第 1 名 / 名次」时，必须说明是 **π 名次**还是交付 **AggRank**；
   - `manifest.claims` 里的每个 id 必须在 `reports/CLAIMS.json` 中存在；claim 的
     `claim_type` / `evidence_shape` 必须在 `config/figure_contract.json` 的词表里；
   - `structures` 只能引用 bundle 里真实存在的字段；`fields` 必须覆盖全部 bundle 字段并带
     `roles`；manifest 里出现 `panels` / `recipe` / `supported_encodings` / `layout` /
     宽高 / `render` / `field_mapping` 任一视觉键即判失败；
   - **派生量口径自检**：每个 claim 的 statement、字段单位、`statistics.unit` 必须写出实际
     计算量（分子、分母、变换、统计量）。凡写「率 / 比例 / 占比 / 均值」等词，先在 `code/`
     里找到生成该字段的表达式（通常在 `code/figures_data.py`），逐字对照；
     **manifest/CLAIMS/lock 三处一致不等于正确** —— 三处一起把「每列最小值细胞占比」写成
     「列级删失率」时，机械检查会 PASS，但图与代码/结果是矛盾的。**代码实际表达式 + 结果
     报告里的数值/复算结果是事实基准；报告里的口径措辞不作数（措辞与代码冲突时以代码计算
     为准）。若代码本身与题意不符，先修代码并重算，不能把错误代码固化成 manifest。**
     `figures/<id>.meta.json` 是 ⑦ 的产物，只作旁证：它若与 manifest 相反，先确认它对应当前
     bundle（不是上一轮的旧 meta），再按事实基准修 manifest、重签 lock；不要反过来改 meta
     或让 ⑦ 改锁内语义。**若代码/结果经题意核对无误、且与 manifest 一致，只有当前 meta
     caption 相反，才判为 meta-only 错：meta 归 ⑦，不要为对齐它改 manifest，在
     `FIGURE_TASKS.md` 标给 ⑦ 修 caption。** 不要等 ⑤ 的图数据契约复核才发现。

   失败就在本阶段修 manifest/CLAIMS/statistics 并重签 lock（`studio.save_data` 会一起
   重签），同时同步 `reports/RESULTS_REPORT.md` 里同名图数据口径（如 FIG-06）；
   **返修重跑时读当前 `gate_decision` 的全部 issues（含 soft），并回溯 ⑤/⑥ 回执里指向
   `figures/DATA_MANIFEST.json` / claim / 统计口径的 AUD/ADV；不要只修 hard。** 能在数据层
   一次改完的全部清掉再交 ⑦/⑧，否则 ⑧ 会再挖出下一层，形成 8→4 循环。
   **若根因是代码/数值，先修代码并重算，再重签 manifest/lock**，不要只改文字。
   若改了字段/量的单位或口径，在 `reports/FIGURE_TASKS.md` 里点名 ⑦：
   `figures/make_figures.py` 的 xlabel/ylabel 与 `source_data/<id>__<panel>.csv`
   表头必须同步改；只重跑渲染不会自动把旧词换掉。
   **不要交给 ⑦，也不要等到 ⑧**。这条规则的教训：⑦ 只能改图面，改不了锁内 claim；⑤ 会
   独立复核图契约（必做项），但它只判、不替你改；如果 ④ 不自检，问题会经 ⑤ 再回到 ④，
   返修链会被拉长。

**边界**：manifest/CLAIMS 里的 claim/数值/统计口径/字段/结构属于本阶段；⑦ 决定视觉编码、
面板、布局、配色、宽高与 caption 文字，不能改 claim、统计口径、字段集合或 bundle。若数据本身
撑不起某类图（没有配对 ID、没有真实区间、没有响应面网格），在本阶段就把该限制写进 claim 的
`falsifier`/统计口径或不要立这条 claim；⑦ 不写 HANDBACK：缺字段/数据时停止渲染并在
`DRAWIO_REPORT.md` 记账，由 ⑧/⑤ 按数据路由处理，不直接回 ④。

## 数学建模规范参考

如需领域判断，读取 `../_references/math_modeling_norms.md` 中的“题型防错速查”“代码实现与结果”“编码阶段常见错误”和“图表与可视化”小节。该文件只作为规范知识库，不新增本阶段的固定产物。

## 阶段边界

- 本阶段负责：代码、实验运行、结果、结果表、数据图的数据包/manifest/lock（`figures/data`、
  `figures/DATA_MANIFEST.json`、`figures/*.lock.json`）与 `reports/CLAIMS.json`，以及
  `reports/INNOVATION_MEASUREMENT.json`（innovation：baseline/intervention 与主答案护栏；
  contribution：delta 或一致性证据），以及 **`IMPLEMENTATION_CONTRACT.json` /
  `IMPLEMENTATION_EVIDENCE.json`**（中心公式/规则的代码锚点与自检证据；⑤ 独立复核，
  ⑩ 只对照论文，不重做代码审计）。
- 本阶段**不负责画布**：成品 PDF/SVG/PNG、`figures/make_figures.py`、`figures/source_data/*`、
  `figures/<id>.meta.json` 全部由 `7Route-diagram` 渲染和写。
- 本阶段不负责：技术路线图、算法流程图、系统架构图、概念示意图。这些交给 `7Route-diagram`。
- 本阶段不写论文正文，只为 `9Paper-writing` 提供可信数值和图表资产。

**交付出去的代码要能平铺运行**：提交件里**没有 `code/` 前缀** —— 全部 `.py` 平铺在同一目录。
所以代码之间的 import 必须是同目录裸名（`import core`，不是 `from code import core`），
读数据/写结果的路径要相对当前工作目录解析，不能写死 `code/outputs/…`。
至少提供一个主入口（约定 `run_all.py`），依次跑完「读附件 → 各问求解 → 收支核对 → 导出结果 → 检验」。
分问脚本（`q1.py`…）与辅助脚本保留，由 `9Paper-writing` 收尾写提交清单时决定哪些进提交、哪些只进产物的 `其余文件/`（`14Layout-and-format` 对账）。

## 被退回重跑时：上一版的 `code/`+`results/` 就在盘上，先捞回来（别重算）

④ 被下游门禁退回后，上一版产物在驱动的回退暂存区（移走，不删除）：

**事实（驱动侧现成能力）**：任何回退/换题/清理都会把本阶段的产物移（不是删）到

```
<产物根>/cache/<题目标识_日期_时间>/<本阶段中文名>/…        ← 回退暂存，按阶段分文件夹
<产物根>/cache/<题目标识_日期_时间>/工作区原件/…             ← 换题时的工作区原件
```

捞法：`ls -dt 产物/cache/*/编码计算 | head -1`（取最新一份），再 `cp -r` 回来；
`results/*.json`、`code/outputs/*.json` 与 `IMPLEMENTATION_CONTRACT.json` /
`IMPLEMENTATION_EVIDENCE.json` 都在里面，先复用它们，只在清单要求时才重算受影响的量
（增量重算清单见 `../_references/stage_discipline.md` 第一节）。报告里如实写「复用上一版（未受影响：〈理由〉）」。
复用时仍要核对 `IMPLEMENTATION_EVIDENCE.json` 的 `code_fingerprint` 与当前 code/ 一致；
改了代码就重跑探针、重写证据，不能拿旧证据给新代码背书。

## 返修只动清单内（被门禁退回时必读）

按回执返修时，**改动范围必须严格等于回执清单**。四条硬纪律的权威表述见
`../_references/stage_discipline.md` 第五节 —— 此处不复制正文（复制必然漂移：
同一条纪律在不同阶段措辞不同，新加的阶段直接没有）。

**本阶段的典型踩坑点**：代码尤其危险 —— 改一处数值会影响下游全部派生量，顺手改动会被 5Result-credibility-audit 当成新缺陷抓出来。改完必须重跑受影响子问题及其全部下游（派生指标 → 汇总 → 图表 → result_contract）。

### 返修编排：诊断可并行，写入只有一个

返修问题多时，**不要**把 `code/`、`results/`、`figures/data`、`DATA_MANIFEST.json` 拆给多个
子 agent 同时改 —— 多个写者会互相覆盖，也会让「改 A 坏 B」无法逐条归因。正确分工：

1. 主 agent 先按回执把问题拆成互不重叠的文件/子问题组。只有 **≥2 组确实互不依赖**
   （不同 `q*.py`、不同结果文件、不同图 bundle）时才考虑并行。
2. 并行只用于**只读诊断**：子 agent 读当前代码/结果/日志，可在
   `_tmp/repair_diag/<issue>/` 写探针，返回「证据 + 根因 + 精确 patch（`file:line`，旧→新）
   + 复验命令 + 风险」。子 agent **不得**写 `code/`、`results/`、`figures/`、`reports/`、
   `*.lock.json`，也不得改 `INNOVATION_MEASUREMENT.json`。
3. 主 agent **串行**应用 patch；每应用一条就重跑受影响的子问题及其下游
   （派生指标 → 汇总 → 图表 → result_contract），不要等所有 patch 落完再统一跑。
   涉及共享模块、共享数值或 `run_all.py` 的改动不分给子 agent，直接主 agent 做。
4. 回执要求的复验必须由主 agent 亲自执行，并把**命令输出**写进 `RESULTS_REPORT.md`
   的本轮改动/复验段；子 agent 的「已修好」只能当线索，不能当复验证据
   （与 `receipt_ledger` 的「返修记录不许自证」同一条纪律）。
5. 只有一条问题、或问题都在同一个数值链上时，**不要开子 agent**：直接主 agent 修，
   省下的协调时间比并行多。

**结果报告推荐结构**：

```markdown
# 计算结果
## 运行环境
## 数据读取与预处理
## 问题一结果
## 问题二结果
## 问题三结果
## 灵敏度分析
## 约束与一致性校验
## 与建模报告的一致性说明
## 可复现运行方式
```

影响主答案的数据异常处理写在已有的「数据读取与预处理」节。给出附件与字段、异常判定依据、
处理前命中数、处理后保留或排除数及统计单位。备选处理或判定边界会改变主要结论时，说明影响或留作⑥核验。
同类数据按实际字段和来源统计。

所有数据和图表结果都必须出现在 `reports/RESULTS_REPORT.md` 中引用

### Step 4: 交付数据图 bundle / DATA_MANIFEST / lock

根据 `reports/ANALYSIS_MODELING_REPORT.md` 和 `reports/RESULTS_REPORT.md` 规划图，按
`../research-figures/data-figures/README.md` 的 3.1 节把每张主图拆成：

```text
figures/data/<id>.npz       # 图要用的数组，原样
figures/DATA_MANIFEST.json  # claim/stats/字段/单位/可用视觉编码
figures/<id>.lock.json      # bundle/manifest 语义/source/claim 的哈希
```

> **分工**：本阶段负责数据、claim、统计口径、字段集合和数据锁；⑦ 负责视觉编码、
> 画布与构图。数据/口径变更（`sources` 的 npz 变了、claim 语义要改、字段不够）由本阶段
> **重出 bundle + manifest + lock**；图画得好不好（图型、图例、遮挡、档界、标注、caption
> 文字）由 ⑦ 就地改，不再回退本阶段。本阶段交出的数据层不必一次就尽善尽美，但**数值、
> 字段、claim、统计口径、可用编码必须是对的**。

> **不要写 `figures/spec`、`figures/make_figures.py`，也不要生成 PDF/PNG。** spec 与渲染
> 脚本归 ⑦；它住在 `figures/` 而不是 `code/`，改配色不会连锁触发 ⑤⑥ 重跑。
> 本阶段若把绘图代码写进 `code/`，或在 `figures/` 里直接画成品，都会破坏这条解耦：
> 前者把“改一行配色”变成“改了数值代码”，后者让 ⑦ 没有可改的渲染层。
> 数据包与 manifest 落在 `figures/` 下，但它们**不含像素**，不会触发 ⑤⑥ 的输入指纹。

视觉编码由 ⑦ 决定；④ 只交数据结构和字段角色。判断依据是“这个量在几个维度上有结构”：

- 场：`structures: [{"kind": "grid", ...}]`；
- 沿某轴的切片/时程：`series`；
- 多组观测：`groups` / `distribution`；
- 参数扫描：`response_surface`（敏感性结论用 `claim_type: sensitivity`，不是 structure kind）；
- 多模型/多指标：`matrix` / `paired`；
- 类别/组成：`ranking` / `composition`；
- 几何/结构：`geometry`；
- 阈值穿越：`event`。

manifest 只写 `claims` / `structures` / `fields` / `statistics` / `sources`；
出现 `recipe`、`panels`、`supported_encodings`、`layout`、宽高、`render`、
`field_mapping` 任一视觉键即判失败。图上标题、面板短描述、配色、3D 视角、
图例位置全部由 ⑦ 决定。

**别只交折线需要的字段**：二维场题如果只存“六个时刻的剖面”，穿透深度、阈值前沿推进、
热点移动这些只有从场里才看得见的结论就没有数据支撑。④ 应把 `A_field`/`B_field`
和对应的坐标/时间一并交出去；⑦ 才能在场图、分布、剖面之间选。

**换了配色，就要在 `reports/FIGURE_TASKS.md` 里点名受影响的非数据图资产**

本阶段是图规划的作者 —— 而**配色改动不会自动传到 `.drawio` 资产**：那些图的颜色是
「烤」在文件里的，`config/visualization.json` 怎么改都碰不到它们。全局换了现代配色后，
三张示意图跟着配置自动重渲，而 `fig_roadmap` 一点没变 —— ⑦ 读到了 SKILL 里的规矩，
但它的任务清单来自输入 ⇒ 清单里没有这一项，它不会自己推断出来。

**所以**：只要本轮动过 `config/visualization.json` 的 `palette` 或语义键，计划里就要写一条
「受影响的非数据图：`figures/*.drawio`（逐个列名）+ 按语义键重画 + 判据（PNG 里能看到
`palette[0]` 或 `warn`）」。

—— 「改生成器」不等于「把规矩写进 SKILL」就算完：还要让执行者读到它。

准备给论文并排的图，两张的宽高比要一致 —— `\paperfigurepair` 让它们各占半栏；
一个 4:3、一个 16:9 并排放会一高一矮。同构的两张图（如两个时刻、两种口径）
优先做成一对，别各发一张整栏的。

本阶段不生成成品图。数据来源与字段记录由 `figures/data/<id>.npz` +
`figures/DATA_MANIFEST.json` + `figures/<id>.lock.json` 承担；生成记录
（PDF/SVG/PNG、source data、meta、spec）由 ⑦ 在渲染时写。若本阶段需要临时看一眼数据
形状，把诊断图渲染到 `tmp/`，不要写进 `figures/` 的登记路径。


## 项目运行环境

用 config/runtime.local.json 指定的解释器运行代码与依赖检查；缺包先执行 `runtime/doctor.py`，记录缺少内容，不凭旧环境清单换解释器。

## 动态交回规则（发现前序阶段错了）

若发现建模报告里的公式实现不出来、自相矛盾、或与题面/数据对不上 —— 这不是编码问题，硬写只会把错误固化进结果。

创建 `reports/HANDBACK_REQUEST.md`：

```
target: <literature | analysis | review>   # 只能写本阶段的前序阶段：
                                            #   code 是第 4 步，写 robustness/audit/drawio
                                            #   之类后继阶段会被 check_handback 静默归档忽略（不报错）
reason: <一句话说清：哪里不对、期望改什么>
```

然后停止本阶段并结束本轮（不要继续往下做，更不要编造数值把坑填上）。
编排器会把它作为回退建议交给用户决策（黄灯面板），确认后才补跑；补跑完自动回到本阶段续跑（届时 `HANDBACK_REQUEST.md` 已被清除）。**不再自动回退** —— 失败/超时一律转黄灯等人。

> 机制事实：驱动对每一个阶段都调 `check_handback()`，并为「阶段写了 HANDBACK」专门开了
> 非失败通道 —— 所以交回不等于本阶段失败，不会污染回执。已用上它的 5 个阶段：
> 4Coding-and-computation / 6Robustness / 14Layout-and-format / 9Paper-writing / 11Cross-question-check。
