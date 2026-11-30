# 构图与组合

> 合成图不是“把几张图缩小平铺”。每个面板要回答一个不同的推断问题，按论证顺序排。
> 机器可读的现成配方在 `recipes/compositions.json`；本文件说明新配方怎么设计。
>
> **一句话：overlay 管“能不能叠”，stitch 管“怎么排得下、排得满、排得清”。**
> 拼接几乎不设图型白名单；真正的限制是面板画像、版式、尺寸和视觉重量。

## 1. overlay 还是 stitch

| 方式 | 判据 | 例子 |
|---|---|---|
| `overlay` | 两种编码共用同一套坐标轴 | 柱 + 线（双轴）、直方图 + KDE、散点 + 拟合、场 + 前沿 |
| `stitch` | 多个独立面板，各自有坐标轴 | 主图 + 侧条、1 主 + 3 辅、1×3 等分、2×2 小倍图 |

**同轴只是必要条件，不是可读条件。** overlay 前按编码类判断：

- `filled_raster`（热力图/场图/填充等高线）只能和 `line`/`point` 叠；
  **两个 filled 不能叠**（热力图+场图、场图+场图、热力图+填充等高线都不行）。
- `matrix` 不和任何类 overlay；矩阵之间用 stitch 或差值矩阵。
- `3d` 不和 2D overlay；需要投影用 stitch。
- 两个都要填充 → stitch；场图+前沿/轨迹 → 场图做背景，前景只画线/点。
- 背景 alpha ≤0.8，前景线宽 ≥1，色标/图例移出数据区。
- 机器检查：`python grammar/checks/check_composition.py --pair D01 D02`；
  规则表在 [`overlay_rules.json`](overlay_rules.json)。

`stitch_ok` 只是“推荐组合”，不是硬白名单。两张图能不能拼，按下面的面板画像和版式规则判断。

## 2. stitch 的四种意图

`intent` 放在组合配方或 composition plan 里，**不放在单图 manifest 里**；同一张图可以当视图，也可以当对比项。

| intent | 面板关系 | 轴 / 图例 | 面板大小 | 标签 |
|---|---|---|---|---|
| `views` | 同一对象的不同投影、切面、视角（AB + BC、整体 + 剖切、3D + 投影） | 坐标可以不同；共享变量要对齐；同一编码共享色标；图例放在各面板上方 | 等权；有 heavy 或 detail 才给 hero | 维度/视图名：`AB`、`BC`、`剖面` |
| `compare` | 不同数据集、方案、模型、情景，读者要比数值 | 同类面板统一量程、单位、色标；图例放在各面板上方 | 允许 hero；基线/参考组可大 | 案例/方案名：`方案一`、`模型 A` |
| `showcase` | 多个案例并列展示，不强调数值可比 | 各自量程；只统一画风 | 可按叙事给 hero，也可等权 | 案例/例子名 |
| `mixed` | 同一张图里既有同体多视又有多体对比 | 按更严的规则走：共享量程；图例放在各面板上方 | 等权 | 混合 |

判定顺序：

```text
同轴 + 编码类兼容 + ≤2 层                  → overlay
不同轴 + 同一对象                          → stitch / views
同轴但多案例、叠起来会糊                    → stitch / compare
不同对象、不同轴、要比较数值                → stitch / compare
不同对象、只是并列展示                      → stitch / showcase
拿不准                                      → compare（默认更严）
```

## 3. 面板画像

每张图有三个派生属性，由 `tools/build_grammar.py` 写进
[`index.json`](index.json)；阈值在 [`panel_rules.json`](panel_rules.json)。

| 属性 | 取值 | 来源 |
|---|---|---|
| `weight` | heavy / medium / light | 各图 manifest |
| `aspect` | flat（≥1.8）/ square / tall（<0.9） | `example.png` 宽高比 |
| `min_panel_mm` | standard / compact 两档下限 | `panel_rules.json`；manifest 可覆盖 |

| weight | standard | compact |
|---|---|---|
| heavy | 85×70 mm | 不允许 |
| medium | 65×50 mm | 45×40 mm |
| light | 55×40 mm | 40×32 mm |
| flat 横带 | 高 ≥30 mm | 高 ≥24 mm |

- heavy：场图、热力图、3D、密集网络、环形热图。
- medium：箱线、小提琴、云雨、气泡矩阵、环形条形。
- light：线、柱、点、哑铃、简单示意。
- `flat` 典型：D29 时间轴、D53 箱线均值折线、D70 均值点图、D90 圆锥曲线、D93 滚轮轨迹。
- 当前库的实测值：D53 2.02（flat）、D70 2.00（flat）、D90 3.31（flat）；
  D52 雨云图 1.36（square）。口头说的“扁平”以 `grammar/index.json` 的 `aspect` 为准。

## 4. 版式配方

机器可读定义在 [`layouts.json`](layouts.json)。`rect = [x, y, w, h]`，归一化到内容框，原点左上；槽间空隙已经算进 rect。

### 2 个面板

| id | 结构 | 收什么 | 说明 |
|---|---|---|---|
| `S2_h` | 左右等宽 | 轻/中 | 两张等权；画布 160×90 |
| `S2_h_hero` | 左主 60% + 右辅 36% | 左可 heavy | 画布 160×90 |
| `S2_h_hero_right` | 左辅 36% + 右主 60% | 右可 heavy | `S2_h_hero` 的镜像 |
| `S2_v` | 上下等宽 | 轻/中，且两张都 flat | 两个 square/tall 上下拼会被压扁 |
| `S2_band_top` | 上横带 32% + 下主图 64% | 横带只收 flat（≥1.8） | 适合 D90/D93 这类横条；D53 会留白 |
| `S2_band_bottom` | 上主图 64% + 下横带 32% | 横带只收 flat（≥1.8） | 主图 + 残差/说明条带 |

### 3 个面板

| id | 结构 | 收什么 | 说明 |
|---|---|---|---|
| `S3_1p2` | 左 1 + 右 2 竖叠 | 左可 heavy；右两格轻/中 | **带颜色/立体感的放左槽** |
| `S3_2p1` | 左 2 竖叠 + 右 1 | 右可 heavy；左两格轻/中 | `S3_1p2` 的镜像 |
| `S3_1over2` | 上横带 + 下 2 | 横带 flat（≥1.8），全部轻/中 | 上带放扁图；下两格 square |
| `S3_2over1` | 上 2 + 下横带 | 横带 flat（≥1.8），全部轻/中 | `S3_1over2` 的镜像 |
| `S3_h3` | 1×3 等分 | 轻/中 | 画布 160×70；三张等权；flat 图不要放 |
| `S3_v3` | 3 行等分 | 轻，且全部 flat | 横向条形/时间条/说明条纵向排 |

### 4 个面板

| id | 结构 | 收什么 | 说明 |
|---|---|---|---|
| `S4_grid` | 2×2 四宫格 | 轻/中；**禁止 heavy** | 四格同等重要时才用；有 hero 改 3 拼 |
| `S4_stack` | 4 行等分 | 轻，且全部 flat | 每行约 26 mm；适合龙卷风/条形/残差条 |
| `S4_1p3` | 左 1 + 右 3 竖叠 | 左轻/中；右三格轻 | 四拼的另一种排法，仍禁止 heavy |

### 5 个面板（overflow，只在 4 个放不下时用）

| id | 结构 | 收什么 | 说明 |
|---|---|---|---|
| `S5_3over2` | 上 3 下 2 | **只收轻图** | 画布 160×110；三视图 + 两个补充面板 |
| `S5_2over3` | 上 2 下 3 | **只收轻图** | `S5_3over2` 的镜像；两个前提 + 三个结果视图 |

### 6 个面板（overflow，只在 5 个仍放不下时用）

| id | 结构 | 收什么 | 说明 |
|---|---|---|---|
| `S6_grid_3x2` | 3 列 × 2 行 | **只收轻图**；上下行同列同视角 | 画布 160×100；每格约 49×46 mm；两类量各三视图时用 |

`custom` 版式跳过槽位/尺寸自动校验，但 `intent` 的共享量程、共享变量方向仍检查。

**默认 4 个面板**；5/6 是 overflow 版式，只在“确实放不下”时用，并在 composition plan 写 `overflow_reason`。
**4 拼不放进场图、热力图、3D、大矩阵、大网络**：缩到 1/4 后标签和色标都读不清。
**5/6 拼只收轻图**：5 用上 3 下 2 / 上 2 下 3；6 用 3×2 成组（上行量 A、下行量 B，同列同视角），不把无关 claim 硬拼；有 heavy 改用拆图。
**3 拼最多 1 个 heavy**，且必须单独占一边；两个以上 heavy 拆成 2 拼或分两张。
**上下结构比左右苛刻**：横带必须是 flat（≥1.8）；2.0 左右的图放横带会留白，优先 `S2_v` 或主图区；两个 square 上下拼会各剩半高。
**左右结构对 aspect 最宽容**，但仍要过最小尺寸和留白检查。

### 几何对比与流程的现成配方

- `stitch_compare_regions`：两幅覆盖/交集图并排，`S2_h`，两幅 xlim/ylim 一致，各面板图例放在上方且内容一致；
- `stitch_compare_routes`：三幅路径图并排，`S3_h3`，共享目标边界，图例放在各面板上方；
- `stitch_process_steps`：六步几何流程，`S6_grid_3x2`，每格只保留该步的辅助线。

## 5. 选版式流程

```text
n = 面板数（2–4 默认；5–6 仅 overflow，写 overflow_reason）
每张图：weight / aspect / min_panel_mm / label_capacity
硬筛：
  n=4 → 不允许 heavy
  n=3 → 最多 1 个 heavy
  n=2 → 允许 1 个 heavy
选版式：
  n=4：全 flat 轻图 → S4_stack
        否则 light/medium → S4_grid，或 S4_1p3
  n=3：有 heavy → S3_1p2 / S3_2p1（heavy 单独一边）
        有 flat 横带 → S3_1over2 / S3_2over1
        全 flat 轻图 → S3_v3
        否则 → S3_h3 或 S3_1p2
  n=2：有 heavy → S2_h_hero / S2_h_hero_right
        两张都 flat → S2_v
        一扁一方 → S2_band_top / S2_band_bottom 或 S2_h
        否则 → S2_h
分配：
  heavy / 带颜色 / 3D → 单独一边或 hero
  flat 图 → 横带（2.0 左右会留白）
  轻/中 → 支撑格
校验：
  最小尺寸、覆盖率、比例偏差、共享变量对齐
  失败 → 换下一个版式；都不行 → 拆图
```

### views 的共享变量对齐

AB 是 `x=A, y=B`，BC 是 `x=B, y=C`，共享的是 B。左右并排时 B 一个在 y、一个在 x，读图要转头。正确做法是二选一：

- 把 BC 转置成 `x=C, y=B`，两张都让 B 在 y 轴，左右并排；
- 或者上下排，让 B 落在相邻横边。

规则：**共享变量必须同向，并落在相邻边**。左右相邻 → 共享变量应在 y 轴；上下相邻 → 应在 x 轴。
`check_composition.py --plan` 会检查 `shared_var` + `axis` 映射；没写 `axis` 时只提示，不硬判。

## 6. 填充、尺寸与 fit

- 面板面积总和目标 80–90%；槽间空隙 4–6 mm，外边距 6–8 mm。
- 最小尺寸按第 3 节；heavy 低于下限是错误，轻/中低于下限是警告。
- `fit: contain`（默认）：保持图本身比例，槽里可能留白；检查有效内容覆盖率。
- `fit: redraw` / `stretch`：重画填满槽；检查槽宽高比与图宽高比的偏差。
  - 偏差 >1.5 警告，>1.6 错误；此时改 `fit: contain` 或换版式。
- 如果排完覆盖率 <68% 或有大片空白：先调 hero 比例、把图例放到对应面板上方、把色标移到空位，再换版式；
  **不要靠拉大图硬填**。都不行就拆图或改画布。
- 共享色标；图例放在各面板上方，面板短描述放下方。

机器检查：

```bash
python grammar/checks/check_composition.py --layouts
python grammar/checks/check_composition.py --plan grammar/specs/example_stitch_views.json
python grammar/checks/check_composition.py --plan grammar/specs/example_stitch_compare.json
python grammar/checks/check_composition.py --plan grammar/specs/example_stitch_4up.json
python grammar/checks/check_composition.py --plan grammar/specs/example_stitch_5up.json
python grammar/checks/check_composition.py --plan grammar/specs/example_stitch_6up.json
python grammar/checks/check_composition.py --all-recipes
```

示例 plan：

- [`specs/example_stitch_views.json`](specs/example_stitch_views.json)：AB + BC，共享变量对齐。
- [`specs/example_stitch_compare.json`](specs/example_stitch_compare.json)：横带 + 主图，统一量程。
- [`specs/example_stitch_3up.json`](specs/example_stitch_3up.json)：3 拼，3D/heavy 单独占左边。
- [`specs/example_stitch_3up_band.json`](specs/example_stitch_3up_band.json)：3 拼，上横带 + 下两格。
- [`specs/example_stitch_4up.json`](specs/example_stitch_4up.json)：四张轻图 2×2，不比较数值。
- [`specs/example_stitch_5up.json`](specs/example_stitch_5up.json)：5 拼 overflow，上 3 下 2。
- [`specs/example_stitch_6up.json`](specs/example_stitch_6up.json)：6 拼 overflow，3×2 配对。

## 7. 五种常用 archetype

| archetype | 结构 | 适合 |
|---|---|---|
| `hero_evidence` | 左/上 hero 42–60% + 右侧 2–4 个支撑面板 | 一个主结果 + 效应/分布/诊断 |
| `asymmetric_composite` | 主面板明显更大，辅助不等宽 | 主结果是场/3D/大图 |
| `quantitative_grid` | 等权网格 | 多个同等重要的指标；有一个主结果时不要用 |
| `schematic_led` | 左/上机理示意 40–60% + 右下定量证据 | 机理 + 数据 |
| `diagnostic_strip` | 主图 + 窄残差/误差条带 | 预测/拟合图 |

主图整版（旧 `plate`）不是图库图型；它由 `director/render_panels.py` 从 atomic 面板组合，
不并入 `figures/data/`。

## 8. 面板角色

| role | 回答 | 常见图型 |
|---|---|---|
| `hero` | 主结论是什么 | 场、主曲线、3D 曲面、机理主图 |
| `effect` | 效应多大/方向 | 点区间、配对差、效应量 |
| `distribution` | 个体差异/形状/离群 | 云雨、箱线、直方、ECDF |
| `uncertainty` | 不确定性多大 | 区间带、误差棒、集合曲线 |
| `diagnostic` | 模型哪里错了 | 预测-观测、残差、偏差分箱 |
| `comparison` | 谁更好 | 分组柱、点图、Taylor、雷达 |
| `composition` | 组成怎么变 | 堆叠、组成热图 |
| `mechanism` | 为什么会这样 | 圆柱切面、边界条件、箭头、时间线 |
| `sensitivity` | 哪个口径最敏感 | 点图、龙卷风、扫描线 |
| `convergence` | 数值是否收敛 | 收敛曲线、网格/步长 |
| `context` | 背景/流程 | 时间线、流程图 |

规则：**一个面板一个 role**；同 role 且同数据 = 重复，删掉一个。

## 9. 硬规则

- **4 拼禁止 heavy**；场图/热力图/3D/大矩阵/大网络不缩成 1/4。
- **3 拼最多 1 个 heavy**，heavy 单独占一边；两个 heavy 拆图。
- **横带只收 flat（≥1.8）**；D53（2.0）放横带会留白，优先 `S2_v` 或主图区。
- **一主多辅**：hero 占 40–60%；重图只当主图，不缩成小图。
- **全轻图**：1×3 / 2×2 / 4 行等分都可以；但仍要有一个明确的主次。
- 需要时在面板下方写一行短描述（图名/口径，不写整句）；标题和图注交给论文。
- **共享色标**；图例放在各面板上方，不合并成整图级图例。
- **不要 2×2 等分四宫格**，除非四个面板同等重要且没有 hero。
- **KPI 条**：2–4 个 KPI 能一行放下就一行并排；值在上、标签在下，无框、无底板。
- **叙事条**：大图底部可加 1–2 行 claim/读法/数据边界；不是图注的复制。

## 10. 新配方怎么写

在 `recipes/compositions.json` 里加一条：

```json
{
  "id": "stitch_mechanism_data",
  "label": "机理 + 数据",
  "mode": "stitch",
  "intent": "showcase",
  "layout_id": "S2_h_hero_right",
  "panel_count": 2,
  "example": "new",
  "components": ["D98 透明线框结构图", "D49 回归散点图"],
  "layout": "左机理 36%，右数据 60%",
  "constraints": ["图例放在各面板上方", "面板短描述写在各自面板下方", "机理面板不压数据"],
  "use_when": "需要先解释结构再给定量证据"
}
```

- `intent`：`views` / `compare` / `showcase` / `mixed`。
- `layout_id`：`layouts.json` 里的 id；不适合标准版式就写 `custom`。
- `panel_count`：2–6（5/6 仅 overflow，写 `overflow_reason`）；动态面板写 `"dynamic"`，并在 `layout` 里说明。
- `components` 用“索引 + 名称”或图型 id；不要写具体题目数据。
- `example` 指向库里最接近的成品；没有成品就写 `new`。
- 新配方先按本文件的硬规则自查，再跑 `checks/check_composition.py --all-recipes`。
