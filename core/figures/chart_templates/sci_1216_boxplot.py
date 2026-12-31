# -*- coding: utf-8 -*-
"""五组配对信号的箱线图。统计量由参考图估读，保留其倒置负刻度。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon, PathPatch
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib.transforms import Affine2D
from matplotlib.colors import LinearSegmentedColormap
from scipy.interpolate import splprep, splev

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

red, gray, edge = "#ac0912", "#c6c6c6", "#3d3937"
gradient = LinearSegmentedColormap.from_list("impact", ["white", "#c16c53", "#b32a24", red, red])
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    palette = list(get_palette("auto"))
    red, gray, edge = (palette[i % len(palette)] for i in range(3))
    gradient = LinearSegmentedColormap.from_list("impact", ["white", red])
if os.getenv("NMA_FIG_CMAP"):
    gradient = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    if not (os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS")):
        red, gray = gradient(.12), gradient(.7)

fig = plt.figure(figsize=(8.28, 13.35))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 828), ylim=(1335, 0))
ax.axis("off")
ink = "#393939"

def line(x, y, color, width, **kwargs):
    ax.plot(x, y, color=color, lw=width*.72, solid_capstyle="butt",
            solid_joinstyle="miter", snap=False, **kwargs)

def label(x, y, text, size, color=ink, weight="normal", **kwargs):
    ax.text(x, y, text, ha="center", va="center", fontsize=.72*size,
            weight=weight, color=color, **kwargs)

def slanted(x, y, text, width, height, angle, color, bold=False):
    # 斜置长标签按真实字形排版，保持胶囊与文字的倾角一致。
    glyphs = TextPath((0, 0), text, size=40, prop=FontProperties(weight="bold" if bold else "normal"))
    box = glyphs.get_extents()
    transform = (Affine2D().translate(-box.x0-box.width/2, -box.y0-box.height/2)
                 .scale(width/box.width, -height/box.height).skew_deg(-9, 0)
                 .rotate_deg(-angle).translate(x, y))
    ax.add_patch(PathPatch(glyphs, transform=transform+ax.transData, fc=color, ec="none", zorder=5))

def symbol(points, color):
    curve, _ = splprep(np.asarray(points + points[:1]).T, s=2, per=True, k=3, u=np.arange(len(points)+1)/len(points))
    ax.add_patch(Polygon(np.array(splev(np.linspace(0, 1, 320), curve)).T,
                         fc=color, ec="#161616", lw=2.4, joinstyle="round"))

label(76, 77, "H", 60, "#161616", "bold")
symbol([(201,93),(206,101),(215,104),(223,106),(224,115),(232,122),(227,130),(222,137),(214,137),(210,139),(201,135),(194,143),(197,150),(205,156),(205,161),(208,169),(201,173),(197,169),(196,163),(189,161),(183,154),(182,149),(176,151),(175,147),(180,138),(176,136),(174,128),(181,122),(181,109),(189,97),(197,96)], red)
symbol([(615,80),(622,93),(634,94),(641,104),(641,118),(645,123),(645,127),(648,131),(645,149),(648,155),(647,160),(650,168),(644,172),(635,167),(627,168),(624,164),(615,163),(617,166),(605,185),(597,183),(599,174),(599,157),(604,146),(604,137),(608,131),(606,126),(607,121),(605,117),(607,110),(612,109),(616,114),(625,115),(633,117),(638,107),(634,98),(621,97),(614,88)], "#b3b3b3")
label(322, 146, "信号 12", 49, red, "bold")
label(514, 146, "通道 4", 49, "#555555", "bold")
line([425]*2, [126,174], "#181818", 3.3, ls=(0,(1.8,1.7)))

xs = np.linspace(252.3, 586.6, 5)
def ordinate(value):
    return 840.6 + 111.4*value

for x in xs:
    line([x,x], [252,925], "#f0f0f2", 2.7, zorder=0)
for t in np.arange(-5, 1, .5):
    y = ordinate(t)
    if t == 0:
        line([202,637], [y,y], "#222222", 2.6, ls=(0,(2.3,2.3)), zorder=0)
    else:
        line([202,637], [y,y], "#f0f0f2", 2.6 if t.is_integer() else 1.6, zorder=0)
    if t.is_integer():
        label(159 if t==0 else 151, y if t==0 else y+6, str(int(t)), 46, "#555555")
slanted(95, 553, "信号12结合富集度（以2为底的对数）", 662, 42, 90, ink)
# 上须、箱顶、中位数、箱底、下须
stats = [(-2.16,-1.09,-.29,.16,.58),(-3.185,-2.4,-1.426,-.75,-.267),
         (-4.65,-3.75,-2.085,-1.185,.155),(-5,-3.79,-2.295,-1.33,-.265),
         (-5,-3.045,-1.82,-.825,.16)]
for x, values in zip(xs, stats):
    top, q1, med, q3, bot = ordinate(np.array(values))
    line([x,x], [top,bot], edge, 2.8, zorder=1)
    ax.add_patch(Rectangle((x-31.25,q1),62.5,q3-q1,fc=gray,ec=edge,lw=2.05,zorder=2))
    line([x-31,x+31],[med,med],edge,5.4,zorder=3)

for y, left, right, bottom, gap, stars in [
    (270,298,569,485,543,[267]),(309,376.5,487,409,454,[294,322,351,379]),
    (388.5,458.5,402.6,409,295,[361,389,418]),(468,586.5,336,477,295,[465])]:
    line([252.3,252.3,gap-17],[left,y,y],red,3.4)
    line([gap+16,right,right],[y,y,bottom],red,3.4)
    for cy in stars:
        angles = np.arange(6)*np.pi/3
        for a in angles:
            ax.add_patch(Polygon([(gap,cy),(gap+13*np.sin(a-.23),cy+13*np.cos(a-.23)),
                                  (gap+13*np.sin(a+.23),cy+13*np.cos(a+.23))],fc=red,ec=red,lw=.35))

# 连续渐变用矢量色带绘制。
levels = np.linspace(0, 1, 420)
for u in levels:
    ax.add_patch(Rectangle((690.8,838-u*550),12.4,1.7,fc=gradient(u),ec="none"))
ax.add_patch(Polygon([(683.5,292),(697,260),(710,292),(697,287)],fc=gradient(1.),ec="none"))
slanted(746, 398, "影响程度增大", 275, 41, 90, ink)

for x,y in [(141,1225.5),(219.5,1221.5)]:
    ax.add_patch(Circle((x,y),24.3,fc=ink,ec="none"))
    line([x-5,x+5],[y+12.7,y-12.7],"white",6)
    if x>200:
        line([x-15,x+15],[y-5.8,y+5.8],"white",6)
    slanted(x+71,y-168,"对照（5×38）" if x<200 else "对照（6×58）",300,40,68,ink,True)
for x,y,w,text in [(383,1046,272,"工况甲1"),(481,1013,187,"1×22"),(561.5,1017,187,"7×24")]:
    tr = Affine2D().rotate_deg(-68).translate(x,y)
    ax.add_patch(FancyBboxPatch((-w/2,-30.5),w,61,boxstyle="round,pad=0,rounding_size=30.5",
                                ec=ink,fc="white",lw=1.65,transform=tr+ax.transData,zorder=4))
    slanted(x,y,text,w-58,43,68,"#514e4d",True)
slanted(492,1205,"数据来源",246,36,0,"#9d9d9d")
slanted(506,1254,"资料集，2018。",277,36,0,"#9d9d9d")
out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
out_png.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
plt.close(fig)

