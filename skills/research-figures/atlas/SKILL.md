---
name: figure-lab
description: "一图一文件夹：142 张图全部平铺在 figures/data 下，每图一个 figure.py（自带颜色/画布/线宽/色阶/3D）+ manifest + README + example；只有字体和字号共用 styles/typography.json。"
---

# figure-lab：一图一文件夹

## 范围

`figures/data/` 下 **142 个文件夹**，全部并列；每个文件夹就是一种图型，
索引只用于追踪，不代表分类。完整清单见 `INDEX.md`。

不包含：

- 流程图 / 技术路线图
- 主图组合（figure_map 的 main figure）
- 主图构图 archetype
- 别名图（只在 `aliases.json` 里做 id 映射）
- 大流程图 `fig_roadmap`



## 分类与组合

142 个图型按**视觉主形**分 7 族；族用于“先选族、再选型”，索引只用于追踪。

| 家族 | key | 用途 |
|---|---|---|
| 线点趋势 | `line` | 连续/有序坐标上的线、点、散点、曲线 |
| 分布 | `distribution` | 箱线、小提琴、云雨、直方图、KDE、山脊、哑铃 |
| 类别比较 | `category` | 柱、条形、堆叠、点区间、龙卷风、瀑布 |
| 矩阵相关 | `matrix` | 热图、相关、散点矩阵、气泡、SHAP、Mantel |
| 场与三维 | `field3d` | 场热力、等高线、流线、相图、3D 曲面/柱 |
| 圆周与网络 | `circular` | 环形、极坐标、和弦、树、网络 |
| 机理与几何 | `mechanism` | 物理示意、实体关系、区域覆盖/交叠、扇形区间、路径、几何构造、圆锥/二次曲面 |

每个 `manifest.json` 带以下字段，供生成器筛型：

```json
{
  "family": "field3d",
  "weight": "heavy",
  "stitch_role": "main",
  "label_capacity": {"min": 0, "max": 0},
  "overlay_ok": ["field_contour"],
  "stitch_ok": [],
  "alternative_of": [],
  "composition": "atomic"
}
```

- `weight`：light / medium / heavy；重图只当主图，不缩成小图。
- `stitch_role`：main / support / both / standalone。
- `label_capacity`：该型需要/能承受的标签数；连续坐标填 0/0。
- `composition`：atomic / overlay / stitch。
- `overlay_ok`：可安全叠加的 id（同轴且编码类允许）；空表示没有预置伙伴，
  仍可按 `grammar/overlay_rules.json` 现场评估。
- `stitch_ok`：推荐拼成多面板的 id；只是推荐，不是硬白名单，能不能拼看 `weight`/`aspect`/版式。
- `alternative_of`：替代图型；二选一，不要同时画。
- `aspect` / `aspect_ratio` / `min_panel_mm`：由 `tools/build_grammar.py` 从 `example.png`
  和 `grammar/panel_rules.json` 派生，写在 `grammar/index.json`；manifest 可用
  `min_panel_mm: [宽, 高]` 覆盖下限。

**选择顺序**：看数据和任务 → 选族 → 按 label_capacity 筛型 → 一张图能说清就原子图；
同轴互补编码用 `overlay`；多视角/机理+数据/主图+边缘用 `stitch`。
stitch 先定 `intent`（`views` / `compare` / `showcase` / `mixed`），再按面板数、
`weight`、`aspect` 选 `layouts.json` 的 `layout_id`。组合规则和现成配方见
[`recipes/README.md`](recipes/README.md) 与 [`recipes/compositions.json`](recipes/compositions.json)。

机器可读的族→型索引是 [`taxonomy.json`](taxonomy.json)，人读版是 [`FAMILIES.md`](FAMILIES.md)。

## 没有模板时：绘图语法（grammar）

图库是样例库，不是全集；机理与几何尤其不可能枚举完。没有现成模板时，按四层生成：

1. **视图语法** [`grammar/modes.md`](grammar/modes.md)：先判 `drawing_mode`
   （line / distribution / category / matrix / field / surface3d / axonometric /
   wireframe / section / solid / polar_ring / network / schematic_2d / construction_2d）
   和 `view`（2d / 3d / matrix / radial / network / whole / cutaway / section）。
2. **形状与标注原语** [`grammar/primitives.md`](grammar/primitives.md) +
   [`grammar/blueprints/`](grammar/blueprints/)：把结构拆成 `shapes + ops + annotations`；
   已有圆柱/球/半球壳/圆环/喷管/同心层六个蓝图。
3. **样式包** [`grammar/style_packs/`](grammar/style_packs/)：`mechanism_line` /
   `mechanism_section` / `mechanism_solid` / `mechanism_schematic` / `statistical`。
   颜色、线宽、字号从包里抄进新图的 `STYLE`，不要另造一套。
4. **组合** [`grammar/composition.md`](grammar/composition.md)：overlay/stitch、hero 配比与版式硬规则。

生成规则：

- 有模板 → 改 `demo_data`；没有 → 按 `mode/view` 检索最近的 2–3 个样例，借画法不借结构。
- 新图仍是一图一文件夹、自包含：**原语代码内联**，运行时不要 import `grammar/`。
- 渐变蓝（D101）只用于整体外观；剖切/截面用 `mechanism_line` / `mechanism_section`。
- 生成后跑 `python grammar/checks/check_figure.py --folder figures/data/<图名>`，
  再按 [`grammar/checks/qa.md`](grammar/checks/qa.md) 目检。
- 如果要 overlay，先跑 `python grammar/checks/check_composition.py --pair <图A> <图B>`；
  编码类规则见 `grammar/composition.md` §1 与 `grammar/overlay_rules.json`。
- 如果要 stitch，先定 `intent`，再选 `layout_id`；画完跑
  `python grammar/checks/check_composition.py --plan <plan.json>`，
  版式规则见 `grammar/composition.md` §2–§6 与 `grammar/layouts.json`。
- 机器可读的 `drawing_mode`/`view`/`primitives`/`style_pack`/`weight`/`aspect` 汇总在
  [`grammar/index.json`](grammar/index.json)（`tools/build_grammar.py` 生成）。

## 颜色家族与论文配色

论文图默认**白底、细轴**；网格按图型开 `none / x / y / xy`，不是画风开关：
场/矩阵/3D/机理图无网格，折线/柱/散点/分布图可选极浅 y 网格（横条换 x，双连续才 xy）。
五套测试图里的米白/灰底/字号倍率不进论文。

颜色分三层：

| 层 | 内容 | 规则 |
|---|---|---|
| 参考家族 | `grammar/color_families/C1–C10` | C1 蓝赭（基线，零改动）；C2–C5 金蓝/珊瑚绿/紫琥珀/青红；C6–C10 蓝橙/鲑青/砖青/海蓝/红蓝，取自画风测试的系列色 |
| 受控生成 | `tools/generate_color_family.py` | 从参考家族旋转锚点、换分类基色；必须过对比度/色盲/灰度检查 |
| 每图角色 | `grammar/color_profiles.json` | `category` 参与轮换；`magnitude` 按物理量锁 cmap；`series` 只换系列；`locked/fixed` 不换 |

- `category`：柱、堆叠、小提琴、雨云、瀑布等大色块图；一篇论文默认 1 个 primary + 1 个 secondary，按 section 轮换；需要第三/更多家族时直接写 `tertiary_family` 并给 `exception_reason`；`max_families` 只是声明的预算，不是硬上限。
- `magnitude`：场、矩阵、3D；同一物理量全篇同 cmap，不按图换色阶；三张同量场图不要靠换色解疲劳，改版式/等值线/标注。
- `series`：多系列线/点/网络；只换系列色，不换 cmap。
- `locked`：机理线稿/2D 剖切/黑白示意；`fixed`：D101 材料色；不参与轮换，五变体像素一致。
- D21 与其它图一样走 `color_profiles`；不再保留四组模型选择器。

```bash
python tools/build_color_profiles.py
python tools/check_color_families.py --all --coverage
python tools/apply_color_family.py D16 --family C2 --out C:/tmp/D16_C2 --force
python tools/pick_color_family.py grammar/color_plans/example_paper_color_plan.json
python tools/render_color_previews.py --figures D16,D21,D52 --families C1,C2
```

交付的 `figure.py` 仍是自包含字面色值，不 import 家族 JSON；`color_family`/`color_scope`
只写在 manifest 里。

## 标签数量与图型适配

- 面板/标签数量由数据决定，不写死：n 个标签就画 n 条/栏/面板（D06 分面小倍图、D63 多面板点区间图）。
- 圆周类图型（D32 和弦、D33 环形热图、D74 环形条形、D80 弧形网络、D81 环形网络）标签太少时环会空、
  连线会退化：少于 6 个节点/标签不要用这些图型，改用二维替代（D52 水平堆积、D18 热图、普通网络图等）；
  6–10 个可以画但不要硬凑。
- 标签过多时按各图 STYLE 的密度阈值隐藏逐项文字（例如 D33 超过 40 个只保留分组图例）。
- 生成器先按数量筛选：各图 `manifest.json` 的 `when` / `avoid` 是硬条件，不是说明文字。
- Demo 标签用通用占位名；示例写在标签定义旁（`# 示例：扩散系数 / 对流传质 …`），图面只显示通用名。D46 采用 `参数 1（示例：扩散系数）` 写法，绘制前剥掉括号。


## 图内文字

- 图内标题、轴名、图例、标注的语言以 `reports/FIGURE_CONTEXT.json` 的 `language` 为准：中文模板用中文，英文模板用英文。不要在本 skill 里默认中文；未解析语言时先跑 `resolve_context.py --write`。
- 各模板 `STYLE["demo"]["labels"]` 只是示例数据，不是生产默认；生产图由调用方传入 `ctx.L` / `reports/FIGURE_LABELS.json` 的对应语言标签。
- 数学符号、单位、专有名词（如 SHAP、Mantel、R²、t、p）保留原写法，不强行翻译。

## 原则

- **每张图一个文件夹**，文件夹名 = 图的名字。
- **颜色、画布、线宽、色阶、3D 视角**全部写在该图的 `figure.py` 顶部 `STYLE` 里。
- **只有字体和字号共用**：`styles/typography.json`（含 `serif` / `serif_display` 期刊档）。
- **合成关系**：D61 由 D56 + D57 合成，D60 由 D49 + D54 合成，D26 由 D25 派生；`requires` 写在各自 `manifest.json` 里。
- **每张图有稳定索引和名字**：`INDEX.md` / `catalog.json`；脚本顶部也有 `INDEX` / `NAME`。

## 一个文件夹

```text
figures/data/场热力图/
  figure.py       # 完整绘制代码 + 本图 STYLE
  manifest.json   # 索引、名字、id、数据契约、用途、退路
  README.md
  example.png
```

```python
INDEX = "D01"
NAME = "场热力图"

STYLE = {
    "palette": {...},
    "canvas": {...},
    "lines": {...},          # 线宽/标记/轴宽
    "surface3d": {...},
    "quantity_cmap": {...},
}
STYLE["typography"] = TYPOGRAPHY   # 唯一共用项：字体/字号
```

## 运行

```bash
python figures/data/场热力图/figure.py
python tools/render_all.py
python tools/check_catalog.py
python tools/build_taxonomy.py
python tools/check_taxonomy.py
python tools/check_localization.py   # draw 里未走 ctx.L 的中文字面量（审计用）
python tools/build_layouts.py
python tools/build_grammar.py
python tools/make_index.py
python tools/make_tag_table.py
```

## 索引

几何机理图优先用共享引擎 `studio.geom_panel(ax, spec, ctx)`：`regions` 支持
circle / polygon / hull / sector / annulus，另有 `lines` / `rays` / `points` /
`angles` / `dims` / `texts`。D115–D119 是它的五个入口（区域交叠、覆盖布局、
扇形区间、路径规划、几何构造）；没有现成模板时直接用同一套 shape 描述，
不要为每张几何图重写圆的叠加和角度弧。

`INDEX.md` 是总表：

```text
| D01 | 场热力图 | 场与三维 | field_heatmap | figures/data/场热力图 |
```

`catalog.json` 是机器可读版本；`aliases.json` 只记录别名到主图型的映射，不单独出图。


## Panel 入口（Phase 1b）

142 个模板都有 `draw(...)` 入口，签名分两类：

- **107 张 `draw(target, data, **kwargs)`**（含 D23 `draw(ax, points)` 这类位置参数变体；
  其中 77 张带 `**kwargs`）：`data`/`points` 是第二位置参数，`PANEL` 给出 `axes`、
  `projection`、`role`；`demo_data()` 返回演示数据。
- **其余 35 张是命名参数签名**：D98–D108 是 `draw(ax, R, L, angle, labels)` 这类
  几何签名，D49 是 `draw(ax, x, y)`，D55 是 `draw(fig, features, ...)` 等。
  直接 `draw(ax, data_dict)` 对它们不成立。

`director/render_panels` 会把 data 字典按 `draw` 的参数名绑定，并把
`label_*` 键折进 `labels` 字典；因此位置参数模板的规格里直接写
`{"R": ..., "L": ..., "angle": ..., "labels": {...}}` 即可，
`demo_data()` 里多出来的 `label_*` 键不需要调用方自己 pop。
`atlas_adapter` 只适配 `medium=panel` 的旧 recipe，不支持这类位置参数模板。

`panel_registry.json`（由 `atlas_runtime/panel_registry.py` 生成）记录每张
模板的 `medium`：`panel`（100）/ `subfigure`（34）/ `figure`（8）。

### 数据驱动的可选键

`draw` 的 `data` 同时承载必需字段和可选键；显式 `kwargs` 覆盖 `data` 里的同名键。
所有模板遵守同一组约定：

- 标题/轴：`title`、`xlabel`、`ylabel`、`logx`、`logy`
- 图例：`legend`、`legend_loc`、`legend_ncol`。多序列面板不得用 `legend: false`
  关闭键；图例画在对应面板上方，超过 4 条 series 用紧凑多列，不合成整图级图例。
- 分类着色：`color_by`（与类别逐行对齐的组标签）、`color_map`（组标签→颜色）；
  D72/D141 支持。未被 `field_map` 使用的分类字段可由 `build_specs` 自动提升为
  `color_by`，避免多物理量全部用默认蓝。
- 数值标签：`value_labels`、`value_fmt`
- 判据/参考线：`reference` / `level` / `hline`，配 `reference_label` / `level_label` / `hline_label`。
  **模板不再默认画 0.15 判据线**；demo 需要时在 `demo_data()` 里显式给。
- 归一化：`normalize`（D17 堆叠组成、D24 雷达默认 `False`，只有显式传 `True` 才归一）
- 矩阵：`max_rows` / `max_cols`（D18 默认 10×8；`annotate=None` 关闭数字）。
  D18 要求至少 6 格且行列都 ≥2；2×2 会直接报错，改用 grouped_bars/表格。
- 柱状：`rotate_labels`（默认 `"auto"`；类别多且名字长时自动 35° 右对齐，
  传 `0` 关闭）
- 色阶：`quantity` / `cmap` / `colorbar` / `colorbar_label`；D25 另支持
  `view` / `level` / `level_color`
- 分组：`groups` / `order` / `sort`
- 点区间：`value_label_side`（`below|left|right|auto`）、`highlight_threshold`
- 散点：D49 的 `color`（按第三列连续量着色）与 `fit=False`（只画点）

未传的可选键不会凭空补值；需要判据线、归一化、色标或数字标注时必须显式写。
