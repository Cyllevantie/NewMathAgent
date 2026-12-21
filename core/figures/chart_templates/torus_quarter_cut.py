# -*- coding: utf-8 -*-
"""圆环体四分之一剖切：等轴测线框画一个去掉右下四分之一环段的圆环体，
环面网格的可见段实线、被遮挡段虚线，两端为圆形剖切面，
标注外径、管径与环半径。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with
the caller's ring radius, tube radius and labels.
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
from matplotlib.axis import Axis
from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path as MPath
from matplotlib.spines import Spine
from matplotlib.text import Text

from styles.typography import TYPOGRAPHY

INDEX = "D106"
NAME = "圆环体四分之一剖切"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (7.0, 6.6),
    "axes_rect": [0.03, 0.03, 0.94, 0.94],
    "ink": "#1F3A5F",
    "visible": "#2F5F8F",
    "hidden": "#9DB4C8",
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "accent": "#C77700",
    "edge_width": 1.05,
    "rib_width": 0.55,
    "rib_alpha": 0.50,
    "rib_hidden_alpha": 0.36,
    "show_hidden_ribs": True,
    "dash": (0, (3, 2)),
    "center_dash": (0, (8, 2, 1.2, 2)),
    "dim_width": 0.8,
    "dim_pt": 9.2,
    "note_pt": 9.2,
    "kx": 0.45,
    "ky": 0.28,
    "demo": {
        "R": 2.0,
        "r": 0.62,
        "labels": {
            "outer_diameter": "外径 D = 52.4 mm",
            "tube_diameter": "管径 φ12.4 mm",
            "ring_radius": "环半径 R = 20 mm",
            "cut_face": "剖切面",
        },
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


def _ring(radius, t0, t1, n=480):
    """x-z 平面上半径 radius 的圆弧，环体轴线为 y 轴。"""
    t = np.linspace(t0, t1, n)
    return np.column_stack([radius * np.cos(t), np.zeros_like(t),
                            radius * np.sin(t)])


def _tube_section(theta, R, r, phi0, phi1, n=220):
    """环体在环向角 theta 处的管截面：绕中心线的一圈点。"""
    ph = np.linspace(phi0, phi1, n)
    er = np.array([math.cos(theta), 0.0, math.sin(theta)])
    return (R * er[None, :]
            + r * np.cos(ph)[:, None] * er[None, :]
            + r * np.sin(ph)[:, None] * np.array([[0.0, 1.0, 0.0]]))


def _sector_path(R, r, t0, t1, kx, ky, n=400):
    """环带的投影轮廓，用来裁掉环面网格伸出轮廓的线头。"""
    outer = _prj(_ring(R + r, t0, t1, n), kx, ky)
    inner = _prj(_ring(R - r, t1, t0, n), kx, ky)
    verts = np.vstack([outer, inner, outer[:1]])
    codes = ([MPath.MOVETO] + [MPath.LINETO] * (len(outer) - 1)
             + [MPath.LINETO] * len(inner) + [MPath.CLOSEPOLY])
    return MPath(verts, codes)


def _dim(ax, p0, p1, text, off, style, rot=0, arrow="<|-|>"):
    p0 = np.asarray(p0, float)
    p1 = np.asarray(p1, float)
    ax.add_patch(FancyArrowPatch(
        p0, p1, arrowstyle=arrow, mutation_scale=7.5,
        color=style["dim"], lw=style["dim_width"], shrinkA=0, shrinkB=0,
        zorder=8, joinstyle="miter"))
    if text:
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


def _fit(ax, pad=0.09, iters=4):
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
            # 脊线与坐标轴随当前范围伸缩，空文本只是占位，都不参与取景
            if art is ax.patch or isinstance(art, (Spine, Axis)):
                continue
            if isinstance(art, Text) and not art.get_text().strip():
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
    """画圆环体四分之一剖切；R 为环半径，r 为管半径。"""
    s = style or STYLE
    kx, ky = s["kx"], s["ky"]
    t0, t1 = 0.0, 1.5 * np.pi

    # 环带的内外轮廓
    for radius in (R + r, R - r):
        v = _prj(_ring(radius, t0, t1), kx, ky)
        ax.plot(v[:, 0], v[:, 1], color=s["visible"], lw=s["edge_width"],
                zorder=4.5, solid_capstyle="round")

    # 中心线圆：环半径的量取基准
    v = _prj(_ring(R, t0, t1), kx, ky)
    ax.plot(v[:, 0], v[:, 1], color=s["hidden"], lw=0.62,
            ls=s["center_dash"], zorder=2.2)

    # 环面网格：每个管截面按视线分成可见/被遮挡两段，并裁在环带内
    clip = _sector_path(R, r, t0, t1, kx, ky)
    for deg in range(30, 270, 30):
        theta = math.radians(deg)
        k = kx * math.cos(theta) + ky * math.sin(theta)
        a = math.atan(k)
        vis = _prj(_tube_section(theta, R, r, a - np.pi, a), kx, ky)
        line, = ax.plot(vis[:, 0], vis[:, 1], color=s["visible"],
                        lw=s["rib_width"], alpha=s["rib_alpha"], zorder=3.0)
        line.set_clip_path(clip, ax.transData)
        if s["show_hidden_ribs"]:
            hid = _prj(_tube_section(theta, R, r, a, a + np.pi), kx, ky)
            line, = ax.plot(hid[:, 0], hid[:, 1], color=s["hidden"],
                            lw=s["rib_width"], ls=s["dash"],
                            alpha=s["rib_hidden_alpha"], zorder=2.8)
            line.set_clip_path(clip, ax.transData)

    # 两个圆形剖切面
    for theta in (t0, t1):
        v = _prj(_tube_section(theta, R, r, 0.0, 2.0 * np.pi), kx, ky)
        ax.plot(v[:, 0], v[:, 1], color=s["visible"], lw=s["edge_width"],
                zorder=5.0)

    # 环心标记
    c = _prj([[0.0, 0.0, 0.0]], kx, ky)[0]
    ax.plot([c[0] - 0.09, c[0] + 0.09], [c[1], c[1]],
            color=s["dim"], lw=0.65, zorder=6)
    ax.plot([c[0], c[0]], [c[1] - 0.09, c[1] + 0.09],
            color=s["dim"], lw=0.65, zorder=6)

    # 外径
    yd = -3.02
    _ext(ax, (-(R + r), 0.0), (-(R + r), yd - 0.12), s)
    _ext(ax, (R + r, 0.0), (R + r, yd - 0.12), s)
    _dim(ax, (-(R + r), yd), (R + r, yd), labels["outer_diameter"],
         (0.0, -0.40), s)

    # 环半径：由环心量到左侧管中心线，只在管中心线一端画箭头
    _dim(ax, (0.0, 0.0), (-R, 0.0), "", (0.0, 0.0), s, arrow="-|>")
    ax.text(0.0, 0.34, labels["ring_radius"], fontsize=s["dim_pt"],
            color=s["dim_text"], ha="center", va="center", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.93))

    # 管径：量下端剖切面上的管截面直径
    pa = _prj([[0.0, 0.0, -R + r]], kx, ky)[0]
    pb = _prj([[0.0, 0.0, -R - r]], kx, ky)[0]
    _dim(ax, pa, pb, "", (0.0, 0.0), s)
    _note(ax, (pa + pb) / 2.0, labels["tube_diameter"], (0.95, -1.50), s)

    # 剖切面
    _note(ax, _prj([[R, 0.0, 0.0]], kx, ky)[0], labels["cut_face"],
          (3.02, 1.20), s, color=s["accent"])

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
    draw(ax, **demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
