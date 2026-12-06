# 正文用词、数字加粗、创新台账与提交清单/末页表

## 正文用词：不写工具名与元话语

- **正文与摘要不出现工具名**：Excel、Python、MATLAB、Lingo、draw.io、Origin、SPSS、Word 等。
  结果文件一律写“结果表 / 完整网格 / 按题面模板”；生成方式放附录或 AI 使用详情。
  （AI 使用详情是赛事要求的单独文件，可列 AI 工具，不算正文。）
- **不写元话语**：`同源`、`口径`（统计语境除外，见下方用词表）、`主口径`、`格式位/有效位`、`未舍入`、`脚本分工`、`复核记录`、
  `审计/门禁/回执`、`判据/门槛`（含 `软判据/硬判据`）、`预注册/预先声明`、`关卡/降级放行/披露项` 等。数据条件集中在表注或该量首次出现处，其余位置引用；摘要保留主结果必要条件、适用范围及观测/预测性质，笼统不足与内部流程瑕疵写第七节「模型的评价与推广」。
- **不写范围解释/免责声明**：`不在交付范围`、`不需要`、`超出范围`、`未要求`、`不属于本题` 这类 meta 一律不写；只写实际给了什么（例如“表 3/4 给某时间窗内结果，完整序列见结果表”），不解释为什么没给。
- **不写题目/附件的数据覆盖说明**：`题面提供/给出/只给/没有给出`、`附件提供/给出`、`数据只覆盖…`、`全部落在数据覆盖区间内`、`只覆盖/仅覆盖` 这类说明一律不写；数据只作为建模输入，正文只写输入对模型的影响，不写“题目给了什么、覆盖到哪”。改法：`题面给出 X` 写成 `X 为…`；`题面没有给出 X` 写成 `缺少 X 数据，因此…`——重要限制保留，题面口径删掉。
- **不写项目/交付/登记/披露话术**：`交付/交付窗口/交付范围`、`披露/披露项/披露性`、`结果文件`、`随附程序`、`结果追溯`、`逐项复核`、`图不符合交付`、`门禁/回执/清单/manifest/spec` 等一律不写；图、表、程序只按学术对象描述。
- **判断标准**：逐句问“删掉这句话，读者对模型、结果或限制的理解会不会变差？”不会变差就删。项目怎么做、题目给了什么、数据覆盖到哪、为什么没做、图/文件是否交付，都不改变读者对模型的理解，不属于论文。
- **接受并披露只写重要项**：若存在 `reports/_KNOWN_WRITING_RESIDUALS.md`，只把影响模型结论、适用范围或读者判断的项写成学术限制；项目/交付/门禁/图登记类问题不进论文，小问题不写；正文不出现“接受并披露”“waivers.json”这类原词。
- **不写代码/实现层话语**：`登记表`、`登记`、`只读`、`存储底数`、`T0`、`CSV`/`.csv`、
  `transform_base`、`字段`、`变量名`、`脚本`、`代码`、`工作流`/`pipeline`、`台账` 等。
  正文用读者语言：`列定义表`/`列定义`、`共用`、`存储形式`、`数据准备`、`支撑材料表`。
  逐列定义作为支撑材料提交时，写“逐列定义表随支撑材料提交”，不要写“逐列登记表随支撑材料提交”。
  常见改写：`三问只读同一份登记表` → `三问共用同一套列定义`；`分开登记` → `分别处理`；
  `存储底数` → `存储形式`；`另表登记` → `另表列出`；`逐格登记` → `逐格标明`。
- **不写建模阶段/项目流程话术**：`判据`/`门槛` 是 ② 内部 QC 的过程词，正文写“判定条件/参考线/阈值”；
  `预注册`/`预先声明` 写“预设/事先设定”；`审计/门禁/回执/关卡` 写“复核/检查/修改说明”；
  `同源` 写“由同一套计算得到/一致”。例：`最大模块占比 11.2%，低于 30% 的软判据` →
  `最大模块占比 11.2%，低于 30% 的参考线`，或直接写“最大模块占比 11.2%，模块规模较均衡”。
  `软阈值`/`硬阈值` 是方法术语，保留；题目本身的实体门槛（如门框高度）按题目语言保留。
- **不写附件/文件清单**（正文；A1 支撑材料清单表与 AI 使用说明里的“文件清单见表 N”不受此限）：
  `附件`、`空白模板`、`已填写`、`标准化评分表`、`主表`、`阈值表`、`数据说明`、`描述符表`、`校准参考表` 等一律不写。
  附件是给定的，读者手里有；正文只写建模输入与它对模型的影响（如“标签只给标准化值，因此分级只能作相对比较”），
  不写“哪个文件里有什么”。反例：`评分卡本身是空白模板，已填写的标签在标准化评分表中。` —— 删；
  这句话不改变任何模型选择。问题重述只写任务与建模输入，不列附件/文件清单。
- **本 SKILL 自己用“判据/口径”指检查规则或统计范围**，那是给写手的说明；论文正文按上表写成
  “判定条件/参考线/统计口径”，不要把 SKILL 的说明词原样抄进正文。
- 自检：`grep -rnE "Excel|Python|MATLAB|draw\\.io|同源|口径|主口径|未舍入|格式位|复核记录|登记表|登记|只读|存储底数|T0|transform_base|CSV|\\.csv|字段|变量名|脚本|代码|工作流|pipeline|台账|判据|门槛|审计|门禁|回执|关卡|降级放行|披露项|脚本分工|预注册|预先声明|判合规|缺陷合规|不合规|检出限合规|套[^。；，]{0,8}绝对阈值|附件|空白模板|已填写|标准化评分表|主表|阈值表|数据说明|描述符表|校准参考表|交付|披露|不需要|超出范围|未要求|不属于本题|结果文件|随附程序|结果追溯|逐项复核|数据覆盖区间|只覆盖|题面(?:提供|给出|只给|没有给出)|附件(?:提供|给出)|提交清单|验收|豁免|由问题[一二三四1-4].*承载" paper --include=*.tex`，
  命中逐条改写（数学/统计定义本身、LaTeX 注释行、`A1_materials.tex` 的支撑材料清单、`ai_statement.tex` 的 AI 工具说明、`paper/ai_tools/` 与 `paper/references.tex` 的文献条目除外）。

## 正文强调：关键数字与结论词加粗

- 每个**承载结论的正文节/文件**（`2_analysis.tex` 的创新点/关键处理小节——三问为 2.4、四问为 2.5；`5_problemN.tex` 的结果；`6_check.tex` 的检验；`7_evaluation.tex` 的评价）突出读者要判断的主指标、关键差值或区间。方向性结论按需要强调，不强加某类词。
- **不设固定处数、数字或方向词配额**，不要求逐个数字段落加粗；按结论重要程度选重点，不为凑数拆段，也不将每个数字或整段加粗。
- 不加粗方法名、表号、章节名、普通术语（核心术语首次出现除外）。`\textbf{创新点X：}` / `\textbf{关键处理X：}` / `\textbf{优点X：}` 这类标签和表格、图注可以加粗，但不能代替正文结果强调。
- 用 `\ResultValue{<指标ID>}` 写数值时，主指标写成 `\textbf{\ResultValue{<指标ID>}}`；检查器把这种写法计为数字加粗。
- 表格里的主方案用加粗行/单独列，不写 `（主）`；表格标题不加粗。
- 摘要每问的主数字继续加粗（见步骤 6；模板 `blocks/abstract.tex` 已按此写）。
- 自检：`python lib/web/check_skeleton.py` 报告有数值结果但完全没有结果数字强调的承载节；纯方法、无实数值的小节不要求。`\emph` 仅在当前论文定义为 `\textbf` 时计作粗体，通用 LaTeX 斜体不计入。
- 检查范围：`2_analysis` 只看创新点/关键处理小节；`5_problemN` 只看 `模型求解`/`结果分析` 小节（模型建立里的常数不算）；`6_check`、`7_evaluation` 看整节。

## 创新台账：创新点小节只写“测过且审计通过”的项

读 `reports/INNOVATION_LEDGER.json`、`reports/INNOVATION_MEASUREMENT.json`、
`reports/INNOVATION_ROBUSTNESS.json` 与 `reports/INNOVATION_AUDIT.json`。

> **编号**：这一节在论文里的实际编号 = `2.(问题数+1)`：三问为 2.4，四问为 2.5。
> 下文为与台账和旧文案一致，把这一节统称「创新点小节」（旧槽位名 2.5）；正文按实际编号写。
> `INNOVATION_PAPER.json` 的 `paper.section` 填实际编号或槽位名 `2.5` 都可以
> （检查器两者都收；三问写 `2.4` 更清楚）。

论文的创新点小节不是自由创作。标题按台账内容三选一（这是骨架里唯一允许按内容改名的标题）：

- 只有 `kind=innovation`：「本文主要创新点」；
- 只有 `kind=contribution`：「模型特点与关键处理」；
- 两者都有：「本文主要创新点与模型特点」。

- `kind="innovation"`：只有 `status="adopted"` + `measurement.passed=true` + `audit.verdict="PASS"`
  + `robustness.survives=true` + 主答案守住护栏的项，才能写进创新点小节。
- `kind="contribution"`：`status="adopted"` + `measurement.passed=true` + `audit.verdict="PASS"`
  + `contribution / baseline_is_naive / contribution_evidence` 齐全即可写进创新点小节的
  「模型特点与关键处理」；不要求 `robustness.survives`，也不套 `primary_guard`。
- 创新点小节的条目用固定标记逐条起头：innovation 用 `\textbf{创新点X：}`，contribution 用
  `\textbf{关键处理X：}`。`check_skeleton` 按标记逐条计量；没有标记的整段按普通小节
  3 行卡，贡献写不下。
- 每条创新点按三份台账写：**基线 → 干预 → delta**，并引 `measurement` 里的数字（带单位）；
  正文用 `INNOVATION_PAPER.json` 里的 `paper.claim_id` 可回查，不能另编一个“提升 XX%”。
- **主答案护栏（仅 innovation）**：若 `measurement.primary.guard_passed=false`，该项**不得写进创新点小节**；即使有
  `independent_evidence`，也只能放在正文其他节作为“条件性结果/模型层级对照”（写 `claim_scope`），
  不能放进“本文主要创新点”。典型反例：加了潜热后中心温度 5 ℃、空气 41 ℃——这不是创新，
  是能量没闭合；应写进「七、模型的评价与推广」的局限，说明为什么当前数据/闭合不足以支持该模型。
- **主结果先报 baseline**：正文的题定表/主结论用基线（简单、可辩护）的数；创新作为
  “改进后/条件性”结果并列，写清差多少、为什么。不要让复杂模型单独覆盖主答案，除非
  独立证据已证明基线错。
- 每条 3–5 行（见步骤 4 的篇幅硬指标），必须能看出“没有它会错在哪、有了它哪个数字变了”；
  contribution 同样逐条计量，写“朴素基线 → 本文处理 → 证据/差值”，不能只写一句方法名。
- `kind=contribution` 同样要在 `INNOVATION_PAPER.json` 登记 `paper.section`
  （实际编号：三问 2.4、四问 2.5；旧槽位名 2.5 也收）与 `claim_id`；
  正文写“朴素基线 → 本文处理 → 证据/差值”，不要写成性能创新。
- `rejected` / `downgraded` / `passed=false` 的项，**不得冒充 adopted 创新**；可以写进
  「七、模型的评价与推广」的局限/改进，标明是负结果或未验证方向。
- **数据局限（O4）**：只为 `claim_support: limited` 的图写一句短局限性；`KNOWN_DATA_ISSUES`
  里 `major` 的才进正文/附录，`minor` 不强调（优先页数）。`withheld` 的图**不得引用**；
  正文不出现 `bundle`/`npz`/`derived`/`manifest` 等内部词，用读者能懂的量名与口径。
- 没有 `kind=innovation` 的 adopted 时，创新点小节写 `kind=contribution` 的项（节名「模型特点与
  关键处理」），每条用 `\textbf{关键处理X：}` 起头，写“朴素基线 → 本文处理 → 证据/差值”；
  不要为了凑节数把 L0 包装成创新。
- **合并 ④/⑤/⑥ 后没有任何 adopted（innovation 或 contribution）时**：⑨ 不能把 §2.4/2.5
  留空，但也不许把降级项改回 adopted。二选一：
  1. **首选**：在 `reports/INNOVATION_PAPER.json` 的 `items[<id>]` 里为**已降级的
     contribution** 写 `key_processing = {"section": "2.4", "claim_id": "..."}`
     （四问写 2.5；`section/claim_id` 都非空，且 id 必须 `status=downgraded` 并有
     ④/⑥ 的失败证据 `measurement.passed=false` 或 `robustness.survives=false`）；
  2. **退路**：顶层 `note`/`unregistered_because` ≥60 字，点名小节编号、至少两处
     「关键处理X」或降级项 id，并带一个读数或 `results/` 等证据 token。
  `check_innovation --stage write` 还会回正文核：§2.4/2.5 必须真有
  `\textbf{关键处理X：}` 小节（至少 2 条，且覆盖所有降级 contribution），
  **只在 sidecar 里补一段话不算**。`key_processing` 只在 adopted 为空时合法；
  有 adopted 时不得混用。禁止写「九项候选均未通过/本文不宣称创新/创新台账/硬门槛」——
  那是研发过程，不是论文内容。`no_adoption_reason` 留在台账里，不进论文。
- 若 §2.4 确实没有关键处理、侧车也拿不出证据，`check_innovation` 会打回 ⑨ 补正文；
  不要再回 ② 做 post-hoc 收窄 kill_if。
- `--stage write` 不过时按原因回退：台账/基线/`measurement` 缺 → ②/③/④；
  `INNOVATION_AUDIT.json` **缺失** → ⑤（补齐复核）；verdict **非 PASS** → 回 ④/② 修
  （改 `measurement`，或把该项改为 `downgraded` + `downgrade_reason`），修完由 ⑤ 复审；
  `robustness` 缺/不稳 → ⑥。不要在本阶段编创新点，也不要为了过检查把 FAIL 改成 PASS。

收尾自检：

```bash
python lib/web/check_innovation.py --stage write
```

## 交付层：提交清单与正文末页清单表（收尾产出）

**这四件在收尾（「工作流」步骤 7）产出**：提交清单、正文末页（P32）的支撑材料清单表、
`运行说明.md`、`AI工具使用详情.pdf`。停在 ⑨ 就应是完整稿；⑭ 排版阶段对其**对账与版式层修补**
（塞不下/叠印/合并行仍是它的活），整套规则以本节为单一出处，那边不再复制。

**① `reports/SUBMISSION_MANIFEST.json` —— 提交清单，也是打包依据。**

为可执行结果添加 `smoke` 小算例声明，按最终包布局写运行命令、输入与独立期望结果；字段和验收规则见 `docs/PUBLICATION.md`「提交包独立复现」。链尾正式打包后运行，阶段性打包不执行。

```json
{"schema_version": 1, "stage": "write",
 "items": [{"path": "正文.pdf", "desc": "本文正文"},
           {"path": "run_all.py", "desc": "主程序入口，依次完成附件读取、四问求解、收支核对、结果导出与检验。"}],
 "exclude": [{"path": "request/attachments/某中间表.xlsx", "why": "中间产物；交付结果表以题面要求为准"}]}
```

**结果文件格式以题面为准。** 题面只要求“给出评分结果/结果表”、没有指定 `resultN.xlsx`
模板时，CSV/JSON 就是合法交付（例如本题的 `q1_grades.csv` + `q1_predictions.csv`）；
**不要为了“看起来正式”额外造 xlsx**，也不要把题目给的评分卡 `3.xlsx` 当成输出模板
（它是 Aroma/Flavour 维度定义/输入，不是要填的 250 款啤酒结果表）。只有题面明确给出
`resultN.xlsx` 模板或要求按模板填表时，才导出 xlsx，并在清单/末页表里逐项登记。

- `path` 是**平铺文件名**（不带目录前缀，也不带 `提交作品/` 之类的上层目录名）；
  `desc` 一句话说清它做什么。APMCM 打包时由 `lib.delivery` 按来源分到
  `支撑材料/` 或 `原始数据/`，`path` 本身不用写目录。
- **题目附件必须**每件都有交代（`lib/delivery/checks.py` 会逐件核）：
  `request/attachments/` 与 `data/` 下的每个文件，要么进 `items`、要么在 `exclude` 里
  声明一句为什么不用交 —— 漏一件都会被 `delivery check` 报出来。
  - 附件常有子目录（**仅当题面确实给了这个附件时**，如 `request/attachments/附件3/result1.xlsx`）：
    `items` 的 `path` 只能是平铺文件名，所以用 `source` 指真实相对路径
    （`{"path": "附件3_result1.xlsx", "source": "request/attachments/附件3/result1.xlsx"}`）；
    不写 `source` 时驱动按基名递归找，只在唯一命中时采用，同名两处会报错让你写清楚。
  - `request/problem.md` / `problem.pdf` 是链的输入、不算附件，不必进清单。
- 正文 PDF 的 `path` = 论文标题 + `.pdf`（对齐参考稿 `基于变物性耦合传热传质与动域模型的.pdf`）；
  工作区里那份仍叫 `paper/main.pdf`，只在打包时改名 —— 驱动按 `paper/main.tex` 的
  `\papertitle{}` 推出这个名字（`lib/delivery/core.py:body_pdf_name()`，取不到回落
  `正文.pdf`，两种名字都能打包）。
- 逐项核对：每个 `.py` 读它的文件头注释来写 `desc`，不要凭空编。
- 这份清单同时是正文末页清单表的来源，两边必须**逐项一致**（名字集合另有机检：`lib/delivery` 的清单表核对，链尾终检必跑；⑨ 收尾自检在启用交付配置（`config/delivery.local.json`）的工作区里跑；`desc` ↔「说明」的文字对应仍需人核）。

**② `paper/sections/A1_materials.tex` —— 正文末页（P32）的清单表**，照清单逐行生成。
**表内必须重置行距**（模板里已写好）；行距复位与外壳的叠印事故见模板头注释。写法口径：

- 粒度：一行一个提交件；同类可合并成一行 —— 样板里 `附件1.xlsx、附件2.xlsx` 合一行、
  `q1.py、q2.py、q3.py、q4.py` 合一行，其余各占一行。
- **`说明` 必须带读者能用的信息，不许只写空话**。样板的写法可直接套：
  - **题面明确给了 `resultN.xlsx` 模板时**：`resultN.xlsx` ⇒ 行数 / 时间间隔 / 径向位置数 /
    列语义。例：「问题二的<物理量>结果，分为两个工作表；每表 10800 个数据行，
    时间间隔 1 s，包含 21 个径向位置。」；`export_xlsx.py`「按题目模板导出 result1.xlsx 至 result4.xlsx。」
  - **题面没有 xlsx 模板、只要求结果表时**：按实际交付的 CSV/JSON 写，例如
    `q1_grades.csv`「250 款啤酒 × 50 个感官维度的 0–6 分级」。
  - 源程序 ⇒ 它实现什么。例：`core.py`「实现传热传质方程的有限体积离散、隐式时间推进、
    非线性迭代和达标时刻求根。」
  - `附录A.pdf` ⇒ 它补充了什么。例：「补充推导、误差与守恒检验、补充图表，以及二维端面效应和灵敏度分析的详细结果。」
  - `附件*.xlsx` ⇒ 「题目给定的输入数据，分别记录…」。
  - `AI工具使用详情.pdf` ⇒ 「说明论文研究与写作过程中 AI 工具的使用情况。」。
- 覆盖要全：**支撑材料**里每一个要提交的文件都要有一行（`.py` 也不许漏）——
  这张表空着或只剩占位符是最严重的形态问题（只剩模板占位符时这一页只有几十个字符；
  样板那页 1022 字符）。
- 登记范围 = 「支撑材料」，不含论文本身：样板没有 `正文.pdf` 那行 —— 论文是论文，不是"支撑材料"
  （`SUBMISSION_MANIFEST.json` 是打包清单，照样要含正文，两者口径不同，别混）。
- **生成而不是手抄**：写一个幂等生成脚本（读清单 → 渲染表体 → 落盘），改清单后重跑它；
  不要让两边各抄一次，更不要手改表体。脚本放 `_tmp/`（⑭ 修补时去那里找它重跑），
  但**别把 `_tmp/` 路径写进产物文件头** —— ⑨/⑬ 的内部词扫描对 `A1_` 文件不过豁免，会误报。
  表题号 `表 N` 在生成时按正文已有的表数重算（模板里的 `表 10` 只是占位）。

**③ `运行说明.md`（项目根）** —— 四段：文件准备（哪些是输入、哪些由程序生成）/
安装依赖（从 `requirements.lock.txt` 抄精确版本，不写"最新版"）/ 运行程序（入口命令）/
补充计算（灵敏度、二维对照这类不进主流程的脚本）。**文件清单必须是平铺后的名字** ——
提交件里没有 `code/` 前缀，写成 `code/run_all.py` 就与实际对不上。

**④ AI 使用说明（独立 PDF）** —— 统一由 `scripts/make_ai_tools_pdf.py` 从
`reports/AI_TOOL_USAGE.json` 生成（schema 与示例见 `references/ai-tools-pdf.md`）：

```bash
# CUMCM（中文）
python skills/9Paper-writing/scripts/make_ai_tools_pdf.py
# APMCM（英文；自动读 paper/structure.json.language，也可显式 --language en）
python skills/9Paper-writing/scripts/make_ai_tools_pdf.py --language en
```

- CUMCM 输出 `paper/ai_tools/AI工具使用详情.pdf`：12pt 宋体、行距 1.375、
  页边距与正文模板一致；内容写赛事、题号、工具、访问方式、用途、使用记录与人工核验；
  记录用 `提示词：` / `AI：` / `队员：`；末尾写“人工主导说明”。
  视觉参考：`assets/ai_tools/AI工具使用详情_示例.pdf`。
- APMCM 输出 `paper/ai_tools/<problem><team>ai.pdf`（如 `Bapmcm26316189ai.pdf`）：
  英文，章节与国赛一致（AI Tools and Scope / Principles and Scope /
  Representative Usage Records / Adoption and Human Verification /
  Code and Data Statement / Human-Led Work and Responsibility）；内容写工具、
  访问方式、用途、使用记录与人工核验。文件名由
  `paper/structure.json.submission.ai_name` 决定，模板默认
  `"{problem}{team}ai.pdf"`。
- MCM 的 AI 报告写在 `paper/blocks/ai_report.tex`。

源路径由 `lib/delivery/core.py` 按 `submission.ai_name` 解析：CUMCM 固定
`paper/ai_tools/AI工具使用详情.pdf`，APMCM 为 `paper/ai_tools/<problem><team>ai.pdf`，
产出后自动进提交件根。CUMCM 正文 §八 只写一句摘要 +「详细使用情况见支撑材料（文件清单见
表 N）」；末页表第 1 行就是它。APMCM 的 AI 声明集中在独立 PDF，由清单声明。

**与 ⑭ 的边界**：塞不下 / 表题表头叠印 / 行数太长把表体顶出 P32 —— 版式事故归 ⑭
（它优先重跑本阶段留下的生成脚本调行粒度）。本阶段只保证**内容与清单逐项一致**。

> 循环依赖：清单表在 `正文.pdf` 里，而 `正文.pdf` 又在产物里。解法是清单是**声明** ——
> 本阶段先声明、驱动按声明打包、`delivery check` 再逐项对账。
> 声明的那一刻 `demo.html` 还不存在（⑯ 排在链尾）—— `lib/delivery/checks.py` 的
> `LATE_ITEMS = {"demo.html"}` 让早期校验先跳过它；驱动在**⑨ 及之后的每个阶段收尾**都会
> 重打包一次（`_maybe_collect_outputs`），⑯ 跑完那次它已就位，链尾 `final=True` 的
> `package() + check()` 才逐项对账。

## 两个"盘上本来就有一份"的登记文件：**先复用，别从零重出**

⑨ 与 ⑭ 的"章节标题 → 物理页码"映射脚本不必手写（同功能脚本重复手写会泛滥：20 份 `page-map`
归一化后只剩 2 种内容）。这两份登记都有现成工具：

| 文件 | 谁维护 | 怎么用（**别手写**） |
|---|---|---|
| `paper/page-map.json` | `python -m lib.publication map <页面区段JSON>` | 重编译后只跑这一条就重绑（按 `main.pdf` 的 SHA256）。盘上通常已有一份：`python -m lib.publication check` 说"已绑定"就直接用；说"未绑定当前PDF"就跑一次 map。**不要自己写"标题→页码"的爬取脚本** —— ⑭ 已把工具列在它的「工具」表里。硬约束一：区段按内容实际归属声明 —— 一页横跨两个类别时归前一类（或让后一类别另起一页）。声明成"整页判给后一类"会被拒绑/判 FAIL：一份 `正文 2–30` 的声明会藏住"正文实际到 31 页"，算出 30 页判 PASS、超限静默放行。**硬约束二：判据是"上一类必须真正收在自己那一页"** —— 某类别的起始页上，它的起始标记必须就是这一页最上面那块文字（`boundary_top_tol`，6pt）。只要求"落在页面前 30%"不够，**会放过漏 2–3 行的情形**（「八、」在 14.9% 处也会判过，正文仍到 31 页）—— 所以正文真的要收在自己的最后一页，别指望"差不多就行"。顺带：这条也是页数超限唯一的机械抓手 —— 字数/填充率那几条量的是"写得够不够"，量不出"多了几页"。 |
| `paper/formula-review.json` | 由本阶段与 ⑭ 共同维护 | 先看盘上那份是否仍匹配（`python -m lib.publication check` 会报）；只有公式改动过才需要更新，且在上一版的行号基准上改（别从零重新定位每个公式的物理页）。 |
