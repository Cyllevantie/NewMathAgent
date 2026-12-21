# -*- coding: utf-8 -*-
"""2D 剖切结构图：把空心圆筒沿轴线剖开，只画上下两侧壁的纵剖面，
用斜线切纹、中心线和外径/内径/壁厚/长度四个尺寸说明构造。

这是纯二维剖视图，不画立体线框；需要看三维外形时用 D98 透明线框结构图。
Generic schematic; the demo data are synthetic.
"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, Polygon

from styles.typography import TYPOGRAPHY

INDEX = "D99"
NAME = "2D 剖切结构图"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (6.6, 4.0),
    "axes_rect": [0.03, 0.03, 0.94, 0.94],
    "ink": "#374151",
    "section": "#DCEBF7",
    "hatch": "#94A3B8",
    "hatch_pattern": "////",
    "centerline": "#9DB4C8",
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "edge_width": 1.0,
    "dim_width": 0.8,
    "dim_pt": 8.8,
    "demo": {
        "R": 1.7,
        "r": 1.0,
        "L": 6.0,
        "label_outer": "外径 D = 34 mm",
        "label_inner": "内径 d = 20 mm",
        "label_wall": "壁厚 t = 7 mm",
        "label_length": "长度 L = 60 mm",
    },
}


def configure(lang: str = "zh") -> None:
    typo = TYPOGRAPHY.get(str(lang or "zh"), TYPOGRAPHY["zh"])
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "hatch.linewidth": 0.4,
        "axes.unicode_minus": False,
    })


def _dim(ax, p0, p1, text, off, style, rot=0):
    p0 = np.asarray(p0, float)
    p1 = np.asarray(p1, float)
    ax.add_patch(FancyArrowPatch(
        p0, p1, arrowstyle="<|-|>", mutation_scale=7.5,
        color=style["dim"], lw=style["dim_width"], shrinkA=0, shrinkB=0,
        zorder=8, joinstyle="miter"))
    m = (p0 + p1) / 2.0 + np.asarray(off, float)
    ax.text(m[0], m[1], text, fontsize=style["dim_pt"],
            color=style["dim_text"], rotation=rot, ha="center",
            va="center", rotation_mode="anchor", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.93))


def _ext(ax, p0, p1, style):
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=style["dim"],
            lw=0.65, zorder=7, solid_capstyle="butt")


def _fit(ax, pad=0.10, iters=4):
    fig = ax.figure
    fw, fh = fig.get_size_inches()
    pos = ax.get_position()
    ar = (pos.width * fw) / (pos.height * fh)
    xs, ys = [], []
    for _ in range(iters):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        xs, ys = [], []
        for art in ax.get_children():
            if art is ax.patch:
                continue
            try:
                bb = art.get_window_extent(renderer)
            except Exception:
                continue
            if bb is None or not np.isfinite(
                    [bb.x0, bb.x1, bb.y0, bb.y1]).all():
                continue
            (x0, y0), (x1, y1) = ax.transData.inverted().transform(
                [[bb.x0, bb.y0], [bb.x1, bb.y1]])
            xs += [x0, x1]
            ys += [y0, y1]
    if not xs:
        ax.set_xlim(-0.6, float(L) + 1.2)
        ax.set_ylim(-float(R) - 1.2, float(R) + 1.2)
        return
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = x1 - x0, y1 - y0
    W = w / (1 - 2 * pad)
    H = h / (1 - 2 * pad)
    if W / H < ar:
        W = H * ar
    else:
        H = W / ar
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    ax.set_xlim(cx - W / 2, cx + W / 2)
    ax.set_ylim(cy - H / 2, cy + H / 2)


def draw(ax, R, r, L, labels, style=None):
    """画空心圆筒的纵剖面；R/r 为外/内半径，L 为长度。"""
    s = style or STYLE
    # A section view is a schematic, not a plot: hide ticks/spines and keep
    # physical proportions before fitting the artists' bounding box.
    ax.set_aspect("equal", adjustable="box")
    ax.set_axis_off()
    top = [(0.0, r), (L, r), (L, R), (0.0, R)]
    bot = [(0.0, -R), (L, -R), (L, -r), (0.0, -r)]
    for poly in (top, bot):
        ax.add_patch(Polygon(poly, closed=True, facecolor=s["section"],
                             edgecolor=s["hatch"], hatch=s["hatch_pattern"],
                             linewidth=0.0, zorder=2))
        ax.add_patch(Polygon(poly, closed=True, facecolor="none",
                             edgecolor=s["ink"], lw=s["edge_width"],
                             zorder=3))

    # 轴线
    ax.plot([-0.35, L + 0.35], [0.0, 0.0], color=s["centerline"], lw=0.7,
            ls=(0, (7, 2, 1.2, 2)), zorder=4)

    # 外径：右侧
    xd = L + 0.55
    _ext(ax, (L, -R), (xd + 0.12, -R), s)
    _ext(ax, (L, R), (xd + 0.12, R), s)
    _dim(ax, (xd, -R), (xd, R), labels["outer"], (0.42, 0), s, rot=90)

    # 内径：中间空腔
    xi = L * 0.32
    _dim(ax, (xi, -r), (xi, r), labels["inner"], (0.0, 0.0), s, rot=90)

    # 壁厚：右上壁
    xw = L * 0.66
    _dim(ax, (xw, r), (xw, R), "", (0.0, 0.0), s)
    ax.text(xw + 0.30, R + 0.32, labels["wall"], fontsize=s["dim_pt"],
            color=s["dim_text"], ha="left", va="bottom", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.7, alpha=0.92))
    ax.plot([xw + 0.26, xw + 0.02], [R + 0.24, (r + R) / 2.0],
            color=s["dim"], lw=0.6, zorder=7)

    # 长度：下方
    yd = -R - 0.65
    _ext(ax, (0.0, -R), (0.0, yd - 0.12), s)
    _ext(ax, (L, -R), (L, yd - 0.12), s)
    _dim(ax, (0.0, yd), (L, yd), labels["length"], (0.0, -0.36), s)

    _fit(ax)
    return ax


def demo_data():
    return dict(STYLE["demo"])


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    ax.set_aspect("equal", adjustable="box")
    ax.set_axis_off()
    data = demo_data()
    labels = {
        "outer": data.pop("label_outer"),
        "inner": data.pop("label_inner"),
        "wall": data.pop("label_wall"),
        "length": data.pop("label_length"),
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
