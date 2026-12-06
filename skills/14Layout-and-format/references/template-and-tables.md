# 模板层、两行表头与并排双表

## 模板层（`_base/` / `base/`）—— 格式规则的唯一来源

9Paper-writing 复制模板时把中文 `templates/_base/` 复制到 `paper/_base/`；英文模板把
`templates/en/base/` 复制到 `paper/base/`（没有 `_base`）。两层文件结构相同：

```
paper/_base/ 或 paper/base/preamble.tex    页面/字体/行距/标题/caption/表格/浮动体/代码/断行
paper/_base/ 或 paper/base/macros.tex      \papertitle \referencesen / \abstractcn
                                            \threelinetable \papertablehalf \paperfigure
                                            \paperfigurepair \paperfigurepairw
                                            \paperfigurestack \appfigure
paper/_base/ 或 paper/base/math-style.tex  数学字体与环境
```

`main.tex` 是**稳定外壳**：`\documentclass` + `\input{_base/preamble.tex}` + `\input{_base/macros.tex}` +
结果登记/断行/孤行/附录 labels + `\input{paper-structure.tex}`。正文角色顺序在
`paper/paper-structure.tex`（⑨ 生成），本阶段**只读**；改结构必须写 `HANDBACK_REQUEST.md` 回 ⑨。

> `paper/_base/` 是模板的**运行副本**。P1 起 ⑨ **只在文件缺失时复制**，重跑不覆盖它
> （也不覆盖 `main.tex`），以保护本阶段的定点手术。发现副本与
> `skills/9Paper-writing/templates/_base/` 不一致、且不是你的定点手术痕迹时，按模板重拷 ——
> **模板源才是规范**（模板本身的归属字样有 `regression/test_doc_drift.py` 的逐字哨兵）。

**`preamble.tex` 里几乎每条设置都带「现象 → 原因 → 改法」注释。删任何一条前先读注释** ——
多数看似多余的设置都是为了修具体的排版问题。几条最容易被人"顺手清理掉"的：

| 设置 | 删了会怎样 |
|---|---|
| `\lineskiplimit=-20pt` + `\lineskip=0pt` | 含上下标的行内公式改用 `\lineskip`，同一段里出现两种行距 —— 正是「不同行间距不一样」的来源 |
| `\raggedbottom` + `\baselineskip` 去伸缩 | `\flushbottom` 把页内胶水拉伸压缩，同段出现 18.3/20.4 成对偏差 |
| `\xeCJKsetup{CJKecglue={\hskip 0pt}}` | 设成空 `{}` 会连换行点一起删掉，行末溢出纸边（最右 19.8mm） |
| `\xeCJKsetup{PunctStyle=plain}` | 行首标点悬挂出版心（左边界 22.1mm vs 版心 25.0mm） |
| `\renewcommand{\emph}[1]{\textbf{#1}}` | ctex 把 `\emph` 映射到 KaiTi，正文出现第三种中文字体 |
| 四值同取的 `14pt` 公式间距 | 短公式与长公式到上下文的距离不一致（原为 6pt 带伸缩，两行高公式会压住下文 7.64pt） |
| `\jot=14pt` | `\jot` 是同一行间公式内相邻两行（`align`/`gather`/`cases`/`aligned`）的附加间距，LaTeX 默认只有 3pt —— 而正文行距是 19.9pt，于是"公式内部"比"公式↔文字"紧一个量级。模板实测抬到 **14pt** ⇒ 多行公式内部基线间距 26.1pt，与正文 19.9pt 同档 |

**表格内必须重置行距**：preamble 的全局刚性行距会让表内上下相邻两行落到同一基线（叠印）。
凡多行单元格的表，表内加：
> 表题也要罩进这个组：只有表体在组里、表题留在组外时，表题那一行
> 仍带全局刚性行距 ⇒ 表题与表格第一行只隔 4.0 pt，`bbox` 重叠 6.5×6.7 pt
> （正文末页那张"支撑材料文件清单"会渲染成「说明9 支撑材料文件清单」叠印；其余表的表题到表头基线距是 24–36 pt）。修法见 `templates/zh/*/sections/A1_materials.tex`。


```latex
{\small
  \setlength{\lineskiplimit}{0pt}%
  \setlength{\lineskip}{\baselineskip}%
  \renewcommand{\arraystretch}{1.0}%
  ...
}
```


## 两行表头的横线：**既要那条线，又不许叠印**（逐页目检项）

数据表的 `时间/s` 应纵跨两行表头、且
「到中心的距离/cm」与紧下的 `0/0.5/1/1.5/2` 之间要有一条只覆盖数据列的横线
（`\cmidrule(lr){2-6}`）—— 不许因 booktabs 的行间胶问题把这条线撤掉。
完整规则与已知坑见 `../9Paper-writing/SKILL.md`
「数据表的两行表头」一节（含基线距数据 21.45pt → 5.41pt）。

本阶段的把关动作：逐页渲染后亲眼看每张数据表的两行表头 ——
判据是"标题行与子表头行不叠印、行标签竖直居中、局部横线只走数据列"。
这一条机器查不出来（表格叠印在 PDF 里不报错），是这个阶段存在的理由之一。

## 并排双表（`\papertablehalf`）—— **别把它拆回去**

判据不是「表窄」，而是列结构与行数完全相同 —— 同一张网格的两种量。典型就是
同构的两张表（同一批时刻 / 同一批位置）：只是数值与单位不同。这类表要并排
放在同一个 `table` 浮动体里，两半各用 `\papertablehalf{表 N\quad 标题}` 包起来、
中间 `\hfill`：

```latex
\begin{table}[htbp]
  \centering
  \begin{papertablehalf}{表 2\quad 30 分钟内样品的温度（单位：$^\circ$C）}
    \begin{tabular}{cccccc} ... \end{tabular}
  \end{papertablehalf}\hfill
  \begin{papertablehalf}{表 3\quad 30 分钟内样品的浓度（单位：kg/kg）}
    \begin{tabular}{cccccc} ... \end{tabular}
  \end{papertablehalf}
\end{table}
```

**列结构或行数不同的表不要并排**（会挤）——参考件的「主要结果表 + 浓度表」列格式
不同，就是分开排的。

审版式时看到「两张表在同一个 `table` 里、各占半栏」，那是对的，不要因为
「正文都该用 `\threelinetable`」就把它拆回两个独立表 —— 拆开会白占约一页高度，
足以把正文顶到超页。判据与负对照由
`python lib/web/check_skeleton.py` 机械核（含**假设条数≤5、标题下有引入语、符号说明不写开头总述段**），跑它，别凭印象动。
