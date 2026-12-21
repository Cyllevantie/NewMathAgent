# -*- coding: utf-8 -*-
"""空心圆筒剖切：等轴测线框画一个空心圆筒，前端中部开窗露出内孔，
可见边实线、被遮挡边虚线；标注长度、外径与壁厚。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with
the caller's radii, length, window span and labels.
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
from matplotlib.patches import FancyArrowPatch

from styles.typography import TYPOGRAPHY

INDEX = "D103"
NAME = "空心圆筒剖切"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (7.2, 4.5),
    "axes_rect": [0.02, 0.02, 0.96, 0.96],
    "ink": "#1F3A5F",
    "visible": "#2F5F8F",
    "hidden": "#9DB4C8",
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "accent": "#C77700",
    "edge_width": 1.0,
    "inner_width": 0.85,
    "hidden_width": 0.78,
    "gen_width": 0.75,
    "dash": (0, (3, 2)),
    "axis_dash": (0, (7, 2, 1.2, 2)),
    "dim_width": 0.8,
    "dim_pt": 9.0,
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
        "label_core": "内孔（空心）",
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


def _circle_x(x, radius, t0=0.0, t1=2.0 * np.pi, n=240):
    """x = const 平面上的圆（或圆弧），y-z 参数化。"""
    t = np.linspace(t0, t1, n)
    return np.column_stack([np.full(n, float(x)),
                            radius * np.cos(t),
                            radius * np.sin(t)])


def _plot(ax, v, color, lw, ls="-", z=3.0, alpha=1.0):
    ax.plot(v[:, 0], v[:, 1], color=color, lw=lw, ls=ls, zorder=z,
            alpha=alpha, solid_capstyle="round")


def _seg(ax, pts, color, lw, ls="-", z=3.0, alpha=1.0, kx=0.45, ky=0.28):
    _plot(ax, _prj(pts, kx, ky), color, lw, ls, z, alpha)


def _clip_y(pts, kx, ky, lo, hi):
    """按屏幕纵坐标裁掉轮廓外的弧段，避免线头越过外形线。"""
    v = _prj(pts, kx, ky)
    keep = (v[:, 1] >= lo - 1e-9) & (v[:, 1] <= hi + 1e-9)
    return v[keep]


def _dim(ax, p0, p1, text, off, style, rot=0):
    p0 = np.asarray(p0, float)
    p1 = np.asarray(p1, float)
    ax.add_patch(FancyArrowPatch(
        p0, p1, arrowstyle="<|-|>", mutation_scale=7.5,
        color=style["dim"], lw=style["dim_width"], shrinkA=0, shrinkB=0,
        zorder=8, joinstyle="miter"))
    if not text:
        return
    m = (p0 + p1) / 2.0 + np.asarray(off, float)
    ax.text(m[0], m[1], text, fontsize=style["dim_pt"],
            color=style["dim_text"], rotation=rot, ha="center",
            va="center", rotation_mode="anchor", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.95))


def _ext(ax, p0, p1, style):
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=style["dim"],
            lw=0.65, zorder=7, solid_capstyle="butt")


def _note(ax, target, text, tpos, style, color=None, ha="left"):
    color = color or style["ink"]
    ax.annotate(text, xy=target, xytext=tpos, fontsize=style["note_pt"],
                color=color, ha=ha, va="center", zorder=9,
                bbox=dict(fc="white", ec="none", pad=0.9, alpha=0.95),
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
    """画空心圆筒的等轴测线框；w0/w1 是开窗沿轴向的起止位置。"""
    s = style or STYLE
    kx, ky = s["kx"], s["ky"]

    # 上下两条外轮廓母线：开窗只去掉前半壁，这两条始终是剩余半壳的边
    for sign in (1, -1):
        _seg(ax, [[0.0, 0.0, sign * R], [L, 0.0, sign * R]],
             s["visible"], s["edge_width"], z=3.1, kx=kx, ky=ky)

    # 左端面：近半圈可见，背半圈与内孔被筒壁遮住
    _seg(ax, _circle_x(0.0, R, np.pi / 2, 3 * np.pi / 2), s["visible"],
         s["edge_width"], z=3.0, kx=kx, ky=ky)
    _plot(ax, _clip_y(_circle_x(0.0, R, -np.pi / 2, np.pi / 2), kx, ky,
                      -R, R), s["hidden"], s["hidden_width"], ls=s["dash"],
          z=2.8)
    _seg(ax, _circle_x(0.0, r), s["hidden"], s["hidden_width"],
         ls=s["dash"], z=2.9, kx=kx, ky=ky)

    # 右端面：外圆与内孔都朝向观察者
    _seg(ax, _circle_x(L, R), s["visible"], s["edge_width"], z=3.2,
         kx=kx, ky=ky)
    _seg(ax, _circle_x(L, r), s["visible"], s["inner_width"], z=3.3,
         kx=kx, ky=ky)

    # 中部开窗：两端的半环切口（外弧、内弧、两条径向边）
    for xw in (w0, w1):
        _plot(ax, _clip_y(_circle_x(xw, R, np.pi / 2, 3 * np.pi / 2), kx, ky,
                          -R, R), s["visible"], s["edge_width"], z=3.4)
        _seg(ax, _circle_x(xw, r, np.pi / 2, 3 * np.pi / 2), s["visible"],
             s["inner_width"], z=3.4, kx=kx, ky=ky)
        for sign in (1, -1):
            _seg(ax, [[xw, 0.0, sign * r], [xw, 0.0, sign * R]],
                 s["visible"], s["inner_width"], z=3.4, kx=kx, ky=ky)

    # 剖切面：筒壁在 y=0 平面上的两条轴向切边
    for sign in (1, -1):
        _seg(ax, [[w0, 0.0, sign * r], [w1, 0.0, sign * r]],
             s["visible"], s["inner_width"], z=3.5, kx=kx, ky=ky)

    # 内孔：窗口内可见远壁中线，窗口外的上下母线被外壁遮住
    _seg(ax, [[w0, r, 0.0], [w1, r, 0.0]], s["visible"], 0.7, z=3.15,
         alpha=0.8, kx=kx, ky=ky)
    for sign in (1, -1):
        _seg(ax, [[0.0, 0.0, sign * r], [w0, 0.0, sign * r]], s["hidden"],
             0.7, ls=s["dash"], z=2.9, kx=kx, ky=ky)
        _seg(ax, [[w1, 0.0, sign * r], [L, 0.0, sign * r]], s["hidden"],
             0.7, ls=s["dash"], z=2.9, kx=kx, ky=ky)

    # 外壁后母线整段被遮；前母线在开窗处断开
    _seg(ax, [[0.0, R, 0.0], [L, R, 0.0]], s["hidden"], s["gen_width"],
         ls=s["dash"], z=2.8, kx=kx, ky=ky)
    _seg(ax, [[0.0, -R, 0.0], [w0, -R, 0.0]], s["visible"], s["gen_width"],
         z=3.6, alpha=0.9, kx=kx, ky=ky)
    _seg(ax, [[w1, -R, 0.0], [L, -R, 0.0]], s["visible"], s["gen_width"],
         z=3.6, alpha=0.9, kx=kx, ky=ky)

    # 轴线
    _seg(ax, [[-0.5, 0.0, 0.0], [L + 0.55, 0.0, 0.0]], s["hidden"], 0.7,
         ls=s["axis_dash"], z=3.8, kx=kx, ky=ky)

    # 长度
    yd = -2.42
    _ext(ax, (0.0, -R), (0.0, yd - 0.12), s)
    _ext(ax, (L, -R), (L, yd - 0.12), s)
    _dim(ax, (0.0, yd), (L, yd), labels["length"], (0, -0.42), s)

    # 外径：尺寸线落在端面投影之外，不压端面圆
    xd = L + 0.85
    _ext(ax, (L, -R), (xd + 0.12, -R), s)
    _ext(ax, (L, R), (xd + 0.12, R), s)
    _dim(ax, (xd, -R), (xd, R), labels["diameter"], (0.42, 0), s, rot=90)

    # 壁厚：沿端面顶部竖直直径量取
    _dim(ax, (L, r), (L, R), "", (0, 0), s)
    ax.text(L, R + 0.22, labels["wall"], fontsize=s["dim_pt"],
            color=s["dim_text"], ha="center", va="bottom", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.7, alpha=0.95))

    # 内孔注释：落在开窗的空腔里，避开所有实线
    _note(ax, _prj([[3.95, r, 0.0]], kx, ky)[0], labels["core"],
          (3.45, 0.80), s, color=s["accent"], ha="center")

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
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
