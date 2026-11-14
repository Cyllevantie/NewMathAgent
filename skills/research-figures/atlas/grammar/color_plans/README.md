# 论文级配色计划

`paper_color_plan.json` 是每篇论文的单一配色事实源；`pick_color_family.py` 读它，
输出每图 `family` 和理由。不要每图自由选色。

## 字段

| 字段 | 含义 |
|---|---|
| `chrome` | `paper`（白底细轴）或 `slides`（白底/浅灰+网格+大字）；一套论文只用一个 |
| `primary_family` | 主家族，默认 C1 |
| `secondary_family` | 可选的第二家族 |
| `tertiary_family` | 可选的第三家族；与 `max_families` 不一致时写 `exception_reason` |
| `max_families` | 声明的预算（≥1，默认 2）；超出时写 `exception_reason`，不设 1–3 硬上限 |
| `figures[].ref` | D 索引 / id / 名字 |
| `figures[].section` | 章节；同一 section 家族恒定 |
| `figures[].semantic_key` | 同一物理量/模型/变量用同一个 key，强制同家族、同 cmap |
| `figures[].family` | 可选，手工指定；必须在该图 `families` 允许列表里；超出已声明家族时写 `exception_reason` |

## 规则

- 同一 `semantic_key` 跨图同家族；`magnitude` 图同量同 cmap。
- 只有 `category` / `series` 图参与防疲劳轮换；`locked` / `fixed` 不分配。
- 同一 section 不换家族；相邻大色块图尽量不同。
- 默认 1 个 primary + 1 个 secondary；需要第三/更多家族时写 `tertiary_family`
  和 `exception_reason`；`max_families` 只是声明的预算，不是硬上限。
- 结果由 `paper_id` 确定性生成，重跑不随机换色。

```bash
python tools/pick_color_family.py grammar/color_plans/example_paper_color_plan.json
python tools/pick_color_family.py grammar/color_plans/example_paper_color_plan_3.json
```
