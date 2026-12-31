# -*- coding: utf-8 -*-
"""四项性能对照。散点和趋势线按参考图估读，非实测数据。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.ticker import AutoMinorLocator, StrMethodFormatter

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

W, H = 794, 823
PT = 72 / 120


def colors():
    ramp = ["#f5ffed", "#ddf8dd", "#c2e6de", "#adcee7", "#99b9ff"]
    inks = ["#384de3", "#1b3081", "#7e7d7e", "#72767a"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        inks = [pal[k % len(pal)] for k in range(4)]
        ramp = ["white", inks[1]]
    name = os.getenv("NMA_FIG_CMAP", "").strip()
    return inks, plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("soft", ramp)


(star, shadow, point, line), cmap = colors()
fig = plt.figure(figsize=(W / 120, H / 120))
fig.add_artist(Rectangle((0, 0), 1, 1, transform=fig.transFigure, color="none"))


def label(x, y, s, size=21, **kw):
    fig.text(x/W, 1-y/H, s, va="center", ha="center", fontsize=size*PT, **kw)


def panel(bounds, xlim, ylim, yticks, xticks=None, reverse=False):
    x, y, width, height = bounds
    ax = fig.add_axes([x/W, 1-(y+height)/H, width/W, height/H])
    t = np.linspace(0, 1, 256)[None, :]
    ax.pcolormesh(np.linspace(*xlim, 257), ylim, 1-t if reverse else t,
                  cmap=cmap, linewidth=0, edgecolors="face", zorder=-2)
    ax.set(xlim=xlim, ylim=ylim, yticks=yticks)
    ax.tick_params(labelsize=20*PT, length=9*PT, width=.8, pad=8*PT)
    if xticks is None:
        ax.set_xticks([])
        ax.yaxis.set_minor_locator(AutoMinorLocator(2))
        ax.tick_params(direction="in", length=8*PT, pad=9*PT)
        ax.tick_params(which="minor", direction="in", length=5*PT, width=.8)
    else:
        ax.set_xticks(xticks)
        ax.grid(color="#b8b8b8", lw=1.8*PT, ls=(0, (4, 1, .9, 1)), alpha=.9)
        if reverse:
            ax.tick_params(length=0, pad=9*PT)
    return ax


def highlight(ax, x, y, radius):
    theta = np.arange(10)*np.pi/5
    r = np.tile([radius, radius*.51], 5)
    dx = np.diff(ax.get_xlim())[0] / (ax.get_position().width*W)
    dy = np.diff(ax.get_ylim())[0] / (ax.get_position().height*H)
    for shift, color in [(3.4, shadow), (0, star)]:
        ax.fill(x + (r*np.sin(theta)+.45*shift)*dx, y+(r*np.cos(theta)-shift)*dy,
                fc=color, ec="none", zorder=6, clip_on=False)


def trend(ax, x, y, width):
    # 沿曲线法向逐渐加宽，在终点处保留箭头两侧的凹角。
    tr = ax.transData
    p = tr.transform(np.column_stack([x, y]))
    v = np.gradient(p, axis=0)
    v /= np.linalg.norm(v, axis=1)[:, None]
    n = np.column_stack((-v[:, 1], v[:, 0]))
    length = np.linalg.norm(p-p[-1], axis=1)
    body = length > 12*fig.dpi/120
    offsets = n*np.linspace(.35, width/2, len(p))[:, None]*fig.dpi/120
    h = p[-1] - 19*v[-1]*fig.dpi/120
    wing = n[-1]*8*fig.dpi/120
    path = np.vstack([(p+offsets)[body], h+wing, p[-1], h-wing, (p-offsets)[body][::-1]])
    ax.fill(*tr.inverted().transform(path).T, color=line, lw=0, zorder=3)


def guide(ax, x, y):
    ax.plot(x, y, color=line, alpha=.8, lw=4.6*PT, ls=(0, (1.55, 1.3)), zorder=3)


a = panel((121, 77, 360, 274), (4.87, 6.755), (-1.2, 29.7), np.arange(0, 26, 5), [5, 5.5, 6, 6.5])
a.xaxis.set_major_formatter(StrMethodFormatter("{x:.1f}"))
a.scatter([4.953, 5.145, 5.222, 5.327, 5.397, 5.486, 5.543, 6.28, 6.296],
          [.18, .29, .36, .49, 1, .43, .72, 17.29, 9.67], s=(10.8*PT)**2, color=point, lw=0, zorder=4)
x = np.linspace(4.90, 6.65, 220)
trend(a, x, 1.55 + 3.20*np.expm1(1.197*(x-4.90)), 5.4)
guide(a, [6.67, 6.67], [25.6, 8.45])
guide(a, [6.31, 6.31], [14.65, 10.65])
trend(a, np.linspace(6.34, 6.66, 80), np.full(80, 12.9), 2.3)
highlight(a, 6.67, 28.34, 14.3)
label(51, 213, "视场面积（平方毫米）", 19, rotation=90)
label(300, 411, r"$\log_{10}$（空间带宽积）", 20)
label(405, 97, "本方案")
label(425, 276, "2.35×")

b = panel((121, 445.5, 361, 277), (.35, 14.94), (6.7, 39.5), np.arange(10, 36, 5), np.arange(2, 15, 2), True)
b.scatter([1, 1.39, 1.58, 1.79, 1.87, 2.58, 2.99, 3, 3.48, 13.9],
          [15, 15, 18.2, 16, 20, 22.3, 22.5, 22, 30, 38], color=point, alpha=.85,
          s=(10*PT)**2, lw=0, zorder=4)
x = np.linspace(13.3, 1.84, 220)
trend(b, x, 41.18 - 30.4*np.exp(-.183*(x-1.84)), 5.5)
highlight(b, 1.05, 9.2, 16.4)
label(60, 584, "高度（毫米）", 20, rotation=90)
label(301, 773, "重量（克）", 20)
label(201, 701, "本方案")

c = panel((601, 74.5, 141, 276.5), (0, 1), (.014, .436), [.1, .2, .3, .4])
c.yaxis.set_major_formatter(StrMethodFormatter("{x:.2f}"))
c.scatter([.14, .153, .167, .187, .201, .207, .235, .248, .263, .227, .201],
          [.073, .061, .054, .061, .073, .094, .091, .033, .066, .283, .207],
          s=(9.8*PT)**2, color=point, alpha=.66, lw=0)
guide(c, [.2, .82], [.277, .277])
trend(c, np.full(90, .805), np.linspace(.26, .376, 90), 2.1)
highlight(c, .8, .410, 16.7)
label(524, 213, "占用比例", 20, rotation=90)
label(673, 202, "1.5×")

d = panel((601, 443, 141, 279), (0, 1), (-450, 8400), np.arange(0, 8001, 2000))
d.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
d.scatter([.107, .14, .15, .163, .174, .19, .21, .226, .242, .251, .258],
          [100, 20, 0, 165, 190, 60, 0, 230, 120, 70, 260],
          s=(10*PT)**2, color=point, alpha=.8, lw=0)
guide(d, [.19, .81], [440, 440])
trend(d, np.full(150, .805), np.linspace(440, 7350, 150), 2.4)
highlight(d, .80, 7870, 16.7)
label(513, 581, "每克对应的单元数量", 20, rotation=90)
label(685, 580, "50×")
for y in [371, 739]:
    label(625, y, "其他", 20)
    label(712, y, "本方案", 20)
for x, y, s in [(50, 52, "甲"), (50, 439, "乙"), (512, 52, "丙")]:
    label(x, y, s, 28, weight="bold", color="#231f20")

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)

