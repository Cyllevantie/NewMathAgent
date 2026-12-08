# D116 覆盖布局图（`coverage_layout`）

**类型**：panel -> `draw(ax, data)`

**用途**：站点布点、每个站点的覆盖圆、目标边界与近站凸包同屏；用于“这组站点能不能覆盖目标区域”的几何判断。

**不适用**：只看公共交集用 D115；按角度切分用 D117；有真实场值用 D01/D02。

**退路**：schematic_generic

## 数据契约

- 必需字段：`regions`、`points`
- 覆盖圆写成 `{"kind": "circle", "center": [x, y], "r": ...}`；目标边界也用 circle，`face` 设 `none`、`ls` 设 `--`。
- 近站范围写成 `{"kind": "hull", "points": [[x, y], ...]}`，自动求凸包。
- `points` 每项：`x`、`y`、`marker`、`color`、`size`、`text`、`dx`、`dy`。
- 只在第一个覆盖圆/第一个站点上写 `label`，图例就不会重复。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

覆盖圆透明度在 `alpha`，凸包填充在 `face`/`alpha`；站点大小在 `points[].size`。画布与 axes 位置在 `STYLE`。
