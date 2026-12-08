# D21 · 预测-观测边缘图（`prediction_marginal`）

**类型**：group -> (actual, predicted) paired arrays
**用途**：预测值与观测值的一致性，带顶部/右侧 Hist+KDE 边缘分布和 R²/RMSE
**不适用**：样本少于 20 时 KDE 不可靠；只需要残差时用 residual_panel
**退路**：residual_panel / regression_scatter

## 数据契约

- 必需字段：data
- `draw(fig, data)`：`data` 是 `组名 -> (actual, predicted)` 的映射，两组数组等长；`order`、`colors`、`title` 可选。
- `colors` 是按 `order` 排列的两色列表；默认 `STYLE["colors"]`（蓝/赭）。五色家族由
  `tools/apply_color_family.py` 物化进 `STYLE["colors"]`，本图没有单独的模型选择器。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、分箱在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
