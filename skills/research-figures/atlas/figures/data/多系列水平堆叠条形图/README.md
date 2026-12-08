# D56 · 多系列水平堆叠条形图（`multi_stacked_bar`）

**类型**：category × multiple components
**用途**：每个类别由多个组成部分堆叠，横向比较总量与构成
**不适用**：组成部分不共享同一总量；类别过多时
**退路**：stacked_composition / grouped_bars

## 数据契约

- 必需字段：categories, components
- `figure.py` 的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
