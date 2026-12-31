# -*- coding: utf-8 -*-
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(4)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.15, .88, 4))
    return ["#ff999c", "#f77d80", "#ff4043", "#a51d20"]


# 从图中估计的各组中心、误差半宽、主分布上限和远端散点位置。
# 每层按图例中的四个时间点排列。散点仅用于模拟原分布。
ROWS = [
    (160, 1.0, .14, 5, [6,6.6,7.2,8.3,8.8,14.2]),
    (180, 6.5, 1.25, 20, [57,75]),
    (200, 4.2, 1.1, 16.5, [20,44,79]),
    (219, 14.0, 1.96, 20, [91,108,120,129,137,158,217]),
    (272, .74, .12, 5.5, [6.2,7,25]),
    (292, 5.9, 1, 20, [68,81,149]),
    (312, 8.4, 2.75, 20, [94,105,114,236,181]),
    (335, 14.9, 1.88, 20, [98,106,122,144,174,215]),
    (385, 1, .15, 4, [5,6,7.2,25,34]),
    (405, 6.6, 1, 20, [55]),
    (425, 4.8, 1.2, 19.5, [46]),
    (444, 15.3, 3.4, 20, [99,111,124,132,140,151,165,169]),
    (498, 1, .12, 6.2, [7.2,9,13.2]),
    (517, 5.2, .55, 19.5, [52,129]),
    (537, 4.65, .85, 19.5, [73,84]),
    (560, 13.6, 1.7, 20, [102,112,128,156,176,184,249]),
    (610, 1.2, .15, 6.3, [7,8,9,26,34]),
    (630, 5.1, 1, 19.3, [72]),
    (650, 8.9, 2.1, 20, [79,97,109]),
    (669, 13.9, 1.24, 20, [111,125,143,153,212]),
]
# 比较线的右边界、起止行、末端延伸位置与星号数
BRACKETS = [
    (389.6,158,219,376,4,1,3),
    (365.6,272,312.5,358,1,0,0),
    (422,271,335,382,4,0,0),
    (414,292,335,405,2,0,0),
    (404.7,313.5,335,397,1,0,0),
    (387,383,447.5,353,4,2,3),
    (403,496.5,535.6,368.5,1,0,0),
    (447.7,496.5,560.4,401,4,2,2),
    (390.6,630,666.5,377,2,0,0),
]


def main():
    rng = np.random.default_rng(8688)
    colors = _resolve_colors()
    fig = plt.figure(figsize=(489/60, 787/60))
    ax = fig.add_axes([0,0,1,1], xlim=(0,489), ylim=(787,0))
    ax.set_axis_off()

    def line(x1,y1,x2,y2,width=1.35):
        ax.plot([x1,x2],[y1,y2],lw=width*1.2,color='black',solid_capstyle='butt')

    def label(x,y,s,size=24,align='center',bold=False):
        ax.text(x,y,s,ha=align,va='center',fontsize=size*1.2,
                weight='heavy' if bold else 'normal',
                fontfamily='Arial' if s.isascii() and sys.platform=='win32' else 'sans-serif')

    label(50,52,'h',34,bold=True)
    label(239,69,"指标1（相对面积）",23)
    for x,t in zip([104,169.8,237,302.7,360], [0,10,20,100,200]):
        label(x,109,str(t),25)
        if t != 20:
            line(x,127.5,x,136)
    line(104,136.2,238.5,136.2,1.6)
    line(257,136.2,391.5,136.2,1.6)
    for x in [231,249.6]:
        line(x,143.5,x+14.5,129)
    line(105.2,136,105.2,691.8,1.45)
    for y,txt in zip([190,305,418,540,649],["层1","层2/3","层4","层5","层6"]):
        label(91,y,txt,22,'right')

    for i,(y,avg,err,edge,tail) in enumerate(ROWS):
        j = i % 4
        n = [175,620,445,760][j]
        val = np.r_[np.minimum(rng.gamma(1.12,[.54,3.5,2.4,4.1][j],n),edge),
                    rng.uniform(0,edge,n//6),edge]
        x = 105 + val*6.63
        spread = .55 + 7.65*np.exp(-val/[.47,2.65,2.5,3.1][j]) * rng.uniform(.56,1.26,len(val))
        dy = rng.uniform(-1,1,len(x))*spread
        if j:
            span = [0,21,14,42][j]
            v = np.minimum(rng.exponential(span*.22,[0,48,38,100][j]),span)
            x = np.r_[x,258+v]
            dy = np.r_[dy,rng.uniform(-1,1,len(v))*[0,1.6,2,4.5][j]*np.exp(-v/8)]
        x = np.r_[x,[105+6.63*t if t<=20 else 245.4+.57*t for t in tail]]
        dy = np.r_[dy,np.zeros(len(tail))]
        ax.scatter(x,y-.5+dy,s=5.25**2,c=[colors[j]],linewidths=0,zorder=3)
        center = 105+avg*6.63
        ax.errorbar(center,y,xerr=err*6.63,fmt='o',ms=17.1,
                    mfc=['white','#d0d0d0','#9e9ea1','black'][j],mec='black',
                    mew=1.7,ecolor='black',elinewidth=1.7,capsize=9,zorder=4)
        if err*6.63 < 7:
            for cap in ([center] if j==0 else [center-err*6.63,center+err*6.63]):
                line(cap,y-7,cap,y+7,1.2)
                ax.lines[-1].set_zorder(6)

    def stars(x,y,count):
        label(x-7,y+3,'*'*count,21,'right')
        line(x-4.5,y,x,y,1.2)
    for x,top,bottom,left,a,b,c in BRACKETS:
        line(x,top,x,bottom,1.25)
        line(left,bottom,x,bottom,1.25)
        stars(x,top,a)
        if b:
            stars(x,top+21,b)
            stars(x,top+42,c)
    for x,y,n in [(413,646,1),(439.4,665,4)]:
        line(x,608,x,y)
        stars(x,y,n)
    line(345.5,608,439.5,608)
    for j,t in enumerate([7,14,28,120]):
        x,y=119.3+90.4*(j//2),705.5+31.8*(j%2)
        ax.add_patch(Rectangle((x,y-6.7),14.6,13.4,facecolor=colors[j]))
        label(x+24,y,'期'+str(t),22,'left')

    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

