# D123 时间分解条形图（`time_breakdown_bar`）

**类型**：panel -> `draw(ax, data)`

**用途**：比较几种方案的耗时构成；每行一根横向堆叠条，段内标数值、右端标总计，阶段颜色共用一套图例。

**不适用**：只要总量排名用 D72；连续时间曲线用 D51/D95；资源占用块用 D121。

**退路**：horizontal_stacked_bar

## 数据契约

- 必需字段：`rows`
- 每行：`label`，`segments`（每段 `label`、`value`），可选 `total`、`show_total`、`note`；不给 `total` 时用各段之和，`note` 在轴右端写结论短语。
- 可选 `xlabel`、`bar_height`、`min_label`（段内标数值的最小占比）、`legend_loc`、`note_color`、`note_size`。
- 段名是图例的唯一键；不同行中同名段共用颜色。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

条高在 `bar_height`，段内数值阈值在 `min_label`；画布与 axes 位置在 `STYLE`。
