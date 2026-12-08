# D131 半径展开有限体积图（`radial_fv_strip`）

**类型**：panel -> `draw(ax, data)`

**用途**：单独说明径向网格展开后的节点、界面、中心/表面边界与环境方向。

**不适用**：要同时讲圆截面控制体时，与 D130 拼版；只要二维剖面构造用 D99。

**退路**：schematic_generic

## 数据契约

- 必需字段：`labels`
- 可选：`radius`、`n_cells`、`show_env`、`title`。
- `labels` 可写 `center` / `left_face` / `right_face` / `center_bc` / `surface_bc` / `env` / `node_note` / `radius_axis`。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

画布与 axes 位置在 `STYLE`；半径/单元数在 data；网格与边界颜色在 `studio.radial_fv_strip`。
