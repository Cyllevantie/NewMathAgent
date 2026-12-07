---
name: 16Web-demo
description: "把子问题的可执行结论做成功能完整、数据真实、交互流畅且具备展示级质感的交互式单页 Web 工作台（风格与配色按题面主题自主决定；仅物理/空间几何类用动态三维模型，其余默认二维交互图表）。当用户要求'做交互式系统/网页 demo/在线工具/决策卡'时使用。"
allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob, Agent
---

# 交互式系统开发（16Web-demo）

> 通用执行纪律（增量返修 / 缩比预估 / 分段落盘 / 方法标记 / 返修只动清单内）见 `../_references/stage_discipline.md`。
> 本阶段适用：一（增量返修，含 1.1 探针复用）。
> 探针留在 `_tmp/`；下一轮先 `ls _tmp/ tmp/` 复用，再补新探针。探针只作取证，判定仍逐条对当前版本核。

把建模结果做成一个真正能跑、参数可调、结果实时更新的单页 Web 工具。不是静态展示页、不是"为了截图拼的界面"——是评委/用户打开就能用的交互式系统。

## 定位与边界

- 本 skill 负责：交互式系统的功能逻辑 + 真实数据 + 交互流畅 + **主题自适应的展示级工作台 UI**（规范见 `skills/16Web-demo/references/ui-design-system.md`）；不产生“新的分析/新的数值”——系统里的每个数都能溯源到 `reports/RESULTS_REPORT.md` 或 `code/outputs/*.json`。
- 已接入正式链：作为 verify（验收、PDF 定稿）之后的末段阶段运行——PDF 先产好、用户可随时打开，web demo 在不影响论文的前提下补充交互落地。凡题含“条件/参数→结果”式可执行结论（推荐/决策/优化/预测/判定/评价类）都应产出；纯机理推导/纯证明/无可交互参数的题则跳过并在 `DEMO_REPORT.md` 说明原因。

## 触发条件（什么题适合做）

适合：有"条件/参数 → 建议/结果"式可执行结论的子问题。典型：

- 推荐/分组类：选 BMI 区间 → 显示推荐时点
- 决策类：选参数 → 显示最优方案/分组
- 判定类：输入指标值 → 显示三态判定/转介
- 预测类：调参数 → 实时重算预测曲线
- 优化类：改约束/权重 → 显示最优解变化

不适合（做了也白做）：纯机理推导、纯证明题、没有可交互参数的题。若题不适合，说明原因并建议不做。

## 产出物

```
demo/
  demo.html       # 单文件，就是提交件本身：JS/CSS/数据全部内联
  shot_*.png      # 截图存档（交付要求，见工作流第 5 步）
reports/DEMO_REPORT.md   # 功能说明 + 数据来源清单 + 交互说明 + 待用户后期美化的点
```

本阶段还动一处别处的产物（唯一的一处）：把首屏截图安进附录的
第一页（`paper_appendix/sections/A_appendix.tex` 插一行 + `paper_appendix/figures/demo_shot.*`
+ 重编 `附录A.pdf`），做法见工作流第 6 步。**正文 `paper/` 一个字都不许动。**

> **英文模板（APMCM / MCM）**：MCM 的 demo 截图留在 `demo/` 与 `DEMO_REPORT.md`；
> APMCM 默认把截图安进**主 PDF 的 A.1 Interactive Demo**（模板已留好 A.1 占位，
> demo 阶段用 `--target main` 整段写入），另编独立 `paper_appendix/` 时改走英文附录。
> 页数/附录规则按 `paper/structure.json.publication`。

**产出的就是 `demo/demo.html` 这一个文件 —— 不要拆成 `index.html` + `app.js` + `data.js` +
`style.css`。** 提交件里它独立存在、名字就叫 `demo.html`，双击即用、离线可用，所以：

- CSS 写在 `<style>` 里，JS 写在 `<script>` 里，数据直接内联成 JS 字面量/JSON
- **不得**出现任何指向本地文件的引用：`<script src="app.js">`、`<link href="style.css">`、
  `<img src="data/x.png">` 一律不行 —— 提交件里没有那些文件，页面会白屏
- 需要图表库时把整个库内联进 `<script>`（或优先用内联 SVG/Canvas 自绘）；
  不许 `<script src="vendor/chart.js">`，也不许联网 CDN（比赛现场可能没网）

> 「多文件开发 + 打包时合并」这条路走不通：`vendor/` 里的库合并不进去，
> 交付后照样打不开。从源头就产单文件最省事。
> `delivery` 会机械校验这一点：`demo/demo.html` 里出现本地引用就直接报错。
> `skills/16Web-demo/assets/scene3d.js` 是**源**不是交付件：它只以逐字内联的形式出现在
> `demo.html` 里；`demo/` 目录里不许出现引擎副本（交付检查对不上原文会当场报）。

图表：优先内联 SVG/Canvas 自绘（不依赖联网 CDN，离线也能跑）；确实要用 Chart.js 之类的库，把库整个内联进 `<script>`，不靠 CDN、也不留 `vendor/`。

## 三条纪律

1. 功能优先：参数真的能改、结果真的实时重算、交互流畅（无卡顿/无假结果）。不是静态展示。
   - **图表必须响应输入**：任何与输入参数有关的图（折线/柱状/曲线），都必须在输入变化时实时更新，并带当前状态指示——如"当前 q 位置的竖线/高亮点"、"当前选中项高亮加粗（其余变淡）"、"游标标记当前取值"。**禁止画一张静态图**让用户调了参数图却纹丝不动——那是假交互。
2. 数据真实：系统里每个数值、每条曲线都来自 RESULTS_REPORT 或 outputs，可溯源；DEMO_REPORT 里写清数据来源。**禁止**前端"编一个看起来对的数"。
3. 展示级 UI 与主题自适应：按 `skills/16Web-demo/references/ui-design-system.md` 搭建左侧编号导航 + 首屏 `01 研究概览`（Hero 横幅、代表性动态主视觉、KPI 卡、分问递进卡）+ 定制化控件的 App Shell。风格（浅色科研实验室风 / 深色精密控制台风）与学科配色由你**按题面主题自主决定**（`figures/spec/color_plan.json` 存在时主色优先与之协调），所有颜色集中在 CSS `:root` 变量；**严禁**把「运行自检」「40 次压测」或长串 `.csv/.json` 文件名直接堆在主页面底部——调试与数据溯源统一收进可折叠侧边抽屉（保留 `window.runSelfTest()`）。
   - 2D 图表必须使用整洁 1-2-5 刻度（可内联 `skills/16Web-demo/assets/chart2d.js`）、鼠标悬停 Tooltip 与完整色标，杜绝 `-0.5, 1.7, 3.9` 式小数刻度与标签裁切。

## 动态三维模型（仅物理建模类的主视图）

**判据（先判题型，再决定要不要三维，不是"看着办"）**：

- **物理建模类 → 必须三维**：模型本身含真实空间/时间结构，画出来就是物理对象本身——
  曲面/场/体（膜面、温度/浓度/应力/密度分布）、流体/机构/光路/粒子轨迹、
  物理几何或实测空间点云、响应随两三个物理参数变化的参数曲面。**每一个**这类
  子问题/页签都以数据驱动的三维动态模型做主视图（不只首屏那一个）。原有二维曲线
  **不删**（谱线/剖面能回答三维答不了的问题），降为同页辅助图。
- **非物理类 → 默认二维，不强制三维**：数据统计/回归/分类/聚类、优化/排序/判定/查表、
  指标对比与迁移路径，结论天然是一维曲线/二维散点/热图/柱状/象限/表格 ⇒ 用二维图表即可。
  非物理类**不要求**写「三维豁免」，交付检查也不要求内联三维引擎，**不要读或内联 `scene3d.js`**。
  **严禁伪三维**：禁止从高维表格里任选 3 列拼 3D 点云盒、禁止 3D MDS/PCA 连线乱麻图、禁止用 3D 框展示一维路径或平面权衡。
- **不许为了三维而三维**：编一个与模型无关的三维场景，与前端“编一个看起来对的数”同罪。真正的物理/几何题除可用 `scene3d.js` 画动态三维体/场外，也可配合 2D 物理截面/几何机制动态示意图。
- **与论文静态图同视角**：论文里的物理立体图由 ⑦ 第五类 `fig_geometry_3d` 生成
  （规范见 `skills/7Route-diagram/references/physical-3d.md`）；网页交互如果画同一对象，
  用 Route B `*.scene.json` 里的 `camera.azim/elev/zoom` 初始化视角，别论文一个角度、网页另一个。

**三维视图的硬要求**（本页有 3D 才逐条过）：

1. 可转：拖拽旋转 + 滚轮缩放真的生效（`scene.attachOrbit`），不是预渲染图片轮播。
2. 可调：参数滑块/选择器 → 场景重算重画。数据真实纪律不松动 —— 面上每个点要么来自 `results/*.json`、要么按论文模型前端现算（现算的要进 `runSelfTest()` 与落盘值对账，容差写进 DEMO_REPORT）。
3. 有指示：当前状态画在**三维场景里**（游标点/竖直读数线/高亮轨迹），不是只在旁边的数字区。
4. 有时间/相位维度就必须能动：播放/暂停/定格 + 时间轴可拖。播放控制做成**显式 ▶ 播放 / ⏸ 暂停按钮**（不要用勾选框承担播放职责），**播放时时间轴滑块要自己跟着走位**。**时间由你传入**（引擎没有时钟，不许 `Date.now` 驱动帧）；`prefers-reduced-motion: reduce` 时默认暂停；**首帧同步先画一次**，`requestAnimationFrame` 只驱动后续帧 —— 无头截图可能拍到 rAF 之前的空白画布。
5. **画布尺寸幂等**：重画流程（任何一次重画）绝不许改画布的 `width/height` 属性或 `style` 尺寸——尺寸只在初始化时定一次，重画只 `clearRect` + 重画。**这条有无头测不到的盲区，必须专门实测**：截图的浏览器 dpr=1，任何"每次重画 ×dpr"的错误在那里都是 ×1、完全隐形；用户常见 120%/125% 缩放下才会炸。自测加一条：`--force-device-scale-factor=1.25` 下连画 ~40 次，断言画布尺寸纹丝不动。典型故障：按**裸 id** 填尺寸表、查询时却传选择器 `"#id"`，查不到就回退成自引用 `[el.width,…]`，曲线图会被重复乘 dpr 成百万像素宽、撑爆容器，继续拖到画布上限后整块变白。尺寸表键与查询选择器必须同一种写法。
6. **交互隔离**：拖相机、播动画这类"只动三维"的操作，不许牵动与它们无关的图 —— 其它图要么不重画，要么（因为幂等）重画后逐像素相同。判据：播动画时去数一数，每帧被清的画布应该只有该动的那些。

**引擎（`skills/16Web-demo/assets/scene3d.js`，零依赖 Canvas 2D，约 28 KB）**：

- 读该文件，把**整段原文**原样内联进 `demo.html` 的 script 块 —— **一个字符都不改**（不许改缩进、不许重排）。交付检查按整段原文比对；回归夹具 `regression/demo3d_check.js` 对它做行为测试。要改观感走 options；真要改引擎就改源文件、把版本号 +1、重跑 ⑯ —— **不要在产物里就地改**。
- 不许 CDN、不许自造轮子、不许把引擎副本放进 `demo/`（只有 `demo.html` 里内联的那一份）。
- API 速查、两种计算架构（前端重算 / 预计算查表）接数据的写法、性能预算与降格顺序、hash 深链约定：`skills/16Web-demo/references/scene3d.md`。
- 量级差的题（膜位移 µm 对半径 3 cm）用 `scene.setScale({z: 200})` 放大**显示** —— 刻度/色标/标签保持真实值，引擎会自动落一行"视觉放大 ×N"注记；把放大量藏起来就是把显示当数据。
- `bounds` 给一次就粘住，跨参数档/跨帧不许重设（自动取景会把振幅变化归一化成"没变化"，两张截图也不可比）。
- 性能与清晰度：每帧四边形 ≤ 12000（引擎默认 `maxQuads`，超了自动降采样并在 `stats.stride` 里如实标注）。**物理曲面主视图网格 ≥64×64（极坐标 ≥64 径向×48 角向），交付时 `stats.stride` 必须为 1**；96×96=9025 片仍在预算内。粗网格（20×20/37×37）就是用户看到的「3D 网格很粗糙」，不许靠降采样交付。动画建议 64×64。拖动/滚轮只重投影 —— 贵的数据重算缓存在闭包里，参数变化才重建。不许静默掉帧，实测帧时间写进 DEMO_REPORT。
- **残影**：`scene.render()` 每帧会先 `clearRect` 并铺 `opts.bg`（默认白底）；调用方不要自己再清，也不要为了"叠加"把它关掉 —— 少清一帧就会留下上一帧的线段/曲面。

## 计算架构决策（关键：决定"流畅"与"真实"）

先判断目标结论的计算复杂度，二选一：

A. 前端重算（公式简单时优先）：插值、查表、线性/多项式、简单 logistic/指数、闭式解——用 JS 在前端直接算。最流畅、单文件、离线可用。

B. 预计算查表（公式复杂时）：需要 python 拟合/优化/数值积分/枚举才出的结果——用 python 预计算一组参数网格 → 结果，存成内联进 `demo.html` 的 JS 数据块，前端查表 + 线性插值。要保证网格够密、插值误差可忽略，并在 DEMO_REPORT 里说明插值方法。

**绝不做**：为了"看起来能算"而让前端显示与真实模型无关的假公式。若某参数无法在前端真实重算，就改为"预计算查表"，或明确标注"该参数为演示档位，非连续可调"。

## 方案面板（2–3 个候选，先选后做）

模型有 ≥2 种合理可视化/交互形态时（如三维曲面 vs 二维曲线、参数滑块 vs 情景预设），
先按 `../_references/stage_discipline.md` 八建 `.fma_panel_lock`，再用 2–3 个子 agent（调用 `config/agents.json` 已登记的 `demo-design` 角色）各写一份
**一页设计方案**；收齐后删锁，再动手写 `demo.html`：

- 每个子 agent 只写 `_tmp/demo_design/<n>.md`：可视化模态（2D 数据工作台 / 2D 几何截面 / 3D 物理模型）、主题明暗与配色方案、`01 研究概览` Hero/KPI 设计、数据映射、交互方式、三维必要性、截图计划、离线/无头可行性、风险；
- **不写 `demo/`、不写 `demo.html`、不跑浏览器**；主 agent 选 1 个（可嫁接局部）后自己实现；
- 评分：模型保真、数据可溯源、三维是否真的必要、无头截图能否复现、实现成本；
- 只有一种显然合适的形态，或子 agent 不可用 → 主 agent 自己列 2–3 条设计取舍，直接做。

## 工作流

1. 读结论与数据：读 `reports/RESULTS_REPORT.md` 对应子问题 + `code/outputs/*.json`，确定"哪些是输入参数、哪些是输出结论、输出怎么随输入变"。
2. 定计算架构：按上面 A/B 二选一；复杂公式用 python 预计算网格，写清插值。
3. 写 demo/：一个 `demo/demo.html` 写完 —— 数据块、逻辑、样式、结构都在里面（想清楚再写，别先生成一堆文件再合并）。**开工先读** `skills/16Web-demo/references/ui-design-system.md` 定下主题风格（浅色科研 / 深色精密台）、学科配色变量与 App Shell 骨架（2D 图表可按需内联 `skills/16Web-demo/assets/chart2d.js`）。**仅当题目判定为物理建模/空间几何类需要三维时**，再读 `skills/16Web-demo/assets/scene3d.js`（引擎全文，逐字内联）与 `skills/16Web-demo/references/scene3d.md`（API 与惯用型）；非物理类直接跳过 `scene3d.js`。
4. 自测：本地用浏览器打开 `demo/demo.html`，逐项验证——每个输入改动都触发正确结果更新、无 console 报错、数值与 outputs 一致。必查项：① 拖动/修改每个输入，对应的数字结果是否实时变；② 每张与输入有关的图是否随输入更新并带当前状态指示（竖线/高亮点/高亮当前项），不是静态图；③ 有没有任何"输入改了、页面某处却纹丝不动"的死角。**三维视图再过四条**：④ **每个**三维视图的每个参数档/预设都走一遍，`scene.stats()` 的 `skipped` 只许是 0（不为 0 说明有坏点被静默跳过，是数据缺口）；⑤ 拖拽转一圈 + 滚轮缩放，无 console 报错、无画面裂口；⑥ `runSelfTest()` 的输出（含与 `outputs` 的对账结果）原文抄进 `DEMO_REPORT.md`；⑦ **dpr 幂等实测**（无头截图 dpr=1，这类病**只有它抓得住**）：`msedge --headless=new --disable-gpu --force-device-scale-factor=1.25 --virtual-time-budget=8000 --dump-dom "file:///…/demo.html#…"` —— 页面里连画 ~40 次后断言**所有画布**的 width/height/style 尺寸纹丝不动（探针：`for(i<40) 重画();` 再把尺寸写进隐藏元素，grep 出来对账；写法见「画布尺寸幂等」）。⑧ **数据块点数与区间自检**：内联的预计算网格逐条查 min/max/越界计数，且"邻域半宽 8×ζf"这类**注记要与生成参数同源**（探针里半宽多乘一个 f0 会产生大量越界点，画布裁掉后肉眼无异常，只有自检能拦）。
   **浏览器执行回执**：按 [交互探针](references/browser-probe.md) 写 `demo/BROWSER_PROBE_SPEC.json`。选择一个真实控件和一个会变的可见数值，前后状态与本题已有 JSON 结果对账。调试用 `python -m lib.delivery demo-probe`，驱动在本阶段结束时复验并产出 `demo/BROWSER_PROBE.json`。
5. 截图存档（交付要求，不是可选）：用 headless 浏览器给 demo 截图，存进 `demo/`，并在 `DEMO_REPORT.md` 里列出每张截图对应的状态。
   - 至少 **3 张**：①首屏默认状态（**若本页有物理三维主视图，必须用三维主视图**——它是附录 图 A1 的图源；
     非物理类用该页主视图即可）；②拖到某个有代表性的非默认输入后的状态（要能看出数值/图随输入变了）；③（若有多个子问题/视图）切换/展开后的状态。
   - **三维视图先定格再拍**：动画不定格时两张截图抓到不同帧、不可复现 —— 用 `#…&t=<相位>&play=0` 定格、参数与相机角也全部走 hash（`&az=&el=&dist=`），截图命令照抄得出来。
   - 有三维视图时，截图里至少一张要**转过相机**或参数状态明显不同（转一度不算，要一眼看出转过去了）——这就是"可转/可调"两条硬要求的截图证据。
   - 命令里带上 **`--force-device-scale-factor=1.25`**（按常见 120%/125% 缩放拍）：它顺带让"每次重画 ×dpr 连乘"那类病在截图轮就露头（dpr=1 会把它完全藏住）。每个三维视图各拍一张主状态，别只拍首屏那个。
   - 命令（无需装 Playwright；先把 `demo/demo.html` 的绝对路径求出来再拼 `file://` URL，
     别在提示里留 `<绝对路径>` 这样的占位符直接抄）：
     - Windows：`msedge --headless=new --disable-gpu --force-device-scale-factor=1.25 --window-size=1400,900 --screenshot=demo/shot_1_default.png "file:///<abs>/demo/demo.html"`
       （Edge 不在 PATH 时用 `"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"`）
     - Linux：`chromium --headless=new --disable-gpu --force-device-scale-factor=1.25 --window-size=1400,900 --screenshot=demo/shot_1_default.png "file:///<abs>/demo/demo.html"`
       （或 `google-chrome`；容器里加 `--no-sandbox`）
       Edge/Chromium 都找不到时，`runtime/doctor.py` 的 `msedge` 项会进 `warnings`；
       **不要静默跳过截图**：⑯ 的交付要求包含 `demo/shot_*.png`，缺图要明确写进 `DEMO_REPORT.md`。
     - macOS：`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new …`
     - 真一个浏览器都没有时：写一份 `demo/自测记录.md` 说明"没有可用的 headless 浏览器"，
     并把①的判据改成人工清单（列出你逐个改过哪些输入、预期什么变化），**不要**用
     `DEMO_REPORT.md` 里一句"已截图"糊过去 —— 没有截图就等于这一条没做。
   - **截图必须能看出交互生效**（图上带当前输入值/高亮点），不能是两张看起来一样的图。
   - 这些截图是交付物的一部分（随 `demo/` 进产物的 `其余文件/`），供用户放进论文或答辩材料。
6. 把 demo 整段安进 `附录A.pdf` 的最前面（标题 + 图 A1 + 一段介绍） ——
   参考件的附录首页就是：

   ```
   demo 交互式网页与工程实现展示         ← 与 A.x 同级的小节标题（参考件同为 14.9pt 粗体）
   图A1：交互式网页截图
   页面把论文的建模链路（统一建模内核→结构命题→逐问求解→结果核验）整条做成了可交互的形态：……
   工程可用性：交付件为单个约 0.8 MB 的离线 HTML 文件，无 CDN、无外部请求……
   A.1  原有附录小节                        ← 原有小节完整地跟在后面
   ```
   标题不带括号：参考件原样是「（展示）」，**不要照抄参考件**。

   ① 先写介绍：把 demo 的说明写进 `_tmp/demo_intro.tex`（纯文本、UTF-8）。照参考件的路子，
      分几个自然段讲清四件事 —— 这是什么（一句话）、方法贯通可视化（把论文的链路做成了
      哪几个页面/视图，**若本题/本页有三维主视图，要在这一段里点出来**：可旋转、随参数实时重算、时间可定格）、
      稳健性与负对照（哪些页是拿来证伪的）、工程可用性（文件多大、
      离线双击即用、深链、配套多少项回归）。**每一条都要对得上你自己的 `demo.html` 与
      `DEMO_REPORT.md`**：页数、视图数、文件大小、回归项数一律用你自己数出来的实际值，别照抄参考件的数字。
      长度 **400–800 字**为宜（参考件约 600 字）。**不要数学公式、不要 `%`**（脚本会把裸 `%` 转义，
      但你干脆别写更省事）。
   ② 再一条命令安进去：
   ```bash
   python lib/web/appendix_demo_figure.py --png demo/shot_1_default.png --intro _tmp/demo_intro.tex
   cd paper_appendix && xelatex -interaction=nonstopmode main.tex && xelatex -interaction=nonstopmode main.tex
   ```
   - **不要自己去改 `A_appendix.tex`**。附录的图号是手打的纯文本（`\appfigure` 用 `\caption*`，
     不产生编号），在最前面插一张新图要把后面 7 张连同 6 处行文按号指路一起顺延；而且这几段要
     整段可替换 —— 脚本按注释界标整段摘除再插入，幂等（本阶段重跑不会插出第二段）。
   - 标题、图题、编号由脚本按 `paper/structure.json.language` 写死：中文
     `demo 交互式网页与工程实现展示` / `图 A1：交互式网页首屏`；英文
     `Interactive Web Demo and Implementation` / `Figure A1: Interactive web demo (first screen)`。
     `--intro` 为空的会被脚本拒绝（只放一张光图不算数）。
   - 位置是「所有 A.x 小节之前」，不是"A.1 标题之后"。插在 A.1 标题与它的正文之间会
     把 A.1 劈成两半。参考件里 demo 是自成一段打头、A.1 完整跟在后面。
   - 编译完目检第一页：demo 标题 → 图 A1（整栏）→ 介绍；翻到 A.1 时，它的标题下面紧跟着
     就是它自己的正文，中间没有图。其余图顺延成 A2…A8，无重号无跳号。`xelatex` 跑两遍。
   - 为什么这一步由本阶段做、而不是回退到 ⑭：⑯ 排在 ⑭⑮ 之后，而这张图只有本阶段才产得出来。
     `附录A.pdf` 没有哈希绑定（`lib/publication/checks.py` 只绑 `paper/main.pdf`），重编它不
     破坏任何绑定；本阶段收尾时驱动会自动重打包交付件，提交包里那份 `附录A.pdf` 会跟着更新。
   - **正文一个字都不许动** —— 本阶段只进附录；CUMCM 正文按 30 页额度，英文模板按
     `paper/structure.json.publication`，MCM 没有独立附录时只留 demo 目录。
   - **APMCM 主 PDF（默认）**：A.1 已由模板预留，命令改用 `--target main`：
     ```bash
     python lib/web/appendix_demo_figure.py --target main --png demo/shot_1_default.png --intro _tmp/demo_intro.tex
     cd paper && xelatex -interaction=nonstopmode main.tex && xelatex -interaction=nonstopmode main.tex
     ```
     它把截图复制成 `paper/figures/fig_demo.pdf` 并把 A.1 整段替换成
     「Interactive Demo → 介绍 → 截图」；A.2/A.3 等原有小节保持不动。**主 PDF 是
     哈希绑定的**：重编译后按 `python -m lib.publication check` 的提示重绑
     `paper/page-map.json`（以及公式复核的 PDF SHA）；独立 `附录A.pdf` 重编即可。
7. 写 DEMO_REPORT：列出每个交互项对应的数据来源、计算方式（重算 or 查表+插值）、截图清单，以及**视觉主题与配色说明**（所选明暗风格、学科主色与理由）。另加一张**三维视图清单**：每张三维视图的 模型方程来源 / 数据来源 / 可调参数 / 网格分辨率与每帧四边形数（`scene.stats()` 的实测值）/ 是否用了视觉放大（用了就写明倍数与理由）。若整题非物理类且主视图是二维图表，写一行 `主视图：二维图表（非物理建模类）` 即可；不再要求三维豁免。

## 参考

- 设计系统与 2D 规范（必读）：`skills/16Web-demo/references/ui-design-system.md`
- 零依赖 2D 工具（按需内联）：`skills/16Web-demo/assets/chart2d.js`
- 图表规范：`../_references/math_modeling_norms.md` 的"图表与可视化"小节。
- 若系统需要技术路线图/架构图，用 `../research-figures/diagrams/README.md`。
- 三维引擎（物理三维类必读）：`skills/16Web-demo/references/scene3d.md` —— API 速查、两种计算架构接数据的写法、性能预算、hash 深链与截图定格约定。
