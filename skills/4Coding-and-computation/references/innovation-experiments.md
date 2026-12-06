# 创新台账：baseline vs intervention 实验规范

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
