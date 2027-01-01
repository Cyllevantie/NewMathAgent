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
C=['#e94a35', '#4dbbd5', '#00a087']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(750, 932)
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
groups=[[[(0, 0), (30, 38), (0, 30)], [(88, 153), (0, 86), (-24, 0)], [(-62, -3), (0, 0), (0, 0)], [(0, 0), (-21, 0), (-9, -3)], [(-77, -6), (-6, -3), (3, 15)], [(-74, -12), (0, 6), (-9, 0)], [(-86, -12), (0, 0), (-9, 3)], [(-91, -9), (0, 6), (-6, 0)], [(-50, -21), (3, 18), (-21, 3)], [(0, 0), (3, 47), (0, 3)], [(-91, -3), (0, 0), (0, 0)], [(-53, -3), (0, 0), (3, 15)], [(-80, -18), (0, 103), (-15, 0)], [(-83, -3), (3, 12), (0, 3)], [(0, 0), (-18, 30), (0, 27)], [(-77, -3), (9, 24), (3, 9)], [(-56, -24), (0, 88), (-24, 0)], [(-94, -9), (-6, 18), (3, 15)], [(-15, -3), (24, 27), (0, 24)]], [[(56, 88), (30, 56), (0, 30)], [(109, 224), (-21, 106), (-18, -3)], [(0, 0), (0, 15), (0, 0)], [(3, 6), (-3, 0), (-12, -3)], [(-18, -3), (12, 24), (0, 12)], [(0, 0), (-15, 24), (-12, -3)], [(-47, -12), (0, 21), (-12, -3)], [(-44, -12), (-3, 27), (-9, -3)], [(32, 59), (0, 32), (-24, -3)], [(74, 77), (-3, 74), (0, 18)], [(-18, -6), (0, 21), (0, 0)], [(-50, -3), (18, 38), (0, 18)], [(0, 0), (-21, 142), (-18, -3)], [(-24, -3), (0, 32), (0, 0)], [(-24, -6), (-6, 27), (-3, 24)], [(-15, -3), (6, 41), (0, 6)], [(109, 112), (-21, 106), (-18, -3)], [(24, 41), (15, 24), (0, 15)], [(41, 56), (-3, 38), (0, 21)]], [[(80, 109), (3, 77), (0, 3)], [(124, 165), (0, 124), (-12, 0)], [(56, 77), (3, 53), (-18, -3)], [(35, 38), (0, 32), (-24, 0)], [(47, 71), (3, 47), (0, 0)], [(65, 112), (0, 65), (-27, 0)], [(62, 65), (3, 62), (-24, -3)], [(71, 77), (-24, 68), (-21, 0)], [(71, 112), (3, 68), (-32, -3)], [(106, 118), (47, 106), (0, 47)], [(65, 83), (-21, 65), (-18, -3)], [(53, 77), (21, 50), (3, 21)], [(206, 242), (0, 206), (-27, 0)], [(83, 97), (-18, 83), (-15, -3)], [(32, 68), (0, 32), (0, 0)], [(86, 109), (-12, 83), (-9, -3)], [(124, 133), (0, 124), (-12, 0)], [(47, 86), (3, 44), (0, 0)], [(56, 71), (0, 56), (0, 0)]], [[(65, 91), (-9, -3), (-3, 62)], [(88, 171), (0, 88), (-24, 0)], [(21, 35), (-15, -3), (3, 21)], [(3, 47), (-21, 0), (0, 0)], [(35, 59), (-18, -3), (3, 32)], [(3, 27), (-3, 0), (0, 3)], [(3, 27), (-6, -3), (0, 0)], [(6, 32), (-3, 0), (0, 6)], [(9, 44), (3, 9), (-12, -3)], [(47, 50), (-3, 44), (0, 0)], [(15, 32), (-9, -3), (3, 15)], [(21, 30), (0, 0), (3, 21)], [(91, 124), (0, 88), (-9, 0)], [(21, 44), (0, 0), (3, 21)], [(59, 103), (-30, 0), (0, 56)], [(32, 50), (0, 0), (3, 30)], [(88, 109), (0, 88), (-24, 0)], [(38, 100), (-18, -3), (3, 38)], [(47, 68), (-9, 0), (0, 44)]]]
countries='加拿大 中国 捷克 爱沙尼亚 法国 德国 希腊 意大利 日本 墨西哥 葡萄牙 南非 韩国 西班牙 瑞典 瑞士 中国台湾 英国 美国'.split()
for i,(base,g) in enumerate(zip([125,354,584,813],groups)):
    a=axes(50,base-109,700,150)
    a.spines.bottom.set_visible(False)
    a.set(ylim=(-120,320),xlim=(-.62,18.62),yticks=[-100,0,100,200,300])
    for j,bars in enumerate(g):
        for k,(lo,hi) in enumerate(bars):
            a.bar(j,hi-lo,.70,bottom=lo,color=C[k])
    a.axhline(0,color='black',ls=(0,(5,4)),lw=1.2)
    a.set_xticks(range(19),countries,rotation=45,ha='center',fontsize=8.0)
    a.set_ylabel('超额变化率 (%)',fontsize=10)
    a.tick_params(length=0,pad=6)
    panel(8,base-116,'ABCD'[i])
fig.legend([Rectangle((0,0),1,1,color=c) for c in C],['排放与气候','基准变化率','总体规模'],loc='lower center',ncol=3,frameon=False,fontsize=11,bbox_to_anchor=(.5,-.01))

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
