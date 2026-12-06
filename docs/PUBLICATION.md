# 正文篇幅与公式排版协议

适用阶段：analysis（② 建模设计）初步组织论证；drawio（⑦）选择解释性几何图；write（⑨ 论文撰写）分配篇幅；**format（⑭）独占排版/版式/篇幅预算/编译**；verify（⑮）只读验收。此协议改善表达，不改变模型、数据或数学结论。

## 提交包独立复现

为可执行结果在现有 `reports/SUBMISSION_MANIFEST.json` 中声明一个可快速重算的小算例。运行说明逐字包含对应命令；输入、依赖脚本和文件路径均按最终提交包布局组织。参考结构：

```json
"smoke": {
  "schema_version": 1,
  "manual": {"file": "运行说明.md", "quote": "python run_all.py --smoke"},
  "command": ["{python}", "run_all.py", "--smoke"],
  "timeout": 30,
  "expected": [
    {"artifact": "smoke-result.json", "pointer": "/objective", "value": 3.0, "atol": 1e-8},
    {"artifact": "smoke-result.json", "pointer": "/r", "value": [[0, 1, 2], [0, 0.5, 1]]},
    {"artifact": "smoke-result.json", "pointer": "/field", "value": [[10, 11, 12], [20, 21, null]]}
  ]
}
```

期望结果来自可独立核对的小算例，不能把待验脚本当前输出照抄成标准。`value` 按 JSON 类型、嵌套形状和逐元素比较，空白用 `null`；数字只接受有限值，`atol` 为绝对容差。每个声明的结果文件都必须重新生成，不能用包内旧答案加空跑冒充复现。命令仅支持包内 Python 脚本，超时不超过60秒。

链尾先对候选包运行 `check`，含 `smoke` 声明时再跑独立副本。通过后发布正式包，失败时保留上一份。阶段性预览跳过独立试算。无 `smoke` 声明时验收布局与提交清单。手动复核用 `python -m lib.delivery smoke`，沿用面板配置的产物目录，结果写 `reports/DELIVERY_CHECK.json`。

提交包含 Demo 时，交互探针检查包内的实际 HTML。工作区声明了 `demo/BROWSER_PROBE_SPEC.json` 时，`demo/BROWSER_PROBE.json` 须对该 HTML 和证据版本有效，才能发布。历史 Demo 缺少声明时，交付报告仍会标注浏览器交互尚未验证。

复现记录包含输入包哈希、实际解释器、argv、返回码和逐项结果。普通 `report` 不执行代码；只有输入包哈希仍一致时复用旧回执，并标 `reused`。无回执或包已改变时，执行验收为 `UNVERIFIED`，不能称已重跑；原布局检查状态独立保留。该步骤证明声明小算例能从包内运行，不提供操作系统沙箱，也不等于大规模主算例已全部重算。

> 写作与终验时另读 `docs/WRITING_QUALITY.md` 的两节：
> **「图表引用：不许整句只指路」**（`…路线如图 1 所示。` 这种整句指路必须改写）
> 与 **「关键结论与数字要加粗」**（每个小问的结论数字要能一眼看到）。
> 这两条只在 `WRITING_QUALITY.md` 里写全（含判据与判例），此处只作入口，避免两处措辞漂移。

## 页数规则和写作计划

> **英文模板（APMCM / MCM）不读本节默认的 30 页口径。**
> `paper/structure.json.publication` 指向各自的 policy：
> APMCM = `config/publication.apmcm-2026.json`（正文 + 参考文献 ≤25，附录不限，
> 摘要/目录不计正文页）；MCM = `config/publication.mcm-icm-2026.json`
> （25 页全包，AI 报告在 25 页之外不计）。英文摘要不套中文 `min_kind_fill` 0.90/0.80。
> 英文内容计划/术语/图语言契约另跑 `python -m lib.paper_content check --root .`。
> CUMCM / APMCM 的电子提交件根统一分组：根目录单文件只有论文、`附录A.pdf`
> （附录独立时）与 AI 使用说明（独立时），另带 `其余文件/`；代码、结果、
> `figures/data/`、`demo.html`、`运行说明.md` 进 `支撑材料/`，
> `request/attachments/**` 与 `data/**` 进 `原始数据/`。
> `附录A.pdf` 随附录工程独立编译出现；APMCM 默认附录在主 PDF 内，CUMCM 与关闭
> appendix 角色的 APMCM 必须有 `附录A.pdf`。
> APMCM 默认附录在论文 PDF 末尾（A.1 demo → A.2 补充图 → A.3 补充表 →
> A.4 Software and Source Code → A.5 Source Code Listings），关闭 appendix 角色时
> 另交 `附录A.pdf`。签字 Control Sheet 与支撑包由用户自行找表、签字、
> 从 `支撑材料/` 选择文件打包。
> `SUBMISSION_MANIFEST.json` 只声明实际交付的文件（`path` 仍写平铺文件名）。

读取 config/publication.json。当前为论文模板口径，细节见 [国赛要求](CUMCM_2026_REQUIREMENTS.md)：

- **计页额度 = 摘要 + 正文**（赛区补充规定）：**合计上限 30 页**，
  摘要本身不超过 1 页。⇒ 一份「摘要 1 + 正文 30」的稿子是 31 页、超 1 页 ——
  正文要压到 29 才合规。**别只数「一～七」的页数就以为达标。**
- **摘要必须写满它那一页**：
  - **判据 = 版心填充率**；当前 `target 0.90 / hard 0.80`，机读键 `config/publication.json` 的
    `min_kind_fill.abstract`（**以配置为准，本节数字只是现状**）；量法在 `lib/publication/checks.py::kind_fills` —— 量出本文自己的
    版心（所有页非页脚块的最小 top ~ 最大 bottom），再看摘要页最低那个块到哪儿。
    **不靠字数估算**（同样字数，两行标题就少一行正文）。
    - `config/publication.json` 的 `min_kind_chars.abstract` 降级为兜底，只在量不出填充率时用。
  - 两档：填充 < `hard` ⇒ 进 `issues`，`_mechanical_floor` 判死并回退到 ⑨ 论文撰写
    （据 `prose_issues` 标记改指 —— 摘要是文字，⑭ 无权改）；`[hard, target)` ⇒ 只出提示。
  - 同一条 `prose_issues` 标记还罩着「公式复核记录未绑定当前PDF」：那同样是阅读任务
    （逐条读公式、翻到物理页核对、再重签记录），只有 ⑨ 做得了；不标的话它会被判给 ⑭排版，
    而 ⑭ 既不能读公式语义也无权重签 ⇒ 下一轮报同一条 ⇒ 死循环。
    判据：`lib/publication/checks.py` 里 `formula_review_issues()` 的返回值也并进 `prose_issues`。
  - 对照尺（参考稿 `基于变物性耦合传热传质与动域模型的.pdf`）：
    其一页摘要 **92.7%**（1106 个非空白字符，字数口径约 1034 字）⇒ 差的是内容量，不是排版。
  - 按本模板版面 0.90 ≈ 整页 **1050 个非空白字符**。
  - 写满的办法是**加实质内容**（每问的方法要点、结论数字、检验与灵敏度各写足），
    不是放大字号、加行距、或重复段落。
  - 判据不是字数阈值：`min_kind_chars.abstract` 只是兜底。也不要把它做成 `warnings` ——
    本仓库没有一处读 warning（`_manual_checks` / `_mechanical_floor` 都只看 `issues`），
    写成 warning 就永远进不了 ⑨ 的返修单。
- 「八、AI 工具使用说明」与「九、参考文献」**合计不超过 1 页**；附录单独起页、不限页；
  两者都不占上面那 30 页额度。不要目录、不要封面。计页口径只由 `config/publication.json` 决定。
- **写作目标是写满 30 页，宁多不少**。理由是超了可以压缩，少了是真少 ——
  篇幅不足没有补救手段，而论证缺口一旦被压缩掉就找不回来了。低于 25 页会出 warning。
- 但「写满」不等于灌水：不许用重复段落、把同一张图换个角度再放一次、
  拆句凑行来充页数。缺页数时补的是实质内容（建模过程、求解细节、结果分析、
  对照与检验、失败结果与局限），不是排版花活。

若 request 或题面明确给出不同口径，在开始写作时更新配置并注明依据，不通过改变口径迁就超页结果。

创建 reports/WRITING_PLAN.md：

- 列明排版引擎、模板、计页依据、上限和初稿目标。沿用已经确定的偏好；没有偏好时使用项目默认 LaTeX，不重复询问已确认事项。
- 按本题难度分配篇幅，列出章节、核心结论、必须保留的证据、预计页数。先列完整论证链，再估算能否落在上限内；参考页数允许调整，不给各问机械等分。
- 每张图和表注明正文、附录或不采用，以及其独有的解释作用。不采用的资产在图表清单 included=false 并说明原因；正文与附录实际采用的图都保持 included=true 并完成复核。有 `figures/spec` 的图仍须在 `FIGURE_PLAN.md` 里按独立图或 `absorbed_by` 登记，不能只靠 included=false 隐藏；废弃 spec 由 ⑦ 删除。
- 对每个子问题保留：变量/假设、模型、关键推导、求解说明、核心结果、关键验证、局限。具体数据和推导以当前结果与建模报告为依据。

## 超页修订顺序

实际计页未超过30时，不以达到参考页数为由删掉总路线图、必要推导、算法关键步骤或失败结果。每次压缩后检查“变量与前提→数学模型→求解过程→结果→验证与局限”是否仍完整，并在 WRITING_PLAN 给出各环节正文位置。**有剩余页数且存在论证缺口时优先补缺**，而不是继续缩图、缩格式 —— 这正是「宁多不少」的落地方式。反过来，缺页数时补的必须是实质内容，**不许用重复段落或排版花活凑满 30 页**。

图中文字不适合论文时执行 docs/WRITING_QUALITY.md 的路线图返修步骤，不将删除整图作为默认压缩方案。详细数表和重复诊断可迁附录；支撑主要结论所必需的证据保留正文。

先编译，再按实际页数处理，不能凭源文件长度猜页数：

1. 删除重复的题面复述、同义结论、求解流水账和重复公式。后问共享定义用明确交叉引用。
2. 将完整结果表、补充情景、详细参数、诊断图、重复代数步骤和完整伪代码移到附录。核心推导与决定结论可信度的验证保留在正文。**可迁的只有"补充"这一类**：题意示意图（几何/边界/坐标系/机制）、求解流程图、每问的关键结果图**必须留在正文**，超页也不许拿它们腾地方 —— 判据见 `skills/14Layout-and-format/SKILL.md` 的「哪些图必须在正文、哪些才进附录」。
3. 合并表达同一结论的相邻图，拆开缩小后难以阅读的密集图；调整浮动位置和明显多余的留白。
4. 编译、重新分类物理页面，检查每问论证链仍完整。不得通过缩字号、压页边距、把公式转图片、降低可读性或隐瞒失败结果来满足页数。

修改写入 reports/EDITORIAL_CHANGES.md：原位置、删/移/合并原因、新位置、正文保留的证据、交叉引用。不要为压篇幅重写模型或数值。必要内容仍超限时转黄灯等人工决策（延长 / 回退到 write 决定迁什么去附录 / 接受并披露），不提交超限版本，也不静默删核心内容。

## 物理页计数

页码从 PDF 第一张纸面算1，和印刷页码、目录重置页码无关。编译完成后逐页核对边界，准备 JSON，如下只是结构示例，数字必须替换为实际范围：

```json
{
  "schema_version": 1,
  "spans": [
    {"kind": "abstract", "first": 1, "last": 1, "title": "摘要"},
    {"kind": "body", "first": 2, "last": 25, "title": "正文"},
    {"kind": "references", "first": 26, "last": 26, "title": "参考文献"},
    {"kind": "appendix", "first": 27, "last": 32, "title": "支撑材料清单与补充结果"}
  ]
}
```

一页横跨两个类别时归前一类，或让后一类另起一页（封面和摘要共享一页时按 abstract）。正文和附录明确分界，附录首节前换页便于核对，避免把正文页误报成附录。每页必须分类一次，无遗漏、无重复；不能仅将正文改名为附录以规避上限。

写作阶段从项目根运行：

```text
python -m lib.publication map <已核对的页面区段JSON>
python -m lib.publication report
```

map 把分类绑定到当前 paper/main.pdf 的 SHA256，并保存 paper/page-map.json。每次重新编译后核对并重新绑定，旧映射失效。report 写 reports/PUBLICATION_CHECK.json；缺 PDF、缺映射、版本不符、分类遗漏、超页都不能通过。

P1 起 `paper/structure.json` 的 `page_markers` 是页面起始标记的单一来源（`lib.publication.checks.effective_policy` 用它覆盖 `config/publication.json` 的 `kind_start_markers`）；`bind_map` 还会把 `structure_sha256` 写进 page-map，结构与映射不一致时 `check` 报「未绑定当前结构」。摘要正文住在 `paper/blocks/abstract.tex`，不在 `main.tex`。

终验只读运行 `python -m lib.publication check`。该命令独立读取当前 PDF，不信任旧报告中的页数；15Verification 仍须核对每个区段的标题和正文/附录真实边界。映射是写作者声明，哈希只能绑定版本，不能证明分类诚实。公式排版启发式告警是复查线索，不是数学错误裁决。

## 指定文书与物理页

英文模板遇到题面明确要求提交 memo、letter、flyer 或 guidance 时，按
`TASK_CONTRACT.requirements[].paper_document` 的 requirement ID、读者和页限写作。
使用当前模板的 profile，把 `letter` 从 `structure.disabled` 移出，传给
`python -m lib.paper_structure assemble --root . --profile <本题profile> --out paper`。
多份文书复用 `letter` 文件，每份有自己的标题、读者、建议、证据及适用条件。
在 `PAPER_CONTENT_PLAN.sections[letter].documents` 内各登记 `requirement_id`、`claims` 和 `results`，
以相应结论的证据作为依据。

每份单独成页，首尾使用同一 requirement ID。示例中的 `producer-memo` 换成题意契约的实际 ID。

```latex
\clearpage
\hypertarget{fma-doc-producer-memo-start}{}
\section*{A Practical Memo for the Producers}
文书正文的末尾。\hypertarget{fma-doc-producer-memo-end}{}
\clearpage
```

文书内有图时就地放置，让最后一页的锚点随实际末段或图件排印。⑭用 `lib.publication map/check`
核对当前 PDF 两个锚点间的物理页、独立占页及题面上下限；这些页按 `body` 登记并占原有赛制预算。
页界通过后检查最终尺寸、版面和文字/图件有无被裁掉。读者、建议与证据由 ⑨ 核对。

## 数学公式的组织

- 一块公式表达一个层次：定义、目标函数、联合约束、推导、数值代入分开安排。
- 联合约束按关系符对齐；分段函数用 cases；长推导用 gather（每行一条，末行以外的行用 `\notag\\[-12pt]`），在关系符处换行；**不要 equation 套 aligned**（净空 −8.4pt，会压到下一行正文；配方见 docs/WRITING_QUALITY.md）。
- 同一推导不逐行机械编号；重要且需要引用的公式编号，其余可不编号。遵守模板编号，是否按节编号由模板决定。
- 说明性下标用正体，变量保持数学字体；单位与数值间适当留白；算子用规范命令。向量、集合、矩阵符号全篇一致。
- 首次定义后解释符号、单位和适用条件，不重复打印整套模型来凑“模型汇总”。模型汇总确有价值时展示新增关系或简洁索引。
- 外观优化前后逐项核对量词、上下界、不等号、上下标和求和/积分范围。排版不能改变数学语义。

### LaTeX

公式排版样式由模板的 `skills/9Paper-writing/templates/_base/math-style.tex` 提供（`_base/preamble.tex` 已 `\input` 它）；**不要在 `paper/` 根下再复制一份** —— 那份不会被编译，只会成为残留副本。`lib/publication/templates/math-style.tex` 与 `math-example.tex` 仅作独立示例参考。要自定义数学字体/环境，改模板源 `_base/math-style.tex`，不要手改运行副本。字体遵守比赛模板，保持公式文字大小，不用 resizebox/scalebox 缩公式。

## 验收责任

两个 PDF：正文工程 `paper/` 编成 `正文.pdf`（末页是「支撑材料文件清单」表），附录工程
`paper_appendix/` 编成 `附录A.pdf`（补充推导/图表，不限页）。页数口径只管正文；
附录只查 A4 尺寸与 20MB 上限。两个 PDF 的公式编号要接续（附录 `main.tex` 里
`\setcounter{equation}{N}`，N = 正文公式总数，编译后量出）。**源码不排进论文** —— 以散装 `.py` 提交，
在清单表里逐项登记；清单同时是打包依据（`delivery`），两边必须逐项一致。

**14Layout-and-format** 完成编译、页数检查与逐页视觉验收（图表审阅、迁移记录、公式告警处理也归它，因为它独占排版层）。提交清单与正文末页清单表由 9Paper-writing 收尾产出，本阶段对其对账与版式层修补。15Verification 只做**终件确认**：终件与 ⑨/⑩/⑪ 认证稿一致、编译、页数/模板/版式、PDF 视觉、提交包完整性；内容审查（文本/结构/图表引用/数值/引用/数学论证）已在 ③/⑤/⑥/⑧/⑨/⑩/⑪ 收口，15 不再重做。Web verify 再执行确定性页数检查，超限或无法核实时 返修 format（verify 的默认回退目标是 format）。自动检查不会替代科学判断和最终 PDF 目检。
