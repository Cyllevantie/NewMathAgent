# D17 · 堆叠组成（`stacked_composition`）

**类型**：composition · category × component -> value (sum meaningful)
**用途**：组成/占比，且各类别总和有明确意义
**不适用**：总和没有意义、或组件 >6 时
**退路**：grouped_bars

## 数据契约

- 必需字段：categories, components
- 实现：`studio.stacked_composition`

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`normalize`、`legend`、`hatches`、`show_values`、
`value_components`、`value_fmt`、`value_min`、`label_size`、`show_total`、
`total_fmt`。`hatches=[]` 关闭默认斜线；`value_components` 只给指定组件
加段内标签；`show_total` 在柱顶写合计。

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
