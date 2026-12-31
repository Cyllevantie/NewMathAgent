# -*- coding: utf-8 -*-
"""径向与轴向分布。热图强度、分位点与须端均按参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Ellipse, PathPatch
from matplotlib.path import Path as MPath
from matplotlib.ticker import AutoMinorLocator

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
plt.rcParams.update({"axes.linewidth":1,"font.size":11,"xtick.major.size":4,"ytick.major.size":4,
                     "xtick.major.pad":2,"ytick.major.pad":2,"xtick.major.width":1,"ytick.major.width":1})
W,H=502,420
fig=plt.figure(figsize=(W/60,H/60))
def panel(x,y,w,h):
    return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
def label(x,y,s,size=11,**kw):
    fig.text(x/W,1-y/H,s,ha="center",va="center",fontsize=size,**kw)

colors=["#dc6cb2","#00c2df","#f34c24","#de151a","#64ce68"]
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    pal=list(get_palette("auto"))
    colors=[pal[i%len(pal)] for i in range(5)]
name=os.getenv("NMA_FIG_CMAP","").strip()
cmap=plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("intensity",
    ["#432058","#432968","#403576","#3e4684","#34588a","#306f90","#297a8f","#238b8a","#269889","#22a786","#3eb678","#61bd66","#83c45a","#a5cf50","#cada3c","#faef25"])
groups=["簇甲","簇乙","中心","簇丙","簇丁"]
for x,y,t in [(46,46,"b."),(46,242,"c."),(189,242,"d."),(321,242,"e.")]:
    label(x,y,t,15,fontweight="bold",family="DejaVu Sans")

# 两个投影视角及测量方向
def sketch(top,outline,center,diam,tip,text):
    ax=panel(60,top,65,42)
    ax.set(xlim=(60,125),ylim=(top+42,top))
    ax.axis("off")
    path=MPath(outline,[MPath.MOVETO]+[MPath.CURVE4]*(len(outline)-1))
    ax.add_patch(PathPatch(path,facecolor="#fafafa",edgecolor="#555555",lw=.9))
    ax.add_patch(Ellipse(center,*diam,facecolor="#e4e4e4",edgecolor="#777777",lw=.85,ls="-."))
    ax.annotate("",xy=tip,xytext=center,arrowprops=dict(arrowstyle="-|>",color="black",lw=.85,mutation_scale=5,shrinkA=0,shrinkB=0))
    ax.plot(*center,"ko",ms=1.8)
    label(92,top+57,text,10.8,linespacing=1.12)
sketch(50,[(68,52),(73,57),(74,59),(81,58),(98,55),(103,53),(109,51.5),
    (115,51),(103,61),(106,67),(106,83),(123,86),(119,90),(108,91),(81,91),(78,86),(74,81),(67,57),(68,52)],
    (90,72.5),(29,30),(104,72.5),"各簇的径向\n分布")
sketch(125,[(66,159),(66,151),(73,153),(77,148),(82,141),(95,141),(99,146),
    (103,152),(121,154),(117,162),(115,167),(68,166),(66,159)],
    (88.5,156),(25,14),(88.5,149),"各簇的轴向\n分布")

# 相对强度以 15 级为满量程，径向采样在估读节点之间插值
radial=np.array([
[6,9,9,9,9,9,9,9,9,11,11,14,13,12,11,13,14,13,14,12,13,13,11,9,8,6,5,5,5,5,4,3,3],
[7,8,9,9,9,9,9,9,9,9,9,10,9,10,10,11,11,11,12,13,12,11,11,11,9,9,9,8,7,6,5,4,3],
[11,14,14,14,15,15,15,15,15,15,15,15,14,13,13,11,10,9,9,8,7,6,5,5,4,3,3,3,3,3,2,2,1],
[8,9,10,10,11,11,11,11,11,12,12,13,13,13,12,12,12,12,11,11,10,9,9,9,8,7,5,5,4,3,3,3,2],
[7,9,10,10,10,11,11,11,11,11,12,12,12,11,11,12,11,11,11,11,11,10,9,9,8,8,6,5,5,5,4,3,3]])
rng=np.random.default_rng(8517)
radial=np.array([np.interp(np.linspace(0,32,100),np.arange(33),row) for row in radial])
radial+=rng.normal(0,[.58,.32,.24,.33,.36],(100,5)).T
axial=np.array([
[3,4,6,6.5,9,11,13,14,15,15,14,13,11,9,6.5,6,4,3],
[4,6,6.5,8,9,11,13.5,15,15,15,13.5,11,9.5,8,6.5,5,4,3],
[6,6.5,7,8.5,9,11,12,13,13,13,12,11,9.5,8.5,7,6,6,6],
[6,6,8,9,10,11.5,13,14,14,14,13,11,10,8.5,6,4,3,3],
[3,4,6,6.5,9,10,11.5,13,14,15,14,13,12,10,9,6.5,6,4]])
for i,(top,data,vmax,ticks) in enumerate([(48.5,radial,.017,[0,.005,.01,.015]),(132,axial,.094,[0,.02,.04,.06,.08])]):
    ax=panel(199,top,200,64)
    edges=np.linspace(-2.85,2.55,19) if i else np.linspace(0,10,101)
    m=ax.pcolormesh(edges,np.arange(6),data*vmax/15,cmap=cmap,vmin=0,vmax=vmax)
    ax.invert_yaxis()
    ax.set_yticks(np.arange(5)+.5,groups)
    ax.set_xticks(np.arange(-24,25,6)/10 if i else np.arange(11))
    ax.tick_params(axis="x",labelsize=10)
    ax.tick_params(axis="y",pad=18)
    cb=fig.colorbar(m,cax=panel(410,top,6.5,64),ticks=ticks)
    cb.ax.set_yticklabels([f"{t:g}" for t in ticks])
    cb.ax.tick_params(direction="in",length=2,labelsize=10.5,pad=4)
label(456,126,"总强度占比",rotation=-90)
label(301,219,"距中心的距离 (μm)")

# 顺序为下须、下四分位数、中位数、上四分位数和上须
def boxes(left,right,ids,values,limits,ticks,legend,log=True):
    ax=panel(left,252,right-left,86)
    if log:
        ax.set_yscale("log")
    else:
        ax.yaxis.set_minor_locator(AutoMinorLocator(10))
    for pos,(idx,v) in enumerate(zip(ids,values),1):
        stats=dict(zip(("whislo","q1","med","q3","whishi"),v))
        ax.bxp([stats],positions=[pos],widths=.61,showfliers=False,patch_artist=True,
               boxprops=dict(facecolor=colors[idx],lw=1.2),medianprops=dict(color="black",lw=1.3),
               whiskerprops=dict(lw=1),capprops=dict(lw=1))
    ax.set(xlim=(.35,len(ids)+.7),ylim=limits)
    ax.set_xticks(range(1,len(ids)+1),[groups[j] for j in ids],rotation=45,ha="right",rotation_mode="anchor")
    ax.set_yticks(ticks,[f"{t:g}" if log else f"{t:.2f}" for t in ticks])
    ax.tick_params(axis="y",which="minor",length=2.7,width=.75)
    ax.tick_params(axis="x",pad=6,labelsize=9)
    ax.spines[["right","top"]].set_visible(False)
    label(left-34,294,legend,rotation=90)
    return ax
boxes(88,174,[0,1,2,3,4],[(2.2,2.7,3.5,5,8.4),(5.5,15,21,28,48),(119,152,165,190,241),(120,165,255,330,460),(1.8,2.5,3.1,3.6,5.6)],(1,1400),[1,10,100,1000],"表面积 (μm²)")
boxes(226,312,[0,1,2,3,4],[(.26,.4,.48,.65,1.05),(.67,2.1,2.9,3.7,7.2),(56,82,90,102,130),(25,34,45,72,101),(.2,.29,.34,.4,.71)],(.1,200),[.1,1,10,100],"体积 (μm³)")
ax=boxes(369,455,[0,4,1],[(.038,.051,.062,.068,.074),(.041,.044,.056,.065,.074),(.037,.065,.081,.095,.156)],(0,.2),np.arange(5)*.05,"移动速率 (μm/s)",False)
for l,r,y,s in [(1,2,.092,"无差异"),(2,3,.169,"***"),(1,3,.203,"**")]:
    ax.plot([l,r],[y,y],color="black",lw=1.3,clip_on=False)
    ax.text((l+r)/2,y+.003,s,ha="center",va="bottom",fontsize=8 if l==1 and r==2 else 10)
out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.text(.005,.005," ",fontsize=1)
fig.text(.995,.995," ",fontsize=1)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.04,facecolor="#FFFFFF")
plt.close(fig)

