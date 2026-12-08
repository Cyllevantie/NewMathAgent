# D18 · 带数字矩阵热力图（`annotated_heatmap`）

**类型**：comparison · rows × columns -> values（二维矩阵，逐格数值）
**用途**：矩阵不大（默认 10×8 抽样，可自行决定；每格数值是证据）：参数×情景、C×T 粗网格、敏感性表；格子里写数字
**不适用**：矩阵太大且不需要逐格读数；或只是色块结构时用普通 heatmap
**退路**：heatmap

## 数据契约

- 必需字段：rows, columns, matrix
- 实现：`studio.heatmap_panel(annotate=True)`
- 尺寸下限：至少 6 格且行列都 ≥2；2×2 会直接报错（4 格不是热力图），改用 grouped_bars 或表格。

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`max_rows`、`max_cols`、`annotate`、`cmap`、`quantity`、
`colorbar_label`、`label_rotation`、`value_fmt`、`correlation`。

矩阵字段 `rows` / `columns` / `matrix`（别名 `cols` / `vals` / `values`）
只从 `data` 读，不走 `kwargs`；其余可选键写在 `data` 或 `kwargs` 都行，
`kwargs` 优先。未传的判据线、归一化、色标不会自动补。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 这张图的绘制脚本 + 本图全部样式常量（可直接运行） |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前样式的示例图 |

## 调样式

本图没有外部样式文件：颜色、字体、字号、画布、线宽、色阶、3D 视角
全部在 `figure.py` 顶部的 `STYLE` 里。改完直接运行本文件夹的 `figure.py`。
