# D143 网格占用图（`grid_occupancy`）

**类型**：panel -> `draw(ax, data)`

**用途**：行列都是离散分类、要看哪些格子被占用或属于哪一组时。

**不适用**：连续二维场用 D01/D02；时间-资源占用块用 D121；数值矩阵用 D12/D14。

**退路**：time_frequency_occupancy

## 数据契约

- 必需字段：`rows`（行标签，从上到下）、`columns`（列标签，从左到右）、
  `cells`（每项 `row`、`column`，可选 `group`）。
- 可选：`groups`（图例顺序）、`group_labels`、`colors`、`default_group`、
  `xlabel`、`ylabel`、`title`、`legend`、`legend_loc`、`empty_color`、
  `grid_color`、`cell_lw`、`alpha`、`rotate`。
- 空格白底；占用格按组着色；行列标签以格中心为刻度位置。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
