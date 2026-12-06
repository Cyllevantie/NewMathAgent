# 非数据图示、几何排版、通用绘图协议与大图小图规范

## 非数据图示：几何表达与篇幅排版

对于数学物理或空间关系问题，先阅读 docs/GEOMETRY.md（相对项目根），判断是否需要整体几何图与截面/投影配图。

**题意示意图：从题面出发，不要从"库里有哪个函数"出发。**
数理类题（运动/几何/受力/光学/空间结构/流程演化）几乎都能靠一张示意图把题意讲清楚，
它往往比多画两张流程图有用得多。做法是：

1. 先读题面，把题里真实存在的对象与关系列出来：有哪些实体、什么形状/位置、哪些量标在哪、
   什么在动/受力/受约束、哪些关系是题面给定的（只画已确认的关系，不画猜想）。
2. 为这些对象选图元——`lib.visualization.schematic` 提供通用图元，只负责画你给的东西：
   - `scene2d(xlim=..., ylim=...)` / `scene3d(azimuth=..., elevation=..., limits=...)` 建场景
   - `point` 标点、`segment` 连线（`arrow=True` 表走向）、`arrow` 画矢量（力/速度/方向）
   - `region` 画多边形区域/截面/可行域、`dimension` 标尺寸、`path` 画轨迹、`axes` 画坐标轴
   - `Scene.project()` 可把三维坐标投到视平面（正交投影，不计算遮挡）
   - 画完用 `lib.visualization.export.export(...)` 导出并登记来源
   - **`scene3d` 只适合点/线/箭头级的简单三维示意**；实体剖切、隐藏面、内部结构
     改用第五类 `fig_geometry_<part>`（见下文与 `references/physical-3d.md`）
3. 每张示意图只讲一件事，标签用题面/论文里的符号（与符号表一致），
   不要在一张图里叠三层含义；辅助线细而弱、主对象粗而深。

**数量按需分配，但先判重**：不是"全题只准画一张"，也不是"每问各画一张"。
先问这一问的几何是否真的与前面不同：只差时间窗/参数/输出、几何同构且回答同一个
问题 ⇒ **合并**成一张（同相机、同比例的双面板，或共用模型 + 参数标注）；同一模型
要讲不同问题 ⇒ 可以拆成多张，每张回答不同问题。所有问共用的方法细节通常只画一张；
若局部边界/参数化确实需要另讲，可再画一张局部图。没有几何/物理对象的子问题不配图。
判据是"这张图能不能让读者少读一段文字就懂"，而不是"总共几张"。

**演化与对比类必须用多面板，不要硬塞进一张**：
- 有"动起来"的过程（运动/传播/演化/收敛），用同一场景的两个（或多个）时刻并排表达：
  t₁ 与 t₂、初始态与终止态、迭代前与迭代后——各面板共享同一坐标范围与视角，否则读者无法比较。
- 对比类（不同参数/不同方案/优化前后）同理并排；面板标题写清各自状态（如「左：初始时刻」「右：终止时刻」）。
- 用 `schematic.scene2d_panels` / `scene3d_panels` 建共享画布，各面板按同一套坐标画；
  3D 多面板**必须共用同一 `camera` 与 `limits`**，否则形变会让对比失效。

**figure_map 里的几何面板走 research-figures 的 Scene IR**：如果几何关系是某条
claim 的面板证据（不是本节的整图示意图），先在 figure_map 面板写
`atlas: "custom:scene"` + `scene: {...}`（对象 + 关系，不写像素），用
`python skills/research-figures/director/check_scene.py --scene ... --width-mm <面板宽>`
校验；有硬的 `label_*`/几何缺陷时渲染会被拒绝。先查
`director/scenes/index.json` 的预设与机制 schematic，都不贴合才自写，
并写 `off_pool_reason`。环状站点/责任区分区直接用 `ring_voronoi`
（中心站 + n 个环向站，输出真 Voronoi 胞）；真圆弧和弧交点用
`arc`/`line_arc`/`arc_arc`；等距线用 `offset`（圆、凸多边形、折线）；
简单立体用 `extrude`（2.5D 斜投影，真相机 3D 走 `physical3d`）。图例要
放到坐标框外时用 scene 顶层 `legend_bbox` + `legend_loc`，框外注记用
`text.coords: "axes"`，并在 panel rect 留出空间。写法见
`skills/research-figures/director/scenes/README.md`。
draw.io 整图（技术路线、流程）仍走本节的 schematic/流程图路径。

**不要套现成形状**：`geometry.py` 里的 `sphere_section` 等是布局示例，不是"每道题都画球"的模板；
按本题几何选图元。若题面是纯数据/统计/优化问题（没有几何或物理对象），就不画示意图，别硬凑。

**物理立体 / 3D 剖切图不要用 `schematic.scene3d` 硬画**：它只做正交投影、
不计算遮挡，也不支持实心剖切。按第五类 `fig_geometry_<part>` 的 Route A/B 走
（见 `references/physical-3d.md`）：透明线框用 `style3d`，实心剖切用 `solid3d`，
计算结果场用 Route C（读 `figures/data`）。

## 通用绘图协议

读取项目根目录 `docs/VISUALIZATION.md` 的自定义图登记与视觉复核协议。根据本题实际方法选择图示，并登记来源、可编辑源和导出资产；目检后单独记录复核。

图中文字写成面向论文读者的方法、输入与输出；绘图报告不能用流程完成状态代替正文采用状态。

### 所有图共用数据图模块的画风与语言

数据图先读 `../research-figures/data-figures/README.md`；非数据图（**`fig_roadmap` 除外**，它按
`references/route-diagram.md` 生成）仍以 `research-figures/diagrams` 为主，只借用
`research-figures/data-figures` 的语言/画风 tokens。共同规则：

- 语言/宽度/字体以 `reports/FIGURE_CONTEXT.json` 的 `language` / `width_mm` / `font` 为准
  （例如 CUMCM 常解析为中文/160 mm/微软雅黑，英文模板常为 English/183 mm/Arial）；
  先跑 `python skills/research-figures/data-figures/scripts/resolve_context.py --write`，不要凭习惯写中文或英文标题。
- 数据图的图型、构图、配色、面板、图注文字，按 `skills/research-figures/data-figures/references/catalog.md` 与
  `composition.md` 选；`studio.py` 里已有的 recipe 直接用，不要从零手写。
- 允许把 2×2 折线改成场图/云雨/点区间/3D 曲面+投影；允许拆面板、重排、换色、改图注文字。
- **仍然不许**改 `figures/data/*`、`figures/DATA_MANIFEST.json` 的
  claims/structures/fields/statistics、`figures/*.lock.json`、`reports/CLAIMS.json`、
  `code/`、`results/`、`*.npz`、`figures/manifest.json` 的 `sources`、claim 的语义。
  spec 的布局/options/caption 归本阶段。必须动数值或口径来源时，停止并记账；
  机械地板报的 `[lock:data]` 由驱动挂起等待人工确认。⑧ 自己复核发现的数据疑点
  记入 `KNOWN_DATA_ISSUES`。
- 非数据图继续走 `research-figures/diagrams`（`fig_roadmap` 除外，见 `references/route-diagram.md`）；
  `research-figures/data-figures` 只管数据图/拼版图/机制示意，不替代 draw.io 路线图。

改完仍按原判据：重跑 `figures/make_figures.py` 重渲 + 重新登记 + 重新目检 +
`python -m lib.visualization audit` PASS；再跑
`python skills/research-figures/data-figures/scripts/figure_lock.py verify --root .` 与
`python skills/research-figures/data-figures/scripts/audit_studio.py --root .` 查锁、语言、来源数据、脚本静态项。

## 一张大图，其余一律小图（配色同源）

全文只留一张"大图"：`fig_roadmap`（论文里的图 1「分析流程图」）。它仍然破例：
可以宽、可以信息密度高；**配色不再是它独有的** —— 其余非数据图也可以沿用同一套
语义色，但尺寸仍守小图。它的位置是「问题重述」之后、「问题分析」之前
（参考件就是排在 图 1，然后才进第二节）—— 由 `9Paper-writing` 放进 `1_restatement.tex` 末尾。

### 别在登记路径之外渲染交付图（诊断用的渲染一律落 `tmp/`）

⑧ 绘图门禁会在本阶段启动时直接判 `figure_evidence_failed` ——
`env_drive: 数据、脚本、配置或图片已改变`，而逐条比对下来变的只有 `.pdf`/`.svg` 两个文件
（PNG、配置、脚本都没变）。原因：这两种格式内嵌渲染元数据（时间戳等），任何重跑都换字节 ——
只要渲染没走 `export()`/`register()`，manifest 的快照就对不上，审计必然判过期。
（⑧ 自己的探针把 `export` 换成真实现、写进交付目录，也会撞同一类。）

**规矩**：要重渲交付图就走脚本（`figures/make_figures.py` / `figures/make_flow_figures.py` ——
它们渲染完会自己登记）；只为看一眼/做对比而渲染的，输出落 `tmp/`，别碰 `figures/`。
判据：渲完之后 `python -m lib.visualization audit` 仍应为 PASS。

### `fig_roadmap` 的配色/语言：脚本一次生成对，不靠出图后再改

**唯一来源**：`skills/7Route-diagram/scripts/roadmap_style.py`。自定义
`figures/make_roadmap.py` 必须 `import roadmap_style`；
换配色只改这一个文件，所有路线图/流程图一起变。`flow1_roadmap.py` 已经这样做。

**语义色**（`roadmap_style` 封装）：输入：蓝底蓝边；共用模型：浅紫底紫边；
处理/问色：`roadmap_question_palette`；检验/校核：青绿底青绿边；
输出/结果：问色文档；判断：浅琥珀底琥珀边；开始/结束：绿底绿边。
**灰色不是语义色**：有文字的节点一律用上述语义色，灰色只允许虚线容器/箭头/辅助线。
`check_roadmap_design.py` 会把灰色节点判 FAIL，不要等出图后再手改 XML。

**语言**：图内固定词（开始/输入/共用模型/检验/结果/是/否）用
`roadmap_style.T("中文", "English")`；它和字体一起读 `reports/FIGURE_CONTEXT.json`
的 `language`/`font`。题目专有文字（指标名、工况名）仍要在生成时按模板语言写，
脚本不负责自动翻译。
**图内节点/标签不写 `x=y`**（`k=15`、`κ=5`、`迁移后 = 源值` 都不行）；用冒号/文字或
`k 15`、`κ 5`，等式留给正文（论文图注由 ⑨ 按短名词短语写）。**写完 `verts`、写 `.drawio` 之前先跑
`roadmap_style.assert_vertices(verts)`**：它会在生成阶段就拦住等号/`·`/内部文件名/
面板字母/来源注脚/灰框；`check_roadmap_design.py` 只是渲染后的第二道。

**小图同源**：`fig_flow_*` / `fig_pipeline` / `fig_model` / `fig_geometry*` 等
非数据图沿用同一套语义色；同类节点同色、同语义同色，只做语义区分，不做装饰色。
`fig_geometry*` 的物理立体图用自己的低饱和材质色，但仍不许用中性灰冒充“有配色”。

**规矩**：
1. 先生成、后登记：`figures/make_roadmap.py` 产出 `.drawio` 后直接导出 PNG/PDF；
   颜色/语言在脚本里已经是终态，不需要再改 XML 或事后翻译。
2. 换配色/换模板语言时改 `roadmap_style.py`（或 `FIGURE_CONTEXT.json` 的输入），
   重跑生成器并重出 PNG/PDF、重登记、重新目检。光重跑导出命令没用
   （导出只是把同一批旧颜色再转一遍）。
3. 判据：打开 `figures/fig_roadmap.png`，若任一有文字的节点是中性灰，或图内仍有
   与模板语言不符的说明句，说明这道没做；`check_roadmap_design.py` 会先拦一次。

栏宽照参考件写 `0.85\textwidth`，别缩到 0.7 栏（缩到七成栏宽会让节点字直接糊掉：
一张 954×1297 的竖版大图就是这么放错的）。下限由
`python lib/web/check_skeleton.py` 机械核。

**除它之外的非数据图（流程图、示意图）仍守：**

- 配色同源 —— 流程图、结构图、数据流图**沿用 `roadmap_style` 的同一套语义色**
  （输入蓝、模型紫、检验青绿、输出/起止绿、判断琥珀、问色取
  `roadmap_question_palette`），只做语义区分，不做装饰，
  且必须经得起灰度打印（明度/线型可区分，不能只靠红绿）。同类节点同色，
  跨图同一语义同色；`fig_geometry*` 物理立体图沿用低饱和材质色
  （热/湿/固体/剖面/箭头），不做高饱和装饰色。
- 几何/物理示意可以画三维（轴测） —— 圆柱、球、多层介质、
  空间坐标与方位这类本身就有三维结构的对象，用轴测图比硬压成二维剖切清楚得多。
  透视/正交要注明，遮挡要交代，投影有歧义时配一张二维剖切或投影。
  三维图的具体后端与自检见下面的「第五类非数据图」和
  `references/physical-3d.md`。
- 小 —— 普通小图（流程/结构/数据流）半栏以内（≈80mm）；**第五类物理立体图例外**：
  按 `references/physical-3d.md` 的物理立体图口径，按问题判重、不同模型分开，
  每张 **180 mm 设计画布、多视角**，正文按 163.2 mm 置入检查字号。
  小图的作用是"把一句话讲清楚"，不是第二个展台。两张同构的小图并排放
  （`9Paper-writing` 用 `\paperfigurepair`），别各占一个整栏位置。
- **节点更少**：小图节点 ≤ 8 个、层级 ≤ 3 层。节点超标的流程图应按此精简
  （核心迭代回路与终点判断保留；其余细节进正文）。

### 第五类非数据图：物理立体 / 3D 剖切示意图（`fig_geometry_<part>`）

本阶段的非数据图按用途分五类（前四类沿用原规范）：

| # | 类型 | 典型文件 | 回答的问题 |
|---|---|---|---|
| 1 | 技术路线图 | `fig_roadmap` | 整题怎么走、各问怎么分流 |
| 2 | 子问题求解流程图 | `fig_flow_q*` | 这一问的算法/判断/循环 |
| 3 | 数据处理/模型结构/指标体系/决策树 | `fig_pipeline` / `fig_model` / `fig_index_system` / `fig_decision_tree` | 数据怎么流、模块怎么连、指标怎么分层 |
| 4 | 二维几何/物理示意 | `fig_geometry_<part>` / `fig_flow_<q>`（命名模式，非固定清单） | 截面、角度、投影、二维关系 |
| 5 | **物理立体 / 3D 剖切** | `fig_geometry_<part>`（如 `fig_geometry_shared` / `fig_geometry_q4`；只有一张时可用 `fig_geometry_3d`） | 对象长什么样、内部怎么分层、边界加在哪、哪一问的几何变了 |

第五类不是给现有流程图换皮，也不是“每问一张”的装饰图。**文件名按几何部分命名**：
Q1–Q3 共用固定域就一张 `fig_geometry_shared`，Q4 动域另起 `fig_geometry_q4`；只有全题
共用一张时才用 `fig_geometry_3d` 这个单图默认名。已拆分后还留着的 `fig_geometry_3d`
是重复图，`make_geometry_split.py` 会删掉它。完整规范见 `references/physical-3d.md`。

**先决定这一问要不要画（按问判重）**：

1. 这一问有独立的几何对象吗？没有（纯判定/查表/统计）⇒ 不画。
2. 和前面某一问的几何差得多吗？只差时间窗/参数/输出、几何同构 ⇒ **合并**：
   同一相机、同一比例的双面板，或“共用模型 + 参数标注”；不要重复画。
3. 是所有问共用的方法细节吗（如有限体积控制体）⇒ 通常只画一张小图，不放进每一问；
   局部边界/参数化确实需要另讲时，可再画一张局部图。
4. 画出来能讲清一个别处讲不清的关系吗？不能 ⇒ 不画，在
   `reports/MECHANISM_DECISIONS.json` 对应 `method_id` 写 `skip:<reason>`，并在
   `reports/DRAWIO_REPORT.md` 写一句“本题无独立几何对象/与 Qx 同构，故不画”。

**方法事实与机理图决策（单一决策点）**：机理图不是“⑦ 凭感觉补一张”，也不是
②/④ 提前决定画什么。分工固定为：

- **② 提供事实**：`reports/METHODS.json` 列模型对象、变换、边界、中心数值方案、事件判据、
  数据处理链或算法回路；只写 `method_id/name/kind/problem/statement/equations/objects/relations/where_used`，
  **不写** `draw/skip/merge/integrate/figure_id/target/necessity`、`why_diagram`、
  `visual_kind` 等图决策字段。
- **④ 补充实现差异**：`reports/IMPLEMENTATION_NOTES.json` 逐 `method_id` 写
  `status/implemented_as/where/note`；只说明“模型说 X、代码实际 Y”，不做图决策。
- **⑦ 唯一决策**：先合并成 `reports/METHOD_INVENTORY.json`（仍是事实，不写决策），
  再写 `reports/MECHANISM_DECISIONS.json`：每个 `method_id` 恰好一条
  `draw` / `integrate:<figure_id>` / `merge:<figure_id>` / `skip:<reason>`。
  无配额，0 张机理图合法；`necessity=low` 不得出图；同一问题只画一次。

schema、字段与示例见 `references/mechanism-decisions.md`。已有几何/机理图必须在 inventory 里
有对应方法并在 decisions 里写 `draw`，不能留无主图；② 清单漏了它时，⑦ 可补一条 inventory
（`source_status.methods="supplemented"` + `fallback_reason`，该条 `source` 含
`reports/DRAWIO_REPORT.md`）。决策落地硬要求：`draw` 的图必须进 `FIGURE_PLAN.md` +
`figures/manifest.json`，人读 `DRAWIO_REPORT.md` 的几何/机理表或非数据图示清单至少一处有记录；
`integrate` 目标必须是正文数据图，且在 `figure_map.json` / `figures/spec/*.json` 里真有
`role=mechanism` / `role=inset` / `custom:scene` / `mechanism_inset` 面板，并写
`where_in_figure`；`merge` 目标必须在正文；`draw/integrate/merge` 目标都不能是
`absorbed_by` 的非独立 spec，也不能 `included=false`；
`skip` 写清不画代价（≥8 字）。`MECHANISM_DECISIONS.json` 是机读权威，
`DRAWIO_REPORT.md` 的表是同一轮的人读视图，draw 行必须与 JSON 对齐；同一张图多个视图写 `chain`。

**论证表与门禁**：在 `reports/DRAWIO_REPORT.md` 写「几何/机理图决策」表，
一行一个视图：`id | 类型 | 模型 | 问题 | 视图 | 回答什么 | 与谁互补 | 不画会怎样 |
符号 | 比例 | claim | 决策`。决策只能是 `draw` / `merge:<figure_id>` / `skip:<理由>`；
多视图图另写 `chain <id>: 整体→截面→…`。同一张图里两个视图回答同一个问题就是堆图，
必须删一个或合并。渲染后跑
`python skills/7Route-diagram/scripts/check_geometry_decisions.py --root .` 和
`python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage drawio`，
删图、删理由、造重复视图、写空决策都会被门禁打回。`integrate` 决策不在这张几何/机理表里
（它并进已有数据图）；在 `MECHANISM_DECISIONS.json` 写 `target` 与 `where_in_figure`，
并在对应图的 spec/figure_map 里落 mechanism 面板。

**四条渲染路线，由 agent 按内容选，不是固定模板**：

| 路线 | 适用 | 入口 |
|---|---|---|
| A 透明线框 + 2D 剖切 | 讲内部径向分层、坐标映射、边界；实体不透明会挡住内部 | `assets/physical3d/style3d.py` |
| B 实心剖切 | 实体圆柱/球/多层介质的楔形/半剖；隐藏面与剖面填充重要 | `assets/physical3d/solid3d.py` |
| C 数据场曲面/切片 | 计算结果场 $T(r,t)$ / $C(r,t)$；必须读 `figures/data`，不重算 | `research-figures` 数据图模块 + `solid3d.surface()` |
| D 交互 3D | 网页 demo / 答辩演示，不是论文静态图；交 ⑯ | ⑯ 用 `skills/16Web-demo/assets/scene3d.js` 整段内联实现（见 `skills/16Web-demo/SKILL.md`「动态三维模型」） |

同一内容可以 A/B 各做一个候选，主 agent 选一张，**不要两张都进论文**。
重要 3D 图默认 2–3 个结构候选（A 透明线框 / B 实心剖切 / 合并版）；
优先 `config/agents.json` 的 `fig-3d-candidate`，不可用时用 general-purpose。
子 agent 只写 `tmp/figures/<id>/`，主 agent 选一张定稿并串行导出/登记。

**字体 / 语言 / 宽度**：先跑
`python skills/research-figures/data-figures/scripts/resolve_context.py --write`；
从 `FIGURE_CONTEXT.json` 的 `language` / `font` 取：中文模板通常微软雅黑、英文模板通常 Arial，正文 ≥8 pt。3D 图**不得另起一套 rcParams**，与数据图、路线图放在一起时字体字号必须看不出差别。

**强制自检 10 条**（打开实际 PNG 在最终印刷尺寸看，逐条复验）：

1. 投影/遮挡写清楚；多面板共用同一相机与比例。
2. 剖面有填充/剖面线/边线，不是空壳。
3. 内部线不穿出实体；被挡住的部分不画；透明面不混成脏灰。
4. 标签不压文字/不压实体/不穿几何；引线从锚点到文字；白描边不是白底框。
5. 箭头物理方向正确（热流入、水分流出、收缩向内、通量正方向）。
6. 字体/语言/字号与其他图一致。
7. 文字完整落在画布内，最小字号 ≥8 pt。
8. 半径/长度/角度按比例；截取段注明；单位齐全。
9. 按模型合并/拆分：同模型默认合并；回答不同问题时可以拆成多张；不同模型分开。每张 **180 mm 设计画布、多视角**，正文按 163.2 mm 置入并确认字号可读；没有大片空白。
10. 同一问题不在两问各画一张；不同问题可以多张；一张图只讲一件事；图内没有解释性长句。

生成后跑 QA 并把结果写进 `reports/DRAWIO_REPORT.md`：

```bash
python skills/7Route-diagram/assets/physical3d/qa_physical3d.py \
    --pdf figures/fig_geometry_shared.pdf \
    --png figures/fig_geometry_shared.png \
    --scene figures/fig_geometry_shared.scene.json \
    --width-mm 180 --font "Microsoft YaHei" \
    --report reports/FIG_GEOMETRY_3D_QA.json
```

**每张 `fig_geometry_<part>` 都要跑一次**，`parts` 按 `shared`/`q4`/… 分别记录，
合并写进同一份 `reports/FIG_GEOMETRY_3D_QA.json`；只跑其中一张会让 ⑧ 的
`physical3d_issues` 认为报告缺项。

Route A（mplot3d）没有 `.scene.json` 时只查 PDF/PNG；标签仍按上面 10 条目检。

读取这些文件的目的不是提取数据作图，而是理解论文方法、章节结构、子问题关系和已有图表，避免重复。
