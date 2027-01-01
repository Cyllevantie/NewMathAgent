# -*- coding: utf-8 -*-
"""双工况运动轨迹。以固定随机种子及估读的路径分布重建，非原始测量值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.collections import LineCollection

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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return p[1 % len(p)], p[0]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.18), cmap(.8)
    return "#040404", "#f00000"


def tracks(rng, second):
    # 折返边界，保留轨迹略倾斜的上边缘及弯曲的下边缘。
    def reflect(a, size):
        return size - abs(a % (2 * size) - size)

    def add(x, y, red=False):
        x = reflect(x, 262)
        y = reflect(y, 124)
        top = np.interp(x, [0, 55, 110, 235, 262], [12, 4, 2, 1, 6])
        base = np.interp(x, [0, 80, 122, 210, 262], [124, 127, 130, 128, 124])
        paths.append(np.column_stack((66 + x + (124-y)*.032, 66 + 205*second + top + y*(base-top)/124)))
        highlighted.append(red)

    paths, highlighted = [], []
    # 主体为有方向惯性的短程行走，叠加多次沿边界的长程行走。
    for _ in range(448 if second else 338):
        x, y = rng.uniform([0, 0], [262, 124])
        if not second and x < 92 and y > 75:
            y -= 57
        if x < 25 and y < 22:
            x += 34
        n = rng.integers(7, 17)
        theta = rng.uniform(0, 2*np.pi) + rng.normal(0, .39, n).cumsum()
        steps = rng.uniform(2, 8, n)
        red = rng.random() < (.006 if second else .031)
        add(x + np.cumsum(steps*np.cos(theta)), y + np.cumsum(steps*np.sin(theta)), red)

    for y0 in (0, 124):
        for _ in range(27 if second else 22):
            x0 = rng.uniform((0 if second else 72) if y0 else 32, 213)
            x = x0 + rng.uniform(2, 7, rng.integers(9, 28)).cumsum()
            y = y0 + rng.normal(0, 3) + rng.normal(0, .95, x.size).cumsum()
            add(x, y)
    for x0 in (0, 262):
        for _ in range(10 if x0 else 5):
            y = rng.uniform(5, 100) + rng.uniform(2, 6, 14).cumsum()
            add(x0 + rng.normal(0, 1.5, y.size).cumsum(), y)
    # 估读的频繁转向点及横穿轨迹。
    for x0, y0 in [(52, 20), (52, 86), (141, 58), (223, 97), (115, 16)]:
        for _ in range(14):
            t = np.linspace(-1, 1, 12)
            a = rng.uniform(0, np.pi)
            add(x0 + rng.normal(0, 6) + 25*t*np.cos(a) + rng.normal(0, 1, 12),
                y0 + rng.normal(0, 5) + 25*t*np.sin(a) + rng.normal(0, 1, 12))

    # 两种工况的高亮段分别集中在左下角和右下角。
    for _ in range(73 if second else 64):
        x0 = rng.normal(207, 23) if second else rng.uniform(-12, 123)
        if not second and rng.random() < .17:
            x0 = rng.normal(216, 12)
        n = rng.integers(6, 19)
        t = np.linspace(0, 1, n)
        x = x0 + rng.choice([-1, 1])*rng.uniform(16, 65)*t + rng.normal(0, 1, n).cumsum()
        depth = rng.exponential(15 if second else 20)
        y = 124 - rng.exponential(4) - depth*np.sin(t*rng.uniform(1.2, 3.5)) + rng.normal(0, 1, n).cumsum()
        add(x, y, True)
    return paths, np.asarray(highlighted)


def draw():
    fig = plt.figure(figsize=(401/72, 490/72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 401), ylim=(490, 0))
    ax.set_axis_off()
    rng = np.random.default_rng(8860)
    ink, accent = colors()
    for second in (0, 1):
        y = 40.7 + 205.3*second
        ax.add_patch(Rectangle((40.7, y), 319.1, 183.7, fc="#dbdbdb", ec="black", lw=1.3))
        ax.add_patch(Rectangle((54.1, y+13.6), 292.2, 156.5, fc="white", ec="black", lw=1.3))
        blocks = [(323, 0, 23.6, 13.7), (346, 13.4, 13.8, 24.3)]
        blocks.extend((40.7, 108.4+24.5*i, 13.7, 12.6) for i in range(3))
        blocks.extend((54+24.15*i, 169.9, 12.5, 13.8) for i in range(4))
        for x, dy, w, h in blocks:
            ax.add_patch(Rectangle((x, y+dy), w, h, color="black", lw=0))
        paths, red = tracks(rng, second)
        # 高亮与深色分段交错绘制，保留路径交叉和采样点。
        order = np.argsort(rng.random(len(paths)) + (.25 if second else .04)*red)
        for group in np.array_split(order, 9):
            for is_red, color in enumerate((ink, accent)):
                segments = [paths[i] for i in group if red[i] == is_red]
                if not segments:
                    continue
                ax.add_collection(LineCollection(segments, colors=[color], linewidths=.69,
                                                  alpha=.58 if is_red and not second else .64, zorder=2))
                x, ypts = np.concatenate(segments).T
                ax.scatter(x, ypts, s=3.2, color=color, linewidths=0, alpha=.51, zorder=2)
    ax.plot([295.5, 354], [447.9]*2, lw=4.2, solid_capstyle="butt", color="black")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

