# D50 · 下三角相关矩阵（`grouped_correlation_matrix`）

**类型**：correlation matrix + variable groups
**用途**：相关结构 + 变量分组；方块大小/颜色表示相关强度，右侧括号标组
**不适用**：变量太多标签读不清；只关心两个变量时
**退路**：correlation_matrix / heatmap

## 数据契约

- 必需字段：corr, variables
- `figure.py` 的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
