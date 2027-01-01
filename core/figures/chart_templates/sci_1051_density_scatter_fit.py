# -*- coding: utf-8 -*-
"""八面板分组分布。箱体、统计注释和区间由图估读，散点为分位数模拟样本。"""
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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(3)]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.18,.55,.84])
    return ["#6963ff","#8cfcc1","#e977b9"]

# 以面板顶端为零点，依次为上极值、上四分位、中位、下四分位、下极值的纵坐标。
# 每列对应一个时间点，空位对应未展示的组别。
boxes = [
[
[(215,272,286,304,327),(233,248,255,268,288),(263,294,303,327,349)],
[(78,118,134,151,171),(16,45,65,81,130),None],
[(109,140,151,169,201),(31,53,76,93,127),(37,86,94,106,145)],
[(3,32,47,65,113),None,(11,32,55,66,108)],
[(39,69,83,106,145),(20,44,60,79,106),(17,72,84,96,141)],
[None,(24,43,49,56,89),(32,66,79,94,152)]],
[
[(246,277,299,317,349),(237,256,262,275,320),(262,299,311,337,365)],
[(99,146,165,175,211),(31,67,90,107,151),None],
[(135,164,184,202,243),(53,82,105,129,158),(77,109,121,135,165)],
[(44,89,103,125,153),None,(57,69,91,111,145)],
[(79,117,133,153,188),(63,84,108,130,141),(57,90,109,124,165)],
[None,(69,84,92,107,147),(76,89,106,123,170)]],
[
[(18,49,94,140,260),(18,71,109,131,245),(18,35,64,91,188)],
[(106,182,228,258,303),(142,191,207,228,258),None],
[(134,206,254,285,315),(166,216,231,253,307),(163,185,202,222,277)],
[(227,291,320,334,363),None,(212,261,281,296,328)],
[(191,268,299,321,361),(234,271,290,320,344),(155,185,206,253,278)],
[None,(272,280,294,330,354),(155,191,219,231,289)]],
[
[None,None,None],
[(188,233,294,335,357),(89,134,171,233,357),None],
[(191,238,306,364,370),(47,101,143,228,332),(81,138,168,186,251)],
[(188,215,227,243,369),None,(104,170,210,231,252)],
[(193,217,243,294,344),(37,74,134,168,281),(8,80,151,194,243)],
[None,(26,89,124,167,220),(52,100,122,173,197)]],
[
[(244,250,264,289,326),(209,247,256,266,294),(242,242,242,242,242)],
[(58,121,140,164,215),(25,63,80,109,159),None],
[(91,131,151,192,237),(28,50,83,106,163),(64,77,106,120,149)],
[(14,60,76,88,133),None,(34,63,81,94,144)],
[(43,87,106,126,189),(14,39,60,85,120),(44,53,72,91,142)],
[None,(17,27,43,60,90),(39,48,59,82,144)]],
[
[(198,381,381,381,381),(198,381,381,381,381),(15,381,381,381,381)],
[(198,256,314,344,381),(198,325,343,363,381),None],
[(142,249,304,340,381),(180,277,307,345,381),(169,284,301,331,381)],
[(157,262,290,307,381),None,(233,327,339,352,381)],
[(184,283,304,327,381),(139,215,251,287,381),(96,260,285,315,381)],
[None,(117,190,208,240,381),(95,216,236,287,332)]],
[
[(210,381,381,381,381),(245,381,381,381,381),(80,381,381,381,381)],
[(281,324,354,368,381),(265,354,365,374,381),None],
[(264,337,351,370,381),(283,336,350,369,381),(261,335,344,358,381)],
[(331,360,365,371,381),None,(317,362,369,374,381)],
[(324,355,363,372,381),(293,326,344,360,381),(208,320,332,355,381)],
[None,(307,320,339,346,381),(206,303,326,342,381)]]]

titles = ["目标单元中\n甲型信号占比（%）","目标单元中\n乙型特异信号占比（%）",
          "甲型信号单元中\n负响应单元占比（%）","目标单元中\nⅠ类单元数量",
          "历史单元中\n检出Ⅰ类信号的比例（%）","乙型特异信号的\n历史序列中\nⅠ类序列占比（%）",
          "甲型特异信号的\n历史序列中\nⅠ类序列占比（%）","Ⅰ类信号\n响应者占比（%）"]
rng = np.random.default_rng(8576)
palette = colors()
fig = plt.figure(figsize=(1676/160,2100/160))
ax = fig.add_axes([0,0,1,1],xlim=(0,1676),ylim=(2100,0))
ax.axis("off")
unit = 72/160
def line(x,y,X,Y,w=1.8,c="#222222",z=4):
    ax.plot([x,X],[y,Y],lw=w*unit,color=c,solid_capstyle="butt",zorder=z)
def text(x,y,label,s=29,align="center",**kw):
    ax.text(x,y,label,ha=align,va="center",fontsize=s*unit,color="#202020",linespacing=1.15,**kw)
def dots(x,ys,c):
    points=ax.scatter(x+rng.uniform(-3.3,3.3,len(ys)),ys,s=(9.5*unit)**2,facecolors=c,edgecolors="black",linewidths=1.9*unit,zorder=3)
    points.set_clip_path(Rectangle((0,t),1676,381,transform=ax.transData))

def draw_box(i,j,k,x,t,b):
    c = palette[k]
    if b is None:
        if i==3 and j==0:
            dots(x,t+np.array([[381,381,369],[381,369,369,357,344],[381,381,369]][k]),c)
            line(x-14,t+381,x+14,t+381,3)
        return
    top,q3,m,q1,low = np.array(b)+t
    h=q1-q3
    a,d=max(top,q3-h*1.5),min(low,q1+h*1.5)
    for y,Y in ((a,q3),(q1,d)):
        line(x,y,x,Y,2,"#666666",1)
    for y in (a,d):
        line(x-8,y,x+8,y,2,"#666666",1)
    ax.add_patch(Rectangle((x-14,q3),28,h,fc=matplotlib.colors.to_rgba(c,.85),ec="#656565",lw=2*unit))
    line(x-14,m,x+14,m,3.7,"#171717",2)
    if h==0:
        offsets={(5,0,0):[198,308,348],(5,0,1):[198,269,320,341,345,360],
                 (6,0,0):[210,305,323,357],(6,0,1):[245,333,341,353,365]}
        values=t+np.array(offsets.get((i,j,k),[b[0]])+[b[-1]]*6)
    else:
        n=(32,37,15)[k] if j!=5 else (0,12,16)[k]
        if (i,j)==(4,0): n=(4,9,1)[k]
        v=np.linspace(0,1,n) if n<10 else np.r_[0,np.sort(rng.uniform(.04,.96,n-2)),1]
        values=np.interp(v,[0,.055,.25,.5,.75,.945,1],[top,(a*3+top)/4,q3,m,q1,(d*3+low)/4,low])
        if i==5 and (j,k) in [(3,0),(4,1),(5,1)]:
            values[values>q1+54]=t+381
        if i==2 and j==0 and k==0: values=np.append(values,t+381)
        if i in (0,1) and j==0 and k==2: values=np.append(values,t+377)
        if i==3 or i==4:
            values=np.append(values,[t+(381 if i==3 else 374)]*(3 if j==0 else 2))
    dots(x,values,c)

for i in range(8):
    l=200+827*(i%2)
    t=(90,585.5,1081.5,1577)[i//2]
    text(l-152,t-63,"ABCDEFGH"[i],38,weight="bold",family="DejaVu Sans")
    text(l-(128 if i in (5,6) else 155),t+190,titles[i],28,rotation=90)
    line(l,t,l,t+381)
    line(l,t+381,l+637,t+381)
    if i in (0,1,4):
        ticks=[(k*74.8,str(10**((0 if i==4 else 1)-k)) if k<5 else ("≤ 10⁻⁵" if i==4 else "≤ 10⁻⁴")) for k in range(6)]
        minor=[(k-np.log10(v))*74.8 for k in range(1,6) for v in range(2,10)]
    elif i==3:
        ticks=[(29,"1000"),(142,"100"),(256,"10"),(381,"0")]
        minor=[y-np.log10(v)*113.5 for y in [142,256,369] for v in range(2,10)]+[369]
    else:
        gap=3.5 if i==7 else 3.675 if i!=2 else 3.63
        ticks=[(381-(17 if i==7 else 0)-v*gap,str(v)) for v in range(0,101,20)]
        minor=[ticks[0][0]-v*gap for v in range(5,106,5) if v%20 and i!=7]
    for y in minor:
        if y>=0: line(l-5,t+y,l,t+y,1.4)
    for y,label in ticks:
        line(l-9,t+y,l,t+y)
        text(l-16,t+y,label,29,"right",family="DejaVu Sans")
    for j in range(6):
        xc=l+53+106*j
        line(xc,t+381,xc,t+390)
        if i>=6:
            text(xc,t+409,["-5","4","8","10","16","24/21"][j])
        if i!=7:
            for k,b in enumerate(boxes[i][j]):
                draw_box(i,j,k,xc+(k-1)*28.5,t,b)
    if i in (0,1,2,4):
        for k,marks in enumerate([("****","****"),("****","不显著" if i==1 else "****"),("****",["**","**","不显著","","***"][i])]):
            x=l+24+29*k
            y=t-47.5+15.8*k
            line(x,y,x+425,y)
            line(x+212.5,y-11,x+212.5,y)
            for u,mark in enumerate(marks):
                text(x+109+212*u,y-5,mark,12 if mark=="不显著" else 17,weight="bold")
        if i==4:
            for off,mark in [(144,"***"),(251,"****"),(463,"**")]:
                line(l+off-14,t-1,l+off+14,t-1)
                text(l+off,t-6,mark,16,weight="bold")
    if i in (5,6):
        for k,(a,b,mark) in enumerate(zip([236,265,294,264,293],[448,477,507,584,612],
                 ["不显著","****","*","***","****"] if i==5 else ["***","不显著","*","**","***"])):
            y=t-63+15.5*k
            line(l+a,y,l+b,y)
            text(l+(a+b)/2,y-5,mark,12 if mark=="不显著" else 17,weight="bold")
    if i>=6:
        text(l+318,2020,"干预后时间（周）")
        for k,c in enumerate(palette):
            x=l+89+181*k
            ax.add_patch(Rectangle((x-13,2060),26,26,fc=c,ec="black",lw=2*unit))
            text(x+35,2073,["甲组","乙组","丙组"][k],28,"left")

# 响应比例区间，组别位置与右下原面板一致。
intervals=[[(0,0,10),(0,0,7),(0,0,28)],[(82,94.5,99),(81,92.2,98),None],
           [(74,88.5,96),(83,94,98),(72,93.7,99)],[(81,94,99),None,(67,89,97.5)],
           [(77,91,97.5),(77,93,98),(73,94,99)],[None,(66.5,92.3,99),(72,93.6,99)]]
for j,row in enumerate(intervals):
    for k,b in enumerate(row):
        if b is None: continue
        x=1080+106*j+13.25*(k-1)
        lo,mid,hi=1941-3.5*np.array(b)
        ax.plot([x,x],[lo,hi],lw=4*unit,color=palette[k],solid_capstyle="round")
        ax.scatter(x,mid,s=(13*unit)**2,c=[palette[k]],edgecolors="none",zorder=3)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

