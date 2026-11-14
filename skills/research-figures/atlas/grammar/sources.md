# 原生 skill 复用审计

> 历史来源审计（记录合并时从旧 skill 复用了什么）。`plates/` 与
> `single-figure-templates/` 已于 2026-11-04 退役；下文相关条目只作历史记录，
> 不再是现行路径或运行规则。
>
> 结论：只复用**画风一致、且确实缺的规则/色板**；代码类多数没有复用，因为本库的
> `runtime/studio.py` 比原生版本更新，直接搬会降级或产生第二套事实来源。

## 1. 用上了

| 原生文件 | 用在哪 | 为什么是真用得上 |
|---|---|---|
| `figure-studio/assets/style.tokens.json` | `grammar/style_packs/statistical.json` | 分类色/语义色/连续量色阶/画布/线型/3D 视角与本库现有配色一致（主蓝 `#1D4ED8` 起，8 色序列相同），直接作为数据图的样式包来源，不引入第二套画风。字体仍以 `styles/typography.json` 为唯一来源。 |
| `figure-studio/references/composition.md` | `grammar/composition.md` | 六种 archetype、面板 role、坏构图清单；本库的 `recipes/compositions.json` 有 28 条具体配方，仍缺“新配方怎么设计”的规则。 |
| `figure-studio/references/qa.md` | `grammar/checks/qa.md` | 机器地板 + 目检 + 阻断规则；本库原先只有 `check_catalog`/`check_taxonomy`（文件结构），没有图面 QA。 |
| `mathmodel-figure-templates/SKILL.md` | `grammar/modes.md`、`grammar/README.md` | “模板是语法，不是全集；部分适配就拆面板拼进来”正好回答“没有模板时怎么画”。 |
| `plate-figure/SKILL.md` | `grammar/composition.md` | hero 40–55%、不写 a/b/c、KPI 单行、图内不写标题；这些是构图硬规则，和本库现有约定一致。 |
| `research-figures/data-figures/README.md` | `grammar/README.md`、`grammar/modes.md`、`grammar/checks/qa.md` | 路由原则（先看数据形状再看图型）、④/⑦ 分工、QA 清单；只取原则，不搬代码。 |

## 2. 没用的，以及里面有什么

### `figure-studio`（原生项目）

有：`assets/`（style.tokens、recipes.json 941 行、labels.zh/en、figure-brief schema）、
`references/`（catalog、composition、decoupling、ecosystem、language、module-map、qa、
source-data、statistics、style）、`scripts/`（studio.py 3193 行、render_specs、
check_figure_mix、check_figure_map、check_figure_diversity、figure_lock、
audit_studio、smoke_recipes、resolve_context）。

没用：

- `scripts/studio.py`：76 个函数，比本库 `runtime/studio.py`（96 个函数）旧，且还带
  `fig_title`/`panel_label` 这两个本库不再保留的接口。直接搬会降级。
- `assets/recipes.json`：50+ 条数据图 recipe，本库 142 张图已覆盖并扩展；再引入会形成
  第二套图型清单。
- `scripts/render_specs.py`、`figure_lock.py`、`check_figure_mix.py`、
  `audit_studio.py`：面向 bundle/spec/lock 的数据契约，不是本库的一图一文件夹结构。
- `labels.zh/en.json`：本库图内标签已经写在各自的 `figure.py`，再引一份会漂移。

可废物利用：

- `recipes.json` 可用来反查“原生还有哪些数据图 recipe 没进 142 张图”。
- `check_figure_mix.py` 的“重复图型/同源 hero”检测思路，可扩展 `check_figure.py`。
- `references/statistics.md`、`source-data.md` 的统计/来源数据清单，可并入 QA。

### `research-figures`（NewMathAgent）

有：`data-figures/`（README 475 行、QUICKSTART、10 个 references、12 个 scripts、
studio.py 4187 行、recipes.json、style.tokens、language_rules）、`plates/`
（plate_common.py、check_plate.py、4 个 plate 模板、3 张参考图）、`diagrams/`
（draw.io XML/图标/check_layout/export_figure/preview_html）、`single-figure-templates/`
（11 个模板 + previews + render_template）。

没用：

- `data-figures/scripts/studio.py`：95 个函数，本库的 96 个函数是它的超集（多 1 个），
  直接搬会少功能。
- `scripts/render_specs.py`、`figure_lock.py`、`audit_studio.py`、`build_specs.py`：
  bundle/spec/lock 工作流，本库不采用。
- `plates/`：主图 plate 是整版构图，不是图库图型；不并入 `figures/data/`。
- `diagrams/`：draw.io，渲染栈和画风都不同；技术路线图/流程图仍走它自己的 skill。
- `single-figure-templates/`：11 个模板已经以 D 编号进库，重复引入会漂移。

可废物利用：

- `data-figures/references/statistics.md`、`source-data.md`：统计口径/来源数据清单。
- `plates/assets/references/composite_1–3.png`：只当构图参考，不进图库。
- `diagrams/`：保留给技术路线图/流程图，不并入 matplotlib 图库。

### `mathmodel-figure-templates`

有：11 个模板脚本、`render_template.py`、figure-catalog、plot-recipes。

没用：模板脚本已全部进库（D 编号）；`render_template.py` 会复制模板到工作区，形成第二套
事实来源。只用了它“模板是语法、可拆面板”的原则。

可废物利用：`assets/previews/` 可作为画风参考；`plot-recipes.md` 可作为原语文案。

### `plate-figure`

有：`plate_common.py`（字体/语义色/KPI/clean/save）、`check_plate.py`（axes_mm 重复构图、
面板字母、KPI 位置）、4 个 plate 模板。

没用：plate 不是图库图型；`plate_common.py` 的布局能力本库 `runtime/studio.py` 已有
（`axes_mm`、`grid_layout`、`hero_layout`），且本库版本是超集。

可废物利用：`check_plate.py` 的“两个 plate 的 axes_mm 矩形完全相同 → 构图重复”检测，
可以扩展成 stitch 配方的重复检查。

### `paper-diagram`

有：draw.io XML 生成器（framework_3col、roadmap_3phase、roadmap_5band、stageflow_3col、
taskflow_land）、check_layout、export_figure、preview_html、icons。

没用：整包是 draw.io/XML/HTML 栈，输出是可编辑 `.drawio`，画风与 matplotlib 图库不同；
本库明确不含流程图/技术路线图。

可废物利用：保留给技术路线图/流程图；不要并入图库。

### `metaheuristic-optimization`

有：一份 MEALPY 智能优化实验的 SKILL.md（环境核对、文档核对、实验设计、结果交付），
`agents/openai.yaml`，`.disabled-by-default`。

没用：它根本没有绘图代码，是优化算法实验 skill，不是绘图 skill。

可废物利用：优化实验的方法/统计口径；与绘图无直接关系。

## 3. 复用原则

1. **画风一致才用**：只复用时确认配色/线宽/字体与本库一致；不一致的（paper-diagram、
   plate 模板）不并入。
2. **代码不重复**：本库 `runtime/studio.py` 是原生 studio 的超集，不搬。
3. **单一事实来源**：模板脚本已进库的，不再引第二份；色板只引一份。
4. **规则可复用**：构图、QA、统计、路由这些“方法”比代码更值钱，已转写进 `grammar/`。
