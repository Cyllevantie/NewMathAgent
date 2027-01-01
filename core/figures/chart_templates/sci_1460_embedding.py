# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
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


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        colors = [palette[i % len(palette)] for i in range(2)]
    elif os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors = [cmap(.23), cmap(.78)]
    else:
        return ["#008E47", "#231F20"], ["#51955F", "#C7C9CB"]
    return colors, [np.asarray(to_rgb(c)) * .84 + .16 for c in colors]


def ellipse(ax, center, radii, corr, shade, alpha):
    t = np.linspace(0, 2 * np.pi, 361)
    u = np.cos(t)
    v = corr * u + np.sqrt(1 - corr ** 2) * np.sin(t)
    ax.fill(center[0] + radii[0] * u, center[1] + radii[1] * v,
            fc=shade, ec="none", alpha=alpha, zorder=2)


# 由图上坐标估读，两组各五个观测值。
groups = [
    [(2.21, -10.62), (7.62, -8.58), (8.98, -9.92), (17.60, 6.86), (18.12, 7.14)],
    [(-14.34, -12.22), (-11.10, 1.54), (-13.40, 5.09), (-9.83, 10.22), (-5.97, 10.32)],
]
ink = "#231F20"
colors, shades = _resolve_colors()
fig = plt.figure(figsize=(675/120, 569/120))
ax = fig.add_axes([181.3/675, 124/569, 440.6/675, 373.7/569])
ax.set(xlim=(-20, 20), ylim=(-15, 15), xticks=np.arange(-20, 21, 10), yticks=np.arange(-15, 16, 5))
for spine in ax.spines.values():
    spine.set(color=ink, linewidth=.8)
ax.tick_params(length=7, width=.8, pad=4, colors=ink, labelsize=13.6)
for lab in ax.get_xticklabels() + ax.get_yticklabels():
    lab.set_fontfamily("DejaVu Sans")
ax.set_xlabel("主成分1 (31.59%)", fontsize=15, color=ink, labelpad=5)
ax.set_ylabel("主成分2 (17.15%)", fontsize=15, color=ink, labelpad=2)
fig.text(.056, .903, "b", color=ink, fontfamily="DejaVu Sans", fontsize=23, weight="bold", va="center")
style = dict(color=ink, lw=1.45, dashes=(5.2, 2.55), dash_capstyle="round", zorder=1)
ax.axvline(0, **style)
ax.axhline(0, **style)

# 灰色组的标记位于半透明区域下方，绿色组标记在前景。
for i, points in enumerate(groups):
    x, y = np.array(points).T
    ax.scatter(x, y, s=8.9**2, facecolors="none", edgecolors=colors[i],
               linewidths=3.15, zorder=3 if i == 0 else 1.5)
ellipse(ax, (-11.08, -.05), (6.76, 14.30), .572, shades[1], .52)
ellipse(ax, (10.28, -2.28), (9.22, 11.81), .612, shades[0], .505)
for i, label in enumerate(["工况甲", "工况乙"]):
    y = 12.75 - i * 3.30
    ax.scatter([2.12], [y], s=8.9**2, facecolors="none", edgecolors=colors[i], linewidths=3.15)
    ax.text(4.05, y, label, va="center", color=ink, fontsize=13.0)

fig.text(.018, .021, " ", va="bottom", fontsize=1)
fig.text(.982, .979, " ", va="top", ha="right", fontsize=1)
out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=.004, facecolor="#FFFFFF")
plt.close(fig)

