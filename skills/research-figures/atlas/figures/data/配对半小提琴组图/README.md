# D55 · 配对半小提琴组图（`paired_split_violin_grid`）

**类型**：feature × two paired groups
**用途**：多个特征的两组分布对照；每特征一栏，左右半小提琴 + 分位数虚线
**不适用**：两组不是配对/同尺度；特征过多时
**退路**：split_raincloud / paired_raincloud

## 数据契约

- 必需字段：features
- `figure.py` 的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
