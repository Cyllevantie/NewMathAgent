# -*- coding: utf-8 -*-
"""阵列响应、方向特性及几何参数比较。各曲线按示意图估读。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Rectangle, Ellipse, Arc
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0,str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})

def resolve():
    base = ['#fe0000','#0404f5','#fa00f5','#00eeee','#56a2da','#2064a1','#00bdff','#3bce6d']
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        return [p[i%len(p)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(base)))
    return base

red,blue,pink,cyan,sky,navy,rim,green=resolve()
k='#111111'
fig=plt.figure(figsize=(7.6666667,9.625))
ax=fig.add_axes([0,0,1,1],xlim=(0,552),ylim=(693,0))
ax.axis('off')
def t(x,y,s,size=8,angle=0,ha='center',color=k,bold=False):
    ax.text(x,y,s,fontsize=size,rotation=angle,ha=ha,va='center',color=color,weight='bold' if bold else 'regular',zorder=12)
def line(x,y,c=k,w=.6,style='-',**kw):
    ax.plot(x,y,color=c,lw=w,ls=style,**kw)
def rect(x,y,w,h,c='none',ec=k,lw=.7,ls='-'):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ec,lw=lw,ls=ls))
def arrow(a,b,c=k,w=.55,ms=7):
    ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='-|>',lw=w,color=c,mutation_scale=ms,shrinkA=0,shrinkB=0))
for x,y,s in [(52,48,'D'),(286,48,'E'),(52,263,'H'),(57,280,'a)'),(283,280,'b)'),(57,463,'c)'),(283,463,'d)')]:
    t(x,y,s,13 if len(s)>1 else 14,bold=True)

def frame(x,y,right,bot,label):
    rect(x,y,right-x,bot-y,lw=1)
    for j in range(7):
        yy=bot-j*23.1
        t(x-3,yy,f'{.2*j:.1f}',8,ha='right')
        for a,d in [(x,1),(right,-1)]:
            line([a,a+3*d],[yy]*2,w=.9)
            line([a,a+d*1.6],[yy-11.55]*2)
    t(x-25,(y+bot)/2,label,10.6,90)
frame(79,64.5,261.5,214,'归一化声压')
frame(318,62.8,508.5,215,'方向性')
for x in np.arange(92,261,13.05):
    line([x,x],[64.5,67])
for j,(a,b,s) in enumerate(zip([1,.65,.49,.29,.28,.038],[1,.78,.59,.405,.405,.061],['半径10','半径25','半径40','半径60','无弯曲','单元'])):
    x=105.3+26.05*j
    for u,v,c in [(x-10.5,a,red),(x,b,blue)]:rect(u,214-v*115.5,10.5,v*115.5,c,'none')
    t(x,222,s,6.8)
for i,(s,c) in enumerate([('理论值',red),('测量值',blue)]):
    rect(161,69.7+i*15,26.4,13.5,c,'none')
    t(190,76+i*15,s,10,ha='left')
for j in range(-3,4):
    x=413.3+27.18*j
    t(x,222.4,str(j*10),8)
    for a,d in [(62.8,1),(215,-1)]:line([x,x],[a,a+3*d],w=.9)
t(414,235,'角度 (°)',11)
q=np.linspace(-30,30,601)
x=413.3+q*2.718
r=np.abs(q)
env=1-.00066*r**2
phase=np.sin(np.deg2rad(q))*10.8
array=np.abs(np.sinc(phase))
for yy,c,style in [(env+.006*np.sin(q*1.6)+.005*np.cos(q*2.3),red,'-'),(1-.00042*r*r+.01*np.sin(q*.65),pink,':'),(.097+.855*array**1.5+.16*(r/30)**9+.037*np.cos(q*1.08),blue,'-'),(.155+.2*np.exp(-(q/15)**2)+.65*np.exp(-(q/6.1)**2)+.006*np.sin(1.2*q),k,':')]:
    line(x,215-115.5*yy,c,1 if style=='-' else 1.65,style)
for j,s in enumerate(['单元','6×6 阵列']):
    y=75+j*15
    t(337,y,s,10,ha='left')
    for a,b,c,l in [(389,'理论',[red,blue][j],'-'),(441,'实测',[pink,k][j],':')]:
        line([a,a+28],[y,y],c,1 if l=='-' else 1.6,l)
        t(a+31,y,b,9.6,ha='left')
rect(41,252.5,469,397,ec=rim,lw=1.15,ls=(0,(1.3,1.3)))

# 阵列的弧面、焦点和局部角度
def poly(points,c,edge='none',w=.5):
    ax.add_patch(Polygon(points,closed=True,fc=c,ec=edge,lw=w))
for j in range(46):
    a=13-j*.27
    poly([(158-a*.27,275),(158+a*.27,275),(158+a,386),(158-a,386)],'#e0e9f2' if j<4 else '#ffffff')
for i in range(2):
    for j in range(24):
        a=12-j*.47
        ax.add_patch(Ellipse((158,350),2*a,154-j*3.2,fc=navy,alpha=.014,ec='none'))
for j in range(6):
    for i in range(6):
        u=(i-2.5)/2.5
        x=97+i*21+4*j
        y=385+7.2*j-20*u*u
        def cell(a,b):
            return (x+a+b*.45,y+b+.35*u*a)
        pts=[cell(-7,-2.6),cell(7,-2.6),cell(7,2.6),cell(-7,2.6)]
        poly(pts,sky,'white',.45)
        poly([pts[2],pts[3],cell(-7,4.1),cell(7,4.1)],navy)
        if j==5:
            ax.add_patch(Polygon([(x-7,421),(x+5,421),(x+8,425),(x-4,425)],closed=True,fc='none',ec=navy,lw=.4,ls='--'))
for a,b in [((158,390),(158,272)),((158,390),(258,398)),((158,390),(173,435)),((131,341),(115,404)),((131,341),(149,428)),((131,341),(219,404))]:
    arrow(a,b,w=.6)
for a in [(97,366),(114,404),(151,383),(210,363),(222,405)]:line([131,a[0]],[341,a[1]],red,.6)
ax.plot(131,341,'o',ms=2.5,color=red)
line([121,121,178,178],[314,319,319,314])
for x in [144,173,182]:line([x,x],[275 if x==182 else 313,386],'#555555',.5,'--')
for y in (275,386):arrow((182,331),(182,y))
for i in range(3):
    x,y=[(91,386),(149,373),(186,385)][i]
    arrow((x,y),[(72,386),(143,362),(196,376)][i],'#cd594b',2.3,9)
t(105,309,'波束宽度',9.5)
t(102,326,'中心 (0, 0, 半径)',8.8)
t(98,341,'焦点 (横, 纵, 高)',8,color=red)
for a,b,s in [(67,364,'行末'),(64,386,'行角'),(84,404,'行 0'),(89,415,'列 0'),(149,438,'列距'),(180,438,'纵'),(222,437,'原始阵列'),(244,411,'末列'),(254,403,'横'),(155,270,'高'),(144,310,'左'),(171,310,'右'),(141,357,'仰角'),(163,379,'高差'),(230,359,'(行, 列)'),(244,384,'行距')]:t(a,b,s,8.3)
t(190,322,'波束深度',9.5,90)
rect(197,279,71,62,ec=green,ls=':')
poly([(209,321),(256,300),(264,318),(217,339)],navy)
poly([(211,324),(258,303),(261,314),(215,335)],sky)
for a,b in [((223,321),(198,284)),((223,321),(208,286)),((223,321),(255,309)),((223,321),(267,321)),((223,321),(214,295))]:
    arrow(a,b,red if b[0]<220 else k,ms=5)
ax.add_patch(Arc((223,321),35,35,theta1=245,theta2=337,lw=.5))
for x,y,s in [(208,284,'焦'),(227,288,'偏'),(220,297,'角'),(239,308,'角'),(207,330,'宽'),(249,334,'长')]:t(x,y,s,7)
line([201,268],[372,341],green,.6,':')

# 每组取六条切片。分别插值上下平面的四角，以保留参考图的透视。
def surface(panel,corners,sets,labels,ticks):
    corners=np.array(corners,float)
    def project(u,v,h):
        a,b,c,d=corners
        return (a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v
    def point(u,v,h):
        ground,top=project(u,v,h)
        return ground+(top-ground)*h
    def path(points,c='#cccccc',w=.4):
        line(*np.array(points).T,c,w)
    for j in range(7):
        u=j/6
        path([point(u,0,0),point(u,1,0),point(u,1,1)])
        path([point(1,u,0),point(0,u,0),point(0,u,1)])
    for h in np.linspace(0,1,len(ticks)):
        path([point(0,0,h),point(0,1,h),point(1,1,h)])
    for u in (0,1):
        for v in (0,1):
            path([point(u,v,0),point(u,v,1)],'#777777',.55)
            path([point(u,v,0),point(1-u,v,0),point(1-u,v,1),point(1-u,1-v,1)],'#777777',.5)
    for h,s in zip(np.linspace(0,1,len(ticks)),ticks):
        x,y=point(0,0,h)
        t(x-3,y,str(s),6.9,6,'right')
    x,y=point(0,0,.5)
    t(x-(26 if panel=="d" else 19),y,labels,8.2,90)
    for j in range(6):
        x,y=point((j+.5)/6,0,0)
        t(x-5,y+5,str([0,10,20,30,40,50][j]),6.1,-17)
        x,y=point(1,(j+.5)/6,0)
        t(x+6,y+3,str(j+1),6.3,22)
    x,y=point(.5,0,0)
    for n,ch in enumerate('曲率半径（毫米）'):
        d=(n-3.5)*8.7
        t(x-15+d,y+14+d*.32,ch,6.8,-17)
    x,y=point(1,.5,0)
    for n,ch in enumerate('单元数'):
        d=(n-1)*8.7
        t(x+15+d,y+13-d*.43,ch,6.7,24)
    for group,data in enumerate(sets):
        for j,arr in enumerate(data):
            for theory,col in enumerate([(red,pink),(k,cyan)][group]):
                pts=[point((j+.5)/6,(i+.45)/len(arr),z*(1-theory*.045)*(1.12 if panel=='b' else 1.0)+.009*np.sin(i+j)*theory) for i,z in enumerate(arr)]
                line(*np.array(pts).T,col,.85,'--' if theory else '-',marker='o' if theory else 's',ms=2.6,mew=.3)
    x,y=point(0,0,1)
    for i in range(2):
        for j in range(len(sets)):
            a=x+6+(i*97 if panel=='c' else 0)
            b=y+5+j*13+(i*(-12) if panel=='c' else i*13)
            col=[[red,k],[pink,cyan]][i][j]
            line([a,a+21],[b,b-3 if panel!='c' or not i else b+3],col,.8,'--' if i else '-',marker='o' if i else 's',ms=2.4,markevery=[0])
            name=(['上限','下限'][j]+'·' if panel=='c' else '')+['模拟值','理论值'][i]
            t(a+23,b-4 if not i or panel!='c' else b+4,name,6.9,-6 if panel=='c' and i else 6,'left')
width=[[.04,.12,.25,.38,.47,.53,.58,.61,.64],[.04,.15,.22,.33,.4,.48,.53,.57,.62],[.04,.1,.18,.26,.34,.4,.45,.49,.53],[.04,.1,.17,.22,.28,.34,.39,.43,.47],[.02,.09,.15,.2,.24,.29,.32,.34,.36],[.02,.07,.11,.15,.2,.22,.23,.23,.23]]
depth=[[.04,.08,.18,.25,.33,.4,.48,.54,.59],[.04,.11,.17,.23,.31,.38,.46,.52,.56],[.04,.09,.15,.2,.27,.34,.4,.46,.5],[.04,.07,.13,.19,.25,.32,.39,.44,.47],[.03,.07,.11,.15,.19,.23,.28,.31,.34],[.03,.05,.08,.12,.15,.18,.21,.24,.26]]
pressure=[[.15,.37,.55,.68,.75,.79,.82,.84,.86,.88],[.1,.25,.4,.49,.51,.52,.52,.52,.51,.46],[.08,.2,.29,.36,.43,.46,.48,.5,.52,.53],[.06,.12,.21,.28,.33,.36,.4,.43,.45,.46],[.04,.08,.12,.17,.2,.23,.27,.3,.33,.36],[.03,.08,.11,.14,.18,.22,.25,.28,.31,.34]]
surface('b',[[(320,398),(310,287)],[(416,430),(415,310)],[(400,364),(399,270)],[(496,396),(503,284)]],[width],'波束宽度（毫米）',range(9))
surface('c',[[(77,601),(70,489)],[(171,633),(169,514)],[(158,566),(158,473)],[(253,596),(258,485)]],[depth,[[v*.63 for v in row] for row in depth]],'波束深度（毫米）',range(0,71,10))
surface('d',[[(324,601),(318,486)],[(418,635),(415,513)],[(403,567),(403,473)],[(496,596),(501,485)]],[pressure],'声压（千帕/伏）',[f'{i:.1f}' for i in range(0,31,6)])
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)


