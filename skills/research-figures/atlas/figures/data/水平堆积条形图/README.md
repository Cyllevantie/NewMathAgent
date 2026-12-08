# D51 · 水平堆积条形图（`horizontal_stacked_bar`）

**类型**：category × two additive parts
**用途**：每个类别由两段构成，需要同时比较总量和构成时
**不适用**：两段不共享同一总量；类别很多且标签读不清时
**退路**：grouped_bars / stacked_composition

## 数据契约

- 必需字段：categories, part_a, part_b
- `figure.py` 里的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、标记大小在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
