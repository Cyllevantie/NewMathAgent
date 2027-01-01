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

## 二、画前 4 项物理拓扑与防穿模锚点自检（先写进 `plan.md` 再落笔）

1. **主副分拆与单视图复杂度上限（防拥挤穿模第一铁律）**
   - 先决定如何拆成 `(a) 2.5D 宏观视图` + `(b) 2D 正交局部放大剖面`（+ 可选 `(c) 约束/阵列子图`）；
   - `(a)` 单张 2.5D 主视图最多承载 **3–4 层核心宏观结构**；严禁把宏观装配、多层内部剖切、微细磁通回路、阻尼活塞杆全硬塞进同一块等轴测区域——微观剖面一律抽到 `(b)` 里画清楚。
   - 固定统一 30° 等轴测轴（`+x` 右下 30°、`+y` 左下 30°、`+z` 竖直向上）与一致椭圆扁率（`ry / rx ≈ 0.34–0.46`）。
2. **强制 `z` 轴高程（由下而上）+ 空间深度（由远及近）Painter's Order `<g>` 排布**
   - 在 `plan.md` 中**逐一写出每个 `<g>` 图层的真实 `z` 高程区间与绘制顺序**：`地面投影 → 底层/远侧支撑 → 中间受压/连接件 → 上层覆盖实体 → 表面外露箭头 → 外部尺寸链与引线`。
   - **绝对红线（防穿模）**：凡是被上方实体压住或夹在两层之间的支撑部件（例如车体下方的空气弹簧、底座上的支撑柱），**必须在上方覆盖实体（如车体）之前绘制**，且其顶部接触面 `y` 坐标必须严格落在上方实体底面之内，**严禁后画反压切进车体/顶盖前壁**！
   - 严禁在狭小圆柱表面硬挖透视脱节的“浮空小窗”塞二维零件；如需展示弹簧/阻尼/线圈内部构造，直接放到 `(b)` 2D 正交局部放大剖面绘制。
3. **物理方向律与闭合回路自洽**
   - **光学**：入射角 = 反射角，法线 $\mathbf{n}$ 垂直于镜面且平分入/反射光束；阴影落于背光侧；截断溢出光束确实越过集热器边界；
   - **电磁/流体闭合回路**：磁通 $\Phi$ 或循环流必须形成**首尾相接、方向处处自洽的单一闭合环**（例如 U 型铁芯与导轨构成闭合磁路时，左右两处气隙中的磁通箭必然**一上一下**，绝不能两侧同时朝上违背 $\nabla\cdot\mathbf{B}=0$！）；
   - **力学与热湿**：作用力与反作用力箭（如 $F_k$ 对车体向上、$-F_k$ 对悬浮架向下）必须与文字标注完全一致并落在真实受力表面；热/质通量与梯度方向一致；几何尺寸链满足精确加减关系（如 $h + z_f = h_0$）。
4. **矢量丰富度与真源核对**：关键参数、符号与边界严格源自 `paper/context.md`，整图层次扎实（通常 45–120 条矢量路径），杜绝简陋空框。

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
