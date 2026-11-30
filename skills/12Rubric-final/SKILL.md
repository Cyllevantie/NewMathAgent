---
name: 12Rubric-final
description: "评分标终审（成稿之后、13Repair-by-rubric-verdict 之前）。CUMCM 用模型适配性 15 维、AI 痕迹 10 维、2026 国赛 AI 合规红线 25 条与论文自查 16 维；APMCM/MCM 用 rubric_en。产出「严重 / 中等 / 轻微」三级判词、内部评分与优势短板。只审不改；每条判词先证伪再报；轻微项只给成本估计不返修。"
allowed-tools: PowerShell, Read, Write, Grep, Glob, Agent, WebSearch, WebFetch
---

# 评分标终审

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）、六·6.1（先落骨架再深挖）、六·6.2（裁决侧车自检）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。
> 豁免：二（缩比预估）、三（分段落盘）、四（方法标记）—— 本阶段不跑长计算，只读稿与报告。

> **英文模板（APMCM / MCM）读 `references/rubric_en.md`**：本文件的 15 维/16 维/国赛 25 条红线
> 是 CUMCM 口径，不要用「不要目录、30 页、摘要填充率、国赛 AI 红线」去判英文稿。
> 英文 rubric 已落地，报告开头写明使用的 `rubric_en.md`；不要再用“未使用国赛评分标”的临时口径。
> 英文模板的内部四轴仍按 15/25/25/35 计分，但各轴定义以 `rubric_en.md` 为准。

本阶段位于 11Cross-question-check 之后、13Repair-by-rubric-verdict 之前
（链路：… → 9Paper-writing → 10Math-proof-gate → 11Cross-question-check → 12Rubric-final
→ 13Repair-by-rubric-verdict → 14Layout-and-format → 15Verification → 16Web-demo）。
内容判据排在 ⑭排版（一次 ~2h）之前定稿，所以下表的 ⑭/⑮ 两项
在跑的这一刻还没跑、报告还不存在 —— 见下表的分流说明。
它是整链唯一的评委视角打分关，
也有一条正向出路（与 ⑪/⑮ 共用同一个执行器）：判词里属于论文侧的（措辞/摘要/结论表述）
交给紧随其后的 `13Repair-by-rubric-verdict` 就地改写，不回写整篇论文。

## 评分标与优先级仲裁

CUMCM 四份评分标全文在 `references/` 下（已按本项目口径改写，不是原样照抄）；
APMCM/MCM 用 `references/rubric_en.md`：

| 文件 | 来源 | 维度 |
|---|---|---|
| `references/rubric_official.md` | 全维度自查提示词 V1.3 的项目适用版 | 16 维，内部参考权重 15/25/25/35 |
| `references/rubric_adaptation.md` | 模型适配性检查 V2.3 | 15 维，模型层适配性（论文呈现见 `rubric_paper_adaptation`） |
| `references/rubric_trace.md` | AI 痕迹检测 V5.0 | 10 维，AI 生成痕迹 |
| `references/rubric_redline.md` | 2026 国赛 AI 全自动自查表 | 6 维 25 条合规红线 |
| `references/rubric_en.md` | APMCM / MCM 英文模板专用 | 8 维，按模板 publication/submission 判 |

**读它们之前先读 `references/precedence.md`** —— 那里写了优先级仲裁（用户要求 > 仓库
`config/`+`docs/`+模板的现行口径 > 评分标原文）和一份已核实的冲突清单。
CUMCM 评分标的冲突按前两级执行，并在报告里记一条 `precedence_override`。
英文模板只读 `rubric_en.md`；`precedence.md` 的 CUMCM 冲突清单不对英文稿生效，
英文报告也不写 `precedence_override`（那些口径不是被覆盖，而是不进入英文评分标）。

## 阶段边界

| 做 | 不做 |
|---|---|
| 逐维度打分，定位问题到具体页/节/句 | 不改论文任何一个字（→ 13Repair-by-rubric-verdict） |
| 每条判词先证伪再报（见下） | 不重跑已有阶段（引用它们的报告结论，不重做） |
| 分级：严重 / 中等 / 轻微，轻微项给成本估计 | 不把成稿硬错误留给 `15Verification`：本关必须先查完 |
| 出内部综合评价、优势短板与致命问题结论 | 不重算任何数值（只按 `results/` 与成稿对账） |
| **成稿硬错误扫描**：文本质量/结构/图表引用/数值一致/数学论证措辞/参考文献真实性（见下节） | 不替代 ⑭/⑮ 的版式、编译与逐页视觉 |

本阶段与其他阶段的分工（防重复报）：下列检查已有归属 ⇒ 不重做。
但「归属」分两种，别一律当成"别人已经查过、我不用管"：

① 归属在已经跑过的前置阶段 ⇒ 只读它的报告结论，不重做：

| 检查项 | 归属 |
|---|---|
| 检验是否真的做了（误差/灵敏度/稳健性） | `6Robustness` 的报告 |
| 图的产出（画错/缺图/与内容不符） | `8Figure-gate` 的 `FIGURE_REVIEW_REPORT.md` |
| 题意契约 | `2Modeling-design` 的 `ANALYSIS_MODELING_REPORT.md` |
| 模型与实现一致 | `5Result-credibility-audit` 的 `IMPLEMENTATION_AUDIT.json`（只读其 verdict/evidence，不重做 ⑤ 审计） |

**② 归属在排在 ⑫ 之后的阶段 ⇒ 它们的报告此刻还不存在，不许拿"归它管"当挡箭牌放过去**：
纯版式/编号/浮动照判，判词按 `presentation` 延后给 ⑭；编译/页数也留给 ⑭/⑮。
但**数值一致、图表引用、参考文献真实性在本关就判完**（见下节），不要写成"留给 ⑮"。
驱动会把延后的 `presentation` 判词投递给 ⑭（见 `lib/web/content_quality.py::_rubric_route`）。

| 检查项 | 它什么时候跑 |
|---|---|
| 页数口径、PDF 大小、A4、全局格式统一、编译、逐页视觉 | ⑭ + ⑮（在你之后；`python -m lib.publication check`） |

**数值与结果一致、图表引用、参考文献真实性不是 ⑮ 的活**：⑮ 只做终件确认，不重做内容审查。
这三类在本关就要查完（见下节「成稿硬错误扫描」），判词按 `rubric_evidence` / `rubric_trace` /
`rubric_redline` 走本关现有的 category 路由（claim→13、presentation→14 延后、diagram→7、
experiment→6 等）。⑮ 若在终件上再发现同类问题，只记「前序门禁漏检」，不把它变回内容返修口。

本阶段实查的无主面：AI 使用痕迹、第一人称用词、匿名合规、
摘要字数与关键词数、假设条数、图表标题是否点明对象/对比（不是泛泛的「结果」）、引用模式、数据小数位与误差范围、
创新真伪、网红模型、可解释性、多基线对比、推广性、优缺点诚实性、优势短板、致命问题。

## 成稿硬错误扫描（从 ⑮ 前移）

这一节查的是**硬错误**，不是评分：占位符/内部泄漏/断链/数值冲突/引用缺失/公式措辞脱节
等硬错误命中即至少 `must`，影响主结论/合规的判 `fatal`；可读性小项（章节偏短、caption 偏长、
文献偏少）按 §3 走 `optional` 并给成本估计。它必须在 ⑭ 排版之前做完 —— ⑭ 之后只剩版式
与终件确认，内容问题再暴露就已经晚了。
下列六节就是完整判据（原 `15Verification` 的 Step 1/2/3/4/4b/5/6 已前移到这里）。
执行时可先跑 `bash skills/15Verification/scripts/writing_check.sh --help` 看参数，再按当前
工作区传 `--paper-dir`/`--main`/`--references`/`--figures-dir`/`--results-file`；脚本仍住原处，
只做文本扫描，不编译 PDF。

```bash
set -o pipefail
mkdir -p _tmp
bash skills/15Verification/scripts/writing_check.sh \
  --paper-dir "$PAPER_DIR" --main "$MAIN_FILE" --sections-dir "$SECTIONS_DIR" \
  --references "$REFERENCES_FILE" --figures-dir "$FIGURES_DIR" \
  --results-file "$RESULTS_FILE" --problem-analysis "$PROBLEM_ANALYSIS_FILE" \
  --all-results "$ALL_RESULTS_FILE" | tee _tmp/writing_check.log
```

主 agent 必须在 spawn `rubric-content` 前跑完这条命令并检查退出码（`set -o pipefail` 会
把脚本的 FAIL 传出来）；`rubric-content` 只读 `_tmp/writing_check.log`，不依赖一份没生成的日志。

### 1. 文本质量与泄漏

- 占位符：`TODO`、`PLACEHOLDER`、`待补充`、`待续写`、`示例数据`。
- 内部工作流文件名/临时目录名/代码目录名/结果 JSON 路径；对当前 `paper/main.pdf`（⑭ 之前的
  成稿 PDF）用 `pdftotext` 复扫 `../_references/internal_leak_words.md` 的 deny 词
  （阶段代号、内部用例标签、版本口径串、内部路径）。
- 过多列表式写作；段落反复以「如图/由图/图 X 展示了」开头；图表后无解释、公式后无变量含义。
- LaTeX 命令泄漏字面：`arraybackslash`、`\hline`、`\\`、裸 `&`、`\ref`/宏名出现在正文文本中。
- 程度词-数据一致性：「完整链/全覆盖/无空档/有利/最优/全局最优/显著」与对应数据/图表对照；
  带时间空档却称「完整遮蔽链」、称「有利组合」但结果为负向、称「全局最优」实为 best-known 等。
- 公式质量：正文/公式用到的符号必须都在符号表；符号表条目须在正文用到；多处大数只差末 1–2 位
  必须回查笔误；**凡正文给出指标定义式，必须按该式复算表中至少一个数字**。
- 英文模板：Summary 首页 ≤1 页；全文/正文页数按 `paper/structure.json.publication`；MCM 的
  AI 报告在 25 页外且不计页；论文正文/表格/图注不得出现 CJK；跑
  `python -m lib.paper_content check --root .` 与 `python lib/web/check_skeleton.py`。
- **路由**：文本质量/结构/引用内容用 `category=claim`（→ ⑬ 定点改写）；纯版式/编号/浮动用
  `category=presentation`（→ ⑭ 延后处理，本关放行留痕）；图本身画错用 `category=diagram`（→ ⑦）；
  数值本身错用 `validation`（→ ④）。不要用 `presentation` 装文本/结构问题，那会被延后到 ⑭，
  而 ⑭ 无权改文字。

### 2. 章节结构与标题顺序

- `main.tex` 的 `\input`/`\include` 数量与实际正文结构匹配；章节顺序符合文件前缀；
  每个 section 有对应标题；章节文件不缺失、不重复引用、未被引用。
- 题目不是三问时，按 `ANALYSIS_MODELING_REPORT.md` 的子问题数量核对，不强行要求三段问题章节。

### 3. 图表与正文匹配

- 图表目录中的 PDF 是否在正文被引用；`\includegraphics{}` 引用的图片是否存在；`\caption{}` 是否存在。
- 数据图是否放在对应结果/分析章节，非数据流程图是否放在方法/总体思路章节；连续图表之间是否有解释文字。
- caption 是否过长、过泛或与图意不一致；图表编号、正文引用和章节语义是否一致。
- 某章节过短或明显不均衡、参考文献偏少、图表后解释文字不足 → 记 `rubric_trace` 的
  `must`（影响可读性）或 `optional`（纯润色，给成本估计，不拦链）。
- **图本身画错/缺图/图数据不符** → `category=diagram`，回 ⑦（⑧ 的早场已查；这里只抓论文侧漏网的）。

### 4. 数学论证措辞-内容一致性

对 `main.tex`、`paper-structure.tex`、`blocks/*.tex` 与 `sections/*.tex` 逐文件扫标签/强声称词：
`定理|命题|引理|推论|性质|证明|证明了|严格相同|严格一致|正交|一阶无偏|无偏|恒成立|已证`
（英文模板另扫 `(?i)(Theorem|Proposition|Lemma|Corollary|Proof|we prove|proved|exact(ly)?|holds identically|orthogonal|unbiased|follows analytically|can be derived)`）。
每个命中检查同小节内是否有等式级推导块（`equation`/`align` 或成块 `\[…\]`）；仅靠合成谱自检/拟合数值/
图表/自然语言叙述 → 硬错误（C 类豁免沿用 ⑩：纯定义/直接代入/复述题面不判）。摘要同样扫一遍。
**⑩ 已经做深度审计；本节只做成稿闭合复查，不替代 ⑩ 的独立复推。**

### 5. 数值与结果一致性

- 论文关键数值必须来自当前工作流的结果记录或结果 JSON；目标函数值、误差指标、排名、权重、阈值、
  灵敏度结果不得与结果记录冲突。
- 定义式必须按式复算至少一个表内数字并记录结果；不符即硬错误。
- **本关是结果契约与问题契约的最后一个内容检查点**（结果契约自动、问题契约手动）：驱动在 ⑫ 的机械地板跑
  `result_report(rendered=True)`（paper/result-values.* 与 registry 同步）；问题契约由本关
  手动跑 `python -m lib.problem_contract --root . --stage verify`，把坐标/事件/交付/claim/
  物理/图语义的 hard 发现并入本节，soft 记 advisory。⑮ 不再跑这两项。
- 数值不一致通常是 `must`（category `validation` → ④，或文本抄错时 `claim` → ⑬）；
  只有「全文没有任何模型检验」才判 `fatal`（`rubric_evidence` 的 fatal 会去 ⑥ 补检验）。
- 若结果本身错（不是论文抄错）→ 归 ⑤/④，不在本关改数字。

### 6. 参考文献与模板

- 参考文献文件存在；`\cite{}` 能对应到真实条目；正文引用与 References 逐条对应。
- 非经典、非网址、非标准/规范类条目做 Crossref 抽查（每条 1 次请求）；命中且题名/期刊/年份一致
  记「已核验 DOI」；解析不到记「待人工核验」，不要凭「标题像定制」自动删；无网络整项跳过并注明。
  引用真实性问题挂 `rubric_trace` + `category=claim`（→ ⑬ 定点改引用），**不要**挂
  `rubric_redline` 的 fatal 形态 —— 那条 fatal 会被反推成 validation→④ 重算，改不了文献表。
- 中文论文 caption/表题/摘要语言保持中文；英文论文保持英文；模板入口保留必要封面/摘要/编号/页眉页脚。
- 模板结构与版式问题（页数、字号、浮动、编译）→ `presentation`，延后给 ⑭；不要在 ⑫ 改版式。

### 7. 交付预检（清单/末页表/声明文件/物理三维 QA）

- 驱动的机械地板在 ⑫ 跑交付预检的**内容组**：提交清单 / 清单声明文件 / 必交件 /
  末页清单表（→ ⑨）、物理三维图 QA（→ ⑦）；`demo.html` 是 ⑯ 的时序缺件，不判。
- 缺件先判性质：清单写错/漏登记 → ⑨ 修清单；清单无误、确认是上游该产而没产 →
  不代造文件，交回对应生产阶段，并在清单里保留声明。
- 图件副本 / 附录 PDF 的 A4/大小归 ⑭，⑫ 不判（驱动也不在 ⑫ 接这两组）。

## 执行方式（拆维度，别堆在一个上下文里）

开工第一步：先落骨架（§六·6.1）——写 `RUBRIC_REVIEW.md` 与 `.verdict.json`
（`status=UNVERIFIED`、`issues: []`），**不要等打完分再写**。子 agent 极容易吃光整段时间；
产物留到最后写，一旦跑到没气现场就是一片空白 —— 驱动只报「阶段未成功完成：failed」，
读不出任何结论，本阶段那六条必查 ID（adaptation / paper-adaptation / originality /
evidence / trace / redline）也就一条都拿不到。骨架是占位不是结论，每回来一个维度必须回填、
并把该维度的必查 ID 一并写进侧车。

照 `3Modeling-review-gate` 与 `10Math-proof-gate` 的既有做法 —— 审查维度堆在一起会互相稀释。
**仅首轮**用 Agent 工具 spawn **4 个独立子 agent**，各写各的结论，本会话只做汇总、分级与写报告：

| 子 agent | 读哪几份 | 判分口径 |
|---|---|---|
| `rubric-model` | `rubric_adaptation` + `rubric_official` 的维度四/五/六/七/八/九/十/十四 | 假设的合理性 15 + 建模的创造性 25；IDs: `rubric_adaptation` / `rubric_originality` / `rubric_evidence` |
| `rubric-wording` | `rubric_trace` + `rubric_official` 的维度一/二/三/十一/十二/十三/十五 | 文字表述的清晰性 35；IDs: `rubric_paper_adaptation` / `rubric_trace` |
| `rubric-content` | `_tmp/writing_check.log` + 全文 + 题面/模型/结果依据 | 成稿硬错误扫描（文本质量/泄漏/结构/图表引用/数学措辞/参考文献）；**不打分**；IDs: `rubric_paper_adaptation` / `rubric_trace` / `rubric_evidence` |
| `rubric-redline` | `rubric_redline`（25 条） | 合规红线：合格 / 存在问题 / 待核实；ID: `rubric_redline` |

这四路是**审查维度标签**；`config/agents.json` 没有同名角色时用 general-purpose，
并把该行的职责/ID 作为 prompt（不要退回旧的三路）。4 个：三个评分 lens + 一个独立的
成稿硬错误扫描。扫描与评分分开——同一个 lens 又要读全稿打分、又要逐项查硬错误，
两头都会浅。扫描只在首轮跑；复评轮不重新找新问题。
结果的正确性 25 分由 `rubric-model` 与 `rubric-wording` 的实证部分共同支撑。

**中文四路 lens 都必须先读 `references/precedence.md`，再读依据文件**：`request/problem.md`、
`ANALYSIS_MODELING_REPORT.md`、`PROBLEM_CONTRACT.json`、`RESULTS_REPORT.md`。
英文四路读 `references/rubric_en.md` 与本节，不套 precedence 的 R1–R17。
判词不是「像评分标」就够了，必须能回答「题目/模型/结果要求的是什么」。
`precedence.md` 的「判词三对照 / AI 痕迹只改表达」对所有 lens 生效；
`rubric-wording` / `rubric-content` 的 AI 痕迹判词只许改表达，见下节。

「成稿硬错误扫描」由 `rubric-content` 独立跑，不占评分 lens：文本质量/结构/图表引用/
参考文献归它；数值与结果一致仍由 `rubric-model` 复核，主 agent 按 issue id 与文件:行去重。
图本身画错记 `category=diagram`，交 ⑦（不在这里重画）。

`rubric_adaptation` 只判**模型本身**是否适配题意（假设是否物理合理、是否被模型实际使用）；
论文里题意重述、假设写法、符号表、单位说明没写清/写矛盾，挂 `rubric_paper_adaptation`，
由 `rubric-wording` 汇总。后者是论文侧问题，不要把模型缺陷记成它，也不要把论文呈现问题记成模型缺陷。

英文模板改用 `rubric_en.md` 的三 lens：`rubric-en-model`（假设/模型/结果/验证）、
`rubric-en-writing`（Summary/英文/图表/引用/论文侧题意假设符号）、
`rubric-en-compliance`（页数/匿名/AI/交付）；另加同一路 `rubric-content` 做成稿硬错误扫描，
不重打分。
必查 ID：`rubric_adaptation` / `rubric_paper_adaptation` / `rubric_originality` /
`rubric_evidence` / `rubric_trace` / `rubric_redline`。

每个子 agent 只输出它那一维的「结论 + 证据（文件:行/页）+ 判词」，禁止越界评其它维度。

### 复评轮（第 2+ 轮）：不重开评分面板

驱动把 ⑬ 的返修改完交回 ⑫ 时，会注入「上一轮点名 / 尚未关闭的判词 id」与上一版判词摘要；
`reports/_REVISION_DIFF.md` **若存在**（仅当该轮带提示重跑）再对照 —— 正向交接
（⑫→⑬→⑫）不保证生成它，不要因为找不到这份文件就退回全量重扫。这一轮**不是首评**：

- **本阶段由单 agent 完成三项评分**，不重打整份评分标；不复开 `rubric-content` 的
  成稿硬错误扫描（首轮已扫完，复评只扫增量）；
- 只逐条复核 `fix_required` 里的判词是否关闭，并对照 diff 看有没有**由本轮改动直接引入**
  的新矛盾；上一轮未点名的维度**沿用上一轮分数与结论**，在报告里写「沿用第 N 轮」；
- 仍要给出**完整 status**（`PASS` / `NEEDS_FIX` / `UNVERIFIED`）与判词清单，清单内 hard
  未关闭照旧 `NEEDS_FIX`；清单外的新 soft/claim 只进 `advisories`，不拦链；
- 同一问题必须沿用原 ID。首轮没扫完的面不在复评轮补扫（记 `advisories`，下一轮首轮全量）。
- `reports/FIX_REPORT.json` 里 `disposition=not_reproduced` 的判词：先复核 ⑬ 的反证；
  反证成立就**撤销原判词**（不写进新一轮 `issues`），不能因为「论文没改」就原样再报。
  这正是防「判词本身错了，下一轮又拿同一句错判词去逼 ⑬ 改」的回路。

> 依据：`skills/_references/stage_discipline.md` 十一「首轮全量、复评增量」；
> 驱动侧 `_rubric_recheck_hint` 只在这类复评轮注入，首轮不会出现。

**不要自己造重算脚本去验证子 agent 的结论**——那是子 agent 的活，而且它会串行烧掉你在
关键路径上的时间（门禁里只有报告不可替代，你的复算有替代品）。抽查只验子 agent 给出的
具体数字，用几分钟内跑得完的短脚本。

## 先证伪再报（硬性动作，不是建议）

**每一条 `fatal` / `must` 判词在判 failed 之前，必须先走一遍反驳**。至少回答：

1. 论文里是不是已经有了？（换了个名字？写在附录里？在表格里？在图注里？）
2. 是不是在 `ROBUSTNESS_REPORT.md` / `ANALYSIS_MODELING_REPORT.md` 里做了但没写进正文？
3. 是不是评分标的过时口径（对照 `references/precedence.md` 的冲突清单）？

反驳不掉的才算数。**反驳不掉的必须附证据锚点**：`content_quality._evidence()` 的格式
（引用项目内文本文件的原文），不能只写「第 5 节」这种位置描述；也不能引用
`RUBRIC_REVIEW.md` / `.verdict.json` 自身（判词自证，机器会判 `verdict_malformed`）。

> 反例（真实教训的类型）：判「全文无灵敏度分析」，而附录 B 有一整节 —— 这类误报会让
> `13Repair-by-rubric-verdict` 去改本来正确的地方。**宁可不报，也不要报一条证伪不掉的**。

## 判词纪律：AI 痕迹只改表达，判词必须三对照

### AI 痕迹（`rubric_trace`）只判表达，不判内容

`rubric_trace` 的判词只能改措辞、句式、段落组织、过渡与口语化表达；
**不得改**：题目里的取舍（例如「A 不行所以 B」不能改成「写 A 不写 B」）、因果方向、
A/B 选项、数值、公式、模型逻辑、结论、声称强度（不得为了「像人」把确定性结论改成
「可能/似乎」）。`references/rubric_trace.md` 附录 C 的
「只改表达方式，不改内容；数据、公式、结论、逻辑都不能改」是硬边界。

如果审查者确实认为题目的取舍/逻辑写错了：

- 改挂 `rubric_evidence` / `rubric_adaptation` / `rubric_paper_adaptation`，
  `category` 用 `validation` / `constraint_model` / `task_interpretation`；
- 必须引用题面/模型/结果的依据，交回生产阶段；
- **不能**写成 `claim` 让 ⑬ 去改 —— 那会把「内容错误」洗成「措辞问题」。

### 三对照（每条 `fatal` / `must` 必做）

在「先证伪」之后，再对每条 `fatal`/`must` 做三对照：

1. **论文原句**：issue 的 evidence 必须逐字引到当前论文；
2. **题面/模型/结果依据**：引用 `request/problem.md`、`ANALYSIS_MODELING_REPORT.md`、
   `PROBLEM_CONTRACT.json` 或 `RESULTS_REPORT.md` 的原文，说明题目要求的是什么；
3. **改动性质**：这条建议是「只换说法」还是「换事实」？
   - 只换说法 → `claim` / `presentation`，可按现有路由；
   - 换事实（改取舍、因果、数值、模型、结论）→ 不是 ⑫ 的 claim 判词，
     按上一条改挂对应检查项和生产阶段，**不得写进 `fix` 让 ⑬ 照改**。

**会换事实的内容判词没有第 2 条依据的 `fatal`/`must` 不许报**；可降类最多降为 `optional`
并写成本估计。模型/数据/实现类不能靠降 `optional` 绕过（会被反洗白升回 `must`）：
必须补依据，或改挂对应生产阶段。
纯措辞 / AI 痕迹 / 文献格式类可用评分标、norms 或论文自身作第 2 条依据（记 `not_applicable`），
不要因为题面/模型里没有对应原文就把合法判词降掉。
第 1、2 条依据都要写进 issue 的 **`basis`**（锚点列表：
`[{"file": "request/problem.md", "quote": "原文"}]`，机器会逐条核 quote 是否存在）
与 `evidence`（论文原句），不要只写在报告散文里 —— ⑬ 是按交接的判词/侧车处置的。
**⑫ 的 `fatal`/`must` 不带 `basis` 会被 `content_quality.enforce` 判 `verdict_malformed`**；
只有最终 `tier=optional` 可以省（模型/数据/实现类会被反洗白升回 `must`，仍需 `basis`）。判词 `fix` 写「要求」，不要写整句成品；更不要写与题面依据
相反的要求。

## 分级与去向

每条判词带 `tier`：

| tier | 判据 | 去向 |
|---|---|---|
| `fatal` | 致命问题一票否决：摘要严重不合格 / 题意、假设、符号整节缺失 / 完全无创新（且无任何模型特点或关键处理）/ 排版混乱图表粗糙 / 全文无检验 | 不可降级；报告标红 |
| `must` | 严重 + 一般 | 走 category 路由 → `fix`（论文侧）或生产阶段（模型侧） |
| `optional` | 轻微/可选（「加个对比会更好」这类） | 不进返修；报告里列明，**必须附成本估计** |

**`optional` 项必须写清「要动哪个阶段、大概多久」** —— 判据是「值不值得为它多跑一轮」，
不是「它对不对」。例如「补一组对比实验」→ 估 `code` 要跑多久、要不要重出图、
会不会连锁改摘要与结论。

这段话要落进裁决 JSON 的 `cost` 字段（字符串），驱动会把它显示在黄灯面板的
「轻微建议」一块里。不填的话面板只显示判词本身，用户就没法判断值不值得。

**模型/数据/实现类判词不许标 `optional`**：`content_quality.enforce` 会把它们强制升回
`must`。理由：一份「模型不适配本题」不该被一句「影响不大」降级成建议。

## 内部评分与优势短板

按假设与题意 15 / 建模创造性 25 / 结果与验证 25 / 表述与合规 35 给内部综合得分，
列出各项证据与未验证范围。英文模板的四轴定义见 `rubric_en.md`，Summary 计入表述与合规轴。
这些是内部参考权重，未经官方分值核验与获奖样本校准；不将自评分、问题数量或增分换算成奖项、排名或获奖概率。
说明已验证的优势、影响主结论的短板与修改优先级；与获奖论文比较时只比较有证据的具体做法。
**每个维度/每个分数的理由必须至少引用一条具体依据**（论文句、题面、模型或结果）；
没有依据的维度写「未验证」，不得凭印象或评分标话术给分。
存在 `fatal` 项时内部评价判「不合格」，列清根因与修复条件。

## 必须产出

1. `reports/RUBRIC_REVIEW.md`：

```markdown
# 评分标终审报告

## 使用评分标
（CUMCM 四份；或 `references/rubric_en.md`（APMCM / MCM））

## 整题结论：PASS / NEEDS_FIX
## 综合得分
（四大项各得几分、总分；注明内部参考、未验证范围；与上一版对比若有）
## 优势与核心短板
（已验证优势、证据、核心短板与修改优先级；有 fatal 项则内部评价为「不合格」）
## 致命问题一票否决
（逐条列 fatal；无则写「无」）
## 判词清单
| # | tier | category | 位置(页/节) | 判词 | 证据(原文摘录) | 依据(basis，文件:行+原文) | 证伪尝试与结论 | 成本估计(optional 必填) |
|---|---|---|---|---|---|---|---|---|
## 成稿硬错误扫描
（逐项：文本质量/结构/图表引用/数值一致/数学论证措辞/参考文献真实性；每项写 PASS/FAIL + 证据 +
对应判词 id；这一节是 ⑭ 之前的内容收口，不能留空）
## 各维度评价
| 维度 | 结论（合格/存在问题/严重问题） | 理由 | 建议 |
|---|---|---|---|
## 已改口径（precedence_override）
（评分标原文与仓库口径冲突、按仓库执行的每一条）
## 未处理项
（为何不在本阶段处理；属 optional 的写成本）
```

2. `reports/RUBRIC_REVIEW.verdict.json`（v2 侧车）。本阶段必查 ID 由驱动注入：
`rubric_adaptation` / `rubric_paper_adaptation` / `rubric_originality` / `rubric_evidence` /
`rubric_trace` / `rubric_redline`。
结构、category 路由与锚点要求见 `docs/CONTENT_QUALITY.md`。
每条 issue 除通用字段外多一个 `tier`（`fatal` / `must` / `optional`），
只对 `claim` / `presentation` / `diagram` / `report_wording` 四类认 `optional`
（`report_wording` 仅作报告层 advisory），其余类别填了也会被升回 `must`。

报告末尾裁决行与 JSON `status` 必须一致。

## 阶段边界与动态交回

本阶段只审不改，判词主要通过裁决侧车路由（论文侧 → `13Repair-by-rubric-verdict`，
模型侧 → 各自的生产阶段），由用户经黄灯面板决定。唯一例外：交付内容组确认「上游该产而没产」
时，可写 `HANDBACK_REQUEST.md` 交回对应生产阶段（见第 7 节），其余不写。
运行中若发现某个阶段的报告本身不可信（例如 `VERIFY_REPORT.md` 声称 PASS 但盘上明显对不上），
照实写进报告并判该判词为 `fatal`，不要在本阶段自行修。
