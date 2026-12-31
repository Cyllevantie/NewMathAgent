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
C=['#0096ff']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(750, 545)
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
intervals=[(0, 1, 6.0, 7.5, 16.5), (0, 2, 9.0, 14.5, 20.5), (0, 3, 6.0, 18.5, 20.0), (0, 4, 4.0, 11.2, 18.5), (0, 5, 7.0, 13.0, 18.5), (0, 6, -1.0, 10.5, 12.0), (0, 7, 15.0, 22.8, 30.5), (0, 8, 8.5, 14.5, 20.5), (0, 9, 9.0, 14.2, 19.5), (0, 10, 8.5, 19.0, 20.5), (0, 11, 9.5, 16.2, 23.0), (0, 13, -4.5, -2.2, 0.0), (0, 14, -4.5, -3.5, 3.0), (0, 15, 9.0, 14.5, 20.0), (0, 16, 9.5, 15.0, 20.5), (0, 17, -11.5, -7.8, -4.5), (0, 18, -26.5, -17.0, -7.5), (0, 19, 53.0, 64.8, 76.5), (0, 20, 6.5, 12.5, 19.0), (0, 21, 1.5, 9.0, 10.5), (0, 22, 1.5, 10.0, 18.5), (0, 23, -31.0, -12.2, 6.5), (0, 25, 6.0, 17.5, 19.0), (0, 26, 12.0, 19.0, 26.0), (0, 27, 5.0, 14.2, 23.5), (0, 28, -0.5, 8.8, 18.0), (0, 29, 8.5, 16.0, 23.5), (0, 30, -2.5, 5.2, 13.0), (0, 31, 5.0, 13.8, 23.0), (0, 32, 5.0, 11.8, 18.5), (0, 33, 8.0, 14.8, 21.5), (0, 34, 7.0, 15.8, 24.5), (0, 35, 12.0, 20.5, 29.0), (1, 1, 26.0, 45.5, 65.0), (1, 2, 16.0, 40.2, 64.5), (1, 3, 18.0, 41.5, 65.0), (1, 4, 11.5, 39.5, 67.5), (1, 5, 14.5, 39.8, 65.0), (1, 6, 1.5, 27.0, 52.5), (1, 7, 3.5, 28.2, 53.0), (1, 8, 20.0, 44.2, 68.5), (1, 9, 16.0, 43.0, 70.0), (1, 10, -9.5, 15.8, 41.0), (1, 11, 10.5, 40.8, 71.0), (1, 13, -19.0, 0.2, 19.5), (1, 14, -16.5, 2.5, 21.5), (1, 15, -67.0, -32.2, 2.5), (1, 16, 9.5, 43.0, 76.5), (1, 17, -34.5, -5.8, 23.0), (1, 18, -30.0, 0.0, 30.0), (1, 19, -8.5, 8.0, 24.5), (1, 20, 6.5, 30.5, 54.5), (1, 21, -21.0, -0.8, 19.5), (1, 22, -6.5, 21.0, 48.5), (1, 23, -20.0, 6.5, 33.0), (1, 25, -14.5, -1.5, 11.5), (1, 26, -31.5, -3.8, 24.5), (1, 27, -5.0, 20.0, 45.0), (1, 28, -44.0, -10.0, 24.0), (1, 29, -11.0, 5.2, 21.5), (1, 30, -18.0, 21.5, 61.0), (1, 31, -73.5, -22.2, 28.5), (1, 32, -39.0, -12.8, 13.5), (1, 33, -5.5, 16.8, 39.0), (1, 34, -2.0, 26.0, 54.0), (1, 35, -16.0, 30.2, 76.5), (2, 1, 5.0, 17.5, 30.0), (2, 2, -5.0, 18.0, 41.0), (2, 3, 40.5, 57.0, 73.5), (2, 4, -61.0, 0.8, 62.5), (2, 5, -14.0, 14.8, 43.5), (2, 6, 20.5, 48.5, 76.5), (2, 7, -3.0, 36.8, 76.5), (2, 8, 4.5, 32.2, 60.0), (2, 9, 4.0, 37.2, 70.5), (2, 10, 25.0, 50.8, 76.5), (2, 11, 66.5, 75.2, 76.5), (2, 13, -30.0, -12.5, 5.0), (2, 14, -32.5, -10.0, 12.5), (2, 15, -74.0, -52.8, -31.0), (2, 16, -5.5, 18.8, 43.0), (2, 17, -22.5, -3.8, 15.0), (2, 18, -16.0, 2.8, 21.5), (2, 19, -6.0, 10.8, 27.5), (2, 20, -21.0, -2.2, 16.5), (2, 21, -11.0, 2.5, 16.0), (2, 22, -11.5, 5.0, 21.5), (2, 25, -5.5, -4.0, 8.0), (2, 26, -14.5, -7.2, -0.5), (2, 27, -47.5, -21.8, 4.0), (2, 28, -3.0, 3.8, 10.5), (2, 29, -9.5, 4.8, 19.0)]
names=['总体 澳大利亚 巴西','加拿大 智利 新西兰','中国台湾 泰国 越南']
a=axes(0,0,750,545)
a.set(xlim=(0,750),ylim=(545,0))
a.axis('off')
for j in range(0,36,2):
    a.add_patch(Rectangle((0,16.5+j*14.24),750,14.24,color='#eff3f2',lw=0))
a.plot([0,750],[16,16],lw=.4,c='0.6')
for c,x in enumerate([171,419,670]):
    txt(x,8,'累计相对比值 (95% 区间)',6.5)
    a.plot([x,x],[22,524],c='k',lw=.6)
    a.plot([x-75,x+75],[529]*2,c='0.6',lw=.4)
    for t in [.2,.5,1,2,5]:
        u=x+46.5*np.log(t)
        a.plot([u]*2,[529,534],color='k',lw=.5)
        txt(u,541,str(t),6)
    for k,label in enumerate(names[c].split()):
        txt(5+c*248,23.5+171*k,label,6.4,ha='left')
for c,j,l,m,r in intervals:
    x=[171,419,670][c]
    y=23.6+j*14.24
    txt(30+248*c,y,('综合指标' if j%12==1 else f'指标 {j%12-1:02}'),6.5,ha='left')
    a.plot([x+l,x+r],[y,y],lw=1,color=C[0])
    a.plot([x+l,x+r],[y,y],ls='',marker='|',ms=3,mew=.6,c=C[0])
    a.plot(x+m,y,'s',ms=2.3,c=C[0],mew=0)
    if r>73 or l< -73:
        a.plot(x+(r if r>73 else l),y,'>' if r>73 else '<',c=C[0],ms=3)

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
