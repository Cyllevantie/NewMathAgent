# 返修收敛纪律与审计项（0–8）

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
