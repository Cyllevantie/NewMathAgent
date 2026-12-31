# -*- coding: utf-8 -*-
"""双工况运动轨迹。路径、统计值和样本位置均按参考图估读。"""
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return pal[0], pal[1 % len(pal)]
    if os.getenv("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(.8), cmap(.25)
    return "#ff1010", "#616161"

# 两个场地使用相同的局部坐标，原点位于左上角。
paths = [
    [(20,13),(33,15),(39,20),(42,31),(49,36),(72,41),(105,36),(113,26),(119,20),(135,13),(157,16),(183,28),(193,42),(190,81),(182,62),(170,46),(143,37),(116,40),(102,38),(78,45),(30,65),(17,73),(26,69),(42,75),(92,90),(113,101),(125,101),(119,94),(127,91),(123,88),(104,102),(99,108),(105,107),(94,139),(87,139),(85,147),(119,166),(128,183),(146,194),(161,192),(181,151),(189,119),(183,108),(173,92),(162,76),(131,40),(56,54),(32,39),(26,24),(20,23),(13,43),(26,96),(36,119),(14,187),(20,182),(19,139),(11,117),(72,118),(106,125),(141,141),(161,159),(174,188),(131,193),(111,190),(83,190),(46,172),(42,165),(39,137),(34,120),(42,93),(42,73),(30,43),(28,70),(21,101),(22,132),(26,152),(47,130),(74,74),(96,48),(111,37),(123,38),(133,52),(130,63),(121,74),(106,74),(88,59),(83,64),(93,68),(92,77),(99,94),(121,89),(139,99),(158,64),(174,34),(190,32),(191,54),(169,80),(150,97),(136,101),(124,129),(115,145),(120,167),(145,175),(163,193),(126,177),(116,166),(84,174),(54,190),(29,191),(10,187),(18,152),(20,98),(12,73),(7,60),(10,44),(25,33),(56,20),(85,18),(154,26),(170,23),(190,36),(193,85),(184,127),(176,144),(169,165),(147,188),(127,172),(108,156),(92,119),(77,100),(66,97),(39,98),(20,115),(19,150),(27,187)],
    [(6,190),(23,155),(54,103),(49,82),(54,68),(71,76),(56,77),(64,86),(46,67),(30,98),(40,139),(36,164),(79,162),(100,171),(138,170),(160,186),(132,193),(111,184),(84,183),(31,171),(47,153),(48,91),(74,46),(104,47),(106,21),(91,43),(72,55),(75,73),(90,64),(101,62),(96,82),(104,119),(104,150),(67,167),(31,180),(9,184),(29,122),(34,99),(68,120),(120,130),(149,129),(183,137),(179,110),(168,94),(143,91),(123,80),(99,99),(81,92),(43,91),(31,81),(28,57),(97,44),(113,44),(154,53),(139,86),(111,127),(116,122),(141,127),(141,109),(147,56),(159,32),(175,29),(191,15),(153,19),(129,39),(93,55),(56,61),(38,42),(35,35),(63,39),(82,47),(66,25),(34,12),(43,54),(50,74),(30,112),(20,106),(31,153),(28,184),(11,193),(33,187),(72,169),(93,183),(123,175),(159,176),(146,146),(125,116),(112,95),(96,65),(91,43),(110,30),(139,38),(154,28),(143,76),(135,113),(141,153),(127,184),(163,189),(177,175),(182,160),(136,159),(105,150),(57,144),(48,167),(89,172),(116,149),(121,131),(134,120),(175,77),(190,47),(170,38),(128,38),(92,21),(56,12),(30,20),(19,43),(36,63),(30,94),(13,114),(10,123),(34,104),(49,112),(62,112),(68,95),(77,112),(74,137),(96,141),(123,148),(167,141),(182,129),(185,102),(163,76),(163,41),(139,49),(85,55),(55,72),(78,68),(103,54),(139,54),(168,29),(192,16)]
]

def trace(ax, points, rng, ink):
    segments = []
    for a, b in zip(points, points[1:]):
        a, b = np.array(a), np.array(b)
        n = max(2, int(np.linalg.norm(b-a)))
        t = np.arange(n)[:, None] / n
        drift = rng.normal(0, .19, (n,2)).cumsum(axis=0)
        segments.append(a + (b-a)*t + drift - t*drift[-1])
    x, y = np.vstack(segments).T
    ax.plot(x, y, lw=.45, color=ink, solid_capstyle="round")

def field(fig, index, ink):
    rng = np.random.default_rng(8703+index)
    top = 60+224.5*index
    ax = fig.add_axes([76/667, 1-(top+206.5)/551, 206.5/667, 206.5/551],
                      xlim=(0,206), ylim=(206,0), facecolor="#c8c8c8", xticks=[], yticks=[])
    for spine in ax.spines.values():
        spine.set_linewidth(1.65)
    trace(ax, paths[index], rng, ink)
    # 沿边行走时多次折返，第二组在左侧和右侧停留更久。
    for i in range(5 if not index else 12):
        l, r, t, b = (rng.uniform(6,32), rng.uniform(151,200), rng.uniform(6,25), rng.uniform(172,202)) if index else (rng.uniform(9,24),rng.uniform(183,199),rng.uniform(11,38),rng.uniform(188,200))
        route = [(l,b),(l+6,114),(l,t+12),(l+13,t),(120,t),(r-13,t+3),(r,t+8),(r,97),(r,b-7),(r-13,b),(103,b),(l+3,b),(l,b-10)]
        route = np.array(route)+rng.normal(0, 5 if index else 3, (len(route),2))
        route = np.clip(route,4,203)
        trace(ax, route[5:] if not index and i>1 else route, rng, ink)
    for x,y in ([(24,178),(58,73),(14,18),(160,182)] if index else [(18,191),(190,187),(29,27),(120,90)]):
        trace(ax, rng.normal([x,y], 3, (20 if index else 10,2)),rng,ink)

def main():
    ink, fill = colors()
    fig = plt.figure(figsize=(667/100,551/100))
    def label(x,y,s,size=17,**kw):
        fig.text(x/667,1-y/551,s,ha="center",va="center",fontsize=size,**kw)
    for i,name in enumerate(("对照组","处理组")):
        field(fig, i, ink)
        label(51,164+224*i,name,rotation=90)
    for x,s in [(50,"b"),(365,"c")]:
        label(x,53,s,23,weight="black",fontfamily="Arial")
    ax = fig.add_axes([451/667,83/551,176/667,390/551], xlim=(-.5,1.52), ylim=(0,45))
    ax.spines[["top","right"]].set_visible(False)
    ax.spines["left"].set_bounds(0,40)
    ax.set_yticks(np.arange(0,41,10))
    ax.set_xticks([0,1],["对照组","处理组"])
    ax.tick_params(length=8,width=.9,pad=7,labelsize=16)
    for tick in ax.get_yticklabels():
        tick.set_fontfamily("Arial")
        tick.set_fontsize(18)
    label(370,295,"总移动距离（米）",rotation=90)
    label(536,73,r"$P$ = 0.0028",18,fontfamily="Arial")
    ax.bar([0,1],[13.6,20.5],width=.46,color=[fill,"white"],edgecolor="black",linewidth=1.6,
           yerr=[1.15,1.8],error_kw=dict(lw=.95,capsize=7.8,capthick=.95))
    for i,(symbol,values) in enumerate([("o",[5.45,9.75,12.3,13.2,14.35,15.25,17,17.25,18.95,19.1]),
                                         ("s",[15.1,16.1,17.75,21.25,21.55,25.4,27.05,27.2,31.4,21.7])]):
        ax.scatter(np.full(10,i),values,marker=symbol,s=61,color="black",zorder=4,linewidths=0)
        ax.text(i,1.42,"10",ha="center",va="center",fontsize=18,fontfamily="Arial")
    ax.plot([-.02,-.02,.99,.99],[22.6,42.6,42.6,34.9],color="black",lw=4.1,
            linestyle=(0,(.01,2.73)),dash_capstyle="round")
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.text(0,0," ",va="bottom",fontsize=1)
    fig.text(1,1," ",ha="right",va="top",fontsize=1)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

if __name__ == "__main__":
    main()

