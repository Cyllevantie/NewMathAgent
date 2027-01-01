# -*- coding: utf-8 -*-
"""方向提示、信号记录和空间分布示例。曲线与散点均为示意数据。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Ellipse, Rectangle, FancyArrowPatch
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from scipy.interpolate import CubicSpline
import numpy as np
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
rng=np.random.default_rng(8601)
base=['#00ae58','#792981','#4a69b6','#e2b91d','#006fb4','#8b908e','#439ed0','#fc392a']
cm=LinearSegmentedColormap.from_list('speed',['#45469a','#5065ae','#3986c5','#00aad7','#00ac94','#9abc44','#e4b22e','#ffcd43','#e5e938'])
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    p=list(get_palette('auto'))
    base=[p[i%len(p)] for i in range(len(base))]
if os.getenv('NMA_FIG_CMAP'):
    cm=plt.get_cmap(os.environ['NMA_FIG_CMAP'])
    if not os.getenv('NMA_FIG_PALETTE') and not os.getenv('NMA_FIG_CUSTOM_COLORS'):
        base=cm(np.linspace(.05,.94,8))
G,P,B,Y,D,A,H,R=base
K='#231f20'
fig=plt.figure(figsize=(2174/144,1698/144))
ax=fig.add_axes([0,0,1,1],xlim=(0,2174),ylim=(1698,0))
ax.axis('off')
def txt(x,y,s,n=24,r=0,c=K,b=False):
    ax.text(x,y,s,fontsize=n/2,rotation=r,ha='center',va='center',color=c,weight='bold' if b else 'normal',clip_on=False,zorder=8)
def l(x,y,c=K,w=1.4,style='-',alpha=1):
    ax.plot(x,y,color=c,lw=w/2,ls=style,alpha=alpha,solid_capstyle='butt',zorder=3)
def box(x,y,w,h,c,e='none',lw=2):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=e,lw=lw/2,zorder=2))
def poly(x,y,c,e='none'):
    ax.add_patch(Polygon(list(zip(x,y)),fc=c,ec=e,lw=.55,zorder=2))
def oval(x,y,w,h,c,e='none',a=0):
    ax.add_patch(Ellipse((x,y),w,h,angle=a,fc=c,ec=e,lw=.5,zorder=2))
def arrow(x,y,X,Z,c=K,w=2,both=False,rad=0):
    ax.add_patch(FancyArrowPatch((x,y),(X,Z),arrowstyle='<->' if both else '->',mutation_scale=11,lw=w/2,color=c,connectionstyle=f'arc3,rad={rad}',shrinkA=0,shrinkB=0,zorder=4))
def curve(x,y,c=K,w=1.6):
    t=np.arange(len(x)); u=np.linspace(0,len(x)-1,250)
    l(CubicSpline(t,x)(u),CubicSpline(t,y)(u),c,w)
def axes(x,y,X,Z,xt,yt):
    l([x,x,X],[y,Z,Z])
    for a,s in xt:
        l([a,a],[Z,Z-8])
        if s!='': txt(a,Z+23,s)
    for a,s in yt:
        l([x,x+9],[a,a])
        if s!='': txt(x-30,a,s)
for s,x,y in zip('abcdefghi',[10,721,1134,1765,10,998,1770,10,1409],[13]*4+[727]*3+[1207]*2):
    txt(x,y,s,35,b=True)
# a 交互流程
poly([4,568,561,636,561,568,4],[133,133,121,152,183,171,171],A)
for x,s in [(4,'间隔'),(229,'提示'),(458,'反馈'),(635,'间隔')]:
    l([x,x],[52,586],'#4c4e4f',3.3);txt(x+21,92,s,23,90)
for x,s in [(116,'3–15 秒'),(341,'时长不定'),(544,'4 秒')]:txt(x,152,s,22,c='white')
for x,y,mode in [(91,315,0),(91,528,0),(368,315,1),(367,528,2),(540,315,3),(539,528,4)]:
    v=y-120
    for i in range(5):
        q=x-76+i*32
        u=v+[19,6,0,0,6,19][i]; z=v+[19,6,0,0,6,19][i+1]
        poly([q,q+32,q+32,q],[u,z,z+33,u+33],'#cfcfd1','#b1b1b2')
        if (mode,i) in [(1,2),(3,4)]:
            for j in range(2,33,6):l([q,q+32],[u+j,z+j],'black',3)
        if (mode,i) in [(2,2),(4,0)]:
            for j in range(2,33,7):
                a=u+(z-u)*j/32;l([q+j,q+j],[a,a+33],'black',3.4)
    l([x,x],[v+27,v+59],'#505354',4)
    for i in range(40):
        oval(x,y,92-i*2.1,96-i*2.2,np.array([180,177,179])/255+i*.006)
    # 抽象移动单元
    curve([x-9,x-17,x-16,x-13,x-17],[y,y+18,y+30,y+40,y+47],'#716561',3)
    oval(x-3,y-20,27,52,'#505153',a=25)
    oval(x+3,y-46,17,21,'#4d4d4d')
    for j in [-1,1]:oval(x+3+j*9,y-42,6,6,'#988277')
    sign=1 if y<400 else -1
    arrow(x+sign*27,y-48 if sign>0 else y-35,x+sign*25,y+20 if sign>0 else y+32,'black',4,False,-.55*sign)
    if mode in [1,2]:
        arrow(x+26*sign,v+20,x+61*sign,v+20,'black',2.2)
for x,y in [(297,405),(443,189),(558,253),(558,467)]:
    poly([x-8,x,x+8],[y,y-12,y],'#1ea9e5')
    for i in range(12): oval(x,y+3-i*.15,17-i*1.3,17-i*1.3,np.array([.11,.65,.92])+i*np.array([.075,.028,.006]))
for x,y in [(298,189),(442,405)]:
    for j in [-1,1]:l([x-8,x+8],[y-8*j,y+8*j],R,4)
for y in [306,535]:arrow(143,y,218,y,G,4)
arrow(156,343,222,506,P,4);arrow(163,500,222,354,P,4)
for i in range(5):
    box(244,284+i*13.6,67,6.5,K);box(239+i*13.5,504,7,66,K)
txt(282,266,'右侧提示',23);txt(277,485,'左侧提示',23)
# b 反馈率与频数
for i,h in enumerate([162,187,174,177,180,162,171,193,202,205]):
    box(823+24.9*i,240-h,20,h,A,K)
axes(803,24,1088,240,[(833+i*24.9,i+1) for i in range(10)],[(240-i*21.6,{0:'0.5',6:'0.8',10:'1.0'}.get(i,'')) for i in range(11)])
l([803,1088],[111]*2,K,2,(0,(6,6)))
txt(726,132,'反馈率',24,90);txt(946,300,'对象编号')
counts=[2,5,19,18,35,41,39,75,95,133,110,131,144,151,121,110,147,112,112,142,207,332,468,345,288,300,414,440,392,384,378,289,250,201,129,74,24,4,1,3]
for i,h in enumerate(counts):box(820+i*5.83,574-.459*h,5.83,.459*h,H,K)
axes(802,344,1093,574,[(831+58*i,[-20,'',0,'',20][i]) for i in range(5)],[(574-i*23,{0:0,10:500}.get(i,'')) for i in range(11)])
l([947]*2,[350,574],K,3,(0,(4,4)));txt(746,458,'次数',24,90)
arrow(807,625,1087,625,both=True);txt(763,623,'向右');txt(1120,623,'向左')
txt(947,651,'角速度 (弧度/秒)')
# c、d 提示前后时序
paths=[[120,118,116,127,125,115,120,124,122,126,132,137,138,137,140,145,147],
[245,249,252,251,248,247,250,251,245,240,241,245,248,245,245,249,245],
[533,543,541,539,548,554,546,538,531,518,505,495,484,475,468,461,457],
[423,421,422,422,424,430,436,444,454,464,476,488,500,512,524,530,523],
[122,121,120,120,122,121,117,114,112,110,108,107,106,106,105,105,106],
[539,540,541,541,540,537,533,523,510,499,489,481,474,468,462,457,453]]
for i,(x,y) in enumerate([(1263,82),(1505,82),(1262,373),(1504,373),(1902,79),(1903,373)]):
    w=264 if i>=4 else 209
    z=y+(209 if i!=5 else 209);zero=y+105
    axes(x,y,x+w,z,[(x+w*j/(6 if i<4 else 5),int((j-1)/2) if i in [2,3,5] and j%2 and (i!=5 or j!=3) else '') for j in ([1,3,5] if i<4 else range(1,6))],
         [(zero+j*45.3,-5*j if i not in (1,3) and j%2==0 else '') for j in range(-2,3)])

    u=np.linspace(0,1,300);v=CubicSpline(np.linspace(0,1,17),paths[i])(u)
    c=G if i in [0,1,4] else P
    if i>=4:
        for _ in range(19):
            fluct=CubicSpline(np.linspace(0,1,7),rng.normal(0,3,7))(u)
            l(x+w*u,v+fluct+rng.normal(0,6)+rng.normal(0,10)*u,c,1.2,alpha=.32)
    l(x+w*u,v,c,4)
    l([x,x+w],[zero]*2,'#85888a',2)
    t=x+(35 if i<4 else 53);l([t,t],[z,y],K,2.2,(0,(5,5)))
for x in [1348,1990]:
    txt(x,62,'提示一致');txt(x,355,'提示不一致')
for x,s,t in [(1190,'向左','向右'),(1831,'一致','不一致')]:
    arrow(x,90,x,283,both=True);txt(x,68,s);txt(x,302,t);txt(x-55,333,'角速度 (弧度/秒)',23,90)
txt(1489,644,'提示开始后的时间 (秒)');txt(2035,644,'提示开始后的时间 (秒)')

# e 多点记录示意
oval(23,765,33,33,'#acd5a4');txt(123,766,'信号模块 1.3');box(43,785,160,17,'#8d9094',K)
curve([43,43,43,46,95,163,206,225,218,190,154,118,78,43],[888,856,831,806,806,825,855,926,990,1031,1063,1075,1063,1046])
curve([43,69,93,129,163,178,163,134],[909,902,882,886,911,959,1000,1044])
curve([50,80,92,127,165,177],[889,877,866,878,905,949])
oval(126,954,85,132,'#deeedb',a=-17)
poly([60,81,77,84,74],[904,889,928,989,927],K)
for i,h in enumerate([981,951,914,1022,954,1006,974]):
    x=89+i*12
    l([x,x],[803,h],K,2);poly([x-10,x,x+10],[h+10,h-11,h+10],'#a4d3e7')
l([63,72,108,116,149,182],[971,1010,1021,1048,1036,1048],K,1.3,'--')
l([225,265],[842]*2,K,2);l([245]*2,[823,861],K,2)
for x,y,s in [(245,803,'上'),(245,878,'下'),(211,841,'左'),(279,841,'右')]:txt(x,y,s,21)
def pulses(n,count):
    a=np.zeros(n)
    a[rng.integers(1,n-2,count)]=rng.exponential(1,count)
    return a
def signal(a,t):
    b=np.convolve(a,np.exp(-np.arange(int(8*t))/t))[:len(a)]
    return (b-b.mean())/b.std()
n=1100; ev=pulses(n,118)
ev[[382,449,712,915]]=[7,4,6,4]
for i in range(14):
    v=signal(ev+pulses(n,42)*.63,rng.uniform(4,14))
    l(np.linspace(360,933,n),753+i*29.4-4.5*v+rng.normal(0,3.3-i*.15,n),K,1.15)
txt(327,957,'测点编号',23,90)
l([343,343,399],[1106,1149,1149],K,2);txt(370,1168,'10 秒');txt(325,1134,'相对变化 10 倍',17,90)
# f 不同衰减常数的响应
n=900; ev=pulses(n,102)*.54
ev[[110,256,327,575,685]]=[3,4,2,6,4]
for i,(c,val,t) in enumerate([(B,2.1,24),(G,5.3,11),(Y,10.1,6)]):
    a=ev.copy();a[575]*=[1.65,1,.45][i];a[685]*=[.3,1.6,1.4][i];a[110]*=[1.7,1.2,.25][i]
    v=signal(a+pulses(n,76)*.35,t)
    v=np.convolve(v,[.25,.5,.25],mode='same')
    l(np.linspace(1030,1698,n),842+126*i-21*v+rng.normal(0,3,n),c,2)
    txt(1621,887+i*126,f'测点 {3-i}   λ = {val}',22)
l([1021,1021,1089],[1089,1131,1131],K,2);txt(1055,1149,'2 秒');txt(1004,1093,'相对变化 5 倍',18,90)
# g 相关性
axes(1844,839,2112,1119,[(1844+i*26.8,{0:0,10:1}.get(i,'')) for i in range(11)],[(1093-i*25.4,{0:0,9:'0.9'}.get(i,'')) for i in range(10)])
txt(1771,984,'归一化相关性',23,90);txt(1978,1163,'时间偏移 (秒)')
u=np.linspace(0,1,160)
for i,c in enumerate([Y,G,B]):
    l(1853+259*u,1092-250*np.exp(-[9,5.5,4][i]*u**1.14)+[14,4,0][i]*np.sin(u*6)*np.exp(-u*2),c,4)
curve([1984,2000,2050,2123,2147,2144,2122,2097,2064,2046,2008,1984],[758,743,745,786,850,893,925,971,975,978,970,971],K,2.3)
curve([2022,2014,2015,2043,2080,2109,2099,2083,2065,2047,2022,2022],[903,885,836,811,822,870,908,923,942,945,930,903],K,2.3)
curve([2022,2034,2077],[903,918,925],K,2.1)
for i,(x,y,c) in enumerate([(2088,874,Y),(2049,870,'#59b179'),(2048,927,B)]):
    oval(x,y,18,18,c);txt([2064,2050,2007][i],[898,845,955][i],f'测点 {i+1}',22,c=c)
# h 联合空间分布
axes(240,1245,626,1605,[(240+i*48.25,{0:0,4:2,8:4}.get(i,'')) for i in range(9)],[(1245+i*40,{0:2,4:0,8:-2}.get(i,'')) for i in range(10)])
axes(811,1245,1197,1605,[(811+i*43,{0:2,4:0,8:-2}.get(i,'')) for i in range(10)],[(1245+i*51.4,{0:-2,6:-5}.get(i,'')) for i in range(8)])
arrow(326,1509,573,1292);l([858,1095],[1335,1470],K,2.3)
n=310
a=rng.beta(2.1,2.3,n)
x=280+318*a
y=1295+246*a**1.7+rng.normal(0,38,n)
y=np.maximum(1253,np.minimum(y,1572))
z=1250+350*rng.beta(1.4,1.7,n)
xx=875+190*a+.28*(1430-z)+rng.normal(0,58,n)
keep=(xx>824)&(xx<1189)
v=np.clip(rng.normal(.17,.115,n)+.53*np.exp(-((z-1370)/96)**2-((a-.65)/.36)**2),.01,.99)
for X,Z in [(x,y),(xx,z)]:ax.scatter(X[keep],Z[keep],s=52,c=cm(v[keep]),edgecolors='none',zorder=5)
for x,s,t in [(174,'前端','后端'),(745,'上端','下端')]:
    arrow(x,1357,x,1480,both=True);txt(x,1300,s,23,90);txt(x,1540,t,23,90);txt(x-22,1419,'毫米',21,90)
for x,w,s,t in [(433,131,'内侧','外侧'),(998,78,'前端','后端')]:
    arrow(x-w,1670,x+w,1670,both=True);txt(x-w-52,1670,s);txt(x+w+52,1670,t);txt(x,1686,'毫米',20)
for i in range(100):box(1222,1241+i*3.63,24,3.9,cm(1-i/100))
txt(1234,1218,'快');txt(1234,1626,'慢');txt(1269,1249,10);txt(1272,1597,'0.2');txt(1302,1424,'衰减常数 λ (每秒)',23,90)
# i 各方向系数
axes(1478,1262,1891,1603,[(1567,'横向'),(1694,'纵向'),(1816,'垂向')],[(1603-i*34.1,{0:0,5:1,10:2}.get(i,'')) for i in range(11)])
txt(1422,1430,'系数 (任意单位)',23,90);txt(1684,1670,'维度')
for x,y,e,s,ys in [(1567,1429,26,'外侧',[1267,1264,1348,1388,1435,1474,1481,1505,1524,1575]),(1694,1419,22,'前端',[1275,1308,1342,1374,1424,1446,1452,1466,1504,1565]),(1816,1516,13,'上端',[1449,1476,1493,1495,1494,1519,1520,1538,1577,1597])]:
    box(x-39,y,78,1603-y,D)
    arrow(x-41,1603,x-41,1383)
    txt(x-56,1476,s,22,90);txt(x,1364,'***',24)
    l([x,x],[y-e,y+e],K,2.3)
    for j in [-1,1]:l([x-4,x+4],[y-e*j]*2,K,2.3)
    ax.scatter(x+rng.uniform(-7,7,len(ys)),ys,s=29,color=A,edgecolors='none',zorder=5)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.02,facecolor='#FFFFFF')
plt.close(fig)

