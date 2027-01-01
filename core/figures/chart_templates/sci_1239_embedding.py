# -*- coding: utf-8 -*-
"""按参考图估读的示意数据，点位、强度和分布均为模拟值。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Ellipse, Rectangle
from matplotlib.path import Path as Poly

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
rng = np.random.default_rng(8773)
fig = plt.figure(figsize=(12.111111, 10.222222))
a = fig.add_axes([0,0,1,1], xlim=(0,1744), ylim=(1472,0))
a.axis("off")
base = ["#e5d4dd","#52c2ef","#f1bc70","#f4b2a4","#d7e6a1","#476d84","#23452e","#51a65c","#eb5d59","#e99bc3","#aa3285","#f7746c","#b6001e"]
theme = os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
pal = list(get_palette("auto")) if theme else base
c = [pal[i%len(pal)] for i in range(len(base))]
red, green, mark = c[11], c[6], c[12]
cm = os.environ.get("NMA_FIG_CMAP","").strip()
signal = plt.get_cmap(cm) if cm else LinearSegmentedColormap.from_list("signal",["#acacac","#df856e","#ff1908"])
dots = plt.get_cmap(cm) if cm else plt.get_cmap("coolwarm")
def t(x,y,s,size=20,ha="center",r=0,**kw):
    a.text(x,y,str(s),ha=ha,va="center",fontsize=size/2,rotation=r,**kw)
def line(x,y,X,Y,w=1.9,col="black"):
    a.plot([x,X],[y,Y],lw=w/2,color=col,solid_capstyle="butt",zorder=4)
def box(x,y,w,h,color,**kw):
    a.add_patch(Rectangle((x,y),w,h,facecolor=color,**kw))
def axis(x,y):
    for u,v in ((67,0),(0,-66)):
        a.arrow(x,y,u,v,color="black",width=1.8,head_width=12,head_length=15,overhang=.32,length_includes_head=True,lw=0)
    t(x+29,y+19,"降维轴 1",16)
    t(x-17,y-29,"降维轴 2",16,r=90)
for y,h,l in [(74,978,"D"),(1064,336,"E")]:
    box(73,y,1598,h,"none",edgecolor="#a9a9a9",lw=.55)
    t(95,y+23,l,34,weight="bold")
t(126,99,"系统一  ·  多组样本的联合分析",22,"left")
t(126,126,"（合并样本包括未筛选组、信号减弱组和信号增强组）  数据集 253355",22,"left")
t(1653,105,"数据分析来源  ·  研究组甲，2024 年",22,"right")
t(134,1086,"系统二  ·  独立样本的分群分析",22,"left")
t(134,1113,"数据集 190965",22,"left")
t(1658,1088,"数据分析来源  ·  研究组乙，2023 年",22,"right")
# 每个簇用一组轮廓生成带轻微边缘扰动的均匀点。
def cloud(vertices,n,jitter=1.25):
    q=np.array(vertices).reshape(-1,2)
    p=Poly(q)
    xy=rng.uniform(q.min(0),q.max(0),(n*9,2))
    z=xy[p.contains_points(xy)][:n]
    return z+rng.normal(0,jitter,z.shape)
D=[
[(650,[270,273,280,246,295,237,311,237,328,255,323,264,303,257,282,268,284,285]),(435,[207,345,229,350,242,326,247,348,234,359,247,371,232,365,216,380,212,363,225,360]),(225,[168,342,181,340,185,349,181,359,185,378,174,374])],
[(1600,[245,409,249,397,267,389,288,370,295,356,314,355,340,318,346,329,326,348,318,367,322,388,317,393,296,388,275,402])],
[(700,[191,280,198,267,222,241,234,242,211,267,207,283,222,308,204,304]),(260,[213,333,234,324,265,339,258,346,235,335])],
[(460,[239,313,255,297,272,311,291,309,284,326,271,327,262,313])],
[(240,[337,362,348,346,369,337,366,349,347,362])],
[(840,[220,312,230,303,229,282,239,281,247,291,267,294,274,307,248,299,247,319,254,328,238,341,230,331])],
[(530,[300,312,306,300,330,304,330,310,320,316,311,332,306,328])]]
d=[np.vstack([cloud(v,n) for n,v in parts]) for parts in D]
t(281,201,"12 组样本",22)
for k,(dx,dy,x,y) in enumerate([(0,0,146,433),(8,300,154,704),(299,300,446,704)]):
    if k: t(291+dx-8,513,["","组23","组38"][k],21)
    if k!=2: axis(x,y)
    for i,(pts,prob) in enumerate(zip(d,[[1]*7,[.38,.48,.23,.10,.43,.12,.93],[.47,.27,.31,.73,.12,.82,.07]][k])):
        xx,yy=pts.T
        if k==1: prob=np.where((xx>275)&(yy<283),.95,prob)
        if k==2: prob=np.where((xx<291)&(yy>365),.06,prob)
        m=rng.random(len(xx))<prob
        a.scatter(xx[m]+dx,yy[m]+dy,s=3.35 if k==0 else 2.55,c=c[i],lw=0)
    a.add_patch(Ellipse((315+dx,314+dy),39,48,angle=28,fill=False,ec=mark,lw=1,zorder=5))
    t(339+dx,301+dy,"目标簇",16,"left")
E=[(1370,[272,1339,289,1331,316,1334,334,1348,327,1368,313,1374,284,1369,272,1359]),
(1430,[196,1222,208,1216,242,1233,285,1227,251,1256,217,1265]),
(1680,[281,1199,316,1177,302,1156,357,1195,349,1207,330,1214,290,1241,274,1253,292,1227]),
(500,[335,1256,352,1246,348,1215,380,1211,357,1225,369,1255,365,1274]),
(443,[167,1275,180,1262,216,1254,195,1266,191,1279,169,1286]),
(520,[275,1150,288,1146,317,1154,309,1164,285,1171]),
(250,[270,1283,304,1289,342,1290,333,1295,297,1292,291,1301]),
(260,[365,1214,403,1211,411,1217,412,1238,400,1222]),
(180,[416,1286,421,1282,437,1300,434,1305,418,1301]),
(45,[355,1323,365,1314,361,1326]),(10,[215,1317,220,1314,218,1318])]
e=[cloud(v,n,1.05) for n,v in E]
ec=[c[i] for i in [0,7,2,3,4,1,5,8,9,10,6]]
for pts,color in zip(e,ec): a.scatter(*pts.T,s=2.2,lw=0,c=color)
axis(157,1364)
for x,y,step,p in [(401,288,23,c[:7]),(472,1124,24.4,ec)]:
    for i,color in enumerate(p):
        a.scatter(x,y+i*step,s=38,lw=0,c=color)
        t(x+15,y+i*step,i,16,"left")
def scale(x,y,w,h,cmap,v,step,fs):
    for i in range(64): box(x,y+h*i/64,w,h/64+.16,cmap(1-i/63))
    for u in np.arange(0,v+.001,step):
        b=y+h*(1-u/v)
        line(x,b,x+3,b,.7,"white")
        line(x+w-3,b,x+w,b,.7,"white")
        t(x+w+3,b,f"{u:.1f}" if step==.5 else f"{u:g}",min(fs,.83*h*step/v),"left")
labels=["指标甲","指标乙","指标丙","指标丁","指标戊","指标己"]
def matrix(x,y,dx,dy,values,sizes,legend):
    nr,nc=len(values),len(values[0])
    left=x-dx*.6
    b=y+dy*(nr-.4)
    line(left,y-dy*.65,left,b)
    line(left,b,x+dx*(nc-.36),b)
    for i,row in enumerate(values):
        yy=y+i*dy
        line(left-4,yy,left,yy)
        idx=nr-1-i
        t(left-17,yy,"6 目标簇" if nr==7 and i==0 else idx,17,"right")
        for j,v in enumerate(row):
            a.scatter(x+dx*j,yy,s=(sizes[i][j]/2)**2,c=[dots((v+1.5)/4)],lw=0)
    for i in range(nc):
        xx=x+i*dx
        line(xx,b,xx,b+3)
        t(xx-7,b+29,labels[i],13,r=55)
    X,Y=legend
    t(X-5,Y-15,"平均强度",17,"left")
    for i in range(64): box(X,Y+i*1.28,17,1.4,dots(1-i/63))
    for j,z in enumerate([2,1,0] if nr==7 else [2,1,0,-1]):
        t(X+23,Y+9+j*21,z,15,"left")
    t(X-6,Y+107,"占比（%）",16,"left")
    for j,z in enumerate([20,40,60,80] if nr==7 else [0,25,50,75]):
        yy=Y+130+j*(17 if nr==7 else 16)
        a.scatter(X+8,yy,s=(1+j*1.7+(nr==7)*1.3)**2,c="black",lw=0)
        t(X+23,yy,z,13,"left")
matrix(515,210,33.7,30.6,[[-.7,-1.3,2.5,2.3,-1],[-.6,.25,-.8,-.6,-1],[-.7,-1,-.9,-1,2],[-1,-.9,-1,-1,-1],[-1,2,-1,0,-1],[2.5,-1,-1,-1,.8],[-1,.45,-1,-.3,-1]],[[3,3,14,16,3],[2,16,2,10,2],[3,3,2,3,16],[2,6,2,4,2],[2,16,2,6,2],[15,3,2,3,13],[2,8,2,11,2]],(685,222))
vals=np.full((11,6),-.7)
vals[:,1]=[-1,-1,-1,-.35,1.5,-1,1.6,.2,0,.85,-1]
vals[1,[0,4,5]]=[1.6,1.5,2.4]
vals[0,3]=1
vals[6,3]=2.5
vals[10,[0,2,4]]=[2,2.4,2.3]
sz=np.full((11,6),2.2)
sz[:,1]=[2,3,2,6,13,5,14,9,9,12,3]
sz[1,[0,4]]=6
sz[[0,2,6],3]=[6,5,9]
sz[10,[0,4]]=8
matrix(601,1122,32.6,20,vals,sz,(803,1144))
# 堆叠占比
line(302,780,302,979)
line(302,979,554,979)
for j in range(5):
    yy=979-j*44
    line(298,yy,302,yy)
    t(295,yy,j*5,19,"right")
t(255,881,"样本占比（%）",19,r=90)
for i,(idx,h,cap) in enumerate(zip([23,32,33,36,38,41],[175,56,10,63,8,15],[5.7,4.4,0,6,0,1.3])):
    x=323+i*41.8
    box(x-17.5,979-h,35,h,green)
    box(x-17.5,979-h,35,cap,red)
    t(x,1002,f"组{idx}",18)
    line(x,979,x,983)
for i,v in enumerate(["指标己高值组","指标己低值或零值组"]):
    box(454,772+i*27,30,15,[red,green][i])
    t(490,780+i*27,v,20,"left")
# 三组强度分布与对应降维投影
X=[929,1080,1229,1384,1528]
for x,j in zip(X,[3,2,1,6,5]): t(x+33,164,"指标"+"甲乙丙丁戊己庚"[j],21)
limits=[[4.3,3.4,3.5,2.45,2.16],[4.45,3.35,3.3,2.2,2.42],[3.55,2.9,2.8,2.55,2.56]]
steps=[[1,1,1,.5,.5],[1,1,1,.5,.5],[1,1,1,.5,.5]]
peaks=[[4.2,3.1,3.2,2.3,2.5],[4.4,3.2,3.1,2.4,2.5],[3.2,2.6,2.55,2.55,2.45]]
for i,(y,ym,ya,num) in enumerate(zip([200,487,770],[343,635,918],[438,722,1008],[23,32,41])):
    line(827,ya-223,827,ya+8)
    t(795,ya-110,f"组{num}",21)
    axis(878,ya)
    t(890,y+56,"指标强度",19,r=90)
    t(1556,ya+6,["高值占比 3.26%","高值占比 7.91%","高值占比 9.24%"][i],19,color=mark)
    uv=cloud([0,31,10,22,8,0,39,8,64,6,70,18,50,27,35,37,38,56,31,59,33,72,21,70,3,52], [1200,320,100][i],1.5)
    uv=uv[~((uv[:,0]>22)&(uv[:,0]<45)&(uv[:,1]>14)&(uv[:,1]<22))]
    if i==0: uv=np.vstack((uv,[[68,79],[74,75]]))
    for j,x in enumerate(X):
        lim=limits[i][j]
        for b,color in enumerate([red,green]):
            for r in range(32):
                box(x+35*b+1.1*r,y,1.23,121,color,alpha=.36*(1-r/32)**2)
            xx=x+18+31*b
            n=([42,16,6] if b==0 else [1020,220,85])[i]
            mu=([[2,1.1,0,0,.96],[1.56,.72,0,0,.88],[1.25,.45,0,0,.91]] if not b else [[2.1,1.27,.95,.95,.14],[2,1.1,.62,.69,.12],[1.59,.85,.55,.66,.1]])[i][j]
            prob=([1,.94,.065,.26,1] if not b else [.93,.91,.085,.37,.02])[j]
            z=np.clip(rng.normal(mu,.16 if j==4 and b else (.56 if j<3 else .38),n),0,lim*.95)
            z[rng.random(n)>prob]=0
            if not b and j in (2,3):
                z[:2]=[lim*.96 if j==2 and i else lim*.52,.57] if i else [.2,.96]
            if j==4 and not b: z=np.clip(z,.52,lim*.96); z[0]=lim*.95
            if j==4 and b: z[:3]=[.4,.33,.22]
            g=np.linspace(z.min(),max(z.max(),.02),115)
            density=np.exp(-.5*((g[:,None]-z)/(.09*lim if j<2 else .045*lim))**2).sum(axis=1)
            w=14*density/density.max()
            if j>=2 and (j!=4 or b) and not (j==3 and i==0 and b): w*=np.exp(-g*32)
            a.fill_betweenx(y+121-g*121/lim,xx-w,xx+w,color=color,alpha=.84,ec="black",lw=1)
            a.scatter(xx+rng.uniform(-12,12,n),y+121-z*121/lim,s=.94,lw=0,color="black",zorder=3)
        line(x,y,x,y+126)
        line(x,y+126,x+69,y+126)
        step=steps[i][j]
        for q in np.arange(0,lim,step):
            yy=y+121-q*121/lim
            line(x-5,yy,x,yy)
            t(x-7,yy,f"{q:.1f}" if step==.5 else f"{q:g}",15,"right")
        if j==4:
            a.add_patch(Rectangle((x,y),36,96,fill=False,ec=mark,lw=1,ls=(0,(4,4)),zorder=6))
        xx=[919,1070,1218,1365,1510][j]
        u,v=uv.T
        p=[.66,.44,.017,.14,.045][j]
        if j==4: p=np.where((u<31)&(v>30),.19,.004)
        amp=rng.beta(1.9,2.1,len(u))*(rng.random(len(u))<p)
        a.scatter(xx+u,ym+v,s=4.1,c=amp,cmap=signal,vmin=0,vmax=1,lw=0)
        scale([1004,1150,1298,1444,1589][j],ym+10*(i==0),11,66,signal,peaks[i][j],1 if peaks[i][j]>2.55 else .5,14)
        if j==4: a.add_patch(Ellipse((xx+18,ym+54),40,64,angle=-42,fill=False,ec=mark,lw=1,zorder=5))
t(1357,1021,"高值阈值（均值 + 2 倍标准差）",18)
for x,j in zip([942,1175,1427],[3,2,1]):
    t(x+86,1180,"指标"+"甲乙丙丁"[j],22)
    for k,pts in enumerate(e):
        u,v=pts.T
        p=([.013,.16,.075,.06,.28,.018,.009,.09,.008,.02,.02] if j==3 else [.006]*11 if j==2 else [.03,.69,.25,.26,.74,.12,.81,.31,.007,.08,.05])[k]
        amp=rng.beta(2.0,2.1,len(u))*(rng.random(len(u))<p)
        a.scatter(x+(u-167)*.63,1205+(v-1146)*.665,s=2,c=amp,cmap=signal,vmin=0,vmax=1,lw=0)
    scale(x+182,1231,17,84,signal,[4.35,2.65,3.3][j-1],.5 if j==2 else 1,17)
axis(912,1361)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

