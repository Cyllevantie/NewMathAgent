# D68 · 敏感性点图小倍图（id: sensitivity_dot_grid）

**类型**：panels × (category -> value)，每格一条参照线
**用途**：并排比较多组方案在同一指标上的落点，红色虚线标出参照值，一眼看出哪些方案偏离基准
**不适用**：需要展示分布、区间或显著性时；单个面板类别超过 8 个时
**退路**：dot_interval / sensitivity_tornado

## 数据契约

- 必需字段：panels
- `panels` 是列表，每项含：
  - `labels`：类别名，从上到下排列；
  - `values`：与 `labels` 等长的指标值；
  - `reference`：参照值，画成红色虚线。
- `draw(fig, data, xlabel=..., ncols=2, highlight=0)`：顶层可选 `xlabel`（默认“折外平均 Spearman”），单个面板也可用 `xlabel` 覆盖；`highlight` 指定加粗的类别下标，默认第一项，传 `None` 则不加粗。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、点大小、参照线虚线、面板间距在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
