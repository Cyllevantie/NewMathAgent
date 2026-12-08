# D62 · 剖面曲线 + 背景柱（id: profile_with_bars）

**类型**：x positions × (profile, baseline, bars)，可选阈值线
**用途**：沿有序维度画的剖面折线，底部叠浅色背景柱交代强度/权重，另有一条对照基线与一条阈值线
**不适用**：维度没有顺序；背景柱与曲线量纲差太远、必须双轴时
**退路**：convergence

## 数据契约

- 必需字段：`x`, `profile`, `baseline`, `bars`
- 可选字段：`threshold`（阈值线的 x 位置）
- 四个序列等长且为有限值；`bars` 为非负柱高，`baseline` 超出柱高的部分会被裁到柱内。
- 背景柱分两段：整柱浅色，低于 `baseline` 的部分压深一档，柱高与基线位置可同屏读出。
- `figure.py` 里的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、标记大小在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
