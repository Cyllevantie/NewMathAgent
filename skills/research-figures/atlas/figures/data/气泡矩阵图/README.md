# D64 · 气泡矩阵图（id: dot_matrix_heatmap）

**类型**：rows × columns -> value in [-1, 1]（每格一枚固定大小圆点）
**用途**：中等规模矩阵看整体模式与少数强格，颜色编码发散数值，点大小不承载信息
**不适用**：需要读精确数值时用带数字矩阵热力图；列数过多、点会拥挤时
**退路**：annotated_heatmap

## 数据契约

- 必需字段：rows, columns, values
- `draw(ax, data)`：`rows` 与 `columns` 是标签列表，`values` 是形状为
  `len(rows) × len(columns)` 的二维数组，数值落在 `[-1, 1]`。
- `values` 中的 NaN 视为缺失格，不画点。
- 可选：`cmap`、`vmin`、`vmax`、`colorbar`、`colorbar_label`、`xlabel`、
  `ylabel`、`dot_size`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、点径、线宽、色阶、色标位置在 `figure.py` 的 `STYLE` 里；
字体/字号共用 `styles/typography.json` 的 `zh` 档。
