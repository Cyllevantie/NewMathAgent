# -*- coding: utf-8 -*-
"""四组双指标分布。散点为模拟数据，轮廓控制点根据参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                  "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

W, H = 461, 550
rng = np.random.default_rng(9057)
ink, a, b = "#000000", "#ff0066", "#666666"
if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
    palette = list(get_palette("auto"))
    ink, a, b = (palette[i % len(palette)] for i in (2, 0, 1))
if os.environ.get("NMA_FIG_CMAP"):
    ink = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(.24)

fig = plt.figure(figsize=(W/72, H/72))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0))
ax.axis("off")

def line(xs, ys, w=1, color=ink):
    ax.plot(xs, ys, color=color, lw=w, solid_capstyle="butt")

def label(x, y, s, size=19, align="center"):
    ax.text(x, y, s, fontsize=size, ha=align, va="center", color="black")

def rect(x, y, w, h):
    ax.add_patch(plt.Rectangle((x, y), w, h, ec=ink, lw=1.18, fill=False))

def symbol(x, y, first):
    c = a if first else b
    ax.add_patch(plt.Circle((x, y), 6.9, ec=c, lw=2.15, fill=False))
    if first:
        line([x,x],[y+7,y+13],2,c)
        line([x-3.3,x+3.3],[y+10,y+10],2,c)
    else:
        line([x+5,x+11],[y-5,y-11],2,c)
        line([x+6,x+11,x+11],[y-10,y-10,y-5],2,c)

# 左侧主峰、右侧低密度肩峰以及高值区域的位置
peaks = [(143,215,16,21,190,219,178,143),
         (304,208,15,25,348,208,343,147),
         (141,405,15,24,189,407,174,337),
         (303,397,14,24,351,397,339,340)]
# 各组最外层等高线沿顺时针方向的拐点
outlines = [
    [(127,214),(131,198),(141,194),(158,200),(171,203),(191,205),(203,211),
     (205,223),(198,229),(178,230),(165,230),(151,236),(136,232)],
    [(288,208),(292,187),(305,178),(318,176),(327,190),(339,195),(357,199),
     (363,206),(359,216),(341,219),(326,225),(311,233),(300,231),(292,222)],
    [(126,404),(131,387),(144,381),(157,386),(177,393),(196,397),(202,408),
     (196,416),(173,418),(158,422),(144,431),(134,426)],
    [(288,397),(292,379),(303,372),(315,376),(327,382),(347,384),(361,387),
     (365,399),(360,408),(342,409),(321,412),(309,421),(296,418)]]

def contour(points, width=.95, rough=.34):
    pts = np.array([*points, points[0]])
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    t = np.linspace(0, dist[-1], 180)
    xy = CubicSpline(dist, pts, bc_type="periodic")(t)
    noise = rng.normal(0, rough, xy.shape)
    xy += (noise + np.roll(noise, 1, axis=0))/2
    line(*xy.T, width)

def distribution(i, x, y):
    cx,cy,rx,ry,sx,sy,hx,hy = peaks[i]
    # 低密度尾部和离群点
    for n,mx,my,dx,dy,corr in [
            (510,cx+8,cy-5,11,13,-.15),(560,sx,sy,14,14,.05),
            (145,cx+17,cy-30,12,14,-.48),
            (43,hx,hy, [3,7,4,4][i],[6,4,5,4][i],-.55),
            (82,cx+30,cy-8,25,20,0)]:
        u,v = rng.standard_normal((2,n))
        px = mx+u*dx
        py = my+dy*(corr*u+np.sqrt(1-corr**2)*v)
        keep = ((px>x+2)&(px<x+155)&(py>y+2)&(py<y+155)&
                (((px-cx)/(rx+2))**2+((py-cy)/(ry+1))**2>1)&
                (((px-sx)/14)**2+((py-sy)/11)**2>1)&
                (((px-cx-26)/23)**2+((py-sy)/13)**2>1))
        ax.scatter(px[keep], py[keep], s=rng.uniform(.13,.55,keep.sum()),
                   color=ink, linewidths=0, alpha=.81)
    contour(outlines[i],1.15,.52)
    # 峰间鞍部逐渐收窄
    for k, reach in enumerate([sx-3 if i==1 else sx+3,cx+29]):
        r = ry*(.94-.1*k)
        m = rx*(.97-.1*k)
        q = 6-3*k
        contour([(cx-m,cy),(cx-8,cy-r*.86),(cx+4,cy-r),
                 (cx+19,sy-q-4),(reach-6,sy-q),(reach,sy),
                 (reach-6,sy+q*.78),(cx+20,sy+q+3),(cx+5,cy+r),
                 (cx-8,cy+r*.78)])
    theta = np.linspace(0, 2*np.pi, 175)
    for f in np.linspace(.97,.063,23)**1.15:
        t = theta
        dx = (rx+1)*np.cos(t) + 1.45*np.cos(2*t) + 2.7*np.sin(t)
        dy = (ry-1)*np.sin(t) + .75*np.sin(3*t) + (1-i)*np.cos(t)
        j = .25*np.sin(t*7+6*f)+.18*np.cos(t*13+3*f)
        line(cx+f*(dx+j), cy+f*(dy+j),.96)
    if i==2:
        line(hx+3.8*np.cos(theta)-2*np.sin(theta),hy+3.6*np.sin(theta),1.2)
    if i==1:
        ax.add_patch(plt.Circle((sx,sy-2),1.5,color=ink))

def horizontal_ticks(x,y):
    horizontal = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    for anchor,step in [(x+83.5,35.6),(x+119.1,32.8)]:
        for n in horizontal[2:-1]:
            p=anchor+step*np.log10(n)
            line([p,p],[y+157,y+160],.72)
    for p in [x+21.5,x+44.5,x+83.5,x+119.1,x+151.9]:
        line([p,p],[y+157,y+165],1.15)
    for dx in np.arange(-7,8):
        line([x+33.5+dx]*2,[y+157,y+165-abs(dx)*.8],.85)
    for offset,power in zip([33.5,83.5,119.1,151.9],[0,4,5,6]):
        label(x+offset,y+180,"0" if not power else rf"$\mathregular{{10^{power}}}$",19)

def vertical_ticks(x,y):
    for anchor,step in [(y+150,32),(y+105,33.5),(y+71.5,36.8),(y+34.7,31)]:
        for n in range(2,10):
            p=anchor-step*np.log10(n)
            line([x-3,x],[p,p],.7)
    for dy in np.arange(-6,7):
        line([x-8+abs(dy%5-2),x],[y+111+dy]*2,1)
    for off,s in zip([150,111,71.5,34.7,3.7],[r"−$\mathregular{10^4}$","0",r"$\mathregular{10^4}$",r"$\mathregular{10^5}$",r"$\mathregular{10^6}$"]):
        line([x-8,x],[y+off]*2,1.1)
        label(x-15,y+off,s,19,"right")

for idx,(x,y) in enumerate([(93.5,99.5),(256,99.5),(93.5,288.5),(256,288.5)]):
    distribution(idx,x,y)
    rect(x,y,157,157)
    rect(x+30.7,y+5.3,120.6,67.5 if idx!=3 else 65)
    label(x+147,y+22,["0.81","0.82","1.38","0.89"][idx],19,"right")
    if idx%2 == 0:
        vertical_ticks(x,y)
    if idx>1:
        horizontal_ticks(x,y)

label(92,52,"正向样本群",22,"left")
line([225,265],[60,60],1.7)
ax.fill([253,266,256],[55,61,60],color=ink,lw=0)
label(172,85,"载体对照组",22)
label(334,85,"非目标区对照",22)
for x in (109,265):
    label(x,275,"区组",21,"left")
symbol(172,271.5,True)
symbol(328,276,False)
label(90,500,"指标乙",22,"left")
line([166,391],[502,502],1.2)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

