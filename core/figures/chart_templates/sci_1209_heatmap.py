# -*- coding: utf-8 -*-
"""模拟数据流、分布和多通道信号。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, FancyBboxPatch, Ellipse, Polygon
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb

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
    base = ["#00a2d5","#97623f","#2ba22c","#c39dcc","#78b0e5","#006eb6",
            "#93c139","#ff9d13","#00a99d","#fac4d9","#96989a","#bfbfbf"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        base = [p[i%len(p)] for i in range(len(base))]
    return base, plt.get_cmap(os.getenv("NMA_FIG_CMAP") or "YlOrRd")

C, cmap = colors()
rng = np.random.default_rng(8741)
W,H = 2165,1784
fig = plt.figure(figsize=(W/160,H/160))
ax = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
ax.set_axis_off()
ink = "#231f20"

def label(x,y,s,size=23,align="center",bold=False,rot=0):
    ax.text(x,y,s,fontsize=size*.45,ha=align,va="center",weight="bold" if bold else "normal",
            rotation=rot,color="black" if bold else ink,linespacing=1.16,zorder=8)
def line(x,y,c=ink,lw=1.35,**kw):
    ax.plot(x,y,color=c,lw=lw*.45,solid_capstyle="butt",zorder=3,**kw)
def box(x,y,w,h,fc="none",ec=ink,lw=1.1,z=4):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=lw*.45,zorder=z))
def oval(x,y,w,h,fc,ec="none",lw=1.2):
    ax.add_patch(Ellipse((x,y),w,h,fc=fc,ec=ec,lw=lw*.45,zorder=5))
def arrow(x,y,X,Y,c="#444444",w=1.6):
    ax.annotate("",(X,Y),(x,y),arrowprops=dict(arrowstyle="-|>",color=c,lw=w*.45,shrinkA=0,shrinkB=0),zorder=6)
def pale(c,k=.3):
    return 1-(1-np.array(to_rgb(c)))*k

# 顶部输入节点与放大示意
for i,x in enumerate([102,404,705,1007,1309]):
    for sign in [-1,1]:
        line([x+sign*10,x+sign*37],[91,130],"#ccc")
        line([x+sign*34,x+sign*97],[175,234],"#ddd")
    for y in [68,45,22]:
        box(x-15,y,30,18,pale(C[4],.2),"#8d9196")
        oval(x,y+18,30,9,pale(C[4],.36),"#8d9196")
        oval(x,y,30,9,pale(C[4],.1),"#8d9196")
        oval(x+9,y+10,4,4,C[0])
    oval(x,155,87,64,pale(C[0],.20),C[0],1.8)
    ax.patches[-1].set_linestyle((0,(3,3)) if i else "-")
    for j,h in enumerate([11,24,33,20]):
        box(x-19+j*11,171-h,7,h,[C[3],C[4],C[0],C[3]][j],"none",z=6)
    ax.add_patch(FancyBboxPatch((x-102,215),205,238,boxstyle="round,pad=0,rounding_size=46",
        ec=C[4],fc="white",lw=.9,linestyle=(0,(10,8)) if i else "-",zorder=1))
    if i==0:
        label(x,241,"输入数据流",16)
        arrow(40,268,58,296)
    # 数据点、连接线和编号模块
    for j,(dx,dy) in enumerate([(-51,315),(5,275),(68,280)] if i==0 else [(-62,273),(5,270),(-36,325)]):
        X,Y=x+dx,dy-i*5
        t=np.linspace(-30,30,60)
        line(X+t,Y+5*np.sin(t/7),C[3],2)
        for k in [5,2,-1]:
            oval(X,Y+k,29,19,"#e9e8ec","#a458a8",.8)
            ax.patches[-1].angle=18 if j==2 else -18
    if i:
        oval(x-21,271-i*5,13,13,C[7])
        line([x-27,x-15],[264-i*5,278-i*5],ink,2)
    oval(x-31,302 if not i else 320-i*7,14,10,"#74675a")
    if i>=2:
        for dx,dy,c in [(-15,318,C[4]),(-4,328,C[8]),(5,330,C[7])]:
            oval(x+dx,dy-(i-2)*12,12,12,c)
    for j,c in enumerate([C[6],C[7],C[9],C[8]][:i]):
        y=287+45*j-max(0,i-2)*16
        line([x-45,x+40,x+40],[y+21,y+21,y+7],"#bdbdbd",2.8,ls=":")
        box(x+35,y,67,8,C[3] if j!=2 else C[10],lw=.8)
        box(x+84,y,18,8,c,lw=.8)
    y=[370,375,384,347,335][i]
    t=np.arange(25)
    line(x-10+t,y-3*np.sin(t/5),"gray",2)
    label(x+17,y-6,"编号 %03d"%(i+1),16,"left")
    if i>=3:
        line([x-1,x+61],[y+14,y+14],"#888",1.6,ls=":")
        for k in range(9):
            box(x+11+k*6,y+7,3,9,ink,"none")
    X=x-35-(25 if i==4 else 0)
    Y=[384,390,396,417,413][i]
    for dx,dy in [(-12,-19),(12,-19),(0,0),(-18,21),(18,21)]:
        line([X+dx,X],[Y+dy,Y],C[3],2)
        oval(X+dx,Y+dy,12,12,pale(C[3]),C[3])
for x,title,items in zip([251,555,858,1164,1479,1804],
        ["特征提取\n与标注","状态识别\n与标注","信号分类\n与标注","邻近数据\n关联","数据分组\n与汇总","数据整理\n与输出"],
        [["模块 01"],["通道 01","通道 02","模块 02"],["索引映射"],["关联计算"],["分组索引"],["标签 01","标签 02"]]):
    label(x,28,title,22)
    arrow(x-33,74,x+33,74,w=2.3)
    box(x-77,94,154,103,"#f8f8f8","none",z=1)
    if x in (858,1164,1479):
        label(x,119,items[0],21)
        if x==858:
            line([x-47,x+49],[151,151],ink,2)
            for k in range(7):
                line([x-44+k*15]*2,[151,169],ink,2.6)
            line([x+50,x+74],[159,149],"#fb73a9",4)
        elif x==1164:
            for a,b in [(-49,142),(-49,174),(36,158)]:
                oval(x+a,b,20,20,pale(C[4]),C[0] if a<0 else C[3],2)
            arrow(x-26,158,x+14,158,"#999")
        else:
            box(x-11,166,22,15,C[5],"none")
    else:
        for j,s in enumerate(items):
            y=145+(j-(len(items)-1)/2)*30
            oval(x-48 if x!=251 else x-38,y,20,15,["#818181",C[4],C[8]][j] if x!=251 else C[7])
            label(x+13,y,s,21)
# 节点矩阵及终端
for j in range(8):
    oval(1636,7+15*j,6,9,pale(C[0]),C[0],.8)
for d in [-1,1]:
    line([1636+d*18,1636+d*18,1636+d*6,1636+d*6],[32,67,83,108],"#555",2.7)
    line([1636,1636+d*60],[174,204],"#ccc")
    line([2010,2010+d*60],[174,204],"#ccc")
for j in range(10):
    for k in range(16):
        oval(1614-4*j+5.6*k,126+3.2*j+.65*k,5,3,"#ddd","#777",.7)
def poly(points,fc="white"):
    ax.add_patch(Polygon(points,fc=fc,ec="#484444",lw=.65,zorder=4))
poly([(1942,78),(1994,64),(1999,15),(2086,10),(2146,34),(2144,145),(2071,185),(1942,163)])
poly([(1942,78),(2080,76),(2080,181),(1942,163)])
poly([(2080,76),(2092,13),(2146,34),(2144,64)])
poly([(1998,68),(2007,22),(2077,18),(2069,71)],"#eee")
poly([(1950,84),(2067,89),(2067,175),(1950,158)],"#666")
poly([(1957,91),(2060,95),(2060,167),(1957,152)])
for j in range(2):
    box(2017,115+14*j,41,3,"#888")
for i,x in enumerate([1483,1848]):
    box(x,215,313,238,ec="#bbb")
    for j,s in enumerate(["特征数据","状态数据","信号数据","关联数据"]):
        y=251+j*55
        box(x+39,y-11,233,22,C[5] if not i else "none","none")
        if i:
            oval(x+38,y,31,20,C[8] if j==3 else "#c8b29b")
            box(x+234,y-11,26,22,C[5] if j!=3 else C[8],"none")
            box(x+262,y-10,29,20,C[8] if j==3 else "#c8b29b","none")
        a=x+54 if i else x+65
        box(a,y-9,180,18,C[10] if j==2 else C[3])
        if j<3:
            box(a+150,y-9,30,18,[C[6],C[7],C[9]][j])
            label(a+165,y-1,"%02d"%(j+1),18)
        label(a+(75 if j<3 else 90),y-1,s,17)

# 非对称分布及四分位框
for s,y in zip("abcde",[14,500,824,1159,1490]):
    label(3,y,s,31,"left",True)
label(470,500,"f",31,"left",True)
for i,(top,bottom,step,mu,sd,title) in enumerate([
    (506,681,39.8,[5.34,5.43,5.84,6.2],[.17,.16,.2,.14],"关联次数"),
    (810,986,57,[3.25,3.5,4.58,4.72],[.23,.2,.15,.1],"特征数据量"),
    (1153,1321,57,[3.27,3.55,5.02],[.22,.24,.11],"状态数据量"),
    (1484,1658,61,[3.92,4.04,4.13,4.23],[.17,.17,.18,.12],"信号数据量")]):
    end=348 if i==2 else 420
    line([170,170,end],[top,bottom,bottom],"black")
    label(76,(top+bottom)/2,title,22,rot=90)
    def pos(v):
        return bottom-[20,16,17,16][i]-(v-3)*step
    for k in range(3,7 if i==0 else 6):
        line([162,170],[pos(k)]*2)
        label(153,pos(k),f"$10^{k}$",25,"right")
    for j,(m,d) in enumerate(zip(mu,sd)):
        x=[208,206,195,208][i]+j*[63,61,65,63][i]
        lo,hi=[[(4.1,6.15),(4.62,6),(2.7,6.6),(4.87,6.68)],
               [(2.87,4.42),(3,4.35),(2.9,5.67),(3.94,4.98)],
               [(2.87,4.92),(2.87,5.5),(4.23,5.38)],
               [(2.91,4.75),(2.92,5.46),(2.85,5.01),(2.96,4.64)]][i][j]
        v=np.linspace(lo,hi,241)
        z=(v-m)/d
        r=(.81*np.exp(-.5*(z+.25*np.sin(2*z+j))**2)+.19*np.exp(-abs(z)*.54))
        r*=1.09*([18,19,17,22] if i==0 else [12,10,14,22] if i==1 else [13,10,23] if i==2 else [13,16,14,22])[j]/r.max()
        ax.fill_betweenx(pos(v),x-r,x+r,fc=C[11],ec="black",lw=.75,zorder=2)
        line([x,x],[pos(m-1.8*d),pos(m+2*d)],ink,2)
        box(x-3.2,pos(m+.72*d),6.4,step*d*1.44,"white",ink,1.6)
        box(x-3.2,pos(m)-.8,6.4,1.6,ink,"none",z=6)
        line([x,x],[bottom,bottom+7])
        label(x-27,bottom+47,["基准组","对照组","联合组","汇总组"][j if i!=2 or j<2 else 3],19,rot=45)

# 双窗口模拟矩阵及同步通道
for y,s in [(628,"汇总模型\n关联强度"),(788,"参考通道 · 特征强度"),(830,"汇总通道 · 特征强度"),
            (928,"独立记录"),(1073,"参考通道 · 状态强度"),(1117,"汇总通道 · 状态强度"),
            (1217,"独立记录"),(1370,"汇总通道 · 信号强度"),(1467,"独立记录"),(1545,"索引区段")]:
    label(707,y,s,22,"right")
for col,x in enumerate([722,1415]):
    w=656
    line([x,x+w],[535,535])
    for j in range(6):
        a=x+w*j/5
        line([a,a],[527,535])
        if j<5:
            label(a,504,f"{10000*col+200*j:,}"+(" 点" if j==4 else ""),23)
    yy,xx=np.mgrid[0:176,0:w]
    d=175-yy
    u,v=xx+d,xx-d
    mat=.65-.31*(d/175)**.48
    for q in [u,v]:
        mat+=.048*np.cos(q/45+col)+.033*np.sin(q/21)+.026*np.sin(q/7)
        r=rng.normal(0,.078,(259,259))
        mat+=r[(u//4)%259,(v//4)%259]*.58
    for k in ([112,289,610] if not col else [30,197,547]):
        mat-=.15*(np.abs(xx-k)<d)
    mat+=rng.normal(0,.093,d.shape)+.3*np.exp(-d/7)
    for k in ([112,610,732] if not col else [4,30,547]):
        mat[np.abs(abs(xx-k)-d)<1.7]=np.nan
    ax.imshow(mat,extent=(x,x+w,721,545),aspect="auto",cmap=cmap,vmin=.05,vmax=.89,interpolation="nearest")
    box(x,545,w,176)
    for n,(y,c) in enumerate(zip([767,1056,1346],C)):
        box(x,y,w,245)
        t=np.arange(w)
        if n==0:
            peaks=[(298,8,1),(365,3,1.45)] if not col else [(182,13,.82),(220,9,.4),(113,1,.84)]
        elif n==1:
            peaks=[(392,4,.13),(287,1,.2)] if not col else [(201,24,.89),(175,10,.44),(226,8,.3)]
        else:
            peaks=[(296, .75,2),(308,6,.15),(378,2,.24)] if not col else [(98,8,1),(296,9,.85),(518,1,.38)]
        activity=sum(a*np.exp(-.5*((t-b)/s)**2) for b,s,a in peaks)
        for j in range(2 if n<2 else 1):
            baseline=y+(43+j*44 if n!=2 else 48)
            h=(activity+[.048,.32,.004][n]*(1+.16*np.sin(.04*t)))*rng.gamma([1.2,8,.75][n],1,w)
            if n==0:
                h[rng.integers(0,w,38)]+=rng.uniform(.1,1,38)
            h=np.convolve(h,[.22,.56,.22],mode="same")
            h*=([41,33] if n==0 else [39,28] if n==1 else [37])[j]/max(h.max(),[2,13,.1][n])
            ax.fill_between(t+x,baseline-h,baseline,color=c,lw=.52)
            lim=[["2","1.5"],["6","0.8"],["2.7" if col else "11"]][n][j]
            label(x+6,y+16+44*j,"(0,"+lim+")",22,"left")
        count=[4300,12000,490][n]
        p=activity+[.063,.71,.007][n]
        X=x+1+rng.choice(w-3,count,p=p[:-3]/p[:-3].sum())
        Y=rng.uniform(y+(91 if n<2 else 54),y+(243 if n<2 else 189),count)
        pts=np.column_stack([X,Y])
        ax.add_collection(LineCollection(np.stack([pts,pts+[2.1,0]],axis=1),colors=c,linewidths=.34,alpha=.8))
    ranges=[(0,265),(271,340),(373,475)] if not col else [(77,126),(148,241),(277,326),(474,625)]
    for j,(a,b) in enumerate(ranges):
        line([x+a,x+b],[1546,1546],"black",3)
        for u in rng.integers(a,b-4,int((b-a)/11)+4):
            box(x+u,1537,4,18,"black","none")
        label(x+(a+b)/2,1570,f"区段 {col*3+j+1:02d}",18)
    label(x,1617,f"窗口 {col+1}    {10000*col:,}–{10000*col+1000:,} 点",22,"left")
ax.imshow(np.linspace(1,0,100)[:,None],extent=(2116,2133,686,587),aspect="auto",cmap=cmap)
box(2116,587,17,99)
label(2089,635,"归一化关联强度",21,rot=90)
label(2149,598,"1",20)
label(2149,677,"0",20)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

