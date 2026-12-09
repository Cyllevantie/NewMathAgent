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


## 参考索引（按需阅读）

| 主题 | 参考文档 |
|---|---|
| 机械地板检查命令与 figure_lock / audit_studio 判据 | [references/mechanical-floor.md](references/mechanical-floor.md) |
| 人工目检维度与图面硬/软判据 | [references/visual-review-rubric.md](references/visual-review-rubric.md) |
| 报告模板、Web 裁决侧车与 FIGURE_POLISH_QUEUE.json 规范 | [references/report-and-polish-queue.md](references/report-and-polish-queue.md) |


## 后台任务

⑧ 默认单 agent，不得开 Workflow/Agent 面板（`stage_discipline.md` 十）。若上游遗留下后台任务，交卷前确认它已结束；等不及就显式 `TaskStop`，不要把"剩下的复核"留给下一轮。

对 `VISUAL_REVIEW.md`「重点图精修」中点名的图，打开同宽小样与成品。沿记录的读者问题复述主结论或计算关系，并核对首选是否解决记录中的遮挡、比较口径或主次问题。编译前按预计置入宽度检查图面。影响结论或达到现有硬判据的问题按原 issues 处理，其余美观建议进现有 polish queue；缺少可比较小样作为复核说明。


## 收尾闸（图件的机械判据）

- 图的登记与目检：`python -m lib.visualization audit`。零图零清单时它自述 PASS —— 那是
  「没有可查对象」，按 `NA` 记，**不要**写成「图没问题」。
- 整步汇总：`python -m lib.gate run --step figreview`。NA/pass 口径见
  `../_references/gate_reporting.md`，契约见 `docs/CHECKER_CONTRACT.md`。
  （字体嵌入不在本步：`pdf_fonts` 只查 paper/、paper_appendix/、产物/，本阶段还没有成稿 PDF。）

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
