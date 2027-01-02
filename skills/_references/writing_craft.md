# 论文写作工艺与语言规范（CUMCM 2026 归纳推导总纲）

本文件是中文赛（CUMCM 及国内衍生赛事）写作规范的唯一总纲，U5 撰写、双波审修与验收均以本文件（含下文内联的子规范）为准；与 2026 国赛官方规则冲突时一律以官方为准。英文赛（MCM/ICM、APMCM）采用完全独立的演绎式 BLUF 英文写作 Skill 与规范，绝不混用。

各章节细则按模块拆分为以下文件（加载本文件时自动一并加载，同属一套契约）：

- 摘要规范：`skills/_references/writing/abstract.md`
- 重述与问题分析：`skills/_references/writing/analysis.md`
- 假设与符号说明：`skills/_references/writing/assumptions_symbols.md`
- 核心建模与求解（弹性布局与 `paper-plan.json`）：`skills/_references/writing/modeling.md`
- 模型检验与稳健性（题型矩阵与防写炸红线）：`skills/_references/writing/validation.md`
- 评价推广、纯净学术语体与图表公式规范：`skills/_references/writing/evaluation_language.md`
- 独立 AI 工具使用详情 PDF 生成规范：`skills/_references/writing/ai_tools_pdf.md`

<!-- @include: skills/_references/writing/abstract.md -->
<!-- @include: skills/_references/writing/analysis.md -->
<!-- @include: skills/_references/writing/assumptions_symbols.md -->
<!-- @include: skills/_references/writing/modeling.md -->
<!-- @include: skills/_references/writing/validation.md -->
<!-- @include: skills/_references/writing/evaluation_language.md -->
<!-- @include: skills/_references/writing/ai_tools_pdf.md -->

## 0. 国赛底层叙事逻辑（归纳推导·工科答卷流）与 2026 硬规则

国赛评审专家按**评分点与子问逐项核验**：数学推导是否严密、离散/算法步骤是否可复现、求解数字是否精确闭环。因此国赛全篇遵循**归纳式工科答卷逻辑（Bottom-Up / Method-First）**：
1. **问题驱动逐问闭环**：严格呼应题面问题一、问题二、问题三、问题四，层层递进、逐问交账。
2. **方法先行 → 严谨推导 → 精确结果**：先陈述机理与约束、列出编号定解方程组并紧接“其中……”逐符号定义，再用清晰步骤（`步骤 1/2/3`）给出求解过程，最后输出精确数值、三线表/曲线与物理阐释并明确答复题问。
3. **纯净白底学术美学**：正文保持干净白底黑字 + 规范三线表（不滥用彩色花哨文本框；重型多章模型可在章首选用极简上下细黑线 `\chaptertakeaway{...}` 提炼核心结论）。

### 2026 官方硬规则与分阶段页码红线
- **页面与上限**：A4 电子版第 1 页为摘要专用页（严格 1 页），无目录/承诺书/编号页；第 2 页起主论文 PDF（含 AI 声明与参考文献）**≤ 30 页**。严禁改动 `geometry`、字号或行距。
- **2026 附录模式（`appendix_mode`）**：
  - 默认 `external_supporting`（对齐 2026 国奖 5/5 篇 29–30 页、0 页内置附录标杆）：代码、长推导详表与《AI工具使用详情.pdf》外置至支撑材料压缩包与 `产物/AI使用说明/`；
  - 保留 `embedded` 兼容模式（供旧赛制或要求内嵌代码的衍生赛使用）：附录仅排核心建模/求解源程序（中文化题注，严禁排入 `validate_results`/`audit_constraints`/`knife_edge`/`compute_receipts`/`register_metrics`/`freeze_results` 等内部校验/门禁脚本）与支撑材料清单。
- **AI 工具使用声明（全模式强制）**：必须位于参考文献之前（`blocks/ai_statement.tex`，`\clearpage` 独立起页），标题固定“AI工具使用声明”，使用官方句式；独立《AI工具使用详情.pdf》由 `python -m lib.validators.make_ai_tools_pdf` 生成。
- **分阶段 PDF 页码预算硬红线（`lib/publication/preflight.py` 自动实测）**：
  - 前置部分（重述 + 分析 + 假设 + 符号）：目标 2.5–4.3 页，**硬上限 ≤ 5.0 页**；
  - 核心建模与求解：目标 62%–78%（18–23 页），建议 ≥ 58%（硬底线 ≥ 45%）；
  - 独立检验/稳健性章：可选（`validation_layout: "inline"` 时 0 页）；设独立章目标 1.0–1.8 页，**硬封顶 ≤ 2.5 页且 ≤ 2 表 ≤ 2 图**；
  - 模型的评价与推广：目标 0.5–0.9 页，**硬上限 ≤ 1.3 页**；
  - AI 声明 + 参考文献：合计 **≤ 2.0 页**。

## 1. 弹性章节结构与唯一事实源 `paper/paper-plan.json`

`work/paper/paper-plan.json` 决定以下三项自适应布局：
1. `modeling_layout`：`"unified_section"`（单大章 `五、模型的建立与求解` + 各问 `\subsection`）或 `"per_problem_sections"`（各问升格独立一级大章 `五、问题一：…`、`六、问题二：…`，适合 3–5 问重型题）；
2. `validation_layout`：`"standalone_compact"`（紧凑独立第六章，≤ 2.5 页）、`"inline"`（各问全内嵌验证，取消独立检验章）或 `"hybrid"`（各问就地局部校核 + 紧凑跨问灵敏度章，交叉引用不重复）；
3. `appendix_mode`：`"external_supporting"`（2026 默认，0 页内置附录）或 `"embedded"`（内置核心源程序与清单）。

## 1.5 高分证据表范式与成稿数学严谨度自查

### 5 类高分证据表范式 + 方案速查表（按需选用，不堆砌）
1. **网格/步长收敛表**：列网格规模或时间/空间步长、核心目标输出、相邻加密相对变化（如 `<0.5%`）与计算耗时，证成数值解与离散尺度无关。
2. **参数溯源表**：列参数符号、取值、单位与口径来源（题面附件/已核文献/反演校准/工程区间），杜绝无依据常数。
3. **多方案主对比表**：在相同约束与数据切分下横向对比基线与主模型的核心指标、约束残差与改进幅度，加粗突出最优行。
4. **跨问守恒与参数继承表**：显式列示前问传递给后问的冻结状态量、约束阈值与守恒量校核残差，保证多问链路闭环。
5. **淘汰备选对比表**：用简表给出 1–2 个真实备选路线在精度、求解复杂度或物理适配度上的量化差距，替代空泛口头比较。
- **方案速查表（`条件 → 建议动作/阈值`）**：对调度/配置/政策决策类问题，在结果收口附一张“工况条件 → 触发阈值 → 建议执行动作 → 预期效果”速查表，便于评委快速定位落地规则。

### 成稿数学严谨度自查（写作侧自检，不新增机械门禁）
- **全称量词反例与上界舍入方向**：写“对任意/恒成立/总满足”前先检查边界与退化工况反例；保守上界须向上取整、安全下界须向下取整，绝不因四舍五入反向削弱不等式。
- **无标签强结论与最优性分级**：数值仿真或启发式求解严禁写“证明/全局最优”；显式区分**可行解（feasible）**、**启发式最优（best found）**、**带间隙近似解（gap $\le \varepsilon$）**与**全局/解析最优（proven optimal）**。
- **零定理题子模型定义式与预处理异常值常数**：即使无定理证明，每个命名的子模型或评价指标也须给出完整数学定义式；数据清洗中的异常截断阈值、IQR 倍数、缺失填补口径均须给出具体数值与依据。
- **主方法冷读可复现**：遮住源程序仅凭正文方程、符号单位、参数取值、初边值与停止准则，核查读者能否独立复现核心数值；缺失环节立即补齐。

## 2. 交稿前契约自检

- [ ] `paper/paper-plan.json` 合法，`.tex` 标题层级与 `modeling_layout` / `sections` 一一对应，无旧固定五格子与计划外小节。
- [ ] 每问 `formulation` 含编号公式与“其中”解释；`results` 给精确数值、表图与明确答案收口回答全部 `deliverables`。
- [ ] 摘要严格 1 页，方法先行→精确结果压轴，无公式/图表/引用/自我否定词，克制加粗。
- [ ] 分阶段页码全部过线：前置 ≤ 5.0 页、核心建模 ≥ 58%、独立检验 ≤ 2.5 页且 ≤ 2 表 ≤ 2 图（无 `CV=0` 凑数与错配统计指标）、评价 ≤ 1.3 页、AI 声明+参考文献 ≤ 2.0 页、主 PDF ≤ 30 页。
- [ ] 无内部审计黑话（刀刃快筛/保守探针/治理性陈述/生产口径/报送结果等）、无未转义 `%` 或 `\/`、匿名合规、`ai_statement` 启用且位于参考文献前。
