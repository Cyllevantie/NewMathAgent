# D03 · 场剖面瀑布（`field_waterfall`）

**类型**：field · grid: x × y -> z
**用途**：场随时间的演化用一组剖面表达；不需要逐格热力图
**不适用**：需要逐格极值或纹理时
**退路**：field_heatmap

## 数据契约

- 必需字段：x, y, z
- 实现：`studio.field_waterfall_panel`

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`times`、`n_profiles`、`direct`、`legend_loc`、`legend_ncol`、`legend_bbox`、`ylim`、`hline`、`hline_label`。

同名键写在 `data` 或 `kwargs` 都行；`kwargs` 优先。未传的判据线、归一化、
色标不会自动补。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 这张图的绘制脚本 + 本图全部样式常量（可直接运行） |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前样式的示例图 |

## 调样式

本图没有外部样式文件：颜色、字体、字号、画布、线宽、色阶、3D 视角
全部在 `figure.py` 顶部的 `STYLE` 里。改完直接运行本文件夹的 `figure.py`。
