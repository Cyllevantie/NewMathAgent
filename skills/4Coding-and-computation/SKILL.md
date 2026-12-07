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

## 交付前一键预检

所有产物落盘后，先跑一次聚合自检再交卷：

```bash
python skills/4Coding-and-computation/scripts/preflight_code.py --root .
```

脚本一次汇总核对入口脚本 `sys.dont_write_bytecode = True`、实现保真契约、创新台账、方法实现说明、问题契约、结果契约、图数据契约、数据充分性、Claim 质量与注释风格，逐项报 `PASS/FAIL/SKIP`；有 `FAIL` 就按点名命令就地修到全过。

## 渐进式参考手册（按步骤按需加载）

> 主文件只保留编码纪律、阶段边界与返修入口；进入对应环节时按需读取参考文档：

| 触发时机 / 场景 | 必读参考文档 |
|---|---|
| 编写 `PROBLEM_CONTRACT.json`、`IMPLEMENTATION_CONTRACT.json` 与 `IMPLEMENTATION_NOTES.json` | [references/contracts-and-fidelity.md](references/contracts-and-fidelity.md) |
| 执行创新台账 `baseline vs intervention` 对照实验 | [references/innovation-experiments.md](references/innovation-experiments.md) |
| 导出给 ⑦ 的数据层（`studio.save_data`、`DATA_MANIFEST.json`、`figure_lock.py`） | [references/figure-data-handoff.md](references/figure-data-handoff.md) |
| 选择 CPU 串行 / 并行 / GPU 计算后端与资源量测 | [references/compute-backends.md](references/compute-backends.md) |
| 黑箱 / 非凸 / 组合智能优化（MEALPY / GA / PSO / DE / GWO / WOA） | [../metaheuristic-optimization/SKILL.md](../metaheuristic-optimization/SKILL.md) |
| 生成实证推导与中间证据文件 | [references/evidence-derivation.md](references/evidence-derivation.md) |
| 落盘 `RESULTS_REPORT.md` 骨架或发现 ② 设计有误需交回 | [references/report-template-and-handback.md](references/report-template-and-handback.md) |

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

捞法：Windows PowerShell 下可用 `Get-ChildItem 产物\cache\*\编码计算 | Sort-Object LastWriteTime -Descending | Select-Object -First 1` 定位最新一份再 `Copy-Item -Recurse` 拷回（POSIX 环境可用 `ls -dt 产物/cache/*/编码计算 | head -1` + `cp -r`）；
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

## 项目运行环境

用 config/runtime.local.json 指定的解释器运行代码与依赖检查；缺包先执行 `runtime/doctor.py`，记录缺少内容，不凭旧环境清单换解释器。
