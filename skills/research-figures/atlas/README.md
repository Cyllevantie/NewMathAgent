# figure-lab

142 张图全部平铺在 `figures/data/`；颜色/画布/线宽/色阶/3D 都在各自的
`figure.py`，只有字体和字号共用。D61 由 D56 + D57 合成，D60 由 D49 + D54
合成；依赖写在各自 `manifest.json` 的 `requires` 里。

没有现成模板时，按 `grammar/` 的视图语法 + 形状原语 + 样式包生成新图；
见 [`grammar/README.md`](grammar/README.md)。

## 快速开始

```bash
# 跑一张图，重生成它的 example.png
python figures/data/场热力图/figure.py

# 批量
python tools/render_all.py

# 检查 + 生成浏览页
python tools/check_catalog.py
python tools/rebuild_index_md.py
python tools/build_taxonomy.py
python tools/check_taxonomy.py
python tools/build_layouts.py
python tools/build_color_profiles.py
python tools/build_grammar.py
python tools/check_color_families.py --all --coverage
python tools/make_index.py
python tools/make_tag_table.py
python grammar/checks/check_composition.py --layouts
```

## 索引

- [`INDEX.md`](INDEX.md)：D01–D145（当前 142 个）的索引 / 名字 / 家族 / id / 文件夹
- [`FAMILIES.md`](FAMILIES.md)：按 7 个家族分组的清单
- [`taxonomy.json`](taxonomy.json)：机器可读的家族 / 重量 / 拼接角色 / 组合方式
- [`grammar/index.json`](grammar/index.json)：drawing_mode / view / primitives / style_pack / weight / aspect / 面板下限
- [`grammar/layouts.json`](grammar/layouts.json)：2/3/4 面板的 stitch 版式槽位
- [`grammar/panel_rules.json`](grammar/panel_rules.json)：aspect 阈值、最小面板尺寸、覆盖率/比例偏差
- [`grammar/stitch_intents.json`](grammar/stitch_intents.json)：views / compare / showcase / mixed 的轴、图例、标签规则
- [`grammar/color_families/`](grammar/color_families/)：C1–C10 参考颜色家族 + 受控生成规则
- [`grammar/color_profiles.json`](grammar/color_profiles.json)：每图的颜色角色（category / magnitude / series / locked / fixed）
- [`grammar/color_bindings.json`](grammar/color_bindings.json)：颜色角色 → figure.py STYLE 路径
- [`grammar/color_plans/`](grammar/color_plans/)：论文级配色计划 schema 与示例
- [`catalog.json`](catalog.json)：机器可读版本
- [`index.html`](index.html)：带缩略图的浏览页
- [`tags.html`](tags.html)：每张图的 drawing_mode / view / style_pack / weight / aspect / 颜色角色 / primitives / 组合关系标注表
- [`colors.html`](colors.html)：颜色家族色板 + 默认 22 个代表图的多家族预览（`--all` 可全量）

## 组合

叠加（柱+线、直方图+KDE）和拼接（2/3/4 面板）的配方在 `recipes/compositions.json`，
规则见 `recipes/README.md` 与 `grammar/composition.md`。

拼接先定意图——`views`（同体多视）/ `compare`（多体对比）/ `showcase`（并列展示）/
`mixed`——再按面板数、`weight`、`aspect` 选 `grammar/layouts.json` 的 `layout_id`。
4 拼禁止 heavy；3 拼最多 1 个 heavy 且单独一边；横带只收 flat（宽高比 ≥1.8），2.0 左右的图放横带会留白。

## 颜色

论文级外观固定为白底/细轴；网格按图型开 `none/x/y/xy`，不随颜色家族变。颜色只分三层：

- `category`：柱/堆叠/小提琴/雨云/瀑布等大色块图，参与 C1–C10 家族轮换；
- `magnitude`：场/矩阵/3D，cmap 绑定物理量，同量同 cmap，不按图换色；
- `series` / `locked` / `fixed`：多系列只换系列色；机理线稿和 D101 材料色不换。

```bash
python tools/apply_color_family.py D16 --family C2 --out C:/tmp/D16_C2 --force
python tools/generate_color_family.py --seed C2 --id C11 --label 青金 --rotation 10
python tools/pick_color_family.py grammar/color_plans/example_paper_color_plan.json
python tools/pick_color_family.py grammar/color_plans/example_paper_color_plan_3.json
python tools/render_color_previews.py --figures D16,D21,D52 --families C1,C2
```

## 生成新图（没有模板时）

- [`grammar/modes.md`](grammar/modes.md)：视图语法（线划 / 剖切 / 轴测 / 实体 / 场 / 网络 / 极坐标）
- [`grammar/primitives.md`](grammar/primitives.md) 与 [`grammar/blueprints/`](grammar/blueprints/)：形状/标注原语与圆柱、球、半球壳、圆环、喷管、同心层蓝图
- [`grammar/style_packs/`](grammar/style_packs/)：与库内画风一致的样式包
- [`grammar/index.json`](grammar/index.json)：每图的 `drawing_mode` / `view` / `primitives` / `style_pack` / `weight` / `aspect` / 面板下限

```bash
python tools/build_layouts.py
python tools/build_grammar.py
python tools/compose_figure.py --list-blueprints
python grammar/checks/check_figure.py --mechanism
python grammar/checks/check_composition.py --pair D01 D02
python grammar/checks/check_composition.py --plan grammar/specs/example_stitch_views.json
```

## 调样式

- **颜色 / 画布 / 线宽 / 色阶 / 3D**：改对应 `figure.py` 顶部的 `STYLE`。
- **字体 / 字号**：改 `styles/typography.json`。`zh` / `en` 是常规 sans 档，`serif` 是 Times New Roman + 宋体回退的期刊档，`serif_display` 是同一字体的放大档。
- **合成关系**：D61 由 D56 + D57 合成，D60 由 D49 + D54 合成；`requires` 写在各自 `manifest.json` 里。

## 目录

见 [`SKILL.md`](SKILL.md)。别名只在 `aliases.json` 里做映射，不单独出图。
