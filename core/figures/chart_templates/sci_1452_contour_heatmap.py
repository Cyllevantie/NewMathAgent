# -*- coding: utf-8 -*-
"""双通道信号分布。密度轮廓是根据参考图估计的示意数据，标注沿用原图。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon
from scipy.interpolate import CubicSpline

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
    inks = ["#38af47", "#213f97", "#39309e", "#1c8f38"]
    ramp = ["#21479e", "#1254a2", "#006fb2", "#00a7cd", "#00b3ca", "#00ab86",
            "#04ac57", "#6eba3a", "#ffed20", "#ff9512", "#ef3724", "#e91829"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        ramp = list(get_palette("auto"))
        inks = [ramp[i % len(ramp)] for i in range(4)]
    name = os.getenv("NMA_FIG_CMAP", "").strip()
    return inks, plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("density", ramp)

plt.rcParams["savefig.pad_inches"] = 0.0
inks, cmap = _resolve_colors()
rng = np.random.default_rng(9000)
fig = plt.figure(figsize=(12.29, 6.58))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1229), ylim=(658, 0))
ax.set_axis_off()
black = "#231f20"

def line(x, y, width=1.7, color="black"):
    ax.plot(x, y, color=color, lw=width*.72, solid_capstyle="butt", zorder=5)

def label(x, y, s, size, color=black, bold=False, rot=0):
    ax.text(x, y, s, color=color, ha="center", va="center", fontsize=size*.72,
            rotation=rot, fontweight="bold" if bold else "normal",
            fontfamily=["Arial", "sans-serif"] if s.isascii() else "sans-serif", zorder=6)

def density(boundary, peaks):
    # 在估读的外缘内绘制二维相关高斯混合密度，使用分级等值面保留矢量路径。
    points = np.array(boundary + boundary[:1])
    knots = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    curve = CubicSpline(knots, points, bc_type="periodic")(np.arange(0, knots[-1], 1.4))
    curve += rng.normal(0, .54, curve.shape)
    clip = Polygon(curve, facecolor=cmap(0.), edgecolor="none", zorder=2)
    ax.add_patch(clip)
    x, y = np.meshgrid(*(np.arange(a-5, b+6, 1.5) for a, b in zip(points.min(0), points.max(0))))
    z = np.zeros_like(x)
    for cx, cy, sx, sy, r, amp in peaks:
        u, v = (x-cx)/sx, (y-cy)/sy
        z += amp*np.exp(-.5*(u*u+v*v-2*r*u*v)/(1-r*r))
    z *= 1+rng.normal(0, .012, z.shape)
    layers = ax.contourf(x, y, z, levels=np.linspace(.025, 1.2, 48), cmap=cmap,
                         vmin=0, vmax=1, zorder=3, antialiased=False)
    layers.set_clip_path(clip)

def specks(cx, cy, sx, sy, r, n):
    x, y = rng.multivariate_normal([cx, cy], [[sx*sx,r*sx*sy],[r*sx*sy,sy*sy]], n).T
    ax.scatter(x, y, s=1.45, color="black", lw=0, zorder=1)

for args in [(292,243,29,32,-.56,119),(240,426,2,23,0,16),(421,473,36,4,0,47),
             (468,456,19,12,0,10),(829,279,45,42,-.34,141),(771,349,25,23,-.1,42),
             (894,365,62,31,.1,71),(999,386,14,31,0,18)]:
    specks(*args)
line([410,423],[472,472],2.5,inks[1])
line([416,416],[467,477],1.5,inks[1])
density([(222,247),(235,222),(257,207),(294,198),(329,192),(339,206),(321,236),
         (294,277),(271,307),(255,345),(240,375),(230,353),(227,322),(221,288)],
        [(254,280,7.5,15,-.50,.66),(266,258,17,17,-.63,.47),(248,300,6,16,-.14,.24)])
density([(228,479),(230,459),(239,446),(250,459),(252,481),(241,489)],[(240,470,6,10,0,.025)])
density([(730,267),(750,237),(773,225),(797,207),(833,200),(867,202),(889,224),(895,261),
         (877,282),(850,304),(830,317),(818,320),(804,335),(788,322),(774,319),(779,337),
         (770,345),(753,330),(734,317),(729,298)],
        [(798,263,27,20,-.15,.396),(833,246,27,22,.13,.24)])
density([(713,465),(724,441),(736,424),(756,435),(774,428),(800,435),(817,415),(839,412),
         (860,370),(882,360),(890,344),(915,355),(934,338),(955,335),(963,348),(981,359),
         (981,387),(986,416),(1004,428),(1010,442),(1029,467),(1020,486),(980,497),
         (904,501),(827,499),(761,499),(727,498)],
        [(735,475,10,10,0,.77),(771,475,41,12,0,.39),(871,474,60,12,0,.51),
         (923,474,39,9,0,.48),(972,475,24,12,0,.26),(917,448,40,18,0,.16),(945,390,21,29,0,.052)])

xticks = [121,138,162,195,201,205,210,215,219,224,229,233,237,241,246,250,254,259,264,270,278,
          313,335,354,366,377,385,392,398,403,438,457,470,480,489,497,503,509,542]
yticks = [112,140,145,151,156,163,171,180,192,210,239,245,250,255,262,270,281,294,311,345,
          350,356,362,369,379,390,403,422,445,449,454,458,462,466,470,473,477,481,485,490,494,499,503,530]
for dx, title in [(0,"方案一的信号转移"),(493,"方案一与二联合信号转移")]:
    label(333+dx,67,title,36)
    line([554+dx,119+dx,119+dx,554+dx],[100,100,536.5,536.5])
    for x in xticks:
        major = x in (195,233,236,241,278,403,509)
        line([x+dx]*2,[537,546 if major else 542],3.3 if major else 1.45)
    for y in yticks:
        major = y in (140,239,345,445,472,475,477,503)
        line([106.5+dx if major else 113+dx,119+dx],[y,y],3.2 if major else 1.45)
    for gate in [[(148,147),(528,142.5),(528,234),(275,400),(148,400)],
                 [(276,408),(533,241),(552,239.5),(552,526),(278,528)]]:
        ax.add_patch(Polygon(np.array(gate)+[dx,0],facecolor="none", edgecolor=black,lw=1.9,zorder=4))
label(204,189,"98%",45,inks[0],True)
label(507,311,"1%",45,inks[1],True)
label(703,189,"14%",45,inks[0],True)
label(992,316,"70%",45,inks[1],True)
label(1110,320,"通道一与通道四 (%)",32,inks[2],rot=90)
line([1134.5]*2,[189,454],2,black)
label(1159,320,"通道一信号 (%)",32,inks[3],rot=90)
line([52,1059],[592,592],5.5,black)
ax.add_patch(Polygon([(1058,578),(1097,592),(1058,606)], color=black, lw=0))
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

