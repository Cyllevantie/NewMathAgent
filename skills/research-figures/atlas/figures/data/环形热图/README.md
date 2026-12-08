# D33 · 环形热图（`circular_heatmap`）

**类型**：values (rings × items) + item labels + group counts
**用途**：对象沿圆周分组、多个指标做同心环；每个环有独立双向色阶
**不适用**：对象少于 8 个时环会显得空；只比较 2-3 个指标时普通热图更直接；逐对象文字超过 40 个时自动隐藏，只保留分组图例
**退路**：heatmap / correlation_matrix

## 数据契约

- 必需字段：values
- `draw(fig, values, items, rings=..., groups=...)`：`values` 形状为 `(指标数, 对象数)`；`groups` 是 `(标签, 颜色, 数量)`，数量之和等于对象数；`rings` 是每个环的 `(名称, 颜色)`。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `serif` 档。
