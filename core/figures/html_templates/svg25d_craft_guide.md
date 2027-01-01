# 扁平 2.5D 矢量机理图工艺指南（HTML + SVG + KaTeX）

本指南用于 `svg25d` 机理画手绘制 **Nature / Science / BioRender 风格的哑光扁平 2.5D 多面板矢量机理图**，天然支持图工作台的 **平面拖拽直编** 与 **毫秒级实时换色**。

---

## 一、核心视觉与排版红线（必须全部遵守）

1. **多面板物理拼图构图（对标顶刊组合机理图 — 严禁单图配公式墙或拼贴数据折线图！）**
   - 纯白背景 `#FFFFFF`，无 `图 X` / `Fig. X` 外标题、无重黑外框。
   - **主推 2–3 面板互补拼合**（自由排布左右或主副结构，全图 ≥85% 面积为具象几何与物理结构）：
     - **`(a)` 主面板（扁平 2.5D 宏观装配 / 三维剖切视图）**：只聚焦 **3–4 层核心宏观构件与空间拓扑**，物体靠 **顶面最浅 / 正面中亮 / 侧壁微暗** 的三面哑光受光、柔和白色棱线高光（`stroke="rgba(255,255,255,0.72)" stroke-width="1.1"`）与轻盈浅灰投影（`fill="#94A3B8" opacity="0.16"`）呈现清爽立体感；
     - **`(b)` 副面板（2D 正交局部放大剖面 或 简洁 2.5D 局部分解特写）**：把精细内部构造（如磁极—气隙—线圈闭合磁路、空气弹簧内部阻尼、有限体积径向微元、截断边界与法线角等）抽离放大，画得一清二楚，绝不硬挤进 `(a)` 的狭小区域；
     - **`(c)` 按需补配（物理约束 / 可行域 / 子系统阵列或控制链路图）**：如上下止点几何可行域轴、多路并行阵列、阈值表盘或耦合反馈环；
   - **严禁把数据折线图当成机理图标配**：除非用户明确指定补绘定量曲线，否则副面板一律画 **2D/2.5D 局部剖面、约束域或物理子系统示意**，不要硬塞一张生硬的 $x$-$y$ 折线小卡片来填空白。
   - **严禁退化成 3–5 张圆角卡片连箭头的流程图**。
2. **全面封杀任意位置的「公式墙」（无论有无外框！）**
   - **无论底部、左侧还是右侧，无论带框还是无框，严禁堆砌 $\ge 3$ 行的独立公式列表块或方程推导栏**（绝不允许把整篇论文的方程组竖排在图侧空白区凑版面！）。
   - 公式仅以 **1 行极简物理关系** 紧贴对应物理部件、受力箭或边界标注（例如 `$h=h_0-z_f$`、`$F_{mi}=CI|I|/h^2$`、`$h(T_\infty-T_s)$`），整图保持简洁克制，完整推导留给论文正文。
3. **全图实时换色绑定（零硬编码彩色十六进制）**
   - 所有彩色实体、光束、通量箭头、梯度填充一律绑定到系统自动注入的 `:root` 主题阶梯变量（附中性兜底色），切色板时整张 2.5D 立体层次与 2D 局部剖面自动同步联动：
     - 顶面 / 高光面：`var(--c1-soft)`、`var(--c1-light)`
     - 正面受光面 / 渐变中段：`var(--c1-mid)`、`var(--c1)`
     - 侧壁背阴 / 暗边：`var(--c1-dark)`
     - 高对比标注字色：`var(--c1-ink)`（`--c2..--c6` 同理）
     - 连续物理场（温度 / 含水率 / 场强径向梯度）：`var(--cmap-1)` ~ `var(--cmap-8)`
   - SVG `<stop>` 用内联样式写：`style="stop-color: var(--c2-light, #FCA5A5)"`；中性结构灰（平台/底座/导轨/引线）使用 `#F8FAFC` / `#E2E8F0` / `#CBD5E1` / `#94A3B8` / `#64748B`。
4. **图工作台平面直编三层 DOM 结构**
   - **底层 `<svg class="scene" viewBox="0 0 960 520">`**：全画布主 2.5D 几何场景（占画布 ≥68%，工作台自动设为点击穿透，防误拖歪几何体）；
   - **中层 `<svg data-edit="illustration">`**：独立嵌入的 `(b)` / `(c)` 互补副面板（2D 正交局部放大剖面、约束域/止点示意、子系统物理阵列等；工作台支持整块平面拖拽微调）；
   - **顶层 `<div class="lbl" data-edit="text|formula">`**：面板标题 `(a)` / `(b)`、部件引线标注与紧凑底部图例条（`data-edit="card"`，支持工作台平面拖动与双击改字）。
5. **字号与 KaTeX 清晰度（960px 基准画布 → 160mm 印宽，`1px ≈ 0.4725pt`）**
   - `.fig { position: relative; width: 960px; height: 480–560px; background: #FFFFFF; overflow: hidden; }`
   - `.lbl { font-size: 17px; line-height: 1.32; }`、`.lbl .sub { font-size: 16.5px; }`、`.katex { font-size: 1.05em !important; }` → 保证正文 ≥ 7.0pt、KaTeX 上下标 ≥ 5.5pt（零 `math_script_too_small`）。
   - 标注放在干净留白通道并用细点端引线（`stroke="#64748B" stroke-width="1.2"`）指向部件；**严禁**压盖几何体，**严禁**贴白色矩形框遮挡光线或结构线。

---

## 二、画前 S.P.A.C.E. 物理锚点自检 + `iso_kit.py` 参数化 3D 建模（强烈推荐！）

### 2.1 画前 S.P.A.C.E. 与反模式硬红线（先写进 `plan.md` 再落笔）
1. **Support（支撑与固定参照）**：逐一正面声明“谁坐在谁上、谁相对大地固定（`role="fixed"`）”。**严禁**将宽大上体（如车体）单柱偏心悬挑在角落；**严禁**把外部固定导轨画成坐在运动底座上。
2. **Attachment（精确接触点与着力点）**：每个受力箭（$F_e$、$F_k$、$mg$）必须落在真实作用部件的中轴或接触面上；电磁线圈必须按 `back -> core -> front` **前后包裹铁芯**（用 `scene.coil(...)`），**严禁**贴成侧面孤立橙块。
3. **Constraint（等长对称与坐标统一 — 对应 `anatomy` 高频反模式）**：
   - **严禁半空断头线（Lines that stop in mid-air）**：所有光锥、溢出射线、尺寸引线必须从共同顶点出发或准确落在实体表面，绝不允许画凭空漂浮的平行短虚线！
   - **严禁射线/管线穿实心阻挡体**：未命中射线必须绕过集热器/障碍物边缘，命中射线必须止于受光面。
   - **严禁在局部 `<svg viewBox>` 里误写全局 `960px` 坐标**：`printpage.py` 的 Live-DOM 审计会对越界 `<line>/<path>/<polygon>` 触发硬阻断错误 `svg_primitive_out_of_viewbox`。
   - **严格等长对称 & 闭合回路自洽**：反射角 = 入射角，镜面法线 $\mathbf{n}$ 垂直镜面并平分等长入/反射光锥（直接用 `OrthoPanel.reflect_pair` / `ray_fan`）；闭合磁通/循环流处处首尾相接（左右双气隙箭必须**一上一下**，直接用 `flux_loop` / `closed_flux_loop`，绝不违背 $\nabla\cdot\mathbf{B}=0$）。
   - **符号方向文字 ↔ 公式代数自洽 + 受力箭不重叠不漏标**：每处方向文字（如「上移/下移」「向上/向下」）必须与旁边公式做一次代数核验（例如写 $h=h_0-z_f$ 时，$z_f$ 增大导致间隙 $h$ 减小到 $0$，因此 $z_f$ 必为**向上位移/上移**，严禁错写成「下移」！）；气隙内的磁通线与受力箭左右错开，作用力/反作用力成对出现时必须分别标明 `$F_e$` 与 `$-F_e$`，且 `(a)` 中画出的每个受力箭都应清晰可见并配有对应标注。
4. **单视图复杂度上限 & 自动 3 轴 Painter's Order**：`(a)` 主 2.5D 视图只放 3–4 层宏观构件，精细内部构造抽到 `(b)/(c)` 2D 正交剖面；`iso_kit.IsoScene` 已按 X/Y/Z 三轴分离平面自动完成精确前后与上下遮挡排序（长导轨自动位于前侧抱轨立柱之后、后侧立柱之前，夹层支撑件严禁后画**反压**切进上方实体前壁），严禁手写 SVG 造成立柱被导轨切穿。

### 2.2 推荐工作流：PS 分层建模 + 先灰模定型再叠图层（`iso_kit.py` + `--draft`）
沙箱目录已自带零依赖 `iso_kit.py`，**不要手算等轴测像素坐标**！推荐按 **Photoshop 图层思路** 写一份参数化 `build_svg.py`，并采用 **两步先灰模定型再叠图层** 流程：

1. **五层显式语义图层（按序声明，杜绝漂移与错位）**：
   - **Layer 1 `skeleton`（先画骨架与共享锚点）**：先用 `scene.anchor("rail_c", (0, 0, 65))`、`scene.skeleton_line(...)`、`scene.skeleton_box(...)` 钉死对称轴、导轨基准与关键控制点；后续构件、受力箭与引线统一用 `"part.top"` / `"part.bottom"` / `scene.pt("rail_c", dx=-40)` 引用，改一处全图联动零漂移！
   - **Layer 2 `solids`（实体积木 + 3 轴自动遮挡）**：用 `box`、`extrude`、`cylinder`、`tilted_plate` 和 `coil(..., core_name=...)` 搭建实体，固定外部件标 `role="fixed"`；`IsoScene` 在 `data-layer="solids"` 内自动按 X/Y/Z 三轴分离平面排序，咬合立柱/导轨与缠绕线圈绝不穿模。
   - **Layer 3 `fields`（光锥与闭合磁通/流线）** & **Layer 4 `forces`（受力/运动矢量）**：直接挂在 `"mirror.center"`、`"car_body.top"` 等实体锚点上。
   - **Layer 5 `leaders` + 独立 2D 副面板 `OrthoPanel` + HTML `labels`（引线与标注）**：最后在留白通道用 `scene.label_pos(...)` 和 `panel.to_global(...)` 精准定位。
2. **两步先灰模定型再叠颜色标注（`--draft` → 终稿）**：
   - **Step 1（灰模定型）**：运行 `python build_svg.py --draft`（`write_svg25d_html('picture.html', ...)` 会自动识别 `--draft` 并输出到 `draft.html` + `draft_iso_audit.json`，不覆盖 `picture.html`！）→ 再跑 `python printpage.py draft.html --draft`。此时所有移动实体呈浅灰白模、固定件呈深灰 `[F]`、青色虚线骨架与 `@anchor` 十字准星全部显形、零文字干扰，先 100% 锁定几何对齐、支撑、遮挡与光路/受力方向！
   - **Step 2（叠色与标注出终稿）**：灰模 `STATUS: PASS` 后，运行 `python build_svg.py`（自动隐藏辅助骨架线并渲染完整色板 `var(--c1..--c6)` 与全部引线/标注到 `picture.html`）→ 再跑 `python printpage.py picture.html`，确保 `ISO_AUDIT: PASS` 且 `STATUS: PASS`！

```python
import iso_kit as iso

scene = iso.IsoScene(width=960, height=520, azimuth=45, elevation=30)
scene.fit_region([(-90, -90, 0), (90, 90, 120)], region=(30, 46, 540, 430), pad=22)

# Layer 1: skeleton（先画骨架锚点与参考轴，终稿自动隐藏，除非 visible_in_final=True）
scene.anchor("tower_base", (40, -20, 6))
scene.anchor("mirror_c", (-38, 30, 14))
scene.skeleton_line("tower_axis", "tower_base", (40, -20, 112), visible_in_final=True)

# Layer 2: solids（实体积木，固定外部件标 role="fixed"）
scene.cylinder("field", 0, 0, radius=82, z=0, h=6, tone="neutral", shadow=True, role="fixed")
scene.cylinder("tower", 40, -20, radius=8, z=6, h=74, tone="slate", support="field")
scene.cylinder("receiver", 40, -20, radius=10, z=80, h=22, tone="c1", cutaway_deg=(0, 90), core_tone="cmap", support="tower")
scene.tilted_plate("mirror", center="mirror_c", width=26, height=22, normal=(0.55, -0.35, 0.76), tone="c1", show_normal=True, role="fixed")
# 若画绕组线圈包裹铁芯：scene.coil("winding", cx=0, cy=0, radius=16, z0=10, z1=44, turns=6, tone="c2", core_name="iron_pole")

# Layer 3 & 4: fields & forces（直接绑定实体锚点，零漂移）
scene.ray_fan("reflected", apex="mirror.center", direction=(78, -50, 77), half_angle_deg=5.0, length=108, count=5, tone="c3", attach_apex="mirror", allow_through=("mirror", "receiver"))

# Layer 5: 右侧 (b)/(c) 2D 正交局部放大面板 + 引线与 HTML 标注
panel_c = iso.OrthoPanel("panel_c", left=615, top=290, width=320, height=190)
panel_c.rect(24, 134, 272, 10, tone="slate", role="light")
panel_c.reflect_pair(apex=(160, 134), incident_angle_from_normal_deg=34, cone_half_angle_deg=11, length=96)

lx, ly = scene.label_pos("receiver.top", dx=18, dy=-12)
scene.leader("lbl_rec", "receiver.center", (lx - 4, ly + 10))
report = iso.write_svg25d_html(
    "picture.html", scene, panels=[panel_c],
    labels=[
        {"text": "(a) 三维空间光路与截断", "left": 24, "top": 12, "kind": "panel"},
        {"text": "圆柱集热器 $z\\in[76,84]\\,\\mathrm{m}$", "left": lx, "top": ly, "kind": "formula"},
    ],
    legend_items=[("c4", "太阳入射锥"), ("c3", "反射截断光锥"), ("c1", "集热器 / 镜面")],
)
print(report.summary())
```
执行顺序（Windows PowerShell 用分号分隔）：
1. 灰模定型：`python build_svg.py --draft; python printpage.py draft.html --draft` → 检查 `draft.png` 骨架、遮挡、支撑与光路/受力方向；
2. 终稿叠色标注：`python build_svg.py; python printpage.py picture.html` → 确保 `ISO_AUDIT: PASS` 且 `STATUS: PASS`！

---

## 三、五类可复用 2.5D / 2D 矢量积木配方（按题自由拼装）

### 积木 1：30° 等轴测台座 / 多层堆叠切片（带 `<clipPath>` 场域裁剪）
适用：定日镜场、地质/大气/渗透膜分层、城市网格与基站覆盖。
```xml
<defs>
  <linearGradient id="slabTop" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#F8FAFC"/>
    <stop offset="100%" stop-color="#EDF2F7"/>
  </linearGradient>
  <clipPath id="slabClip">
    <polygon points="480,260 880,382 480,478 80,382"/>
  </clipPath>
</defs>
<polygon points="480,276 888,396 480,492 72,396" fill="#94A3B8" opacity="0.15"/>
<polygon points="80,382 480,478 480,492 80,396" fill="#DCE4EE"/>
<polygon points="880,382 480,478 480,492 880,396" fill="#CBD5E1"/>
<polygon points="480,260 880,382 480,478 80,382" fill="url(#slabTop)" stroke="#CBD5E1" stroke-width="1"/>
<g clip-path="url(#slabClip)" fill="none" stroke-dasharray="5 5" opacity="0.45">
  <ellipse cx="640" cy="366" rx="140" ry="52" style="stroke: var(--c1-mid, #93C5FD)" stroke-width="1.3"/>
  <ellipse cx="640" cy="366" rx="240" ry="88" style="stroke: var(--c1-mid, #93C5FD)" stroke-width="1.3"/>
</g>
<polyline points="80,382 480,478 880,382" fill="none" stroke="#FFFFFF" stroke-width="1.2" opacity="0.8"/>
```

### 积木 2：1/4 剖切圆柱 / 球体 / 同心层壳（三面受光 + 连续场径向渐变）
适用：烘干/传热传质、反应釜、管道流体、电池电极、同心圆筒控制体。
```xml
<defs>
  <linearGradient id="cylShell" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%"   style="stop-color: var(--c1-light, #93C5FD)"/>
    <stop offset="32%"  style="stop-color: var(--c1-soft, #EFF6FF)"/>
    <stop offset="75%"  style="stop-color: var(--c1-mid, #60A5FA)"/>
    <stop offset="100%" style="stop-color: var(--c1-dark, #1E3A8A)"/>
  </linearGradient>
  <linearGradient id="coreField" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%"   style="stop-color: var(--cmap-2, #2B6CB0)"/>
    <stop offset="55%"  style="stop-color: var(--cmap-5, #38B99E)"/>
    <stop offset="100%" style="stop-color: var(--cmap-8, #F9FB0E)"/>
  </linearGradient>
</defs>
<ellipse cx="320" cy="396" rx="132" ry="44" fill="#94A3B8" opacity="0.16"/>
<path d="M 192,152 L 192,380 A 128,44 0 0,0 320,424 L 320,196 A 128,44 0 0,1 192,152 Z"
      fill="url(#cylShell)" style="stroke: var(--c1, #2563EB)" stroke-width="1.2"/>
<path d="M 320,196 L 448,152 L 448,380 L 320,424 Z" fill="url(#coreField)" opacity="0.88"/>
<path d="M 320,196 L 320,424" stroke="#FFFFFF" stroke-width="1.4" opacity="0.85"/>
<ellipse cx="320" cy="152" rx="128" ry="44" style="fill: var(--c1-soft, #EFF6FF); stroke: var(--c1, #2563EB)" stroke-width="1.2"/>
```

### 积木 3：斜置镜面 / 光伏板 + 透明渐变光锥与法线
适用：定日镜太阳锥、光伏板、雷达/声呐波束、激光折射。
```xml
<defs>
  <linearGradient id="solarBeam" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%"   style="stop-color: var(--c4-light, #FDE68A)" stop-opacity="0.58"/>
    <stop offset="100%" style="stop-color: var(--c4, #D97706)" stop-opacity="0.16"/>
  </linearGradient>
  <linearGradient id="reflectBeam" x1="0" y1="1" x2="1" y2="0">
    <stop offset="0%"   style="stop-color: var(--c2-mid, #F87171)" stop-opacity="0.45"/>
    <stop offset="100%" style="stop-color: var(--c2, #E64B35)" stop-opacity="0.14"/>
  </linearGradient>
</defs>
<polygon points="240,310 318,284 334,344 256,370" style="fill: var(--c1-light, #BFDBFE); stroke: var(--c1-dark, #1E3A8A)" stroke-width="1.4"/>
<polygon points="256,304 276,298 292,358 272,364" fill="#FFFFFF" opacity="0.45"/>
<polygon points="150,95 215,95 312,315 262,332" fill="url(#solarBeam)"/>
<polygon points="274,316 306,330 638,176 638,142" fill="url(#reflectBeam)"/>
<line x1="288" y1="326" x2="342" y2="238" style="stroke: var(--c1-ink, #1E3A8A)" stroke-width="1.4" stroke-dasharray="4 3"/>
```

### 积木 4：三面哑光控制体微元 $\Delta V$ 与三维通量/受力箭
适用：有限体积控制体、结构力学微元、悬架/磁悬浮模块、节点通量耦合。
```xml
<g>
  <polygon points="480,210 536,232 480,254 424,232" style="fill: var(--c3-soft, #CCFBF1); stroke: var(--c3, #0D9488)" stroke-width="1"/>
  <polygon points="424,232 480,254 480,308 424,286" style="fill: var(--c3-light, #5EEAD4); stroke: var(--c3, #0D9488)" stroke-width="1"/>
  <polygon points="536,232 480,254 480,308 536,286" style="fill: var(--c3-dark, #115E59); stroke: var(--c3, #0D9488)" stroke-width="1"/>
  <polyline points="424,232 480,254 536,232" fill="none" stroke="#FFFFFF" stroke-width="1.1" opacity="0.75"/>
</g>
```

### 积木 5：独立可拖拽 `(b)` 2D 正交局部放大剖面 / 物理约束副面板（替代公式墙与小数据图！）
适用：在 `(a)` 2.5D 宏观主图旁拼合关键界面的 **2D 正交剖面特写**（如磁极—气隙—线圈、界面传热微元、光学截断投影）与 **几何约束/止点/阵列示意**（独立 `<svg data-edit="illustration">`，支持图工作台整块平面拖动与实时换色）。
```html
<!-- 副面板 (b)：2D 正交局部放大剖面（磁极—气隙—线圈与闭合磁通） -->
<svg data-edit="illustration" viewBox="0 0 320 210"
     style="position:absolute; left:620px; top:56px; width:320px; height:210px;">
  <!-- 上方导轨磁极 -->
  <rect x="44" y="18" width="232" height="24" rx="3" fill="#E2E8F0" stroke="#64748B" stroke-width="1.2"/>
  <rect x="70" y="42" width="180" height="20" rx="2" style="fill: var(--c1, #3C5488); stroke: var(--c1-dark, #1E3A8A)" stroke-width="1.2"/>
  <!-- 清晰气隙 h 与方向一致的磁通箭头 -->
  <line x1="56" y1="62" x2="56" y2="96" stroke="#475569" stroke-width="1.3"/>
  <path d="M 118,94 L 118,68 M 160,94 L 160,68 M 202,94 L 202,68" style="stroke: var(--c3, #0D9488)" stroke-width="2"/>
  <!-- 下方铁芯与两侧线圈绕组剖面 -->
  <rect x="74" y="96" width="44" height="68" rx="3" style="fill: var(--c2-soft, #FEF2F2); stroke: var(--c2, #E64B35)" stroke-width="1.3"/>
  <rect x="202" y="96" width="44" height="68" rx="3" style="fill: var(--c2-soft, #FEF2F2); stroke: var(--c2, #E64B35)" stroke-width="1.3"/>
  <rect x="118" y="96" width="84" height="76" rx="2" style="fill: var(--c1-mid, #60A5FA); stroke: var(--c1-dark, #1E3A8A)" stroke-width="1.3"/>
  <rect x="44" y="172" width="232" height="18" rx="3" fill="#E2E8F0" stroke="#64748B" stroke-width="1.2"/>
</svg>

<!-- 副面板 (c)：几何可行域与止点约束轴（简洁结构示意，非公式墙） -->
<svg data-edit="illustration" viewBox="0 0 320 120"
     style="position:absolute; left:620px; top:320px; width:320px; height:120px;">
  <line x1="36" y1="68" x2="286" y2="68" stroke="#334155" stroke-width="1.8"/>
  <rect x="72" y="60" width="164" height="16" rx="3" style="fill: var(--c3-light, #5EEAD4); stroke: var(--c3, #0D9488)" stroke-width="1.2"/>
  <line x1="72" y1="22" x2="72" y2="86" style="stroke: var(--c2, #E64B35)" stroke-width="2"/>
  <line x1="236" y1="22" x2="236" y2="86" style="stroke: var(--c2, #E64B35)" stroke-width="2"/>
</svg>
```
