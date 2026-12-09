---
name: 0Start-mathmodel
description: "数学建模竞赛工作流入口。用于启动完整建模流程：询问用户偏好，生成 plan.md 和 todo.md，并按阶段调用赛题分析、建模、代码与图表、流程图、论文撰写、验证验收等 skills。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 数学建模工作流

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记）见 `../_references/stage_discipline.md`。
> 本阶段四条均不适用：只询问偏好并生成 plan.md / todo.md，不跑计算、不产数值中间件、也不因上游回退而重跑。

本 skill 是数学建模竞赛项目的总控入口。它不替代后续阶段 skill，而是负责启动流程、询问偏好、记录决策、生成计划，并按顺序调用各阶段 skill。

## 数学建模规范参考

如需领域判断，读取 `../_references/math_modeling_norms.md`。该文件只提供数学建模基本规范和防错知识，不改变本 skill 的阶段顺序和产出约定。

## 必须产出

在当前工作目录中创建或更新以下文件：

- `plan.md`：整体流程方案、建模方向、阶段顺序、预期产物和风险控制。
- `todo.md`：具体待办事项列表，记录每个阶段的任务和状态。

## 工作流

### 1. 询问用户偏好 AskUserQuestions

在规划前，只询问会实质影响流程的问题。问题要少而关键。

优先询问（按重要性排序）：

1. 排版引擎：本项目固定使用 LaTeX — 决定 9Paper-writing 使用的模板与编译命令：`xelatex` 编译（需跑两遍解决交叉引用）。
2. 竞赛类型：国赛/华为杯/华中杯/MCM/...— 决定模板选择，见 9Paper-writing 的模板族清单。
3. 论文语言：中文/英文 — MCM/ICM/COMAP 强制英文，其他默认中文。
4. 子问题数量是否已知：影响章节文件生成数量。若未知，由 2Modeling-design 阶段根据题面确定。

将用户的选择记录到 `plan.md` 的"方案"小节中。


### 2. 制定方案

按以下结构编写 `plan.md`：

```markdown
# 方案

要依次读取并执行这些 `skills/<name>/SKILL.md`，按照里面要求完成任务。

用户偏好：
- 排版引擎：LaTeX
- 竞赛类型：<国赛 / 华为杯 / MCM / ...>
- 论文语言：<中文 / 英文>
- 子问题数量：<已知 N 个 / 待分析确定>

workflow:
   step      skills
⓪ 题目读取（已有确认件可跳过） - `0Intake-readproblem`
1. 文献定向与机理锚定 - `1Literature-orientation`
2. 赛题分析与建模设计 - `2Modeling-design`
3. 建模评审门禁（数学/题意/机理/数据设计/创新） - `3Modeling-review-gate`
4. 编程实现与数据交付 - `4Coding-and-computation`
5. 实现保真 + 数据与结果可信度审计 - `5Result-credibility-audit`  ← 便宜的先跑；先查代码实现是否等于建模公式，再查结果可不可信
6. 稳健性与敏感性分析 - `6Robustness`
7. 数据图渲染与非数据图示 - `7Route-diagram`
8. 绘图门禁（全部图都在盘上后统一复核） - `8Figure-gate`   ← 最早能对图的全集做检查的位置
9. 竞赛论文撰写 - `9Paper-writing`
10. 数学论证门禁 - `10Math-proof-gate`（只审论文公式/措辞/推导；代码实现审计已在第 5 步）
11. 跨子问题一致性审查 - `11Cross-question-check`
12. 成稿风味门禁（只读 ③/⑤/⑥/⑩/⑪；AI 痕迹/论文呈现/合规） - `12Rubric-final`
13. 按内容门禁判词定点返修（论文侧） - `13Repair-by-rubric-verdict`  ← ⑪/⑫/⑮ 的论文侧判词处理后回到交出判词的那一关复评
14. 排版与版式 - `14Layout-and-format`（独占导言区并编译；排在内容判据之后）
15. 验证和验收 - `15Verification`
16. 交互式 Demo（按 16 的判据可跳过） - `16Web-demo`
```

> 本工作流在"分析→代码→绘图→写作→验收"主链上加了专门化门禁——建模评审（进代码前）、可信度审计（出结果后）、绘图门禁（图全在盘上后）、数学论证（成稿后）、跨问一致性、终验、成稿风味门禁，共 7 道门禁。
>
> `11Cross-question-check` / `12Rubric-final` / `15Verification` 的**论文侧判词**都有正向出路：
> 交给紧随其后的 `13Repair-by-rubric-verdict` 就地改写，不回退 `9Paper-writing`（那是小时级）。
> ⑪/⑮ 的模型/数值/实现类判词仍回退生产阶段；⑫ 已收成风味门禁，发现此类问题只记前序漏检并交人，
> 不回退。`13Repair-by-rubric-verdict` 改完会自动回到**交出判词的那一关**复评一次。
> ⑫ 的判词分三层（严重/中等/轻微），只有「严重 + 中等」处理完
> 才算过 —— 轻微项只列成本估计，不必改到满分。
>
> 失败策略：开工注明本次走人工入口还是面板托管。用下方「阶段边界与门禁节奏」处理失败、回退和超时。
> 例外：⑪/⑫/⑮ 的**论文侧判词**按 门禁↔⑬ 环路自动复评（同一批最多 3 轮，到顶转黄灯）——那是门禁的正向出路，不是失败重试。

## 项目目录结构

各阶段按此骨架创建和填充文件：

```text
.
├── plan.md                      # 1: 本文件
├── todo.md                      # 1: 待办事项
├── reports/                     # 各阶段文档报告
│   ├── LITERATURE_DIRECTION.md       # 1: 文献定向与机理锚定（1Literature-orientation）
│   ├── ANALYSIS_MODELING_REPORT.md   # 2: 赛题分析-建模报告（2Modeling-design）
│   ├── MODELING_REVIEW_REPORT.md     # 3: 建模评审门禁报告（3Modeling-review-gate）
│   ├── RESULTS_REPORT.md             # 4: 结果报告（4Coding-and-computation）
│   ├── IMPLEMENTATION_CONTRACT.json  # 4: 中心公式/规则的实现契约
│   ├── IMPLEMENTATION_EVIDENCE.json  # 4: 代码锚点 + 自检探针/实测
│   ├── RESULT_AUDIT_REPORT.md        # 5: 实现保真 + 数据与结果可信度审计（5Result-credibility-audit）
│   ├── IMPLEMENTATION_AUDIT.json     # 5: 每条契约项的独立复核
│   ├── ROBUSTNESS_REPORT.md          # 6: 稳健性与敏感性（6Robustness）
│   ├── DRAWIO_REPORT.md              # 7: 非数据图说明（7Route-diagram）
│   ├── FIGURE_REVIEW_REPORT.md       # 8: 绘图门禁（8Figure-gate）
│   ├── FORMAT_REPORT.md              # 14: 排版与版式验收（14Layout-and-format）
│   ├── MATH_PROOF_REPORT.md          # 10: 数学论证门禁（10Math-proof-gate）
│   ├── CROSS_QUESTION_REVIEW.md      # 11: 跨问一致性审查（11Cross-question-check）
│   ├── VERIFY_REPORT.md              # 15: 验收报告（15Verification）
│   ├── RUBRIC_REVIEW.md              # 12: 成稿风味门禁报告（12Rubric-final）
│   ├── FIX_REPORT.md                 # 13: 按内容门禁判词返修报告（13Repair-by-rubric-verdict）
│   ├── DEMO_REPORT.md                # 16: 交互式 Demo 说明（16Web-demo）
│   ├── HANDBACK_REQUEST.md           # 任一阶段发现上游有错时写它交回（见各 SKILL）
├── code/                        # 4: 代码（4Coding-and-computation）
│   ├── problem1.py
│   ├── problem2.py
│   ├── problem3.py               # 问题的数量应该更具题目动态调整
│   ├── ... 
│   └── utils.py
├── results/                     # 4: 结果记录（4Coding-and-computation）
├── figures/                     # 4+7: 所有图表（4 数据层 + 7 渲染/非数据图）
│   ├── data/*.npz               #     4: 只读数据包（studio.save_data）
│   ├── DATA_MANIFEST.json       #     4: claim/statistics/字段/可用编码
│   ├── spec/*.json              #     7: recipe/field_mapping/options/layout
│   ├── *.lock.json              #     4: bundle/manifest/source/claim 的哈希
│   ├── make_figures.py          #     7: 数据图渲染器（唯一写者）
│   ├── manifest.json            #     7: 逐张登记来源/脚本/sha256 + 目检复核（visualization audit）
│   ├── *.pdf                    #     7: 数据图 + 非数据图 PDF
│   ├── *.drawio                 #     7: 非数据图源文件
├── paper/                       # 9: 论文（9Paper-writing 写内容；14Layout-and-format 独占导言区与版式）
│   ├── _base/                  #     共享模板层（preamble/macros/math-style）—— 14Layout-and-format 独占
│   ├── main.tex                 #     论文主文件（稳定外壳）
│   ├── blocks/                  #     摘要/AI 段/参考文献/末页清单等内容 block（9 写）
│   ├── paper-structure.tex      #     按 structure.json 组合 sections/blocks 的生成物（9 写）
│   └── sections/                #     各节文件（.tex）
```

方案必须明确每个阶段由哪个下游 skill 负责，以及该阶段应产出什么文件。

### 3. 生成待办

将 `todo.md` 写成阶段性 checklist，格式如下：

```markdown
# 待办事项

- [ ] ⓪ 题目读取 - `0Intake-readproblem`（上传文件夹读题，跑完停下等人确认）
- [ ] 0. 总控初始化 - `0Start-mathmodel`
- [ ] 1. 文献定向与机理锚定 - `1Literature-orientation`
- [ ] 2. 赛题分析与建模设计 - `2Modeling-design`
- [ ] 3. 建模评审门禁 - `3Modeling-review-gate`
- [ ] 4. 编程实现与数据交付 - `4Coding-and-computation`
- [ ] 5. 实现保真 + 数据与结果可信度审计 - `5Result-credibility-audit`
- [ ] 6. 稳健性与敏感性分析 - `6Robustness`
- [ ] 7. 数据图渲染与非数据图示 - `7Route-diagram`（渲染 ④ 的数据图；技术路线图等非数据图也在这）
- [ ] 8. 绘图门禁 - `8Figure-gate`（图全在盘上后统一复核：登记/过期资产/位图质量）
- [ ] 9. 竞赛论文撰写 - `9Paper-writing`（收尾产出提交清单/正文末页清单表/运行说明）
- [ ] 10. 数学论证门禁 - `10Math-proof-gate`（只审论文；代码实现审计在第 5 步）
- [ ] 11. 跨子问题一致性审查 - `11Cross-question-check`
- [ ] 12. 成稿风味门禁 - `12Rubric-final`（只读上游；AI 痕迹/论文呈现/合规；出严重/中等/轻微三级判词）
- [ ] 13. 按内容门禁判词定点返修 - `13Repair-by-rubric-verdict`（只改论文侧；处理完回到交出判词的那一关复评）
- [ ] 14. 排版与版式 - `14Layout-and-format`（行距/页边距/篇幅/编译/逐页视觉）
- [ ] 15. 验证和验收 - `15Verification`
- [ ] 16. 交互式 Demo - `16Web-demo`（题不含"条件/参数→结果"式结论时跳过并说明）
```

每完成一个阶段，都要更新 `todo.md` 中对应任务的状态。

### 4. 依次执行阶段

按以下顺序**读取并执行**下游 `skills/<name>/SKILL.md`（不要调用用户级 Skill 工具，
项目技能一律以仓库文件为准）：

| 阶段 | Skill | 作用 | 主要产物 |
| --- | --- | --- | --- |
| 题目读取 | `0Intake-readproblem` | 上传的整个文件夹读一遍（题面+附件+数据），产出"我读到了什么"；**跑完停下等人确认**（确认页可改+更正说明）。 | `INTAKE_REPORT.md` |
| 文献定向与机理锚定 | `1Literature-orientation` | WebSearch 近 3-5 年文献，给每问"主流建模方向 + 领域机理基线"，供建模与评审作外部参照。 | `LITERATURE_DIRECTION.md` |
| 赛题分析与建模设计 | `2Modeling-design` | 解析题意、识别变量/约束/数据/评价指标，建立数学模型（决策变量/目标函数/约束/求解算法）与代码契约。 | `ANALYSIS_MODELING_REPORT.md` |
| 建模评审门禁 | `3Modeling-review-gate` | 独立评审数学正确性/题意权衡（防退化解）/领域机理/数据设计预检/创新台账；FAIL 附修改清单退回建模手。 | `MODELING_REVIEW_REPORT.md` |
| 编程实现与数据交付 | `4Coding-and-computation` | 实现可复现代码，运行实验，生成结果表，交付数据图的 bundle/manifest/lock 与 CLAIMS（不写 spec、不画成品图）；写 `IMPLEMENTATION_CONTRACT.json` / `IMPLEMENTATION_EVIDENCE.json`（中心公式/规则的代码锚点与自检）。 | `code/`, `results/`, `RESULTS_REPORT.md`, `IMPLEMENTATION_CONTRACT.json`, `IMPLEMENTATION_EVIDENCE.json`, `figures/data/`, `figures/DATA_MANIFEST.json`, `figures/*.lock.json`, `reports/CLAIMS.json` |
| 实现保真 + 数据与结果可信度审计 | `5Result-credibility-audit` | **先**逐条独立复核“代码实现 == 建模报告中心公式/规则”（不采信 ④ 自检），写 `IMPLEMENTATION_AUDIT.json`；再专项审计指标乐观性/泄漏/样本单位/小样本/标签口径。排在稳健性之前：实现错/结果不可信时不该白跑昂贵的扰动计算。 | `RESULT_AUDIT_REPORT.md`, `IMPLEMENTATION_AUDIT.json` |
| 稳健性与敏感性分析 | `6Robustness` | 对关键结论做参数扰动/bootstrap/留组/口径对照，标出稳健与敏感项；收尾做 C/D 窄审并签 `figures/DATA_FREEZE.json`。 | `ROBUSTNESS_REPORT.md`, `figures/DATA_FREEZE.json` |
| 流程图与数据图渲染 | `7Route-diagram` | 绘制技术路线图、各问求解流程图、数据处理流程图等非数据图；读取 ④ 的 bundle/DATA_MANIFEST/CLAIMS/lock，按候选池选视觉编码、写 figure_map/spec 并渲染数据图（唯一渲染者）。 | `figures/spec/`、`figures/*.pdf`、`figures/*.drawio`、`DRAWIO_REPORT.md` |
| 绘图门禁 | `8Figure-gate` | 图全在盘上之后统一复核：登记与过期资产、位图质量（图例压数据/分辨率）、文字压框。画法/契约/登记类回 7Route-diagram；⑤⑥在开画前完成数据验收；冻结后 `[lock:data]` 由驱动挂起等待人工确认。 | `FIGURE_REVIEW_REPORT.md` |
| 竞赛论文撰写 | `9Paper-writing` | 基于各报告与图表撰写论文各节并插入图表。写 `sections/`、`blocks/` 与结构生成物 `paper-structure.tex`，不碰 `paper/_base/` 与 `main.tex` 稳定外壳；收尾产出提交清单、正文末页清单表（CUMCM）、运行说明.md、AI 使用说明（CUMCM 中文 `AI工具使用详情.pdf` / APMCM 英文 `<problem><team>ai.pdf`）。 | `paper/sections/`、`paper/blocks/`、`paper/paper-structure.tex`、`SUBMISSION_MANIFEST.json` |
| 数学论证门禁 | `10Math-proof-gate` | **只审论文**：论文公式/措辞是否与 ⑤ 已认证的设计/代码一致 + 成稿里以定理/命题/证明命名或做强解析声称的对象，须带可逐行复核的等式级推导 + 前提声明；数值/图表不得充当证明。不重做代码实现审计。 | `MATH_PROOF_REPORT.md` |
| 跨子问题一致性审查 | `11Cross-question-check` | 核对符号/数据口径/结论自洽/数值协调。 | `CROSS_QUESTION_REVIEW.md` |
| 成稿风味门禁 | `12Rubric-final` | 只读 ③/⑤/⑥/⑩/⑪ 的最终裁决并信任，不重做模型/结果/证据/结构审计；只判 AI 痕迹、论文呈现与论文侧合规红线。出「严重/中等/轻微」三级判词；论文侧交 ⑬，版式项延后给 ⑭；需要生产阶段的问题只记「前序门禁漏检」并交人。每条判词先证伪再报；轻微项只给成本估计、不返修。只审不改。 | `RUBRIC_REVIEW.md` |
| 按内容门禁判词定点返修 | `13Repair-by-rubric-verdict` | 按 ⑪/⑫/⑮ 交下来的判词做论文侧修改（措辞/结构/摘要/结论表述）。动手前逐条复核判词属实，不属实的记 `not_reproduced` 不动稿。模型/数值类判词不在这里改。 | `FIX_REPORT.md` |
| 排版与版式验收 | `14Layout-and-format` | 独占排版层：字号字体行距标题图题表题统一、浮体位置与溢出重叠、篇幅预算、正文/附录编号接续、编译与逐页视觉验收；对账并修补 ⑨ 首产的提交清单与末页清单表。只做定点版式手术。 | `paper/` 版式、`FORMAT_REPORT.md` |
| 验证和验收 | `15Verification` | 终件确认：终件与 ⑨/⑩/⑪ 认证稿一致/编译/页数模板/PDF 视觉/提交包完整性；内容审查已前移到 ③/⑤/⑥/⑧/⑨/⑩/⑪。只审，仅「收尾自修」文字/格式白名单可直接改。 | `VERIFY_REPORT.md` |
| 交互式 Demo | `16Web-demo` | 把"条件/参数→结果"式结论做成可交互网页（真实数据、实时重算）。排在最后，不影响论文。 | `demo/`、`DEMO_REPORT.md` |

## 交付前的整步自检

阶段收尾时用 `python -m lib.gate run --step <step>` 一次跑完本阶段登记的检查器（`python -m lib.gate list`
查全部 step）；含改写型检查器的步骤（如 verify 的 `lib.result_contract validate`）加 `--include-mutating`。并按
`skills/_references/gate_reporting.md` 的口径报结论：`unavailable` 不许当通过、`skipped` 必须带原因。
各条检查器的原生参数与退出码语义登记在 `lib/gate/specs.py`，契约与实测样本见 `docs/CHECKER_CONTRACT.md`。

## 阶段边界与门禁节奏

阶段边界：
- `1Literature-orientation` 只出文献方向与机理基线，不建正式模型、不写代码。
- `3Modeling-review-gate` / `5Result-credibility-audit` / `8Figure-gate` / `10Math-proof-gate` / `11Cross-question-check` / `12Rubric-final` / `15Verification`
  是门禁（共 7 道）：只判 PASS/FAIL 并给修改清单，不亲自动手改模型/跑数/写论文。只审不改
  （**例外：⑮ 仅「收尾自修」文字/格式白名单**）—— 修改由对应生产阶段按回执执行。
  职责单一、不越界，避免把多个审查堆进同一上下文（会稀释质量）。
- `11Cross-question-check` / `12Rubric-final` / `15Verification` 的**论文侧判词**可交
  `13Repair-by-rubric-verdict` 就地改写（不回退 `9Paper-writing`）。⑪/⑮ 的模型/数值/实现类
  仍回退生产阶段；⑫ 的模型/结果类只记前序漏检、转人工，不回退，也不交 ⑬ 改事实。
- `4Coding-and-computation` 只交数据层（事实与结构）：`figures/data/<id>.npz` +
  `figures/DATA_MANIFEST.json`（v2：claims/structures/fields.roles）+
  `figures/<id>.lock.json` + `reports/CLAIMS.json`（`studio.save_data` / `save_claims`），
  不写 spec、画布、PDF/PNG、`make_figures.py`。
- `7Route-diagram` 是数据图的唯一渲染者，也是视觉编码的唯一拥有者（从候选池选 atlas、
  写 `figure_map`/`figures/spec`、渲染 `figures/make_figures.py` / PDF/PNG / source data /
  meta），并负责概念图、算法流程图、架构图、路线图等非数据图。数据充分性由 ⑤/⑥ 审计，
  ⑦ 不写 HANDBACK。
- `9Paper-writing` 决定每张图放进哪一节并写入插图代码；**用 `_base/macros.tex` 的宏，不要手写环境**：
  `\paperfigure[0.85\textwidth]{fig_example}{问题一预测误差分布}{fig_example}`
  （在 `paper/` 内编译，所以宏内部的相对路径是 `figures/xxx.pdf`）。
- `14Layout-and-format` 独占 `paper/_base/` 与 `main.tex` 导言区。`9Paper-writing` 不碰；正文里**不要手工
  `\vspace` 调间距** —— 「正文所有东西的间距、距离上下行、大小都一样」这条由
  `_base/preamble.tex` 机械保证，手工调一处就破坏一处。
- 不要让 `9Paper-writing` 编造数值结论。论文中的数值必须来自 `RESULTS_REPORT.md`、结果表或已生成图表的数据。

失败与门禁节奏（质量优先，不设强制总时长）：
- 人工入口：每个阶段首次执行一次。失败或超时进入黄灯（`awaiting_user`），在面板按建议处理。
  面板确认读题后默认开启托管，可随时关闭。托管仅按可执行的推荐目标回退或延时，需人工确认的上游疑点仍等人。
  另有现成自动处理：① ⑪/⑫/⑮ 的论文侧判词按 门禁↔⑬ 环路自动复评
  （同一批最多 3 轮，到顶转黄灯），这是门禁的正向出路，不是失败重试；② ⑮ 的协议失败
  （没报告/侧车格式错/裁决冲突）自动重跑 ⑮，上限 `PROTOCOL_AUTO_RETRY_MAX`。人在面板上有五个动作：
  `再试一次` / `回退到所选阶段` / `延长本次限时`（仅超时）/ `接受并披露` / `我已手工修好`。
- 超时不杀进程：超过墙钟上限或假死阈值时只是亮黄灯、任务继续跑；等人决定延长（回绿灯）
  或取消重试；若等待期间它自己跑完了，自动回绿灯。
- 默认回退目标（面板上的推荐值，人可改）：`③ 3Modeling-review-gate → ② 2Modeling-design`、
  `⑤ 5Result-credibility-audit → ④ 4Coding-and-computation`、
  `⑩ 10Math-proof-gate → ⑨ 9Paper-writing`、`⑪ 11Cross-question-check → ⑨ 9Paper-writing`、
  `⑮ 15Verification → ⑭ 14Layout-and-format`（版式/引用/编译/超页是 format 的活，不该重跑整篇写作）、
  `⑫ 12Rubric-final → ⑬ 13Repair-by-rubric-verdict`（论文侧 claim 就地改写；⑪/⑮ 的论文侧判词同样走这条；
  ⑫ 混入模型/结果类只转人工并保留证据，不回退生产阶段）。
- 分类路由：缺图/图画错（`diagram`）→ ⑦ 7Route-diagram；版式/排版（`presentation`）→ ⑭ 14Layout-and-format；
  措辞/结论（`claim`/`proof`）→ ⑨ 9Paper-writing；模型类 → ② 2Modeling-design；
  实现/数据类 → ④ 4Coding-and-computation。**例外：⑪/⑫/⑮ 的论文侧 claim 判词 →
  ⑬ 13Repair-by-rubric-verdict**（就地改写，不回退 ⑨）；⑫ 的模型/结果类转人工，不套这条。
- 发现上游错了（不是本阶段能修的）：按各 SKILL 的「动态交回规则」写 `reports/HANDBACK_REQUEST.md`
  并结束本轮 —— 驱动会把它作为回退建议交给用户，确认后补跑并自动回到本阶段续跑。
- 每完成一阶段更新 `todo.md` 勾选。
