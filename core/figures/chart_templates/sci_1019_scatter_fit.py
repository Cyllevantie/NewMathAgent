# -*- coding: utf-8 -*-
"""文献性能对比。参考图估读坐标，非原始测量数据。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Circle
from matplotlib.ticker import StrMethodFormatter
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def colors():
    if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(3)]
    if os.getenv("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])([.78, .23, .53])
    return ["#33ff36", "#0405ff", "#ff0000"]


# 横轴为小时，纵轴为相对效率。相邻文献点按图中遮挡顺序绘制。
single = [(400,.90),(450,.85),(500,.80),(500,.89),(500,.94),
          (550,.90),(700,.90),(975,.92),(1000,.95)]
mixed = [(180,.91),(200,.86),(200,.835),(250,.987),(300,.80),
         (450,.95),(500,.95),(500,.96),(500,1),(500,.90),(500,.85),
         (600,.92),(1000,.93),(1000,.92),(1000,.905),(1000,.90),
         (1100,.90),(1235,.95),(1370,.95),(1440,.87),(1500,.96),
         (1500,.98),(1620,.98),(2000,.99),(2000,.97),(2000,.95),
         (2000,.85),(2400,.87)]

# 引线端点和标签中心使用版面坐标，以保持密集标号的间距。
leaders = [
    (222,156,243,156),(223,137,246,146),(273,133,257,148),(312,112,312,136),
    (340,117,340,139),(289,163,304,179),(313,166,338,166),
    (313,177,339,185),(356,151,373,168),(292,185,309,195),
    (252,181,262,195),(220,211,239,201),(311,205,320,254),
    (324,201,335,214),(253,201,292,300),(243,263,236,277),
    (257,262,261,277)]
labels = [
    ('70',206,101),('62',234,117),('8',261,80),('54,56',279,123),
    ('15,37',312,104),('57',340,109),('77',364,99),('55',401,99),
    ('73',449,99),('44',449,120),('59',449,142),('35',390,137),
    ('60',375,170),('75',345,162),('72',347,181),('41',282,151),
    ('76',282,181),('74',342,224),('69,71',321,262),('68',383,230),
    ('78',496,229),('58',448,251),('25',214,134),('48',212,156),
    ('67',212,173),('23',244,175),('26',266,163),('46',212,214),
    ('50',235,222),('52',280,211),('65',203,236),('66',205,283),
    ('47',235,285),('53',261,282),('63',214,322),('49',255,323),
    ('45,51,61,64',315,310)]


def draw():
    green, blue, red = colors()
    w, h = 861, 518
    fig = plt.figure(figsize=(w/120,h/120))
    ax = fig.add_axes([193/w,122/h,596.7/w,327.5/h])
    ax.set(xlim=(0,5000), ylim=(.72,1.02))
    ax.set_xticks(range(0,5001,1000))
    ax.set_yticks(np.arange(.75,1.01,.05))
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.2f}"))
    ax.tick_params(direction="in", length=5, width=.6, pad=5.4, labelsize=13.6)
    for edge in ax.spines.values():
        edge.set_linewidth(.6)
    ax.axhline(1, color=red, ls="-.", linewidth=.36)
    page = fig.add_axes([12/w,12/h,1-24/w,1-24/h], frameon=False)
    page.set(xlim=(12,w-12),ylim=(h-12,12))
    page.set_axis_off()

    def note(x,y,s,size,**kwargs):
        page.text(x,y,s,fontsize=size*.6,va="center",
                  ha=kwargs.pop("ha","center"),**kwargs)

    def sphere(x,y,color):
        rgb = np.array(to_rgb(color))
        page.add_patch(Circle((x,y),8.7,fc=color,ec="none"))
        for t in np.linspace(1,.12,16):
            shine = (1-t)**1.35
            page.add_patch(Circle((x-2.35,y-2.45),5.8*t,
                                  fc=rgb+(1-rgb)*shine,ec="none"))

    for x,y,u,v in leaders:
        page.plot([x,u],[y,v],lw=.63,color="black",zorder=.5)
    for series,color in [(single,green),(mixed,blue)]:
        for time,efficiency in series:
            sphere(193+596.7*time/5000,396-327.5*(efficiency-.72)/.30,color)
    for s,x,y in labels:
        note(x,y,s,13)
    note(47,54,"f",39,fontweight="bold",fontname="DejaVu Sans")
    note(90,232,"转化效率 / 初始效率 (%)",23,rotation=90)
    note(497,463,"时间（小时）",25)
    note(735,115,"≈100%",26)
    sphere(446,299,green)
    sphere(446,333,blue)
    page.plot([731,446],[90,361],marker="*",ms=14.3,mec=red,
              mfc=red,linestyle="none",mew=.7)
    for y,s in [(299,"基准体系"),(333,"两类组分均混合的复合体系"),(361,"本研究（基准体系）")]:
        note(469,y,s,21,ha="left")
    return fig


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = draw()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)

