# -*- coding: utf-8 -*-
"""三城市温湿敏感性。散点为按参考图估读的分布模拟，仅供图形展示。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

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
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        return matplotlib.colors.LinearSegmentedColormap.from_list("custom", list(get_palette("auto")))
    return plt.get_cmap("YlOrRd")

rng = np.random.default_rng(8834)

def sample(i, future):
    # 按相对湿度分段拟合散点中心和离散程度。
    n = 245
    z = rng.standard_normal(n)
    if i == 0:
        x = 13 + 79*rng.beta(2.2, 1.68, n)
        knots = [13,30,40,50,60,70,75,80,85,92]
        if future:
            center = [1.5,1.6,1.78,1.98,2.34,2.75,3.15,3.8,4.45,5.0]
            spread = [.12,.14,.16,.16,.18,.21,.30,.48,.64,.83]
            y = np.interp(x,knots,center)+np.interp(x,knots,spread)*z
            y += rng.exponential(.52,n)*(rng.random(n)<.26)
            x = np.r_[x,56,67.7,78,86.5,92,90,58,66,17,17,17]
            y = np.r_[y,6.42,5.92,6.42,6.75,6.55,6.0,4.14,4.45,1.43,1.6,1.82]
            t = 43-.095*x+.75*(3-y)
        else:
            center = [1.2,1.23,1.28,1.4,1.55,1.8,2.1,2.35,2.76,3.4]
            spread = [.05,.07,.08,.07,.08,.11,.14,.24,.37,.5]
            y = np.interp(x,knots,center)+np.interp(x,knots,spread)*z
            y += rng.exponential(.32,n)*(rng.random(n)<.09)
            x = np.r_[x,14,71,88,89,90,86,87,70]
            y = np.r_[y,1.21,5.28,6.07,6.42,3.64,3.76,3.33,3.22]
            t = 39-.058*x-.8*y
    elif i == 1:
        if future:
            x = 48+47*rng.beta(2.9,1.28,n)
            upper = rng.random(n)<.64
            y = np.where(upper,.119+.0008*(x-64)+.091*np.exp((x-87)/5.2)+.011*z,
                         .111-.0015*(x-57)+.034*z+.0012*np.maximum(0,x-84)**2)
            x = np.r_[x,35.4,53,56.7,60.4,91,94]
            y = np.r_[y,.115,.126,.123,.141,.188,.171]
            t = 38-.134*x+14*(y-.1)
        else:
            x = 43+52*rng.beta(2.3,1.7,n)
            y = .016+.000052*(x-80)**2+(.013+.016*np.maximum(x-66,0)/24)*z
            y += rng.exponential(.022,n)*(rng.random(n)<.34)
            y = np.abs(y)+.001
            y = np.minimum(y,.103-rng.random(n)*.009)
            x = np.r_[x,45.5,47.3,51.4,50.5,93]
            y = np.r_[y,.09,.078,.043,.066,.053]
            t = 31-.113*x+56*y
    else:
        # 高湿度端斜率陡增，按纵向分层抽样。
        q = np.sort(rng.random(n))
        y = np.interp(q,[0,.12,.26,.47,.72,.9,.98,1],
                      [.145,.17,.28,.57,.94,1.26,1.59,1.92])
        x = np.interp(y,[.145,.155,.17,.21,.28,.4,.56,.78,1,1.3,1.9],
                      [49,57,67,74,79,83,86,89,90,91.5,92.5])+z*1.44
        x += -1 if future else 1.1
        y += (.009 if future else -.022)+rng.normal(0,.011,n)
        if future:
            x = np.r_[x,44.7,46.6,51,90.3,93.6]
            y = np.r_[y,.15,.16,.138,1.87,1.83]
        else:
            x = np.r_[x,50.5,54,58,59,93,94]
            y = np.r_[y,.128,.12,.113,.116,1.94,1.7]
        t = 44-.132*x-1.45*y+1.5*future
    return x,y,t+rng.normal(0,.66,len(x))

def main():
    fig = plt.figure(figsize=(1756/144,501/144))
    cmap = _resolve_colors()
    norm = matplotlib.colors.Normalize(15,44.5)
    titles = ["阿联酋，迪拜","巴西，圣保罗","缅甸，仰光"]
    for i,left in enumerate([95,662.5,1233]):
        ax = fig.add_axes([left/1756,87/523,396.3/1756,393.7/523],facecolor="#d2d2d2")
        for future in [False,True]:
            x,y,t = sample(i,future)
            if future:
                ax.scatter(x,y,c=cmap(norm(t)),s=16,alpha=.59,linewidths=0)
            else:
                ax.scatter(x,y,edgecolors=cmap(norm(t)),s=14,facecolors="none",marker="D",linewidths=.56)
        ax.set_xlim(0,100)
        ax.set_ylim(*[(.77,6.8),(-.0125,.273),(.023,1.966)][i])
        ax.set_xticks(np.arange(0,101,20))
        ax.set_yticks([np.arange(1,7),np.arange(0,.26,.05),np.arange(.25,1.8,.25)][i])
        if i == 1:
            ax.yaxis.set_major_formatter(lambda val,p: "0" if val==0 else f"{val:.2f}")
        for spine in ax.spines.values():
            spine.set_linewidth(.65)
        ax.tick_params(length=6.6,width=.65,pad=4.9,labelsize=11.3)
        ax.set_title(titles[i],fontsize=12.4,pad=5.2)
        ax.set_xlabel("相对湿度 (%)",fontsize=12.2,labelpad=5)
        ax.set_ylabel(r"$Q_{\mathrm{c}}$–$T_{\mathrm{u}}$ 敏感性 (W m$^{-2}$ K$^{-1}$)",fontsize=13.5,labelpad=4)
        fig.text([0,531,1100][i]/1756,1-16/523,"abc"[i],fontsize=19.6,weight="bold",family="DejaVu Sans",va="center")
        if i==0:
            handles=[Line2D([],[],marker=m,ms=4,markerfacecolor=f,markeredgecolor=e,markeredgewidth=.65,ls="none")
                     for m,f,e in [("D","none","#333333"),("o","#696969","#696969")]]
            ax.legend(handles,["2015–2024","2090–2099"],loc="upper left",fontsize=11,
                      frameon=False,handlelength=1.05,handletextpad=.34,labelspacing=.12,borderpad=.05)
    cax = fig.add_axes([1674.5/1756,84/523,22.6/1756,391.5/523])
    bar = fig.colorbar(plt.cm.ScalarMappable(cmap=cmap,norm=norm),cax=cax,ticks=np.arange(20,41,5))
    bar.outline.set_linewidth(.65)
    cax.tick_params(length=6.7,width=.65,pad=4.8,labelsize=11.3)
    cax.set_title(r"$T_{\mathrm{u}}$ (°C)",loc="left",fontsize=12.6,pad=8)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(.005,.005," ",fontsize=1)
    fig.text(.995,.995," ",fontsize=1)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.01,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()


