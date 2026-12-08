# D15 · 抽样柱（`sampled_bars`）

**类型**：comparison · x × series（按选定的 x 抽样）
**用途**：时间序列只在少数检查点（起点/峰值/终点）比较，不需要连续轨迹；不需要连续折线时用它替代 profiles
**不适用**：claim 依赖连续变化/斜率/交点；抽样点会把这些信息丢掉
**退路**：profiles

## 数据契约

- 必需字段：x, series, series_labels
- 实现：`studio.sampled_bars`

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`times`、`n_samples`、`category_fmt`、`horizontal`、`value_fmt`、`value_labels`、`hatches`、`hline`、`hline_label`。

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
