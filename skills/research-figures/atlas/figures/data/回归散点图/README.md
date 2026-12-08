# D49 · 回归散点图（`regression_scatter`）

**类型**：paired x, y
**用途**：两变量关系、趋势与置信带；散点 + 线性拟合 + 95% 置信带
**不适用**：关系明显非线性、离群点主导或样本太少时
**退路**：scatter_matrix / correlation_matrix

## 数据契约

- 必需字段：x, y
- `figure.py` 的 `draw(...)` 接收调用方数据；`demo_data()` 只是合成示例。

## 可选键

除通用键（`title` / `xlabel` / `ylabel` / `logx` / `logy` / `legend` /
`value_fmt` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`color`、`colorbar_label`、`fit`、`cmap`、`point_size`。

同名键写在 `data` 或 `kwargs` 都行；`kwargs` 优先。未传的判据线、归一化、
色标不会自动补。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json`。
