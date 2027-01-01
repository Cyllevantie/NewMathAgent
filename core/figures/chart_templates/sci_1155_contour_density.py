# -*- coding: utf-8 -*-
"""双指标分区图，使用估读的混合分布模拟等密度线与离群点。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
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


def inks():
    point, line = "#080608", "#000000"
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        point, line = pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        line = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(0.5)
        if point == "#080608":
            point = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(0.25)
    return point, line


# 每项依次为峰值、中心横纵坐标、两个方向标准差、相关系数。
mixtures = [
    [(1,81,181,13.3,17,-.06), (.074,85,150,14,21,.1),
     (.037,102,113,20,18,.12), (.018,138,84,29,13,-.19),
     (.022,126,181,21,14,-.1), (.012,142,142,21,23,-.12)],
    [(1,81,177,13.7,19,-.04), (.175,102,165,24,22,-.44),
     (.156,92,114,16,22,-.04), (.157,131,94,24,21,-.28),
     (.129,161,82,12,17,.1), (.052,171,80,31,22,-.29),
     (.018,159,174,28,30,-.25), (.02,104,73,21,16,-.25)]
]


def distribution(ax, index, point, line):
    rng = np.random.default_rng(8686+index)
    y, x = np.mgrid[:271, :271]
    z = np.zeros_like(x, dtype=float)
    for height, cx, cy, sx, sy, r in mixtures[index]:
        u, v = (x-cx)/sx, (y-cy)/sy
        z += height*np.exp(-.5*(u*u+v*v-2*r*u*v)/(1-r*r))
    noise = gaussian_filter(rng.normal(size=z.shape), 5)
    z *= 1 + noise * [.45, 1.40][index] / (1 + 5*z)
    z /= z.max()
    if index == 0:
        levels = np.r_[.061, .121, .19, .26, np.linspace(.33,.974,23)]
    else:
        levels = np.r_[.041,.076,.115,.158,.201,np.linspace(.248,.978,19)]
    # 仅显示最外层等高线以外的稀疏观测。
    weight = np.where(z < levels[0], z, 0).ravel()
    loc = rng.choice(weight.size, [1280, 2070][index], p=weight/weight.sum())
    yy, xx = np.unravel_index(loc,z.shape)
    ax.scatter(xx, yy, s=3.55, marker='s', lw=0, color=point)
    ax.contour(x,y,z,levels=levels,colors=[line],linewidths=1.06)


def panel(fig, index):
    x0 = [124.5,463][index]
    ax = fig.add_axes([x0/809,116.5/485,270/809,270/485])
    ax.set(xlim=(0,270), ylim=(270,0),xticks=[], yticks=[])
    for sp in ax.spines.values():
        sp.set_linewidth(.74)
    distribution(ax,index,*inks())
    ax.axvline(114, color='k',lw=.84,zorder=4)
    ax.axhline(137, color='k',lw=.84,zorder=4)

    def label(x,y,s,ha='center',**kwargs):
        ax.text(x,y,s,ha=ha,va='center',fontsize=12.6,**kwargs)

    def tick(pos,length,vertical=False):
        a,b = [pos,pos],[270,270+length]
        if vertical:
            a,b = [0,-length],a
        ax.plot(a,b,c='k',lw=.68,clip_on=False,solid_capstyle='butt')

    for p in [65,71,75,78,80,82,84,86,88,91,95,100,109,121,132,142,149,155,161,166,201,218,230,240,247,254,260,265]:
        tick(p,4)
    for p in [4,18,29,37,46,50,56,62,69,78,91,109,126,141,146,150,154,158,163,168,174,176,178,179,181,183,185,188,193,198,204,209,214,220]:
        tick(p,3.7,True)
    for p,s in [(81,'0'),(171,'$10^{4}$'),(269,'$10^{5}$')]:
        tick(p,8)
        label(p,297,s,fontfamily="Arial" if s=="0" else "DejaVu Sans")
    for p,s in [(42,'$10^{4}$'),(137,'$10^{3}$'),(180,'0'),(223,'$-10^{3}$')]:
        tick(p,8,True)
        label(-15,p,s,'right',fontfamily='Arial')
    values = [('3.40','2.47','91.2','2.94'),('10.6','16.2','66.0','7.2')][index]
    for j,s in enumerate(values):
        label(5 if j%2==0 else 264,13 if j<2 else 256,s,'left' if j%2==0 else 'right',fontfamily='Arial')
    label(135,-25,['基准状态','状态二'][index])
    label(-74 if index==0 else 297,135,'指标02',rotation=90)
    if index==0:
        label(301,335,'指标01')


def main():
    fig = plt.figure(figsize=(809/120,485/120))
    for index in range(2):
        panel(fig,index)
    fig.text(41/809,1-53/485,'d',fontfamily='DejaVu Sans',weight='black',fontsize=18.5,va='center')
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(.015,.026,' ',fontsize=1)
    fig.text(.984,.972,' ',fontsize=1)
    fig.savefig(out_png,dpi=240,bbox_inches='tight',pad_inches=0.1,facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == "__main__":
    main()

