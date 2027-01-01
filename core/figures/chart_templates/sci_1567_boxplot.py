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
C=['#3a87ac', '#f39832', '#349779', '#004cd0', '#ffaf19', '#009300']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(660, 515)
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

panel(42,46,'b',20)
txt(42,284,'平均表达量',13,rotation=90)
data=[[[.72,1.04,1.32,1.66],[.48,.52,.83,1.25],[.05,.11,.18,.2]],[[1.06,1.83,2.28,2.88],[.71,.98,1.25,1.52],[.49,.62,.74,1.0]],[[2,2.24,2.55,2.76],[1.97,2.12,2.16,2.52],[.38,.46,.94,1.36,1.57,1.82]],[[.31,.46,.47,.96],[.08,.12,.18,.31],[0,.01,.02,.06]],[[.4,.45,.5,.89],[.16,.31,.48,.59],[0,.01,.02,.1]],[[.22,.25,.35,.48],[.2,.24,.33,.42],[0,.01,.02,.05]],[[.07,.43,.47,.5],[.05,.11,.14,.17],[0,0,.01,.02]],[[.35,.61,1.09,1.19],[.1,.14,.18,.33],[0,.01,.06,.23]]]
for i,g in enumerate(data):
    x=98+i%4*143;y=134+182*(i//4)
    a=axes(x,y,97,119)
    txt(x+48,y-18,'指标 '+str(i+1),12)
    b=a.boxplot(g,widths=.8,patch_artist=True,medianprops={'color':'.25'},boxprops={'lw':.7},whiskerprops={'lw':.7},capprops={'lw':.7},flierprops={'marker':'d','ms':4})
    for j,v in enumerate(g):
        b['boxes'][j].set_facecolor(C[j])
        a.scatter(rng.normal(j+1,.075,len(v)),v,c='k',s=20,zorder=4)
    a.set_xticks([1,2,3],['']*3)
    a.set_yticks([[0,1],[1,2,3],[1,2],[0,.5],[0,.5],[0,.2,.4],[0,.2,.4],[0,.5,1]][i])
    a.tick_params(labelsize=12)
for j,l in enumerate(['第一阶段','第二阶段','成熟阶段']):
    fig.add_artist(Rectangle(((98+j*165)/W,.072),.018,.03,fc=C[j+3],ec='k'))
    txt(164+j*165,470,l,13)

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
