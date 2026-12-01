# NewMathAgent

数学建模竞赛的全自动写作 Agent。它把「读题 → 建模设计 → 编码计算 → 论文撰写 → 排版验收」整条链路
拆成 17 个阶段，每个阶段由一个独立的 skill 驱动，并在关键位置插入评审门禁。

> 当前状态：可运行
> 链路能端到端跑通四问建模题，产出正文 PDF、附录 PDF 与一个可离线打开的交互式 Demo。

<img width="1276" alt="驱动面板：左侧是 17 个阶段的进度与逐阶段耗时，右侧是实时运行日志" src="docs/images/panel.png">

面板左侧是 17 个阶段的进度与逐阶段耗时，右侧是各阶段的实时运行日志。<br>
顶栏可以上传赛题、从任意阶段重跑、暂停或停止；门禁不过会亮黄灯等人决策或通过托管一键决策。<br>
上面这张是一次完整跑链的实况：四问题、总耗时约 18 小时。但是实际上约 12 小时(即到 9 阶段结束以后)就是差不多完成的状态了，
后续的步骤只是对论文的打磨和去ai味儿的效果。<br>
论文正文P32页附录（支撑材料清单表）现在由 9 阶段收尾时就写好——停在 9 阶段结束拿到的就是完整稿
(2026-10-17 已把它的编写从 14 阶段解耦到 9 阶段；14 只负责对账与版式层修补)，
也可以通过暂停并选择接受并披露按钮来跳过中间阶段，从而直接达到 14 阶段。<br>
时间不是硬性要求，当然可以更短，由于agent会给出判词并进行上一阶段重跑，所以时间会略长。<br>
这一切是为了产物的质量！实际上，任意阶段跑完都可以点接受并披露从而跳过重跑优化的过程。<br>
**即如果比较注重时间且淡化质量，则完成速度其实可以非常快，这完全取决于你的选择！**

## 它会产出什么

一条链跑到底，工作区里会有：

- `正文.pdf`、`附录A.pdf` —— 按国赛模板排版的成稿，两个独立工程分别编译；
- `result1.xlsx` … —— 各问结果表；
- `demo.html` —— 单文件离线交互页，双击即用，可现场试算；
- `其余文件/` —— 论文 LaTeX 源码、各阶段报告、画图脚本；
- `运行说明.md` —— 提交件清单。

提交件统一收在 `产物/提交作品/最新作品/`，可以直接打包提交。

<img width="620" alt="提交件文件夹实况：正文与附录A两个 PDF、demo.html、结果表、平铺的源码与题目附件、其余文件目录" src="docs/images/deliverables.png">

上面这张就是交付时那个文件夹：两个 PDF 与 `demo.html` 在最上面，结果表、`q1–q4.py`
与题目附件平铺在同一层，`其余文件/` 里放论文 LaTeX 源码与各阶段报告。

## 当前能力

- **17 阶段链**：题目读取、文献定向、建模设计、建模评审门禁、编码计算、结果可信度审计（含实现保真）、稳健性、
  技术路线图、绘图门禁、论文撰写、数学论证门禁、跨问一致性、评分标终审、按评分判词返修、
  排版与版式、验收、交互 Demo。顺序与职责见 `docs/STAGE_CHAIN.md`。
- **人工检查点**：⓪ 读完题会停下等你核对（左栏原 PDF、右栏渲染后的题面），确认后才往下跑；
  门禁不过或阶段超时会亮黄灯，由你选择重试、回退、延长或接受并披露。

<img width="1276" alt="⓪ 读题确认页：上半是 AI 读到的原件去向表（每份改判去向），下面左栏是原 PDF、右栏是渲染后的题面，底部是「再试一次」与「确认并开始跑链」" src="docs/images/read_question.png">

- **评审门禁**：建模评审、数学论证、跨问一致性、评分标终审各用独立子 agent 分维度审，
  不通过就不放行。措辞类判词就地改写，不回退重写整篇。
- **实现保真**：④ 把建模报告里的中心公式/选择规则落成 `IMPLEMENTATION_CONTRACT.json` 与自检证据，
  ⑤ 在稳健性之前独立重写探针复核代码是否真的实现了它（FAIL 回 ④/②）；⑩ 只审论文是否把
  已认证的结果写对、证明是否成立，不重复做代码审计。
- **问题契约（跨题复用）**：④ 另写 `PROBLEM_CONTRACT.json`，声明本题的坐标系/事件/交付窗口/
  claim/物理约束/图语义；`lib/problem_contract/` 用同一套检查器核对结果、图和论文，
  换题只换契约数据，不改检查代码。详见 `docs/PROBLEM_CONTRACT.md`。
- **网页驱动面板**：上传赛题、看阶段进度与运行日志、在黄灯上做决策，也可以一键托管；⓪ 读题确认并开跑时会自动开启，随时可再点「托管」取消。
- **提交件打包**：收口时按白名单打成提交形状，清单逐项对账。
- **回归套件**：600 余条用例，覆盖驱动、门禁、交付、排版与前端。

## Skills 一览

工作流按 ⓪–⑯ 串联，也可以按阶段单独调用；每个 skill 都是 `skills/<name>/SKILL.md`，
索引在 [`skills/skills.sh.json`](skills/skills.sh.json)。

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
| [`12Rubric-final`](skills/12Rubric-final/SKILL.md) | 四份评委视角评分标终审 + 成稿硬错误扫描（文本/结构/图表引用/数值/数学措辞/引用真实性）+ 交付内容组预检（清单/末页表/声明文件/物理三维 QA，从 ⑮ 前移） | `RUBRIC_REVIEW.md` |
| [`13Repair-by-rubric-verdict`](skills/13Repair-by-rubric-verdict/SKILL.md) | 按 ⑪/⑫/⑮ 判词定点返修 | `FIX_REPORT.md` |
| [`14Layout-and-format`](skills/14Layout-and-format/SKILL.md) | 版式、浮体、页数、逐页目检 | `FORMAT_REPORT.md` |
| [`15Verification`](skills/15Verification/SKILL.md) | 终件确认：终件一致性/编译/版式/PDF 视觉/提交包完整性（内容审查已前移到 ⑧/⑩/⑪/⑫） | `VERIFY_REPORT.md` |
| [`16Web-demo`](skills/16Web-demo/SKILL.md) | 交互 Demo、三维主视图、截图 | `demo/`、`DEMO_REPORT.md` |

工具 skills：

| Skill | 用途 |
| --- | --- |
| [`research-figures`](skills/research-figures/SKILL.md) | 科研绘图与示意图：claim→候选池→figure_map→主图、108 原子图、bundle/spec/lock、draw.io 示意图 |
| [`metaheuristic-optimization`](skills/metaheuristic-optimization/SKILL.md) | 启发式优化算法参考 |
| [`doctor`](skills/doctor/SKILL.md) | 环境检查与安装指引 |
| [`_references`](skills/_references/SKILL.md) | 各阶段共享规范知识库 |

技能源文件只放在 `skills/`；`.claude/skills` 是本地投影（`runtime/sync_project_skills.py --write` 生成），
不提交。阶段 agent 在 headless 模式下直接读 `skills/<name>/SKILL.md`，不依赖用户级技能。

## 在一台新电脑上运行

按顺序做这几步即可。仓库里的路径都相对于项目根目录，不依赖任何本机绝对路径。

### 1. 安装基础环境

- Claude Code（必需）。整个项目都是驱动 shell 出去跑一次 `claude -p`，没有它运行不了。
  装 VSCode 或 Cursor 的 Claude Code 扩展或装在 PATH 里的独立 CLI；
- Python 3.11（`requirements.lock.txt` 只在该版本认证；3.12+ 会被 `doctor` 硬拦）；
- XeLaTeX（论文编译，必需）；
- Poppler（PDF 逐页转图，验收阶段用，必需）；
- Git Bash（⑫ 的 `writing_check.sh` 需要 `bash`，必需）；
- 中文字体 SimSun/SimHei/KaiTi（论文模板必需）；
- Edge 或 Chromium（⑯ demo 截图；没有它会缺截图）；
- Pandoc、draw.io desktop（导出与画图；drawio 缺失时 `fig_roadmap` 可走
  matplotlib，但必须在 `DRAWIO_REPORT.md` 记录 `renderer: matplotlib`）。

驱动会自己去找 `claude`：先看 `.env` 里的 `WEBDRIVER_CLAUDE`，再扫 `~/.vscode/extensions`、
`~/.vscode-server/extensions`、`~/.vscode-insiders/extensions`、`~/.cursor/extensions`（取最新的
那个版本），最后回退 PATH。装在别处就在 `.env` 里写 `WEBDRIVER_CLAUDE=<完整路径>`。
装完跑 `python runtime/doctor.py` 核对。它按 `config/environment.lock.json` 检查
Python 版本、包版本、外部工具、字体和项目技能注册；硬依赖缺失返回非零，
补丁差异/可选工具缺失进 `warnings`。

### 2. 首次初始化

双击根目录的 `setup.bat`（或 `python runtime/bootstrap.py`）：它会建项目 `.venv`、
安装 `requirements.txt`、并写出 `config/runtime.local.json`。已经手动建好 venv 的，
也可以只跑 `python runtime/bootstrap.py --skip-install --python <解释器>` 写配置。
之后 `run.bat` 在配置缺失时也会自动调它一次。

手动安装等价于：

```bash
pip install -r requirements.txt
```

要精确复现开发时测过的版本，改用 `requirements.lock.txt`。装完可以核对：

```bash
python runtime/doctor.py
```

它会实际导入每一个包，并把缺失项与外部工具逐个报出来。

### 3. 指明本机的解释器与工具目录

`setup.bat` 已经写好 `python`；还需要按本机情况补 `tool_directories`。也可以手动从
`config/runtime.local.json.example` 复制，填两项：

- `python`：项目专用解释器的完整路径（建议为本项目单独建一个 venv，不要用系统 Python）；
- `tool_directories`：XeLaTeX、Pandoc、draw.io 的 bin 目录，启动时只拼进本进程的 PATH。

这份文件只影响本机，不随仓库分发。

注册项目技能（Claude Code 只从 `.claude/skills` 发现技能；源文件仍在 `skills/`）：

```bash
python runtime/sync_project_skills.py --write
```

`run.bat` 启动时会自动做一次。它只在本地生成投影，不提交；`--check` 可查漂移。
阶段子进程默认加 `--setting-sources project,local`、`--strict-mcp-config`、
`--disable-slash-commands`，不会加载用户级 `~/.claude/skills` 或用户 MCP。

### 4. 模型配置

打开 `run.bat` 即可在 Web 端配置模型，也可以选择直接在 `.env` 文件里填写。

<img width="1276" alt="开屏的模型配置页：端点、密钥、模型名三个键在网页上填，模型名旁有 [1M] 勾选框，左下是「测试连接」" src="docs/images/env.png">

```dotenv
ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
ANTHROPIC_AUTH_TOKEN=your-api-key
ANTHROPIC_MODEL=deepseek-flash[1M]
```

### 5. 启动

双击项目根目录的 `run.bat`。首次运行若缺 `config/runtime.local.json`，它会先调
`setup.bat` 建环境；之后起 Web 驱动、等它就绪，然后自动打开前端面板
（重复点击不会起额外面板）。命令行精细控制用 `run.ps1`：

```powershell
.\run.ps1                              # 只读检查依赖
.\run.ps1 lib/web/server.py --port 8901
.\run.ps1 -m regression --quick
.\run.ps1 -m regression --full
```

### 6. 上传赛题

在面板顶栏点「⬆ 上传题目」选择整个赛题文件夹（题面、附件、数据一起），或把文件夹拖进高亮区。<br>
⓪ 阶段会先读题并停下由你核对，确认后再从 ① 阶段起跑。

## 目录结构

| 位置 | 作用 |
|---|---|
| `lib/web/` | 驱动本体（`python lib/web/server.py`）、门禁、前端 `lib/web/static/` |
| `lib/delivery/` | 把工作区打包成提交形状（`python -m lib.delivery package\|check\|report`） |
| `lib/publication/` | 页数与版式检查（`python -m lib.publication check`） |
| `lib/visualization/` | 画图库与图证据（`python -m lib.visualization audit`） |
| `lib/result_contract/` | 结果契约（`python -m lib.result_contract build\|audit`） |
| `lib/problem_contract/` | 通用问题契约（`python -m lib.problem_contract --stage code\|audit\|drawio\|write\|cross\|verify`） |
| `skills/` | 17 个阶段 skill + 工具 skill，索引见 `skills/skills.sh.json`、顺序见 `docs/STAGE_CHAIN.md` |
| `setup.bat` | 首次初始化：`runtime/bootstrap.py` 建 `.venv`、装依赖、写 `runtime.local.json` |
| `runtime/` | 入口脚本与运行期状态：`bootstrap.py`、`launch.py`、`doctor.py`、`sync_project_skills.py`、`quality/` 回执、`web_run.log` |
| `regression/` | 缺陷拦截回归样例，干净检出上应全绿 |
| `request/` `data/` | 赛题输入（`request/` 运行时生成）。会被哈希进阶段指纹，跑起来之后不要再动 |
| `产物/` | 输出与归档（运行时生成）：`各阶段产物/最新产物`、`提交作品/最新作品` |
| `config/` `docs/` | 阈值配置与说明文档 |
| `.env` | 模型 API 与出站代理配置 |

## 说明

- 阶段的产物落在 `产物/` 下，路径可以在面板里改。
- 换题时两个「最新」目录会整目录改名成 `<题目标识_日期_时间>/` 归档，同一题反复重跑不用清理。
- 外部工具不是 pip 包，装不到 Python 环境里：论文编译要 XeLaTeX，逐页目视要 Poppler 的 `pdftoppm`。
- 驱动默认把 API 端点摘出系统代理；需要改动见 `.env.example`。
