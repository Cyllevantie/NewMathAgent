# D89 · 悬挂平衡（`suspension_equilibrium`）

**类型**：angle + mass_label + anchor_labels[2]
**用途**：两根绳从天花板上的两个固定点 A、B 汇于 C、C 下用竖直绳悬挂重物的静力平衡示意；C 点用弧线标出两绳夹角
**不适用**：需要逐物体画重力、支持力、张力箭头时用受力分析图；三根及以上绳、滑轮组或多物体系统不适用
**退路**：schematic_generic

## 数据契约

- 必需字段：angle, mass_label, anchor_labels
- `draw(ax, data)`：`data` 是 `{"angle": 60.0, "mass_label": "m", "anchor_labels": ["A", "B"]}`；`angle` 为两绳在 C 点的夹角（度），`anchor_labels` 依次是左、右固定点标签，必须恰好两个。
- 示意图使用固定数据坐标系 x ∈ [0, 6]、y ∈ [0, 4.4]，调用方传入已设为等比例的空白 Axes。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、天花板剖面线、绳长与重物尺寸都在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
