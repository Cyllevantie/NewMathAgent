# 绘图语法（grammar）

> 图库是样例库，不是绘图能力的全集。`figures/data/` 里的 142 张图回答“像这张怎么画”；
> 本目录回答“没有这张图时怎么画”。

## 四层结构

| 层 | 回答 | 文件 |
|---|---|---|
| 图型家族 | 该选哪类图 | 各 `manifest.json` 的 `family`、7 族表 |
| **视图语法** | 这张图怎么呈现 | [`modes.md`](modes.md) |
| **形状/标注原语** | 用什么动作画 | [`primitives.md`](primitives.md)、[`blueprints/`](blueprints/) |
| **样式包** | 用什么画风 | [`style_packs/`](style_packs/) |
| **颜色家族** | 数据色用什么 | [`color_families/`](color_families/)、[`color_profiles.json`](color_profiles.json)、[`color_bindings.json`](color_bindings.json) |
| 组合 | 几张图怎么拼 | [`composition.md`](composition.md)、[`layouts.json`](layouts.json)、[`panel_rules.json`](panel_rules.json)、[`stitch_intents.json`](stitch_intents.json)、`recipes/compositions.json` |

四层是正交的：同一张“空心圆筒”可以配透明线框、2D 剖切、等轴测线框或渐变实体；
同一种视图可以画任意形状。

## 什么时候用

1. **有现成模板** → 直接用 `figures/data/<名字>/figure.py`，改 `demo_data`。
2. **没有模板** → 按下面的顺序生成：
   - 先按 `family` 选大类；
   - 再按 `drawing_mode` / `view` 选呈现方式（[`modes.md`](modes.md)）；
   - 把结构拆成 `shapes + ops + annotations`（[`blueprints/`](blueprints/)）；
   - 选 `style_pack`（[`style_packs/`](style_packs/)）；
   - 选颜色家族（[`color_families/`](color_families/)）并按 [`color_profiles.json`](color_profiles.json)
     的角色物化进 `STYLE`；`magnitude` 不换物理量 cmap，`locked/fixed` 不换；
   - 生成新的 `figure.py`：**原语代码内联**，保持一图一文件夹、自包含；
   - 跑 [`checks/check_figure.py`](checks/check_figure.py) 并目检；
   - 如果要 overlay，先跑 [`checks/check_composition.py`](checks/check_composition.py)
     检查编码类是否允许叠加；规则见 [`composition.md`](composition.md) §1；
   - 如果要 stitch，先定 `intent`（views/compare/showcase），再按面板数、weight、aspect
     选 `layouts.json` 的 `layout_id`；画完跑 `--plan` 或 `--all-recipes` 检查
     最小尺寸、heavy 数量、留白和共享变量方向；
   - 通过后再登记到 catalog。

3. **连原语都不匹配** → 用 `schematic_generic` 或自定义 matplotlib 代码兜底，
   但仍必须走 style pack，并过检查器。

## 模板是语法，不是全集

一个模板不需要整张适配：如果只有一个面板适用，就拆那个面板拼进来，不要因为
“整张不匹配”就放弃它。反过来，也不要把模板硬套到不适配的数据上。

## 自包含原则

`grammar/` 是**生成期工具箱**，不是运行时依赖。生成新图时，把需要的投影、隐藏线、
剖面线、尺寸、渐变等代码复制进新图的 `figure.py`；新图运行时只依赖 matplotlib、
numpy 和 `styles/typography.json`。

## 机器可读索引

`tools/build_grammar.py` 会把各 `manifest.json` 的 `drawing_mode` / `view` /
`primitives` / `style_pack` 汇总成 [`index.json`](index.json)；同时从 `example.png`
算 `aspect_ratio`，从 `panel_rules.json` 取 `min_panel_mm`，并带上 `weight` /
`stitch_role`、`color_scope` / `color_families` / `color_default`。没有显式字段的图按
family 给默认值，并标记 `tag_source: "family-default"`；机理图应尽量显式标注。

版式用 `tools/build_layouts.py` 生成 [`layouts.json`](layouts.json)；改槽位比例或
新增版式后重跑这个脚本，再跑 `check_composition.py --layouts`。

## 生成 spec

`tools/compose_figure.py` 按 `blueprint + view + params + labels` 生成一张新图；
spec 字段与边界见 [`specs/README.md`](specs/README.md)。示例：
[`specs/example_cylinder.json`](specs/example_cylinder.json)。

## 原生 skill 的复用

哪些原生 skill 被复用、哪些没有、没用的里面有什么可废物利用，见
[`sources.md`](sources.md)。
