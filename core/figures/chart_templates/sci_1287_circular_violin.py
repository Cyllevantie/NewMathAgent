# -*- coding: utf-8 -*-
"""三组系统的响应、分类占比与峰值分布。轨迹与样本由图示估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, Wedge
from matplotlib.transforms import Affine2D
import numpy as np
from scipy.interpolate import PchipInterpolator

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
    base = ['#9d1625','#304f9e','#19ad5c','#808183','#85439f','#f71d32','#2a4da9','#365ca5','#a6a7aa','#57575a']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in [0,1,2,3,4,0,1,1,3,3]]
    if os.getenv('NMA_FIG_CMAP'):
        return plt.get_cmap(os.environ['NMA_FIG_CMAP'])([.1,.72,.45,.9,.23,.1,.72,.72,.9,.9])
    return base

c = colors()
ink = "#231f20"
rng = np.random.default_rng(8823)
fig = plt.figure(figsize=(1522/150,1553/150))
ax = fig.add_axes([0,0,1,1],xlim=(0,1522),ylim=(1553,0))
ax.set_axis_off()

def label(x,y,s,size=26,align="center",color=ink,**kwargs):
    ax.text(x,y,s,ha=align,va="center",color=color,fontsize=size*.48,**kwargs)

def line(x,y,w=1.25,col=ink,**kw):
    ax.plot(x,y,lw=w*.48,color=col,solid_capstyle='butt',**kw)

for i,y in enumerate((15,551,1087)):
    for j,x in enumerate([0,587,1193]):
        label(x,y,"abcdefghi"[3*i+j],39,"left",weight="black",family="DejaVu Sans")
    label(52,y+3,["系统一的响应信号","系统二的响应信号","系统三的响应信号"][i],28,"left")

def axes(x0,x1,top,bot,xt,peak=False):
    line([x0,x0,x1],[top,bot,bot])
    for k,y in enumerate(np.linspace(bot,top,4)):
        line([x0-10,x0],[y,y])
        label(x0-23,y,str(k),22,"right")
    for x,t in xt:
        line([x,x],[bot,bot+10])
        label(x,bot+(49 if peak else 31),t,21 if peak else 22,rotation=45 if peak else 0)
    label(x0-69,(top+bot)/2,("峰值 " if peak else "")+r"$\Delta F/F_0$",28,rotation=90)
    if not peak:
        label((x0+x1)/2,bot+72,"时间（秒）",25)

for i,(x0,x1,t,b,xs,events) in enumerate([
    (87,522,111,410,np.linspace(87,522,6),[170.5,436]),
    (89,542,636,945,[180,361,542],[185.5,477]),
    (88.5,583,1167,1468,[170,335,499],[170.5,479.5])]):
    axes(x0,x1,t,b,zip(xs,map(str,range(0 if not i else 100,601,100))))
    for x in events:
        line([x,x],[t+(-4 if i==0 else 13 if i==1 else 3),b],2.3)
    for x,s in zip([[128,303,483],[142,313,497],[139,322,503]][i],["对照","条件乙","条件甲"]):
        label(x,t-(7 if i==1 else 22),s,25)

# 每个锚点表示横坐标、信号高度和局部波动幅度。
def trace(row,points,purple=False):
    xp,yp,sd=np.array(points).T
    x=np.arange(xp[0],xp[-1]+.1,[.82,1.86,1.38][row])
    y=np.interp(x,xp,yp)+rng.normal(size=x.size)*np.interp(x,xp,sd)
    bottom=[410,945,1468][row]
    line(x,bottom-np.maximum(-.5,y),1.16,c[4] if purple else ink)
trace(0,[(130,1,1),(167,0,.4),(216,0,.4),(219,13,5),(222,0,1),(241,9,2),(255,11,3),(263,29,3),(287,39,3),(310,29,3),(340,14,4),(366,7,5),(401,2,2),(461,6,3),(486,20,3),(502,64,6)])
trace(0,[(161,0,.2),(222,0,.5),(233,25,2),(248,94,3),(260,118,2),(273,113,6),(294,79,4),(319,36,3),(340,0,2),(459,0,1),(475,12,1),(481,45,4),(500,43,3)],True)
trace(0,[(130,1,1),(162,0,1),(224,0,1),(230,21,1),(237,23,1),(242,36,1),(246,80,3),(248,193,3),(252,135,5),(260,227,10),(271,230,9),(284,191,15),(300,144,6),(306,131,3),(314,80,10),(327,54,6),(335,13,3),(402,4,3),(468,3,3),(476,23,3),(479,124,2),(483,119,3),(487,85,6),(495,94,10),(502,64,9)])
trace(1,[(90,2,4),(186,1,3),(253,4,5),(269,10,3),(275,40,2),(282,207,7),(285,270,4),(288,199,3),(296,164,16),(305,155,6),(312,101,5),(319,115,4),(328,90,8),(355,73,7),(376,71,9),(400,58,6),(405,26,2),(416,26,2),(438,4,3),(456,0,2),(487,0,0),(494,84,4),(515,84,2),(543,77,2)])
trace(1,[(90,0,2),(220,0,2),(269,7,1),(305,28,3),(333,35,2),(356,52,2),(386,51,2),(403,45,1),(422,36,2),(451,28,2),(458,20,2),(459,0,0),(487,0,0),(494,23,2),(506,36,1),(543,37,1)],True)
trace(1,[(90,1,2),(240,2,3),(323,6,1),(349,14,1),(364,29,2),(405,35,2),(455,17,3),(459,0,0),(503,0,0),(525,24,4),(543,30,3)])
trace(2,[(89,1,2),(113,5,4),(133,0,1),(252,1,4),(262,3,1),(276,19,4),(283,178,4),(285,146,6),(293,145,9),(304,93,8),(307,61,3),(319,40,5),(329,30,4),(335,109,4),(344,113,7),(369,119,6),(392,81,3),(423,66,4),(438,34,5),(456,21,4),(461,0,0),(492,0,0),(505,31,2),(513,39,5),(538,49,6)])
trace(2,[(90,0,1),(237,1,2),(260,0,1),(282,14,4),(320,10,3),(336,32,2),(359,54,3),(377,51,5),(385,41,1),(417,34,1),(458,14,2),(460,0,0),(491,0,0),(512,40,5),(538,48,5)],True)
trace(2,[(94,0,1),(122,3,5),(136,0,1),(267,0,2),(286,12,3),(313,10,4),(332,19,2),(424,11,3),(456,3,1),(461,0,0),(502,0,0),(538,26,5)])

for j,s in enumerate(['甲＋ 乙－','甲＋ 乙＋','甲－ 乙－','甲－ 乙＋']):
    y=33+32*j
    ax.add_patch(Rectangle((639.5,y-12),23.5,23.5,fc=c[j],ec=ink,lw=.6))
    label(680,y,s,25,"left")
label(1005,128,"甲响应子集\n（甲＋）",25)
def pie(x,y,a,b,pcts,coords,cols,total,ty):
    angle=-90
    for p,(tx,ty1),k in zip(pcts,coords,cols):
        end=angle+360*p/sum(pcts)
        ax.add_patch(Wedge((0,0),1,angle,end,fc=c[k],ec='none',
                           transform=Affine2D().scale(a,b).translate(x,y)+ax.transData))
        if tx:
            label(tx,ty1,f"{p:.1f}%"+(("\n乙－" if k==0 else "\n乙＋") if len(cols)==2 else ""),26,color="white")
        angle=end
    ax.add_patch(Ellipse((x,y),2*a,2*b,fill=False,ec=ink,lw=.62))
    label(x,ty,f"样本总数 = {total}",26)
pie(734,274.5,128,121,[27.9,42.4,13.3,16.2],[(792,229),(748,329),(659,277),(686,212)],[0,1,2,3],172,426)
pie(1008,285,123,112.5,[39.6,60.3],[(1064,290),(948,316)],[0,1],121,427)
pie(724,772,133.5,119,[5.8,48.1,13.8,32.1],[(0,0),(781,784),(659,829),(668,746)],[0,7,2,8],137,932)
pie(1011.5,780,122,113.5,[10.8,89.1],[(0,0),(988,830)],[0,1],74,931)
label(787,625,"5.8%")
line([744,786],[664,639])
label(1053,637,"10.8% 乙－")
line([1044,1059],[670,652])
pie(717.5,1273,132.5,121,[14.1,47.4,20.5,17.9],[(760,1199),(762,1309),(643,1284),(656,1217)],[0,7,2,9],78,1429)
pie(1007,1272.5,116.5,115,[22.9,77.0],[(1048,1234),(977,1325)],[0,1],48,1426)

# 以分段单调插值近似密度轮廓，分位数和离群点单独保留。
def violin(x,b,profile,quantiles,dist,n,red=False,edge=None):
    h,w=np.array(profile).T
    f=PchipInterpolator(h,w)
    heights=np.linspace(0,h[-1],400)
    for sign in [-1,1]:
        line(x+sign*f(heights),b-heights,3.9,edge or ink,zorder=3)
    for j,q in enumerate(quantiles):
        line([x-f(q),x+f(q)],[b-q]*2,3.9,ls='-' if j==1 else (0,(2.7,2)),zorder=5)
    values=np.interp(np.linspace(0,1,n),*np.array(dist).T)
    dx=rng.uniform(-1,1,n)*np.maximum(.5,f(values)-3)
    if not red:
        dx=np.round(dx/7)*7
    ax.scatter(x+dx,b-values,s=6.4,marker='o' if red else 's',color=c[5 if red else 6],lw=0,zorder=4)
for i,(x,t,b,r,u) in enumerate([(1278.5,87.5,407.5,1347,1451),(1280,616,942,1348,1450),(1281.5,1121,1458,1348,1448)]):
    axes(x,1521,t,b,[(r,"对照"),(u,"条件乙")],True)
    line([r,u],[t+[22,-10,-13][i]]*2)
    label((r+u)/2,t+[0,-33,-33][i],"<0.0001",22)
violin(1347,407.5,[(0,32),(3,28),(9,2),(61,0)],[1,3,5],[(0,0),(.91,7),(.98,24),(1,56)],52,True)
violin(1451,407.5,[(0,11),(48,32),(87,28),(111,26),(160,8),(208,4),(246,1),(282,0)],[41,67,113],[(0,10),(.25,41),(.5,67),(.75,113),(.93,145),(.96,180),(1,204)],64)
violin(1348,942,[(0,31),(10,32),(22,8),(40,1),(100,0)],[6,9,13],[(0,0),(.8,13),(.94,35),(1,89)],38,True,c[5])
violin(1450,942,[(0,22),(26,32),(84,16),(139,6),(213,3),(326,0)],[18,37,86],[(0,6),(.25,18),(.5,37),(.75,86),(.87,146),(.97,221),(.99,275),(1,276)],78)
violin(1348,1458,[(0,32),(4,18),(9,3),(26,0)],[1,2,4],[(0,0),(.85,5),(1,19)],33,True,c[5])
violin(1448,1458,[(0,30),(17,31),(86,19),(121,12),(184,6),(337,1)],[7,42,115],[(0,0),(.19,9),(.5,42),(.75,115),(.91,181),(.98,258),(1,284)],90)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)
