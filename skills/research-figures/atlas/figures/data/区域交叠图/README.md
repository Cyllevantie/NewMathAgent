# D115 区域交叠图（`region_overlap`）

**类型**：panel -> `draw(ax, data)`

**用途**：两到四个圆形/多边形区域半透明叠放，公共部分单独填色，用于“可行域取交集”“两条记录共同排除后剩下的区域”这类几何论证。

**不适用**：只画单圆覆盖用 D116；需要按方位角切分用 D117；节点关系没有几何坐标用 D42。

**退路**：schematic_generic

## 数据契约

- 必需字段：`regions`
- `regions` 每项是形状字典：`kind` 取 `circle` / `polygon` / `hull`。
  - `circle`：`center`、`r`
  - `polygon`：`xy`
  - `hull`：`points`，自动求凸包
- 公共键：`face`、`edge`、`alpha`、`lw`、`ls`、`label`、`label_pos`。
- 可选 `points`、`lines`、`arrows`、`texts`、`xlim`、`ylim`、`xlabel`、`ylabel`、`grid`；绘制交给 `studio.geom_panel`。
- 区域名和条件框都写在 `texts` 或 `label` 里；图内不要写 `x=y` 这种等式。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

画布与 axes 位置在 `STYLE`；区域色用 `blue` / `teal` / `orange` / `red` 等受控名，透明度在每项的 `alpha`。字号由 `styles/typography.json` 的当前语言档决定。
