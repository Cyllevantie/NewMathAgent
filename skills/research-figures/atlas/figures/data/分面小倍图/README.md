# D06 · 分面小倍图（`small_multiples`）

**类型**：profile · facet: group × x -> y
**用途**：序列多、共享坐标比较形状；比一张拥挤的折线图清楚
**不适用**：只有 2–3 条序列时
**退路**：profiles

## 数据契约

- 必需字段：x, series, facet
- 实现：`studio.small_multiples`

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 这张图的绘制脚本 + 本图全部样式常量（可直接运行） |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前样式的示例图 |

## 调样式

本图没有外部样式文件：颜色、字体、字号、画布、线宽、色阶、3D 视角
全部在 `figure.py` 顶部的 `STYLE` 里。改完直接运行本文件夹的 `figure.py`。
