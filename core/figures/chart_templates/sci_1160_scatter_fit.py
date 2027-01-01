# -*- coding: utf-8 -*-
"""双对数相关性示意。散点与趋势线按图估读，统计标注沿用原图。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrow
from matplotlib.ticker import NullLocator
import numpy as np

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
plt.rcParams["mathtext.default"] = "regular"

W, H = 1966, 1057
U = 72 / 180

# 坐标框、横轴起始指数、统计标注、两段趋势线及蓝红两组散点的中心位置。
PANELS = [
    ((264,248,537,710), 3, ("=0.07","0.55","<0.001","0.95"),
     [(344,505),(474,409)], [(422,493),(505,270)],
     [(344,466),(376,469),(408,489),(405,508),(408,465),(420,455),
      (406,454),(430,467),(430,475),(420,435),(446,369),(473,385)],
     [(505,258),(502,277),(481,338),(481,356),(473,347),(475,344),
      (448,413),(441,394),(429,481),(440,478),(456,377)]),
    ((706,247,979,710), 2, ("=0.24","0.37","<0.001","0.98"),
     [(797,582),(904,514)], [(824,610),(952,313)],
     [(800,554),(797,577),(823,551),(827,543),(829,583),(838,598),
      (850,566),(858,560),(846,535),(891,556),(901,479),(882,481)],
     [(824,607),(853,541),(857,529),(865,480),(871,474),(887,474),
      (904,451),(915,389),(932,371),(922,393),(950,275)]),
    ((1137,247,1410,709), 3, ("=0.053","0.57","<0.001","0.92"),
     [(1143,570),(1271,494)], [(1242,531),(1372,342)],
     [(1143,617),(1169,500),(1206,506),(1247,471),(1271,467),(1270,498),
      (1270,509),(1253,515),(1279,537),(1289,479),(1317,471),(1311,424)],
     [(1242,464),(1302,480),(1292,477),(1317,451),(1320,439),(1340,427),
      (1323,413),(1344,378),(1346,339),(1345,352),(1347,383),(1371,275)]),
    ((1576,247,1849,710), 1, ("=0.11","0.48","=0.002","0.81"),
     [(1602,686),(1763,521)], [(1762,544),(1833,327)],
     [(1602,689),(1698,552),(1702,589),(1723,509),(1735,509),(1740,533),
      (1745,553),(1736,556),(1740,568),(1763,544),(1772,466)],
     [(1767,532),(1764,509),(1778,494),(1768,470),(1767,430),(1793,455),
      (1790,442),(1788,421),(1795,430),(1809,405),(1814,380),(1831,290)])
]


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([0.22,0.81])
    return "#0000ff", "#ff0000"


def draw():
    fig = plt.figure(figsize=(W/180,H/180), dpi=180)
    blue, red = colors()

    def label(x,y,s,size=44,**kwargs):
        fig.text(x/W,1-y/H,s,ha="center",va="center",fontsize=size*U,**kwargs)

    label(91,101,"L",63,weight="bold",family="DejaVu Sans")
    label(128,468,"系统响应曲线下面积",39,rotation=90)
    for i, (frame, low, stats, line_b, line_r, pts_b, pts_r) in enumerate(PANELS):
        x0,y0,x1,y1 = frame
        ax = fig.add_axes([x0/W,1-y1/H,(x1-x0)/W,(y1-y0)/H])
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(10**low,1e5)
        ax.set_ylim(1,1e4)
        for axis, start, end in [(ax.xaxis,low,5),(ax.yaxis,0,4)]:
            exponents = np.arange(start,end+1)
            axis.set_ticks(10**exponents)
            axis.set_ticklabels([f"$10^{{{n}}}$" for n in exponents])
            axis.set_minor_locator(NullLocator())
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["bottom","left"]].set_linewidth(3.3*U)
        ax.tick_params(length=18*U,width=3.3*U,pad=7*U,labelsize=41*U)

        def data(points):
            x,y = np.asarray(points).T
            return 10**(low+(x-x0)*(5-low)/(x1-x0)), 10**((y1-y)*4/(y1-y0))

        for line, color in [(line_b,blue),(line_r,red)]:
            ax.plot(*data(line),color=color,lw=3.3*U,zorder=1)
        for pts, color, symbol, diameter in [(pts_r,red,"s",22),(pts_b,blue,"o",22.5)]:
            ax.scatter(*data(pts),s=(diameter*U)**2,marker=symbol,c=[color],
                       edgecolors="black",linewidths=3.3*U,clip_on=False,zorder=3)
        for j, color in enumerate((blue,red)):
            p,r = stats[2*j:2*j+2]
            label([360,814,1254,1677][i],111+j*53,
                  r"$\mathit{p}$"+p+r", $\mathit{R}$="+r,43,color=color,
                  family="Arial" if sys.platform=="win32" else "DejaVu Sans")
        center = [422,873,1310,1722][i]
        label(center,896,"测试工况"+"甲乙丙丁"[i],40)
        label(center,950,"指标组（Ⅰ型）",40)
    for start, end in [(688,216),(1418,1890)]:
        fig.add_artist(FancyArrow(start/W,1-839/H,(end-start)/W,0,
                                  width=3.3/H,head_width=25/H,head_length=25/W,
                                  length_includes_head=True,transform=fig.transFigure,
                                  color="black",lw=0))
    label(1053,834,"采样通道中单位输入的特异响应强度",41)
    # 抵消紧裁边默认留出的 0.1 英寸，保留整幅图的边距。
    for x,y in [(18,18),(W-18,H-18)]:
        label(x,y," ",1)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)

