# D71 · 敏感性点图（`sensitivity_dot`）

**类型**：labels -> values + optional reference
**用途**：一组方案在同一指标上的水平点图对比，用红色虚线标出参照值
**不适用**：需要同时比较多个指标/多组面板时用 D68 敏感性点图小倍图
**退路**：dot_interval

## 数据契约

- 必需字段：labels, values
- `draw(fig, data, ...)`：`data` 是 `{"labels": [...], "values": [...], "reference": float}`；`labels`/`values` 等长，可选 `xlabel`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、点大小、网格在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
