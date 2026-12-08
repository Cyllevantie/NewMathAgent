# D90 · 圆锥曲线（`conic_sections`）

**类型**：panels -> 有序面板名列表（ellipse / parabola / hyperbola）

**用途**：同一行并置椭圆、抛物线、双曲线，标出两个焦点、准线与渐近线，用于解析几何的直观对照

**不适用**：需要画三维截交线或立体圆锥时用三维几何类图；需要散点拟合时用回归散点图

**退路**：schematic_generic

## 数据契约

- 必需字段：`panels`
- `draw(fig, data)`：`data` 是 `{"panels": ["ellipse", "parabola", "hyperbola"]}`；按列表顺序从左到右排面板，可只取其中 1–3 个，面板名不能重复拼写错误。
- 面板形状固定：椭圆 `a=2.0`、`b=1.3`；抛物线 `p=1.0`、`x∈[-2.15, 2.15]`；双曲线 `a=b=1.0`、`t∈[-1.22, 1.22]`。这三套几何参数在 `STYLE` 里，改比例时只改那里。
- `demo_data()` 只是合成示例，三个面板全开。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、点大小、虚线节距、面板间距与几何参数都在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。曲线色为 `curve_color`，焦点色为 `focus_color`，辅助虚线色为 `aux_color`，坐标轴色为 `axis_color`。
