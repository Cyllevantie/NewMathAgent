# D76 · 环形树 + 注释环（`circular_tree_annotated`）

**类型**：leaf_counts -> clade_names + abundance + proportion (None = 未检出)
**用途**：叶节点沿圆周展开的层次树，外圈同时挂长度条与数值色块；适合展示分类单元的结构关系，并在同一条弧上对比两条附加指标
**不适用**：叶节点少于 20 个时圆周会显得稀疏；只需要展示单个指标时用环形热图更直接
**退路**：circular_heatmap

## 数据契约

- 必需字段：clade_names, leaf_counts, abundance, proportion
- `draw(fig, data, ...)`：`data` 是 `{"clade_names": [...], "leaf_counts": [...], "abundance": [...], "proportion": [...]}`；`leaf_counts` 给出每个类群的叶节点数，后两个数组长度等于叶节点总数，`proportion` 中的 `None` 记为未检出。
- 可选 `colors` 覆盖类群配色，`value_range` 覆盖色块取值范围（默认 0.0–0.6），`start_angle` 覆盖起始角度。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、树半径、两条注释轨的宽度与色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
