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
C=['#92ceff', '#ac582e', '#007cc2', '#bbb3f4', '#ff8a00', '#689dff', '#ffcb8d', '#12e000']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(750, 773)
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
levels=[[[40, 0, 11, 23], [38, 0, 10, 26], [38, 0, 11, 25], [73, 0, 0, 1], [73, 0, 0, 1], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [74, 0, 0, 0], [73, 0, 1, 0], [74, 0, 0, 0], [74, 0, 0, 0], [71, 0, 3, 0], [72, 0, 2, 0], [71, 0, 3, 0], [51, 0, 23, 0], [54, 0, 20, 0], [55, 0, 19, 0], [70, 0, 4, 0], [72, 0, 2, 0], [71, 0, 3, 0], [49, 0, 25, 0], [48, 0, 26, 0], [51, 0, 23, 0]], [[24, 33, 7, 10], [21, 36, 7, 10], [19, 41, 6, 8], [41, 24, 9, 0], [34, 33, 7, 0], [34, 30, 9, 1], [3, 17, 0, 54], [9, 20, 0, 45], [10, 19, 0, 45], [0, 16, 0, 58], [0, 18, 0, 56], [0, 18, 0, 56], [0, 16, 0, 58], [2, 18, 0, 54], [2, 18, 0, 54], [2, 18, 0, 54], [1, 15, 0, 58], [2, 13, 0, 59], [2, 11, 0, 61], [7, 22, 0, 45], [9, 22, 0, 43], [5, 16, 0, 53], [3, 17, 0, 54], [4, 19, 0, 51], [6, 20, 9, 39], [14, 29, 13, 18], [11, 22, 10, 31], [26, 26, 8, 14], [28, 26, 2, 18], [28, 29, 3, 14], [4, 29, 13, 28], [9, 31, 23, 11], [11, 32, 23, 8], [14, 25, 33, 2], [13, 28, 33, 0], [15, 28, 31, 0]]]
panel(6,6,'a',10)
for i,top in enumerate([16,157]):
    txt(39,top-8,['未添加条件甲','添加条件甲'][i],7,ha='left')
    a=axes(39,top+40,643,78)
    a.set(xlim=(0,36),ylim=(-5,100),xticks=[],yticks=range(0,101,25))
    a.tick_params(labelsize=6,length=2)
    a.set_ylabel('相对占比 (%)',fontsize=7)
    for j in range(12):
        x=39+643*j/12
        for k in range(2):
            fig.add_artist(Rectangle((x/W,1-(top+18*(k+1))/H),643/12/W,18/H,transform=fig.transFigure,fc='#c9dcf7',ec='k',lw=.85))
            txt(x+26.8,top+9+18*k,('基础' if j<2 else f'+ 组分 {j-1}') if not k else ('输入' if not j else '阶段 3'),5.6)
        a.axvline(j*3,c='k',lw=.8)
    a.spines.right.set_visible(True)
    b=np.zeros(36)
    for k in [3,2,1,0]:
        v=np.array(levels[i])[:,k]*100/74
        a.bar(np.arange(36)+.5,v,bottom=b,width=.91,color=C[k])
        b+=v
txt(707,24,'类别',7)
def key(x,y,labels,colors):
    for j,(l,c) in enumerate(zip(labels,colors)):
        yy=y+13*j
        fig.add_artist(Rectangle((x/W,1-(yy+4)/H),8/W,8/H,transform=fig.transFigure,fc=C[c],ec='k' if c>3 else 'none',lw=.7))
        txt(x+12,yy,l,6,ha='left')
key(694,37,['类别 '+k for k in '甲乙丙丁'],range(4))
def bars(x,y,w,h,labels,one,two,cs,stars=(),xlabel=True):
    a=axes(x,y,w,h)
    n=len(one)
    a.set(xlim=(0,108),ylim=(n-.5,-.5),yticks=range(n),yticklabels=labels,xticks=range(0,101,20))
    a.tick_params(labelsize=6.5,length=2)
    for j,vals in enumerate([one,two]):
        for k,v in enumerate(vals):
            yy=k+(j-.5)*.42
            a.barh(yy,v,.26,color=C[cs[j]],edgecolor='k',lw=.9)
            pts=np.maximum(.4,rng.normal(v,max(.45,min(4,v*.22)),3))
            a.scatter(pts,yy+rng.uniform(-.07,.07,3),s=8,c=C[cs[j]],edgecolors='k',lw=.6,zorder=4,clip_on=False)
    for k in stars:a.text(103,k,'*',fontsize=8,va='center')
    if xlabel:a.set_xlabel('目标组分相对占比 (%)',fontsize=7)
panel(5,299,'b',11);panel(279,299,'c',11);panel(6,547,'d',11)
bars(79,314,124,164,['未添加','组分甲','组分乙','组分丙','组分丁','组分戊','组分己'],[2,1,1,1,1,1,1],[8,60,57,25,7,5,8],[5,4],[1,2])
key(173,452,['未添加条件甲','添加条件甲'],[5,4])
labels=['样本 '+v for v in '甲乙丙丁戊己庚辛壬']
bars(488,322,86,179,labels,[1,1,1,1,1,43,1,1,1],[0,0,0,1,0,68,0,0,19],[6,7],[5],False)
bars(597,322,94,179,['']*9,[21,1,6,11,1,5,1,0,28],[64,32,58,6,40,74,6,0,62],[6,7],[0,1,2,4,5,8],False)
for x,s in [(530,'未添加条件甲'),(641,'添加条件甲'),(701,'增幅')]:txt(x,313,s,6.5)
line(488,322,709,322);line(691,322,691,501);line(709,322,709,501);line(691,501,709,501)
for i,v in enumerate('+++−+++++'):txt(700,332+i*19.9,v,7)
txt(589,528,'目标组分相对占比 (%)',7)
for y,t,h in [(352,'类别甲',49),(453,'其他类别',94)]:
    line(302,y-h/2,302,y+h/2);txt(290,y,t,7,rotation=90)
for j,x in enumerate([115,450]):
    txt(x+60,552,['常规组合','特殊组合'][j],7)
    bars(x,560,130,181,['空白组']+[f'组合 {q}' for q in range(1,7)],[1,1,1,1,1,5,2] if not j else [1,1,23,18,11,1,6],[1,79,78,40,67,28,73] if not j else [1,51,60,56,73,80,67],[6,7],range(1,7))
key(578,722,['基础','组分甲'],[6,7])

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
