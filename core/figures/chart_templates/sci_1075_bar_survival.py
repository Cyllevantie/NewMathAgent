# -*- coding: utf-8 -*-
"""多条件信号分布和统计量。点云按参考分布模拟，统计值为图中估读值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter
from matplotlib.patches import Polygon, Rectangle, Circle, Ellipse, FancyArrowPatch

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix","font.size":10,"axes.linewidth":.65})
W,H=1534,2158
fig=plt.figure(figsize=(W/144,H/144),facecolor="white")
rng=np.random.default_rng(8603)
colors=["#595959","#ff8080","#ff3333","#000000","#0000ff","#008000","#d3d3d3","#8ebff7","#079968","#ff0000","#0000cc","#008097"]
if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
cmap=plt.get_cmap(os.environ.get("NMA_FIG_CMAP") or "jet")
def axes(x,y,w,h):
    return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
def label(x,y,s,size=20,rot=0,ha="center",**kw):
    fig.text(x/W,1-y/H,s,fontsize=size/2,rotation=rot,ha=ha,va="center",**kw)
def line(x,y,X,Y,arrow=False,lw=1):
    style="Simple,tail_width=0.9,head_width=4.5,head_length=5.8" if arrow else "-"
    fig.add_artist(FancyArrowPatch((x/W,1-y/H),(X/W,1-Y/H),transform=fig.transFigure,
                   color="#171717",arrowstyle=style,shrinkA=0,shrinkB=0,lw=0 if arrow else lw))
def dot(x,y,c,marker="o",ec="none",ms=5):
    fig.add_artist(plt.Line2D([x/W],[1-y/H],ls="",marker=marker,ms=ms,mfc=c,mec=ec,mew=.6,transform=fig.transFigure))
for letter,x,y in zip("abcdefghijklmn",[10,788,788,11,860,10,1226,10,852,1132,11,688,953,1264],[15,15,306,722,722,1058,722,1364,1311,1311,1743,1743,1743,1743]):
    label(x,y,letter,32,weight="bold",family="DejaVu Sans")
# 每个点云成分由中心、横纵标准差和相关系数描述，局部密度决定颜色。
def cloud(ax,components):
    pts=[]
    for n,x,y,s,t,r in components:
        a,b=rng.normal(size=(2,n))
        pts.append([x+s*a,y+t*(a*r+b*np.sqrt(1-r*r))])
    x,y=np.hstack(pts)
    grid=np.histogram2d(x,y,bins=166,range=[[0,166],[0,166]])[0]
    hist=gaussian_filter(grid,1.25)
    dens=hist[x.astype(int).clip(0,165),y.astype(int).clip(0,165)]
    z=(dens/max(dens.max(),3.8))**.94
    ix=np.argsort(z)
    ax.scatter(x[ix],y[ix],s=.27,marker="s",lw=0,c=z[ix],cmap=cmap,vmin=-.115,vmax=1.06)
def panel(x,y,kind,i,value,showy=False,showx=True,col="black"):
    ax=axes(x,y,165,165)
    ax.set(xlim=(0,165),ylim=(165,0))
    xs=[5,36,85,118,150] if kind in "ah" else [5,44,83,116,147]
    ys=[151,130,80,49,18] if kind in "ah" else [154,120,81,43,8]
    ticks=["$10^{-4}$","0","$10^{4}$","$10^{5}$","$10^{6}$"]
    ax.set_xticks(xs,ticks if showx else [],fontsize=7.6,rotation=48,ha="right",rotation_mode="anchor")
    ax.set_yticks(ys,ticks if showy else [])
    ax.tick_params(length=2.3,pad=4,width=.65)
    for axis,loc in [(ax.xaxis,xs),(ax.yaxis,ys)]:
        axis.set_ticks(np.unique(np.concatenate([a+(b-a)*np.log10(np.arange(2,10)) for a,b in zip(loc,loc[1:])])),minor=True)
    ax.tick_params(which="minor",length=1.15,width=.45)
    if kind=="a":
        group=[(90,143,105,1.7,39,0),(9,95,66,34,28,0)]
        if i in [3,4]:
            cx,cy=[(100,50),(105,39)][i-3]
            group=[(300,cx+5,cy+4,16,11,.2),(125,142,66,1.6,18,0),
                   (180,142,65,1.8,52,0) if i==3 else (32,145,118,2,40,0)]
            for j,n in enumerate([150,365,510,455,300,140]):
                group.append((n,cx-20+8*j,cy+abs(2-j),3-j*.26,6+j*.65,-.06))
        elif i==7:
            group=[(300,110,45,14,8,.28),(300,143,108,2,37,0)]
        elif i in (6,8):
            group=group[:1]
        cloud(ax,group)
        gate=[(65,20),(135.5,20),(135.5,96),(65,96)]
    elif kind=="h":
        group=[(255,139,106,2.4,35,0),(7,120,60,8,10,0)] if i==0 else [(400,97,59,4.6,9,.1),(19,79,57,19,14,0)]
        cloud(ax,group)
        gate=[(34,25),(129,25),(129,103),(34,103)]
    else:
        if kind=="d":
            group=[(4900,47,110,3.4,10,0),(3100,55,112,7,11,-.12),(450,66,96,10,11,-.1),(24,64,66,36,24,-.1)]
            band=(81,62,9,9,-.93)
            gate=[(63,72),(67,53),(86,33),(112,27),(103,53),(71,76)]
        elif kind=="f":
            group=[(6000,48,104,4.6,8,0),(780,52,94,9,10,-.28),(100,63,64,18,23,.15)]
            band=(84,60,11,10,-.979)
            gate=[(59,82),(104,33),(130,22),(122,45),(67,89)]
        else:
            group=[(3700,33,131,4,3,-.2),(540,41,125,8,6,-.5),(91,45,111,19,14,0)]
            band=(72,98,11,10,-.961)
            gate=[(49,113),(79,74),(99,59),(113,53),(121,62),(85,103),(57,120)]
        group.append((round(float(value)*82),*band))
        cloud(ax,group)
        ax.text(10,22,["甲组","乙组","丙组","丁组"][i] if kind!="k" else "信号阳性",va="center")
    ax.add_patch(Polygon(gate,closed=True,fill=False,edgecolor=col,lw=.65))
    ax.text(*{"a":(15,143),"h":(13,142),"d":(113,71),"f":(115,70),"k":(128,75)}[kind],value,va="center")
def signals(y,end,name="信号强度",x=21):
    label(x,y-84,name,19,90)
    line(x,y-131,x,y-218,True)
    label(123,y+24,name,19)
    line(172,y+24,end,y+24,True)
label(42,26,"预筛选：系统 01（指标 01、02、03 均为阳性）",19,ha="left")
for i,value in enumerate(["2.1","0","1.8","94.6","98.7","5.0","0","40.7","0"]):
    r,c=divmod(i,3)
    x,y=[190,374,562][c],[78,263,447][r]
    panel(x,y,"a",i,value,c==0,r==2)
    if r==0: label(x+82,60,"类别 0"+str(c+1))
    if c==0: label(87,y+82,["初始","区域 01","区域 02"][r],20,90)
label(56,178,"未处理",20,90)
line(72,261,72,630)
label(52,457,"方案 01",20,90)
label(116,590,"指标 04",19,90)
line(116,549,116,75,True)
label(199,684,"指标 05",19)
line(243,684,725,684,True)
# 流程示意
label(885,77,"方案 01")
line(887,131,1016,131,True)
for v,x in enumerate([887,988]):
    line(x,121 if not v else 131,x,141)
    label(x,157,str(v*2))
fig.add_artist(FancyArrowPatch((888/W,1-93/H),(888/W,1-118/H),color=colors[9],arrowstyle="simple",mutation_scale=7,lw=0,transform=fig.transFigure))
fig.add_artist(FancyArrowPatch((988/W,1-131/H),(1024/W,1-70/H),connectionstyle="arc3,rad=-.17",arrowstyle="simple",mutation_scale=7,color="k",lw=0,transform=fig.transFigure))
label(1151,42,"区域 01 / 区域 02")
line(1015,59,1286,59)
label(1151,75,"类别 01、02 或 03")
icon=axes(818,150,117,81)
icon.set(xlim=(0,117),ylim=(81,0))
icon.axis("off")
icon.plot([2,8,16,23,33,46],[25,36,44,50,54,55],lw=1.4,color="#c69f99")
for x,y in [(40,60),(67,61),(88,60)]:
    icon.plot([x,x-5,x+1],[y,y+14,y+16],lw=2,color="#bf9f97")
for x,y,w,h,a in [(65,54,51,30,-6),(90,50,32,20,-19),(103,47,21,10,0),(84,42,9,11,0)]:
    icon.add_patch(Ellipse((x,y),w,h,angle=a,fc="#86817f"))
icon.plot(102,46,"k.",ms=1)
icon.plot([61,87],[61,34],color="#444444",lw=.45)
icon.plot([85,108],[37,13],color="#bcd7e4",lw=4)
icon.plot([78,84],[43,37],color="#56bcb2",lw=2)
for j,x in enumerate([1091,1157,1217]):
    ax=axes(x-31,92,62,62)
    ax.set(xlim=(-1,1),ylim=(-1,1))
    ax.axis("off")
    color=["#6db65d","#65a9de","#ebb557"][j]
    t=np.linspace(0,2*np.pi,250)
    radius=.55+.38*np.maximum(np.cos(9*t+.7),0)**10 if j!=2 else .68
    ax.fill(radius*np.cos(t),radius*np.sin(t),facecolor=color+"36",edgecolor=color,lw=.3)
    ax.add_patch(Circle((-.03,.02),.31 if j!=2 else .42,color=color,alpha=.38,lw=0))
label(1157,158,"+")
label(1157,193,"与初始样本 01\n共同处理",19)
line(1158,226,1403,226,True)
for x,v in [(1158,"0"),(1365,"3")]:
    line(x,226,x,238)
    label(x,253,v)
label(1395,205,"天")
def chart(x,y,w,h,lim,step,title):
    ax=axes(x,y,w,h)
    ax.set_ylim(0,lim)
    ax.set_yticks(np.arange(0,lim+step*.1,step))
    ax.spines[["top","right"]].set_visible(False)
    ax.tick_params(length=5,width=.65,pad=4)
    ax.set_ylabel(title,labelpad=5)
    return ax
def summary(ax,x,vals,col,width=.21,bar=None,edge="none",s=28):
    mean=np.mean(vals)
    err=np.std(vals,ddof=1)
    if bar is not None:
        ax.bar(x,mean,width,fc=bar,ec="k",lw=.7)
    ax.errorbar(x,mean,yerr=err,fmt="none",ecolor="k" if bar else "#888888",lw=.6,capsize=width*13,capthick=.6)
    if bar is None: ax.plot([x-width/2,x+width/2],[mean,mean],lw=.7,color="k")
    offs=np.linspace(-width*.32,width*.32,len(vals))
    ax.scatter(x+rng.permutation(offs),vals,c=col,s=s,ec=edge,lw=.6,zorder=4,clip_on=False)
def sig(x,X,y,s):
    line(x,y,X,y,False,.65)
    label((x+X)/2,y-11,s,16 if s=="无差异" else 18)
for j,x in enumerate([864,1215]):
    ax=chart(x,346-4*j,211,237,0.8 if j else 60,.2 if j else 20,"响应样本 01 数量（×10³）")
    ax.set_xlim(-.45,2.45)
    ax.set_xticks(range(3),["类别 01","类别 02","类别 03"],fontsize=9)
    label(x+105,323,"区域 0"+str(j+1))
    values=[[ [13,9,12,33,18.5,12.5],[16,49,46,18,46.5,18.5],[0,0,0,2,0,0] ],
            [[0]*6,[0,.15,.63,.54,.025,0],[0]*6]][j]
    for k,a in enumerate(values):
        summary(ax,k-.19,[0,0,0,0,.016 if j and k==2 else 0],colors[0],.22,colors[0],"k",17)
        summary(ax,k+.19,a,colors[2],.22,colors[1],"k",17)
for x,y,s in [(900,432,"**"),(971,371,"***"),(1043,556,"无差异"),(1250,558,"无差异"),(1326,375,"P = 0.185"),(1395,559,"无差异")]:
    sig(x-17,x+17,y,s)
for x,idx,name in [(966,0,"未处理组"),(1151,1,"方案 01")]:
    dot(x,651,colors[idx],"s","k",6)
    label(x+16,651,name,ha="left")
label(36,736,"预筛选：指标 06 阴性，指标 07、08、03 阳性",19,ha="left")
groups=["甲组","乙组","丙组","丁组"]
for kind,y,vals in [("d",784,["0.0","10.4","0.0","8.6"]),("f",1085,["0.3","21.2","26.6","13.8"])]:
    for i,x in enumerate([92,275,459,642]):
        panel(x,y,kind,i,vals[i],i==0)
    label(175,y-18,"对照方案 02" if kind=="d" else "失效方案 01")
    label(543,y-25,"测试方案 02" if kind=="d" else "测试方案 01")
    line(279,y-9,807,y-9)
    signals(y+218,805)
ax=chart(922,794,253,290,15,5,"指标 04、09、10 阳性比例（%）")
ax.set_xlim(-.46,1.46)
ax.set_xticks([0,1],["对照\n方案 02","测试\n方案 02"])
for i,c in enumerate([3,4,5]):
    dot(944,798+26*i,colors[c])
    label(958,798+26*i,groups[i+1],ha="left")
    summary(ax,(i-1)*.273,[[0],[0,.06,.02,.1,0],[0,.1]][i] if i else [0,0],colors[c],.18)
    summary(ax,1+(i-1)*.273,[[10.3,4.3,3.3,3.3,2,1.5,1.8,2],[0,.08,.12,.05,0,.05],[13.3,8.6,5.7,5.4,5.9,4.4,1.7]][i],colors[c],.18)
label(1048,751,"测试方案 02")
sig(1058,1163,790,"无差异")
sig(1058,1104,812,"*")
sig(1112,1162,812,"**")
ax=chart(1296,805,230,274,60,20,"指标 04、09、10 阳性比例（%）")
ax.set_xlim(-.6,3.5)
ax.set_xticks(range(4),groups,rotation=45,ha="right",rotation_mode="anchor")
for i,a in enumerate([[.3,.6,.5,.2,.1,.4,.3,.3],[51.5,36.5,31.5,32,27,25.5,20.6,18.7,15.5],[41.5,39,36.5,36.5,33,26,24,22,22,19.5],[27.5,25,22.5,22.5,20,19,18.5,16,14,13,13.5]]):
    summary(ax,i,a,["gray",colors[3],colors[4],colors[8]][i],.65,s=25)
label(1414,751,"测试方案 01")
sig(1389,1500,806,"*")
sig(1389,1437,829,"无差异")
sig(1447,1499,829,"**")
label(1328,1172,"失效\n方案 01",19)
line(1369,1170,1524,1170)
label(1447,1189,"测试方案 01")
label(51,1377,"预筛选：系统 01（指标 01、02、03 均为阳性）",19,ha="left")
label(168,1404,"未处理组")
label(542,1404,"测试方案 01")
line(83,1421,251,1421)
line(271,1421,813,1421)
for i,x in enumerate([87,273,459,645]):
    label(x+82,1441,groups[i])
    panel(x,1457,"h",i,"100" if i else "1.4",i==0,col=["black","black","#0098ff","#00cc88"][i])
line(14,1564,14,1457,True)
label(14,1598,"指标 04",19,90)
line(144,1697,808,1697,True)
label(104,1697,"指标 05",19)
ax=chart(938,1370,151,254,100,20,"样本 01 响应比例（%）")
ax.set_xlim(-.48,3.65)
ax.set_xticks(range(4),["对照",*groups[1:]],fontsize=8,rotation=56,ha="right",rotation_mode="anchor")
for i in range(4):
    summary(ax,i,[0,.3,.9] if i==0 else [100,99.5,99,100,99.7,100],colors[6+max(0,i-1)],.56,colors[6+max(0,i-1)],"black",8)
sig(984,1080,1338,"无差异")
sig(986,1025,1361,"无差异")
ax=chart(1214,1371,315,252,100,20,"样本 01 各轮次占比（%）")
ax.set_xlim(-.55,5.6)
ax.set_xticks(range(6))
ax.set_xlabel("运行轮次",labelpad=5)
label(1371,1350,"第 2 天")
for i in range(3):
    col=colors[6+i]
    dot(1232,1383+31*i,col,"o","black",5.5)
    label(1247,1383+31*i,groups[i+1],ha="left")
    for k,a in enumerate([[0]*6,[0]*6,[0,.3,0,0,.2,0],[5,4,6,7,4,6],[[86,82,84,75,72,59],[82,85,82,77,65],[85,85,79,64,57,50]][i],[[30,19,14,9,8,5],[25,16,14,7,5,5],[40,32,27,9,5,6]][i]]):
        summary(ax,k+(i-1)*.29,a,"black",.2,col,s=4)
for x,y in [(1329,1421),(1375,1460)]:
    line(x,1379,x,y,lw=.65)
    label(x+22,(1379+y)/2,"无差异",14)
label(46,1783,"预筛选：指标 06 阴性，指标 07、08、03 阳性",19,ha="left")
label(270,1816,"测试方案 01")
line(92,1833,448,1833)
label(553,1815,"未处理组")
for i,x in enumerate([93,282,471]):
    label(x+82,1849,"条件 01" if i else "未干预")
    panel(x,1864,"k",i,["4.6","0.3","0.1"][i],i==0)
signals(2080,636)
for j,(x,y,w,limit,step) in enumerate([(758,1788,177,5,1),(1051,1786,178,2,.5),(1348,1769,178,4,1)]):
    ax=chart(x,y,w,264 if j<2 else 265,limit,step,"指标 10 阳性\n样本占比（%）")
    data=[[[4.56,3.22,2.52,1.96,2.05],[.25,.28,.28,.27],[.02,.14,.19,.12]],[[1.58,1.34,.95,.90,.46],[.2,.16,.04,.04]],[[.02,.07,.03],[3.2,2.48,2.05,1.92,1.55,1.3,1.05],[3.25,2.72,2.68,2.46,1.74,1.64,1.6,1.1]]][j]
    ax.set_xlim(-.65,len(data)-.32)
    for i,a in enumerate(data):
        summary(ax,i,a,[[colors[3],colors[9],"gray"],[colors[3],colors[9]],[colors[0],colors[10],colors[11]]][j][i],.66,s=36)
    if j==0:
        ax.set_xticks(range(3),["−\n+","＋\n＋","＋\n−"])
        label(750,2092,"条件 01\n方案 01",19,ha="right")
    elif j==1:
        ax.set_xticks(range(2),["未干预","条件 01"])
    else:
        ax.set_xticks(range(3),["未处理组","丙组","丙丁组合"],fontsize=8.4,rotation=55,ha="right",rotation_mode="anchor")
sig(778,907,1778,"***")
sig(778,839,1798,"***")
sig(846,907,1798,"无差异")
sig(1088,1194,1813,"**")
sig(1436,1489,1787,"无差异")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.035,facecolor="#FFFFFF")
plt.close(fig)


