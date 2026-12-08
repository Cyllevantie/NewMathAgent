# D95 · 注释折线图（`annotated_line`）

**类型**：series -> {label, x, y, color?} + reference / bands / markers / annotations
**用途**：两条累计/趋势折线同屏对比，用参考虚线、区间色带和转折点标注关键信息
**不适用**：序列超过 3 条或不需要任何注释时用多序列折线图 D69
**退路**：multi_series_line

## 数据契约

- 必需字段：series（至少 1 条，每条 `{"label": str, "x": [...], "y": [...]}`，`x`/`y` 等长且不少于 2 个点；可选 `color`）
- 可选字段：
  - `reference`：`{"y": float, "label": str}`，水平参考虚线
  - `bands`：`[{"x0": float, "x1": float, "color": str?, "label": str?}]`，半透明区间色带
  - `markers`：`[{"x": float, "y": float, "label": str?}]`，空心圆 + 竖直虚线 + 文字
  - `annotations`：`[{"x": float, "y": float, "text": str}]`，圆角文字框，支持 `\n` 换行
- `draw(ax, data, ...)`：在给定 `ax` 上绘制；`xlabel`/`ylabel` 可覆盖 `data` 里的轴名。
- `categories` 可给类目轴标签（`category_positions` 默认取 series 的 x 位置，`rotate` 控制旋转）；`reference.color` 可改参考线颜色。
- 四周按数据范围的 8% 留白；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色带透明度、标记大小、注释框在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
