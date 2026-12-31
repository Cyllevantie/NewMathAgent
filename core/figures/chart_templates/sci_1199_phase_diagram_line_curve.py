# -*- coding: utf-8 -*-
"""四种薄膜结构对比。数值由参考图估读，散点模拟其分布，仅供绘图示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon
from matplotlib.colors import to_rgb
from scipy.interpolate import PchipInterpolator
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams.update({"axes.unicode_minus":False,"svg.fonttype":"none","mathtext.fontset":"stix"})
colors = ["#ff182a","#3156ac","#0071bb","#df1924","#7992c9","#ebc057","#258564","#8277a5","#e9e3c9","#e0d5e7"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(len(colors))]
if os.getenv("NMA_FIG_CMAP"):
    cmap=plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    colors[8:]=[cmap(.88),cmap(.4)]
red,blue,sky,crimson,atom,gold,green,purple,film,substrate=colors
W,H=1735,1985
s=.48
fig=plt.figure(figsize=(W/150,H/150))
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
def line(x,y,c='k',w=1.3,**kw):
    ax.plot(x,y,color=c,lw=w*s,solid_capstyle='butt',**kw)
def label(x,y,t,size=26,ha='center',**kw):
    ax.text(x,y,t,ha=ha,va='center',fontsize=size*s,**kw)
def rect(x,y,w,h,c):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec='none'))
def tint(c,f):
    return np.array(to_rgb(c))*f+1-f
def spheres(x,y,r,c,split=False):
    x,y=np.broadcast_arrays(x,y)
    for d,offset,f in [(1,0,.73),(.88,-.08,.93),(.66,-.19,1),(.41,-.24,1.22),(.19,-.29,1.72)]:
        for side,col in ([('left',green),('right',c)] if split else [('full',c)]):
            shade=np.array(to_rgb(col))*f if f<=1 else tint(col,2-f)
            ax.plot(x+r*.12,y+r*offset,ls='none',marker='o',ms=r*2*d*s,mew=0,
                    fillstyle=side,mfc=shade,mfcalt='none',zorder=3)
def diamond(x,y,r,c):
    points=[(x-r,y),(x,y-r),(x+r,y),(x,y+r),(x-r,y)]
    for j,f in enumerate([.57,.93,.68,1]):
        ax.add_patch(Polygon([(x,y),*points[j:j+2]],fc=tint(c,f),ec='none'))
def structure(i):
    base=[309,821,1320,1814][i]
    top=[85,574,1059,1580][i]
    rect(311,top,16,base-top-16,film)
    rect(311,base-16,16,16,'#d1d1d1')
    rect(311,base,16,98,substrate)
    for y,t in [(base-8,'缓冲层'),(base+47,'锶铝酸镧\n衬底'),((top+base)/2+15,['1212','2222','1313','2323'][i]+'\n薄膜')]:
        label(340,y,t,25,'left')
    dx=16.25
    a=np.arange(15)*dx+69
    b=np.arange(16)*dx+61
    for j in range(7):
        y=base+9+j*13
        for x in a: diamond(x,y,8.5 if j%2==0 else 6.5,purple)
        line(b,np.full(16,y),red,0,marker='.',ms=.95*s,mew=0)
        for h in [y+7]:
            spheres(a,h,3.4,atom,True)
    y=base-4
    for j,n in enumerate([[2,1,2,1,2],[2]*5,[3,1,3,1,3],[2,3,2,3]][i]):
        end=y-16.25*n
        line([57,51,51,57],[y+1,y+1,end-2,end-2])
        label(21,(end+y)/2,['','单层','双层','三层'][n],19)
        for k in range(n):
            for x in (a if j%2==0 else b[1:-1]):
                diamond(x,y-8,8,gold)
            x1,x2=(a,b[1:-1]) if j%2==0 else (b,a)
            spheres(x1,y,2.7,atom)
            spheres(x2,y-8,2.7,atom)
            line(x1+7,np.full(len(x1),y-1),red,0,marker='.',ms=1.1*s,mew=0)
            y-=16.25
        spheres(x1,y,2.7,atom)
        y-=8.125
    for x in [23,178]:
        for k in range(3): rect(x-1.5,y-10-7*k,3,3,'k')
def arrow(x,y,h,dash=False):
    line([x,x],[y,y-h+8],w=2.2,ls=(0,(2,2)) if dash else '-')
    ax.add_patch(Polygon([(x-6,y-h+15),(x,y-h),(x+6,y-h+15),(x,y-h+12)],fc='k'))
def resistance(i,top):
    bottom=top+350
    z=bottom-[16.7,24.5,16.7,21.8][i]
    step=[83.25,122,83.25,109][i]
    inc=[.1,.1,.1,.05][i]
    line([563,563,862],[top,bottom,bottom])
    for k in range(9):
        x=563+299*k/8
        line([x,x],[bottom,bottom-(8 if k%2==0 else 4)])
        if k%2==0: label(x,bottom+23,str(k*25))
    for k in range(9):
        y=z-k*step/2
        if y<top-1: break
        line([563,563+(10 if k%2==0 else 5)],[y,y])
        if k%2==0: label(550,y,'0' if not k else f'{k*inc/2:.{2 if i==3 else 1}f}',26,'right')
    label(712,bottom+64,r'$T$ (K)')
    label(469 if i==3 else 484,top+177,r'$\rho$ (mΩ cm)',rotation=90)
    # 温度、纵轴读数，折点间用保形样条插值
    knots=[
        ([4,32,34,36,38,40,44,50,75,100,125,150,175,200],[0,0,.005,.038,.1,.133,.149,.156,.181,.212,.25,.295,.341,.395]),
        ([2,30,37,40,43,45,47,50,75,100,125,150,175,200],[0,0,.001,.009,.038,.069,.081,.086,.107,.131,.159,.191,.224,.257]),
        ([2,8,20,40,60,80,100,120,140,160,180,200],[.117,.113,.111,.113,.118,.126,.137,.151,.168,.187,.208,.231]),
        ([2,4,5,7,10,13,20,30,40,46,70,100,130,160,180,200],[0,0,.001,.011,.029,.037,.045,.056,.067,.07,.077,.087,.1,.116,.128,.141])
    ][i]
    t=np.linspace(knots[0][0],200,500)
    vals=PchipInterpolator(*knots)(t)
    if i==1: vals+=np.random.default_rng(8).normal(0,.00024,len(t))*(t>45)
    line(563+1.495*t,z-step*vals/inc,red,2.9,solid_joinstyle='round')
    if i!=2:
        start=[30,30,0,25][i]
        line([563+1.495*start,659 if i<2 else 653],[top+[221,240,0,187][i],top+[192,204,0,166][i]],blue,3,ls=(0,(1.4,2.2)),dash_capstyle='round')
        arrow(638 if i<2 else 630,top+[257,282,0,226][i],45)
        label(732 if i<2 else 743,top+[249,259,0,242][i],r'$T_\mathrm{c}$ 起始 = '+('46 K' if i==3 else '50 K'),24)
    if i==3:
        arrow(591,1846,43,True)
        label(606,1866,'18 K')
def response(i,top):
    rng=np.random.default_rng(456+i)
    bot=top+350
    line([1048,1245,1245,1048,1048],[top,top,bot,bot,top])
    limit=[20,30,20,10][i]
    for k in range(2*limit//5+1):
        x=1048+197*2.5*k/limit
        line([x,x],[bot,bot-(10 if k%2==0 else 6)])
        if k%2==0: label(x,bot+23,str(int(k*2.5)),25)
    label(1145,bot+64,r'$T$ (K)')
    lo,hi,delta=[(.6,1.6,.2),(0,1.6,.4),(5.4,6.6,.4),(4.3,5.3,.2)][i]
    rlo,rhi,dr=[(40,240,40),(0,1,.5),(100,700,200),(0,1.5,.5)][i]
    for side,(low,high,d) in enumerate([(lo,hi,delta),(rlo,rhi,dr)]):
        for k in range(round(2*high/d),-1,-1):
            v=k*d/2
            if v<low-1e-6 or v>high+1e-6: continue
            y=bot-(v-low)*350/(high-low)
            x=1245 if side else 1048
            line([x,x+(-1 if side else 1)*(7 if k%2 else 10)],[y,y])
            if k%2==0:
                label(x+(13 if side else -12),y,f'{v:.1f}' if d<1 and k else str(round(v)),26,'left' if side else 'right')
        unit='μV' if not side or i%2 else 'nV'
        x=968 if not side else (1326 if i%2 else 1336)
        label(x,top+175,('Im' if side else 'Re')+r'$ (V_{\mathrm{p}})$ ('+unit+')',27,rotation=90)
        c=red if side else blue
        ax.scatter(x,top+254,s=11,fc=tint(c,.26),ec=c,lw=.55)
    t=np.linspace([2,2,2,1.7][i],limit,370)
    if i==0:
        re=PchipInterpolator([2,4,6,8,10,11,13,20],[.76,.93,1.13,1.34,1.45,1.465,1.47,1.468])(t)
        im=PchipInterpolator([2,3,5,7,9,12,15,20],[56,65,76,87,70,51,48,48])(t)
    elif i==1:
        re=PchipInterpolator([2,9,14,18,20,21.5,23.5,25,30],[.22,.27,.36,.53,.72,.95,1.44,1.50,1.5])(t)
        im=.06+.025/(1+np.exp(15-t))+.13*np.exp(-((t-22.1)/1.8)**2)
    elif i==2: re,im=6.47,168
    else:
        re=4.35+.815/(1+np.exp((2.19-t)*4.1))
        im=.105+.15*np.exp(-((t-2.25)/.75)**2)
    for c,v,sd,a,b in [(red,im,[2.3,.015,15,.012][i],rlo,rhi),(blue,re,[.003,.017,.014,.012][i],lo,hi)]:
        y=bot-350*(v+rng.normal(0,sd,len(t))-a)/(b-a)
        ax.scatter(1048+197*t/limit,y,s=10.4,fc=tint(c,.32),ec=c,lw=.53)
def surface(i,cy):
    cx=1556.5
    r=148
    rect(cx-r,cy-r,296,296,'#fafafa')
    a=[14.5,14.5,16.5,17][i]
    h=[50,50,52,44][i]
    t=np.linspace(0,np.pi/2,40)
    for sx in [-1,1]:
        for sy in [-1,1]:
            def path(x,y,c=sky):
                line(cx+sx*np.asarray(x),cy+sy*np.asarray(y),c,2.2)
            b=(h*2**(-.38)-a)/(1-2**(-.5))
            path(np.r_[a,a,a+b*(1-np.cos(t)),a+b,r],np.r_[r,a+b,a+b*(1-np.sin(t)),a,a])
            path(h*np.cos(t)**.76,h*np.sin(t)**.76)
            if i!=2:
                u=[66,74,0,71][i]
                q=148-u-[35,30,0,39][i]
                path(np.r_[u,u+q*(1-np.cos(t)),r],np.r_[r,u+q*(1-np.sin(t)),u],crimson)
    line([cx-r,cx+r,cx+r,cx-r,cx-r],[cy-r,cy-r,cy+r,cy+r,cy-r])
    ax.scatter([cx,cx+r,cx+r],[cy,cy,cy-r],s=21,c='k')
    label(cx-65,cy,r'$\alpha$',30)
    label(cx-12,cy-r-20,r'$\beta$',29)
    if i!=2: label(cx-[66,74,0,71][i],cy-r-20,r'$\gamma$',29)
    label(cx+21,cy+18,r'$\overline{\Gamma}$',28)
    label(1723,cy-r-12,r'$\overline{\mathrm{M}}$',26)
    label(1723,cy+6,r'$\overline{\mathrm{X}}$',26)
for i,top in enumerate([57.5,561,1060.5,1557]):
    for j,x in enumerate([0,469,955,1409]):
        label(x,[13,532,1029,1530][i],chr(97+i*4+j),33,'left',weight='black',fontfamily='DejaVu Sans')
    structure(i)
    resistance(i,top)
    response(i,top)
    surface(i,[259.5,763,1262,1759.5][i])
for x,r,c,t in [(45,10,atom,'镧/镨'),(161,9,gold,'镍'),(243,10,atom,'锶/镧'),(353,5,red,'氧')]:
    spheres([x],446,r,c,x==243)
    label(x+20,446,t,24,'left')
arrow(8,480,39)
line([8,40],[480,480],w=2)
ax.add_patch(Polygon([(30,474),(46,480),(30,486),(34,480)],fc='k'))
label(57,476,r'$a$',28)
label(10,424,r'$c$',28)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


