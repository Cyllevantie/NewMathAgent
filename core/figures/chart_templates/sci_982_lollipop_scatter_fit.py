# -*- coding: utf-8 -*-
"""双面板指标图。数据为按参考图估读的示例值，统计注记沿用参考图。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    groups = ["#9ecae1", "#3182bd", "#65bd49", "#299639", "#ec1719",
              "#fa6034", "#f28b33", "#caaccb", "#ded394", "#e5bb60",
              "#2886a3", "#90cb83", "#b5976d", "#fb6a6a", "#feb656",
              "#ff8908", "#9165ad", "#7b5094", "#ad501a"]
    accents = ["#bd3922", "#3e4194", "#be2328", "#2b338f", "#ec8983",
               "#88c9da", "#0076a4", "#709ac1"]
    cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        groups = [palette[i % len(palette)] for i in range(19)]
        accents = [palette[i % len(palette)] for i in (0, 1, 0, 1, 2, 3, 4, 4)]
    if cmap:
        scale = plt.get_cmap(cmap)
        accents[4:] = [scale(t) for t in (.88, .55, .14, .42)]
        if not (os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")):
            groups = scale(np.linspace(.05, .95, 19))
    return groups, accents


W, H = 2259, 1226
pt = 72 / 240
groups, colors = resolve_colors()
fig = plt.figure(figsize=(W / 240, H / 240), dpi=240)
canvas = fig.add_axes([0, 0, 1, 1])
canvas.set(xlim=(0, W), ylim=(H, 0))
canvas.axis("off")


def label(x, y, value, size=31, align="left", **kw):
    canvas.text(x, y, value, ha=align, va="center", fontsize=size * pt, **kw)


def circle(x, y, d, fill, edge="none", width=0, alpha=1):
    canvas.scatter(x, y, s=(d * pt)**2, c=[fill], edgecolors=[edge],
                   linewidths=width * pt, alpha=alpha, zorder=4)


def line(x, y, color, width=5, **kw):
    canvas.plot(x, y, color=color, lw=width * pt, solid_capstyle="butt", **kw)


label(311, 104, "C", 62, weight="bold", family="DejaVu Sans")
label(1300, 104, "D", 62, weight="bold", family="DejaVu Sans")
label(75, 200, "指标分组")
for i, title in enumerate(("基础组", "增强组", "抑制组")):
    y = 242 + i * 32
    circle(91, y, 10, groups[[14, 5, 1][i]] if i < 2 else colors[1], alpha=.78)
    label(118, y-2, title, 28)
label(81, 392, "变化比例（%）")
for i in range(3):
    circle(98, 444 + 32*i, 17 + 5*i, "#494747")
    label(125, 441 + 32*i, str(10 + 10*i), 34, family="DejaVu Sans")

# C 归一化得分与显著性标记
names = ["扰动响应强度", "状态转换", "初始状态特征", "系统老化特征",
         "主通道信号传递", "资源不足", "故障恢复过程", "次通道信号传递",
         "目标通道活性", "结构固化", "前置信号积累", "异常匹配修正",
         "运行周期", "信息衰减过程", "长链资源转换效率", "模块组合",
         "能量传递与转换效率"]
scores = [10.15, 9.5, 7.24, 6.19, 5.94, 5.86, 4.5, 3.74, 3.67, 3.13,
          2.42, -.92, -1.29, -1.54, -1.79, -2.27, -3.25]
diameters = [23]*10 + [22, 10.5, 15, 16, 18, 20, 23.5]
rows = np.linspace(164, 891, len(names))
for tick in range(-10, 11, 5):
    x = 881.7 + 15.53*tick
    line([x, x], [137, 919], "#ebebec")
    label(x, 945, str(tick), 29, "center", family="DejaVu Sans")
for y in rows:
    line([694, 1070], [y, y], "#ebebec")
line([881.7]*2, [919, 137], "#4a4848", 4.5, linestyle=(0, (3.7, 3.8)))
for y, name, score, d in zip(rows, names, scores, diameters):
    label(676, y, name, 32, "right")
    j = int(score < 0)
    x = 881.7 + 15.53*score
    line([881.7, x], [y, y], colors[j])
    circle(x, y, d-4.8, colors[4+j], colors[2+j], 4.8)
label(890, 980, "归一化富集得分（标准化值）", 29, "center")
label(1103, 164, "变化方向")
for j in range(2):
    y = 214 + 39*j
    line([1108, 1144], [y, y], colors[2+j])
    circle(1126, y, 11, colors[2+j])
    label(1154, y-2, ("正向", "负向")[j])
label(1102, 311, "−log10(误报率)", 28)
for j in range(4):
    circle(1126, 355 + 45*j, [19, 23, 27, 29][j], "white", "#171717", 5)
    label(1153, 352+45*j, str(j+1), 33, family="DejaVu Sans")

# D 两组散点共用横坐标，数据与图例按列对应
xvals = np.array([62.4, 34.35, 42.6, 70, 41.7, 48.3, 29.2, 62.2, 46.7, 22.1,
                  21, 30.7, 43.35, 54.15, 31.55, 41.75, 18.85, 39.9, 21.25])/1000
values = np.array([
    [29.2, 21.95, 20.8, 29.4, 12.1, 39.2, 21.25, 27, 13.2, 12.2, 12.65, 22.2,
     14.75, 18.45, 20.05, 20.7, 23.1, 20, 13.45],
    [51.9, 24.9, 30.45, 40, 32.7, 53.85, 26.65, 43.6, 27.55, 18.2, 9.7, 28.9,
     23.6, 26.1, 24.7, 30.6, 24.65, 28.4, 15.55]])/1000
for i in range(2):
    left, top = 1443 + 1.7*i, 139 + 476*i
    ax = fig.add_axes([left/W, (H-top-375)/H, 431/W, 375/H])
    ax.set_xlim(.0164, .07255)
    ax.set_ylim(*[(.00855, .0407), (.00735, .05725)][i])
    ax.set_xticks(np.arange(2, 8)*.01)
    ax.set_yticks(np.arange(1, 5+i)*.01)
    ax.set_axisbelow(True)
    ax.grid(color="#e4e5e5", lw=2.4*pt)
    ax.spines[["top", "right"]].set_visible(False)
    for side in ["bottom", "left"]:
        ax.spines[side].set_linewidth(2.4*pt)
    ax.tick_params(length=3*pt, width=2*pt, pad=2*pt, labelsize=31*pt)
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_family("DejaVu Sans")
    ax.set_xlabel("目标指标得分", fontsize=31*pt, labelpad=10*pt)
    ax.set_ylabel(["初始状态得分", "状态转换得分"][i], fontsize=31*pt, labelpad=7*pt)
    ax.text(.012, 1, ["R = 0.525\np = 0.02", "R = 0.766\np < 0.001"][i],
            transform=ax.transAxes, va="top", fontsize=32*pt, linespacing=.99, family="DejaVu Sans")
    xx = np.linspace(xvals.min(), xvals.max(), 120)
    fit = np.interp(xx, xx[[0,-1]], [[.01535, .02805], [.01745, .0467]][i])
    band = [.003, .00335][i] * np.sqrt(1 + ((xx-.040)/.0145)**2)
    ax.scatter(xvals, values[i], s=(10.2*pt)**2, c=groups, linewidths=0)
    ax.fill_between(xx, fit-band, fit+band, color=colors[7], alpha=.31, lw=0, zorder=1.5)
    ax.plot(xx, fit, color=colors[6], lw=2.2*pt)

label(1903, 154, "系统类别", 32)
for j, color in enumerate(groups):
    x, y = 1914 + 150*(j//10), 215 + 59.3*(j%10)
    circle(x, y, 31.5, color, alpha=.94)
    label(x+31, y, f"类{j+1:02}", 28)
for x in [453, 1169, 1869]:
    label(x, 1120, "目标系统样本组", 46, "center")

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)
