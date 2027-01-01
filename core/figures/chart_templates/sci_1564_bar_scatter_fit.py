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
C=['#000000', '#838383', '#2549ff', '#ff351a']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(660, 567)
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

panel(43,43,'g',19)
a=axes(165,153,460,297)
a.set(xlim=(-.55,5.55),ylim=(0,125),yticks=range(0,126,25))
a.set_xticks(range(6),['亲本','1','7','9','8','9'],rotation=45)
a.set_ylabel('相对保留率（对照组的 %）',fontsize=14)
a.tick_params(labelsize=14,length=6)
for j,(v,l) in enumerate(zip([[100]*6,[100,94,97,96,94,103],[100,47,46,51,96,93],[100,5,6,5,79,94]],['溶剂对照','联合处理 第 2 天','联合处理 第 4 天','联合处理 第 7 天'])):
    x=201+j//2*212;y=54+j%2*41
    txt(x,y,'○',15,color=C[j],weight='bold')
    txt(x+16,y,l,14,ha='left')
    for k,m in enumerate(v):
        q=k+(j-1.5)*.22
        sd=[[.1]*6,[1.6,1.7,1.4,2,2,3],[2,5,4,2,6,5],[6,2,2,2,10,13]][j][k]
        a.bar(q,m,.19,fc='none',ec=C[j],lw=1.9,yerr=sd,capsize=4,error_kw=dict(ecolor=C[j],lw=1.1))
        a.scatter(rng.uniform(q-.065,q+.065,10),rng.normal(m,sd,10),s=42,ec=C[j],fc='none',lw=1.8,alpha=.54,clip_on=False)
for k,l in enumerate(['0.0237','< 0.0001','< 0.0001','0.0467','0.0307']):
    x=258+75*k;y=[193,186,186,184,184][k]
    txt(x+22,y-12,'$P '+('' if '<' in l else '=')+l+'$',9.3)
    for end in ([16] if k in (0,3) else [33,51] if k in (1,2) else [34]):
        line(x,y,x+end,y,2);line(x,y,x,y+7,2);line(x+end,y,x+end,y+7,2)
for x,y in [(258,152),(483,158)]:
    txt(x+25,y-12,'$P < 0.0001$',9.3)
    line(x,y,x+51,y,2);line(x,y,x,y+16,2);line(x+51,y,x+51,y+7,2)
    if x==258:line(x,y+8,x+33,y+8,2);line(x+33,y+8,x+33,y+16,2)
for x,u,l in [(253,437,'系统甲'),(472,598,'系统乙')]:
    line(x,499,u,499,2.5);txt((x+u)/2,520,l,14)

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
