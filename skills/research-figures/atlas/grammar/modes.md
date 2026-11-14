# 视图语法

> `drawing_mode` 回答“怎么画”，`view` 回答“看哪一面”，`style_pack` 回答“用什么笔”。
> 三者组合，不要用图名去找画法。

## 1. drawing_mode

| mode | 判据 | 典型图型 | 主要原语 |
|---|---|---|---|
| `line` | 连续/有序坐标上的线、点、散点、曲线 | 回归散点、收敛曲线、多序列折线、ROC | line, marker, band, annotation |
| `distribution` | 一组数值的分布/区间/前后对比 | 箱线、小提琴、云雨、直方图、ECDF、山脊 | distribution_shape, box, jitter, annotation |
| `category` | 离散类别的大小、构成、排序 | 柱、条形、堆叠、点区间、龙卷风、瀑布 | bars, stack, dot_interval, annotation |
| `matrix` | 二维网格、相关、多特征重要度 | 热图、相关矩阵、散点矩阵、气泡、SHAP | heatmap, grid, cell_label, colorbar |
| `field` | 连续空间场、等高线、流线 | 场热力、等高线、流线、相图 | contour, heatmap, streamline, colorbar |
| `surface3d` | 真有第三维变量的曲面/网格 | 3D 响应面、3D 二次曲面 | surface, mesh, projection, colorbar |
| `axonometric` | 等轴测/斜投影立体 | 圆柱、球、圆环、壳体 | projection, wireframe, cut_face |
| `wireframe` | 可见边/被遮挡边分开的线框 | 透明线框、等轴测线框 | hidden_line, edge_split |
| `section` | 二维剖切/截面 | 纵剖、横截面、喷管剖面 | section_hatch, centerline, dimension |
| `solid` | 渐变/实体外观 | 整体外观、渐变蓝 | gradient_fill, end_face |
| `polar_ring` | 极坐标、环、环形条 | 环形条形、环形热图、泰勒图、极坐标 | polar_grid, ring, radial_label |
| `network` | 节点-连线、树、和弦 | 弧形/环形网络、和弦、环形树 | node_link, tree, chord |
| `schematic_2d` | 物理/流程/关系示意 | 斜面受力、滑轮、连接体、实体关系 | block, pulley, force_arrow, angle_arc |
| `construction_2d` | 数学构造/轨迹 | 圆锥曲线、圆锥截面、滚轮轨迹 | conic, polar_curve, cycloid, tangent |

多个 mode 可以并存：透明线框 = `["axonometric", "wireframe"]`；带剖切的立体 =
`["axonometric", "wireframe"]` + `view: "cutaway"`。

## 2. view

| view | 含义 | 典型 |
|---|---|---|
| `2d` | 平面坐标/示意图 | 统计图、受力图、构造图 |
| `3d` | 三维曲面/体 | 响应面、二次曲面 |
| `matrix` | 二维网格 | 热图、相关矩阵 |
| `radial` | 极坐标/环 | 环形条形、和弦 |
| `network` | 节点-连线 | 网络、树 |
| `whole` | 完整外观，不剖切 | 渐变实体、法兰线稿 |
| `cutaway` | 去掉一块/开窗/斜切 | 透明线框、球 1/4、圆环 1/4 |
| `section` | 二维剖切/截面 | 纵剖、横截面、喷管 |

## 3. style_pack 选择

| 场景 | style_pack |
|---|---|
| 数据图（线/分布/类别/矩阵/场/曲面） | `statistical` |
| 2D 受力/构造示意图 | `mechanism_schematic` |
| 立体线框（透明/等轴测/剖切） | `mechanism_line` |
| 2D 剖切/截面 | `mechanism_section` |
| 整体外观渐变 | `mechanism_solid` |

## 4. 机理与几何的生成公式

```text
structure = shapes + ops + view + annotations
```

例子：

- 空心圆筒 = `tube(R,r,L)` + `window(x0,x1)` + `view=cutaway` + `["length","diameter","wall"]`
- 球 1/4 = `sphere(R)` + `quarter_cut()` + `view=cutaway` + `["radius","diameter","center"]`
- 法兰 = `disk(R,t)` + `bore(r)` + `bolt_circle(n,rb,rh)` + `view=whole` + `["outer_diameter","thickness"]`
- 喷管 = `revolve_profile(profile)` + `section()` + `["inlet","throat","exit","length"]`

形状和操作见 [`blueprints/`](blueprints/)；原语见 [`primitives.md`](primitives.md)。
几何区域图另有共享引擎：

- `studio.geom_panel(ax, spec, ctx)`：`regions`（circle / polygon / hull / sector / annulus）+ `lines` / `rays` / `points` / `angles` / `dims` / `texts`；
- 覆盖交集 = `circle` 叠加 + 交集 `polygon` 高亮；
- 覆盖布局 = `circle`（覆盖圆）+ `circle`（目标边界）+ `hull`（近站凸包）+ `points`；
- 扇形区间 = `sector` / `annulus` + `rays` + `angles` + `dims`；
- 路径规划 = `path` + `points` + 目标边界 `circle`；
- 几何构造 = `polygon` + 辅助 `lines` + `points` + `angles` + `dims`。

合成器把同一组 shape 写进 `schematic_ir` 的 `params`，`render_synth` 直接调 `geom_panel`；不需要为每张几何图另写渲染函数。


## 5. 模板是语法，不是全集

- 一个模板只有一个面板适用时，拆那个面板拼进来，不要整张放弃。
- 反过来，不要为了用模板把不适配的结构硬塞进去。
- 没有合适模板时，按上面的公式生成；生成的图仍然要过 `style_pack` 和检查器。

## 6. 禁止

- 不要把 `view` 和 `drawing_mode` 混成一个字段；它们回答不同问题。
- 不要让生成图直接 import `grammar/`；原语必须内联，保证一图一文件夹。
- 不要用默认 matplotlib 配色、`jet`/`rainbow`、或本目录之外的色板。
- 机理图内只写元件/变量名；标题和图注交给论文。
