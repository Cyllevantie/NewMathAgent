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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def _resolve_colors():
    colors = ["#D57DA7", "#0974B9", "#DE601E"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.16, .55, .87])
    return colors

# 每个面板按指标分组。三元组依次为点估计、下限、上限，均从图内刻度估读。
series = [
    [[(.337,.314,.360),(.345,.319,.370),(.135,.084,.186)],
     [(.280,.256,.304),(.272,.246,.298),(.129,.080,.179)],
     [(.146,.122,.171),(.149,.123,.176),(.012,-.038,.063)]],
    [[(.033,.019,.047),(.040,.025,.055),(.048,.016,.080)],
     [(.023,.010,.036),(.029,.014,.044),(.049,.019,.079)],
     [(.021,.008,.034),(.023,.007,.038),(-.011,-.040,.018)]],
    [[(.169,.135,.203),(.127,.086,.168)],
     [(.111,.077,.145),(.110,.070,.150)],
     [(.144,.109,.179),(.076,.035,.117)]],
    [[(-.003,-.024,.018),(-.008,-.033,.017)],
     [(-.010,-.031,.010),(-.019,-.043,.005)],
     [(.024,.004,.044),(.027,.003,.051)]],
]
# 显著性符号的位置按各条误差棒单独排布，避开比较括号。
stars = [
    [[154,151,206],[136,138,214],[214,214,None]],
    [[295,292,273],[302,298,274],[304,300,None]],
    [[716,770],[685,681],[746,711]],
    [[None,None],[None,None],[785,781]],
]
colors = _resolve_colors()
ink, gray = "#241F20", "#939598"
W,H = 1056,1035
fig = plt.figure(figsize=(W/144,H/144), facecolor="white")
page = fig.add_axes([0,0,1,1], zorder=5)
page.set(xlim=(0,W), ylim=(H,0))
page.set_axis_off()

def label(x,y,s,size=22,**kw):
    page.text(x,y,s,fontsize=size/2,ha=kw.pop("ha","center"),va="center",
              color=kw.pop("color",ink), **kw)

def star(x,y,n=2):
    label(x,y+5,"*"*n,30,fontfamily="DejaVu Sans")

def bracket(x,y,caption,above=True,half=31):
    h = 8 if above else -8
    page.plot([x-half,x-half,x+half,x+half],[y+h,y,y,y+h],lw=.6,color=ink)
    if caption == "**":
        star(x,y-12 if above else y+13)
    else:
        label(x,y-14,caption,18)

for k,values in enumerate(series):
    bottom,right = divmod(k,2)
    x = ((131.5,561.5),(122.5,556.5))[bottom][right]
    width = 424 if bottom else 419
    top,base,head,zero,scale = (628,895.5,558,841,988) if bottom else (94.5,372.5,21,335,619)
    ax = fig.add_axes([x/W,(H-base)/H,width/W,(base-top)/H])
    ax.set_xlim(-.6,2.6)
    ax.set_ylim((zero-base)/scale,(zero-top)/scale)
    ax.set_axis_off()
    for i in range(3):
        ax.axvline(i,color="#EFF0F1",lw=1.1)
        cx = x+width*(i+.6)/3.2
        label(cx,base+27,["基础型","综合型","非综合型"][i])
        page.plot([cx,cx],[base,base+10],color=ink,lw=.65)
    ticks = [-.05,0,.05,.10,.15,.20] if bottom else [0,.1,.2,.3]
    for t in ticks:
        ax.axhline(t,color="#EFF0F1",lw=1.1)
        if not right:
            y = zero-scale*t
            page.plot([x-10,x],[y,y],color=ink,lw=.65)
            label(x-20,y-1,("0" if t==0 else f"{t:.{2 if bottom else 1}f}").replace("-","−"),
                  22,ha="right",fontfamily="DejaVu Sans")
    if bottom:
        ax.plot([-.6,2.6],([.0028,.0056] if right else [.0056,.0028]),lw=.65,color=ink,zorder=4)
    else:
        ax.axhline(0,lw=.65,color=ink,zorder=4)
    page.add_patch(Rectangle((x,top),width,base-top,fill=False,edgecolor=ink,lw=.55))
    page.add_patch(Rectangle((x,head),width,top-head,facecolor="#E4E4E5",edgecolor=ink,lw=.8))
    label(x+width/2,(head+top)/2-1,"指标与时间的交互效应\n（每 10 年）" if right else
          "主效应（标准差之比）",25,linespacing=1.12)
    if not right:
        label(x-84 if not bottom else x-109,(top+base)/2,"效应量",25,rotation=90)
        if not bottom:
            label(x+width-8,117,"样本量 6,495",21,ha="right")
        label(x+width-11,646 if bottom else 145,"样本量 4,968",21,ha="right",color=gray)
    for i,group in enumerate(values):
        for j,(mid,lo,hi) in enumerate(group):
            xx = i+(j-(len(group)-1)/2)*.25
            c = colors[i]
            if bottom:
                marker,opacity = ("o","s")[j],.82
                if i==1 and isinstance(c,str) and c=="#0974B9":
                    c = "#286EB8"
            else:
                marker,opacity = "D",1 if j==0 else .60
                if i==1 and j and isinstance(c,str) and c=="#0974B9":
                    c = "#235DB7"
            hollow = j==2
            ax.errorbar(xx,mid,yerr=[[mid-lo],[hi-mid]],fmt=marker,color=c,
                        mfc="none" if hollow else c,alpha=opacity,ms=7.8 if bottom or hollow else 5.6,
                        mew=.65 if hollow else 0,elinewidth=.55,zorder=3)
            ax.hlines([lo,hi],xx-(.076 if bottom else .084),xx+(.076 if bottom else .084),
                      color=c,alpha=opacity,lw=.55,zorder=3)
            if stars[k][i][j]:
                star(x+(xx+.6)*width/3.2,stars[k][i][j],1 if k==3 else 2)

for args in [(210,305,"**",False),(341,310,"**",False),(470.5,191,"**"),
             (638,251,"不显著"),(766,249,"不显著"),(467,816,"**",False,19)]:
    bracket(*args)

label(12,11,"甲",24,weight="bold")
label(12,543,"乙",24,weight="bold")
star(164,454,1)
star(163,488)
label(185,458,"$P$ < 0.05",22,ha="left")
label(185,494,"$P$ < 0.05/3",22,ha="left")
label(555,444,"指标",24)
label(551,968,"指标",24)
for x,y,m,c,s,txt in [
    (604,468,"D",ink,5.5,"总体模型，\n全部样本"),
    (839,468,"D","#A7AAAC",5.5,"总体模型，\n仅三元组"),
    (604,514,"D",gray,7.7,"三元组模型"),
    (619,987,"o","#A7AAAC",7.7,"来源甲"),
    (619,1019,"s","#A7AAAC",7.7,"来源乙")]:
    page.plot(x,y,marker=m,ms=s,mec=c,mfc="none" if y==514 else c,mew=.8 if y==514 else 0)
    label(x+21,y,txt,21,ha="left",linespacing=1.1)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

