# Scene presets（原型）

这一层不是新模板，而是“高级几何图”的高层描述：只写对象和关系，坐标由
`geometry_kernel.py` 计算，再交给 `studio.geom_panel` 渲染。

## 文件

| 文件 | 作用 |
|---|---|
| `geometry_kernel.py` | 圆交点、多边形裁剪/布尔、凸包、切点、扇区多边形 |
| `scene_compiler.py` | Scene JSON → `geom_panel` spec |
| `render_scene.py` | 命令行渲染 |
| `scenes/*.json` | 十个原型：三圆交集、条带交集、切线构造、两站/三站视域交集、覆盖并集、视线穿遮挡、可视区扣遮挡、内部遮挡带孔区域、环状站点 Voronoi 七区 |

## 中英标签

`label` / `text` / `caption` / `summary` / `legend_label` / `center_label` /
`boundary_label` 都可以加同名 `_en` 字段（例如 `"label_en": "Region A"`）。
`render_synth.draw_ir` 在 `ctx.language == "en"` 时自动改读 `_en`；
中文模板仍读原字段。跨语言场景必须两种都写，避免英文稿混入中文标签。

## Scene 对象

- `circle`：`center`、`r`
- `circle_circle`：`of: [圆, 圆]`，`which: "near"|"far"|"both"`；用
  `near: [x, y]` 选靠近哪个参考点的交点
- `polygon`：`points`（也可用 `of: [点...]` 取顶点坐标）
- `sector`：`center`、`r`、`theta1`、`theta2`
- `intersection`：`of: [id...]`，自动求交并填色（支持圆/多边形/扇区）
- `union`：`of: [id...]`，多边形并集，可返回多块
- `difference`：`of: [A, B...]`，A 依次减去后面各块；若 B 完全在 A 内，
  返回外环 + 反向孔洞，渲染成带孔区域
- `hull`：`of: [point id...]`
- `farthest_pair`：`of: 多边形 id`，由顶点算出真正的最远点对，输出
  一条线 + 两个端点；`labels: [A, B]`、`point_color`、`point_size` 可调。
  标注“最远点对”时必须用它，不要手写端点。
- `cover_circle`：`of: 多边形 id`，`center` 可选（缺省取形心），半径取
  所有顶点的最大距离；`_derived` 回填 `radius`。标“覆盖圆 R”时用它。
- `ring_voronoi`：`center`、`ring_r`、`n`、`start_angle`（默认 90）、
  `boundary_r`；中心站加 n 个等角环向站点的 Voronoi 分区，按圆周裁切。
  `labels` 是 n 个环向胞（从 `start_angle` 起逆时针），`center_label` 给
  中心胞；`center_label_pos` 可覆盖中心标签位置。`site_labels` 长度 n+1
  （中心在前），`sites: false` 关闭站点符号；`cell_faces` 长度 n+1（中心
  在前，需 `design.preserve_colors`）；`boundary_label` 给边界一个图例名。
  `_derived` 回填 `sites`、每胞 `areas`、`area_sum`、`boundary_area`。
  边界默认用 `boundary_r` 画圆；需要任意凸多边形时写 `boundary: [[x,y],...]`
  （替代 `boundary_r`），内核会拒绝非凸/自交边界。
- 站点引用：`{"site": "V", "index": 0, "offset": [dx, dy]}` 可出现在
  `at`、`p0`/`p1`、`through`、`center` 等取点位置；`index=0` 是中心站，
  1..n 是按 `start_angle` 逆时针的环向站。
- `point`：`at`、`label/text`
- `line`：`through: [id, id]` 或 `p0/p1`
- `ray`：`origin`、`angle`、`length`
- `tangent`：`from`、`to`（圆 id），自动求两个切点
- `line_circle`：`line`、`circle`，自动求进入/穿出点
- `arc`：`center`、`r`、`theta1`、`theta2`，画真正的圆弧（不是弦多边形）；
  可给 `color`、`lw`、`ls`、`legend_label`。
- `line_arc`：`line` 或 `p0/p1` + `arc`，只保留落在弧角域内的交点；
  `segment: true` 时只取线段内。
- `arc_arc`：`of: [arc, arc]`，两弧交点；`labels` 可给交点文字。
- `polyline`：`points` 折线；逐段画线，可给 `color`、`lw`、`ls`。
- `offset`：`of` + `distance`；圆按半径加减，凸多边形按边法向偏移（负值内缩），
  折线按 miter 法向生成带状区域。非凸多边形、内缩塌缩、180° 折返会报错；
  真曲线的等距线仍未做。
- `extrude`：`of` 多边形 + `offset: [dx,dy]`，生成 2.5D 棱柱（侧面 + 顶面）；
  `top_face`/`side_face`、`top_alpha`/`side_alpha` 可分别调。它是斜投影示意，
  不是真相机 3D；真正的三维图仍走 `physical3d`。
- `line_intersection`：`of: [line/ray, line/ray]`，自动求交点
- `foot`：`from`、`to`（线 id），自动求垂足
- `circumcircle`：`through: [point, point, point]`，自动求外接圆
- `angle` / `arrow`
- `dim`：`p0`、`p1`、`text`、`offset`；`shrink` 控制箭头端点缩进（默认 2 pt，
  设 0 让箭头/端点顶到量取对象，带宽/跨度尺寸线建议设 0）。
- `text`：`at`、`text`、`ha`/`va`；`coords: "axes"` 时 `at` 按 axes fraction
  解释（`[0,-0.12]` 是坐标框下方），`clip_on` 默认 false。坐标框内仍用
  默认 `data`。

## 设计块（`design`）

`compile_scene` 默认套 `paper` 设计层；`design` 只写需要覆盖的项：

| 键 | 作用 |
|---|---|
| `roles` | 覆盖 `base/secondary/tertiary/result/result_edge/exclusion/line/ink/muted/accent` |
| `alpha` | 填充透明度，按角色；`base` 默认 0.08、`result` 0.62 |
| `alpha_edge` | 描边透明度，按角色；默认 1.0（浅填充 + 实边界） |
| `lw` | 按角色线宽：`base/result/support/line/tangent/ray/dim/note` |
| `axes` | 是否显示坐标轴，默认 false（几何图默认无轴） |
| `ticks` | 是否显示刻度，默认跟随 `axes` |
| `grid` | `"xy"`/`"x"`/`"y"`/false；只在有轴时生效 |
| `frame` | 四边闭合画框；可独立于网格 |
| `legend` | 是否出图例；scene 默认 false，template 有带标签线时默认 true |
| `legend_explicit` | true 时只有写 `legend_label` 的对象进图例，图内直标不重复进图例 |
| `legend_handlelength` | 图例样线长度（字号倍数），默认 2.6；太短时虚线的末段会被截成“点” |
| `preserve_colors` | 保留 scene 里写的 face/edge/alpha，不套角色色 |
| `reserve` | 框外图例/注记的留白（mm）：`"auto"` 默认按锚点推断、`{left,right,bottom,top}` 显式、`false` 关闭；`render_panels` 在 panel rect 内缩 axes |
| `palette_mode` | `"partition"` 允许 >4 种分区填色而不报 `palette_overload`；只用于一块对象的分类分区，不用于数据系列 |
| `text_metrics` | `"path"` 用 matplotlib TextPath 实测文字宽度（CJK 更准）；默认近似测量 |
| `axes_inches` | 坐标框物理尺寸，影响标签避让的度量 |

`width_mm <= 90` 时自动切半栏字号表（title 8.6 / subtitle 7.6 / label 7.9 /
point 7.8 / note 7.5 / dim 7.2 pt），标签占位和碰撞检测用同一套字号。

线型编码：一张图最多三种线型，同一含义全图一致——实线=主对象/区域边界，
虚线=辅助构造/中间量，点划线=被强调的点对/尺寸。不要只靠颜色区分对象。

## 框外图例与注记

图例与注记放在坐标框外，用 scene 顶层的 `legend_bbox` + `legend_loc`
（不是 `design` 里）：

```json
"legend_bbox": [1.02, 1.0],
"legend_loc": "upper left",
"design": {"legend": true, "legend_explicit": true}
```

`legend_bbox` 是 axes fraction 锚点，`legend_loc` 决定图例哪个角落在锚点上；
框外右侧用 `[1.02, 1.0]` + `upper left`，框下用 `[0.5, -0.2]` + `upper center`。
坐标刻度要固定时用顶层 `xticks`/`yticks`（如 `[-1800, 0, 1800]`），
否则 matplotlib 会按数据范围自动选。默认等比例（`equal`）；确需拉伸时写
顶层 `"equal": false`，圆/角度图不要用。满幅的分区图/覆盖图优先把图例外置；
框内 `upper right` 会压住右上胞，审计不会把它算成标签碰撞。
图例内容用 `legend_explicit: true` 收窄到只写 `legend_label` 的对象，否则
所有直标都会进图例。

框下注记写成 `{"type":"text","at":[0,-0.12],"coords":"axes",...}`。这类文本
不参与数据坐标的标签避让与碰撞检查；锚点在 `(0,1)^2` 内时审计给
`axes_text_inside` 软提示。放在坐标框左侧（`x<0`）的注记会被
`figure_text_guard` 当成面板角标，开头不要写 `(a)`/`a.`/`a ` 这类字母。

三条硬约束：

1. 框外元素需要在面板 rect 内留空间。`render_panels` 默认按锚点自动留白
   （右侧/左侧 32 mm、下方/上方 20 mm，见 `design.reserve`）：它在原 rect
   内缩 axes，框外图例/注记仍落在本面板的空白里。留白后 axes 小于 30 mm
   会直接报错，提示改 `panel_plan`。直接调 `geom_panel`/`render_scene` 时
   没有这一层，要自己用 `--axes-rect` 或缩小 axes；`geom_panel` 会检查
   画布越界（0.5 mm），`render_panels` 还会检查框外内容是否进入其他面板
   的 rect（各边 0.5 mm 容差），重叠即报错。
2. 生产导出按固定画布裁剪：完全在画布外的文字会静默消失，部分越界会被
   `export` 记成硬问题。`render_scene.py` 默认 `bbox_inches="tight"` 会
   放大画布掩盖越界，预览要加 `--no-tight`。
3. 后插入的面板 axes 白色底会盖住先前面板伸出来的图例/注记。多面板时把
   框外内容留在本面板的 gutter 一侧，或单独占一个 support 面板。
4. 单面板 standalone 的 atlas 图例越出画布是**软警告**（不阻断渲染，导出会
   被裁）；`figures/make_figures.py` 把记录写进 `figures/OUTSIDE_WARNINGS.json`
   （figure/panel/atlas/kind/overflow_mm），`build_visual_review.py` 生成
   `## 框外警告` 表，⑧ 的 `check_visual_review.py` 缺表/缺行判硬失败。要消
   记录应给该 atlas 加 `outside_mm` 预留或改 panel 尺寸，不要手删表；需要把
   越界直接变成硬错误时给 `render(..., strict_outside=True)`。账本既可写成
   `{"warnings":[...]}`，也可写成裸列表；`build_visual_review.py` 与
   `check_visual_review.py` 两种都接受。

## 标签

默认 `label_layout: "auto"`：没有显式 `dx/dy` 的点标签会从 12 个方向里
选一个离已占用位置最远、且不出坐标范围的位置。要完全手排写
`"label_layout": "manual"`；要覆盖手写偏移写 `"force"`。

`"label_layout": "global"` 对最多 4 个自动区域标签做候选集穷举，挑总重叠
最少的组合；标签更多或含 outline/support 角色时回退 greedy。它比默认
greedy 慢，但对小图能避免“先放的大标签把后来的挤走”。

## 选择

`scene_compiler.select_scene(claim)` 按关键词排序；每个 preset 有 `core`
关键词，必须命中一个 core，或至少命中两个普通关键词，避免“交集”这类
泛词把几何场景拉进来。

## 接入合成候选

`synthesis_candidates._mechanism_items` 只对 mechanism claim 追加场景候选：
`build_scene_ir` 把 scene 包成 `kind: "scene"` 的 schematic IR，
`render_synth._draw_schematic` 再调 `compile_scene` + `studio.geom_panel`。
场景不进 atlas 模板库，也不会出现在数据 claim 的候选里。

## 作为生产面板

`figure_map.json` 的面板可以直接写 scene：

```json
{
  "panel_id": "p1",
  "claim_id": "C1",
  "atlas": "custom:scene",
  "why": "覆盖圆与最远点对的构造关系",
  "off_pool_reason": "现有 9 个 preset 都不含覆盖圆/最远点对关系",
  "scene": {"xlim": [-5, 2], "ylim": [-3, 3], "design": {"axes": true},
            "objects": [...]}
}
```

`custom:scene` 不在候选池里，所以面板要写 `off_pool_reason`；`check_figure_map`
会检查 `scene.objects` 非空。不需要 `bundle` / `field_map`。`build_specs` 把 scene 原样写进 spec，
`render_panels` 调 `compile_scene`；面板宽度按 axes 的实际物理宽度取，
自动选半栏/全栏字号。源数据表会输出 `_derived` 里的距离/半径。

交付前先校验：

```bash
python skills/research-figures/director/check_scene.py \
  --scene figures/scenes/foo.json --width-mm 80
```

输出 `derived`（最远对距离、覆盖半径等）、`issues` 和 `design_ok`；
有 hard issue 时退出码 1，`draw_custom` 也会拒绝渲染。

## 渲染

```bash
python skills/research-figures/director/render_scene.py \
  --scene skills/research-figures/director/scenes/three_circle_common.json \
  --out C:/tmp/scene_proto/three_circle_common.png \
  --width-mm 80 --height-mm 86
```

`--width-mm` 是排版契约：按目标面板宽度选字号和标签布局；不写则按
6.4 英寸画布出图，缩到半栏会字太小。

框外图例/注记预览要同时声明画布和坐标框：

```bash
python skills/research-figures/director/render_scene.py \
  --scene reports/geometry_blind/scenes/ref7_voronoi.json \
  --out C:/tmp/ref7_preview.png \
  --width-mm 160 --height-mm 100 --axes-rect 20 28 72 64 \
  --type-mm 72 --no-tight
```

`--axes-rect X Y W H` 用毫米给坐标框，`--type-mm` 是字号契约（默认取
坐标框宽度），`--no-tight` 保留声明画布，才能看出框外元素是否越界。

## 当前限制

- 只有二维欧氏几何；没有三维和贝塞尔曲线。三维物理/剖切图走
  `physical3d` 的 `fig_geometry_3d`，不进 Scene IR；`extrude` 只是 2.5D
  斜投影。圆弧与交点（`arc`/`line_arc`/`arc_arc`）、圆/凸多边形/折线/
  圆弧的 `offset` 已有；真曲线（贝塞尔等）的等距线仍未做。
- 圆用 180 段多边形近似，交点面积是近似值。
- 布尔运算假设输入是简单多边形；`intersection` 用凸裁剪，参与裁剪的
  每个图形都必须是凸的（圆、扇区、凸多边形）。
- 带孔区域可以继续做差集，但只支持 cutter 与洞不相交、完全在洞内、
  或完全覆盖洞；cutter 切到洞边界会报 `BooleanGeometryError`。
- 共线/重合边界靠端点去重（已改相对容差），复杂贴合场景仍可能不稳。
- `dim` 不会自动吸附到交集边上，需要调用方给 `p0/p1`。
- 场景不进 atlas 的 `manifest/applicability`；它走合成候选通道，不是正式模板。
- `ring_voronoi` 的边界可用 `boundary_r` 圆或任意凸 `boundary` 点列；
  非凸/自交边界会报错。`polygon_of_object` 没有 `ring_voronoi` 分支，
  所以 `dim of: "V"` 或布尔 `of: ["V"]` 会报“没有多边形近似”，这是故意的。
- `ring_voronoi` 的站点必须互不重合；`ring_r=0` 或重复站点会被内核拒绝。
- `cell_faces` 只有配 `design.preserve_colors` 才生效；超过 4 种填充色默认
  给 `palette_overload` 软提示，分区图用 `design.palette_mode: "partition"`
  关闭，否则 `figures/scenes/` 的零问题规则会拦。
