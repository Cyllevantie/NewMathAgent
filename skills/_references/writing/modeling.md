## 6. 核心建模与求解（占正文 ≥ 58%，归纳推导工科流，自适应布局）

### 6.1 两种合规布局（由 `paper/paper-plan.json` 的 `modeling_layout` 声明）
- **`unified_section`（默认，适合 ≤ 3 问或轻量关联题）**：顶层 `五、模型的建立与求解`（`blocks/model_section.tex`），每问一个 `\subsection{问题N：<方法/对象模型名>}` + 2–5 个 `\subsubsection` 内容节点。
- **`per_problem_sections`（推荐用于 3–5 问重型工程/OR/机理题，6/10 真实国奖采用）**：各问直接升格为独立一级大章 `\section{问题一：<方法/对象模型名>}`、`\section{问题二：…}`（由 `5_problemN.tex` 承载，无需空壳包裹章；若启用 `shared_base` 则先设独立底座准备章），每问内部用 2–5 个 `\subsection` 内容节点展开。

### 6.2 五类内容节点与单调顺序
固定顺序：`preprocessing → formulation → solution → results → validation`（每问 2–5 节，标题按具体模型/算法/结果命名，**严禁**旧固定五格子“具体分析/模型准备/模型建立/模型求解/结果分析”与泛词标题“问题一的模型的建立和求解”）：

| 节点 `node` | 必备论证内容 | 省略条件 |
|---|---|---|
| `preprocessing` | 数据清洗、异常/缺失处理依据、特征构造、坐标与物理口径统一 | 数据干净直接可用时可省 |
| `formulation` | 决策/状态变量、目标函数或控制方程、约束与初边值条件、编号方程 + 紧接“其中”符号解释 | **不可省略** |
| `solution` | 算法设计、离散格式、`步骤 1 / 步骤 2 / 步骤 3` 流程、求解器参数与停止条件（或解析推导） | 纯评价/直接计算可并入 `formulation`（hybrid 标 `solution_merged: true`） |
| `results` | 精确数值（带单位/有效位数 + `\ResultValue{}`）、规范三线表/曲线图、物理/工程特征阐释、**明确答案收口直接答复 `deliverables`** | **不可省略** |
| `validation` | 本问专属的局部可行性、步长/网格收敛、残差或关键参数扰动检验 | `validation_owner="chapter6"` 时可省；`validation_layout="inline"` 时每问必含 |

### 6.3 `paper/paper-plan.json` 关键字段
- `schema_version: 1`, `template: "cumcm"`, `modeling_layout` (`unified_section` | `per_problem_sections`), `validation_layout` (`standalone_compact` | `inline` | `hybrid`), `appendix_mode` (`external_supporting` [2026 默认] | `embedded`)。
- `problems[]`: `no`, `title` (`问题N：<核心方法与对象>`), `type` (`optimization|prediction|evaluation|mechanism|simulation|data|hybrid`), `depends_on`, `uses_shared_base`, `deliverables`（非空）, `sections`（2–5 个 `{node, title}`）, `validation_owner`（`chapter6` | `problem`）。
- `shared_base`: 仅当 ≥ 2 问共用同一底座（数据预处理/几何坐标/通用物理方程）时启用。

### 6.4 归纳推导写作要点
- **公式三段式**：完整引出句（冒号或定义动词收尾）→ 编号公式（`equation`/`align`，末尾无标点）→ 紧接“其中，……”逐项交代新符号与单位；重数学完备性与推导可复现性。
- **纯净白底风格**：不堆彩色花哨文本框；重型多章模型若需章首提炼，可用模板内置纯黑白细线 `\chaptertakeaway{...}`（每章最多 1 个、≤ 3 行）。
- **答案闭环**：每个 `results` 节点末尾必须用明确收口句（“因此/由此可得/问题N的答案为…”）逐项答复 `deliverables`，并用 `\textbf{}` 强调核心精确数值。
