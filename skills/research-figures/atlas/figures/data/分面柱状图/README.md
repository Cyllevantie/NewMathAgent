# D140 分面柱状图（`faceted_bars`）

**类型**：subfigure -> `draw(fig, data)`

**用途**：2–3 个面板各自是一组柱/直方图，共享类别或各自数值轴。

**不适用**：单面板柱图用 D72；共享 x 的折线分面用 D68；多指标堆叠柱用 D16。

**退路**：grouped_bars

## 数据契约

- 必需字段：`panels`
- 每个 panel：`values`，加 `x`（数值轴）或 `categories`（类别轴）；可选 `title`、`ylabel`、`xlabel`、`reference`、`value_labels`、`value_fmt`、`value_texts`、`colors`、`bar_width`。
- 直方图用 `x` + `bar_width`；类别柱用 `categories` + `rotate`。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
