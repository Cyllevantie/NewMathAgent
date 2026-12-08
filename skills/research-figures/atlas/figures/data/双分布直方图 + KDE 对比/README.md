# D58 · 双分布直方图 + KDE 对比（`hist_kde_compare`）

**类型**：two group distributions
**用途**：两组观测的分布对比：叠加直方图 + KDE 曲线
**不适用**：组数超过三组；样本太少时
**退路**：histogram_kde / distribution_box

## 数据契约

- 必需字段：groups
- `figure.py` 的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`（D59 用 serif 版式）。
