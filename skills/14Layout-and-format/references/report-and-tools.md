# 报告模板、量测工具与逐页视觉验收

报告
- `reports/FORMAT_REPORT.md`：

```markdown
# 排版与版式验收报告

## 整题结论：PASS / FAIL
## 规范层核对
（preamble 是否为当前版本、有无被绕过；正文是否都在用宏，列出仍手写 figure/table 的位置）
（跑 `python lib/web/check_skeleton.py`，逐条列出它报的问题与处置：表并排与宏使用是版式，
本阶段可改；骨架标题/章节结构交回 write（写 HANDBACK）；引号与解释型括号是措辞，交回 write
或记在「未处理项」。英文模板另跑 `python -m lib.paper_content check --root . --stage format`：
计划仍为 scaffold、primary claim 无落点、图语言契约未转 en、图/表英文覆盖缺项、MCM AI 报告缺工具/query/output/核验 → 交回 write/⑦，不在版式层改）
## 行距与页边距量测
（measure_layout.py 的输出：主行距、分布、页边距四项量测值）
## 篇幅
（publication check 输出：各类页数、是否超限、超限时迁了什么去附录）
（题面有指定文书时，按 [指定文书与物理页](../../docs/PUBLICATION.md#指定文书与物理页) 复查
每份文书在当前 PDF 中的独立占页、可读性和正文计页。首页选结论和文书内容由 ⑨ 定稿。）
（跑 `python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage format`：
`body_must` 图是否都在正文且不在附录、同一张图是否正文/附录各放了一次、
有没有被吸收的 spec 又单独出现；可选图放正文或附录都不判错）
## 版式缺陷与修复
| # | 位置(页/文件:行) | 现象 | 修法 | 复验 |
## 逐页视觉验收
（页数、逐页发现或"逐页未见重叠/溢出/裁切/乱码"）
## 未处理项
（为何不能在本阶段处理；需要交回哪个阶段）
```

**改前留底**：驱动开跑前把正文和附录的 TeX 源、实际引用图件与登记关系保存在
`_tmp/format_before/LAYOUT_BASELINE.json`。同一写作版本的暂停或重试沿用这份基线。保持它只读，
在 `FORMAT_REPORT.md` 记录位置。驱动收尾生成 `reports/FORMAT_CONTENT_DIFF.json`，供⑮核对。
脱离驱动手工运行时，先把正文和附录的源文件另存到 `_tmp/format_before/paper`、
`_tmp/format_before/paper_appendix`，再按同一口径检查。使用⑬合法返修后的当前稿作为改前基线。


## 工具（都用现成的，不要另起炉灶）

| 命令 | 用途 |
|---|---|
| `python skills/14Layout-and-format/scripts/measure_layout.py paper/main.pdf` | 量行距刚性与页边距（见下） |
| `python -m lib.publication check` | 页数口径、物理页映射、A4 尺寸、20MB 上限 |
| `python -m lib.publication map <页面区段JSON>` | **重绑 `paper/page-map.json`**（按当前 `main.pdf` 的 SHA256）。重编译后只跑这一条就够，别从零手写那份 JSON —— 盘上通常已有一份，先看它是否仍匹配（`check` 会报"未绑定当前PDF"）：匹配就直接用；只需重跑 map 把新 PDF 的 SHA 绑上去。**区段必须按内容实际归属声明**：一页横跨两个类别时归前一类，或让后一类别另起一页。声明成"整页判给后一类"会被 `boundary_page_issues` 当场识破 —— `map` 直接拒绑，`check` 判 FAIL（判据：某类别的起始页上，它的起始标记必须就是这一页最上面那块文字，见 `config/publication.json` 的 `kind_start_markers`/`boundary_top_tol`）。一份声明正文 2–29 的映射会藏住"正文实际到 30 页"，机械检查算出 29 页判 PASS，超限被静默放行。 |
| `python -m lib.publication report` | 同上但落盘 `reports/PUBLICATION_CHECK.json` |
| `python -m lib.publication render-pages paper/main.pdf _tmp/pdf-pages --dpi 160` | 用内置 PyMuPDF 将 PDF 逐页导出 PNG（支持 `--pages 1,12-15` 增量重渲） |
| `python -m lib.visualization audit` | 图已登记、资产不过期、目检复核有效 |
| `python skills/research-figures/data-figures/scripts/figure_lock.py verify --root .` | 数据层契约：`[lock:data]` 交 ⑤（由 ⑤ 回 ④），`[lock:contract]` 交回 ⑦ |
| `xelatex -interaction=nonstopmode main.tex`（在 `paper/` 内跑两遍） | 编译 |

### 行距与页边距的机器判据

```bash
python skills/14Layout-and-format/scripts/measure_layout.py paper/main.pdf
```

判据（任一不过 = FAIL；另有不判定的情形）：

> **英文模板（APMCM / MCM）**：脚本按 `runtime/effective_profile.json` 的模板 id 选用
> 该族自己的常量（英语目标基线 18.1pt；APMCM 用 11pt × 1.38 ≈ 18.2pt、31.8/26.4mm，
> MCM 用 12pt × 1.25、1in）。英文模板有
> `\raggedbottom`，页边距用单侧判据：实测可以更大（页面没写满），但不能小于模板值
> （正文侵入页边距）。不要用国赛 19.9pt 或 25.0/21.8/24.2/13.5mm 判英文稿；模板 id
> 读不到时可用 `--template en/apmcm-latex`。

1. **规范行距的占比 ≥ 模板阈值**：中文 19.9pt（`12pt × 1.2 × 1.375`）≥15%；
   英文目标 18.1pt（MCM `12pt × 1.2 × 1.25`；APMCM `11pt × 1.2 × 1.38 ≈ 18.2`）≥5%。
   —— 不要读成"主行距必须等于规范值"：脚本判的是占比，公式密集的稿子主行距会是
   31.6pt 之类却照样 PASS（超高的公式行成了众数，而正文行距完全正常）。
2. 页边距：中文 = 左 25.0 / 右 21.8 / 上 24.2 / 下 13.5 mm（模板实际值，不是标称
   2.5cm）；英文按模板 geometry，用单侧下限（不得侵入）。

不判定：段内相邻行不足 20 对时，行距判据单列进 `skipped`（不是 FAIL，也不是通过）——
模板刚脚手架出来、正文还很少时就是这种情形。页边距不受影响，照常判。

其它参数：`--json <路径>` 把结果同时落盘；`--no-margins` 跳过页边距检查（测非正文 PDF 时用）；
`--root <项目根>` / `--template <族 id>` 在 PDF 不在 `paper/main.pdf` 时显式指定；
返回码 `0 = PASS`、`1 = FAIL`。

> 该脚本刻意没做「不得出现被挤紧的行」那条判据：它分辨不出真假（破坏
> `\lineskiplimit` 前后参数确实不同、PDF 哈希也不同，但几何量测逐档一致）。
> 那两行是否生效只能靠破坏性实验确认，脚本里写了完整记录。

### 逐页视觉验收（**必做，不能只靠文本扫描**）

对启用 explanation 或需要物理图字号核验的图，按 `skills/7Route-diagram/references/explanation.md` 核实际 PDF 置入比例与字号，将输出并入 FORMAT_REPORT。`placement` 仅认证成功匹配的置入；无法匹配标未验证，不以计划宽度代替。G15 路线图字号保留已有处置记录。

纯文本扫描和编译器都看不出版式问题。必须把编译后的 PDF 每页导成 PNG 逐页看：

```bash
python -m lib.publication render-pages paper/main.pdf _tmp/pdf-pages --dpi 160
# 仅重渲改动页示例：
# python -m lib.publication render-pages paper/main.pdf _tmp/pdf-pages --dpi 160 --pages 1,12-15
```
（内置 PyMuPDF 渲染，免装 Poppler/`pdftoppm`；`pdftoppm`/`mutool`/`magick` 仅作可选手工备用。）

别每轮整本重渲（重复渲染会在 `tmp/` 下积下成百张 PNG，而 ⑮验收 Step 8 又会把同一件事做第二遍）：
- 渲染目录**固定用 `_tmp/pdf-pages/`，与 ⑮ 共用** —— ⑮ 要看的同一批页直接复用，别自己再渲一遍；
- 先比 PDF 的 SHA（`python -m lib.publication check` 会告诉你页面映射有没有失效）：
  没变 ⇒ 整批复用上一轮的 PNG，只看不渲；
- 变了 ⇒ 按 `reports/_REVISION_DIFF.md` 定位改动页 + 用 `paper/page-map.json` 的区段换算成物理页，
  **只重渲这几页 + 抽检 2–3 页**；重编译只影响页码偏移时，旧 PNG 还能按偏移复用。

逐页检查：表格是否超页边/单元格文字重叠、图片图题公式编号是否与正文重叠、公式是否越界、
是否有孤立残行或异常大空白、标题是否被裁切、中文是否有缺字乱码。
**发现问题要改 `.tex` 并重新编译，不要只在报告里说明。**
