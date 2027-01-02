## 7. 模型检验与稳健性分析（防写炸硬封顶 ≤ 2.5 页，按题型自适应）

### 7.1 两种合规形态（由 `paper-plan.json` 的 `validation_layout` 决定）
1. **全内嵌模式（`validation_layout: "inline"`，3/10 真实国奖采用）**：
   - 不设独立第六章（`assemble` 自动关闭 `6_check.tex`，0 页独立检验章）；
   - 每一问设 `validation_owner: "problem"` 并在本问末尾写紧凑的 `validation` 节点（总内嵌验证 ≤ 核心建模篇幅的 15%），全篇覆盖 ≥ 2 种不同定量检验。
2. **紧凑独立章 / 混合模式（`validation_layout: "standalone_compact"` 或 `"hybrid"`，7/10 真实国奖采用）**：
   - 设独立检验章 `6_check.tex`（标题默认“模型检验与稳健性分析”），**硬封顶 ≤ 2.5 页（目标 1.0–1.8 页）且全章最多 ≤ 2 张表、≤ 2 张图**（超限直接触发 `WRITE-19` 与 `[CUMCM-BUDGET-03]` FAIL！）。

### 7.2 防止稳健性写炸 5–6 页的“三招控篇法”（硬纪律）
1. **只挑 2–4 个最关键外推参数**：严禁对所有输入参数逐一画单变量曲线写满五六页，只测不确定度最大或最可能触发决策翻转的核心参数（写明扰动范围的数据/工程依据，不硬凑 ±20%）。
2. **多参合一图 + 一张紧凑表**：将多组扰动浓缩进 **1 张综合龙卷风图/多曲线子图** + **1 张紧凑汇总矩阵表**（严禁同一组扰动数据既画大图又列全表，严禁把建模章已出现的结果汇总表搬到检验章复贴！）。
3. **就地检验交叉引用从略**：凡已在建模各问内嵌完成的收敛/残差/可行性校核，独立检验章直接写“问题一的约束残差与网格收敛校核已见 §5.1 表 X，此处从略”，绝不重述第二遍。

### 7.3 题型—检验矩阵与反凑数硬红线

| 题型 | 首选定量检验 | 严禁错配（`.tex` 正文亦机械拦截） |
|---|---|---|
| 优化/规划/调度 | `feasibility` 约束残差、`cost_reconciliation` 成本复算、`baseline_comparison` 基线对比、`optimality_gap` 最优性间隙、关键参数 `sensitivity` | **禁硬套 `R²`、`MAPE`、`Ljung-Box`** |
| 预测/统计/分类 | `error_metrics`/`out_of_sample`（RMSE/MAE/MAPE）、`residual` 残差、`cross_validation`/`holdout`（**预测题缺误差指标硬 FAIL**） | 禁盲目全参 ±20% 扫描 |
| 评价/决策 | `weight_perturbation` 权重扰动、`rank_stability` 排序名次/Kendall τ、`ablation` 指标删减 | 禁硬套 `Ljung-Box`、1000 次无意义蒙特卡洛 |
| 机理/仿真 | `convergence` 网格/步长收敛、`conservation`/`dimensional_check` 守恒与量纲、异构算法互验、`calibration` | **禁硬套 `MAPE`、`Ljung-Box`** |
| 数据分析 | `missing_data_sensitivity` 缺失敏感性、`coverage`、子样本稳健性 | 禁强写优化求解器收敛 |

- **严禁确定性求解器 `CV=0` 凑数（`WRITE-19` 硬 FAIL）**：对确定性 LP/MILP/ODE 求解器反复重跑 10 次并汇报 `CV=0`、`完全一致` 或 `1.45e-14%` 浮点舍入毫无意义，必须替换为真实的物理参数扰动、步长收敛或异构算法互验！
- **无量化断言硬 FAIL**：检验只写“模型稳定可靠”而缺具体数值、偏差百分比、残差或阈值者，判 `WRITE-19` FAIL。
