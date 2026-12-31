# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, Polygon, FancyBboxPatch
from matplotlib.ticker import LogLocator, NullFormatter

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],
                     "axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix",
                     "axes.linewidth":.95,"font.size":10.2,"xtick.major.size":3,"ytick.major.size":2,
                     "xtick.major.pad":1.5,"ytick.major.pad":1.5})
def _resolve_colors():
    base = ["#2378b3","#f57e21","#30a04a","#de832c","#3678a4","#fbd7af","#ef9196","#f2dfef","#eff3d9","#810883","#365d14"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i%len(p)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.1,.95,len(base)))
    return base

blue,orange,green,ochre,steel,peach,pink,lilac,lime,violet,olive = _resolve_colors()
colors=[blue,orange,green]
rng=np.random.default_rng(8851)
W,H=1500,1344
fig=plt.figure(figsize=(15,13.44))
page=fig.add_axes([0,0,1,1])
page.set(xlim=(0,W),ylim=(H,0))
page.axis("off")
page.set_zorder(5)
def txt(x,y,s,size=15,align="center",bold=False,**kw):
    page.text(x,y,s,ha=align,va="center",fontsize=size*.72,weight="bold" if bold else "normal",**kw)
def line(x,y,u,v,c="black",w=1.2):
    page.plot([x,u],[y,v],lw=w,c=c,solid_capstyle="butt")
def arrow(x,y,u,v):
    page.annotate("",(u,v),(x,y),arrowprops=dict(arrowstyle="-|>",lw=1.25,color="black",shrinkA=0,shrinkB=0,mutation_scale=10))
def rect(x,y,w,h,fc,ec="black",r=0,lw=.85):
    page.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",facecolor=fc,edgecolor=ec,lw=lw))
def oval(x,y,w,h,fc,ec,lw=.65):
    page.add_patch(Ellipse((x,y),w,h,facecolor=fc,ec=ec,lw=lw,zorder=2))
def poly(xy,fc,ec="black",z=2):
    page.add_patch(Polygon(xy,fc=fc,ec=ec,lw=.8,zorder=z))
def panel(x,y,r,b,yl,top,xt,labels,log=False,low=0):
    a=fig.add_axes([x/W,1-b/H,(r-x)/W,(b-y)/H])
    if log:
        a.set_yscale("log")
        a.yaxis.set_major_locator(LogLocator(base=10,numticks=12))
        a.yaxis.set_minor_formatter(NullFormatter())
    a.set_ylim(low,top)
    a.set_ylabel(yl,fontsize=10.8,labelpad=4)
    if log:
        a.set_yticks(10.0**np.arange(np.ceil(np.log10(low)),np.floor(np.log10(top))+1))
    else:
        step={2370:500,675:100,312:50,.15:.02,.77:.1,.85:.1}[top]
        a.set_yticks(np.arange(0,top,step))
    a.set_xticks(xt,labels,fontsize=11)
    a.tick_params(axis="y",labelsize=9.7)
    return a
def key(x,y,w,h,labels,cols,vertical=False,step=22):
    rect(x,y,w,h,"white","#cfcfcf",2)
    for i,(s,c) in enumerate(zip(labels,cols)):
        if vertical:
            rect(x+w/2-6,y+7+i*step,12,12,c,c)
            txt(x+w/2,y+31+i*step,s,14)
        else:
            rect(x+7,y+7+i*step,27,9,c,c)
            txt(x+40,y+11+i*step,s,15,"left")
for s,(x,y) in zip("ABCDEFGH",[(1,12),(682,12),(1,339),(572,338),(7,683),(572,683),(6,1038),(563,1038)]):
    txt(x,y,s,28,"left",True,fontfamily="DejaVu Sans")

# A 双路径流程与可调模块
for cx,cy,ang,fc,ec,inner in [(122,72,.45,peach,"#e9ad72","#efb790"),(62,219,-.55,pink,"#e75b62","#cd646d")]:
    for k in range(33):
        t=2.4*k
        u,v=8.2*np.sqrt(k)*np.cos(t),7.6*np.sqrt(k)*np.sin(t)
        x,y=cx+u*np.cos(ang)-v*np.sin(ang),cy+u*np.sin(ang)+v*np.cos(ang)
        oval(x,y,21,21,fc,ec,.5)
        oval(x+rng.uniform(-2,2),y,11,11,inner,ec,.4)
txt(125,138,"系统乙·接口组")
txt(62,299,"接口组或基准组\n系统甲")
for x,y,u,label in [(192,67,287,"信号导入"),(305,67,342,"72时"),(349,67,385,"48时"),(395,67,431,"48时"),
                    (129,224,224,"脉冲导入"),(236,224,273,"72时"),(280,224,316,"72时")]:
    arrow(x,y,u,y)
    txt((x+u)/2,y-17,label)
txt(236,103,"模式一或模式二\n重排控制\n模块")
txt(369,94,"采集样本\n第3、5、7天")
txt(174,263,"模式一或模式二\n重排控制\n模块")
txt(279,254,"采集样本\n第3、6天")
txt(422,158,"第3天限流后扩增")
rect(336,169,127,113,"#edf3fb","none")
line(324,224,347,224)
line(347,182,347,265)
for i,n in enumerate(["5万","1万","5千","1千"]):
    y=182+i*27.6
    arrow(347,y,392,y)
    txt(430,y,n+"单元")
    arrow(466,y,512,y)
for x,y in [(531,87),(612,243)]:
    txt(x+3,y-53,"批量信号采集\n（识别重排）")
    line(x-78,y,x+79,y,w=2.3)
    for d,c,s in [(-1,"#bf7b1d","区2"),(1,"#7f9ad6","区1")]:
        poly([(x+d*u,y+v) for u,v in [(37,-10),(60,-10),(71,0),(60,10),(37,10)]],"white",c)
        txt(x+d*52,y,s,12)
        rect(x+(20 if d==1 else -33),y-13,13,26,"#008b8b" if d==1 else "#bd408c")
        line(x+64*d,y+21*d,x+82*d,y+36*d,"black" if d==1 else blue,2.5)
        line(x+64*d,y+21*d,x+41*d,y+21*d,c,2)
        line(x+41*d,y+21*d,x+51*d,y+28*d,c,2)
    poly([(x-16,y),(x,y-16),(x+16,y),(x,y+16)],"#c74a4a")

# B 各阶段累计条数，自下而上为两次独有与共有
for j,values in enumerate([[[160,398,0,0,0,0,674,480],[397,465,1,0,0,0,1149,1066],[92,84,0,0,0,0,436,490]],
                          [[0,0,266,60,32],[0,0,234,177,82],[0,0,143,74,56]]]):
    x,right=(1216,1477) if j else (776,1178)
    n=len(values[0])
    idx=np.arange(n)
    a=panel(x,12,right,255,"重排标识数量" if not j else "",675 if j else 2370,idx,["3天","5天","3天","5天","7天"] if j else ["3天","6天"]*4)
    a.set_xlim(-.78,n-.22)
    bottom=np.zeros(n)
    for vals,c in zip(values,colors):
        a.bar(idx,vals,.78,bottom=bottom,color=c,ec=c,lw=.65)
        bottom+=vals
    for i,v in enumerate(bottom):
        a.text(i,a.get_ylim()[1]*.029,str(int(v)),ha="center",va="center",color="white" if v>1 else "black")
    for k in range(n//2):
        u=x+(2*k+1.28+0.5*j*k)*(right-x)/(n+.56)
        line(u-29-24*j*k,279,u+29+24*j*k,279)
        txt(u,292,"模式一" if k%2==0 else "模式二")
    for lo,hi,s in ([(1247,1450,"系统乙 接口组")] if j else [(811,959,"系统甲 基准组"),(994,1146,"系统甲 接口组")]):
        line(lo,304,hi,304)
        txt((lo+hi)/2,316,s)
key(781,19,146,70,["仅第1批","仅第2批","两批共有"],colors)

# C
idx=np.arange(12)
a=panel(66,342,559,610,"重排标识数量",312,idx,list("甲甲乙")*4)
a.set_xlim(-.5,11.5)
for i,v in enumerate([1,51,65,6,111,126,6,201,166,9,160,296]):
    a.bar(i,v,.80,color=steel if i%3==0 else ochre)
    a.text(i,11 if v>10 else v+10,str(v),ha="center",va="center",color="white" if v>10 else "black")
key(72,351,174,53,["系统甲 基准组 模式一","系统甲 接口组 模式二"],[steel,ochre])
txt(47,626,"群组",14)
txt(48,652,"规模",14)
for i,s in enumerate(["1千","5千","1万","5万"]):
    u=128+i*123.2
    line(u-57,638,u+58,638)
    txt(u,652,s)
    
# D 对数轴的箱须五数概括及离散测量点
stats=[
[(6,6.68,6.93,7.18,7.36),(5.65,6.53,6.80,7.15,7.34),(5.64,5.64,5.65,5.66,5.67),
 (6.3,6.79,7.04,7.29,7.46),(6.4,6.87,7.12,7.33,7.49),(5.82,6.55,6.82,7.24,7.46)],
[(5.47,5.60,5.68,6.18,6.41),(5.10,5.34,5.48,5.78,5.96),(5.10,5.32,5.48,5.70,5.85),
 (4.20,5.66,5.95,6.12,6.24),(5.06,5.77,6.03,6.15,6.22),(5.06,5.84,6.08,6.19,6.23)]]
def title(x,y,j,label):
    txt(x,y,("系统乙" if j else "系统甲")+" 接口组 模式二，"+label,15,bold=True)
for j,x in enumerate([633,1043]):
    title(x+186,350,j,"按计数加权的规模")
    a=panel(x,362,x+372,634,"规模（单位）" if not j else "",10**(7.61 if j else 9.36),np.arange(6),
            ["3天","5天","7天"]*2 if j else ["3天","6天","限流后"]*2,True,10**(3.86 if j else 3.34))
    a.set_xlim(-.5,5.5)
    for i,(lo,q1,med,q3,hi) in enumerate(stats[j]):
        if not j:
            z=rng.normal([7.32,7.2,7.35,7.38,7.42,7.34][i],.50,[300,266,134,285,256,183][i])
            z=np.r_[z,np.repeat([5.65,6.0,6.35,6.68,6.81,7.02],[6,4,6,12,9,11] if i!=2 else [87,4,0,28,13,3])]
            if i==0: z=np.r_[z,3.56,3.56]
            if i>=3: z=np.r_[z,[5.8,5.9,6.1]*3,[4.56,4.85,5.28]*3 if i==3 else [4.85]*3 if i==4 else [5.7]*6]
            z=z[z<8.37]
        else:
            levels=[4,4.2,4.33,5.05,5.34,5.55,5.69,5.83,5.99,6.11,6.26,6.38,6.46,6.57,6.68,6.80,6.94,7.07,7.17]
            z=np.repeat(levels,[[0,0,3,5,10,4,12,10,9,9,9,14,15,14,11,7,3,2,1],
                [0,0,3,5,5,4,4,6,4,3,7,5,5,4,2,6,4,3,0],[0,0,3,4,2,3,2,2,4,0,4,2,1,4,2,2,0,0,0],
                [5,4,0,4,6,8,3,0,8,9,14,9,6,8,10,5,3,1,0],[3,3,0,4,4,5,0,0,7,4,7,4,3,7,4,4,2,0,0],
                [3,3,0,4,3,4,0,4,5,6,6,0,2,1,3,2,0,2,0]][i])
            z+=rng.normal(0,np.where(z>6.3,.026,.008))
        a.scatter(i+rng.uniform(-.23,.23,len(z)),10**z,s=8,fc=colors[i//3],ec="white",linewidth=.13,alpha=.87)
        a.bxp([dict(whislo=10**lo,q1=10**q1,med=10**med,q3=10**q3,whishi=10**hi,fliers=[])],
              positions=[i],widths=.70,manage_ticks=False,medianprops={"color":"black","lw":1.1})
    for k,p in enumerate([["< 0.0001","= 0.2"],["= 0.082","= 0.99"]][j]):
        u=x+92+186*k
        txt(u,374,"P 值 "+p)
        line(u-65,385,u+65,385,w=1.6)
key(1424,443,74,88,["缺失","反转"],colors,True,41)

# E 分段结构与计数占比
for y in (719,825):
    rect(61,y,26,138 if y==825 else 106,lilac,violet,13,1.2)
oval(74,826,17,27,lilac,violet,1.2)
for y in [781,880]:
    poly([(59,y),(74,y-14),(89,y)],"#222222")
t=np.linspace(-1.4,1.4,70)
page.plot(54-13*np.cos(t),829+49*np.sin(t),color="black",lw=1)
txt(350,693,"系统甲 接口组 模式二，跨中心区的结构变化",15,bold=True)
a=panel(164,706,538,971,"计数占比",.15,[0,1,2],["3天","6天","限流后"])
a.set_xlim(-.5,2.5)
for d,(vals,counts,c) in enumerate([([.109,.113,.008],[75,66,31],steel),([.115,.136,.143],[98,80,68],ochre)]):
    xs=np.arange(3)+.40*(d-.5)
    a.bar(xs,vals,.4,color=c)
    for xx,n in zip(xs,counts):a.text(xx,.0039,str(n),color="white",ha="center",va="center")
rect(249,998,204,26,"white","#ccc",2)
for i,s in enumerate(["缺失","反转"]):
    rect(265+98*i,1005,12,12,colors[i],colors[i])
    txt(304+i*98,1011,s)

# F 各组在对数轴上的密度、四分位区间与中位数
for j,x in enumerate([637,1042]):
    title(x+186,693,j,"重排计数")
    a=panel(x,703,x+373,996,"归一化计数" if not j else "",8200 if j else 48000,[1,5,9],
            ["3天","5天","7天"] if j else ["3天","6天","限流后"],True,.55 if j else .34)
    a.set_xlim(-1,11)
    for i in range(9):
        m=([1.33,1.35,.89,1.27,1.30,.84,1.48,1.45,1.14],[1.41,1.68,.83,1.47,1.56,.78,1.37,1.49,.79])[j][i]
        top=([3.8,3.28,2.43,3.53,3.04,2.38,4.45,3.16,2.89],[2.88,3.18,1.87,2.96,3,1.92,2.78,2.9,1.80])[j][i]
        low=([-.09,-.04,.13,-.05,-.03,.13,-.23,0,.08],[-.10,.16,.15,.21,.06,.08,.06,.07,.13])[j][i]
        sd=([.53,.48,.32],[.49,.58,.28])[j][i%3]
        z=np.linspace(low,top,240)
        width=np.exp(-.5*((z-m)/sd)**2)+.21*np.exp(-.5*((z-m-.8)/(.49 if i%3!=2 else .23))**2)
        if i==6 and j==0:width+=.10*np.exp(-.5*((z-3.65)/.30)**2)
        width*=1+.046*np.sin(z*(10 if i%3!=2 else 21)+i)
        width*=np.minimum(1,np.minimum((z-low)*2.5,(top-z)*3))
        width*=([.49,.42,.48,.54,.43,.51,.50,.52,.55],[.41,.46,.49,.54,.49,.40,.48,.53,.53])[j][i]/width.max()
        u=i+i//3
        a.fill_betweenx(10**z,u-width,u+width,color=[steel,ochre,"#3f9142" if isinstance(green,str) and green=="#30a04a" else green][i%3],ec="#4b4b4b",lw=.8)
        a.plot([u,u],10**np.array([m-sd*1.9,m+sd*1.8]),color="#555",lw=.65)
        a.plot([u,u],10**np.array([m-sd*.78,m+sd*.88]),color="#555",lw=2.6)
        a.plot([u-.05,u+.05],[10**m]*2,color="white",lw=.75)
    for i,p in enumerate([["3.5e-104","2.9e-91","1.8e-33"],["1.5e-62","5.6e-37","1.9e-17"]][j]):
        u=x+71+124*i
        txt(u,724,"P 值\n"+p,14)
        line(u-24,742,u+25,742)
        for v in (u-24,u+25):line(v,742,v,750)
        line(u-43,750,u-5,750,w=1.5)
        line(u+15,750,u+35,750,w=1.5)
key(1424,750,74,146,["缺失","反转","跨区迁移"],colors,True,41)

# G 两类迁移前后的分段示意
def strip(x,y,w,k,center=None):
    fill,edge=[(lime,olive),(lilac,violet)][k]
    rect(x,y-10.5,w,21,fill,edge,10,1.2)
    if center is not None:
        oval(center,y,19,14,fill,edge,1.1)
def mark(x,y,d):
    poly([(x,y-14),(x+d*13,y),(x,y+14)],"#202020",z=3)
for j,x in enumerate([48,313]):
    txt(x+77,1080,["均衡\n迁移","非均衡\n迁移"][j],16)
    for i,y in enumerate([1128,1175]):
        strip(x,y,77,i)
        strip(x+77,y,100,i,x+77)
        mark(x+26,y,-1 if i*j else 1)
    txt(x+29,1151,"×",17)
    arrow(x+77,1203,x+77,1230)
for i,y in enumerate([1264,1311]):
    strip(48,y,37,i)
    strip(73,y,52,1-i)
    strip(125,y,100,1-i,125)
    mark(74,y,1)
strip(311,1264,38,0)
strip(337,1264,33,1)
mark(337,1264,1)
strip(256,1311,100,0)
strip(356,1311,55,0,356)
strip(398,1311,50,1)
strip(448,1311,100,1,448)
mark(403,1311,-1)
txt(340,1234,"无中心区")
txt(497,1284,"双中心区")

# H 由标注计数计算归一化的成对堆叠柱
for j,x in enumerate([635,1041]):
    title(x+186,1046,j,"迁移类型")
    a=panel(x,1059,x+373,1323,"计数占比" if not j else "",.85 if j else .77,[0,1,2],
            ["3天","5天","7天"] if j else ["3天","6天","限流后"])
    a.set_xlim(-.49,2.48)
    for i,ns in enumerate([[(1043,484,477),(1080,362,452),(444,67,131)],[(274,117,122),(144,22,46),(74,4,11)]][j]):
        b=0
        for k,n in enumerate(ns):
            u=i+(.17 if k else -.17)
            h=n/sum(ns)
            a.bar(u,h,.34,bottom=b,color=colors[k],ec=colors[k])
            a.text(u,b+.026,str(n),ha="center",va="center",color="white")
            if k==1:b=h
key(1424,1134,74,136,["均衡","无中心区","双中心区"],colors,True,42)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#ffffff")
plt.close(fig)



