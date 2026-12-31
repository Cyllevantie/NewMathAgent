"""六种工况下的相对信号，数据按参考图估读。"""
import os, sys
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
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

colors = ["#2b2120", "#f26e6a", "#d36eaa", "#29a93a", "#7997cb", "#17b9c1"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = get_palette("auto")
    colors = [palette[i % len(palette)] for i in range(6)]
elif os.getenv("NMA_FIG_CMAP"):
    colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05, .92, 6))

# 每组的均值、误差半宽、四个观测值和点的水平偏移。
means = [1., .419, 1.007, .996, .182, .966]
errors = [0., .063, .119, .187, .056, .233]
values = [
    [1., 1., 1., 1.],
    [.406, .509, .360, .398],
    [1.099, .881, 1.117, .932],
    [1.230, .784, .985, .846, 1.132],
    [.161, .258, .123, .186],
    [.780, 1.054, 1.254, .772],
]
offsets = [[-33, -11, 10, 32], [-16, -3, -2, 14], [-12, -5, 10, 12],
           [-13, -13, -8, 10, 11], [-14, -4, 0, 15], [-14, -10, 0, 11]]
ink = "#0c0d08"
fig = plt.figure(figsize=(909/120, 695/120))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 909), ylim=((454-695)/258, 454/258))
ax.set_axis_off()
centers = 253.9 + np.arange(6)*108.08
ax.bar(centers, means, width=97.3, linewidth=3.5, edgecolor=colors, facecolor="none")
ax.errorbar(centers, means, yerr=errors, fmt="none", ecolor=ink, elinewidth=2.1,
            capsize=6.5, capthick=2.1, zorder=3)
for x, dx, obs in zip(centers, offsets, values):
    ax.scatter(x+np.array(dx), obs, s=101, c=ink, linewidths=0, zorder=4)

def line(xs, ys):
    ax.plot(xs, (454-np.asarray(ys))/258, lw=2.6, c=ink, solid_capstyle="butt")

def label(x, y, text, size=38, **kwargs):
    ax.text(x, (454-y)/258, text, color=ink, fontsize=size*.6, ha="center",
            va="center", **kwargs)

line([189, 189, 859], [44, 479.7, 479.7])
for val in np.arange(0, 1.6, .5):
    y = 454 - val*258
    line([171, 189], [y, y])
    label(132, y-1, f"{val:.1f}", 46, fontfamily="Arial")
label(62, 260, "指标甲的相对信号水平", 43, rotation=90)
label(116, 522, "指标甲")
label(116, 580, "指标乙")
for x, top, bottom in zip(centers, ["基准", "变更"]*2 + ["变更"]*2,
                          ["基准", "基准", "停用", "停用", "基准", "变体一"]):
    line([x, x], [480, 494])
    label(x, 522, top)
    label(x if x < 790 else 801, 580, bottom)
line([637.5, 847.5], [612, 612])
label(742.5, 640, "增强", 34)
for left, right, y in [(0, 1, 159), (1, 3, 93), (4, 5, 93)]:
    a, b = centers[left], centers[right]
    ax.plot([a, a, b, b], (454-np.array([y+9, y, y, y+9]))/258,
            color=ink, lw=2.6, solid_capstyle="round", solid_joinstyle="round")
    label((a+b)/2, y-12, "***", 36, fontfamily="Arial")

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)
