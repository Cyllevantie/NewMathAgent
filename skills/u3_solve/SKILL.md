# U3 数值求解、实现保真审计与稳健性冻结

本单元将 U2 认证公式准确实现为可复现计算代码，先经刀刃解快筛与独立代码保真裁判，再完成稳健性检验并签署冻结真值。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只修改白名单代码与结果文件并仅重算受影响子问题。
> 严禁改动未标脏子问题的脚本与结果文件，否则会触发字节守卫还原。
> 局部重算完成后同步刷新 `results/registry.json` 与 `DATA_FREEZE.json` 对应条目。

## 阶段边界

- 负责范围：预处理、分问求解脚本、实现契约与约束残差校验、1 分钟刀刃解快筛、稳健性与敏感性实验、签署 `DATA_FREEZE.json`。
- 禁止越界：不篡改 U2 公式推导账本与 `产物/原始数据/`，不绘制正式论文插图，不撰写论文正文。

## 输入与产出

- 输入：`work/reports/DERIVATION_LEDGER.md`、`work/reports/DERIVATION_INDEX.json`、`work/reports/MODEL_DESIGN.md`、`work/reports/U2_DIGEST.json`。
- 产出：
  - `work/code/preprocess.py` 与 `work/code/problem_{k}.py`（入口首行设置 `sys.dont_write_bytecode = True`）
  - `work/results/registry.json` 与 `work/results/q{k}.json`
  - `work/reports/CONSTRAINT_AUDIT.json`、`work/reports/KNIFE_EDGE_SCREEN.json`、`work/reports/COMPUTE_RECEIPTS.json`
  - `work/reports/ROBUSTNESS_REPORT.md` 与 `work/reports/DATA_FREEZE.json`
  - `work/reports/U3_DIGEST.json`（≤6 KB 交接摘要）

## 工作流程

1. 检查 `contest_profile.code_comment_lang`，严格按模板语言编写代码注释，避免英文赛附录出现中文缺字。
2. 逐条对照 `DERIVATION_INDEX.json` 的 `eq_id` 编写求解脚本，必要时调用 `mcp_verify_derivation` 复核离散化或梯度公式。
   - **禁止硬编码探索期发现的结论**：凡涉及时间/空间区间定位、分段回归、故障或异常检测的任务，正式求解脚本必须从原始数据自动识别边界再做估计，严禁硬编码固定窗口或结果标签，并须在校验中通过**输入平移/置换不变性测试**（如整体平移时间戳 $\Delta t$ 后，最终输出区间同步平移）。
3. 预计耗时超过 5 分钟的求解脚本必须实现断点保存机制，并经 `mcp_start_bg_task` 与 `mcp_wait_task`（240 秒保活心跳）托管运行，否则中断后会丢失已算进度。
4. 在 `work/results/validation-spec.json` 声明独立校验。填写 `schema_version=1`、`kind`、`inputs`、`checks_required`。线性模型写 `kind=linear`、`problem` 和 `solution`，其他模型写 `kind=custom`、独立校验脚本 `script` 并先运行 `python -m lib.result_contract --root . validate`。
   - **独立校验三原则**：① 从原始数据独立复算主结论（动力学/微分方程须独立重新积分核验轨迹与守恒，优化/统计须独立回代原始约束与目标），禁止只验几何恒等式或直接信任求解器中间数组；② 严格区分**题面约束**与**当前模型派生的数值现象**，严禁把某假设下的特有现象（如自由解越界、固定样本行数）写成通过条件；③ 校验脚本须包含**内存错误注入自检**（人为篡改主答案 20%–50% 后确认校验函数判 `FAIL`，防止恒真校验器）。
   - 每个指标调用 `mcp_register_result`，填写 `key`、`value`、`unit`、`source`（求解脚本）、`artifact`（求解器输出 JSON）、`pointer`（如 `/objective`）、`inputs`、`problem_id` 和 `run_id`。路径相对 `work/`，同批运行标识保持一致。只有 `audited=true` 才能交审。
   - 在 `CONSTRAINT_AUDIT.json` 的 `constraints` 逐项写 `id`、有限 `residual` 和非负 `tolerance`。在 `KNIFE_EDGE_SCREEN.json` 的 `cases` 逐项写 `id` 与小扰动目标降幅百分数 `cliff_drop_pct`，并按需登记 `perturbation_pct`、`scale_factor` 及定性判定翻转字段。
5. 先执行 1 分钟 ±5% 扰动刀刃解快筛并落盘 `KNIFE_EDGE_SCREEN.json`，排除边界退化或目标骤降 >50% 的纸面极端解。
   - **双向扰动与阈值翻转纪律**：声明双向扰动（如 `±5%`）必须实测正负两侧，且 `-δ%` 必须使用精确乘子 `1 - δ/100`（如 `0.95`，严禁用 `1/1.05` 冒充）。对分类、故障判定、阈值判别或排序任务，即使相对变化 <25%，只要扰动导致跨阈值判定翻转，必须在对应 case 登记 `decision_flipped: true`（及 `baseline_decision`/`perturbed_decision`）并写明 `scope_note` 限缩稳健性结论边界。
6. 等待独立只读 AI 裁判核验代码与 `eq_id` 保真及跨问数值传递无误后，再运行完整稳健性/敏感性批实验并一次性签署 `DATA_FREEZE.json`；稳健性至少覆盖 2 种：灵敏度（2–3 个最不确定参数，±20% 扰动，输出表/龙卷风图与“目标值仅变化 ±x%”的量化结论）、误差（R²/RMSE/MAPE 与残差 Ljung-Box/正态检验）、稳定性（收敛曲线与 10 次运行变异系数；蒙特卡洛 ≥1000 次）。
   - **按题型预留可视化底座（落盘至 `work/results/`，详表见 `skills/_references/u3_viz_data_contract.md`）**：地理/跨洲/地标题存真实 `lon, lat`、ISO-3 与区域/时空指标（供 `core.figures.geo_basemap`）；网络/分配题存边表与流矩阵；优化/调度存 `pareto_front`/路径/甘特/收敛/消融增量；评价/政策存排名矩阵/效应 CI/前后及事件研究系数；预测/ML/统计存逐样本残差/ROC/校准/SHAP/PDP/STL/生存表及 MC 原始抽样；耦合/物理场存 2D/3D 网格与相平面场。
   - 在求解阶段只运行 `--phase solve`。裁判通过后写 `work/reports/ROBUSTNESS_REPORT.md` 和 `work/reports/CLAIMS.json`，后者的 `claims` 数组逐项给出唯一 `claim_id` 和相应的 `metric_ids`。
   - 运行 `python -m lib.validators.check_robustness_handoff --root . --write` 签署 `work/reports/DATA_FREEZE.json`。冻结阶段用 `--phase freeze` 校验依赖哈希和实验结果。

## 判据与自检

- `preflight_code` 通过：入口脚本关闭字节码写入，代码注释无横幅分隔线且语言符合赛事模板。
- `claim_code_check`、`constraint_audit`、`checkpoint_enforcer`、`knife_edge_screen` 与 `result_contract` 全部通过。
- `DATA_FREEZE.json` 哈希与 `results/registry.json` 一致，所有跨问传递数值量级自洽。

## 交回与失败处理

- 若代码保真裁判检出公式实现偏差，仅修正 `work/code/` 并重跑受影响脚本与校验，严禁修改 U2 报告迎合错误代码。
- 若发现原模型无可行解或反例击穿核心结论，停止盲调参数并向编排器回报需回退 U2 局部重建模。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 可视化数据底座：`skills/_references/u3_viz_data_contract.md`
- 写作规范：`skills/_references/writing_craft.md`
- 公式真源：`work/reports/DERIVATION_INDEX.json`

## 回合边界

- 求解回合完成登记、约束校验与快筛后立即交回编排器。独立评审由编排器调度，收到稳健性指令后才签署冻结。核验实现时只读 U2 账本。
- 长求解的 JSON 断点请记录实际单调增加的 iter、step 或 completed 等数值。仅更新时间戳、反复写入相同计数或重复打印日志不会重置停滞判断。
- 启动求解前核对已有任务和断点。沿用返回的 task_id，遇到 stalled 或 interrupted 停止轮询，核对日志和断点并报告阻碍。不得并发重启同一任务。
- 返修只处理工单涉及的实现、输出和依赖校验。没有新改动时停止重复自审，明确报告剩余问题。

## Python 注释与文件头约束

- 每个 `.py` 文件开头直接写 `import`/`from` 语句，文件顶部不写注释、不写模块 docstring。
- 代码注释只解释算法、接口、单位、数值不变量与技术边界；禁止写过程叙述、阶段编号（如 U2）、修复/新增说明或 TODO。
- 函数/类 docstring 只写输入、输出、关键口径与异常契约，不写任务过程。
