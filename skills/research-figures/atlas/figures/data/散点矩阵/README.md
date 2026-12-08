# D20 · 散点矩阵（`scatter_matrix`）

**类型**：relationship · observations × variables
**用途**：4–8 个连续变量的联合结构；要看非线性/离群
**不适用**：变量 >8 或样本量巨大（用 hexbin/密度）
**退路**：correlation_matrix

## 数据契约

- 必需字段：variables, observations
- 实现：`studio.scatter_matrix`

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 这张图的绘制脚本 + 本图全部样式常量（可直接运行） |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前样式的示例图 |

## 调样式

本图没有外部样式文件：颜色、字体、字号、画布、线宽、色阶、3D 视角
全部在 `figure.py` 顶部的 `STYLE` 里。改完直接运行本文件夹的 `figure.py`。
