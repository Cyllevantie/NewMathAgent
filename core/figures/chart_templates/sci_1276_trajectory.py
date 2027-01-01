# -*- coding: utf-8 -*-
"""双点间距与状态切换。数据按参考图的可见趋势重建，仅作排版示意。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Ellipse, Rectangle
from matplotlib.ticker import AutoMinorLocator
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
rng = np.random.default_rng(8811)
colors = ["#000000","#ff0000","#009000","#173ffc","#497fbd","#f99945","#395f8d","#48abc3"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    colors = [pal[i % len(pal)] for i in range(len(colors))]
if os.getenv("NMA_FIG_CMAP"):
    colors[3] = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(0.62)
ink, red, green, blue, sky, orange, navy, cyan = colors
W, H = 2784, 3609
fig = plt.figure(figsize=(W/240,H/240), dpi=240)
page = fig.add_axes([0,0,1,1], xlim=(0,W), ylim=(H,0))
page.axis("off")

def label(x,y,s,size=51,bold=False,angle=0,c='black',align='center'):
    page.text(x,y,s,fontsize=size*.3,ha=align,va='center',color=c,
              rotation=angle,weight="bold" if bold else "normal")

def arrow(x,y,u,v,c):
    page.arrow(x,y,u-x,v-y,width=5.5,head_width=33,head_length=32,
               length_includes_head=True,color=c,lw=0)

def frame(x,y,w,h,xlim,ylim,xt,yt,minor=False,hide=False):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.patch.set_visible(False)
    a.spines[['right','top']].set_visible(False)
    a.patch.set_visible(False)
    a.spines[['left','bottom']].set_linewidth(1.52)
    a.set(xticks=xt,yticks=yt,xlim=xlim,ylim=ylim)
    a.tick_params(length=3.6,width=1.5,labelsize=12.1,pad=2.2,labelleft=not hide)
    if y >= 1400 and y < 3000:
        a.tick_params(axis='x',pad=5.8,labelsize=11.6)
    if minor:
        a.xaxis.set_minor_locator(AutoMinorLocator(2))
        a.yaxis.set_minor_locator(AutoMinorLocator(2))
        a.tick_params(which="minor",length=1.7,width=1.2)
    return a

def inside(a,x,y,s,c='black',size=54):
    a.text(x,y,s,ha='center',va='center',weight='bold',fontsize=.3*size,color=c)

for x,y,l in [(1,29,'A'),(1573,29,'B'),(2293,29,'C'),(1,1300,'D'),(1390,1300,'E'),(1,2423,'F'),(1,3035,'G'),(1573,3035,'H')]:
    label(x,y,l,57,True,align='left')
states=['关→开','开→关']
dist='两点间距（纳米）'
time='时间（分钟）'
for i,x in enumerate([155,893]):
    bounds=[(-4,5),(-2,12.5)][i]
    ticks=np.arange(bounds[0],bounds[1],2)
    a=frame(x,102,632,414,bounds,(0,400),ticks,np.arange(0,401,100),True)
    b=frame(x,637,632,414,bounds,(-.5,8),ticks,np.arange(0,9,2),True)
    label(x+316,1146,time)
    if not i:
        label(31,310,dist,50,angle=90)
        label(31,845,'新增信号（任意单位）',49,angle=90)
        yy=[280,160,162,201,158,199,209,302,246,300,330,262,215,293,222,107,187,223,195,179,179,273,189,257,214,120,205,213,255,167,78,9,37,20,64,84,43,17,56,56,51,14,53,22,34,40,55,62,25,4,30,68,29,31,40,48,91,87,89,47,55,76,55,42,25,44,55,50,64,78,51,65,20,54,29,70,28,76,76]
        xx=np.linspace(-3.4,5,len(yy))
        tx=np.linspace(-3.4,4.9,500)
        fit=219-172*np.exp(np.minimum((tx-.02)/.069,0))
        bx=[-4,-3,-1.5,0,1.5,3,4.5]
        by=[0,0,0,0,0,4.4,1.25]
    else:
        yy=[74,65,105,40,74,131,131,111,109,89,93,58,108,55,50,113,83,81,105,155,98,129,126,158,151,258,232,173,120,94,215,108,154,116,98,107,276,164,116,111,198,172,103,49,84,46,79,66,113,65,48,87,40,178,191,112,132,158,250,113,253,205,131,151,259,164,260,216,267,246,383,299,279,266,184,214,253,136,166,67,187,152,290,317,61,80,137,248,190,335,214,245,285,375,252,110,335,257,244,262,306,302,317,393,388,185,117,340,252]
        xx=np.linspace(-1.7,12.3,len(yy))
        tx=np.linspace(-1.7,12.5,500)
        fit=87+130*(1-np.exp(-np.maximum(tx,0)/5.6))
        bx=[-1.5,0,1.5,3,4.5,6,7.5,9,10.5,12,12.5]
        by=[3.55,3.95,5.85,6.9,3.4,3.95,0,0,0,0,0]
    a.plot(xx,yy,'o-',ms=3.7,lw=1.4,color=ink)
    a.plot(tx,fit,lw=1.55,color=red)
    inside(a,[1,2.65][i],364,states[i])
    xpos=[.13,.21][i]
    a.annotate('',(xpos,105),(xpos,184),arrowprops=dict(arrowstyle='simple,head_width=0.95,head_length=0.95,tail_width=0.16',fc=sky,ec='none'))
    inside(a,[.39,.15][i],[205,226][i],r'$\mathbf{t}_0$',sky,57)
    b.plot(bx,by,'o-',ms=4.5,mec='white',mew=.65,lw=1.55,color=green)

def aggregate(x,y,opening,alt):
    lim=(-10,5) if opening else (-5,10)
    a=frame(x,y,508,417,lim,(50,350 if alt else 300),np.arange(-10,5,2) if opening else np.arange(-4,11,2),
            np.arange(50,351 if alt else 301,50),hide=alt and not opening)
    if not alt or opening:
        label(x-129,y+210,dist,50,angle=90)
    label(x+254,y+519,time,49)
    def model(t):
        if opening:
            return (115+133*(1-np.exp(np.minimum(t,0)/1.08))) if alt else (101+106*(1-np.exp(np.minimum(t,0)/.45)))
        return (124+124*(1-np.exp(-np.maximum(t,0)/1.22))) if alt else (94+109*(1-np.exp(-np.maximum(t,0)/3.28)))
    t=np.linspace(*lim,151)
    t2=np.linspace(lim[0],(3 if opening else 8) if alt else lim[1],601)
    sigma=np.interp(t,[-10,-5,0,5,10],([24,16,10,14,14] if alt else [28,16,8,10,10]) if opening else [16,17,12,19,23])
    baseline=model(t)
    if alt and not opening:
        baseline+=np.interp(t,[-5,0,2,5,8,8.4,10],[0,0,-10,10,10,-50,-45])
    if not alt and not opening:
        baseline+=np.interp(t,[-5,-4,0,1,2,5,7,10],[-28,10,-4,34,4,-12,4,0])
    sample=baseline+sigma*rng.normal(size=len(t))
    center=np.convolve(np.pad(sample,1,mode='edge'),[.23,.54,.23],'valid')
    a.fill_between(t,center-sigma*1.42,center+sigma*1.42,color=blue,alpha=.16,lw=0)
    a.plot(t,sample,'s',ms=2,mew=0,color=blue)
    a.plot(t2,model(t2),color=ink if alt else red,lw=1.55)
    inside(a,-5 if opening else 5.8,87 if alt else 81,states[0 if opening else 1])
    if opening:
        inside(a,-.3 if alt else -4.1,332 if alt else 308,'工况 02' if alt else '工况 01',ink if alt else red,51)

aggregate(1765,84,True,False)
aggregate(1765,652,False,False)
aggregate(332,3052,True,True)
aggregate(941,3052,False,True)

def boxes(x,y,alt):
    a=frame(x,y,353,447,(-.5,1.5),(-1,10),[0,1],range(0,11,2))
    a.set_xticklabels(states)
    label(x-91,y+224,r'切换时间 $\tau$（分钟）',46,angle=90)
    c=ink if alt else red
    stats=([(0,.37,1.22,2.76,3.2),(.02,.25,.82,2.09,4.2)] if alt else
           [(0,.1,.43,.95,1.6),(.06,.9,2.26,5.2,8.86)])
    points=([[.1,.2,.31,.43,.67,.96,1.3,1.84,1.95,2.4,2.76,2.94,3,6.4,8.2],[.1,.3,.38,.4,.56,.7,1.22,1.36,1.5,1.63,1.83,2.31,2.4,5.8,6,7.8]] if alt else
            [[0,.02,.09,.1,.15,.18,.2,.3,.41,.48,.56,.63,.7,.84,1,1.1,1.4,2.82,2.95,3.9],[0,.11,.2,.3,.48,.99,1.24,1.8,1.9,2.8,3.7,3.9,4.1,4.6,4.8,5.2,8.9]])
    for i,(lo,q,m,r,hi) in enumerate(stats):
        p=points[i]
        a.plot(i+rng.uniform(-.11,.11,len(p)),p,'D',ms=1.8,mew=0,color='#cccccc',alpha=.77)
        a.add_patch(Rectangle((i-.32,q),.64,r-q,fill=False,lw=1.5,ec=c,zorder=3))
        a.plot([i-.32,i+.32],[m,m],lw=1.5,color=c)
        a.vlines([i,i],[lo,r],[q,hi],lw=1.5,color=c)
        a.hlines([lo,hi],i-.16,i+.16,lw=1.5,color=c)
        a.plot(i,np.mean(p),'s',ms=1.5,mew=.2,mfc='white',mec=c)
    top=9.5 if alt else 9.33
    a.plot([-.08,-.08,.92,.92],[8.5 if alt else 5,top,top,8.45 if alt else 9.2],lw=1.55,color='black')
    a.text(.42,top+.11,'p=0.46' if alt else 'p=1.41e-4',fontsize=12,ha='center',va='bottom')
boxes(2429,253,False)
boxes(1768,3087,True)

# 轨迹图使用共同的控制点，以保持相同状态在不同阶段的形状。
def path(pts,tail=None):
    pts=np.array(pts)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    p=PchipInterpolator(s,pts)(np.linspace(0,s[-1],int(s[-1]/4)))
    page.plot(*p.T,color=tail or navy,lw=2.4 if tail else 3.4,
              ls=(0,(1,1.08)) if tail else '-',solid_capstyle='round')

def clock(x,y,r):
    page.add_patch(Circle((x,y),r,ec='black',fc='white',lw=r*.043))
    for t in np.arange(12)*np.pi/6:
        dx,dy=np.cos(t),np.sin(t)
        page.plot([x+.79*r*dx,x+.94*r*dx],[y+.79*r*dy,y+.94*r*dy],lw=r*.046,color='black')
    for u,v in [(.35,-.56),(0,.68)]:
        page.arrow(x,y,r*u,r*v,width=r*.15,head_width=.36*r,head_length=.28*r,color='k',length_includes_head=True,lw=0)

def loop(x,y):
    page.add_patch(Ellipse((x,y),52,25,angle=-45,ec=red,fc='none',lw=3.3,zorder=1))
def dots(x,y,u,v):
    for xx,yy,c in [(x,y,cyan),(u,v,orange)]:
        page.add_patch(Circle((xx,yy),20.5,fc=c,zorder=4))
def tails(x,y,u,v,flip=False):
    path([(x+(-1 if flip else 1)*dx,y+(dy-35 if flip and dx else dy)) for dx,dy in ([(0,0),(40,44),(56,52),(95,55),(65,28),(47,24),(91,-3)] if flip else [(0,0),(40,24),(56,35),(41,41),(-2,35),(25,74),(83,50)])],cyan)
    path([(u+dx,v+dy) for dx,dy in [(0,0),(63,0),(100,-53),(74,-75),(37,-63),(96,-44),(65,-29),(133,-34)]],orange)

def separated(x,y):
    path([(x+dx,y+dy) for dx,dy in [(0,0),(-35,-8),(-84,-34),(-98,-61),(-112,-95),(-89,-117),(-48,-107),(-29,-123),(-48,-165),(-64,-217),(-48,-248),(-22,-252),(0,-241),(-3,-221),(18,-194),(66,-164),(108,-134),(85,-83),(107,-61),(145,-78)]])
    tails(x,y,x+145,y-78)
    dots(x,y,x+145,y-78)
def joined(x,y):
    path([(x+dx,y+dy) for dx,dy in [(0,0),(-40,-44),(-80,-63),(-99,-119),(-71,-140),(-44,-132),(-29,-170),(-22,-194),(37,-239),(73,-233),(89,-210),(81,-142),(55,-153),(23,-136),(6,-106),(18,-78),(46,-86),(78,-54),(70,-23),(50,-7)]])
    tails(x,y,x+50,y-7,True)
    dots(x,y,x+50,y-7)
def compact(x,y):
    loop(x,y-50) if x<1000 else loop(x-100,y+12)
    path([(x+dx,y+dy) for dx,dy in [(0,0),(-7,-41),(-45,-46),(-107,-51),(-123,-111),(-128,-146),(-107,-163),(-171,-226),(-159,-253),(-128,-267),(-83,-262),(-47,-230),(-52,-207),(-34,-184),(12,-180),(11,-147),(-3,-100),(10,-68),(6,-33),(47,-26)]])
    dots(x,y,x+47,y-26)
label(170,1306,'两点如何相遇',52,True,align='left')
label(1554,1306,'两点如何分离',52,True,align='left')
for x in [1135,2457]:
    label(x,1335,'模拟轨迹',43)
for x,y,s in [(397,1414,'环形收缩'),(1700,1414,'随机游走'),(380,1877,'随机游走'),(1700,1877,'随机游走')]:
    label(x,y,s,43,True)
for i,y in enumerate([1574,2075]):
    label(35,y,'(%d)'%(i+1),51,True)
loop(198,1556)
path([(211,1730),(193,1684),(245,1676),(265,1697),(301,1699),(306,1637),(276,1605),(235,1598),(219,1569),(141,1544),(121,1507),(130,1478),(162,1482),(184,1513),(201,1557),(230,1502),(229,1464),(267,1481),(321,1533),(352,1536),(373,1507)])
dots(211,1730,373,1507)
compact(708,1715)
compact(1546,1719)
tails(1546,1719,1593,1693)
separated(1889,1715)
separated(239,2174)
joined(669,2188)
joined(1507,2188)
separated(1889,2189)
for x,y,r,ay in [(453,1554,23,1598),(514,2040,39,2115),(1716,1533,39,1601),(1698,2039,39,2110)]:
    clock(x,y,r)
    arrow(x-r*.95-6,ay,x-r*.95+76,ay,sky)
for y in [1675,2149]:
    arrow(1922,y,1869,y+11,ink)
    arrow(1994,y+5,2058,y-2,ink)
for x,y in [(198,2145),(633,2232)]:
    arrow(x,y,x+64,y-8,ink)
    arrow(x+226-(106 if x>300 else 0),y-18,x+173-(106 if x>300 else 0),y-6,ink)

def trace(x,y,w,h,start,knots,lo,hi):
    a=frame(x,y,w,h,(start,start+800),(0,30),[start+lo,start+lo+500],range(0,31,5),True)
    label(x-91,y+h/2,'两点间距',40,angle=90)
    if y>1800:
        label(x+w/2,y+h+97,'时间',39)
    t=np.arange(801)
    avg=np.interp(t,*np.array(knots).T)
    noise=np.convolve(rng.normal(size=t.size),[.43,.62,.55,.34,.21],'same')
    a.plot(t+start,np.maximum(0,avg+noise*np.where(avg<1,.16,hi)),lw=.77,color=ink)

trace(968,1413,361,358,4500,[(0,14),(45,17),(70,26),(85,9),(135,21),(150,18),(175,25),(205,15),(233,10),(270,16),(305,11),(346,17),(370,14),(417,24),(452,12),(490,15),(525,22),(550,.5),(800,.5)],0,1.7)
trace(968,1885,341,379,2500,[(0,19),(54,24),(90,18),(137,23),(178,21),(241,10),(300,13),(325,11),(362,19),(400,14),(413,6),(462,4),(478,7),(500,.45),(800,.45)],0,1.8)
trace(2288,1413,361,358,7700,[(0,.5),(300,.5),(310,6),(335,4),(373,9),(389,5),(450,18),(495,19),(516,16),(550,6),(574,16),(625,25),(642,17),(688,22),(705,17),(720,22),(735,13),(765,15),(790,25),(800,19)],300,2)
trace(2288,1885,361,357,5700,[(0,.5),(300,.5),(312,9),(350,3),(410,11),(490,7),(535,14),(585,18),(605,15),(686,23),(720,15),(755,22),(800,14)],300,1.2)

# 断轴前后分段生成平均轨迹。
for i,x in enumerate([332,1724]):
    label(x+315,2431,['(1) 环形收缩 → 随机游走','(2) 随机游走 → 随机游走'][i],52,True)
    a=frame(x,2532,695,352,(0,695),(0,16),[0,228,467,695],range(0,17,4),True)
    a.set_xticklabels([2500,3000,6000,6500] if i else [4500,5000,8000,8500])
    label(x-111,2707,'两点间距',51,angle=90)
    label(x+347,2980,'时间',49)
    t=np.arange(696)
    split=228 if i else 251
    z=np.maximum(0,1-t/split)
    approach=12.5*z**.24 if i else 14.9*np.minimum(1,z*20)**.7
    release=(10.8 if i else 12.8)*(1-np.exp(-np.maximum(0,t-467)/(86 if i else 55)))**.35
    noise=np.convolve(rng.normal(size=t.size),np.ones(15)/11,'same')+rng.normal(0,.21,t.size)
    y=np.where((t>=split)&(t<=467),.45+.05*noise,approach+release+noise)
    for lo,hi in [(0,342),(355,696)]:
        a.plot(t[lo:hi],y[lo:hi],color=ink,lw=1.55)
    a.plot([340,356],[0,0],lw=2,color='white',clip_on=False)
    for j in [340,352]:
        a.plot([j-5,j+5],[-.51,.51],lw=1.45,color='k',clip_on=False)
    for k,c in [(split,sky),(467,orange)]:
        arrow(x+k,2485,x+k,2551,c)
for y,s,c in [(2599,'相遇',sky),(2689,'分离',orange)]:
    arrow(1170,y-33,1170,y+33,c)
    label(1205,y,s,50,True,c=c,align='left')

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.018,facecolor="#FFFFFF")
plt.close(fig)


