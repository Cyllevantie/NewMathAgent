# D13 · 场分窗半小提琴（`field_split_raincloud`）

**类型**：distribution · grid: x × y -> z；按时间窗分组，按空间带劈开
**用途**：温度/浓度场要表达“每个时间窗内中心区与表面区的分布差”，而不是画两张热力图；options.anomaly=true 先减径向均值（ΔT）
**不适用**：相关性矩阵本身是 claim 时（确定性场的空间自相关是构造出来的，不要硬做相关矩阵）
**退路**：field_raincloud

## 数据契约

- 必需字段：x, y, z
- 实现：`studio.field_split_raincloud`

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`windows`、`bands`、`n_windows`、`band_labels`、`logx`、`xlim`、`anomaly`。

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
