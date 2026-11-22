---
name: 10Math-proof-gate
description: "论文数学论证门禁（回退 9Paper-writing；实现/设计根因回 code/analysis）。只审论文文本：定理/命题/证明或“证明了/无偏/正交/恒成立”类声称须有逐行推导、前提声明与余项上界；公式/措辞须与 ⑤ 认证的设计/代码一致，仿真/图表不得充当证明。独立复推并找反例；判词 APPROVED/REVISE_HARD/REVISE_SOFT；只审不改 paper。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch
---

# 数学论证门禁（对成稿论文的深度审计）

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）、六·6.1（先落骨架再深挖）、六·6.2（裁决侧车自检）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

## 定位与边界

本阶段是 9Paper-writing 之后、11Cross-question-check 之前的门禁（链路：write → mathproof → cross → rubric → fix → format → verify → demo；内容判据排在 `14Layout-and-format` 之前）。**它不再负责“代码实现是否等于公式”**：

| 问题 | 谁判 | 产物 |
|---|---|---|
| 代码实现 == 建模报告的中心公式/选择规则？ | **⑤ 结果可信度审计**（独立复推，比 ⑩ 早一整条 ⑥⑦⑧⑨） | `IMPLEMENTATION_CONTRACT.json` / `IMPLEMENTATION_EVIDENCE.json`（④）+ `IMPLEMENTATION_AUDIT.json`（⑤） |
| 论文公式/措辞 == ⑤ 已认证的设计/代码？ | **⑩ 本阶段** | `MATH_PROOF_REPORT.md` 的契约对照表 + 判定 |
| 论文的推导/前提/余项/结论范围是否成立？ | **⑩ 本阶段**（独立复推/找反例） | `MATH_PROOF_REPORT.md` 的断言清单/修改清单 |
| 论文措辞是否过强、该降级/补推导？ | **⑩ 判、⑨ 改** | `NEED_REPAIR` / `NEED_PROOF` / `NEED_DOWNGRADE` |

上游 3Modeling-review-gate/review-math 审的是建模报告（代码之前），管不到 9Paper-writing 才写出来的成稿措辞；⑤ 审的是代码 vs 设计，管不到论文写法。本阶段补的正是**成稿论文**这一段。⑩ 若发现论文公式与 ⑤ 认证的代码/设计不一致，那是“⑨ 写错了”，回 `write`；只有设计本身错才回 `analysis`。

- 只审不改：本阶段**绝不修改 paper/** 任何文件。发现缺陷 = 在 `MATH_PROOF_REPORT.md` 写 REVISE + 逐条修改清单，退回 9Paper-writing 由 write 补推导或降级措辞。
- **不重做代码实现审计**：不逐函数读 `code/` 找 bug，不重复 ⑤ 的 OT 恒等式/Top-3 最小性/λ 空间探针。若 ⑤ 认证缺失/FAIL/指纹过期，按 Step 0 回 `audit`/`code`，不要自己补做一遍代码审计再放行。
- **题型无关，绝不制造证明**：只对确实以"定理/命题/引理/证明/性质"命名或做了强解析声称的对象介入；论文里没有这类对象（纯数据/评价/启发式题）→ 直接 APPROVED。**禁止**主动把普通结论升级成命题来"显得有数学"。
- 允许的四种处置：每一条目 = `OK`（有推导、前提显式、独立复核通过）／`NEED_PROOF`（推导缺失或不足 → 回 write 补）／`NEED_REPAIR`（内核正确但字面过强/前提不足 → 回 write 把该条改写为带修正项与完整前提的精确命题，保留命题框架，如把"严格过原点"改成"落在 $m=H/d$ 的 $O(|\varepsilon_k|)$ 邻域，$\varepsilon_k=-\bar\varphi/\pi+\delta_k/\pi$，数值界见…"；这是大多数"看似为假"的半解析断言的默认处置）／`NEED_DOWNGRADE`（数学内核确无可挽救 → 才降级为"数值观测/经验断言"，属末位选项，报告中必须写明"为何无法修复为精确命题"）。

## 输入

- `paper/main.tex` + `paper/sections/*.tex`：只读源码，逐字审查。
- `reports/RESULT_AUDIT_REPORT.md`、`reports/RESULTS_REPORT.md`：确认真实结论表述，防止门禁要求"证明不存在的东西"。
- `reports/IMPLEMENTATION_CONTRACT.json`：④ 的中心公式/选择规则契约（⑩ 用它逐条对照论文）。
- `reports/IMPLEMENTATION_AUDIT.json`：⑤ 的独立复核结论（**认证来源**；不是 ④ 的自证）。
- `reports/IMPLEMENTATION_EVIDENCE.json`：④ 的代码锚点/探针/自检证据；只在需要核对“论文写的代码入口”时作旁证。
- 若需数值交叉探测，可读 `code/` 与 `code/outputs/*.json`（只读，不改、不重算）。**但不要重新做 ⑤ 的实现审计**；只在“论文公式与认证代码具体差在哪”时做最小定位。

## 工作流

### Step 0：审计范围（第 2+ 轮增量，省时省 token）

- 先落骨架（§六·6.1）：开工第一步就写 `MATH_PROOF_REPORT.md` 与 `.verdict.json`（`status=UNVERIFIED`、`issues: []`），**不要等逐条判完再写**。
  骨架的报告末尾「整题门禁裁决」那一行写 `（待填）` —— **不要写 `APPROVED`/`REVISE_HARD`/`REVISE_SOFT` 里的任何一个**（驱动只认状态词、不认"（占位）"那样的小注 ⇒ 与 `UNVERIFIED` 侧车撞成"裁决冲突"⇒ 整链停机）。本阶段的独立复推子 agent + 数值探测极容易吃光整段时间；产物留到最后写，一旦跑到没气现场就是一片空白——驱动只报「阶段未成功完成：failed」，读不出任何结论。骨架是占位不是结论，每判完一批条目必须回填，`## 整题门禁裁决：…` 判词行只有在全部条目真的判过之后才能定型。
- **先验实现认证（⑤ 的活，不在本阶段重做）**：跑
  `python lib/web/check_implementation_contract.py --stage mathproof`（只验 ⑤ 的契约/证据/审计；
  此时本阶段自己的报告还没写，不能用 `--stage mathproof-final`）。
  - 认证缺失/FAIL/指纹过期：**不要**继续审受影响公式的推导；在 `MATH_PROOF_REPORT.md` 写
    `REVISE_HARD` 并把它作为待返修项，写明“⑤ 认证未过，⑩ 不给论文背书”。
    机器路由由驱动的实现保真地板处理（缺失→`audit`，FAIL/过期→`code`/`analysis`）；
    侧车 issue 按实质分类：认证过期/实现错 `category=implementation`（→code），
    设计错 `category=task_interpretation`（→analysis）。不要自造一个 `target: audit` 类别
    ——`content_quality` 的反推表没有它，会被改写或判格式错。
  - 认证 PASS：把每个 `contract id` 写进下面的契约对照表，再进入论文文本审计。
- 首轮：全文盘点（Step 1）+ 全部条目判定；**只有找不到上一轮报告/快照时才走首轮**。
- 第 2+ 轮（能找到上一轮报告与 paper 快照即可；**不要求报告还在 `reports/`**）：
  回退到 ⑨ 时 `reports/MATH_PROOF_REPORT.md` 会被移进 cache，别因此误判成首轮。
  先找基线（默认产物根是 `产物/`；用户改过产物路径就换成对应根）：

  ```bash
  ls -dt 产物/cache/*/论文撰写/paper 2>/dev/null | head -1
  ls -dt reports/MATH_PROOF_REPORT.md \
         产物/cache/*/数学论证门禁/MATH_PROOF_REPORT.md \
         runtime/quality/feedback/*/*/MATH_PROOF_REPORT.md 2>/dev/null | head -1
  ```

  用 `<快照>/paper` 与 `paper/`、`<快照>/paper_appendix` 与 `paper_appendix/` 做 diff；
  先列出改动文件/行，再决定范围。
  - 改动面小（各文件 < ~60%）→ 只重审 (a) 上轮全部 flagged 条目所在小节（**必须逐条复查**，防"改了却没改对"）+ (b) diff 命中行；其余已 OK 条目**直接沿用上轮结论与探针结果**，不再逐条重推，也不再重跑全套 19 条契约/28 条断言/6 路复核。
  - 改动面大 / 无快照 → 回到全文。
- 数值交叉探测**写成 `_tmp/*.py` 再跑**（避免内联 `python -c` 的引号/编码反复语法错）；scratch 一律放 `_tmp/`，**不留在项目根**。
- 探针保留与复用按 `../_references/stage_discipline.md` §1.1；第 2+ 轮只重跑上一轮为
  diff 命中行 / 上轮 flagged 条目写的探针，未变条目直接引用上轮输出。复用探针不跳过复核：
  探针重跑结果与正文对不上时，以正文为准并记为 NEED_REPAIR。
- **复核体数量**：只对 diff/flag 命中项起独立复核体，**本轮总数 ≤2**；不要为未变条目新起
  Workflow/6 路复核。发现新问题时先落盘再停，不要用“等所有复核体回来”拖到超时。
- **这条是所有阶段的通用纪律**，完整版见 `../_references/stage_discipline.md` 的「1.1 探针与中间工具」。

### Step 1：盘点数学对象（措辞清单）

用 Grep 对 `paper/**`（`.tex`）扫以下两类信号，产出断言清单：

- 标签词：`定理|命题|引理|推论|性质|证明|证毕`
- 强解析声称（常在摘要/引言/结论句里，未带标签但等价于命题）：`证明了|已证|严格相同|严格一致|恒成立|精确成立|正交|一阶无偏|无偏|可由.*推出|由.*(解析|恒等|对称)可得`

对每个命中记录：文件/行/原句。误报不纳入（如"得到证明支持""经验上成立""数值上一致"），但要警惕摘要宣称证明而正文无推导的脱节点。

### Step 1b：实现契约对照（论文 vs ⑤ 已认证的代码/设计）

对 `IMPLEMENTATION_CONTRACT.json` 的每一项，在论文里找到对应公式/规则，填一张表：

| 契约 id | 论文位置（文件:行/式号） | 论文公式/措辞（逐字摘录） | ⑤ 认证（PASS/FAIL/未提及） | 论文 == 设计/代码？ | 判定 |
|---|---|---|---|---|---|

判定规则：

- 论文公式与 `IMPLEMENTATION_AUDIT` 认证的设计/代码**代数等价** → 对应到断言清单，按 Step 2–3 审推导；
- 论文写了一个**不同**的公式/规则（哪怕“看起来更合理”）→ `NEED_REPAIR`，回 `write` 按契约/认证代码改写；不要回 `code`；
- 论文根本没提某条中心公式，而后文结论依赖它 → `NEED_PROOF`/`NEED_REPAIR`，在修改清单里指出该补在哪；
- 若论文公式与契约的差异其实来自**建模报告本身写错/含糊**（⑤ 若已判 `target=analysis`），回 `analysis`；⑩ 不替 ② 改设计；
- 论文只做了数值观测却写成“定理/证明/恒成立” → 按 Step 2 的假定理路径处理。

这一表是 ⑩ 与 ⑤ 的分界：**⑤ 判“代码有没有实现设计”，⑩ 判“论文有没有把设计/代码写对、证明有没有写”**。

### Step 2：逐条判定（对照"证明-措辞契约"）

对清单中每条 A 类（带标签命题）与 B 类（无标签但等价强声称），读其上下文小节，检查：

1. 推导存在：该断言下方（同小节、引用的式之前/后）是否有等式级推导（LaTeX `equation/align/\[…\]` 或行内/块级 `$…$`），足以从前提/定义推出该结论？"自然语言叙述 + 图/表/合成谱/仿真" 不算推导。
2. 前提显式：推导依赖的条件（如实反射系数分支、慢变、无相位跳变、整周期、均匀加权、常数系数）是否被写出来？推导里用到的每个"显然成立"是否真的成立？
3. 理想化余项：若结论依赖整周期积分正交/均匀加权/全谱平均这类理想化，是否给出了理想化不成立时的一致余项上界（量级即可）或数值上界？没有 = NEED_PROOF（补余项）或 NEED_DOWNGRADE（把"恒等于零/严格无偏"改成"有界且可忽略"）。
4. **数值不得冒充**：若该条的全部"证据"只有合成谱自检/拟合数值/图表 → 判 NEED_PROOF（这类结论往往 3–10 行符号推导就能补，正文却没有）。
5. 修复优先于降级：先独立复推并找反例，不预设内核正确。能在实际成立的前提下补全推导、修正项与余项界 → NEED_REPAIR，列出应满足的精确命题与依据；否则收窄范围或 NEED_DOWNGRADE，并说明原因。收窄后的条件不能代替实际问题未满足的条件，后续推论须同步核对。
6. 连续对象与离散采样：按 `skills/_references/math_modeling_norms.md` 的「标量采样证书」核对全域覆盖、同量纲误差界及安全裕度。证据只覆盖采样点时，要求收窄声明；缺少连续误差依据时，只支持数值稠密核验，不认证连续命题。

C 类（纯定义/直接代入即得/复述题面）不判，跳过，避免为琐碎断言制造推导。

### Step 3：独立复推（数学推理验证的论文级执行）

对每条 判定为"形式上像有推导" 的断言（防止"推导存在但推导是假的"——这正是假定理红线要防的），为每条派生一个子 Agent 做独立复核：不引用原推导，独立重推该结论，或主动找反例；能指出"第几步不成立 / 少前提 / 反例在此"才算发现问题。**复推对象是论文里的数学推导，不是重做 ⑤ 的代码实现审计**；若需要确认代码入口，只按 ⑤ 的 `code_anchor` 做最小定位，不重新推导整个实现。子 Agent 结论：
- `支持`：在实际声明的前提或等价前提下独立复推成立 → 该条 OK。复推使用更强前提时，先证明实际前提蕴含复推前提；不能证明时，只支持收窄后的命题，原声明仍需 NEED_REPAIR。
- `反例/缺前提`：给出反例或指出缺口 → 若只是字面过强/前提不足而内核正确 → NEED_REPAIR（修改清单附修正命题原文）；若内核也错 → NEED_DOWNGRADE（附为何不可修复）。

派生规则：一次最多并行 3 条；每条给足上下文（引用原文公式与该小节路径）；子 Agent 只读 paper 源码。

### Step 4：聚合与写出报告

汇总每条处置 → 写出 `reports/MATH_PROOF_REPORT.md`：

```markdown
# 数学论证门禁报告

## 整题门禁裁决：APPROVED        ← 三值之一（文件末尾整行，供编排器锚定）：APPROVED / REVISE_HARD / REVISE_SOFT
## 门禁结论
（一句话：全部标签命题均带可复核推导与前提/余项；或列出 N 条缺陷 → REVISE）

## 扫描范围
（main.tex；小节清单；断言清单总数，标签类/强声称类/跳过类各多少）

## 实现契约对照（论文 vs ⑤ 认证）
| 契约 id | 论文位置 | 论文公式/措辞 | ⑤ 认证 | 论文 == 设计/代码？ | 判定 |
|---|---|---|---|---|---|

（每个 `IMPLEMENTATION_CONTRACT.json` 的 id 必须出现一次；未在论文出现的写“未提及/不依赖”，
并说明后文是否依赖它。认证缺失/FAIL/指纹过期时，本节只写“未认证”，并整题 REVISE/UNVERIFIED。）

## 断言清单
| # | 位置(文件:行) | 原句摘录 | 类型 | 推导? | 前提显式? | 余项界? | 独立复推 | 处置 |
|---|--------------|---------|------|-------|----------|--------|---------|------|

## 修改清单（仅当 REVISE_HARD/SOFT 时）
对每条 NEED_PROOF / NEED_REPAIR / NEED_DOWNGRADE 给出具体到小节的修改指令：
- NEED_PROOF：该补哪几行推导（要点式，如"对 R_A(Φ) 求导令 =0 → 与 R_2 同解；附 ∫cos2Φ sinΦ=0 及有限窗余项"）
- NEED_REPAIR：直接给出可逐字采纳的替换句/式（含修正项、前提、余项界）——write 必须逐字采纳，禁止意译
  - **替换句先自证**：若替换句引入原句没有的新事实/数量/范围（如"满秩""n=500""44/44 格"），
    必须先用探针验证该句本身；未验证就不得把它写成"可逐字采纳"的替换句，改判 NEED_PROOF
    或把句子限定到已验证范围。反例：要求 ⑨ 写“最终生成每风格 500 条已满秩”，复核时却发现只有部分风格达到 —— 这是先给错句、再自己推翻。
- NEED_DOWNGRADE：降级后的建议措辞（原句 → 改写句），并写明"为何无法修复"
- 明确回 9Paper-writing 处理；本阶段不改 paper

## 未纳入项
（误报/跳过的 C 类及原因；无标签命题时的说明）
```

判词分级与输出：最终判词必须是文件末尾的 `## 整题门禁裁决：APPROVED` / `REVISE_HARD` / `REVISE_SOFT`（可再有空行），不要用"不追加…""无 REVISE"这类否定句当判词——编排器按这一行锚定。
- `APPROVED`：全部条目 OK（或无介入对象）。
- `REVISE_HARD`：清单含真错误（内部矛盾 / 假陈述 / 独立复推给出数值反例 / 斜率系数符号方向写反等硬伤）——不自动重试也不自动降级，直接转黄灯挂起等人工，**不得降级放行**。
- `REVISE_SOFT`：仅措辞级（字面过强 / 缺前提或余项 / 可披露的过强归因）——挂起后在面板上选「接受并披露」即可放行，并自动记入 `_KNOWN_WRITING_RESIDUALS.md`。
- 一条 HARD 顶掉全部 SOFT：清单里只要含任何真错误条目，判词必须为 `REVISE_HARD`；只有纯措辞条目才可判 `REVISE_SOFT`。REVISE 时**必须**给出修改清单，禁止只写"不合格"。

Web 裁决侧车（content-quality 启用时）：另写 `reports/MATH_PROOF_REPORT.verdict.json`（v2；本阶段必查 ID 由驱动注入：proof_validity/proof_applicability/optimality/narrative_consistency）。结构、category 路由与锚点要求见 `docs/CONTENT_QUALITY.md`「问题分类与机器裁决」——逐条列「前提→⑤ 认证的模型/代码证据→推导有效步骤→结论适用范围」；**抽象命题/未完成求解不得给最优性背书**。职责拆分后的路由：
- `proof_validity`（论文推导本身不成立）→ `category=proof` → `write`；
- `proof_applicability`（论文写的前提/公式与 ⑤ 认证的设计/代码不一致）→ `write`（⑨ 改写）；若根因是**设计本身错/含糊**，改挂 `task_fidelity` + `analysis`；
- ⑤ 认证缺失/FAIL/指纹过期 → 不要在本阶段自己重做代码审计；机器路由由实现保真地板处理
  （缺失→`audit`，FAIL/过期→`code`/`analysis`），侧车按实质 `category=implementation`
  （→code）或 `task_interpretation`（→analysis）。不要自造 `target: audit` 类别。
报告末尾裁决行与 JSON `status` 必须一致；程序校验不通过一律 UNVERIFIED，重试或披露不构成放行。

## 自检

- [ ] 每条处置都写了依据（在哪一行、缺什么），不是笼统"证明不规范"。
- [ ] 没有把"合成谱/数值/图表"当作证明放行过任何一条。
- [ ] 没有修改 `paper/` 下任何文件；没有发明/升级任何命题。
- [ ] **没有重做 ⑤ 的代码实现审计**；`IMPLEMENTATION_CONTRACT.json` 的每个 id 都在「实现契约对照」表里出现一次。
- [ ] ⑤ 认证缺失/FAIL/指纹过期时，没有给受影响公式的证明背书；报告写清根因在 ⑤/④，
      侧车没有自造 `target: audit` 类别（机器路由由实现保真地板处理）。
- [ ] 论文公式与 ⑤ 认证不一致时判 NEED_REPAIR → `write`，没有误判成 `code`；只有设计本身错才回 `analysis`。
- [ ] 无标签命题的题：报告写 APPROVED 且注明"未发现需门禁介入的数学对象"，不强行造证明。
- [ ] 报告末尾有且仅有一条 `## 整题门禁裁决：…` 判词行（三值之一）。
- [ ] 清单含任何"内部矛盾/假陈述/反例/硬写反"条目时，判词为 REVISE_HARD（而不是 SOFT/降级放行）。
- [ ] 收尾跑过 `python lib/web/check_implementation_contract.py --stage mathproof-final`
      （它额外检查本报告的「实现契约对照」表；开工前那次 `--stage mathproof` 只验 ⑤ 认证）。
- [ ] 数值探测脚本写在 `_tmp/*.py`（保留，供下轮复用；项目根无遗留 scratch）。
