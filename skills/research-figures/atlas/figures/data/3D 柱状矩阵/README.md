# D73 · 3D 柱状矩阵（`bar3d_matrix`）

**类型**：grid: months × years -> values
**用途**：两个离散维度（如月份 × 年份）的逐格数值需要同时用柱高和柱色表达
**不适用**：格点超过约 15 × 8 时遮挡严重；只有一维类别时用普通柱图
**退路**：heatmap

## 数据契约

- 必需字段：months, years, values
- `draw(fig, data, ...)`：`data` 是 `{"months": [...], "years": [...], "values": [[...]]}`；`values` 的形状为 `(len(years), len(months))`，每格一根柱，柱色按数值连续映射；可选 `xlabel` / `ylabel` / `zlabel`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、柱宽、视角、色阶、墙面与网格在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
