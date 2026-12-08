---
name: 15Verification
description: "数学建模竞赛最终验收（终件确认）：确认最终 PDF/提交包与 14 改前基线一致，复核编译、页数、模板、版式、逐页视觉与提交清单完整性。内容审查（文本质量/结构/数值/引用/数学论证）已在 ③/⑤/⑥/⑧/⑨/⑩/⑪ 收口，本阶段不重做。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent
---

# 验收（终件确认）

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）、六·6.1（先落骨架再深挖）、六·6.2（裁决侧车自检）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

本 skill 是**终件确认门禁**。其后只有一段：`16Web-demo`（交互式 Demo，整链最后一阶段）。
它不重新建模、不生成新结果、不代替写作阶段重写论文；也不重做 ⑧/⑨/⑩/⑪ 已收口的内容审查。
它只确认：最终 PDF/提交包是不是**被认证过的那一版**，以及编译、版式、逐页视觉、交付清单是否完整。

**内容判据已经前移**：文本质量、章节结构、图表引用、数值一致、参考文献真实性、数学论证措辞
分别在 `8Figure-gate`、`10Math-proof-gate`、`11Cross-question-check` 与
`9Paper-writing` 的收尾自检收口。本阶段不再全量重扫这些面。
若终件上仍发现内容/图缺陷，按「前序门禁漏检」记录：写明应由哪一关抓、缺了哪条判据；
处理方式是补那一关的检查清单，**不是**把 ⑮ 变成内容返修调度器。

## 阶段边界

- 本阶段负责：终件一致性（最终源/PDF == ⑭ 改前基线；13 的返修算合法）、编译、页数/模板/版式、PDF 逐页视觉、
  提交清单与提交包完整性、最终 PASS/FAIL。
- 本阶段不负责：文本质量、章节结构、图表内容、数值重算、数学论证、参考文献真实性、
  创新台账的**人工内容审查**（均已在 ③/⑤/⑥/⑧/⑨/⑩/⑪ 收口）。
  驱动的机械地板只保留 ⑭ 能修的终件项（版式/图表登记/图件副本/附录 PDF）；
  骨架/台账/清单内容组由 ⑨ 的收尾自检与 ③/⑤ 的机械地板负责。
- 发现硬错误时，在 `reports/VERIFY_REPORT.md` 指明修复位置与前序阶段；
  检查（发现问题只记录；仅「收尾自修」白名单内的文字/格式项可直接改）。
  除「收尾自修」白名单外，本阶段不改稿。

## 输入

以当前工作区实际布局为准，常见输入：

1. `paper/main.tex` + `paper/paper-structure.tex` + `paper/sections/` + `paper/blocks/`；
2. `paper/main.pdf`、`paper_appendix/main.pdf`（若启用独立附录）；
3. `reports/VERIFY_REPORT.md` 上一轮（复评轮用）；
4. `reports/` 下 ⑧/⑩/⑪/⑫ 的最终报告与 `.verdict.json`（用于确认终件对应的是哪一版）；
5. `reports/SUBMISSION_MANIFEST.json`、正文末页清单表；
6. `figures/manifest.json`、`figures/*.lock.json`、`reports/VISUAL_REVIEW.md`；
7. `reports/IMPLEMENTATION_AUDIT.json`、`reports/PROBLEM_CONTRACT.json`（只读参考；判据已在 ⑤/⑪/⑨ 收口）。

不要假设论文目录一定叫 `paper/`；按实际结构传参并在 `reports/VERIFY_REPORT.md` 中说明。

## 执行方式（终件维度拆开，别堆在一个上下文里）

开工第一步：先落骨架（§六·6.1）——写 `reports/VERIFY_REPORT.md` 与 `reports/VERIFY_REPORT.verdict.json`
（`status=UNVERIFIED`、`issues: []`），**不要等查完再写**。本阶段虽是终件确认，但逐页视觉与
提交包对账仍可能吃光整段时间；产物留到最后写，一旦跑到没气现场就是一片空白 ——
驱动只报「阶段未成功完成：failed」，读不出任何结论。骨架是占位不是结论，每查完一个 Step 必须回填。

**仅首轮**用 Agent 工具按终件维度 spawn 独立子 agent，各写各的结论，本会话只做汇总与写报告。
复评轮（第 2+ 轮，驱动注入 `fix_required` / 上一版判词摘要；`_REVISION_DIFF.md` 若存在）
**不要重开这四个** `verify-*` 子 agent：只逐条复核上一轮清单 + diff 涉及页；未变页沿用上一轮
已签结论，在报告里写明哪些页/哪些检查项是复用的。仍必须重编译、核页数与只对改动页重做视觉。

复评轮的新发现按 `../_references/stage_discipline.md` 十一处置：清单外新 soft/claim 只进
`advisories`，不拦链；只有上一轮未关闭项和本轮 diff 直接引入的 hard 才进 `issues`。
同一问题沿用原 ID；首轮漏扫的面不补扫，记 `advisories` 交下一轮。

| 子 agent | 只负责 |
|---|---|
| `verify-drift` | Step 1 终件一致性：最终源/PDF 与 ⑭ 改前基线的差异；⑭ 是否越界改内容 |
| `verify-build` | Step 3 页数/模板/版式、Step 7 编译 |
| `verify-figures` | Step 4 图表登记、资产锁、终件嵌入尺寸与图号（只判资产完整性，不重判画法） |
| `verify-package` | Step 2 图件副本/附录 PDF 的终件组；清单内容组只读确认，不一致记前序漏检 |

Step 5/6 的数值与问题契约只由主 agent 做**只读抽查**，不单独开子 agent；发现不一致只记
「前序门禁漏检」，不改稿、不回退。

按 `../_references/stage_discipline.md` 八建 `.fma_panel_lock`；每个子 agent 只输出它那一维的
`PASS/FAIL + 证据（文件:行）+ 修法`，**禁止越界评其它维度**；收齐后删锁再写最终报告。
汇总时任一维 FAIL 即整题 FAIL —— 但要写清是哪一维、卡在哪一条硬错误。

**视觉检查（Step 8）不要分包**：逐页看图必须由有视觉能力的那一个上下文亲自看完，
转述会丢掉「看起来不对」的那类信息 —— 而那恰恰是纯文本扫描唯一抓不到的东西。

**不要自己造重算脚本去验证子 agent 的结论**——那是子 agent 的活，而且它会串行烧掉你在
关键路径上的时间（门禁里只有报告不可替代，你的复算有替代品）。抽查只验子 agent 给出的
具体数字，用几分钟内跑得完的短脚本。


## 参考索引（按需阅读）

| 主题 | 参考文档 |
|---|---|
| 工作流程 Step 1–Step 8（终件一致性、清单、版式、图资产、抽查、编译与视觉检查） | [references/verification-steps.md](references/verification-steps.md) |
| Step 9 验收报告模板、Web 裁决侧车、Z5 域边界与硬错误/警告标准 | [references/report-and-verdict.md](references/report-and-verdict.md) |
| 收尾自修（仅限文字/格式白名单）与 FINAL_POLISH.json 规范 | [references/final-polish-whitelist.md](references/final-polish-whitelist.md) |


## 收尾闸（终件一次跑完）

`python -m lib.gate run --step verify --include-mutating` 一次跑完本阶段登记的五条判据（正文骨架 /
结构化结果 / 版式 / 提交件 / PDF 字体），并给出一句结论。`--include-mutating` 是必需的：
`lib.result_contract validate` 会写 `results/validation.json` 回执。**逐条照抄，不许改判**：`unavailable` 是
「补环境后重跑」、不是通过；`skipped` 必须带原因（`not-applicable` / `needs-input`）。
口径见 `../_references/gate_reporting.md`，契约与实测样本见 `docs/CHECKER_CONTRACT.md`。

## 动态交回规则

本阶段**机械地板唯一的回退目标**是 `14Layout-and-format`：编译、模板、版式、超页、PDF 视觉、
图件副本/附录 PDF 的终件问题都归它。
内容类问题（文本质量/结构/数值/引用/数学论证/清单内容组）应已由 ⑧/⑨/⑩/⑪ 拦截；
终件上再出现，记「前序门禁漏检」写进报告，由人工在黄灯里决定是否回退；
**不作为 ⑮ 的常规返修路径**，也不写 HANDBACK 绕开 ⑭。

**协议失败例外**：没写出报告、裁决侧车格式错、报告与侧车冲突（`no_report` /
`verdict_malformed` / `verdict_conflict`）时，驱动会**自动重跑 ⑮ 自己**（最多
`PROTOCOL_AUTO_RETRY_MAX` 次），不需要人点「再试一次」；拿到有效裁决就继续，到上限才转黄灯。
**第一次是全量检查；协议重跑只补报告/侧车，不重新全量扫描、不新增检查面、不报上一轮
没报过的新问题** —— 否则每轮都会多一条首轮漏扫的既有项，永远收敛不了。
不要把它当成版式问题回 ⑭，也不要手补一份报告冒充裁决。

若发现论文数值与 `code/outputs/*.json` 或结果记录不符，只记「前序门禁漏检（⑨/⑩）」，
不改稿、不写 HANDBACK；由人工在黄灯里决定是否回退。版式/引用/编译/超页/终件副本才走 ⑭。

> 机制事实：驱动对**每一个阶段**都调 `check_handback()`，并为「阶段写了 HANDBACK」专门开了
> 非失败通道 —— 所以交回不等于本阶段失败，不会污染回执。本阶段不使用这条通道；
> 用它的 5 个阶段是 4Coding-and-computation / 6Robustness / 14Layout-and-format /
> 9Paper-writing / 11Cross-question-check。

## 国赛提交规范

国赛电子版：不要目录、摘要首张连续编号、附录为支撑材料清单（**源码不排进论文**；代码以散装 `.py`
提交并在清单表逐项登记）、论文与支撑包分别限 20MB、身份匿名化。其他赛事依据明确规则另设口径。

## 数学建模规范参考

如需领域判断，读取 `../_references/math_modeling_norms.md` 中的"论文验收与一致性"小节。
该文件只是规范知识库，不是固定执行流程；具体目录、入口文件、结果文件和图表目录由当前项目结构决定。
