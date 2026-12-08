# D30 · CV ROC + 波动带（`roc_curve_ci`）

**类型**：model -> list of fold ROC curves (fpr, tpr) or (y_true, y_score)
**用途**：多模型交叉验证 ROC 对比，展示折间波动、均值曲线与 AUC
**不适用**：只有一条 ROC 曲线；没有折级结果时
**退路**：roc_curve

## 数据契约

- 必需字段：curves
- `draw(fig, curves, metrics=..., caption=...)`：`curves` 是 `模型名 -> 每折曲线列表`；每折可以是 `(fpr, tpr)` 或 `(y_true, y_score)`。`metrics`（指标表）和 `caption` 是可选参数，示例不启用。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、网格在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
