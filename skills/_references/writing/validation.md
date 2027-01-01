## 7. 模型检验与稳健性分析（题型感知验证矩阵，取代“误差分析+灵敏度分析”固定格子）

### 7.1 章节结构（第六章）
标题为“模型检验与稳健性分析”（若 plan.global_validation.chapter_title 自定义则从其约定，但须与 plan 一致）。推荐三个 `\subsection`（若 plan.global_validation.sections 给出自定义二级标题则与 plan 保持一致）：
1. **检验设计与方法选择**：列出每问要验证的核心结论/指标 → 选什么检验方法 → 为什么适合该题型（对应 `global_validation.checks`）。
2. **分问题检验结果**：按问题或按检验类型展示检验表/图与具体读数，每段给出量化偏差或误差数值并解释。
3. **综合稳健性结论与适用边界**：总结哪些结论稳健、对哪些参数敏感、在何种阈值/条件下失效，明确模型的适用范围。

### 7.2 题型—检验矩阵（在 `paper-plan.json` 的 `global_validation.checks` 声明）

| 题型 / 主张 | 首选检验（`type` 建议） | 可替代补充 | 不要强求 |
|---|---|---|---|
| 优化/规划/调度 | `feasibility` 约束可行性逐项复核、`cost_reconciliation` 成本/目标复算、`baseline_comparison` 基线对比、`optimality_gap` 最优性间隙 | `sensitivity` 参数扰动、`stability` 固定种子多次运行稳定性、`convergence` 收敛曲线 | R²、RMSE、MAPE、残差 Ljung-Box/正态检验 |
| 预测/统计/分类 | `error_metrics` / `out_of_sample` 样本外误差、`residual` 残差诊断、`baseline_comparison` 基线对比、`cross_validation` / `holdout` 交叉验证 | 时间外推检验、数据划分扰动、`interval_coverage` 置信/预测区间覆盖 | 启发式收敛次数强制、全参数 ±20% 盲扫 |
| 评价/决策 | `weight_perturbation` 权重扰动、`rank_stability` 排序稳定性（名次变化率/逆序对）、指标删减对照 | 不同归一化或聚合方法对照、Bootstrap 重采样 | R²、求解器收敛、蒙特卡洛 1000 次 |
| 机理/仿真 | `convergence` 网格/步长收敛、`conservation` / `dimensional_check` 守恒量与量纲校核、`calibration` 参数校准 | `literature_comparison` 试验或文献对照、边界条件扰动 | MAPE、Ljung-Box |
| 数据分析 | `missing_data_sensitivity` 缺失/异常处理敏感性、`coverage` 样本覆盖检验、`residual` 误差核对 | 对照子样本分析、刀切法 | 强行写优化求解器收敛 |

允许的 `type` 全集（脚本按此校验）：`feasibility`, `cost_reconciliation`, `baseline_comparison`, `optimality_gap`, `sensitivity`, `stability`, `convergence`, `residual`, `error_metrics`, `out_of_sample`, `cross_validation`, `interval_coverage`, `weight_perturbation`, `rank_stability`, `conservation`, `dimensional_check`, `calibration`, `ablation`, `literature_comparison`, `missing_data_sensitivity`, `coverage`, `holdout`。

### 7.3 验证规则（门禁与裁判统一口径）
- **篇幅上限（≤ 2 页）与防重复**：第六章严格控制在 **≤ 2 页**内——① **禁止**在第六章再放一张重复汇总第五章各问结果的汇总表；② **禁止**把同一组参数扰动/收敛数据既画成大图又原样列成完整长表（图与表择优留一，以图+精炼量化读数或紧凑简表呈现）；③ 每问核心结论只在一处做主要检验（`chapter6` 或本问 `validation` 节点），不两边重复。
- 全篇合计至少 2 种不同检验（不是每问各 2 种），每种给出量化结论（数值、偏差百分比、区间、残差值或名次变动数）；验证矩阵 `covers` 必须覆盖每一问，除非该问在 `problems[].validation_owner` 中设为 `"problem"` 并在本问 `validation` 小节完成。
- 扰动范围灵活：按数据波动、文献不确定度或工程裕度选取（如 ±5%、±10% 并说明依据即可通过）；**不强求 ±20%**——若写 ±20% 而无依据会被要求补 `range_basis`；单向扰动不得写成双向 ±。
- 统计指标按题型：优化题不做 R²/MAPE 不扣分、写了反而提示题型不适配；**预测/统计题必须有误差或残差指标**（`prose_lint` 对缺误差指标的预测题判 FAIL）。
- 完全无量化的检验判 FAIL：若检验章只有“结果稳定、模型可靠”而没有任何数字、阈值、误差或扰动幅度，`prose_lint` 直接判 `WRITE-19` FAIL。
- 图表引用与结论：第六章若有灵敏度或误差曲线图至少 1 张更好（图表须先引出再解读）；同批拟合数据不得当作独立样本外验证；若检验发现阈值翻转，必须如实限缩模型的稳健范围。
