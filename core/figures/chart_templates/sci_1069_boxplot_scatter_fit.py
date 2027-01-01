# -*- coding: utf-8 -*-
"""九联图。柱高、误差与个体分布均为参考图估读值，星号沿用图示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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
    base = ["#000000","#595959","#df0011","#003982","#98104a","#008d91","#00aba6"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08,.89,7))
    return base

black, gray, red, blue, wine, teal, title_color = colors()
fig = plt.figure(figsize=(845/90,375/90))
ax = fig.add_axes([0,0,1,1])
ax.set(xlim=(9,854),ylim=(384,9))
ax.axis("off")
rng = np.random.default_rng(8597)

def line(x,y,u,v,c="black",w=.78,ls="-"):
    ax.plot([x,u],[y,v],color=c,lw=w*.8,ls=ls,solid_capstyle="butt")

def label(x,y,s,size=10.5,c="black",align="center",rot=0,bold=False):
    ax.text(x,y,s,ha=align,va="center",rotation=rot,fontsize=size*.8,
            weight="bold" if bold else "normal",color=c,linespacing=.94)

def heading(x,y,letter,title):
    label(x,y,letter,12.5,align="left",bold=True)
    label(x+18,y+1,title,12,title_color,"left")

def scale(left,right,b,maximum,step,caption,offset):
    line(left,b-71,left,b)
    line(left,b,right,b)
    for t in np.arange(0,maximum+.001,step):
        y=b-71*t/maximum
        line(left-3,y,left,y)
        label(left-4,y,f"{t:g}",10,align="right")
    label(left-offset,b-35.5,caption,10,rot=90)

def groups(xs,b,condition=True):
    for i,x in enumerate(xs):
        line(x,b,x,b+2)
        label(x,b+8,"+" if i%2 else "-",10)
        if i%2:
            m=(xs[i-1]+x)/2
            line(xs[i-1]-9,b+17,x+9,b+17)
            label(m,b+24.5,["标准组","调节组"][i//2],9.5)
    if condition:
        label(xs[0]-14,b+12,"条件",9,align="right")

def tests(xs,b,comparisons):
    for i,j,dy,n,*color in comparisons:
        c=color[0] if color else "black"
        y=b-dy
        line(xs[i],y,xs[j],y,c,.82)
        label((xs[i]+xs[j])/2,y-2.8,"*"*n,8,c,bold=True)

def err(x,y,e):
    line(x,y,x,y-e,w=.7)
    line(x-2.6,y-e,x+2.6,y-e,w=.7)

def panel(left,right,b,maximum,step,caption,offset,xs,means,errors,data,comparisons,condition=True,width=10):
    scale(left,right,b,maximum,step,caption,offset)
    groups(xs,b,condition)
    factor=71/maximum
    for x,c,m,e,values in zip(xs,[black,gray,red,blue],means,errors,data):
        h=m*factor
        ax.add_patch(Rectangle((x-width/2,b-h),width,h,ec=c,fc="white",lw=.62))
        err(x,b-h,e*factor)
        jitter=rng.uniform(-width*.48,width*.48,len(values))
        jitter[np.argmax(values)]=0
        ax.scatter(x+jitter,b-factor*np.array(values),s=7.7,facecolor=c,edgecolor="none")
    tests(xs,b,comparisons)

heading(40,65,"C","系统规模")
heading(181,65,"D","正向信号单元")
label(312,65,"E",12.5,align="left",bold=True)
label(568,45,"系统内部活跃单元",12,title_color)
line(312,55,823,55,title_color,1)
panel(103,175,165,2500,500,"第21天系统规模\n（立方毫米）",47,[114,131,147,164],
      [1090,950,29,53],[390,400,25,43],
      [[330,575,930,1030,1070,1120,1150,1210,1480,1660,2200],
       [560,640,680,700,810,935,980,990,1420,1540,1700],[0,4,5,16,20,23,31,34,48,60],[0,4,6,20,23,41,52,64,104,151]],
      [(0,2,67,4),(1,3,75,4)])
panel(225,296,165,80,20,"正向单元占比\n（%）",30,[236,252,269,285],
      [17.4,21,45,30],[4,6,8,5],
      [[13,14,15,15,16,17,18,19,20,22,23],[14,15,16,18,19,20,21,22,23,26,30],
       [35,39,40,42,44,45,47,48,49,51,52,60],[25,26,28,28,30,31,32,33,35,36,39]],
      [(0,2,67,4),(1,3,75,3)])

for x,s in zip([387,520,643,769],["甲类单元","乙类单元","丙类单元","丁类单元"]):
    label(x,68,s,10.5)
for i,(left,top,step,means,errors,values,stats) in enumerate([
    (351,10,2,[.33,.55,4.7,4.2],[.33,.62,1.4,1.0],
     [[0,.03,.1,.13,.2,.21,.23,.3,.4,.5,.8],[0,.05,.1,.12,.19,.28,.36,.6,.8,1.25,2.1],
      [1.9,3.3,3.6,3.8,4.1,4.4,4.7,4.9,5.1,5.7,8.2],[.8,1.3,3.4,3.6,3.8,4,4.2,4.3,4.4,7.6,8.2]],[(0,2,67,4),(1,3,75,3)]),
    (482,2.5,.5,[.38,.55,1,.61],[.37,.2,.7,.53],
     [[.15,.2,.21,.25,.29,.32,.34,.39,.45,.5,1.22],[.17,.22,.27,.29,.33,.4,.47,.52,.64,.76,.85],
      [.01,.09,.61,.71,.81,.92,1,1.04,1.4,1.6,2.33],[0,.13,.21,.24,.34,.45,.59,.7,.82,1,1.42]],[(0,2,71,1)]),
    (603,10,2,[3.55,3.6,4.2,3.72],[1.6,1.5,2.2,2.4],
     [[1.6,2,2.2,2.5,3.4,3.8,4,4.3,4.5,4.9,5.4],[.9,1.5,2.8,3,3.6,3.7,4.1,4.4,4.5,5,5.6],
      [.35,1.6,1.9,2.7,3.4,3.8,4.6,4.8,5.7,6.4,8.2],[.2,.5,1.1,1.6,3.5,3.6,3.8,4.4,5.4,6.5,6.8]],[]),
    (733,8,2,[1.55,2.42,4,3.34],[1,.82,1.6,1.0],
     [[.9,1.2,1.3,1.4,1.4,1.5,1.5,1.6,1.7,2.4,3.5],[1.3,1.7,1.9,2.1,2.4,2.5,2.7,2.8,3,3.1,3.4],
      [1.3,2.6,2.8,3.4,3.8,4,4.7,4.9,5.5,5.6,6.2],[1.8,2,2.7,2.9,3,3.2,3.4,3.6,3.7,4.2,5.4]],[(0,2,67,1)])
]):
    panel(left,left+71,165,top,step,"甲乙丙丁"[i]+"类单元占比\n（正向组，%）",31 if i!=1 else 36,
          [left+11,left+27,left+44,left+60],means,errors,values,stats,False)

heading(40,211,"F","状态一正向单元")
heading(271,211,"G","执行型与中心型记忆单元")
heading(565,211,"H","扩增型活跃单元")
for x in [126,221,661,754]:
    label(x,229,"丙类单元" if x in [126,661] else "丁类单元")
for x in [177,715]:
    line(x,254,x,325,ls=(0,(2,2)))
panel(102,252,325,40,10,"状态一正向单元占比\n（丙类或丁类，%）",41,[113,129,146,162],
      [24,15,8,5],[6,9,2,3],
      [[10,18,18,19,23,24,25,26,27,29,31],[3,5,9,10,12,14,15,16,18,20,37],
       [1,4,5,6,7,7,8,8,9,9,10],[1,2,3,4,5,5,6,6,7,8,10]],
      [(0,2,68,4),(1,3,76,3)])
panel(640,790,325,30,10,"扩增型单元占比\n（丙类或丁类，%）",39,[651,668,684,701],
      [5.3,5,13.5,14.3],[2.6,2.3,7.2,6],
      [[2,3,4,4,4.5,5,5.2,6,6.6,8,10],[1,2,3,3.5,4,4,4.4,5,5.5,6,13],
       [2,8,9,10,11,12,12.5,13,14,21,28],[4,8,10,11,12,13,14,15,16,21,23]],
      [(0,2,70,4),(1,3,77,2)])
for xs,maximum,means,errors,values,stats in [
    ([191,208,225,241],40,[11,9,1.5,2.6],[3,2,1,2],
     [[6,7,8,9,10,11,11,12,13,15,16],[3,5,6,7,8,8,9,9,10,10,13],
      [0,.3,.4,.7,1,1.2,1.5,1.6,2,2.4,3],[0,.5,1,1.2,1.4,1.6,1.8,2,3,4,8]],[(0,2,67,4),(1,3,74,3)]),
    ([730,747,763,780],30,[7,6,8,8.2],[2,3.5,5,3],
     [[3,5,6,6,6.5,7,7.3,7.5,8,9,10],[2,3,4,5,5.5,6,6.5,7,8,9,14],
      [3,4,5,5.5,6,7,8,8.5,9,14,18],[4,5,5.5,6,6.5,7,7.5,8,8.5,9,16]],[])]:
    groups(xs,325,False)
    for x,c,m,e,v in zip(xs,[black,gray,red,blue],means,errors,values):
        k=71/maximum
        ax.add_patch(Rectangle((x-5,325-m*k),10,m*k,ec=c,fc="white",lw=.62))
        err(x,325-m*k,e*k)
        ax.scatter(x+rng.uniform(-5,5,len(v)),325-k*np.array(v),s=7.7,c=[c],edgecolor="none")
    tests(xs,325,stats)
for x,c,s in [(306,wine,"中心型记忆单元\n双正向状态"),(420,teal,"执行型记忆单元\n单正向状态")]:
    ax.add_patch(Rectangle((x,225),13,6,fc=c,ec=c))
    label(x+18,234,s,10,align="left")
for left,top,caption,low,total,e1,e2,stats in [
    (317,60,"丙类",[4,9,17,18],[31,35,48,47],[6,7,5,6],[14,13,5,9],[(0,2,67,3,wine),(1,3,74,1,wine)]),
    (475,80,"丁类",[34,36,36,38],[43,45,58,57],[14,14,7,10],[9,9,4,8],[(0,2,65,4,teal),(1,3,72,2,teal)])]:
    xs=[left+11,left+28,left+45,left+62]
    scale(left,left+71,325,top,20,caption+"单元占比\n（双正向组，%）",35)
    groups(xs,325,left==317)
    k=71/top
    for x,l,t,a,b in zip(xs,low,total,e1,e2):
        for high,base,c in [(l,0,wine),(t,l,teal)]:
            ax.add_patch(Rectangle((x-5.3,325-k*high),10.6,k*(high-base),fc=c,ec=c,lw=.6))
        err(x,325-k*l,k*a)
        err(x,325-k*t,k*b)
    tests(xs,325,stats)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

