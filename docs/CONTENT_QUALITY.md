# 内容质量：题意、实现、证据与结论

## 机械检查覆盖

检查器在现有 JSON 报告的 `coverage` 中写 `{checker,id,status,reason,required}`；门禁按实际执行收集到同一份 `gate_decision.json`，挂起时在 `HIL_DECISION.md` 展示。状态为 `PASS`、`FAIL`、`UNVERIFIED` 或 `NOT_APPLICABLE`，不另建证据台账。

`PASS` 只表示该行说明的已验证范围。缺依赖、坏输出、未执行和未知版本写 `UNVERIFIED`；不适用必须给出原因。问题契约 v1 的扩展检查写 `legacy_scope`，v2 未声明扩展写 `not_declared`，严格网格关闭写 `strict_disabled`，均为 `NOT_APPLICABLE`。创新护栏 v1 可按原比较规则通过，但不获得 v2 单位认证。图来源检查只认证实证字段；兼容保留的标签与阈值不因此成为来源已认证。

必需检查未验证时不能将原 `PASS` 当作完成；已有硬失败保留原根因与返修目标。`check_coverage_unverified` 属机械检查未完成，重试按首轮处理。当前覆盖接口先接问题契约、创新护栏、图计划／来源和交付复现，其他检查仍按各自协议判断，不能将此表称为所有检查的完整认证。

本协议用于维护通用Agent，不预设某个赛题的模型或答案。启用条件为 config/content_quality.json 存在。Web门禁要求裁决JSON版本2；旧报告保留，但不能仅靠旧PASS作为新版合格证据。程序能检查结构、引用与已声明语义，不能自动理解全部题意或证明审查结论真实。

## 阶段责任

| 阶段 | 完成要求 |
|---|---|
| ② analysis | 对照原题与实际附件，生成TASK_CONTRACT.json；识别量词、空间/时间范围、单位、基期与信息到达；说明假设是否改变题面要求；中心公式/选择规则写成可逐字引用的独立段落（供 ④ 提取实现契约） |
| ③ review | 独立读原题，复核契约解释和模型公式；**设计数学/证明义务（`design_proof`：恒等式、前提、端点/覆盖、协议 well-defined）在 ③ 判，失败回 ②**；不是只批准建模报告的自述 |
| ④ code | 按契约实现；提供能区分错误解释的反例检查，输出结构化结果、求解状态与独立校验；把中心公式/选择规则写成 `IMPLEMENTATION_CONTRACT.json` 并交 `IMPLEMENTATION_EVIDENCE.json`（代码锚点 + 探针 + 实测）；另写 `PROBLEM_CONTRACT.json` 声明本题坐标/事件/交付/claim/物理/图语义（见 `docs/PROBLEM_CONTRACT.md`） |
| ⑤ audit | **先做实现保真**：逐条独立复核 `IMPLEMENTATION_CONTRACT.json`，判代码实际实现是否等于建模报告的中心公式/选择规则（不采信 ④ 自检），写 `IMPLEMENTATION_AUDIT.json`；**再做结果层数学一致性**（`result_proof`：恒等/边界/端点/数值上界/逐 split 拟合量）；再复核原题→模型→结果与数据可信度，发现前序模型错误仍须返修analysis；不修改被审对象；并跑 `python -m lib.problem_contract --stage audit` 核对坐标/事件/交付/物理。**排在 robustness 之前**：实现错/结果不可信时不该白跑昂贵的扰动计算 |
| ⑥ robustness | 分清固定方案重评估和重新优化；区分抽样误差、参数敏感性与求解误差，核对候选支配关系 |
| ⑨ write | 结论受证据范围限制；摘要、正文、图注、结论同步；保留每问的关键论证和必要总览图。写正文内容（`sections/`、`blocks/`）与结构生成物 `paper-structure.tex`。收尾自检 `paper_content` / `paper_structure check` / `check_skeleton` / `check_innovation --stage write` / `result_contract audit --rendered` / 摘要填充 / 参考文献真实性 / 交付清单——这些内容项不再由 ⑫ 重跑 |
| ⑭ format | 独占排版层（paper/_base/ 导言区）：字号字体行距标题图题表题统一、浮体位置与溢出重叠、篇幅预算、正文/附录编号接续、编译与逐页视觉验收。只做定点版式手术；措辞与数值不归它 |
| ⑩ mathproof | **论文层门禁 b+c，只判论文侧、只回 ⑨**：方法句/公式/定义/数值上界 vs ⑤ 认证契约/结果（c）+ 论文推导/前提/余项/结论范围（b）；设计数学由 ③、实现/结果由 ⑤ 认证，不重做上游审计；认证缺失/过期由机械前置回 audit/code |
| ⑪ cross | 写作后检查跨问结论、比较基准、指标方向和全文强断言一致性 |
| ⑮ verify | **终件确认**：最终源/PDF 与 ⑨/⑩/⑪ 认证稿一致（防 ⑭ 越界改内容）、编译、页数/模板/版式、PDF 视觉、提交包完整性（图件副本/附录 PDF）。文本质量/结构/图表内容/数值/引用/数学论证/清单内容组已在 ③/⑤/⑥/⑧/⑨/⑩/⑪ 收口，本阶段不重做；终件上再发现同类问题只记「前序门禁漏检」 |
| ⑫ rubric | **成稿风味门禁**：只读 ③/⑤/⑥/⑩/⑪ 的最终裁决并信任，不重做模型/结果/证据/结构审计；只判 AI 痕迹（`rubric_trace`）、论文呈现（`rubric_paper_adaptation`）与论文侧合规红线（`rubric_redline`）。出「严重/中等/轻微」三级判词；论文侧 `claim` 交 ⑬，`presentation` 延后给 ⑭；任何需要生产阶段的问题只记「前序门禁漏检」并交人，**不回退生产阶段**。**每条先证伪再报**；轻微项只给成本估计、不返修。只审不改 |
| ⑬ fix | 按 ⑪/⑫/⑮ 交下来的论文侧判词做定点返修（措辞/结构/摘要/结论表述）。动手前逐条复核判词属实，不属实的记 `not_reproduced` 不动稿。**模型/数值/实现类判词不回这里**，仍退各自生产阶段 |

## 题意契约

建模阶段写 reports/TASK_CONTRACT.json，随建模报告一起版本更新：

```json
{
  "schema_version": 1,
  "requirements": [{
    "id": "demand_reference",
    "source": {"file": "request/problem.md", "quote": "原题中实际存在的完整条件"},
    "source_semantics": {"quantifier": "each", "scope": "each period", "unit": "items", "time_reference": "fixed_base"},
    "model_semantics": {"quantifier": "each", "scope": "each period", "unit": "items", "time_reference": "fixed_base"},
    "model_anchor": {"file": "reports/ANALYSIS_MODELING_REPORT.md", "quote": "实际模型定义原文"},
    "status": "mapped"
  }]
}
```

按本题替换示例，覆盖所有影响主结果的硬条件及交付要求；不适用的单位/时间基准写not_applicable并在模型中说明。程序要求四个语义字段一致，但评审必须独立检查它们是否忠于引用原文，不能通过两边一起填错来声称通过。变化时更新锚点，不保留已经失效的原文引用。

题面明确要求将独立信件、备忘录、宣传页或使用指导编入英文解答 PDF 时，在对应 requirement 加 `paper_document`。沿用该条 `source.quote` 与 `model_anchor`，`id` 用 ASCII 字母或数字开头，可含下划线、点和连字符，供编译页定位。

```json
{"role": "memo", "audience": "题面指定的实际读者", "min_pages": 1, "max_pages": 2}
```

`role` 取 `letter`、`memo`、`flyer` 或 `guidance`。`audience` 写具体读者，页限只登记题面明确要求的正整数。普通摘要和正文建议沿原写作角色，其他外部交付在原条目写明渠道，旧契约可省略 `paper_document`。②登记，③独立核对题面依据、文书作用和页幅。⑨沿同一 requirement ID 交付，⑭按实际编译页面核对。

附加假设与题面要求分开登记。题面“所有子单元满足”不能弱化为“至少一个满足”；“覆盖全部面积”不能用“发生过一次事件”替代；累计面积足够不自动证明空间覆盖。给出同一区域被重复覆盖而其他区域未覆盖的反例，检查模型是否错误放行。只有题面允许、或题面明确调整过的边界，才可作为主模型；其他放宽设定只能是对照，不能替代主解。

文件存在状态以实际附件清单为准，核对模板的表名、行列、单元格与来源；旧problem.md中的“待补”备注不自动等同缺文件。自建模板不得冒充官方模板。发现输入说明矛盾时记录证据，不能编造缺失或来源认证。

## 随机过程与信息结构

每个随机量写出：基期、时间索引、单位、范围、分布来源、变化属于水平还是增量、是否累积、不同年份/对象的依赖性、在做决策前能观测什么。

固定基期波动与相对上期增长分开实现，可复用 lib.result_contract.semantics.trajectory。至少检查两个以上时期：固定基期偏差不应无声地变成连乘，增长过程也不能丢掉累计；确定性趋势与随机扰动分别说明。驱动增量独立不等于状态水平独立；跨期约束也不因期望可加而消失。

编码者为本题添加检查，审查者用原题含义独立构造期望结果。通用函数有测试不代表赛题代码实际使用了正确过程，需查实际调用路径。两条场景生成/评估路径均要核对。

## 最优性与数学论证

每个结果记录termination、gap、界、容差、样本范围、策略范围；论文区分“可行候选”“给定容差内的数值最优”“有解析证明的精确最优”。可复用 optimality_issues 做范围和状态检查；它不替代可行性重算。启发式/时间耗尽不得因值稳定就自动称最优。小gap只有在正确模型下才有意义。

有限样本问题的求解证据不能跨到原随机总体，更不能自动跨到自适应策略空间。命题审核逐条列“前提→模型/代码实际证据→推导有效步骤→结论适用范围”。数值反例、拟合或仿真不能替代证明；也不能假定“形式上像推导”的内核通常正确。

独立证明若用了更强前提，先证明实际问题满足该前提；否则只支持收窄后的命题。跨期耦合和信息可得性逐项检查，不用“期望可加”跳过。与主模型正确性相关的假命题或失效前提返修analysis；独立的文稿命题错误返修write，且不能改称经验结论后继续沿用其后续推论。

## 比较与机制解释

比较表写明共同数据/场景、单位、目标、可行域、样本内外、是否重优化及各方案求解状态。预算相同不代表求解精度相当；固定几个方案跨种子排序稳定不证明模型机制稳健。

用 pareto_dominates 检查在同一评估下的候选双指标。如果某候选期望和尾部表现均更差，不能直接将其解释为“主动牺牲收益换风险”。先说明候选求解不足或不同可行域等可验证原因。风险效应、模型效应、优化误差分别讨论。

当结论差异小而求解误差未受控时，保留“当前候选的观察差异”，机制归因须有受控对照或其他充分证据。不要把不同目标下的gap百分比直接与样本外收益差相减。相关符号也不能单独决定收入或组合风险方向，需依据实际收益函数和数据验证。

图声明的结论必须与所画指标一致。绝对量不能承担相对变化的论证，分面不能独立拉伸色标；被筛选对象、零值和分母明确披露。

## 实现保真契约（2026-10-27 从 ⑩ 前移到 ⑤）

职责：**代码实现 == 建模报告的中心公式/选择规则**，由 ⑤ 在 ⑥ 稳健性之前独立复核；⑩ 只审论文是否把这个已认证的结果写对、证明是否成立。启用开关是 `config/implementation_contract.json`（存在即启用；旧工作区没有该文件时，阶段产物门禁不因缺新文件而失败）。

| 文件 | 谁写 | 内容 |
|---|---|---|
| `reports/IMPLEMENTATION_CONTRACT.json` | ④ | 每问至少一条中心公式/规则：`id/problem/label/statement/invariant/check_kind/tolerance/model_anchor`；锚点逐字指向建模报告 |
| `reports/IMPLEMENTATION_EVIDENCE.json` | ④ | 每条契约的 `code_anchor{file,symbol}`、可重跑 `probe`、`passed`、实际 `evidence`、当前 `code_fingerprint` |
| `reports/IMPLEMENTATION_AUDIT.json` | ⑤ | 每条契约的**独立** `verdict`、`independent_probe`、实际 `evidence`、`target`（none/code/analysis）、`code_fingerprint` |

- ④ 的自检证据只是线索；⑤ 必须自己写探针、在当前 `code/` 上重跑，不能直接抄 `passed`。
- ⑤ 若发现 ④ 漏登记了会进论文的中心公式/规则，写 `IMPLEMENTATION_AUDIT.json` 的 `gaps`
  （不要塞进 `entries`；`entries` 必须与契约逐项对应），按 target 回 ④/②。
- ⑤ 的覆盖检查按“数据驱动量”而不是“契约条目数”：系数/权重、正则/平滑/超参数、阈值、特征集、
  插补/归一化统计量、模型选择与停止规则，只要进入留出/CV/bootstrap 重拟合，就必须在训练掩膜内
  重估并落 per-split 记录；契约项存在但漏了某个量，记 `gaps` → ④，不记 `report_wording`。

| 发现 | 谁是规范 | 返修阶段 | 不允许的处置 |
|---|---|---|---|
| 设计数学/证明义务不成立（恒等式、前提、端点/覆盖、协议 well-defined） | 题面+设计 | ② 改设计 → ③ 复评 | ⑩ 重推设计、⑨ 用论文措辞掩盖 |
| 代码/结果不满足设计的恒等/边界/端点/逐 split 拟合 | 设计 | ④ 改代码 → ⑤ 复评 | ⑩ 重做结果审计、⑨ 改数字 |
| 论文方法句与交付代码不一致；论文与设计/预注册协议一致 | 设计协议 | ④ 改代码 | ⑤ 改设计句、⑨ 改论文措辞、只补披露 |
| 代码符合设计，论文公式/措辞写错 | 设计/代码 | ⑨ 改写 | 回 ④ 重算 |
| 设计本身错/含糊，代码只是照做 | 题面+数据 | ② 改设计 → ③ 复评 | ⑤/⑨ 自行改协议或改措辞 |

- 代码在 ⑤ 之后被改动（`code_fingerprint` 不一致）→ ⑤ 认证过期；⑩ 不得拿旧认证给论文背书。
- ⑦/⑧/⑨ 不修改这三份文件；⑨ 写中心公式时必须逐条对齐 `IMPLEMENTATION_AUDIT` 的 PASS 项。
- 结构/覆盖自检：`python lib/web/check_implementation_contract.py --stage code|audit|mathproof|mathproof-final`。
- ⑤ 对契约中声明 `strength=primary|strong` 且判 PASS 的条目用独立短探针复算。回交前用
  `--stage audit --probe-plan` 核对声明，驱动随后按已声明的 `probe_inputs` 执行探针并封存
  `IMPLEMENTATION_AUDIT.entries[id].probe_execution`。版本绑定涵盖探针、代码、契约和声明输入。
  运行回执记录实际退出状态、执行时间和输出节录。缺失、失败或过期的回执让⑤保持未验证。
  准则本身是否充分由⑤按题审阅。
  `mathproof` 只验 ⑤ 认证（⑩ 开工前）；`mathproof-final` 另验 ⑩ 的契约对照表。
  `[FINDING]` 是实质发现（④ 自检失败/⑤ 判不符），不是 JSON 格式错。

## 问题分类与机器裁决

版本2沿用 schema_version、stage、input_digest、status、issues，增加checks。必查ID由Web提示提供，定义如下：

- task_fidelity / quantifiers / stochastic_semantics：原题符合性、量词范围、随机过程及信息结构。
- model_assumptions / design_proof / implementation_fidelity / feasibility：假设合法性、设计数学/证明义务、实际代码匹配模型、解的独立可行性检查。
  `design_proof` 在 ③ 判：设计里的恒等式、前提、端点/覆盖、协议 well-defined 是否成立；
  失败填 `category=task_interpretation`（→analysis）。
  `implementation_fidelity` 在 ⑤ 现在**首先**指「代码实际实现 == 建模报告的中心公式/选择规则」：
  逐条对应 `IMPLEMENTATION_CONTRACT.json`，由 ⑤ 自己重写探针独立复核（见 `IMPLEMENTATION_AUDIT.json`）；
  代码错填 `category=implementation`（→code），建模公式本身错/含糊改挂 `task_fidelity` + `task_interpretation`（→analysis）。
  同一个检查项仍覆盖 ⑤ 第 8 项的图数据契约（`figures/spec` 的 claim/statistics/unit vs 代码/结果）；
  两类任一失败都挂 `implementation_fidelity`，都回 ④（代码/数据层）。
- result_proof：⑤ 判结果层数学一致性（恒等/边界/端点/数值上界/逐 split 拟合量）；
  失败填 `category=validation`（→code）。若结果本身正确、只是设计规则写错/含糊，把 `result_proof`
  标 `not_applicable`（写明设计规则不可作为判据），另开 `task_fidelity`（→analysis）；不要让
  failed 的 `result_proof` 无 issue 关联。
- optimality / comparison_validity：数值最优性范围、比较与机制解释是否有证据（由 Z1 ⑤ 审计）。
- proof_validity / proof_applicability：⑩ **只判论文侧**（Z3 域）——论文推导是否成立、论文方法句/公式/定义/数值上界是否与 ⑤ 已认证的契约/结果一致。
  `proof_applicability` 不表示“⑩ 重做代码/设计审计”；代码/设计根因由 Z1 ③/⑤ 认证。
  `proof_validity`/`proof_applicability`/`narrative_consistency` 失败只能填
  `category=proof` 或 `claim`（→write）；⑩ 的侧车出现 `implementation`/`task_interpretation`/
  `validation` 等上游类别会被判 `verdict_malformed`。
- narrative_consistency：摘要、正文、图注、结论是否都与证据一致（⑨/⑩/⑪ 做全量；⑪ 为 Z4 论文内跨问一致性主门禁，交 ⑬ `fix` 域内定点修；⑮ 只判「终件与 ⑨/⑩/⑪/⑬ 认证稿一致」，不重做内容全量审查）。
- claim_scope：报告里的结论表述是否超出了证据支持的范围 —— 模型、实现、验证都没错，
  只是「话说满了」（如小样本上称「高精度」、best-known 称「全局最优」、区间估计当点估计报）。
  它不在 `RESULT_CHECK_CATEGORY` 反推表里，是 audit 唯一能发 `REVISE_CLAIM` 的通道：
  category 填 `claim` → 交接给后序的写作阶段降级表述，**不触发回退重算**。
- figure_coverage / content_coverage：最终图文与每问必要论证是否齐全（见WRITING_QUALITY）。
- rubric_paper_adaptation / rubric_trace / rubric_redline：仅 12Rubric-final 阶段。
  依次是「论文的题意重述、假设、符号、单位有没有写清写一致」「AI 痕迹（词汇/句式/段落
  长度/图表标题/引用模式）」「论文侧合规红线（匿名/摘要页与字数/AI 说明/结构完整）」。
  ⑫ 是**风味门禁**：模型/结果/创新/证据由 ③/⑤/⑥/⑩/⑪ 判，⑫ 只读它们的最终裁决。
  `rubric_paper_adaptation` 不在 `RESULT_CHECK_CATEGORY` 里：论文侧可按 `claim` 交 ⑬、
  按 `presentation` 交 ⑭；它的 `fatal` 形态由 `FATAL_CHECK_CATEGORY` 钉成 `claim`，
  不能被当成版式建议延后。`rubric_redline` 的中文 fatal 由 `validation` 反推；因为 ⑫ 不回退
  生产阶段，它会落进「前序门禁漏检」分支停下交人（英文模板例外：论文侧合规 claim→⑬）。
  任何模型/结果/实现类判词都不进 ⑫。

每个check写 id、status（passed/failed/not_applicable）、reason、evidence（非空数组，每项file与quote；须为项目内文本文件的原文）。不适用也给实际依据。issues只列尚未解决项，包含id、severity、evidence、fix、recheck、category、check_ids（关联failed检查）；⑫ 的 fatal/must 另带 `basis`（依据锚点列表，见下）；解决后从issues删除、更新检查证据。

⑫/⑩/⑪/⑮ 发现疑似上游域漏检时，在 `advisories` 写 `prior_gate_miss: true` 的条目：`severity=hard`、
`category` 可用 `validation` / `constraint_model` 等生产类别、必须写 `why_not_blocking`
说明由哪一关负责以及本门禁为何不跨域回退。它不路由、不拦链，PASS 时仍显示在面板建议里。

| category | 返修阶段 | 处理 |
|---|---|---|
| task_interpretation / constraint_model / stochastic_model | analysis | 模型问题，强制hard |
| implementation / data_integrity / validation | code | 实现或结果问题，强制hard |
| experiment | robustness | 验证设计或比较证据不足，强制hard |
| proof | write | 文稿推导错误，强制hard；若影响模型本身另列模型类问题 |
| claim | write | 仅当模型、计算及必要验证已正确，剩余强措辞可独立修复；含 `rubric_paper_adaptation` 的论文呈现问题 |
| presentation | format | 版式/排版/图文编辑缺陷 —— 定点手术，不该重跑整篇写作 |
| diagram | drawio | 图画错、缺图、图与数据不符（画得对不对归它；排得好不好归 presentation） |
| report_wording | analysis | 报告层措辞/登记/自述/引用/计数 —— 只改报告里的几句话，走 `advisories`；**前提是改自我描述，不改预注册协议/判据/阈值/选择规则**。协议与代码不符是 `implementation`（→code）；改协议要 ② 出新版设计 + ③ 复评。 |
| | | 单开这一类是因为 `claim`→write、`presentation`→format、`diagram`→drawio 都回不到 analysis， |
| | | 于是"建模报告某句措辞不成立"只能去 ⑧ 绕一圈，而 write 不改编报告 ⇒ 那句错话一直在报告里， |
| | | 下一轮门禁重新记一遍。只对 `advisories` 有意义：作为 `issues` 的 category 时照样按 |
| | | `check_ids` 反推成实质类，该拦的一条不会漏。 |

### `tier`：12Rubric-final 独有的三级判词

`12Rubric-final` 的 issue 比别的门禁多一个 `tier` 字段（`fatal` / `must` / `optional`），
因为评分标的产出是分级建议而不是"通过/不通过"：

| tier | 含义 | 去向 |
|---|---|---|
| `fatal` | 致命问题一票否决（摘要严重不合格/论文侧题意、假设、符号整节缺失/合规红线） | 不可降级；论文侧适配 claim 交 ⑬；中文合规红线转人工（英文模板例外 claim→⑬）；版式项转人工 |
| `must` | 严重 + 一般 | 走上面的 category 路由 |
| `optional` | 轻微/可选（「加个对比会更好」这类） | **不进返修**，进 `advisories`，必须附成本估计 |

两条约束：

1. **只有 `claim` / `presentation` / `diagram` / `report_wording` 允许标 `optional`**
   （`report_wording` 仅作报告层 advisory）。模型/数据/实现/验证类
   即使标了也一律**升回 `must`** —— 一份「模型不适配本题」不该被一句「影响不大」降级成建议。
   这与 `RESULT_CHECK_CATEGORY` 是同一套反洗白哲学。
2. **`tier` 只对 `rubric` 有效**。别的门禁的裁决里出现 `tier != must` 会被判 `verdict_malformed` ——
   不给"标了 optional 就不拦"这个错觉。

### `basis`：12Rubric-final 的 fatal/must 依据

`12Rubric-final` 的 `fatal` / `must` issue 必须另带 `basis`：锚点列表
`[{"file": "request/problem.md", "quote": "原文"}]`，说明这条判词依据的是题面/模型/结果，
还是论文原句。`content_quality.enforce()` 会逐条核 quote 是否真在项目文件里；缺 `basis`
或锚点核不到 ⇒ `verdict_malformed`。不能引用 `RUBRIC_REVIEW.md` / `.verdict.json`
自身（判词自证）；`optional` 可以省。

这不是「机器能判断推理正确」—— 它只保证判词必须交出可核对的具体依据；建议方向是否与题面
一致仍由 ⑬ 的「判词三对照」复核。

**只剩 `optional` 残留时判 PASS**（`reason: only_optional_remain`）：评分不必全部完美，
严重的和中等的都处理完即可 —— 一条「加个对比会更好」不该把整链卡住。

### 五类阶段域（Z1–Z5）与正向出路

- `Z1 (0–6)` 建模与求解冻结域：在 ⑥→⑦ 边界经统一出口冻结闸（`_prefigure_input_floor`）后冻结。
- `Z2 (7–8)` 可视化冻结域：只画图与审图，不回改 Z1 数据/代码。
- `Z3 (9–10)` 论文与数学论证域：⑩ `mathproof` 只回 ⑨ `write`。
- `Z4 (11–13)` 论文一致性与打磨域：`11Cross-question-check` 与 `12Rubric-final` 的论文侧判词统一交给紧随其后的 `13Repair-by-rubric-verdict` 就地改写，**不回退 Z3 `write` 重跑整篇**；`presentation` 延后给 ⑭。
- `Z5 (14–16)` 终版排版与验收交付域：`15Verification` 默认回 `14Layout-and-format`，仅保留 **`⑮ → ⑬` 相邻域纯文字小修（严格限 1 轮）**，绝不自动回退 ⑨ 及以前。

任何后序域门禁若产生指向上游域（`ZONE_OF[target] < ZONE_OF[stage]`，除 `⑮→⑬` 特例外）的判词，一律由引擎拦截为 `prior_gate_miss_requires_human` 并停下交人/只读仲裁，绝不自动回退生产阶段。

`13Repair-by-rubric-verdict` 跑完，`fix` 可能改了 `paper/` 或 `paper_appendix/`，于是所有"在成稿上做的判断"都失效了。
但驱动不做整轮重判。 它对内容判官不做收尾复验 —— 按 `RECHECK_STAGES`
（`mathproof → cross → rubric → format → verify`）对当前版本重跑一遍、有界只跑一轮这条路不成立
（`server.py` 里「收尾不再对内容判官重判」；`healthcheck` 反过来校验 `server.py`
**不许**定义 `RECHECK_STAGES`）。

现在的口径分三条：

- ⑪/⑫/⑮ 的复评没丢，走的是 门禁↔⑬ 环路：判词处置完立刻回**交出判词的那一关**复评（`_back_to_judge`，
  它按 `_FIX_HANDOFF_JUDGES = {"rubric", "cross", "verify"}` 决定回哪个判官），
  由 `RUBRIC_FIX_MAX_ROUNDS = 3` 限轮次。
  别写成 `_back_to_rubric` —— 那个函数不存在，只在几条注释里以旧名残留过。
- ⑩⑪ 以及被版式打磨过的内容判官：进 `state["layout_superseded"]` / `state["stale_instr"]`，
  面板上显眼地列出来，需要时手动重跑。理由是"文件字节变了"分不清"改了内容"与"挪了个浮体、
  改了句措辞"，拿它把内容判官拉回来重判等于把打磨当成改内容（每轮多三次门禁复评、
  每次十几分钟，而它们判的东西一个字没变）。
- ⑮验收 排在 ⑭ 之后，对着的一直是定稿版式。

### 复评轮的口径：首轮全量、复评增量（2026-10-29）

旧口径下 ⑪/⑫/⑮ 的复评轮会「对当前盘面重审」，而且每轮还会新增一个扫描面。
实测 ⑪ 四轮是 R4 10 条 → R5 1 条 → R6 3 条 → R7 1 条：⑬ 每轮都把拿到的判词改完、
下一轮门禁也确认关闭了，但门禁每轮又发现一条**首轮没扫过**的既有 soft
（R7-01 是附录图 A1 的题注，文件从 09:25 起一个字节没动）。于是轮数永远不够，
最后一条新判词还一次都没交给 ⑬ 就转了黄灯。

现在的硬口径：

1. **首轮全量**：所有交付面一次扫完 —— 正文/附录全部图题（含 `\appfigure`）、
   `figures/manifest.json` 的 `caption`/`claim`、两个交付 PDF 的文本层。
   ⑪ 用 `skills/11Cross-question-check/scripts/caption_inventory.py` 枚举图题。
2. **复评轮只复核清单 + 改动块**，不扫新面、不新增检查族；
   新发现的 soft/claim 一律进 `advisories`，不进 `issues`；hard 只有**由本轮 diff
   直接引入**才拦链。同一问题沿用原 ID。
3. 驱动机械兜底：`_demote_new_soft_on_recheck` 把复评轮清单外的新 soft 降为
   advisory；`fix_rounds` 按**同一批**判词计（新一批 id 完全不相交才重置）；
   「再试一次」不再清空轮数（`preserve_fix_rounds`），只有显式新链才清。
   `fix_required` / `fix_rounds` 随 pending 落盘（`_build_pending` / `_load_pending`），
   驱动重启后仍认得出「上一轮清单」与「同一批已修几轮」。
4. **门禁失败后的「再试一次」也接同一批**：以前只有 `fix_rounds[sid]` 已存在才保留，
   而超时/骨架失败这类没走过 ⑬ 的重试轮数恒为 0 ⇒ 每次重试都被当成首评、全篇重扫
   （实测 ⑮ 连跑 4 次、每次 30–50 分钟）。现在黄灯里带着**完整内容裁决**的 issues 时，
   重试会把 id 记回 `fix_required`、轮数至少记 1，并注入复评提示。
   `UNVERIFIED` / `verdict_stale` / 协议错误 / 机械地板失败**不接**：上一轮没有可复核的
   完整裁决，必须按首评重判（否则新 soft 会被降级成假 PASS）。
5. **⑪/⑫/⑮ 只改附录时的复评盲区**：⑪/⑫ 的输入指纹只看 `paper/`，⑮ 虽然含
   `paper_appendix` 但 `A_appendix.tex` 被 `_DEMO_OWNED_PATHS` 排除（防 ⑯ 改写）。
   ⑬ 只改附录时 `_review_object_stale` 会误判“没动审查对象”而跳过复评
   （R7-01/R8-01 实测）。交接那一刻记下 `paper_appendix/sections` 基线
   （`fix_handoff_appendix`，随 pending 落盘）；⑬ 回来时基线变了就强制回评。
   不把附录并进长期输入指纹 —— ⑯ 会合法改写附录，并进去会造成每次重跑都失效的永续环。
6. **返修批必须带 owner**：`fix_required` 只在**本门禁自己**处于复评回环时用于降级新 soft。
   ⑪ 留下的清单不能让 ⑫ 的首评 soft 被降成 advisories（实测 R-01/W-02 因此被跳过 ⑬）；
   门禁通过/回环结束时清掉 owner 与清单。
7. **复评轮不重开子 agent 面板**：⑪ 1 个、⑫ 2 个、⑮ 4 个都只用于首轮；复评由主 agent
   按上一轮清单 + 改动证据复核，避免把同一批判词再审一遍（20–40 分钟/轮）。

`13Repair-by-rubric-verdict` 没事时会跳过：**没有 ⑪/⑮ 的交接单**、且 `12Rubric-final` 明确通过
（`PASS`/`APPROVED`/`CLEAN`）且没有未解决项时，驱动不调起它 —— 没有判词可处置，
白跑一次 agent 调用不值当。判据是现读裁决，不是内存标志：
断点续跑时 rubric 靠回执被跳过、`state["fix_required"]` 是空的，用标志判会把该做的返修一起跳掉。
判不出来（异常/UNVERIFIED/裁决缺失）一律**不跳** —— 宁可多跑一次也不要漏掉返修。

### `13Repair-by-rubric-verdict` 的逐条处置对账

`13Repair-by-rubric-verdict` 除 `FIX_REPORT.md` 外必须写 `reports/FIX_REPORT.json`（schema_version 1），
每条 `must`/`fatal` 判词一条记录，`disposition` ∈ `fixed` / `not_reproduced` / `deferred` /
`out_of_scope`，**每条都要带 `evidence`**，`fixed` 还要带 `recheck`。

驱动用 `content_quality.fix_disposition_issues()` 逐条对账，不合规就停机转黄灯。
必需 id 在本阶段就地从 rubric 裁决里取出存进 `state["fix_required"]` ——
不能事后重读：`13Repair-by-rubric-verdict` 一改 `paper/` 或 `paper_appendix/`，
原门禁的 `input_digest` 就变了，只会读到 UNVERIFIED。

为什么值得单设一道机械校验：`13Repair-by-rubric-verdict` 的 SKILL 要求「改之前先复核每条判词是不是真的」，
但那是散文。没有这道校验，一份"什么都没做、也没说为什么"的报告，与一份"逐条核过、
两条判词被证伪所以没改"的报告，在驱动眼里完全一样 —— 而后者恰恰是合格产出。

程序按类别选择最早的必要返修阶段，不接受用soft/info把模型问题降级；审核者仍必须正确分类，程序不靠关键词猜测科学含义。audit 发 REVISE_CLAIM 的通道是 `claim_scope`（唯一不在反推表里的必查项）：
只有它的未解决项全部为 claim 时才允许交接；模型类问题即使被填为 REVISE_CLAIM 也转为 NEEDS_FIX。
纯版式问题归 format（category=presentation），图画错归 drawio（category=diagram）；两者都不是 audit 的审计失败项，作为建议投递即可。最终 verify 检查完成情况。

旧Markdown单行PASS、缺少检查项、引用不存在或不匹配，都标记UNVERIFIED，不绕过协议。**每个阶段首次执行只跑一次**（例外：⑪/⑫/⑮ 的论文侧判词按 门禁↔⑬ 最多 3 轮自动复评；⑮ 的协议失败按 `PROTOCOL_AUTO_RETRY_MAX` 自动重跑 ⑮）；失败或超时一律转黄灯（`awaiting_user`）等人工决策 —— 再试一次 / 回退到某阶段 / 接受并披露 / 我已手工修好。**不能以重试次数或免责声明放行。**现有报告不会被维护脚本补签或改判。
