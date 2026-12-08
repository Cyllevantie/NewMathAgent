# D92 · 极坐标图（`polar_plot`）

**类型**：curve + a -> polar grid
**用途**：变量以极坐标 (r, θ) 给出时：极角每 30° 一条网格线、半径 1/2/3 三圈，用来展示心脏线等极坐标曲线并标出关键点
**不适用**：数据是直角坐标 (x, y) 时用普通折线/散点图；需要比较多个类别时用雷达图
**退路**：radar / multi_series_line

## 数据契约

- 必需字段：curve, a
- `draw(ax, data)`：`ax` 是 `projection="polar"` 的轴；`data` 是 `{"curve": "cardioid", "a": 1.0}`，`a` 为有限正数。
- 曲线为心脏线 r = a(1+cosθ)，θ 从 0 到 2π；关键点 P 固定在 θ = π/3 处（r = 1.5a）。
- 极角网格每 30° 一条，外圈标注 0、π/6、π/3、π/2、…、11π/6；半径网格为 1、2、3；极轴（θ=0 射线）用箭头标出并注记 θ。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、网格、线宽、关键点位置在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
