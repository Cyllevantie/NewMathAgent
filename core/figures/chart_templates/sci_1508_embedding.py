# -*- coding: utf-8 -*-
"""四种编码共享同一组模拟降维坐标。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path as Polygon
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrow, Rectangle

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

# 每组采用手工估计的轮廓、样本量和边缘离散程度。细长分支单独采样。
regions = [
(0,25,1.4, [105,193,117,201,125,201,112,213,111,204,105,199]),
(1,65,2, [118,202,143,194,160,205,156,214,139,201]),
(2,107,1.3,[145,180,154,182,170,189,190,204,180,204,163,196,147,186]),
(3,99,2,[151,201,163,204,174,216,182,207,171,241,164,231,171,223,156,221]),
(4,90,2.2,[181,196,193,203,184,216,196,229,183,223,178,218]),
(5,70,2.7,[190,203,211,188,213,199,202,198,193,211]),
(6,89,2.4,[200,226,216,221,206,237,215,245,203,251,198,241]),
(6,88,2.4,[207,227,226,198,232,192,224,205,218,220,244,196,249,203,232,213]),
(7,88,2.5,[217,234,233,227,247,244,246,252,217,242]),
(7,101,2.6,[202,252,202,265,235,271,257,281,238,277,242,296,226,289,204,275]),
(8,110,2.7,[213,169,227,154,230,161,221,173,240,181,230,185,229,196,220,179]),
(8,460,3.4,[237,170,254,142,277,136,282,144,276,158,272,183,266,190,281,200,253,191,241,179,249,171]),
(9,70,2,[129,291,144,294,160,281,150,319,144,300,127,302]),
(10,296,1.9,[150,327,161,340,177,337,184,349,171,358,196,376,187,384,170,376,153,351]),
(11,870,2.7,[196,346,205,316,217,326,218,338,252,318,260,309,253,358,246,373,226,370,215,388,196,386,184,376]),
(12,126,3,[254,293,273,274,280,304,266,313,251,318]),
(13,1290,3.8,[286,237,291,219,307,217,320,232,342,247,359,257,341,263,335,288,319,302,293,306,266,302,277,281,292,251]),
(14,367,2.9,[300,215,317,191,328,165,334,169,337,188,324,219,316,211,309,224]),
(15,201,1.8,[348,254,379,239,388,224,383,253,372,269,364,270,366,262]),
(16,20,1.2,[140,218,144,220,142,226,139,223]),
(9,18,1,[322,160,330,162,332,168,324,165])
]

rng = np.random.default_rng(9059)
def cloud():
    clusters = []
    for label,n,jitter,vertices in regions:
        v = np.array(vertices).reshape(-1,2)
        outline = Polygon(v)
        pts = []
        while len(pts) < n:
            p = rng.uniform(v.min(0), v.max(0), (4*n,2))
            pts.extend(p[outline.contains_points(p)])
        coords = np.array(pts[:n]) + rng.normal(size=(n,2))*jitter
        clusters.append(np.column_stack([coords,np.full(n,label)]))
    a = np.vstack(clusters)
    rng.shuffle(a)
    return a[:,0], a[:,1], a[:,2].astype(int)

def colors():
    cats = "#56585b #89a68a #39784a #32471b #3b5595 #f3b481 #b54d43 #c9cbca #f49436 #e4db33 #394a1c #68a370 #a08362 #ed3289 #8b357f #2b4798 #768644".split()
    time = ["#ef6451","#13ac54","#668ecb"]
    warm = "#f2e0d1 #f3baa0 #ec9474 #e7715c #e84747 #cb2e50 #a61658 #790f50 #4c0e44 #2b0535 #140b2a #030721".split()
    cool = "#cbcdcd #b4a8c8 #a393ba #887aac #7066a1 #6161a1 #5660a5 #425fa9".split()
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        cats = [pal[i%len(pal)] for i in range(len(cats))]
        time = cats[:3]
        warm, cool = pal, pal[::-1]
    name = os.getenv("NMA_FIG_CMAP","").strip()
    cmaps = [plt.get_cmap(name) if name else LinearSegmentedColormap.from_list(key,c) for key,c in zip(("score","response"),(warm,cool))]
    return np.array(cats),np.array(time),*cmaps

fig = plt.figure(figsize=(8.16,9.83),dpi=100)
ax = fig.add_axes([0,0,1,1],xlim=(0,816),ylim=(983,0))
ax.axis("off")
ink = "#231f20"
def label(x,y,s,size=26,angle=0,bold=False):
    ax.text(x,y,s,color=ink,fontsize=size*.72,ha="center",va="center",
            rotation=angle,fontweight="bold" if bold else "normal")

def bar(left,y,width,cmap,values,positions):
    for i in range(256):
        ax.add_patch(Rectangle((left+i*width/256,y),width/256+.15,49,
                               facecolor=cmap(i/255),edgecolor="none"))
    for x,v in zip(positions,values):
        ax.plot([x,x],[y+39,y+49],color="white",lw=.58)
        label(x,y+68,v,22)

x,y,g = cloud()
cats,times,warm,cool = colors()
# 在相邻簇的边界混入少量周边类别。
from scipy.spatial import cKDTree
near = cKDTree(np.c_[x,y]).query(np.c_[x,y]+rng.normal(0,10,(len(x),2)))[1]
group = np.where(rng.random(len(g))<.34,g[near],g)
stage = np.select([np.isin(group,[0,1]),np.isin(group,[2,3,4,16])],[0,1],2)
ax.scatter(x,y,c=cats[group],s=20,alpha=.30,lw=0)
ax.scatter(x+380,y,c=times[stage],s=20,alpha=.25,lw=0)
score = np.clip(rng.normal(.147,.074,len(g))+.05*np.isin(g,[8,9,14]),0,1)
response = np.zeros(len(g))
for px,py,intensity in [(148,183,.78),(138,205,.34),(141,222,.96),(131,289,.91),(196,228,.5),(206,262,.5),(209,258,.92),(340,266,.88)]:
    hit = np.argsort((x-px)**2+(y-py)**2)[:(6 if py==222 else 1)]
    response[hit]=intensity*rng.uniform(.74,1,len(hit))
    score[hit]=intensity if py==222 else .37
idx = np.argsort(response,kind="stable")
for xx,yy,c in [(.922*x+20,.963*y+390,warm(score)),(.918*x+401,.963*y+391,cool(response))]:
    ax.scatter(xx[idx],yy[idx],s=14.7,c=c[idx],lw=0,alpha=.60)
for left in (119,498):
    ax.add_patch(FancyArrow(left,640,29,-27,width=2.35,length_includes_head=True,
                            head_width=8,head_length=13,shape="full",overhang=.34,lw=0,color=ink))
label(76,50,"g",36,bold=True)
label(47,462,"i",36,bold=True)
label(226,80,"系统子类型")
label(503,80,"时间点")
for px,py,t in [(459,177,3),(545,148,5),(704,341,7)]:
    label(px,py,f"第{t}天")
for px,py in [(76,264),(454,264),(76,642),(454,642)]:
    label(px,py,"降维轴 2",25,90)
for px,py in [(250,419),(628,419),(250,804),(620,803)]:
    label(px,py,"降维轴 1",25)
label(266,485,"辅助模块信号富集程度",25)
label(590,485,"指标八，31 个样本",24)
label(233,840,"模块得分")
label(605,837,"标准化信号强度")
bar(108,862,250,warm,["0.2","0.4","0.8"],[140,245,351])
bar(481,861,253,cool,[1,2,3],[560,639,718])
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

