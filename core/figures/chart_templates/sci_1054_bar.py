# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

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
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(5)]
    if os.environ.get("NMA_FIG_CMAP"):
        return [matplotlib.colors.to_hex(c) for c in plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.82, .1, 5))]
    return ["#EFDF58", "#F5AC31", "#D45832", "#C63124", "#858585"]


# 依据原图估读的归一化高度、单侧误差与显著性标记。
values = np.array([
    [1, .495, .572, .156], [1, .413, .335, .124],
    [1.004, .565, .435, .019], [1, .185, .146, .018],
    [1.008, .102, .058, .004], [1.003, .007, .002, .001],
    [1.009, .019, .006, .002], [1.004, .039, .016, .002]])
errors = np.array([
    [.041,.060,.092,.003], [.054,.024,.041,.003],
    [.112,.028,.032,.003], [.055,.003,.029,.004],
    [.14,.003,.004,.001], [.103,.003,.001,.001],
    [.147,.003,.002,.001], [.111,.002,.002,.001]])
stars = [(2,1,2), (2,2,2), (1,1,2)] + [(2,2,2)] * 5
pal = colors()
fig = plt.figure(figsize=(1647/144, 816/144))
a = fig.add_axes([0,0,1,1], xlim=(0,1647), ylim=(816,0))
a.axis("off")


def label(x,y,s,size=34,weight="normal",color="black",ha="center",**kwargs):
    a.text(x,y,s,fontsize=size/2,ha=ha,va="center",weight=weight,color=color,**kwargs)


def line(x,y,u,v,width=2.5,color="black"):
    a.plot([x,u],[y,v],color=color,lw=width/2,solid_capstyle="butt",zorder=3)


label(89,90,"C",61,"bold")
label(145,89,"第 2 天，后段系统中可检测到指标 5 至指标 10 的信号",40,ha="left")
label(606,183,"i.  初始阶段各指标的相对水平（定量检测）",35,"bold")
label(1370,183,"ii.  第 2 天后段信号 1",35,"bold")
line(83,210,1130,211,3.5)
line(1159,211,1576,211,3.5)
for i,(x,s) in enumerate(zip([349,524,700,827],["后段 2 日","后段 1 日","中段","前段"])):
    a.add_patch(plt.Rectangle((x,259),16,16,fc=pal[i]))
    label(x+23,264,s,31,ha="left")

line(204.5,311,204.5,623)
line(195.5,613.5,1125,613.5)
for h in [0,.5,1]:
    y = 613.5-252*h
    line(195.5,y,204.5,y)
    label(179,y-2,f"{h:g}",34,ha="right")
label(103,467,"相对于最高值的比值",35,rotation=90)
for i in range(8):
    x = 204.5 + i*115
    line(x+115,613.5,x+115,623)
    label(x+60,640,"指标"+str([1,2,3,4,5,7,9,10][i]),34,ha="right",rotation=45,rotation_mode="anchor")
    for j in range(4):
        mid = x + 14.375 + 28.75*j
        h = values[i,j]*252
        y = 613.5 - h
        top = y-errors[i,j]*252
        a.bar(mid,h,width=23,bottom=y,color=pal[j])
        line(mid,top,mid,y)
        line(mid-2.75,top,mid+2.75,top)
        if j:
            label(mid,top-15,"*"*stars[i][j-1],22,"bold")

label(1374,257,"基准组",35,"bold",pal[4],ha="right")
label(1382,257,"/",35,"bold")
label(1390,257,"后段 2 日",35,"bold",pal[0],ha="left")
rng = np.random.default_rng(8579)
# 分布轮廓由对数横轴上的采样节点插值，再加入小幅相关起伏。
def density(xs,ys,c,alpha,noise):
    x = np.linspace(xs[0],xs[-1],600)
    y = PchipInterpolator(xs,ys)(x)
    y += gaussian_filter1d(rng.normal(size=x.size),2)*noise*np.sqrt(y/100)
    v = 607.5 - 3.10*np.clip(y,0,100)
    a.fill_between(x,v,607.5,color=c,alpha=alpha,linewidth=0)
    a.plot(x,v,color=c if c!= "#EFDF58" else "#D2CD0C",lw=.85)
density([1275,1291,1300,1306,1311,1316,1321,1327,1332,1337,1343,1350,1360],
        [0,1,5,13,27,49,76,98,85,53,21,4,0],pal[4],.42,2.5)
density([1308,1330,1350,1370,1385,1395,1406,1417,1427,1436,1441,1450,1461,1466,1472,1484,1494,1505,1515,1524,1540],
        [0,2,5,9,16,23,36,46,63,75,83,95,98,90,91,76,59,38,19,6,0],pal[0],.70,3.3)
for x in [1239.5,1564.5]:
    line(x,282,x,607.5,1,"#333333" if x<1500 else "#AAAAAA")
line(1239,282,1565,282,1)
line(1239,607.5,1565,607.5,1.6)
for k in range(11):
    y = 607.5-31*k
    line(1239-(5 if k%2==0 else 2),y,1239,y,1)
    if k%2==0:
        label(1231,y if k else y-7,str(k*10),19,ha="right")
for k in range(6):
    x = 1239.5 + 65*k
    line(x,608,x,613,1)
    label(np.clip(x,1257,1547),626,"$10^{%d}$"%(k+2),24)
    if k<5:
        for m in range(2,10):
            t = x + 65*np.log10(m)
            line(t,608,t,611,0.8)
label(1281,302,"0.0%",32,"bold",pal[4])
label(1513,302,"98.2%",32,"bold",pal[0])
label(1179,448,"相对频数",34,"bold",rotation=90)
label(1403,686,"信号 1 强度",32,"bold",pal[0])
line(1179,605,1179,546,3)
line(1244,689,1301,689,3)
for start,end in [((1179,351),(1179,292)),((1505,689),(1558,689))]:
    a.annotate("",xy=end,xytext=start,arrowprops=dict(arrowstyle="->",lw=1.5,mutation_scale=8,shrinkA=0,shrinkB=0))

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

