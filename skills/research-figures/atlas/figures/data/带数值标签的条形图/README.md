# D72 · 带数值标签的条形图（`labeled_bar`）

**类型**：categories -> values
**用途**：20–25 个有序类别对比同一指标，读者要逐根读出柱高数值
**不适用**：类别超过 30、标签过长无法竖排、或需要比较多个序列时
**退路**：dot_interval

## 数据契约

- 必需字段：categories, values
- `draw(fig, data, ...)`：`data` 是 `{"categories": [...], "values": [...], "ylabel": "..."}`；`categories`/`values` 等长，可选 `ylabel`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、柱宽、数值标签偏移在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。类别名为纯中文时默认一字一行竖排，`draw(..., stack_labels=False)` 可关闭。
