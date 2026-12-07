# 英文论文实现（APMCM / MCM）

## 输入 / 输出

- 输入：`reports/**`（中文事实源）、`CLAIMS.json`、`RESULTS_REPORT.md`、图表登记。
- 中间层：`reports/PAPER_CONTENT_PLAN.json`（语言中立：section / claim / result / figure / table / moves）。
- 输出：英文 LaTeX（`paper/sections/`、`paper/blocks/`）。
- 不从中文论文翻译；不把 reports 的句子搬进论文。

## 输出面与 owner

| 面 | owner | 规则 |
|---|---|---|
| 标题、Summary、关键词、章节正文 | ⑨ | 直接按内容计划写英文 |
| 表头、每个单元格、表注 | ⑨ | 英文；数字/单位/公式不变 |
| 图注、表题 | ⑨ | 英文短名词短语；需要字母区分的多面板正文引用用 A/B/C…，图注不写 `Panel a:` |
| 轴、图例、刻度、标注、drawio/scene 文字 | ⑦ | 按 `labels.en.json`、`FIGURE_CONTEXT.json`、`FIGURE_LABELS.json:labels_en` 生成 |
| 参考文献 | ⑨ | 按模板/赛事格式；不编造 |
| AI 报告 | ⑨ | MCM 英文写在 25 页后；APMCM 生成独立英文 `<problem><team>ai.pdf` |
| 内部 reports / audit / plan / log | 各阶段 | 继续中文，不翻译 |

## 约定层

`PAPER_CONTENT_PLAN.json` 只放事实和结构：

```json
{
  "schema_version": 2,
  "language": "en",
  "template": "en/apmcm-latex",
  "status": "scaffold",
  "sections": [
    {"id": "introduction", "claims": ["Q1.1"], "results": ["q1_moisture_1800s"],
     "figures": ["fig_q1_field"], "tables": [], "moves": ["background", "restatement", "our-work"]}
  ]
}
```

`PAPER_TERMS.json` 是英文术语规范，不是翻译表：

```json
{
  "schema_version": 1,
  "terms": [
    {"id": "moisture_content", "english": "moisture content", "symbol": "C",
     "unit": "kg/kg", "definition": "mass of water per unit dry mass",
     "source": "Crank 1975, The Mathematics of Diffusion, 2nd ed."}
  ]
}
```

- 论文按 `id` 取 `english`；同一概念只用一个英文名。
- 符号表负责变量定义；术语表可带 `symbol` 统一写法，但不要为单个字母另造一条术语。
- 数据显示名用 `FIGURE_LABELS.json:labels_en`；不在图脚本里临时翻译中文句子。
- `unit` 可选；`definition` 可选；手写补充的未知术语建议带 `source`（权威网页/DOI/教材条目）。

生成器只从**英文 Notations 表**和 `DATA_MANIFEST` 的结构化字段/单位取词：

```text
python -m lib.paper_content terms --root .
```

已有手写术语优先，生成器只补缺；冲突会列在输出的 `conflicts` 里。确实要按源重建才加 `--force`。
不认识的字段不写入术语表，也不按字面翻译；它们会列在输出的 `unresolved` 里，作为 ⑨ 的
核对清单。⑨ 按 `reports/` 与 `DATA_MANIFEST` 里的实际含义确定概念，用学科惯用英文名
直接生成 `id`、`english`，需要时补 `definition`，用了外部依据就记 `source`
（URL/DOI/教材条目），再跑一次 `terms` 合并。专业名词按领域用法写，不要因为生成器
没识别就空着或逐字直译。

## 生成与检查

`PAPER_CONTENT_PLAN.json` 由结构化事实生成，不翻译中文句子：

```text
python -m lib.paper_content scaffold --root .
```

它只登记 claim / evidence bundle / figure / table 的 id，并把它们分配到模板内容段；
`status` 写着 `scaffold`。⑨ 按英文稿确认、补全 `moves` 后改成 `final`。
重复运行不覆盖已有计划；确实要重来才加 `--force`。

写完与排版后统一检查：

```text
python -m lib.paper_content check --root .
python lib/web/check_skeleton.py
```

`paper_content check` 还会逐项检查图表覆盖：每个图命令的图注、每个三线表的表题/表头/表体单元格是否为英文；图文件是否存在、渲染 PDF 是否仍有中文；`PAPER_CONTENT_PLAN` 中的图是否真的插入、正文用的数据图是否在计划里登记。

## MCM：Report on Use of AI

- 事实源：`reports/AI_TOOL_USAGE.json`；每个 `tools[]` 必须有 `name` 与 `purpose`。
- 正文块：`paper/blocks/ai_report.tex`，必须以 `\aireport` 开始；标题由宏生成，不再手写编号 section。
- 内容必须逐项写出工具名、用途、query/prompt、output/response 与人工核验方式；纯翻译用途可写 translation 说明替代 query/output。
- 正文用 inline citation；`paper/references.tex` 必须列出每个声明的工具，不能只在 AI 报告里提。
- 全英文；不写姓名、学校、导师、邮箱等身份信息；不写页眉/页码。
- 位置：References/附录之后、全文最后；`paper/structure.json.publication` 不得把 `ai_statement` 计入 25 页。
- 没有使用 AI 时关闭 `ai_statement`；一旦 `AI_TOOL_USAGE.json` 声明了工具，就不能关闭报告。

## 写作顺序

> 英文美赛（MCM/ICM）与中文国赛的内容级修辞差异（双段标题、1 页 Task-Mapped Summary、Page 2 信息型目录、假设三元组与闭环、渐进式建模、主动语态 `We/Our` 与建设性优缺点及 Transferability）见 [contest-writing-profiles.md](contest-writing-profiles.md) 第二节。

1. 运行 scaffold，核对每个 primary claim 都有落点；按需把 claim 从 `model` 调到 `evaluation` 等段。
2. 按模板 `structure.json` 的 section 顺序写英文。
3. 每个 claim 至少有一个英文落点（正文句、表、图或图注）；图/表的每个单元格、表注、图注都用英文。
4. 写 Summary/关键词；MCM/APMCM 不套 CUMCM 的摘要填充率。
5. 跑上面的两个检查；英文正文/表格/图注出现 CJK、计划仍为 `scaffold`、或图的语言契约仍是中文即失败。

## 版式

- APMCM：Summary 第 1 页、Contents 第 2 页、References 最多 1 页、正文 + References ≤25 页、附录不限；图宽按 `figure_width_mm`（约 140 mm）。附录顺序固定为 A.1 Interactive Demo（截图在前）→ A.2 补充图 → A.3 补充表 → A.4 Software and Source Code → A.5 Source Code Listings。
- MCM：Summary 第 1 页、Contents 计入 25 页、References/附录/代码计入 25 页、全文 ≤25 页；AI 报告在 25 页后；图宽按 `figure_width_mm`（约 150 mm）。
- References 字号跟模板；模板未指定时与正文同字号。超页先收紧条目间距，仍超再删低价值条目。
- 不使用 CUMCM 的 `_base`、中文编号、30 页/摘要填充率口径。

## 交付

| 赛事 | 提交件 | 生成 |
|---|---|---|
| CUMCM | 根目录：`正文.pdf`、`附录A.pdf`、`AI工具使用详情.pdf`；`支撑材料/`（代码、结果、`figures/data/`、demo、运行说明）；`原始数据/` | 用户从 `支撑材料/` 选择文件打包 |
| APMCM | 根目录：`<problem><team>.pdf`、`<problem><team>ai.pdf`、`附录A.pdf`（另编时）；`支撑材料/`（代码、结果、`figures/data/`、demo、运行说明）；`原始数据/` | 用户从 `支撑材料/` 选择文件并按官方命名压包；Control Sheet 由用户自行找表、签字、上传 |
| MCM | `<team>.pdf` | 只有一个 PDF；附录与 AI 报告都在正文内；控制页与支撑包归用户 |

官方 APMCM 规范要求论文 PDF、签字后的 `<problem><team>cns.pdf/jpg` 和
`<problem><team>fj.zip/rar` 支撑包同时提交；本工作流把默认需要打包的附加文件分进
提交件根的 `支撑材料/`（代码、结果、`figures/data/`、`demo.html`、`运行说明.md`），
另编的 `附录A.pdf` 放根目录，原始输入分进 `原始数据/`，由用户决定打包内容和是否压缩。
`SUBMISSION_MANIFEST.json` 只声明实际交付的文件（`path` 仍写平铺文件名）。
清单默认列：论文 PDF、`<problem><team>ai.pdf`（英文 AI 使用说明，
`submission.ai_name`）、`附录A.pdf`（存在 `paper_appendix/main.pdf` 时必须列）、
`code/*.py`、`results/result*.xlsx`、`figures/data/` 下的数据文件，以及题目附件/数据。
附录论文用 `templates/en/apmcm-latex/appendix/` 另编，和主 PDF 内的 appendix 角色
二选一。`python -m lib.delivery support` 是可选的手工压包助手；包名由
`submission.support` 决定，不在代码里写死。
