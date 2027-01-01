# -*- coding: utf-8 -*-
"""分组信号比较。散点、区间及柱高均为示意估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, Ellipse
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

def colors():
    base = ['#656985','#60abd3','#f38b5e','#00bfff','#000000','#f42729','#bdbdbd','#9fce52','#eeb5b6','#81b2d2','#fbb55e','#41a2ad','#ac3233']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        p = list(get_palette('auto'))
        base = [p[i%len(p)] for i in range(len(base))]
    if os.getenv('NMA_FIG_CMAP'):
        base[3:9] = plt.get_cmap(os.environ['NMA_FIG_CMAP'])(np.linspace(.05,.95,6))
    return base

dark,blue,orange,*p = colors()
teal,red = p[-2:]
rng = np.random.default_rng(8675)
W,H=3333,1385
fig=plt.figure(figsize=(W/240,H/240),dpi=240)
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
ax.set_axis_off()
def txt(x,y,s,h=30,c='black',bold=False,rot=0,ha='center'):
    ax.text(x,y,s,ha=ha,va='center',fontsize=h*.3,color=c,weight='bold' if bold else 'normal',rotation=rot,zorder=8)
def line(x,y,c='black',w=2.7,**kwargs):
    ax.plot(x,y,color=c,lw=w*.3,solid_capstyle='butt',**kwargs)
def box(x,y,w,h,c,a=1):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec='none',alpha=a))
def poly(xy,c):
    ax.add_patch(Polygon(xy,fc=c,ec='none',zorder=3))
def dot(x,y,c):
    ax.scatter(x,y,s=5.7**2,c=[c],edgecolors='white',linewidths=.24,zorder=3)
for l,x,y in zip('ABCDEFGHI',[23,726,1399,2093,3128,726,1399,2093,3128],[25]*5+[746]*4):
    txt(x,y,l,60,bold=True)

# 左侧采集流程
gray='#515659'
for x,y,k,c,skirt in [(284,128,1,gray,False),(391,128,1,gray,True),(336,174,.65,red,False)]:
    ax.add_patch(Circle((x,y),13*k,color=c,lw=0))
    box(x-16*k,y+18*k,32*k,51*k,c)
    if skirt:
        poly([(x-25,210),(x,128),(x+25,210)],c)
    for sign in (-1,1):
        def stroke(xs,ys,w):
            ax.plot(x+sign*k*np.array(xs),y+k*np.array(ys),color=c,lw=w*.3*k,solid_capstyle='round',solid_joinstyle='round')
        stroke([6,17,22,22+4*skirt],[23,24,32,65-10*skirt],10)
        stroke([8,8],[64,122],13)
txt(335,294,'三单元全量信号采集（约 30 倍）',33,'#434343',True)
def wave(x,y,start=None,col=orange):
    t=np.linspace(0,332,500)
    for a in (-1,1):
        line(x+t,y+a*11*np.sin(t*.113+.65),'#bdbdbd',3)
    for i in np.arange(1,332,7):
        d=11*np.sin(i*.113+.65)
        line([x+i]*2,[y-d,y+d],'#bdbdbd',2)
    for i in start or []:
        q=np.linspace(i,i+14,30)
        for a in (-1,1):
            line(x+q,y+a*11*np.sin(q*.113+.65),col,3)
        for j in [i+3,i+11]:
            d=11*np.sin(j*.113+.65)
            line([x+j]*2,[y-d,y+d],col,2)
for i,y in enumerate([357,434,519]):
    txt(116,y,['单元 01','目标单元','单元 02'][i],31,red if i==1 else '#161616',True)
    wave(226,y,[46] if i==1 else [])
for x,y,b,m in [(638,140,603,371),(635,761,1224,993)]:
    line([x-20,x,x,x-20],[y,y,b,b],'#222222',6)
    line([x,x+19],[m,m],'#222222',6)
    poly([(x+15,m-15),(x+15,m+15),(x+44,m)],'#222222')
line([114,114],[552,661],'#222222',6)
poly([(100,656),(128,656),(114,685)],'#222222')
txt(105,767,'独立样本\n定向信号\n精细采集',31,'#191919',True)
txt(415,736,'指标 1   指标 2 … 指标 220',31,teal,True)
wave(235,774,[47,129,267],teal)
def signal(x,y,k,c):
    t=np.linspace(0,130,130)
    line(x+k*t,y+k*(8*np.sin(t*.087-1)*np.exp(-((t-30)/32)**2)+6*np.exp(-t/26)),c,2*k,alpha=.65)
    ax.add_patch(Ellipse((x+134*k,y),23*k,13*k,fc=c,ec='white',lw=.15))
    ax.add_patch(Ellipse((x+114*k,y),46*k,9*k,fc=c,alpha=.23))
for i in range(4):
    signal(67,890+i*36,1,red if i==1 else teal)
line([179]*2,[1018,1047],'gray',1.5,ls='--')
for i in range(16):
    signal(153,1054+i*10.3,.35,red if i in [4,8,12] else teal)
txt(83,1117,'深度\n约 1000 倍',23,bold=True)
for i,x in enumerate([290,374,508]):
    for a,b in [(786,858),(1023,1045)]:
        line([x,x],[a,b],'gray',1.5,ls=(0,(3,3)))
    box(x-27,858,54,165,'#eff4fa')
    box(x-27,1045,54,182,'#eff4fa')
    for j in range(4):
        u=x-18+rng.integers(-5,6)
        y=876+35*j+i*2
        for v in [y,y+20]:
            line([u,u+36],[v,v],'#04babb',3)
        for n in range(5):
            line([u+4+7*n]*2,[y,y+20],red if (i,j,n)==(0,1,2) else '#04babb',2)
    for j in range(16):
        box(x-13+rng.integers(-4,5),1055+10.2*j,26,5,red if j==[4,12,8][i] else teal)

# 双组散点，趋势线及区间
for i,(left,base,ticks,labels,title) in enumerate([
    (897,590,[0,50,100,150],None,'新增单点变化数'),
    (1598,590,[0,5,10,15],None,'新增区段变化数'),
    (897,1290,[0,3,6,9],['0e+00','3e−08','6e−08','9e−08'],'样本单点变化率'),
    (1598,1290,[0,5,10,15],['0.0e+00','5.0e−09','1.0e−08','1.5e−08'],'样本区段变化率')]):
    zero=base-[24.5,24.5,24.5,36][i]
    scale=[2.75,29.82,46.33,25.38][i]
    def X(v): return left+20+(v-20)*7.3
    def Y(v): return zero-v*scale
    line([left,left,left+442],[base-543,base,base])
    for j,t in enumerate(ticks):
        line([left-7,left],[Y(t)]*2)
        txt(left-13,Y(t),str(t) if labels is None else labels[j],37,ha='right')
    for t in [20,40,60]:
        line([X(t)]*2,[base,base+8])
        txt(X(t),base+26,str(t),38)
    txt(left+221,base+70,'参考周期',38)
    txt(left-[154,190,154,190][i],base-272,title,36,rot=90)
    for g,c in enumerate([dark if i<2 else orange,blue]):
        a,b,lo,mid,hi=[
            [(57,133,5,3,8),(59,152,9,6,27)],
            [(6.4,8.4,1.1,.58,2),(4.5,10.6,1.9,1.25,6)],
            [(1.6,7.8,.45,.24,.65),(1.5,8,.9,.4,.75)],
            [(.95,11.2,1.4,.75,1.95),(3.7,12.5,3.4,1.25,2.55)]][i][g]
        end=[65,65,75,75][i]
        def trend(t): return a+(t-20)*(b-a)/(end-20)
        n=[(165,36),(200,28),(110,20),(90,19)][i][g]
        x=np.rint(np.clip(rng.normal([(36,32),(36,30),(39,43),(40,45)][i][g],[5.7,6.7,6.2,7][i],n),23,55))
        y=trend(x)+rng.normal(0,[10,2.65,.72,1.75][i],n)
        if i==1: y=np.round(np.clip(y,1,12))
        if i==2: y=np.maximum(y,1.95)
        if i==3: y=np.clip(y-1.2,0,11)
        ext=[
          [[(61,116),(54,134),(56,109),(53,99),(40,62),(32,52),(52,121),(28,98)],[(21,49),(24,49),(23,87)]],
          [[(61,5),(56,7),(56,10),(54,11),(44,14),(35,14),(31,15),(23,1)],[(21,3),(31,0),(27,11)]],
          [[(23,3.4),(38,7.45),(42,6.8),(55,8.26),(59,7.9),(62,7.2)],[(65,6.1),(63,6.4),(69,7.25),(70,10.65),(68,9),(66,8.55),(55,7.25),(74,7.3),(64,5.45),(50,4.75)]],
          [[(30,0),(32,0),(35,0),(33,9.5),(42,16),(59,17.5),(64,19),(56,12.1),(49,11.5)],[(45,1.9),(45,5.1),(40,7.8),(37,16.4),(45,15.4),(65,16.8),(70,17.3),(74,16.1),(69,2),(65,5.8),(64,14.1),(59,14.2),(26,1.3),(74,10.8)]]][i][g]
        xx,yy=np.array(ext).T
        dot(X(np.r_[x,xx]),Y(np.r_[y,yy]),c)
        t=np.linspace(20,end,120)
        pivot=[36,36,41,46][i]
        d=mid+np.where(t<pivot,(lo-mid)*((t-pivot)/(20-pivot))**2,(hi-mid)*((t-pivot)/(end-pivot))**2)
        ax.fill_between(X(t),Y(trend(t)-d),Y(trend(t)+d),color=c,alpha=.24,lw=0,zorder=4)
        line(X(t),Y(trend(t)),c,5.6,zorder=5)
        if i in (0,2):
            lx,ly=(1110,409) if i==0 else (942,795)
            ly+=43*g
            box(lx-19,ly-19,38,38,c,.23)
            line([lx-17,lx+17],[ly]*2,c,5.5)
            dot(lx,ly,c)
            txt(lx+36,ly,'对照组' if g else ('三单元组' if i==0 else '目标组'),30,ha='left')

# 每组十六个类别的频数和两成分占比
counts=[
[137,164,29,75,101,95,35,60,95,121,48,70,101,92,29,131,
108,64,31,117,92,105,37,132,49,56,33,89,106,95,22,217,
406,274,808,278,285,207,742,328,226,226,570,232,257,241,508,233,
72,88,78,95,27,32,48,39,22,49,37,46,104,47,35,97,
496,156,461,448,159,124,268,181,167,108,154,181,198,151,165,259,
44,27,71,72,32,56,71,49,21,24,44,43,70,60,83,140],
[57,94,32,51,48,74,35,42,38,65,45,42,38,54,32,51,
76,45,25,53,46,85,35,75,36,51,21,63,55,78,25,101,
161,122,607,116,144,177,706,157,118,115,477,118,103,126,458,122,
27,45,29,27,5,24,33,19,18,18,13,10,22,16,24,33,
242,97,246,258,67,68,172,109,73,52,92,103,85,46,77,113,
19,17,47,23,19,35,50,34,17,19,30,23,34,39,37,39]]
for k,vals in enumerate(counts):
    y=590+k*700
    s=[.612,.702][k]
    line([2193]*2,[y-495,y])
    for t in range(0,801-200*k,200):
        line([2186,2193],[y-s*t]*2)
        txt(2180,y-s*t,str(t),29,ha='right')
    txt(2106,y-248,'变化计数',29,rot=90)
    txt(2635,y+66,['三单元组合变化','样本组合变化'][k],29)
    for j,c in enumerate(p[:6]):
        x=2194+147.4*j
        box(x,y-536,144.5,25,c)
        txt(x+72,y-551,['1>2','1>3','1>4','4>2','4>1','4>3'][j],26)
        for n,v in enumerate(vals[j*16:j*16+16]):
            box(x+1+n*9.1,y-s*v,7.3,s*v,c)
    line([3236]*2,[y-543,y])
    for t in np.arange(0,1.01,.25):
        line([3229,3236],[y-543*t]*2)
        txt(3224,y-543*t,f'{t:.2f}',28,ha='right')
    txt(3140,y-272,['三单元特征贡献率','样本特征贡献率'][k],28,rot=90)
    h=[79,61][k]
    for j,(top,height) in enumerate([(y-543,543-h),(y-h,h)]):
        box(3250,top,83,height,p[6+j])
        box(3257,top+height/2-14,69,28,'white',.91)
        txt(3291,top+height/2,['特征5','特征1'][j],21)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

