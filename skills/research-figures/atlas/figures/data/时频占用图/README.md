# D121 时频占用图（`time_frequency_occupancy`）

**类型**：panel -> `draw(ax, data)`

**用途**：在时间-资源平面上画一组占用块，直接看出哪些块重叠、哪些时段空闲；适合排程冲突、频段占用、共享资源分配。

**不适用**：连续曲线用 D51/D95；单一时序的阶段划分用 D112；按阶段堆叠耗时用 D123。

**退路**：grouped_bars

## 数据契约

- 必需字段：`blocks`
- 每个 block：`x0`、`x1`（时间区间）、`y0`、`y1`（资源/频段区间）、`group`。
- 可选 `groups`（图例顺序）、`group_labels`（组名显示）、`xlim`、`ylim`、`xlabel`、`ylabel`。
- `zoom` 可选：`xlim`、`ylim`、`rect`、`title`；给了就在主图上画虚线取景框，并在 `rect` 位置放局部放大轴。
- 块按 `group` 着色；同一组共用一个颜色和图例项。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

块透明度在 `alpha`，描边在 `block_edge` / `block_lw`；画布与 axes 位置在 `STYLE`。图例列数用 `legend_ncol`。
