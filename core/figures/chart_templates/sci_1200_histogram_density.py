# -*- coding: utf-8 -*-
"""219 个样本的构成、指标分布和变异系数。数据按参考图估读与模拟。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

def resolve_colors():
    a = ['#ed1d24','#f6878e','#fbe7e9','#317eb3','#99bdda','#4da948','#a4d5a1','#9a4c9b','#d5d6d8']
    b = ['#4077a9','#f46475','#248843','#cabb3e','#64cbe8','#aa3276','#919496','#211e20']
    if os.getenv('NMA_FIG_PALETTE') or os.getenv('NMA_FIG_CUSTOM_COLORS'):
        pal = list(get_palette("auto"))
        a,b = [[pal[(i+j)%len(pal)] for i in range(n)] for j,n in [(0,9),(2,8)]]
    elif os.getenv('NMA_FIG_CMAP'):
        cm = plt.get_cmap(os.environ['NMA_FIG_CMAP'])
        a,b = [cm(np.linspace(.08,.95,n)) for n in [9,8]]
    return a,b

group, signal = resolve_colors()
ink = '#1b181a'
fig = plt.figure(figsize=(18,6.33))
def label(x,y,s,size=17,color=ink,ha='center',**kw):
    fig.text(x/1800,1-y/633,s,ha=ha,va='center',fontsize=size,color=color,**kw)

def axes(x,y,w,h):
    ax = fig.add_axes([x/1800,(633-y-h)/633,w/1800,h/633])
    for sp in ax.spines.values():
        sp.set(linewidth=1.45,color=ink)
    ax.tick_params(length=6,width=1.4,pad=5,labelsize=17,colors=ink)
    return ax

def legend(x,y,w,h,names,colors,dy,colored=False):
    fig.add_artist(Rectangle((x/1800,1-(y+h)/633),w/1800,h/633,transform=fig.transFigure,fc='white',ec='#d4d4d4'))
    for i,(name,c) in enumerate(zip(names,colors)):
        cy = y+h/2+dy*(i-(len(names)-1)/2)
        fig.add_artist(Rectangle(((x+10)/1800,1-(cy+7)/633),.022,14/633,transform=fig.transFigure,fc=c))
        label(x+63,cy,name,14,c if colored else ink,ha='left')

def fractions():
    rng = np.random.default_rng(219)
    n = 219
    t = np.arange(n)
    p = t/n
    # 上图按首类占比的总体趋势排列，少数样本中第二类替代首类。
    r = np.interp(t,[0,40,95,138,177,206,214,218],[86,77,62,47,39,17,0,0])
    r = np.clip(r+rng.normal(0,4.5,n),0,94)
    r[-10:] = rng.uniform(0,2,10)
    b = np.clip(rng.normal(4+26*p**1.6,2+9*p),0,95-r)
    b[-12:] = rng.uniform(19,72,12)
    sub = np.where(rng.random(n)<.21,rng.uniform(.23,.96,n),rng.uniform(0,.05,n))*r
    rem = 100-r-b
    rare = rng.dirichlet([.29,3,.07,.04,.05,3.5],n).T*rem
    top = np.vstack([r-sub,sub,rare[0],b,*rare[1:]])
    # 下图采用累计边界生成各指标，所有列归一为百分比。
    low = np.clip(37-4*p+rng.normal(0,1.2+6*p,n),13,54)
    low[-8:] = [38,45,13,48,49,35,45,44]
    mid = low+rng.uniform(0,4+16*p,n)
    high = 65+12*p**2+rng.normal(0,1+3*p,n)
    high[-15:] = np.linspace(79,91,15)+rng.normal(0,1,15)
    for k in rng.choice(205,27,replace=False):
        low[k] *= .69
        mid[k] *= .69
        high[k] -= rng.uniform(7,15)
    high = np.maximum(mid+2,high)
    fourth = np.minimum(95,high+rng.uniform(3,18,n)*(1-.45*p**2))
    fifth = np.minimum(99,fourth+rng.uniform(1,9,n))
    fifth[-35:] = np.linspace(91,95,35)+rng.uniform(-2,2,35)
    fifth = np.maximum(fourth,fifth)
    return top,np.diff(np.vstack([np.zeros(n),low,mid,high,fourth,fifth,np.full(n,100)]),axis=0)

for y,parts,palette in zip([30.5,315.5],fractions(),[group,signal]):
    ax = axes(121,y,467.5,243.5)
    start = np.zeros(219)
    for values,c in zip(parts,palette):
        ax.bar(np.arange(219),values,width=1,bottom=start,color=c,edgecolor=(.62,.58,.56,.45),linewidth=.33)
        start += values
    ax.set(xlim=(-.5,220),ylim=(0,100),xticks=[],yticks=[0,25,50,75,100])

for x,y,letter in [(5,18,'A'),(890,18,'B'),(895,342,'C'),(1241,342,'D'),(1557,343,'E')]:
    label(x,y,letter,24,'black',ha='left',weight='bold',family='DejaVu Sans')
label(354,15,'各类别相对占比（2019 年数据）')
label(354,299,'各输出指标构成（2019 年数据）')
label(26,153,'各类别的\n相对占比（%）',rotation=90)
label(26,440,'各输出指标的\n相对占比（%）',rotation=90)
label(355,597,'来自标准运行环境的 219 个样本\n常规工况')
legend(602,29,250,245,[f'系统类别 {i:02}' for i in range(1,9)]+['其他'],group,26.7)
names = [f'指标 {i:02}' for i in range(1,7)]
legend(600,337,194,186,names[::-1],signal[5::-1],27.7,True)
label(1383,12,'常规工况下标准运行环境的 219 个样本（2019 年数据）',16.5)
for y in [155,454]:
    label(907,y,'频率',rotation=90)

# 每个序列按等宽分箱记录柱高，虚线为参考位置。
profiles = [
[0,0,0,0,0,0,2,0,0,0,5,14,10,49,45,24,30,57,51,80,35,11,0,1,5,0,0,2,4,0,0,2,0,0,2],
[0,0,0,0,0,0,3,6,8,15,30,36,69,74,79,52,15,11,0,4,0,0,0,0,0,0,0,0,0,1,1,0],
[0,4,2,8,12,9,20,33,55,17,14,3,0,5,1,0,1,0,2,0,0,0,1]+[0]*66,
[80,59,67,34,50,31,37,23,31,21,15,30,24,17,15,14,32,13,12,9,11,9,13,9,8,13,6,7,18,9,18,5,3,4,5,4,5,3,4,2,5,4]+[0]*82,
[0,10,35,40,38,52,80,42,34,22,28,20,17,10,12,5,12,2,0,7,3,0,5,6,0,4,0,7,3,3,1,0,0,1,0,0,0,0,5,2,0,6,1,0,2,0,2,0,0,0,0,0,0,0,0],
[0,29,14,19,6,12,22,44,51,37,29,58,52,37,58,44,51,26,33,16,12,37,80,30,58,80,36,30,21,29,15,9,22,14]+[0]*58]
for i,(heights,ref) in enumerate(zip(profiles,[155,128,26,26,58,57])):
    x = [1030,1315.5,1601.5][i%3]
    y = 56 if i<3 else 177.5
    j = [0,2,4,1,3,5][i]
    label(x+91,y-14,names[j],16.5,signal[j])
    ax = axes(x,y,181.5,84)
    step = 300/len(heights)
    ax.bar(np.arange(len(heights))*step,heights,width=step,align='edge',color=signal[j],edgecolor='white',lw=.06)
    ax.axvline(ref,color=ink,lw=2.7,ls=(0,(3.5,1.7)))
    ax.set(xlim=(0,300),ylim=(0,84),xticks=[0,100,200,300])
    ax.set_yticks([0,[77,79,77,52,73,69][i]],['0.000','0.025'] if i in [3,4] else ['0.00','0.02'] if i!=2 else ['0.0','0.1'])
    ax.tick_params(labelbottom=i>=3)
    if i>=3:
        label(x+91,317,'（单位/日）',15)
ax = axes(1015.5,356.5,208.5,181.5)
h = [1,3,6,10,6,15,9,23,11,14,14,27,26,15,28,15,15,57,90,150,173,3,0,0,3,0,3,3,3,0,3,0,0,3,0,3,0,3]
ax.bar(10.5+np.arange(len(h))*.40,h,width=.36,color=ink)
ax.axvline(17,color=ink,lw=2.7,ls=(0,(3.7,1.6)))
ax.set(xlim=(0,30),ylim=(0,181.5),xticks=[0,10,20,30])
ax.set_yticks([0,65.5,131],['0.00','0.25','0.50'])
label(1118,609,'系统净重\n（克/日）')
ax = axes(1320,356.5,208,181.5)
h = [4,8,13,13,13,30,22,34,47,125,108,170,151,91,20,13,25,0,7,4,0,0,0,4,0,0,0,0,4,0,4,0,0,4,0,4,0,0,0,0,0,4]
ax.bar(250+np.arange(len(h))*18,h,width=17.5,color=signal[6])
ax.axvline(450,color=ink,lw=2.7,ls=(0,(3.7,1.6)))
ax.set(xlim=(0,1000),ylim=(0,181.5))
ax.set_xticks([0,250,500,750,1000],['0','','500','','1000'])
ax.set_yticks([0,81.5,163],['0.000','0.005','0.010'])
label(1426,609,'总输出量\n（单位/日）')
ax = axes(1685.5,362,97.5,174.5)
ax.barh(np.arange(8),[.456,.355,.88,.403,.84,.37,.136,.229],height=.70,color=[signal[i] for i in [5,4,3,2,1,0,7,6]])
ax.set_yticks(np.arange(8),names[::-1]+['净重','总量'],fontsize=12)
ax.set_xticks([0,.5],['0','0.5'])
ax.set(xlim=(0,.925),ylim=(-.75,8))
label(1732,609,'变异\n系数')
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.006,facecolor="#FFFFFF")
plt.close(fig)

