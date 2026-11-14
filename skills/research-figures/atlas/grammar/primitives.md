# 绘图原语

> 原语是“动作”，不是“图型”。生成新图时从这里挑 2–5 个原语，把实现复制进新的
> `figure.py`，不要运行时 import 本目录。受控 id 见 [`primitives.json`](primitives.json)；
> manifest 的 `primitives` 只能从那里取。

## 1. 立体 / 结构

| 原语 | 参数 | 参考实现 | 说明 |
|---|---|---|---|
| `prj_isometric` | `x,y,z; kx=0.45, ky=0.28` | `figures/data/等轴测线框结构图/figure.py` | 斜二测投影；全库统一 kx/ky |
| `circle_x` | `x, radius; cy, cz` | 同上 | 绕 x 轴的圆（端面椭圆） |
| `silhouette` | `x0,x1,R; kx,ky` | 同上 | 圆柱投影轮廓 |
| `hidden_line_split` | `points, eye` | `figures/data/球体四分之一剖切/figure.py` | 按法向与视线分可见/遮挡 |
| `wireframe_tube` | `R,r,L,w0,w1` | `figures/data/透明线框结构图/figure.py` | 外筒 + 内孔 + 开窗 |
| `section_hatch` | `polygon, fill, hatch` | `figures/data/2D 剖切结构图/figure.py` | 浅蓝填充 + 斜线 + 轮廓 |
| `gradient_fill` | `path, bounds, stops, alpha` | `figures/data/渐变蓝结构图/figure.py` | imshow 渐变 + 裁剪 |
| `end_face` | `x, R, r` | 同上 | 端面环形面，压深一档 |
| `revolve_profile` | `profile, axis` | `figures/data/收敛-扩张喷管剖面/figure.py` | 型线回转/对称剖面 |
| `concentric_annuli` | `radii` | `figures/data/同心多层圆筒截面/figure.py` | 多层同心环 |
| `bolt_circle` | `n, rb, rh` | `figures/data/等轴测线框结构图/figure.py` | 均布螺栓孔 |
| `quarter_cut` | `quadrant/theta range` | `figures/data/球体四分之一剖切/figure.py`、`圆环体四分之一剖切/figure.py` | 去掉一块 |
| `axial_cut` | `plane` | `figures/data/半球壳剖切/figure.py` | 沿直径剖开 |

## 2. 标注 / 排版

| 原语 | 参数 | 参考实现 | 说明 |
|---|---|---|---|
| `dim_linear` | `p0,p1,text,offset,rot` | `figures/data/2D 剖切结构图/figure.py` | 双向箭头 + 白底文字 |
| `ext_line` | `p0,p1` | 同上 | 尺寸界线 |
| `leader` | `target,textpos,text,color` | `figures/data/透明线框结构图/figure.py` | 引线 + 白底 |
| `centerline` | `p0,p1` | `figures/data/2D 剖切结构图/figure.py` | 点划线 |
| `angle_arc` | `center,r,a0,a1,text` | `figures/data/斜面受力图/figure.py` | 角度弧 |
| `force_arrow` | `p0,p1,label` | 同上 | 力矢量 |
| `fit_axes` | `ax, pad` | `figures/data/透明线框结构图/figure.py` | 按图元外接框设范围并补齐比例 |
| `panel_layout` | `rows,cols` / `axes_mm` | `runtime/studio.py`（`grid_layout` / `axes_mm`） | 组合图布局 |

## 2.5 几何区域与构造

`studio.geom_panel(ax, spec, ctx)` 是几何示意图的共享引擎；模板与合成器都调它，不要再手写圆的叠加和角度弧。

| 原语 | 参数 | 说明 |
|---|---|---|
| `polygon` | `xy`、`face`、`edge`、`alpha`、`ls` | 任意多边形/条带，闭合并可填色 |
| `convex_hull` | `points` | 自动求凸包，用于近站范围、包络 |
| `sector` | `center`、`r`、`theta1`、`theta2` | 扇形，角度按度、逆时针 |
| `path` | `x`、`y`、`marker`、`arrow` | 按访问顺序连接的路径；箭头只标末段 |
| `circle` | `center`、`r` | 覆盖圆、目标边界、外接圆 |
| `annulus` | `center`、`r_inner`、`r_outer`、`theta1`、`theta2` | 环带候选区 |
| `ray` | `origin`、`angle`、`length`、`label` | 方位射线/视线 |
| `dim_linear` | `p0`、`p1`、`text`、`offset` | 双向尺寸箭头 |
| `angle_arc` | `center`、`r`、`a0`、`a1`、`text` | 角度弧 |

`spec` 顶层键：`regions`、`lines`、`arrows`、`rays`、`points`、`angles`、`dims`、`texts`；`xlim`、`ylim`、`xlabel`、`ylabel`、`grid` 控制画框。颜色写受控名（`blue`/`teal`/`orange`/`red`/`slate`）或十六进制，透明度写 `alpha`。

## 3. 数学构造

| 原语 | 参数 | 参考实现 |
|---|---|---|
| `conic_curve` | `kind, a, b, focus` | `figures/data/圆锥曲线/figure.py` |
| `cone_section` | `angle, plane` | `figures/data/圆锥截面/figure.py` |
| `polar_grid` | `r_max, theta_step` | `figures/data/极坐标图/figure.py` |
| `polar_curve` | `r(theta)` | 同上 |
| `cycloid` | `R, theta range` | `figures/data/滚轮轨迹图/figure.py` |
| `parametric_surface` | `X,Y,Z` | `figures/data/3D 二次曲面/figure.py` |
| `node_link` | `nodes, edges, layout` | `figures/data/实体关系示意图/figure.py`、`弧形网络图/figure.py` |
| `chord_ribbon` | `sectors, links` | `figures/data/和弦图/figure.py` |

## 4. 数据图

数据图优先用 `runtime/studio.py` 的面板函数，不要在生成图里重写：

| 原语 | 函数 |
|---|---|
| 场图 / 等高线 | `studio.field_panel` |
| 热图 | `studio.heatmap_panel` |
| 剖面 | `studio.profile_panel` |
| ROC | `studio.roc_panel` |
| Taylor | `studio.taylor_panel` |
| 雷达 | `studio.radar_panel` |
| 3D 曲面 | `studio.surface3d_panel` |
| 相轨迹 | `studio.trajectory_panel` |
| 收敛 | `studio.convergence_panel` |
| 时间轴 | `studio.timeline_panel` |
| 多面板布局 | `studio.grid_layout` / `hero_layout` |

## 5. 使用规则

1. 先选 `view`，再挑原语；不要先写代码再想怎么画。
2. 一个图最多 5 个原语；超过说明该拆面板。
3. 复制实现时只复制需要的函数，不要整段 import 旧图。
4. 原语里的颜色/线宽必须来自对应 `style_pack`，不要保留旧图的一次性常量。
5. 生成后跑 `checks/check_figure.py`；文字/线条重叠仍需目检。
