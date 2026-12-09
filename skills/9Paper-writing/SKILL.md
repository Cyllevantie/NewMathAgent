---
name: 9Paper-writing
description: "论文撰写阶段（LaTeX/xelatex）：根据 ANALYSIS_MODELING_REPORT.md、RESULTS_REPORT.md 与 figures/*.pdf 选择模板、组织章节并插入图表；收尾产出提交清单、末页支撑材料清单表、运行说明.md、AI工具使用详情.pdf。14Layout-and-format 负责对账与版式修补。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 竞赛论文撰写（LaTeX）

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

本 skill 承接 `4Coding-and-computation` 和 `7Route-diagram`。前序阶段只提供真实数据、图表 PDF 和记录文件；本阶段负责选择比赛模板、组织论文结构，并决定每张图表放入哪个章节。

论文一律用 LaTeX（xelatex）排版，语法与排版要点参考本文件末尾的「LaTeX 写作要点」小节。

> **示例边界**：本 SKILL 里的具体题号、图 id、数值与物理量都是示例，规则以「抽象要求」为准；换题时按本题重写，**不要照抄上一份论文的题号、图 id、数值或物理量**。标了「示例（2026A，仅示意）」的段落只作示意，不作通用要求。

## 速查：环节 / 输入 / 产物 / 检查命令 / 失败归属

| 环节 | 核心输入 | 本阶段产物 | 必跑检查命令 | 失败归属 |
|---|---|---|---|---|
| 1. 模板与结构装配 | `reports/INTAKE.json`、`ANALYSIS_MODELING_REPORT.md`、`TASK_CONTRACT.json` | `paper/paper-structure.tex`、`paper/structure.json`、`paper/code-listings.tex`（APMCM） | `python -m lib.paper_structure assemble/check` | 结构或 `problem_count` 错由 **⑨ 修输入重装配**；不手改生成物 |
| 2. 英文计划与术语 | `CLAIMS.json`、`DATA_MANIFEST.json`、`PAPER_TERMS.json` | `reports/PAPER_CONTENT_PLAN.json`、`reports/PAPER_TERMS.json` | `python -m lib.paper_content scaffold/terms/check --root . --stage write` | 未解析术语或计划未 `final` 由 **⑨ 补齐** |
| 3. 写作与图表/骨架 | `RESULTS_REPORT.md`、`FIGURE_PLAN.md`、`FIGURE_STORYBOARD.md`（若存在）、`IMPLEMENTATION_AUDIT.json`、`INNOVATION_*.json` | `reports/WRITING_PLAN.md`、`paper/sections/*.tex`、`paper/blocks/*.tex`、`reports/INNOVATION_PAPER.json` | `check_skeleton.py --stage write`、`check_figure_plan.py --stage write`、`check_innovation.py --stage write`、`lib.result_contract audit --rendered`、`lib.problem_contract --stage write` | 骨架/用词/图计划/台账漏记由 **⑨ 就地修**；上游数值错写 `HANDBACK` |
| 4. 摘要与写后审稿 | 正文全稿、`results/registry.json`、`config/publication.json` | `paper/blocks/abstract.tex` 或 `summary.tex`、`reports/PAPER_QA_REVIEW.md`、`reports/CITATION_CHECK.md` | `python -m lib.publication map`、`python -m lib.publication report` | 摘要填充率 `< hard` 由 **⑨ 补实质内容** |
| 5. 交付层收尾 | 全部提交文件、`reports/AI_TOOL_USAGE.json` | `reports/SUBMISSION_MANIFEST.json`、`paper/sections/A1_materials.tex`、`运行说明.md`、`paper/ai_tools/*.pdf` | `python -m lib.delivery precheck --groups manifest,items,required,checklist` | 清单/末页表不一致由 **⑨ 修**；版式溢出交 **⑭** |

## 渐进式参考手册（按步骤按需加载）

> 主文件只保留速查、数值/契约硬要求、边界与返修入口；写作各阶段按需加载对应手册：

| 触发时机 / 场景 | 必读参考文档 |
|---|---|
| 步骤 0–2：选择语言模板与理解 `templates/` `_base` 共享层 | [references/template-families.md](references/template-families.md) · [references/writing-workflow-setup.md](references/writing-workflow-setup.md) |
| 步骤 2.5–3：生成角色化 `structure.json` 与图表版面预算 | [references/writing-workflow-setup.md](references/writing-workflow-setup.md) |
| 步骤 4–7：撰写各节、参考文献、摘要、写后审稿面板与交付收尾 | [references/writing-workflow-drafting.md](references/writing-workflow-drafting.md) |
| 正文用词红线、关键词加粗、创新台账、提交清单与末页清单表 | [references/editorial-and-delivery.md](references/editorial-and-delivery.md) |
| 交稿前编辑复核、LaTeX 排版细节与可选图风格参考 | [references/latex-and-self-review.md](references/latex-and-self-review.md) |
| 英文论文 / 美赛 / 亚太赛 / 证据表 / QA / AI 工具使用说明 | [references/contest-writing-profiles.md](references/contest-writing-profiles.md) · [references/english-writing.md](references/english-writing.md) · [references/apmcm-format.md](references/apmcm-format.md) · [references/evidence-tables.md](references/evidence-tables.md) · [references/paper-qa.md](references/paper-qa.md) · [references/ai-tools-pdf.md](references/ai-tools-pdf.md) · [references/audience-documents.md](references/audience-documents.md) |

## 结构化数值与独立校验

本阶段：`python -m lib.result_contract export`（引用结构化结果）；只读，不补写被审结果。
导出后跑 `python -m lib.result_contract audit --rendered` 对账 `paper/result-values.*`
与 `results/registry.json`；旧了就重新 export，不要手改数值文件。

## 问题契约的论文侧核对

本阶段：`python -m lib.problem_contract --root . --stage write`。它只核对
`reports/PROBLEM_CONTRACT.json` 里声明的**论文侧**内容：

- 坐标表的表注必须解释列义/换算（如变换坐标、时变边界），尤其是 `header_ambiguous=true` 的表；
- 事件方法段必须写出契约要求的粗步长/细化步长；
- 交付窗口必须写明“表覆盖哪个时间窗 / 全过程对应的子问题”；
- claim 的单位、绝对/相对口径、精度与误差依据（GCI/误差带），以及禁止把“四位小数”写成精度；
- 图注/轴标题与图的字段绑定一致。

`write` 目标的问题在本阶段改；`code` 目标的结果/契约问题回 ④。不要为了通过检查
改契约锚点或删掉真实声明；契约的 `model_anchor` 必须仍指向建模报告。
英文模板的论文侧锚点读 `_en` 字段（`paper_tokens_en` / `paper_required_tokens_en` /
`paper_forbidden_patterns_en` / `paper_caption_contains_en`）；没有 `_en` 时只核对
数字/单位/符号，⑨ 不应为了满足中文 token 往英文稿里写中文。

## 几何表达与篇幅排版

写作前读取项目根目录 `docs/PUBLICATION.md` 和 `paper/structure.json.publication`
指向的 policy，创建 WRITING_PLAN，分配正文预算。编译后登记全部物理页类别，执行
`python -m lib.publication report`；超限按删重复、迁附录、调整布局的顺序返修。应用公式
样式并逐项核对数学语义，EDITORIAL_CHANGES 记录删移依据。

**篇幅目标按当前 policy 的 `target_counted_pages` 写满、宁多不少**（CUMCM 30 个计页 =
摘要 1 + 正文 29；APMCM 正文+References 25；MCM 全包 25）。超了能压，少了是真少 ——
压缩是可逆的，写薄了没法补。低于 policy 的提示线时补的是实质内容：建模过程、求解细节、
结果分析、对照与检验、失败结果与局限。**不许用重复段落、同一张图换角度再放一次、拆句
凑行来凑页数** —— 那是灌水，评审一眼看得出来。反过来，若实在写不满，在 `WRITING_PLAN`
里写明为什么（题面本身简单/数据量小/结论集中），不要靠排版花活填。

**但"写满 policy 的计页额度"是给文字的预算，不是给"文字页数"的预算 —— 先给图留位。** 正文必须有的
图（题意示意图、求解流程图、每问的关键结果图，清单见 `14Layout-and-format` 的分配表）先按
预计占用扣掉，剩下的页数才是文字的额度。连锁反应是：文字把计页额度填满 ⇒
⑭ 超页 ⇒ 机械迁移把示意图赶进附录，
而示意图一旦被赶走，附录就成了它们唯一的去处。留位这一步做在写作阶段，⑭ 才不会只剩
"赶图"这一条歪路。

## 通用绘图协议

读取并执行项目根目录 `docs/VISUALIZATION.md` 的视觉复核与验收步骤：核对正文实际引用与 manifest 的 included 标记，检查每张图在论文中的实际宽度和可读性。过密图拆分或重绘，并重新登记和目检；完成前运行 `python -m lib.visualization audit`。

## 国赛提交规范

国赛电子版：不要目录、摘要首张连续编号、附录为支撑材料清单（源码不排进论文；代码以散装 `.py` 提交并在清单表逐项登记）、论文与支撑包分别限 20MB、身份匿名化。其他赛事依据明确规则另设口径。

## 交稿前的机械自检

- 散文里的裸 LaTeX（缺 `$` 包围）：`python -m lib.gate one md_formula_wrap`。
- 中文正文里的 ASCII 直引号：`python -m lib.gate one cjk_quotes`；要落盘用
  `python -m lib.gate.checks.cjk_quotes --root . --write`（先看清单再写）。
- 骨架/表格/符号/措辞：`python lib/web/check_skeleton.py --stage write`。
- 整步汇总：`python -m lib.gate run --step write`。`skipped` 要带原因，`unavailable` 不许当通过；
  口径见 `../_references/gate_reporting.md`。

## 返修只动清单内（被门禁退回时必读）

按回执返修时，**改动范围必须严格等于回执清单**。四条硬纪律的权威表述见
`../_references/stage_discipline.md` 第五节 —— 此处不复制正文（复制必然漂移：
同一条纪律在不同阶段措辞不同，新加的阶段直接没有）。

论文尤其危险 —— 同一个量在摘要/正文/图注/表/后文引用里反复出现，改一处不改其余就成新硬错误。改完核镜像一致性（斜率/系数/符号/方向/量级同步）。

## 数学建模规范参考

如需领域判断，读取 `../_references/math_modeling_norms.md` 中的“论文写作”“图表与可视化”和“非数据图工具选择”小节。该文件只作为规范知识库，论文结构仍按比赛模板和当前赛题内容决定。
