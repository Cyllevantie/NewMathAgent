# -*- coding: utf-8 -*-
"""四组信号分布对比。密度轮廓、四分位数及中位数按参考图估读。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle, Circle
from scipy.interpolate import PchipInterpolator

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

# 每组依次为高、低信号。依次记录中心、箱顶/中位/箱底和各高度的半宽。
PROFILES = [
    (213.3, (318,373.5,418), [(161,0),(178,2.7),(216,4.6),(252,8),(282,9.5),(306,14),
        (341,21),(374,26.8),(404,28.3),(423,26.2),(456,14),(485,5),(511,0)]),
    (272.4, (314,390,438.5), [(126,0),(155,4),(183,5.5),(212,5.8),(257,8),(301,11),
        (329,12.4),(370,21.4),(399,26.8),(420,28.3),(442,26),(460,21.5),(498,8),(540,0)]),
    (344.7, (250.5,286,318), [(164,0),(184,4),(203,9),(226,13),(252,20),(279,27.3),
        (292,28.3),(309,25),(336,16.8),(362,5.8),(400,0)]),
    (403.8, (273,302,333), [(185,0),(222,4.8),(252,12),(278,25),(297,28.2),(322,24.2),
        (343,16),(359,10.7),(391,3.9),(414,0)]),
    (475.9, (283,312,342), [(209,0),(229,4.5),(252,10),(283,24),(301,28.4),(315,26.6),
        (331,26.4),(342,23),(350,22),(377,7.5),(402,0)]),
    (534.9, (316.5,341.5,365), [(248,0),(276,4.3),(302,16.6),(332,27.2),(349,27.2),
        (362,28.2),(375,22),(396,4.6),(412,0)]),
    (607.1, (281,324.5,361), [(178,0),(194,3.6),(214,5.1),(240,10),(267,17.8),(296,21.8),
        (330,28.3),(351,25),(370,21.7),(389,15.6),(416,6),(448,0)]),
    (666.2, (304,334,364), [(211,0),(247,4.1),(269,9.5),(288,13.4),(314,24.5),
        (335,28.3),(352,24.1),(388,10),(407,6.5),(445,2.6),(457,0)])]


def colors():
    base = [("#F6B8A4", "#ED7159", "#F6B6AE"), ("#B5CFEC", "#64AADB", "#70B7E2")]
    name = os.getenv("NMA_FIG_CMAP", "").strip()
    pal = list(get_palette("auto")) if os.getenv("NMA_FIG_PALETTE") or os.getenv("NMA_FIG_CUSTOM_COLORS") else []
    if not name and not pal:
        return base
    cmap = plt.get_cmap(name) if name else None
    result = []
    for i in range(2):
        accent = pal[i % len(pal)] if pal else cmap((.18, .78)[i])
        shade = cmap((.18, .78)[i]) if cmap else accent
        result.append((.58*np.array(to_rgb(shade))+.42, accent, accent))
    return result


def violin(ax, x, box, profile, palette):
    fill, accent, _ = palette
    heights, widths = np.array(profile).T
    y = np.linspace(heights[0], heights[-1], 320)
    w = PchipInterpolator(heights, widths)(y)
    # 以嵌套矢量色带模拟柔和的边缘渐变，保留可缩放的轮廓。
    for k in range(24):
        t = k/24
        color = np.clip(np.array(to_rgb(fill)) + (.011 - .05*(1-t)**5), 0, 1)
        ax.fill_betweenx(y, x-w*(1-t), x+w*(1-t), lw=0, color=color, zorder=2)
    top, mid, bottom = box
    ax.plot([x,x], [y[0], y[-1]], color='white', lw=1.6, zorder=3)
    ax.add_patch(Rectangle((x-8.5, top), 17, bottom-top, facecolor=accent,
                           edgecolor='white', lw=1.6, zorder=4))
    ax.add_patch(Circle((x, mid), 6.4, fc=accent, ec='white', lw=1.75, zorder=5))


def main():
    fig = plt.figure(figsize=(7.65,7.11), dpi=100)
    ax = fig.add_axes([0,0,1,1], xlim=(0,765), ylim=(711,0))
    ax.set_axis_off()
    pal = colors()
    for val in [.5,.25,0,-.25]:
        y = 383.5-519*val
        ax.plot([165,715], [y,y], color="#E6E7E7", lw=1.7, zorder=0)
        ax.text(155, y, f"{val:.2f}", ha="right", va="center", fontsize=24, family="DejaVu Sans")
    ax.add_patch(Rectangle((164.6,107.8),550.2,518.8, fc="none", ec="#868484", lw=1.2))
    ax.text(54,341,"综合信号评分", rotation=90, ha="center", va="center", fontsize=23)
    for i, row in enumerate(PROFILES):
        violin(ax, *row, pal[i%2])
    for i, label in enumerate(["甲组","乙组","丙组","丁组"]):
        ax.text(235+134*i,652,label, ha="center",va="center",fontsize=26)
        ax.text(253.5+131.4*i,142,"****",family="Arial",weight="bold",fontsize=24,
                ha="center",va="center",zorder=6)
    for i, (x, label) in enumerate([(184,"高信号状态"),(475.4,"低信号状态")]):
        ax.add_patch(Circle((x,64),19.6,fc=pal[i][2],ec="none"))
        ax.text(x+29,63,label,ha="left",va="center",fontsize=27.5)
    out_png = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.getenv("NMA_FIG_OUT_PNG","out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
