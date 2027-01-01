# -*- coding: utf-8 -*-
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Rectangle, FancyArrowPatch, Polygon
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from scipy.interpolate import CubicSpline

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

W,H=2162,2243
fig=plt.figure(figsize=(W/165,H/165))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
s=72/165
base=['#f17c7b','#ffa0a1','#a09fa3','#ff0000','#67adff','#cae5ed','#006bb0','#d1afd0','#625181','#fbf3e5','#ffd386']
theme=os.environ.get('NMA_FIG_PALETTE') or os.environ.get('NMA_FIG_CUSTOM_COLORS')
cm=os.environ.get('NMA_FIG_CMAP','').strip()
pal=list(get_palette('auto')) if theme else base
sal,pink,gray,red,blue,sky,navy,mauve,purple,cream,gold=[pal[i%len(pal)] for i in range(len(base))]
def blend(c,f):
    return 1-(1-np.array(to_rgb(c)))*f
heat=plt.get_cmap(cm) if cm else LinearSegmentedColormap.from_list('heat',['white',red])
cool=plt.get_cmap(cm) if cm else LinearSegmentedColormap.from_list('cool',['white',blue])
black='#100e0e'
def txt(x,y,t,fs=28,a='center',rot=0,b=False):
    ax.text(x,y,t,fontsize=fs*s,ha=a,va='center',rotation=rot,weight='bold' if b else 'normal',linespacing=1.13)
def line(x,y,c=black,w=1.4,**kw):
    ax.plot(x,y,c=c,lw=w*s,solid_capstyle='butt',**kw)
def seg(x,y,X,Y,c=black,w=1.4):
    line([x,X],[y,Y],c,w)
def dot(x,y,d,c,e=black,w=1.4,h=None,angle=0):
    ax.add_patch(Ellipse((x,y),d,h or d,angle=angle,fc=c,ec=e,lw=w*s,zorder=2))
def rect(x,y,l,h,c='none',e=black,w=1.3):
    ax.add_patch(Rectangle((x,y),l,h,fc=c,ec=e,lw=w*s,zorder=2))
def arrow(x,y,X,Y,c=black,w=1.5,rad=0):
    ax.add_patch(FancyArrowPatch((x,y),(X,Y),zorder=2.1,connectionstyle=f'arc3,rad={rad}',arrowstyle='->' if w<3 else 'simple',color=c,lw=w*s if w<3 else 0,mutation_scale=(9 if w<3 else 42)*s))
def shape(x,y,points,c,e=black,w=1.8,k=1):
    xy=np.array([*points,points[0]])
    p=CubicSpline(np.arange(len(xy)),xy,bc_type='periodic')(np.linspace(0,len(xy)-1,140))
    ax.add_patch(Polygon(p*k+[x,y],fc=c,ec=e,lw=w*s,zorder=2))
def star(x,y,k=1):
    t=np.linspace(0,2*np.pi,22,endpoint=False)
    r=np.array([33,24,29,25,32,20,27,22,32,26,36,26,28,24,33,23,31,26,29,23,35,24])
    shape(x,y,list(zip(r*np.cos(t),r*np.sin(t)*.93)),mauve,black if k>.5 else 'none',2.4,k)
    dot(x,y-2,26*k,purple,'none',h=13*k,angle=-25)
def receptor(x,y,k):
    shape(x,y,[(-17,-30),(1,-29),(1,-14),(10,-14),(14,-30),(23,-28),(22,2),(23,26),(9,25),(8,13),(-3,13),(-5,28),(-21,26),(-20,3)],sky,black,1.5,k)
    dot(x+8,y-34*k,19*k,gold,'none',h=15*k)
def chain(x,y):
    dot(x,y,6,gray,'none')
    for off,n in [(0,10),(6,8)]:
        seg(x,y,x+2,y+off,red,1)
        line(x+np.arange(n*2)*2.6,y+off+np.tile([2,-3],n)+np.arange(2*n)*.22,red,1)
for l,x,y in zip('abcdefghij',[0,0,659,0,1317,1755,0,653,0,653],[16,400,400,863,400,400,1301,1301,1745,1745]):
    txt(x,y,l,32,'left',b=True)
for x,title in zip([277,752,1145,1576,2019],['系统响应激活过程','次级信号传递','信号通道选择','指标响应分布','信号组分解离']):
    txt(x,21,title)
for x,y in [(545,195),(915,195),(1304,195),(1793,213)]:
    arrow(x,y,x+60,y,'#cdcbcb',4)
rect(73,60,416,223,cream,'none')
for i in range(6):
    x=108+i*69
    for y,k in [(69,1),(277,-1)]:
        shape(x,y,[(u,v*k) for u,v in [(-33,-11),(-10,-12),(15,-12),(32,-10),(34,5),(17,10),(0,14),(-24,10),(-32,4)]],sky,w=2.5)
        dot(x,y-4*k,14,navy,'none',h=5,angle=-6)
star(301,218)
star(433,234,.77)
for x,y in [(417,133),(432,117),(445,136),(464,130)]:dot(x,y,12,'#8195b2','none')
for x,y in [(150,120),(322,346)]:dot(x,y,34,'#c9caca','none',h=17,angle=-26)
for i in range(5):dot(130+i*5,139-i*3,5,gold,'#cccccc',.7)
chain(149,129)
chain(143,165)
txt(172,202,'输入信号 16∶0',24)
arrow(228,126,264,92)
arrow(229,155,265,191)
for y,r in [(85,.38),(193,-.38)]:arrow(288,y,363,139,rad=r)
arrow(353,139,399,139)
txt(434,154,'输出 1',24)
arrow(478,171,478,141,red,2)
dot(97,310,46,sky,'none',h=18)
dot(97,310,10,navy,'none',h=4)
star(325,310,.49)
chain(76,341)
for x,y,label in [(129,311,'甲类单元'),(352,311,'乙类单元'),(129,348,'输入信号'),(352,348,'载体颗粒')]:
    txt(x,y,label,24,'left')
for j in range(88):
    t=j/88
    dot(737,153+j*1.7,184*np.sqrt(1-(t*1.7-1)**2),blend(sal,.27*(1-t)),'none',h=3.9)
receptor(738,152,1.05)
for x,y in [(705,205),(730,202),(758,207),(694,226),(732,228),(723,250)]:
    for d,c in [(14,mauve),(10,'#c8589d'),(4,sky)]:dot(x,y,d,c,'none')
txt(783,261,'信号 2',24)
txt(783,295,'信号 3',24)
txt(1145,155,'通道 1、2 或 3\n抑制模块',27)
ax.add_patch(Polygon([(1116,205),(1175,205),(1145,224)],fc='#e8e7e7'))
txt(1226,208,'输出 1',23)
dot(1145,275,188,'white',navy,h=18)
rect(1051,258,188,18,blend(blue,.27),navy)
dot(1145,258,188,blend(blue,.27),navy,h=8)
dot(1145,237,188,'none',navy,h=19)
for x in [1051,1239]:seg(x,237,x,259,navy)
for x,y in [(1136,252),(1128,268)]:
    dot(x,y,33,sky,'none',h=14)
    dot(x,y,10,navy,'none',h=6)
    star(x+24,y-2,.33)
for x,y in [(1166,232),(1167,222),(1174,217),(1177,228)]:dot(x,y,5,'none',sal,.8)
for x,c,r,t in [(1541,sky,45,'甲类单元'),(1608,mauve,-45,'乙类单元')]:
    dot(x,190,182,(*to_rgb(c),.53),h=111,angle=r)
    txt(x-r,93,t)
txt(1575,210,'59 项\n共用指标',23)
txt(1573,300,'单元响应数据集\n（编号 201333）',27)
for y,x in [(91,1980),(238,1949)]:
    seg(1898,y,2162,y)
    receptor(x,y+6,.85)
    if y==91:dot(x+8,y-29,19,'white','none',h=15)
    dot(x+29,y+45,58,blend(sal,.41),'white',h=43,angle=-35)
    dot(x+74,y+43,74,blend(mauve,.62),'white',h=42,angle=106)
    dot(x+68,y+38,27,'#bad5bd','white',h=36)
    txt(x+33,y+43,'甲',23)
    txt(x+85,y+34,'乙丙',23)
    txt(x+18,y+74,'源端',23)
    txt(x+96,y+82,'受端',23)
arrow(2130,141,2130,181,'#cdcbcb',4)
u=np.linspace(0,1,100)
line(1994+90*u+6*np.sin(24*u),195+6*np.cos(24*u),'#89b927',3)

def legend(x,y,labels,colors,dx,d=16):
    for i,(label,c) in enumerate(zip(labels,colors)):
        dot(x+i*dx,y,d,c)
        txt(x+i*dx+21,y,label,27,'left')
def frame(x,y,w,h,maximum,step,label,offset):
    seg(x,y,x+w,y)
    seg(x,y,x,y-h)
    for i in range(round(maximum/step)+1):
        yy=y-i*step*h/maximum
        seg(x-9,yy,x,yy)
        t=f'{i*step:.2f}' if step<.1 else f'{i*step:.1f}' if step<1 else str(i*step)
        txt(x-16,yy,t if i else '0',27,'right')
    txt(x-offset,y-h/2,label,26,rot=90)
    return lambda v:y-v*h/maximum
def bracket(x,X,y,p,shift=0,fs=24):
    line([x,x,X,X],[y+13,y,y,y+13])
    txt((x+X)/2+shift,y-18,'$P$ '+p,fs)
def err(x,y,h,r=9):
    seg(x,y-h,x,y+h)
    for yy in [y-h,y+h]:seg(x-r,yy,x+r,yy)
def bars(pos,data,Y,w,cols,errors):
    for i,(x,values) in enumerate(zip(pos,data)):
        c=cols[i%2]
        m=np.mean(values)
        rect(x-w/2,Y(m),w,Y(0)-Y(m),blend(c,.45 if c==gray else .31))
        for j,v in enumerate(values):
            dot(x+[-.28,.28,-.28,.28,0,.16,-.15][j]*w,Y(v),13.1,c)
        err(x,Y(m),abs(Y(errors[i])-Y(0)))
for x in [132,788]:legend(x,457,['对照组','输入信号 16∶0'],['white',sal],165)
for i,(x,m,step,data,es,p) in enumerate([
 (107,40,10,[[15,13.5,20,19.6,19.8,23.4,22.9],[27,26.4,22.3,19.6,31.8,26.6,27]],[1.7,1.8],'< 0.0001'),
 (422,50,10,[[16.8,14.9,16.5,14.7,8.6,25.7,16.1],[21.4,21.4,39.2,40,35,13.5]],[2.2,4.1],'= 0.0284'),
 (777,.2,.05,[[.067,.062,.091,.078,.114,.163],[.08,.073,.08,.078,.102,.054]],[.015,.007],None),
 (1081,.8,.2,[[.37,.275,.316,.366,.495,.626],[.335,.345,.31,.26,.292,.32]],[.055,.024],None)]):
    Y=frame(x,759,132,259,m,step,f'信号 {2+i//2}（皮克/微克）',88 if i<2 else 104)
    bars([x+36,x+92],data,Y,32,['white',sal],es)
    txt(x+65,786,['甲类单元','乙类单元'][i%2])
    if p:bracket(x+36,x+92,522,p,14,27)
    else:
        line([x+36,x+36,x+92,x+92],[535,522,522,535])
        txt(x+64,502,'不显著',26)

for i,(x,y,w,h,m,step,values,es) in enumerate([
 (195,1221,262,259,150,50,[42,84,40,54],[2,6,2,2]),
 (858,1221,257,255,400,100,[90,270,103,143],[5,12,5,6]),
 (157,2131,348,259,100,20,[40,80,42,63,42,58],[1,1.6,1,1,1,1]),
 (833,2131,348,259,400,100,[89,260,88,157,96,184],[4,8,7,4,4,6])]):
    top=i<2
    legend(19+648*(i%2),917 if top else 1787,['激励＋对照载体','激励＋输入信号 16∶0'],[gray,pink],240)
    if top:txt(x+w/2,863,['甲类单元','乙类单元'][i])
    Y=frame(x,y,w,h,m,step,'上层输出信号 1\n（皮克/毫升）',120 if top else 117)
    pos=np.array([32,81,177,225] if top else [27,68,151,192,275,316])+x
    data=[]
    for j,(v,e) in enumerate(zip(values,es)):
        dv=np.array([.45,-.8,1.1,-1.4,2.5,-1.85]) if i or j!=1 else np.array([-.6,-2,-1.1,-2.1,3.6,2.2])
        data.append(v+e*(dv-dv.mean()))
    bars(pos,data,Y,30 if top else 25,[gray,pink],es)
    labels=[['基准载体','抑制剂 1'],['基准载体','抑制剂 1'],['对照组','抑制 42','抑制 13'],['基准组','缺失 42','缺失 13']][i]
    for z,t in zip((pos[::2]+pos[1::2])/2,labels):txt(z,y+23,t,26)
    if top:
        bracket(pos[0],pos[1],979,['= 0.0007','< 0.0001'][i],10)
        bracket(pos[1],pos[3],1007,['= 0.0028','< 0.0001'][i])
    else:
        b=1861-4*(i-2)
        bracket(pos[0]-3,pos[1]-6,b,'< 0.0001' if i==2 else '= 0.0001',1,23)
        bracket(pos[1],pos[5]-5,b,'< 0.0001' if i==2 else '= 0.0016',5,23)
        bracket(pos[1],pos[3]-4,b+32,'< 0.0001',0,23)

# 浓度响应曲线和各采样点的误差范围均按图估读
for i,x in enumerate([148,825]):
    Y=lambda v:1611-(v+8)*299/(10+2*i)
    X=lambda u:x+(u+10)*358/6
    seg(x,1312,x,1611)
    seg(x,1611,x+358,1611)
    for u in range(-10,-3,2):
        seg(X(u),1611,X(u),1623)
        txt(X(u),1642,str(u).replace('-','−'),27)
    for v in range(-8,3+2*i,2+i*2):
        seg(x-12,Y(v),x,Y(v))
        txt(x-22,Y(v),str(v).replace('-','−'),27,'right')
    for z in np.arange(x,x+359,9):dot(z,Y(0),4.5,black,'none')
    txt(x-84,1464,'信号变化量（×$10^{-3}$）',26,rot=90)
    txt(x+179,1682,'输入浓度对数（摩尔/升）',26)
    legend(x+24+24*i,1316,['对照组','指标 13' if i else '指标 42'],['white',pink],152,12)
    u=np.linspace(-8.92,-4,180)
    line(X(u),Y(-4.8/(1+10**(-(u+[6.48,5.58][i])*1.06))))
    line(X(u),Y(np.full_like(u,-.18) if not i else -.1+.7*np.exp(-((u+3.8)/.55)**2)))
    us=np.array([-8.92,-7.92,-6.91,-5.91,-5.43,-4.95,-4.48,-4])
    control=[[0,-.2,-.33,-.39,-.38,-.14,.4,-.55],[0,-.06,-.33,.92,-.98,-.05,-.1,.48]][i]
    signal=[[0,.07,-1.79,-3.27,-4.13,-4.48,-4.94,-5.18],[0,.06,-.15,-1.61,-2.83,-3.78,-4.31,-4.8]][i]
    for ys,errors,c in [(signal,[.18,.2,.34,.47,.42,.33,.30,.45],pink),(control,[.18,.42,.5,.2,.57,.46,.41,.17],'white')]:
        for z,v,e in zip(X(us),ys,errors):
            err(z,Y(v),e*(34 if i else 30),6)
            dot(z,Y(v),12,c)
    txt(x+8,1574,'半效浓度 '+['0.33 ± 0.04','2.6 ± 0.82'][i]+' 微摩尔/升',22,'left')

# 双列矩阵，编号与右侧两个高亮横条对应
A=[50]*5+[46,42,41,40,40,39,36,35,33,24,22,17,17,16,12,11,9,8,8,7.5,7,7,6.5,6.5,6.5,6.5,6.5,6,6,6,6,6,6,3.5,3.5,3.5,2.5,2.5]
B=[50,38,24,4,.6,6,29,50,.8,.8,43,40,40,50,5,45,39,4,2,1.5,12,.5,9,3,2.5,12,12,12,1.8,18,38,50,6,12,12,16,42,.7,3,50,.8,10,.8]
for j in range(100):
    rect(1415,496+j*.94,30,1.15,heat(1-j/99),'none')
    rect(1800,456+j*.94,27,1.15,cool(1-j/99),'none')
rect(1415,496,30,94)
rect(1800,456,27,94)
dot(1430,459,30,heat(1.),'none')
for y,t in [(457,'>50'),(497,'50'),(542,'25'),(585,'0')]:txt(1455,y,t,27,'left')
for y,t in [(456,'−0.008'),(501,'−0.004'),(547,'0')]:txt(1836,y,t,27,'left')
txt(1853,423,'信号变化量',26)
txt(1929,588,'输入浓度（微摩尔/升）',26)
seg(1805,610,2048,610)
for j,t in enumerate(['0.2','2.0','4.0']):txt(1851+85*j,628,t)
for x,t in [(1545,'甲类单元'),(1629,'乙类单元')]:
    txt(x,521,t,28,rot=90)
    seg(x,625,x,643)
line([1501,1684,1684,1666],[643,643,2242,2242])
rect(1813,658,239,1572)
for j,(a,b) in enumerate(zip(A,B)):
    y=675.5+j*36.66
    txt(1337,y-3,f'指标 {j+1:02d}',27,'left',b=j in (12,41))
    seg(1665 if j%3==0 else 1673,y-1,1684,y-1)
    for x,v in [(1545,a),(1629,b)]:dot(x,y,30,heat(v/50),'none')
    if j in (12,41):
        yy=1096 if j==12 else 2157
        for n,v in enumerate([0,.39,.58] if j==12 else [.09,.47,.65]):
            rect(1814+n*79,yy,79,36,cool(v),'none')
        rect(1814,yy,237,36)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=.01,facecolor='#FFFFFF')
plt.close(fig)

