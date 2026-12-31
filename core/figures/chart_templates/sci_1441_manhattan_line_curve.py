# -*- coding: utf-8 -*-
"""四面板关联分布。数值按示意图估读，散点为确定性模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.path import Path as Curve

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

def colors():
    base = ["#a69b00","#d21c24","#b55100","#ff9f00","#af7bb8","#14934a","#0069d7"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.93,7))
    return base

c = colors()
rng = np.random.default_rng(8989)
fig = plt.figure(figsize=(10,5.5))
ax = fig.add_axes([0,0,1,1], xlim=(0,800), ylim=(440,0))
ax.set_axis_off()

def t(x,y,s,size=7,col='black',bold=False,ha='center',rot=0):
    ax.text(x,y,s,fontsize=.9*size,ha=ha,va='center',color=col,rotation=rot,
            weight='bold' if bold else 'normal',zorder=12,linespacing=1.02)

def line(x,y,u,v,col='black',w=.55,ls='-',z=3):
    ax.plot([x,u],[y,v],color=col,lw=w,ls=ls,zorder=z,solid_capstyle='butt')

def rect(x,y,w,h,fc='none',ec='black',lw=.55,z=2,alpha=1):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec,lw=lw,zorder=z,alpha=alpha))

def arrow(x,y,u,v,col,w=.65):
    ax.annotate('',(u,v),(x,y),arrowprops=dict(arrowstyle='-|>',lw=w,color=col,
                mutation_scale=5,shrinkA=0,shrinkB=0),zorder=10)

for x,y,l in [(9,16,'A'),(9,105,'B'),(262,105,'C'),(9,253,'D')]:
    t(x,y,l,18,bold=True,ha='left')

groups=[9,11,10,13,2]
# A 两类观测值及区间
vals=[
[[.24,.035,.035,.043,.05,.52],[.32,.031,.022,.038,.03,.28]],
[[.23,.046,.043,.036,.06,.42],[.18,.038,.035,.037,.037,.23]],
[[.63,.039,.037,.12,.054,.65],[.12,.029,.033,.116,.028,.19]],
[[.23,.027,.032,.11,.049,.36],[.055,.027,.034,.094,.026,.15]],
[[.20,.038,.031,.095,.04,.22],[.25,.022,.018,.089,.032,.15]]]
for j,left in enumerate([46,196.5,347,497.5,647.5]):
    rect(left,21,143,50)
    t(left+2,15,'组'+str(groups[j]),9,bold=True,ha='left')
    for i,lab in enumerate(['-1.0','-0.6','-0.2','0.2','0.6','1.0']):
        x=left+9+25*i
        if i: line(x-12.5,21,x-12.5,71,'#767676',.46)
        line(x,71,x,73)
        t(x,77,lab,7.3)
        for k in range(2):
            v=vals[j][k][i]
            err=([.06,.055,.15,.10,.09][j] if i==0 else
                 [.135,.08,.075,.072,.06][j] if i==5 else .026)
            ax.errorbar(x-3+6*k,65-54*v,yerr=54*err,fmt='so'[k],ms=3.5,
                        color=c[j],alpha=1-.5*k,capsize=2.5,lw=.85,capthick=.8,zorder=5)
for y,lab in [(38,'0.5'),(65,'0')]:
    line(43,y,46,y)
    t(41,y,lab,7,ha='right')
t(22,50,'有效信号\n占比',8,bold=True,rot=90)
rect(85,23,67,18,'white',z=6)
for k,s in enumerate(['变动信号','稳定信号']):
    ax.scatter(90,28+8*k,s=18,marker='so'[k],c=[c[0]],alpha=1-.5*k,zorder=8)
    t(96,28+8*k,s,6.4,bold=True,ha='left')
t(409,85,'信号反转相关系数',9,bold=True)

# B 对数坐标下的五条经验曲线
rect(46,107,198,109)
for y,lab in [(107,'$10^1$'),(171,'$10^0$')]:
    t(42,y,lab,8,ha='right')
    line(43,y,46,y)
line(46,171,244,171,'#777777',.65)
for i in range(9):
    x=54+22.8*i
    line(x,216,x,218)
    t(x,223,['-1.0','-0.75','-0.50','-0.25','0','0.25','0.50','0.75','1.0'][i],7.5)
t(145,233,'信号反转相关系数',9,bold=True)
t(23,161,'变化率比值',8.5,bold=True,rot=90)
paths=[
[182,198,196,198,197,198,199,201,202,203,202,202,192,178,174,174,173,170,170,172,168,164,196],
[182,185,188,189,191,192,194,195,198,201,200,201,199,197,193,188,183,180,176,170,167,165,160],
[112,152,148,165,172,170,170,172,177,184,188,192,200,199,196,195,191,187,185,176,171,162,120],
[169,166,177,181,179,186,187,191,193,193,196,205,198,196,193,188,184,181,179,176,169,165,166],
[185,204,201,206,205,208,207,209,210,208,210,210,203,201,201,200,199,195,191,188,188,185,174]]
for j,yy in enumerate(paths):
    x=np.linspace(56,235,166)
    y=np.interp(x,np.linspace(56,235,len(yy)),yy)
    y+=rng.normal(0,.55+1.4*(abs(x-145)/90)**3,len(x))
    if j==2: y[:5]=[112,121,130,141,157]
    if j==3: y[:5]=[169,166,161,155,150]
    ax.scatter(x,y,s=5.4,c=[c[j]],lw=0,zorder=6)
    rect(196,115+j*7.8,7,6,c[j],'none',z=7)
    t(208,118+j*7.8,'组'+str(groups[j]),7.1,bold=True,ha='left')
arrow(152,171,152,146,'#303030')
t(136,160,'正向偏移\n超额部分',6.2)
# C 用简化的传感结构示意图标识四组观测
def outline(x,y,segments,col,w=.65,fill='none'):
    verts=np.asarray(segments).reshape(-1,2)+[x,y]
    ax.add_patch(PathPatch(Curve(verts,[1]+[4]*(len(verts)-1)),edgecolor=col,facecolor=fill,lw=w))
g=c[5]
for i,(x,lab) in enumerate([(317,'光信号感知'),(462,'机械信号感知'),(581,'化学信号感知'),(718,'信号处理系统')]):
    t(x,109,lab,9,bold=True)
for d in (0,2.6):
    outline(307,136,[-22,4,-16,3,-21,-18+d,0,-19+d,10,-19+d,20-d,-9,20-d,0,
      20-d,9,12,21-d,0,21-d,-16,20-d,-12,4,-22,10-d],g)
ax.scatter(320,136,c=[g],s=52,alpha=.84)
for i in range(2):
    a=424+i*134
    outline(a,117,[0,0,10,0,18,2,35,17,48,28,22,31,12,32,6,33,7,37,0,41],'#131313',1)
    outline(a,117,[14,17,13,37,30,28,36,25],g)
    line(a+2,128,a+14,129,g,.65,':')
ax.scatter(451,134,s=26,c=['white'],edgecolors='black',lw=.8)
ax.scatter(451,134,s=4,c=['black'])
for k in range(3):
    outline(488,135,[7-k,-2,2,-13+k*6,-19+k*4,10-k*3,0,8-k*2],g)
outline(488,135,[-4,12,-45,12,1,-37,14,-10,19,1,16,17,6,21,-3,24,-5,18,0,12],g)
outline(494,152,[0,0,3,-16,20,-21,4,-1],g,fill=g)
outline(566,125,[0,0,4,7,9,0,13,7,3,6,0,6,0,0],g)
for k in range(2):
    outline(690,134+3*k,[0,0,22,1,6,-11,22,-5,43,1,25,-10,39,-5,43,4,70,1,72,6],g)
    outline(704+k*13,131,[0,0,-3,7,9,8,14,8],g)
for x,values in zip([297,424,557.5,690.5],[[.058,-.03,.198,.029,.034],[.005,.001,.002,.1,.071],[.155,.002,.015,-.029,0],[-.011,-.004,-.019,.02,.198]]):
    line(x,162,x,217)
    line(x,217,x+81,217)
    for i,v in enumerate(values):
        if not v: continue
        rect(x+min(0,v*402),164+i*10.5,abs(v*402),9,c[i],'none')
    for i in range(3):
        line(x+40.5*i,217,x+40.5*i,219)
        t(x+40.5*i,223,f'{i/10:.1f}',7.6)
for x,y,s in [(369,190,'***'),(459,200,'*'),(765,211,'*')]:
    t(x,y,s,7,'white',True)
t(531,233,'观测值 − 期望值（指标占比）',9,bold=True)

# D 分区散点，纵轴为反转相关评分
edges=[46,196,349.5,492,630.5,790.5]
rect(46,268.5,744.5,150)
for x in edges[1:-1]: line(x,268.5,x,418.5,w=.95)
for y in [288,337]:
    line(46,y,790,y,'#717171',.55,'--')
for y,s in [(418,'0'),(309,'300')]:
    t(43,y,s,8,ha='right')
t(15,351,'信号反转相关系数\n（对数评分）',9,bold=True,rot=90)
t(89,251,'感知\n系统',8,g,True,ha='right')
line(92,252.5,759,252.5,g,.55)
ax.scatter(92,252.5,s=10,c=[g],lw=0)
ranges=[(92,167),(223,318),(396,473),(533,617),(672,771)]
for j,((a,b),left,right) in enumerate(zip(ranges,edges,edges[1:])):
    t((a+b)/2,428,'组'+str(groups[j]),9,bold=True)
    rect(a,269,b-a,149,c[j],'none',alpha=.054)
    x=rng.uniform(left+1,right-1,950)
    y=417-rng.exponential(7.5,len(x))
    ax.scatter(x,y,s=2.8,c=['#737373'],ec='#333333',lw=.25,zorder=4)
    x=rng.uniform(a,b,510 if j else 165)
    y=417-np.clip(rng.exponential(45,len(x)),0,129)
    ax.scatter(x,y,s=3.9,c=['#969696'],ec='#404040',lw=.23,zorder=4)
    x=rng.uniform(a,b,84 if j else 32)
    y=288+np.maximum(0,rng.uniform(-15,50,len(x)))
    ax.scatter(x,y,s=4.6,fc='white',ec='#282828',lw=.48,zorder=6)
    xs=np.arange(left+1,right-.5,.23)
    inside=(xs>=a)&(xs<=b)
    h=np.interp(xs,np.linspace(a,b,11),[
        [20,17,14,10,9,11,14,18,20,16,24],
        [15,7,9,11,13,14,9,11,9,6,6],
        [10,11,12,7,10,14,11,13,6,9,6],
        [9,12,11,10,9,10,11,10,9,16,8],
        [9,10,12,11,9,12,12,15,13,11,9]][j])
    h=np.where(inside,h,2.1)
    for p in [[97,152,165],[225,266,298,315],[406,443,459],[544,588,607],[701,738,754]][j]:
        h+=np.exp(-((xs-p)/1.15)**2)*rng.uniform(4,13) if j in (0,3,4) else np.exp(-((xs-p)/1.15)**2)*rng.uniform(6,24)
    for k in range(3):
        ax.scatter(xs,417.5-h*rng.uniform(.08,1.21,len(xs)),s=5,c=[c[j]],ec='black',lw=.19,zorder=5)
    ax.plot(xs,417.5-h*.49,color='black',lw=.65,zorder=7)
    for xx in rng.uniform(a,b,[12,17,19,18,12][j]):
        yy=rng.choice([288,288,288,rng.uniform(291,336)])
        line(xx,252.5,xx,yy,g,.48,z=5)
        ax.scatter(xx,yy,s=5,fc='white',ec=g,lw=.65,zorder=8)
# 方向标识和分组注记
for idx,(x,y,u,v,k) in enumerate([
    (110,299,117,288,6),(151,299,136,289,1),(158,321,135,305,1),(248,295,254,288,1),
    (219,331,227,320,5),(314,313,303,302,5),(335,303,313,290,5),(384,298,400,289,5),
    (382,309,395,299,5),(430,312,436,298,5),(447,321,454,288,5),(478,349,463,338,5),
    (482,294,468,288,5),(532,295,547,289,5),(531,316,565,317,6),(620,298,612,288,5),
    (733,312,739,302,5),(772,299,760,288,1)]):
    arrow(x,y,u,v,c[k])
    t(x,y,'项%02d'%(idx+1),6.1,c[k],True,ha='right' if x<u else 'left')
rect(50,292,43,29,'white',z=9)
t(71,297,'信号类型',6.1,bold=True)
for i,s in enumerate(['常规信号','特殊信号']):
    ax.scatter(55,306+8*i,s=5,fc=['#777777','white'][i],ec='black',lw=.4,zorder=10)
    t(61,306+8*i,s,5.8,ha='left')
rect(50,323,43,59,'white',z=9)
t(54,328,'指标分类',6.2,bold=True,ha='left')
for i,(s,k) in enumerate(zip(['感知系统','传递单元','通路组件','偏移单元'],[5,5,6,1])):
    y=336+12*i
    arrow(53,y,61,y,c[k])
    t(64,y,s,5.9,ha='left')
t(64,399,'滑动\n均值',6.5,c[0],True)
arrow(77,396,89,396,c[0],1.25)

out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)


