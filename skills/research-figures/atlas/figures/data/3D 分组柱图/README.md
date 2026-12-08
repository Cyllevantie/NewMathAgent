# D75 · 3D 分组柱图（`bar3d_grouped`）

**类型**：grid: (variable1, variable2) -> values + 0–4 group index per cell
**用途**：两个离散维度的格点上比较一个数值，并按类别给柱子上色
**不适用**：格点超过 12×12 时后柱遮挡严重；需要并排比较多个序列时用二维分组柱
**退路**：grouped_bars / heatmap

## 数据契约

- 必需字段：variable1, variable2, values, groups
- `draw(fig, data, ...)`：`data` 是
  `{"variable1": [...], "variable2": [...], "values": [[...], ...], "groups": [[...], ...]}`；
  `values` 与 `groups` 的形状都是 `(len(variable2), len(variable1))`，`groups` 取 0–4 的整数类别。
- 每个格点只画一根柱：柱高取 `values`，颜色取 `groups` 对应的 `STYLE["group_colors"]`；
  `values` 为 NaN 或非正时跳过该格点。
- 可选 `group_names`（图例文字）、`xlabel` / `ylabel` / `zlabel`、`legend`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

柱宽柱深、五档类别色、视角、墙面与网格在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
