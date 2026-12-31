# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon
import matplotlib.patheffects as pe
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
    base = ["#fff89c","#accde9","#c9ecfd","#f8c0ca","#009a49","#103487"]
    cmap = plt.get_cmap(os.environ.get("NMA_FIG_CMAP") or "RdBu")
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        base = [pal[i % len(pal)] for i in range(len(base))]
    elif os.getenv("NMA_FIG_CMAP"):
        base = list(cmap(np.linspace(.07,.92,6)))
    tiles = ["#e77f63","#f6a683","#d6e8f4","#c5e1ef","#d9eaf4","#fafafa"]
    if os.getenv("NMA_FIG_CMAP"):
        tiles = cmap([.98,.84,.48,.37,.21,.06])
    return base, tiles

palette, tiles = colors()
groups = palette[:4]
green, blue = palette[4:]
ink = "#151313"
fig = plt.figure(figsize=(10, 423/72))
ax = fig.add_axes([0,0,1,1], xlim=(0,720), ylim=(423,0))
ax.axis("off")

def label(x,y,txt,size=17,color=ink,angle=0,bold=False,anchor="center"):
    effect = [pe.withStroke(linewidth=.63, foreground=color)] if bold else []
    ax.text(x,y,txt,va="center",ha=anchor,rotation=angle,fontsize=size,color=color,
            weight="normal",path_effects=effect,zorder=12)

def box(x,y,w,h,fill,edge="none",lw=1,z=2):
    ax.add_patch(Rectangle((x,y), w,h,fc=fill,ec=edge,lw=lw,zorder=z))

def line(x,y,u,v,w=1,c=ink,style="-",z=5):
    ax.plot([x,u],[y,v],color=c,lw=w,ls=style,solid_capstyle="butt",zorder=z)

label(360,49,"同步采集超过 140 万个单元的状态与来源信息，构建演化记录",16.7,green,bold=True)
label(360,67.5,"连续标记可识别约 75% 的单元分支事件",16.6,green,bold=True)
for i in range(16):
    ax.add_patch(Polygon([(224+5*i,81+i*.2),(512-5*i,81+i*.2),(373,96-i*.36)],
                         fc=ink,ec="none",alpha=.012))
ax.add_patch(FancyBboxPatch((41.5,107),637,274.5,boxstyle="round,pad=0,rounding_size=15",
                            fc="none",ec=ink,lw=2.3))
box(54,96,299,22,"white")
label(60,105.5,"构建完整的单元状态与演化路径图谱",17.8,bold=True,anchor="left")
for x,a,b in [(130,"初始单元","群组规模"),(277,"状态确定","时间"),(416.5,"不同单元群组","之间的关联")]:
    label(x,134,a,16.7,blue)
    label(x,152.5,b,16.7,blue)
label(593,143.5,"状态随时间的变化",16.7,blue)

def frame(x,end,ticks,title):
    line(x,168.5,x,295,2.2)
    line(x,294,end,294,2.2)
    for y,txt in ticks:
        line(x-8,y,x,y,2.2)
        label(x-9,y-1,txt,15.5,anchor="right")
    label(x-42.0,232,title,14.3,angle=90)

frame(94,167.5,[(293.5,"0"),(231.5,"1千"),(169.5,"2千")],"群组数量")
for i,(x,y,err) in enumerate([(102.9,281.4,.4),(121.2,234.2,2.6),(139.1,244.5,.4),(157.1,199.6,2.6)]):
    box(x-7.3,y,14.6,294-y,groups[i],ink,1.1)
    line(x,y-err,x,y+err)
    for e in (-err,err):
        line(x-3.5,y+e,x+3.5,y+e,1.1)
frame(240.5,314,[(267.7,"6.0"),(216,"8.0")],"演化时间")
for i,(x,top,q3,median,q1,low) in enumerate([(249.5,257.8,264.6,267.9,278.7,287.7),
        (267.7,175.2,181.7,188.8,210.5,212.4),(285.8,185.7,196.7,207.8,211.1,216.7),
        (303.8,195.1,217.3,220.8,232.5,238.3)]):
    line(x,top,x,low,z=1)
    for y in (top,low):
        line(x-4,y,x+4,y,1.2)
    box(x-7.3,q3,14.6,q1-q3,groups[i],ink,1.25)
    line(x-7.3,median,x+7.3,median,1.25)

# 下三角用色阶表示强度，上三角用圆面积表示关联。
for i in range(4):
    box(341.9,172.6+30*i,8.4,30,groups[[0,3,2,1][i]])
    box(356.5+30*i,298.5,30,8.3,groups[[1,2,3,0][i]])
for k,(col,row) in enumerate([(0,3),(0,2),(0,1),(1,3),(1,2),(2,3)]):
    box(356.5+30*col,172.6+30*row,30,30,tiles[k])
box(356.5,172.6,120,120,"none",ink,2.2)
line(356.5,172.6,476.5,292.6,2.4,"#929292",(0,(4,4)))
for col in range(1,4):
    for row in range(col):
        ax.add_patch(Circle((371.5+30*col,187.6+30*row),2.5 if col==1 else 8,
                            fc="white",ec=ink,lw=1.2))

# 各时点区间相连，采用平滑插值绘制分流带。
xs = [521,545,569,593,617,641,665.5]
segments = [
    [(181,292)],[(177,179),(181,292)],[(172,174),(176,179),(181,185),(187,291)],
    [(172,175),(177,183),(185,192),(194,215),(217,291)],
    [(172,176),(178,192),(194,216),(218,257),(259,291)],
    [(172,175),(177,209),(211,236),(238,282),(284,291)],
    [(172,174),(176,216),(218,239),(241,286),(288,291)]]
def flow(j,src,dst,c,opacity):
    t = np.linspace(0,1,60)
    s = t*t*(3-2*t)
    l,h = src
    m,n = dst
    ax.fill_between(xs[j]+(xs[j+1]-xs[j])*t,l+(m-l)*s,h+(n-h)*s,
                    linewidth=0,color=c,alpha=opacity,zorder=1)
grey = "#e8e8e8"
for j in range(6):
    a,b = segments[j:j+2]
    for k in range(len(b)):
        c = (groups[0] if k==0 and j>=2 else groups[1] if k==1 and j>=3 else
             groups[2] if k==2 and j>=3 else groups[3] if k==3 and j>=2 else grey)
        src = a[min(k,len(a)-1)]
        if k==len(b)-1:
            src = a[-1]
        elif k>=len(a)-1:
            src = (a[-1][0]+2*k,a[-1][0]+2*k+4)
        flow(j,src,b[k],c,.87 if c==grey else .62)
    if j>=2:
        flow(j,(a[-1][0]+.4*(a[-1][1]-a[-1][0]),a[-1][1]),b[-2],grey,.19)
    if j in (2,3,4):
        start,end = a[-1]
        for k in (1,2,3):
            p = start+(end-start)*(.34+.115*k)
            z = b[k][0]
            flow(j,(p,p+4),(z,z+3),"white",.66)
        flow(j,(a[1][0],a[1][1]),(b[3][0],b[3][0]+5),groups[3],.25)
for j,x in enumerate(xs):
    for k,(y,low) in enumerate(segments[j]):
        c = [groups[0],groups[1],groups[2],groups[3],grey][k] if j>=3 else grey
        box(x-1.2,y,2.4,low-y,c,ink,1)
line(518.5,168.6,518.5,295,2.2)
line(518.5,294,669.5,294,2.2)
for x,txt in zip(xs[::2],["3","5","7","9"]):
    line(x,294,x,302,2.1)
    label(x,311,txt,16.8)
label(503,232,"状态分布",16.6,angle=90)
label(593,327,"演化时间",16.7)
label(282,349,"量化分析",16.3,ink,bold=True,anchor="right")
label(290,349,"单元状态演化轨迹、",16.3,green,bold=True,anchor="left")
label(360,367,"演化过程的可重复性以及不同群组信号的趋同程度",16.4,green,bold=True)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


