# D54 · 直方图 + 密度曲线（`histogram_kde`）

**类型**：one numeric variable
**用途**：看单变量分布形状（偏态/双峰/离群）；频数直方图叠加 KDE
**不适用**：样本太少（<20）；只关心均值/中位数时
**退路**：distribution_box

## 数据契约

- 必需字段：values
- `figure.py` 的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
