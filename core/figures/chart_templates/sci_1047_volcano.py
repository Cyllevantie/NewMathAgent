# -*- coding: utf-8 -*-
"""双联火山图，突出点按图估读，密集区域使用固定随机种子模拟。"""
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


def _resolve_colors():
    colors = ["#494B49", "#A5539C", "#75C5A8", "#DCDADB"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(4)]
    elif os.getenv("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.08,.3,.64,.86])
    return colors


# 以参考版面为公共坐标系，各组分别记录稀疏区散点和引线位置。
LEFT = [
    [(213,617),(234,605),(239,610),(273,581),(291,623),(293,609),(312,504),(314,536),
     (320,559),(326,561),(316,596),(338,570),(337,589),(349,510),(346,521),(345,537),
     (353,551),(347,579),(350,557),(349,586),(342,607),(314,612),(303,623)],
    [(402,239),(395,324),(406,347),(418,411),(422,418),(393,425),(380,444),(388,448),
     (386,481),(393,481),(396,490),(425,498),(513,501),(415,522),(418,527),(419,537),
     (390,507),(400,555),(533,564),(443,582),(426,583),(449,616),(462,617),(444,605)],
    [(357,242),(358,280),(359,289),(361,358),(361,365),(360,411),(360,439),(362,448),
     (371,436),(372,455),(356,462),(360,470),(363,481),(362,495),(363,488),(372,470),
     (375,499),(375,507),(353,510)]]
RIGHT = [
    [(826,276),(831,286),(847,267),(677,339),(747,338),(790,332),(836,340),(797,367),
     (830,366),(819,380),(834,397),(842,409),(847,435),(816,439),(842,448),(840,457),
     (808,458),(811,476),(825,469),(845,474),(774,473),(737,498),(812,494),(812,502),
     (802,508),(762,557),(783,560),(789,560),(800,553),(681,594),(698,603),(706,608),
     (712,586),(713,595),(716,598),(724,616),(732,620),(741,589),(741,615),(750,609)],
    [(904,297),(904,345),(887,362),(885,374),(895,386),(894,397),(885,409),(912,415),
     (929,407),(939,407),(881,426),(892,434),(909,433),(905,443),(887,454),(896,454),
     (899,463),(916,463),(921,457),(943,457),(954,471),(905,481),(920,498),(951,520),
     (943,530),(949,536),(1004,513),(939,557),(950,562),(954,569),(973,558),(973,569),
     (1011,583),(1004,593),(1005,613),(1008,620),(973,592)],
    [(877,268),(851,319),(879,319),(876,342),(854,384),(878,416),(875,442),(876,457),
     (856,454),(855,474),(853,482),(852,486),(847,483),(847,498)]]
# 编号、文字中心、引线起止点。跨面板重复项沿用同一编号。
LABELS = [
    [(1,290,455,311,477,349,510),(2,255,494,299,510,353,551),
     (3,271,547,299,565,349,586),(4,471,348,439,373,422,418),
     (5,490,411,437,423,386,485),(6,512,442,449,445,396,490),
     (7,480,481,446,502,383,528),(8,523,539,457,537,383,528),
     (9,526,602,474,586,392,539)],
    [(10,777,222,806,247,826,276),(11,760,263,793,271,831,286),
     (12,733,307,765,326,797,367),(13,710,369,772,375,819,380),
     (14,792,409,828,431,842,448),(15,709,425,751,435,808,458),
     (16,684,466,716,487,737,498),(17,779,493,792,481,811,476),
     (18,741,525,789,525,830,530),(19,705,559,736,564,803,554),
     (2,790,619,812,602,838,578),(20,954,267,925,282,904,297),
     (21,955,331,925,354,895,395),(5,1002,372,946,385,909,433),
     (6,1015,416,950,431,903,498),(7,1014,454,965,458,903,501),
     (8,990,491,939,500,881,537),(22,1002,526,951,529,881,540),
     (23,1038,566,987,566,914,560),(24,954,608,906,590,883,581)]]


def draw():
    colors = _resolve_colors()
    rng = np.random.default_rng(8572)
    fig = plt.figure(figsize=(11.39,8.15))
    ax = fig.add_axes([0,0,1,1], xlim=(0,1139), ylim=(815,0))
    ax.set_axis_off()
    dark = "#211F1D"

    def line(x,y,u,v,width=2.9):
        ax.plot([x,u],[y,v],color="#121212",lw=width*.72,solid_capstyle="butt",zorder=3)

    def label(x,y,s,size=33,c=dark,**kw):
        ax.text(x,y,s,ha="center",va="center",fontsize=size*.72,color=c,zorder=4,**kw)

    label(65,72,"E",62,"#171717",weight="bold",fontfamily="DejaVu Sans")
    for i,(l,t,r,b,center,base,dx,dy,anchors) in enumerate([
            (156,183,551,669,366,646,25.1,11.36,LEFT),
            (640.5,186,1077,670,864,648,40.55,14.65,RIGHT)]):
        line(l,t,l,b)
        line(l,b,r,b)
        for n in range(4):
            y = base-10*n*dy
            line(l-8,y,l,y)
            label(l-(21 if n==0 else 29),y-4,str(10*n),33,fontfamily="DejaVu Sans")
        for v in ([-5,0,5] if not i else [-5,-2.5,0,2.5,5]):
            x = center+dx*v
            line(x,b,x,b+9)
            label(x,b+31,(f"{v:.1f}" if i else str(v)).replace("-","−"),32,fontfamily="DejaVu Sans")
        label(l+78,100,"对照工况" if not i else "工况四",32,colors[1] if i else "#181818")
        label(l+197,100,"< - >",32,"#181818")
        label(l+316,100,"工况五",32,colors[2])
        label(l+116,142,"（差异指标）",31,"#181818")

        for k,(subset,color) in enumerate(zip(anchors,[colors[i],colors[2],colors[3]])):
            count = 560
            if k==2:
                x = rng.uniform(-.39,.39,count) * (.75 if i else 1)
                h = rng.exponential(3.2,count)
                h = h[h < (10 if not i else 9.5)]
                x = x[:len(h)]
            else:
                x = (.41 if not i else .30) + rng.exponential(.53 if not i else .69,count)
                h = rng.exponential((2.35 if not i else 3.0) + k*1.65,count)/(1+1.1*(x-.38)) + (.27 if not i else .15)*x**2
                keep = (x < (3.1 if not i else 3.55)) & (h < [[5.9,11.3],[9.9,12.6]][i][k])
                x,h = (2*k-1)*x[keep],h[keep]
            xx,yy = np.asarray(subset).T
            ax.scatter(np.r_[center+dx*x,xx],np.r_[base-6-dy*h,yy],s=79,color=color,linewidths=0)
        for num,x,y,u,v,a,b_ in LABELS[i]:
            line(u,v,a,b_,1.18)
            label(x,y,f"项{num:02}",31,style="italic" if not i else "normal")
    label(76,502,r"$-\mathrm{Log}_{10}$（$q$ 值）",34,"#101010",rotation=90)
    label(329,741,r"$\mathrm{Log}_{2}$ 变化倍数",33,"#101010")
    line(82,742,82,635)
    line(82,740,188,741)
    for d in [-1,1]:
        line(82,635,82+d*4,641,2.6)
        line(188,741,182,741+d*4,2.6)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    draw()

