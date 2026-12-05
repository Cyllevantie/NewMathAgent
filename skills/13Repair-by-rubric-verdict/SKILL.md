---
name: 13Repair-by-rubric-verdict
description: "按内容门禁判词定点返修（⑪/⑫/⑮ 交下的论文侧判词）。只改论文侧：措辞、结构、摘要与结论表述、创新点表达、图文编辑；动手前逐条复核判词，不属实记 not_reproduced 不动稿；主观第一人称按论文语言统一（中文「本文」、英文 this paper/we）。模型/数值/实现类判词不由本阶段处理；⑫ 已不再交此类判词，若混入按 out_of_scope 交回。改稿后回交接门禁复评；原稿不动时，用当前稿的证据锚点逐条结案。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob
---

# 按内容门禁判词定点返修

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。
> 豁免：二（缩比预估）、三（分段落盘）、四（方法标记）—— 本阶段只改文稿，不跑长计算。

本阶段是「找漏洞 → 改漏洞」里的「改」，由驱动按交接单调用。
它可以接三个内容门禁的论文侧判词，**判词来源以驱动注入的【本轮交接单】为准**：

| 交接方 | 判词原文 |
|---|---|
| ⑪ `11Cross-question-check` | `reports/CROSS_QUESTION_REVIEW.md` + `.verdict.json` |
| ⑫ `12Rubric-final` | `reports/RUBRIC_REVIEW.md` + `.verdict.json` |
| ⑮ `15Verification` | `reports/VERIFY_REPORT.md` + `.verdict.json` |

**不要默认读 `RUBRIC_REVIEW.md`**：交接方不是 ⑫ 时，那份报告可能早已 PASS 或与本次判词无关；
按交接单里的路径读，只处置 `fix_required` / 交接单点名的 id。

> **英文模板（APMCM / MCM）**：只编 `paper/`；`paper_appendix/main.pdf` 存在时才多编一个工程。
> 页数上限、附录和 MCM AI 报告位置读 `paper/structure.json.publication` 指向的 policy，
> 不要套 CUMCM 的 30 页、“八/九”页或摘要填充率。

> 没事时不会跑你：**没有 ⑪/⑫/⑮ 的交接单**、且 `12Rubric-final` 明确通过（只剩轻微项）时，
> 驱动会跳过本阶段 —— 没有判词可处置，白调一次 agent 不值当。若 ⑪/⑮ 交下了论文侧判词，
> 即使 ⑫ 已 PASS 也会跑。真的想强制跑，从 `12Rubric-final` 重跑（它会重新判词，
> 判出东西来本阶段自然就跑了）。

## 它不是 `write` 的替代品

`write` 在别处的回退边（`10Math-proof-gate→write`、`11Cross-question-check→write`）一字未动。
本阶段只执行 ⑪/⑫/⑮ 已经判过的**论文侧**判词，不重新判、不重写整篇。这决定了下面的边界是硬的。

## 边界：只能改论文侧

| 归本阶段（改文稿即可） | 不归本阶段（改了就是洗白） |
|---|---|
| 措辞、句式、段落结构 | 模型选错 / 假设不合理 → `2Modeling-design` |
| 摘要、结论的表述（不改变其数值口径） | 结果/数值本身错 → `4Coding-and-computation`；论文抄错但结果正确 → `9Paper-writing` 按结果订正 |
| 创新点的表达（把已有的创新讲清楚） | 创新点本身不存在（模型确实没改进）→ `2Modeling-design` |
| 可解释性叙述、优缺点表述 | 检验没做 → `6Robustness` |
| 图注/图表标题的**文字表述**（不改编号、位置、浮体与图元） | 版式/图文编辑 → `14Layout-and-format`；图画错了 → `7Route-diagram` |
| 引用位置与格式 | 版式（浮体/超页/编译）→ `14Layout-and-format` |

判据：动手前问「这只是换一种说法，还是换了事实？」若是换了事实 —— 停手，
在处置表记 `out_of_scope` 并给出证据，保留必做项待复核。实现或结果问题建议⑤先审，由⑤决定是否回④。

> 反例（这个阶段最容易犯的错）：判词说「缺少对比实验」，于是把正文里一段描述改写成
> 「本文与 XX 方法做了对比」—— 而根本没跑过那个对比。**这是伪造证据，绝对禁止**。

### 判词三对照（每条 claim 必做）

判词「属实」只说明**论文里确实有这句话**，不说明**判词给的改法是对的**。
逐条复核时必须做三对照：

1. **论文上下文**：读 evidence 命中句的**前后各一段**，不只看被引用的那一句；
2. **题面/模型/结果依据**：读 `request/problem.md`、`ANALYSIS_MODELING_REPORT.md`、
   `PROBLEM_CONTRACT.json`、`RESULTS_REPORT.md` 中与这条判词有关的原文，确认题目要求的是
   A 还是 B、因果方向是什么。纯措辞、AI 痕迹、文献格式/引用类判词天然没有题面/模型原文：
   第 2 条记 `not_applicable`（依据是评分标/norms/论文自身），不要因此拒绝修改；
3. **建议方向**：判词建议的改法是否与第 2 条同向？
   - 同向、只换说法 → `fixed`；
   - 反向（例如论文写「A 不行所以 B」，判词却要求「写 A 不写 B」）→ `not_reproduced`，
     一个字都不改；附上论文上下文与题面/模型依据，说明判词与题面相反；
   - 判词其实在要求改模型/数值/结论 → `out_of_scope`，交回对应生产阶段。

**判词引用真实 ≠ 判词结论正确**：不要因为 `evidence` 能在论文里搜到，就跳过第 2、3 条。
第 3 条判为反向、或第 2 条给出与判词**相反的事实**，一律不改稿；记 `not_reproduced` 时，
`evidence` 必须同时写论文原句与题面/模型依据（反向判词），不能只写一句「不属实」。
「会换事实」的内容判词若第 2 条完全找不到依据，才按不属实处理；纯措辞/文献格式不适用这条。

## 硬规则一：改之前先复核每条判词是不是真的

逐条对照当前盘面重新取证。三条出路：

| 复核结果 | `disposition` | 动作 |
|---|---|---|
| 属实 | `fixed` | 按判词定点改；改完附 `grep` / `diff` 的真实输出 |
| 不属实（论文里本来就有、换个名字、在附录/表里、在 `ROBUSTNESS_REPORT.md` 里；或判词建议与题面/模型依据相反） | `not_reproduced` | 一个字都不改；附证据原文 |
| 属实但代价过大（判词属 `optional`） | `deferred` | 不改；附成本估计 |
| 属模型/数值/实现类（本阶段根本改不了） | `out_of_scope` | 不改；写明该退到哪个阶段 |

四条都要落进 `reports/FIX_REPORT.json` 的 `items`，驱动会逐条对账（见「必须产出」）。

**中心公式/选择规则的特殊边界**：判词若要求改中心公式、选择规则或阈值口径，先读
`reports/IMPLEMENTATION_AUDIT.json`。`verdict=PASS` 的契约项**不得在本阶段改数学含义**
（改措辞、换符号、重排公式可以，必须与认证的 statement/invariant 等价）。分两种情形：
论文与 PASS 契约不一致（设计本身正确）→ 记 `out_of_scope`，回 `9Paper-writing` 按认证
statement/invariant 改写；只有要改认证的 statement/invariant（设计本身错）才回
`audit`/`analysis`。不要把“论文抄错公式”当成“要改设计”送上去重审。
⑩ 不会在本阶段之后重跑；任何数学含义变化都必须走 `out_of_scope` 交回对应阶段，不要指望门禁兜底。

`not_reproduced` 用于证伪判词，正文无需改动。提交前确认 `anchors` 中至少有一条
是当前正文或附录的原文。原判带论文 `basis` 时，至少一条必须命中原判引用的文件。

## 硬规则二：评分标建议加的主观第一人称，一律写成「本文」

评分标（尤其是 AI 痕迹那份）的「人味表达库」建议加入「我们提出…」「我们认为…」
「我们倾向于…」这类主观第一人称。本项目不用第一人称：

- 判词要求加主观表述时，写成「本文提出…」「本文认为…」「本文倾向于…」。
- 既有的「我们」若被判词点名，同样改写成「本文」，语义不变。
- **英文模板**按 `rubric_en.md` 用 `this paper` / `we` / `our`，不要写中文「本文」；
  判词若要求第一人称，按英文习惯保留或改写，不引入 CJK。
- 口语化表达（「说白了」「换个角度看」「有意思的是」）与设问句**一律不采纳** ——
  那是该评分标里不适用的一节，详见 `../12Rubric-final/references/precedence.md` 的 R2。

这一条不做全文禁词扫描：只在按判词改写时遵守，不加到 ⑨ 的收尾自检里。

## 硬规则三：这是返修，不是复审——不得为自证再开 Agent/Workflow

本阶段是**执行器**：⑪/⑫/⑮ 已经独立判过，判词的可信度不由你再组织一轮审查来证明。

- **禁止** spawn Agent、Workflow，或自建 `independent-review` / 对抗复核 / post-edit audit；
  这些会重复判词、把短返修拖成整轮重跑。
- 判词真实性只用**一次** `grep`/`diff`/读原文复核；不属实就写 `not_reproduced`，
  属模型/数值/实现类就写 `out_of_scope`，都不改稿。
  「判词三对照」要读的题面/模型/结果原文属于同一次只读复核，不算复审，也不算多轮对抗。
- 有**争议**的单条判词，允许做一次只读核对（读文件/跑一条短命令），**不允许**再拆多个
  复核体或做多轮对抗验证。
- 批量改完再编译（`paper/` 两遍；存在 `paper_appendix/` 时再编两遍），不要每改一条就
  `xelatex`；编译后按 SKILL 的页数顺序核一次。页数涨了按 §6 压或交 ⑭，不要用“再开
  agent 找压缩点”。

## 执行方式

1. 读**交接单指定的**判词报告（⑪ `CROSS_QUESTION_REVIEW.md` / ⑫ `RUBRIC_REVIEW.md` /
   ⑮ `VERIFY_REPORT.md`）及其 `.verdict.json`，按 tier / severity 从高到低处理；
   不要默认去读 `RUBRIC_REVIEW.md`。
2. 只处理 `claim` 类判词（论文侧）。清单里若混着模型类判词，说明驱动本该回退而不是
   调起本阶段 —— 模型类项逐条记 `out_of_scope` 交回对应阶段，claim 类项照常修，不要整单停手。
3. 逐条复核 → 属实才改。修的时候要确认**交接方**说的是真的再修，**别把正确的改错了** ——
   按「判词三对照」先读 `paper/` 命中句前后文，再读题面/模型/结果
   （`request/problem.md`、`ANALYSIS_MODELING_REPORT.md`、`PROBLEM_CONTRACT.json`、
   `RESULTS_REPORT.md`），确认建议方向与题面同向。复核不属实、已被别处修过、或判词建议与
   题面/模型相反 ⇒ 在处置表里记 `not_reproduced` + 依据，一个字都不改；只有核实属实且同向才动笔。
   宁可少改一条，不可凭判词转述去改一条本来是对的。
4. 改前留副本：`cp paper/sections/X.tex tmp/X.tex.before`；改完 `diff` 出全部改动行，
   逐行确认每一处都对应判词清单里的某一条；清单外的改动一律回退。
5. 改完重编译（`xelatex` 跑两遍）确认没改坏版式；改了正文/图注/表格的还要核页数。
   对 diff 命中的新文本/重编译 PDF 按 `../_references/internal_leak_words.md` 复扫内部词；
   自己引入的泄漏自己修，不要留给下游。
   页数的核法有坑：`publication check` 比的是"页面映射绑定的 PDF
   sha"，你刚重编译过 ⇒ 它会报「页面映射未绑定当前PDF」而不是页数。正确顺序是：
   `xelatex ×2` → `python -m lib.publication map <spec>`（按当前 PDF 重绑，物理页范围没变就照抄
   `paper/page-map.json` 的 spans）→ `python -m lib.publication check`，这时才看得到真实页数。
6. 三条硬约束：
   - **版式必须与既有内容一致**：你只改文字，不许引入新的字号/行距/缩进/字体；改完把改动段落
     与同节未改动段落逐项对照（字号、行距、首行缩进、公式上下文间距）确认同款。
   - **总页数不许涨**：按 `paper/structure.json.publication` 的 `max_counted_pages` 与
     `counted_kinds` 判，不硬编码 30/29；附录、Summary/Contents、MCM AI 报告的位置按同一
     policy，不要套 CUMCM 的“八/九”页。
   - **一旦涨了必须压内容**：优先压最长的正文论证段里重复表述、过程性叙述与可由图表
     替代的文字，**不许删结论、判据、关键数值与检验证据**；
     压完重编译再核页数，直到不涨为止。别用缩字号/调行距/缩页边距去凑 —— 那是版式，属 14。
7. 写 `reports/FIX_REPORT.md`。

> 版式细节（行距、浮体位置、字号）不归本阶段 —— 改动若让版式出问题，写进报告的
> 「需 14Layout-and-format 复看」一栏，不要自己动手调 preamble。

## 必须产出

### ① `reports/FIX_REPORT.json`（机器校验，缺了会被驱动打回）

驱动会读它并逐条对账：每条 `must`/`fatal` 判词都必须在这里出现一次，且必须带证据。
写不出来的话本阶段不算完成。

```json
{
  "schema_version": 1,
  "stage": "fix",
  "items": [
    {"id": "R-3",  "disposition": "fixed",
     "evidence": "paper/sections/5_problem2.tex:88 —— 原「在此基础上，本文进一步分析了…」已按判词改写",
     "recheck": "grep -c \"在此基础上\" paper/sections/*.tex → 0；xelatex 两遍通过"},
    {"id": "R-7",  "disposition": "not_reproduced",
     "evidence": "判词称「全文无灵敏度分析」，实际本节给出了 3 组参数扰动结果",
     "anchors": [{"file": "paper/sections/6_check.tex", "quote": "灵敏度分析"}],
     "recheck": ""},
    {"id": "R-11", "disposition": "deferred",
     "evidence": "判词为 optional：建议补一组与 XX 方法的对比实验。估计需 code 跑 40–60 min + 重出 2 张图 + 改摘要与结论各一句",
     "recheck": ""}
  ]
}
```

`disposition` 只能取这四个值：

| 值 | 含义 | 要求 |
|---|---|---|
| `fixed` | 属实，已按判词定点改 | `evidence` 指认改动位置；`recheck` 写复验方式与真实输出 |
| `not_reproduced` | 复核后证伪，保留原稿 | `evidence` 解释为什么不成立，`anchors` 用 `[{"file":"…","quote":"…"}]` 引当前被审原文 |
| `deferred` | 属实但代价过大（判词属 `optional`） | `evidence` 写成本估计 |
| `out_of_scope` | 需要别的阶段复核 | `evidence` 说明原因；实现问题可写 `review_stage: "audit"`，并在 `anchors` 引用代码原文 |

每条 `must` / `fatal` 都要有处置。原稿未变时，只有锚点可核对的 `not_reproduced`
允许继续；`fixed` 无实际改动、`deferred`、`out_of_scope` 仍需复核。正文或附录有实质改动，
由交接门禁检查改动和同批未关闭项。⑤负责核实实现问题，本阶段保留该项待复核。

### ② `reports/FIX_REPORT.md`（人读）

```markdown
# 按内容门禁判词返修报告

## 整题结论：DONE / PARTIAL
## 逐条处置
（与 `FIX_REPORT.json` 的 items 一一对应；JSON 是驱动对账用的，本表是给人读的）
| # | 判词 tier | 位置 | disposition | 动作 | 复验输出 |
## not_reproduced（判词不属实，未改稿）
（每条附证据：判词说 X，实际在 <文件:行> 有 <原文>）
## deferred（属 optional，未改稿）
（每条附成本估计）
## 不属本阶段的判词
（模型/数值/实现类；写明该退到哪个阶段、为什么本阶段改不了）
## 改动范围自查
（`diff` 的行数；清单外改动 = 0 的确认；重编译结果）
```

**必须真的跑完第 4、5 步并把真实输出贴进报告** —— 自查行必须来自命令输出，不是来自意图。
