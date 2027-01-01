# -*- coding: utf-8 -*-
"""抽象样本与地形指标对照，使用可复现的合成数据。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, FancyArrowPatch
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap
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

rng = np.random.default_rng(8861)
W, H = 1009, 388
fig = plt.figure(figsize=((W+32)/100, H/100))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0,W), ylim=(H,0))
ax.axis("off")
base = ["#ba913d","#fceab8","#fbd3b4","#d34a43","#8f2558","#db9e24","#fff5de"]
if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    base = [pal[i%len(pal)] for i in range(len(base))]
gold, yellow, peach, red, magenta, ochre, cream = base
cmap = LinearSegmentedColormap.from_list("height", ["#fffcc3","#ffc638","#f47320","#b02c69","#110e30"])
terrain = LinearSegmentedColormap.from_list("surface", ["#fff1c9","#ffb542","#d96205","#7d390e"])
if os.getenv("NMA_FIG_CMAP"):
    terrain = cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    gold = cmap(.58)
ink = "#121212"

def label(x,y,s,size=12,bold=False,color=ink,angle=0):
    ax.text(x,y,s,ha="center",va="center",rotation=angle,fontsize=size*.72,
            color=color,weight="bold" if bold else "normal",zorder=8)

def box(x,y,w,h,c="white",edge=ink):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=edge,lw=.76))

def line(x,y,c=ink,lw=.65,style="-",**kw):
    ax.plot(x,y,color=c,lw=lw,ls=style,**kw)

def arrow(x,y,X,Y,c=ink,rad=0):
    ax.add_patch(FancyArrowPatch((x,y),(X,Y),shrinkA=0,shrinkB=0,
        connectionstyle=f"arc3,rad={rad}",arrowstyle="->",mutation_scale=6,
        lw=.7,color=c,zorder=4))

for x,y,w,h,r,g in [(10,30,236,349,19,136),(260,198,487,182,15,191),(762,30,236,349,19,178)]:
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",fc="white",ec=ink,lw=.76))
    box(x+(w-g)/2,y-3,g,6,"white","none")
for x,t,b in [(128,"a. 实测样本","数据采集"),(354,"b. 常规评分预测","基准对照"),(600,"d. 加入地形特征的","扩展基准对照"),(880,"e. 结合地形特征","分析模型表现")]:
    label(x,22,t,15,True)
    label(x,42,b,15,True)
label(504,198,"c. 图结构分析框架",15,True)

# 三类抽象信号
t = np.linspace(0,1,400)
for i,(x,y) in enumerate([(51,85),(124,86),(198,90)]):
    if i==0:
        u=x+21*np.sin(7*t)+5*np.cos(43*t)
        v=y-24*np.cos(5*t)+4*np.sin(47*t)
    if i==1:
        u=x+15*np.cos(21*t)+11*np.cos(128*t)
        v=y+11*np.sin(21*t)+8*np.sin(123*t)-.31*(u-x)
    if i==2:
        u=x+57*(t-.5)
        v=y+20*(t-.5)+8*np.sin(t*21)
        line(u,2*y-v+40*(t-.5),ochre,1.2)
    line(u,v,ochre,1.4,alpha=.51+.17*i)
    label(x,123,f"信号{i+1}")
ax.scatter(rng.normal(32,5,100),rng.normal(161,3,100),s=3,c=gold,alpha=.17)
box(72,139,158,88,cream,"none")
for k,(s,q) in enumerate([("样本 001","0.8823"),("样本 002","0.7458"),("样本 003","0.8246"),("…",""),("样本 100","0.8332")]):
    label(111,150+k*15.5,s,12.5,color=red if k==0 else ink)
    if q: label(200,150+k*15.5,q,12.5,color=red if k==0 else ink)
arrow(51,132,71,184,rad=.2)
label(154,239,"这片地形的表面",12.5)
label(119,256,"崎岖",12.5,color=red)
label(151,256,"还是",12.5)
label(187,256,"平滑？",12.5,color=magenta)
arrow(127,267,117,293,red,-.18)
arrow(166,267,170,306,magenta,.12)

def surface(x,y,w,h,rough):
    a,b=np.meshgrid(np.linspace(-1,1,26),np.linspace(-1,1,26))
    z=np.exp(-9*(a+.25)**2-7*(b+.22)**2)+.55*np.exp(-14*(a-.52)**2-7*(b+.12)**2)
    if rough: z+=rng.uniform(0,.27,z.shape)
    X=x+w*(a-b)/4
    Y=y+10*(a+b)-h*z
    faces=[]
    colors=[]
    for d in range(49):
        for i in range(max(0,d-24),min(24,d)+1):
            j=d-i
            q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            for f in (q[:3],q[2:]+q[:1]):
                faces.append([(X[p],Y[p]) for p in f])
                colors.append(terrain(.84*np.mean([z[p] for p in f])))
    ax.add_collection(PolyCollection(faces,facecolors=colors,edgecolors="#694929",linewidths=.18))
surface(83,325,134,44,True)
surface(184,355,113,38,False)

def table(x,extended):
    w=229 if extended else 147
    for y in (80,137):
        box(x,y,w,18,"#f2f2f2","none")
    if extended: box(x+147,60,82,114,peach+"88" if isinstance(peach,str) and len(peach)==7 else peach,"none")
    for y in (60,80,155,173): line([x,x+w],[y,y],lw=.5)
    rows=[["","模型1","模型2","特征1","…"],["任务1","0.328","0.462","0.756","…"],
          ["任务2","0.459","0.515","0.622","…"],["","…","","","…"],
          ["任务末","0.769","0.714","0.324","…"],["平均","0.603","0.578","-","-"]]
    for k,(y,row) in enumerate(zip([70,90,109,127,145,164],rows)):
        for j,(dx,s) in enumerate(zip([20,70,122,176,217] if extended else [20,70,122],row)):
            if s: label(x+dx,y,s,11.3,(k in (1,2) and j>=2 and j<4) or (k>=4 and j==1))
table(282,False)
table(485,True)
for x,X in [(440,475),(721,757),(395,420),(567,583)]:
    y=120 if x in (440,721) else 308 if x==395 else 276
    arrow(x,y,X,y)
arrow(674,220,674,182)
for end,X in [(117,282),(228,284)]:
    t=np.linspace(0,1,80)
    x=230+(X-230)*(3*t-6*t**2+4*t**3)
    y=183+(end-183)*(3*t**2-2*t**3)
    line(x[:-3],y[:-3])
    arrow(x[-4],y[-4],X,end)
for k,(y,s) in enumerate(zip([219,243,267,290],["数据校验","标准化","数据整理","邻域构建"])):
    h=35 if k==3 else 18
    box(284,y,112,h,yellow)
    label(340,y+h/2,s,12.7)
for y,s in zip([228,252,277,301],["5 项粗糙度特征","9 项交互特征","5 项可达性特征","1 项中性特征"]):
    box(598,y,138,18,peach)
    label(667,y+9,s,12.4)
line([595,589,589,595],[237,237,315,315])
pts=[]
for n,r in [(16,56),(13,40),(9,25),(5,11)]:
    a=np.arange(n)*2*np.pi/n+r
    pts.extend(np.c_[488+r*np.cos(a),271+r*np.sin(a)]+rng.normal(0,2,(n,2)))
pts=np.array(pts)
for i,p in enumerate(pts):
    ds=np.linalg.norm(pts-p,axis=1)
    for j in np.argsort(ds)[1:8]:
        if j>i: line(*np.stack([p,pts[j]]).T,"#bdbdbd",.5,alpha=.86)
ax.scatter(*pts.T,c=np.clip(rng.normal(.39,.16,len(pts)),.19,.8),cmap=cmap,vmin=0,vmax=1,s=42,edgecolors="white",lw=.35,zorder=4)
for i in range(10): box(555,235+i*7.7,6,7.8,cmap(1-i/9),"none")
label(558,323,"评分",11)
for x,s,t in [(340,"(1) 数据","预处理"),(490,"(2) 评分地形","转换为图结构"),(666,"(3) 综合","地形特征")]:
    label(x,345,s,14.5)
    label(x,364,t,14.5)

for top in (True,False):
    y=176 if top else 339
    line([814,814,965],[y-111,y,y])
    label(889,y+19,"地形特征",14)
    label(788,y-55,"模型表现" if top else "表现差值",14,angle=90)
    u=np.linspace(0,1,100)
    if top:
        v=80+106*u
        t=np.sort(rng.beta(1.8,2.2,105))
        z=np.clip(92-109*t**1.65+rng.normal(0,4+13*t),8,84)
    else:
        v=289-21*u
        t=np.r_[rng.beta(2,6,64),rng.uniform(.1,1,12)]
        z=289-21*t+rng.normal(0,14,len(t))
        line([814,965],[283,283],lw=.56)
        label(806,283,"0",13)
        label(854,235,"模型1 胜出",11.5)
        label(854,328,"模型2 胜出",11.5)
    if top:
        z=176-z
    for sign in [0,1,-1]:
        curve=v+sign*(5+23*(u-.36)**2)
        m=curve<y
        line(814+149*u[m],curve[m],ink if not sign else "#846b45",.68,"--" if sign else "-")
    ax.scatter(814+149*t,z,s=17,facecolors=gold,edgecolors=ink,lw=.52)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.1,facecolor="#FFFFFF")
plt.close(fig)

