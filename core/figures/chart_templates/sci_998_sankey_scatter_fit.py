# -*- coding: utf-8 -*-
"""跨语言信号图。曲线为目测估读，未标注的事件与点云按参考分布模拟。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Rectangle, Circle, PathPatch, Arc
from matplotlib.path import Path as Curve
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
colors = ["#222f84","#e41e24","#873c9e","#bf9fca","#ceefdf"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[j % len(pal)] for j in range(5)]
blue,red,purple,lilac,mint = colors
if os.getenv("NMA_FIG_CMAP"):
    cmap=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    lilac,purple=cmap(.68),cmap(.24)
rng=np.random.default_rng(8523)
W,H=2917,3126
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis('off')
def t(x,y,s,h=38,c='k',a='center',b=False,r=0,i=False):
    ax.text(x,y,s,fontsize=.3*h,color=c,ha=a,va='center',rotation=r,
            weight='bold' if b else 'normal',style='italic' if i else 'normal',zorder=9)
def line(x,y,c='k',w=2.4,**kw):
    ax.plot(x,y,color=c,lw=w*.3,zorder=3,**kw)
def rect(x,y,w,h,c,ec='none',lw=2):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=ec,lw=lw*.3))
def arrow(x,y,u,v,c,rad=0,dashed=True,w=1.2,sz=17):
    ax.annotate('',xy=(u,v),xytext=(x,y),arrowprops=dict(arrowstyle='->',color=c,connectionstyle=f'arc3,rad={rad}',lw=w*.3,ls=(0,(4,4)) if dashed else '-',mutation_scale=sz*.3))
for x,y,s in [(30,29,'A'),(1174,29,'B'),(1830,29,'C'),(30,1838,'D'),(29,2353,'E'),(1453,1838,'F')]:
    t(x,y,s,59,b=True)
# A. 两种语言的词序
t(551,68,'逐词对齐关系',55)
left='当 然 我已 有 了 充足 的 时间 来 表达 我的 看法 关于 神性 自从 那个 夜晚 在 那 浴室 地板 当 我 说话 对 神 直接'.split()
right='显然 我曾 拥有 时间 _ 充足 为了 表达 我的 看法 关于 _ 神性 自从 那个 夜晚 _ _ _ 在 那 地板 _ _ _ 浴室 我说 直接 对 神'.split()
for j,s in enumerate(left):
    y=221+57.1*j
    rect(0,y-23,87,46,'#f5f5f5')
    t(48,y,j+1)
    t(101,y-6,s,37,'k','left')
for j,s in enumerate(right):
    if s=='_': continue
    y=213+49.5*j
    rect(1020,y-23,87,46,'#f5f5f5')
    t(1067,y,j+1)
    t(766,y-7,s,37,'k','left')
for x,y in [(248,201),(232,1455)]:
    ax.add_patch(Arc((x,y+38),97,76,theta1=-90,theta2=90,color=lilac,lw=.7,alpha=.65))
    ax.scatter([x,x],[y,y+76],s=16,color=lilac,alpha=.65,lw=0)
u=np.linspace(0,1,140)
for j,k in enumerate([0,1,2,3,0,6,0,4,7,8,9,10,11,13,14,15,16,20,21,26,22,0,0,27,29,30,28]):
    if k:
        y0=201+57.3*j
        yy=y0+(201+49.66*(k-1)-y0)*u*u*(3-2*u)
        ax.fill_between(307+436*u,yy-14,yy+14,color=purple,alpha=.49,lw=0)
# B. 四条估读曲线与离散事件
traces=[
[19,17,18,12,18,13,17,17,17,20,25,15,16,18,20,16,16,13,22,15,12,26,13,15,22,27,16,16,20],
[24,14,13,13,18,24,19,25,23,15,13,7,17,14,19,25,19,15,23,16,13,20,20,22,17,11,18,18,5],
[9,16,19,19,23,26,14,18,18,23,21,11,17,17,13,21,24,17,22,25,16,13,14,18,22,14,26,21,22],
[14,20,15,19,22,20,22,22,24,17,23,24,20,10,14,16,19,19,27,20,6,26,13,16,18,5,16,23,19]]
for j,(top,trace) in enumerate(zip([88,509,956,1378],traces)):
    x=1309+2*j
    y=top+162
    col=blue if j<2 else red
    dark='#353535'
    t(x+55,top-17,('英语' if j<2 else '西班牙语')+(' · 样本1 · 通道19' if j%2==0 else ' · 样本3 · 通道26'),28,col,'left')
    t(x-79,top+66,'脉冲频率',36,col,r=90)
    t(x-79,y+72,'词条',36,col,r=90)
    line([x,x,x+325],[top,y+162,y+162],dark)
    line([x,x+325],[y+7]*2,'#d6d6d6')
    line([x+54]*2,[top,y+162],'#cfcfcf',2,ls=(0,(5,5)))
    for k in [0,16,32]:
        line([x,x+4],[y-k*5.06]*2,dark)
        t(x-16 if k!=32 else x-17,y-k*5.06-(15 if k==32 else 5),str(k) if k!=32 else '32 赫兹',26,dark)
    for k in [-100,0,200,400]:
        xx=x+54+k*.54
        line([xx]*2,[y+157,y+162],dark)
        t(xx+(6 if k==-100 else 0),y+182,k,25,dark)
    xx=np.linspace(x+6,x+309,len(trace))
    yy=y-np.array(trace)*5.05
    spread=rng.uniform(13,27,len(xx))
    ax.fill_between(xx,yy-spread,yy+spread,color=col,alpha=.30,lw=0)
    line(xx,yy,col)
    for q in range(50):
        n=rng.poisson(np.mean(trace)*.6)
        p=rng.choice(len(trace),n,p=np.array(trace)/sum(trace))
        xx=x+1+323*(p+rng.random(n))/len(trace)
        row=y+19+q*2.8
        ax.vlines(xx,row-3,row+3,lw=.67,color='k',zorder=4)
    if j%2:
        t(x+164,y-14,'n = 50 个词',27)
        t(x+168,y+219,'相对词起始时刻（毫秒）',28,dark)
# C、F. 坐标、回归带与双语标注
def frame(x,y,L,m,step):
    for c,dx,dy in [(blue,L,0),(red,0,-L)]:
        line([x,x+dx],[y,y+dy],c)
    for k in range(0,m+1,step):
        a=x+L*k/m
        b=y-L*k/m
        line([a,a],[y,y-7],blue)
        line([x,x+7],[b,b],red)
        t(a,y+34,k,45,blue)
        t(x-43,b,k,45,red)
def cloud(x,y,L,m,X,Y,alpha):
    ax.scatter(x+L*X/m,y-L*Y/m,s=5.1,c=[purple],alpha=alpha,edgecolors='none',zorder=2)
def fit(x0,x1,y0,y1,h0,h1):
    v=np.linspace(0,1,100)
    x=x0+(x1-x0)*v
    y=y0+(y1-y0)*v
    h=np.hypot(h0*(1-v),h1*v)
    ax.fill_between(x,y-h,y+h,color='#c6c6c6',alpha=.36,lw=0,zorder=2)
    line(x,y,purple)
def pair(px,py,x,y,s1,s2,h=45,opacity=1):
    ax.add_patch(Circle((px,py),8,fc=purple,ec='black',lw=.4,alpha=.8,zorder=4))
    start=x+np.clip(.55*(px-x),-len(s1)*h,len(s2)*h)
    line([px,start],[py,y+np.sign(py-y)*h*.46],'#999999',2.5,alpha=opacity)
    t(x-8,y,s1,h,blue,'right')
    t(x,y,'/',h)
    t(x+8,y,s2,h,red,'left')
def stats(x,y,n,r,unit='词'):
    t(x,y,f'n={n} 个匹配{unit}',44,purple,'left')
    t(x,y+51,'r = '+r,43,purple,'left',True,i=True)
t(2369,70,'样本1，微型传感器，通道3',46)
t(2335,966,'样本4，阵列传感器，通道37',46)
t(1791,833,'西班牙语脉冲频率\n（次／秒）',45,red,r=90)
t(2317,1760,'英语脉冲频率（次／秒）',46,blue)
frame(1951,780,622,100,20)
frame(1956,1647,633,35,5)
X=rng.gamma(6.7,4.7,3450)
Y=rng.gamma(8.7,4.1,3450)
X[rng.random(X.size)<.022]=0
Y[rng.random(Y.size)<.022]=0
cloud(1951,780,622,100,np.minimum(X,100),np.minimum(Y,100),.09)
fit(1951,2573,571,530,8,15)
for item in [(2210,366,2445,268,'难以置信','不可思议'),(2261,497,2306,405,'朋友','友人'),(2447,492,2565,398,'生活','人生'),(2078,588,2361,530,'技术','科技'),(2088,603,2274,575,'速度','速率'),(2086,629,2218,619,'以及','和'),(2081,498,2140,733,'重要','要紧')]:
    pair(*item)
stats(2395,632,3457,'0.07***')
X=rng.gamma(1.8,1.64,1246)+1
Y=np.where(rng.random(X.size)<.55,rng.gamma(1.45,2.0,X.size)+1,rng.uniform(4,35,X.size))
X[rng.random(X.size)<.66]=0
Y[rng.random(Y.size)<.4]=0
X[-1],Y[-1]=33.3,13.9
cloud(1956,1647,633,35,X,Y,.09)
fit(1956,2558,1466,1218,16,157)
for item in [(2123,1219,2240,1146,'方式','形式'),(2297,1295,2395,1200,'这些','那些'),(2182,1311,2295,1254,'好的','良好'),(2128,1320,2144,1353,'能够','可以'),(2163,1427,2225,1417,'一','一个'),(2129,1568,2230,1490,'看见','看到')]:
    pair(*item)
stats(2404,1545,1252,'0.08**')
# D. 双语通道相关性与置换示意
for y in (1884,2025): rect(352,y,268,65,mint)
for row,y in enumerate([1917,1981,2057,2122]):
    c=blue if row<2 else red
    t(348,y-5,'通道'+('1' if row%2==0 else 'n'),36,c,'right')

    for j,alpha in enumerate(([[.74,.27,.52,.29],[.55,.96,.25,.72]])[row%2]):
        ax.add_patch(Circle((392+65*j,y),23,fc=c,alpha=alpha,ec='none'))
for x,s in [(384,'词项1'),(488,'…'),(585,'词项n')]:t(x,1841,s,35)
t(82,2004,'皮尔逊相关系数',35,r=90)
ax.add_patch(Arc((206,1988),188,156,theta1=90,theta2=270,lw=.8))
for y in (1910,2066):arrow(185,y,211,y,'k',0,False,2.5,22)
arrow(656,1802,656,2242,'k',0,False)
t(695,2027,'对每个通道重复计算',36,r=90)
t(434,2245,'置换 1000 次',37,i=True)
def pie(x,y,r,p,lw=2.4):
    for a,b,c in [(270,270+3.6*p,lilac),(270+3.6*p,279+3.6*p,'#d5d5d5'),(279+3.6*p,630,'white')]:
        ax.add_patch(Wedge((x,y),r,540-b,540-a,fc=c,ec='black',lw=.3*lw))
pie(859,1940,110,19.4,1.35)
arrow(835,1874,1034,1954,purple,-.45)
arrow(763,1915,920,2064,'#969696',-.16)
t(1114,1980,'跨语言相似性',37,purple)
t(1066,2057,'随机基准水平',36,'#999999',i=True)
t(1065,2105,'二项检验  $p_0$ = 0.025（正相关）',34,'#999999',i=True)
rect(846,2138,507,269,'white','#00ad55')
for j,(s1,s2) in enumerate([('刺激集','信号采集方式'),('K','微型传感器'),('A1, A2, A3','微型传感器'),('KN','阵列传感器')]):
    for x,s in [(870,s1),(1080,s2)]:
        t(x,2203+j*46,s,34,'#231f20','left',j==0,i=True)
# E. 按刺激集统计
for x,y,label,p,n,count in [(308,2492,'K',5.7,105,'*6'),(695,2492,'A1',19.4,103,'***20'),(307,2866,'A2',11.5,96,'***11'),(696,2866,'A3',6.3,126,'*8'),(1054,2673,'KN',5.2,172,'*9')]:
    pie(x,y,135,p)
    t(x-208,y+66,label,40,b=True,i=True)
    t(x,y+(49 if label=='A1' else 35),count+('\n' if label=='A1' else '')+f'({p}%)',35,purple)
    t(x,y+(203 if label=='KN' else 165),f'（n={n} 个通道）',35)
t(1054,2830,'阵列传感器',36,i=True)
# F. 匹配短语
frame(1654,2537,573,50,10)
t(1873,1880,'样本2，通道27',46)
t(1538,2204,'西班牙语脉冲频率（次／秒）',45,red,r=90)
t(1982,2626,'英语脉冲频率（次／秒）',45,blue)
X=np.clip(rng.normal(32,5.6,93),19.5,46)
Y=np.clip(rng.normal(32,4.65,93)+.17*(X-31),23,47)
cloud(1654,2537,573,50,X,Y,.55)
fit(1877,2182,2197,2138,27,28)
for item in [(2124,2088,1990,1951,'红色衬衫和长裤','红衬衣和裤子'),(2075,2099,2438,2020,'你好，最近如何','你好，过得好吗'),(2050,2115,2383,2117,'你怎么写','你如何书写'),(2155,2146,2310,2199,'这是我的家','这里是我家'),(2052,2311,2333,2280,'戴上头盔','请戴好头盔'),(2055,2251,1868,2360,'我能听见','我听得到')]:
    pair(*item,37,.65)
stats(1995,2410,99,'0.22*','短语')
for x,p,s,label in [(1845,6.8,'*5','短语'),(2180,83.6,'*61','单词')]:
    pie(x,2808,132,p)
    t(x,2843,f'{s}({p}%)',35,purple)
    t(x,2963,label,36)
t(1845,3010,'（n=73 个通道）',35)
t(1350,3056,'排除一个在英语和西班牙语中\n脉冲频率均为零的通道',36,'#808080',i=True)
arrow(862,3072,1009,3105,purple,.43)
arrow(1785,2797,1424,2990,purple,.32)
# 矢量听觉及发声示意
def stroke(points,w,c='k'):
    path=Curve(points,[Curve.MOVETO]+[Curve.CURVE4]*(len(points)-1))
    ax.add_patch(PathPatch(path,fc='none',ec=c,lw=.3*w,capstyle='round'))
stroke([(1249,2619),(1260,2579),(1325,2585),(1330,2631),(1337,2678),(1293,2681),(1285,2706),(1276,2731),(1242,2726),(1245,2696)],5.5)
stroke([(1264,2683),(1238,2671),(1281,2663),(1266,2643),(1251,2610),(1293,2599),(1309,2626),(1317,2638),(1312,2650),(1306,2660)],5.5)
stroke([(1267,2642),(1282,2639),(1300,2650),(1287,2670)],5.5)
stroke([(2608,2989),(2607,2980),(2608,2968),(2607,2959),(2564,2971),(2556,2961),(2560,2944),(2562,2937),(2546,2936),(2557,2931),(2544,2924),(2571,2917),(2549,2913),(2524,2910),(2559,2887),(2558,2878),(2531,2788),(2664,2743),(2698,2835),(2714,2900),(2683,2880),(2685,2930),(2685,2950),(2688,2972),(2690,2989)],3.4,'#444444')
for j in range(3):
    for x,y,sign,w,h in [(1352+j*11.5,2657,1,5.4,14+j*12),(2500-j*16,2921,-1,8,20+j*17)]:
        stroke([(x,y-h),(x+sign*h*.55,y-h*.45),(x+sign*h*.55,y+h*.45),(x,y+h)],w)
t(2525,3050,'语音生成',46,i=True)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

