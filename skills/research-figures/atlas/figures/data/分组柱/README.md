# D16 · 分组柱（`grouped_bars`）

**类型**：comparison · category × series -> value
**用途**：2–12 个类别、2–5 个序列，读者要直接读数
**不适用**：类别 >8、或要看分布/不确定性时
**退路**：dot_interval

## 数据契约

- 必需字段：categories, series
- 实现：`studio.grouped_bars`

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`horizontal`、`value_fmt`、`value_labels`、`value_texts`、`bar_colors`、`hatches`、`hline`、`hline_label`、`errors`、`annotations`、`arrows`、`rotate_labels`（默认 `auto`：类别多且名字长时 35°）。`bar_colors` 可给单序列逐柱配色；`value_texts` 可给每根柱自定义多行标签；`annotations` / `arrows` 可加柱间注记与箭头。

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
