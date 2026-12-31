"""三面板信号分布与区段比较，按参考图估读，数据仅供演示。"""
import os, sys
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

blue, gray, red, orange = "#006cb9", "#939393", "#ff2526", "#ffab00"
if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
    blue, gray, red, orange = get_palette("auto")[:4]
cmap = (plt.get_cmap(os.environ["NMA_FIG_CMAP"]) if os.getenv("NMA_FIG_CMAP")
        else LinearSegmentedColormap.from_list("density", [blue,"#539abe","#82c5b3","#d9ee9e","#ffffab","#ffb775",red]))
rng = np.random.default_rng(8539)
fig = plt.figure(figsize=(800/72,247/72))
# Independent panels with shared baseline
def panel(left,right,top,letter,offset):
    ax = fig.add_axes([left/800,39/247,(right-left)/800,(208-top)/247])
    ax.set(xlim=(left,right),ylim=(208,top))
    for s in ("top","right"):
        ax.spines[s].set_visible(False)
    for s in ("bottom","left"):
        ax.spines[s].set_linewidth(1.45)
    ax.tick_params(length=2.3,width=1.1,labelsize=11,pad=1)
    fig.text(offset/800,1-4/247,letter,fontsize=15.5,va="top",weight="bold",family="DejaVu Sans")
    return ax

a = panel(46,227,27,"A",7)
a.set_xticks([72,120,195],["0",r"$10^3$",r"$10^4$"])
a.set_yticks([195,155,87,32],["0",r"$10^3$",r"$10^4$",r"$10^5$"])
a.set_xlabel("指标 01 信号",fontsize=12.5,labelpad=0)
a.set_ylabel("指标 02 相对强度",fontsize=12.5,labelpad=0)
# Tilted distribution flares at its low-intensity end
u,v = rng.normal(size=(2,17500))
y = 156+21*v
x = 176-.33*(y-156)+10.1*u
accept = (y < 193+.27*(x-140)-.008*(x-162)**2+rng.normal(0,1.8,len(x))) & (y>60)
density = np.exp(-.5*(u*u+v*v))**1.65
density += .36*np.exp(-.5*(((x-172)/10)**2+((y-181)/5)**2))
order = np.argsort(density)
order = order[accept[order]]
a.scatter(x[order],y[order],s=5.4,c=np.clip(density[order]+rng.normal(0,.045,len(order)),0,1),cmap=cmap,lw=0)
a.scatter(rng.uniform(71,142,140),183+rng.normal(0,6,140),c=blue,s=5,lw=0)
a.scatter([55,68,74,77,83,86,90,102,107,78,86,54,62,68,77,109,115,120,122,124,132],
          [70,65,52,59,72,52,68,70,74,81,88,194,188,155,149,153,146,152,134,128,146],s=5,c=blue,lw=0)
a.add_patch(plt.Rectangle((49,33),67,67,fill=False,lw=.8))
a.text(114,34,"0.01%",ha="right",va="top",fontsize=9.5)

b=panel(246,453,27,"B",245)
b.spines["left"].set_visible(False)
b.set_yticks([])
c=panel(516,792,27,"C",467)
for ax,locations,edges in [(b,[275,347,418],[267,275,278,422,441]),(c,[554,650,746],[542,554,558,751,776])]:
    ax.set_xticks(locations,["34.65","34.70","34.75"])
    ax.set_xlabel("区段坐标（百万单位）",fontsize=12.5,labelpad=1)
    for edge,col in zip(edges,[gray,red,red,orange,orange]):
        ax.axvline(edge,color=col,lw=.7,alpha=.9)
    ax.axvspan(*edges[3:],color=orange,alpha=.075,lw=0)
    for xx,label,col,align in [(edges[0]-1,"03",gray,"right"),(edges[1]+1,"01",red,"left"),(np.mean(edges[3:]),"02",orange,"center")]:
        ax.text(xx,25.8,label,ha=align,color=col,fontsize=9.8,va="bottom")
# Each row spans two solid intervals with a dotted gap
ends = [276,278,280,283,287,288,289,295,298,302,302,303,304,308,309,312,322,326,343,357,358,359,369,375,379,389,399,399,400,400,401,403,404,405,405,406,407,408,411,413,414,416,422,427,431]
for i,(end,row) in enumerate(zip(ends,np.linspace(30,207,len(ends)))):
    start=267 if i<32 else 246
    b.plot([246,end],[row,row],color=gray,lw=.9,ls=(0,(1.7,3)),zorder=0)
    b.hlines(row,end+2,453,color=gray,lw=1.1,zorder=0)
    b.hlines(row,246,start,color=gray,lw=1.1,zorder=0)
    b.scatter(end,row,c=blue,s=5.3,lw=0,zorder=3)

c.set_yticks(np.linspace(208,32,6),["0","10","20","30","40","50"])
c.set_ylabel("指标 02 的相对强度",fontsize=12.5,labelpad=1)
c.axhline(205,ls=(0,(3,3)),color=gray,lw=.85)
first=np.array([(556,149),(557,92),(558,96),(559,124),(565,118),(566,130),(572,87),(572,148),(573,69),(579,137),(584,114),(585,109),(590,141),(591,133),(592,109),(593,90),(598,94),(598,147),(602,141),(617,134),(622,121),(646,184),(665,155),(666,84),(667,125),(679,178),(689,182),(694,136),(708,143),(721,79),(721,116),(721,111),(723,36),(723,59),(725,164),(728,62),(729,138),(729,154),(730,164),(731,79),(731,114),(734,126),(739,84),(740,132),(740,181),(753,205),(758,207)])
second=np.array([(542,205),(550,167),(551,170),(551,192),(557,191),(556,149),(717,197),(720,201),(727,192),(733,190),(737,184),(742,182),(746,191),(751,192),(753,182),(755,177),(756,185),(759,167),(760,164),(761,188),(762,178),(763,169),(764,181),(765,167),(767,169),(768,174),(768,186),(770,179),(776,196),(777,199),(784,190),(785,195)])
c.scatter(*first.T,s=10,c=blue,lw=0)
c.scatter(*second.T,s=9,c=gray,edgecolors="black",lw=.65)
c.add_patch(plt.Rectangle((730,30),62,39,fc="white",ec="#eaeaea",alpha=.96,zorder=4))
c.text(761,37,"样本类型",fontsize=11,ha="center",va="center",zorder=5)
for row,col,lab in [(50,blue,"类型一"),(63,gray,"类型二")]:
    c.scatter(737,row,c=col,s=72,edgecolors="black",lw=.85,zorder=5)
    c.text(746,row,lab,fontsize=11,va="center",zorder=5)

out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
fig.savefig(out_png,dpi=240,bbox_inches="tight",facecolor="#FFFFFF")

