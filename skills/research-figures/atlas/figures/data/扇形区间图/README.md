# D117 扇形区间图（`sector_region`）

**类型**：panel -> `draw(ax, data)`

**用途**：用目标扇区、保证区域与环带候选区表达“按方位/张角筛选后的可行方向”，并标注方位角与径向范围。

**不适用**：完整圆盘覆盖用 D116；没有角度结构的交集用 D115。

**退路**：schematic_generic

## 数据契约

- 必需字段：`regions`
- `kind` 取 `sector` 或 `annulus`：
  - `sector`：`center`、`r`、`theta1`、`theta2`
  - `annulus`：`center`、`r_inner`、`r_outer`、`theta1`、`theta2`
- 可选 `rays`（origin / angle / length / label）、`angles`（center / r / a0 / a1 / text）、`dims`、`points`、`texts`。
- 角度用度，0° 指 +x 方向，逆时针为正。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

扇区/环带颜色与透明度在 `regions` 项内；射线和角度弧颜色用受控名。画布与 axes 位置在 `STYLE`。
