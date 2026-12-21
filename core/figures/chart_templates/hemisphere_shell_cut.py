# -*- coding: utf-8 -*-
"""半球壳剖切：等轴测线框画半球形薄壳沿轴线的剖切，外球面、内球面、
环形剖切面与壁厚尺寸同图；可见边实线，被遮挡边虚线。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with
the caller's radii and labels.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch

from styles.typography import TYPOGRAPHY

INDEX = "D105"
NAME = "半球壳剖切"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (7.4, 4.4),
    "axes_rect": [0.03, 0.03, 0.94, 0.94],
    "ink": "#1F3A5F",
    "visible": "#2F5F8F",
    "hidden": "#9DB4C8",
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "edge_width": 1.05,
    "rim_width": 0.95,
    "hidden_width": 0.7,
    "dash": (0, (3, 2)),
    "dim_width": 0.8,
    "dim_pt": 9.0,
    "note_pt": 9.5,
    "squash": 0.28,
    "demo": {
        "R": 2.2,
        "r": 1.85,
        "label_diameter": "外径 D = 44 mm",
        "label_height": "高 H = 22 mm",
        "label_wall": "壁厚 t = 3.5 mm",
        "label_inner": "内球面（空腔）",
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
        "axes.unicode_minus": False,
    })


def _half_circle(radius, n=300):
    """轴向剖切面上的半圆：右端到顶点再到左端。"""
    t = np.linspace(0.0, np.pi, n)
    return np.column_stack([radius * np.cos(t), radius * np.sin(t)])


def _base_half(radius, squash, n=260):
    """底圆：画成与剖切圆相切的内接半椭圆，右端经远端到左端。"""
    t = np.linspace(0.0, np.pi, n)
    return np.column_stack([radius * np.cos(t), squash * radius * np.sin(t)])


def _dim(ax, p0, p1, text, off, style, rot=0):
    p0 = np.asarray(p0, float)
    p1 = np.asarray(p1, float)
    ax.add_patch(FancyArrowPatch(
        p0, p1, arrowstyle="<|-|>", mutation_scale=7.0,
        color=style["dim"], lw=style["dim_width"], shrinkA=0, shrinkB=0,
        zorder=8, joinstyle="miter"))
    if not text:
        return
    m = (p0 + p1) / 2.0 + np.asarray(off, float)
    ax.text(m[0], m[1], text, fontsize=style["dim_pt"],
            color=style["dim_text"], rotation=rot, ha="center",
            va="center", rotation_mode="anchor", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.9, alpha=0.95))


def _ext(ax, p0, p1, style):
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=style["dim"],
            lw=0.65, zorder=7, solid_capstyle="butt")


def _note(ax, target, text, tpos, style, color=None, ha="left"):
    color = color or style["ink"]
    ax.annotate(text, xy=target, xytext=tpos, fontsize=style["note_pt"],
                color=color, ha=ha, va="center", zorder=9,
                bbox=dict(fc="white", ec="none", pad=1.0, alpha=0.95),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=0.75,
                                shrinkA=2.0, shrinkB=1.5, mutation_scale=6.5))


def _fit(ax, pad=0.10, iters=4):
    """按已有图元的外接框设坐标范围，并补齐到画布比例。"""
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


def draw(ax, R, r, labels, style=None):
    """等轴测线框画半球壳的轴向剖切；剖切面过球心，近侧半壳去掉。"""
    s = style or STYLE
    sq = s["squash"]

    # 远侧外缘底圆：藏在壳壁后面，画虚线
    q = _base_half(R, sq)
    ax.plot(q[:, 0], q[:, 1], color=s["hidden"], lw=s["hidden_width"],
            ls=s["dash"], zorder=2.4, solid_capstyle="round")

    # 环形剖切面：外弧、内弧与两条底边
    for rad in (R, r):
        q = _half_circle(rad)
        ax.plot(q[:, 0], q[:, 1], color=s["visible"], lw=s["edge_width"],
                zorder=4.2, solid_capstyle="round")
    ax.plot([R, r], [0.0, 0.0], color=s["visible"], lw=s["edge_width"],
            zorder=4.2, solid_capstyle="round")
    ax.plot([-R, -r], [0.0, 0.0], color=s["visible"], lw=s["edge_width"],
            zorder=4.2, solid_capstyle="round")

    # 腔口远侧内缘：内球面的可见轮廓
    q = _base_half(r, sq)
    ax.plot(q[:, 0], q[:, 1], color=s["visible"], lw=s["rim_width"],
            zorder=3.8, solid_capstyle="round")

    # 外径
    yd = -0.62
    _ext(ax, (-R, 0.0), (-R, yd - 0.12), s)
    _ext(ax, (R, 0.0), (R, yd - 0.12), s)
    _dim(ax, (-R, yd), (R, yd), labels["diameter"], (0, -0.42), s)

    # 高
    xh = -R - 0.62
    _ext(ax, (-R, 0.0), (xh - 0.12, 0.0), s)
    _ext(ax, (0.0, R), (xh - 0.12, R), s)
    _dim(ax, (xh, 0.0), (xh, R), labels["height"], (-0.44, 0), s, rot=90)

    # 壁厚：从剖切面右底边引出，量在轮廓外
    yw = -0.22
    _ext(ax, (r, 0.0), (r, yw - 0.12), s)
    _ext(ax, (R, 0.0), (R, yw - 0.12), s)
    _dim(ax, (r, yw), (R, yw), "", (0.0, 0.0), s)
    ax.text(R + 0.16, yw, labels["wall"], fontsize=s["dim_pt"],
            color=s["dim_text"], ha="left", va="center", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.9, alpha=0.95))

    # 内球面注释：指向剖切面上的内球面弧
    _note(ax, (r * math.cos(math.radians(78.0)),
               r * math.sin(math.radians(78.0))),
          labels["inner"], (0.14, 2.52), s, ha="left")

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
        "diameter": data.pop("label_diameter"),
        "height": data.pop("label_height"),
        "wall": data.pop("label_wall"),
        "inner": data.pop("label_inner"),
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()

