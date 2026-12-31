# -*- coding: utf-8 -*-
"""双指标信号分布。峰位、宽度和权重均按示意图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon
from scipy.ndimage import gaussian_filter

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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        return list(get_palette("auto"))[:2]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.12, .8])
    return ["#848589", "#ff0000"]

# 峰中心、长短轴标准差、倾角及相对高度，按左上角起算。
peaks = [
    [(118,199,18,10,-50,1), (119,171,21,9,-78,.36),
     (132,188,16,10,-48,.20), (194,207,20,12,-6,.78),
     (203,190,20,10,-64,.32), (231,215,12,11,10,.24),
     (242,196,24,10,-85,.095), (267,101,26,9,-46,.155),
     (235,119,37,15,-37,.025), (249,142,27,11,-62,.032),
     (158,151,39,19,-24,.013)],
    [(115,207,26,11,-49,1), (127,163,26,14,-78,.53),
     (101,228,26,9,-48,.15), (190,207,19,12,-5,.74),
     (200,224,12,10,-5,.26), (235,217,11,13,1,.067),
     (211,179,21,10,-81,.10), (182,161,34,12,-48,.035),
     (210,114,33,16,0,.014), (74,252,17,8,-43,.009),
     (0,302,5,4,-15,.037)]
]

def field(i):
    x,y = np.meshgrid(np.arange(351),np.arange(351))
    rng = np.random.default_rng(8726+i)
    def noise(scale):
        a = gaussian_filter(rng.normal(size=x.shape),scale)
        return a/a.std()
    x = x + .63*noise(5) + .22*noise(1.2)
    y = y + .73*noise(5) + .24*noise(1.1)
    z = np.zeros_like(x)
    for cx,cy,a,b,angle,w in peaks[i]:
        c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
        u,v = x-cx,y-cy
        z += w*np.exp(-.5*(((u*c+v*s)/a)**2 + ((v*c-u*s)/b)**2))
    return z

fig = plt.figure(figsize=(12.76,6.73),dpi=100)
ax = fig.add_axes([0,0,1,1],xlim=(0,1276),ylim=(673,0))
ax.set_axis_off()

def line(x,y,lw=3.5):
    ax.plot(x,y,color="black",lw=lw*.72,solid_capstyle="butt",zorder=4)

def label(x,y,text,size,**kw):
    ax.text(x,y,text,ha="center",va="center",fontsize=size*.72,zorder=6,**kw)

def tick_label(x,y,base,exp):
    label(x,y,base,51,fontfamily="Arial")
    label(x+len(base)*14+8,y-10,exp,30,fontfamily="Arial")

for i,(left,color) in enumerate(zip([349,806],colors())):
    z = field(i)
    low = .006 if not i else .004
    levels = np.linspace(low**.38, (z.max()*.99)**.38, [40,37][i])**(1/.38)
    ax.contour(left+np.arange(351),140+np.arange(351),z,
               levels=levels, colors=[color], linewidths=1.12,zorder=1)
    line([left,left+350,left+350,left,left],[140,140,490,490,140],5.5)
    line([left+226,left+226,left+350],[140,301,301])
    for pos in [74,175,271,345]:
        line([left+pos]*2,[490,510])
    for pos in [6,14,25,87,93,99,105,111,116,121,125,129,132,138,144,149,154,161,167,207,224,238,246,253,259,265,296,307,318,323,329,335,340]:
        line([left+pos]*2,[490,504 if pos in (6,99,154,246,323) else 499])
    for pos in [143,204,283,332,345,395,474]:
        line([left-18,left],[pos,pos])
    for pos in [160,166,172,184,219,225,239,246,256,290,295,301,307,313,318,326,337,340,342,351,357,364,369,374,385,390,422,436,443,449,455,466]:
        line([left-(13 if pos in (160,225,307,374,455) else 8),left],[pos,pos])
    label(left+139,537,"0",51,fontfamily="Arial")
    tick_label(left+295,537,"10","5")
    for h,e in [(210,"5"),(289,"4"),(468,"5")]:
        tick_label(left-76,h-2*i,"10",e)
    label(left-62,339-2*i,"0",51,fontfamily="Arial")
    label(left-116,470-2*i,"-",51,fontfamily="Arial")
    label(left+155+i*29,101,["常规组","增强组（工况一）"][i],54)
    label(left+150,171,"指标甲",50)
    label(left+247,160,"高",29)
    label(left+127,240,"指标乙",50)
    label(left+213,232,"+",33,fontfamily="Arial")

label(77,79,"M",63,fontfamily="Arial",weight="bold")
label(191,310,"指标乙信号强度",54,rotation=90)
label(758,599,"指标甲归一化信号强度",57)
line([198,198,407],[542,602,602])
for points in [[(198,522),(183,559),(198,551),(213,559)],[(430,602),(393,587),(401,602),(393,617)]]:
    ax.add_patch(Polygon(points,color="black",lw=0))

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

