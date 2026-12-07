# 当前定稿样式规范（图宽、色板、字号与图面约定）

## 0. 当前定稿样式（先看这一节，再看后面的通用规则）

- **论文主图**：每个问一张主图，走 **claim → 候选池 → figure_map → spec → 渲染** 的 director 链。
  先读 ④ 已写的 `reports/CLAIMS.json`、`figures/DATA_MANIFEST.json` 与
  `reports/FIGURE_TASKS.md`（不重写 CLAIMS）：每条 claim 一个命题，`claim_type` 取
  trend/spatial_structure/distribution_shift/contrast/ranking/composition/
  relationship/response_surface/threshold_event/sensitivity/convergence/mechanism，
  `evidence_refs` 指向 bundle 字段或 results，`falsifier` 写可证伪条件。写 figure_map
  前先跑
  `python skills/research-figures/director/recommend_panels.py --claims reports/CLAIMS.json --out reports/panel_candidates.json --shortlist-out reports/panel_shortlist.json --quiet`。
  先读 `panel_shortlist.json`。每条 claim 最多三项，含通过真实数据试绑的
  `atlas / bundle / fields / field_map`。选其中最能表达结论的一项，复用其绑定并先出一张小样。
  某条 claim 的短名单为空或没有合适画法时，再查完整候选池里该 claim 的
  `readiness / when / avoid`，只核对计划选用的模板。
  `--pool-mode applicability` / `family` 只作对照或调试，不是默认流程。家族表仍参与
  排序、覆盖统计和多样性检查。
  hero 的**角色门禁**仍要求 `applicable="hero"`（或用 `hero_exception` 说明），
  但这是成图后的检查，不是候选池的先验过滤；有合适的 `support` 级候选时优先给
  hero 配一个，不要拿 hero 级模板硬当 support；确实没有合适 support 才留空。
  **support 面板必须从该 claim 的候选池里选**；池外 support 直接 FAIL，
  `off_pool_reason` 不再豁免。池内没有合适编码时改用 `custom:<primitive>` + `based_on`，
  不许退回 D16 这类旧 figure_map 的默认柱图。
  如果候选池里没有能承载的 atlas（典型是 series 型 threshold claim 只剩 D95），
  生成器会给出 `custom:threshold_timeline` / `custom:ecdf`；它们是 `studio` 基元的
  声明式面板，`render_panels` 直接画，不用手写 figure.py。field_map 写
  `series`（x/y/label）和 `level`，见 `director/custom_panels.py`。
  所有 `custom:*` 面板优先写 `based_on: Dxx`：选同家族、候选池里分数最高的原子模板，
  先从该模板的 `figure.py` 抄坐标轴、图例、标注和配色，再改数据绑定；
  **不要从零手写一套画法**。确实没有模板/基元可复用的极特殊情况才允许自写，
  写 `custom_reason` 或 `single_encoding_reason` 记录原因即可，**不设人工复核门**。
  `build_specs` 缺 `based_on` 时按候选池自动补；有 `custom_reason` /
  `single_encoding_reason` 时按自写处理，不强制补 `based_on`。
  **同一图族（如 `fig_q3*`）的多张 support 图尽量不跨图重复同一 atlas / 同一 visual encoding**
  （例如 `fig_q3_h_m`、`fig_q3_c_air`、`fig_q3_ident` 都用 D71 的 `dot_rank`）。
  同一张图内部的 Q3/Q4 配对面板可以共用模板；跨图优先换池内另一个可绑定模板。
  池里没有第二个可绑定模板时，优先改用 `custom:synth` / custom 基元
  生成不同 mark type（dot / bar / lollipop / interval / line …），并写
  `based_on`。生成器给的 `balanced_pick` 是同题分散的起点：如果它给出了同题不同的
  可绑定模板，跨图重复直接 FAIL，`why_repeated` 不能豁免；只有 `balanced_pick`
  为空或与已选模板相同（确实没有第二个可绑定编码）时，才允许写 `why_repeated`
  保留。仍要按 `when/avoid` 和数据可绑定性复核。
  literal 的类型、来源和单位按 `docs/VISUALIZATION.md`「数据图契约」登记；实证结果不能改称标签或题给常量。
  已有 figure_map 时重跑候选加 `--used reports/figure_map.json`，已用模板降权；
  要一份多样性草稿加 `--diverse`（`diverse_picks` 只是按未用优先的分数贪心，
  仍需按 `when/avoid` 复核，不能盲用；D43/D33/D30 这类容易语义错位）。
  同一模板在同一图族（如 `fig_q3*`）的多张 support 图之间尽量不重复；池内没有备选时用 `custom:synth`
  换 mark type。`balanced_pick` 有不同可绑定模板时跨图重复直接 FAIL；只有
  `balanced_pick` 为空/相同才允许写 `why_repeated`。同一张图内部的配对面板
  重复（如 Q3/Q4 两列）也写 `why_repeated`。
  D30/D32/D33/D50/D61/D79/D80/D81 是 figure-only，只能整图使用，不能当面板。
  再写 `reports/figure_map.json`：`figures[]` 写
  `figure_id`、`figure_level=main|support`、`section`、`primary_claim`、
  `supporting_claim_ids`、`width_mm`、`height_mm`、`absorbed_bundles`；`panels[]` 写
  `panel_id`、`role`（hero/comparison/distribution/diagnostic/mechanism/robustness/
  support）、`claim_id`、`atlas`（见 `skills/research-figures/atlas/INDEX.md`）、`fields`、`why`。选定面板后先跑
  `python skills/research-figures/director/check_figure_map.py --claims reports/CLAIMS.json --map reports/figure_map.json`。
  `panel_binding_failed` 时按图 ID、面板和模板字段格式修 `field_map` 或换画法，再试绑定。
  绑定通过后，把已确认的选型及几何决策表写入 `reports/DRAWIO_REPORT.md`。完成导出和目检后补记录。
  再跑
  `python skills/research-figures/director/plan_colors.py --root . --map reports/figure_map.json`
  更新 `reports/color_plan.json`。同题返修沿用已有色样，只给新系列或场变量配色。再跑
  `python skills/research-figures/director/build_specs.py --claims reports/CLAIMS.json --map reports/figure_map.json --out figures/spec`。该入口同时核对并登记当前合成 IR。
  再跑
  `python skills/research-figures/director/build_panel_plan.py --claims reports/CLAIMS.json --map reports/figure_map.json --out reports/panel_plan.json`。
  写 `reports/VISUAL_REVIEW.md`（可先跑 `build_visual_review.py --map ... --plan ... --out ...`
  生成骨架，再把 `_待填_` 全部换成具体理由；`figures/OUTSIDE_WARNINGS.json` 有记录时
  还会生成 `## 框外警告` 表，重渲后跑 `--refresh-design` 刷新）；跑
  `python skills/research-figures/director/check_visual_repetition.py --map reports/figure_map.json --plan reports/panel_plan.json`，
  重复视觉家族/同一模板写 `why_repeated`，重复布局写 `layout_exception`；同一模板
  重复时先看 advisory 里的 `unused_pool` 备选，能换就换（D95 这类高频模板尤其）。
  **figure_map 必须在 spec 之前**：没有 figure_map 归属的 spec 不许存在；盘上遗留的旧
  bundle 名 spec 要先删除或迁移到新 figure_id，不能留成 orphan。主图在
  `figures/make_figures.py` 里用 `director/render_panels.py::render_bound`（spec 带
  `bundle` + `field_map`）或 `render`（面板已带 `data`）按 spec 的 panels
  渲染，panel 的 `rect_mm` 取 `reports/panel_plan.json`（由
  `director/build_panel_plan.py` 按 layout 策略生成）。figure_map 用
  `layout: {mode: single|side_by_side|stack|grid|mosaic}` 声明版式；`grid` 用
  `columns`+`last_row_full`，`mosaic` 用 `slots=[row,col,rowspan,colspan]` 表达
  上1下2/左1右2/左2右1/2×2；`stack` 由生成器读模板
  `STYLE.axes_rect` 反算 rect，保证上下排 axes 左右边对齐、x 轴标题共中心，
  不要手改 `panel_plan.json`。保留 spec 生成的 `options`：分类图按系列名称分配颜色，
  场图用量名和单位选色阶。手工指定颜色时，跨图可比较的同名系列保持同色。
  **槽位按图型选**：优先 **1 面板高信息密度单图** 或 **1×2 同尺度并排**（`single`/`side_by_side`/`stack` 均免除跨图同构惩罚）；2×2 仅用于同质 Small Multiples，禁止异质 4 合 1 仪表盘与默认 KPI 条。场图/机理图给宽槽；分布图（云雨/小提琴/直方图）给小槽，不占满宽；
  单序列折线不放进 3:1 以上的扁条；3 面板优先上1下2（场图+两张分布）或上2下1
  （两张线图+宽场图）。排序/分布柱图可在 `options` 中启用 `color_mode: "sequential"` 与 `sequential_ramp: "ocean"`，曲线/散点单图可声明式挂载 `zoom_inset`、`threshold_band`、`stat_note` 与 `callouts`。跑
  `python skills/research-figures/director/check_panel_aspect.py --map reports/figure_map.json --plan reports/panel_plan.json`，
  按 advisory 改版式。hero 面板承担该问
  主 claim，每张 1–4 个 atlas 面板。**问数由题目决定，不固定四问**：这里指数据主图，
  每问一张、有几问画几张；几何图另行按需判断，不要求每问一张。不要为了凑“四张”把两问
  硬拆成四张，也不要少画数据主图。画布默认 **160×100 mm**，
  内容多时最高 **120 mm**；超过先拆面板/拆图，不要靠加高画布。保存前调
  `director/page.py::assert_fit(width,height)`（A4 210×297 mm、正文实测内容框
  163.2×259.3 mm），超框直接报错。图内语言=模板语言（`reports/FIGURE_CONTEXT.json`；
  例如 CUMCM 当前模板解析为中文）；图内只写面板短描述（如「三时刻截面」），3+ 个异质面板按顺序用大写 A/B/C… 角标；
  `figure_text_guard` 在保存前拦截整图标题、小写 a/b/c 面板字母、`Panel a: …` 说明句和来源脚注。主图只走 figure_map，
  不新增 `figures/plate_*.py` 或旧的模板目录；本阶段最后跑
  `python skills/research-figures/director/gate.py .`（四个契约检查 + panel_plan +
  VISUAL_REVIEW + 孤儿 spec + `check_visual_quality` 的图例/配色/密度/版式自检）。
- **技术路线图**：参照 `references/route-diagram.md` 的 **flow1 问题路由树语法**
  （输入带 → 共用模型容器 → 条件菱形链 → 各问支链 → 结果文档/胶囊），但**不是照抄
  某一张参考图的坐标**。每题的输入、真实分支、支链数量和结果文档都不同，**构图要由
  你按本题的证据链自己设计**——就像 director 主图模块那样：模板只给语法和阅读
  顺序，不给固定骨架。`skills/7Route-diagram/assets/roadmap_templates/flow1.png` /
  `flow2.png` 是两张已生成的参考实现；`scripts/flow1_roadmap.py` 是**示例（2026A）
  的参考实现**，不是必选模板。可以改它的内容槽位、列数、支链顺序、结果文档排布，甚至另写
  生成器；但必须满足 `references/route-diagram.md` §5 的硬规则和 §6 的 8 条自检。
  每个问优先用 `config/visualization.json` 的 `roadmap_question_palette`（低饱和；没有才
  回退 `question_palette`）对应项上色；问数不是固定四问，超过现有 Q1–Q4 时按同一语义
  色阶补色，不要硬凑四个问题。图内方法名以本题 `code/` 与结果文档为准；不要写代码里
  不存在的方法/积分器名（例如把实际用的显式格式写成未实现的 Radau/Newton）。生成后先跑
  `python skills/research-figures/diagrams/scripts/check_layout.py figures/fig_roadmap.drawio --flow`，
  再按 §6 打开 PNG 逐框量；**不许出现悬空箭头、缺入口的支链、没有「是/否」标签的
  菱形出口**。
  **不要直接 `python figures/make_roadmap.py` 就交**：先在
  `reports/ROADMAP_DESIGN.md` 写本题的结构清单——题面有几个问、每个真实二选一是
  什么、每支链几步、结果文档几个、哪些框可以合并；再按这份清单画。参考实现的
  节点数量/顺序/列数只是某一份历史解法的形态，不能当作填空模板；本题结构不同就必须
  改列数/支链顺序/结果文档排布，甚至另写生成器。`DRAWIO_REPORT.md` 再写
  「结构选择 + 真实分支清单」和「逐框自检 8 条」；只放大画布不算修排版。
- **几何图**：按需画，不按问数凑。几何关系值得解释才画；几何不同的模型可以各一张
  （共用域一张、动域另起一张；文件名是命名示例，实际数量由本题模型决定）。同一模型
  需要拆成多张时，每张必须回答不同问题（整体/局部/剖面/参数化），不强制合并；没有
  几何/物理对象的问不配图。二维局部、截面与尺寸关系用等比例矢量图。物理立体图每张用
  180 mm 多视角画布，正文按 163.2 mm 置入检查字号。真正重复（同一问题/同一视图）的旧图
  删掉 PDF/SVG/PNG/scene.json 并从 manifest 移除。仅物理立体图逐张跑 `qa_physical3d.py`，
  并把结果合并写
  `reports/FIG_GEOMETRY_3D_QA.json`（`ok=true`，`parts` 用本题的 part 名；每个 part 里
  保留 qa_physical3d 的原始 `report`（嵌套 `pdf`/`png`/`scene`），交付层会递归读
  `errors`/`warnings`，只写顶层空数组会漏掉真实 QA 问题）。
- **支撑图不是“不进论文”图**：`FIGURE_TASKS.md` 里的 `support` 只说明它是支撑面板，
  最终放正文还是附录由本阶段的 `FIGURE_PLAN.md` 决定（`body_must=false` 的可选图两边
  都可以）。不要用 `included=false` 把一张有独立 claim 的支撑图藏掉，也不要因为一个
  panel 与主图重复就删整张 spec。同一 bundle 与主图同源时，先看能不能在
  它未用的编码家族重画（例如 3D 曲面换成带数字的 2D 矩阵热力图、散点换成配对区间/云雨图）；
  能重画就登记成独立图。只有**全部 panel 都被主图或合成图覆盖、且没有新 claim** 时，才写
  `absorbed_by=<承载图 id>`（保留 bundle/spec/lock，不单独出图）。不要硬编码某题图 id 的
  跳过名单——每轮用 `director/gate.py` 的 `check_evidence_registry` 现算证据键。
- **图级判重（主 agent 收尾必做；按 panel，不按整张 spec）**：同一 claim 的同一证据键
  `(claim_id, atlas, fields)` 只出现一次。主图 hero 已画的 3D 曲面/矩阵热力图/网络图/
  观测-预测平面对照（scatter/hexbin），以及被合成图 `absorbed` 的 bundle，不得再出同源同图型。

  **遇到重复不要先删，按顺序处理**：
  1. **优先补新图/新 claim**：从结果报告里找还没出图的独立证据（模型对照/消融、
     TSTR/负控制、敏感性汇总）——这是首选，既保留原图又增加信息；
  2. **换编码**：同一 claim 改到主图未用的家族（如 bar → profiles/dot_interval、
     scatter → paired_dumbbell/raincloud）；⑦ 直接在 `figures/spec/<id>.json` 里
     改 recipe/options/layout，但不得改 manifest 的 fields/claim/statistics；
  3. **全量覆盖才吸收**：只有一张 spec 的所有 panel 都被主图/合成图覆盖、且没有新 claim
     时，才按 `absorbed_by` 处理（保留 bundle/spec，不单独出 PDF），不要删 spec/panel。

  **不要因为一个 panel 重复就删整张多面板 spec**：
  `check_evidence_registry` 按 `(claim_id, atlas, fields)` 点名重复面板。部分重复时保留
  其余 panel（它们有自己的 claim），只处理重复的那个 panel。若 claim 依赖被改的 panel，
  交 ⑤ 复核、由 ⑤ 回 ④ 拆分 manifest 条目，不要自行改 claim。多 agent 的图全部回来后
  主 agent 跑 `python skills/research-figures/director/gate.py .` 直到无 issue；
  `render_specs.py` 只用于未被主图吸收的支撑 spec，`--include-duplicates` 只用于诊断。
- **全篇数据矩阵热力图只保留 1 张**：主图里的大矩阵也算；2×2/3×3 的因子对照表
  （如 q4_factor）按“表”处理，不占这个名额。第二张优先改成点图/柱/折线，或与同族面板
  合并；确无独立信息才按 absorbed 处理，不要只因为想压图量删图。
- **图内语言 = `reports/FIGURE_CONTEXT.json`**：所有主图/支撑图/流程图/SCI 模板拼图，
  解释性文字必须是模板语言；方法名/单位符号可保留拉丁写法，数据名/化学名/风格名/模块名
  按 `reports/FIGURE_LABELS.json` 翻译（`ctx.data_label` / `P.data_label`，见 ⑧ 的语言判据）。
  英文模板的数据显示名用 `FIGURE_LABELS.json:labels_en` / `labels.en.json`，不在图脚本里
  临时翻译中文句子。主 agent 汇总后跑 `audit_studio.py` / `check_roadmap_design.py`，
  英文说明句会被打回。
- **混排按 claim 选型，不设固定张数**：按候选池的 `when/avoid` 和
  `director/check_visual_repetition.py` 的 `family_panels`/`field_figures` 判断。
  连续轨迹/相轨迹/需要读斜率或交点的历史序列保留折线；分布怎么移动/变窄用
  `field_raincloud`/`raincloud`；只在少数检查点比较时用 `sampled_bars`/
  `grouped_bars`/`dot_interval`。敏感性优先并入承载它的主图，不按指标拆成多张。
  不要把所有图压成热力图或雨云，也不要全删折线。检查：
  `python skills/research-figures/data-figures/scripts/check_figure_mix.py --root .`
  （atlas 家族计数）与 `python skills/research-figures/director/check_visual_repetition.py`。
- **图计划落盘 `reports/FIGURE_PLAN.md`（本阶段必写）**：所有主图 / 支撑图 / 路线图
  都渲染、登记、复核完之后，先跑
  `python skills/7Route-diagram/scripts/build_figure_plan.py --root . --write`
  生成初稿；若盘上已有上一版 `FIGURE_PLAN.md`，用 `--write --force` 重建（旧 plan
  的 `absorbed_by` 会过期，不能直接沿用），再按实际复核结果修 `章节` / `放置` / `备注`。表头固定：
  `| id | 类型 | claim | 放置 | 章节 | 尺寸 | body_must | absorbed_by | 备注 |`。
  `类型` 取 `main`（figure_map 的 main 图）/`support`/`roadmap`/`schematic`/`data`；`plate` 只保留旧工作区兼容。
  - `放置`：`body` / `appendix`，是**推荐位置**，不是硬约束；`body_must`：`true` / `false`。
  - `body_must=true`：路线图、每一问的主图、题意/几何/求解流程示意图。它们**必须出现在
    正文、永远不能迁进附录**；⑭ 只有这一条是硬闸。
  - `body_must=false` 的附加图：**正文和附录都可以**，由 ⑨/⑭ 按版面决定；但同一张图
    不能同时出现在两个 PDF 里。`放置` 只是默认建议（`appendix` 表示优先附录），不是限制。
  - `absorbed_by`：该 spec 的**全部** panel 都没有单独出图、claim 由哪张主图或合成图
    承载（写承载它的 figure_map 的 main 图 id 或合成图 id；不要拿部分重复、仍单独渲染的图当例子）。
    被吸收的 spec 也要占一行，`body_must=false`、`尺寸=—`；**不要把它的 PDF 再插进论文**。
  - **部分 panel 重复**的 spec 不算吸收：`build_figure_plan.py` 会写 `absorbed_by=—` 并警告
    “有 panel 未被主图覆盖”。⑦ 必须渲染保留的 panel（或交 ⑤/④ 拆分 manifest 条目），
    不能整张跳过；
    渲染后 manifest 有它，计划下一版才会变成独立行。
  - `章节` 写预计插入的论文节（如「问题二结果」）；`备注` 写为什么在正文/附录/被吸收。
  - 图面预算：正文图按 `Σ(W×H)` 计，版心按 163.2×259.3 mm 折算；图注、上下留白另计。
    这张表是 ⑨ 留图面、⑭ 判「能不能迁」的唯一依据，不能只写在 `DRAWIO_REPORT.md` 里。
    若你改了 `放置`，顶部「成品图/正文图面」两行汇总也要同步改；检查器以表为准。
  - 写完必须跑
    `python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage drawio`，
    直到 PASS；⑧ 的机械地板也会跑它。缺 `FIGURE_PLAN.md`、漏登记 manifest 图/ spec、
    `body_must` 图没进正文/进了附录、同一张图正文和附录各出现一次、
    `absorbed_by` 指向不存在的图，都会被打回；`placement=appendix` 的附加图出现在正文**不判错**。
  - 图语义也要跑 `python -m lib.problem_contract --root . --stage drawio`：
    `PROBLEM_CONTRACT.json` 的 `figures` 会核对面板字段绑定、轴标题/色标、
    空间剖面横轴是否为空间坐标、可加量是否被画成百分比。`drawio` 目标的问题回本阶段；
    轴标题、`figures/spec`/manifest 的 caption 或图内文字问题回本阶段改；论文
    `\paperfigure` 的 caption 或正文措辞问题标 `write`，留给 ⑨。
- **`reports/FIGURE_TASKS.md` 是 ④ 的输入清单，不是本阶段的产物**：读它拿 claim/候选/
  非数据图改动项；不要覆盖它。最终计划写 `reports/FIGURE_PLAN.md`。
- 参考图都已在项目内：面板配色预览看
  `skills/research-figures/atlas/assets/color_previews/<Dxx>/*.png`；路线图模板看
  `skills/7Route-diagram/assets/roadmap_templates/flow1.png` / `flow2.png`。
  只看 hero 面积、面板短描述、语义色、间距和 KPI 条（图内标题归 ⑨），不抄内容/数值；不要依赖
  项目外路径（用户后续会删掉项目外的参考图）。
