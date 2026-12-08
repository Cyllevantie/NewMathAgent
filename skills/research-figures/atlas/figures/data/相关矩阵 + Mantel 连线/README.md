# D79 · 相关矩阵 + Mantel 连线（`corr_mantel`）

**类型**：correlation matrix + variable-group links
**用途**：下三角相关矩阵与若干外部组的 Mantel 关联；方块颜色/大小表示 Pearson r，曲线颜色/线宽表示 Mantel p/r
**不适用**：变量过多导致连线交叉读不清；外部组超过 5 个时
**退路**：correlation_matrix / grouped_correlation_matrix

## 数据契约

- 必需字段：corr, variables, groups, mantel_r, mantel_p
- `draw(fig, corr, variables, *, groups, mantel_r, mantel_p, vmin=None, vmax=None)`：`corr` 为 n×n Pearson 相关矩阵，`variables` 为 n 个变量名，`groups` 为 m 个外部组名，`mantel_r` / `mantel_p` 为 n×m 数组。
- 连线颜色：p < 0.01 用橙色、0.01 ≤ p < 0.05 用绿色、p ≥ 0.05 用浅灰；线宽按 |Mantel r| 分 < 0.2、0.2–0.4、≥ 0.4 三档。
- 方块颜色用 `RdBu_r` 连续色阶表示 Pearson r；默认色阶为 -0.6 到 0.9，可用 `vmin` / `vmax` 覆盖。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、点大小、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
