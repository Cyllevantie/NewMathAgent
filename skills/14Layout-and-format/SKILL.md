---
name: 14Layout-and-format
description: "论文排版与版式验收（9Paper-writing 之后、15Verification 之前）。独占模板/排版层（paper/_base/ 与 main.tex 导言区）：统一字号字体行距、修浮体/溢出/重叠、执行篇幅预算、维护编号接续、编译并逐页目检；对账并修补 ⑨ 首产的提交清单与末页清单表。只做版式手术，不改措辞/数值；需改内容时写 HANDBACK_REQUEST.md 回 write。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent
---

# 论文排版与版式验收

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）、五（返修只动清单内）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

> **示例边界**：本 SKILL 里的具体题号、图 id、数值与物理量都是示例，规则以「抽象要求」为准；换题时按本题重写，**不要照抄上一份论文的题号、图 id、数值或物理量**。标了「示例（2026A，仅示意）」的段落只作示意，不作通用要求。

本阶段位于 13Repair-by-rubric-verdict 之后、15Verification 之前（链路：… → 12Rubric-final →
13Repair-by-rubric-verdict → 14Layout-and-format → 15Verification → 16Web-demo）。

为什么内容判官（⑩⑪）排在它之前：内容判据先定稿、再排版 ——
否则每改一句措辞都要重排一次（本阶段一次约 2h）。代价是它改过 `paper/` 之后，那几个判官
判过的对象已经变了。处理方式是「标出来、不自动重判」：它们进 `state["layout_superseded"]`，
面板上显眼地列着，需要时手动重跑（正文措辞打磨之后，那些判官的结论必然与当前版本对不上）。
收尾不必对内容判官重判：驱动不做收尾复验循环（见 `server.py` 里「收尾不再对内容判官重判」
那段，`healthcheck` 还专门加了条"不许它悄悄回来"的守卫）。以为"改了版式也会自动重判"是错的。
它本身便宜（改一行 LaTeX、重编译 3 秒），但逐页目检把它推到了小时级 ⇒ 别让它白跑一轮。
反过来说，**版式问题绝不该回退到 write 去重跑整篇写作**。

**为什么它必须是独立阶段而不是塞进 9Paper-writing**：LaTeX 没有干净的内容/格式分离层。
「这张图放这段论证旁边」是论证流、不是排版；`\label`/`\ref`/`\cite` 与公式环境跟正文是一体的。
所以本阶段不"重新组装内容"，只做定点版式手术。要求是：

> 正文所有东西的间距，距离上下行，大小都一样，标题自己进行统一
> （一定是这样，包括如果后续改，也遵守这个规则）

这条要求由模板层机械保证，不靠自觉 —— 见下面「模板层」一节。

## 阶段边界（做 / 不做）

| 做 | 不做 |
|---|---|
| 施加并维护模板导言区（**本阶段独占 `paper/_base/` 与 `paper/main.tex` 稳定外壳/导言区**） | 不改 `paper/paper-structure.tex` / `blocks/` 的结构（→ write；结构问题写 HANDBACK） |
| 检查正文是否都在用宏（`\paperfigure` 而非手写 `figure` 环境） | 不重写论证结构、不增删结论 |
| 把「列结构与行数完全相同的两张表」并排（见下「并排双表」） | 不把已并排的表拆回 `\threelinetable` |
| 浮体位置、表格列宽字号、图宽、caption 格式 | 不改任何数值（→ code） |
| 溢出、重叠、孤立残行、公式压正文 | 不重新建模（→ analysis） |
| 篇幅预算（`python -m lib.publication`）与超页处置 | 不改数据、不改绘图方法（见下方「重画图的口子」） |
| 对账并修补提交清单与正文末页清单表（**首产归 ⑨**；对账缺口与版式事故见「交付包」节） | 首产提交清单/清单表/运行说明（→ 9Paper-writing；**整份缺失的保底重建除外**） |
| 正文/附录跨 PDF 的编号接续 | |
| 编译（xelatex ×2）+ 逐页 PNG 视觉验收 | |

判断准则：动手前先问「这是不是定点修改」。若是重写一段、换一个结论、改一个数 ——
那不属于本阶段，写 `HANDBACK_REQUEST.md`（格式见本文末）交回对应阶段。

## 必须产出

版式层
- `paper/` 的版式修改（导言区、各节 `.tex` 的浮体/表格/图宽）
- 编译通过的 `paper/main.pdf`（= 提交件 `正文.pdf`，末页是清单表）
- 编译通过的 `paper_appendix/main.pdf`：CUMCM 是提交件 `附录A.pdf`；APMCM 默认用主 PDF
  内的 appendix 角色（含 Software and Source Code），只有显式关掉该角色并把
  `publication.require_appendix` 改成 false 后才生成独立 `paper_appendix/main.pdf`
  并在根目录生成 `附录A.pdf`；MCM 的附录在正文 PDF 内。
  APMCM 主 PDF 内的 appendix 角色与独立 `paper_appendix` 二选一（默认前者）；
  MCM 附录在正文 PDF 内且计 25 页。
  APMCM 编译前先跑 `python -m lib.paper_structure code-listings --root . --out paper`，
  让附录的 `code-listings.tex` 与当前 `code/**/*.py` 一致；改代码后重跑同一条命令。

交付层（**首产归 ⑨** —— 见「交付包」节；本阶段保底：漏了/坏了这几样，整链会在链尾打包/`delivery check` 被拦下）
- `reports/SUBMISSION_MANIFEST.json` —— 提交清单 / 打包依据 / 末页清单表的来源（对账、修补到与末页表、盘面一致）
- `paper/sections/A1_materials.tex` —— 正文末页的清单表（⑨ 生成；本阶段修复塞不下/叠印这类版式事故并重新对账）
- `运行说明.md`（项目根）—— 对账范围内；四段口径见 ⑨ 的「交付层」节，不符时修补
- AI 使用说明 PDF（⑨ 首产）：CUMCM 是 `paper/ai_tools/AI工具使用详情.pdf`；APMCM 是
  `paper/ai_tools/<problem><team>ai.pdf`（英文，如 `Bapmcm26316189ai.pdf`）。
  发现缺失且盘上造得出时补齐（口径见 ⑨ 的「交付层」节 ④）

> **英文模板的交付件**：APMCM 生成**英文** AI 使用说明
> `<problem><team>ai.pdf`，提交件根按 `支撑材料/` 与 `原始数据/` 分组；MCM 的 AI 报告
> 在论文内，提交件只有一个 PDF。CUMCM 的 `A1_materials.tex`、中文
> `AI工具使用详情.pdf` 与 `运行说明.md` 归中文族。
> ⑨/⑭/⑮ 对账 `SUBMISSION_MANIFEST.json` ↔ 提交件根 ↔ `其余文件/`；Control Sheet 与
> `fj.zip` 由用户自行办理。


## 参考索引（按需阅读）

| 主题 | 参考文档 |
|---|---|
| FORMAT_REPORT.md 报告模板（改前留底）、量测工具与逐页视觉验收 | [references/report-and-tools.md](references/report-and-tools.md) |
| 模板层（_base / base）、两行表头横线与并排双表 | [references/template-and-tables.md](references/template-and-tables.md) |
| 篇幅预算与超页处置、正文/附录图分配、编号接续与 demo 节 | [references/page-budget-and-appendix.md](references/page-budget-and-appendix.md) |
| 交付包对账修补、两个 PDF 与重画图的口子 | [references/delivery-and-redraw.md](references/delivery-and-redraw.md) |


## 收尾闸（排版层）

- 中文直引号：先 `python -m lib.gate one cjk_quotes` 看清单，再决定是否 `--write`。
- 字体嵌入：`python -m lib.gate one pdf_fonts` —— 每一页用到的字体都要嵌。
- 页数与页映射：`python -m lib.publication --root . check`。
- 整步汇总：`python -m lib.gate run --step format`；NA/pass 口径见
  `../_references/gate_reporting.md`。

## 返修纪律

本阶段经常被 `15Verification` 退回（它的默认回退目标就是本阶段）。按回执返修时，
改动范围必须严格等于回执清单，四条硬纪律见 `../_references/stage_discipline.md` 第五节。
版式改动尤其容易"顺手改了别的"：**改一处必须重新量一次 `measure_layout.py`**，
确认没有把已经对齐的间距弄歪。

## 动态交回规则（发现前序阶段错了）

若发现内容缺陷（措辞、结论、数值、模型）或图本身画错了，不要在本阶段硬改。创建
`reports/HANDBACK_REQUEST.md`：

```
target: <write | drawio | code | analysis | robustness | audit>   # 该问题需回退到哪个生产阶段
reason: <一句话说清：哪里不对、期望改什么>
```

然后停止本阶段并结束本轮。编排器会把它作为回退建议交给用户决策（黄灯面板），确认后才补跑。
（届时 `HANDBACK_REQUEST.md` 已被清除）。仅当问题属"版式即可弥合"时不触发。
