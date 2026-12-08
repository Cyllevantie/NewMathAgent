# D26 · 3D 曲面 + 投影（`surface3d_projection`）

**类型**：3d · grid: x × y -> z
**用途**：3D 曲面 + 二维投影/切片配套，避免投影歧义
**不适用**：没有二维投影、读者无法读值时
**退路**：surface3d

## 数据契约

- 必需字段：x, y, z
- 实现：`studio.surface3d_panel(projection_ax=...)`

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 这张图的绘制脚本 + 本图全部样式常量（可直接运行） |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前样式的示例图 |

## 调样式

颜色、画布、线宽、色阶、3D 视角在 `figure.py` 顶部的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。改完直接运行本文件夹的 `figure.py`。
