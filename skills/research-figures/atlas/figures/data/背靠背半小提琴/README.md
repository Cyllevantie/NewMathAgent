# D12 · 背靠背半小提琴（`split_raincloud`）

**类型**：distribution · category × (two observation arrays)
**用途**：每个类别下要对比两组分布（如中心 vs 表面、前窗 vs 后窗）；sci-box 05 的背靠背半小提琴语法
**不适用**：需要散点/原始个体时（用 raincloud）；两组样本量差很多时先说明
**退路**：raincloud

## 数据契约

- 必需字段：groups
- 实现：`studio.split_raincloud`

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`labels`、`colors`、`legend`、`logx`、`xlim`。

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
