---
name: doctor
description: "环境检查与安装向导。检查数学建模工作流所需的全部依赖是否已安装，对缺失项提供安装命令，并在用户确认后执行安装。手动触发。"
allowed-tools: PowerShell, Read, Write
---

# Doctor — 环境检查与安装向导

本 skill 检查完整数学建模工作流所需的所有工具是否已就绪，并帮助用户安装缺失项。本 skill 只在用户显式触发时运行，不自动执行。

**优先跑仓库的机器判据**：`python runtime/doctor.py`。它按 `config/environment.lock.json`
检查解释器身份、包版本、外部工具、字体与项目技能注册；硬依赖缺失返回非零，
可选工具/补丁差异进 `warnings`。下面的手工清单是它的说明页，不是第二套口径。

## 检查项清单

### 核心工具

| 工具 | 缺失后损失的能力 | 严重度 | 检测命令 |
| --- | --- | --- | --- |
| `xelatex` | **出不了 PDF**：9Paper-writing 的编译、14Layout-and-format 的逐页验收、15Verification 的复核全部停摆 | 阻断 | `command -v xelatex` |
| `python3` | 跑不了任何计算与检查器（4Coding-and-computation 起不了步） | 阻断 | `command -v python3` |
| `drawio` / `draw.io` | 流程图只能走 matplotlib，`DRAWIO_REPORT.md` 必须记 `renderer: matplotlib` | 可绕行 | `command -v drawio \|\| command -v draw.io` |
| `pdftoppm` | **做不了 PDF 逐页视觉检查**（14Layout-and-format / 15Verification 的目检只剩元数据） | 中等 | `command -v pdftoppm` |
| `mutool` | 同上，只是备用路线 | 低 | `command -v mutool` |
| `magick` | 同上，只是备用路线 | 低 | `command -v magick` |
| `bash` | 手动排障用不了 `skills/15Verification/scripts/writing_check.sh`（不在链上） | 低 | `command -v bash` |
| Edge/Chromium | 16Web-demo 截不了 demo 图 | 视任务 | `command -v msedge` 或常见安装路径 |
| SimSun/SimHei/KaiTi | 中文论文模板与 AI 工具说明 PDF 会缺字或编译失败（`environment.lock` 的 `fonts.latex` 缺一项就进 `missing`） | 阻断 | `fc-list` 或字体目录 |

### Python 包

| 包 | 缺失后损失的能力 | 严重度 |
| --- | --- | --- |
| `numpy` | 数值计算基本不可用 | 阻断 |
| `scipy` | 优化/插值/统计检验受限，得手写替代实现 | 中等 |
| `pandas` | 读不了表格附件，数据建档失效 | 阻断 |
| `matplotlib` | 出不了数据图（7Route-diagram 停摆） | 阻断 |
| `scikit-learn` | 机器学习类模型受限 | 中等 |
| `openpyxl` | **读不了 `.xlsx` 赛题附件**（不少赛题直接给 Excel） | 中等 |

完整清单以 `requirements.txt` 为准；`doctor.py` 会逐个实际导入（含 sympy、PyMuPDF、
Pillow、FastAPI/uvicorn/pydantic、python-multipart、httpx）。上表「严重度」是人工分级；
`doctor.py` 的硬/软只按 `config/environment.lock.json` 的 `required` 判。

## 工作流程

### Step 1：检测当前平台

```bash
case "$(uname -s)" in
  Darwin) echo "PLATFORM=mac" ;;
  Linux)  echo "PLATFORM=linux" ;;
  MINGW*|MSYS*|CYGWIN*) echo "PLATFORM=windows" ;;
  *)      echo "PLATFORM=unknown" ;;
esac
```

Windows 下优先使用 winget，备用 scoop 或 choco。Linux 下优先使用 apt（Debian/Ubuntu），备用 dnf（Fedora/RHEL）或 pacman（Arch）。
检测包管理器：

```bash
# Linux 发行版检测
if [ -f /etc/os-release ]; then
  . /etc/os-release
  echo "DISTRO=$ID"
fi
# Windows 包管理器检测（在 Git Bash / PowerShell 中）
command -v winget >/dev/null 2>&1 && echo "PKG=winget"
command -v scoop  >/dev/null 2>&1 && echo "PKG=scoop"
command -v choco  >/dev/null 2>&1 && echo "PKG=choco"
```

### Step 2：检查所有工具

```bash
check_cmd() {
  if command -v "$1" >/dev/null 2>&1; then
    echo "OK  $1 ($(command -v "$1"))"
  else
    echo "MISS $1"
  fi
}

check_cmd xelatex
check_cmd python3 || check_cmd python   # Windows 上可能是 python
command -v drawio >/dev/null 2>&1 || command -v draw.io >/dev/null 2>&1 \
  && echo "OK  drawio" || echo "MISS drawio"
check_cmd pdftoppm
check_cmd bash
check_cmd mutool
check_cmd magick

python3 - <<'PYEOF'
import importlib
import importlib.metadata as meta

# 与 requirements.txt / runtime/doctor.py 的 PACKAGES 同一份清单
pkgs = ["numpy", "scipy", "pandas", "matplotlib", "sympy", "sklearn",
        "openpyxl", "fitz", "PIL", "fastapi", "uvicorn", "pydantic",
        "multipart", "httpx"]
dist = {"sklearn": "scikit-learn", "fitz": "PyMuPDF", "PIL": "Pillow",
        "multipart": "python-multipart"}
for p in pkgs:
    try:
        importlib.import_module(p)
        try:
            ver = meta.version(dist.get(p, p))
        except Exception:
            ver = "?"
        print(f"OK  {p} ({ver})")
    except ImportError:
        print(f"MISS {p}")
PYEOF
```

### Step 3：输出检查报告

将结果整理展示：

```
状态   工具/包              说明
----   --------             ----
OK     xelatex              论文编译
MISS   drawio               DrawIO 导出 PDF（可选）
OK     python3 3.11.x       数值计算
MISS   scipy                科学计算
...
```

必须项：xelatex（论文编译器）、Python 3.11、pdftoppm、bash（Git Bash）、
以及 `requirements.txt` 里的全部包（doctor 逐个实际导入，缺一即硬失败）
可选项：drawio、pandoc、node、Edge/Chromium；mutool/magick 只是人工备用，
不能替代 doctor 对 pdftoppm 的硬检查

### Step 4：提供安装命令（按平台）

仅对缺失项输出对应平台的命令。

#### xelatex（TeX 发行版）

xelatex 包含在主流 TeX 发行版中（TeX Live / MiKTeX / MacTeX）。安装发行版即可获得 xelatex。

| 平台 | 命令 |
| --- | --- |
| macOS | `brew install --cask mactex` 或 `brew install texlive` |
| Linux (apt) | `sudo apt install texlive-full` |
| Linux (dnf) | `sudo dnf install texlive-scheme-full` |
| Linux (arch) | `sudo pacman -S texlive` |
| Windows (winget) | `winget install MiKTeX.MiKTeX` 或 `winget install TeXLive` |
| Windows (scoop) | `scoop install latex`（需先添加 extras bucket） |

`texlive-full` 体积较大（约 5GB），如需精简可只装 `texlive-xetex` + `texlive-lang-chinese`（中文支持）。

#### Python 3

| 平台 | 命令 |
| --- | --- |
| macOS | `brew install python` |
| Linux (apt) | `sudo apt install python3 python3-pip` |
| Linux (dnf) | `sudo dnf install python3 python3-pip` |
| Windows | `winget install Python.Python.3` 或从 python.org 下载安装包 |

#### Python 包（批量安装缺失项）

```bash
pip3 install <缺失的包>
# Windows: pip install <缺失的包>
# 例如: pip3 install scipy scikit-learn openpyxl
```

#### drawio

| 平台 | 命令 |
| --- | --- |
| macOS | `brew install --cask drawio` |
| Linux | 从 https://github.com/jgraph/drawio-desktop/releases 下载 AppImage 或 deb |
| Windows | `winget install JGraph.Draw` 或从上述页面下载安装包 |

#### pdftoppm（来自 poppler）

| 平台 | 命令 |
| --- | --- |
| macOS | `brew install poppler` |
| Linux (apt) | `sudo apt install poppler-utils` |
| Linux (dnf) | `sudo dnf install poppler-utils` |
| Windows | `winget install oschwartz10612.poppler` 或 `scoop install poppler` |

#### Git Bash（Windows 的 bash）

| 平台 | 命令 |
| --- | --- |
| Windows | `winget install Git.Git`（默认装在 `C:\Program Files\Git\bin\bash.exe`） |
| macOS / Linux | 系统自带 `/bin/bash`，无需另装 |

`runtime/doctor.py` 与 `run.ps1` 会自动查 `Git\bin` / `Git\usr\bin`；自定义安装目录不在 PATH 时，
把它的 `bin` 目录加进 `config/runtime.local.json` 的 `tool_directories`。

#### mutool（来自 mupdf）

| 平台 | 命令 |
| --- | --- |
| macOS | `brew install mupdf` |
| Linux (apt) | `sudo apt install mupdf-tools` |
| Windows | `scoop install mupdf` 或从 mupdf.com 下载 |

#### ImageMagick

| 平台 | 命令 |
| --- | --- |
| macOS | `brew install imagemagick` |
| Linux (apt) | `sudo apt install imagemagick` |
| Linux (dnf) | `sudo dnf install imagemagick` |
| Windows | `winget install ImageMagick.ImageMagick` 或 `choco install imagemagick` |

### Step 5：询问用户是否安装

列出所有缺失的**必须项**后，询问用户：

> 以上必须项缺失，是否现在安装？(y/N)

- 若用户确认，按检测到的平台依次执行安装命令，每步完成后打印结果。
- 若用户拒绝或只有可选项缺失，打印可手动执行的命令列表并退出。
- 安装完成后重新运行 Step 2，确认已生效。

### Step 6：最终摘要

```
Doctor 检查完成（macOS）
必须项：齐全（解释器/包/外部工具）
可选项：drawio、pandoc、node、Edge 按缺失情况列出

工作流就绪状态：
  0Start-mathmodel   OK
  2Modeling-design OK
  4Coding-and-computation     OK
  7Route-diagram            drawio 未安装，PDF 导出将走 matplotlib（须留痕）
  9Paper-writing           OK（xelatex OK）
  14Layout-and-format            pdftoppm 缺失，逐页视觉验收做不了
  15Verification           pdftoppm 缺失，视觉检查做不了
```

## 注意事项

- 执行安装前必须获得用户明确确认，不得静默安装。
- `doctor.py` 退 1 时**不许直接开工**：先把必需项补齐，或把「已知悉并接受」写进报告，再往下走。
- 版本号必须来自真实探测（`--version` 真跑、包真 import）；没跑就写 `null`，不要凭印象填。
- Windows 下建议在 PowerShell（管理员）或 Git Bash 中运行，部分命令需要管理员权限。
- Linux 的 `sudo` 命令会请求密码，执行前告知用户。
- drawio 缺失可走 matplotlib，但必须在 `DRAWIO_REPORT.md` 写 `renderer: matplotlib`；
  `pdftoppm` 缺失会让 ⑭/⑮ 的逐页视觉验收做不了，`doctor` 会硬失败（mutool/magick
  只是人工备用，不能替代）。
- 如平台检测为 unknown，打印所有平台命令供用户手动选择。
