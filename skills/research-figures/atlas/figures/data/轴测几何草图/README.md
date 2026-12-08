# D129 轴测几何草图（`axonometric_sketch`）

**类型**：panel -> `draw(ax, data)`

**用途**：三维点/线/面关系的线稿示意；固定斜投影 `X=x+kx*z`、`Y=y+ky*z`，虚线表示遮挡边。

**不适用**：完整立体剖切用 D98–D108；平面构造用 D115–D119；三维曲面用 D94。

**退路**：schematic_generic

## 数据契约

- 必需字段：`polygons`，每项 `points`（三维 `[x,y,z]`）、`face`、`edge`、`alpha`。
- 可选 `lines`、`points`、`arrows`、`texts`、`projection`（默认 `[0.55,0.30]`）、`xlim`、`ylim`。
- 本模板只做斜投影，不建相机；需要真实透视时用 D94/D98。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
