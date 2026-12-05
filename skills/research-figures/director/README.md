# director：claim → 图 → 面板

把 claim 映射到候选池、figure_map、panel_plan 和渲染 spec。

## 流水线入口

```bash
# 0) claim -> 全库候选池（不是 figure_map；AI 读 when/avoid 选型）
python skills/research-figures/director/recommend_panels.py --claims reports/CLAIMS.json \
  --out reports/panel_candidates.json

# 1) 选型定稿后扩充本题配色计划，再生成一个图一个 spec
python skills/research-figures/director/plan_colors.py --root . --map reports/figure_map.json
python skills/research-figures/director/build_specs.py --claims reports/CLAIMS.json \
  --map reports/figure_map.json --out figures/spec

# 2) 面板合同 + 视觉复核骨架
python skills/research-figures/director/build_panel_plan.py --claims reports/CLAIMS.json \
  --map reports/figure_map.json --out reports/panel_plan.json
python skills/research-figures/director/build_visual_review.py --map reports/figure_map.json \
  --plan reports/panel_plan.json --out reports/VISUAL_REVIEW.md
# ⑦ 填掉 VISUAL_REVIEW 的 _待填_；有 scene 面板时会自动生成「## 设计检查」
# 表（渲染前 compile_scene + audit_spec，宽度取 rect_mm[2]），不要手改；
# 改过 scene/synth.ir 或 rect 后重跑本脚本 --force 刷新。

# 3) 软重复统计（不 FAIL）
python skills/research-figures/director/check_visual_repetition.py --map reports/figure_map.json \
  --plan reports/panel_plan.json
#    同时看 counts.atlas_uses / repeated_atlas / unused_pool / unused_families；
#    build_visual_review 生成的“家族覆盖”表要逐族写用/不用理由，
#    check_visual_review 会硬检查每一行（含未用族的 why_not）。

# 4) 机械门禁：四个检查器 + panel_plan + VISUAL_REVIEW + spec 归属
python skills/research-figures/director/gate.py .
```

候选池不是 `figure_map`：`recommend_panels.py` 把每个 claim 对全库 142 型中
可当 panel/subfigure 的 134 型按用途描述打分。默认 `--pool-mode intent`：claim
从 statement/claim_type/structure/字段名打“事件、前沿、剖面、配对、敏感性…”标签，
模板从 `name/when/description/primitives` 打同一套标签，适用性标注只作先验；
`adapt_panel.assess` 再判 `bind/degrade/derive/synthesize/blocked`，只有 blocked
出池。`--pool-mode applicability` 回到逐模板适用性硬筛，`family` 回到家族表。
AI 读候选的 `when/avoid` 和 `adapt.mode` 选型，不手填模板。

模板是参考语法，不是硬契约：`config/template_adaptation.json` 声明每个模板的
`core/optional/recipe/fallback`；`adapt_recipes.py` 用 `derive_views` 把现有数据
拼成模板需要的形状（D62 差值背景柱、D66 阈值前沿、D29 事件时刻、D07 配对值）。
`compose_figures.py --out ...` 按描述提出加/换面板的草稿，默认只在内存评估派生，
不写派生 NPZ 或 `derived_manifest.json`。草稿的 `derivation_plan` 只保留选中面板的
依赖链；确认草稿后执行计划，再生成 spec。执行前核输入哈希和算子版本，过期则重新规划。

```bash
python skills/research-figures/director/compose_figures.py --root . \
  --map reports/figure_map.json --out reports/figure_map.draft.json
python skills/research-figures/director/compose_figures.py --root . \
  --map reports/figure_map.draft.json --execute-plan --out reports/figure_map.draft.json
```

需要边规划边写出选中依赖时显式加 `--materialize`。缓存关联所有实际输入依赖、算子、
参数和代码指纹；命中后仍核输出哈希及每字段的 `shape/dtype/size`，其中 `size` 是元素数。
未选择的候选不会生成派生文件；满四面板仍保留合法的面板替换。

候选的 `adapt.mode` 表示适配策略，`readiness.status` 表示实际输入核验结果。
`ready` 是已确认的具体绑定，`needs_binding` 是尚未核实，`unsupported` 是本次输入
不满足前提。`shortlist` 只列已就绪项，完整候选池仍可选择；当前未覆盖的配方不自报就绪。
每个 claim 另有 `balanced_pick`：同题内优先选未用过的可绑定模板。它有不同模板时，
跨图重复会被 `check_figure_map` 判 FAIL；为空/相同表示没有第二个可绑定编码，此时
优先用 `custom:synth` 换一个 mark type，确需重复才写 `why_repeated`。
候选命令用 `--root` 指定数据工作区；库调用不提供 `workspace` 时只给结构建议。

`config/atlas_applicability.json` 是逐模板的语义层：每个模板写清它能以 `hero`
还是 `support` 承载哪些 claim type。intent 模式下它是排序先验，applicability
模式下它是过滤层，家族表退回排序、覆盖统计和多样性检查；`enforce: true` 时
`check_panel_roles.py` 会要求 hero 模板对该 claim type 标为 `hero`。`check_atlas_applicability.py --root .` 校验
142 个模板全覆盖、hero/support 不冲突、每个 claim type 至少有一个 hero，并检查
家族表没有指向“没有可承载模板”的死角。候选池加 `--used reports/figure_map.json`
会给已用模板降权；`--diverse` 再按“未用优先”给一份 hero/support 草稿（分数贪心，
仍需按 `when/avoid` 复核）。`check_panel_aspect.py` 软检查槽位形状：分布图不占满宽、
单序列折线不放进 3:1 扁条、稀疏表格不占大位。

`custom_panels.py` 是 atlas 的缺口补位：`atlas="custom:threshold_timeline"` 等
声明式面板直接调用 `studio` 基元，`field_map` 写 `series`（x/y/label）和 `level`。
`recommend_panels` 在 series 型 threshold claim 只剩 D95 时会自动给出
`custom:threshold_timeline` / `custom:ecdf`；`build_specs` 与 `render_panels`
都接受这个前缀，不需要手写 `figure.py`。

`custom:ablation` / `custom:bracket` / `custom:time_budget` / `custom:invariance`
是四类证据图：`ablation` 用 `field_map` 的 `categories`/`values`（可选
`baseline`/`low`/`high`），画同基线的逐项消融；`bracket` 用
`levels`/`lower`/`upper`（可选 `feasible`），画逐级收紧的上下界；`time_budget`
用 `stages`/`durations`（可选 `total`，分段之和必须等于它），画累计时间瀑布；
`invariance` 用 `parameters`/`values`/`baseline`（可选 `flip`），按 |Δt| 排序，
右侧一列写结论是否翻转。画法在 `evidence_panels.py`，都走 `studio` 基元，不重算模型；
`recommend_panels` 在“类别/分组 + 数值”都可用时会给 sensitivity/contrast 配
`custom:ablation` 与 `custom:invariance`、给 composition 配 `custom:time_budget`；
`bracket` 的数据形状 roles 表达不了，由 director 在 figure_map 里手写。
`custom:table` 用 `columns`/`rows`（可选 `highlight`/`align`/`col_widths`/`font_scale`；
`highlight` 是 0-based 数据行号）画通用证据表：精度–代价、观测/代理/预测、实验台账、
条件化主表都走它。
`custom:contrast2x2` 用 `row_labels`/`col_labels`/`values`（2×2），可选
`baseline`/`oracle`/`selected`/`capture`/`direction`：四格按基线→下界着色，
右侧画归一化改进捕获率。`direction="lower"`（默认）按
P=(基线−选中)/(基线−下界)；`direction="higher"` 按
P=(选中−基线)/(下界−基线)，着色方向同步翻转。
`build_panel_plan` 现在也读 custom 面板的 `weight`：`table` 是 heavy，其余证据面板
是 medium；候选池对 sensitivity/contrast 给 ablation/invariance、对 contrast 给
contrast2x2、对 threshold_event/convergence 给 bracket（support）、对
sensitivity/convergence/composition/contrast 给 table（support）。`contrast2x2`
属 matrix 家族，做 hero 时若该 claim 的首发家族不含 matrix，仍需写 `hero_exception`。

`custom:scene` 是“模型自写 Scene JSON”的入口：panel 里直接写
`"atlas": "custom:scene"` 和 `"scene": {...}`，不需要 bundle/field_map；
`build_specs` 把 scene 原样带进 spec，`render_panels` 用 `compile_scene`
编译，面板宽度取自 axes 的实际物理宽度。scene 的对象、关系和 `design`
写法见 `scenes/README.md`。交付前先跑
`check_scene.py --scene <file> --width-mm <面板宽>`：它回填
`farthest_pair`/`cover_circle` 等派生值，hard issue 会让渲染直接报错，
而不是悄悄出图。`build_panel_plan.py` 的起始
版式按 role/atlas weight 分配：hero 或 medium/heavy 的 mechanism 锚点拿大位；
panel 上写 `layout_priority` 可显式覆盖这个顺序。版式是确定性的：同 role/weight
得到同一签名，重复布局门禁会要求换构图或写 `layout_exception`；不再用 fig_index
抖动掩盖重复。figure_map 可用 `layout.mode` 覆盖起始版式：
`single` / `side_by_side` / `stack`；`stack` 会读每个模板的 `STYLE["axes_rect"]`
反算 rect，使上下排 axes 的左右边和 x 轴标题中心一致。起始变体：

| 面板数 | 大位规则 |
|---|---|
| 2 | hero 宽 55/60/65%（light/medium/heavy）；无 hero 时 50/50 |
| 3 | 大位 38/42/46%；mechanism 锚点默认左，distribution/category 锚点默认右 |
| 4 | 默认 2×2；heavy 或 medium mechanism 锚点用 1+3（左或上大位）；堆叠面板 <24 mm 时回退 2×2 |

`gate.py` 的输出是 `{"checker": "director_gate", "issues": [...]}`；没有
`CLAIMS.json` 也没有 `figure_map.json` 的旧工作区直接跳过，两者只出现一个则判失败。

## Phase 1c 检查器

契约见 `../PHASE1C_CONTRACT.md`。四个检查器都接受
`--claims PATH --map PATH --out PATH`，返回 `issues / advisories / counts`，
有 issue 时退出码 1。

| 检查器 | 管什么 |
|---|---|
| `check_claim_quality.py` | claim_type 枚举、evidence_refs 非空、拒绝纯视觉描述、一条 claim 一个命题 |
| `check_figure_map.py` | 每个 claim 要么是某图 primary、要么进入某图 supporting_claim_ids；面板 claim_id 存在；main 图一个 hero；why 必填 |
| `check_panel_roles.py` | 一个面板一个 role、panel_id 图内唯一、main 一个 hero、support 可零 hero |
| `check_evidence_registry.py` | `(claim_id, atlas, fields)` 全篇唯一、absorbed_bundles 不得掩盖未承载 claim |

`figure_map.json` 顶层可写 `standalone_figures`：由 7Route-diagram 在面板链之外渲染的
几何/机理图（`fig_geometry_*`），每项含 `figure_id / primary_claim / family / section /
width_mm / height_mm`。`check_evidence_registry` 和 `check_figure_diversity` 把它们算作
claim 覆盖；几何图的“回答什么 / 与谁互补 / chain”由
`skills/7Route-diagram/scripts/check_geometry_decisions.py` 检查，并已接进
`check_figure_plan.py --stage drawio`。

`check_visual_repetition.py` 是唯一不 FAIL 的检查器：除了家族/布局重复，它还报
`atlas_types`（全篇用了多少种 D）、`family_panels`（每族面板数）、
`unused_families`，以及 `atlas_uses` / `repeated_atlas` / `unused_pool`。
未用族先查 `atlas/FAMILIES.md` 的 `when/avoid`：数据支持就补一个面板，确实不适用
就在 `VISUAL_REVIEW.md` 的“家族覆盖”表写 why_not；`check_visual_review.py` 会核这
7 行是否齐全、是否还留着占位符。不要为了凑族数硬换图型。

`unused_pool` 是每条 claim 的候选池里还没用上的模板数；同一个模板被重复使用时，
advisory 会点名这些备选（例如 D95 用了 6 次，Q2.2 还有 D21/D03/D27 未用）。同一个 D
超过 2 次先换池内备选，确认保留就在 `figure_map` 写 `why_repeated`。这比放宽家族表
更能增加成图花样：可绑定的 40 个模板目前只用了 14 个。

**版面按角色定，不按模板惯性。** 机理/几何图（`mechanism` 族、`weight=medium/heavy`）
如果承担模型对象或本节锚点，给大面板（例如 1 左 2 右的左位），不要默认塞进边角；
只是 support 时可以用小面板，但要在 `VISUAL_REVIEW.md` 写清为什么。三个面板同等重要时，
由 AI 判哪个是 hero；若机理图承担模型对象/本节锚点而占了大位，在 `VISUAL_REVIEW.md`
写清它与数据 hero 的分工，不要求 hero 面积最大。场图按
`check_visual_repetition.py` 的 `field_figures` 统计，矩阵热力图看
`family_panels.matrix`；不设固定张数，多时先看能否用剖面/分布/相图替代，保留要写 why。

```bash
python skills/research-figures/director/check_claim_quality.py \
  --claims skills/research-figures/director/tests/fixture_CLAIMS.json \
  --map skills/research-figures/director/tests/fixture_figure_map.json \
  --out build/claim_quality.json
```

fixture 在 `skills/research-figures/director/tests/`。`absorbed_bundles` 的 bundle → claim 映射写在
`CLAIMS.json` 的 `bundles`（或每条 claim 的 `bundle` / `bundles`）；没有映射时
只给 advisory，不硬判。

## 已有

- `director/recommend_panels.py`：每个 claim 对全库 134 个 panel/subfigure 型打分，默认按逐模板适用性标注筛、按家族留 top N；
  `build_panel_plan.py` 按 role/atlas weight 给大位，候选/版式都不靠手填模板。
- `director/render_panels.py`：按 `panel_registry.json` 把多个 panel 渲染进一张 figure。
- `director/bind_panel.py` / `bind_figure.py`：把 bundle 字段按 `field_map` 绑到模板的
  `draw` 契约；figure-only 模板走整图路径。
- `director/check_atlas_reachability.py`：报告 134 个 panel/subfigure 的可绑定情况。
- `data-figures/assets/recipe_atlas_map.json`：旧 recipe / 别名 → atlas D 的逐条
  映射（60 recipe + 48 声明别名 + 31 个旧 dispatch 内部拼写 + 9 个旧 custom 内部拼写 = 148 条）。
  `mode=same-id` 是同名模板，`remap` 是换到更贴切的 D，`composite` 由本目录的
  `render_panels` 拼多个面板。`studio.atlas_target()` 返回同一条解析；
  `check_recipe_atlas.py --table` 打印全表。
- `data-figures/scripts/atlas_adapter.py`：旧声明式 spec 的 atlas 适配器；
  `render.atlas="auto"` 时优先走模板，未覆盖的 recipe 直接报错，不再回退旧 renderer。
- `atlas/atlas_runtime/panel_registry.py`：141 模板分类。
  - `panel`：`draw(ax, data)`，81 张；
  - `subfigure`：`draw(fig, data)`，25 张，可用 `Figure.add_subfigure` 嵌入；
  - `figure`：8 张 bespoke 签名，只能整图使用。
- `atlas/atlas_runtime/panel_context.py`：per-panel STYLE / rcParams 保存与恢复。
- `atlas/atlas_runtime/panel_layout.py`：1–4 panel 的毫米矩形。

## 用法

```python
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "research-figures"
sys.path[:0] = [str(SKILL), str(SKILL / "atlas")]

from director.render_panels import render, boxes
specs = [
    {"folder": "场热力图", "rect_mm": boxes(3)[0], "data": {...}},
    {"folder": "分组柱",   "rect_mm": boxes(3)[1], "data": {...}},
    {"folder": "多时刻剖面族", "rect_mm": boxes(3)[2], "data": {...}},
]
render(fig, specs, width_mm=160, height_mm=100)
```

## 不做

- 不设固定视觉家族配额；
- 不强制所有模板变成单 Axes panel。
