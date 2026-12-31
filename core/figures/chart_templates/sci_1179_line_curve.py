# -*- coding: utf-8 -*-
"""双工况子空间投影、连接权重和相关性。曲线和样本按图估读模拟。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon, Circle
from matplotlib.collections import LineCollection
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
rng = np.random.default_rng(8711)
k,r,b,water = '#000000','#ff1010','#0804ca','#bde3f4'
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    r,water,b,k=[pal[i%len(pal)] for i in (0,1,3,7)]
if os.getenv('NMA_FIG_CMAP'):
    cmap=plt.get_cmap(os.environ['NMA_FIG_CMAP'])
    water=cmap(.72)
    if not os.getenv('NMA_FIG_PALETTE') and not os.getenv('NMA_FIG_CUSTOM_COLORS'):
        r,b,k=cmap(.8),cmap(.4),cmap(.04)
fig=plt.figure(figsize=(1726/120,988/120))
a=fig.add_axes([0,0,1,1],xlim=(0,1726),ylim=(988,0))
a.axis('off')
def txt(x,y,t,s=23,ha='center',**kw):
    a.text(x,y,t,fontsize=.6*s,ha=ha,va='center',**kw)
def line(x,y,w=1,c='black',**kw):
    a.plot(x,y,color=c,lw=w*.6,solid_capstyle='butt',**kw)
def rect(x,y,w,h,c='none',edge='none',lw=1,**kw):
    a.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=edge,lw=lw*.6,**kw))
def dot(x,y,d,c):
    a.add_patch(Circle((x,y),d/2,fc=c,ec='none',zorder=4))
for x,y,t in [(0,7,'a'),(0,586,'b'),(1224,7,'c'),(1172,586,'d')]:
    txt(x,y,t,32,'left',weight='black',fontfamily='DejaVu Sans')
rect(136,31,466,88,'#ebebeb')
for center,left,right,top,j in [(369,187,551,78,1),(882,716,1047,70,2)]:
    txt(center,12,f'工况 {j}')
    rect(left,top,right-left,13 if j==1 else 20,edge=k,lw=3.6)
    for cx in [left+11,right-11]:
        a.add_patch(Polygon([(cx,35),(cx-6.8,48),(cx+6.8,48)],fc=water,ec='#79b6d0',lw=.25))
        dot(cx,50,14,water)
        line([cx-5,cx-1],[49,41],1,'white',zorder=5)
txt(158,83,'X'); txt(579,83,'O')
line([909,976],[110,110],5.6,k);txt(987,108,'20 厘米',22,'left')
# 往返轨迹，长平台对应短暂停留。
for start,end,hold in [(136,602,[(475,491)]),(627,1137,[(847,870),(942,982)])]:
    spans=[]; p=start; high=1
    while p<end:
        duration=rng.uniform(6.5,13.5) if start==136 else rng.uniform(7,15)
        for u,v in hold:
            if high and abs(p-u)<12: duration=v-p
        if start==627 and p>880: duration=rng.uniform(10,17) if duration<22 else duration
        level=(148 if start==136 else 151)+rng.normal(0,1.6) if high else 194+rng.normal(0,1.8)
        if duration>20:level=159 if p<900 else 152
        spans.extend([(p,level),(p+duration-min(3.4,duration*.44),level)])
        if duration<20 and rng.random()<.25:spans.append((p+.84*duration,rng.uniform(163,188)))
        p+=duration;high=1-high
    x=np.linspace(start,end,700)
    line(x,np.interp(x,*zip(*spans))+rng.normal(0,.9,len(x)),3.5,k)
    x0=start+42
    line([x0,x0+41],[213,213],5.6,k)
    txt(x0+20,234,'80 秒')
    for xx,xe in [(x0,start),(x0+41,end)]:
        line([xx,xe],[213,252 if start==136 else 245],.6,k,ls=(0,(16,8)))
for j,y in enumerate([296,417],1):
    txt(0,y,f'工况 {j}',23,'left');txt(0,y+32,'子空间',23,'left')
rect(136,263,465,97,edge=k); rect(627,375.5,512,98.5,edge=k)
# 每个面板的局部峰群和基线偏移，位置以横向绘图坐标表示。
events=[
[(180,4,21),(188,6,32),(199,14,17),(214,6,10),(239,7,5),(254,4,10),(276,8,17),(289,4,6),(331,5,6),(389,7,5),(438,5,24),(451,9,14),(469,7,17),(489,10,9),(515,4,-9),(560,7,4)],
[(635,9,18),(653,3,16),(666,4,9),(731,5,6),(817,5,16),(847,8,15),(965,5,5),(1019,5,12),(1037,7,14),(1098,6,13)],
[(150,5,-9),(171,9,-5),(194,5,-11),(209,4,7),(262,6,4),(299,12,-6),(366,6,4),(425,4,11),(439,7,-11),(454,11,-6),(494,9,5),(536,12,-4)],
[(633,4,-14),(660,6,19),(675,4,-12),(708,6,6),(741,14,5),(799,8,-7),(830,13,-8),(867,9,13),(902,12,-8),(972,6,9),(998,6,12),(1026,7,-11),(1048,4,14),(1073,9,9),(1104,7,14),(1120,4,-13)]]
for idx,peaks in enumerate(events):
    x=np.linspace(136 if idx%2==0 else 627,[601,1136,601,1136][idx],2100)
    mean=sum(h*np.exp(-.5*((x-u)/s)**2) for u,s,h in peaks)
    for n,c in enumerate([r,k]):
        amp=1+abs(mean)*.034
        z=rng.normal(0,3.6,len(x))+np.interp(x,x[::9],rng.normal(0,2,len(x[::9])))
        z+=rng.exponential(6,len(x))*(rng.random(len(x))<.08)*rng.choice([-1,1],len(x))
        y=[306,305,406,407][idx]+n*37-mean*(.94 if n else 1.08)+z*amp*(.94 if n and idx<2 else 1.12)
        line(x,np.clip(y,[264,250,381,370][idx],[361,380,485,474][idx]),.48,c)
for x,c,t in [(136,k,'甲组投影'),(310,r,'丙组投影')]:
    line([x,x+21],[509,509],3.5,c);txt(x+31,508,t,23,'left')
# 四个二部连接示意，粗线表示主要权重。
for x,t,c in [(107,'甲组–乙组子空间',b),(652,'甲组–丙组子空间',r)]:
    txt(x+238,591,t);rect(x,613,476,20,c,alpha=.1)
def arrow(x,y,h):
    line([x,x],[y+9,y+h],2.2,k)
    a.add_patch(Polygon([(x,y),(x-6,y+15),(x,y+11),(x+6,y+15)],fc=k))
links=[[(0,15,6),(1,15,5),(2,10,5),(2,11,6),(3,9,4)],[(0,0,6),(1,0,7),(2,9,5),(3,1,4),(3,13,4),(1,14,2)],[(0,13,3),(2,13,4),(1,6,2),(3,17,2)],[(0,2,4),(1,2,4),(2,2,4),(2,11,6),(2,14,4),(3,2,6),(1,16,3)]]
for i,(cx,name) in enumerate(zip([208,481,754,1027],'乙甲甲丙')):
    ys=np.linspace(684,899,20)
    sides=[(cx+dx,y) for dx in [-93.5,93.5] for y in [760,835]]
    paths=[[p,(cx,y)] for p in sides for y in ys]
    weights=np.minimum(1.8,rng.exponential(.42,80)+.06)
    for j,n,w in links[i]:weights[20*j+n]=w
    a.add_collection(LineCollection(paths,colors=k,linewidths=weights*.6))
    for p in sides:dot(*p,27,k)
    for y in ys:dot(cx,y,8.5,k)
    arrow(cx,918,38);txt(cx,977,name+'组单元',22)
for x,j in [(115,1),(302,2)]:
    rect(x-18,734,36,126,edge=k);arrow(x,863,29)
    txt(x,905,f'工况 {j}');txt(x,935,'子空间')
for y,j in [(759,1),(834,2)]:txt(41,y,f'维度 {j}',22)
# 权重散点、分箱均值和上下界。
X=lambda x:1329+np.asarray(x)*616
Y=lambda y:363-np.asarray(y)*582
line([1329,1329,1699],[14,363,363],1.3)
for j in range(7):
    v=j/10
    line([X(v)]*2,[363,373],1.2);txt(X(v),395,f'{v:g}',24)
    line([1319,1329],[Y(v)]*2,1.2);txt(1308,Y(v),f'{v:g}',24,'right')
txt(1514,437,'第二工况 |权重|');txt(1236,188,'第一工况 |权重|',rotation=90)
for c,n in [(b,154),(r,185),(k,350)]:
    x=rng.gamma(.94,.135,n)
    y=rng.gamma(.91,.116,n)+x*rng.gamma(.95,.31,n)
    mask=(x<.6)&(y<.6)
    a.scatter(X(x[mask]),Y(y[mask]),s=31,c=[c],alpha=.055 if c==k else .11,edgecolors='none',zorder=1)
xx=X(np.arange(.025,.45,.05))
for vals in [[.084,.14,.19,.245,.242,.248,.315,.367,.222],[.008,.034,.057,.09,.094,.084,.098,.136,.131]]:
    line(xx,Y(vals),5.6,k)
for x,y in zip(xx,Y([.032,.082,.113,.163,.152,.139,.196,.219,.171])):dot(x,y,16,k)
for j,(c,t) in enumerate(zip([r,k,b],'丙甲乙')):
    dot(1379,48+j*38,13,c);txt(1396,48+j*38,t+'组',22,'left')
txt(1694,25,r'$R$ = 0.46',24,'right');txt(1694,56,r'$P$ = 7.81 × 10$^{-50}$',24,'right')
for x,c,t in [(1241,b,'甲组–乙组'),(1410,'#b83333' if r=='#ff1010' else r,'甲组–丙组'),(1580,k,'乙组–丙组')]:
    rect(x,485,21,19,c,alpha=.4);txt(x+34,493,t,22,'left')
# 相关性箱线图，四分位点和离散点均为估读。
Z=lambda v:825-766*np.asarray(v)
line([1327.5,1327.5,1701],[633,913,913],1.2)
line([1328,1701],[825,825],1.8,k,ls='--')
for j in range(-2,6):
    v=j/20
    line([1318,1328],[Z(v)]*2,1.2);txt(1308,Z(v),f'{v:.2f}'.replace('-','−') if j else '0',24,'right')
txt(1186,768,r'子空间 $\rho_{\max}$',rotation=90);txt(1216,768,'（相对聚合信号的相关性变化）',20,rotation=90)
for x,t in [(1421,'不同工况'),(1608,'相同工况')]:
    line([x,x],[913,921],1.2);txt(x,943,t)
txt(1608,974,'（50% 交叉验证）',20)
line([1369,1472],[742]*2,2);line([1555,1659],[625]*2,2)
line([1421,1421,1607,1607],[742,604,604,625],2)
txt(1516,584,r'$P$ = 1.14 × 10$^{-7}$',24)
groups=[
(-.035,-.014,-.010,-.043,-.007,[-.098,-.043,-.014,-.013,-.011,-.01,-.008]),
(-.024,-.008,.005,-.041,.042,[-.041,-.029,-.012,-.01,-.008,.007,.042]),
(-.022,-.01,.006,-.026,.013,[-.026,-.025,-.019,-.01,-.003,.006,.013]),
(.132,.147,.155,.13,.20,[.03,.029,.131,.137,.146,.149,.157,.184,.20]),
(.089,.128,.17,.019,.234,[.019,.066,.089,.117,.138,.143,.178,.182,.234]),
(.021,.052,.144,-.016,.17,[-.016,-.005,.019,.024,.052,.116,.152,.162,.17])]
for i,(lo,med,hi,bot,top,pts) in enumerate(groups):
    x=[1374,1421,1468,1561,1608,1654][i]
    c=[b,'#a40000' if r=='#ff1010' else r,k][i%3]
    line([x,x],[Z(bot),Z(top)],3.6,c)
    rect(x-16,Z(hi),32,Z(lo)-Z(hi),'white',c,3.6,zorder=2.3)
    line([x-16,x+16],[Z(med)]*2,6.5,c,zorder=3)
    a.scatter(x+rng.uniform(-6,6,len(pts)),Z(pts),s=39,c='black',edgecolors='none',zorder=4)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

