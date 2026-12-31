# -*- coding: utf-8 -*-
"""双通道门控与分组统计。点云及样本值根据参考图估读，仅用于图形展示。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from scipy.ndimage import gaussian_filter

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
plt.rcParams["savefig.pad_inches"] = 0

ink, accent = "#000000", "#FF2D0A"
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = list(get_palette("auto"))
    ink, accent = palette[0], palette[1 % len(palette)]
elif os.getenv("NMA_FIG_CMAP"):
    cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    ink, accent = cmap(.2), cmap(.8)

W, H, scale = 773, 439, .6
fig = plt.figure(figsize=(W*scale/72, H*scale/72))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0))
ax.set_axis_off()
rng = np.random.default_rng(8987)

def label(x, y, s, size=20, rotation=0, **kwargs):
    ax.text(x, y, s, fontsize=size*scale, va='center', ha='center',
            rotation=rotation, zorder=6, **kwargs)

def line(x, y, width=1.25, color='black'):
    ax.plot(x, y, lw=width*scale, color=color, solid_capstyle='butt', zorder=4)

def frame(x, y, w, h, color='black'):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=color, lw=1.3*scale, zorder=4))

# 以面板左上角为原点，叠加紧密主簇、稀疏外缘及次簇。
def cloud(left, group):
    mixtures = [
        [(6800,44,137,5,2.7,-.1), (2700,60,137,8,2.4,.04),
         (500,49,137,6,5,.05), (54,49,134,8,13,-.06)],
        [(6900,50,136,7,4,-.24), (2100,62,133,10,5,-.25),
         (1200,57,140,11,10,-.08), (500,49,146,7,6,-.16),
         (380,57,102,11,17,-.35), (120,78,105,10,21,-.12)]
    ]
    points = []
    for count, x, y, sx, sy, corr in mixtures[group]:
        u, v = rng.normal(size=(2,count))
        points.append((x+sx*u, y+sy*(corr*u+np.sqrt(1-corr*corr)*v)))
    X, Y = np.hstack(points)
    mask = (Y > 1) & (Y < 191)
    ax.scatter(left+X[mask], 123+Y[mask], s=(.86*scale)**2, c=ink, lw=0, marker='s', zorder=1)
    density = gaussian_filter(np.histogram2d(Y, X, bins=192, range=((0,192),(0,192)))[0], 1.15)
    gx = np.arange(192)+.5
    levels = np.array([.035,.055,.09,.135,.2,.29,.4,.55,.7,.84])*density.max()
    ax.contourf(left+gx, 123+gx, density, levels=[levels[0],density.max()+1], colors='white')
    ax.contour(left+gx, 123+gx, density, levels=levels, colors=[ink], linewidths=1.19*scale)
    ax.contourf(left+gx, 123+gx, density, levels=[levels[4-group],density.max()+1], colors=[ink])

major = [7,46,85,137,182]
ticks = [0,3,7,11,15,19,22,25,28,31,34,37,39,41,43,44,46,48,50,52,54,57,60,63,67,71,75,79,82,85]
for lo, hi in [(85,137),(137,182),(182,227)]:
    ticks.extend(lo+(hi-lo)*np.log10(np.arange(2,11)))
numbers = [r'$\mathregular{10^{-3}}$', '0', r'$\mathregular{10^{3}}$', r'$\mathregular{10^{4}}$', r'$\mathregular{10^{5}}$']
groups = ['对照','实验']
for j, left in enumerate([120,322]):
    cloud(left,j)
    frame(left,123,193,192)
    frame(left+63,166,60.5,83.5)
    label(left+92,181,['0.013','3.29'][j],20)
    label(left+73,147,'指标01$^{+}$ 指标02$^{+}$',17.5)
    label(left+160,297,groups[j],19)
    for pos in ticks:
        if pos <= 192:
            length = 5.5 if min(abs(p-pos) for p in major)<.1 else 3
            line([left+pos]*2,[315,315+length],1)
    for t in ticks:
        pos = np.interp(t, [0,7,46,85,137,182,227], [194,186,136,87,50,14,-22])
        if 0 <= pos <= 192:
            length = 5.5 if min(abs(p-t) for p in major)<.1 else 3
            line([left-length,left],[123+pos]*2,1)
for x, y, s in zip(major,[309,259,210,173,137],numbers):
    label(120+x,339,s,19)
    label(99 if s=='0' else 91,y,s,19)
label(317,102,'指标03  指标04  信号05$^{+}$  目标群',18)
label(49,219,'指标02（通道07）–信号06',18,90)
label(317,369,'指标01–通道08',19)
label(44,52,'i',32,weight='bold',fontfamily='DejaVu Sans')

# 各组散点、均值和均值标准误。
bottom, unit = 338.5, 63.8
line([629,629],[83,bottom])
line([619,705],[bottom,bottom])
for k in range(5):
    y = bottom-unit*k
    line([619,629],[y,y])
    label(606,y,str(k),19)
for j, (x, values, color) in enumerate([(650,[.01,.4,.64,.7],ink),(683,[1.8,1.92,2.78,3.3],accent)]):
    v = np.array(values)
    mean, err = v.mean()*unit, v.std(ddof=1)*unit/2
    frame(x-9.5,bottom-mean,19,mean,color)
    line([x,x],[bottom-mean-err,bottom-mean+err],1.25,color)
    for sign in [-1,1]:
        line([x-6,x+6],[bottom-mean+sign*err]*2,1.25,color)
    ax.scatter(x+np.array([[0,0,-5,6],[-6,5,0,0]][j]),bottom-v*unit,s=(10.5*scale)**2,c=color,linewidths=0,zorder=5)
    line([x,x],[bottom,349])
    label(x-16+(j-.5)*5,376,groups[j],16,45)
line([650,650,683,683],[280,98,98,114],1.65)
label(684,76,r'$\mathregular{P = 0.0286}$',20)
label(546,210,'指标01$^{+}$ 指标02$^{+}$',18,90)
label(572,210,'占信号05$^{+}$ 目标群的比例（%）',17,90)

out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
plt.close(fig)

