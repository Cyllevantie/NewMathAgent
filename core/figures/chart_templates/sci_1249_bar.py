# -*- coding: utf-8 -*-
"""四种工况下各样本的组成。比例由图估读，短横线为缺测。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

BASE = """
b95152 9e373b 862220 730b0a 6b0200 d7fad2 c5eec2 b7e3b2 a8d7a3 96cc92
87bf80 78b36f 66a860 559c4c 429135 e7f3ff d8e8ff c8dcff b8cff9 a9c5ed
9bb8e4 8dabdf 7c9fd7 6a94d0 5b87c8 457cbf 2d72bd 0267b7 005eb0 0054ad
ef9f12 bc7002 a45705 a020ef bbbbbb
""".split()


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[k % len(pal)] for k in range(len(BASE))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(0, 1, len(BASE)))
    return ["#" + c for c in BASE]


# 按柱从左到右。每项是区域相对厚度，满柱为167单位。
# 红、浅绿、中浅绿、中绿、蓝、橙、紫、灰。深绿由余量计算。
PANELS = [
"""
1,0,0,2,32,0,125,1 4,25,7,33,20,0,33,7 13,22,16,28,13,4,4,2 4,13,7,26,13,6,5,5 14,45,9,9,80,0,0,2
18,0,6,18,7,0,64,3 14,17,18,36,12,3,15,1 9,66,32,18,9,2,0,1 5,16,6,18,5,0,0,2 4,15,14,19,12 9,24,13,22,11,3,0,2 -
7,27,26,16,7,0,1,2 15,17,19,19,44,0,2 3,4,27,19,2,0,1,2 11,50,24,19,4,0,0,1 5,7,34,16,10,0,0,2 7,18,13,27,13,0,3,1
10,25,24,25,10,3,5,1 15,27,18,14,46,0,1,2 11,22,22,15,48,3,0,3 5,16,13,15,13 8,26,14,24,8,6,3,1 16,16,26,21,16,1,2,9
6,18,8,19,14,0,7 14,19,5,14,10,0,0,9 7,72,35,17,9 18,27,28,11,53,5,6,1 9,25,15,22,32,4,6,2 18,24,25,14,13,0,0,1
9,45,50,16,13,0,0,1 8,81,13,15,11 19,13,19,21,21,1,0,6 9,26,28,15,14,0,0,8 8,13,25,17,8,1,0,7 6,2,35,21,17,2,0,1
3,93,30,14,3 11,32,30,18,17,3,14,3 5,14,19,26,7,0,2 5,6,19,20,6,0,2,7 - 5,28,12,27,4,0,5,3 -
4,2,8,18,0,0,8,2 7,63,30,19,7,0,0,2 9,6,4,25,8 11,104,26,6,11 4,3,30,28,8 13,46,6,13,7 10,8,11,21,9,1,0,2 -
""",
"""
0,0,0,0,0,0,164,3 0,5,0,0,4,0,155,1 2,7,1,4,3,0,135,7 4,0,2,4,2,0,133,17 15,1,0,0,17,14,117
22,6,1,8,9,4,85,12 21,13,12,25,11,2,41,7 28,20,12,24,14,8,28,2 5,1,1,3,136,5,8 4,15,28,40,43,2,0,1
10,7,7,11,102,5,3 7,28,16,18,65 - 23,2,0,5,108,6,15 15,1,1,4,125,11,4 8,6,3,10,103,11,5,1
8,23,22,20,47,6,6,1 8,8,8,14,83,4,2 5,20,22,20,46,3,3 35,55,45,7,14 13,15,18,11,58,11,2 -
4,70,31,12,27 13,42,37,14,25,4,0,3 5,65,9,9,45,8,13 14,21,17,13,56,4,2,2 12,2,14,22,44,7,5 13,46,50,14,12,3,2,1
11,26,26,22,23,2,2,1 10,40,44,21,9,0,0,1 17,15,14,17,40,9,2,1 10,30,22,22,36,5,3 17,111,3,9,1,0,0,2
13,33,27,21,19,3,3,3 17,15,15,19,26,9,4,3 10,31,27,18,7 6,35,36,22,32,3 11,33,40,33,7,2,1,3 8,23,21,25,10,5,3
22,28,22,12,21,3 21,12,13,28,9,5,15,2 12,26,15,18,15,2,9,3 - 4,43,24,15,3 13,35,53,20,6,3,5,1
13,38,52,16,6,5,0,1 2,116,25,10,3 5,41,26,20,7,0,0,1 22,97,6,14,0 17,106,24,7,0 8,48,39,39,2
""",
"""
10,18,20,35,9,0,18,3 15,50,48,20,4 14,60,46,17,9 5,6,5,26,3,0,6 22,4,3,6,87,18,20
28,4,2,17,6,0,28,4 14,58,29,20,9,4,0,1 13,59,36,18,8,3 13,6,6,15,93,5,5 - 15,10,6,20,68,7,8 -
4,11,6,11,111,1 4,16,20,17,3 9,16,15,20,22,2 - 6,10,7,16,81,1 14,9,14,17,34,3 11,7,17,19,46,0,1
8,22,15,22,53 10,51,24,22,11,2,0,1 14,6,4,25,66,1,3 11,67,12,18,25 14,28,16,23,39,3,0,1 9,124,2,7,2
19,14,13,23,17 17,16,23,32,35,5,0,1 10,51,33,21,15,1 12,15,15,23,14,0,0,1 12,48,20,15,37,4,1 16,35,36,22,7 7,98,15,18,3 -
20,43,35,12,6,0,0,1 23,27,34,16,9,0,0,3 21,28,21,21,13,3 4,100,17,14,2 12,73,34,20,4 10,22,20,33,8,3
9,7,14,23,7,0,1 18,37,53,17,8,0,0,2 10,18,13,22,5 - 12,26,10,16,17,2,0,1 10,64,39,13,4 7,92,27,14,4
11,117,16,8,3 8,70,24,16,2 - 10,104,24,8,2 22,54,33,27,2
""",
"""
2,0,0,0,0,0,153,9 7,21,10,34,26,0,23,4 13,18,22,23,15,4 4,14,6,29,12,3,6,8 23,9,4,3,84,12,26
14,1,6,22,11,2,53,2 14,21,18,29,13,2,2,4 9,56,50,15,9 7,15,7,16,6,0,0,3 7,12,8,12,113,2
12,24,19,17,17,0,0,6 3,67,26,19,20,1 8,34,21,18,8,1,3 6,25,14,17,7,0,0,2 3,17,26,17,0,0,0,5
17,40,25,15,6,0,0,2 8,20,30,17,6,1 7,12,20,17,6,1 6,8,21,16,28,3 5,66,26,21,10 12,38,40,23,7,0,0,3
6,21,13,16,11 9,41,30,16,52 17,24,28,17,17,2,2,6 5,89,7,12,36 11,14,6,16,9,0,0,8 7,65,42,15,7,0,0,2
12,54,44,14,11,2 4,8,14,23,8 13,33,30,15,14,2,0,2 9,44,54,16,9,2,0,2 5,93,18,15,6 8,125,7,5,14
11,23,32,15,13,3,0,8 7,13,27,17,5,3,0,5 13,16,11,19,6,1 3,98,26,13,3 11,50,49,16,14,1,0,3 12,24,21,30,8,3,0,3
3,5,15,18,2,0,2,9 7,17,34,28,9 9,15,9,25,6,4 13,124,11,4,7,1 4,25,9,21,5,0,0,3 11,39,36,15,5,0,0,2
13,55,56,14,4,1,0,4 9,104,20,13,5 4,41,24,14,2 48,55,11,6,6 7,88,20,15,5 11,51,37,29,8,1,0,4
"""
]


def compositions(panel):
    values = np.zeros((35, 51))
    assert len(panel.split()) == 51
    for j, token in enumerate(panel.split()):
        if token == "-":
            continue
        v = values[:, j]
        r, light, mid, leaf, blue, gold, purple, gray = (list(map(int, token.split(","))) + [0]*3)[:8]
        deep = max(0, 167 - r - light - mid - leaf - blue - gold - purple - gray)
        red_index = (0 if j in (29, 31, 46, 48, 50) else
                     2 if j in (4, 5, 13, 19, 20, 39) else 4)
        v[red_index] = r
        cap = min(light, 4 if light > 10 else 1)
        v[5:9] = [cap*.6, cap*.2, cap*.2, light-cap]
        v[9:12] = [mid*.87, mid*.13, leaf]
        v[12:15] = [deep*.91, deep*.075, deep*.015]
        if blue > 18:
            v[15:25] = np.array([.015, .015, .04, .07, .02, .16, .02, .06, .59, .01])*blue
            if panel is PANELS[0] and j == 20:
                v[23] -= 22
                v[28] = 22
        else:
            v[17], v[23], v[26], v[28], v[29] = np.array([.2,.45,.06,.24,.05])*blue
        v[30:] = [gold*.71, gold*.26, gold*.03, purple, gray]
        v /= v.sum()
    return values


def main():
    palette = colors()
    fig = plt.figure(figsize=(13.70, 8.96), dpi=100)
    canvas = fig.add_axes([0, 0, 1, 1])
    canvas.set(xlim=(0,1370), ylim=(896,0))
    canvas.set_axis_off()
    canvas.text(54, 83, "B", va="center", fontsize=44, weight="bold", family="Arial")
    canvas.text(118, 435, "占比", rotation=90, va="center", ha="center", fontsize=15)
    canvas.text(536, 828, "样本", va="center", ha="center", fontsize=15)
    for i, color in enumerate(palette):
        y = 84 + i*21.61
        canvas.add_patch(Rectangle((937,y-8),14.5,16,fc=color,ec="none"))
        canvas.text(958,y, f"信号类型 {i+1:02d}" if i < 34 else "未分类", va="center",fontsize=12.7)

    for row, (top, panel) in enumerate(zip((66,258,449.5,641), PANELS)):
        ax = fig.add_axes([189/1370, (896-top-167.5)/896, 694/1370, 167.5/896])
        ax.set(xlim=(-.55,50.55),ylim=(0,1))
        v = compositions(panel)
        bottom = np.zeros(51)
        for i in reversed(range(len(v))):
            idx = np.flatnonzero(v[i])
            ax.bar(idx, v[i,idx], width=.89, bottom=bottom[idx], color=palette[i],
                   linewidth=0, antialiased=False)
            bottom += v[i]
        ax.spines[["top","right"]].set_visible(False)
        ax.spines["bottom"].set_visible(row == 3)
        ax.spines[["bottom","left"]].set_linewidth(2)
        ax.spines["left"].set_bounds(0,1.025)
        ax.set_yticks(np.arange(5)/4,[f"{i/4:.2f}" for i in range(5)], family="Arial", fontsize=14.3)
        ax.set_xticks(np.arange(51) if row == 3 else [])
        ax.tick_params(length=4.5, width=1.9, pad=3.5, labelbottom=False)
        canvas.text(905, top+83.75, ["对照组","工况一","工况二","工况三"][row],
                    rotation=270, fontsize=15.3, ha="center", va="center")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
