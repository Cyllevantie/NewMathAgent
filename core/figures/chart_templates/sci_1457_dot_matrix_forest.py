# -*- coding: utf-8 -*-
"""分组频数与优势比。点阵保留原图半格，区间由对数坐标估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Wedge, Rectangle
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
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.85, .3, .6])
    return ["#ff6400", "#087d96", "#ffbf7b"]


orange, blue, peach = _resolve_colors()
width, height = 2816, 3569
scale = 3271 / width
pt = 72 * scale / 240
fig = plt.figure(figsize=(3271/240, 4146/240), dpi=240)
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, width), ylim=(height, 0))
ax.set_axis_off()


def label(x, y, s, size, color="black", ha="center", angle=0, weight="bold"):
    ax.text(x, y, s, ha=ha, va="center", rotation=angle, fontsize=size*pt,
            color=color, weight=weight)


def grid(x, y, step, stops):
    # stops 按行给出累计百分比，半格由两个半圆构成。
    hues = [orange, peach, blue] if len(stops) == 2 else [orange, blue]
    for i in range(100):
        center = (x + i%10*step, y + i//10*step)
        lo, hi = np.searchsorted(stops, [i+.25, i+.75])
        radius = step*.404
        if lo == hi:
            ax.add_patch(Circle(center, radius, fc=hues[lo], ec="none"))
        else:
            ax.add_patch(Wedge(center, radius, 90, 270, fc=hues[lo], ec="none"))
            ax.add_patch(Wedge(center, radius, -90, 90, fc=hues[hi], ec="none"))


for x,y,s in [(83,35,"A"),(1350,35,"C"),(83,2417,"B")]:
    label(x,y,s,52)
for x,y,w,h,words in [(4,173,32,23,("含甲型","仅乙型")), (1312,168,40,31,("Ⅱ型","Ⅰ型"))]:
    for k,col in enumerate((orange,blue)):
        yy = y+k*(36 if x==4 else 39)
        ax.add_patch(Rectangle((x,yy),w,h,fc=col))
        label(x+53,yy+h/2,words[k],37,ha="left",weight="normal")
for x,ys,word in [(264,[342,960,1584],"各类样本所占比例"),(1466,[354],"各类标记的出现频率"),
                  (1929,[977,1575],"各类标记的出现频率"),(471,[2776,3352],"各类样本所占比例")]:
    for y in ys:
        label(x,y,word,29 if x==471 else 35,angle=90)

# 左右两侧数据的分母分别为样本数和标记总数。
for panel,entries in [
    ("A", [
        (311,163.5,37.43,68,120,566,"基准组",1615,1054,65.5),
        (847.5,165,37.77,68,120,566,"观察组",27,20,74),
        (328.5,790.5,37.16,696,747,1186,"基准组 专项",320,136,42.5),
        (847.5,793,37.77,696,747,1186,"观察组 专项",9,7,78),
        (331,1415.5,37.42,1320,1372,1802,"基准组 其他",1295,918,71),
        (847.5,1417,37.77,1320,1372,1802,"观察组 其他",18,15,83.5)]),
    ("C", [
        (1529,162.5,39.26,63,116,561,"参照组",12188,4619,38),
        (1972,162.5,39.14,63,116,561,"基准组",3212,1352,42),
        (2443,162.5,39.14,63,116,561,"观察组",44,24,54.5),
        (1979,795.5,39.26,696,748,1191,"基准组 专项",634,402,63.5),
        (2443,796,39.26,696,748,1191,"观察组 专项",18,13,72),
        (1983,1410,38.4,1313,1366,1802,"基准组 其他",2578,950,37),
        (2443,1412.5,39.14,1313,1366,1802,"观察组 其他",26,11,42.5)])]:
    for x,y,step,head,sub,foot,title,n,count,stop in entries:
        cx = x + step*4.5
        grid(x,y,step,[stop])
        label(cx,head,title,54,"#181818")
        label(cx,sub,("样本总数" if panel=="A" else "标记总数")+f" = {n}",36)
        label(cx,foot,(f"含甲型的样本 {count} 个" if panel=="A" else f"Ⅱ型标记 {count} 个"),28,orange)

label(360,2530,"每个样本",27)
label(360,2566,"甲型标记数",27)
for k,(col,s) in enumerate(zip([orange,peach,blue],[">1","1","0"])):
    yy = 2612+44*k
    ax.add_patch(Rectangle((334,yy-8),37,16,fc=col,ec="#1b1b1b",lw=4*pt))
    label(396,yy,s,30,ha="left",weight="normal")

for x,y,step,title,n,count,stops in [
    (517,2597,38.64,"基准组 专项",152,25,[16.5,65]),
    (984.5,2596.5,38.48,"观察组 专项",9,4,[44.5,100]),
    (521,3176,37.93,"基准组 其他",720,252,[35,80]),
    (984.5,3178.5,37.93,"观察组 其他",18,10,[55.5,94.5])]:
    grid(x,y,step,stops)
    cx = x+step*4.5
    label(cx,y-99,title,56,"#181818")
    label(cx,y-42,f"样本总数 = {n}",29)
    label(cx,2985 if y<3000 else 3553,f"{count} 个样本含多个甲型标记",22,orange)


def line(x,y,x2,y2,lw=4.65,c="black"):
    ax.plot([x,x2],[y,y2],lw=lw*pt,color=c,solid_capstyle="round")


def forest(x0, x1, y0, bottom, first_power, last_power, heading, caption, px, rows, b=False):
    def project(ratio):
        return x0 + (np.log2(ratio)-first_power)*(x1-x0)/(last_power-first_power)
    mid = (x0+x1)/2
    label(mid,y0-35,heading,40)
    line(x0,y0,x0,bottom)
    line(x0-2,bottom,x1+4,bottom)
    for exponent in range(first_power,last_power+1):
        value = 2**exponent
        x = project(value)
        line(x,bottom,x,bottom+17)
        label(x,bottom+46,str(value),34 if b else 38)
    for y in np.arange(y0+3,bottom,32 if b else 37):
        line(project(1),y,project(1),min(y+14,bottom),6.5)
    for group,(y,low,ratio,high,p,py) in zip(["观察组 其他","观察组 专项","观察组"],rows):
        label(x0-23,y,group,35,ha="right")
        line(x0-18,y,x0,y)
        l,m,r = map(project,(low,ratio,high))
        lw = 6 if b else 7.2
        line(l,y,r,y,lw,orange)
        for v in (l,r):
            line(v,y-13,v,y+13,lw,orange)
        ax.add_patch(Rectangle((m-13,y-12.5),26,25,fc=orange,zorder=3))
        label(px,py,("p=" if b else "P=")+p,33 if b else 35,ha="left")
    label(mid,bottom+105,caption,35)
    label(mid,bottom+153,"以基准组为参照",35)


forest(476,994,1920,2139,-1,5,"含甲型","样本含一个甲型标记的优势比",1071,[
    (1966,.64,2.05,6.72,"0.25",1982),(2031,1.03,4.74,22.8,"0.035",2051),
    (2096,.66,1.52,3.81,"0.34",2116)])
forest(2148,2656,1925,2139,-1,3,"含Ⅱ型","样本含一个Ⅱ型标记的优势比",2560,[
    (1970,.555,1.256,2.78,"0.57",1980),(2033,.562,1.50,3.85,"0.44",2045),
    (2096,.90,1.65,2.98,"0.097",2109)])
forest(1909,2434,3011,3213,-2,4,"甲型标记数 > 1","样本含多个甲型标记的优势比",2481,[
    (3053,.89,2.32,5.78,"0.072",3053),(3113,1.17,4.07,14.95,"0.034",3105),
    (3173,1.09,2.31,4.82,"0.028",3159)],True)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

