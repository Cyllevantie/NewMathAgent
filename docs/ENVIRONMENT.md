# 项目 Python 环境

项目专用环境由 `config/runtime.local.json` 指向；本机开发环境在
`E:\miniconda3\envs\NewMathAgent`，新机器用 `setup.bat` 建仓库内 `.venv` 即可。
它与 conda base、其他项目环境隔离；启动器只为当前进程及其子进程配置 PATH，
退出后还原，不修改全局 PATH。运行时优先使用配置中的解释器，不靠猜测哪个环境有库。

最快的一条路：双击根目录的 `run.bat` —— 它起 Web 驱动、等它就绪、然后自动打开前端面板（已经在跑就只开面板，不会起第二个）。`.bat` 不走 PowerShell 的脚本策略，所以在这台 `Restricted` 的机器上也不用带 `-ExecutionPolicy Bypass`。逻辑在 `runtime/launch.py`（为什么不全写在 `.bat` 里，见它的 docstring）。

要命令行精细控制时，在项目根目录的 PowerShell 使用：

```powershell
.\run.ps1                              # 只读检查依赖
.\run.ps1 -m regression --quick         # 日常契约和驱动冒烟
.\run.ps1 -m regression --full          # 含真实模板编译与 atlas 渲染
.\run.ps1 lib/web/server.py --port 8901
.\run.ps1 -m lib.publication check
.\run.ps1 -m lib.visualization audit
```

若 PowerShell 的脚本策略阻止执行，直接调用 config/runtime.local.json 中的 Python 完整路径。不要为方便运行而全局降低脚本策略。未重启的旧 Web 服务仍使用它启动时的环境。

重建方式：直接跑 `setup.bat`（uv 优先，否则用当前 Python 建 `.venv`），或手动用
Python 3.11 创建专用 venv 后 `python -m pip install -r requirements.txt`。
安装缓存可临时用 `PIP_CACHE_DIR` 指到任意可写目录；不改系统级 pip 设置。
`requirements.lock.txt` 记录本机经过测试的精确版本。

缺包时先运行 runtime/doctor.py；该检查实际导入库，报告缺失或损坏及版本，不自动安装。未来题目确实需要额外求解器等依赖时，先列明用途、目标环境和安装方式，再按授权补装。不要预装与当前任务无关的大型深度学习或GPU环境。

外部工具分开处理：XeLaTeX 用于现有论文模板（推荐轻量 **TinyTeX** 配合 `config/tinytex-packages.txt` 装宏包，或 **MiKTeX**，无需 7GB 完整 TeX Live）；PDF 逐页转 PNG 已由内置 `PyMuPDF`（`python -m lib.publication render-pages`）完成，免装 Poppler/`pdftoppm`；`draw.io` 属于可选增强（不装也能跑通，缺失不影响 Matplotlib 数据绘图与路线图兜底，装了图 1 路线图更精致且保留可编辑源文件）。Python 包安装到 E 盘不代表这些外部工具也必须搬家。

开发机已把现有 XeLaTeX 和可选工具目录写进 `tool_directories`，供启动器
拼进当前进程 PATH；没有重新安装这些工具。某些沙箱会重写子进程 PATH；遇到此情况
使用配置中的工具完整路径。普通 Windows 进程中已验证启动器的 PATH 继承。

**环境状态**：14项直接依赖全部实际导入成功，pip check 无依赖冲突，51项完整回归在同一个新环境全部通过、没有跳过（未启动现有Web服务或模型链）。

## 新设备

仓库侧的配置（端点/密钥/模型档位/产物路径/看门狗参数）跟着仓库走；机器侧的东西没法也不该跟着走，新机器上必须重做下面这几步。按顺序做：

1. **整个目录拷过去**，别挑文件 —— 缺 `lib/web/static/` 会在 import 期就 `RuntimeError`，缺 `config/*.json` 会让对应门禁静默关闭。
2. 首次初始化：双击 `setup.bat`（或 `python runtime/bootstrap.py`）。它会用 uv
   优先建 Python 3.11 的 `.venv`，否则用当前解释器建 venv（非 3.11 会被 `doctor` 硬拦）；
   安装 `requirements.txt`，写出 `config/runtime.local.json`。要精确版本加 `--exact`
   （用 `requirements.lock.txt`）。
   已有的 venv 可以只写配置：`python runtime/bootstrap.py --skip-install --python <解释器>`。
3. 检查/补 `config/runtime.local.json`：
   `python` = 上一步写好的 venv 解释器（**从旧机器拷来的那份写的是旧路径，必须重写**）；
   `tool_directories` = xelatex 所在 bin 目录（**硬依赖**，⑨写作/⑭排版/⑮验收全靠它；推荐 TinyTeX 或 MiKTeX），以及可选的 drawio 目录。
   drawio 属于**可选增强**：`fig_roadmap` 首选它（图 1 更精致且可手工微调）；不装也能跑通，自动走 matplotlib 兜底，但必须在
   `reports/DRAWIO_REPORT.md` 写 `renderer: matplotlib` 与原因（否则 ⑧ 会拦）。
4. 安装 **ZCode CLI**。驱动会为每个阶段启动 ZCode 的无头 CLI，不直接调用模型 HTTP API。
   `.env` 中的 `WEBDRIVER_ZCODE` 可指定 CLI 完整路径；留空时按 PATH 与 ZCode 桌面版安装位置查找。
   桌面版的 `zcode.exe` 是 Electron 外壳，内置 CLI 位于 `resources/glm/zcode.cjs`，需要 Node.js 启动。
   模型、推理档与上下文窗口在 `config/model_profile.json` 中配置，模板为 `.example`；
   provider 凭据使用档案 `provider.apiKeyEnv` 指定的环境变量，模板默认是 `ZCODE_API_KEY`。
   子 agent 角色由 `.zcode/agents/*.md` 注册，项目指令使用根目录 `AGENTS.md`。
   阶段执行、事件与隔离契约见 `lib/web/kernel/README.md`；`runtime/doctor.py` 会检查
   ZCode CLI 是否可用、实际启动器路径以及模型配置状态。
5. 将 `.env.example` 复制成 `.env`，然后在开屏配置页填写 provider 端点、模型名和密钥。
   保存后，端点与模型进入 `config/model_profile.json`，密钥进入项目 `.env`。
   连接测试使用当前表单内容创建一次性隔离配置，不保存表单。也可手工配置
   `provider.apiKeyEnv` 指向的环境变量。示例档案中的 URL、模型名和密钥都是占位值，
   不会作为真实配置使用。密钥留空时可复用本机 provider 凭据；已保存档案指定的 provider
   必须在本机配置中存在，档案中的模型、端点和上下文窗口才会应用到隔离副本。
   本机 provider 文件保持不变，`ZCODE_PERSONAL_PROVIDER_CONFIG_FILE` 可指定其自定义路径。
   子 agent 默认继承主会话模型，阶段模型选项统一由模型档案控制。不要使用他人 `.env`，
   其中可能包含个人密钥。
6. 中文字体：论文模板（ctexart）要 SimSun/SimHei/KaiTi，matplotlib 走 `config/visualization.json` 的字体链（有 DejaVu 兜底，但 DejaVu 没有 CJK 字形 ⇒ 中文会变方框）。英文版 Windows 会缺。
   `skills/15Verification/scripts/writing_check.sh` 仅手动排障用（不在链上；若要跑，可用 Git Bash，`bash` 已降为可选）；
   ⑯ 截图使用 Windows 自带 Microsoft Edge（或 Chromium）。`runtime/doctor.py` 会按 `config/environment.lock.json`
   检查这些，不再只查 Python 包。
7. 换题：`request/`、`data/` 里现在是上一道题的题面与附件，开跑前替换；`runtime/periodic_check.py` 里的"串题残留"词表也要跟着题换（否则哨兵每次误报）。
8. 放在可写目录（别放 `Program Files`、只读共享、或实时同步/被反病毒锁的目录 —— 驱动 import 期就要建目录写文件）。
9. 双击 `run.bat` —— 首次缺 `config/runtime.local.json` 时会先调 `setup.bat` 建环境；
   然后起驱动 + 等就绪 + 打开面板。起不来它会列出按概率排的原因。
10. 自检：`run.ps1 runtime/doctor.py`（解释器身份、包版本、ZCode CLI、外部工具和字体
    逐项检查；硬依赖缺失返回非零，可选工具缺失进 `warnings`），以及
    `python lib/web/healthcheck.py`（技能、结构、前端与本机端点检查）。

驱动本身是 Windows 专有的（`taskkill`、`ctypes`/`wintypes`、`winreg`、PowerShell 抓进程表），迁移目标得是 Windows。

## ZCode 模型端点与出站代理

模型端点在 `config/model_profile.json` 的 `provider.baseUrl` 中配置，密钥由
`provider.apiKeyEnv` 指定并保存在项目根 `.env`。驱动启动时读取 `.env`，但不会覆盖
进程里已经存在的环境变量。空值表示未设置。连接测试和阶段调用都以模型档案为配置来源，
连接测试临时采用表单当前值。

阶段调用从物化后的 provider 配置读取 API 主机，代理由 `FMA_API_PROXY` 控制，默认 `auto`。
`auto` 只把当前 ZCode API 主机设为直连，外网搜索继续使用代理；`system` 保持系统和进程代理，
`off` 通过 `NO_PROXY=*` 让所有出站直连。`FMA_NO_PROXY_EXTRA` 可增加额外直连主机。
CLI 子进程使用代理环境变量，Python（urllib/requests）读取 Windows 系统代理。
连接测试按当前表单端点应用代理策略，启动日志会记录本轮策略。

外部工具与字体按 `config/environment.lock.json` 检查。硬依赖包括 ZCode CLI、`xelatex`、
中文字体与 14 个 Python 包。其他可选工具（`drawio`、`msedge`）缺失只记 warning，
PDF 转图默认使用内置 `PyMuPDF`。
drawio 缺失时 `fig_roadmap` 可走 matplotlib，但必须在 `DRAWIO_REPORT.md` 写
`renderer: matplotlib`；⑧ 的 `check_renderer.py` 会拦没有留痕的报告。

ZCode 档案中的 `contextWindow` 是写入 provider model rule 的配置值，并作为自动压缩策略计算阈值的分母；实际 provider 窗口由上游决定。当前尚未通过长上下文运行确认这个配置如何影响实际压缩触发点，因此不能把填写 500K 或 1M 当作已验证的实际生效值。

ZCode 内核还有三个由项目 `.env` 控制的运行参数。`FMA_ZCODE_MODE` 设为 `yolo` 或 `edit`，默认 `yolo`，控制阶段 CLI 的权限模式；无效值回落为 `yolo`。`FMA_ZCODE_DISALLOWED` 设置 `--disallowed-tools` 的禁用工具列表，留空时使用内置默认列表 `AskUserQuestion EnterPlanMode ExitPlanMode`。`FMA_ZCODE_WORKFLOW_MODE` 非空时会传入 `--workflow-mode` 和指定值，留空时不传该参数并使用 CLI 默认模式。
