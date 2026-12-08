# D93 · 滚轮轨迹图（`roulette_curve`）

**类型**：{r, periods} -> cycloid
**用途**：讲解圆沿直线滚动时圆周上一点的轨迹：用摆线、滚动圆与半径/角度标注说明参数关系
**不适用**：需要比较真实数据轨迹或多组轨迹时，用相轨迹（D27）
**退路**：trajectory

## 数据契约

- 必需字段：r, periods
- `draw(ax, data)`：`data` 是 `{"r": float, "periods": float}`；`r` 为滚动圆半径（> 0），`periods` 为摆线周期数（≥ 0.5，才能画出 t=π 处的滚动圆）。
- `demo_data()` 只是合成示例：r=1.0、periods=1.0。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、虚线间隔、θ 弧半径在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
