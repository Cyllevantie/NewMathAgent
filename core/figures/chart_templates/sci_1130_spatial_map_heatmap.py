# -*- coding: utf-8 -*-
"""四段观测期的浓度、生成速率及粒径谱。曲线和谱分布按图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.ticker import FixedLocator, NullFormatter
import numpy as np
from scipy.ndimage import gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams.update({"font.sans-serif": ["Microsoft YaHei", "SimHei", "PingFang SC",
                    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"],
                    "axes.unicode_minus": False, "svg.fonttype":"none",
                    "mathtext.fontset":"stix", "font.size":11, "axes.linewidth":.62})

def colors():
    pal = ["#d65758","#32a0a1","#000000"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        p = list(get_palette("auto"))
        pal = [p[i % len(p)] for i in range(3)]
    cmap = LinearSegmentedColormap.from_list("spectrum",["#7b96e8","#9cbff0","#abdaef","#d6bcb5","#f59779"])
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    return pal, cmap

# 对数纵轴上的折点读数，按各时段采样间隔排列
red = [
[301,300,297,296,292,295,294,292,290,289,290,291,288,289,290,288,286,290,287,286,286,285,288,289,286,288,284,285,287,285,285,284,285,285,284,286,284,282,283,283,282,282,283,281,282,280,281,281,281,281,280,279,282,280,279,280,280,279,278,278,278,280,279,278,276,279,278,277,278,278,281,276,276,279,277,277,277,278,278,275,278,276,279,276,278],
[295,290,289,285,282,278,281,283,275,278,275,278,277,276,274,276,276,274,271,275,273,271,273,271,272,273,273,276,271,275,273,271,273,273,270,269,274,271,273,271,272,272,270,272,274,272,271,273,273,271,270,273,271,271,272,267,275,268,271,271,272,268,274,270,271,273,272,273,271,274,273,270,271,273,273,272,270,273,271,273,271],
[296,292,288,284,283,282,279,277,278,275,277,272,269],
[291,287,282,273,277,272,272,270,267,267,269,266,267,266,262,265,264,263,266,263,264,263,262,263,262,260,261,260,260,263,259,263,261,259,260,263,260,257,260,259,259,262,260,264,260,262,260,261,263,259,262,260,255,261,262,260,262,262,263,261,263]]
teal = [[],
[297,299,291,292,297,296,304,309,286,292,300,288,286,295,291,300,293,289,287,294,292,291,290,280,287,292,294,282,288,281,284,283,285,285,282,286,272,286,276,281,280,275,275,277,282,283,286,282,277,276,284,269,274,271,273,276,264,278,265,275,267,268,279,271,264,263,271,278,262,272,268,267,274,267,267,262,270,261,265,271,256],
[214,217,217,219,215,214,221,214,217,215,224,216],
[136,138,139,138,139,140,142,150,143,135,139,146,133,144,139,141,137,139,142,137,138,137,136,136,140,139,142,137,139,149,143,140,143,138,135,145,137,131,136,144,133,139,135,147,133,142,143,134,135,134,141,138,133,144,140,137,146,143,137,144,135]]
rate = [[786,723,693,683,676,670,667,664,661,659,659,654,653,654,656,660,656],
        [812,761,741,737,729,719,714,711,710,712,712,709,709,711,709,707,707],
        [819,749,722,717,708,699,696,694,693,693,693,693,693,694,697],
        [819,769,751,733,709,699,692,689,693,698,696,696,699]]

def spectrum(i):
    """用主模态上缘、低粒径背景及分段缺测模拟分箱浓度。"""
    rng = np.random.default_rng(665+i)
    n = [43,40,34,30][i]
    x = np.linspace(0,1,n)
    y = np.linspace(0,1,86)[:,None]
    edge = np.interp(x,np.linspace(0,1,12),[
        [.03,.04,.02,.20,.25,.31,.34,.36,.41,.41,.44,.43],
        [.01,.04,.22,.23,.30,.36,.40,.41,.45,.45,.49,.52],
        [.16,.23,.20,.24,.30,.38,.43,.48,.51,.60,.62,.63],
        [.27,.20,.13,.18,.35,.32,.48,.57,.70,.78,.86,.94]][i])
    edge += rng.normal(0,.021,n)
    field = gaussian_filter(rng.normal(size=(86,n)),(4,.75))
    upper = np.maximum(0,(y-.69)*4.2)*[.03,.10,.98,1.05][i]
    z = -.12 + upper + .21*rng.normal(size=n) + field*1.25
    for _ in range(36):
        j = rng.integers(n)
        z[:,j] += rng.uniform(.35,1.45)*np.exp(-((y[:,0]-rng.random())/.13)**2)
    z = np.minimum(z,1.42)
    fill = 1/(1+np.exp((y-edge)/[.033,.044,.045,.054][i]))
    band = [3.0,2.79,2.78,2.57][i] - .35*(1-x)
    body = band - .75*np.exp(-((y-.085)/.065)**2) * (1+np.sin(x*23+i))*.67
    body += .32*field + .08*rng.normal(size=n)
    data = z*(1-fill)+body*fill
    data = np.maximum(data, 2.65-15*y+rng.normal(0,.22,n))
    for j in [[3,4,5,9,35],[0,12,22,32],[6,9,18],[1,2,8,12,25]][i]:
        data[:,j] -= np.exp(-((y[:,0]-.068)/.07)**2)*rng.uniform(.8,1.6)
    return np.linspace(0,1,n+1),np.geomspace(2,42,87),10**(1+np.clip(data,0,3))

def main():
    W,H=2158,1534
    fig=plt.figure(figsize=(W/150,H/150))
    fig.add_artist(plt.Rectangle((0,0),1,1,transform=fig.transFigure,fc="white",zorder=-10))
    (r,t,k),cmap=colors()
    def box(x,y,w,h):
        return fig.add_axes([x/W,1-(y+h)/H,w/W,h/H])
    for i,left in enumerate([123,634,1145,1663]):
        for row,(top,height) in enumerate([(50,395),(629,198),(1011,394)]):
            ax=box(left,top,355,height)
            ax.set_xlim(0,1)
            ax.set_yscale("log")
            ax.set_ylim([(1e6,1e9),(.3,5),(2,42)][row])
            if row<2:
                ax.spines[["right","top"]].set_visible(False)
            ax.tick_params(which="major",length=7,width=.62,pad=5)
            ax.tick_params(which="minor",length=3.6,width=.62)
            tick=np.array([[17,141,265],[44,177,311],[115,271],[0,178,355]][i])/355
            ax.set_xticks(tick,[["18:44","19:14","19:44"],["05:30","06:00","06:30"],
                               ["11:23","11:53"],["17:26","17:56","18:26"]][i])
            ax.xaxis.set_minor_locator(FixedLocator(tick[0]+np.arange(-4,13)*(tick[-1]-tick[0])/(4*(len(tick)-1))))
            ax.yaxis.set_minor_formatter(NullFormatter())
            for yoff,s in zip([[84,123],[73,113],[76,114]][row],["2022年9月%d日"%(19 if i==0 else 20),"时间（UTC）"]):
                fig.text((left+177.5)/W,1-(top+height+yoff)/H,s,ha="center",va="center")
            fig.text(([8,510,1022,1538][i]+(25 if row==2 and i>1 else 0))/W,1-[13,618,1005][row]/H,
                     chr(97+3*i+row),fontsize=15.5,weight="black",family="DejaVu Sans",va="center")
            ylabel=[r"浓度 ($\mathrm{cm}^{-3}$)",r"$J_{1.7}$ ($\mathrm{cm}^{-3}\ \mathrm{s}^{-1}$)","粒径 (nm)"][row]
            ax.set_ylabel(ylabel)
            ax.yaxis.set_label_coords(-.29 if row==2 else -.30,.5)
            if row==0:
                def line(seq,c,start=0,end=1):
                    if len(seq):
                        ax.plot(np.linspace(start,end,len(seq)),10**(9-(np.array(seq)-50)*3/395),color=c,lw=2)
                line(red[i],r,0,.18 if i==2 else 1)
                line(teal[i],t,0,.165 if i==2 else 1)
                if i==2:
                    line([265,262,264,263,266,263,261,262,262,264,261,263,262,264,261,262,261,260,263,263,262,264,266,265,259,260,262,259,265,259,259,258,264,262,262,263,265,262,263,261,263,261,260,262],r,.32,1)
                    line([201,209,202,207,211,211,201,207,202,207,208,210,205,212,206,201,206,203,207,209,205,213,208,209,206,214,210,203,203,201,215,202,206,198,202,205,206,199,202,201,204,201,208,206,209,199,209],t,.32,1)
                if i==1:
                    ax.legend(["组分甲","组分乙"],loc="upper right",frameon=False,handlelength=1.8,
                              handletextpad=.5,borderpad=.1,labelspacing=.15)
                dec=[1e6,1e7,1e8]
            elif row==1:
                a,b=[(4,338),(5,362),(0,355),(1,355)][i]
                ax.plot(np.linspace(a/355,b/355,len(rate[i])),10**((742-np.array(rate[i]))/162),color=k,lw=2,clip_on=False)
                if i==0:
                    ax.legend([r"实测值 $J_{1.7}$"],loc="lower right",frameon=False,handlelength=1.8,handletextpad=.45,borderpad=.1)
                dec=[.1]
            else:
                xx,yy,z=spectrum(i)
                mesh=ax.pcolormesh(xx,yy,z,norm=LogNorm(10,10000),cmap=cmap,shading="flat")
                ax.set_yticks([2,4,6,10,20,40],["2","4","6","10","2","4"])
                ax.yaxis.set_minor_locator(FixedLocator([3,5,7,8,9,30]))
                paths=[[(149,355,3.3,6.2)],[(85,336,2.8,7.8)],[(136,269,3.6,7.75),(283,355,8.02,10.9)],[(129,207,2.55,7.42),(210,324,8.2,19.6)]]
                for a,b,c,d in paths[i]:
                    ax.plot(np.linspace(a/355,b/355,100),np.linspace(c,d,100),lw=1.3,color=k)
                if i==0:
                    ax.legend(["增长速率拟合线"],framealpha=.8,edgecolor="none",loc="upper right",
                              borderaxespad=.28,borderpad=.15,handlelength=1.65,handletextpad=.45)
                label=r"$\mathrm{GR}_{3.2–8.0}$ = "+["3.5","5.3","9.8","22.3"][i]+r" nm h$^{-1}$"
                if i>=2:
                    label+="\n"+r"$\mathrm{GR}_{>8.0}$ = "+["12.4","35.7"][i-2]+r" nm h$^{-1}$"
                ax.text(.05,.775 if i<2 else .75,label,transform=ax.transAxes,va="center",bbox=dict(fc="white",ec="none",pad=2))
                continue
            ax.set_yticks([10*d for d in dec],[r"$10^{%d}$"%round(np.log10(10*d)) for d in dec])
            ax.tick_params(axis="y",which="major",pad=20)
            ax.yaxis.set_minor_locator(FixedLocator([n*d for d in dec+[dec[-1]*10] for n in range(2,10)]))
            for d in dec+[dec[-1]*10]:
                for m in [2,4,6]:
                    if ax.get_ylim()[0]<m*d<ax.get_ylim()[1]:
                        ax.text(-.064,m*d,str(m),ha="right",va="center",transform=ax.get_yaxis_transform())
    ca=box(2036,1007,18,386)
    bar=fig.colorbar(mesh,cax=ca)
    bar.set_label(r"$\mathrm{d}N/\mathrm{d}\log D_\mathrm{p}$ ($\mathrm{cm}^{-3}$)")
    out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=.01,facecolor="#FFFFFF")
    plt.close(fig)

if __name__=="__main__":
    main()


