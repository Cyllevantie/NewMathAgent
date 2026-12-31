# -*- coding: utf-8 -*-
"""两种工况的指标比较。点位及标注据图估读，密度云为形态模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter
from matplotlib.patches import FancyArrow

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus": False, "svg.fonttype":"none", "mathtext.fontset":"stix"})
W,H = 2164,1158
fig = plt.figure(figsize=(W/120,H/120))
canvas = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
canvas.axis("off")
colors = ['#3935ff','#df3000']
cmap = plt.get_cmap(os.getenv('NMA_FIG_CMAP') or 'jet')
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i % len(pal)] for i in range(2)]
elif os.getenv("NMA_FIG_CMAP"):
    colors = [cmap(.22), cmap(.87)]

def label(x,y,s,size=26,**opts):
    canvas.text(x,y,s,fontsize=size*.6,ha='center',va='center',**opts)

def line(x,y,u,v,width=1.3,c='black',z=2):
    canvas.plot([x,u],[y,v],color=c,lw=width*.6,solid_capstyle='butt',zorder=z)

for x,y,t in [(12,18,'a'),(888,17,'b'),(1364,18,'c'),(13,656,'d'),(1015,650,'e')]:
    label(x,y,t,38,weight='black',family='DejaVu Sans')

# 坐标、纵轴步长、标题、统计标注与两组观测点（横向错位、读数）
panels = [
 (95,390,91,3,"正向调节组","正向信号占基准组总量的比例（%）",18,"< 0.0001",112,
 [(176,361,18,[(-27,9.3),(0,8.76),(27,9.01),(0,6.64),(-27,5.03),(0,5.35),(27,5.29)]),
 (303,224,13,[(-13,14.26),(14,13.8),(-13,13.35),(14,12.85),(0,12.25),(0,11.22),(0,10.45)])]),
 (547,857,71,10,"指标乙阴性\n正向调节组","指标乙阴性样本占正向调节组总量的比例（%）",460,"= 0.0191",123,
 [(633,318,30,[(0,43.35),(0,35.9),(0,33.55),(0,30.4),(-14,19.2),(14,17.9),(-14,16.1)]),
 (766,224,17,[(0,48.55),(0,45.9),(-14,40.65),(14,40.55),(-14,37.2),(14,35.9),(0,32.5)])]),
 (1008,1318,71,2,"调节亚组","指标丙阳性样本占\n正向调节组的比例（%）",918,"< 0.0001",117,
 [(1093,464,6,[(0,2.37),(-27,2.18),(27,2.08),(0,2),(-14,1.59),(14,1.57),(0,1.11)]),
 (1223,230,25,[(0,10.97),(0,8.67),(0,8.21),(-13,7.47),(14,7.52),(0,6.84),(0,5.52)])]),
 (1450,1761,82,5,"反向调节组","指标丁阳性样本占反向组总量的比例（%）",1374,"= 0.3541",156,
 [(1537,438,43,[(0,19.35),(13,4.85),(-14,4.4),(13,3.2),(-14,2.55),(13,1.73),(-14,1.25)]),
 (1666,481,8,[(0,5.05),(-14,3.53),(13,3.65),(-27,2.54),(0,2.43),(27,2.49),(0,1.21)])]),
 (1899,2164,140,20,"指标戊阳性\n反向调节组","指标戊阳性样本占指标丁\n阳性反向组的比例（%）",1796,"= 0.001",140,
 [(1976,300,40,[(-12,84.5),(12,82.9),(0,78.6),(-12,57.5),(12,58.4),(0,46.3),(0,8.1)]),
 (2089,480,11,[(0,25),(0,21.9),(-24,13.6),(0,12.2),(24,12.9),(0,7.55),(0,3.5)])])
]
for i,(left,right,top,step,title,ylab,lx,p,bar,groups) in enumerate(panels):
    n = 6 if i<3 else 5
    unit = (535-top)/(step*n)
    label((left+right)/2,39 if '\n' in title else 23,title)
    label(lx,(535+top)/2,ylab,25,rotation=90)
    line(left,top,left,535)
    line(left,535,right,535)
    for j in range(n+1):
        y = 535-j*step*unit
        line(left-14,y,left,y)
        label(left-34 if i!=4 else left-43,y,str(j*step),23,family='DejaVu Sans')
    mid = sum(g[0] for g in groups)/2 - (24 if i==2 else 0)
    label(mid,bar-22,'$P$ '+p,26,family='DejaVu Sans')
    line(mid-73,bar,mid+73,bar)
    for (x,avg,err,pts),color,name in zip(groups,colors,["工况甲","工况乙"]):
        width = 19 if i==4 else 22
        line(x,535,x,549)
        label(x,573,name)
        line(x-width*1.94,avg,x+width*1.94,avg,4.4)
        line(x,avg-err,x,avg+err,2,color,3)
        for y in [avg-err,avg+err]:
            line(x-width,y,x+width,y,2,color,3)
        dx,val = np.array(pts).T
        canvas.scatter(x+dx,535-unit*val,s=(7.25 if i==4 else 8.15)**2,color=color,lw=0,zorder=4)

rng = np.random.default_rng(8758)
def cloud(ax,parts,peak=1.07):
    points=[]
    for count,x,y,sx,sy,rho in parts:
        a,b=rng.normal(size=(2,count))
        points.append([x+sx*a,y+sy*(rho*a+np.sqrt(1-rho*rho)*b)])
    x,y=np.hstack(points)
    density=gaussian_filter(np.histogram2d(x,y,bins=(381,385),range=((0,381),(0,385)))[0],2.2)
    weights=density[x.astype(int).clip(0,380),y.astype(int).clip(0,384)]
    order=np.argsort(weights)
    ax.scatter(x[order],y[order],c=weights[order]**.62,cmap=cmap,marker='s',s=.63,lw=0,vmin=0,vmax=weights.max()**.62*peak)

def ticks(ax,vertical,positions,exponents,show):
    for p,e in zip(positions,exponents):
        if show:
            s="0" if e==0 else ("−" if e<0 else "")+"$10^{"+str(abs(e))+"}$"
            ax.text(-19 if vertical else p,p if vertical else 404,s,ha='right' if vertical else 'center',va='center' if vertical else 'top',fontsize=14)
    minor=[]
    for a,b in zip(positions[:-1],positions[1:]):
        f=np.log10(np.arange(2,10))
        if ((a+b)/2 < positions[exponents.index(0)]) != vertical:
            f=1-f
        minor.extend(a+(b-a)*f)
    zero=positions[exponents.index(0)]
    minor.extend(zero+np.arange(-8,9,1.5))
    for ps,length,weight in [(minor,5,.72),(positions,10,1.65)]:
        if vertical:
            ax.hlines(ps,-length,0,colors='k',lw=weight,clip_on=False)
        else:
            ax.vlines(ps,385,385+length,colors='k',lw=weight,clip_on=False)

for i,(x,title) in enumerate(zip([133,534,1105,1501],["基准组","指标甲关闭","基准组","指标戊关闭"])):
    label(x+191,661,title)
    ax=fig.add_axes([x/W,(H-1071)/H,381/W,385/H],xlim=(0,381),ylim=(385,0))
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_linewidth(1)
    if i<2:
        ticks(ax,False,[23,86,147,251,342],[-3,0,3,4,5],i==0)
        ticks(ax,True,[36,128,234,296,360],[5,4,3,0,-3],i==0)
        cloud(ax,[(4700,98,178,3.6,12,-.63),(5600,107,157,7.2,17,-.58),(1550,119,131,12,11,-.62),
                  (4400 if i==0 else 210,158,170,26,18,-.24),(2000 if i==0 else 55,203,163,22,17,-.32)])
        ax.plot([30,199],[385,0],color='k',lw=1.15)
        ax.text(362,29,["14.7","0.91"][i],ha='right',va='center',fontsize=16)
    else:
        ticks(ax,False,[43,104,220,320],[-4,0,5,7],i==2)
        ticks(ax,True,[10,72,143,233,320],[7,6,5,0,-5],i==2)
        if i==2:
            parts=[(1160,182,229,14,5,-.32),(1320,232,229,20,5,0),(610,165,244,9,15,.08),(320,216,236,27,13,-.12),(125,237,187,16,22,0),(35,182,177,12,16,0),(20,222,105,42,14,0)]
            values=["1.08","2.76","58.3","37.8"]
        else:
            parts=[(1970,172,228,13,5,-.23),(510,152,246,11,18,.1),(420,196,228,16,4,.15),(300,167,233,23,12,-.33),(100,178,200,12,21,-.15),(33,181,96,13,7,0)]
            values=["2.74","0.12","95.2","1.97"]
        cloud(ax,parts,peak=1.37)
        ax.axvline(212,color='k',lw=1.6)
        ax.axhline(205 if i==2 else 204,color='k',lw=1.6)
        for j,value in enumerate(values):
            ax.text(370 if j%2 else 11,359 if j>=2 else 27,value,va='center',ha='right' if j%2 else 'left',fontsize=16)
for x,y,t in [(43,884,"散射"),(1016,884,"指标丁")]:
    label(x,y,t,25,rotation=90)
for x,end,t in [(176,920,"指标甲"),(1178,1882,"指标戊")]:
    label(x,1142,t,25)
    canvas.add_patch(FancyArrow(x+49,1145,end-x-49,0,width=4,head_width=14,head_length=16,length_includes_head=True,color="#435067",lw=0))
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

