# 论文写作 Skill 缺陷审计与借鉴方案

> 交付范围：只做审计与方案，不改代码、不改模板、不删任何现有文件。
> 默认口径：中文赛事论文为主（以你提供的写作规范为基准），英文赛差异单列。
> 本文不出现参考技能包的项目名、文件名和目录名；后续实施完成后也不应把任何来源名称写入项目。

---

## 0. 结论摘要

当前项目的写作问题，**不是某一个检查项漏了，而是“写作规则没有真正进入写作者的提示词，真正能卡住写作质量的检查又几乎没有”**。

按影响排序：

1. **写作规则被埋在模板注释里，模型在写 U5 时读不到**：U5 的 `SKILL.md` 只有 2,698 字节、55 行，讲的全是阶段边界/输入产出/门禁流程，**没有一条关于摘要怎么写、句子怎么组织、禁用哪些空话的规则**；`templates/cumcm/writing_guide.md` 只有 1,083 字节、27 行；LaTeX 模板里塞了 458 行注释规则，但 `engine.py:314-325` 只加载 `writing_guide.md`，**不会加载模板注释**。
2. **现有门禁对“写得好不好”几乎没有判定力**：`defensive_writing_scan` 只抓 3 类占位/自白词（`lib/gate/checks/u5_checks.py:29-33`）；`style_hints` 只提示、不进 issues，而且指向不存在的 `docs/WRITING_QUALITY.md`（`lib/publication/checks.py:580,585,592,1207-1213`）。所以三篇已生成论文都带着明显写作问题通过了流程。
3. **摘要这一最高权重部分缺规则、缺门禁**：三篇论文摘要中文字符只有 474～544（用户规范要求 800～1000 字）；`26_b` 三问写成 4 段、`26_c` 四问写成 5 段，都是 `n+1` 而不是 `n+2`，末段“模型评估与可靠性 + 研究意义与应用价值”缺失；`26_b` 摘要还出现了行内公式；`26_a/b/c` 摘要分别塞了 23/21/17 个 `\ResultValue`，与“每问段只保留 1～2 个最关键量化结果”冲突。
4. **公式讲解格式完全失控**：`26_a` 28/28、`26_b` 36/36、`26_c` 21/25 条 `equation` 末尾带标点；按用户规范，公式末尾句中和句末都不加标点，公式后应紧跟“其中，……”解释段。现有代码没有对应检查。
5. **内部工作流语言、无依据评价词没有被拦**：`26_c` 的 `6_check.tex:5` 写了“结果工作簿按模板列位置顺序写入144个时段，最大单元格差小于…，避免了模板表头文字平移造成的时段错位”；`7_evaluation.tex:5` 写“模型结构与实际求解器严格一致”；`7_evaluation.tex:15` 的“明显大于”没有数字。现有 `IMPLEMENTATION_WORDS/META_WORDS` 词表（`lib/validators/skeleton_wording.py:44-103`）不覆盖这些词。

一句话：**当前系统是“流程生产线 + 版式检查器”，还不是“写作教练 + 文风质检线”。**

---

## 1. 审计范围与方法

### 1.1 已审对象

| 类型 | 路径 | 说明 |
| --- | --- | --- |
| 写作 Skill | `skills/u5_write/SKILL.md` | U5 写作阶段唯一技能入口 |
| 公共纪律 | `skills/_references/stage_discipline.md` | 共享红线 |
| 赛事写作指南 | `templates/cumcm/writing_guide.md`、`templates/mcm/writing_guide.md`、`templates/apmcm/writing_guide.md` | 赛事写作规则 |
| 本地赛事知识卡 | `knowledge/contests/cumcm.md`、`knowledge/contests/mcm_icm.md`、`knowledge/contests/apmcm.md`、`knowledge/pitfalls/review_deductions.md` | 写作相关卡片 |
| LaTeX 模板 | `templates/cumcm/latex/**`（`_base/preamble.tex`、`_base/macros.tex`、`sections/*.tex`、`blocks/*.tex`、`references.tex`） | 格式与隐式规则 |
| 提示词装配 | `core/orchestrator/engine.py:260-325` | 技能与指南加载方式 |
| 写作/结构门禁 | `lib/validators/check_skeleton.py`、`lib/validators/skeleton_wording.py`、`lib/gate/checks/u5_checks.py`、`lib/publication/checks.py`、`lib/gate/specs.py` | 机械门禁与文风提示 |
| AI 裁判 | `core/orchestrator/gates.py:622-675` | Wave 1 / Wave 2 评审提示词 |
| 返修循环 | `core/orchestrator/lifecycle.py:405-450` | 评审→返修链路 |
| 用户写作规范 | 本次上传的粘贴文本（中文赛事论文规范） | 对照基准 |

### 1.2 已生成的论文样本

| 样本 | 类型 | 页数 | 题数 | 摘要段数 | 摘要中文字符 |
| --- | --- | --- | --- | --- | --- |
| `workspaces/26_a_20261215_073313_0a8097` | 中文 CUMCM，4 问 | 20 | 4 | 6 | 485 |
| `workspaces/26_b_20261216_002940_359ac2` | 中文 CUMCM，3 问 | 23 | 3 | 4 | 474 |
| `workspaces/26_c_20261216_160808_61825b` | 中文 CUMCM，4 问 | 25 | 4 | 5 | 544 |

### 1.3 判定方法

- 每条规则检查它“写在哪、谁加载、谁强制、实际产物是否违反”。
- 不把“模板注释里写过”当作“模型已经知道”；不把“裁判可能看见”当作“门禁能保证”。
- 数字均由脚本统计三篇 `work/paper/**/*.tex` 得出，命令不写入项目。

---

## 2. 写作规则真正到达模型的路径

```
U5 阶段
  ├─ engine._read_skill(U5)        → skills/u5_write/SKILL.md
  │                                  + 反引号引用的 `skills/...md`（目前只有 stage_discipline.md）
  │        engine.py:260-288
  ├─ engine._load_contest_guide    → templates/<contest>/writing_guide.md
  │        engine.py:314-325
  └─ 不加载：LaTeX 模板文件里的 % 注释、check_skeleton.py 里的规则、knowledge/writing 卡片
```

关键事实：

- `engine.py:276` 只递归加载 **反引号包裹的** `skills/....md`；`skills/u5_write/SKILL.md` 里只有 `skills/_references/stage_discipline.md` 一个引用（第 49 行）。模板注释不在 `skills/` 下，永远不加载。
- `skills/u5_write/SKILL.md` 全文没有“摘要/段/句/措辞/风格/语言/假设/符号/评价/灵敏度/参考文献/重述/分析/创新点/禁止”等写作工艺词（统计值为 0，仅“文风”出现 1 次且只是裁判阶段名）。
- `knowledge/INDEX.json` 现有卡片分类为 `problem_types / methods / pitfalls / contests`，**没有 writing 分类**；`mcp_search_knowledge` 只在 `skills/u1_intake/SKILL.md:36` 和 `skills/u2_model/SKILL.md:28` 被要求调用，U5 从未检索写作知识卡。
- Wave 2 裁判提示词只有一句“evaluate academic tone, compliance, structural clarity, and presentation”（`core/orchestrator/gates.py:657-666`），不带写作指南、不带禁用词清单、不带样例、不带可核对的 rubric。
- 现有文风提示 `style_hints` 被明确标注“只提示、不进 issues”（`lib/publication/checks.py:1208-1213`），即使模型看到也不触发返修工单。

**结论：写作质量在系统里没有一条“写入提示词 → 被检查 → 变成返修工单”的闭环。**

---

## 3. 缺陷清单（P0 / P1 / P2）

> 等级口径：P0=导致写作质量系统性失控或核心写作规范必然违规；P1=明显拉低论文质量、已被实际产物证明；P2=规则/维护/一致性问题。

### P0-1 写作工艺规则没有进入 U5 的有效提示词

- **证据**
  - `skills/u5_write/SKILL.md:1-55`：2,698 字节，全部内容为阶段边界、输入产出、工作流程、判据与自检、交回处理；写作工艺 0 条。
  - `templates/cumcm/writing_guide.md:1-27`：1,083 字节，只有 6 条要点；没有语言风格、禁用表达、段落结构、逐节写法、公式格式、图表叙述、摘要 n+2 规则。
  - `templates/cumcm/latex/**`：共 458 行 `%` 注释，里面确实写了大量细节（如 `2_analysis.tex:2-34` 的行数限制、`3_assumptions.tex:2` 的 3～6 条与字数、`4_symbols.tex:2-40` 的三列符号表、`abstract.tex:2-5` 的摘要结构），但 `engine.py:314-325` 只读取 `writing_guide.md`，不读模板注释。
- **根因**：写作知识散落在模板注释和校验器源码里，没有集中成 U5 可直接消费的写作规范文档。
- **影响**：模型只拿到“按模板写 + 照抄公式数值 + 过门禁”的任务书，写作质量完全依赖模型自发能力。
- **建议**：新增 `skills/_references/writing_craft.md` 并在 `skills/u5_write/SKILL.md` 中以反引号引用（`engine.py:276` 会自动加载）；同时把 `writing_guide.md` 扩成完整赛事写作指南。

### P0-2 文风门禁形同虚设，且提示指向不存在的文档

- **证据**
  - `lib/gate/checks/u5_checks.py:29-33`：`_DEFENSIVE_PATTERNS` 只有 3 条：`TODO/TBD/FIXME`、`待补充|待完善|占位符|此处略去|请自行补充`、`作为 AI|as an AI|generated by AI|由大语言模型生成|由于时间有限未验证`。
  - `lib/gate/checks/u5_checks.py:245-261`：只逐行匹配上述 3 条，没有任何行文质量检查。
  - `lib/publication/checks.py:554-627`：`style_hints` 仅统计“纯指路句”和“结果型加粗”，且 `lib/publication/checks.py:1208-1213` 明确写“只提示、不进 issues”。
  - `lib/publication/checks.py:580,585,592,932,1213`：多处让用户“见 docs/WRITING_QUALITY.md”，但项目根目录没有 `docs/` 目录，仓库里也不存在 `docs/WRITING_QUALITY.md`。
- **根因**：写作检查被当成“锦上添花提示”，没有作为 U5 出口门禁项。
- **影响**：三篇论文均带着公式标点、内部流程话术、摘要不合规等问题通过；返修循环没有机会修这些项。
- **建议**：新增 Python 版 `prose_lint`（不要照搬外部脚本，按本项目规则重写），注册为 U5 `write` 阶段硬门禁；把 `style_hints` 中确定可判定的规则升级为 issues，把主观项留给 Wave 2 rubric。

### P0-3 摘要写作规范缺失，已出现的违规全部漏过

- **证据**
  - 段数：`26_b/work/paper/blocks/abstract.tex:2-8` 只有 1 个总起段 + 3 个“针对问题”段 = 4 段；3 问的规范应为 `n+2 = 5` 段；`26_c/.../abstract.tex:2-10` 是 1 + 4 = 5 段，4 问应为 6 段；`26_a/.../abstract.tex:2-12` 是 6 段（唯一正确）。
  - 公式：`26_b/.../abstract.tex:4` 含 `$\Psi=\Phi\circ\mathrm{Cam}$`；同文件第 6、8 行还有多组 `$...$`；`26_c/.../abstract.tex:4` 也有 `$...$`。用户规范明确“不使用公式”。
  - 末段内容：`26_a/.../abstract.tex:12` 仅 39 字“四问结果相互衔接，烘干时长落在 2--3 天的工程区间，模型可用于同类圆柱形药材的工艺窗口评估”，没有灵敏度/稳健性检验、可信边界、现实意义与应用价值；`26_b`、`26_c` 根本没有末段。
  - 字数：三篇摘要中文字符 485/474/544，均明显低于规范 800～1000 字；段内配比也不均（`26_a` 的逐问段 75/84/77/97 字，末段 39 字）。
  - 代码核查：在 `lib/validators/check_skeleton.py`、`lib/validators/skeleton_wording.py`、`lib/publication/checks.py`、`lib/gate/checks/u5_checks.py` 中未发现“摘要段数 = n+2”“摘要禁用公式”“摘要段字数/配比”的检查；`skeleton_wording.py:269-326` 只检查摘要中的局限/负面表述。
- **根因**：摘要被当作普通 block，没有建模为“结构化产物”。
- **影响**：摘要直接决定初评，当前三篇论文均未达到用户规范的核心结构。
- **建议**：在 `prose_lint` 增加 `abstract_contract`：段数、每段字数区间、末段必备要素、段落起始词（“针对问题N”与总起/收尾）、无 `$`/`\cite`/`\ref` 公式引用、关键词 3～5 个；同时把规则写入 `writing_craft.md` 和 `writing_guide.md`。

### P0-4 公式书写规范完全缺失，且现产物几乎 100% 违规

- **证据**
  - 公式末尾标点：`26_a` 28/28 条、`26_b` 36/36 条、`26_c` 21/25 条 `equation` 在去掉 `\label{}` 后以 `.` 或 `,` 结尾（例：`26_a/work/paper/sections/5_problem1.tex` 中多式以 `\text{m}^2/\text{s}.`、`\frac{R^2\rho c_p}{k}.` 结尾）。
  - 公式后解释：按“公式后 180 字符内出现 `其中/式中/这里/此处`”统计，`26_a` 仅 1/28、`26_b` 9/36、`26_c` 8/25。
  - 用户规范要求：“……，将其定义为：”→ 换行公式居中编号 → 公式末尾不加标点 → 紧跟“其中，……”解释段（首行缩进 2 字符）。
  - 代码核查：未发现任何检查公式末尾标点、公式引出句或“其中”解释段的实现。
- **根因**：写作校验只面向“骨架/版式/术语”，不面向“公式叙述规范”。
- **影响**：每一条公式都缺规范讲解，PDF 中出现孤立标点、读者无法知道符号含义。
- **建议**：`prose_lint` 增加：
  - `equation_no_trailing_punct`：`\begin{equation}` 内容末字符为 `, . ;` → FAIL；
  - `equation_lead_in`：公式前一句不以 `：`/`定义为` 结尾 → WARN；
  - `equation_where_clause`：公式后 300 字符内没有 `其中`/`式中` 且公式内含未在正文出现的新符号 → WARN；
  - 同时在 `writing_craft.md` 给出固定模板和正反例。

### P1-1 内部实现/工作流语言进入正文，现有术语表覆盖不到

- **证据**
  - `workspaces/26_c_.../work/paper/sections/6_check.tex:5`：“结果工作簿按模板列位置顺序写入144个时段，最大单元格差小于$10^{-12}$ kWh，避免了模板表头文字平移造成的时段错位。”——这是工作日志，不是论文论证。
  - `workspaces/26_c_.../work/paper/sections/7_evaluation.tex:5`：“模型结构与实际求解器严格一致”——把实现细节当模型优点。
  - `lib/validators/skeleton_wording.py:44-56` 的 `IMPLEMENTATION_WORDS` 只有 11 个词（登记表/只读/存储底数/transform_base/变量名/工作流/pipeline/台账/结果契约/自检证据/脚本分工）；`:58-83` 的 `META_WORDS` 与 `:85-90` 的 `SCOPE_META_PATTERNS` 也不含“工作簿、模板列位置、表头、单元格、求解器、冻结结果、校验脚本、评审、返修、工单”。
- **影响**：论文泄露工作流，评委看到的是“系统运行记录”，不是“学术论证”。
- **建议**：建立可维护的 `PAPER_FORBIDDEN_WORDS` 词表（分 fail/warn 两级），补充：
  - 过程性：`工作簿、模板列、表头、单元格、登记表、台账、工作流、管线、冻结结果、结果目录、校验脚本、自动校验、门禁、评审、返修、工单、裁判、本轮、上次、回执`；
  - 实现性（正文语境）：`求解器、代码、脚本、文件、JSON、xlsx、运行日志`（在 `A1_materials` 和 `AI 使用说明` 中允许）；
  - 针对 `7_evaluation` 这类“评价节”单独禁止“与实际求解器严格一致”这类无学术价值的表述。
  - 同时保留误报开关（如“求解器”在“模型求解”小节是正常术语，不做全局禁用，只对特定短语/章节禁用）。

### P1-2 摘要数字堆砌、加粗失控

- **证据**
  - `26_a` 摘要共 23 个 `\ResultValue`；`26_b` 21 个；`26_c` 17 个。逐段统计：`26_a` 为 `[0,6,5,6,6,0]`，`26_b` 为 `[0,12,5,4]`，`26_c` 为 `[0,4,3,5,5]`。
  - 用户规范：每问段只保留 1～2 个最关键量化结果，其余数字留给正文；结论写成判断而非数据罗列。
  - 加粗：`26_b` 摘要第二段 `\textbf{}` 13 处（12 个 `\ResultValue` + 1 个段首标签“针对问题一，”），用户规范“每段 1～3 处；绝不整句加粗”；现有检查只查“摘要含数字加粗数量不少于小问数”（`lib/publication/checks.py:621-626`），**没有上限**。
  - `skills/u5_write/SKILL.md:39` 要求“指标数达到20时逐项使用 `\ResultValue{指标名}`”，这会进一步诱导把全部登记指标塞进摘要。
- **根因**：只有“数字必须宏引用”的正向要求，没有“摘要选数”的写作约束与上限检查；模板和校验器把“数值可追溯”误等价于“数值全展示”。
- **建议**
  - 规则：摘要每问段 `\ResultValue` 数量 WARN > 3、FAIL > 5；每个摘要段 `\textbf` 上限 3（段首标签不计）；
  - 文档明确“摘要只写：方法一句话 + 1～2 个带口径关键结果 + 结论”；
  - 将“指标数 ≥20 时逐项使用 `\ResultValue`”限定为“正文/表格中逐项使用”，**不要求全部进摘要**。

### P1-3 论文风格词/无依据评价语没有约束

- **证据**
  - `26_c/.../7_evaluation.tex:5`：“求解稳定且可在秒级到分钟级完成全年逐日计算”——“求解稳定”没有指标，“秒级到分钟级”没有引用记录值。
  - `26_c/.../7_evaluation.tex:15`：“费用上升幅度明显大于偏低时的收益”——没有给出差量或区间。
  - `26_c/.../6_check.tex:14`：“效率口径对费用影响显著”——后文有数字可支撑，属于可接受用法；但系统没有区分“有数字支撑的显著”与“空判断”。
  - `26_b/.../6_check.tex`、`5_problem1.tex` 有“非常”“可见”“显示”等叙述词，没有统一文风约束。
- **说明**：不是要求禁用“显著/明显”这类词本身，而是要求**评价必须挂证据**；用户规范明确“每个判断句后面要么有证据，要么有理由；没有证据的形容词一律删”，并列出 10 类应删表达。
- **建议**：`writing_craft.md` 写明“判断句三件套：判断 + 证据/数字 + 理由”；`prose_lint` 对“用户禁用清单”做字面匹配（如“效果良好/表现优异/较为理想/众所周知/不难发现/显而易见/具有重要意义/广泛的应用前景/由于时间有限/受条件限制/为了使得/首先…其次…最后”），对“显著/明显”不直接禁，而是要求同句/相邻句含数字或引用，否则 WARN。

### P1-4 问题分析章节模板化，缺“常规做法为什么失效”与依据

- **证据**
  - `26_a/.../2_analysis.tex:5,9,13,17`：四问分析都是固定三句：“问题X要求……。难点在于……。路线是……。”，四段结构完全同构；该文件 `\cite` 次数为 0。
  - 用户规范 2.1～2.4：每问必须回答 ①难点在哪（数据/结构/可识别性）②常规做法为什么在这里失效（必须有一句“为什么不能那样做”）③本文的结构性选择（方法名+一句话理由）；并说“删掉这一节，读者是否就不知道为什么这样建模？”
  - 当前模板 `templates/cumcm/latex/sections/2_analysis.tex:2-12` 写了行数限制，但 `lib/validators/check_skeleton.py:137-144` 用的是 `ANALYSIS_MAX_LINES=5` / `ANALYSIS_SUB_CHARS_FAIL=190`，与注释“每个问题的分析 ≤ 3 行（≈114 字）”**不一致**；三篇产物每问分析普遍在 125～190 字（例如 `26_c` 四问约 125～141 字），按 114 字已超、按 190 字未超。
  - `26_c/.../2_analysis.tex` 还含大量数字（年份、倍率、参数），与“问题N的分析不写结果数字”的模板注释不一致。
- **根因**：问题分析的长度/结构规则没有写进 skill，只有一个与代码不一致的模板注释；评分点没有转成可检查条件。
- **建议**
  - 统一阈值（要么 3 行/114 字，要么 5 行/190 字），并在 `writing_craft.md` 写明；
  - 为每问分析增加“三要素”rubric，由 Wave 2 裁判逐问检查；
  - `prose_lint` 对 `2_analysis.tex` 的问题N分析子节检查数字个数（>2 个 WARN）和段落数/句数（固定三句、每问一个句式 → WARN“模板化”）。

### P1-5 假设、符号、评价章节的规则互相矛盾且机械检查弱

- **证据**
  - 假设条数：`templates/cumcm/writing_guide.md:20` 写“假设 4–7 条”；`knowledge/contests/cumcm.md:10` 也写“4–7 条”；`templates/cumcm/latex/sections/3_assumptions.tex:2` 写“3--6 条”；`lib/validators/check_skeleton.py:127` 的 `ASSUMPTION_MIN, ASSUMPTION_MAX = 3, 6`。用户规范：“最多 6 条，每条一句话”。
  - 假设引用：用户规范要求每条假设在正文建模处被引用；当前 `check_skeleton` 没有“假设在正文中被引用”的检查（已读代码中未见）。
  - 符号表：`26_a/26_b/26_c` 分别为 21/38/33 行；用户规范“符号能少则少”；当前只有三列/单位/不能写括号等检查（`check_skeleton.py:617`），没有行数上限或“正文未出现符号”检查。
  - 评价：`templates/cumcm/writing_guide.md` 对“优点/缺点/推广”只有一句“优缺点挂证据”；`26_c/.../7_evaluation.tex:5-9` 三个优点中只有“节省 1.29万元/97.48万元”一项带数字，其余是定性表述，违反用户规范“优点 3～5 条，每条必须挂证据”。
- **建议**：把各章节的“内容 rubric”统一收口到 `writing_craft.md`，机械检查只卡可判定项（条数、字数、引用、符号表三列），其余交给 Wave 2；同时修正 `writing_guide.md` 与 `check_skeleton.py` 的条数冲突。

### P1-6 参考文献质量与规范缺口

- **证据**
  - 用户规范第八部分要求：中文优先（知网可检索），英文 2～4 篇；5～10 篇；**AI 工具必须进参考文献**，格式为“工具名称，版本型号，开发机构，使用日期”。
  - 三篇产物：
    - `26_a` 参考文献 12 条：中文 4 / 英文 8；`26_b` 12 条：5/7；`26_c` 12 条：6/6。三篇均 **0 条 AI 工具条目**（grep `DeepSeek/ChatGPT/Claude/OpenAI/Gemini` 在 `references.tex` 无命中）。
    - `26_a/work/paper/references.tex:15`：`\bibitem{duo_2003_zh} 多尺度非均质多孔介质模拟及参数灵敏度分析[J]. ...` 缺作者。
    - `26_c/work/paper/references.tex:11-16` 多为《数据期刊》《社会发展与科技创新》《工程施工新技术》《机械与电子控制工程》等刊物，且年份 2026；当前只按 Crossref 元数据验真（`verified: true`），不校验期刊质量/知网可检索。
  - 引用分布：`26_a` 的 `1_restatement.tex`、`2_analysis.tex`、`3_assumptions.tex`、`6_check.tex`、`7_evaluation.tex` 全部 0 次 `\cite`；只有 `5_problem*.tex` 有引用。`26_b` 的 `2_analysis.tex`、`7_evaluation.tex` 也为 0 引用。
  - 本地 U1 目标：`skills/u1_intake/SKILL.md:37` 写“目标 8–12 篇（中文赛中英文约 5:5）”；用户规范 5～10 篇且中文优先/英文 2～4；三篇 26_a 的 4:8 与本地自身目标也不符。
- **建议**
  - 统一参考文献数量与语言配比（按用户规范：5～10 篇，中文优先，英文 2～4，至少 1 条 AI 工具条目；如保留“8–12”需修订用户规范或明确覆盖规则）；
  - 在 `prose_lint` 增加：AI 工具条目存在性（中文赛）、每条 `\bibitem` 缺作者/缺年份/缺刊名检测、中英文篇数 WARN；
  - 参考文献质量控制不能只靠 Crossref：增加“中文期刊来源白名单/知网检索标记”提示，至少在 U1 `LITERATURE_LEDGER` 中记录检索源与是否核心期刊；无法自动判断的留给人工确认。

### P1-7 写作与用户规范的版式冲突未登记、未解决

> 这些不是“生成质量差”的根因，但会直接导致成品与你的写作规范不一致。因为涉及你个人偏好与赛事官方规则的取舍，**实施前需要确认**。

| 项目 | 你的写作规范 | 本地现状 | 证据 |
| --- | --- | --- | --- |
| 摘要页页码 | 摘要页不编页码，正文从第 1 页起编 | 标题/摘要页 `\thispagestyle{plain}`，显示页码 | `templates/cumcm/latex/_base/macros.tex:17,26` |
| 论文题目字号 | 四号、居中 | `17.3pt` 居中 | `macros.tex:19` |
| “摘 要”标题 | “摘  要”居中（中间 1～2 个全角空格） | “摘要”居中 | `macros.tex:28` |
| 关键词字体 | “关键词：”黑体小四，内容宋体小四 | 整行 `\bfseries` | `macros.tex:38` |
| 图注格式 | “图 1  图题”，编号与图题空一格，图题悬挂缩进 | 图注使用全角冒号“图 3：…”并居中 | `templates/cumcm/latex/_base/preamble.tex:99-102` |
| 标题编号间距 | 二三级编号与文字一个半角空格（0.5em） | 二级/三级 `0.6em`，一级 `0.5em` | `preamble.tex:220-230` |
| 正文页数 | 正文 ≤30 页 | `profile.json` `page_limit: 25`；`writing_guide` 说“紧凑控制在 20 页上下” | `templates/cumcm/profile.json:6`；`writing_guide.md:8` |
| 参考文献篇数 | 5～10 篇，中文优先，英文 2～4 | U1 要求 8–12 篇、中英约 5:5；三篇实际 12 篇 | `u1_intake/SKILL.md:37`；`writing_guide.md:27` |
| 摘要字数 | 800～1000 字，段配比均衡 | 三篇中文字符 474～544；模板注释按 801 字排满首页 | `workspaces/*/work/paper/blocks/abstract.tex`；`templates/cumcm/latex/blocks/abstract.tex:5` |
| 章节骨架 | 五章按需、六章为主体四问、七章评价（检验并入各问/结果分析） | 5=模型的建立与求解、6=模型检验与分析、7=模型的评价与推广 | `templates/cumcm/latex/paper-structure.tex:8-15` |
| 附录 | 附录 A 支撑材料文件清单 + AI 使用说明；附录 B 核心算法代码 | CUMCM 模板是正文末页“支撑材料清单表” + 独立附录工程；未强制附录 B 代码 | `templates/cumcm/latex/sections/A1_materials.tex`；`templates/cumcm/latex/appendix/main.tex` |
| Figure/Table 注释 | 图注段前 0/段后 8，表注段前 8/段后 0，黑体五号悬挂缩进 | 模板 `captionsetup` 居中、未设置上述段距 | `preamble.tex:94-102` |

**建议**：不要直接把模板改到与你的规范一致而不做回归（会改动版式和现有测试）。先建立“规范→模板参数”的映射表，逐项确认后改动，并把不可自动判定的项写进 `writing_craft.md`。

### P1-8 无写作前的“图表叙事规划”，图/表与论证脱节

- **证据**
  - `skills/u5_write/SKILL.md:16` 输入包括 `work/figures/registry.json`，工作流程只在第 5 步编译/抽页；没有“写作前为每张图/表指定：所在章节、支撑的论点、正文引出句、解读要点”。
  - `lib/validators/check_skeleton.py` 里的 `_figure_plan_problems` 需要 `skills/7Route-diagram/scripts/check_figure_plan.py` 这个脚本，但 `skills/` 目录不存在 `7Route-diagram`（本地 skills 只有 u1–u5 与 `_references`），因此该检查实际上永远走 `checker_missing`，不会真正检查图计划。
  - 产物中图注大多只是名词短语（符合模板），但正文对图的解释缺乏统一“论点句+数字”要求；参考 `26_c/.../5_problem4.tex:16`：“附件4的日内均值与5\%至95\%分位带如图\ref{fig:q4-price}所示，电价在午间与傍晚出现明显峰谷分化，日间波动为储能套利提供了更大空间。”——是少见的“指针+解释”句子，但“明显峰谷分化”无数字。
- **建议**：在 U5 增加“写前 10 分钟图表叙事计划”（不改架构，只是在 skill 中增加一个步骤/产物要求）：每张图一行：`fig_id | 章节 | 它要证明的 1 句话结论 | 正文引出句（带论点） | 解读要点（含数字/范围）`；把 `figures/registry.json` 增加 `claim/section/interpretation` 字段或生成临时 `work/paper/figure_narrative.md`，由 `prose_lint` 检查“每张图是否有正文引用且引用句含结论/数字”。

### P2-1 模板与源码中引用不存在的路径/旧阶段名

- **证据**
  - `templates/cumcm/latex/sections/1_restatement.tex:25`、`2_analysis.tex:13,20`：`python lib/web/check_skeleton.py` —— 项目里没有 `lib/web/`，实际文件是 `lib/validators/check_skeleton.py`。
  - `templates/cumcm/latex/_base/preamble.tex:32,60`、`lib/publication/checks.py:580,585,592,932,1213`：`docs/WRITING_QUALITY.md` —— 文件不存在。
  - `templates/cumcm/latex/_base/preamble.tex:6`、`macros.tex:51`、`sections/6_check.tex:2`、`sections/A1_materials.tex:3,20`：`9Paper-writing` —— 当前阶段名是 `u5_write`/`U5`。
- **影响**：写作者按提示找不到文档/脚本，规则变成死信；后续维护者也会误导。
- **建议**：统一改为实际路径；把 `WORKING_QUALITY` 的引用指向新的 `skills/_references/writing_craft.md`（或补齐 `docs/WRITING_QUALITY.md`，两者择一）。

### P2-2 术语/判据词表带其他题型遗留，覆盖与误报都不可控

- **证据**：`lib/validators/skeleton_wording.py:96-110` 的 `JARGON_PHRASES` 包含“检出限合规/缺陷合规/套绝对阈值”；`ATTACHMENT_WORDS` 有“空白模板/已填写/标准化评分表/主表/阈值表”与“描述符表/校准参考表”。这些更像别的赛题产物，不是通用论文写作规则。
- **影响**：看起来检查项很多，实际上与当前论文语料错位；新增通用写作检查时容易继续堆词表。
- **建议**：把词表按“通用 + 赛题可配置覆盖”拆开，通用词表只保留跨题型成立的；赛题特有词表放到赛事 package，避免污染共性规则。

### P2-3 中文摘要模板固定 3 问占位

- **证据**：`templates/cumcm/latex/blocks/abstract.tex:8-12` 只写了 `\textbf{针对问题一，}` 到 `问题三` 三个占位。四问的 `26_a/26_c` 是模型手工在模板外扩出来的。
- **影响**：新竞赛题四问或五问时没有模板引导，容易漏段或结构不一致。
- **建议**：抽象模板改为“按 TASK_CONTRACT 的 problems 数量生成 N 个占位”，或在 `writing_craft.md` 明确“按问题数生成，不照抄模板的三段示例”。

### P2-4 `U5_DIGEST`/交付清单缺少“写作验收报告”的人类可读摘要

- **证据**：U5 skill 输出只有 `SUBMISSION_MANIFEST.json` 与 `U5_DIGEST.json`；本地没有类似“逐项 check 表 + 视觉检查记录”的写作验收报告模板（`lib/publication` 有机器检查结果，但不面向人）。
- **建议**：借鉴参考技能包的“PASS/FAIL + 检查项表 + 未执行原因”验收报告格式，生成 `work/reports/WRITING_AUDIT.md`（不引入额外交付目录），方便你作为需求方一眼看到哪一项被检查、哪一项是“未检查/无法检查”。

---

## 4. 参考技能包中值得借鉴的写作向 Skill（已脱敏、按需改写）

> 说明：只借鉴写作规范、检查思路和写作流程，不引入其架构、目录结构、模板体系、Typst 引擎、阶段划分或项目名称。其自带模板本身是占位示例，写作价值有限，**不建议复制其模板**。

### 4.1 值得借鉴的写作知识组织方式

| 借鉴点 | 参考技能包中的做法（概括） | 在本项目的落法 |
| --- | --- | --- |
| 独立写作规范知识库 | 一份 3 万字左右的规范文档，按“赛题理解/假设建模/写作/验收/题型防错”分节，阶段 skill 按需读取相关小节 | 新建 `skills/_references/writing_craft.md`，按“结构 / 摘要 / 逐章 / 公式 / 图表 / 语言 / 自检”分节，U5 用反引号引用自动加载；同时拆 3～4 张 `knowledge/writing/*.md` 卡片供 `mcp_search_knowledge` 检索 |
| 写作不是孤立环节 | 其写作规范在分析、建模、图表阶段也有引用点，避免错误拖到写作才修 | 在 `skills/u1_intake/SKILL.md`、`u2_model/SKILL.md`、`u4_figure/SKILL.md` 的“参考”里增加写作规范相关小节的引用；U5 作为总装 |
| 领域判断用规范知识库，不用流程替代 | 规范文档说明“只作为知识库，不改变本阶段产物约定” | 保持我们现有 U1–U5 流程不变，只加“写作知识层”和“写作门禁”，不做架构迁移 |

### 4.2 值得借鉴的写作内容清单

1. **论文写作总则（“论文不是工作日志”）**
   - 正文不出现内部文件名、脚本名、临时目录、工作流说明、生成过程痕迹；内部报告术语不进论文。
   - 对应到本项目：扩展现有 `IMPLEMENTATION_WORDS/META_WORDS` 为分级检查，新增实例化禁用短语（见 P1-1）。

2. **摘要写作要点**
   - 摘要最后写，内容确定后再写；每问覆盖“方法 + 模型 + 主结果（含关键数值）”；不用复杂公式和表格；不用空泛表述；摘要不是正文压缩包。
   - 用户规范细化成中文赛 `n+2` 结构、每段三件套、“检验/边界/意义/价值”末段、800～1000 字、每段 1～3 处加粗、无公式/图表/文献。
   - 两者结合写入 `skills/_references/writing_craft.md` 的“摘要规范”和 `prose_lint` 的 `abstract_contract`。

3. **论文结构完整性清单**
   - 摘要（方法+结论+数值）、问题重述（重述而非照抄）、假设（有必要性、正文引用）、符号（有量纲）、模型建立与求解（逐问）、结果分析与检验、灵敏度、评价与推广、参考文献。
   - 本项目已有较好的骨架检查；补足“假设在正文被引用”“符号正文复现”“每问结果分析”这些内容连续性检查。

4. **灵敏度分析规范（可直接吸收）**
   - 灵敏度不是可选项；单参数扰动 ±10%/±20% 或 Tornado 图；优化类改约束右端/目标系数；预测类改关键假设/初值看曲线漂移；结论必须写明“哪些参数敏感、是否改变模型结论/适用边界”。
   - 本地 U3 已有 `ROBUSTNESS_REPORT.md`，但 U5 写作规范没把它变成固定写作模板；建议把这段写进 `writing_guide.md` 与 `writing_craft.md` 的“第六节/检验”要求，并要求正文引用具体扰动范围与结果区间。

5. **常见写作错误清单（可直接转成规则）**
   - 假设没有在正文建模处引用；结论只报数不解释；图表出现但正文无引导/解释；连续三张以上图表中间没文字；公式符号首次出现未定义；参考文献捏造；摘要与正文数值不一致。
   - 在本项目：前 4 条目前均无可执行检查或只有提示；建议全部转成 `prose_lint` 的 WARN/FAIL 或 Wave 2 rubric 条目。

6. **“有意表述”的写作要求**
   - 判断句要有证据或理由；禁止空洞评价词与“首先/其次/最后”式结构提示；区分“比例变化”与“百分点变化”，图表标注样本数与分位口径。
   - 本地已有的 `review_deductions.md` 有近似内容，但未被 U5 加载；把这些内容合并进 `writing_craft.md` 的“语言风格”章节，并在 Wave 2 提示词中引用。

7. **图表选择与叙事规范**
   - 趋势用折线、排名用条形、分布用箱线/直方、关系用散点/热力图、模型对比用分组柱；非数据图（流程、路线、架构）与数据图职责分开；颜色灰度可辨；图内不放标题；图和正文语言一致。
   - 本项目 U4 已有绘图流程与版式宽度检查；缺的是“写作阶段如何用图表说论点”。建议把“图表叙事规划表”加入 U5，把“图题短名词短语/正文引用带论点”列入 `style_hints` → 升级为 issue。

8. **图表放置与正文引用的写法**
   - 先有引导句、再有图、再解释；不要把图/表当装饰；不连续堆图。
   - 本项目已有 bare pointer 检测但只做 hint；建议把“纯指路句”升为 minor issue，Wave 2 rubric 要求“每张图表至少一处带数字/结论的解读句”。

9. **写作验收的硬错误/警告分级与报告**
   - 硬错误：缺入口文件、章节文件缺失、缺标题、占位符残留、内部文件名泄露、图片不存在、关键数值冲突、编译失败、PDF 为空/缺页/乱码/重叠。
   - 建议：本项目已有门禁与 `U5_DIGEST`，但缺“人类可读验收报告”；新增 `work/reports/WRITING_AUDIT.md`，列 PASS/FAIL/WARN/未执行原因，作为 U5 产物之一（不增加交付目录）。
   - 警告：备用图未引用、章节过短、图表解释不足、caption 偏长、参考文献偏少、视觉检查未执行。

10. **文本级预检脚本思路（重写，不照搬）**
    - 外部脚本主要做：占位符、内部词泄露、章节顺序/数量、短章节、列表滥用、图多用文字少、图存在性/caption、未引用图、引用存在性、结果文件指标/数字是否出现在论文。
    - 本项目的门禁已经覆盖一部分，缺：**文本级写作规则**、**摘要结构**、**公式规范**、**内部词扩充**、**纯指路句升级**、**禁用风格词**。建议把外部脚本思路重写成 Python `lib/validators/prose_lint.py` 并挂 U5，不引入外部脚本原文件。

11. **LaTeX 写作要点（少量借用即可）**
    - `\ref` 交叉引用、图注/caption、公式环境、引用与文末一致的写法；本项目 LaTeX 模板/校验已强于外部模板，只借“正文用 `\ref` 交叉引用并附带解释”和“图注/表注与正文语言一致”的规则。

12. **分析阶段的“歧义-替代解释-验算-选择”清单（次级借鉴）**
    - 对题目模糊表述列出至少两种解释、快速验算、记录采用哪一种，能显著改善论文问题分析里“为什么不能那样做”的空洞。
    - 本项目可在 U1/U2 的已有输入/决策记录里增加这一小节要求（不改架构，只加检查/提示）。

### 4.3 明确不借鉴的内容

- 不借鉴其项目目录/阶段划分/任务调度（例如它自己的入口 skill、计划文件体系、Typst/LaTeX 双引擎流程）。
- 不复制其模板或主题文件（其模板是占位样例，不含高质量写作范式）。
- 不引入其工具链、脚本名、检查脚本原文；只吸收规则思路并用本项目 Python 检查器实现。
- 不把它的项目名、文件名、作者信息以任何形式写入本项目（实现后仍需全局 grep 校验）。

---

## 5. 推荐的落地设计（本次不执行）

### 5.1 文件改动地图

| 文件 | 改动 | 解决缺陷 |
| --- | --- | --- |
| `skills/_references/writing_craft.md`（新建） | 写作总规范：结构、摘要、逐章、公式、图表、语言、自检；由 U5 自动加载 | P0-1、P0-3、P0-4、P1-2、P1-3、P1-4、P1-5 |
| `skills/u5_write/SKILL.md` | 新增“写作工艺”章节和“写前图表叙事规划”步骤；引用 `writing_craft.md`；把“全部指标进摘要”改为“正文/表格逐项使用，摘要只选 1～2 个主结果” | P0-1、P1-2、P1-8 |
| `templates/cumcm/writing_guide.md`、`mcm`、`apmcm` | 扩成完整赛事指南；统一假设条数、文献数、摘要结构与语言风格；按用户规范补摘要规则 | P0-1、P1-5、P1-6 |
| `knowledge/writing/*.md` + `knowledge/INDEX.json`（新建卡片） | 新增 `writing` 分类卡片：摘要、结构、语言、公式图表、验收 | P0-1、P1-3、P1-4 |
| `templates/cumcm/latex/**` 注释 | 修复不存在的路径（`lib/web/...`、`docs/WRITING_QUALITY.md`、`9Paper-writing`）；把与代码冲突的“3 行 vs 5 行”对齐；不先改版式 | P2-1、P1-4 |
| `lib/validators/prose_lint.py`（新建）或扩展 `skeleton_wording.py` | 实现规则 `WRITE-01..WRITE-16`（见 5.2） | P0-2、P0-3、P0-4、P1-1、P1-2、P1-3、P1-6 |
| `lib/gate/checks/u5_checks.py` | 注册 `prose_lint`，输出统一 JSON（check/status/issues/advisories） | P0-2 |
| `lib/gate/specs.py` | U5 `phase="write"` 增加新门禁项；U5 `verify` 增加必要项 | P0-2 |
| `lib/publication/checks.py` | `style_hints` 中硬规则升级为 issue；修正 `docs/WRITING_QUALITY.md` 引用；补“摘要字数/加粗上限”等提示 | P0-2、P1-2 |
| `core/orchestrator/gates.py:657-675` | Wave 2 提示词嵌入 rubric（见 5.3）；要求按 rule id 给 issue code；引用写作规范文件 | P0-1、P0-2 |
| `skills/u1_intake/SKILL.md:37` | 统一参考文献数量/语言配比口径；增加 AI 工具条目要求；明确期刊质量记录 | P1-6 |
| `templates/cumcm/latex/blocks/ai_statement.tex` 及生成处 | AI 说明补齐工具名称/版本、使用环节、关键交互、人工审核四项；必要时正文引用 AI 条目 | P1-6 |
| `tests/test_prose_lint.py`（新建） | 针对上述每条规则建 fixture，覆盖 PASS/FAIL/误报豁免；用三篇旧稿做回归（旧稿应出现预期问题列表） | 全部 |

### 5.2 `prose_lint` 规则表（建议）

| rule_id | 等级 | 判定 | 误报控制 |
| --- | --- | --- | --- |
| `WRITE-01` | FAIL | `equation` 环境内容（去 `\label`）末尾为 `, . ;` | 忽略 `cases` 内分支末尾的逗号？按规范公式整体末尾不加标点；只检查 `equation` 末尾 |
| `WRITE-02` | WARN | 公式前一句不是“定义/给出/表示为/满足”且不以 `：` 结尾 | 允许“……为”等句式白名单 |
| `WRITE-03` | WARN | 公式后 300 字符内无 `其中|式中|这里|此处` | 若公式无新符号（纯数值等式）可豁免 |
| `WRITE-04` | FAIL | 摘要正文段数 ≠ `n + 2`（中文赛；n = `5_problemN.tex` 个数），或首段/末段缺失 | 英文 `summary` 用单独规则（单页不强制 n+2） |
| `WRITE-05` | FAIL | 摘要出现 `$...$`、`\begin{equation}`、`\cite`、`\ref`、`\eqref` | 变量名仅允许文字/单位形式；按用户规范执行 |
| `WRITE-06` | FAIL >5 / WARN >3 | 摘要任一“针对问题N”段 `\ResultValue` 数量超上限 | 统计仅 `\ResultValue`；不把普通数字计入 |
| `WRITE-07` | FAIL | 摘要任一段 `\textbf` 超过 3 处（排除段首“针对问题N，”标签） | 允许核心方法名/关键数字/结论词三类；整句粗体直接 FAIL |
| `WRITE-08` | WARN/FAIL | 摘要每段中文字数超出建议区间（首段 100–130，逐问 140–170，末段 140–180，总 800–1000） | 按中文字符+数字/英文 token 双口径报告；WARN 为主，末段缺失 FAIL |
| `WRITE-09` | FAIL/WARN | 禁用空话/模板化短语命中：`效果良好|表现优异|较为理想|众所周知|不难发现|显而易见|具有重要意义|广泛的应用前景|由于时间有限|受条件限制|为了使得|首先.*其次.*最后|综上所述` | 学术固定搭配白名单；上下文人工复核接口 |
| `WRITE-10` | FAIL | 正文/图注/表题出现内部过程词（工作簿、模板列、表头、单元格、登记表、台账、工作流、pipeline、冻结结果、校验脚本、评审、工单、裁判、本轮、上次） | `A1_materials`、`AI 使用说明`、`references` 豁免 |
| `WRITE-11` | WARN | 正文出现“与实际求解器严格一致/与求解器一致”等实现性评价 | 仅特定短语 |
| `WRITE-12` | WARN | 纯指路句（整句仅“如图 X 所示/见表 X”，无论中文英文） | 已存在于 `style_hints`，改为进 issues；保留“尾部引用不算”的规则 |
| `WRITE-13` | WARN/FAIL | 每张图/表在正文被引用；引用句附近（前后 200 字符）不含数字/结论词/解读 → WARN；完全未引用 → FAIL | 支持 `\ref/\autoref/表 X/图 X` 两种写法 |
| `WRITE-14` | WARN | `2_analysis.tex` 每个“问题N的分析”子节出现 >2 个数字；或每问分析都只有同一句式（“难点在于…路线是…”） | 创新点小节允许数字；只检查问题N的分析 |
| `WRITE-15` | WARN | `3_assumptions.tex` 每问/每条假设在正文无 `\eqref/\ref/“假设N”` 引用；总条数不在 3–6；单条 CJK 超过 120 | 允许“如上所述”式引用？不自动判，交 Wave 2 |
| `WRITE-16` | WARN | 参考文献：中文赛缺 AI 工具条目；`\bibitem` 作者/年份/刊名缺失；中英文篇数偏离配置；正文 0 引用的章节（重述/分析/评价）提示 | 不禁止合理的全外文赛事；按 `profile.lang` 配置 |
| `WRITE-17` | WARN | 段落 CJK >550（现有 `_prose_rhythm_warnings`）；单句 CJK >120；同一文件段落开头同词（前 4 字）重复 ≥3 次 | 仅 warn，避免误伤长证明段落 |

> 现有 `check_skeleton.py` 里的 `_prose_rhythm_warnings` 已有“段落 >550 字/检验节缺图”两条，可保留并合入 `WRITE-17`；不要重复造两套。

### 5.3 裁判 rubric 设计

Wave 2 `style_compliance` 提示词从“泛泛评价学术语调”升级为结构化 rubric（放进提示词，确保裁判必定看到，不依赖裁判自己找文件）：

- 必查项（每项要求返回 `code` + `location` + `description` + `suggestion`）：
  1. 摘要：段数 `n+2`、每段方法/结果/结论三件套、末段检验/边界/意义/价值、无公式/图表/文献、数字不堆砌、加粗不整句；
  2. 各章：问题分析是否回答“难点/常规为何失效/结构性选择”；假设是否被正文引用；符号是否前后一致；检验/灵敏度是否有适用边界；
  3. 公式：引出句、说明段、符号定义、末尾标点；
  4. 图表：每图是否有带论点的引导与解释、图注是否为短名词短语、图表是否服务于论证；
  5. 语言：空话/套话/无证据形容词/工作流语言/第一人称滥用；
  6. 文献：与正文引用对应、真实可查、语言配比与 AI 工具条目符合赛事规范。
- 输出仍沿用现有 JSON 结构；问题 `code` 与 `WRITE-xx` 对齐，便于返修工单映射。
- Wave 1 保持公式数值/跨节一致检查，增加“摘要与正文逐项数值对照”的明确要求（目前已有笼统描述，但无对照表）。

### 5.4 验收方式（实施后）

1. **旧稿回归**：对 `26_a/26_b/26_c` 运行 `prose_lint`，应得到稳定、可解释的问题列表，至少命中：
   - `26_a`: `WRITE-01` 28 条、`WRITE-03` 约 27 条、`WRITE-04` 不触发（6 段正确但 `WRITE-08` 字数不足/末段过短）、`WRITE-06` 摘要 23 个值、`WRITE-09/14/16` 若干；
   - `26_b`: `WRITE-01` 36 条、`WRITE-04` 段数 4≠5、`WRITE-05` 摘要行内公式、`WRITE-06` 段 2 有 12 个值、`WRITE-07` 13 处粗体、`WRITE-16` 缺 AI 工具条目；
   - `26_c`: `WRITE-01` 21 条、`WRITE-04` 段数 5≠6、`WRITE-10` 工作簿/模板列/表头/单元格、`WRITE-11` 求解器评价、`WRITE-06` 摘要 17 个值、`WRITE-16` 缺 AI 工具条目。
   （以上数字来自本次审计，实施后应可复现。）
2. **单测**：每条规则至少 1 个正例、1 个反例、1 个豁免例；`WRITE-04` 覆盖 3/4/5 问；`WRITE-06/07` 上限边界；`WRITE-10` 覆盖 `A1_materials`/AI 说明豁免。
3. **端到端**：`pytest` 相关测试文件 + 对旧工作区跑 `python -m lib.gate run --unit U5`（实际入口以 `lib/gate/cli.py` 为准），确认不会因为新增检查导致已有测试大面积失败；必要时把新规则按阶段/配置开关接入，避免影响英文赛。
4. **提示词回归**：模拟 `_assemble_prompt(U5)` 输出，确认 `skills/_references/writing_craft.md` 与 `writing_guide.md` 都在 prompt 中（记录字节数/是否加载到 `skill_reference` 日志）。

### 5.5 实施优先级

- **P0（先做）**：`writing_craft.md` + U5 skill 写入规范 + `prose_lint` 的 `WRITE-01..07`（公式、摘要）+ Wave 2 rubric。
- **P1**：`WRITE-08..16`（语言、内部词、图表、假设、文献）+ `writing_guide.md` 扩充 + `style_hints` 升级。
- **P2**：模板注释死链修复、词表整理、验收报告、用户规范版式冲突逐项确认与模板改动。

---

## 6. 需要你确认的口径冲突（实施前）

以下不是“工作疏漏”，而是“你给的规范”与“本地模板/赛事配置”不一致，无法自动替你选：

1. **正文页数**：你的规范 ≤30 页；`templates/cumcm/profile.json:6` 是 25；`templates/cumcm/writing_guide.md:8` 说 20 页上下。按哪个作为硬门禁？建议：赛事官方上限为准，写作目标另设软目标（如 20 页），并在 `writing_craft.md` 写明。
2. **章节结构**：你的规范是“五章按需、六章主体四问、七章评价，检验并入各问/结果分析”；本地是“5 模型建立与求解 + 6 模型检验与分析 + 7 评价”。是否要改模板结构，还是写作规范只按本地模板骨架适配？
3. **摘要版式**：摘要页不编页码、题目四号、“摘  要”空格、关键词宋体正文、“图 1  图题”无冒号/悬挂缩进、公式末尾无标点——这些要求是只写进写作规范（内容层），还是要同时改 LaTeX 模板（版式层）？改模板会影响所有测试与历史版式，建议分两步，先内容层、后版式层。
4. **假设条数与文献数量**：你的规范“假设 ≤6 条、每条一句话”“文献 5–10 篇、中文优先、英文 2–4、AI 条目必进参考文献”与本地 `writing_guide`（假设 4–7、文献 8–12）冲突。建议按你的规范统一，但英文赛另行配置。
5. **摘要字数**：本地模板注释按 801 字排满一页；你的规范 800–1000 字。两者基本兼容，但若同时要求“每段 140–170 字”，需要同时把摘要页版式压到一页内，改动模板间距时需回归页数/溢出检查。

---

## 7. 参考包清理与隔离

- 实施时已把提炼出的规范改写成本项目自己的 `skills/_references/writing_craft.md` 与 `knowledge/writing/*.md`（不保留原文段落结构/措辞）。
- 参考技能包目录已删除；全仓库（排除 `.git` 对象）检索参考项目名 0 命中。
- 已检查 `git status`，没有把参考包任何文件带入提交。

---

## 8. 本次交付边界

- 本文件原先只作为审计与方案交付；后续已按方案实施：新增 `skills/_references/writing_craft.md`、`lib/validators/prose_lint.py`、`knowledge/writing/*.md`、`tests/test_prose_lint.py`，更新 U5/赛事指南/模板规则与 Wave 2  rubric，并删除参考技能包目录。
- 实施后已跑旧稿回归与相关测试（详见仓库测试与提交说明）；模板版式层的口径冲突（第 6 节）仍待确认后再改。

---

*文档结束*
