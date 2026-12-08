# D77 · 热图 + 侧条形图（`heatmap_side_bar`）

**类型**：rows × columns -> matrix + column_groups + side_values
**用途**：同一个矩阵既要看列分组下的块状结构，又要在同一行序上比较逐行汇总值
**不适用**：行汇总值没有解释力，或列没有分组时用普通热力图；需要逐格写数字时用带数字矩阵热力图
**退路**：heatmap

## 数据契约

- 必需字段：rows, columns, matrix, column_groups, side_values
- `draw(fig, data, ...)`：`data` 是 `{"rows": [...], "columns": [...], "matrix": [[...]], "column_groups": [...], "side_values": [...], "side_label": "行汇总值"}`。
- `matrix` 的形状是 `len(rows) × len(columns)`；`column_groups` 与 `columns` 等长，相邻同组列在顶部色带上连成一段；`side_values` 与 `rows` 等长。
- `matrix` 用双向色阶（`RdBu_r`，以 0 为中心）；列分组色取 SERIES 前 3 色，侧条形取 `#B45309`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、面板位置、条高和格线在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
