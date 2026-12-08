# D65 · 密度散点 + 拟合线（id: density_scatter_fit）

**类型**：paired x, y
**用途**：大样本下两变量的一致性/校准诊断；半透明散点看密度，拟合线看趋势，y=x 参考线看偏离，右下角汇总 n、斜率、相关系数与标准差比
**不适用**：样本少于约 500 时散点密度不足以成云；需要置信带或残差结构时改用回归散点图
**退路**：regression_scatter / prediction_marginal

## 数据契约

- 必需字段：x, y；两者等长一维数组，至少 2 对有限值，且都需有变化。
- `draw(ax, x, y, *, xlabel, ylabel, title, limit, identity, stats)`：`limit` 为两轴共用的取值范围，缺省按数据范围留 6% 边距；`identity` 控制 y=x 参考线；`stats` 控制右下角标注。
- 标注统计量默认由数据现算；`stats_text` 可传字符串或字符串列表，`stats_pos` 改位置，`stats_size`/`stats_linespacing` 改字号与行距，用于回归公式、ρ/R² 等自定义注记。
- `demo_data()` 只是合成示例（5000 点），不代表真实业务口径。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色（散点/拟合线/参考线/文字）、点大小与透明度、线宽、虚线节奏、画布尺寸在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。示例的轴窗口由 `STYLE["demo_limit"]` 控制，调用方也可通过 `draw(..., limit=...)` 覆盖。
