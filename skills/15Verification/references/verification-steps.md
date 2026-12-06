# 验收工作流程（Step 1–Step 8）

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
if python -m lib.publication render-pages "$OUTPUT_PDF" _tmp/pdf-pages --dpi 160 >/dev/null 2>&1; then
  :
elif command -v pdftoppm >/dev/null 2>&1; then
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
并至少完成 PDF 非空、页数、页面尺寸等可程序化检查。**工具缺失（PyMuPDF / PDF 渲染器等）不属于“模型没有
视觉能力”**：doctor 未过时先修环境，不得用这条豁免放行。
