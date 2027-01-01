# -*- coding: utf-8 -*-
"""双联分布及统计图。点云为合成分布，统计值按图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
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
W, H = 669, 670
unit = .72

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[k % len(palette)] for k in (1,0,0)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.1,.7,.8])
    return ["black", "#d71d26", "#f63120"]

def distribution(ax, col, black, red, rng):
    x = 143 + 307*col
    zero = x + 48
    def line(x1,y1,x2,y2,width=1.15):
        ax.plot([x1,x2],[y1,y2],lw=width*unit,c='black',solid_capstyle='butt')
    ax.add_patch(Rectangle((x,61.7),178.4,178,fill=False,lw=.88))
    labels = [r'$-10^{4}$','0',r'$10^{4}$',r'$10^{5}$',r'$10^{6}$']
    for i,(dx,y,label) in enumerate(zip([9,48,88,128,161],[230,190,151,111,77],labels)):
        line(x+dx,240,x+dx,245)
        line(x-5,y,x,y)
        ax.text(x+dx+[-12,-1,-6,-7,0][i],278 if i!=1 else 265,label,ha='center',va='center',rotation=45,fontsize=14.3)
        ax.text(x-14,y,label,ha='right',va='center',fontsize=17.5)
    for k in range(-1,5):
        for m in range(2,10):
            d=33*(k+np.log10(m))+6
            if 0<d<130:
                line(zero+d,240,zero+d,242.7,.92)
                line(x-3,190-d,x,190-d,.92)
                if d<39:
                    line(zero-d,240,zero-d,242.7,.92)
                    line(x-3,190+d,x,190+d,.92)
    for d in np.arange(-5,6,.65):
        line(zero+d,240,zero+d,243.6,.75)
        line(x-3.5,190+d,x,190+d,.75)
    ax.text(x-92,151,"指标03 信号强度",rotation=90,ha="center",va="center",fontsize=16.4,c="#231f20")
    ax.text(x+89,324,f"指标0{col+1} 信号强度",ha="center",va="center",fontsize=16.4,c="#231f20")

    # 用周期样条限定轮廓，再叠加离散散点与等密度环。
    def cloud(knots, tone, count):
        curve = CubicSpline(np.arange(len(knots)+1),knots+[knots[0]],bc_type='periodic')
        center = np.mean(knots,axis=0)
        count *= 3
        angle = rng.uniform(0,len(knots),count)
        radius = np.sqrt(rng.random((count,1)))*.91
        points = center+(curve(angle)-center)*radius
        rings = [center+(curve(np.linspace(0,len(knots),180))-center)*r for r in [.89,.97]]
        pts = np.vstack([points,*rings])
        pts += rng.normal(0,.35,pts.shape)
        ax.scatter(*np.round(pts).T,c=tone,s=2.15,marker='s',linewidths=0,zorder=2)
    if col==0:
        cloud([(195,151),(204,134),(216,122),(235,131),(248,153),(239,163),(215,165),(202,162)],black,2250)
        cloud([(207,135),(218,122),(234,115),(248,118),(253,131),(247,148),(233,155),(215,151)],red,1870)
        outliers=[(178,154),(232,134),(213,122),(196,144)]
        highlights=[(255,147),(256,152),(262,151),(265,149),(269,147),(248,116)]
        gate=(235,106.3,59.8,72.2)
    else:
        cloud([(501,135),(513,119),(531,115),(546,121),(549,133),(541,146),(521,152)],red,1750)
        cloud([(490,150),(498,132),(511,121),(529,127),(536,149),(531,164),(515,168),(497,162)],black,1990)
        outliers=[(554,147),(572,143),(550,144)]
        highlights=[(513,144),(550,116),(547,148),(555,126),(574,135)]
        gate=(527.3,104.8,72.3,71.2)
    for points,tone in [(outliers,black),(highlights,red)]:
        ax.scatter(*zip(*points),marker='s',s=4,c=[tone],linewidths=0,zorder=3)
    ax.add_patch(Rectangle(gate[:2],*gate[2:],fill=False,lw=.94,zorder=4))

def summary(ax,col,black,red):
    x=195.3+306*col
    base=574.3-1.5*col
    top=400.2-1.5*col
    maximum=[80,60][col]
    def y(v):
        return base-v*(base-top)/maximum
    def segment(a,b,c,d,tone='black'):
        ax.plot([a,c],[b,d],lw=.9,color=tone,solid_capstyle="butt")
    segment(x,top,x,base)
    segment(x,base,x+116.5,base)
    for v in range(0,maximum+1,20):
        segment(x-7,y(v),x,y(v))
        ax.text(x-18,y(v),str(v),fontsize=18,ha='right',va='center',color="#231f20")
    ax.text(x-76,(top+base)/2-14,f"指标0{col+1} 的占比 (%)",ha='center',va='center',rotation=90,fontsize=16.4,c="#231f20")
    ax.text(x+46,403,["0.0237","0.0070"][col],ha="center",va="center",fontsize=17.6,color="#231f20")
    samples = ([[5.6,6.9,0,0],[32,33,48.6,66.7]],[[5.7,7.6,0,2.3],[27.2,27.9,35.7,49.9]])[col]
    for group,(values,tone) in enumerate(zip(samples,[black,red])):
        cx=x+33+group*49.8
        segment(cx,base,cx,base+7.3)
        ax.text(cx-11,612,["甲组","乙组"][group],ha="center",va="center",rotation=45,fontsize=15.4,color="#231f20")
        mean=np.mean(values)
        error=np.std(values,ddof=1)/np.sqrt(len(values))
        segment(cx,y(mean-error),cx,y(mean+error),tone)
        for v in [mean-error,mean+error]:
            segment(cx-8.6,y(v),cx+8.6,y(v),tone)
        segment(cx-16.6,y(mean),cx+16.6,y(mean))
        offsets=[-11.3,11.3,0,0] if group else [-11.3,11.3,-11.3,11.3]
        ax.scatter(cx+np.array(offsets),y(np.array(values)),s=69,c=[tone],linewidths=0,zorder=4)

def main():
    fig=plt.figure(figsize=(W/100,H/100))
    ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
    ax.set_axis_off()
    ax.text(39,58,'c',fontsize=22.5,fontweight="bold",family='DejaVu Sans',color="#231f20")
    black,red,bright=colors()
    rng=np.random.default_rng(8565)
    for col in range(2):
        distribution(ax,col,black,red,rng)
        summary(ax,col,black,bright)
    out_png=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__=="__main__":
    main()

