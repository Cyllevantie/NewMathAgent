# D118 路径规划图（`route_map`）

**类型**：panel -> `draw(ax, data)`

**用途**：把一条按访问顺序连接的路径画在目标边界内，用不同 marker 标起点、终点、失败点；用于巡回、清扫、航迹一类几何过程。

**不适用**：强调覆盖范围用 D116；只有节点关系没有坐标用 D42；多方案对比用拼版。

**退路**：schematic_generic

## 数据契约

- 必需字段：`lines`，至少一条 `{"x": [...], "y": [...], "arrow": true}`。
- 可选 `points`、`regions`（目标边界用 circle，`face` 设 `none`）、`texts`、`xlim`、`ylim`。
- 路径节点按 `x`/`y` 顺序连接；`arrow` 只在最后一段加箭头，避免每段都画箭头。
- 起点用 `marker: "*"`，终点用 `marker: "D"`，失败点用 `marker: "x"`。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

路径颜色/线宽在 `lines[0]`；站点大小在 `points[].size`；边界虚线在 `regions[0].ls`。画布与 axes 位置在 `STYLE`。
