# 图面目检标准（机器看不见的那一半）

### 二、机器看不见的那一半（这才是本阶段存在的理由）

有 `explanation` 的关键机理图，先对照模型锚点读 `goal`，再从实图核对每项计算关系。在成图上指出相应的面、节点、边界或跨视图对应。meta v2 核对图元存在及裁切，计算含义由本阶段对照模型判定。复核按 `../7Route-diagram/references/explanation.md`。

逐张打开图，按 `config/visualization.json` 的 `chart_mix` 与
`../4Coding-and-computation/SKILL.md` 的选型表核对：

| 查什么 | 判据 | 反例 |
|---|---|---|
| 选型 | 面板的 atlas 必须在 `reports/panel_candidates.json` 的候选池里（池外写 `off_pool_reason`）；主图 hero 家族匹配 `primary_claim.claim_type × evidence_shape`（否则 `hero_exception`）；主图 `alternatives` ≥2 个不同家族 | hero 池外扩且无理由；hero 家族不匹配且无 hero_exception；alternatives 缺失或同家族；只用一种家族且无 why_dominant |
| figure_map / 面板 | 每张 `figure_level=main` 的图恰好一个 `role=hero` 面板，hero 承担该图 `primary_claim`；每个面板恰有一个 `role`、一个存在的 `claim_id`、一个 atlas 编号（见 `skills/research-figures/atlas/INDEX.md`）、一组 `fields` 和一句 `why`；每条 claim 要么是某图的 `primary_claim`、要么进入某图的 `supporting_claim_ids`；`figures/spec/*.json` 必须能按 `figure_id` 在 figure_map 找到归属；`reports/panel_plan.json` 的每面板 rect_mm 在画布内，采用 `single` / `side_by_side` / `stack` 的 main 图免除跨图同构检查，其余多面板 `grid`/`mosaic` main 图若 axes_mm 签名完全相同需写 `layout_exception`；优先高信息密度单图与 1×2 并排对比，2×2 仅限同质 Small Multiples，禁止异质 4 合 1 仪表盘与默认底部 KPI 卡片条；`reports/VISUAL_REVIEW.md` 每图有具体理由、无 `_待填_`；默认画布 160×100 mm、最高 120 mm，数据/主图保存前 `director/page.py::assert_fit(width,height)`（A4 210×297 mm、正文实测 163.2×259.3 mm）；物理立体图按 180 mm 设计画布另走 `save_fixed`，正文按 163.2 mm 置入，不对 180 mm 资产调用 `assert_fit`；图内只写面板短描述；3 个及以上且 claim/字段不同的多面板图按顺序用大写 A/B/C… 角标，2 个并排对比或同 claim 同字段的面板不加字母；整图标题和小写 a/b/c 面板字母由 `figure_text_guard` 拦截（标题交 ⑨）；问数取题目实际问数（不固定四张）；主图由 `figures/make_figures.py` 调 `director/render_panels.py::render_bound`（spec 带 `bundle` + `field_map`）按 plan 渲染，不另写一套主图脚本 | 主图没有 hero 或有两个；面板缺 role/claim_id/atlas/fields/why；claim 无人承载；spec 没有 figure_map 归属；异质 3–4 面板硬塞 2×2 仪表盘或带默认 KPI 条；数据/主图宽超 163.2 mm 或高超 120 mm（物理立体图按 180 mm 设计画布例外）；图内出现整图标题或小写 a/b/c 字母；非同质多面板图同一骨架换数据 |
| 3D/合成图 | 3D 曲面必须与二维投影/等高线同源；红/蓝/绿语义固定；删失下界只能是箭头/标注 | 3D 只作装饰；删失点画成实测点 |
| 该用三维却压成了二维 | 物理/数学相关且第三维真有变量含义的（空间结构、响应面、三维轨迹、多变量关系）—— 硬压成折线或二维剖切会把"两个参数怎么共同影响结果"这层信息丢掉。可以且应当用三维，但必须配齐：视角可读、遮挡交代、投影有歧义时配一张二维投影/切片 | 圆柱三点位的空间结构只用一张径向剖切表达，方位与端面看不出来 |
| 3D 图重复/该合并 | 只差时间窗/参数/输出、几何同构的两个问应合并成一张（同相机、同比例双面板或共用模型 + 参数标注）；每个问各画一张同构 3D 图，版面翻倍且读者看不出差别 | Q1/Q2 同一圆柱模型各画一张；控制体在每个问里重复画 |
| 3D 标签/剖面/遮挡 | 标签不压实体、不穿几何、不互相压；剖面有填充/剖面线，不是空壳；内部线不穿出实体；投影与遮挡在 caption 交代；字体字号与其他图一致 | 标签白底框切断圆柱；剖面空白像空壳；`max_r C` 公式被曲线穿过 |
| 读得清 | 图例不压曲线、线不穿字、数据图字号 ≥ `style.tokens.json` 的 `typography.<lang>[_half].min_pt`（中 7.5/7，英 6）；主图面板字号按 atlas `studio.context` 的 `min_pt`（中 7.5、英 6），图内补充说明 6–7 pt；灰度打印下仍能区分 | `q1_profiles` 图例没底色、曲线从标签上穿过 |
| 场图别是一片死色 | 低值区占一大片、线性色标把它压成一个颜色时，先加 `gamma`（PowerNorm）把低端拉开；拉开还平就改成剖面/折线 —— 别靠「再画一条判据线」绕过去 | `q2_surface3d` 右栏 t≳22 h 占栏高 43.6% 死色；`q1_field` 水分栏 76% 同色 |
| 不超载 | 单图序列 ≤ 8（超了颜色回绕、两条线同色）；非数据图节点 ≤ 8；`fig_roadmap` 按 `references/route-diagram.md` §5 的 20–35 框 / ≤ 4 层（不是 ≤ 12） | 数值解/级数解 8 条线挤一张，图例糊成一行；roadmap 被压到 12 框丢掉真实分支 |
| 图级判重 | 同一 bundle + 同一视觉编码只出现一次；主图 hero 的 3D 曲面、矩阵热力图、网络图、观测-预测平面对照（scatter/hexbin）不再出同源支撑图；折线/柱/点区间/分布/雷达也按同 bundle + 字段重叠 + 同编码家族判重；**按 panel 判，不按整张 spec**：`director/gate.py` 的 `check_evidence_registry` 查 `(claim_id, atlas, fields)` 全篇唯一，`check_visual_repetition.py` 的家族统计辅助核对；多 agent 的图全部回来后主 agent 跑两者；遇到重复按「新 claim → 换编码 → 全量覆盖才写 `absorbed_bundles`」处理，不许因为一个 panel 删整张 spec/主图，也不许硬编码 skip 名单 | 一个 panel 重复就把整张多面板 spec 删掉；某张支撑图与对应主图各画一张同字段 3D 曲面/矩阵热力图/网络图；某张支撑图与主图 hero 同画 observed–predicted 或 λ 曲线 |
| 图计划 | `reports/FIGURE_PLAN.md` 覆盖 manifest 的每张成品图与每个 spec；`body_must=true` 只给路线图/每问主图（数据图或可选综合图）/示意图且必须进正文、不能放附录；`body_must=false` 的可选图正文/附录都可以（`placement` 只是推荐，不能两边各放一次）；被吸收的 spec 一行一个、`absorbed_by` 指向真实承载图且该 spec 的全部 panel 都被覆盖；尺寸与 meta 一致；`check_figure_plan.py --stage drawio` PASS | 只写部分成品、漏掉被吸收 spec 或被排除的主图；把主图标成 body_must=false 或放进附录；`body_must` 图进了附录；同一张图正文/附录各一次；`absorbed_by` 指向不存在的图；部分重复的 spec 被整张 absorbed；计划尺寸与 meta 不一致 |
| 方法/机理决策 | 有 `reports/METHODS.json`、`METHOD_INVENTORY.json` 或 `MECHANISM_DECISIONS.json` 时，⑦ 的 `MECHANISM_DECISIONS.json` 必须逐方法覆盖：`draw` 进 FIGURE_PLAN/manifest 且在 DRAWIO_REPORT 有记录、`integrate` 目标有 mechanism 面板、`merge` 目标在正文、`skip` 写清代价；`necessity=low` 不出图；同一问题只画一次；`check_mechanism_decisions.py --stage drawio` PASS | ②/④ 在事实清单里写 draw/skip；⑦ 只写 inventory 没写 decisions；draw 的图不在计划；integrate 只写 JSON 没真并进图；为凑数把 low 必要性画成图 |
| sci-box 拼接 | 只取适配的面板（05 拆半小提琴、08 半小提琴、10 云雨+箱线、07 3D）与本题场/线拼；不适用部件不画 | 整张放弃；或为用模板硬造相关矩阵/ROC/配对 |
| 混排 | 按候选池的 `when/avoid` 和 `check_visual_repetition.py` 的 `family_panels`/`field_figures` 判断，不设固定张数；同类子型尽量均分，数据不支持就不硬换；连续轨迹/相轨迹保留折线，只在少数检查点比较时用 `sampled_bars`/柱/点，场分布才用雨云；敏感性优先并入主图 | 一整批全是折线；或反过来全删折线、全压成热力图/雨云；敏感性按指标拆成多张 |
| 场图堆 | 论文主图不能所有面板都是 `field_contour`/`field_heatmap`/`field_moving`；至少一个分布/比较面板 | 两张等高线并排，前沿推进仍要读者自己找 |
| 流程图连通 | 每个支链有入口箭头；每个真菱形两个出口都有「是/否」标签；无悬空端点 | Q3 支链只有「是·复用解」标签、没有箭头 |
| 说到做到 | 图里画的与 `claim`、正文那句一致；数值与 `results/` 对得上 | —— |
| 一张大图 | 图 1（分析流程图）是唯一的整栏大图；其余非数据图半栏以内（**例外：第五类物理立体图 `fig_geometry_<part>` 按物理立体图口径每张 180 mm 设计画布、多视角，正文按 163.2 mm 置入并确认字号仍可读，不算“第二张展台”**），**配色沿用 `roadmap_style` 的同一套语义色**（低饱和、灰度可读）；同类同色、同语义同色；**有文字的节点不能是中性灰**（灰只给虚线容器/箭头），`check_roadmap_design.py` 会打回 | 大图缩到 0.7 栏、节点字糊掉；小图用高饱和装饰色抢图 1 的注意力；检验带整排灰框 |
| 语言 | **所有图种**（主图/支撑图/流程图/SCI 模板拼图）图内解释性文字与模板一致（以 `reports/FIGURE_CONTEXT.json` 的 `language` 为准：中文模板中文、英文模板英文）；**风格名/化合物列名/感官维度/模块名也要用 `reports/FIGURE_LABELS.json` 翻译**（`ctx.data_label`/`P.data_label`），不能拿“数据标签可保留原文”当豁免；方法名/单位符号可保留拉丁写法；普通数据标签和 roadmap 顶点不写等号描述；几何/机理对象的必要短数学标注按 `language.md` §9 绑定用途和来源；渲染后由 `language_check` 抓英文说明句、未映射数据标签和等号 | 中文论文里全英文标题/图例/说明；`Tripel`、`isopentyl_acetate`、`alcohol` 直接上图；`迁移后 = 源值`、`J = 0.5`、`n=12,500` |
| 画风 | 数据图的配色/字体/字号/面板短描述走 `skills/research-figures/data-figures/assets/style.tokens.json`；主图按 atlas 共享样式（`atlas_runtime/studio.py` 的 `studio.context`）取语义色与字号，配色分配走 `director/color.py`；≥5 序列同时用线型/标记 | 每张图一套 rcParams；红蓝只靠色相区分；图内出现 a/b/c 字母或整图标题（`figure_text_guard` 应已拦截） |
| 来源数据 | 每个面板有 `figures/source_data/<id>__<panel>.csv`；meta 有 counts/intervals/exclusions；source_data 表头与 spec 的 xlabel/unit 一致（不一致按 `diagram` 交 ⑦）；`[lock:data]` 冻结输入异常由驱动挂起等人工确认；`[lock:contract]` 回 ⑦ 把 spec 改回 manifest 的值/编码集合 | 只有 PNG，数值无法追溯；source_data 表头还是旧词；bundle/spec 被改过 |

完整的选型/语言/统计/来源数据清单见 `../research-figures/data-figures/references/qa.md`；本阶段按它逐张核，
但**仍然只判不改**。

多面板数据图再按 `../7Route-diagram/references/paper-figure-checklist.md` 与 `../7Route-diagram/references/figure-paradigms.md` 核：3+ 个异质面板加大写 A/B/C… 角标、
结论式面板短标题、同图同实体同色、跨图重复实体同色、图例在对应面板上方、PDF 矢量 + 300 DPI。
缺面板角标/结论标题或颜色语义冲突判 `issues(category=diagram)` 回 ⑦；仅留白/字号可优化写 polish queue。

不达标就填 `issues`（`category: "diagram"`，硬伤），别写进 `advisories` ——
`diagram` 那一路本来就是给"图本身的产出缺陷"准备的，路由回 ⑦。
