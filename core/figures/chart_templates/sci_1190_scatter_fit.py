# -*- coding: utf-8 -*-
"""分区散点对比。前景点位为图面估读，背景为固定种子的近似分布。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC",
                                    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    base = ["#086cb3", "#e0007e", "#af9159", "#9c9b9b", "#cf0515"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(len(base))]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.2, .72, .92, .53, .04])
    return base


# 点心按参考版面单位记录，先画局部遮挡的样本。
corrected = [
    (327,211),(318,220),(394,218),(424,217),(446,234),(438,229),
    (437,238),(419,242),(416,263),(433,265),(450,264),(454,274),
    (472,291),(459,283),(451,289),(462,297),(440,297),(449,306),
    (405,313),(413,319),(457,317),(470,302),(458,331),(474,326),
    (481,328),(470,330),(493,347),(478,348),(474,355),(496,347),
    (383,370),(405,367),(429,374),(385,360),(460,366),(467,374),
    (507,354),(497,376),(513,376),(493,381),(508,399),(473,406),
    (455,396),(425,388),(490,435),(420,449),(451,464),(481,466),
    (509,480),(530,469),(522,505),(555,523),(546,517),
    (286,167),(286,184),(408,181),(436,182),(381,187),(362,198),
    (311,208),(404,214),(427,216),(377,221),(328,223),(360,226),
    (403,230),(432,229),(389,232),(424,242),(167,254),(408,259),
    (439,264),(271,267),(376,270),(459,270),(422,273),(401,285),
    (438,285),(466,287),(447,295),(427,298),(480,304),(436,307),
    (349,311),(467,311),(419,315),(488,314),(504,317),(390,320),
    (443,320),(336,322),(407,334),(407,321),(462,332),(422,332),
    (486,342),(446,344),(509,347),(312,349),(429,360),(502,362),
    (543,364),(451,365),(485,372),(471,377),(455,379),(424,382),
    (441,386),(506,388),(520,386),(490,393),(384,396),(473,398),
    (415,399),(459,404),(551,408),(529,409),(498,414),(449,414),
    (469,421),(520,427),(560,429),(502,432),(358,432),(487,437),
    (584,446),(372,452),(499,455),(413,455),(537,457),(461,459),
    (524,463),(485,471),(573,471),(500,474),(432,480),(541,481),
    (695,491),(571,494),(531,499),(544,515),(571,519),(594,528),
    (606,535),(476,536)
]


def draw():
    blue, pink, gold, gray, red = colors()
    ink = "#1c1313"
    u = .60
    fig = plt.figure(figsize=(804*u/72,637*u/72))
    ax = fig.add_axes([0,0,1,1], xlim=(0,804), ylim=(637,0))
    ax.set_axis_off()

    def label(x,y,s,size,**kwargs):
        ax.text(x,y,s,fontsize=size*u,color=ink,ha=kwargs.pop("ha","center"),
                va="center",zorder=9,**kwargs)

    def scatter(points, diameter, color, shape="s", edge="white", stroke=.7, layer=2):
        xs,ys = np.asarray(points).T
        ax.scatter(xs,ys,s=(diameter*u)**2,c=[color],edgecolors=edge,
                   linewidths=stroke*u,marker=shape,zorder=layer)

    def line(xs,ys,width=4):
        ax.plot(xs,ys,color=ink,lw=u*width,solid_capstyle="butt")

    ax.add_patch(Rectangle((142.5,96.5),603,459.5,fill=False,ec=ink,lw=4*u))
    for val in range(30,56,5):
        x = 142.5+603*(val-30)/25
        line([x,x],[545.5,556])
        label(x,582,str(val),30,fontfamily="Arial")
    for i in range(9):
        y = 556-i*459.5/8
        line([142,153],[y,y])
        if i%2==0:
            label(125,y-1,str(5+5*i//2),30,ha="right",fontfamily="Arial")
    label(54,325,"指标甲 (质量%)",28,rotation=90)

    rng = np.random.default_rng(8722)
    def cloud(components):
        groups = []
        for count,x,y,sx,sy,rho in components:
            a,b = rng.normal(size=(2,count))
            pts = np.column_stack([x+a*sx,y+sy*(rho*a+np.sqrt(1-rho**2)*b)])
            groups.append(pts[(pts[:,0]<743)&(pts[:,1]<551)&(pts[:,1]>308)])
        return np.vstack(groups)

    scatter(cloud([(400,419,384,44,30,.25),(780,528,402,59,40,.08),
                   (380,606,378,53,40,-.2),(240,654,429,56,49,.1),
                   (70,728,404,16,2,.7)]),4.1,gold,stroke=.85)
    scatter([(193,319),(235,335),(271,288),(302,315),(312,472),(354,297),
             (568,160),(588,174),(622,235),(503,203),(551,219),(658,549),
             (509,548),(541,317),(365,489),(713,539)],4.1,gold)
    scatter(cloud([(1180,615,431,30,28,-.07),(500,642,454,21,23,.36),
                   (340,624,399,23,30,.1),(245,619,419,50,50,-.18),
                   (90,617,484,56,20,.18)]),5.4,gray,stroke=.86)
    scatter([(630,188),(598,248),(625,282),(661,280),(615,301),(706,310),
             (722,312),(720,358),(731,474),(715,493),(711,414),(618,287)],5.4,gray)
    scatter(cloud([(115,395,366,19,14,.43),(60,427,386,19,14,.28),
                   (25,372,349,10,9,.65)]),7,pink,stroke=.7)
    scatter([(326,357),(331,374),(362,392),(397,410),(434,346),(493,411),
             (535,397),(568,370),(357,334),(390,338)],7,pink)
    scatter(corrected,16.5,blue,"o",stroke=1,layer=3)
    scatter([(381,355),(397,364)],16,pink,edge=ink,stroke=1.2,layer=4)
    ax.add_patch(FancyBboxPatch((259,147.5),209,105,boxstyle="round,pad=0,rounding_size=48",
                                fill=False,ec=red,lw=2*u,ls=(0,(1.9,1)),zorder=5))
    ax.annotate("",xy=(456,182),xytext=(504,203),
                arrowprops=dict(arrowstyle="-|>",lw=1.8*u,color=ink,shrinkA=0,shrinkB=0,
                                mutation_scale=8*u,joinstyle="miter"))
    label(507,206,"高值样本群",27,ha="left",weight="bold")
    for x,y,s in [(322.5,400,"甲区"),(643,451,"乙型区")]:
        label(x,y,s,21.5,weight="bold",bbox=dict(boxstyle="square,pad=.12",
                                               fc="white",ec=ink,lw=u))
    ax.add_patch(Rectangle((172.5,496.5),38,38,fc="white",ec=ink,lw=3*u))
    label(191.5,516,"D",40,fontfamily="Arial",weight="bold")
    ax.add_patch(Rectangle((153.8,41.6),577.6,98.3,fc="white",ec=ink,lw=1.9*u,zorder=6))
    scatter([(185.5,68)],20,blue,"o",layer=7)
    scatter([(185.5,117)],13,pink,layer=7)
    scatter([(559.5,68)],19.5,pink,edge=ink,stroke=1.9,layer=7)
    label(220,68,"校正后样本",28,ha="left")
    label(587,68,"整体",28,ha="left")
    label(220,113,"东部地区其他同类系统的观测样本",28,ha="left")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig = draw()
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)
