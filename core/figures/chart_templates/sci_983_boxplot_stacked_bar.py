# -*- coding: utf-8 -*-
"""各组适应性评分与变异来源。五数概括由参考图估读。"""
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

def colors():
    base = ["#42696A", "#789E89", "#BCBA7C", "#99A181", "#D7BD83",
            "#DA965A", "#D27B59", "#D29171", "#A3533C", "#9BC2C4",
            "#90A6AD", "#729980", "#BCB5A1", "#D6A186", "#C98F77",
            "#A35B41", "#E4A5AA", "#608731", "#FAC9A3", "#E58E73"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.05,.95,len(base)))
    return base

# 下须、下四分位数、中位数、上四分位数、上须
summary = [
    (.01,.074,.183,.278,.399), (.005,.039,.13,.412,.498),
    (.28,.441,.66,.717,.948), (.148,.356,.469,.639,.862),
    (.135,.397,.498,.692,.857), (.07,.105,.526,.795,.949),
    (.295,.315,.58,.663,1.116), (.12,.436,.548,.62,.645),
    (.032,.302,.448,.626,.92), (.061,.084,.138,.164,.341),
    (.006,.031,.046,.066,.094), (0,.005,.012,.022,.059),
    (0,0,.002,.004,.01), (.004,.009,.02,.033,.039),
    (0,0,0,0,.001), (0,0,0,0,.001), (0,.003,.01,.021,.049)]
W,H = 783,531
unit = 72/120
fig = plt.figure(figsize=(W/120,H/120))
page = fig.add_axes([0,0,1,1])
page.set(xlim=(0,W),ylim=(H,0))
page.axis("off")
palette = colors()

def label(x,y,text,size=20,**kw):
    page.text(x,y,text,ha="center",va="center",fontsize=size*unit,**kw)

def line(xs,ys):
    page.plot(xs,ys,color="black",lw=1.3*unit,solid_capstyle="butt")

label(54,47,"e",32,fontfamily="DejaVu Sans",weight="bold")
label(121,376,"f",32,fontfamily="DejaVu Sans",weight="bold")
label(65,204,"各样本的适应性指标\n平均得分",19,rotation=90,linespacing=1.15)
ax = fig.add_axes([160/W,(H-336.5)/H,578/W,265/H])
ax.set(xlim=(0,578),ylim=(0,1.594),xticks=[],yticks=[0,.5,1,1.5],
       yticklabels=["0","0.5","1.0","1.5"])
ax.spines[["top","right"]].set_visible(False)
for spine in ax.spines.values():
    spine.set_linewidth(1.3*unit)
ax.tick_params(length=9*unit,width=1.3*unit,pad=11*unit,labelsize=20*unit)
stats = [dict(zip(("whislo","q1","med","q3","whishi"),row)) for row in summary]
stroke = dict(color="black",linewidth=1.25*unit)
parts = ax.bxp(stats,positions=22+np.arange(17)*33.33,widths=20,capwidths=12,
               manage_ticks=False,patch_artist=True,showfliers=False,
               boxprops=dict(edgecolor="black",linewidth=1.55*unit),
               whiskerprops=stroke,capprops=stroke,medianprops=stroke)
for box,c in zip(parts["boxes"],palette):
    box.set_facecolor(c)

# 组间比较
ax.patch.set_visible(False)
line([170,224],[246.5]*2)
line([242,456],[144]*2)
line([197,197,348,348],[246.5,132,132,144])
line([171,457],[107.5]*2)
line([473,729],[107.5]*2)
line([318,318,612,612],[107.5,96.5,96.5,107.5])
label(272,120,r"$\mathit{P}=5.0\times10^{-6}$",20,math_fontfamily="dejavusans")
label(464,84,r"$\mathit{P}=9.8\times10^{-14}$",20,math_fontfamily="dejavusans")

shares = np.array([.5,26.2,73.3])
edges = 161 + np.r_[0,shares.cumsum()]*5.78
for x,w,c in zip(edges,np.diff(edges),palette[-3:]):
    page.barh(393.2,w,height=24.4,left=x,color=c,linewidth=0)
label(239,393,"26.2%")
label(531,393,"73.3%")
label(227,425,"类别差异")
label(699,425,"残差项")
line([162.5,152],[407,440])
label(149,454,"来源")
label(149,480,"(0.5%)")

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

