# -*- coding: utf-8 -*-
"""等轴测线框结构图：只画等轴测线，不填色。可见边实线、被遮挡边虚线；
示例是带中心孔与六个均布螺栓孔的圆盘法兰，标出外径、厚度和两处孔径。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with
the caller's flange radii and thickness.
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
from matplotlib.patches import FancyArrowPatch, Polygon

from styles.typography import TYPOGRAPHY

INDEX = "D100"
NAME = "等轴测线框结构图"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (7.0, 3.5),
    "axes_rect": [0.03, 0.03, 0.94, 0.94],
    "ink": "#1F3A5F",
    "visible": "#2F5F8F",
    "hidden": "#9DB4C8",
    "hole_fill": "white",
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "accent": "#C77700",
    "edge_width": 0.88,
    "hidden_width": 0.68,
    "hole_width": 0.85,
    "axis_width": 0.65,
    "dash": (0, (3, 2)),
    "dashdot": (0, (8, 2, 1.2, 2)),
    "dim_width": 0.8,
    "dim_pt": 8.8,
    "note_pt": 9.0,
    "kx": 0.45,
    "ky": 0.28,
    "demo": {
        "R": 2.4,
        "t": 0.55,
        "r_center": 0.68,
        "r_bolt": 1.62,
        "r_bolt_hole": 0.26,
        "n_bolt": 6,
        "label_diameter": "外径 D = 48 mm",
        "label_thickness": "厚度 t = 5.5 mm",
        "label_center": "中心孔 φ14 mm",
        "label_bolts": "6×φ5.5 螺栓孔",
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


def _prj(pts, kx, ky):
    p = np.asarray(pts, float).reshape(-1, 3)
    return np.column_stack([p[:, 0] + kx * p[:, 1],
                            p[:, 2] + ky * p[:, 1]])


def _circle_xy(cx, cy, radius, z, n=260, t0=0.0, t1=2.0 * np.pi):
    a = np.linspace(t0, t1, n)
    return np.column_stack([cx + radius * np.cos(a),
                            cy + radius * np.sin(a),
                            np.full(n, float(z))])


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


def _note(ax, target, text, tpos, style, color=None, ha="left"):
    color = color or style["ink"]
    ax.annotate(text, xy=target, xytext=tpos, fontsize=style["note_pt"],
                color=color, ha=ha, va="center", zorder=9,
                bbox=dict(fc="white", ec="none", pad=0.9, alpha=0.94),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=0.75,
                                shrinkA=2.0, shrinkB=1.5, mutation_scale=6.5))


def _hole(ax, cx, cy, radius, z, kx, ky, style, n=120):
    """盘面上的孔口：白底盖住穿过的中心线，只留一圈可见边。"""
    q = _prj(_circle_xy(cx, cy, radius, z, n=n), kx, ky)
    ax.add_patch(Polygon(q, closed=True, facecolor=style["hole_fill"],
                         edgecolor=style["visible"],
                         linewidth=style["hole_width"], zorder=4.5,
                         joinstyle="round"))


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


def draw(ax, R, t, r_center, r_bolt, r_bolt_hole, labels, n_bolt=6,
         style=None):
    """画带孔法兰盘的等轴测线框：盘面朝上，中心孔与 n_bolt 个螺栓孔均布。"""
    s = style or STYLE
    kx, ky = s["kx"], s["ky"]
    th0 = math.atan(kx)

    # 顶面外圆：整圈可见
    top = _prj(_circle_xy(0.0, 0.0, R, t), kx, ky)
    ax.plot(top[:, 0], top[:, 1], color=s["visible"], lw=s["edge_width"],
            zorder=3.2)

    # 底面：前半圈可见，后半圈被盘体遮住
    back = _prj(_circle_xy(0.0, 0.0, R, 0.0, t0=0.0, t1=np.pi), kx, ky)
    ax.plot(back[:, 0], back[:, 1], color=s["hidden"],
            lw=s["hidden_width"], ls=s["dash"], zorder=2.6)
    front = _prj(_circle_xy(0.0, 0.0, R, 0.0, t0=np.pi, t1=2.0 * np.pi),
                 kx, ky)
    ax.plot(front[:, 0], front[:, 1], color=s["visible"],
            lw=s["edge_width"], zorder=3.4)

    # 四条竖直母线：背面一条被盘体挡住，其余可见
    for k in range(4):
        th = th0 + k * np.pi / 2.0
        p = _prj([[R * math.cos(th), R * math.sin(th), 0.0],
                  [R * math.cos(th), R * math.sin(th), t]], kx, ky)
        hidden = k == 1
        ax.plot(p[:, 0], p[:, 1],
                color=s["hidden"] if hidden else s["visible"],
                lw=s["hidden_width"] if hidden else s["edge_width"],
                ls=s["dash"] if hidden else "-",
                zorder=2.7 if hidden else 3.5)

    # 螺栓孔中心圆
    bolt_circle = _prj(_circle_xy(0.0, 0.0, r_bolt, t), kx, ky)
    ax.plot(bolt_circle[:, 0], bolt_circle[:, 1], color=s["hidden"],
            lw=s["axis_width"], ls=s["dash"], zorder=3.6)

    # 中心孔与均布螺栓孔
    _hole(ax, 0.0, 0.0, r_center, t, kx, ky, s, n=160)
    for k in range(n_bolt):
        a = 2.0 * np.pi * k / n_bolt
        _hole(ax, r_bolt * math.cos(a), r_bolt * math.sin(a),
              r_bolt_hole, t, kx, ky, s, n=90)

    # 十字中心线
    for p0, p1 in (((-1.15 * R, 0.0, t), (1.15 * R, 0.0, t)),
                   ((0.0, -1.15 * R, t), (0.0, 1.15 * R, t))):
        q = _prj([p0, p1], kx, ky)
        ax.plot(q[:, 0], q[:, 1], color=s["hidden"], lw=s["axis_width"],
                ls=s["dashdot"], zorder=4.7)

    # 外径：从底圆的左右极点引线，引线不穿过可见轮廓
    xd = R * math.sqrt(1.0 + kx * kx)
    yside = ky * kx * R / math.sqrt(1.0 + kx * kx)
    yd = -ky * R - 0.35
    _ext(ax, (-xd, -yside), (-xd, yd - 0.12), s)
    _ext(ax, (xd, yside), (xd, yd - 0.12), s)
    _dim(ax, (-xd, yd), (xd, yd), labels["diameter"], (0, -0.42), s)

    # 厚度：引线接在右侧轮廓母线的两端
    xth = xd + 0.38
    _ext(ax, (xd, yside), (xth + 0.122, yside), s)
    _ext(ax, (xd, yside + t), (xth + 0.122, yside + t), s)
    _dim(ax, (xth, yside), (xth, yside + t), labels["thickness"],
         (0.60, 0.0), s, rot=90)

    # 两处孔标注：中心孔用橙色，螺栓孔用墨色
    _note(ax, _prj([[0.42, -0.42, t]], kx, ky)[0], labels["center"],
          (1.45, 1.62), s, color=s["accent"], ha="left")
    _note(ax, _prj([[-0.5 * r_bolt, 0.866 * r_bolt, t]], kx, ky)[0],
          labels["bolts"], (-2.95, 1.62), s, ha="left")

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
        "thickness": data.pop("label_thickness"),
        "center": data.pop("label_center"),
        "bolts": data.pop("label_bolts"),
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
