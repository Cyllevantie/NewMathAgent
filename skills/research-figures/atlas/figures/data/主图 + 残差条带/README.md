# D47 · 主图 + 残差条带（`diagnostic_strip`）

**类型**：composition · one main panel + residual/error strip
**用途**：预测/拟合图要同时交代误差和偏差
**不适用**：没有独立残差/误差数据时
**退路**：prediction_marginal

## 数据契约

- 必需字段：main, diagnostics
- 实现：`studio.diagnostic_strip`

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 这张图的绘制脚本 + 本图全部样式常量（可直接运行） |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前样式的示例图 |

## 调样式

本图没有外部样式文件：颜色、字体、字号、画布、线宽、色阶、3D 视角
全部在 `figure.py` 顶部的 `STYLE` 里。改完直接运行本文件夹的 `figure.py`。
