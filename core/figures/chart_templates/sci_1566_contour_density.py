# -*- coding: utf-8 -*-
"""参考图近似读数，仅用于复刻版式。"""
import os,sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
for root in (Path(__file__).resolve().parents[2]/'nma_runtime',Path(__file__).resolve().parents[3]):
    if (root/'core/figures/plot_utils.py').exists():
        sys.path.insert(0,str(root))
        break
from core.figures.plot_utils import get_palette
plt.rcParams.update({'font.sans-serif':['Microsoft YaHei','SimHei','DejaVu Sans'],'axes.unicode_minus':False,'svg.fonttype':'none','font.size':10,'axes.linewidth':.9})
rng=np.random.default_rng(45)
theme=bool(os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'))
C=['#5b5b5b', '#ff3000', '#ffc754', '#ff9c00', '#88d6e8', '#bc70d7']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(660, 437)
fig=plt.figure(figsize=(W/100,H/100),facecolor='white')
def axes(x,y,w,h):
    a=fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    a.spines[['top','right']].set_visible(False)
    return a
def txt(x,y,s,size=10,**kw):
    fig.text(x/W,1-y/H,s,fontsize=size,ha=kw.pop('ha','center'),va='center',**kw)
def panel(x,y,s,size=13):txt(x,y,s,size,weight='bold')
def line(x,y,u,v,lw=.8):
    fig.add_artist(plt.Line2D([x/W,u/W],[1-y/H,1-v/H],transform=fig.transFigure,lw=lw,color='k'))

panel(6,6,'A',9);panel(397,6,'B',9);panel(6,211,'C',9)
for i,x in enumerate([43,162,280]):
    a=axes(x,40,105,105)
    a.spines[['right','top']].set_visible(True)
    a.set(xlim=(0,1),ylim=(0,1))
    a.set_xticks(np.arange(.1,1,.1),['']*9)
    a.set_yticks(np.arange(0,1.1,.2),['0','50K','100K','150K','200K','250K'] if not i else ['']*6)
    a.tick_params(labelsize=5,length=3)
    txt(x+52,29,['基础样本','处理组甲','处理组乙'][i],6.2)
    X,Y=np.mgrid[0:1:110j,0:1:110j]
    z=0
    for u,v,s,t in ([(.29,.36,.035,.095),(.33,.51,.035,.12)] if not i else [(.47,.47,.12,.11),(.69,.47,.12,.12),(.83,.48,.065,.11)]):
        z=z+np.exp(-.5*(((X-u)/s)**2+((Y-v)/t)**2))
        a.scatter(rng.normal(u,s,1600),rng.normal(v,t,1600),s=.21,c=C[0],alpha=.19,lw=0)
    a.contour(X,Y,z,levels=14,colors=C[0],linewidths=.27)
    a.add_patch(Rectangle((.45,.12),.53,.72,fill=False,lw=.6))
    a.text(.97,.91,['0.31','88.3','89.9'][i],ha='right',fontsize=6)
line(14,166,383,166);line(14,166,14,38);txt(7,102,'散射强度',6,rotation=90);txt(46,175,'通道一',6)
a=axes(454,32,204,123)
a.set_yscale('log');a.set_ylim(1e-6,1e1);a.set_xlim(-.7,5.7)
a.set_yticks(10.**np.arange(-6,2));a.tick_params(labelsize=6,length=3)
a.set_ylabel('归一化信号强度',fontsize=6)
a.set_xticks(range(6),['基准','条件一','条件二','联合组','条件三','对照组'],rotation=48)
a.set_title('外部样本中的信号强度',fontsize=7)
a.axhline(.0025,c='k',ls=':',lw=1)
for j,(m,s,n) in enumerate([(-4.45,.57,24),(-4.25,.42,18),(-4.2,.86,14),(-2.1,1.48,18),(-4.5,.07,4),(-3.2,1.6,22)]):
    v=10**np.clip(rng.normal(m,s,n),-5.7,.8)
    a.scatter(j+rng.uniform(-.27,.27,n),v,c=C[j],s=13,ec='k',lw=.65)
    a.errorbar(j,v.mean(),yerr=[[v.mean()*.09],[v.std()*.45]],fmt='_',c='k',ms=14,lw=.6,capsize=4)
for i,x in enumerate([51,251,451]):
    a=axes(x,272,143,144)
    h=[.8,.8,.6][i]
    a.set(xlim=(0,2),ylim=(0,h))
    a.set_yticks(np.arange(0,h+.05,.2))
    a.set_xticks([.45,1.55],['类型甲','类型乙'])
    a.tick_params(labelsize=7)
    a.set_ylabel('归一化吸收值 (450 nm)',fontsize=6.5)
    txt(x+71,227,'目标信号 '+str(i+1),8)
    for j in range(2):
        u=.45+j*1.1
        top=1.05 if not i else .96
        a.plot([u-.2,u-.2,u+.2,u+.2],np.array([.29 if not j else .2,top,top,[[.98,.42],[.88,.6],[.87,.76]][i][j]])*h,c='k',lw=.8,clip_on=False)
        txt(x+u*71.5,253 if not i else 257,[['<0.0001','0.0365'],['<0.0001','0.0046'],['<0.0001','<0.0001']][i][j],7)
        for k in range(2):
            count=[10,9,2][i] if not k else [13,14,3][i]
            v=rng.normal([[.08,.065],[.05,.10],[.05,.065]][i][j] if not k else [[.39,.18],[.32,.28],[.41,.42]][i][j],.032 if not k else [[.14,.07],[.13,.058],[.04,.07]][i][j],count)
            v=np.clip(v,.026,h*.91)
            if k and i<2 and not j:v[0]=.70
            xx=u+[-.19,.19][k]
            a.errorbar(xx,v.mean(),yerr=v.std(),fmt='_',ms=12,color='k',lw=.6,capsize=4)
            a.scatter(xx+rng.uniform(-.126,.126,count),v,c=['white',C[0]][k],ec='k',lw=.65,s=17,zorder=5)
for j,l in enumerate(['对照组','标准组']):
    txt(596,280+22*j,['○','●'][j],8);txt(620,280+22*j,l,7)

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
