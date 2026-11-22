# 图事件与证据集合契约

④ 在 `reports/CLAIMS.json` 声明事件事实，⑤/⑥检查数据条件，⑦只读并选择画法。
没有局部 `event` 块的 claim 继续使用 `config/figure_contract.json` 的最低可绘制条件。

## 事件记录

仅 `claim_type: threshold_event` 可以声明 `event`。该块使用局部 `schema_version: 1`，
由 `studio.save_claims` 显式写入；未知版本、未知字段或缺少必要字段均报错。

```json
{
  "schema_version": 1,
  "event_state": "not_observed",
  "evidence_status": "sufficient",
  "threshold": 10.0,
  "direction": "above",
  "strict": true,
  "unit": "m",
  "time_unit": "s",
  "window": {"start": 0.0, "end": 2.0},
  "evidence_refs": [{"bundle": "events", "time": "t", "value": "v"}]
}
```

事件状态和证据状态分别填写：

| 字段 | 值 | 含义 |
|---|---|---|
| `event_state` | `occurred` | 窗口内记录到从未满足到满足阈值的采样值 |
| | `not_observed` | 声明窗口内没有记录到满足阈值的采样值 |
| | `initially_satisfied` | 窗口起点已有满足条件的记录，不冒称窗口内首次发生 |
| | `null` | 事件事实尚不能确定 |
| `evidence_status` | `sufficient` | 交付了支撑当前采样口径的证据 |
| | `insufficient` | 证据不足，不能认证事件结论 |
| | `unverified` | 尚未核验，不能认证事件结论 |

`direction` 为 `above` 或 `below`，`strict` 区分严格和含等号判据。
阈值、窗口端点必须是有限数值，窗口严格递增；字段和时间单位必填，无量纲用 `1`。
状态无法确定时保留 `null`，并将证据标为不足或未验证，不强填事件事实。

`event.evidence_refs` 明确时间和数值字段，其 bundle 必须已经出现在该 claim 的
`evidence_refs` 中。manifest 通过既有 `claims` 关联引用事件，不独立手填第二份状态。
局部事件与顶层 claim 不同的 `evidence_refs` 各有用途，不相互覆盖。

## 数据检查

`check_spec_claims.py` 验证局部声明的结构。`check_claim_data_sufficiency.py` 核验：

- 时间和数值是一维、非空、有限且等长的数组，时间严格递增；窗口内至少有两个观测点。
- 数据覆盖声明窗口，字段单位与 `unit/time_unit` 一致；不隐式换算单位。
- 已发生有先未满足、后满足的记录；起点即满足有对应起点记录；未观察到时没有满足记录。
- 多条事件证据各自符合声明，不能用一个来源的时间窗补另一个来源的事件数值。

以上只核采样证据，不由 `min/max` 或状态声明证明连续时间性质。
④⑤已有 `PROBLEM_CONTRACT.events` 的事件实现、bracket、阈值、步长检查保留；
⑩⑪继续审数学证明和成稿措辞的适用边界。该接口首版不定义多维场聚合或随机删失模型。

## 显式分组证据集合

最低条件必须由一个真实证据集合完整满足，不分别从不同引用取组数和每组数量的最大值。
确需拼接分组观测时，在同一 claim 的 `evidence_sets` 中声明：

```json
[
  {"schema_version": 1, "mode": "concat_grouped", "refs": [0, 1], "sample_id": "subject_id"}
]
```

`refs` 是顶层 `claim.evidence_refs` 的不同下标，至少两个；`sample_id` 是每个包中的
同名样本身份字段。该记录由 `studio.save_claims` 验证、保存，不放进数据结构字段映射。

拼接仅支持声明为分组观测的数据：组、值、身份是一维等长数组；数值有限；数值单位和
`statistics.unit` 观测单位一致；组和样本身份类型一致。同组内重复样本身份不能累计。
检查器按真实组重新计数，不推断跨包配对、转换单位或修改原数据。

没有显式集合时，各引用分别检查。一个独立集合完整满足条件即可；任何显式合并声明
不合法仍报错，不用其他合格引用掩盖它。此门槛只判断最低可绘制条件，不证明统计推断充分。
