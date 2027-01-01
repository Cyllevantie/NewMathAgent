# -*- coding: utf-8 -*-
"""通用系统比较。散点、编码和分组轨迹均为示意数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon, FancyBboxPatch, Ellipse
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

def _resolve_colors():
    colors = ['#151515','#e42933','#377ebe','#4daf4a','#984ea3','#ff171f','#3175ff','#08ae21','#f6fb02','#dabf85','#96533b','#edddce','#6c5d55','#d66680','#67a76c']
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal=list(get_palette("auto"))
        colors=[pal[i%len(pal)] for i in range(len(colors))]
    if os.getenv("NMA_FIG_CMAP"):
        cm=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        colors[8:12]=[cm(f) for f in (.88,.7,.29,.55)]
    return colors

c=_resolve_colors()
fig=plt.figure(figsize=(3333/240,2203/240))
ax=fig.add_axes([0,0,1,1],xlim=(0,3333),ylim=(2203,0))
ax.axis('off')
k=72/240
def txt(x,y,s,size=44,color='#211e20',ha='center',**kw):
    ax.text(x,y,s,fontsize=size*k,color=color,ha=ha,va='center',zorder=20,**kw)
def line(xs,ys,color='#282728',w=2,**kw):
    ax.plot(xs,ys,color=color,lw=w*k,solid_capstyle='round',**kw)
def patch(p):
    ax.add_patch(p)
def ell(x,y,w,h,fc,ec='none',lw=1,a=1,angle=0):
    patch(Ellipse((x,y),w,h,angle=angle,fc=fc,ec=ec,lw=lw*k,alpha=a,zorder=5))
def rect(x,y,w,h,fc,a=1,ec='none',lw=1):
    patch(Rectangle((x,y),w,h,facecolor=fc,alpha=a,edgecolor=ec,lw=lw*k,zorder=4))
def poly(points,fc,ec='none'):
    patch(Polygon(points,fc=fc,ec=ec,lw=.4,zorder=5))
for label,x,y in zip('ABCDE',[38,881,2078,39,37],[30,30,30,691,1289]):
    txt(x,y,label,61,'black',weight='bold',family='DejaVu Sans')
# A 通过折点插值得到排序值
line([267,267,669],[92,522,522],'black',2.6)
for i in range(0,81,20):
    x=280+i*4.7
    line([x,x],[522,529]); txt(x,545,str(i),30)
for i in range(0,1501,500):
    y=513-i*.2675
    line([261,267],[y,y]); txt(255,y,str(i),30,ha='right')
txt(448,599,'综合排名',47)
txt(94,327,'互信息标准分数\n（系统指标汇总）',45,rotation=90)
for i,s in enumerate(['信号校正类','转换相关类','低负荷响应类']):
    txt(792,73+57*i,s,43,c[5+i],'right')
r=np.arange(1,80)
yy=np.interp(r,[1,2,3,4,5,7,8,9,10,11,12,13,16,19,22,24,29,30,35,38,44,45,49,51,56,60,64,68,70,76,77,79],
             [110,111,141,151,166,172,212,216,228,229,239,241,254,273,278,297,305,316,338,347,355,370,383,394,400,415,423,439,456,478,493,502])
xx=280+r*4.7
ax.scatter(xx,yy,s=(10*k)**2,color=c[0],alpha=.53,lw=0,zorder=4)
for i,s,x,y,j in [(1,'1',276,86,7),(2,'2_4',327,86,7),(3,'2_7',336,117,7),(5,'15',359,169,5),(9,'56',401,185,6),(12,'22',429,215,5),(13,'9',436,246,6),(16,'7',435,286,5),(48,'24_29',555,322,5),(49,'24_46',591,360,5),(63,'69',603,399,6)]:
    u,v=xx[i-1],yy[i-1]
    line([u,u+.68*(x-u)],[v,v+.68*(y-v)],'#999999',1)
    d=10 if j==7 else (14 if i>40 else 17)
    ell(u,v,d,d,c[j],'none' if j==7 else 'black',1.3,.88)
    txt(x,y,s,25 if j==7 else 35,c[j],family='Arial')
# B 框架示意
for x,s in [(1128,'标准环境下的系统'),(1720,'关联环境中的系统')]:
    txt(x,120,s,51,'black')
    line([x-212,x+212],[180,180],w=2.4)
txt(1125,261,'系统甲（基准组）',44,c[5],weight='bold')
txt(1599,223,'系统乙',44,c[5],weight='bold')
txt(1586,276,'系统丙',35)
txt(1867,244,'系统丁',45)
def arrow(x1,x2,y):
    ax.arrow(x1,y,x2-x1,0,width=2,head_width=21,head_length=29,length_includes_head=True,color='#242324',lw=0)
arrow(1293,1486,438); arrow(1466,1289,478)
txt(1395,365,'充分性',47); txt(1407,524,'必要性',47)
for d,f,e in [(285,'white','#888888'),(276,'#faf7e1','#c4cccd'),(270,c[9],'#885b34')]:
    ell(1085,445,d,d,f,e,2)
rng=np.random.default_rng(8569)
for xx0,yy0,xx1,yy1 in [(991,385,1090,334),(983,413,1126,359),(1110,362,1197,447),(1190,426,1142,529),(1130,512,1034,542)]:
    for j in range(8):
        a,b=np.array([xx0,yy0])+rng.normal(0,11,2)
        u,v=np.array([xx1,yy1])+rng.normal(0,13,2)
        line([a,u],[b,v],c[10],4 if xx0<=1110 else 2,zorder=7,alpha=.7,ls=':' if xx0==1130 else '-')
for x,y in rng.uniform([983,431],[1057,516],(12,2)):
    ell(x,y,7,7,c[10])
def silhouette(x,y,scale,fc,flip):
    def xy(u,v): return x+u*scale*flip,y+v*scale
    def shape(u,v,w,h,f,ang=0):
        ell(*xy(u,v),w*scale,h*scale,f,angle=ang*flip)
    t=np.linspace(0,1,70)
    tail = xy(-50+137*t-30*np.sin(np.pi*t),40+55*t+13*np.sin(t*2*np.pi)) if flip==1 else xy(-48-145*t,39+42*t-18*np.sin(t*np.pi))
    line(*tail,'#b68e81',7*scale)
    shape(0,0,151,80,fc,-29)
    if flip<0:
        shape(-26,14,74,76,fc)
        shape(-12,50,58,9,'#b68e81')
        shape(29,17,15,67,fc,5)
    shape(60,-49,61,39,fc,-35)
    shape(41,-63,18,15,'#ceada2')
    shape(76,-59,4,4,'#392820')
    shape(15,31,39,9,'#b68e81',-14)
    shape(89,-68,6,5,'#b68e81')
silhouette(1636,459,1,'#e8e1d8',1)
ell(1847,321,38,48,c[11])
for side in (-1,1):
    points=[(0,337),(12,337),(13,350),(43,360),(55,406),(75,454),(98,468),(84,467),(94,490),(83,490),(42,426),(31,398),(28,431),(36,490),(30,551),(28,621),(38,645),(17,645),(11,569),(0,484)]
    poly([(1847+side*u,v) for u,v in points],c[11])
# C 模拟数字编码矩阵
for x,y,s in [(2436,184,'模块 12－指标 09\n系统响应单元\n（类型一）'),(3005,184,'模块 02－指标 15\n信号偏移量\n与校正单元\n（类型二）'),(2338,773,'模块 02－指标 22\n多通道信号强度变化\n归一化单元（类型三）'),(3053,773,'指标 07\n双通道信号差异\n校正单元（类型四）')]:
    txt(x,y,s,44,linespacing=1.1)
for x,y in [(2281,377),(2061,921)]:
    for i,s in enumerate('甲乙丙丁'):
        txt(x,y+i*54,'系统'+s+'：',45,ha='right')
def matrix(x,y,w,n,col,label,rows=(0,),span=1):
    dx=w/n
    rect(x,y,w,210,c[8])
    vals=rng.integers(0,10,n)
    for i in range(4):
        for j,num in enumerate(vals):
            if i in rows and col<=j<col+span:
                rect(x+j*dx,y+52.5*i,dx,52.5,'white')
                num=(num+7)%10
            txt(x+(j+.5)*dx,y+52.5*i+25,str(num),42,'#191608',family='DejaVu Sans Mono',weight='bold')
    for j in range(span):
        u=x+(col+j+.5)*dx
        line([u,u],[y+210,y+246],w=1.5)
    txt(x+(col+span/2)*dx,y+273,label,44)
matrix(2285,351,145,5,2,'25')
matrix(2478,351,173,6,2,'146')
matrix(2802,357,143,5,2,'373',(0,3))
matrix(2963,357,242,8,4,'415')
matrix(2063,898,210,7,3,'103')
matrix(2295,898,247,9,3,'119–120',(0,),2)
matrix(2562,898,147,5,2,'138',(1,))
matrix(2868,898,340,11,5,'142')
# D 通用双路信号流程
for x,s in [(443,'输入信号'),(867,'样本汇集'),(1435,'系统内的响应比较')]:
    txt(x,748,s,44)
def pulse(x,y,w,h,color):
    for j in range(15,0,-1):
        ell(x,y,w+j*8,h+j*6,color,a=.023)
    t=np.linspace(0,1,60)
    line(x-w/2-t*w*.85,y+np.sin(6*t)*h*.27,color,2,zorder=6)
    patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle=f'round,pad=0,rounding_size={h/2}',fc=color,ec='#00000044',lw=.6,zorder=7))
    line([x-w*.30,x-w*.05],[y-h*.25]*2,'white',2,alpha=.25,zorder=8)
for i,(y,s) in enumerate([(872,'信号甲\n（基准）'),(1063,'信号乙\n（基准或变体）')]):
    pulse(454,y,92,32,c[13+i]); txt(430,y+64,s,33)
    x=825+i*74; v=852+i*20
    poly([(x-16,v),(x-16,v+27),(x-45,v+107),(x-35,v+116),(x+35,v+116),(x+45,v+107),(x+16,v+27),(x+16,v)],'#edf1f2','#acb6b9')
    ell(x,v,39,9,'#e2eaec','#9eaaae')
    ell(x,v+100,85,34,c[13+i],a=.55)
    ell(x,v+89,72,17,'white',c[13+i],a=.61)
for x,s,t in [(647,'分路','独立采集'),(1105,'汇总','按强度归一化\n等权合并')]:
    arrow(x-45,x+47,986);txt(x,943,s,34);txt(x,1015 if x==647 else 1037,t,33)
txt(858,1128,'动态变化\n阶段',33)
silhouette(1441,939,1.36,c[12],-1)
poly([(1429,952),(1487,834),(1564,968)],'#eacacc')
ell(1561,877,185,182,'white','#999999')
for x,y,j in [(1599,851,13),(1588,891,13),(1582,917,13),(1560,873,14)]:
    pulse(x,y,62,22,c[j])
txt(1480,1127,'独立系统\n分组比较',33)
txt(1480,1191,'统一初始状态下的模拟结果',38)
# E 各组时间轨迹，圆点为模拟观测，条形为各列均值
groups=[
 [[(7,.2),(22,.69)],[(-13,.91),(11,.18)],[(-27,.28),(-9,1.6)],[(12,-1.62),(24,1.32)],[(-15,-.58),(0,.32),(1,.69),(5,-.6),(6,-1.6),(25,-.4),(28,.17)]],
 [[(-23,-4),(-3,-4),(24,-4),(-3,-1.5)],[(-17,-1.62),(-10,-4),(26,-4)],[(-25,-4),(-2,-4),(22,-4)],[(-20,-4),(3,-4),(27,-4)],[(-34,-4),(-14,-4),(0,-4),(18,-4),(35,-4)]],
 [[(-17,-1.25),(-4,-1.52),(15,-1.39)],[(-24,-1.8),(-6,-2.3),(17,-2.08)],[(-27,-2.44),(-13,-4),(11,-4)],[(-28,-4),(0,-4),(25,-4)],[(-37,-4),(-23,-4),(-10,-4),(11,-4),(25,-4),(42,-4)]],
 [[(-31,-.2),(-13,-.22),(6,-.4),(23,-.45)],[(-9,.43),(-9,-.23),(19,-.31)],[(-12,-.73),(-9,.59),(1,-1.51),(13,-.37)],[(-2,-1.29),(-2,-.72),(0,.62),(12,-.55)],[(-20,-.69),(-16,-3.24),(3,-.85),(4,-.26),(20,2.52),(25,1.05),(29,-.67),(31,-1.34)]],
 [[(-27,-4),(-10,.21),(-1,-.32)],[(-4,-.9),(1,-4),(12,-1.63)],[(-7,.58),(1,-4),(22,-1.14)],[(-2,-4),(1,3),(5,0)],[(-27,-4),(-1,.21),(2,-4),(3,3),(13,-2.28),(26,-4)]]]
for g,(left,title) in enumerate(zip([318,917,1517,2116,2715],['系统乙基准型（对照）','变体一','变体二','变体三','变体四'])):
    txt(left+283,1330,title,52)
    for value in np.arange(-4.5,3.1,.5):
        y=1660-value*72.5
        line([left,left+567],[y,y],'#eaeae9',6)
        if g==0 and value==int(value):
            line([left-15,left],[y,y],w=3)
            txt(291,y,{-4:'未检出',3:'占优'}.get(value,str(int(value))),39,ha='right')
    for i,obs in enumerate(groups[g]):
        x=left+64+i*109.6
        line([x,x],[1417,2011],'#eaeae9',6)
        line([x,x],[2011,2018],w=3)
        txt(x,2050,['2','3','6','9','>12'][i],45)
        h=-72.5*np.mean([v for _,v in obs])
        rect(x-44,1660,88,h,c[g],.55 if not g else .49)
        for dx,v in obs:
            ell(x+dx,1660-v*72.5,27,25,c[g],a=.55 if not g else .49)
        if g in (1,2) and i!=3:
            txt(x,1401,'***' if i==4 else ('**' if g==1 and i==0 else '*'),47,c[5],family='Arial',weight='bold')
    rect(left,1417,567,594,'none',1,'#343434',3)
txt(73,1716,'竞争指数的常用对数\n（信号乙 / 信号甲）',49,rotation=90)
txt(1720,2150,'启动后经过的天数',56)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

