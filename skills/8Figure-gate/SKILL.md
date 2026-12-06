---
name: 8Figure-gate
description: "绘图门禁（7Route-diagram 之后）：复核全部图的选型、可读性与正文一致性；机械项由驱动跑 visualization audit、figure_lock、director gate、audit_studio 等检查。只判不改：画法/构图 FAIL 回 ⑦；复核发现的数据问题记 KNOWN_DATA_ISSUES，严重时 withheld；冻结输入异常由驱动挂起，保留证据等人工确认。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob
---

# 绘图门禁（⑧）

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、六·6.1（先落骨架再深挖）、六·6.2（裁决侧车自检） —— 先写 `FIGURE_REVIEW_REPORT.md` 与 `.verdict.json`
> 的骨架（`status=UNVERIFIED`、`issues: []`），每查完一项回填一次，别等查完再一起写。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

> **英文模板（APMCM / MCM）**：图宽上限读 `paper/structure.json.figure_width_mm`
> （APMCM 约 140 mm，MCM 约 150 mm），不要套 CUMCM 的 163.2 mm；图内文字必须英文，
> 英文模板出现 CJK 由 `language_check` 判失败。论文里的图注/表题/表单元格英文覆盖
> 由 ⑨ 的 `python -m lib.paper_content check --root .` 判，⑧ 只判渲染图本身。

本阶段是完整工作流的第 8 步，位于技术路线图（7Route-diagram）之后、论文撰写（9Paper-writing）之前。

## 为什么要有这一关

①–⑦ 把图都造出来了；但在写论文之前必须先确认这堆图值得写进论文。三条理由：

1. 时间。图到 ⑮ 验收才被查出来，中间已经白跑了 ⑨ 论文撰写、⑩ 数学论证、⑪ 跨问一致性、⑫ 评分标终审、⑬ 按内容门禁判词返修、⑭ 排版与版式
   六个阶段 —— 而 ⑨ 是小时级的。这一关的全部价值就是把发现提前。
2. 机器看不见一半。`visualization audit` 能查资产过期、登记缺失、目检复核签名、
   位图质量、图例压数据、drawio 版式体检 —— 但它查不出「一整批图里绝大多数是折线、
   二维场一张热力图都没有」这种选型问题：机器全绿、人一眼看出全是折线，是常态。
3. ⑮ 验收只做**终件资产完整性**：成稿之后图有没有被动过（⑭ 排版会重渲染）、登记/资产锁/目检
   是否仍然有效。它**不再重判画法、选型、图内容** —— 那些在本阶段收口；⑮ 若发现图本身画错，
   只记「前序门禁漏检（⑧）」，交 ⑭ 按其返修边界决定是否回 ⑦，不把它变回常规晚场图审。
   **早场的内容判据在本阶段，晚场的完整性判据在 ⑮，两条都在，不要互相替代。**

## 只判不改（硬边界）

**本阶段一个字都不许改图，也不许改论文。** 判 FAIL 默认回 ⑦ —— ⑦ 按自己的交回规则处理：
非数据图它自己重画；数据图的画法与 `figures/spec`/manifest 的图注文字它就地改（授权见
`skills/7Route-diagram/SKILL.md` 的「阶段边界」）；论文 `\paperfigure` 的 caption/正文措辞仍归 ⑨。机械地板报出的 `[lock:data]`
（bundle/source 在锁之后变了）由驱动挂起，保留原始证据等人工确认。复核发现的数据疑点记入
`reports/KNOWN_DATA_ISSUES.json`，影响主结论的图标为 `withheld`。⑤⑥在开画前完成上游验收。

为什么不让本阶段顺手改：改了图就没人再复核它了 —— 审查者与执行者合一，
等于把这一关变成自我认证。这与 `3Modeling-review-gate` 不亲自改模型、`5Result-credibility-audit` 不亲自重算是同一条纪律。

## 输入

1. `figures/manifest.json` —— 逐张图的登记（来源、脚本、claim、caption），图的唯一权威清单。
2. `reports/CLAIMS.json`（④ 产出）+ `reports/figure_map.json`（⑦ 产出）—— 论证台帐与图的唯一路由表：
   每条 claim 的命题/类型/证据/证伪条件，每张图的 level/primary_claim/supporting_claim_ids
   与每个面板的 role/claim_id/atlas/fields/why。两份都没有则按 legacy 工作区跳过 director gate；
   只有一份是硬失败。
3. `reports/panel_plan.json` + `reports/VISUAL_REVIEW.md`（⑦ 产出）—— 每面板的
   role/atlas/fields/rect_mm/布局签名，以及构图/配色/重复理由。图映射存在时缺一即硬失败；
   `VISUAL_REVIEW.md` 不许留 `_待填_`。有 scene 面板时还必须带生成的
   `## 设计检查` 表（渲染前静态审计）：缺行是硬失败，多行按 advisory；hard 设计问题
   已在 `render_panels` 渲染时抛错，soft 只记录、不阻断。`figures/OUTSIDE_WARNINGS.json`
   有记录时还必须带 `## 框外警告` 表（单面板图例越出画布，不阻断但导出会裁）；缺表/缺行
   是硬失败。账本既可写成 `{"warnings":[...]}` 也可写成裸列表，两种都接受。改过 scene
   或重跑过 `make_figures.py` 后应重跑
   `build_visual_review.py --refresh-design`，不要手改这两张表。
4. `figures/*.pdf|png|svg` —— 逐张打开看。
5. `figures/DATA_MANIFEST.json` + `figures/data/*.npz` + `figures/spec/*.json` +
   `figures/*.lock.json` —— 数据层契约：manifest 的 claims/structures/fields.roles/统计口径
   与 ④ 交付的是否一致；spec 的 atlas/field_map 是否在候选池里，claim/statistics 是否照抄
   manifest。
6. `reports/DRAWIO_REPORT.md`（⑦ 产出）与 `reports/RESULTS_REPORT.md`（④ 产出）—— 图想说什么。
7. `config/visualization.json` —— 尺子：非数据图语义色（`palette`/`ink`/`line`/`box`/`grid`/`warn`）、
   `quantity_cmap`（物理量→色阶）、`quality` 阈值、`chart_mix` 选型口径。数据图的分类色/字体/字号/
   面板短描述以 `skills/research-figures/data-figures/assets/style.tokens.json` 为准（中文全宽/半栏 `min_pt` 7.5/7，英文 6）。

## 两道检查

### 一、机械地板（驱动会自己跑，你不必代劳，但要读结果）

```bash
python -m lib.visualization audit     # 必须 PASS
python -m lib.visualization --root . review-packet --out reports/FIGURE_REVIEW_PACKET.json  # 汇总 PDF/SVG 文本、空图体、设计锁、source_data 极值证据包
python skills/research-figures/data-figures/scripts/figure_lock.py verify --root .   # 数据层契约
python skills/research-figures/director/gate.py .   # CLAIMS / figure_map / panel roles / spec ownership + visual_quality + figure_design 一致性
python skills/research-figures/data-figures/scripts/check_figure_mix.py --root .     # atlas 家族计数 + 吸收记录
python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage drawio  # 图计划覆盖/body_must/absorbed_by（可选图放置不判错）
python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage drawio  # ②/④事实→⑦唯一机理决策的覆盖与落地（有 METHODS/INVENTORY 时）
python -m lib.problem_contract --root . --stage figreview  # 图语义：字段绑定/轴标题/空间轴/可加量百分比（契约见 docs/PROBLEM_CONTRACT.md）
python skills/research-figures/diagrams/scripts/check_layout.py figures/fig_roadmap.drawio --flow  # 流程图连通性
python skills/7Route-diagram/scripts/check_renderer.py --root .                       # fig_roadmap 的渲染器留痕
python skills/7Route-diagram/scripts/check_roadmap_design.py --root .  # 是否仍为参考骨架
python skills/research-figures/director/check_visual_repetition.py --map reports/figure_map.json --plan reports/panel_plan.json  # 软统计，不 FAIL
```

`review-packet` 会把每张图导出 `PDF/SVG` 的实际文本、最小字号 `min_pdf_pt`、越界文本 `outside_pdf_labels`、空图体标志 `empty_body`、单图设计锁一致性 `design_stale`、`reports/FIGURE_LAYOUT_<id>.json` 遥测以及 `source_data` 数值极值范围集中打包，供你直接与 `CLAIMS.json` / `RESULTS_REPORT.md` 对账（重点核对空图体、最优符号/正负号相反与坐标轴范围一致性）。

驱动在 `_gate_decision` 里对本阶段直接跑这些检查（含 `director/gate.py` 的
**claim 覆盖/面板 role/重复证据/spec 归属/图例·配色·密度·末行居中**、`check_figure_mix.py`
的**重复图/atlas 家族计数**、`check_figure_plan.py` 的
图计划覆盖/`body_must`/`absorbed_by`、`check_layout.py --flow` 的流程图连通性）：
机械检查报问题即判 FAIL。当前版本的侧车若有上游阻塞项，驱动同时保留两类证据并挂起。`director/gate.py` 对**既无 `CLAIMS.json` 又无
`figure_map.json`** 的工作区按 legacy 跳过；两者缺一即硬失败（半张图映射不许过）。

缺成图时按实际缺失项写裁决，图面目检记为未验证。机械检查读驱动结果，权限失败的命令不反复重试。

**数据契约不是 ⑧ 的判据**：`check_spec_claims`（spec/claim/statistics/unit）与
robustness claim 的同步由 **⑤/⑥** 负责；⑧ 只判图。若你在图面复核时自己发现数据层问题，
不判 FAIL、不回 ⑤/④：记入 `reports/KNOWN_DATA_ISSUES.json`。机械地板报出的
`[lock:data]` 表示冻结后输入异常，驱动会挂起等待人工确认。问题严重到影响主 claim 时，
把该图标为 `withheld`（不进论文）；问题轻微时保留图，由 ⑦ 在图上补 `limitation`。
数据问题不影响图面本身时，图照常判；收尾报告必须列出全部 KNOWN_DATA_ISSUES。
`source_data` 表头/`make_figures.py` 硬编码轴题与 spec 不一致，属于 ⑦ 的图面交付问题，
按 `diagram` 处理。
`figure_lock` 的三类输出要分清：

- `[lock:data]`：bundle/source 在锁之后变了 ⇒ **停止使用该证据，驱动挂起等待人工确认**。
  报告中留下受影响的图和原始报错。
- `[lock:contract]`：spec 的 claim/statistics 与 manifest 不一致 ⇒ **回 ⑦** 改 spec。
  manifest 自身被改是 `[lock:data]`，按冻结后输入异常处理。
- `[lock:advisory]`：旧图迁移提示或 caption 数字提示，不拦链。

再跑统一绘图 skill 的静态检查（语言/来源数据/meta 侧车）：

```bash
python skills/research-figures/data-figures/scripts/audit_studio.py --root .
```

它查 `reports/FIGURE_CONTEXT.json` 的模板语言与每张图 `figures/<id>.meta.json` 是否一致、
每个面板的 `figures/source_data/<id>__<panel>.csv` 是否存在、`claim/caption` 有没有内部文件名、
脚本有没有 `cmap=jet/rainbow` 或绕过 `studio.style`，以及 `figure_lock`；
`audit_studio.py` / `check_roadmap_design.py` 还会读渲染后的 PDF/drawio 文字，按
`skills/research-figures/data-figures/assets/language_rules.json` 抓中文模板里的英文说明句。驱动在本阶段的机械
地板里也会跑同一个脚本；它只查静态项，不替代下面的目检。

### 二、机器看不见的那一半（这才是本阶段存在的理由）

有 `explanation` 的关键机理图，先对照模型锚点读 `goal`，再从实图核对每项计算关系。在成图上指出相应的面、节点、边界或跨视图对应。meta v2 核对图元存在及裁切，计算含义由本阶段对照模型判定。复核按 `../7Route-diagram/references/explanation.md`。

逐张打开图，按 `config/visualization.json` 的 `chart_mix` 与
`../4Coding-and-computation/SKILL.md` 的选型表核对：

| 查什么 | 判据 | 反例 |
|---|---|---|
| 选型 | 面板的 atlas 必须在 `reports/panel_candidates.json` 的候选池里（池外写 `off_pool_reason`）；主图 hero 家族匹配 `primary_claim.claim_type × evidence_shape`（否则 `hero_exception`）；主图 `alternatives` ≥2 个不同家族 | hero 池外扩且无理由；hero 家族不匹配且无 hero_exception；alternatives 缺失或同家族；只用一种家族且无 why_dominant |
| figure_map / 面板 | 每张 `figure_level=main` 的图恰好一个 `role=hero` 面板，hero 承担该图 `primary_claim`；每个面板恰有一个 `role`、一个存在的 `claim_id`、一个 atlas 编号（见 `skills/research-figures/atlas/INDEX.md`）、一组 `fields` 和一句 `why`；每条 claim 要么是某图的 `primary_claim`、要么进入某图的 `supporting_claim_ids`；`figures/spec/*.json` 必须能按 `figure_id` 在 figure_map 找到归属；`reports/panel_plan.json` 的每面板 rect_mm 在画布内，两张 main 图的 axes_mm 签名不能完全相同（除非 `layout_exception`）；`reports/VISUAL_REVIEW.md` 每图有具体理由、无 `_待填_`；默认画布 160×100 mm、最高 120 mm，数据/主图保存前 `director/page.py::assert_fit(width,height)`（A4 210×297 mm、正文实测 163.2×259.3 mm）；物理立体图按 180 mm 设计画布另走 `save_fixed`，正文按 163.2 mm 置入，不对 180 mm 资产调用 `assert_fit`；图内只写面板短描述；3 个及以上且 claim/字段不同的多面板图按顺序用大写 A/B/C… 角标，2 个并排对比或同 claim 同字段的面板不加字母；整图标题和小写 a/b/c 面板字母由 `figure_text_guard` 拦截（标题交 ⑨）；问数取题目实际问数（不固定四张）；主图由 `figures/make_figures.py` 调 `director/render_panels.py::render_bound`（spec 带 `bundle` + `field_map`）按 plan 渲染，不另写一套主图脚本 | 主图没有 hero 或有两个；面板缺 role/claim_id/atlas/fields/why；claim 无人承载；spec 没有 figure_map 归属；数据/主图宽超 163.2 mm 或高超 120 mm（物理立体图按 180 mm 设计画布例外）；图内出现整图标题或小写 a/b/c 字母；多张图同一骨架换数据 |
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

## 后台任务

⑧ 默认单 agent，不得开 Workflow/Agent 面板（`stage_discipline.md` 十）。若上游遗留下后台任务，交卷前确认它已结束；等不及就显式 `TaskStop`，不要把"剩下的复核"留给下一轮。

对 `VISUAL_REVIEW.md`「重点图精修」中点名的图，打开同宽小样与成品。沿记录的读者问题复述主结论或计算关系，并核对首选是否解决记录中的遮挡、比较口径或主次问题。编译前按预计置入宽度检查图面。影响结论或达到现有硬判据的问题按原 issues 处理，其余美观建议进现有 polish queue；缺少可比较小样作为复核说明。

## 必须产出

在当前工作目录的 `reports/` 下创建/更新 `FIGURE_REVIEW_REPORT.md`：

```markdown
# 绘图门禁报告

## 结论
PASS / FAIL（与 .verdict.json 的 status 一致）

## 机械地板
（`python -m lib.visualization audit` 与 `python skills/research-figures/director/gate.py .` 的原样输出或逐条摘录；legacy 工作区注明「无 CLAIMS/figure_map，director gate 跳过」）

## 逐张复核
| 图 | 选型 | 读得清 | 不超载 | 与 claim 一致 | 结论 |
|---|---|---|---|---|---|

## 未解决项
| id | figure_id | 严重度 | category | 证据 | 修法 | 复验 |
|---|---|---|---|---|---|---|

## 未打回但可优化（同步写入 reports/FIGURE_POLISH_QUEUE.json）
| figure_id | 现象 | 修法 | 复验 |
|---|---|---|---|
```

Web 裁决侧车：另写 `reports/FIGURE_REVIEW_REPORT.verdict.json`（v2）。结构与通道纪律
**照 `../3Modeling-review-gate/SKILL.md` 的侧车小节写** —— 那里把「`issues` 拦链、`advisories` 不拦链」
讲得最细，别自己发明格式。要点：

- `status`：`PASS` / `FAIL`；`target`：`"drawio"`。你在复核中发现的 spec/claim/
  statistics/bundle/lock 数据问题**不判 FAIL、不路由**：写
  `reports/KNOWN_DATA_ISSUES.json`，严重时该图 `withheld`。机械地板报出的
  `[lock:data]` 由驱动挂起，不作为⑦的作图返修。
- 每条**图面** issue 必须带 `figure_id`（`figures/manifest.json` 的键）、
  `category: "diagram"`、`severity`、`evidence`（具体到哪张图的哪个位置，例如
  “右侧 55% 空白”“图例压住 3 条曲线”）、`fix`（⑦ 能执行的动作：重画/换图型/改 loc/
  拆面板/裁 xlim）、`recheck`。
  **没有 `figure_id` 的图面 issue 不算可执行回执** —— ⑦ 无法判断该动哪张图，只能全量重渲。
- 报告末尾裁决行与 JSON `status` 必须一致；不一致一律判 `verdict_conflict`、整条不放行。
- 本阶段不在 `content_quality.REQUIRED` 里，所以 `enforce()` 不校验你的裁决结构。自己把住：
  塞进 `issues` 的必须是真能让 ⑦ 动手的东西；数据问题只记 `KNOWN_DATA_ISSUES`，
  别把"我觉得这张图不够好看"写成硬伤。

### 未打回但可优化的项：写 `FIGURE_POLISH_QUEUE.json`

使用局部 schema 1；写后运行 `python -m lib.visualization.polish_queue --root .`，修正本阶段队列的结构或引用问题。校验不触发重跑、不执行修改，也不赋予 `severity=soft` 自动放行效力；G13 保持现行裁决通道。

有些问题不值得为它把整个 ⑦ 打回（比如“右侧留白偏多”“色标少了一档”“图例可以再靠左”），
但 ⑦ 下次跑的时候应该顺手改。把它们写进 `reports/FIGURE_POLISH_QUEUE.json`：

```json
{
  "schema_version": 1,
  "generated_by": "8Figure-gate",
  "figures": {
    "q3_dryfront": [
      {"id": "POLISH-q3_dryfront-1", "severity": "soft", "category": "diagram",
       "evidence": "右侧约 55% 空白，色标只用了 3 档",
       "fix": "改半栏或裁 xlim；按 quantity 取 gamma 拉开低端",
       "recheck": "打开 PNG，确认信息密度和色阶档数"}
    ]
  }
}
```

- 只有**不影响 claim 成立**的版面/可读性问题进这个队列；影响结论的进 `issues` 并判 FAIL。
- ⑦ 每次开工先读它：只改 `figures` 里点名的图，改完在 `reports/DRAWIO_REPORT.md`
  写一行“本轮按 polish queue 改了哪些图”；没点名的图保持逐字节不变。
- 队列不会自己触发 ⑦ 重跑（⑧ PASS 后链继续走 ⑨）；它在 ⑦ 下一次因任何原因运行时生效。

## 交回规则

判 FAIL 时**不要**自己去改图。写完报告与侧车即可 —— 驱动默认按 `FAIL->drawio` 回退到 ⑦，
并把你的 issue 清单作为回执交给它。⑦ 只重渲被 `figure_id` 点名的图；**画法与
`figures/spec`/manifest 的图注文字类它必须就地修完**（见 `docs/KNOWN_GAPS.md` 的 G12）；
论文 `\paperfigure` 的 caption/正文措辞交 ⑨。
**数据契约不归 ⑧**：spec/claim/statistics/unit、bundle/lock、robustness claim 的同步
由 **⑤/⑥** 负责。两类路径要分清：

- **机械地板报的 `[lock:data]`**：标记冻结输入异常，保留问题并等人工确认，暂停托管回退。
  `[lock:contract]` 若只涉及 spec 与 manifest 不一致，回 ⑦ 改 spec。
- **你自己复核发现的数据问题**：记入 `reports/KNOWN_DATA_ISSUES.json`，**不判 FAIL、不路由、
  不回 ⑤/④**；严重到影响主 claim 时该图 `withheld`，不进论文。

图面问题仍在 `issues`、`target: drawio` 交 ⑦。数据层疑点使用上面的记录通道。

**回执里必须把"重渲染"和"重算"分清楚**，这是这一关最贵的一处判断：

| 机械地板报的 | 真因 | 该做的事 |
|---|---|---|
| `数据、脚本、配置或图片已改变，需重新生成和复核` | 多半是改了 `config/visualization.json` 或 `lib/visualization/*.py`（配色/字号/风格库） | **重跑 `figures/make_figures.py` 重渲染 + 重新登记 + 重新目检** —— 图的内容没变，**不要重算数值**。（脚本住在 `figures/`，不在 `code/`，见 `_input_split` 的注释。）也可能是别人在登记路径之外重渲过：`.pdf`/`.svg` 内嵌时间戳，任何重跑都换字节 ⇒ 单看这两种文件变了而 PNG 没变，就是这一类 |
| `[lock:data]` | bundle/source 在锁之后变了（数值/来源被改，或 ④ 改了却忘了重出锁） | 隔离受影响的图和数据，驱动挂起等人工确认 |
| `[lock:contract]` | spec 的 claim/statistics/recipe 超出 manifest | **回 ⑦**：把 spec 改回 manifest 的值/编码集合；manifest 被改属于 `[lock:data]`，按冻结输入异常处理 |
| 位图质量 / 图例压数据 | 那一张图的画法有问题 | 改画图脚本的那一张（只重渲被点名的 `figure_id`） |
| 版式体检不过 | `.drawio` 的形状/位置撞了 | 改 drawio 几何 |

**为什么必须写清**：回执要把"重渲染"和"重算"分清楚 —— 画法/图注由 ⑦ 就地改，
冻结输入异常单独挂起。⑦ 的图面返修使用现有数值。

复查：⑦ 改完回来后，本阶段会重跑一次。只需复核上一轮的未解决项
（增量返修，见 `stage_discipline.md` 一），不要把全部图从头再怀疑一遍。
