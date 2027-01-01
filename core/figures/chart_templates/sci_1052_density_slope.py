# -*- coding: utf-8 -*-
"""双环境回归与斜率比较。坐标、区间和示意地形均按参考图估绘。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, Polygon, Ellipse
from matplotlib.colors import to_rgb, LinearSegmentedColormap
from scipy.spatial import Delaunay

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


def _resolve_colors():
    colors = ["#757575","#282828","#95a6ab","#757865","#627456","#e8faff","#ff7510","#1494c6","#87be38","#ffbc16"]
    name = os.getenv("NMA_FIG_CMAP","").strip()
    custom = os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")
    ends = ["#9d9dd1","white","#ff9b99"]
    if custom:
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(len(colors))]
        ends = [colors[1],"white",colors[0]]
    if name:
        return colors, plt.get_cmap(name)
    return colors, LinearSegmentedColormap.from_list("slope",ends,N=512)


C, cmap = _resolve_colors()
W,H = 860,1109
fig = plt.figure(figsize=(W/120,H/120),dpi=120)
page = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
page.axis("off")
rng = np.random.default_rng(8577)


def label(x,y,s,h,**kw):
    page.text(x,y,s,fontsize=h*.6,ha="center",va="center",**kw)


def shade(c, level):
    rgb = np.array(to_rgb(c))
    return rgb+(1-rgb)*level if level>=0 else rgb*(1+level)


def ridge(profile, color, rough, n, reflection=0):
    x,y = np.array(profile).T
    base = y[0]
    if reflection:
        under = [(a,base+1+(base-b)*reflection+rng.uniform(0,2)) for a,b in profile]
        page.add_patch(Polygon(under,fc=shade(color,.42),ec="none"))
    # Subdivide the skyline and shade the faces from the upper left.
    u = np.sort(np.r_[x,rng.uniform(x.min(),x.max(),n)])
    v = np.interp(u,x,y)
    v = np.minimum(base,v+rng.uniform(-rough,rough,len(u))*~np.isin(u,x))
    mask = page.add_patch(Polygon(np.c_[u,v],fc=color,ec="none"))
    a = rng.uniform(x.min(),x.max(),n*2)
    b = base-rng.random(n*2)*(base-np.interp(a,u,v))
    pts = np.vstack((np.c_[u,v],np.c_[a,b],np.c_[u[::3],np.full(len(u[::3]),base)]))
    for tri in Delaunay(pts).simplices:
        vertices = pts[tri]
        mid,high = vertices.mean(axis=0)
        l = np.interp(mid-4,u,v)-np.interp(mid+4,u,v)
        value = np.clip(.014*l+rng.normal(0,.069)+.24*np.exp(-abs(high-np.interp(mid,u,v))/6),-.29,.44)
        face = shade(color,value)
        p = page.add_patch(Polygon(vertices,fc=face,ec=face,lw=.32))
        p.set_clip_path(mask)


def scene():
    page.add_patch(Rectangle((238,216),307,73,fc=shade(C[5],.05),ec="none"))
    ridge([(239,216),(250,203),(258,202),(274,188),(278,189),(297,166),(305,176),(319,163),(336,181),(344,184),(361,198),(376,199),(386,193),(399,179),(405,178),(426,155),(442,171),(452,159),(479,189),(503,216)],C[2],2,130)
    ridge([(238,216),(253,207),(260,205),(274,197),(296,199),(310,207),(322,200),(356,205),(381,196),(402,204),(422,210),(438,216)],C[3],1,30,.55)
    ridge([(381,231),(403,222),(417,210),(438,205),(456,190),(484,184),(496,190),(501,199),(516,205),(526,214),(534,217),(546,231)],C[4],1,24,.37)
    ridge([(298,247),(306,239),(315,235),(322,227),(336,230),(344,237),(353,238),(359,244),(368,247)],C[4],.8,9,.4)
    page.plot([563,526,575],[172,209,221],color='black',lw=1.55)
    lens = page.add_patch(Circle((616.5,183.5),55,fc="white",ec="black",lw=1.7))
    # Magnified signal chains, node cluster and branching paths
    for i,(x,y,dx,dy,count,r) in enumerate([(586,163,16,-14,6,2.8),(602,150,26,-5,6,2.8),(615,225,24,-16,8,2.7),(597,201,7,-9,5,2.3)]):
        for t in np.linspace(0,1,count):
            xx=x+dx*t
            yy=y+dy*t-2*np.sin(np.pi*t)+rng.normal(0,.55)
            c = C[6 if i!=2 else 9]
            for size,light in [(1,-.17),(.86,.1),(.58,.48),(.24,.88)]:
                page.add_patch(Circle((xx,yy-(1-size)*1.6),size*r,fc=shade(c,light),ec='none'))
    for _ in range(25):
        t=rng.uniform(0,2*np.pi)
        d=rng.uniform(0,6.4)
        page.add_patch(Circle((577+d*np.cos(t),177+d*np.sin(t)),1.8,fc=shade(C[8],rng.uniform(-.25,.53)),ec=shade(C[8],-.3),lw=.24))
    for x,y,angle,c in [(618,172,40,C[7]),(625,176,8,C[7]),(659,174,65,shade(C[7],-.4))]:
        for j in range(3):
            page.add_patch(Ellipse((x,y-j*.75),(12 if x>650 else 18)-j*2,6-j*1.7,angle=angle,fc=shade(c,j*.21),ec="none"))
    for j in range(14):
        t=np.linspace(0,1,80)
        x,y,c=(633,177,C[7]) if j<5 else (600,197,C[9])
        theta=rng.uniform(-np.pi,np.pi) if j>=5 else .29+j*.22
        line,=page.plot(x+27*t*np.cos(theta)+3*np.sin(7*t),y+26*t*np.sin(theta)+2*np.sin(9*t+j),lw=.34,color=c)
        line.set_clip_path(lens)


def regression(left,xy,ticks,yt,yl,ends,spread):
    ax=fig.add_axes([left/W,(H-720.5)/H,200.5/W,242/H])
    ax.spines[['right','top']].set_visible(False)
    ax.set(xlim=(ticks[0],ticks[-1]),ylim=yl)
    ax.set_xticks(ticks,[f"{x:,}" for x in ticks])
    ax.set_yticks(yt,[f"{v:.1f}" for v in yt])
    ax.tick_params(length=4,width=.8,labelsize=13.7,pad=5.8)
    x,y=np.asarray(xy).T
    t=np.linspace(0,1,130)
    xs=x.min()+t*np.ptp(x)
    mid=ends[0]+t*(ends[1]-ends[0])
    delta=np.hypot(spread[0],spread[1]*(t-.51))
    ax.fill_between(xs,mid-delta,mid+delta,fc=C[0],alpha=.2,lw=0)
    ax.scatter(x,y,s=39,c=C[1],alpha=.54,lw=.5,edgecolors='white')
    ax.plot(xs,mid,c=C[0],lw=4.1,solid_capstyle="butt")


label(60,55,"c",38,weight="black",family="DejaVu Sans")
label(443,60,"自然环境中的系统群落",26)
scene()
for x,col,txt in [(49,"#999999","水体环境\n（低盐度）"),(433.5,"#b4b4b4","沉积环境\n（高盐度）")]:
    page.add_patch(Rectangle((x,365.8),376,442.5,fill=False,ec=col,lw=1.4))
    label(x+221,412,txt,25,linespacing=1.15)
for x in (84,455):
    label(x,599,"系统多样性指数",26,rotation=90)
    label(x+176,783,"可用资源数量",26)
regression(171.4,[(2620,5.68),(2702,4.39),(2784,4.72),(2917,4.01),(2943,3.77),(2937,3.34),(3073,3.81)],
           [2500,2800,3100],[3,4,5,6],(2.37,6.22),(5.21,3.34),(.37,1.47))
regression(552.9,[(2470,3.27),(2560,3.52),(2577,2.95),(2616,4.01),(2640,3.98),(2668,4.63),(2806,4.97),(2875,8.75),(2880,8.47),(2950,8.53),(2985,8.81),(2996,8.68),(2995,7.73),(3298,9.44),(3360,8.64),(3403,9.42),(3441,9.12),(3503,9.48),(3500,9.82),(3578,9.17),(3642,9.81),(3696,9.65),(3737,9.46),(3755,8.92),(3776,9.53),(3786,9.23),(3810,9.62),(3839,9.75),(3850,9.56),(3928,9.64)],
           [2400,3200,4000],[5,7.5,10],(2.58,11.65),(4.74,10.58),(.41,1.46))

# Vector strips keep the colour ramp editable in SVG.
for i in range(384):
    page.add_patch(Rectangle((46+2*i,861),2.1,108.5,fc=cmap(i/383),ec="none",zorder=0))
page.plot([429.5]*2,[862,970],color="#b0b0b0",lw=3,dashes=(4.6,4))
page.plot([46,813],[969.5]*2,color="black",lw=1.1)
for x,s in zip([234,429,624],["−0.003","0","0.003"]):
    page.plot([x,x],[970,979],color="black",lw=.8)
    label(x,1001,s,23)
for x in (164,779):
    page.plot([x]*2,[809,901],color="black",lw=2,dashes=(1,1.8))
for x,y in [(163,908),(335,912),(387,909),(386,921),(401,923),(426,922),(546,919),(579,908),(691,911),(714,925),(723,924),(777,916)]:
    page.add_patch(Circle((x,y),7.05,fc=(*to_rgb(C[1]),.94),ec="black",lw=1.25,zorder=3))
label(429,1048,"斜率（多样性指数与资源数量的关系）",25.8)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

