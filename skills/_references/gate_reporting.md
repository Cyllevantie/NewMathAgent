# 闸的报告口径（NA 与 pass）

一次检查器调用只有五种结论：`pass / fail / skipped / unavailable / error`。
`python -m lib.gate run --step <step>` 按 `lib/gate/specs.py` 的登记表逐条跑，
按本文的口径汇总。契约与实测样本见 `docs/CHECKER_CONTRACT.md`。

## 三种「没做」，不许混成一种

| 语义 | 何时出现 | 报告怎么写 |
|---|---|---|
| `not-applicable` | 本来就没有可查对象：纯建模题没有数据文件、没有图 | `NA（本来就没有：…）` |
| `needs-input` | 应该有但还没交：缺附件、缺清单、缺台账 | `NA（待补：…）` |
| `unavailable` | 检查器跑不起来：缺依赖、缺工具、脚本崩了 | `不可用（补环境后重跑：…）` |

`not-applicable` **不拦链**；`needs-input`（应该有但还没交）与 `unavailable` 都**让本步不通过** —— 缺产物不能算通过。三者都**不许写成 PASS**。

## pass 怎么判

`pass = total > 0 且 fail == 0 且 error == 0 且 unavailable == 0 且 len(blocking_skips) == 0 且 mutating_skipped 为空`（`blocking_skips` = `needs-input` 的条目名列表）。

- 一条都没登记（`total == 0`）也算**不通过** —— 空闸比没有闸更容易骗人；
- `not-applicable` 不进判定；`needs-input` 必须写原因，且**拦链**（上面 `blocking_skips`）。

## 报告怎么写

1. 一句话结论：本步通过 / 不通过，以及 `fail / error / unavailable / blocking_skips` 各有几条；
2. 逐条列 `fail` 的 id + 证据 + 该改哪里（审查类同一套要求，见 `stage_discipline.md` 第五节）；
3. 单独一段列 `skipped` 与 `unavailable`：「没查」与「查了没问题」是两件事；
4. 有 `unavailable` 时不写「环境问题已排除」，写「补什么之后重跑」。

## 不许做

- 不许改 `exit_meaning` 或阈值让某一步变绿；
- 不许把 `unavailable` 当成通过；
- 不许重试到变绿（同一输入同一判据，重试只会让证据变脏）；
- 不许把 `skipped` 的原因从报告里删掉。

## 复跑

```bash
python -m lib.gate run --step <step>        # analysis / write / format / verify …（`list` 可查）
python -m lib.gate one <检查器名>           # 单条
python -m lib.gate run --json               # 机器可读
```
