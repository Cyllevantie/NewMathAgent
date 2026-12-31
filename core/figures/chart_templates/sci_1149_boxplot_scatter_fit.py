# -*- coding: utf-8 -*-
"""电解质稳定性示意图。散点、能级按图估读，单位沿用原图。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Rectangle
from matplotlib.ticker import AutoMinorLocator, FormatStrFormatter

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors = ['#932882','#32337f','#5a8067','#e32325','#ef8e25','#347fda']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    palette = list(get_palette('auto'))
    colors = [palette[i%len(palette)] for i in range(6)]
elif os.getenv('NMA_FIG_CMAP'):
    colors = plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.1,.9,6))
ink = '#261b17'
red,blue = colors[3],colors[5]
W,H = 2163,929
u = .4
fig = plt.figure(figsize=(W*u/72,H*u/72))
canvas = fig.add_axes([0,0,1,1],zorder=10)
canvas.set(xlim=(0,W),ylim=(H,0))
canvas.set_axis_off()

def label(x,y,s,size=24,color=ink,rotate=0,bold=False):
    canvas.text(x,y,s,ha='center',va='center',fontsize=size*u,color=color,
                rotation=rotate,fontweight='bold' if bold else 'normal',linespacing=1.22)

def line(points,lw=2.5,c='black',style='-'):
    canvas.plot(*zip(*points),color=c,lw=u*lw,ls=style,solid_capstyle='butt')

def arrow(x,y,X,Y,k=1,c=ink):
    d = np.hypot(X-x,Y-y)
    a,b = (X-x)/d,(Y-y)/d
    line([(x,y),(X-11*a*k,Y-11*b*k)],2.2*k,c)
    canvas.add_patch(Polygon([(X-a*t*k-b*v*k,Y-b*t*k+a*v*k) for t,v in
                              [(0,0),(15,6),(11,0),(15,-6)]],fc=c,ec='none'))

for x,y,ch in [(11,14,'a'),(986,14,'b'),(11,329,'c'),(726,329,'d'),(1455,329,'e')]:
    label(x,y,ch,32,bold=True)
label(225,35,'氟原子具有吸电子效应')
label(757,35,'氢原子具有给电子效应')
label(530,112,'氟原子上的电子密度\n逐渐增大')
arrow(394,150,671,150)
for i,x in enumerate([128,315,751]):
    t = np.linspace(0,5*np.pi,150)
    line(list(zip(x-56+40*t/(5*np.pi)-1.25*np.sin(2*t),135+5*np.sin(t))),3.9)
    label(x,136,'C',25,'black')
    line([(x+1,150),(x+1,179)],3.7)
    canvas.add_patch(Polygon([(x+14,133),(x+48,127.5),(x+48,143),(x+14,137)],color='black',lw=0))
    for j in range(5):
        h=1.3+1.05*j
        p=x+11+4.3*j
        q=124-4.3*j
        line([(p-h,q-h),(p+h,q+h)],3.8)
    label(x+1,193,'F',24,blue)
    label(x+41,95,'H' if i else 'F',24,'black' if i else blue)
    label(x+56,136,'H' if i==2 else 'F',24,'black' if i==2 else blue)
    label(x,248,['三氟取代','二氟取代','单氟取代'][i])
label(1183,35,'单氟取代烷烃')
label(1848,75,'空间位阻')
arrow(1941,133,1878,96)
for i,(x,n,name) in enumerate([(1100,3,'DFP'),(1489,4,'DFB'),(1870,3,'异构 DFB')]):
    a=x+40
    chain=[(x+4,153)]+[(a+j*41.5,174-24*(j%2)) for j in range(n)]
    X,Y=chain[-1]
    line(chain+[(X+33, Y+(19 if i==1 else -19))])
    if i==2:
        line([(a+41.5,150),(a+41.5,101)])
    y=169 if i==1 else 146
    label(x,146,'F',24,'black')
    label(X+43,y,'F',24,'black')
    line([(X+53,y),(X+81,y)],2,red,(0,(1,1)))
    label(X+99,y,'Li$^{+}$')
    label(X+69,y-27,'否' if i==2 else '是',22,red)
    label([1183,1592,1952][i],248,name)

def panel(x,limits,yticks,xticks):
    ax=fig.add_axes([x/W,84/H,558/W,469/H])
    ax.set(xticks=xticks,yticks=yticks,xlim=limits[:2],ylim=limits[2:])
    for s in ax.spines.values():
        s.set(color=ink,lw=1.35*u)
    ax.tick_params(colors=ink,labelsize=24*u,pad=9*u,length=10*u,width=1.3*u)
    ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    ax.tick_params(which='minor',length=5*u,width=1.2*u,color=ink)
    return ax

c=panel(99,[.5,5.5,2,2.4],np.linspace(2,2.4,5),range(1,6))
c.axvspan(.5,2.73,color='#f3f9fd',lw=0)
c.set_xticklabels(['LiFSI','LiTFSI','LiClO$_4$','LiPF$_6$','LiBF$_4$'])
label(224,351,'可溶')
label(490,351,'不溶')
label(14,610,'解离能（eV）',rotate=90)
for j,(val,col) in enumerate(zip([2.032,2.069,2.097,2.236,2.315],
                                ['#eebaa9','#e2dac6','#b1abd6','#77b2df','#9dbba9']),1):
    c.plot([j-.23,j+.23],[val,val],color=col,lw=6.2*u,solid_capstyle='round')

# 阴离子结构，双线表示双键。
def atom(x,y,t):
    label(x,y,t,12,'black')
for x,y,group in [(144,735,'F'),(253,697,'CF$_3$')]:
    atom(x,y,'N$^-$')
    for sign in [-1,1]:
        X,Y=x+16,y+26*sign
        atom(X,Y,'S')
        line([(x+5,y+8*sign),(X-5,Y-7*sign)],2)
        atom(X+30,Y,'O')
        atom(X-27,Y-10*sign,'O')
        atom(X-15,Y+26*sign,group)
        line([(X-4,Y+6*sign),(X-11,Y+19*sign)],2)
        for off in [-2,2]:
            line([(X+6,Y+off),(X+22,Y+off)],2)
            line([(X-6,Y+off),(X-21,Y-6*sign+off)],2)
for x,y,s,t in [(378,688,'Cl','O'),(488,524,'P','F'),(598,431,'B','F')]:
    atom(x,y,s)
    atom(x+3,y-30,t+'$^-$')
    if s=='Cl':
        line([(x,y-23),(x,y-7)],2)
    else:
        arrow(x,y-23,x,y-6,.75,'black')
    atom(x,y+30,t)
    if s=='Cl':
        arrow(x,y+7,x,y+23,.75,'black')
    else:
        line([(x,y+7),(x,y+23)],2)
    for side in [-1,1]:
        for sign in ([1,-1] if s=='P' else [1]):
            atom(x+side*26,y+15*sign,t)
            p=(x+side*6,y+sign*4)
            q=(x+side*19,y+sign*11)
            if s=='Cl':
                arrow(*p,*q,.7,'black')
            else:
                line([p,q],2.2)

d=panel(813,[8.5,12.5,-.4,1.7],np.arange(-1,6)*.3,range(9,13))
e=panel(1571,[0,4.5,-.5,-3.5],np.linspace(-.5,-3.5,7),range(5))
for ax in [d,e]:
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
e.yaxis.set_major_formatter(FormatStrFormatter('%.1f'))
d.set_yticklabels(['−0.3','0','0.3','0.6','0.9','1.2','1.5'])
d.add_patch(Rectangle((11,1.225),1.5,.475,color='#fae6db',lw=0))
e.add_patch(Rectangle((0,-1.57),.65,1.07,color='#fae6db',lw=0))
label(728,610,'电子亲和能（eV）',rotate=90)
label(1092,912,'电离势（eV）')
label(929,353,'抗氧化能力增强')
arrow(1059,355,1363,355)
label(1398,728,'抗还原能力增强',rotate=90)
arrow(1398,595,1398,376)
label(1471,610,'锂离子结合能（eV）',rotate=90)
label(1850,914,'黏度（cP）')
label(2018,345,'离子迁移加快')
arrow(1891,347,1571,347)
label(2150,544,'锂离子去溶剂化能垒降低',rotate=90)
arrow(2150,716,2150,845)

# 序列依次给出组别、两个面板的坐标及标注相对偏移。
rows=[
 ('DMP',0,(8.875,1.258,0,26),(.484,-3.195,42,0)),
 ('DME',0,(9.565,1.48,0,25),(.455,-2.89,42,0)),
 ('DMC',1,(11.015,1.515,-43,1),(.588,-1.915,0,23)),
 ('EC',1,(10.735,.985,-2,25),(1.90,-2.21,11,24)),
 ('FEC',1,(11.14,.915,-6,-26),(4.1,-1.99,-4,26)),
 ('BTFE',2,(11.16,.98,0,25),(.70,-1.82,44,0)),
 ('TTE',2,(11.4,.875,36,2),(1.43,-1.77,34,0)),
 ('DFP',3,(11.36,1.505,38,0),(.385,-1.215,-8,-21)),
 ('DFB',3,(11.115,1.28,36,-3),(.47,-1.36,0,22)),
 ('HFC2',4,(11.38,-.05,3,26),(1.65,-1.43,45,0)),
 ('HFC1',4,(12.33,-.235,-12,27),(.67,-1.06,49,0))]
for name,g,left,right in rows:
    for ax,(x,y,dx,dy) in [(d,left),(e,right)]:
        ax.plot(x,y,marker='opDs^'[g],ms=[15.5,18.5,14,14,19][g]*u,mew=0,color=colors[g])
        text=name+'，40 °C' if ax is e and name=='EC' else name
        ax.annotate(text,(x,y),xytext=(dx*u,dy*u),textcoords='offset points',
                    ha='center',va='center',color=ink,fontsize=24*u)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

