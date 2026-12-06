# RESULTS_REPORT 模板与动态交回规则

**结果报告推荐结构**：

```markdown
# 计算结果

## 项目运行环境
## 运行环境
## 数据读取与预处理
## 问题一结果
## 问题二结果
## 问题三结果
## 灵敏度分析
## 约束与一致性校验
## 与建模报告的一致性说明
## 可复现运行方式
```

影响主答案的数据异常处理写在已有的「数据读取与预处理」节。给出附件与字段、异常判定依据、
处理前命中数、处理后保留或排除数及统计单位。备选处理或判定边界会改变主要结论时，说明影响或留作⑥核验。
同类数据按实际字段和来源统计。

所有数据和图表结果都必须出现在 `reports/RESULTS_REPORT.md` 中引用

### Step 4: 交付数据图 bundle / DATA_MANIFEST / lock

根据 `reports/ANALYSIS_MODELING_REPORT.md` 和 `reports/RESULTS_REPORT.md` 规划图，按
`../research-figures/data-figures/README.md` 的 3.1 节把每张主图拆成：

```text
figures/data/<id>.npz       # 图要用的数组，原样
figures/DATA_MANIFEST.json  # claim/stats/字段/单位/可用视觉编码
figures/<id>.lock.json      # bundle/manifest 语义/source/claim 的哈希
```

> **分工**：本阶段负责数据、claim、统计口径、字段集合和数据锁；⑦ 负责视觉编码、
> 画布与构图。数据/口径变更（`sources` 的 npz 变了、claim 语义要改、字段不够）由本阶段
> **重出 bundle + manifest + lock**；图画得好不好（图型、图例、遮挡、档界、标注、caption
> 文字）由 ⑦ 就地改，不再回退本阶段。本阶段交出的数据层不必一次就尽善尽美，但**数值、
> 字段、claim、统计口径、可用编码必须是对的**。

> **不要写 `figures/spec`、`figures/make_figures.py`，也不要生成 PDF/PNG。** spec 与渲染
> 脚本归 ⑦；它住在 `figures/` 而不是 `code/`，改配色不会连锁触发 ⑤⑥ 重跑。
> 本阶段若把绘图代码写进 `code/`，或在 `figures/` 里直接画成品，都会破坏这条解耦：
> 前者把“改一行配色”变成“改了数值代码”，后者让 ⑦ 没有可改的渲染层。
> 数据包与 manifest 落在 `figures/` 下，但它们**不含像素**，不会触发 ⑤⑥ 的输入指纹。

视觉编码由 ⑦ 决定；④ 只交数据结构和字段角色。判断依据是“这个量在几个维度上有结构”：

- 场：`structures: [{"kind": "grid", ...}]`；
- 沿某轴的切片/时程：`series`；
- 多组观测：`groups` / `distribution`；
- 参数扫描：`response_surface`（敏感性结论用 `claim_type: sensitivity`，不是 structure kind）；
- 多模型/多指标：`matrix` / `paired`；
- 类别/组成：`ranking` / `composition`；
- 几何/结构：`geometry`；
- 阈值穿越：`event`。

manifest 只写 `claims` / `structures` / `fields` / `statistics` / `sources`；
出现 `recipe`、`panels`、`supported_encodings`、`layout`、宽高、`render`、
`field_mapping` 任一视觉键即判失败。图上标题、面板短描述、配色、3D 视角、
图例位置全部由 ⑦ 决定。

**别只交折线需要的字段**：二维场题如果只存“六个时刻的剖面”，穿透深度、阈值前沿推进、
热点移动这些只有从场里才看得见的结论就没有数据支撑。④ 应把 `A_field`/`B_field`
和对应的坐标/时间一并交出去；⑦ 才能在场图、分布、剖面之间选。

**换了配色，就要在 `reports/FIGURE_TASKS.md` 里点名受影响的非数据图资产**

本阶段是图规划的作者 —— 而**配色改动不会自动传到 `.drawio` 资产**：那些图的颜色是
「烤」在文件里的，`config/visualization.json` 怎么改都碰不到它们。全局换了现代配色后，
三张示意图跟着配置自动重渲，而 `fig_roadmap` 一点没变 —— ⑦ 读到了 SKILL 里的规矩，
但它的任务清单来自输入 ⇒ 清单里没有这一项，它不会自己推断出来。

**所以**：只要本轮动过 `config/visualization.json` 的 `palette` 或语义键，计划里就要写一条
「受影响的非数据图：`figures/*.drawio`（逐个列名）+ 按语义键重画 + 判据（PNG 里能看到
`palette[0]` 或 `warn`）」。

—— 「改生成器」不等于「把规矩写进 SKILL」就算完：还要让执行者读到它。

准备给论文并排的图，两张的宽高比要一致 —— `\paperfigurepair` 让它们各占半栏；
一个 4:3、一个 16:9 并排放会一高一矮。同构的两张图（如两个时刻、两种口径）
优先做成一对，别各发一张整栏的。

本阶段不生成成品图。数据来源与字段记录由 `figures/data/<id>.npz` +
`figures/DATA_MANIFEST.json` + `figures/<id>.lock.json` 承担；生成记录
（PDF/SVG/PNG、source data、meta、spec）由 ⑦ 在渲染时写。若本阶段需要临时看一眼数据
形状，把诊断图渲染到 `tmp/`，不要写进 `figures/` 的登记路径。


## 动态交回规则（发现前序阶段错了）

若发现建模报告里的公式实现不出来、自相矛盾、或与题面/数据对不上 —— 这不是编码问题，硬写只会把错误固化进结果。

创建 `reports/HANDBACK_REQUEST.md`：

```
target: <literature | analysis | review>   # 只能写本阶段的前序阶段：
                                            #   code 是第 4 步，写 robustness/audit/drawio
                                            #   之类后继阶段会被 check_handback 静默归档忽略（不报错）
reason: <一句话说清：哪里不对、期望改什么>
```

然后停止本阶段并结束本轮（不要继续往下做，更不要编造数值把坑填上）。
编排器会把它作为回退建议交给用户决策（黄灯面板），确认后才补跑；补跑完自动回到本阶段续跑（届时 `HANDBACK_REQUEST.md` 已被清除）。**不再自动回退** —— 失败/超时一律转黄灯等人。

> 机制事实：驱动对每一个阶段都调 `check_handback()`，并为「阶段写了 HANDBACK」专门开了
> 非失败通道 —— 所以交回不等于本阶段失败，不会污染回执。已用上它的 5 个阶段：
> 4Coding-and-computation / 6Robustness / 14Layout-and-format / 9Paper-writing / 11Cross-question-check。
