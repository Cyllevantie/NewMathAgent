# D53 · 箱线均值折线图（`box_mean_line`）

**类型**：ordered group × observations
**用途**：有序组的箱线（25–75%、1.5IQR 须、中位线）+ 均值折线，强调趋势
**不适用**：组序没有实际含义；只关心单个分布时
**退路**：distribution_box / boxplot

## 数据契约

- 必需字段：groups, labels
- `figure.py` 里的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、标记大小在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
