# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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
    colors = ["#f51d25", "#ff805e", "#146632", "#70916a", "#8dcdf4", "#b5dcfa"]
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        colors = [pal[i % len(pal)] for i in range(6)]
    elif os.getenv("NMA_FIG_CMAP"):
        colors = plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.08, .94, 6))
    return colors


# 每个分位点依次为全样本、三元组子样本、三元组模型。
# 根据参考图估读的效应量、误差半宽和显著性符号的纵向位置。
PANELS = [
    ([.326,.327,.344,.347,.129,.334,.339,.121,.111],
     [.079,.080,.084,.085,.038,.081,.083,.067,.061],
     [176,175,167,165,186,172,170,180,189]),
    ([.005,.007,.002,.030,.035,.053,.117,.107,.107],
     [.042,.037,.083,.018,.025,.049,.060,.057,.080],
     [0,0,0,244,235,-218,182,190,180]),
    ([.282,.279,.281,.273,.137,.271,.338,.146,.104],
     [.068,.068,.068,.067,.033,.066,.083,.057,.062],
     [452,450,450,452,448,453,429,433,446]),
    ([.013,.007,.012,.037,.045,.048,.083,.107,.133],
     [.041,.042,.092,.020,.025,.041,.039,.060,.073],
     [0,0,0,500,492,-485,470,449,431]),
    ([-.133,-.158,-.094,-.135,-.140,-.072,-.119,-.136,-.162],
     [.032,.058,.022,.052,.073,.024,.072,.091,.081],
     [752,752,737,743,733,725,725,726,742]),
    ([.066,.047,.065,.017,.074,.118,.020,.044,.043],
     [.033,.063,.051,.024,.072,.089,.042,.070,.071],
     [648,0,640,0,-627,707,0,0,0]),
    ([-.090,-.134,-.060,-.127,-.136,-.056,-.054,-.179,-.104],
     [.029,.064,.016,.047,.059,.037,.073,.132,.099],
     [978,980,970,985,983,1013,0,971,-950]),
    ([.062,.030,.049,.003,.014,.044,.020,.008,.098],
     [.042,.071,.077,.017,.078,.102,.042,.076,.109],
     [902,0,0,0,0,0,0,0,0])
]
# 左列第三个估计量单列在每行末尾，整理成统一的分位点顺序。
ORDER = [0,1,8,2,3,4,5,6,7]
WIDTH, HEIGHT = 1053, 1271
INK = "#231f20"
UNIT = .60


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(WIDTH/120, HEIGHT/120))
    ax = fig.add_axes([0,0,1,1], xlim=(0,WIDTH), ylim=(HEIGHT,0))
    ax.set_axis_off()

    def line(x,y,c=INK,w=1.2):
        ax.plot(x,y,color=c,lw=w*UNIT,solid_capstyle="butt",zorder=1)

    def label(x,y,s,size=24,**kw):
        ax.text(x,y,s,fontsize=size*UNIT,ha=kw.pop("ha","center"),va="center",color=INK,**kw)

    def stars(x,y):
        label(x,abs(y)+5,"**" if y>0 else "*",28,fontfamily="DejaVu Sans")

    def box(x,y,w,h,fill="none"):
        ax.add_patch(Rectangle((x,y),w,h,facecolor=fill,edgecolor=INK,lw=1.2*UNIT,zorder=2))

    def diamond(x,y,c,hollow):
        ax.plot(x,y,marker="D",ms=(16.6 if hollow else 11.0)*UNIT,
                mec=c,mew=1.2*UNIT,mfc="none" if hollow else c,zorder=2)

    tops = [68,330.5,593.5,856]
    zeros = [272,534.2,709.9,958.8]
    scales = [447,456,510,441]
    for col,left in enumerate([112.5,506.5]):
        box(left, .8,382.6,67.2,"#e4e4e4")
        label(left+191,32,["主效应（标准化指标变化）","分组与时长的交互效应\n（每 10 年）"][col],25)
        centers = left+np.array([71.6,191.2,310.8])
        for x,q in zip(centers,["0.05","0.5","0.95"]):
            line([x,x],[1107.5,1120])
            label(x,1138,q,22)
        for row,(top,zero,scale) in enumerate(zip(tops,zeros,scales)):
            bottom = top+251.4
            for x in centers:
                line([x,x],[top,bottom],"#eff0f1",2.2)
            for k in range(-3,5):
                y = zero-k*scale/10
                if top < y < bottom:
                    line([left,left+382.6],[y,y],"#eff0f1",2.2)
                    if not col:
                        line([100,left],[y,y])
                        label(90,y,f"{k/10:g}".replace("-","−"),22,ha="right")
            box(left,top,382.6,251.4)
            means,errors,signs = PANELS[2*row+col]
            for j,i in enumerate(range(9) if col else ORDER):
                group,model = divmod(j,3)
                x = centers[group]+(model-1)*29.9
                y = zero-means[i]*scale
                err = errors[i]*scale
                c = colors[2*group+int(model>0)]
                ax.errorbar(x,y,yerr=err,fmt="none",ecolor=c,elinewidth=UNIT,
                            capsize=10*UNIT,capthick=UNIT,zorder=1)
                diamond(x,y,c,model==2)
                if signs[i]:
                    stars(x,signs[i])
            ax.plot([left,left+382.6],[zero,zero],color=INK,lw=1.25*UNIT,zorder=2.5)
            if col:
                box(889,top,40.7,251.4,"#e4e4e4")
                label(910,top+125.7,["水平","能力","低频","偏差"][row],23,rotation=270)
    for x,y,direction,mark in [(546.6,142.8,1,135),(546.6,424.8,1,417),
                                (153.7,682.8,1,675),(541.3,759.3,-1,785),(546.6,1000,-1,-1019)]:
        line([x,x,x+241.4,x+241.4],[y+direction*11.5,y,y,y+direction*11.5])
        stars(x+129,mark)
    for y,name in [(140,"综合项"),(686,"稀有项")]:
        line([955.6,955.6],[y,y+327])
        label(1003,y+162,name,23)
    label(13,566,"效应量",24,rotation=90)
    label(500,1181,"分位数",25)
    for x,y,color,hollow,title in [(582,1195,INK,False,"总体模型\n全体样本"),
                                  (828,1195,"#a6a9ac",False,"总体模型\n仅三元组样本"),
                                  (582,1258,"#999ca0",True,"三元组模型")]:
        diamond(x,y,color,hollow)
        label(x+29,y-2,title,21,ha="left")
    label(165,1214,"* $P$ < 0.05",22)
    label(175,1243,"** $P$ < 0.05/3",22)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ.get("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out_png,dpi=240,bbox_inches="tight",pad_inches=0,facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
