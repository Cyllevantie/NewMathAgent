# -*- coding: utf-8 -*-
"""双面板示意图。位置与分布按参考图估读，右侧邻域由固定种子的混合分布模拟。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.collections import LineCollection
import numpy as np
from scipy.spatial import cKDTree

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimHei","PingFang SC","Noto Sans CJK SC","WenQuanYi Micro Hei","DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    colors = ["#bd3939", "#db696b", "#191919"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(3)]
    name = os.getenv("NMA_FIG_CMAP","").strip()
    cmap = plt.get_cmap(name) if name else LinearSegmentedColormap.from_list(
        "change", ["#286ec5","#a8bce3","white","#eba193","#bd251c"])
    return colors,cmap


def draw():
    colors,cmap = _resolve_colors()
    fig = plt.figure(figsize=(11.64,6.115))
    ax = fig.add_axes([0,0,1,1], xlim=(0,1164), ylim=(621,0))
    ax.set_axis_off()
    def label(x,y,s,align="center",size=14,**kw):
        ax.text(x,y,s,ha=align,va="center",fontsize=size,**kw)
    def line(x,y,u,v,width=1,color="black",**kw):
        ax.plot([x,u],[y,v],lw=width,color=color,solid_capstyle="butt",**kw)
    def dots(x,y,d,fc,ec="none",lw=0):
        ax.scatter(x,y,s=(np.asarray(d)*.72)**2,c=fc,edgecolors=ec,linewidths=lw,zorder=3)

    for x,s in [(60,"d"),(638,"e")]:
        label(x,59,s,size=23,weight="bold",family="DejaVu Sans")
    line(129,81,129,494)
    line(129,494,430,494)
    for x in (224,242):
        line(x,85,x,494,.85,"#898989",ls=(0,(6,5)))
    line(129,280,430,280,.8,"#999999",ls=(0,(6,5)))
    for x,s in zip([129,242,346,418],["−1","0","1","2"]):
        label(x,510,s)
    for y,s in zip([488,384,279,175],["0","0.5","1.0","1.5"]):
        label(119,y,s,"right")
    label(59,288,r"$-\log_{10}$[误发现率]",rotation=90)
    label(237,539,r"$\log_2$[倍数变化]",size=13)
    for a,b in [(172,131),(302,433)]:
        ax.arrow(a,539,b-a,0,width=2.2,head_length=15,head_width=12,
                 length_includes_head=True,overhang=.27,fc="black",lw=0)
    label(163,558,"常规组")
    label(356,558,"高等级组")
    # 位置、直径、显著性档位、标注锚点
    rows = [
        (415.5,100,20.5,0,398,97,"高响应调节簇","right"),
        (415.5,125,24,0,417,146,"稳态型调节簇","right"),
        (143,174.5,15,0,142,194,"活跃型输出簇","left"),
        (153.5,234,27,1,131,258,"驻留型输出簇","left"),
        (209,419,34,2,134,389,"初始辅助簇","left"),
        (322.5,394,20.5,2,292,365,"衰减输出簇","left"),
        (324.5,414,17,2,337,416,"辅助簇甲","left"),
        (290,419,21.5,2,249,442,"辅助簇乙","left"),
        (191.5,443.5,10,2,162,460,"其他簇","left"),
        (224,475,23,2,241,475,"增强型输出簇","left")]
    for x,y,d,k,a,b,s,h in rows:
        dots(x,y,d,colors[k])
        label(a,b,s,h)
    label(438,154,"显著性","left")
    for y,s,c in zip([182,204,227],["误发现率 < 0.05","0.05 ≤ 误发现率 < 0.1","误发现率 ≥ 0.1"],colors):
        dots(447,y,7,c)
        label(458,y,s,"left",12.6)
    label(438,276,"高等级组中\n的平均占比","left",13.5,linespacing=1.0)
    for i,(y,d) in enumerate(zip([313,340,373,413,456],[17.8,24.5,28.8,32.5,35.7])):
        dots(461,y,d,"white","#1b1b1b",1)
        label(493,y,f"{.05*(i+1):.2f}","left")

    label(766,81,"邻域规模")
    for x,d,n in zip([634.5,684.5,744.5,813,888.5],[4,9.5,15.8,21.5,27.5],[50,100,150,200,250]):
        dots(x,111,d,"white","black",1)
        label(x+d/2+6,110,str(n),"left")
    label(1015,81,"重叠规模")
    for j,x in enumerate([954,1008.5,1063]):
        line(x,111,x+10,111,.8+j*.8,"#dadada")
        label(x+15,109,str(25*(j+1)),"left")

    rng = np.random.default_rng(8719)
    # 每段的中心、半轴、角度、样本数和平均变化强度
    groups = [
        (650,289,72,11,-74,38,0),(639,325,34,8,93,20,0),
        (699,226,34,21,-35,46,0),(674,260,38,20,-55,17,0),
        (692,307,61,21,9,77,0),(732,307,49,28,-60,98,0),
        (727,340,40,28,4,77,0),(771,352,55,18,-75,58,0),
        (660,373,33,13,55,16,0),(692,404,48,27,-61,55,0),(679,435,38,16,80,73,0),
        (708,456,33,22,-30,58,0),(826,376,46,12,-6,23,0),
        (834,311,71,46,12,16,0),(887,234,44,20,90,41,0),
        (907,286,42,18,79,46,0),(901,365,54,31,-15,108,0),
        (951,364,73,35,85,63,1),(945,414,50,24,-48,85,0),
        (1009,385,31,12,-40,11,0),(970,439,35,24,48,62,0),(933,494,22,10,-13,34,0),
        (947,205,24,9,42,19,4),(955,151,23,5,-24,14,5),
        (1013,156,15,5,2,8,3),(1068,169,15,6,60,15,4),
        (1087,216,31,14,48,44,5),(1043,258,40,16,-42,57,5),
        (1036,307,44,24,-36,82,4.8),(1017,336,33,16,-29,43,4),
        (1005,283,35,10,64,20,2),(963,277,110,52,7,48,1)]
    blocks = []
    for x,y,a,b,deg,n,val in groups:
        theta = rng.uniform(0,2*np.pi,n)
        r = np.sqrt(rng.random(n))
        u,v = a*r*np.cos(theta),b*r*np.sin(theta)
        t = np.deg2rad(deg)
        xx,yy = x+u*np.cos(t)-v*np.sin(t),y+u*np.sin(t)+v*np.cos(t)
        z = np.clip(rng.normal(val,1.35,n),0,6)
        z[rng.random(n)<(.96 if not val else .065)] = 0
        blocks.append(np.column_stack((xx,yy,z)))
    points = np.vstack(blocks)
    xy,z = points[:,:2],points[:,2]
    # 以邻域距离控制连线采样，保留少量远距离连接
    edges = cKDTree(xy).query_pairs(340,output_type="ndarray")
    dist = np.linalg.norm(xy[edges[:,0]]-xy[edges[:,1]],axis=1)
    mask = rng.random(len(edges)) < (.34*np.exp(-(dist/150)**2)+.004)
    segments = xy[edges[mask]]
    ax.add_collection(LineCollection(segments,linewidths=.25,colors="#acacac",alpha=.105,zorder=1))
    diam = np.clip(rng.lognormal(1.74,.43,len(z)),2.5,18)
    diam[(xy[:,1]<185)] *= .63
    diam[xy[:,0]>1015] *= .82
    dots(xy[:,0],xy[:,1],diam,cmap((z+6)/12),"#222222",.22)
    label(1038,485,r"$\log_2$[倍数变化]",size=13)
    ax.imshow(np.linspace(0,1,256)[None,:],extent=(975,1101,532,506),aspect="auto",cmap=cmap)
    for x,s in zip([980,1009,1038,1067,1096],["−6","","0","","6"]):
        for y,dy in [(506,6),(532,-6)]:
            line(x,y,x,y+dy,.8,"white")
        if s:
            label(x,547,s)
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)

