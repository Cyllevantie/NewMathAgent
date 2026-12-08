# D85 · 连接体（`connected_bodies`）

**类型**：mass_labels + show_friction + show_acceleration
**用途**：水平桌面上物块经桌边定滑轮用绳连接悬挂物块，只标注加速度与摩擦力的方向
**不适用**：需要完整受力分析（重力、支持力、张力）或多滑轮组、斜面连接体时
**退路**：schematic_generic

## 数据契约

- 必需字段：mass_labels, show_friction, show_acceleration
- `draw(ax, data)`：`data` 是 `{"mass_labels": ["A", "B"], "show_friction": true, "show_acceleration": true}`；两个标签依次对应桌面物块与悬挂物块。
- `show_friction` 控制 A 所受向左摩擦力 f 的箭头；`show_acceleration` 控制 A 向右、B 向下的加速度 a 箭头。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、箭头头部在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
