# -*- coding: utf-8 -*-
"""通用分组数据与模拟信号轨道。坐标按设计稿左上角计。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Ellipse, PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
import numpy as np
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"],"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors=['#3f4190','#ba121f','#e53910','#007c3c','#f9ae00','#396ab3','#a41710','#252365','#ff171a','#1629ff','#cc7425','#999495']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
elif os.getenv("NMA_FIG_CMAP"):
    colors=plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08,.9,12))
b,r,o,g,y,u,red,navy,hot,cold,amber,gray=colors
k='#181615'
rng=np.random.default_rng(8727)
f=plt.figure(figsize=(3314/180,3064/180))
a=f.add_axes([0,0,1,1],xlim=(0,3314),ylim=(3064,0))
a.axis("off")
def tx(x,Y,s,z=33,rot=0,weight='normal',c=k,ha='center'):
    a.text(x,Y,str(s),fontsize=z*.4,rotation=rot,weight=weight,color=c,va='center',ha=ha,zorder=9)
def ln(X,Y,c=k,w=2.6,ls='-',**kw):
    a.plot(X,Y,color=c,lw=w*.4,ls=ls,**kw)
def box(x,Y,w,h,c,e='none',lw=2,**kw):
    a.add_patch(Rectangle((x,Y),w,h,facecolor=c,edgecolor=e,lw=lw*.4,**kw))
def dot(x,Y,R,c,e='none',lw=2):
    a.add_patch(Circle((x,Y),R,fc=c,ec=e,lw=.4*lw,zorder=4))
def axis(x,Y,w,h,ticks,step,zero=11,sz=32,frame=False):
    if frame:box(x,Y,w,h,'none',k,2.7)
    else:ln([x,x,x+w],[Y,Y+h,Y+h])
    for n in ticks:
        q=Y+h-zero-n*step
        ln([x-8,x],[q,q])
        tx(x-11,q,n,sz,ha='right')
for s,x,Y in zip("ABCDEFGHIJKLMNOPQRST",[6,6,6,6,799,799,799,1315,1315,1315,2088,2088,2088,2688,2688,2688,6,1315,1315,2446],[29,496,848,1293,496,917,1297,496,917,1297,496,917,1297,496,917,1297,1758,1772,2303,2303]):
    tx(x,Y,s,62,weight='bold',ha='left')
# 通用数据节点与缓存图标
for x,Y in [(60,251),(28,308),(92,308)]:
    dot(x,Y,28,'#bdbaba')
    dot(x,Y,12,'#584f50')
for j,(x,name) in enumerate(zip([332,808,1294,1927,2421,2924],['原始数据','标记关键节点','关联特征与数据块','状态更新\n与校验','数据分段\n与索引','归档\n数据集'])):
    dot(x,79,28,'white',k,4)
    tx(x,78,j+1,42,weight='bold')
    tx([490,1020,1580,2115,2650,3110][j],77,name,43,weight='bold')
    X=[130,685,1221,1763,2313,2884][j]
    a.arrow(X,279,42,0,width=3,head_length=16,head_width=18,length_includes_head=True,color=k)
for j,X in enumerate([202,749,1296,1846,2390]):
    ln(np.array([390,73,0,73,390])+X,[150,150,274,400,400],'#554f50',2.8,(0,(5,4)))
    tx(X+195,418,'数据缓存单元',32)
    ln([X+60,X+460],[334,334])
    for i,p in enumerate([108,150,250,389]):
        for t,fc in enumerate(['#4f4646','#685f5f',gray]):
            a.add_patch(Ellipse((X+p,308-8*t),65,49,angle=-43,fc=fc,ec='#352e2e',lw=.85))
        if i!=2:
            ln([X+p,X+p+6],[269,236],hot if i<2 else g,6)
            dot(X+p+6,236,9,hot if i<2 else g)
    box(X+303,261,56,58,'#a9c94b','#87a631')
    tx(X+331,289,'索引',23)
    if j:
        for d in [-1,1]:
            ln([X+341+5*d,X+341+5*d,X+341+25*d],[196,235,253],g,8)
    if j>=2:
        ln([X+333,X+290,X+290,X+312],[220,244,325,350],k,3)
        dot(X+333,220,11,g,k)
        dot(X+312,350,26,u if j==2 else amber,k)
        tx(X+312,349,'核',26,weight='bold')
    if j==4:
        for t in [85,202,361,441]:
            ln([X+t-20,X+t,X+t+14],[357,344,372],u,6)
            dot(X+t,344,12,u,k)
for i,Y in enumerate([203,231,301,328]):
    x=2961
    for w,c in zip([48,48,64,73+(i%2)*28,60],['#554d4d',u,g if i<2 else hot,k,y]):
        box(x,Y,w,20,c)
        x+=w
tx(3109,178,'基准数据片段',33,weight='bold')
tx(3109,277,'标记数据片段',33,weight='bold')
tx(3110,373,'分段索引记录',32)
# 模块示意及两组比较
t=np.linspace(2.1,4.9)
ln(111+72*np.cos(t),645-72*np.sin(t),k,1.5)
for x,Y,c in [(68,575,g),(132,724,u),(188,704,amber)]:dot(x,Y,21,c,k)
for x,Y,s in [(190,565,'输入节点'),(186,653,'模块乙'),(100,770,'模块甲'),(536,565,'特征编码模块'),(460,700,'模块甲\n待机状态'),(713,700,'模块乙\n工作状态')]:tx(x,Y,s,32)
for x,w,c,s in [(291,355,u,'主数据区'),(650,129,amber,'索引区')]:
    box(x,606,w,41,c,k)
    tx(x+w/2,626,s,31,weight='bold',c='white')
for j,(x,Y,step,vals,errs) in enumerate([(176,891,5.67,[4.8,2.2,15.2,3.7,5.2,32],[3.2,.2,.7,3.4,3.4,3.5]),(164,1319,18.3,[2,10.6,1.65,3.9,.8,.95],[.9,.45,.2,.2,.04,.14])]):
    tx(410,Y-32,'不同配置下的信号强度',41)
    tx(90,Y+108,'信号强度\n（相对单位）',31,90)
    axis(x,Y,665-x,222,np.arange(4)*[10,3][j],step,11,23)
    labels=[['输入甲','输入乙','增益'],['输入','滤波','类型']][j]
    for h,s in enumerate(labels):tx(148,Y+242+46*h,s,31,ha='right')
    for i,v in enumerate(vals):
        p=x+47+i*(79+j)
        q=Y+211-v*step
        box(p-35,q,71,v*step,[red,navy][j],k,1.5)
        e=q-errs[i]*step
        ln([p,p],[q,e],k,1.4)
        ln([p-12,p+12],[e,e],k,1.4)
        for h,seq in enumerate([['-++-++','--+--+','---+++'],['--++++','-+-+++','甲乙丙丁戊己']][j]):
            tx(p,Y+242+46*h,seq[i],32,c=hot if j and h==2 else k)
# 分类分布、带状置信区间、符号信息量和排序
for x,s in [(1107,'各区间的变化频次'),(1720,'信号变化分布'),(2406,'特征模式'),(3070,'模式排名')]:tx(x,526,s,42)
def trace(x,Y,w,H,c,j,base=False,last=False):
    t=np.linspace(-100,100,201)
    X=x+(t+100)*w/200
    d=np.abs(t)
    noise=rng.standard_normal(len(t))
    if base:
        v=.07+.045*np.cos(t/55)+noise*.032
        err=.08+noise*.016
    else:
        v=.08+.53*np.exp(-d/46)
        v+=.27*np.exp(-((d-[22,18,17][j])/3)**2)
        v[d<[10,9,9][j]]=[.03,.1,.14][j]
        v+=noise*(.038+.135*v)
        err=.045+.24*v
    if last and j==2:v=.12+noise*.042;err=.105
    q=Y-H*np.clip(v,-.015,.97)
    a.fill_between(X,q-H*err,q+H*err,color=c,alpha=.5 if last else .27,lw=0)
    ln(X,q,k,4 if last else 1.9)
for j,(Y,c) in enumerate(zip([603,973,1349],[b,r,o])):
    tx(866,Y+121,['甲组','乙组','丙组'][j],54,90,'bold')
    scale=[26.5,21.3,27.7][j]
    axis(975,Y,278,242,range(0,11 if j==1 else 9,2 if j!=1 else 5),scale,11,32,True)
    for i,v in enumerate([[.72,.04,.41,.21,.25,8.3],[.49,.14,.04,.44,.13,10.3],[.72,.25,.02,.56,.16,7.9]][j]):
        p=1001+45*i
        box(p-20,Y+231-scale*v,40,scale*v,c)
        tx(p,Y+285,['甲乙','甲丙','甲丁','乙甲','乙丙','乙丁'][i],31,90)
    q=[575,944,1322][j]
    tx(1348,q+133,'变化次数',32,90)
    for h in range(2):
        z=q+h*136
        m=50-10*j
        axis(1422,z,606,136,[0,m],105/m,11)
        trace(1422,z+125,605,106,gray if h else c,j,h)
    for i in range(21):
        p=1428+i*29.7
        ln([p,p],[q+272,q+277])
        if i%10==0:tx(p,q+302,i*10-100)
    z=[847,1216,1590][j]
    axis(2182,z-206,0,206,[0,1,2],103,0)
    tx(2104,z-107,'比特',31,90)
    # 数字符号按各自的信息权重缩放
    for i,(idx,ht) in enumerate(zip([[1,1,0,1,1,0,2,2,2,2,2,1,2,1,1],[0,2,0,3,0,0,2,2],[0,2,0,3,0,0,2,2,0]][j],[[128,210,42,48,33,200,211,72,68,200,150,122,66,40,12],[100,196,200,199,176,200,80,18],[92,196,199,199,180,190,44,16,6]][j])):
        bottom=z
        extra=min(202-ht,[16,1,23,32,20,1,1,39,32,2,8,15,30,23,11][i])
        for n,H in [((idx+3)%4,extra*.38),((idx+2)%4,extra*.62),(idx,ht)]:
            path=TextPath((0,0),str(n+1),size=30,prop={'family':'DejaVu Sans','weight':'bold'})
            bb=path.get_extents()
            tr=Affine2D().translate(-bb.x0,-bb.y0).scale(31/bb.width,-H/bb.height).translate(2194+33.3*i,bottom)
            a.add_patch(PathPatch(path,transform=tr+a.transData,fc=[r,b,y,g][n],ec='none'))
            bottom-=H
    tx(2342,z+28,'期望值  '+[r'$3.1×10^{-23}$',r'$4.5×10^{-31}$',r'$1.9×10^{-28}$'][j],32)
    z=[592,963,1338][j]
    axis(2859,z,453,252,[0,10,20,30],7,17,32,True)
    tx(2768,z+127,'负对数期望值',31,90)
    count=[26,46,43][j]
    for i in range(0,count+1,10):
        p=2864+425*i/count
        ln([p,p],[z+252,z+262])
        tx(p,z+289,i)
    vals=np.interp(np.arange(count),[0,1,2,4,6,9,14,count-2,count-1],[[32,22.8,10.7,7.7,3.9,3,1,-.7,-.8],[31,29.6,11,9,5,4,1.6,-1,-1.5],[32,23.5,12,7.7,7,3.2,1,-.3,-.6]][j])
    for i,v in enumerate(vals):
        dot(2879+i*412/(count-1),z+235-v*7,6,hot if i==[1,0,1][j] else k)
    tx(2910,z+25,['模式甲 · 主特征','模式乙 · 主特征','模式丙 · 主特征'][j],32,ha='left')
    if j!=1:tx(2910,z+80,'模式乙 · 次特征',32,ha='left')
tx(1724,1690,'相对距离')
tx(3078,1680,'排名')
# 分区散点与分段估计
tx(2368,1765,'分区信号水平变化',43)
tx(3073,1771,'预测均值  2.75')
tx(1390,1957,'信号水平',32,90)
axis(1444,1809,0,354,[0,2,4,6,8],42.5,18)
edges=[1444,1587,1740,1872,1991,2109,2219,2316,2409,2482,2564,2650,2734,2796,2853,2906,2954,3003,3052,3089,3127,3151,3173,3264,3276]
for i,(l,h) in enumerate(zip(edges,edges[1:])):
    ln([h,h],[1809,2163],k,2.2)
    tx((l+h)/2,2177,i+1,20)
    seq=['3344','3333432','341233','32','4333','3334','3234','3334','2323','3432','233','23','22','22','22','33','23','42','3','23','4','2','22','0'][i]
    for t,v in enumerate(seq):
        p=l+t*(h-l)/len(seq)
        w=(h-l)/len(seq)
        X=rng.uniform(p,p+w,int(w*3.6))
        val=int(v)
        V=val+rng.standard_t(5,len(X))*(.13+.065*val)
        a.scatter(X,2145-np.clip(V,0,7.6)*42.5,s=5.4,color='#a29e9e',lw=0,zorder=1)
        ln([p+1,p+w-1],[2145-42.5*val]*2,[u,u,k,hot,hot][val],8,solid_capstyle='round')
for x,Y in [(2782,1819),(2198,1938),(1553,1938)]:dot(x,Y,5,hot)
tx(2378,2224,'分区编号')
# 合成轨道
def track(x,Y,w,H,c,rate,peaks):
    t=np.arange(w)
    s=rng.exponential(rate,w)
    for p,v,d in peaks:s+=v*np.exp(-((t-p)/d)**2)
    a.fill_between(t+x,Y,Y-H*np.minimum(s,1),color=c,lw=.4)
    ln([x,x+w],[Y,Y],c,2.3)
for i in range(10):
    Y=1869+108.5*i
    tx(201,Y-44,['甲组','乙组','丙组','综合'][i//3]+['参考信号','采样信号','变化信号'][i%3],27)
    tx(201,Y-10,'[0–'+str([2.68,12,1.71,1.46,65,15.19,.75,105,13.03,145][i])+']',25)
    peaks=[(79,1,1),(110,.75,1),(152,.32,1),(348,.18,1)] if i==0 else [(854,1,1.4)]
    if i%3==1 or i==9:peaks+=[(110,.75,1)]
    if i==2:peaks=[(79,1,1),(110,1,1)]
    track(315,Y,938,35,cold if i==2 else hot if i in (5,8) else k,[.013,.065,0,.012,.02,0,.035,.012,0,.025][i],peaks)
for x,w,c in [(379,63,b),(1149,31,r)]:box(x,1830,w,1032,c,alpha=.2,zorder=3)
for j in range(6):
    Y=2385+j*81
    tx(1502,Y-46,['综合输入','基准信号','局部信号','全局信号','高位变化','低位变化'][j],25)
    tx(1502,Y-19,'[0–'+str([335,48,15,60,3,3][j])+']',24)
    peaks=[[(191,1,3),(682,.3,2),(808,.9,1.5)],[(54,1,1.1),(273,.25,1)],[(54,.54,10),(270,.45,11),(96,.25,3)],[(150,.38,39),(376,.66,15),(268,.31,27),(755,.29,18)],[],[]][j]
    if j!=5:peaks+=[(749,.36,1),(785,.65,1)]
    else:peaks=[(49,1,2),(269,1,2)]
    if j==3:peaks+=[(p,rng.uniform(.03,.3),rng.uniform(3,12)) for p in range(0,840,13)]
    track(1574,Y,839,70,[k,k,k,k,hot,cold][j],[.022,.013,.047,.083,0,0][j],peaks)
for x,w,c in [(1606,41,u),(1822,41,u),(2313,21,hot),(2348,20,hot)]:box(x,2314,w,477,c,alpha=.22,zorder=3)
ln([1594,2285],[2845]*2,navy)
for p in rng.uniform(1594,2285,76):ln([p,p],[2835,2855],navy,1.2)
tx(2330,2845,'索引',21)
for j,(x,Y,w,h) in enumerate([(293,2881,959,31),(1574,2909,840,22)]):
    n=[56,19][j]
    points=x+np.r_[0,np.cumsum(rng.uniform(.3,1.6,n))]*0
    points[1:]=np.cumsum(rng.uniform(.3,1.6,n))
    points[1:]=x+w*points[1:]/points[-1]
    for i,(p,q) in enumerate(zip(points,points[1:])):
        color=['white','#bdbdbd','#484848',k][rng.integers(4 if not j else 2)]
        if j and 6<=i<=8:color='#710060'
        box(p,Y,q-p,h,color,'#384c60',2.5)
    ln([x+[268,116][j]]*2,[Y-5,Y+h+5],amber,6)
    tx(x+w,Y+54,['信号区间甲','信号区间乙'][j],26,ha='right')
    ln([x,x+w],[Y+80]*2,k,3,'--')
    for i,p in enumerate([[445,694,948,1198],[1713,1877,2042,2207,2371]][j]):
        ln([p,p],[Y+80,Y+88])
        tx(p,Y+112,(i+1)*100,26)
# 三组对照波形
tx(2518,2660,'随机抽样窗口中的信号变化次数',31,90)
for j,c in enumerate([hot,u,gray]):
    Y=2360+220*j
    tx(2910,Y-31,['甲组高位信号区域','甲组低位信号区域','随机排列模式'][j],32)
    axis(2595,Y,630,158,[0,4,8,12],11,18)
    trace(2595,Y+136,628,124,c,j,last=True)
for i in range(5):
    p=2596+i*157
    ln([p,p],[2958,2970])
    tx(p,2993,i*50-100)
tx(2910,3038,'相对距离')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
f.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(f)
