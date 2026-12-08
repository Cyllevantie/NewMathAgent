# D22 · ROC 曲线（`roc_curve`）

**类型**：diagnostic · binary label × score
**用途**：真实二分类标签 + 连续分数；比较分类器
**不适用**：任务几乎完美可分（AUC≈1）时，ROC 没有信息量
**退路**：prediction_marginal

## 数据契约

- 必需字段：y_true, y_score
- 实现：`studio.roc_panel`

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 这张图的绘制脚本 + 本图全部样式常量（可直接运行） |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前样式的示例图 |

## 调样式

本图没有外部样式文件：颜色、字体、字号、画布、线宽、色阶、3D 视角
全部在 `figure.py` 顶部的 `STYLE` 里。改完直接运行本文件夹的 `figure.py`。
