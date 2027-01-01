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
C=['#d90077', '#228b45', '#c8c8c8', '#0000b5', '#baba00']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(633, 383)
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

for i,x in enumerate([108,381]):
    a=axes(x,125,183,139)
    a.set(xlim=(0,110),ylim=(0,.86),yticks=[0,.4,.8])
    a.set_xticks(range(0,101,20),['0','20','40','60','80','100'],rotation=48,ha='center')
    a.tick_params(labelsize=15,width=1.6)
    a.spines[['left','bottom']].set_linewidth(1.6)
    a.set_ylabel('偏差得分',fontsize=16)
    a.set_xlabel('匹配得分 (%)',fontsize=16)
    txt(x+94,88,['四单元组','参考组'][i],17)
    txt(x+94,115,'$n = '+['208','125'][i]+'$',16)
    u=np.r_[rng.uniform(1,109,185),rng.normal(108,1,12),rng.uniform(0,4,11)] if i==0 else np.r_[rng.uniform(14,97,123),106,1]
    v=.705-.0074*np.abs(u-54)+rng.normal(0,.026,len(u))
    if i:v[-2:]=[.23,.47]
    else:v[-4:]=[.26,.33,.45,.39];v[185:187]=[.48,.51]
    a.scatter(u,v,s=24,edgecolors='k',c=[C[2] if z<4 else C[1] if z>105 else C[0] for z in u],clip_on=False)
    for k in range(3):
        a.scatter(7+31*k,.106,s=25,c=C[[2,0,1][k]],ec='k')
        a.text(11+31*k,.106,['前期','中期','后期'][k],fontsize=12,va='center')
for j,l in enumerate(['已匹配','未匹配']):
    fig.add_artist(Rectangle((.29+j*.25,.85),.027,.045,color=C[3+j]))
    txt(245+159*j,49,l,16)

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
