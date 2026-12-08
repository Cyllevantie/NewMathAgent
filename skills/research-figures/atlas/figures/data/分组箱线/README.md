# D09 · 分组箱线（`distribution_box`）

**类型**：distribution · groups × observations
**用途**：多组分布比较、离群点和四分位是重点
**不适用**：样本量 <5、或需要看双峰时
**退路**：distribution_strip

## 数据契约

- 必需字段：groups
- 实现：`studio.distribution_box`

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 这张图的绘制脚本 + 本图全部样式常量（可直接运行） |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前样式的示例图 |

## 调样式

本图没有外部样式文件：颜色、字体、字号、画布、线宽、色阶、3D 视角
全部在 `figure.py` 顶部的 `STYLE` 里。改完直接运行本文件夹的 `figure.py`。
