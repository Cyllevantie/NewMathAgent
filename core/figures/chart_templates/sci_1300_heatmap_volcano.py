# -*- coding: utf-8 -*-
"""多工况信号比较。示意数据按参考图估读。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch, Ellipse
from matplotlib.colors import LinearSegmentedColormap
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

base = ['#38b997','#f6da83','#88b3dd','#3974a9','#e5e1f1','#444446','#badaef','#4abfac','#f3e5a8','#d9dadd']
pal = list(get_palette("auto")) if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS') else base
green,gold,blue,deep,lilac,ink,sky,teal,sand,silver = [pal[i%len(pal)] for i in range(10)]
cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"]) if os.getenv('NMA_FIG_CMAP') else LinearSegmentedColormap.from_list('range',['#104986','#3772ad','#9eb8d1','#fdfdfd','#efcb60'])
rng = np.random.default_rng(8839)
fig = plt.figure(figsize=(2167/144,1131/144))
ax = fig.add_axes([0,0,1,1],xlim=(0,2167),ylim=(1131,0))
ax.axis('off')
def txt(x,y,t,s=20,h='center',**kw):
    ax.text(x,y,t,fontsize=s/2,ha=h,va='center',zorder=9,**kw)
def line(x,y,u,v,c='k',w=2,**kw):
    ax.plot([x,u],[y,v],color=c,lw=w/2,solid_capstyle='butt',**kw)
def box(x,y,w,h,c,ec='none',r=0,**kw):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",fc=c,ec=ec,lw=1.1,**kw))
def disk(x,y,r,c,ec='none',**kw):
    ax.add_patch(Circle((x,y),r,fc=c,ec=ec,lw=1.1,**kw))
def arrow(x,y,u,v,size=10):
    ax.annotate('',(u,v),(x,y),arrowprops=dict(arrowstyle='-|>',lw=.95,color=ink,mutation_scale=size,shrinkA=0,shrinkB=0))
for k,x,y in zip('abcdefg',[0,354,1302,1741,0,760,1449],[13]*4+[550]*3):
    txt(x,y,k,32,'left',fontweight='bold',color='#231f20',fontfamily='DejaVu Sans')
names=['静态甲组','动态甲组','静态乙组']
for j,(mu,sd) in enumerate([(128,22),(182,18),(164,17)]):
    y=148+j*153
    x=np.linspace(54,236,150)
    a=(x-mu)/np.where(x<mu,sd,sd if j==0 else sd*.62)
    f=np.exp(-a*a/2)*(1+rng.normal(0,.024,len(x)))
    ax.fill_between(x,y,y-113*f,color=lilac)
    line(54,y,54,y-125);line(54,y,237,y)
    for t in [74,82,88,93,99,106,112,117,121,125,129,142,150,156,161,165,169,173,186,194,200,205,209,213,217,230]:
        line(t,y,t,y+3,'k',1)
    for t,l in zip([82,138,183,225],['0','$10^3$','$10^4$','$10^5$']):txt(t,y+16,l)
    txt([194,102,98][j],y-101,names[j][:2]+'状态\n'+names[j][2:]+'信号',18)
txt(144,505,'通道 11 信号强度')
# 通用数据图标
txt(592,34,'通道 11 的关联指标识别')
for i in range(4):
    y=144+i*67
    box(361,y,83,64,ink,'white',10)
    ax.add_patch(Ellipse((402.5,y+3),81,23,fc=ink,ec='white',lw=1))
    for x in [377,389,401]:disk(x,y+43,3,teal)
arrow(448,185,484,167)
txt(554,97,'三组数据')
for x,y in [(511,134),(550,151),(592,132)]:
    disk(x,y,19,silver);disk(x+2,y+1,14,'#bdbfc1')
txt(549,187,'+');txt(555,216,'候选指标库')
for i,c in enumerate([blue,sand,lilac,gold]):
    x,y=513+29*i,260+5*(-1)**i
    for a in np.linspace(0,2*np.pi,8,endpoint=False):
        u,v=x+14*np.cos(a),y+14*np.sin(a)
        line(x,y,u,v,ink,1);disk(u,v,2,ink)
    disk(x,y,7,c,ink)
arrow(484,290,631,290)
dash=(0,(2,2))
box(456,318,192,155,'none','black',14,linestyle=dash)
txt(499,334,'通道 11');arrow(482,345,503,363)
for x in [489,566]:
    for k,h in enumerate([31,62,47]):
        box(x+k*16,422-h,12,h,[sand,teal,sky][k],'#13796c',4)
arrow(540,392,562,392);txt(574,446,'指标组合\n响应特征',18)
for i,y in enumerate([133,278,418]):
    x=729
    disk(x,y,53,silver);disk(x+4,y+4,39,'#bec0c2')
    for a in ([.55] if i==0 else [-.95,-.16,.5,.96]):
        u,v=x+64*np.sin(a),y-64*np.cos(a)
        line(x+49*np.sin(a),y-49*np.cos(a),u,v,'#07786c',5)
        disk(u,v,11,teal,'#07786c');disk(u,v,4,sand)
    txt(x,y-11,names[i]+'数据')
    txt(x,y+24,'低响应' if i==0 else '高响应')
ax.plot([802,818,818,831,818,818,802],[65,65,259,272,284,478,478],c='k',lw=1.1)
txt(904,116,'指标分组')
x=np.arange(839,966)
ax.fill_between(x,247,247-103*np.exp(-.5*((x-903)/16)**2)*rng.normal(1,.03,len(x)),color=lilac)
line(839,134,839,247);line(839,247,966,247)
for x in [888,920]:line(x,134,x,247,'#b9bcbe',2,ls=dash)
txt(851,225,'+',19,color=deep);txt(951,225,'−',19,color='#ac9351')
txt(909,261,'通道 11');arrow(830,290,976,290)
for j,y in enumerate([30,179,330]):
    box(986,y,231,[141,145,151][j],'none','k',15,linestyle=dash)
    txt(1102,y+15,names[j]+'数据')
    for k in range(11):
        x=1028+27*(k%6)+rng.integers(-10,11)
        v=y+36+21*(k//4)+rng.integers(-5,6)
        if k in [0,1,2,4,5,6,8,9]:
            arrow(x,v+14,1099+(x-1101)*.55,y+112,6)
        box(x-14,v,28,17,sky if x<1107 else sand,'#767676',8,zorder=4)
    txt(1110,y+124+(j*4),'指标 11',19)
# 集合比较
for x,y,r,c in [(1455,190,99,'#989898'),(1530,194,80,'#bdb8db'),(1455,273,114,'#fff6ff')]:
    disk(x,y,r,c,alpha=.39)
for x,y,r in [(1455,190,99),(1530,194,80),(1455,273,114)]:disk(x,y,r,'none','k')
for x,y,t in [(1427,127,17),(1506,142,8),(1581,177,14),(1426,211,21),(1506,208,16),(1549,247,2),(1427,319,43),(1402,75,names[0]),(1600,96,names[1]),(1446,409,names[2])]:txt(x,y,str(t))
# 热图
values=np.array([[.65,.93,.72],[.44,.62,.67],[.88,1,.78],[-.62,-2.45,-1.67],[-.48,-1,-2.82],[-.35,-.47,-1.68],[-1,-1.41,-.78],[-1.41,-1.82,-1.16],[-1.68,-3.09,-2.34],[-1.41,-1.28,-.78],[-3.1,-3.46,-3.5],[-2.62,-1.58,-.8]])
for i,row in enumerate(values):
    for j,val in enumerate(row):
        box(1841+j*59.6,29+i*32.7,59.6,32.7,cmap((val+3.5)/4.5),'white')
    txt(2027,44+32.7*i,f'指标 {i+1:02}',20,'left')
for j in range(3):txt(1839+61*j,465,names[[2,0,1][j]],17,rotation=45)
for k in range(110):box(1783,81+2.3*k,13,2.5,cmap(1-k/109))
for k in range(5):txt(1805,94+54*k,str(1-k),20,'left')
txt(1758,209,'高低分组比值的对数（以 2 为底）',18,rotation=90)
# 每行按静态甲、动态甲、静态乙排列。三组比较共享同一份估读样本。
points=np.array([[.23,.01,-1.45],[.95,.77,.52],[1.25,.94,1.07],[-2.22,-1.61,-.68],[-.95,-2.48,-.49],[-.48,-1.64,-.4],[-1.28,-.77,-.88],[-1.72,-.95,-1.36],[-2.86,-2.15,-1.64],[-.68,-1.26,-2.01],[-3.18,-3.42,-2.81],[-1.43,-.76,-2.35],[-.58,-1.25,.80],[1.59,.52,2.01],[.94,-.9,.53],[2.22,-.65,-1.09],[2.7,-.65,2.36],[.07,1.32,-.21],[-.45,.9,-.71],[.71,.16,.85],[1.37,-.31,2.57],[1.6,.19,-.02],[.45,-.72,-1.29],[-.66,-1.55,.53],[.55,.02,1.44],[.49,-.29,-1.51],[.48,-.26,-.89],[-.45,.05,1.19]])
labels=[
{2:(500,684),3:(449,737),4:(244,896),25:(499,736),6:(398,896),7:(333,797),8:(220,840),9:(151,925),10:(335,848),11:(193,965),12:(269,792),13:(382,819),14:(567,712),15:(519,847),16:(588,829),17:(674,832),18:(454,659),19:(375,694),20:(423,774),21:(513,806),22:(589,774),23:(414,793)},
{1:(980,751),2:(1222,705),4:(1131,925),5:(1130,848),7:(1054,857),8:(999,887),9:(1055,929),10:(946,815),11:(877,977),12:(930,835),13:(1236,782),14:(1359,649),15:(1165,695),16:(1020,615),17:(1316,609),19:(1121,865),20:(1270,746),21:(1386,702),22:(1110,655),23:(1055,687),24:(1216,825),25:(1307,715),26:(1000,717),27:(1120,720),28:(1296,782)},
{1:(1728,729),2:(1904,655),3:(1914,682),4:(1764,896),5:(1754,940),6:(1827,896),7:(1805,827),8:(1677,839),9:(1656,921),10:(1621,866),12:(1589,823),23:(1744,853),13:(1944,837),11:(1559,995),14:(2042,719),15:(1904,805),16:(1812,797),17:(2016,832),18:(1794,661),19:(1813,693),20:(1893,772),21:(2086,770),22:(1980,719),24:(1915,886),25:(1982,787),26:(1631,756),27:(1819,763),28:(1910,724)}]
cloud=rng.normal(size=(680,3))*rng.choice([.16,.32,.49],(680,1),p=[.78,.16,.06])
for j,(left,right,zero,p,q) in enumerate([(95,735,414,0,1),(839,1425,1159,2,0),(1521,2167,1841,2,1)]):
    line(left,557,left,1029);line(left,1029,right,1029)
    line(zero,557,zero,1029,'#999999',2.5,ls=(0,(3,2)))
    line(left,768,right,768,'#999999',2.5,ls=(0,(3,2)))
    for i in range(-3,4):
        x=zero+83.5*i
        line(x,1029,x,1039);txt(x,1056,str(i))
    for i in range(-4,4):
        y=768-63*i
        line(left-10,y,left,y);txt(left-17,y,str(i),20,'right')
    def title(k):return names[k]+'指标分布\n高低分组比值的对数（以 2 为底）'
    txt((left+right)/2,1104,title(p),18)
    txt(left-68,794,title(q),18,rotation=90)
    for mask,c in [(abs(cloud[:,q])>.55,deep),(abs(cloud[:,p])>.42,blue),(np.max(abs(cloud[:,[p,q]]),axis=1)<.42,'#e4e4e4')]:
        ax.scatter(zero+83.5*cloud[mask,p],768-63*cloud[mask,q],s=26,c=c,alpha=.78,edgecolors='none')
    for i,v in enumerate(points,1):
        x,y=zero+83.5*v[p],768-63*v[q]
        c=(gold if v[p]*v[q]<0 else green) if min(abs(v[p]),abs(v[q]))>.43 else (blue if abs(v[p])>abs(v[q]) else deep)
        disk(x,y,5.2,c,zorder=5)
        if i in labels[j]:
            u,w=labels[j][i]
            a=max(abs(u-x)/31,abs(w-y)/13)
            if a>1:line(x,y,u-(u-x)/a,w-(w-y)/a,w=2,zorder=6)
            txt(u,w,f'指标{i:02}',17)
    x=[505,1211,1945][j]
    box(x,898,210,121,'white','#bfbfbf')
    txt(x+10,913,'错误发现率 < 0.05',18,'left')
    for k,(c,t) in enumerate(zip([green,gold,blue,ink],['两组同向','两组反向','仅'+names[p],'仅'+names[q]])):
        disk(x+21,935+22*k,4.7,c);txt(x+37,935+22*k,t,18,'left')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)


