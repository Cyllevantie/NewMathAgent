# ⑦ 执行工作流程与 DRAWIO_REPORT 模板

## 工作流程

### Step 0a: 跨阶段叙事分镜 (`reports/FIGURE_STORYBOARD.md`)

在渲染任何图之前，先通读上游文档构建全篇叙事分镜，打通 ④→⑦→⑨ 的论证链路（不颠倒 ⑦→⑧→⑨ 顺序）：
1. 读取 `reports/ANALYSIS_MODELING_REPORT.md`、`reports/RESULTS_REPORT.md`、`reports/ROBUSTNESS_REPORT.md`（若存在）、`reports/CLAIMS.json`、`reports/METHODS.json` 与 `reports/IMPLEMENTATION_NOTES.json`（含 `added_methods`），并运行 `python skills/research-figures/director/mechanism_select.py --root . --markdown` 获取方法/几何图候选建议。
2. 按章节/子问题列出核心论点，标明每张数据图主推结论与推荐的**单图富集选项**（`zoom_inset` / `threshold_band` / `stat_note` / `callouts` / `color_mode: "sequential"`）或 `1×2` 并排对照关系。
3. 逐项核对 `references/mechanism-decisions.md` 的 **5 类理解摩擦触发器**，对代码阶段新引入的复杂算法、空间边界或坐标映射主动登记为机理示意图需求（写入 `METHOD_INVENTORY.json` / `MECHANISM_DECISIONS.json`）。
4. 将分镜落盘到 `reports/FIGURE_STORYBOARD.md`（章节 | 图 ID | 核心论点 | 视觉形式/富集选项 | 关联方法/触发器），供本阶段选型与 ⑨ 写作对齐章节叙事。

### Step 0: 先渲染数据图（本阶段是唯一渲染者）

按上面「数据图渲染」与「出图工作流」两节：验锁 → 先跑 `render_specs.py` 与
`render_composites.py`（composite_plan v2）→ 再按 FIGURE_TASKS 补 custom → 自评 →
定稿串行 `save_figure`。**数据图没渲完，不要开始画 draw.io** —— ⑧ 的一等公民是数据图，
非数据图是配角。

### Step 1: 盘点已有图表和需求

先读取以下文件（存在则读取）：`reports/ANALYSIS_MODELING_REPORT.md`、`reports/RESULTS_REPORT.md`、
**`reports/FIGURE_TASKS.md`**（④ 的任务清单）、`reports/METHODS.json`（② 的方法事实）、
`reports/IMPLEMENTATION_NOTES.json`（④ 的实现差异）、`figures/` 目录列表。
若本轮是返修，不要读旧 `reports/FIGURE_PLAN.md` 当输入（它是本阶段输出）；最终用
`build_figure_plan.py --root . --write --force` 从 manifest/spec 重建，再按本轮复核结果
修 `章节`/`放置`/`备注`，不要沿用旧 `placement`/`absorbed_by`。

> `FIGURE_TASKS.md` 是本阶段的任务清单来源之一：`4Coding-and-computation` 会在里面
> 点名「本轮哪些非数据图资产需要重画、画成什么样」（尤其**换配色时受影响的 `.drawio`** ——
> 那些图的颜色烤在文件里，`config/visualization.json` 碰不到它们）。不读它就会漏活：
> 全局换现代配色时，三张示意图会自动跟上，而 `fig_roadmap` 一个色都不会换 ——
> 不是不想做，是任务清单里没有这一项。

然后从前序文档提取非数据图需求，输出一个清单：

```text
DRAWIO PLAN CHECKLIST:
[ ] fig_roadmap      技术路线图，放在问题重述/绪论
[ ] fig_flow_q1      问题一求解流程图
[ ] fig_flow_q2      问题二求解流程图
[ ] fig_flow_q3      问题三求解流程图
[ ] fig_pipeline     数据处理流程图
[ ] fig_model        模型结构/变量关系图
```

清单不是固定模板，要根据题目实际删减或增补。不要为了凑图生成无意义图示。

### Step 2: 判定图类型

常见图示选择：

| 图类型 | 文件名建议 | 适用场景 |
| --- | --- | --- |
| 技术路线图 | `fig_roadmap` | 展示整体解题路线、章节逻辑、方法串联 |
| 子问题求解流程图 | `fig_flow_q1`, `fig_flow_q2` | 展示单个子问题的输入、判断、算法、输出 |
| 数据处理流程图 | `fig_pipeline` | 展示数据清洗、特征构造、建模输入 |
| 模型结构图 | `fig_model` | 展示模块关系、变量关系、模型层次 |
| 指标体系图 | `fig_index_system` | 展示目标层、准则层、指标层 |
| 决策树/规则图 | `fig_decision_tree` | 展示分类规则、设备选择、策略分支 |
| 物理立体/3D 剖切示意图 | `fig_geometry_<part>`（单图可用 `fig_geometry_3d`） | 对象本身有三维结构（圆柱/球/多层/空间机构），需要表达内部结构、剖面、层位或三维场 |

`fig_roadmap` 按 `references/route-diagram.md` 的结构规范生成，**首选「问题路由树」**：
共用输入/模型 → 真实条件（菱形，出口标「是 / 否」或真实工况）→ 各问分支 → 每支方法小框与结果文档。
若题目各问是并列关系、没有真实路由条件，改用 **「X 问泳道」**：顶部共享输入/模型母线，
每问一条纵向泳道（窗口 → 方法小框 → 真实判据 → 输出），底部检验母线汇合。
**禁止时间轴版式**（技术路线图不按时间推进）；图内不出现解释性旁白、图例、注、脚注、总结条。
**字体 / 语言 / 宽度跟数据图走**：先跑 `python skills/research-figures/data-figures/scripts/resolve_context.py --write`，
按 `language` / `font` / `width_mm` 画（中文模板通常微软雅黑/160 mm，英文模板通常 Arial/183 mm；
以 `FIGURE_CONTEXT.json` 实际值为准），字体字号跟数据图走，不因换结构就单独换字体。

**旧产物一律重画**：`figures/fig_roadmap.drawio` 若与 `references/route-diagram.md`
的结构规范不一致，改名留档后重画；不许在旧 XML 上改两笔交差。
重画后重新导出 PDF/PNG、`python -m lib.visualization register` 重登记、重新目检 ——
只换 `.drawio` 不重导出不算。

不要用 DrawIO 画这些图：

- 结果对比柱状图
- 预测误差曲线
- 灵敏度曲线
- 相关性热力图
- 分布图和箱线图

### Step 3: 生成 DrawIO 源文件

每张图一个 `.drawio` 文件，放在 `figures/`。

DrawIO 内容要求：

- 文字语言与论文语言一致。
- 节点文字短，必要时双行，不堆长句。
- 同类节点样式统一。
- 箭头方向清晰，避免交叉。
- 图中不写大段解释，解释留给论文正文。
- 不使用装饰性阴影和过度渐变。

生成大 XML 时，分段写入，避免截断。示例：

```bash
mkdir -p figures
cat << 'XMLEOF' > figures/fig_roadmap.drawio
<mxfile>
  <diagram name="Page-1">
    <mxGraphModel>
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <!-- nodes and edges -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
XMLEOF
```

### Step 4: 导出 PDF（本机无 DrawIO CLI 时，用 matplotlib 兜底画图，见 Step 4b）

优先用可用的 DrawIO 命令导出 PDF：

```bash
DRAWIO_BIN="$(command -v drawio 2>/dev/null || command -v draw.io 2>/dev/null || command -v draw.io.exe 2>/dev/null || true)"
if [ -n "$DRAWIO_BIN" ]; then
  "$DRAWIO_BIN" --export --format pdf --crop --output figures/fig_roadmap.pdf figures/fig_roadmap.drawio
else
  echo "DrawIO command not found; use matplotlib fallback (Step 4b)."
fi
```

如果无法导出 PDF，且没有 DrawIO，**必须走 Step 4b 的 matplotlib 兜底**，不得只留 `.drawio` 源文件就收尾。

### Step 4b: matplotlib 兜底绘制（本机默认路径，DrawIO 不可用时必走）

DrawIO 导出不可用时，用 Matplotlib 生成矢量 PDF。解释器从 config/runtime.local.json 读取。

根据 Step 1 已确认的清单生成，子问题数量和节点内容均取自本题报告。没有独立解释价值的流程不单独画图。

节点形状与配色按"节点类型"定，而不是随手挑（这样读者不看文字也能认出这是输入还是判断）：

本表只是语义映射，色值一律从 `config/visualization.json` 现取，与「小图同源」同一套，不是 Step 4b 专属配色。

| 节点类型 | 形状 | 填充/边框（语义键） |
| --- | --- | --- |
| 输入数据 / 已知条件 | 平行四边形 | `grid` 浅底 / `line` 边 |
| 过程 / 处理步骤 | 圆角矩形 | `grid` 浅底 / `palette[0]` 边 |
| 判断 / 条件分支 | 菱形 | `#FFF7E6` 浅琥珀底 / `#B45309` 琥珀边（不用红色；红只给失败/告警） |
| 模型 / 算法模块 | 矩形 | `box` / `line` |
| 输出 / 结论 | 圆角矩形（加粗边框） | `grid` / `ink` |
| 反馈 / 迭代回路 | 虚线箭头 | `line` / `aux` |

其余纪律：
- **分区**：用虚线圆角矩形把图分 2–3 个区（如"数据输入 / 模型构建 / 结果输出"），每区一个淡色底 —— 别把所有节点摊成一个平面。
- **主色 ≤ 5 种**；同类节点必须同色同框。
- 箭头要带语义（输入/输出/反馈/迭代），不做纯连线。
- 方向全图统一（自上而下 或 自左向右），不要一半横一半竖。
- 判断分支的"是/否"标注在箭头旁。

matplotlib 画流程图要点：

- 用 `matplotlib.patches.FancyBboxPatch` 或 `Rectangle` 画节点框，`annotate` 画箭头；`fig.add_artist` 布局。
- 字体/语言按 `reports/FIGURE_CONTEXT.json`：`language=zh` 用配置的中文字体并设 `axes.unicode_minus=False`；`language=en` 用 `font` 指定的英文字体。不要在图脚本里默认中文字体。
- 矢量输出：`plt.savefig('figures/fig_roadmap.pdf', bbox_inches='tight')`，不写图内大标题（标题交论文 caption）。
- 节点文字短（≤10 字/行，必要时双行），同类节点同色同框，箭头单向清晰、避免交叉。
- 颜色按 `config/visualization.json` 的语义键取（低饱和、灰度可读），不用装饰性阴影/渐变；风格与 4Coding-and-computation 数据图一致（引用 `../_references/math_modeling_norms.md` 图表规范）。

写一个 `figures/make_flow_figures.py` 统一生成已选图（分段写，别一个超长脚本），执行后自检每个 PDF 非空且 `pdfinfo`/文件大小 > 1KB。生成失败就修脚本重跑，不要在报告里空口说明。

### Step 5: 自检和修复

每张图必须检查：

- DrawIO 路径保留非空 `.drawio`；Matplotlib 兜底保留可复现源脚本。
- **渲染器必须落盘**：`reports/DRAWIO_REPORT.md` 的「导出与自检记录」写一行
  `renderer: drawio` 或 `renderer: matplotlib`。**只写 `渲染器：make_roadmap.py`
  这类脚本名不算** —— 脚本本身不说明它最终走的是哪条渲染路线。走 matplotlib 时同时写清
  “为什么没有 DrawIO”、生成脚本路径、以及 PDF/PNG 的复核结果 ——
  不允许“静默换一条渲染路线”而不留痕迹（换机时这一条决定图会不会长得不一样）。
  收尾跑 `python skills/7Route-diagram/scripts/check_renderer.py --root .`，
  非零就是报告没写清，补完再交。
- 若导出成功，`.pdf` 文件非空。
- 节点没有明显重叠。
- 箭头不穿过核心节点。
- 字号、颜色、边框风格一致。
- **文本不许溢出它所在的框、也不许压到框线**。在脚本里量、不靠目测：文本的 `get_window_extent()`（matplotlib）
  或 drawio 里的文本几何，与所在框的矩形比一遍；越界就缩字号 / 改短文案 / 加宽框，别把字塞出去。
  位图层没有这条判据（`quality.texts_overlap` 只查字压字，见 `docs/KNOWN_GAPS.md` 附录里的「待办 8」）⇒ 生成期自检是唯一防线。
- 文件名和图意一致。
- 没有与 `4Coding-and-computation` 的数据图重复。

发现问题要修 `.drawio` 并重新导出，不要只在报告里解释。

### 5.1 大流程图（fig_roadmap）的强制自检回路

`fig_roadmap` 生成/导出后，必须打开实际 PNG 逐框检查，发现问题就改脚本/XML 再渲染，
直到下面 8 条全过；每轮把「第几轮、改了哪些框、复验结果」写进 `reports/DRAWIO_REPORT.md`。
**不许只跑 `check_layout.py` 就收尾** —— 它不查文字是否居中，也不查框是否比文字大太多。

1. **文字居中**：每个框内文字块的水平中心与框中心偏差 ≤ 4 px（或 ≤5% 框宽），
   垂直中心偏差 ≤ 4 px（或 ≤5% 框高）。不居中就改 anchor/坐标，或把框缩到文字大小。
   按框坐标与文字包围盒量，不要靠目测「差不多」。
2. **文字不溢出**：每行都落在框线内，左右留白 ≥ 4 px；长句换行，字号不低于 9 pt。
3. **起止居中**：开始对准第一个框的中心，结束对准最后一个框的中心；箭头垂直进入/离开。
4. **菱形真分支**：每个菱形都有真实出口标签（是/否或真实工况）；没有「按题切片」这类伪判断。
5. **箭头连接**：从框边到框边，不悬空、不穿过**实体框**（容器虚线边允许穿过）、不绕圈、不在框内拐弯。
6. **无解释性文字**：图内没有整句解释、图例、注、脚注、总结条；只有节点事实和分支标签。
7. **并列拆框**：一个框里不塞并列项；大框只做容器，容器内每项有自己的小框。
8. **空白与对齐**：同列同宽、同行同高、间距统一；没有大片空白或明显偏心。

### Step 6: 写生成记录

创建 `reports/DRAWIO_REPORT.md`，至少包含：

```markdown
# 数据图与非数据图示生成报告

## 数据图清单
| figure_id | claim | recipe | 宽度 | 锁定状态 | 状态 |
| --- | --- | --- | --- | --- | --- |

## 选图决策
| figure_id | claim | 数据形态 | 候选 recipe | 淘汰理由 |
| --- | --- | --- | --- | --- |

## 自评（1–5 分）
| figure_id | claim 支持 | 信息密度 | 可读性 | 灰度 | 语言/统计 | 冗余 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- |

## 渲染后自检（⑦ 先判）
| figure_id | 图例/直标 | 物理量配色 | 密度/线宽 | 末行居中 | auto_issues | 结论 |
| --- | --- | --- | --- | --- | --- | --- |

## 本轮改动面（返修时）
| figure_id | 原问题 | 改法 | 复验 |
| --- | --- | --- | --- |

## 非数据图示清单
| 文件 | 类型 | 来源依据 | 用途 | 状态 |
| --- | --- | --- | --- | --- |

## 3D 物理立体图自检（有 fig_geometry* 时）
| figure_id | 路线 | 投影 | 标签越界/压实体 | 剖面/隐藏面 | 与同构问是否合并 | QA 报告 |
| --- | --- | --- | --- | --- | --- | --- |

## 未生成图示及原因

## 导出与自检记录

## 给论文阶段的嵌入建议
```

方法清单与机理决策以 `reports/METHOD_INVENTORY.json` / `reports/MECHANISM_DECISIONS.json` 为准；
`DRAWIO_REPORT.md` 的几何/机理表是其中 draw 决策的人读视图，不能与 JSON 冲突。
嵌入建议只说明每张图适合放入哪个章节和建议 caption。最终的图表插入代码（LaTeX 的 `\paperfigure` / `\paperfigurehere` 宏）由 `9Paper-writing` 根据论文结构决定。
