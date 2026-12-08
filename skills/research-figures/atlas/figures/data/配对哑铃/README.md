# D08 · 配对哑铃（`paired_dumbbell`）

**类型**：distribution · paired: subject × before/after
**用途**：配对样本量小、每对都要看见；雨云图太密时
**不适用**：样本量很大且分布形状是主要信息时
**退路**：paired_raincloud

## 数据契约

- 必需字段：before, after, subject_id
- 实现：`studio.paired_dumbbell`

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`labels`、`row_labels`、`ylabel`。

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
