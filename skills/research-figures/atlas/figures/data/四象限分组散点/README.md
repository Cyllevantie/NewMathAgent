# D122 四象限分组散点（`quadrant_scatter`）

**类型**：panel -> `draw(ax, data)`

**用途**：用一条横阈值和一条纵阈值把样本分成四类，组中心落在哪个象限一眼可见；适合成本-效益、风险-收益这类二维分型。

**不适用**：只拟合趋势线用 D49；只要排名用 D70/D72。

**退路**：regression_scatter

## 数据契约

- 必需字段：`x`、`y`
- 可选 `groups`（与 x/y 等长）、`group_labels`、`markers`（组名→marker 或按组顺序的列表）、`x_threshold`、`y_threshold`、`identity`（y=x 虚线）、`identity_color`、`quadrant_labels`（`tl`/`tr`/`bl`/`br`）、`centroids`、`logx`、`logy`。
- 组中心用 `X` 标出；阈值线用虚线；象限名写在四角。
- 组别颜色按出现顺序取受控系列色。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

点大小在 `size`，透明度在 `alpha`；中心标记大小在 `centroid_size`；画布与 axes 位置在 `STYLE`。
