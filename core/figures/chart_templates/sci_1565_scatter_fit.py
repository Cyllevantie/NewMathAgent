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
C=['#4e6685', '#9c6039']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(660, 422)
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

for i,x in enumerate([94,393]):
    a=axes(x,61,226,225)
    a.spines[['top','right']].set_visible(True)
    a.set(xlim=(0,226),ylim=(225,0))
    a.set_title(['区域甲','区域乙'][i],fontsize=16)
    a.set_xticks([5,77,150,222] if not i else [2,75,148,220],['−2.0','−0.7','0.5','1.8'] if not i else ['−1.7','−0.8','0.2','1.1'])
    a.set_yticks([0,75,150,225] if not i else [3,58,112,167,221],['2.8','0.8','−1.1','−3.0'] if not i else ['1.5','0.8','0.1','−0.7','−1.4'])
    a.tick_params(labelsize=14,pad=7,length=6)
    a.set_xlabel('残差的空间\n异质性',fontsize=18,labelpad=7)
    a.plot([10,217],[12,190 if not i else 181],ls=(0,(4,3)),color='.65',lw=1.5)
    if i:
        u=[10,20,61,97,137,140,169,184,187,188,203,215]
        v=[13,40,46,117,33,112,130,148,154,199,191,214]
    else:
        u=np.clip(rng.normal(116,37,96),9,200)
        v=0.9*u+2+rng.normal(0,10,96)
        u=np.r_[u,10,19,30,104,130,138,155,200,216]
        v=np.r_[v,28,32,33,24,153,91,106,201,214]
    a.scatter(u,v,s=56,c=C[i],edgecolors='white',alpha=.89,lw=.85)
    a.text(6,215,('斜率 = −1.27\n$R^2 = 0.89$','斜率 = −0.89\n$R^2 = 0.78$')[i],fontsize=14)

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
