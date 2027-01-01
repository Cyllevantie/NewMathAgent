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
C=['#efbd00', '#388dcc', '#cc5752']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(727, 722)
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

a=axes(131,81,555,477)
a.set(xlim=(131,686),ylim=(0,80),yticks=range(0,81,20))
a.tick_params(labelsize=16,pad=9,length=6)
a.set_ylabel('每个样本的特征变化数 (nt)',fontsize=18,labelpad=12)
centers=[166,223,280,351,408,465,535,592,649]
a.set_xticks(centers,['静息','区Ⅰ','区Ⅱ']*3)
tails=[[2.6,10.5],[18,19,19,20,23,23,24,25,27,27,28,34,36,36,39,40,41,43,44,46,49,51,53,54],[16,17,18,22,23,25,31,38,38,38,40,41,41,44,44,46,47,48,51,53],[6.5],[17,18,21,22,25,28,30,40,43,45,46,48,71],[23,24,25,26,26,28,29,30,32,33,35,36,37,39,41,44,46,48,49,50,52,69,71],[],[10,12,15,19,21,29,33,45],[6,7,8]]
for i,x in enumerate(centers):
    v=rng.gamma(1.0,[.32,5,7,.24,6,11,.2,3,2][i],[22,100,84,23,76,74,2,80,24][i])
    v=np.r_[v[v<[1,17,16,1,17,23,1,10,6][i]],tails[i]]
    jitter=rng.choice([-13,0,13],len(v))+rng.uniform(-1.3,1.3,len(v))
    a.scatter(x+jitter,v,s=116,color=C[i%3],alpha=.84,edgecolors='#252525',linewidths=.5,clip_on=False)
    a.hlines([.6,6,16,.7,4,20,.65,3,2.5][i],x-18,x+18,lw=2,color='black')
for x,l in zip([222,408,593],['标准组','变异组','对照组']):
    line(x-66,612,x+66,612)
    txt(x,653,l+'\n响应样本',18)
for x,u,y,p in [(283,641,85,'0.0033'),(287,458,114,'0.57'),(474,641,114,'0.0033')]:
    line(x,y,u,y)
    txt((x+u)/2,y-16,'$P = '+p+'$',16)
panel(51,49,'e',26)

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
