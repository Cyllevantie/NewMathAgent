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
C=['#ff0000', '#a2a2a2', '#0084aa', '#bc7843', '#2679b5', '#e00000']
if theme:
    pal=get_palette("auto")
    C=[pal[i%len(pal)] for i in range(len(C))]
W,H=(660, 1117)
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

panel(7,10,'a',16);panel(371,10,'b',16);panel(371,311,'c',16);panel(371,832,'d',16)
txt(191,15,'双通道标记系统（90 / 238）',12)
txt(10,558,'计数占比 (%)',12,rotation=90)
for i in range(7):
    a=axes(55,37+149.7*i,277,130)
    a.set(xlim=(-.05,1),ylim=(0,12),yticks=[0,4,8,12])
    if i<6:a.tick_params(labelbottom=False)
    else:a.set_xlabel('转移效率',fontsize=12)
    pars=[([.28,.27,.25,.28,.25,.26,.27][i],[3.4,5,5.7,7.5,9.7,9.6,10.1][i],[.065,.058,.054,.054,.049,.055,.054][i]),([.48,.48,.46,.49,.46,.46,.48][i],[4.8,5.3,5.4,3.7,3.3,4.3,4.2][i],.074),([.62,.62,.59,.63,.63,.61,.62][i],[10,9.3,9,8.1,7.1,7.6,6.9][i],[.063,.073,.074,.08,.077,.072,.072][i])]
    if i==0:pars.append((.77,2.7,.065))
    def peaks(t):return np.array([h*np.exp(-.5*((t-u)/s)**2) for u,h,s in pars])
    x=np.linspace(-.05,1,400);b=np.arange(.085,.95,.0345)
    a.bar(b,peaks(b).sum(0)*rng.uniform(.96,1.04,len(b)),.0345,fc='none',ec='k',lw=1.25)
    for j,z in enumerate(peaks(x)):a.plot(x,z,lw=1.65,c=C[j])
    a.plot(x,peaks(x).sum(0),c='k',alpha=.22,lw=2.8)
    a.text(.78,11,['空白','条件一','条件二','条件三','条件四','条件五','条件六'][i]+'\n$n = '+str([575,926,815,881,995,907,887][i])+'$',va='top')
def logx(y,h):
    a=axes(423,y,230,h);a.set_xscale('log',base=2);a.set_xlim(15,280)
    a.set_xticks([25,50,100,200],['25','50','100','200'])
    a.set_xlabel('转换率（相对参考组 %）',fontsize=11)
    return a
a=logx(37,218);a.set_ylim(.1,.5);a.set_ylabel('低效率状态占比',fontsize=11)
x=np.geomspace(15,280);v=.125+.079*np.log2(x/15)
a.fill_between(x,v-.03,v+.04,color='#efefef')
a.plot(x,v,'--',c='k',lw=.8)
for i,(u,v,c,m) in enumerate(zip([21,39,34,62,100,130,207],[.16,.21,.23,.3,.36,.38,.395],['#437fac','#55cdf5','#228834','#cfbe28','#f36178','#ba2a80','#b42a24'],'so^vD><')):
    a.errorbar(u,v,yerr=.024,xerr=u*.07,fmt=m,c=C[i%6] if theme else c,capsize=2,ms=6)
    a.annotate(['空白','一','二','三','四','五','六'][i],(u,v),xytext=[(6,-10),(7,-4),(-17,1),(5,-11),(-18,0),(5,-12),(5,6)][i],textcoords='offset points')
txt(372,556,'转移效率',12,rotation=90)
for i,y in enumerate([326,557]):
    a=axes(423,y,230,208);a.set(xlim=(0,5),ylim=(0,1))
    a.set_xticks([0,1.4,2.8,4.2],['0','2','3','4'])
    if not i:a.tick_params(labelbottom=False)
    else:a.set_xlabel('时间 (秒)',fontsize=12)
    a.text(2.5,.94,['条件一','条件六'][i],ha='center',fontsize=12)
    x=np.linspace(0,5,101)
    v=np.full(101,.55 if not i else .28)
    if not i:v[52:62]=.255
    else:
        for u,e in [(24,26),(49,52),(69,71),(72,74),(75,77),(80,83),(84,90),(96,97),(98,101)]:v[u:e]=.57
    a.plot(x,v+rng.normal(0,.027 if not i else .049,len(x))+.035*np.cos(1.45*x),c=C[4],lw=1.9)
    a.plot(x,v,color=C[5],lw=1.45)
a=logx(848,218);a.set_ylim(.4,3.6);a.set_yticks([.8,1.6,2.4,3.2]);a.set_ylabel('平均停留时间 (秒)',fontsize=11)
for j,z in enumerate([[2.55,2.35,2.32,1.76,1.48,1.39,1.14],[1.33,1.22,.96,1.72,1.65,1.35,1.42]]):
    a.errorbar([21.5,34,39,62,100,130,207],z,yerr=[.22,.13,.12,.12,.07,.09,.06] if not j else [.14,.13,.06,.1,.06,.11,.07],fmt=['o','v'][j],c=C[4+j],ms=6,capsize=2,label=['高效率状态','低效率状态'][j])
    a.plot([15,280],[[2.85,.88],[1.2,1.56]][j],ls='--',lw=1,color=C[4+j])
a.legend(loc='upper right',frameon=False,labelcolor='linecolor')

out=Path(sys.argv[1] if len(sys.argv)>1 else os.getenv("NMA_FIG_OUT_PNG","out.png"))
out.parent.mkdir(exist_ok=True,parents=True)
fig.savefig(out,dpi=240,facecolor="white",bbox_inches="tight",pad_inches=.06)
plt.close(fig)
