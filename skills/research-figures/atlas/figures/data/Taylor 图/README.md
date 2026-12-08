# D23 · Taylor 图（`taylor_diagram`）

**类型**：model -> (std, correlation) + observed reference
**用途**：同时比较多个模型或重建结果与参考场的标准差和相关系数
**不适用**：只比较单一误差指标时用散点图或残差图
**退路**：regression_scatter / residual_panel

## 数据契约

- 必需字段：points
- `draw(ax, points)`：`points` 是 `(模型名, 标准差, 相关系数)` 的列表，或 `模型名 -> (标准差, 相关系数)` 的映射；相关系数取 `[-1, 1]`（负值按 0 画在正相关轴上），观测点默认在 `(1, 0)`。
- `demo_data()` 只是合成示例。

## 可选键

除通用键（`title` 等，见 [SKILL.md](../../../SKILL.md#数据驱动的可选键)）外，
本图额外识别：`observed_std`、`rmax`、`colors`、`legend`、`title`。

`points` 是第二位置参数，不是映射；可选键只能通过 `kwargs` 传入。未传的
参考点与色标不会自动补。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、网格在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `serif` 档。
