# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MultipleLocator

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


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in (1, 0, 2)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.73, .37, .06])
    return ["#ff7b75", "#ff2c04", "#000000"]


def observations():
    # 由图中坐标估读分散点，重叠密集区按两侧的局部上下界插值模拟。
    lower = np.array([
        [-2.68,10.38],[-1.36,4.31],[-1.50,2.94],[-1.23,2.34],
        [-1.03,1.33],[-.98,1.6],[-.95,1.82],[-.96,1.45],[-.9,1.1],
        [-.74,1.61],[-.58,1.06],[-.55,1.38],[-.41,1.31]])
    higher = np.array([
        [.87,4.55],[1.02,4.70],[1.51,4.08],[1.34,3.17],[1.32,2.92],
        [1.27,2.59],[1.31,2.51],[1.1,3.04],[.72,2.96],[.84,3.03],
        [.88,2.95],[.77,2.56],[.82,2.63],[.64,2.42],[.87,2.26],
        [.91,2.56],[.97,2.8],[1.01,2.64],[.97,2.35],[1.04,2.32],
        [1.11,2.56],[1.18,2.29],[1.14,2.11],[1.01,2.04],[.89,2.02],
        [1.14,1.71],[1.08,1.59],[1.03,1.75],[1.0,1.15],[.94,1.61],
        [.89,1.82],[.79,1.78],[.76,1.59],[.63,1.57],[.54,1.68],
        [.43,1.73],[.45,1.51],[.32,1.48],[.36,1.29],[.30,1.09]])
    neutral = np.array([[-.92,1],[-.80,.84],[-.73,.84],[-.71,.74],[-.67,.63],
                        [-.61,.58],[-.55,.83],[-.48,.42],[-.44,.52],[-.43,.73]])
    rng = np.random.default_rng(8734)

    def cloud(n, x0, x1, bounds):
        x = rng.uniform(x0, x1, n)
        knots, low, high = np.array(bounds).T
        return np.column_stack((x, rng.uniform(np.interp(x, knots, low),
                                               np.interp(x, knots, high))))

    higher = np.vstack([higher, cloud(58,.4,.94,[(.4,1,1.37),(.74,1,1.76),(.94,1.1,1.6)])])
    neutral = np.vstack([neutral,
        cloud(85,-.51,0,[(-.51,.42,.6),(-.35,.23,.95),(-.16,.1,.83),(0,0,0)]),
        cloud(265,0,.9,[(0,0,0),(.32,.1,.96),(.78,.59,1),(.9,.88,1)])])
    return lower, higher, neutral


def main():
    fig = plt.figure(figsize=(5.13, 4.51))
    fig.add_axes([.0195, .02217, .961, .95566]).set_axis_off()
    ax = fig.add_axes([100/513,122.5/451,369/513,246.5/451])
    ax.set_xlim(-2.78, 2)
    ax.set_ylim(0, 12)
    ax.spines[["top", "right"]].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(1.7)
    ax.set_xticks(np.arange(-6,6)*.4, ["0" if i == 0 else f"-{abs(i)*.4:.1f}" if i<0
                                     else f"{i*.4:.1f}" for i in range(-6,6)])
    ax.set_yticks(np.arange(0,13,2))
    ax.xaxis.set_minor_locator(MultipleLocator(.1))
    ax.yaxis.set_minor_locator(MultipleLocator(.5))
    ax.tick_params(which="major", length=4.5, width=1.6, labelsize=14.7, pad=2.6)
    ax.tick_params(which="minor", length=3, width=1.5)
    ax.tick_params(axis="x", labelsize=12.6, pad=1)
    plt.setp(ax.get_xticklabels(), rotation=45, ha="center", va="top",
             fontfamily="Arial", fontstretch="condensed")
    for label in ax.get_xticklabels():
        shift = -5 if label.get_text().startswith("-") else -3 if label.get_text() != "0" else 0
        label.set_transform(label.get_transform() + matplotlib.transforms.ScaledTranslation(
            shift / 100, 0, fig.dpi_scale_trans))
    ax.axhline(1, color="#666666", linestyle=(0,(4,2.6)), lw=1.6, dash_capstyle="round")
    for data, color in zip(observations(), _resolve_colors()):
        ax.scatter(*data.T, s=19.4, color=color, edgecolors="none", clip_on=False, zorder=3)
    fig.text(293/513, 1-49/451, "近期与远期对比", fontsize=16.5, ha="center", va="center")
    fig.text(306/513,1-396/451, r"$\log_{2}$ 变化倍数", fontsize=17, ha="center", va="center")
    fig.text(53/513,1-201/451, r"$-\log_{10}(P$ 值$)$", fontsize=17, ha="center", va="center", rotation=90)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()


