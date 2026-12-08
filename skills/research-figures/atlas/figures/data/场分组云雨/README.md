# D11 · 场分组云雨（`field_raincloud`）

**类型**：distribution · grid: x × y -> z，按时间或空间分组
**用途**：场数据的 claim 是“分布怎么移动/变窄”，不是逐格读数：把每个时间（或每个半径带）的切片画成一组雨云
**不适用**：需要精确读出某一条等值线位置时（配一张剖面/场图，不要只靠分布）
**退路**：field_contour

## 数据契约

- 必需字段：x, y, z
- 实现：`studio.field_raincloud`

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`group_by`、`groups`、`times`、`n_groups`、`group_labels`、`reference`、`reference_label`、`logx`、`value_labels`、`value_fmt`。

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
