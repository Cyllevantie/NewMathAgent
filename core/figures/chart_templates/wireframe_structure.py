# -*- coding: utf-8 -*-
"""透明线框结构图：等轴测透明线框画一个空心圆筒，前/后轮廓分实虚，
中部开窗露出内孔；适合看整体构造与内部贯通关系。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with
the caller's radii, length and window span.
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
from matplotlib.patches import FancyArrowPatch, PathPatch, Polygon
from matplotlib.path import Path as MPath

from styles.typography import TYPOGRAPHY

INDEX = "D98"
NAME = "透明线框结构图"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (7.0, 4.2),
    "axes_rect": [0.03, 0.03, 0.94, 0.94],
    "ink": "#1F3A5F",
    "visible": "#2F5F8F",
    "hidden": "#9DB4C8",
    "fill": "#EAF2FA",
    "fill_alpha": 0.55,
    "hatch": "#94A3B8",
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "accent": "#C77700",
    "edge_width": 1.0,
    "hidden_width": 0.78,
    "dash": (0, (3, 2)),
    "dim_width": 0.8,
    "dim_pt": 8.8,
    "note_pt": 9.0,
    "kx": 0.45,
    "ky": 0.28,
    "demo": {
        "R": 1.7,
        "r": 1.0,
        "L": 6.0,
        "w0": 2.25,
        "w1": 5.25,
        "label_length": "长度 L = 60 mm",
        "label_diameter": "外径 D = 34 mm",
        "label_wall": "壁厚 t = 7 mm",
        "label_core": "内孔",
        "label_window": "开窗",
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


def _circle_x(x, radius, n=240, cy=0.0, cz=0.0):
    t = np.linspace(0.0, 2.0 * np.pi, n)
    return np.column_stack([np.full(n, float(x)),
                            cy + radius * np.cos(t),
                            cz + radius * np.sin(t)])


def _tangent(kx, ky):
    return math.atan2(1.0, ky)


def _silhouette(x0, x1, radius, kx, ky, n=180):
    tt = _tangent(kx, ky)
    t1 = np.linspace(tt, tt + np.pi, n)
    t2 = np.linspace(tt + np.pi, tt + 2 * np.pi, n)
    left = np.column_stack([x0 + kx * radius * np.cos(t1),
                            radius * np.sin(t1) + ky * radius * np.cos(t1)])
    right = np.column_stack([x1 + kx * radius * np.cos(t2),
                             radius * np.sin(t2) + ky * radius * np.cos(t2)])
    return np.vstack([left, right])


def _hull(pts):
    p = sorted(set(map(tuple, np.round(np.asarray(pts, float), 6))))

    def cross(o, a, b):
        return ((a[0] - o[0]) * (b[1] - o[1])
                - (a[1] - o[1]) * (b[0] - o[0]))

    lo, up = [], []
    for q in p:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(up) >= 2 and cross(up[-2], up[-1], q) <= 0:
            up.pop()
        up.append(q)
    return np.asarray(lo[:-1] + up[:-1], float)


def _ring_path(outer, inner):
    o = np.asarray(outer, float)
    i = np.asarray(inner, float)[::-1]
    verts = np.vstack([o, o[:1], i, i[:1]])
    codes = ([MPath.MOVETO] + [MPath.LINETO] * (len(o) - 1)
             + [MPath.CLOSEPOLY] + [MPath.MOVETO]
             + [MPath.LINETO] * (len(i) - 1) + [MPath.CLOSEPOLY])
    return MPath(verts, codes)


def _annulus_fill(ax, x, r_out, r_in, kx, ky, color, alpha, z):
    outer = _prj(_circle_x(x, r_out), kx, ky)
    inner = _prj(_circle_x(x, r_in), kx, ky)
    ax.add_patch(PathPatch(_ring_path(outer, inner), facecolor=color,
                           edgecolor="none", alpha=alpha, zorder=z))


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


def draw(ax, R, r, L, w0, w1, labels, style=None):
    """画空心圆筒的透明线框；w0/w1 是开窗沿轴向的起止位置。"""
    s = style or STYLE
    kx, ky = s["kx"], s["ky"]
    tt = _tangent(kx, ky)

    # 外筒极淡填充，压出体积但不遮住后面的线
    ax.add_patch(Polygon(_hull(_silhouette(0.0, L, R, kx, ky)), closed=True,
                         facecolor=s["fill"], edgecolor="none",
                         alpha=s["fill_alpha"], zorder=2))

    # 左端面：外圆后半段被遮住；内孔整圈虚线
    ql = _prj(_circle_x(0.0, R), kx, ky)
    t = np.linspace(0.0, 2.0 * np.pi, len(ql))
    mask = np.cos(t) > 0
    ax.plot(ql[mask, 0], ql[mask, 1], color=s["hidden"],
            lw=s["hidden_width"], ls=s["dash"], zorder=2.8)
    ax.plot(ql[~mask, 0], ql[~mask, 1], color=s["visible"],
            lw=s["edge_width"], zorder=3.0)
    ql_in = _prj(_circle_x(0.0, r), kx, ky)
    ax.plot(ql_in[:, 0], ql_in[:, 1], color=s["hidden"],
            lw=s["hidden_width"], ls=s["dash"], zorder=2.9)

    # 右端面：外圆、内孔可见，端面壁厚淡填充
    _annulus_fill(ax, L, R, r, kx, ky, s["fill"], 0.75, 2.4)
    qr = _prj(_circle_x(L, R), kx, ky)
    ax.plot(qr[:, 0], qr[:, 1], color=s["visible"], lw=s["edge_width"],
            zorder=3.2)
    qr_in = _prj(_circle_x(L, r), kx, ky)
    ax.plot(qr_in[:, 0], qr_in[:, 1], color=s["visible"], lw=0.85,
            zorder=3.3)

    # 上下两条外轮廓母线
    for sign in (1, -1):
        y0, z0 = sign * R * math.cos(tt), sign * R * math.sin(tt)
        p = _prj([[0.0, y0, z0], [L, y0, z0]], kx, ky)
        ax.plot(p[:, 0], p[:, 1], color=s["visible"], lw=s["edge_width"],
                zorder=3.1)

    # 内孔母线：窗口段可见，其余被外壁遮住
    for sign in (1, -1):
        y0, z0 = sign * r * math.cos(tt), sign * r * math.sin(tt)
        for xa, xb, visible in ((0.0, w0, False), (w0, w1, True),
                                (w1, L, False)):
            p = _prj([[xa, y0, z0], [xb, y0, z0]], kx, ky)
            ax.plot(p[:, 0], p[:, 1],
                    color=s["visible"] if visible else s["hidden"],
                    lw=0.85 if visible else s["hidden_width"],
                    ls="-" if visible else s["dash"], zorder=3.15)

    # 开窗两端的切口弧
    for xw in (w0, w1):
        t = np.linspace(-np.pi / 2, np.pi / 2, 120) + np.pi
        arc = np.column_stack([np.full_like(t, xw), R * np.cos(t),
                               R * np.sin(t)])
        q = _prj(arc, kx, ky)
        ax.plot(q[:, 0], q[:, 1], color=s["visible"], lw=s["edge_width"],
                zorder=3.4)

    # 轴线
    axis_pts = _prj([[-0.55, 0, 0], [L + 0.6, 0, 0]], kx, ky)
    ax.plot(axis_pts[:, 0], axis_pts[:, 1], color=s["hidden"], lw=0.7,
            ls=(0, (7, 2, 1.2, 2)), zorder=5)

    # 长度
    yd = -R - 0.85
    _ext(ax, (0, -R), (0, yd - 0.12), s)
    _ext(ax, (L, -R), (L, yd - 0.12), s)
    _dim(ax, (0, yd), (L, yd), labels["length"], (0, -0.38), s)

    # 外径
    xd = L + 0.70
    _ext(ax, (L, -R), (xd + 0.12, -R), s)
    _ext(ax, (L, R), (xd + 0.12, R), s)
    _dim(ax, (xd, -R), (xd, R), labels["diameter"], (0.45, 0), s, rot=90)

    # 壁厚
    xw = L + 0.25
    _ext(ax, (L, -r), (xw + 0.10, -r), s)
    _ext(ax, (L, -R), (xw + 0.10, -R), s)
    _dim(ax, (xw, -r), (xw, -R), "", (0, 0), s)
    ax.text(xw + 0.50, -1.95, labels["wall"], fontsize=s["dim_pt"],
            color=s["dim_text"], ha="left", va="bottom", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.7, alpha=0.92))
    ax.plot([xw + 0.38, xw + 0.08], [-1.86, (r + R) / 2 * -1],
            color=s["dim"], lw=0.6, zorder=7)

    # 两个注释：开窗用橙色，内孔用墨色
    _note(ax, _prj([[w0, 0.0, R]], kx, ky)[0], labels["window"],
          (w0 - 0.95, 2.30), s, color=s["accent"], ha="left")
    _note(ax, _prj([[0.9, 0.0, -r * math.sin(tt)]], kx, ky)[0],
          labels["core"], (0.05, -2.35), s)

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
        "wall": data.pop("label_wall"),
        "core": data.pop("label_core"),
        "window": data.pop("label_window"),
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
