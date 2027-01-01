# -*- coding: utf-8 -*-
"""三期主成分分布与双指标映射。点位分布及指标强度均按图估读，用于版式示例。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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


def resolve_colors():
    base = ["#d3d3d3","#c3b2dd","#ae8fe6","#956dee","#744af6","#542ffa","#0000ff"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        base = ["#d3d3d3", list(get_palette("auto"))[0]]
    name = os.getenv("NMA_FIG_CMAP","").strip()
    return plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("score",base)


# 每组依次为样本量、两个方向的位置、离散度、相关系数。
groups = [
    [(205,229,135,14,13,.58),(370,260,141,19,16,.22),
     (255,295,133,17,17,.12),(70,319,135,10,12,.28),(30,289,182,18,14,.42)],
    [(126,211,336,8,21,.67),(175,226,365,8,12,.36),
     (170,250,359,15,15,.18),(156,281,359,15,11,-.24),
     (75,295,331,13,14,.65),(72,312,349,11,10,.25),
     (16,239,399,11,7,0),(18,230,308,7,11,0),(17,275,304,8,12,.55)],
    [(80,207,532,7,20,-.45),(105,205,561,6,8,.45),
     (99,225,575,13,6,.66),(99,258,587,14,6,.58),
     (74,290,593,10,6,.08),(80,292,559,15,15,-.32),
     (52,303,513,18,17,-.34),(57,248,535,19,22,.05)]
]
# 矩阵从上至下表示第二主成分从高到低，每对矩阵对应相同样本的两个指标。
maps = [
    [[[8,8,6,4,3,2,1,0],[9,8,6,4,3,1,0,0],[7,8,7,5,4,2,0,0],[6,6,5,4,3,2,1,0],[4,4,3,3,2,2,1,0]],
     [[9,9,8,6,4,2,2,0],[9,9,8,5,4,2,1,0],[9,8,6,5,3,2,1,0],[7,7,5,3,3,1,0,0],[5,4,3,2,1,0,0,0]]],
    [[[6,8,7,6,4,1,0,0],[5,6,5,7,6,2,1,0],[6,6,5,5,6,3,2,0],[5,5,5,4,5,3,2,0],[3,3,2,2,1,1,0,0]],
     [[8,5,7,6,3,2,0,0],[9,4,4,5,4,2,1,0],[8,6,6,6,5,3,2,0],[7,6,5,4,4,3,1,0],[4,3,3,2,1,0,0,0]]],
    [[[7,5,4,7,6,1,0,0],[7,4,5,6,4,2,0,0],[7,6,5,6,4,2,0,0],[8,6,6,5,3,1,0,0],[6,5,4,3,2,1,0,0]],
     [[6,4,3,3,2,1,0,0],[8,5,4,4,3,2,1,0],[8,5,4,3,3,2,1,0],[8,6,5,4,3,2,1,0],[6,4,3,3,2,1,0,0]]]
]
tops = [74,271,464]
bottoms = [225,421,614.5]
bounds = [(192,342,84,215),(190,338,279,410),(190,340,477,606)]
extremes = [[(240,84),(278,85),(193,126),(298,215),(342,207),(315,214),(210,98)],
            [(230,280),(260,286),(194,298),(190,333),(265,408),(239,410),(337,350)],
            [(201,479),(255,484),(298,477),(340,491),(190,551),(299,606)]]
rng = np.random.default_rng(8602)


def samples(i):
    pieces = []
    xmin,xmax,ymin,ymax = bounds[i]
    for n,x,y,s,t,r in groups[i]:
        z,w = rng.normal(size=(2,n*3))
        a,b = x+s*z,y+t*(r*z+np.sqrt(1-r*r)*w)
        valid = (a>xmin)&(a<xmax)&(b>ymin)&(b<ymax)&(z*z+w*w<5.5)
        if i == 0:
            valid &= (b<.85*(a-195)+136)&(b>109-.18*(a-195))
        if i == 2:
            valid &= b<579+.31*(a-205)
        pieces.append(np.column_stack([a[valid],b[valid]])[:n])
    data = np.vstack([*pieces,extremes[i]])
    rng.shuffle(data)
    return data.T


def intensity(i,j,x,y):
    m = np.array(maps[i][j])
    u = np.clip((x-195)/20,0,6.999)
    v = np.clip((y-tops[i]-12)/32,0,3.999)
    k,l = u.astype(int),v.astype(int)
    p,q = u-k,v-l
    score = ((1-q)*((1-p)*m[l,k]+p*m[l,k+1])+q*((1-p)*m[l+1,k]+p*m[l+1,k+1]))
    return np.clip((score+rng.normal(0,2.15,len(x)))/9,0,1)


fig = plt.figure(figsize=(7.59,6.9))
ax = fig.add_axes([0,0,1,1],xlim=(0,759),ylim=(690,0))
ax.set_axis_off()
cmap = resolve_colors()


def label(x,y,s,size=19,**opts):
    ax.text(x,y,s,fontsize=.72*size,ha="center",va="center",**opts)


def line(x,y,X,Y,col="black"):
    ax.plot([x,X],[y,Y],color=col,lw=.93,solid_capstyle="butt",zorder=3)


label(56,47,"m",31,fontweight="black",fontfamily="DejaVu Sans")
label(266,52,"指标 01")
label(587,52,"指标 02")
label(378,82,r"$\log_2$（标准值+1）",17)
scales = [[(353,115,121,29,[3,2,1]),(665,115,116,16.5,[3,2.5,2,1.5,1])],
          [(350,311,331,22,[2,1.5,1]),(663,311,317,16.8,[3,2.5,2,1.5,1])],
          [(350,504,525,19.7,[2,1.5,1,.5]),(663,504,509,19,[2.5,2,1.5,1,.5])]]
for i,(top,bottom) in enumerate(zip(tops,bottoms)):
    x,y = samples(i)
    label(83,top+74,f"{48+24*i} 小时")
    for j,left in enumerate([181,506.5]):
        right = [[352,673],[349,662],[349,675]][i][j]
        xticks = [[np.arange(188.7,329,27.65),[526,550,577.5,605,633,656]],
                  [np.arange(220.6,343,40.1),np.arange(534,656,40.1)],
                  [np.arange(210.4,344,43.5),np.arange(523.7,656,43.5)]][i][j]
        ax.scatter(x+313*j,y,c=intensity(i,j,x,y),vmin=0,vmax=1,cmap=cmap,
                   s=(6*.72)**2,linewidths=0)
        line(left,top,left,bottom)
        line(left-(13 if (i,j)==(1,1) else 0),bottom,right,bottom)
        for z in xticks:
            line(z,bottom,z,bottom+6)
        for z in [np.arange(101.7,224,40.15),np.arange(272,406,26.25),np.arange(490.5,590,32.5)][i]:
            line(left-5.7,z,left,z)
        label((left+right)/2,bottom+22,"主成分1",17)
        label(left-22,top+75,"主成分2",17,rotation=90)
        a,b,t,step,values = scales[i][j]
        ax.pcolormesh([a,a+16.3],np.linspace(b,b+80.5,161),np.linspace(1,0,160)[:,None],
                      cmap=cmap,shading="flat",edgecolors="none")
        for k,num in enumerate(values):
            yy = t+k*step
            line(a,yy,a+3,yy,"white")
            line(a+13.3,yy,a+16.3,yy,"white")
            label(a+(30 if not i and not j else 40),yy,str(num) if not i and not j else f"{num:.1f}",
                  18.3 if len(values)<5 else 16)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
