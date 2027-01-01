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
C=['#151515', '#008000']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(625, 389)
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

panel(45,46,'c',24)
a=axes(148,114,424,188)
a.set(xlim=(-.72,11.72),ylim=(0,106),yticks=[0,50,100])
a.set_xticks(range(12),['甲','乙']*6,rotation=45)
a.tick_params(labelsize=12,length=6)
a.set_ylabel('目标群体中\n双阳性样本占比 (%)',fontsize=14)
values=[[52,57,54],[51,85,84],[60,63,63],[78,79,79],[69,75,70],[90,92,91],[33,60,56],[63,86,84],[84,87,85],[84,85,84],[71,75,73]]
values.insert(8,[84,86,85])
for j,v in enumerate(values):
    c=C[j%2]
    a.bar(j,np.mean(v),.50,fc='white',ec=c,lw=1.4,yerr=np.std(v)/np.sqrt(3),error_kw=dict(ecolor=c,lw=1,capsize=5))
    a.scatter(j+np.array([-.15,-.03,.15]),v,c=c,s=60,zorder=5)
for k,(l,p,y) in enumerate(zip(['未添加','+ 条件一','+ 条件二','+ 条件三','+ 条件四','+ 条件五'],['0.022','','0.035','0.0008','','0.0001'],[133,0,122,137,0,134])):
    x=190+68.2*k
    txt(x-8,44+31*(k%2),l,13)
    line(x-39,57+31*(k%2),x+21,57+31*(k%2))
    if p:
        txt(x,y-10,'$P '+('<' if k==5 else '=')+p+'$',11)
        line(x-21,y,x+22,y);line(x-21,y,x-21,y+3);line(x+22,y,x+22,y+3)

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
