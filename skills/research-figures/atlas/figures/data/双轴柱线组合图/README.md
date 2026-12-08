# D78 · 双轴柱线组合图（`dual_axis_bar_line`）

**类型**：x categories × bar series (left axis) + line series (right axis)
**用途**：同一组有序类别上并列呈现两种量纲：分组柱读左轴，带标记折线读右轴
**不适用**：两种量纲可换算到同一轴、或序列超过 4 条时；双轴容易让读者把两条轴的比例关系误读
**退路**：grouped_bars / multi_series_line

## 数据契约

- 必需字段：x, bars, lines
- `draw(ax, x, bars, lines, ...)`：`x` 是类别标签序列；`bars` / `lines` 是 `名称 -> 等长数值序列` 的映射。
- 柱序列默认非负、读左轴；`allow_negative=True` 允许正负柱。
- `bar_axis="right"` 把柱放到右轴、线放到左轴；`stacked=True` 把柱序列堆叠。
- `line_step=True` 画阶梯线；`hlines` 画参考线；`bar_value_labels` /
  `line_value_labels` 标数值；`bar_colors` / `line_colors` 覆盖颜色。
- 顶部图例由柱、线句柄合并而成；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、柱宽、线宽、标记、网格在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
