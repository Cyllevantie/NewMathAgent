# -*- coding: utf-8 -*-
"""剩余排放及行业贡献。箱线统计量与点列为原图估读值，条形数值按标注录入。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
plt.rcParams["axes.linewidth"] = 1.05
plt.rcParams["font.size"] = 13.5

def resolve_colors():
    base = ["#717171","#939393","#B8B8B8","#387895","#388E31","#56999D","#5D806F","#80A97C","#BA9683","#BD8971","#DE9280"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.12,.9,len(base)))
    return base

W,H = 1802,1187
fig = plt.figure(figsize=(W/120,H/120),dpi=120)
colors = resolve_colors()

def frame(x,y,w,h):
    return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])

def swarm(values, scale, width):
    # 在显示尺度上依次紧排圆点，重复值超过宽度时允许局部叠放。
    placed = []
    for v in sorted(values):
        nearby = [(x,(v-y)*scale) for x,y in placed if (v-y)*scale<9.4]
        shifts = [0]
        for x,d in nearby:
            delta = np.sqrt(9.4**2-d**2)
            shifts.extend([x-delta,x+delta])
        choices = [x for x in shifts if abs(x)<width*.46 and all((x-a)**2+d*d>=9.39**2 for a,d in nearby)]
        placed.append((min(choices,key=abs) if choices else 0,v))
    return np.array(placed).T

def box(i, rect, top, stats, points, fliers, ticks, title="", category="", fmt="g"):
    x,y,w,h = rect
    ax = frame(*rect)
    ax.set(xlim=(-w/2,w/2),ylim=(0,top))
    ax.tick_params(length=6.4 if i<3 else 4, width=1.05, pad=5 if i<3 else 9)
    ax.set_yticks(ticks,[format(k,fmt) if k else "0" for k in ticks] if title else [])
    ax.set_ylabel(title,fontsize=15.5,labelpad=9)
    ax.set_xticks([0],[category], rotation=90,fontsize=15)
    ax.tick_params(axis="x",length=6.4,pad=5)
    lo,q1,med,q3,hi,half = stats
    data = dict(whislo=lo,q1=q1,med=med,q3=q3,whishi=hi,cilo=med-half,cihi=med+half,fliers=fliers)
    ink = ["#000000","#3e3e3e","#606060","#303030","#000000","#414141","#414141","#585858","#515151"][i]
    ax.bxp([data],positions=[0],widths=w*.8,shownotches=True,patch_artist=True,
           manage_ticks=False,boxprops=dict(facecolor=colors[i if i<3 else i+2],edgecolor="#656565" if i!=2 else "#909090",lw=1.15),
           medianprops=dict(color="black",lw=1.65),whiskerprops=dict(color="black",lw=1.85),
           capprops=dict(color=ink,lw=1.2),flierprops=dict(marker="o",mec=ink,mew=1.15,mfc="none",ms=6.7),zorder=2)
    xx,yy = swarm(points+fliers,h/top,w)
    ax.scatter(xx,yy,s=31,color="black",alpha=.17,linewidths=0,zorder=2.5)
    return ax

box(0,(122.5,28,203.5,657),2,(0,.124,.279,.593,1.091,.072),
    [.008,.01,.014,.017,.028,.03,.04,.045,.047,.049,.05,.053,.055,.06,.071,.074,.08,.086,.09,.092,.093,.095,.1,.104,.118,.12,.125,.127,.13,.131,.138,.14,.153,.157,.16,.164,.166,.17,.176,.18,.184,.186,.19,.192,.20,.215,.22,.23,.24,.246,.25,.255,.259,.263,.27,.29,.306,.31,.32,.34,.343,.345,.35,.36,.39,.404,.41,.415,.444,.46,.475,.48,.49,.5,.56,.575,.604,.7,.75,.75,.78,.8,.81,.89,.9,.914,.916,1.025,1.043,1.09],
    [1.52,1.535,1.54,1.56,1.58,1.636,1.695,1.72,1.723],np.arange(0,2.01,.25),"剩余排放总量（百万吨二氧化碳当量）",fmt=".2f")
box(1,(458,25,203.5,657.5),38,(15.1,18.4,20,20.62,22.3,.38),
    [15.1,15.2,15.8,16.7,17,17.1,17.2,17.3,17.9,18,18.2,18.5,18.6,18.7,18.8,19,19.2,19.3,19.6,19.7,19.7,19.8,19.85,19.9]+[20]*26+[20.1,20.2,20.3,20.4,20.6,21.5,21.5,22.3],
    [5,5,5.8,5.8,9.4,10.6,11.7,12.8,13.6,14.7,14.8,25,29,29.6,29.9,29.9,31.6,32.1,33,33.3,33.3],np.arange(0,36,5),"占基准排放量的比例（%）")
box(2,(809,29,204,657),4,(0,.615,.794,1.26,2.19,.099),
    [0,.1,.2,.22,.28,.29,.4,.44,.47,.48,.49,.5,.52,.53,.54,.55,.56,.56,.58,.59,.6,.61,.62,.63,.64,.64,.65,.65,.66,.67,.68,.69,.7,.71,.72,.73,.73,.74,.75,.75,.76,.77,.78,.79,.79,.8,.81,.83,.88,.9,.91,.92,.93,.94,.98,1,1.02,1.03,1.04,1.09,1.1,1.12,1.16,1.17,1.21,1.22,1.23,1.25,1.26,1.27,1.28,1.29,1.3,1.32,1.4,1.41,1.42,1.46,1.46,1.56,1.57,1.65,1.66,1.73,1.8,1.97,2.19],
    [2.38,2.76,2.77,2.78,3.31],np.arange(0,4.1,.5),"人均剩余排放量（吨二氧化碳当量/人）",fmt=".1f")

ax = frame(431.5,760.5,576,234)
labels = ["工业过程与产品使用/工业","农业、林业与其他土地利用/农业","高排放交通源$^{a}$","废弃物（范围三）与废水$^{b}$","其他/未指定$^{c}$","含氟气体$^{d}$","非二氧化碳气体"]
values = [64.7,57.8,53.9,37.3,16.7,51,24.5]
ax.barh(range(7),values,height=.59,color=[colors[3]]*5+[colors[4]]*2,edgecolor="#CCCCCC",linewidth=.55)
ax.set(xlim=(0,70),ylim=(6.5,-.5))
ax.set_yticks(range(7),labels,fontsize=14.3)
ax.tick_params(axis="y",length=0,pad=8)
ax.tick_params(axis="x",length=5.6,pad=6)
ax.spines[["right","top"]].set_visible(False)
for spine in ax.spines.values():
    spine.set_linewidth(.75)
for j,v in enumerate(values):
    ax.text(v-.85,j,f"{v:.1f}",color="white",fontsize=12.3,family="DejaVu Sans",weight="bold",ha="right",va="center")
ax.set_xlabel("城市占比（%）",fontsize=15.5,labelpad=10)

sectors = [
("固定能源",(0,22.8,50.4,66.9,97.8,6.9),[0]*9+[1,2.8,5.7,7,7.1,10.8,11,13.9,18.7,19.3,19.5,19.5,20,22,22.2,23,23,24.8,25,25.4,28.8,29.2,29.3,30,31.4,33.5,36.4,36.6,39,40.7,40.8,45,45.2,46,46.1,46.4,48.6,49.6,50.8,51.6,52.7,53.8,54,54.3,54.6,55.1,55.3,55.7,57.5,57.6,59.6,60,60.3,60.6,61.7,62,62.2,62.3,62.8,64.9,65.8,67.1,67.3,67.6,68.6,68.7,70.5,70.9,71,71.3,71.4,71.4,73.3,73.8,74.5,77.8,77.9,78.5,78.8,81.2,86.3,88.4,89,97.8],[]),
("交通运输",(0,20.6,31.3,42.5,69.3,3.45),[0]*8+[2.9,3.5,8,8.1,9.8,9.9,10.2,12.5,14.2,14.3,15.8,17.8,18.1,18.7,20,20.2,20.8,20.9,21,21.1,22,22.8,23.2,24.3,24.7,26,26.6,26.7,27.3,27.6,27.8,28.3,28.5,28.7,29,29.4,30,30.8,31,31.8,32.1,32.5,32.6,33.4,33.5,33.6,34,34.7,37,37.3,38.2,38.3,40.2,40.5,41.1,41.7,42,42.5,42.7,43,44.2,45,46,47.5,49.1,49.6,51.3,51.4,54.2,56.4,56.5,59,59,59.1,60,61.8,62.8,64.5,65.2,69.3],[77.6]),
("废弃物与废水",(0,.4,3.5,6.65,14.8,1),[0]*15+list(np.linspace(.2,7,52))+[7.3,7.5,8,8.2,9.8,10,10.3,11.1,13.3,14.8],[16.1,17.4,18.5,18.7,21.1,24.2,28.7]),
("工业过程与产品使用",(0,0,0,2.14,3.9,.3),[0]*57+[.4,.7,1,1.4,1.9,2.4,2.8,3.9],[5.8,7.4,7.7,8,8.5,8.6,8.7,10,10.5,11.6,12.9,14.1,15,15.5,15.9,17.6,18.3,23.7,27.1,34.9,66.7]),
("农林及其他土地利用",(0,0,0,0,0,0),[0]*62,[.3,.6,.9,1,1.1,1.5,1.6,2,2.1,3,3.2,3.4,4.4,5.8,6.3,6.7,12.1,12.5,14,19.7,28.3,45.1,55.6,78.5]),
("其他",(0,0,0,2.34,3.7,.35),[0]*56+[.5,.7,1.8,2.5,2.6,3.7],[6,6.3,6.9,7.9,8.7,9.2,10.3,11.3,14,15.2,16.4,18.6,20.8,21.3,21.5,35.3,35.9,41.7,48.4,55.8])]
for j,(name,stats,points,fliers) in enumerate(sectors):
    box(j+3,(1190.4+j*104.7,23.5,87.2,910),100,stats,points,fliers,np.arange(0,101,20),
        "各行业对剩余排放的贡献率（%）" if j==0 else "",name)
for letter,x,y in [("a",0,10),("b",0,761),("c",1078,10)]:
    fig.text(x/W,1-y/H,letter,fontsize=22,weight="black",family="DejaVu Sans",va="center")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.02,facecolor="#FFFFFF")
plt.close(fig)

