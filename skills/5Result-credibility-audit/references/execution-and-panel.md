# 执行方式与审计面板

## 执行方式

1. 先落骨架（§六·6.1）：开工第一步就写 `RESULT_AUDIT_REPORT.md`、`.verdict.json` 与
   `IMPLEMENTATION_AUDIT.json` 的占位（`status=UNVERIFIED`/`entries: {}`），**不要等审完再写**。
   复算脚本极容易吃光整段时间；产物留到最后写，一旦跑到没气现场就是一片空白——驱动只报
   「阶段未成功完成：failed」，读不出任何结论。骨架是占位不是结论，每审完一项必须回填。
2. **先做实现保真**：按上节逐条独立复推，写满 `IMPLEMENTATION_AUDIT.json`；有 FAIL 就先按
   target 回 ④/②，不要继续把下面的数据审计做完（错误实现上的数据审计是白工）。
3. 按审计项逐项读报告 + 查对应代码/结果文件核对（不只看报告措辞）。
4. 对可疑点做小脚本复核（如重新分层 CV、算 PR-AUC、查特征列）——审计要落到代码与数字，不是感觉。脚本要几分钟内跑得完：本阶段是门禁，核心产物是报告、`IMPLEMENTATION_AUDIT.json` 与侧车，复算有替代品（审不动就如实写"待核实"，别把时间全烧在自己的脚本上）。
5. 汇总定稿 `RESULT_AUDIT_REPORT.md`；跑
   `python lib/web/check_implementation_contract.py --stage audit --probe-plan`。
6. 把第 7 项的结论写到**独立文件** `reports/INNOVATION_AUDIT.json`（不要改台账）：
   ```json
   {"schema_version": 1,
    "items": {"INN-1": {"verdict": "PASS",
                        "evidence": "按 measurement.source（results/innovation_checks.json）复算，两列与代码输出一致"}}}
   ```
   `verdict` 只能是 `PASS / FAIL / REVISE / UNVERIFIED`。**非 PASS 时不要改台账**：
   ⑤ 是门禁，台账是它的输入；门禁改自己的输入会被驱动判成“执行期间输入变更”。
   非 PASS 由本阶段的门禁裁决写进 `RESULT_AUDIT_REPORT.verdict.json`，路由回 ④/②；
   设计台账的 `status=downgraded` 只有 ② 能按回执修改；④ 的降级只写
   `INNOVATION_MEASUREMENT.json` 的 sidecar，不改设计台账。
   收尾跑 `python lib/web/check_innovation.py --stage audit`（该命令允许审计文件里出现
   FAIL/REVISE；它只校验格式，不替门禁做裁决）。

### 审计面板（3–4 个子 agent，按维度拆）

审计项多、彼此独立时（≥3 项且证据源不同），用 Agent 工具并行 3–4 个子 agent，每个只盯一组。
**实现保真必须单独一个子 agent**：它要做独立复推，不能和“指标是否乐观/是否泄漏”混在同一个
上下文里；混在一起最容易变成“看了 ④ 的 evidence 觉得对”而不是自己重算。
开工先按 `../_references/stage_discipline.md` 八建 `.fma_panel_lock`，收齐后删锁再写报告/裁决。

| 子 agent | 只负责 |
|---|---|
| `audit-implementation` | 审计项 0（实现保真）：逐条独立复推契约，写 `_tmp/audit_impl_<id>.py` 证据；不采信 ④ 的 passed |
| `audit-metrics` | 审计项 1（指标异常乐观）、3（分析单位）、4（小样本稳定性） |
| `audit-leakage` | 审计项 2（泄漏回查）、5（标签口径）、特征时序 |
| `audit-repro` | 审计项 6（可复现性）、同一数字多处不一致、代码里找不到来源的数字 |

硬规则：

- 子 agent 只写 `_tmp/audit_panel/<lens>.md`：每条给 `PASS/FAIL + 证据（文件:行/数字）+ 修法`；
  **不得**改 `code/`、`results/`、`figures/data`，**不得**写 `RESULT_AUDIT_REPORT.md` / `.verdict.json`；
- 主 agent 收齐后抽查关键证据（几分钟内跑得完的短脚本），再写报告与唯一裁决；
- `audit-implementation` 必须返回**每条契约项**的 `verdict/target/evidence/independent_probe`；
  缺项或只写“与代码一致”不算复核，主 agent 要自己补跑或判 UNVERIFIED；
- 任一维度 FAIL 且有具体证据 → 整题 NEEDS_FIX/REVISE_CLAIM，写清是哪一维、卡在哪一条；
- 审计项不足 3 项、证据源单一，或子 agent 不可用 → 主 agent 顺序审，不要为并行而拆。
