# -*- coding: utf-8 -*-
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

def colors():
    dots = lines = "#070606"
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        dots, lines = pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        lines = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(.35)
    return dots, lines

# 在原图非线性刻度对应的显示坐标中拟合两个峰，参数均为目测估计。
def density(x,y):
    def peak(cx,cy,sx,sy,tilt=0):
        v = (y-cy)/sy
        u = (x-cx)/sx - tilt*v
        return np.exp(-.5*(u*u+v*v))
    return (.74*peak(195,279,16.6,20.7,-.09)
            + .23*peak(207,286,14,17,.18)
            + .086*peak(195,237,12,18,.22)
            + .082*peak(193,191,10.1,17,-.08)
            + .008*peak(205,172,7,9)
            + .05*peak(183,303,9,13,.52))

def main():
    fig = plt.figure(figsize=(4.56,4.55))
    ax = fig.add_axes([125/456,75/455,273/456,273/455])
    ax.set(xlim=(125,398),ylim=(380,107))
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_linewidth(.95)
    dots, lines = colors()
    rng = np.random.default_rng(8560)
    # 三个稀疏区的散点与高密度主峰的外围样本
    groups = [(10100,197,280,17.1,21,-.05),(1220,194,192,14,21,-.12),
              (347,269,182,36,21,-.1),(125,277,262,31,30,-.25)]
    pts = []
    for n,cx,cy,sx,sy,slope in groups:
        v,u = rng.normal(size=(2,n))
        pts.append([cx+sx*(u+v*slope),cy+sy*v])
    x,y = np.hstack(pts)
    keep = (density(x,y)<.016) & (x>127) & (x<396) & (y>107) & (y<379)
    keep &= ~((y<132)&((x<171)|(x>348)))
    keep &= ~((y>355)&((x<178)|(x>350)))
    ax.scatter(x[keep],y[keep],marker="s",s=8.5,lw=0,c=dots)
    xx,yy = np.meshgrid(np.arange(139,258,1.8),np.arange(143,350,1.8))
    z = density(xx,yy)
    levels = np.r_[.016,.039,.079,np.arange(.126,.91,.042)]
    ax.contour(xx,yy,z,levels=levels,colors=[lines],linewidths=1.14)
    ax.axhline(220.2,color='black',lw=.92)
    ax.axvline(247.7,color='black',lw=.92)

    # 正负范围在零点附近过渡到近线性间隔
    xm = [152,196,240,325,396]
    ym = [328,289,251,152]
    xs = [128,133,139,145,160,166,171,176,181,185,189,192,194,198,200,203,207,211,215,219,224,228,232,236,
          267,282,293,301,307,313,318,322,346,358,367,374,380,385,389,393]
    ys = [376,356,342,334,324,320,316,312,308,304,300,296,292,287,284,281,278,275,272,268,263,258,254,
          224,204,192,181,174,167,161,157,125,111]
    for ticks,length,width in [(xs,3,.73),(xm,6,1)]:
        ax.vlines(ticks,380,380+length,color='black',lw=width,clip_on=False)
    for ticks,length,width in [(ys,3,.73),(ym,6,1)]:
        ax.hlines(ticks,125-length,125,color='black',lw=width,clip_on=False)

    def label(x,y,txt,size=15,**kw):
        fig.text(x/456,1-y/455,txt,fontsize=size,va="center",**kw)
    label(41,52,"b",23,fontfamily="DejaVu Sans",fontweight="bold")
    label(261,86,"基准组",14.2,ha="center")
    label(51,244,"指标乙",14.2,rotation=90,ha="center")
    with plt.rc_context({"mathtext.fontset":"dejavusans"}):
        ticks = [r"$-10^{3}$","0",r"$10^{3}$",r"$10^{4}$",r"$10^{5}$"]
        for pos,t in zip(xm,ticks):
            label(pos,404,t,14.4,ha="center")
        for pos,t in zip(ym,ticks):
            label(112,pos,t,14.4,ha="right")
    for x0,y0,t in [(151,120,"6.98"),(375,120,"2.06"),(154,369,"89.7"),(375,369,"1.25")]:
        label(x0,y0,t,15,ha="center",fontfamily="Arial")
    fig.text(.022,.022,' ',fontsize=1,va='bottom')
    fig.text(.978,.978,' ',fontsize=1,ha='right',va='top')
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,facecolor="#FFFFFF",bbox_inches='tight')
    plt.close(fig)

if __name__ == "__main__":
    main()

