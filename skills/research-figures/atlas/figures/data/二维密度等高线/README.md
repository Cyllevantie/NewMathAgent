# D97 · 二维密度等高线（`kde_contour`）

**类型**：points (N,2) -> 2D KDE density field
**用途**：二维散点存在聚集或多峰结构，要看密度分布而不是单个点的位置
**不适用**：样本太少（不足几十个）时 KDE 不稳定；已有规则网格的场数据时用 D02 场等高线
**退路**：density_scatter_fit

## 数据契约

- 必需字段：points
- `draw(fig, data, ...)`：`data` 是 `{"points": (N, 2), "marker": (x, y), "bandwidth": float | (hx, hy), "xlabel": str, "ylabel": str}`。
- `points` 至少 3 个有限样本，建议 300–500 个；`marker`、`bandwidth`、`xlabel`、`ylabel` 可省。
- `bandwidth` 省缺时按 `std * N ** (-1/6)` 逐维估计（下限 `0.18 * std`）；也可传标量或 `(hx, hy)` 覆盖。
- `marker` 省缺时取 KDE 密度峰的网格点；传值时星形标记画在给定坐标。
- 密度在 80×80 网格上计算，网格范围在数据外扩 8%；填色分 7 级（峰值的 10/16/24/34/46/60/76/100%），细等值线画在同一组边界上。
- `demo_data()` 只是合成示例（3 个高斯团、420 个点）。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、填色色阶、分级、等值线、标记大小、色标位置在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
