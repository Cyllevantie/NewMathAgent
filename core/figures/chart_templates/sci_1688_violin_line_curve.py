# -*- coding: utf-8 -*-
"""多工况信号图。峰值、离散分布及轨迹为按图估读的演示数据。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch
from scipy.interpolate import PchipInterpolator
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
base = ['#2679b8','#ff8f00','#d5d5d5','#468ac8','#ec3014','#312a71','#4c79bd','#9bce75','#ff9b16','#355ca6','#863389','#5db044','#ff8e00','#008f43','#37b44b','#a6a8ac','#bd1622','#fee1c0']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette("auto"))
    base=[pal[i%len(pal)] for i in range(len(base))]
if os.getenv("NMA_FIG_CMAP"):
    cmap=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    base[5:9]=list(cmap(np.linspace(.08,.92,4)))
    base[9:13]=list(cmap(np.linspace(.15,.85,4)))
blue,orange,grey,sky,red=base[:5]
rng=np.random.default_rng(8627)
W,H=2805,3615
s=72/210
fig=plt.figure(figsize=(W/210,H/210),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.axis("off")
def txt(x,y,t,size=40,align='center',rot=0,bold=False,**kw):
    ax.text(x,y,str(t),size=size*s,ha=align,va='center',rotation=rot,weight='bold' if bold else 'normal',zorder=20,**kw)
def line(x,y,c='k',w=3,**kw):
    return ax.plot(x,y,color=c,lw=w*s,solid_capstyle='butt',**kw)[0]
def seg(x,y,u,v,*args,**kw):
    return line([x,u],[y,v],*args,**kw)
def box(x,y,w,h,fc='none',ec='k',lw=3,**kw):
    return ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw*s,**kw))
def dot(x,y,r,fc,ec='k',w=3):
    ax.add_patch(Circle((x,y),r,fc=fc,ec=ec,lw=w*s,zorder=6))
for t,x,y in zip('ABCDEF',[26,1318,25,1563,22,20],[30,30,845,845,1887,3053]):
    txt(x,y,t,54,bold=True,fontfamily="DejaVu Sans")
# A
line([143,143,621],[106,584,584])
for i in range(6):
    y=584-95.6*i
    seg(127,y,143,y)
    txt(123,y,20*i,40,'right')
for i in range(5):
    x=143+119.5*i
    seg(x,584,x,601)
    txt(x,626,i)
txt(33,345,'相对信号强度',42,rot=90)
txt(381,674,'时间（小时）',41)
modes=['输入模式','反向模式','协同模式']
def error(x,y,e):
    seg(x,y-e,x,y+e)
    for z in [y-e,y+e]: seg(x-13,z,x+13,z)
for i,(yy,ee,c) in enumerate([([572,451,331,249],[5,17,17,15],grey),([581,535,518,271],[4,13,5,14],orange),([467,278,205,489],[21,21,18,18],blue)]):
    xx=[143,262.5,382,621]
    line(xx,yy)
    for x,y,e in zip(xx,yy,ee):
        error(x,y,e)
        dot(x,y,11.7,c)
    y=155+72*i
    seg(705,y,743,y)
    dot(724,y,10,c)
    txt(760,y,modes[i],40,'left')
dot(143,572,11.7,grey)
# B
line([1486,1486,2742],[60,583,583])
for i in range(7):
    y=583-87.17*i
    seg(1470,y,1486,y)
    if i: txt(1468,y+4,'$10^{%d}$'%i,45,'right')
    if i<6:
        for k in range(2,10):
            v=y-87.17*np.log10(k)
            seg(1481,v,1486,v)
txt(1348,290,'响应倍数\n（加载值 / 基准值）',40,rot=90)
tops=[(477,489,475),(410,428,341),(499,525,464),(341,358,342),(335,346,267),(221,373,323),(260,434,254),(136,327,163),(182,327,281),(334,507,435),(335,292,235),(544,364,386),(492,421,388),(428,325,337)]
centers=[1528,1611,1694,1777,1860,1984,2067,2150,2233,2316,2451,2534,2617,2700]
for i,(x,ys) in enumerate(zip(centers,tops)):
    for j,(y,c) in enumerate(zip(ys,['white','black',sky])):
        u=x+20.8*(j-1)
        box(u-9.5,y,19,583-y,c)
        v=y-rng.uniform(1,6)
        seg(u,v,u,y)
        seg(u-6,v,u+6,v)
    txt(x-27,645,'项%02d'%(i+1),35,rot=42)
for x,y,n in [(1622,305,10),(1704,421,5),(1868,224,8),(1995,273,4),(2078,212,115),(2160,119,76),(2328,392,7),(2466,201,5)]:
    seg(x-14,y,x+14,y)
    txt(x,y-24,str(n)+'倍',31,color=red)
for i,(t,c) in enumerate(zip(['工况 7.4','工况 6.5','参照组'],['white','black',sky])):
    box(2580,45+50*i,23,24,c)
    txt(2626,54+50*i,t,39,'left')
# C 以峰顶、肩峰和尾部的读数插值，放大窗复用同一条信号
xx=np.linspace(0,450,451)
anchors=[[0,35,82,103,113,120,128,140,180,240,290,325,360,380,395,425,450],
[0,30,61,82,107,118,124,133,148,176,205,245,286,317,350,405,445,450],
[0,30,58,80,110,118,124,130,138,150,163,180,205,223,260,306,348,365,390,418,450]]
profiles=[
[[.15,.14,.26,.59,1.18,1.94,.79,.42,.26,.23,.19,.18,.33,.27,.38,.30,.29],[.15,.17,.22,.46,1.35,2.48,.91,.42,.31,.21,.31,.25,.17,.37,.32,.39,.30],[.08,.1,.1,.45,1.13,1.36,.68,.44,.23,.2,.18,.16,.3,.59,.17,.34,.13]],
[[5.3,5.5,7,10.4,22,18.5,31.4,23.3,16.2,10.3,9,7.2,6,5.1,5.5,5.4,4.7,4.6],[4.8,5.5,7.4,11.7,25.7,20.5,33.5,22.3,13.5,8.1,6,4.2,3.5,2.9,3.4,2.9,3.3,3.5],[2,2.8,3.3,6.2,14.6,11.3,18.4,16.2,13.4,10.4,8.4,6.7,5.4,4.3,3.5,3.1,3.8,3.2]],
[[2,2.2,3.9,7,19.5,19.3,50,33,22,14.2,11.3,8,6.8,5.9,4.6,3.2,2.3,2.4,3.1,3.2,2.4],[2,2.2,2.5,5.4,19.1,19.3,44.5,33,21.1,14,10.7,8,6.7,5.7,4.3,3,2.1,3.1,2.5,2.3,2.8],[1,1.6,2,5.8,17,17.8,40,32,25,19.7,15,11,9.6,9.1,8.4,5.3,2,4.1,2.2,.9,1]]]
factors=[[[.79,1,1.97,1.78],[.79,1,1.68,1.64],[1.32,1,2.48,1.75]],[[.7,.87,.62,1],[.53,.8,.48,1],[.94,.76,.71,1]],[[.73,1,.66,.94],[.76,1,.67,.89],[.95,.9,.76,1]]]
for r,(top,zero,scale,ticks,label) in enumerate([(908,1170,60,[0,1,2,3,4],'信号强度'),(1198,1467,7.62,[10,20,30],'特征一'),(1485,1746,4.97,[0,20,40],'特征二')]):
    txt(34,top+134,label,41,rot=90)
    for t in ticks:
        y=zero-t*scale
        seg(126,y,142,y)
        txt(116,y,t,39,'right')
    for j in range(3):
        x=142+450.5*j
        if r==0: txt(x+230,875,modes[j],42)
        frame=box(x,top,450.5,268,lw=2.7,zorder=5)
        for a in [0,124,329,450]:
            seg(x+a,top+268,x+a,top+278)
        if r==2:
            txt(x+124,1790,'起点',40)
            txt(x+329,1790,'终点',40)
        if r:
            box(x+124,zero-74,97,65,lw=1.6,ls=(0,(4,4)))
            window=box(x+240,top,210,143,lw=1.7,zorder=4)
        for k,c in enumerate(base[5:9]):
            yy=PchipInterpolator(anchors[r],profiles[r][j])(xx)
            f=factors[r][j][k]
            if r==0:
                yy=yy*f**(.26+.74*np.exp(-((xx-120)/19)**2))
                yy+=([0,.035,.111,.15][k])*(1-np.exp(-((xx-120)/17)**2))
            else:
                yy*=f**(1-.9*np.exp(-((xx-108)/14)**2)*(r==2))
            noise=np.interp(xx,np.arange(0,452,2),rng.normal(size=226))
            yy+=noise*[.018,.18,.17][r]*(1+1.6*(j==2))*(.35+.65*np.sin(xx*np.pi/450))
            line(x+xx,zero-scale*yy,c,5.9).set_clip_path(frame)
            if r:
                u=xx[124:222]
                y=yy[124:222]
                mult=[[11,10,13],[8.6,9,8.7]][r-1][j]
                floor=[[1.6,.2,2],[1.1,1,1]][r-1][j]
                line(x+240+(u-124)*210/97,top+143-(y-floor)*mult,c,5.7).set_clip_path(window)
for k,t in enumerate(['工况 7.4','工况 7.4 加载','工况 6.5','工况 6.5 加载']):
    seg(1226,938+36*k,1270,938+36*k,base[5+k],9)
    txt(1281,931+36*k,t,30,'left')
# D
txt(1611,1231,'加载值 / 基准值\n以 2 为底的对数',39,rot=90)
for j,left in enumerate([1725,2293]):
    txt(left+175+48*j,877,['特征一','特征二'][j],42)
    line([left,left,left+449],[1008,1456,1456])
    seg(left,1307,left+450,1307,ls=(0,(5,3)))
    for t in [-5,0,5,10]:
        y=1307-29.9*t
        seg(left-19,y,left,y)
        txt(left-27,y,t,40,'right')
    for i,d in enumerate([69,172,275,379]):
        x=left+d
        val=[[.65,.9,1.2,1.2],[.57,.70,1.1,.70]][j][i]
        txt(x,1047,[['0.65','0.90','1.2','1.2'],['0.57','0.70','1.1','0.70']][j][i],36)
        edge=['black','black',orange,'#748393'][i]
        face=['white','#777777','white',orange][i]
        z=np.clip(rng.laplace(0,.54,340),-2.3,3.5)
        z[:6]=np.array([-2.6,-1.9,2,2.6,3.1,3.9])
        if i==1 and j: z[0]=-4
        if i>1: z[-1]=5
        shift=rng.uniform(-1,1,z.size)*30*np.exp(-.72*abs(z))
        ax.scatter(x+shift,1307-(z+val)*29.9,s=(13.6*s)**2,fc=face,ec=edge,lw=2.15*s,zorder=4)
        seg(x-35,1307-val*29.9,x+35,1307-val*29.9,w=3.4,zorder=5)
        seg(x,1456,x,1475)
        txt(x,1498,['7.4','6.5'][i%2])
        if i%2==0:
            line([x,x,x+103,x+103],[1018,990,990,1018])
            txt(x+51,965,[['***','无差异'],['*','***']][j][i//2],33)
            seg(x-29,1528,x+138,1528)
            txt(x+52,1560,modes[i//2],38)
# E 轨道响应，依次为相对位置和各条件下的峰高
ys=[1983,2036,2090,2142,2229,2282,2335,2388,2475,2528,2581,2634,2720,2773,2859,2913]
for i,t in enumerate(['信号强度','特征一','特征二']):
    for k in range(2):
        v=ys[i*4+k*2]
        seg(144,v-36,144,v+56)
        txt(107,v+12,['7.4','6.5'][k],38,rot=90)
        txt(160,v-17,'基准',36,'left')
        txt(160,v+36,'加载',36,'left')
    txt(43,ys[4*i]+61,t,41,rot=90)
for i,t in enumerate(['通道甲','通道乙']):
    y=ys[12+i*2]
    txt(57,y+7,t,34)
    seg(144,y-45,144,y+58)
    txt(160,y-22,'7.4',39,'left')
    txt(160,y+31,'6.5',39,'left')
positions=[[44,114,151,166,240,271,329,344],[45,74,96,139,154,191,275,324,361,439,500,560],[81,123,263,351,464,479,493,562],[49,156,257,319,442,496,551]]
heights=[
[[1,1,3,4,17,7,16,17],[2,2,10,7,29,9,18,36],[1,3,3,5,31,17,27,32],[1,9,8,6,29,12,33,44],[1,5,2,2,21,14,10,19],[8,7,5,5,26,13,15,21],[0,6,2,2,12,10,9,22],[4,10,4,4,19,7,13,44],[1,2,1,1,9,4,4,28],[1,1,1,1,6,1,2,38],[1,1,1,1,13,3,2,26],[0,1,1,0,9,4,2,39],[10,6,9,5,22,7,11,45],[0,5,3,1,7,4,7,25],[12,8,8,7,17,12,9,13],[1,1,1,1,17,7,8,13]],
[[29,21,10,3,1,6,1,1,15,2,2,12],[32,42,28,10,12,6,17,3,29,7,6,45],[31,22,12,6,1,9,1,1,15,2,2,18],[21,29,19,14,8,10,7,3,21,3,7,37],[20,24,14,4,1,4,2,1,5,3,6,11],[30,44,45,21,40,13,28,10,33,10,23,45],[7,10,6,4,2,3,2,1,3,2,3,10],[7,14,12,9,9,4,12,3,18,2,7,32],[1,6,1,1,1,1,1,1,5,1,2,12],[1,2,1,1,1,1,1,1,2,1,1,44],[1,4,1,2,4,1,1,1,5,1,1,9],[1,6,3,2,1,1,1,1,3,1,2,17],[7,16,20,6,45,4,20,8,33,4,7,20],[1,6,4,1,6,1,4,1,8,1,2,6],[21,33,19,6,24,4,17,6,33,4,9,21],[1,9,4,1,4,1,6,2,5,1,2,15]],
[[4,9,5,16,1,6,1,2],[22,15,12,22,12,8,5,5],[8,13,7,34,7,8,2,3],[8,13,9,26,13,10,5,3],[23,23,7,15,2,20,6,4],[37,33,22,21,4,24,20,10],[11,11,8,11,3,14,3,2],[26,18,9,14,5,15,12,3],[14,2,19,1,1,4,1,1],[4,1,44,1,1,1,1,1],[9,1,16,1,1,1,1,1],[13,1,18,1,1,1,1,1],[37,22,6,12,10,10,15,6],[5,4,1,5,3,3,3,1],[37,32,3,20,14,19,27,10],[17,15,1,12,4,5,16,4]],
[[5,10,10,4,13,4,9],[3,6,12,5,19,5,11],[7,13,13,6,21,6,15],[9,18,21,12,41,8,16],[3,5,13,5,18,3,6],[2,6,12,22,23,4,9],[4,4,12,9,16,2,9],[3,8,26,44,42,4,17],[5,5,18,3,35,6,46],[3,8,13,6,12,10,34],[3,6,9,4,44,5,31],[2,8,16,15,30,4,40],[5,9,7,30,20,4,9],[3,7,8,14,15,5,6],[4,6,15,17,24,2,7],[3,9,39,23,17,3,6]]]
for j,x in enumerate([263,885,1506,2125]):
    tx=[710,1362,1692,2355][j]
    txt(tx,1897,'指标'+['甲','乙','丙','丁'][j],41)
    u=[601,1445,1771,2439][j]
    seg(u,1901,u+19,1901,base[5],1.7)
    for dx in [0,5,8,14,19]: seg(u+dx,1888,u+dx,1915,base[5],rng.uniform(1,4))
    for a,b in [[],[(35,15),(64,15),(88,25),(144,19),(266,18),(353,23),(553,19)],[(71,25),(254,24)],[(148,18),(244,25),(431,26)]][j]:
        box(x+a,1927,b,1002,base[17],'none',alpha=.85,zorder=1)
    for i,y in enumerate(ys):
        t=np.arange(591)
        h=np.repeat(rng.exponential(.85,119),5)[:591]
        h=np.convolve(h,[.2,.6,.2],mode='same')*([.75,1,1,1,.8,2,1,1.35,.6,.65,.6,.6,1.1,.6,1,.8][i])
        for p,a in zip(positions[j],heights[j][i]):
            p=p+rng.uniform(-3,3)
            width=rng.uniform(4,6)*(1.85 if 4<=i<=7 else 1)
            h+=a*np.exp(-((t-p)/width)**(4 if i<4 or i>11 else 2))
            if a>11:
                h+=a*.24*np.exp(-((t-p-rng.choice([-7,7]))/(width*1.25))**4)
        c=base[(9+i%4//2) if i<12 else 11+i%2]
        mask=np.ones(len(t),bool)
        if j==3: mask[103:115]=False
        ax.fill_between(x+t,y,y-4.2-h,color=c,where=mask,lw=.25,zorder=2)
    seg(x,2944,x+590,2944)
    for p in [[184,380,576],[62,214,366,519],[97,259,422,586],[126,337,547]][j]:
        seg(x+p,2935,x+p,2944,w=1)
    txt(x+295,2972,['区段12，55,405,000 - 55,555,000','区段5，29,830,000 - 30,030,000','区段13，42,220,000 - 42,402,000','区段4，88,485,000 - 88,555,000'][j],34)
# F
box(55,3090,1194,305,'#efefef','none')
box(1301,3087,1500,461,'#ffecd1','none')
def arrow(x,y,u,v,r=0):
    ax.add_patch(FancyArrowPatch((x,y),(u,v),connectionstyle='arc3,rad='+str(r),arrowstyle='Simple,head_length=23,head_width=19,tail_width=2.8',mutation_scale=s,fc='#211f20',ec='none',shrinkA=0,shrinkB=0,zorder=4))
def symbol(x,y,c):
    seg(x-60,y,x+144,y)
    dot(x,y,25,c)
    box(x+45,y-40,98,39,base[13],'none')
    seg(x+45,y,x+45,y-63)
    arrow(x+45,y-63,x+120,y-63)
    arrow(x-85,y-137,x,y-27,-.37)
txt(90,3242,'低敏感度',48,rot=90)
txt(1331,3226,'高敏感度',48,rot=90)
symbol(245,3293,base[14])
symbol(1590,3255,base[15])
symbol(1590,3493,base[14])
txt(1400,3244,'工况',35)
seg(1440,3242,1515,3250,base[16],7)
seg(1517,3230,1512,3271,base[16],7)
txt(1600,3304,'状态调节',40)
ax.add_patch(FancyArrowPatch((1748,3253),(1747,3425),connectionstyle='arc3,rad=-.4',arrowstyle='-',lw=3*s))
seg(1735,3414,1757,3439,w=5)
txt(1817,3315,'调节项',38,rot=-90)
for n,(x,y) in enumerate([(493,3328),(816,3325),(1881,3309),(2185,3306),(1881,3534),(2185,3531)]):
    length=210 if n<2 else 199
    arrow(x,y,x,y-length)
    arrow(x,y,x+length,y)
    t=np.linspace(0,1,130)
    if n<2: h=200*(1-np.exp(-1.8*t))
    elif n==2: h=1+30*t+120*t**2.3
    elif n==3: h=1+6*t+29*t**2.4
    elif n==4: h=PchipInterpolator([0,.22,.47,.71,1],[1,76,118,76,26])(t)
    else: h=166*(1-np.exp(-3.5*t**1.16))
    line(x+4+(187 if n<2 else 174)*t,y-h,base[15] if n<2 else orange if n<4 else blue,6,zorder=6)
    if n not in [2,3]: txt(x+105,y+93 if n<2 else y+47,['工况 7.4','工况 6.5'][n%2],45)
for x,y,names,dy in [(1056,3172,['响应模块','连接模块','防护模块'],65),(2408,3144,['特征展示','外部扰动响应','协同信号','引导信号'],50),(2421,3384,['反馈信号','连接信号','调节信号'],50)]:
    for k,t in enumerate(names): txt(x,y+k*dy,t,39,'left')
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

