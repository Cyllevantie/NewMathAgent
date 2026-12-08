# D01 · 场热力图（`field_heatmap`）

**类型**：field · grid: x × y -> z
**用途**：二维场的逐格读数；行列是离散网格或需要锚定具体格点
**不适用**：场里有明确阈值/前沿、需要读等值线形状时
**退路**：field_contour

## 数据契约

- 必需字段：x, y, z
- 实现：`studio.field_panel(kind='heatmap')`

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 这张图的绘制脚本 + 本图全部样式常量（可直接运行） |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前样式的示例图 |

## 调样式

本图没有外部样式文件：颜色、字体、字号、画布、线宽、色阶、3D 视角
全部在 `figure.py` 顶部的 `STYLE` 里。改完直接运行本文件夹的 `figure.py`。

## Panel 入口

```python
draw(ax, {"r": r, "t": t, "C": z})
```

- `r` / `t` / `C` 是 `(x, y, z)` 网格；`z.shape == (len(y), len(x))`。
- 可选：`quantity`（默认 `"moisture"`）、`level` / `level_label`、`colorbar_label`、`xlabel`、`ylabel`。
  温度场传 `quantity="temperature"`；`level=None` 时不画判据线。
- 默认视觉与旧 demo 一致；`demo()` 仍用 moisture 演示。
