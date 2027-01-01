# -*- coding: utf-8 -*-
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

def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return palette[1 % len(palette)], palette[0]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.33), cmap(.92)
    return "#DADBDC", "#F32A79"

grey, pink = _resolve_colors()
ink = "#241F20"
fig = plt.figure(figsize=(6.83, 5.09))
ax = fig.add_axes([204/683,158/509,370/683,247/509])
ax.set(xlim=(-1,1), ylim=(5,8), xticks=np.arange(-1,1.1,.5), yticks=[5,6,7,8])
ax.spines[["top","right"]].set_visible(False)
for edge in ("bottom","left"):
    ax.spines[edge].set(color=ink, linewidth=.95)
ax.tick_params(length=7, width=.95, colors=ink, labelbottom=False, labelleft=False)

def label(x, y, s, size=22, **kwargs):
    kwargs.setdefault("ha","center")
    fig.text(x/683,1-y/509,s,fontsize=.72*size,va="center",color=ink,**kwargs)

label(51,55,"b",39,weight="bold",family="DejaVu Sans")
for x,t in zip(np.linspace(204,574,5),["−1.0","−0.5","0","0.5","1.0"]):
    label(x,381,t)
for y,n in zip(np.linspace(351,104,4),"5678"):
    label(160,y,"10")
    label(178,y-9,n,14)

# 根据原图估读的离群点、密集区边缘与重点样本位置。
def points(xy, color):
    x,y = np.array(xy).T
    ax.scatter((x-389)/185,5+(351-y)*3/247,s=7.7**2,c=[color],lw=0,clip_on=False)

rng = np.random.default_rng(8796)
cloud = rng.multivariate_normal([393,274],[[371,92],[92,887]],1100)
x,y = cloud.T
inside = (y>199)&(y<334)&(x>340+np.abs(y-273)*.26)&(x<442-np.abs(y-291)*.37)
points(cloud[inside][:395],grey)
points([(221,253),(247,212),(274,227),(293,236),(300,201),(310,293),
        (319,256),(319,281),(330,299),(338,310),(340,293),(342,225),
        (345,215),(350,252),(350,280),(351,319),(358,198),(360,218),
        (371,209),(376,192),(389,175),(389,183),(394,190),(405,196),
        (415,199),(414,207),(420,221),(426,224),(433,226),(434,231),
        (436,247),(440,263),(442,266),(446,270),(452,238),(460,252),
        (462,306),(473,298),(476,300),(488,316),(444,312),(437,321),
        (434,339),(428,331),(396,340),(404,344),(400,346),(393,338),
        (387,337),(382,333),(375,328),(365,323),(357,313)],grey)
points([(294,172),(302,187),(321,180)],pink)
for x,y,name in [(209,149,"样本 0422"),(209,190,"样本190"),(330,172,"7号")]:
    label(x,y,name,21,ha="left")
for y,c in [(131,grey),(161,pink)]:
    points([(425.5,y)],c)
for y,s in [(131,"差异不显著"),(161,"指标 01 为必需项"),(188,"且指标 02 偏高")]:
    label(445,y,s,20,ha="left")
label(52,231,"指标 56:6",25,rotation=90)
label(85,231,r"$\log_{10}$",29,rotation=90)
label(118,231,"[指标信号丰度（相对单位）]",26,rotation=90)
label(389,421,"指标 01 的系统干预效应值",25)
label(389,454,"（公开数据 24Q2 及后续版本，模型评分）",24)
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
for pos in (.018, .982):
    fig.text(pos, pos, " ", fontsize=1)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.09,facecolor="#FFFFFF")
plt.close(fig)

