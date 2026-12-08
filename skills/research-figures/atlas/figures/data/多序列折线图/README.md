# D69 · 多序列折线图（`multi_series_line`）

**类型**：series -> {x, y, color?, marker?, linestyle?}
**用途**：多条命名序列随有序名次变化，用颜色、标记和线型区分
**不适用**：序列超过 8 条或名次点过多时；只有一条序列时用普通折线
**退路**：grouped_bars / sampled_bars

## 数据契约

- 必需字段：series
- `draw(ax, series, ...)`：`series` 是 `名称 -> {"x": [...], "y": [...], ...}`；`x`/`y` 等长且至少 2 点；可选 `color` / `marker` / `linestyle`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、标记、网格在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
