# -*- coding: utf-8 -*-
"""三面板分布与估计区间。形状、统计量及离群值按参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Rectangle
from matplotlib.colors import to_rgb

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
plt.rcParams.update({"font.size":12, "axes.linewidth":.65, "lines.dash_capstyle":"butt"})

base = ["#3274a1","#e1812c","#16a61a","#ff7f0e","#0074cf","#ff0000"]
names = ["Blues","Oranges","Greens","Purples"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal = list(get_palette("auto"))
    base = [pal[i % len(pal)] for i in range(len(base))]
cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"]) if os.getenv("NMA_FIG_CMAP") else None
if cm and not (os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")):
    base = cm([.28,.75,.85,.65,.35,.1])
def ramp(k):
    if cm:
        dark = np.array(to_rgb(base[[0,1,2,4][k]]))
        return [.48*np.array(cm(t)[:3]) + .52*(1-t+t*dark) for t in np.linspace(.25,1,5)]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        dark = np.array(to_rgb(base[[0,1,2,4][k]]))
        return [1-t+t*dark for t in np.linspace(.25,1,5)]
    return plt.get_cmap(names[k])(np.linspace(.2,1,5))

W,H=1531,1412
fig=plt.figure(figsize=(W/144,H/144))
def label(x,y,s,**kw):
    fig.text(x/W,1-y/H,s,ha=kw.pop("ha","center"),va="center",**kw)
def panel(left,top,width,ylim,yticks,letter):
    ax=fig.add_axes([left/W,1-(top+579)/H,width/W,579/H])
    ax.spines[["right","top"]].set_visible(False)
    ax.set_ylim(ylim)
    ax.set_yticks(yticks,["0" if abs(t)<.001 else f"{t:.1f}".replace("-","−") for t in yticks])
    ax.tick_params(length=7,width=.65,pad=5)
    label(left-105,top+289,"贡献率 ($h^2$)",rotation=90)
    label(left-128,top+9,letter,fontsize=16,fontweight="black",fontfamily="DejaVu Sans",ha="left")
    return ax
def key(x):
    for j,s in enumerate(["共享分量","特异分量"]):
        y=36+j*36
        fig.add_artist(Rectangle((x/W,1-(y+9)/H),50/W,18/H,transform=fig.transFigure,
                                 fc=base[j],ec=".25",lw=1.1))
        label(x+63,y,s,ha="left")

a=panel(128.5,4,621,(-.254,.356),np.arange(-2,4)/10,"a")
a.set_xlim(-.5,1.5)
a.set_xticks([0,1],["配置置换","单元置换"])
# 在各纵坐标处估读小提琴半宽，再用保形插值恢复平滑分布。
profiles=[
([-.211,-.1,-.06,-.03,-.016,-.003,.006,.02,.05,.1,.2,.32],
 [0,1,4,15,40,62,50,18,6,2,1,0]),
([-.222,-.15,-.09,-.05,-.03,-.008,0,.015,.04,.08,.16,.25,.322],
 [0,3,10,21,39,60,62,44,19,10,4,1,0]),
([-.226,-.12,-.07,-.04,-.01,.005,.04,.10,.19,.28,.328],
 [0,1,4,10,24,25.5,16,6,3,1.8,0]),
([-.223,-.14,-.09,-.05,-.03,-.005,.009,.03,.06,.12,.21,.325],
 [0,4,10,20,33,53,44,21,11,5,2,0])]
for i,(ys,ws) in enumerate(profiles):
    x=i//2+(-.2 if i%2==0 else .2)
    y=np.linspace(ys[0],ys[-1],800)
    w=PchipInterpolator(ys,ws)(y)/310.5
    a.fill_betweenx(y,x-w,x+w,fc=base[i%2],ec=".25",lw=1.15)
    a.scatter(x,.036 if i==2 else -.002,s=46,color="#fcfbff",edgecolors="none",zorder=5)
a.axhline(0,color=base[5],ls="--",lw=1.05)
fig.add_artist(Rectangle((143/W,1-89/H),174/W,70/H,transform=fig.transFigure,
                         fc=fig.get_facecolor(),ec="none",zorder=.5))
key(151)

b=panel(910,4,621,(-.131,.955),np.arange(5)/5,"b")
b.set_xlim(-.59,3.59)
b.set_xticks(range(4),["500","1,000","1,500","2,000"])
b.set_xlabel("样本量",labelpad=6)
# 下须、下四分位、中位数、上四分位、上须以及离群点
boxes=[
(-.034,.152,.218,.288,.490,[.493,.5,.505,.516,.523,.53,.543,.55,.56,.568,.573,.58,.59,.60,.63,.633,.655,.665,.713,.764]),
(-.081,.121,.202,.293,.547,[.56,.568,.58,.592,.601,.609,.642,.681,.689,.694,.701,.721,.738,.905]),
(.022,.162,.206,.262,.410,[.006,.412,.42,.427,.432,.46,.47,.477,.492,.573]),
(.013,.151,.197,.245,.383,[.385,.395,.4,.404,.41,.42,.43,.456,.462,.522]),
(.055,.173,.213,.254,.375,[.377,.389,.396,.402,.409,.417,.429,.468]),
(.070,.165,.200,.239,.344,[.35,.356,.361,.37,.397,.399,.44,.446,.478]),
(.058,.177,.217,.256,.374,[.375,.38,.389,.395,.40,.405,.421,.431]),
(.075,.169,.200,.235,.325,[.332,.341,.349,.356,.379,.386])]
for i,(lo,q1,med,q3,hi,outs) in enumerate(boxes):
    x=i//2+(-.2 if i%2==0 else .2)
    line=dict(color=".25",linewidth=1.1)
    b.bxp([dict(whislo=lo,q1=q1,med=med,q3=q3,whishi=hi,fliers=outs)],
          positions=[x],widths=.4,manage_ticks=False,patch_artist=True,
          boxprops=dict(facecolor=base[i%2],edgecolor=".25",linewidth=1.1),
          medianprops=line,capprops=line,whiskerprops=line,
          flierprops=dict(marker="o",markersize=5.2,mec=".25",mew=1.2,mfc="none"))
    b.scatter(x,[.217,.2][i%2],s=45,color=base[5],edgecolors="none",zorder=4)
key(1350)

c=panel(128.5,696.8,1402.5,(-.149,.547),np.arange(-1,6)/10,"c")
c.set_xlim(-.81,11.81)
c.set_xticks(range(12),["共享","特异"]*4+["汇总","投影","汇总","均值汇总"])
for i,s in enumerate(["方法一",r"方法一（去除 $\delta$）","方法二","方法三","方法四","方法五"]):
    mid=274.5+222*i
    fig.add_artist(plt.Line2D([(mid-96)/W,(mid+96)/W],[1-1340/H]*2,color=".25",lw=.8))
    label(mid,1361,s)
label(830,1401,"方法")
for i,y in enumerate([.417,.2,.217]):
    c.axhline(y,lw=1.05,ls="--",color=base[2+i],zorder=0)
# 每组五档规模的点估计和上下限，以千分之一为单位。
intervals=[
[(206,144,295),(207,163,262),(208,171,250),(209,176,245),(210,177,242)],
[(193,119,283),(197,152,245),(200,170,230),(200,176,223),(202,185,219)],
[(18,13,24),(33,26,42),(58,48,70),(91,76,109),(210,177,242)],
[(17,11,24),(31,25,39),(55,47,63),(87,77,98),(203,185,219)],
[(78,30,141),(114,64,189),(150,96,226),(179,120,255),(212,150,291)],
[(45,-117,249),(92,-74,285),(131,-22,320),(158,18,330),(191,57,353)],
[(17,12,23),(33,26,41),(59,48,70),(93,77,109),(211,181,242)],
[(21,16,27),(33,27,40),(57,49,65),(89,79,99),(206,189,219)],
[(38,32,45),(69,60,77),(116,104,128),(181,167,196),(413,388,433)],
[(114,95,135),(181,159,207),(255,227,287),(324,292,357),(440,404,474)],
[(22,17,27),(37,30,44),(64,55,73),(107,96,118),(333,316,349)],
[(84,66,102),(143,121,167),(220,192,248),(303,271,335),(482,442,515)]]
for i,group in enumerate(intervals):
    colors=ramp(i%2+2*(i>=8))
    for j,(v,lo,hi) in enumerate(group):
        c.errorbar(i+.119*(j-2),v/1000,yerr=np.array([[v-lo],[hi-v]])/1000,
                   fmt="o",ms=6.5,color=colors[j],elinewidth=2.2,capsize=3.2,capthick=2.2)
for x,w,h in [(151,283,151),(463,213,203)]:
    fig.add_artist(Rectangle((x/W,1-(710+h)/H),w/W,h/H,transform=fig.transFigure,
                             color="white",alpha=.79,lw=0,zorder=3))
label(287,730,"单元数量")
label(569,732,"贡献率类型")
def marker(x,y,hue):
    fig.add_artist(plt.Line2D([x/W],[1-y/H],transform=fig.transFigure,marker="o",
                              ms=7.5,color=hue,mew=0,zorder=4))
for i,s in enumerate(["0.5×","1×","2×","4×","无限"]):
    x,y=176+171*(i//3),764+35.5*(i%3)
    marker(x,y,["#e3e3e3","#b7b7b7","#7b7b7b","#444444","#080808"][i])
    label(x+18,y,s,ha="left")
for i,s in enumerate(["总体","特异","共享"]):
    y=779+52*i
    fig.add_artist(plt.Line2D([473/W,524/W],[1-y/H]*2,transform=fig.transFigure,
                              color=base[2+i],ls="--",lw=1.05,zorder=4))
    label(535,y,s+" $h^2$",ha="left")
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.01,facecolor="#FFFFFF")
plt.close(fig)

