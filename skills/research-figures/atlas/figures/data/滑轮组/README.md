# D84 · 滑轮组（`pulley_system`）

**类型**：labels -> pulley schematic
**用途**：定滑轮与动滑轮组成的提升装置示意：绳绕两轮、动滑轮下挂重物、自由端向下施力
**不适用**：需要多个滑轮组或滑轮与斜面、小车组合时另画
**退路**：schematic_generic

## 数据契约

- 必需字段：mass_label, fixed_label, movable_label
- `draw(ax, data)`：`data` 是 `{"mass_label": "m", "fixed_label": "定滑轮", "movable_label": "动滑轮"}`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、滑轮半径、绳宽与箭头线宽在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
