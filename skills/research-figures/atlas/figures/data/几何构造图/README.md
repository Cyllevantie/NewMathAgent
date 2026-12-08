# D119 几何构造图（`geometry_construction`）

**类型**：panel -> `draw(ax, data)`

**用途**：三角形/多边形加辅助线、垂足、外接圆、角度弧与尺寸标注；用于“先作辅助线再证明”的几何构造示意。

**不适用**：要表达区域覆盖关系用 D115/D116；要画圆锥曲线用 D90；物理受力图用 D82/D83/D88。

**退路**：schematic_generic

## 数据契约

- 必需字段：`lines`
- `lines` 每项：`x`、`y`、`color`、`lw`、`ls`、`label`；辅助线用 `--` 或 `:`。
- 可选 `regions`（外接圆用 circle，`face` 设 `none`）、`points`、`angles`、`dims`、`texts`。
- `angles` 用 `center`、`r`、`a0`、`a1`、`text`；`dims` 用 `p0`、`p1`、`text`。
- 坐标与尺寸是示意值，不与真实数据绑定。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

主线/辅助线颜色在 `lines` 项内；外接圆用 `regions[0].ls` 控制虚线；尺寸文字偏移在 `dims[].offset`。画布与 axes 位置在 `STYLE`。
