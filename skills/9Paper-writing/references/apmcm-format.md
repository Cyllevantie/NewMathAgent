# APMCM 论文格式（仅 `en/apmcm-latex`）

本文件只对亚太杯模板生效；MCM/ICM 与 CUMCM 不读这一份。写作前先读
`references/english-writing.md`，再按本文件补两处 APMCM 专属格式。

## 参考文献

正文用方括号编号，按首次引用顺序编号；每条 `\bibitem` 都要在正文出现。

- 书籍：`[n] Author, Title[M], Place of Publication: Publisher, Year, start--end pages.`
- 期刊：`[n] Author, Paper title[J], Journal name, Year, Volume: start--end pages.`
- 网络资源：`[n] Author, Resource title, URL, accessed YYYY-MM-DD.`

写作要求：

- 书籍不要只写 ISBN 或出版社；补实际引用的章节/页码范围。
- 期刊给年份、卷号和起止页码；期号可选，不替代卷号。
- 网络资源给访问日期；不要只给首页 URL。
- 不编造条目；每条至少有一个可核对的 DOI、ISBN、出版社记录或稳定 URL。
- `paper/references.tex` 的 `\bibitem` 按上面的类型标记写；模板示例见
  `templates/en/apmcm-latex/references.tex`。

## 附录：顺序与软件/源代码

APMCM 规范要求附录给出使用的软件名和计算机源代码。默认在正文 PDF 末尾启用
`appendix` 角色；若显式关掉该角色、把 `publication.require_appendix` 改成 false
并另编 `paper_appendix`，该独立附录也按同一顺序组织。

附录顺序固定为：

1. **A.1 Interactive Demo** —— demo 首屏截图（`paper/figures/fig_demo.pdf`，
   由 16Web-demo 产出；主 PDF 模板保留 A.1 占位，demo 阶段用
   `--target main` 整段写入；独立 appendix 工程用 `\IfFileExists` 守卫）；
2. **A.2 Supplementary Figures** —— 补充图，一图一小节，用 `\paperfigurehere`
   让图跟着自己的小节标题走；
3. **A.3 Supplementary Tables** —— 补充表，表号用 `Table A1, A2, ...`；
4. **A.4 Software and Source Code** —— 软件名/版本、运行入口、源码位置说明；
5. **A.5 Source Code Listings** —— 实际源码清单，`\input{code-listings.tex}`。

A.1 排在所有补充图/表之前；A.4 的说明排在 A.5 的代码之前；代码说明在上、代码清单在下。

A.4/A.5 细则：

- 软件与版本：Python 3.11、numpy、scipy、scikit-learn、pandas、matplotlib、pyxlsb
  （按本题实际使用写）。
- 运行入口：例如 `python run_all.py`。
- 源代码位置：support package 的 `code/`；附录收录实际代码本身。默认由
  `python -m lib.paper_structure assemble` 从 `code/**/*.py` 生成
  `paper/code-listings.tex`（源码范围就是 `code/**/*.py`），`A1_appendix.tex` 通过
  `\input{code-listings.tex}` 引入；改代码后重跑
  `python -m lib.paper_structure code-listings --root . --out paper` 重新生成。
- 生成文件为每条 listing 写一句用途和 `caption`，生成官方式的 `Listing N: ...`；
  代码清单按官方模板：代码 9 pt、行距 14 pt，关键字蓝色；Listing caption 10.5 pt。
- 代码注释/docstring 的语言随模板：APMCM 英文模板用英文，中文注释在英文模板里会缺字。
- 附录独立编号，页数另计（正文 + References ≤ 25 页）。

## AI 使用说明（独立英文 PDF）

APMCM 的 AI 使用说明是提交件根上的独立英文 PDF，格式与国赛（CUMCM）的中文说明一致：

- 文件名：`#***ai.pdf`，其中 `#` 是题号、`***` 是队号。例：`Bapmcm26316189ai.pdf`。
  模板在 `structure.default.json` 里声明为
  `submission.ai_name = "{problem}{team}ai.pdf"`；旧工作区由
  `lib/delivery/core.py` 按 APMCM 模板回落到同一命名。
- 位置：`paper/ai_tools/<problem><team>ai.pdf`，打包时放在提交件根（与论文 PDF 并列）；
  `支撑材料/` 收代码、结果与图表数据，`fj.zip` 从 `支撑材料/` 打包。
- 事实源：`reports/AI_TOOL_USAGE.json`（英文值），生成器：
  `python skills/9Paper-writing/scripts/make_ai_tools_pdf.py --language en`。
  `--language auto` 会读 `paper/structure.json.language`，APMCM 自动走英文。
- 章节与国赛一致：1 AI Tools and Scope、2 Principles and Scope、
  3 Representative Usage Records、4 Adoption and Human Verification、
  5 Code and Data Statement、6 Human-Led Work and Responsibility。
- 内容范围：工具、访问方式、用途、使用记录、人工核验；全文英文。
- `SUBMISSION_MANIFEST.json` 必须声明这件文件，`lib/delivery` 会按
  `submission.ai_name` 核对。

## 提交件根的打包分类

`lib.delivery` 对 CUMCM / APMCM 默认使用分组形状（MCM/ICM 只有一个 PDF）：

```text
最新作品/
  <problem><team>.pdf / 正文.pdf   ← 论文正文
  附录A.pdf                        ← 独立附录（存在时）
  <problem><team>ai.pdf            ← AI 使用说明
  支撑材料/                        ← 要上传/打包的提交项：*.py / results /
                                      figures/data / demo.html / 运行说明.md
  原始数据/                        ← request/attachments/** 与 data/**
  其余文件/                        ← 正文/附录 LaTeX 工程、演示存档、辅助脚本、内部报告
```

- 根目录单文件只有三件：论文、`附录A.pdf`（附录独立时）、AI 说明（独立时）；
  其余提交项进 `支撑材料/` 或 `原始数据/`，`其余文件/` 留档；
- `附录A.pdf` 在附录独立编译时出现在根目录；APMCM 默认 appendix 角色启用、附录在主 PDF 内，CUMCM 的附录独立编译并必须有 `附录A.pdf`；
- `支撑材料/` 的内容就是 `fj.zip` 的候选文件集（`submission.support_sources` 可再裁剪）；
- `原始数据/` 放题面原始输入；`fj.zip` 从 `支撑材料/` 打包。
- 清单 `SUBMISSION_MANIFEST.json` 的 `path` 仍写平铺文件名，目录归属由
  `lib.delivery.core.submission_destination()` 按来源决定。

## 页数

Summary 1 页、Contents 1 页、References 最多 1 页；正文 + References ≤ 25 页；附录不限页。
Summary/Contents 不计入正文页数。References 字号跟模板；模板未指定时与正文一致；超页先收紧
条目间距，仍超时删低价值条目。

## 版式（官方 `apmcmthesis.cls` 对齐）

- Summary 第 1 页：`Team Number` / `Problem Chosen` 两行表（8 cm），下方 2 pt 横线，
  居中 `2026 APMCM summary sheet`；不再另起 `Summary` 标题或论文标题。
  Summary 表单独固定 10.5 pt 字号与约 16.8 pt 行距，不跟随正文 11 pt。
- 字号：正文 **11 pt**（官方说明文字写“通常 11 或 12 pt”；官方 `apmcmthesis.cls`
  实际编译出的模板是 10.5 pt，本项目取通常范围的 11 pt）；页眉 9 pt（官方模板）；
  section 约 15.8 pt、subsection 约 12.5 pt（按 11/10.5 同比放大，保持官方层级）。
- 页眉：模板默认 `Team # <team>` 左、`Page <n> of <last>` 右，`0.4 pt` 页眉横线；
  定稿时把 `#` 换成题号字母，写成 `Team <problem><team>`。
  官方 2026 规范原文示例是 `Team Aapmcm26300001 Page 10 of 25`：题号字母直接并入队号。
  `#` 在文件名模板 `#***.pdf` 与模板默认页眉 `Team # <team>` 里都是占位符；定稿时
  换成题号字母。
- 正文 section 用 Roman（`I.`、`II.`、`III.`），subsection/subsubsection 用
  Arabic（`1.1`、`1.1.1`）；Contents 的条目仍用 Arabic 编号 + 点线。
- 附录默认在正文 PDF 末尾，`Software and Source Code` 小节按官方要求给出软件名/版本与
  源码；代码清单用 `lstlisting`/`\lstinputlisting` 的 `caption` 生成 `Listing N: ...`，
  与官方模板一致。
