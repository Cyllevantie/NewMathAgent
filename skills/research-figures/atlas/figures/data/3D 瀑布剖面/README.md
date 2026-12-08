# D96 · 3D 瀑布剖面（`waterfall3d`）

**类型**：series -> 3D 剖面瀑布（x 位置 × y 批次 -> z 数值）
**用途**：多批次或多时刻的剖面沿 y 轴错位排布，用半透明填充幕布加顶部曲线展示剖面形态随批次的变化
**不适用**：只有一两条剖面时用 D05 多时刻剖面族；需要连续曲面而不是离散剖面时用 D25 3D 响应面
**退路**：profiles（D05 多时刻剖面族）

## 数据契约

- 必需字段：series
- `draw(fig, data)`：`data = {"series": [{"label": "批次 1", "x": [...], "y": [...], "color": "可选"}], "ylabel": "数值"}`。
  - 每个 series 是一条剖面：`x` 是剖面位置，`y` 是该位置上的数值（画到 z 轴），`label` 是 y 轴上的批次名。
  - `series` 按顺序从前往后排；第 1 条离观察者最近、颜色最深，最后一条最远、颜色最浅。
  - 可选 `color` 覆盖该条剖面的幕布与曲线颜色；可选 `base` 指定幕布下沿（默认 0）。
  - `ylabel` 是数值轴（z 轴）标题，默认“数值”；`xlabel` / `batch_label` 可覆盖“位置”“批次”。
- `demo_data()` 只是合成示例：6 条剖面 × 120 点 × 3 个峰。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、视角、幕布透明度、线宽、网格在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。`view` 控制 elev/azim，`layer_front` / `layer_back` 控制前后层渐变的两端，`accent` 用于前排剖面最高点的强调色。
