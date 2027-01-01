# -*- coding: utf-8 -*-
"""五组配对样本的组成。分界按参考图估读，不代表原始测量值。"""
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

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

LABELS = ["目标组", "背景结构单元", "辅助型", "调节型", "执行型", "响应型",
          "其他响应型", "乙型", "输出型", "单一单元", "汇聚单元", "分支型",
          "次分支", "储备型", "内层单元", "支撑单元"]
BASE = ["#4d4d4d", "#878787", "#da97c3", "#ffed6f", "#ff7f00", "#fb8071",
        "#d39b00", "#a7d96a", "#67bd64", "#a5cee2", "#1f78b4", "#b2acd2",
        "#7265ab", "#3f58b4", "#d75f4e", "#81cdc1"]

# 逐行记录16类的右侧分界，重复值表示该类别未见可辨识宽度。
LEFT = [
    [314,362,392,394,433,479,479,546,555,687,729,763,773,777,792,802],
    [223,245,463.5,499.5,598,621,621,683,693.5,720,736,788,792,793,799,802],
    [536,542,604.5,617,633.5,642,647,676,692,700,707,727,731,759,786,802],
    [382.5,413,421.5,425.5,503.5,535.5,537,575.5,627,632,751,760.5,761,769,774.5,802],
    [235.5,294.5,575.5,612,666.5,682.5,683,693,695,703.5,705,749,750,763,776,802],
]
RIGHT = [
    [1021,1157,1186,1191.5,1244.5,1283,1283,1290,1290,1391.5,1497.5,1557.5,1564,1564,1587.5,1601.5],
    [1021,1040,1108,1112,1297.5,1431,1431,1442.5,1442.5,1573,1576.5,1588.5,1599,1599,1601.5,1601.5],
    [1021,1042,1150.5,1158.5,1275.5,1375.5,1489,1510,1510,1548.5,1560.5,1570,1577,1579,1600,1601.5],
    [1021,1146,1232,1237.5,1383.5,1479.5,1490,1493,1495,1507,1546,1557,1557.5,1557.5,1582.5,1601.5],
    [1021,1185,1302.5,1304,1397.5,1419.5,1422,1427,1434,1484,1486,1518.5,1522.5,1522.5,1550.5,1601.5],
]


def colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        return [palette[i % len(palette)] for i in range(len(BASE))]
    if os.environ.get("NMA_FIG_CMAP"):
        return plt.get_cmap(os.environ["NMA_FIG_CMAP"])(np.linspace(.04, .96, len(BASE)))
    return BASE


def main():
    fig = plt.figure(figsize=(1760/120, 1068/120), dpi=120)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1760), ylim=(1068, 0))
    ax.set_axis_off()
    palette = colors()
    fills = ["#606060", "#999999", *palette[2:]] if palette is BASE else palette

    def label(x, y, value, size=40, **kw):
        ax.text(x, y, value, fontsize=size*.6, va="center", **kw)

    label(71, 98, "G", 63, fontfamily="Arial", weight="bold")
    for x, rotation, name in [(183, 90, "目标组"), (1635, -90, "参照组")]:
        ax.plot([x, x], [91, 723.5], color="#231f20", lw=2.65, solid_capstyle="butt")
        label(x - 47 if rotation == 90 else x + 37, 407, name, 39, rotation=rotation, ha="center")

    for i in range(5):
        y = 115 + 123.75*i
        label(908, 181 + 121.5*i, f"样本-{i+1:03d}", 40, ha="center")
        for start, edges in [(217, LEFT[i]), (1021, RIGHT[i])]:
            widths = np.diff([start, *edges])
            fractions = widths / widths.sum()
            ax.barh(y + 55.75, fractions * widths.sum(), height=111.5,
                    left=[start, *edges[:-1]], color=fills, linewidth=0, antialiased=False)

    label(153, 881, "单元类别", 38)
    index = 0
    for y, positions in [(802, [351.5,532,822.5,1036.5,1216,1412]),
                         (888.5, [351.5,603,753.5,950.5,1187.5,1472.5]),
                         (970, [351.5,529,719,970])]:
        for x in positions:
            ax.add_patch(Rectangle((x, y-17.25), 34.5, 34.5, fc=palette[index], ec="none"))
            label(x+55.5, y-1, LABELS[index], 28, color="#4d4d4d")
            index += 1

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
