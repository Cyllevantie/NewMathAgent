---
name: 15Verification
description: "数学建模竞赛最终验收（终件确认）：确认最终 PDF/提交包与 14 改前基线一致，复核编译、页数、模板、版式、逐页视觉与提交清单完整性。内容审查（文本质量/结构/数值/引用/数学论证）已在 ③/⑤/⑥/⑧/⑨/⑩/⑪ 收口，本阶段不重做。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent
---

# 验收（终件确认）

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）、六·6.1（先落骨架再深挖）、六·6.2（裁决侧车自检）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

本 skill 是**终件确认门禁**。其后只有一段：`16Web-demo`（交互式 Demo，整链最后一阶段）。
它不重新建模、不生成新结果、不代替写作阶段重写论文；也不重做 ⑧/⑨/⑩/⑪ 已收口的内容审查。
它只确认：最终 PDF/提交包是不是**被认证过的那一版**，以及编译、版式、逐页视觉、交付清单是否完整。

**内容判据已经前移**：文本质量、章节结构、图表引用、数值一致、参考文献真实性、数学论证措辞
分别在 `8Figure-gate`、`10Math-proof-gate`、`11Cross-question-check` 与
`9Paper-writing` 的收尾自检收口。本阶段不再全量重扫这些面。
若终件上仍发现内容/图缺陷，按「前序门禁漏检」记录：写明应由哪一关抓、缺了哪条判据；
处理方式是补那一关的检查清单，**不是**把 ⑮ 变成内容返修调度器。

## 阶段边界

- 本阶段负责：终件一致性（最终源/PDF == ⑭ 改前基线；13 的返修算合法）、编译、页数/模板/版式、PDF 逐页视觉、
  提交清单与提交包完整性、最终 PASS/FAIL。
- 本阶段不负责：文本质量、章节结构、图表内容、数值重算、数学论证、参考文献真实性、
  创新台账的**人工内容审查**（均已在 ③/⑤/⑥/⑧/⑨/⑩/⑪ 收口）。
  驱动的机械地板只保留 ⑭ 能修的终件项（版式/图表登记/图件副本/附录 PDF）；
  骨架/台账/清单内容组由 ⑨ 的收尾自检与 ③/⑤ 的机械地板负责。
- 发现硬错误时，在 `reports/VERIFY_REPORT.md` 指明修复位置与前序阶段；
  检查（发现问题只记录；仅「收尾自修」白名单内的文字/格式项可直接改）。
  除「收尾自修」白名单外，本阶段不改稿。

## 输入

以当前工作区实际布局为准，常见输入：

1. `paper/main.tex` + `paper/paper-structure.tex` + `paper/sections/` + `paper/blocks/`；
2. `paper/main.pdf`、`paper_appendix/main.pdf`（若启用独立附录）；
3. `reports/VERIFY_REPORT.md` 上一轮（复评轮用）；
4. `reports/` 下 ⑧/⑩/⑪/⑫ 的最终报告与 `.verdict.json`（用于确认终件对应的是哪一版）；
5. `reports/SUBMISSION_MANIFEST.json`、正文末页清单表；
6. `figures/manifest.json`、`figures/*.lock.json`、`reports/VISUAL_REVIEW.md`；
7. `reports/IMPLEMENTATION_AUDIT.json`、`reports/PROBLEM_CONTRACT.json`（只读参考；判据已在 ⑤/⑪/⑨ 收口）。

不要假设论文目录一定叫 `paper/`；按实际结构传参并在 `reports/VERIFY_REPORT.md` 中说明。

## 执行方式（终件维度拆开，别堆在一个上下文里）

开工第一步：先落骨架（§六·6.1）——写 `reports/VERIFY_REPORT.md` 与 `reports/VERIFY_REPORT.verdict.json`
（`status=UNVERIFIED`、`issues: []`），**不要等查完再写**。本阶段虽是终件确认，但逐页视觉与
提交包对账仍可能吃光整段时间；产物留到最后写，一旦跑到没气现场就是一片空白 ——
驱动只报「阶段未成功完成：failed」，读不出任何结论。骨架是占位不是结论，每查完一个 Step 必须回填。

**仅首轮**用 Agent 工具按终件维度 spawn 独立子 agent，各写各的结论，本会话只做汇总与写报告。
复评轮（第 2+ 轮，驱动注入 `fix_required` / 上一版判词摘要；`_REVISION_DIFF.md` 若存在）
**不要重开这四个** `verify-*` 子 agent：只逐条复核上一轮清单 + diff 涉及页；未变页沿用上一轮
已签结论，在报告里写明哪些页/哪些检查项是复用的。仍必须重编译、核页数与只对改动页重做视觉。

复评轮的新发现按 `../_references/stage_discipline.md` 十一处置：清单外新 soft/claim 只进
`advisories`，不拦链；只有上一轮未关闭项和本轮 diff 直接引入的 hard 才进 `issues`。
同一问题沿用原 ID；首轮漏扫的面不补扫，记 `advisories` 交下一轮。

| 子 agent | 只负责 |
|---|---|
| `verify-drift` | Step 1 终件一致性：最终源/PDF 与 ⑭ 改前基线的差异；⑭ 是否越界改内容 |
| `verify-build` | Step 3 页数/模板/版式、Step 7 编译 |
| `verify-figures` | Step 4 图表登记、资产锁、终件嵌入尺寸与图号（只判资产完整性，不重判画法） |
| `verify-package` | Step 2 图件副本/附录 PDF 的终件组；清单内容组只读确认，不一致记前序漏检 |

Step 5/6 的数值与问题契约只由主 agent 做**只读抽查**，不单独开子 agent；发现不一致只记
「前序门禁漏检」，不改稿、不回退。

按 `../_references/stage_discipline.md` 八建 `.fma_panel_lock`；每个子 agent 只输出它那一维的
`PASS/FAIL + 证据（文件:行）+ 修法`，**禁止越界评其它维度**；收齐后删锁再写最终报告。
汇总时任一维 FAIL 即整题 FAIL —— 但要写清是哪一维、卡在哪一条硬错误。

**视觉检查（Step 8）不要分包**：逐页看图必须由有视觉能力的那一个上下文亲自看完，
转述会丢掉「看起来不对」的那类信息 —— 而那恰恰是纯文本扫描唯一抓不到的东西。

**不要自己造重算脚本去验证子 agent 的结论**——那是子 agent 的活，而且它会串行烧掉你在
关键路径上的时间（门禁里只有报告不可替代，你的复算有替代品）。抽查只验子 agent 给出的
具体数字，用几分钟内跑得完的短脚本。

## 工作流程

### Step 1: 终件一致性（防 ⑭ 越界改内容）

内容已在 ⑨/⑩/⑪ 收口，本步只确认最终稿没有被 ⑭ 改过内容：

- 若有 `reports/FORMAT_CONTENT_DIFF.json`，先按版本和差异定位核对 `changes`。
  `CLEAR` 表示机器只识别到纯版式调整。`REVIEW` 仅复核标出的公式、数字、条件、未分类内容或图件差异，
  在报告里逐项记录结论。图件变更核对根图、实际编译副本及登记；哈希变化先确认内容或只是等价重导出。
  `coverage` 缺编译器 recorder 时，补查实际 PDF 中由自定义宏生成的图件。
  `UNVERIFIED` 或报告缺失时，按手工基线回查当前正文和独立附录。保留既有终件检查。
- 手工运行先找 ⑭ 的**改前基线** `_tmp/format_before/paper`（路径以 `FORMAT_REPORT.md` 记录为准），
  与当前最终源逐项比对：

  ```bash
  diff -r _tmp/format_before/paper paper
  # 有独立附录工程时也要对附录做同样的 diff
  diff -r _tmp/format_before/paper_appendix paper_appendix 2>/dev/null
  # 没有基线就看 FORMAT_REPORT.md 的改动清单逐项核；
  # 不要用 ⑨ 的 cache：那早于 ⑬ 的合法返修，会把 ⑬ 的修复误判成 ⑭ 越界
  ```

  重点看 `paper/sections/`、`paper/blocks/`、`paper/references.tex`（以及 `paper/main.tex` 摘要区）；
  附录工程同样按 `paper_appendix/` 的源与图逐项核。
- 只允许 ⑭ 的白名单路径变化：`paper/_base/` 或 `paper/base/`（英文模板）导言区、
  `paper/main.tex` 的导言区/稳定外壳、浮体位置、表格列宽/字号、图宽、并排表、caption 格式、
  `\FloatBarrier`、编号/引用格式。`main.tex` 的摘要正文不算版式。
  `paper/paper-structure.tex` 是 ⑨ 的生成物，⑭ 只读 —— 它变了就是越界。
  `sections/*.tex` 里只允许上述版式手术与 `\paperfigure`/`figure` 环境的位置/浮动参数变化；
  正文文字、公式、数字、caption 文字、图表内容变了就是越界，不是版式。
- 若内容路径发生变化：判 `FAIL`，在报告里列出变化文件与行；这是 ⑭ 越界，不是 ⑮ 重审内容。
  交回 ⑭，按改前基线（驱动 JSON 内的 `sources` 或手工留底）恢复；⑭ 确认恢复不了时转黄灯交人，
  不由 ⑮ 直接回 ⑨。
- 同时确认 `paper/main.pdf` 是当前源编译出来的：`paper/structure.json`、`main.tex` 与 PDF 的
  页数/标题/末页清单表能对上。

### Step 2: 提交清单与提交包预检

- 交付预检分两关：⑨/⑦ 在收尾时自检**内容组**（提交清单/清单声明文件/必交件/末页清单表/
  物理三维图 QA）；本阶段只接 ⑭ 能修的**终件组**（图件副本/附录 PDF 的 A4 或大小 → ⑭）。
- 链中途**不要**跑 `python -m lib.delivery check`：`demo.html` 要到 ⑯ 才产出，严格对账会在
  链尾收口时用当前代码重跑。本阶段只读 `precheck_groups()` 的终件组（图件副本/附录 PDF）。
- 核对 `reports/SUBMISSION_MANIFEST.json` ↔ 正文末页清单表 ↔ 盘面实际文件，三者逐项一致；
  这是只读确认。内容组不一致记「前序门禁漏检（⑨）」，由 ⑨ 判断清单/末页表；
  ⑭ 只修版式/终件组，不把缺件判成 ⑮ 的常规返修口。
- 核对根目录单文件、`支撑材料/`、`原始数据/`、`其余文件/` 的分组；附录 PDF、AI 说明 PDF
  是否按 `lib/delivery/core.py` 的当前策略必交（APMCM 附录合并进正文时不强制独立附录 PDF）。
- `demo.html` 是排在 ⑮ 之后的 ⑯ 产出，此刻不在盘上是**时序缺件**，不得删清单里的那一行。

### Step 3: 页数、模板与版式

- 跑 `python -m lib.publication check`；核对页面类别与实际内容、页数、物理页映射、裁切。
- 摘要填充率按 `config/publication.json` 的 `min_kind_fill.abstract`：当前 `target 0.90 / hard 0.80`。
  **内容欠写**（摘要正文没写足）是 ⑨ 的收尾自检项，本阶段只按 policy 报版式层的填充结果；
  若只剩内容欠写、没有版式问题，记「前序漏检（⑨）」而不是让 ⑮ 回 ⑨ 补写。
- 模板结构：封面/摘要页/目录/页眉页脚/参考文献/附录的模板关键页是否保留；页眉只写队号与页码。
- 超页、映射过期、无法计数不得 PASS；报告指出需返修的位置，不自动删论文。

### Step 4: 图表登记与资产终检（只判完整性）

- 跑 `python -m lib.visualization audit` 与
  `python skills/research-figures/data-figures/scripts/figure_lock.py verify --root .`。
- 只判：图是否登记、资产是否过期、目检复核是否有效、终件嵌入尺寸/图号是否与 manifest 一致。
- **不重判画法/选型/图内容**：那已在 ⑧ 收口；`[lock:data]` 是数据层问题、
  `[lock:contract]` 是 spec 语义被改。两者都不得 PASS，但都由 ⑭ 接单后按其返修边界
  决定是否交回 ④/⑦；⑮ 不直接回这两家。
- 若终件图与 ⑭ 改前基线里的图集不一致（14 重渲染后清单/签名变了），按「终件资产变化」记录，
  交 ⑭ 重新登记/目检；若图本身画错，记「前序门禁漏检（⑧）」，不直接交 ⑦。

### Step 5: 数值渲染抽查（只读）

- 结构化结果与 `rendered=True` 的数值文件已在 ⑤（基础契约）与 ⑪（成稿数值引用）
  收口；本阶段不重跑 `result_contract`，只抽查最终 PDF 报出的关键数字、单位与口径。
- 若发现不一致：记「前序门禁漏检（⑨/⑩）」写进报告，不改稿、不常规回 ④/⑤；
  只有 ⑭ 排版过程中把数字/引用改错，才交 ⑭ 恢复。
- 结果本身错（不是论文抄错）不是 ⑮ 的返修口；人工在黄灯里决定回退。

### Step 6: 问题契约抽查（只读）

- 问题契约已在 ⑤/⑪/⑨ 收口；本阶段不重跑检查器，只按 `docs/PROBLEM_CONTRACT.md` 抽查
  最终成稿的坐标/事件/交付/claim/物理/图语义。
- `hard` 发现记「前序门禁漏检」写进报告，不改契约、不把 ⑮ 变回内容返修口；
  `soft` 只提示是否影响结论。
- 不以「表注/局限已说明」替代数值或列义错误；也不改契约把缺陷洗成通过。

### Step 7: 编译

```bash
command -v xelatex >/dev/null 2>&1 && \
  xelatex -interaction=nonstopmode "$MAIN_FILE" && \
  xelatex -interaction=nonstopmode "$MAIN_FILE"
# 有独立附录工程时也要编两遍，否则附录 PDF 仍是改前版本
if [ -f paper_appendix/main.tex ]; then
  (cd paper_appendix && xelatex -interaction=nonstopmode main.tex && \
    xelatex -interaction=nonstopmode main.tex)
fi
```

xelatex 需跑两遍解决目录和交叉引用；正文与附录两个工程都要编。编译失败时记录完整报错与
修复位置（语法/路径/图片引用/模板），写进返修清单交回 `14Layout-and-format`；
编译通过后确认输出 PDF 非空。

### Step 8: PDF 视觉检查

如果模型有视觉能力，必须把编译后的 PDF 每页导出为 PNG 并逐页查看。这个步骤用于发现纯文本扫描和
编译器无法发现的版式错误。

优先使用 `_tmp/pdf-pages/` 的现成页图：⑭ 排版与版式 的逐页视觉验收渲的是同一个目录。
若 PDF 没变（比 `paper/main.pdf` 的 SHA，或看 `python -m lib.publication check` 的绑定状态），
整批复用、不要自己再渲一遍；只有 PDF 变了才重渲，且只渲改动页 + 抽检 2–3 页。

```bash
mkdir -p _tmp/pdf-pages
if command -v pdftoppm >/dev/null 2>&1; then
  pdftoppm -png -r 160 "$OUTPUT_PDF" _tmp/pdf-pages/page
elif command -v mutool >/dev/null 2>&1; then
  mutool draw -r 160 -o _tmp/pdf-pages/page-%03d.png "$OUTPUT_PDF"
elif command -v magick >/dev/null 2>&1; then
  magick -density 160 "$OUTPUT_PDF" _tmp/pdf-pages/page-%03d.png
else
  echo "No PDF rasterizer found; record visual check as not run."
fi
```

导出后逐页检查（有 `paper_appendix/main.pdf` 时也导出附录，至少抽检关键页/改动页）：

- 页面是否空白、缺页、页数异常或页面尺寸异常。
- 标题、摘要、正文、页眉页脚、页码是否被裁切或位置明显错误。
- 表格是否超出页边距，单元格文字是否重叠、溢出、被截断。
- 图片、图题、表题、公式、编号是否与正文重叠。
- 公式是否越界，长公式是否压到页边距或下一段文字。
- 列表、段落、脚注、参考文献是否出现异常大空白、重叠或孤立残行。
- 中文/英文/数学符号字体是否明显缺字、乱码或 fallback 异常。
- 封面、摘要页、目录、附录等模板关键页面是否保留比赛要求的视觉结构。

如果模型没有视觉能力，必须在 `reports/VERIFY_REPORT.md` 中明确写出“未执行视觉检查”的原因，
并至少完成 PDF 非空、页数、页面尺寸等可程序化检查。**工具缺失（`pdftoppm` 等）不属于“模型没有
视觉能力”**：doctor 未过时先修环境，不得用这条豁免放行。

### Step 9: 写验收报告

创建 `reports/VERIFY_REPORT.md`。驱动会附上⑩提出且尚未结案的上游复核请求。⑮沿用本阶段终件判据，⑤负责结案。

```markdown
# 验证和验收报告

## 结论
PASS / FAIL

## 覆盖分层与四档汇总
（按 `../_references/stage_discipline.md` 十二填写：L1 机械全量通过数/总数、L2 逐页或逐项实看范围、L3 抽查或未覆盖项，严禁混计；结论按 强 / 有条件 / 有实质缺口 / 证据不足 分档）

## 检查项
| 检查项 | 结果 | 说明 |
| --- | --- | --- |

## 终件一致性

## 提交清单与提交包

## 页数、模板与版式

## 图表登记与资产

## 数值渲染终检

## 问题契约终检

## 编译

## PDF 视觉检查

## 前序门禁漏检（如有）
| 问题 | 本应由哪一关抓 | 缺的判据 | 建议补到哪 |
| --- | --- | --- | --- |

## 仍需处理的问题
```

只有当硬错误都已在前序阶段修复、终件与 14 改前基线一致（13 返修算合法）、编译通过、视觉检查通过；
仅当模型无视觉能力时才按 Step 8 的替代检查并记录（工具缺失不属此类，先修 doctor）时，才写 `PASS`。

Web 裁决侧车（content-quality 启用时）：另写 `reports/VERIFY_REPORT.verdict.json`（v2；本阶段必查 ID：
`task_fidelity` / `narrative_consistency` / `figure_coverage` / `content_coverage`）。
`task_fidelity` 只作终件与原题/14 改前基线的**抽查**闭合；内容偏差已在 ⑨/⑩/⑪ 收口，终件上再发现
优先记「前序门禁漏检（⑨/⑩）」并转人工。只有**确证**终件与此前认证不一致时才写成 failed，
按原 category 路由（`task_interpretation`→②、`figure_coverage` 只用 `presentation`→⑭、
`claim`→⑬；图内容错记「前序漏检（⑧）」、**不要写 `diagram` 直接回 ⑦**），
这不是常规内容返修口。`narrative_consistency` / `content_coverage` 同理。
**机械地板只回 ⑭；编译/视觉/图资产/终件副本仍按硬错误标准 FAIL（默认回 ⑭）**；
只有 ⑭ 越界改内容（Step 1）也回 ⑭。
结构、category 路由与锚点要求见 `docs/CONTENT_QUALITY.md`「问题分类与机器裁决」。
报告末尾裁决行与 JSON `status` 必须一致；程序校验不通过一律 UNVERIFIED，重试或披露不构成放行。

## 收尾自修（仅限文字/格式白名单）

已经到最后一关，为了一个解释型括号、一个表号顺序回 ⑨ 重跑整条链不划算。允许 ⑮ 在
**不改事实**的前提下直接改论文，但只限下表：

| 可自修 | 例子 | 禁止 |
|---|---|---|
| 解释型括号 | `（14 个为酯）`→`、其中 14 个为酯`；`（按各模块最大 \|ρ\|）`→`按……选出` | 改括号里的数字/单位/口径 |
| 表/图编号与引用 | 表 A2/A3 对调、补「见表 X」引用句 | 改表体/图元/数值 |
| LaTeX 注释/include 字面 | 注释里的 `\input{...}` 改成自然语言 | 改正文命令/宏 |
| 符号表漏登 | 补符号行（含义/单位与正文首次定义同义） | 改公式/符号定义 |
| AI 工具模板残留 | 把「控制方程/离散格式/边界条件」换成本题真实做过的事 | 改方法/结论 |
| 名称/符号与实现或公式指标不一致 | 「多重插补」→「MICE（单次完成）」；`M_{j,k}` 的释义改成与式 (4) 指标一致 | 改公式/数值/结论方向；无代码/结果/式号证据的改名 |
| 图表浮动越界（不改变内容） | 加 `\FloatBarrier` 或调整浮动位，使图落在所属小节内 | 改图元/图注/编号；页数上涨 |
| 错别字/重复词/明显笔误 | 文字级 | 改数值/声称强度 |

**禁止**：任何数值、单位、阈值、模型、公式、结论或声称强度、图元、数据、代码、结果；
任何会让页数上涨的改动（涨了先压回或撤回）。命中禁止项 = 不属自修，照常交回
`9Paper-writing` / `14Layout-and-format`。

> 内容类问题（文本质量/结构/数值/引用/数学论证）不靠这条白名单兜底：它们应已由
> ⑧/⑨/⑩/⑪ 拦截；终件上再出现，按「前序门禁漏检」记录，不把 ⑮ 变成内容返修口。

自修必须留下可复核痕迹：

0. **子 agent 只读**：多 agent 面板期间 `.fma_panel_lock` 存在，hook 会拦 `paper/` 的写入；
   收齐子 agent、删锁之后，再由主 agent 做白名单编辑。不要在锁还在时改正文。
   **输入指纹**：⑮ 的输入含 `paper/**/*.tex`；自修改了 `.tex` 后，驱动可能把本轮判
   `unverified`（语义是“改了被审对象”，不是白修）。**不要回滚改动** —— 把补丁和
   `FINAL_POLISH.json` 留在盘上，下一轮 ⑮ 从改后论文起跑即可正常收口；回滚等于白改。
1. **首轮**先做完**全量**终件检查；**复评轮**按「执行方式」的增量规则只复核上一轮清单 +
   diff 命中页，不重开四个 `verify-*` 子 agent。只有白名单项进入自修，其余照常进返修清单/交回。
2. 改前 `cp paper/... _tmp/verify_before/...`；改后 `diff`；每处改动必须对应一个 issue id。
   名称/符号订正必须附 `code/` / `results/` / 式号证据；浮动位只得加 `\FloatBarrier`
   或调整 `\appfigure`/`\paperfigure` 位置，不改图元/图注/编号。
3. 批量改完再编译（正文 `xelatex` ×2；有 `paper_appendix/main.tex` 时附录也 ×2）；
   跑 `check_verdict --stage verify`、`publication check`；页数不得上涨。
   骨架/台账已在 ⑨ 的收尾自检收口，本阶段不重跑内容检查器。
4. 失败的改动逐条回退，不把失败项写成 fixed。
5. 在 `reports/FINAL_POLISH.json` 写每条的 before/after/check；在 `VERIFY_REPORT.md`
   单列「收尾自修」。
6. 最终裁决必须基于**改后**的论文；机械检查通过后再写 PASS/FAIL。实质问题仍按原规则
   交回，不得用自修掩盖，也不得为自证再起 Agent/Workflow。

```json
// reports/FINAL_POLISH.json（schema_version 1）
{"schema_version": 1, "stage": "verify", "items": [
  {"id": "V15-05", "file": "paper_appendix/sections/A_appendix.tex",
   "issue": "表号与出现顺序相反",
   "before": "图/表 A2/A3 原编号", "after": "对调后的编号",
   "evidence": "A_appendix.tex:100-146 出现顺序",
   "check": "python -m lib.publication check → 页数不增；grep 表号顺序"},
  {"id": "V15-03", "file": "paper/blocks/abstract.tex",
   "issue": "多重插补与 code 的单次 MICE 不符",
   "before": "多重插补", "after": "MICE（单次完成）",
   "evidence": "code/core.py:602-603 IterativeImputer(sample_posterior=False) 单次 transform",
   "check": "grep -c 多重插补 → 0；xelatex ×2；publication check 页数不增"}
]}
```

## 硬错误标准

以下问题必须判定 `FAIL`：

- 终件与 ⑭ 改前基线的内容路径不一致，且变化不是 ⑭ 的版式白名单（⑭ 越界）。
- 缺少论文入口文件（`main.tex`）或核心正文。
- 论文入口引用的章节文件不存在；入口缺少 `\input`/`\include`。
- 编译器可用但论文编译失败；编译后的 PDF 为空、缺页、页数异常或页面尺寸异常且无法解释。
- 视觉检查发现正文、表格、图片、公式、页眉页脚、页码等关键元素重叠、裁切、越界或乱码。
- 提交清单声明的**图件副本/附录 PDF** 在盘上不存在，或它们的 A4/大小不合规；
  清单 ↔ 末页表 ↔ 盘面的**内容组**不一致记「前序门禁漏检（⑨）」，不列入本阶段常规返修单。
- 图表资产过期、未登记、缺当前版本目检复核，或 `figure_lock` 的 `[lock:data]`/`[lock:contract]` 未解决。
- 内部泄漏（内部代号/阶段名/内部版本口径串/内部路径）已由 ⑨ 写作自检、⑬ 改稿后复扫；
  本阶段不重做，终件上再发现只记「前序门禁漏检（⑨/⑬）」。

内容类硬错误（占位符、内部路径、关键数值与结果冲突、证明字样无推导、结构/标题顺序/引用缺失、
内部词残留、清单内容组不一致）归 ⑧/⑨/⑩/⑪；本阶段若发现，按「前序门禁漏检」记录，
不列入 ⑮ 的常规硬错误返修单。

## 警告标准

以下问题可判定为 `WARN`；写进报告，本阶段不改稿（仅「收尾自修」白名单除外）：

- 终件图集里有未引用的备用图、图号/嵌入尺寸与 manifest 轻微不一致（不影响阅读）。
- 提交清单里有可选件缺失（非必交），或 `demo.html` 这类**时序缺件**（⑯ 才产出）。
- 模型无视觉能力，已按 Step 8 完成可程序化替代检查并记录原因（工具缺失不算；先修 doctor）。

内容类警告（章节过短/不均衡、caption 偏长、参考文献偏少、图表后解释不足）归 ⑨ 的
收尾自检；本阶段不再重扫，终件上看到也只记「前序门禁漏检」。

## 动态交回规则

本阶段**机械地板唯一的回退目标**是 `14Layout-and-format`：编译、模板、版式、超页、PDF 视觉、
图件副本/附录 PDF 的终件问题都归它。
内容类问题（文本质量/结构/数值/引用/数学论证/清单内容组）应已由 ⑧/⑨/⑩/⑪ 拦截；
终件上再出现，记「前序门禁漏检」写进报告，由人工在黄灯里决定是否回退；
**不作为 ⑮ 的常规返修路径**，也不写 HANDBACK 绕开 ⑭。

**协议失败例外**：没写出报告、裁决侧车格式错、报告与侧车冲突（`no_report` /
`verdict_malformed` / `verdict_conflict`）时，驱动会**自动重跑 ⑮ 自己**（最多
`PROTOCOL_AUTO_RETRY_MAX` 次），不需要人点「再试一次」；拿到有效裁决就继续，到上限才转黄灯。
**第一次是全量检查；协议重跑只补报告/侧车，不重新全量扫描、不新增检查面、不报上一轮
没报过的新问题** —— 否则每轮都会多一条首轮漏扫的既有项，永远收敛不了。
不要把它当成版式问题回 ⑭，也不要手补一份报告冒充裁决。

若发现论文数值与 `code/outputs/*.json` 或结果记录不符，只记「前序门禁漏检（⑨/⑩）」，
不改稿、不写 HANDBACK；由人工在黄灯里决定是否回退。版式/引用/编译/超页/终件副本才走 ⑭。

> 机制事实：驱动对**每一个阶段**都调 `check_handback()`，并为「阶段写了 HANDBACK」专门开了
> 非失败通道 —— 所以交回不等于本阶段失败，不会污染回执。本阶段不使用这条通道；
> 用它的 5 个阶段是 4Coding-and-computation / 6Robustness / 14Layout-and-format /
> 9Paper-writing / 11Cross-question-check。

## 国赛提交规范

国赛电子版：不要目录、摘要首张连续编号、附录为支撑材料清单（**源码不排进论文**；代码以散装 `.py`
提交并在清单表逐项登记）、论文与支撑包分别限 20MB、身份匿名化。其他赛事依据明确规则另设口径。

## 数学建模规范参考

如需领域判断，读取 `../_references/math_modeling_norms.md` 中的"论文验收与一致性"小节。
该文件只是规范知识库，不是固定执行流程；具体目录、入口文件、结果文件和图表目录由当前项目结构决定。
