# D52 · 雨云图（`raincloud_panel`）

**类型**：group × observations
**用途**：按组比较分布形状：半小提琴 + 箱线 + 散点
**不适用**：每组观测太少（<5）无法估密度；只关心一个中位数时
**退路**：distribution_box

## 数据契约

- 必需字段：groups
- `figure.py` 里的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、标记大小在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
