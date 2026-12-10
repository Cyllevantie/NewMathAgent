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
4. 装**内核 CLI**。驱动不是"调 API"，是每个阶段 shell 出一次内核命令：
   - 缺省 **ZCode CLI**（`zcode`）：在 `.env` 里设 `WEBDRIVER_ZCODE=<完整路径>`；
     模型/推理档/上下文窗口走 `config/model_profile.json`（模板 `.example`），
     子 agent 角色走 `.zcode/agents/*.md`，指令文件是 `AGENTS.md`；
   - 回退 **Claude Code**（`FMA_KERNEL=claude`）：装 VSCode/Cursor 扩展或 CLI，
     找不到时设 `WEBDRIVER_CLAUDE=<完整路径>`。
   两个内核的 argv 与事件契约见 `lib/web/kernel/README.md`；`runtime/doctor.py` 的
   `kernel` 项会报「哪个能用、当前选的是哪个」。
   Claude 内核下驱动仍给每个阶段加 `--setting-sources project,local`、`--strict-mcp-config`，
   并关闭 Skill 工具（`FMA_DISABLE_SKILLS=1`，可设 0 调试）：阶段只认仓库
   `skills/<name>/SKILL.md`，用户级 `~/.claude/skills`、用户 settings 和用户 MCP
   不会混进来。项目技能投影由 `runtime/sync_project_skills.py --write` 生成到
   `.claude/skills`（`run.bat` 启动时自动做；ZCode 内核不需要这一层）。
5. 把 `.env.example` 复制成 `.env`，至少填三样：`ANTHROPIC_BASE_URL`（端点）、
   `ANTHROPIC_AUTH_TOKEN`（密钥，或 `ANTHROPIC_API_KEY`）、`ANTHROPIC_MODEL`（模型）。
   **一个模型走到底**：子 agent 由 `config/agents.json` 的 `model: inherit` 跟随主模型；
   需要单独指定后台小活/档位时，再把 `CLAUDE_CODE_SUBAGENT_MODEL` /
   `ANTHROPIC_DEFAULT_*_MODEL` 写进 `.env`（写进去才会随 `--settings` 递）。
   **别用别人给的 `.env`**：里面是别人的密钥。
6. 中文字体：论文模板（ctexart）要 SimSun/SimHei/KaiTi，matplotlib 走 `config/visualization.json` 的字体链（有 DejaVu 兜底，但 DejaVu 没有 CJK 字形 ⇒ 中文会变方框）。英文版 Windows 会缺。
   `skills/15Verification/scripts/writing_check.sh` 仅手动排障用（不在链上；若要跑，可用 Git Bash，`bash` 已降为可选）；
   ⑯ 截图使用 Windows 自带 Microsoft Edge（或 Chromium）。`runtime/doctor.py` 会按 `config/environment.lock.json`
   检查这些，不再只查 Python 包。
7. 换题：`request/`、`data/` 里现在是上一道题的题面与附件，开跑前替换；`runtime/periodic_check.py` 里的"串题残留"词表也要跟着题换（否则哨兵每次误报）。
8. 放在可写目录（别放 `Program Files`、只读共享、或实时同步/被反病毒锁的目录 —— 驱动 import 期就要建目录写文件）。
9. 双击 `run.bat` —— 首次缺 `config/runtime.local.json` 时会先调 `setup.bat` 建环境；
   然后起驱动 + 等就绪 + 打开面板。起不来它会列出按概率排的原因。
10. 自检：`run.ps1 runtime/doctor.py`（解释器身份、包版本、外部工具、字体、项目技能注册
    逐项检查；硬依赖缺失返回非零，补丁差异/可选工具缺失进 `warnings`）、
    `python lib/web/healthcheck.py`（技能、结构、前端与本机端点检查）。
    项目技能投影可单独跑 `python runtime/sync_project_skills.py --check`。

驱动本身是 Windows 专有的（`taskkill`、`ctypes`/`wintypes`、`winreg`、PowerShell 抓进程表），迁移目标得是 Windows。

## 模型 API 与出站代理（项目根 `.env`）

模型端点和密钥放在项目根 `.env`（模板见 `.env.example`），驱动启动时读进 `os.environ`，调 `claude -p` 时**再以 `--settings` 递给各阶段子进程**（命令行给的 settings 优先级最高）—— 两条缺一不可：CLI 读的是它自己的 settings 链，用户级 `~/.claude/settings.json` 里的 `env` 块压得过继承来的环境变量，只塞环境变量时 `.env` 里那把钥匙**从未被用过**而链照样跑得出结果（2026-10-04 实测）。两条一起给，配置才真的跟着仓库走、不再依赖这台机器上 Claude CLI 自己的登录与设置。启动日志会打印一行（密钥打码）：`🧩 模型配置来源：…`。认的名字就是 CLI 自己的那几个：`ANTHROPIC_BASE_URL`、`ANTHROPIC_AUTH_TOKEN`（或 `ANTHROPIC_API_KEY`）、`ANTHROPIC_MODEL`、`ANTHROPIC_SMALL_FAST_MODEL`；**已存在的环境变量优先**（临时 `$env:X=...` 调试时那个生效，不被文件悄悄盖掉）。空值 = 没设（`KEY=` 只是把那行摆出来，不会往环境里塞空串）。`.env` 里有密钥，别连整个目录一起外发。

**口径：一个模型走到底，但所有档位都由项目 `.env` 交代。** 驱动现在把
`ANTHROPIC_API_KEY`、`ANTHROPIC_SMALL_FAST_MODEL`、`CLAUDE_CODE_SUBAGENT_MODEL`
和 `ANTHROPIC_DEFAULT_*` 放进 `--settings`，但**档位别名只认 `.env` 里写过的键**
（`_DOTENV_KEYS`）：驱动进程从 Claude Code 继承来的用户级 env 不会被原样转发。
`config/agents.json` 的每个子 agent 显式写 `model: inherit`。这样即使新机器没有
`~/.claude/settings.json`，子 agent 也不会回落到 CLI 自带的官方模型 id。**仍然推荐**
在 `.env` 里写 `CLAUDE_CODE_SUBAGENT_MODEL=<主模型名>` 作为兜底；不写也能靠
`inherit` 跟主模型。

> `regression/test_local_decoupling.py` 的哨兵仍然要求模板里有那三个基础键；
> 新加的键都必须通过 `--settings` 递，不能只塞环境变量（用户级 settings 会压过它）。

## 阶段隔离与项目自包含

`lib/web/server.py::_call` 启动每个阶段时固定加：

- `--setting-sources project,local`：只加载仓库 `.claude/settings.json` /
  `.claude/settings.local.json`，不读用户级 `~/.claude/**`；
- `--strict-mcp-config`：只加载本阶段 `--mcp-config` 指定的项目 MCP；
- `--disable-slash-commands`（默认）：阶段输入是 `skills/<name>/SKILL.md` 文件，
  不依赖 Skill 工具；用户级技能因此不可见。调试项目技能可设 `FMA_DISABLE_SKILLS=0`。

项目技能投影：`runtime/sync_project_skills.py --write` 把 `skills/*` 注册到
`.claude/skills/`（POSIX 用相对 symlink；Windows 链接失败退化为副本，并写
`.claude/skills/.sync.json` 台账）。`run.bat` 启动时自动做；手动启动服务时先跑一次。
它只解决“技能发现”，真实源文件永远是 `skills/`。

外部工具/字体按 `config/environment.lock.json` 检查；缺硬依赖（`claude`、`xelatex`、中文字体与 14 个 Python 包）`doctor` 返回非零；可选工具（`drawio`、`msedge`）缺失只记 warning（其中 PDF 转图默认走内置 `PyMuPDF`，Edge 为 Windows 自带）。
drawio 缺失时 `fig_roadmap` 可走 matplotlib，但必须在 `DRAWIO_REPORT.md` 写
`renderer: matplotlib`；⑧ 的 `check_renderer.py` 会拦没有留痕的报告。

代理由 `FMA_API_PROXY` 控制，默认 `auto`：**只把 API 主机摘出代理**（主机从 `ANTHROPIC_BASE_URL` 推出来，不写死任何厂商域名；换端点自动跟着换），外网搜索照旧走代理。为什么需要它：`claude`（Node/undici）只读 `HTTPS_PROXY` 这类环境变量，而 Python（urllib/requests）读 Windows 系统代理（Clash 的「系统代理」开关改的就是它，注册表 `ProxyServer=127.0.0.1:7897`）—— 梯子一关、7897 没人监听，Python 侧就是 connection refused。`no_proxy` 对两条路都有效，所以策略是"只摘 API"。另两个取值：`system` = 一个字节都不改（和你在终端里直接敲 `claude` 完全一致）、`off` = `NO_PROXY=*` 全部直连。启动日志同样打一行 `🌐 网络：策略=…`，写清这一轮到底走不走梯子。
