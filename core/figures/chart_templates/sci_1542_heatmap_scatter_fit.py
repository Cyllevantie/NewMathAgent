# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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
plt.rcParams["savefig.pad_inches"] = 0

# 采用原图版面单位，绘制时等比例放大两倍。
def colors():
    scale = ["#224fa7", "#1756ab", "#008993", "#39aec0", "#62ae48",
             "#9db735", "#e4ca46", "#eb8b31", "#cf4520"]
    red, green = "#ff1821", "#008e49"
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        scale = list(get_palette("auto"))
        red, green = scale[:2]
    name = os.getenv("NMA_FIG_CMAP", "").strip()
    cmap = plt.get_cmap(name) if name else LinearSegmentedColormap.from_list("density", scale)
    return red, green, cmap

def cloud():
    """按四区占比合成点云，密度由局部计数决定。"""
    rng = np.random.default_rng(9093)
    def component(n, x, y, sx, sy, rho, right=False, lower=False):
        a, b = rng.normal(size=(2, 5*n))
        u = x + sx*a
        v = y + sy*(rho*a + np.sqrt(1-rho*rho)*b)
        keep = ((u > 291) == right) & ((v > 302) == lower) & (u < 490) & (v > 87)
        return np.column_stack((np.maximum(u[keep][:n],143), np.minimum(v[keep][:n],440)))
    # 每个分区内分别拟合主峰、肩部与稀疏离群点。
    samples = np.vstack([
        component(8050,223,246,16,20,-.32),
        component(2300,217,251,31,23,-.19),
        component(625,180,258,20,12,-.17),
        component(410,259,247,24,18,-.14),
        component(333,324,246,17,21,.08,True),
        component(87,332,242,37,24,-.15,True),
        component(1370,211,344,15,32,-.08,False,True),
        component(1540,198,463,29,18,.04,False,True),
        component(255,207,350,42,48,-.03,False,True),
        component(24,312,468,39,28,0,True,True),
        component(6,356,349,52,27,.1,True,True),
    ])
    x, y = samples.T
    # 模拟低值端的离散信号台阶和下限截断。
    y[y>376] = 441 - 81*np.log10(np.maximum(1, np.round(10**((441-y[y>376])/81))))
    y = np.minimum(y,440)
    idx = np.floor(np.array([x,y])/2.45).astype(int)
    bins, inv, counts = np.unique(idx.T, axis=0, return_inverse=True, return_counts=True)
    weight = counts[inv.ravel()]
    intensity = np.clip(((weight-1)/33)**.52,0,1)
    order = rng.permutation(len(x))
    return x[order],y[order],intensity[order]

def main():
    red, green, cmap = colors()
    fig = plt.figure(figsize=(534/120,563/120))
    ax = fig.add_axes([0,0,1,1],xlim=(0,534),ylim=(563,0))
    ax.set_axis_off()
    def line(x,y,w=3):
        ax.plot(x,y,color="#070506",lw=w*.6,solid_capstyle="butt",zorder=3)
    def label(x,y,s,size=25,color="black",**kw):
        ax.text(x,y,s,fontsize=size*.6,color=color,ha="center",va="center",zorder=5,**kw)
    x,y,c = cloud()
    ax.scatter(x,y,s=(5.3*.6)**2,marker="s",c=c,cmap=cmap,vmin=0,vmax=1,linewidths=0)
    line([137,492,492,137,137],[84.5,84.5,442,442,84.5],3.3)
    line([291,291],[85,442],3.2)
    line([137,492],[302,302],3.3)
    for k in range(6):
        for m in range(1,10):
            pos = k+np.log10(m)
            xx, yy = 99+72.55*pos, 441-80.9*pos
            major = m == 1
            length = 10 if major else (7 if m==5 else 4.5)
            width = 3 if major else 1.65
            if 139 < xx < 490:
                line([xx,xx],[442,442+length],width)
                if major:
                    label(xx-2,474,"10",fontfamily="Arial")
                    label(xx+18,466,str(k),16.5,fontfamily="Arial")
            if 86 < yy <= 441:
                line([137-length,137],[yy,yy],width)
                if major:
                    label(97,yy-2,"10",color="#2f1b19",fontfamily="Arial")
                    label(115,yy-11,str(k),16.5,color="#2f1b19",fontfamily="Arial")
    for xx,yy,s in [(179,104,"75.9%"),(452,104,"2.8%"),(179,426,"21.1%"),(452,426,"0.2%")]:
        label(xx,yy,s,25.5,fontfamily="Arial")
    label(413,145,"甲项$^{+}$",25,red)
    label(413,175,"乙项$^{+}$",25,green)
    label(49,48,"戊",26,"#301c19",fontweight="bold")
    for dx,dy in [(191,0),(0,-145)]:
        ax.arrow(56,515,dx,dy,width=2.2,head_width=12,head_length=15,
                 length_includes_head=True,overhang=.38,fc="black",lw=0)
    label(285,514,"乙项-",24)
    label(351,514,"信号二",24,green)
    label(56,304,"甲项指标-",24,rotation=90)
    label(56,190,"第一信号",24,red,rotation=90)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()

