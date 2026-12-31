# -*- coding: utf-8 -*-
"""按参考图估读的模拟分布及信号轨道，非实测数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, Polygon, FancyBboxPatch
from matplotlib.colors import to_rgb
from scipy.interpolate import PchipInterpolator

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

base = ['#422467','#ae85b7','#233982','#068bd0','#00bea4','#70cce0','#ffb666','#ff3f4b','#a00f40','#920033','#b4b5b7','#001512','#a3bdcb','#f23b1d']
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    base=[pal[i%len(pal)] for i in range(len(base))]
cm=os.getenv("NMA_FIG_CMAP","").strip()
cloud=np.array([to_rgb(c) for c in base[:10]]) if not cm else plt.get_cmap(cm)(np.linspace(.02,.98,10))[:,:3]
rng=np.random.default_rng(8563)
fig=plt.figure(figsize=(9.04,10.5))
ax=fig.add_axes([0,0,1,1],xlim=(0,904),ylim=(1050,0))
ax.axis("off")
ink='#1c191b'
def label(x,y,s,h=13,angle=0,bold=False,color=ink,**kw):
    ax.text(x,y,s,fontsize=h*.72,ha='center',va='center',rotation=angle,weight='bold' if bold else 'normal',color=color,zorder=10,linespacing=1.1,**kw)
def line(x,y,X,Y,c=ink,w=1):
    ax.plot([x,X],[y,Y],lw=.72*w,color=c,solid_capstyle='butt')
def arrow(x,y,X,Y,c=ink,w=1.3):
    ax.arrow(x,y,X-x,Y-y,width=w,head_width=7,head_length=6.5,length_includes_head=True,fc=c,lw=0,zorder=4)
def rect(x,y,w,h,c='white',ec=ink,lw=.6):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec=ec,lw=lw))
def dot(x,y,w,h,c,ec=ink,a=0,lw=.6):
    ax.add_patch(Ellipse((x,y),w,h,fc=c,ec=ec,angle=a,lw=lw,zorder=3))
for ch,x,y in zip('ABCDE',[11,277,11,578,578],[12,12,311,311,647]):
    label(x,y,ch,29,bold=True,fontfamily='DejaVu Sans')
# A 两种控制状态
for dy in [0,124]:
    y=131+dy
    line(28,y,250,y,w=1.5)
    for x in [36,197]:
        rect(x+dy/60,y-7,45,14,'#080b0f')
    for x,s in [(80,-1),(198,1)]:
        line(x+dy/60,y,x+dy/60,y-17)
        arrow(x+dy/60,y-17,x+dy/60+12*s,y-17)
    t=np.linspace(-1,1,51)
    ax.fill_between(117+dy/60+t*13,y-(1-t**2)*(20 if dy else 39),y,fc='#ffd076',ec=ink,lw=1)
    dot(122+dy/60,y,8,8,base[3])
    t=np.linspace(0,1,60)
    ax.plot(118+dy/60+t*100,y+14+dy/62+16*np.sin(t*np.pi),color='#418cf0',lw=1)
    for k in range(1 if dy else 3):
        ax.plot(215+3*k+dy/60+30*t,y-25-k*10-3*np.sin(9*t),lw=1,c=ink)
    dot(81,63+dy*1.15,12,10,base[7],a=-15,lw=1)
    ax.annotate('',(112+dy/30,86+dy*1.16),(91,66+dy*1.16),arrowprops=dict(arrowstyle='-|>',lw=.9,color=ink,ls=':' if dy else '-',connectionstyle='arc3,rad=.2'))
label(81,46,'调控因子',14)
label(50,92,'开放区域\n可用信号',13)
label(158,96,'参数\n变异',13)
label(220,67,'单元',13)
line(101,104,110,114)
line(138,113,126,127)
label(79,178,'调控因子\n移除',14)
line(75,199,89,213,w=2)
line(75,213,89,199,w=2)
# B 处理流程
label(332,90,'从正常样本中\n分离阳性单元\n构建初始集',13,bold=True)
label(483,78,'混合调控因子移除',14,bold=True)
tr=matplotlib.transforms.Affine2D().rotate_deg_around(336,166,-25)+ax.transData
for x,y,w,h,c in [(325,147,22,37,'#efeff4'),(326,157,20,24,base[13]),(324,146,24,5,'#aaadb5')]:
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=2',fc=c,ec='#969ba4',lw=.6,transform=tr))
ax.plot([336,336,338,342,347,350,350],[148,126,123,122,123,127,137],transform=tr,c='#b7bac2',lw=2)
rect(401,102,94,68)
label(447,121,'系统响应\n调节因子',13)
label(447,151,'因子',12)
arrow(426,160,472,160)
dot(481,160,9,10,base[7])
line(496,102,511,150)
line(496,170,511,156)
label(537,119,'汇集控制库\n采集信号\n（阳性）',9)
for i in range(4):
    x=516+14*(i%2)
    line(x,144+i*7,x+19,144+i*7)
    arrow(x+4,143+i*7,x+12,143+i*7,base[3 if i==0 else 8],2)
label(530,176,'驱动器',9)
dot(532,193,11,19,base[12],'#778897')
dot(527,198,17,8,base[12],'#778897')
def unit(x,y,d,j):
    dot(x,y,d*.88,d,base[j],'#565861')
    dot(x,y,d*.78,d*.9,'#f9abab','none')
    pts=rng.normal(0,d*.123,(46,2))
    ax.scatter(x+pts[:,0],y+pts[:,1],s=.32,c=rng.choice(base[:8],46),lw=0,zorder=4)
unit(416,160,14,3)
unit(308,223,17,4)
for y in [201,247]:
    arrow(321,223+(y-223)*.36,384,y-2)
    unit(397,y,18,4)
arrow(321,223,567,223)
label(452,205,'多通路\n状态分化',13)
line(505,210,555,210)
line(530,210,530,223)
for x in [505,555]: line(x,206,x,210)
label(655,200,'离线响应演化',13)
for i,(x,d) in enumerate(zip([579,602,626,648,666,681,697,713,730],[18,19,20,17,15,13,12,11,13])):
    if i<3: unit(x,223,d,4)
    else: dot(x,223,d,d*.9,base[[10,1,8,7,7,7][i-3]],'#79737d',a=28)
for x,s in zip([300,333,528,599,636,670,705],['天数','0','4','7','9','11','14']):
    label(x,275,s,12,bold=True)
    if x>550: arrow(x,247,x,254)
arrow(739,223,754,223)
label(810,37,'扰动与多维测量',14,bold=True)
label(780,76,'单元联合测量',12)
ax.plot([844,840,840,844],[53,53,102,102],c=ink,lw=.9)
for i,s in enumerate(['信号甲','信号乙','向导']):
    dot(856,59+i*19,11,11,'white')
    label(856,59+i*19,str(i+1),9)
    label(884,59+i*19,s,11)
rect(758,110,110,65)
label(813,125,'已转换单元',13)
for x in [777,814,848]:
    dot(x,151,14,17,'#687379','#929e9b',a=22)
    ax.plot([x-9,x,x+7],[160,157,159],color='#667678',lw=1.5,zorder=4)
for x in [791,838]:
    dot(x,157,10,7,'#ff9a42','none')
    line(x-4,163,x+8,150,base[4])
line(758,175,773,211)
line(868,175,792,214)
for x,y,w,h,c in [(758,213,114,19,'#e4eaea'),(773,181,19,83,'#e4eaea'),(809,182,19,82,base[12])]:
    rect(x,y,w,h,c,'#818c93')
for i,(x,y) in enumerate([(782,187),(782,205),(782,223),(823,223),(852,223)]):
    dot(x,y,11,11,['#8994bf','#70b1c8','#f6978b','#70b1c8','#f6978b'][i],'#698392')
for x in [768,832,862]: dot(x,223,7,7,'#f6f3e7','#929f9d')
for x,y,X,Y in [(796,184,796,212),(819,184,819,208),(819,263,819,238),(850,207,871,207)]:
    arrow(x,y,X,Y,'#4a5052',.6)
# C 以不规则截面模拟点云，截面参数依次为横坐标、上界、下界、色阶
def ribbon(n,sections,noise=1.8,spread=.44,slant=0,size=.26):
    s=np.array(sections)
    t=rng.uniform(s[0,0],s[-1,0],n)
    if n>=20000:
        grid=np.linspace(s[0,0],s[-1,0],500)
        mass=np.cumsum((3+np.interp(grid,s[:,0],s[:,2]-s[:,1]))**.72)
        t=np.interp(rng.uniform(0,mass[-1],n),mass,grid)
    top,bottom,index=PchipInterpolator(s[:,0],s[:,1:],axis=0)(t).T
    u=rng.uniform(0,1,n)
    y=top+(bottom-top)*u+rng.normal(0,noise,n)
    x=t+rng.normal(0,noise,n)+(u-.5)*slant
    i=np.clip(index+rng.normal(0,spread,n)+.35*(u-.5),0,9)
    c=cloud[i.astype(int)]*(1-i%1)[:,None]+cloud[np.ceil(i).astype(int)]*(i%1)[:,None]
    ax.scatter(x,y,c=c,s=size*(1.55 if size<.3 else 1.04),alpha=.94,lw=0)
def axes(x,y,name,h,dx):
    arrow(x,y,x+dx,y)
    arrow(x,y,x,y-34)
    label(x+dx*2,y+22,name+' 1',h)
    label(x-21,y-64,name+' 2',h,90)
axes(58,508,'甲降维轴',21,34)
axes(320,505,'乙降维轴',20,32)
axes(55,957,'联合降维轴',20,32)
ribbon(32000,[(65,440,441,4),(88,442,444,4),(103,427,453,3),(123,437,487,5.6),(151,444,502,6),(178,449,503,6.6),(211,458,500,7.4),(246,447,491,8.4),(266,422,478,8.5),(274,453,464,9)],.7,.59,1,.19)
ribbon(7600,[(95,404,405,1),(111,395,436,1),(134,380,402,.6),(150,386,406,.8),(176,423,436,7),(189,425,450,7),(218,422,424,7),(246,402,416,8.4),(264,409,455,8.2),(268,418,441,8.5)],.9,.42,5,.19)
ribbon(2600,[(94,434,444,3),(108,423,441,2),(138,440,448,.9),(152,446,448,2)],.8,.5,1,.17)
ribbon(900,[(134,424,425,1),(151,414,423,0),(161,415,417,1)],.6)
ribbon(30000,[(383,489,491,4),(397,465,482,3),(421,447,485,5),(452,433,492,6),(481,422,495,6.7),(514,397,471,8.5),(528,390,446,8.6),(540,399,435,8.8)],.7,.49,1,.19)
ribbon(5300,[(341,423,426,1),(352,418,437,1),(376,412,449,1),(391,457,477,2),(408,469,479,3),(424,476,480,2)],.7,.43,4,.21)
ribbon(1300,[(386,380,382,7),(397,381,402,0),(412,391,394,1)],.7)
ribbon(1500,[(422,411,412,1),(440,400,419,7),(461,416,420,7)],.8)
# 联合投影
ribbon(84000,[(80,929,931,4),(100,928,932,4),(144,860,900,3.9),(170,842,902,2.6),(223,830,928,5.15),(285,786,987,6),(317,785,989,6.45),(387,802,967,7.2),(448,868,934,8.4),(496,814,886,8.7),(516,827,844,9)],2,.5,0,.37)
ribbon(15300,[(65,736,810,1),(93,694,815,1),(109,690,820,.65),(143,701,862,1),(168,709,730,1),(196,730,745,7)],3.3,.47,6,.36)
ribbon(5500,[(63,735,738,1),(102,693,748,1),(144,704,732,1),(193,731,738,7),(227,729,741,7),(264,703,727,7.6),(299,711,712,8)],3,.6,0,.35)
ribbon(6600,[(141,871,895,2),(173,820,884,3),(206,743,848,5),(258,725,782,7),(289,710,713,7)],4,.74,0,.36)
ribbon(2400,[(221,786,790,5),(281,761,772,7),(340,737,742,8),(355,740,741,9)],1.5)
ribbon(38000,[(236,803,810,6),(290,774,845,6.5),(363,783,852,7.65),(416,751,814,7.7),(462,672,800,8.5),(487,677,875,8.2),(510,692,727,9)],3,.55,-24,.37)
ribbon(1300,[(184,593,599,2),(199,588,609,0),(218,607,651,7),(228,595,626,0),(249,591,608,0)],2,.86,2,.38)
ribbon(200,[(234,572,575,0),(243,579,585,1)],1)
line(114,923,224,947,w=1.5)
for x,y,s,i,h in [(219,635,'初始簇、过渡簇与多分支前驱状态',0,19),(123,753,'多分支系统响应前驱簇',1,18),(182,827,'早期簇',3,18),(123,883,'源簇',2,18),(226,868,'中间簇',5,18),(305,897,'响应前驱状态',6,18),(302,949,'汇合簇及其前驱状态',4,18),(432,695,'终末阶段高强度响应簇',9,17),(352,831,'低阶信号响应状态',7,19),(418,863,'多阶信号响应状态',8,18)]:
    fg=ink if i in [1,5,6] else 'white'
    label(x,y,s,h,color=fg,bbox=dict(boxstyle='round,pad=0.1',fc=base[i],ec='white' if fg=='white' else ink,lw=.65))
# D / E 归一化信号、峰段、区间与密度
def track(x,y,w,h,vals,c):
    t=np.linspace(0,1,len(vals))
    u=np.linspace(0,1,int(w*2))
    v=np.interp(u,t,vals)
    v=np.maximum(0,v*(1+rng.normal(0,.07,len(u)))+rng.normal(0,.012,len(u)))
    line(x-8,y,x+w+8,y,'#cccccc',.6)
    ax.fill_between(x+u*w,y,y-v*h,color=c,edgecolor='#555555',lw=.3)
def violin(x,y,step,v,c):
    f=PchipInterpolator(np.arange(len(v)),v)
    t=np.linspace(0,len(v)-1,170)
    ax.fill_betweenx(y-step*t,x-f(t),x+f(t),fc=c,ec='#575757',lw=.55)
for lower in [False,True]:
    d=367 if lower else 0
    x=604 if lower else 603
    line(x,328+d,x,586+d)
    for a,b in [(328,482),(485,518),(520,586)]:line(x,a+d,x,b+d,'white' if a==485 else ink,.8)
    label(578,404+d,'信号写入频率\n（归一化）',13.5,90)
    label(594,502+d,'峰段',13,90)
    label(594,551+d,'单元',13,90)
    m=711 if lower else 706
    j='乙' if lower else '甲'
    label(m,323+d,'指标'+j+'扰动组',14)
    label(m,429+d,'基准对照组',14)
    if lower:
        track(627,770,164,83,[.3,.27,.55,.98,.83,1,.75,.68,.42,.23,.18,.22,.18,.2,.24,.21,.12,.08,.07,.19,.24,.13,.08,.08,.07,.08,.06,.04,0,0,0,.03,.06,.06,.03,.02,0,0,.02,.02,0,0,0],base[7])
        track(627,846,164,35,[.82,.6,1,.87,.64,.75,.62,.29,.32,.32,.27,.2,.12,.21,.12,.1,.08,.09,.07,.07,.09,.05,.04,.09,.03,.03,.07,.04,.05],base[10])
        line(627,867,677,867,'#5f6263',2.5)
        label(640,900,'单元丙',14)
        line(609,921,644,921,base[2],.5)
        for k in range(5):
            ax.plot([630+3*k,628+3*k,630+3*k],[918,921,924],lw=.45,c=base[2])
    else:
        track(633,403,149,65,[.2,.22,.26,.14,0,0,.21,.29,.22,.3,.51,.61,.34,.12,.06,.38,.96,.79,.61,.31,.13,.19,.23,0,.09,.23,.14,.03,.36,.98,.98,.46,.21,.16,.15,0,0,0],base[7])
        track(633,480,149,18,[.8,.7,.42,.05,.11,.92,.91,.61,.45,.29,.38,.42,.9,.71,.66,.58,.6,.49,.57,.46,.33,.19,.04,.49,.98,.79,.39,.33,.32,.21],base[10])
        for l,r in [(663,678),(695,714),(748,764)]:line(l,500,r,500,'#5e6261',3)
        for start,s in [(634,'单元甲'),(719,'单元乙')]:
            label(start+14,543,s,13)
            line(start,556,start+28,556,base[11],.7)
            for k in [0,4,8,14,18,23]:rect(start+k,554,2.8,4,base[11],'none')
    y=960 if lower else 589
    line(620 if lower else 626,y,801 if lower else 789,y)
    for k in range(3):
        xx=(630+77*k if lower else 662+45*k)
        line(xx,y,xx,y+2)
        label(xx-16,y+33 if lower else y+29,str(128493000+1000*k if lower else 5250000+2500*k),13,45)
    label(m,1042 if lower else 660,'区段'+('3' if lower else '11')+'位置（单位）',13)
    xx=843 if lower else 841
    y0=947 if lower else 578
    scale=55 if lower else 31
    line(xx,696 if lower else 313,xx,y0+12)
    line(xx,y0+12,892,y0+12)
    for k in range(5):
        yy=y0-scale*k*(1 if lower else 2)
        label(xx-7,yy,str(k if lower else k*2),10)
        line(xx-3,yy,xx,yy)
    label(xx-21,820 if lower else 450,'指标'+('丁' if lower else '丙')+'归一化水平',12,90)
    for k,s in enumerate(['指标'+j+'扰动组','基准对照组']):
        label(xx+4+30*k,y0+45,s,11,72)
    yy=745 if lower else 322
    line(xx+7,yy,xx+42,yy,w=1.3)
    label(xx+25,yy-8,'***',13)
    if lower:
        violin(858,947,13.75,[8,4,2,2,2.5,3,3,2.5,2,1.4,.9,.4,0,.0],base[7])
        violin(876,947,13.75,[8,2,1.4,1,.9,.7,.55,.4,.35,.3,.2,.15,0],base[10])
    else:
        violin(854,578,15.5,[0,0,0,.2,1.5,2.9,4.6,8,10.5,8,3,1.4,.9,1,1.4,0],base[7])
        violin(877,578,15.5,[0,0,.5,2,5,7.5,10.5,10,8.5,6,3,1.6,.8,.5,.35,.2,0],base[10])
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)


