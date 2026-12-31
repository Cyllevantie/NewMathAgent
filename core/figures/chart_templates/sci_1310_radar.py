# -*- coding: utf-8 -*-
"""十一组独立刻度的准确率比较。半径由参考图估读，刻度为原图的舍入显示值。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 从正上方顺时针排列，各行由内至外。
TICKS = np.array([
    [43,45,47,49], [42,44,46,48], [16,32,48,64], [41,43,45,47],
    [12,14,16,18], [33,36,39,42], [71,73,74,76], [60,61,62,63],
    [46,48,50,52], [32,35,38,41], [75,77,79,82]
])
SCORES = np.array([
    [.841,.798,.859,.827,.777,.738,.819,.842,.815,.845,.845],
    [.667,.415,.659,.804,.718,.562,.657,.607,.659,.736,.693]
])
LABELS = ['场景集','纹理集','地表影像集','食品图像集','飞行器图像集',
          '车辆图像集','花卉图像集','宠物图像集','动作集','通用图像集','物体图像集']
POSITIONS = [(271,49),(368,74),(459,142),(479,250),(436,346),(320,395),
             (218,395),(116,346),(78,250),(87,142),(174,74)]

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.18,.85])
    return "#2062a8", "#ef7900"

def main():
    blue, orange = colors()
    fig = plt.figure(figsize=(6.09,4.72))
    ax = fig.add_axes([0,0,1,1], xlim=(0,609), ylim=(472,0))
    ax.set_axis_off()
    center = np.array([271.2,224.5])
    angles = np.arange(len(TICKS))*2*np.pi/len(TICKS)
    spokes = 155.3*np.column_stack((np.sin(angles),-np.cos(angles)))

    def vertices(radius):
        return center + spokes * np.asarray(radius).reshape(-1,1)

    def label(x,y,s,px=16,**kw):
        ax.text(x,y,s,fontsize=px*.72,ha="center",va="center",**kw)

    for r, shade in zip([1,.75,.5,.25],['#f6f6f6','#eaeaea','#dedede','#eaeaea']):
        ax.fill(*vertices(r).T,color=shade,lw=0)
    for point in vertices(1):
        ax.plot(*np.stack([center,point]).T,color='#dadada',lw=.5,zorder=1)
    for values, color, opacity in zip(SCORES,[blue,orange],[.155,.315]):
        ax.fill(*vertices(values).T,color=color,alpha=opacity,lw=0)
    for values, color, style in zip(SCORES,[blue,orange],['-',(0,(3.7,1.6))]):
        path = vertices(values)
        ax.plot(*np.vstack([path,path[0]]).T,color=color,lw=3.6,ls=style,
                solid_joinstyle='round',dash_joinstyle='round')
    for j in range(4):
        for (x,y),n in zip(vertices((j+1)/4),TICKS[:,j]):
            label(x,y-1.5,str(n),18,fontfamily="STIXGeneral",color="#786f6c",alpha=.78)
    for pos,name in zip(POSITIONS,LABELS):
        label(*pos,name,15.5,weight="bold",color="#181516")
    ax.add_patch(FancyBboxPatch((438.6,46.8),129.5,40.2,boxstyle="round,pad=0,rounding_size=3",
                              facecolor="white",edgecolor="#e4e3e3",lw=.7))
    for y,color,style,name in [(57.8,blue,'-','增强方法'),(75.8,orange,'--','基准方法')]:
        ax.plot([443.3,471.5],[y,y],color=color,ls=style,lw=2.55,solid_capstyle='butt')
        label(512,y,name,14.5,weight='bold',color='#181516')
    label(267,420,'(b) 基准方法与增强方法在各数据集上的平均准确率',16.3,
          weight='bold',color='#181516')
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()

