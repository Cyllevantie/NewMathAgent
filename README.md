<div align="center">

# NewMathAgent

**数学建模竞赛全流程全自动生产 Agent**

将「读题 → 文献 → 建模 → 编码 → 审计 → 绘图 → 写作 → 证明 → 润色 → 排版 → 验收 → 交互 Demo」拆解为 **17 个独立阶段 · 5 大职责域 · 7 道质量门禁**，传进赛题即可端到端跑出可提交的论文 PDF、结果表、源码与离线 3D 交互工作台。

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](#快速上手精简依赖版)
[![Pipeline](https://img.shields.io/badge/Pipeline-17%20Stages%20%C2%B7%205%20Zones-10B981)](#核心能力与五域架构)
[![Templates](https://img.shields.io/badge/Templates-CUMCM%20%7C%20MathorCup%20%7C%20MCM%20%7C%20APMCM-6366F1)](#为什么做-newmathagent实战战绩)
[![License](https://img.shields.io/badge/Open%20Source-Free%20%26%20Local--First-F59E0B)](#坦诚局限与开源初衷)

[核心亮点](#核心能力与五域架构) · [实战战绩](#为什么做-newmathagent实战战绩) · [界面与产物展示](#界面科研绘图与产物展示) · [快速上手](#快速上手精简依赖版) · [Skills 一览](#skills-一览) · [目录结构](#目录结构)

<br>

<img width="1200" alt="NewMathAgent 全新工作台：支持四套竞赛模板切换、五套主题、17 阶段实时进度、门禁看板与全局项目助手" src="docs/images/ui_templates.jpg">

</div>

> **当前状态：可运行（端到端实战验证）**
> 完整四问建模链在开启门禁返修时约需 12–18 小时（⑨ 写作结束即可拿到完整正文与 P32 清单表，后续为打磨与去 AI 味儿阶段）；**所有阶段均可随时暂停或点击「接受并披露」跳过重跑**——追求速度或追求极限质量，完全由你掌控。

---

## 为什么做 NewMathAgent：实战战绩

市面上很多同类建模工具只拿旧赛题跑个局部演示，甚至长期停更。**NewMathAgent 由本科生作者在真实赛场上“以赛代练”持续迭代**——每打完一场比赛，都在**全程无人工干预**跑完端到端流程后，根据赛后结果反向打磨 Skill 与门禁：

| 竞赛实绩（全程无人工干预） | 演进阶段 | 对应内置模板 |
| --- | --- | --- |
| **全国大学生数学建模竞赛（CUMCM）省三等奖** | 早期端到端实跑 | `zh/cumcm-latex`（国赛标准模板） |
| **MathorCup 高校数学建模挑战赛 二等奖** | 增强科研绘图与契约审计 | `zh/mathorcup-latex` |
| **亚太杯（APMCM）等待评估中** · **美赛（MCM/ICM）模板持续完善中** | 英文双语写作与五域硬解耦 | `en/apmcm-latex` · `en/mcm-latex` |

我们用四套方法保证持续优化方向正确：
1. **跨模型客观 Eval**：日常低成本使用 `deepseek-flash[1M]` 跑全链，赛后用 **ChatGPT 等更强外部模型**做客观评审，避免“自家模型吹捧自家输出”。
2. **对标官网最高奖论文**：拆解历届特等奖/一等奖范文的建模逻辑、版式细节与配图结构，解耦沉淀到对应阶段 Skill。
3. **借公示期拿真实评委意见**：利用赛后公示异议通道收集评委真实扣分点，反向定位 Agent 短板并修补门禁。
4. **多赛制专用模板 + 科研绘图打磨**：为不同赛事单独适配 LaTeX 模板与 `7Route-diagram` / `research-figures` 原子图库。

---

## 核心能力与五域架构

为解决长上下文导致的后期输出混乱，以及“收尾阶段突然推荐回到前序重跑、永远跑不完”的死循环，系统将 **17 个阶段硬解耦为 5 个职责域（Z1–Z5）**：

```text
Z1 建模与计算（0–6） ──[Z1 出口封口]──▶ Z2 图表生产（7–8） ──▶ Z3 论文与证明（9–10）
                                                                       │
Z5 排版与终验（14–16） ◀───────────── Z4 质量与润色（11–13） ◀─────────┘
```

- **五域硬解耦 + 7 道质量门禁**：每个门禁只在所属域内闭环（如 Z4 `cross`/`rubric` 统一路由到 `fix`，Z5 `verify` 仅回 `format` 并限制 `verify → fix` 最多 1 轮）；跨域疑似前序漏检统一转入**只读仲裁器**与**托管三路分流**（误报忽略 / 域内局部修补 / 升级人工），绝不无休止跨大域重跑。
- **门禁看板 & 全局项目助手**：
  - 前端新增四泳道**门禁看板**（位于「图片」左侧），实时汇总五域状态、图件渲染进度与跨域仲裁卡片；
  - 新增可折叠**全局项目助手**侧边抽屉，支持只读文件溯源、受控动作确认，以及**上下文超 50% 自动压缩**防溢出；
  - 内置并发图渲染文件锁、`render_figure.py --all --workers N` 并行渲染与原生操作系统文件夹选择器。
- **渐进式 Skill 体系**：全部 17 个阶段 Skill 主文件均精简至 **≤ 250 行**（其中 9 个核心大 Skill 拆分为 `SKILL.md` 路由 + `references/*.md` 按需加载），大幅降低单阶段上下文稀释。
- **实现保真 + 问题契约**：④ 将建模中心公式/选择规则落成 `IMPLEMENTATION_CONTRACT.json`，⑤ 在稳健性之前独立编写探针复核；④ 另写 `PROBLEM_CONTRACT.json`（坐标系/事件/交付窗口/物理约束），换题只换契约不改检查代码。
- **人工检查点与一键托管**：⓪ 读题后左右分栏核对原 PDF 与解析结果；跑链后可开启「托管」，门禁不过时自动按回执返修或挂起亮黄灯交人决策。

---

## 界面、科研绘图与产物展示

### 1. 多主题工作台与实时状态

<img width="1200" alt="驱动面板：左侧是 17 个阶段的进度与逐阶段耗时，右侧是实时运行日志" src="docs/images/panel.png">

工作台支持 **5 套主题**（默认、手绘 Sketch、蓝图 Blueprint、像素 Pixel、深色 Dark）一键切换，右侧联动查看运行日志、Markdown 报告、科研图件与编译后 PDF：

<table>
  <tr>
    <td width="50%"><img alt="深色主题工作台" src="docs/images/ui_dark.jpg"></td>
    <td width="50%"><img alt="蓝图主题工作台" src="docs/images/ui_blueprint.jpg"></td>
  </tr>
  <tr>
    <td align="center"><sub>深色 Dark 主题</sub></td>
    <td align="center"><sub>蓝图 Blueprint 主题</sub></td>
  </tr>
</table>

### 2. 读题核对与科研绘图能力

<table>
  <tr>
    <td width="50%"><img alt="⓪ 读题确认页：左栏原 PDF、右栏解析后的题面" src="docs/images/read_question.png"></td>
    <td width="50%"><img alt="科研绘图与技术路线图：多面板数据图、3D 剖切示意图与路线图" src="docs/images/ui_figures.jpg"></td>
  </tr>
  <tr>
    <td align="center"><sub>⓪ 读题核对：原 PDF 与解析结果逐项比对后开跑</sub></td>
    <td align="center"><sub>⑦–⑧ 科研绘图与技术路线图（含 3D 剖切与多面板主图）</sub></td>
  </tr>
</table>

### 3. 离线单文件 3D 交互式 Demo（Stage ⑯）

链路收尾会自动生成单文件离线 `demo.html`（无外部 CDN 依赖，双击即用），将建模结论转化为可调参数、可旋转 3D 场景与实时验算的工作台，并自动截图嵌入附录首页：

<table>
  <tr>
    <td width="50%"><img alt="离线交互工作台：几何演化与参数探索" src="docs/images/demo_drying.jpg"></td>
    <td width="50%"><img alt="离线 3D 点云交互工作台" src="docs/images/demo_3d.jpg"></td>
  </tr>
  <tr>
    <td align="center"><sub>物理场演化离线交互 Demo</sub></td>
    <td align="center"><sub>三维点云与多维指标交互工作台</sub></td>
  </tr>
</table>

### 4. 最终交付包

两条链路产物统一收口在 `产物/提交作品/最新作品/`，直接对应竞赛提交要求：

- `正文.pdf`、`附录A.pdf` —— 按对应赛事模板编译，末页自带支撑材料清单表（英文 MCM 全包 25 页，APMCM 自动生成英文 AI 使用说明）；
- `支撑材料/` —— 散装可复现 `.py` 源码、`result*.xlsx` 结果表、`demo.html`、`运行说明.md`；
- `原始数据/` & `其余文件/` —— 题目附件、LaTeX 工程源码、各阶段审计报告与绘图脚本。

<div align="center">
<img width="620" alt="提交件文件夹实况：正文与附录A两个 PDF、demo.html、结果表、平铺的源码与题目附件、其余文件目录" src="docs/images/deliverables.png">
</div>

---

## 快速上手（精简依赖版）

> 仓库内所有路径均相对于项目根目录。外部工具已做**无损减负**：不再强制要求 Poppler（`pdftoppm`）、Git Bash、Pandoc 或 Node.js。

### 1. 环境准备（仅需 2 个必装外部软件）

| 类别 | 组件 | 说明 |
| --- | --- | --- |
| **必装** | **Python 3.11** | `requirements.lock.txt` 在 3.11 认证；3.12+ 会被 `doctor` 拦截 |
| **必装** | **Claude Code** | 安装 VSCode/Cursor 的 Claude Code 扩展或 CLI；找不到时在 `.env` 设 `WEBDRIVER_CLAUDE=<路径>` |
| **必装** | **XeLaTeX** | 论文编译必需；**推荐轻量 TinyTeX**（搭配 [`config/tinytex-packages.txt`](config/tinytex-packages.txt) 仅约 300–500 MB，免装 7 GB TeX Live）或 MiKTeX |
| **内置 / 自带** | **PyMuPDF · Edge · 中文字体** | `PyMuPDF` 随 Python 依赖安装并替代 `pdftoppm`（`python -m lib.publication render-pages`）；Windows 自带 Edge 与 `SimSun/SimHei/KaiTi` |
| **可选增强** | **draw.io desktop** | 不装也能跑通（`fig_roadmap` 自动走 matplotlib 兜底并登记）；装了路线图更精致且保留可编辑 `.drawio` 源文件 |

### 2. 初始化与自检

双击根目录 **`setup.bat`**（或执行 `python runtime/bootstrap.py`），脚本会自动创建 `.venv`、安装 `requirements.txt` 并生成本机 `config/runtime.local.json`。如有外部工具未在默认 PATH，可在 `config/runtime.local.json` 的 `tool_directories` 中补充 XeLaTeX / draw.io 的 bin 目录。

```bash
# 自检 Python 包、外部工具、字体与项目技能注册（不自动安装）
python runtime/doctor.py

# 同步项目技能投影到 .claude/skills（run.bat 启动时也会自动执行）
python runtime/sync_project_skills.py --write
```

### 3. 配置模型并启动

双击 **`run.bat`** 启动 Web 驱动并自动打开控制面板。首次使用会自动弹出 API 配置页（也可手动填写项目根 `.env`），推荐使用性价比较高的 `deepseek-flash[1M]`：

<div align="center">
<img width="960" alt="开屏的模型配置页：端点、密钥、模型名三个键在网页上填，模型名旁有 [1M] 勾选框，左下是「测试连接」" src="docs/images/env.png">
</div>

```dotenv
ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
ANTHROPIC_AUTH_TOKEN=your-api-key
ANTHROPIC_MODEL=deepseek-flash[1M]
```

命令行精细控制可使用 `run.ps1`：

```powershell
.\run.ps1                              # 只读检查依赖
.\run.ps1 lib/web/server.py --port 8901
.\run.ps1 -m regression --quick
.\run.ps1 -m regression --full
```

### 4. 上传赛题开跑

在顶栏选择比赛模板 → 点「⬆ 上传题目」选择赛题文件夹（或直接拖入）→ 在 ⓪ 读题核对页确认无误后开启全链（可随时开启/取消「一键托管」）。

---

## Skills 一览

工作流按 ⓪–⑯ 串联，也可以按阶段单独调用；每个 skill 都是 `skills/<name>/SKILL.md`，索引在 [`skills/skills.sh.json`](skills/skills.sh.json)。

| Skill | 用途 | 主要产物 |
| --- | --- | --- |
| [`0Intake-readproblem`](skills/0Intake-readproblem/SKILL.md) | 读题、核对原件去向，停下等人确认 | `INTAKE_REPORT.md` |
| [`0Start-mathmodel`](skills/0Start-mathmodel/SKILL.md) | 总控入口：偏好、plan/todo、阶段顺序 | `plan.md`、`todo.md` |
| [`1Literature-orientation`](skills/1Literature-orientation/SKILL.md) | 文献方向与机理基线 | `LITERATURE_DIRECTION.md` |
| [`2Modeling-design`](skills/2Modeling-design/SKILL.md) | 建模设计、创新台账、方法事实清单 | `ANALYSIS_MODELING_REPORT.md`、`METHODS.json` |
| [`3Modeling-review-gate`](skills/3Modeling-review-gate/SKILL.md) | 数学/题意/机理/数据设计评审 | `MODELING_REVIEW_REPORT.md` |
| [`4Coding-and-computation`](skills/4Coding-and-computation/SKILL.md) | 编码、运行、结果表、数据图 bundle/spec/lock、方法实现差异 | `code/`、`RESULTS_REPORT.md`、`IMPLEMENTATION_NOTES.json` |
| [`5Result-credibility-audit`](skills/5Result-credibility-audit/SKILL.md) | 实现保真与结果可信度审计 | `RESULT_AUDIT_REPORT.md` |
| [`6Robustness`](skills/6Robustness/SKILL.md) | 参数扰动、bootstrap、敏感性 | `ROBUSTNESS_REPORT.md` |
| [`7Route-diagram`](skills/7Route-diagram/SKILL.md) | 数据图渲染 + 技术路线图/流程图 + 唯一机理图决策 | `figures/*.pdf`、`DRAWIO_REPORT.md`、`METHOD_INVENTORY.json`、`MECHANISM_DECISIONS.json` |
| [`8Figure-gate`](skills/8Figure-gate/SKILL.md) | 图全集复核、登记、版式、渲染器留痕 | `FIGURE_REVIEW_REPORT.md` |
| [`9Paper-writing`](skills/9Paper-writing/SKILL.md) | 论文撰写、提交清单、运行说明、AI 说明 | `paper/`、`SUBMISSION_MANIFEST.json` |
| [`10Math-proof-gate`](skills/10Math-proof-gate/SKILL.md) | 公式/推导/数学措辞审查 | `MATH_PROOF_REPORT.md` |
| [`11Cross-question-check`](skills/11Cross-question-check/SKILL.md) | 跨问符号、口径、结论一致性 | `CROSS_QUESTION_REVIEW.md` |
| [`12Rubric-final`](skills/12Rubric-final/SKILL.md) | 成稿风味门禁：只读 ③/⑤/⑥/⑩/⑪ 的最终裁决并信任；只判 AI 痕迹、论文呈现与论文侧合规红线；不回退生产阶段 | `RUBRIC_REVIEW.md` |
| [`13Repair-by-rubric-verdict`](skills/13Repair-by-rubric-verdict/SKILL.md) | 按 ⑪/⑫/⑮ 判词定点返修 | `FIX_REPORT.md` |
| [`14Layout-and-format`](skills/14Layout-and-format/SKILL.md) | 版式、浮体、页数、逐页目检 | `FORMAT_REPORT.md` |
| [`15Verification`](skills/15Verification/SKILL.md) | 终件确认：终件一致性/编译/版式/PDF 视觉/提交包完整性（内容审查已前移到 ③/⑤/⑥/⑧/⑨/⑩/⑪） | `VERIFY_REPORT.md` |
| [`16Web-demo`](skills/16Web-demo/SKILL.md) | 交互 Demo、三维主视图、截图 | `demo/`、`DEMO_REPORT.md` |

工具 skills：

| Skill | 用途 |
| --- | --- |
| [`research-figures`](skills/research-figures/SKILL.md) | 科研绘图与示意图：claim→候选池→figure_map→主图、108 原子图、bundle/spec/lock、draw.io 示意图 |
| [`metaheuristic-optimization`](skills/metaheuristic-optimization/SKILL.md) | 启发式优化算法参考 |
| [`doctor`](skills/doctor/SKILL.md) | 环境检查与安装指引 |
| [`_references`](skills/_references/SKILL.md) | 各阶段共享规范知识库 |

> 技能源文件统一放在 `skills/`；`.claude/skills` 是本地投影（`runtime/sync_project_skills.py --write` 生成，不提交仓库）。

---

## 目录结构

| 位置 | 作用 |
| --- | --- |
| `lib/web/` | Web 驱动本体（`server.py`）、五域门禁、只读仲裁（`arbitrator.py`）、全局助手（`assistant.py`）与前端（`static/`） |
| `lib/delivery/` | 按白名单打包交付物（`python -m lib.delivery package\|check\|report`） |
| `lib/publication/` | 页数预算、版式校验与内置 PyMuPDF 转图（`python -m lib.publication check\|render-pages`） |
| `lib/visualization/` | 科研绘图引擎、并发锁与图证据审计（`python -m lib.visualization audit`） |
| `lib/result_contract/` | 结构化结果契约（`python -m lib.result_contract build\|audit`） |
| `lib/problem_contract/` | 通用问题契约（`python -m lib.problem_contract --stage code\|audit\|drawio\|write\|cross\|verify`） |
| `skills/` | 17 个阶段 Skill + 工具 Skill（渐进式 `SKILL.md` + `references/`），顺序见 [`docs/STAGE_CHAIN.md`](docs/STAGE_CHAIN.md) |
| `setup.bat` / `run.bat` | 一键初始化环境与启动面板 |
| `runtime/` | 引导与运行期工具：`bootstrap.py`、`launch.py`、`doctor.py`、`sync_project_skills.py`、`web_run.log` |
| `regression/` | 完整回归测试套件，干净检出上应全绿 |
| `config/` `docs/` | 门禁配置、[`tinytex-packages.txt`](config/tinytex-packages.txt)、环境与契约文档 |
| `request/` `data/` | 赛题输入（跑起后会被哈希进阶段指纹，运行期勿手动修改） |
| `产物/` | 输出与归档（换题时自动按 `<题目标识_日期_时间>/` 归档历史「最新」目录） |

---

## 坦诚局限与开源初衷

- **能力边界**：这套通用流程可以帮助零背景同学完整跑完竞赛并拿到奖项，但现阶段**不一定能稳定拿下最高奖**——AI 在超复杂示意图绘制上仍有提升空间，面对“既懂赛题又使用旗舰大模型”的顶尖人类队伍仍有差距；目前也仍依赖外部 Claude Code CLI 作为执行壳，后续会继续优化解耦。
- **开源初衷**：作者最初只是因为好奇“计算机学生与其花几十小时啃课程，不如打磨一个能进化的数学建模 Agent”。项目做到今天选择**完全开源免费、无任何收费套路**，欢迎下载试用、提 **Issue / PR**，如果对你有帮助，也欢迎点一颗 **Star** 支持后续更新！
