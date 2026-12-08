# D60 · 小型散点矩阵（`pairplot_small`）

**类型**：variables -> 1D arrays
**用途**：2-4 个变量的紧凑散点矩阵：下三角回归散点，对角直方图+KDE，上三角相关系数
**不适用**：变量超过 4 个时改用 D20 散点矩阵，或分成多张
**退路**：scatter_matrix

## 数据契约

- 必需字段：data
- `draw(fig, data)`：`data` 是 `变量名 -> 一维数组` 的映射，所有数组等长。
- `requires`：D49（下三角散点+拟合）+ D54（对角直方图+KDE）。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 组合绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、点大小、分箱、相关系数色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
