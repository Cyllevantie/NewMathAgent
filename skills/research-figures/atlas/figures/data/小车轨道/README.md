# D87 · 小车轨道（`cart_track`）

**类型**：cart schematic · velocity label + flag toggle + displacement marks
**用途**：水平轨道上小车的运动示意：车顶小旗、向右的速度箭头、轨道下方的虚线与两端短竖线位移标记
**不适用**：需要定量的位移-时间曲线，或多物体受力分析时
**退路**：schematic_generic

## 数据契约

- 必需字段：velocity_label, show_flag, track_marks
- `draw(ax, data)`：`data` 是 `{"velocity_label": str, "show_flag": bool, "track_marks": bool}`；速度箭头标签直接写拉丁量名（如 `"v"`），不需要 `$...$`。
- `show_flag=False` 时车顶不画小旗；`track_marks=False` 时轨道下方不画虚线位移标记。
- `draw` 会在传入的 `Axes` 上关闭坐标轴、设等比例并锁定 6.0×4.4 的绘图范围。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、小车几何在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
