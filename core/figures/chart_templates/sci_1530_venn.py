# -*- coding: utf-8 -*-
"""四组数据在总体中的交叠比例。坐标以原始版面左上角为原点。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    edges = ["#F8100A", "#0BA900", "#007BD6", "#9961D2"]
    fills = ["#E62A23", "#6EBD55", "#007DC0", "#9A67AA"]
    cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        palette = list(get_palette("auto"))
        edges = fills = [palette[i % len(palette)] for i in range(4)]
    elif cmap:
        edges = fills = plt.get_cmap(cmap)(np.linspace(.12, .90, 4))
    return edges, fills


# 圆心、两个半轴、顺时针倾角、标签位置、组名与样本数。
GROUPS = [
    (133.84, 193.36, 78.26, 57.11, 55, 98.5, 103.0, "分组一", 1626),
    (173.26, 152.21, 48.83, 35.36, 55, 149.3, 88.7, "分组三", 128),
    (174.87, 154.05, 63.14, 30.21, -45, 202.3, 84.8, "分组五", 241),
    (184.1, 165.8, 60.2, 28.2, -45, 224.3, 197.3, "分组六", 255),
]

# 各互斥区域的标签坐标、百分比和字号。
REGIONS = [
    (166.4, 69.0, 54.3, 10.5), (94.0, 168.5, 37.6, 10.5),
    (166.0, 168.5, 1.3, 10.5), (155.8, 116.8, 0.2, 6.2),
    (177.8, 122.6, 0.1, 6.2), (205.8, 113.2, 0.5, 6.2),
    (212.1, 126.9, 1.0, 6.2), (141.0, 135.6, 0.2, 6.2),
    (149.3, 148.6, 0.1, 6.2), (192.3, 146.0, 1.3, 6.2),
    (220.0, 154.6, 0.6, 5.2), (135.5, 172.2, 0.5, 5.7),
    (203.1, 178.6, 0.1, 5.7), (149.7, 192.7, 1.5, 6.2),
    (186.5, 191.4, 0.1, 6.2), (168.8, 204.8, 0.7, 6.2),
]


def main():
    edges, fills = _resolve_colors()
    fig = plt.figure(figsize=(311 / 48, 308 / 48))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 311), ylim=(308, 0))
    ax.set_axis_off()
    scale = 72 / 48

    def label(x, y, value, size, color="black", **opts):
        ax.text(x, y, value, ha="center", va="center", color=color,
                fontsize=size * scale, **opts)

    ax.add_patch(Ellipse((162.1, 162.47), 215.32, 208.58,
                         ec="#181818", fc="none", lw=1.25 * scale))
    label(42.2, 47.5, "I", 20, family="DejaVu Sans")
    label(85.6, 62.3, "分组二", 8.5, weight="bold")
    label(85.6, 73.2, "(3873)", 8.6, weight="bold")
    for group, edge, fill in zip(GROUPS, edges, fills):
        x, y, a, b, angle, tx, ty, name, count = group
        ax.add_patch(Ellipse((x, y), a * 2, b * 2, angle=angle,
                             ec=edge, lw=scale, fc=matplotlib.colors.to_rgba(fill, .15)))
        label(tx, ty, name, 8.5, edge, weight="bold")
        label(tx, ty + 10.8, f"({count})", 8.6, edge, weight="bold")

    for x, y, pct, size in REGIONS:
        label(x, y, f"{pct:.1f}%", size, family=next((f for f in ("Arial", "Liberation Sans") if f in matplotlib.font_manager.get_font_names()), "DejaVu Sans"),
              style="italic")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

