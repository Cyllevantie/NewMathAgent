# -*- coding: utf-8 -*-
"""三种条件下四组能量指标的分箱频率与正态拟合。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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


def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(4)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1, .9, 4))
    return ["#FE4100", "#456AEC", "#01FDFE", "#BE72F9"]


# 各行对应甲、乙、丙、丁组。分箱频率和拟合曲线参数按图估读。
PANELS = [
    (35.5, 189.8, 1.80, .17, .55, .1, r"$E_{\mathrm{f}}$（电子伏）",
     [(2.7, .28), (2.72, .22), (2.71, .3), (2.7, .27)],
     [[.002,.014,.063,.129,.228,.224,.183,.103,.032,.012],
      [.002,.002,.018,.107,.211,.312,.224,.073,.029,.006],
      [.018,.03,.077,.115,.185,.224,.173,.091,.051,.012],
      [.014,.029,.059,.133,.208,.231,.177,.102,.046,.013]],
     [(5.29,1.65,.240),(5.40,1.29,.309),(5.35,1.76,.226),(5.29,1.59,.238)]),
    (298, 189.2, 2.30, .14, .45, .1, r"$E_{\mathrm{f}}^{\mathrm{un}}$（电子伏）",
     [(2.99,.26),(2.87,.2),(3.03,.25),(3.01,.22)],
     [[.018,.042,.076,.18,.215,.196,.163,.081,.025,.004],
      [.015,.086,.136,.25,.279,.153,.058,.018,.005,0],
      [.008,.036,.067,.127,.207,.186,.165,.102,.045,.014],
      [.017,.041,.055,.161,.218,.229,.161,.072,.036,.011]],
     [(4.93,1.86,.220),(4.07,1.43,.277),(5.21,1.79,.222),(5.07,1.57,.236)]),
    (559.5, 190.3, 0., .05, .85, .2, r"$\Delta E_{\mathrm{f}}^{\mathrm{un}}$（电子伏）",
     [(.28,.05),(.13,.03),(.31,.07),(.29,.07)],
     [[0,0,.009,.05,.225,.365,.229,.059,.05,.013],
      [.012,.132,.583,.211,.042,.012,.005,.003,0,0],
      [0,0,.005,.032,.128,.244,.276,.17,.081,.041],
      [0,0,.013,.048,.2,.268,.237,.12,.045,.015]],
     [(5.50,1.09,.365),(2.60,.68,.586),(6.17,1.47,.275),(5.78,1.47,.274)])
]


def draw_panel(fig, idx, panel, palette):
    left, bottom, low, step, top, tick, title, params, bars, curves = panel
    ax = fig.add_axes([left/780, (238-bottom)/238, 218/780, (bottom-1.8)/238])
    ax.set(xlim=(0,10), ylim=(0,top))
    for spine in ax.spines.values():
        spine.set_linewidth(.55)
    ax.set_xticks(np.arange(10)+.5, [f"{low+i*step:.2f}-{low+(i+1)*step:.2f}" for i in range(10)],
                  rotation=57, ha="right", va="top", rotation_mode="anchor",
                  fontsize=5.8, fontfamily="Times New Roman")
    ticks = np.arange(0, top, tick)
    ax.set_yticks(ticks, [f"{v:.1f}" for v in ticks], fontsize=8, fontfamily="Times New Roman")
    ax.set_yticks(ticks[:-1]+tick/2, minor=True)
    ax.tick_params(direction="in", width=.46, length=2.7, pad=2.7)
    ax.tick_params(axis="x", pad=3.5)
    ax.tick_params(which="minor", direction="in", length=1.55, width=.4)
    fig.text((left-33)/780, 1-.1/238, "甲乙丙"[idx], weight="bold", fontsize=8.7, va="top")
    fig.text((left-29)/780, .60, "频　率", weight="bold", rotation=90,
             fontsize=8.4, ha="center", va="center")
    fig.text((left+109)/780, 5.4/238, title, fontsize=7.6, ha="center", va="center")
    x = np.linspace(.5,9.5,600)
    for j, (color, heights, (mu, sigma), (center, spread, peak)) in enumerate(zip(palette, bars, params, curves)):
        ax.bar(np.arange(10)+.5+(j-1.5)*.146, heights, width=.146,
               color=color, edgecolor="#181818", linewidth=.21)
        y = peak*np.exp(-.5*((x-center)/spread)**2)
        ax.plot(x, y, color=color, lw=.58,
                ls=["-", (0,(3.8,4.6)), (0,(6,2,1,2)), (0,(2,2))][j], zorder=3)
        cy = 1-(8.5+j*12.3)/(bottom-1.8)
        ax.add_patch(Rectangle((.041,cy-.029),.101,.058,transform=ax.transAxes,
                               facecolor=color,edgecolor="#202020",lw=.24))
        ax.text(.152, cy, f'{"甲乙丙丁"[j]}组  μ = {mu:g}   σ = {sigma:g}',
                transform=ax.transAxes, fontsize=6.25, va="center")


if __name__ == "__main__":
    fig = plt.figure(figsize=(8.26,2.38), dpi=100)
    palette = colors()
    for i, panel in enumerate(PANELS):
        draw_panel(fig, i, panel, palette)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.014, facecolor="#FFFFFF")
    plt.close(fig)



