# -*- coding: utf-8 -*-
"""双向变化火山图。点位按参考图估读，重叠区域用邻近点近似。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Polygon
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#002365", "#e43105", "#c50000", "#b6b6b6"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
    elif os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors = [cmap(x) for x in (.06, .85, .64, .4)]
    return colors


# 使用 984 × 840 版面坐标记录散点和文字位置，原点在左上。
blue, orange, red, gray = _resolve_colors()
fig = plt.figure(figsize=(8.2, 7), dpi=120)
ax = fig.add_axes([186/984, 146/840, 743/984, 576/840])
ax.set_xlim(-4.4, 4.4)
ax.set_ylim(-.27, 5.83)
ax.set_xticks([-4,-2,0,2,4])
ax.set_yticks([0,2,4])
ax.tick_params(length=2.8, width=2.2, color="#bfbfbf", labelcolor="#505050",
               labelsize=13, pad=1)
for spine in ax.spines.values():
    spine.set(linewidth=3.45, color="#bdbdbd", zorder=9)


def label(x, y, s, size, c="black", **kwargs):
    fig.text(x/984, 1-y/840, s, ha="center", va="center", color=c,
             fontsize=size*.6, **kwargs)


def points(coords, c, alpha):
    for x,y in coords:
        for w,h,a in [(15.2,13,alpha), (10.5,8.5,.45), (6.7,5,.47)]:
            fig.add_artist(Ellipse((x/984,1-y/840), w/984, h/840, fc=c,
                           ec="none", alpha=a, transform=fig.transFigure, zorder=1.5))


points([(448,551),(444,562),(456,564),(456,571),(470,564),(465,593),
        (481,557),(490,548),(491,578),(497,564),(494,624),(503,567),
        (513,560),(515,574),(510,577),(508,588),(515,582),(519,588),
        (522,586),(513,598),(521,599),(531,560),(536,546),(544,560),
        (541,557),(528,601),(519,606),(516,613),(527,609),(536,612),
        (538,604),(546,598),(560,608),(548,615),(548,622),(529,624),
        (536,626),(540,633),(542,639),(548,644),(543,650),(550,653),
        (551,658),(558,659),(558,668),(561,662),(565,664),(569,657),
        (571,653),(561,643),(556,648),(559,654),(565,651),(576,654),
        (584,650),(590,645),(594,655),(588,654),(594,637),(598,633),
        (584,639),(585,630),(581,625),(590,626),(595,629),(585,618),
        (590,613),(605,619),(609,618),(612,607),(620,600),(620,606),
        (627,606),(629,581),(637,576),(655,589),(671,608),(576,575),
        (635,552),(642,558),(643,551),(663,548),(693,548),(785,550)],gray,.78)
points([(338,405),(496,385),(460,400),(472,417),(501,421),(455,440),
        (459,444),(423,448),(430,458),(435,459),(439,459),(460,462),
        (467,473),(479,474),(422,477),(437,488),(443,486),(451,495),
        (459,502),(442,493),(439,498),(437,507),(428,508),(444,506),
        (447,514),(456,514),(495,519),(530,525),(428,531),(454,533),
        (459,534),(453,545),(465,531),(475,531),(487,534),(489,541),
        (475,544),(480,544),(522,543)],blue,.82)
points([(650,144),(787,157),(824,157),(763,240),(824,287),(816,331),
        (667,351),(680,446),(799,452)],orange,.66)
points([(651,481),(817,475),(672,514),(704,512),(707,527),(649,525),
        (651,531),(636,532),(642,531)],red,.83)

for x in (-.265,.265):
    ax.axvline(x, color="#666666", lw=3.5, ls=(0,(4.2,4.2)), zorder=3)
ax.axhline(1.31, color="#666666", lw=3.5, ls=(0,(4.2,4.2)), zorder=3)

# 左、右两组引线端点分别落在突出值与相邻文字边缘。
def leader(p, q, color):
    fig.add_artist(plt.Line2D(np.array([p[0],q[0]])/984, 1-np.array([p[1],q[1]])/840,
                              color=color, lw=.85, transform=fig.transFigure, zorder=2))


for start,end in [((481,177),(496,385)),((440,220),(501,421)),
                  ((411,257),(460,400)),((392,292),(472,417)),
                  ((389,329),(455,440)),((371,369),(459,444)),
                  ((429,455),(429,476)),((433,478),(433,500))]:
    leader(start,end,blue)
leader((757,167),(787,157),orange)
for x,y,s in [(358,155,"指标甲 16:0/17:1/18:1"),(313,194,"指标甲 17:0/17:0/17:1"),
              (320,235,"指标甲 17:0/18:1/18:1"),(313,282,"指标甲 18:0/16:1/20:4"),
              (320,318,"指标甲 17:1/18:1/18:1"),(331,357,"指标甲 18:0/20:4/22:0"),
              (268,389,"指标乙 20:4"),(333,430,"指标丙 17:0"),
              (306,461,"指标甲 18:1/21:1/22:0"),(308,487,"指标甲 18:1/18:1/20:1")]:
    label(x,y,s,24,blue)
for x,y,s in [(748,136,"18:0"),(667,174,"12:0"),(840,186,"10:0"),
              (752,222,"8:0"),(833,263,"16:2"),(833,306,"14:1"),
              (667,326,"16:0"),(668,423,"14:0"),(839,427,"18:2")]:
    label(x,y,"指标丁 "+s,30.8,orange)
label(820,500,"指标戊 20:5",27,red)
label(61,66,"D",63,weight="bold",family="DejaVu Sans")
label(561,66,"样本系统外部介质分析",43)
label(141,379,"-log10(显著性概率)",32,rotation=90)
label(563,747,"Log2(变化倍数)",31)
for x,sign,c in [(203,1,blue),(910,-1,red)]:
    vertices = [(x+sign*dx,741+dy) for dx,dy in
                [(0,0),(26,-11),(21,-2.2),(161,-2.2),(161,2.2),(21,2.2),(26,11)]]
    fig.add_artist(Polygon([(a/984,1-b/840) for a,b in vertices],color=c,
                           lw=0,transform=fig.transFigure))
label(288,777,"系统吸收量",33,blue)
label(818,777,"系统释放量",33,red)
fig.text(.005,.005," ",fontsize=1)
fig.text(.995,.995," ",fontsize=1)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.0,facecolor="#FFFFFF")
plt.close(fig)

