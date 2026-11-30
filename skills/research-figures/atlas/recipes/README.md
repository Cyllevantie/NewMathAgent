# 组合配方（overlay / stitch）

`compositions.json` 记录“多张图怎么拼”，和 142 个原子图型分开。原子图型回答“画什么”，
配方回答“叠加还是拼接、谁主谁辅、各占多少、用哪个版式”。

## 两种模式

| 模式 | 定义 | 例子 |
|---|---|---|
| `overlay` | 两张图共用同一坐标系（同 x 或双 y 轴） | 柱+线（D78）、直方图+KDE（D54）、散点+拟合（D49）、场+前沿（D66） |
| `stitch` | 2–4 个独立面板并排/上下拼 | 重要度+蜂群（D31）、热图+侧条（D77）、分布三联（D35）、STL（D48） |
| `custom` | 现有原子图与配方都不匹配时自造 | 新机理图、新组合 |

## overlay 可读性

叠加前先跑 `python grammar/checks/check_composition.py --pair A B`；
编码类与允许/禁止组合只写在 `grammar/overlay_rules.json`，人读说明见
`grammar/composition.md` §1。

## stitch：先定意图，再选版式

每条 stitch 配方带三个字段：

| 字段 | 取值 | 含义 |
|---|---|---|
| `intent` | `views` / `compare` / `showcase` / `mixed` | 同体多视 / 多体对比 / 并列展示 / 混合 |
| `layout_id` | `layouts.json` 的 id 或 `custom` | 2/3/4 面板的具体槽位 |
| `panel_count` | 2–4 或 `"dynamic"` | 面板数；动态面板在 `layout` 里说明 |

意图规则：

| intent | 轴 / 图例 | 面板大小 | 标签 |
|---|---|---|---|
| `views` | 共享变量对齐；同一编码共享色标；图例放在各面板上方 | 等权；heavy/detail 才给 hero | 视图名（AB、BC） |
| `compare` | 统一量程、单位、色标 | 允许 hero | 案例名 |
| `showcase` | 各自量程，只统一画风 | 可 hero 可等权 | 案例名 |
| `mixed` | 按更严的规则走 | 等权 | 混合 |

版式清单与硬规则见 `grammar/composition.md` §4–§5，机器定义见
`grammar/layouts.json`。`stitch_ok` 只是推荐组合，不是硬白名单。

## 先选族，再选型，再定组合

1. 看数据/任务 → 在 `taxonomy.json` 的 7 族里选一族。
2. 族内按 `label_capacity`、数据形状筛图型；少于 `min` 或超过 `max` 不选。
3. 一张图能说清 → 原子图。
4. 两种编码共用坐标轴 → `overlay`。
5. 多个视角、机理+数据、主图+边缘/残差 → `stitch`。
6. 按 `weight` / `aspect` / `min_panel_mm` 选版式：

| 组合 | 版式 |
|---|---|
| 1 重 + 1–3 轻 | `S2_h_hero` / `S3_1p2` / `S3_2p1`，重图单独一边 |
| 2 个中/轻 | `S2_h` / `S3_h3` / `S4_grid` |
| 全扁平 | `S2_v` / `S3_v3` / `S4_stack` |
| 扁平横带 + 主图 | `S2_band_top` / `S2_band_bottom` / `S3_1over2` / `S3_2over1` |
| 4 个 | `S4_grid` / `S4_stack` / `S4_1p3`；**禁止 heavy** |
| 机理 + 数据 | `S2_h_hero_right`，左机理 36% + 右数据 60% |

## 使用方式

- **直接套模板**：用配方里的 `example`（如 D31、D77）作为现成图型。
- **现场拼**：按 `intent` / `layout_id` / `components` / `layout` / `constraints` 用原子图脚本组合；
  组合图登记 `composition: stitch|overlay` 和 `requires`。
- **新造**：走 `custom_new`，但仍要遵守 `weight`、`aspect`、`min_panel_mm` 和标签数量阈值。

## 校验

```bash
python grammar/checks/check_composition.py --layouts
python grammar/checks/check_composition.py --all-recipes
python grammar/checks/check_composition.py --plan grammar/specs/example_stitch_views.json
python grammar/checks/check_composition.py --plan grammar/specs/example_stitch_4up.json
```

`--plan` 检查：面板数、槽位、heavy 数量、最小尺寸、留白、比例偏差、共享变量方向。
`--strict` 把警告也当失败。

## 硬规则

- 4 拼禁止 heavy（场图/热力图/3D/大矩阵/大网络）。
- 3 拼最多 1 个 heavy，且单独占一边。
- 横带只收 flat（宽高比 ≥1.8）；D53 这类 2.0 的图放横带会明显留白，优先 `S2_v` 或主图区。
- 重图（场图、3D、大矩阵、大网络、环形热图）只当主图，不缩成小图。
- 圆周类图型节点少于 6 个不画；和弦图少于 8 个不画。
- 标签超过图型 `max` 时，先减标签或换型；不要硬塞。
- 图内文字语言按 `reports/FIGURE_CONTEXT.json` 的 `language`；中文模板中文、英文模板英文，不默认中文。数学符号/单位/专有名词保留原写法。
