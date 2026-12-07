---
name: 11Cross-question-check
description: "跨子问题一致性审查。成稿后、评分标终审与 ⑭ 排版之前、15Verification 终验前，核对全局符号与命名、数据与窗口口径、结论是否自洽、引用结论是否一致、数值量级是否协调；输出 PASS/FAIL，FAIL 指明退回哪个子问题修复。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 跨子问题一致性审查

> 一致性核对口径可参考 `../_references/math_modeling_norms.md` 的符号/数据口径相关小节。
> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）、六·6.1（先落骨架再深挖）、六·6.2（裁决侧车自检）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。


本阶段是完整工作流的第 11 步，位于论文撰写（9Paper-writing）与数学论证门禁（10Math-proof-gate）之后、评分标终审（12Rubric-final）之前。排版（14Layout-and-format）排在内容判据之后：本关在排版之前判内容；⑫ 只做风味审查，不重做内容。排版只动版式、不改内容，所以驱动不会因此把本关拉回来重判 —— 被版式打磨过的内容判官会被标进 `state["layout_superseded"]`（面板上可见），需要时手动重跑该阶段。要害在于：每个子问题局部合理，合在一起可能互相矛盾（符号撞名、数据口径不一、前问结论被后问用错、时点/阈值跨问不一致）。本门禁在论文成稿后、评分标终审与 ⑭ 排版之前做一次全局一致性审查。

**⑮ 验收不再重做跨问数值一致性**：终件上发现同类问题只记「前序门禁漏检」，交回本关/⑨；
不要把 ⑮ 变回全量数值审查。数值本身错（不是口径/表述不一致）仍归 ⑤/④。

## 输入

- `reports/ANALYSIS_MODELING_REPORT.md`（建模与符号）
- `reports/RESULTS_REPORT.md`（各问结果与关键数值）
- `reports/ROBUSTNESS_REPORT.md`（各问稳健性）
- 全局符号表/数据说明（若有单独文件；否则以 ANALYSIS 报告里的符号表为准）

## 必须产出

在当前工作目录的 `reports/` 下创建 `CROSS_QUESTION_REVIEW.md`：

- 逐检查项的结论与证据
- 若 FAIL：明确"哪个子问题 × 哪个符号/口径/结论"需要改、退回哪个阶段（通常是 2Modeling-design 改符号/口径后重跑 4Coding-and-computation/6Robustness 对应问，或仅 9Paper-writing 措辞修正）
- 末尾整题结论：PASS（可进终验）/ FAIL（退回）

Web 裁决侧车（content-quality 启用时）：另写 `reports/CROSS_QUESTION_REVIEW.verdict.json`（v2；本阶段必查 ID 由驱动注入：`narrative_consistency`）。

> Z4（⑪–⑬）域内统一收口：
> `task_fidelity` 与 `comparison_validity` 已在 Z1 出口冻结闸及 ③/⑤ 门禁收口，⑪ 不再重审 Z1 题意或重算基准。
> ⑪ 专注**论文内跨问一致性**（摘要、正文、图注、表格、结论的数值与符号自洽）：
> - 表述/数字引述/口径不自洽 ⇒ 挂 `narrative_consistency` + `category: claim` ⇒ 交 Z4 域内 ⑬ `fix` 定点改写并回 ⑪ 复评；
> - 版式/排版类问题 ⇒ `category: presentation`（延后给 Z5 ⑭ `format`）；
> - 若确需改前序域（Z1/Z2/Z3）的模型/代码/数据时，不要写跨域返修 issue，而在 `advisories` 记 `prior_gate_miss: true`（`severity=hard` + `why_not_blocking`）；若写入实质 issue，驱动将拦截为 `prior_gate_miss_requires_human` 并转人工/只读仲裁，绝不自动回退前域。

结构、category 路由与锚点要求见 `docs/CONTENT_QUALITY.md`「问题分类与机器裁决」——跨问若暴露题意/模型层不一致（同一约束语义不同、随机过程口径漂移）→ 返修 `analysis`，不能只交给写作措辞。 报告末尾裁决行与 JSON `status` 必须一致；程序校验不通过一律 UNVERIFIED，重试或披露不构成放行。

## 问题契约的跨问核对

先跑 `python -m lib.problem_contract --root . --stage cross`，把机械结果并入 §1 覆盖表：

- 同一指标在不同问的单位、绝对/相对口径、精度是否与 `PROBLEM_CONTRACT.json` 的 `claims` 一致；
- 某问的交付窗口/全过程对应子问题是否在另一问被正确引用（`delivery` 的 `series`/`model_scope`）；
- 坐标表/图注的列义是否跨问混用（`coordinates`/`figures` 的 `system`、`mapping`）；
- 事件阈值/步长是否被后问改口径（`events` 的 `threshold`/`output_step`）。

`write` 目标的问题交 ⑬ 定点改；`code` 目标的结果/契约问题回 ④；不要用跨问“表述自洽”
掩盖两问实际用了不同口径。

另跑 `python -m lib.result_contract audit --rendered`：⑩/⑪ 可能改过 `paper/`，这里是
`paper/result-values.*` 与 `results/registry.json` 同步的最后一次内容门禁；旧了回 ⑨
重新 export。⑫ 已收成风味门禁，不再跑这一条。

## 检查项

1. 符号/命名冲突：不同子问题是否出现"同名不同义"或"同义不同名"；符号表中是否统一。全局涉及的概念（如达标阈值、风险分级、关键统计量）各问写法是否一致。
2. 数据与窗口口径一致：各问使用的数据子集、窗口/范围（如时间或空间范围）、缺失处理、单位是否一致；凡数字口径不同（如记录级 vs 个体级）是否在各问都被正确标注且不混淆。
3. 前问结论被后问正确引用：后问是否用对前问的结论/参数（如前序子问题的模型基线、相邻子问题的推荐时点是否互洽）；把前问结论当输入时有没有改口径。英文单问题模板（如 APMCM 默认一个 `model` 角色）按模型段与评价段的互洽核对，不硬套“问题二/三”。
4. 结论自洽：相邻子问题如果都在回答相近问题（如都是"最优时点"），结论之间是否矛盾（例如一问说不分组、另一问给了分组，必须有桥接解释；不准静默矛盾）。
5. 数值量级协调：不同问报告的同一指标量级是否一致；可疑跳变要标记。
6. 对"跨问复用结果"做反向抽查：若某问结论强依赖另一问的中间值，独立口算/复核该中间值是否成立。
7. 全称量词反例与图/表编号唯一性：核对摘要及各问正文中的全称声称（全部/所有/均优于）是否被自身结果表或图表中的局部项反例推翻；结合 `caption_inventory.py` 的 `duplicates` 与 `python -m lib.publication check` 核对图/表编号及 `\label` 全篇无重复；核对符号表单位与正文全篇一致（防表写 s、文写 h 等单位漂移）。

## 首轮全量、复评增量（硬规则）

> 复评若每次都「对当前盘面重审」，每轮还会新增一个扫描面，就永远收敛不了：
> ⑬ 把拿到的判词改完了，门禁又翻出**首轮没扫过**的既有 soft。
> **首轮必须一次扫完；复评只复核清单，不扫新面。**

### 首轮（没有上一轮 verdict，或上一轮不是「交 ⑬ 后回来的」）

必须**一次性扫完所有交付面**，并在 `CROSS_QUESTION_REVIEW.md` 的 §1 留下覆盖表：

| 交付面 | 必查内容 |
|---|---|
| `paper/sections/*.tex`、`paper/blocks/abstract.tex` 或英文模板的 `paper/blocks/summary.tex` | 符号/口径/结论/数值；所有正文图题 |
| `paper_appendix/sections/*.tex`（存在时；英文模板可无独立附录） | 同上；**所有 `\appfigure` 题注**（附录最容易漏） |
| 全部 `\paperfigure` / `\paperfigurepair` / `\paperfigurepairw` / `\paperfigurestack` / `\appfigure` | 题注 vs 图内文字 vs `figures/manifest.json` 的 `caption`/`claim` 三者口径 |
| `figures/manifest.json` | 每个图的 `caption`/`claim` 与正文/附录称法 |
| `paper/main.pdf`；存在 `paper_appendix/main.pdf` 时一并 | `pdftotext -enc UTF-8` 文本层：题注与正文两句话是否同时印在交付件里 |
| `results/*.json`、三份 reports | 跨问数值与口径 |

开工先跑机械清单（只枚举、不判真伪；判真伪仍是你的活）：

```text
python skills/11Cross-question-check/scripts/caption_inventory.py --root . > _tmp/caption_inventory.json
```

它会把正文/附录所有图题与 manifest caption 列全；**逐条过一遍**，覆盖表里写明
「题注 vs 图内文字 vs manifest」三处是否一致。首轮没扫完的面，复评轮**不许**补扫。

### 复评轮（上一轮 verdict 存在，且是 ⑬ 交接回来的）

只做两件事，**不扫新面、不新增检查族、不做第二轮全量审查**。
**复评轮不得再 spawn 独立跨问审查子 agent**（首轮才允许那 1 个）：主 agent 按清单 + diff
自己复核即可；重开面板会把同一批判词再审一遍，纯属浪费。

1. **逐条复核上一轮 `fix_required` 里的判词是否真的落实**：重跑上一轮探针、grep 旧串、
   读当前文件；关闭的从 `issues` 删除，没关闭的**沿用原 ID**留在 `issues`。
2. **看 ⑬ 的改动块有没有引入新矛盾**：对照 `reports/_REVISION_DIFF.md`、
   `reports/FIX_REPORT.json` 与 `tmp/*.before`；只有**由本轮 diff 直接引入**的新
   hard（数值/模型/实现）才算 `issues`。

复评轮**新发现**的问题按下面处置，不得扩大扫描面：

| 新发现 | 写到哪 | 拦不拦链 |
|---|---|---|
| soft / `claim`（措辞、口径、图注、表述不自洽） | `advisories` | 不拦 |
| hard（数值/模型/实现）且**由本轮 diff 直接引入** | `issues` | 拦 |
| hard 但属于首轮漏扫的既有项（不在 diff 里） | `advisories`，注明「首轮漏扫」 | 不拦 |

**soft/claim 不得写进 `issues`、不得判 FAIL**；只有上一轮清单里未关闭的项和本轮 diff
直接引入的 hard 才配拦链。这不是放水：首轮已经把该扫的面扫完了，复评轮再冒出来的
soft 是首轮漏扫的既有项，不是 ⑬ 修坏的。

> 同一问题复评时**必须沿用原 ID**；新问题才用新 ID。驱动按 ID 判「是不是上一轮的」——
> 改了 ID 会被当成新 soft 降级，等于把没关闭的问题静默放行。
>
> 如果复评时发现首轮漏了一整面：**不要**在这一轮补扫，记 `advisories` 并写明
> 「首轮漏扫：<面>」，交下一轮首轮全量。这是为了让环路有终点，不是放行缺陷。

## 执行方式

1. 先落骨架（§六·6.1）：开工第一步就写 `CROSS_QUESTION_REVIEW.md` 与 `.verdict.json`（`status=UNVERIFIED`、`issues: []`），**不要等查完再写**。子 agent + 复算极容易吃光整段时间；产物留到最后写，一旦跑到没气现场就是一片空白——驱动只报「阶段未成功完成：failed」，读不出任何结论。骨架是占位不是结论，每查完一项必须回填。
2. 通读各 reports，建立全局符号与口径表。
3. 逐检查项核对，记录证据行号。
4. **仅首轮**用 Agent 工具 spawn 一个独立审查子 agent 复核关键项（尤其结论自洽与数值协调）；
   复评轮跳过这一步（见上「复评轮」）。
5. 汇总定稿 `CROSS_QUESTION_REVIEW.md`。

> **不要自己造重算脚本去验证子 agent 的结论**——那是子 agent 的活，而且它会串行烧掉你在关键路径上的时间（报告只有你能写，你的复算有替代品）。抽查只验子 agent 给出的具体数字，用几分钟内跑得完的短脚本。

### 取证要批量、判词写作要按严重度分档（成本账）

先定位每问实际交给读者的主答案所在正文、表或图，对照已认证的同口径结果。表格或图可以独立承载答案，检查其题注、单位和范围能否定位对应结果。`result-values` 导出通过后，仍要看论文实际引用或手写的值；有前问依赖时，再抽查一条后问真正使用的参数或推荐值。

本阶段的成本主要来自反复起进程和反复写小脚本：结论没多出几条，时间却耗在冷启动上。

- 每次 `python.exe` 启动 + import fitz/pandas/matplotlib 都有固定启动开销；调用越多，纯启动成本越高。
- 每条判词各写一个 `.py`、各起一个进程 ⇒ 脚本目录爆炸、进程反复冷启动。

所以：

1. 一个阶段内只写一个批处理探针：`_tmp/cross_probe.py` 吃一份任务清单（要核哪些量、哪些文件），
   一次进程跑完全部机械核验，吐一份 JSON（`_tmp/cross_probe.json`）。报告与侧车里的每一个数
   都从这份 JSON 取 —— 不要一个数一条命令。需要中途加一条核验 ⇒ 改那个脚本再跑一次，
   不要新开一个 `.py`。（这与通用纪律 一·1.1 的"探针要复用"是同一件事，只是同阶段内也要复用。）
2. 纯读文件就能拿到的数（`results/*.json`、`reports/*.json`、`figures/manifest.json`、
   `pdftotext` 的文本层）一律直接读，不为它起进程。
3. 判词写作按严重度分档：
   - `hard`（会拦链、要回退上游）：写完整证伪链 —— 多路证据、给读数、给反解；
   - `soft` 与 `advisories`（不拦链）：只写一条最直接的证据（`文件:行` + 读数）与打算怎么改。
     侧车不是论文，堆字数不增信，只增生成时间。
4. 报告与侧车边查边回填（§六·6.1），但回填的是结论，不是草稿的反复重写 ——
   同一段话反复改三遍会明显拖长本阶段；改文件次数要计入成本账。

## 门禁动作

- PASS：标记后可进入 12Rubric-final（评分标终审）。终验时可引用本报告说明"全局一致，已核对"。
- FAIL：给修改清单退回对应子问题修复；修复后复跑本审查。

## 阶段边界

- 不重新建模、不重跑大规模实验；只做一致性与自洽性核对。
- 发现需要改模型/改口径的真问题时，退回对应阶段并写明，而不是在论文里粉饰。

### 动态交回规则（跨问审查发现疑似前序域硬矛盾时）
本审查属于 Z4（⑪–⑬）域：普通论文侧不一致直接交 ⑬ `fix` 定点修。仅当确证存在“必须改 Z1/Z2/Z3 建模/代码/数据才能消除的硬矛盾”时，优先在侧车 `advisories` 记 `prior_gate_miss: true`（`severity=hard` + `why_not_blocking`）；若确需停链交人工/只读仲裁，可创建 `reports/HANDBACK_REQUEST.md`：
```
target: <analysis | code | robustness | audit>   # 该矛盾所属的前序阶段（驱动将拦截跨域自动回退并转人工/仲裁）
reason: <哪问 × 什么矛盾，期望改法>
```
编排器会按五类域边界拦截跨域自动回退，并交给人工或只读仲裁决定。仅当矛盾属“论文措辞即可弥合”时不触发。
