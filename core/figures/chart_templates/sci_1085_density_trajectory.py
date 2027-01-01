# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrow
import numpy as np
from scipy.interpolate import CubicSpline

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

colors = ["#ff9319", "#000000", "#833c9e"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i % len(pal)] for i in range(3)]
elif os.getenv("NMA_FIG_CMAP"):
    colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.15,.5,.85])

fig = plt.figure(figsize=(10, 1777/120))
ax = fig.add_axes([0,0,1,1], xlim=(0,1200), ylim=(1777,0))
ax.set_axis_off()

def label(x,y,t,size=24,angle=0,weight="normal",align="center"):
    ax.text(x,y,t,fontsize=.6*size,rotation=angle,ha=align,va="center",weight=weight,
            fontfamily="Arial" if t.replace("−","-").isascii() else "sans-serif")

def line(xs,ys,w=2.2,c="black",style="-"):
    ax.plot(xs,ys,color=c,lw=w*.6,solid_capstyle="butt",solid_joinstyle="miter",ls=style)

def arrow(x,y,dx,dy):
    ax.add_patch(FancyArrow(x,y,dx,dy,width=2.1,head_width=12,head_length=15,
                           shape="full",overhang=.32,length_includes_head=True,color="black",lw=0))

def frame(x,y,h,ticks):
    line([x,x,x+237],[y-h,y,y])
    for dy,t in ticks:
        line([x,x+6],[y-dy]*2)
        label(x-10,y-dy,t,25,align="right")

positions=["左侧","中央","右侧"]
for i,x in enumerate([467,600,767]):
    line([x,x+37],[86]*2,4.4,colors[i])
    label(x+48,86,positions[i],23,align="left")
    label([336,662,990][i],129,f"L{i+1}",25)
for y,t in [(86,"d"),(758,"e")]:
    label(86,y,t,34,weight="bold")
for a,b in [(186,311),(540,669),(792,1083),(1350,1676)]:
    line([87]*2,[a,b])
label(87,427,"接触角",29,90)
label(87,1215,"伸出角",29,90)

# Each distribution stores its first occupied bin and approximate bin heights
# in units of 1/328 probability. Bin width is two degrees.
histograms=[
 [(9,[7,28,46,99,77,50,12,6,6,0,0,7]),(8,[7,66,43,60,66,43,36,7,7,0]),(9,[27,64,81,75,32,16,11,11,11])],
 [(3,[149,140,28,9]),(8,[25,59,51,135,42,17]),(11,[8,0,0,34,25,59,135,59,0,8])],
 [(4,[10,71,71,71,61,30,0,10]),(7,[19,75,93,121,0]),(10,[37,19,91,37,27,46,64,0,0,10])],
 [(10,[53,98,98,60,15]),(9,[28,49,98,91,49,0,7]),(8,[7,15,97,82,68,45,15])],
 [(8,[8,0,39,76,125,133,15]),(9,[61,54,76,76,23,15,0,7]),(9,[53,69,46,61,76,15,0,8])],
 [(6,[7,54,101,124,31,8]),(11,[61,129,98,23,7]),(8,[7,0,7,0,0,0,0,38,160,61,46,7])]
]
for j,data in enumerate(histograms):
    i=j%3
    x=[230,553,875.5][i]
    y=338 if j<3 else 1292
    title="接触角" if j<3 else "伸出角"
    for c,(start,heights) in zip(colors,data):
        p=np.zeros(25)
        p[start:start+len(heights)]=heights
        xx=x+np.arange(26)*236/25
        line(np.repeat(xx,2)[1:-1],y-1-np.repeat(p,2),4.3,c)
    frame(x,y,166,[(2,"0"),(166,"0.5")])
    for k,t in enumerate(["−25","−12.5","0","12.5","25"]):
        tx=x+k*59
        line([tx]*2,[y,y-5])
        label(tx-4,y+[32,31,20,29,25][k],t,22,45)
    if i==0:
        label(162,y-82,"概率",24,90)
    arrow(x+21,y+76,-34,0)
    arrow(x+213,y+76,36,0)
    label(x+52,y+76,"左侧",22)
    label(x+176,y+76,"右侧",22)
    label(x+118,y+103,title+" (°)",24)

# Approximate means and symmetric uncertainty in degrees.
means=[[-.35,-.23,-.1],[-12.0,.25,13.0],[-5.7,.4,6.4],
       [.85,.72,.65],[.05,-.22,.5],[-9.3,.3,9.6]]
errors=[[.47,.35,.5],[.63,1.04,.74],[.69,.4,.85],
        [.53,.44,.42],[.4,.68,.47],[.99,.38,.8]]
for j,(values,errs) in enumerate(zip(means,errors)):
    i=j%3
    x=[237,565.5,888][i]+(2 if j==3 else 0)
    y=683 if j<3 else 1639.5
    frame(x,y,164,[(41*k,str(k*10-20).replace("-","−")) for k in range(5)])
    for k,(mean,err) in enumerate(zip(values,errs)):
        tx=x+40+78.5*k
        ty=y-82-4.1*mean
        line([tx,tx],[y,y-6])
        label(tx,y+21,positions[k],22)
        ax.plot(tx,ty,"o",color="black",ms=7.4,mew=0)
        for sign in [-1,1]:
            line([tx-10.5,tx+10.5],[ty+sign*4.1*err]*2)
    for k in range(2):
        a=x+40+85*k
        line([a,a,a+71,a+71],[y-162,y-182,y-182,y-162],3.4)
        label(a+35,y-195,"**" if j in [1,2,5] else "不显著",28 if j in [1,2,5] else 20)
    label(x+118,y+50,"出口位置",24)
    if i==0:
        label(135,y-82,("接触角" if j<3 else "伸出角")+" (°)",23,90)
        label(172,y-125,"右侧",22,90)
        label(172,y-38,"左侧",22,90)
        arrow(172,y-164,0,-29)
        arrow(172,y-4,0,31)

# Smooth parametric paths, from entrance to tip. The two coordinates
# use the same scale of 78.7 layout units per millimetre.
paths=[
 [[(346,1015),(350,961),(356,914),(363,873),(366,848),(372,837),(373,839)],
  [(357,1013),(356,985),(356,943),(357,917),(364,858),(371,831)],
  [(319,1020),(337,965),(342,914),(347,869),(349,850),(355,846)],
  [(342,1026),(345,962),(350,916),(358,873),(363,846),(362,835)],
  [(338,1015),(340,970),(336,914),(341,871),(342,849),(348,840),(348,835)],
  [(343,1025),(342,969),(344,921),(350,886),(351,858),(358,845)]],
 [[(662,1000),(659,945),(660,918),(667,883),(668,839),(674,827),(675,831)],
  [(661,1000),(663,950),(672,903),(675,866),(670,846),(676,858)],
  [(653,912),(657,868),(665,818)],
  [(668,1026),(665,986),(669,941),(677,887),(680,838),(678,841)],
  [(684,1027),(676,967),(677,925),(682,904)],
  [(649,1015),(648,956),(654,910),(653,892),(652,854)],
  [(661,1026),(656,984),(653,935),(658,886),(663,859),(659,850)],
  [(652,1023),(666,967),(675,921),(685,872),(693,821),(692,817)]],
 [[(974,1026),(942,972),(918,922),(914,884),(923,857),(933,838),(932,834)],
  [(983,1026),(965,984),(942,930),(929,894),(937,873),(941,857),(939,859)],
  [(983,1026),(964,974),(938,910),(923,870),(927,853),(933,837)],
  [(974,1026),(978,974),(980,916),(982,881),(992,873),(999,858)],
  [(983,1026),(984,969),(986,902),(982,881),(980,863),(986,858),(987,840)],
  [(1008,1026),(999,970),(992,930),(990,894),(1003,863),(1014,848),(1011,844)],
  [(980,1026),(1010,960),(1036,911),(1066,877),(1070,869)],
  [(997,1026),(1010,970),(1027,914),(1042,865),(1050,845),(1049,835)],
  [(1007,1026),(1025,976),(1049,909),(1067,868),(1070,857),(1063,848),(1054,849)]]
]
for i,group in enumerate(paths):
    x=[226.5,549,874][i]
    y=1026.5
    center=[343.5,667,992][i]
    line([center]*2,[y,787],4.4,"#818185",(0,(3,1)))
    for k,path in enumerate(group):
        pts=np.array(path)
        u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
        xx,yy=CubicSpline(u,pts,bc_type="natural")(np.linspace(0,u[-1],180)).T
        idx=0 if k<[2,3,3][i] else 1 if k<[4,5,6][i] else 2
        line(xx,yy,4.5,colors[idx])
    frame(x,y,236,[(k*236/3,str(k)) for k in range(4)])
    for dx,t in zip([0,63,118,177,236],["−1.5","左侧","0","右侧","1.5"]):
        label(x+dx,y+24,t,22 if dx in (63,177) else 24)
        if dx in (0,118,236):
            line([x+dx]*2,[y,y-6])
    label(x+118,y+57,"横向 (毫米)",23)
label(172,909,"纵向 (毫米)",23,90)
theta=np.linspace(0,.93,100)
line(988+62*np.sin(theta),809+62*(1-np.cos(theta)),4.4,"black",(0,(3,.35)))
label(1068,784,"伸出角",24)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

