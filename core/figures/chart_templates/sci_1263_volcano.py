# -*- coding: utf-8 -*-
"""双组差异火山图。坐标由原图估读，遮挡区域用固定随机种子模拟。"""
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

# 可分辨散点的 (log2 倍数变化, -log10 校正概率) 估读值
UP = [
    (1.596, 25.550), (1.295, 18.045), (1.358, 15.346), (1.446, 13.963), (1.659, 11.856),
    (1.433, 11.461), (1.571, 11.132), (1.696, 11.066), (1.471, 10.408), (0.944, 10.211),
    (1.659, 9.750), (2.047, 9.750), (1.784, 9.223), (1.095, 8.499), (1.207, 8.499),
    (0.894, 8.367), (0.743, 7.709), (2.123, 7.709), (1.295, 7.512), (1.408, 7.512),
    (1.584, 7.512), (1.596, 7.248), (0.932, 7.182), (2.574, 7.117), (0.957, 6.985),
    (1.245, 6.853), (0.668, 6.787), (1.421, 6.656), (1.283, 6.590), (1.985, 6.524),
    (1.634, 6.458), (0.631, 6.327), (0.969, 6.327), (1.019, 6.327), (0.543, 6.261),
    (2.524, 6.261), (0.894, 6.195), (1.508, 6.129), (1.458, 5.866), (1.019, 5.734),
    (1.232, 5.668), (0.906, 5.602), (2.398, 5.602), (0.806, 5.537), (2.173, 5.537),
    (1.295, 5.471), (1.671, 5.471), (2.210, 5.471), (1.521, 5.273), (1.634, 5.273),
    (0.668, 5.207), (1.082, 5.076), (1.609, 5.076), (1.546, 5.010), (1.985, 4.944),
    (0.530, 4.812), (0.656, 4.812), (1.671, 4.681), (0.518, 4.615), (0.831, 4.615),
    (1.132, 4.615), (2.148, 4.615), (0.731, 4.549), (0.969, 4.549), (1.270, 4.483),
    (1.696, 4.154), (1.884, 4.088), (1.157, 4.022), (1.521, 4.022), (0.580, 3.891),
    (1.120, 3.825), (1.308, 3.759), (1.408, 3.759), (1.596, 3.759), (0.982, 3.562),
    (1.395, 3.430), (1.884, 3.430), (0.756, 3.364), (0.743, 2.772), (1.095, 2.772),
    (1.596, 2.706), (1.082, 2.574), (0.580, 2.508), (0.505, 2.442), (2.022, 2.377),
    (1.408, 2.245), (1.345, 1.982),
]

DOWN = [
    (-2.190, 11.527), (-0.987, 10.737), (-2.266, 9.618), (-3.143, 9.421), (-1.538, 9.223),
    (-1.037, 8.367), (-2.918, 8.302), (-2.002, 8.038), (-0.811, 8.038), (-3.206, 7.182),
    (-1.902, 7.051), (-0.962, 6.392), (-1.952, 6.327), (-1.187, 5.997), (-1.225, 5.800),
    (-1.049, 5.602), (-1.501, 5.537), (-1.350, 5.471), (-1.200, 5.339), (-1.313, 5.142),
    (-0.774, 5.076), (-0.849, 5.010), (-1.538, 4.944), (-0.548, 4.944), (-0.748, 4.878),
    (-1.927, 4.483), (-0.761, 4.483), (-0.849, 4.417), (-1.300, 4.088), (-0.686, 4.022),
    (-1.112, 3.957), (-1.388, 3.891), (-1.250, 3.891), (-0.974, 3.759), (-0.736, 3.759),
    (-0.548, 3.759), (-1.263, 3.693), (-1.100, 3.562), (-1.914, 3.496), (-0.799, 3.496),
    (-1.513, 3.430), (-1.526, 3.167), (-1.263, 3.101), (-0.949, 2.969), (-0.987, 2.903),
    (-1.250, 2.837), (-3.005, 2.772), (-0.548, 2.574), (-0.686, 2.442), (-0.636, 2.442),
    (-1.024, 2.245), (-0.962, 2.047), (-1.250, 1.982),
]

NEUTRAL = [
    (0.267, 1.718), (-1.175, 1.455), (0.994, 1.126), (1.120, 1.126), (-0.974, 1.060),
    (0.731, 1.060), (1.370, 1.060), (-1.187, 0.994), (-0.861, 0.994), (0.794, 0.994),
    (-0.899, 0.928), (1.132, 0.928), (-1.024, 0.862), (-0.748, 0.862), (-0.636, 0.862),
    (0.455, 0.862), (0.618, 0.862), (0.994, 0.862), (-1.175, 0.797), (-0.686, 0.797),
    (-0.498, 0.797), (0.530, 0.797), (-0.197, 0.665), (0.217, 0.665), (0.092, 0.402),
    (-0.021, 0.336), (0.029, 0.336),
]

def _resolve_colors():
    colors = ["#910000", "#000090", "#808080"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.87, .1, .49])
    return colors


def cloud():
    rng = np.random.default_rng(8798)
    # 高密度簇外沿的额外锚点
    left = DOWN + [(-1.54,3.2),(-1.53,3.45),(-1.49,5.0),(-1.50,5.1),(-1.36,4.0),
                   (-1.26,3.95),(-1.23,3.6),(-1.15,4.0),(-1.02,4.15),(-.96,4.1),
                   (-.86,4.77),(-.78,4.9),(-.76,4.55),(-.81,4.23),(-.73,3.54),
                   (-.66,3.89),(-.59,3.5),(-.53,3.7),(-.5,3.45),(-1.26,2.0)]
    groups = []
    for landmarks, n, side in [(UP, 598, 1), (left, 279, -1)]:
        m = n - len(landmarks)
        d = .33 + rng.beta(1.5, 2.3, m) * (.96 if side > 0 else .85)
        height = np.interp(d, [.33, .54, .84, 1.05, 1.3],
                            [1.1, 2.6, 3.6, 3.0, 1.4] if side > 0 else [1.25, 1.75, 1.65, 1.3, 1.1])
        y = 1.61 + height*rng.beta(1.25, 1.95, m)
        groups.append(np.vstack((landmarks, np.column_stack((side*d, y)))))
    x = rng.triangular(-1.3, 0, 1.3, 980)
    floor = .27 + .2*x**2
    top = np.minimum(1.59, .31 + 4.5*abs(x))
    groups.append(np.vstack((NEUTRAL + [(-1.5, 1.46), (-1.18, .75), (1.37, 1.08)], np.column_stack((x, rng.uniform(floor, top))))))
    return groups


def draw():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(7.86, 6.31))
    # 保留原图的四周留白，避免紧边界导出挤压版心。
    fig.add_artist(matplotlib.patches.Rectangle((.013, .016), .974, .968,
                   transform=fig.transFigure, facecolor="none", edgecolor="none"))
    ax = fig.add_axes([130.8/786, 124/631, 614/786, 434.3/631])
    ax.set(xlim=(-3.84, 3.86), ylim=(-1, 27.55), xticks=range(-3, 4), yticks=[0, 10, 20])
    ax.tick_params(length=5.3, width=1, pad=6, labelsize=18, colors="#231f20")
    for tick in ax.get_xticklabels()+ax.get_yticklabels():
        tick.set_fontfamily("Arial")
    for spine in ax.spines.values():
        spine.set(color="#231f20", linewidth=1.05)
    ax.set_xlabel(r"$\log_{2}$ 倍数变化", fontsize=17, labelpad=9)
    ax.set_ylabel(r"$-\log_{10}$（校正后 $P$ 值）", fontsize=16, labelpad=9)
    ax.set_title("甲组与乙组比较", fontsize=16, pad=8)
    fig.text(39/786, 1-48/631, "c", family="Arial", weight="bold", fontsize=23, va="center")
    groups = cloud()
    for i in [2, 1, 0]:
        ax.scatter(*groups[i].T, s=32, color=colors[i], linewidths=0)
    for x in [-.32, .32]:
        ax.axvline(x, color="black", lw=1.6, ls=(0, (3.8, 3.7)))
    ax.axhline(1.6, color="black", lw=1.6, ls=(0, (3.8, 3.7)))

    for i, label in enumerate(["上调指标 (598)", "下调指标 (279)", "差异不显著"]):
        ypos = 1-(105.5+37.9*i)/631
        ax.scatter([144/786], [ypos], transform=fig.transFigure, s=32, linewidths=0, color=colors[i])
        fig.text(161/786, ypos, label, fontsize=16.6, va="center")
    # 文字锚点按原图的标注次序布置，编号分组以免泄露领域名称。
    anchors = [
        [(564,122), (555,202), (549,243), (555,266), (586,292), (510,322),
         (595,333), (541,352), (614,359), (690,375), (596,389), (680,397), (628,430)],
        [(271,297), (187,333), (253,342), (326,336), (373,355), (282,377),
         (181,390), (272,402), (345,392), (262,430)]]
    for i, positions in enumerate(anchors):
        for k, (x, y) in enumerate(positions, 1):
            fig.text(x/786, 1-y/631, f"{'甲乙'[i]}"+rf"$\mathit{{{k:03}}}$", va="center", ha="center",
                     color=colors[i], fontsize=16.4, style="italic")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    for ext in [".png", ".svg"]:
        fig.savefig(out_png.with_suffix(ext), dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

