# D135 双热图对比（`dual_heatmap`）

**类型**：subfigure -> `draw(fig, data)`

**用途**：上下两张同 x 的热图（RMSE 与 bias、两个指标、两个时刻），各自独立色标。

**不适用**：单幅热图用 D01；相关矩阵用 D14/D34；两幅不同 x 用 D134。

**退路**：field_heatmap

## 数据契约

- 必需字段：`x`、`panels`
- 每个 panel：`matrix`（形状 `len(y) × len(x)`）、`y`、`title`、`cmap`、`colorbar_label`、`ylabel`。
- 可选 `xlabel`；两个 panel 共享 x，色标各自独立。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
