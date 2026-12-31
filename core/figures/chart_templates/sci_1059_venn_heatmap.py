# -*- coding: utf-8 -*-
"""三次重复测量及其共有项。散点按图示分布模拟，统计标注按原图转录。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
from matplotlib.collections import LineCollection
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
    base = ["#409d32", "#2d70a1", "#822ca4", "#f1541c", "#f3b93d", "#cc52ab", "#000000", "#d0a8d4", "#fcf5b4", "#aacdab"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in (0,1,2,3,4,5,1,0,1,2)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(base)))
    return base

c = colors()
fig = plt.figure(figsize=(529/72,545/72))
ax = fig.add_axes([0,0,1,1], xlim=(0,529), ylim=(545,0))
ax.set_axis_off()

def label(x,y,t,size=20,rot=0):
    ax.text(x,y,t,ha="center",va="center",fontsize=size,rotation=rot,
            fontfamily=None if any('\u4e00' <= a <= '\u9fff' for a in t) else "Arial",zorder=8)

def panel(k,left,top,bottom,x0,y0,dx,dy,slope,intercept,r2,formula):
    right = (293.6,293.6,470.9)[k]
    ax.add_patch(Rectangle((left,top),right-left,bottom-top,fill=False,lw=1.12,ec="#171a12",zorder=6))
    ticks=[]
    for n in range(-1,4):
        for i in range(1,10):
            v = n+np.log10(i)
            x,y = x0+v*dx,y0-v*dy
            length=5 if i==1 else 2.5
            if k!=0 and left<x<right:
                ticks.append([(x,bottom),(x,bottom+length)])
                if i==1:
                    offset = -8 if k==1 and n==3 else 9 if k==2 and n==0 else 1
                    label(x+offset,bottom+22,rf"$\mathsf{{10}}^{{\mathsf{{{n}}}}}$",20)
            if k!=2 and top<y<bottom:
                ticks.append([(left,y),(left-length,y)])
                if i==1:
                    label(87,y,rf"$\mathsf{{10}}^{{\mathsf{{{n}}}}}$",20)
    ax.add_collection(LineCollection(ticks,colors="black",linewidths=.9))
    rng=np.random.default_rng(8585+k)
    # 以对数单位模拟中心密集、低端离散的重复测量值
    values = np.clip(rng.normal([1.99,1.97,1.91][k],.315,513),.97,2.95)
    values[:32] = np.linspace(.92,2.95,32)
    spread = [.116,.083,.106][k] * np.clip(1.9-.5*values,.5,1.5)
    response = slope*values+intercept+rng.normal(size=len(values))*spread
    response[:32] += rng.normal(0,.165,32)
    values[:4] = [.92,1.00,1.15,2.96]
    response[:4] = [[1.06,.75,.84,3.19],[.84,.96,1.15,3.07],[.95,1.10,.86,3.09]][k]
    if k==2:
        values[:7]=[.74,.96,1.20,3.22,3.02,2.81,2.72]
        response[:7]=[.94,.85,1.22,3.09,2.96,2.7,2.29]
    ax.scatter(x0+values*dx,y0-response*dy,s=23.5,c=[c[6]],alpha=.62,linewidths=0,zorder=3)
    a=np.array([1.49,2.51])
    ax.plot(x0+dx*a,y0-dy*(a*slope+intercept),color=c[6],lw=1.15,zorder=4)
    for j in range(2):
        m=((171,172),(173,143),(174,146))[k][j]
        v=np.clip(rng.normal(1.81,.41,m),.64,2.87)
        v[:5] = [[.14,.46,.8,2.65,3.55],[.31,.72,1.21,2.82,3.02],[.83,1.12,1.51,2.81,2.93]][k] if j==0 else [.31,.72,.82,1.22,2.98 if k!=2 else 3.65]
        if k==0 and j==0:
            v[5:8]=[.32,3.20,2.88]
        xx,yy = (np.full(m,x0),y0-v*dy) if j==0 else (x0+v*dx,np.full(m,y0))
        ax.scatter(xx,yy,s=23.3,color=c[2*k+j],alpha=.6,linewidths=0,zorder=2)
    label(left+68,top+20,r"$\mathit{r}^{2}$ = "+r2,20.5)
    label(left+95,bottom-(26 if k==0 else 24),formula,18.3)

panel(0,115.4,77.1,258.8,122.6,251,53.8,45.8,1.202,-.344,"0.854",r"$\mathit{y}$ = 1.202$\mathit{x}$ − 0.344")
panel(1,115.4,258.8,440.7,122.6,432,53.8,53.4,1.110,-.166,"0.926",r"$\mathit{y}$ = 1.110$\mathit{x}$ − 0.166")
panel(2,293.6,258.8,440.7,300.8,431.4,44.3,53.4,.817,.361,"0.882",r"$\mathit{y}$ = 0.817$\mathit{x}$ + 0.361")

# 各圆的两两交集由裁剪计算，三重交集保留独立着色。
disks = [((379,155.4),61.6),((405.4,155.4),67.4),((390.8,175.1),64.5)]
circles=[]
for (center,r),color in zip(disks,c[7:]):
    disk=Circle(center,r,fc=color,ec="none")
    ax.add_patch(disk)
    circles.append(disk)
custom = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS") or os.environ.get("NMA_FIG_CMAP"))
for i,j,tint in [(0,1,"#fbe2bb"),(0,2,"#b8bdb9"),(1,2,"#e6f2b1")]:
    mix=Circle(*disks[i],fc=tint if not custom else c[7+i],alpha=.5 if custom else 1,ec="none")
    ax.add_patch(mix)
    mix.set_clip_path(circles[j])
# 三重交集等于以公共内部点为中心的逐角度最小半径。
theta=np.linspace(0,np.pi*2,450)
u=np.column_stack((np.cos(theta),np.sin(theta)))
origin=np.array([386,160])
radii=[]
for center,r in disks:
    d=np.subtract(center,origin)
    projection=u@d
    radii.append(projection+np.sqrt(projection**2+r*r-d@d))
ax.fill(*(origin+np.min(radii,axis=0)[:,None]*u).T,color=c[4] if custom else "#d4d2b1",lw=0)
for x,y,t in [(328,137,"80"),(379,104,"63"),(451,126,"169"),(332,190,"61"),(386,160,"513"),(434,208,"109"),(379,226,"102")]:
    label(x,y,t)
for x,y,n in [(325,101,1),(462,101,2),(388,245,3),(202,494,1),(382,494,2)]:
    label(x,y,f"重复 {n}",18.5)
label(48,167,"重复 2",18.5,90)
label(48,351,"重复 3",18.5,90)
label(298,48,"指标（≥2 个单元）",18.5)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

