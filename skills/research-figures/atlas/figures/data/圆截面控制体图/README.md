# D130 圆截面控制体图（`radial_control_volumes`）

**类型**：panel -> `draw(ax, data)`

**用途**：单独说明圆截面上的中心/内部/表面控制体，以及外圈热流与水分边界。

**不适用**：要同时讲半径展开网格时，与 D131 拼版；只要几何剖切用 D99/D109。

**退路**：schematic_generic

## 数据契约

- 必需字段：`labels`
- 可选：`radius`、`n_rings`、`show_flux`、`title`。
- `labels` 可写 `center` / `interior` / `surface` / `heat` / `moisture`；缺省走 `labels.zh/en`。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

画布与 axes 位置在 `STYLE`；半径/环数在 data；控制体颜色在 `studio.radial_control_volumes`。
