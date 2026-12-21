# -*- coding: utf-8 -*-
"""渐变蓝结构图：用「深蓝—亮青白—深蓝」渐变画一个完整的空心圆筒，
只表现物理对象的外观整体，不剖切、不开窗；内部构造交给 D98/D99。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with
the caller's radii and length.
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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, PathPatch, Polygon
from matplotlib.path import Path as MPath

from styles.typography import TYPOGRAPHY

INDEX = "D101"
NAME = "渐变蓝结构图"

# 深蓝 -> 亮青白 -> 深蓝；中段一条近白高光带。
BODY = [
    (0.00, "#0B3159"),
    (0.18, "#14508F"),
    (0.36, "#2E73B4"),
    (0.46, "#8FC7E8"),
    (0.50, "#E8F7FF"),
    (0.54, "#8FC7E8"),
    (0.64, "#2E73B4"),
    (0.82, "#14508F"),
    (1.00, "#0B3159"),
]

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (6.8, 4.0),
    "axes_rect": [0.03, 0.03, 0.94, 0.94],
    "edge": "#123E6B",
    "end_fill": "#14508F",
    "end_alpha": 0.90,
    "body_alpha": 0.94,
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "edge_width": 1.1,
    "dim_width": 0.8,
    "dim_pt": 8.8,
    "note_pt": 9.0,
    "kx": 0.45,
    "ky": 0.28,
    "demo": {
        "R": 1.7,
        "r": 1.0,
        "L": 6.0,
        "label_length": "长度 L = 60 mm",
        "label_diameter": "外径 D = 34 mm",
        "label_bore": "内孔 d = 20 mm",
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


def _circle_x(x, radius, n=280, cy=0.0, cz=0.0):
    t = np.linspace(0.0, 2.0 * np.pi, n)
    return np.column_stack([np.full(n, float(x)),
                            cy + radius * np.cos(t),
                            cz + radius * np.sin(t)])


def _tangent(ky):
    return math.atan2(1.0, ky)


def _silhouette(x0, x1, radius, kx, ky, n=200):
    tt = _tangent(ky)
    t1 = np.linspace(tt, tt + np.pi, n)
    t2 = np.linspace(tt + np.pi, tt + 2 * np.pi, n)
    left = np.column_stack([x0 + kx * radius * np.cos(t1),
                            radius * np.sin(t1) + ky * radius * np.cos(t1)])
    right = np.column_stack([x1 + kx * radius * np.cos(t2),
                             radius * np.sin(t2) + ky * radius * np.cos(t2)])
    return np.vstack([left, right])


def _ring_path(outer, inner):
    o = np.asarray(outer, float)
    i = np.asarray(inner, float)[::-1]
    verts = np.vstack([o, o[:1], i, i[:1]])
    codes = ([MPath.MOVETO] + [MPath.LINETO] * (len(o) - 1)
             + [MPath.CLOSEPOLY] + [MPath.MOVETO]
             + [MPath.LINETO] * (len(i) - 1) + [MPath.CLOSEPOLY])
    return MPath(verts, codes)


def _ramp(stops, n=512):
    cmap = LinearSegmentedColormap.from_list("fma", stops, N=n)
    return cmap(np.linspace(0.0, 1.0, n))


def _paint(ax, path, bounds, alpha, z):
    patch = PathPatch(path, facecolor="none", edgecolor="none", zorder=z)
    ax.add_patch(patch)
    ramp = _ramp(BODY).reshape(-1, 1, 4)
    aspect, adjustable = ax.get_aspect(), ax.get_adjustable()
    im = ax.imshow(ramp, extent=bounds, origin="lower", aspect="auto",
                   interpolation="bilinear", alpha=alpha, zorder=z)
    ax.set_aspect(aspect, adjustable=adjustable)
    im.set_clip_path(patch)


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
    """画完整空心圆筒的外观整体：主体渐变、右端环形端面、不剖切。"""
    s = style or STYLE
    kx, ky = s["kx"], s["ky"]

    # 主体：整块渐变，剪到投影轮廓内
    body = _silhouette(0.0, L, R, kx, ky)
    body_path = MPath(np.vstack([body, body[:1]]),
                      [MPath.MOVETO] + [MPath.LINETO] * (len(body) - 1)
                      + [MPath.CLOSEPOLY])
    ys = body[:, 1]
    _paint(ax, body_path, (body[:, 0].min(), body[:, 0].max(),
                           ys.min(), ys.max()), s["body_alpha"], 2)

    # 右端面：外圆与内孔之间的环形面，压深一档
    outer = _prj(_circle_x(L, R), kx, ky)
    inner = _prj(_circle_x(L, r), kx, ky)
    ax.add_patch(PathPatch(_ring_path(outer, inner),
                           facecolor=s["end_fill"], edgecolor="none",
                           alpha=s["end_alpha"], zorder=3))

    # 轮廓：主体外轮廓 + 右端内外圆
    ax.add_patch(Polygon(body, closed=True, facecolor="none",
                         edgecolor=s["edge"], lw=s["edge_width"],
                         zorder=4))
    ax.plot(outer[:, 0], outer[:, 1], color=s["edge"],
            lw=s["edge_width"], zorder=4.1)
    ax.plot(inner[:, 0], inner[:, 1], color=s["edge"], lw=0.95,
            zorder=4.2)

    # 长度
    yd = -R - 0.70
    _ext(ax, (0.0, -R), (0.0, yd - 0.12), s)
    _ext(ax, (L, -R), (L, yd - 0.12), s)
    _dim(ax, (0.0, yd), (L, yd), labels["length"], (0.0, -0.36), s)

    # 外径
    xd = L + 0.65
    _ext(ax, (L, -R), (xd + 0.12, -R), s)
    _ext(ax, (L, R), (xd + 0.12, R), s)
    _dim(ax, (xd, -R), (xd, R), labels["diameter"], (0.42, 0), s, rot=90)

    # 内孔：从右端内圆引一条引线，避免压在渐变上
    p = _prj([[L, -r * math.cos(0.0), -r]], kx, ky)[0]
    ax.annotate(labels["bore"], xy=p, xytext=(xd + 0.25, -1.35),
                fontsize=s["note_pt"], color=s["dim_text"], ha="left",
                va="center", zorder=9,
                bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.94),
                arrowprops=dict(arrowstyle="-|>", color=s["dim"],
                                lw=0.75, shrinkA=2.0, shrinkB=1.5,
                                mutation_scale=6.5))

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
        "length": data.pop("label_length"),
        "diameter": data.pop("label_diameter"),
        "bore": data.pop("label_bore"),
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
