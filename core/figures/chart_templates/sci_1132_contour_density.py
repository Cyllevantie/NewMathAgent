# -*- coding: utf-8 -*-
"""基于参考图估读的相空间分布、测量装置与线路。"""
import os, sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Ellipse, FancyBboxPatch, Arc
from matplotlib.colors import LinearSegmentedColormap
_HERE = Path(__file__).resolve()
for _cand in (_HERE.parents[2]/'nma_runtime',_HERE.parents[3]):
    if (_cand/'core'/'figures'/'plot_utils.py').is_file() and str(_cand) not in sys.path:
        sys.path.insert(0,str(_cand))
        break
from core.figures.plot_utils import get_palette
plt.rcParams['font.sans-serif']=['Microsoft YaHei','SimHei','PingFang SC','Noto Sans CJK SC','WenQuanYi Micro Hei','DejaVu Sans']
plt.rcParams['axes.unicode_minus']=False
plt.rcParams['svg.fonttype']='none'
plt.rcParams['mathtext.fontset']='stix'
colors=['#ae36b3','#e1d0e4','#345b9b','#dff3fc','#f6dfa6','#f8eece','#ed82b1','#e4e5f1','#344da1','#e4211b']
if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
    pal=list(get_palette('auto'))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
purple,lilac,blue,cyan,gold,cream,pink,grey,cold,hot=colors
cmap=(plt.get_cmap(os.environ['NMA_FIG_CMAP']) if os.getenv('NMA_FIG_CMAP')
      else LinearSegmentedColormap.from_list('phase',[cold,'white',hot]))
ink='#231f20'
fig=plt.figure(figsize=(7.3,3.45))
a=fig.add_axes([0,0,1,1],xlim=(0,730),ylim=(345,0))
a.axis('off')
def txt(x,y,s,size=14,bold=False,rot=0):
    a.text(x,y,s,ha='center',va='center',fontsize=size*.72,color=ink,rotation=rot,
           weight='bold' if bold else 'normal',fontfamily='Arial' if bold else None,zorder=10)
def line(x,y,u,v,w=1.55,c=ink,ls='-',z=3):
    a.plot([x,u],[y,v],lw=w*.72,color=c,ls=ls,zorder=z,solid_capstyle='butt')
def box(x,y,w,h,fc='white',ec=ink,lw=1.6,ls='-',z=4):
    a.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw*.72,ls=ls,zorder=z))
def ellipse(x,y,w,h,fc,ec=ink,lw=1.55,z=4):
    a.add_patch(Ellipse((x,y),w,h,fc=fc,ec=ec,lw=lw*.72,zorder=z))
def arrow(x,y,u,v,c=ink,both=False,k=1):
    line(x,y,u,v,1.6*k,c,z=6)
    d=np.array([u-x,v-y],float)
    d*=k/np.linalg.norm(d)
    for tip,t in [([u,v],d),([x,y],-d)][:2 if both else 1]:
        q=np.array(tip)-7*t
        p=np.array([-t[1],t[0]])*4
        a.fill(*np.array([tip,q+p,q-p]).T,color=c,lw=0,zorder=7)
def gap(x,y,u,v):
    arrow(x,y,u,v,'#868687',True,.69)
for label,x,y in [('A',15,16),('B',15,178),('C',253,16),('D',481,16),('E',253,202)]:
    txt(x,y,label,15,True)
for top,h in [(2,150),(162,170)]:
    box(2,top,215.6,29,'#f1f2f2','none',z=0)
    box(2,top,215.6,h,'none','#a3a6aa',1.15,z=1)
txt(109,17,r'$\Delta\,x\;\Delta\,p\;\geq\;\hbar/2$',15)
txt(110,177,r'$\Delta\,x_{[2\pi/l_x]}\;\Delta\,p_{[2\pi/l_p]}\geq\;0$',14)
for x,r in [(19,94),(130,205),(38,177)]:
    y=311 if x==38 else 133
    t=201 if x==38 else 47
    arrow(x,y+1,x,t)
    arrow(x-1,y,r,y)
    txt(r+5,y+3,'$x$',14)
    txt(x-6,t-5,'$p$',14)
for x,w,h in [(53.5,39,39),(164,12,62)]:
    ellipse(x,92,w,h,lilac,purple)
    gap(x-w*.36,82-h/2,x+w*.36,82-h/2)
    txt(x,71-h/2,r'$\Delta\,x$')
    u=82 if w>20 else 183
    gap(u,92-h*.6 if w<20 else 77,u,92+h*.6 if w<20 else 107)
    txt(98 if w>20 else 201,92,r'$\Delta\,p$')
for i in range(3):
    for j in range(3):
        ellipse(60+46.4*i,216.6+37.85*j,14.6,14.6,lilac,purple)
for i in range(2):
    x=83.5+i*47.6
    y=235+i*38
    line(x,206,x,310,1,'#97999c',(0,(5,5)))
    line(39,y,164,y,1,'#97999c',(0,(5,5)))
    txt(x,321,r'$%d\pi/l_x$'%(2+2*i),13)
    txt(21,y,r'$%d\pi/l_p$'%(4-2*i),13)
gap(145,241,159,241)
gap(168,245,168,260)
txt(190,236,r'$\Delta x_{[2\pi/l_x]}$',13)
txt(192,265,r'$\Delta p_{[2\pi/l_p]}$',13)
# 高斯峰阵列，奇数行与奇数列交点处为负值
g=np.linspace(-72,72,361)
def comb(step):
    n=np.arange(-4,5)
    peaks=np.exp(-.5*((g[:,None]-step*n)/4.55)**2-.27*n**2)
    return peaks.sum(1),peaks[:,n%2!=0].sum(1)
fx,ox=comb(22.4)
fy,oy=comb(22.65)
field=np.outer(fy,fx)-2*np.outer(oy,ox)
a.contourf(366.3+g,99.2+g,field,levels=np.linspace(-.76,.76,129),cmap=cmap,extend='both',antialiased=False)
box(294.3,27.2,144,144,'none',ink,1.4)
for i in range(-3,4):
    line(366+22.4*i,171,366+22.4*i,166,1.1)
    line(294,99+22.5*i,300,99+22.5*i,1.1)
for i,s in enumerate([r'$-l_s$','$0$',r'$l_s$']):
    txt(321+45*i,181,s)
    txt(282,144-45*i,s,rot=90)
txt(260,99,'$p$',15,rot=90)
txt(366,196,'$x$',14)
txt(315,14,r'$W(x,\,p)$',14)
for i in range(160):
    box(345+i*93/160,18,1,4.6,cmap(i/159),'none',0)
box(345,18,93,4.6,'none',ink,1.5)
for x,s in zip((361,392,421),['$-0.2$','$0$','$0.2$']):
    txt(x,6.5,s,12.5)
for u,v in [(411,99.5),(365,146)]:
    line(365,99.5,u,v,1.35,ink,(0,(2,2)))
    arrow(u-4*(v==99.5),v-4*(u==365),u,v,k=.88)
ellipse(365,99.5,4,4,ink)
txt(409,85,'$S_p$',13)
txt(380,141,'$S_x$',13)
arrow(309,155,323,155,k=.73)
arrow(309,155,309,139,k=.73)
ellipse(309,155,4,4,ink)
txt(331,150,r'$\varepsilon_x$',13)
txt(316,131,r'$\varepsilon_p$',13)
# 装置与放大的制备电路
for x,y,u,v in [(439,29,480,80),(439,170,480,120),(578,81,614,95),(578,119,614,109)]:
    line(x,y,u,v,1.5,'#99999d',(0,(3,3)))
beam=LinearSegmentedColormap.from_list('beam',['white',pink,'white'])
for i in range(80):
    box(604+i*.425,45,.65,117,beam(i/79),'none',0,z=1)
ellipse(621,101.5,19,19,'#b6c3e7')
txt(621,101,'$+$',13)
for x,y,u,v in [(560,40,584,59),(654,41,687,58),(565,138,584,166),(654,138,684,164)]:
    d=np.array([v-y,x-u],float)
    d/=np.linalg.norm(d)
    p,q=np.array([x,y]),np.array([u,v])
    ellipse(x,y,20,20,cream)
    a.fill(*np.array([p+10*d,q+12*d,q-12*d,p-10*d]).T,color=cream,lw=0,zorder=5)
    for s in (-1,1):
        line(*(p+s*10*d),*(q+s*12*d),z=6)
    ellipse(u,v,24.5,24.5,gold,z=7)
a.add_patch(FancyBboxPatch((475,78.5),103,42,boxstyle='round,pad=0,rounding_size=9',fc=grey,ec=ink,lw=1,zorder=2))
for y,s in [(92,r'$|\uparrow\rangle$'),(109,r'$|\downarrow\rangle$')]:
    txt(487,y,s,12)
    line(499,y,512,y)
txt(526,100,r'$\otimes$',16)
t=np.linspace(-1,1,101)
a.plot(554+14.5*t,115-32*t**4,color=ink,lw=1.1)
for y in (87,96,106):
    r=14.5*((115-y)/32)**.25
    line(554-r,y,554+r,y)
# 顺序估计
txt(261,244,r'$|\Psi\rangle$')
txt(259,295,r'$|\downarrow\rangle$')
line(274,245,688,245)
box(291,229,73,30)
txt(327,244,r'$D\!\left(\frac{\varepsilon_x+\mathrm{i}\,\varepsilon_p}{\sqrt{2}}\right)$',15)
for x,d in [(379.5,1),(698.5,-1)]:
    line(x,209,x,330)
    for y in [209.8,329.5]:
        line(x,y,x+9*d,y)
txt(716,212,r'$\times\,N_s$',13)
for x,s in [(393.5,'x'),(558,'p')]:
    box(x,220.5,123.5,99.8,cyan,blue,1.15,(0,(5,5)),z=1)
    txt(x+65,209,rf'估计 $\varepsilon_{s}$',13)
    line(274 if s=='x' else x-9,295.5,x+87,295.5)
    if s=='p':
        txt(539,295,r'$|\downarrow\rangle$')
    line(x+27,245,x+27,295.5)
    ellipse(x+27,295.5,8,8,ink)
    box(x+11,229.5,32,30.5)
    txt(x+27,245,rf'$S_{s}$',14)
    box(x+43.5,280,32,31)
    txt(x+59.5,295,rf'$X(\theta_{s})$',13)
    box(x+83.5,279.5,31,31)
    a.add_patch(Arc((x+99,300),21,21,theta1=180,theta2=360,lw=1.2,zorder=6,color=ink))
    arrow(x+99,300,x+105,284,k=.85)
    a.fill(x+np.array([97.5,100.5,100.5,108,108,112,108,108,97.5]),[311,311,335,335,332,337,341,338.5,338.5],fc='white',ec=ink,lw=.8,zorder=6)
    txt(x+124,336,rf'$\mathrm{{m}}_{s}$',13)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv('NMA_FIG_OUT_PNG','out.png'))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0,facecolor='#FFFFFF')
plt.close(fig)

