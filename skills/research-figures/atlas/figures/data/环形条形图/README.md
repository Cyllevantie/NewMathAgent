# D74 · 环形条形图（`circular_bar`）

**类型**：groups -> [{label, color?, items: [{label, value, err?}]}]
**用途**：类别分成若干组沿圆周排布，比较各组内多个类别的大小，同时用颜色区分组别；条端需要表示不确定度时
**不适用**：类别超过 45 个时外圈标签会拥挤；只需比较一维分类时用普通条形图
**退路**：grouped_bars / sampled_bars

## 数据契约

- 必需字段：groups
- `groups` 是列表，每项含：
  - `label`：分组名，作为该组标签块的首行画在起始角外侧；
  - `color`：可选，缺省时按 `STYLE["group_colors"]` 的七档颜色循环；
  - `items`：列表，每项含 `label`（类别名）、`value`（0 到 `r_max` 之间的数值）与可选的 `err`（非负误差，画成带端帽的误差须）。
- `draw(ax, groups, ...)`：从正上方留白开始顺时针排布；`value` 从内圈 `inner_radius` 向外伸展，`err` 用黑色细须加端帽表示。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

内圈半径、组间留白、顶部留白、条宽比例、七档分组色、误差须、径向刻度步长与两级标签在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
