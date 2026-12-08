# D70 · 均值点图（`mean_dot_plot`）

**类型**：positions -> mean, lower, upper + optional reference
**用途**：有序候选的均值与上下范围需要同时展示，并可附一条参考线
**不适用**：没有范围/须线时用普通点图；需要逐项标注多个指标时用多面板点区间图
**退路**：dot_interval

## 数据契约

- 必需字段：positions, mean, lower, upper
- `draw(ax, positions, mean, lower, upper, ...)`：四个数组等长，且 `lower <= mean <= upper`；可选 `reference`、`annotation`、`note`、`xlabel`、`ylabel`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、点大小、网格在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
