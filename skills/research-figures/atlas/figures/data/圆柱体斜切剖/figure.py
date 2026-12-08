# -*- coding: utf-8 -*-
"""圆柱体斜切剖：等轴测透明线框画一段被斜平面切开的圆柱，
左端椭圆、可见母线分实虚，斜切面淡蓝填充并用橙色标注；
另配轴长与外径两处尺寸。适合看斜面位置与切开后的立体形状。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with
the caller's radius, axis length and cut angle.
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
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Polygon
from matplotlib.text import Text

from styles.typography import TYPOGRAPHY

INDEX = "D102"
NAME = "圆柱体斜切剖"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (7.2, 4.3),
    "axes_rect": [0.03, 0.03, 0.94, 0.94],
    "ink": "#1F3A5F",
    "visible": "#2F5F8F",
    "hidden": "#9DB4C8",
    "fill": "#F4F8FC",
    "fill_alpha": 0.32,
    "cut_fill": "#DCEBF7",
    "cut_alpha": 0.62,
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
        "R": 1.4,
        "L": 5.25,
        "angle": 40.0,
        "label_cut": "斜切面",
        "label_gen": "可见母线",
        "label_length": "轴长 L = 60 mm",
        "label_diameter": "外径 D = 32 mm",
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


def _fit(ax, pad=0.08, iters=4):
    """按已有图元的外接框设坐标范围，并补齐到画布比例。"""
    fig = ax.figure
    fw, fh = fig.get_size_inches()
    # 用未按等比例收缩的原始框，否则 ar 会退化为 1，图周围留白过大
    pos = ax.get_position(original=True)
    ar = (pos.width * fw) / (pos.height * fh)
    xs, ys = [], []
    for _ in range(iters):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        xs, ys = [], []
        for art in ax.get_children():
            if art is ax.patch:
                continue
            # 只统计真正画出来的图元；坐标轴框/刻度会把范围越撑越大
            if isinstance(art, Text):
                if not art.get_text().strip():
                    continue
            elif not isinstance(art, (Polygon, Line2D, FancyArrowPatch)):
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


def draw(ax, R, L, angle, labels, style=None):
    """画被斜平面切开的圆柱；angle 是切面相对横截面的倾角（度）。"""
    s = style or STYLE
    kx, ky = s["kx"], s["ky"]
    tt = _tangent(kx, ky)
    m = math.tan(math.radians(angle))

    # 斜切面：过轴线中点 (L, 0, 0)、绕 y 轴倾斜 angle 的平面
    tc = np.linspace(0.0, 2.0 * np.pi, 400)
    cut3 = np.column_stack([L - m * R * np.sin(tc),
                            R * np.cos(tc), R * np.sin(tc)])
    cut = _prj(cut3, kx, ky)

    # 左端圆形投影与斜切面围出的轮廓，极淡填充压出体积
    tleft = np.linspace(tt, tt + np.pi, 160)
    left = np.column_stack([kx * R * np.cos(tleft),
                            R * np.sin(tleft) + ky * R * np.cos(tleft)])
    ax.add_patch(Polygon(_hull(np.vstack([left, cut])), closed=True,
                         facecolor=s["fill"], edgecolor="none",
                         alpha=s["fill_alpha"], zorder=2))

    # 左端面：外圆内侧半被圆柱遮住，画虚线；外侧半实线
    ql = _prj(_circle_x(0.0, R), kx, ky)
    t = np.linspace(0.0, 2.0 * np.pi, len(ql))
    mask = np.cos(t) > 0
    ax.plot(ql[mask, 0], ql[mask, 1], color=s["hidden"],
            lw=s["hidden_width"], ls=s["dash"], zorder=2.9)
    ax.plot(ql[~mask, 0], ql[~mask, 1], color=s["visible"],
            lw=s["edge_width"], zorder=3.0)

    # 斜切面：淡蓝填充 + 整圈实轮廓（切面朝向观察者）
    ax.add_patch(Polygon(cut, closed=True, facecolor=s["cut_fill"],
                         edgecolor="none", alpha=s["cut_alpha"],
                         zorder=2.2))
    ax.plot(cut[:, 0], cut[:, 1], color=s["visible"], lw=s["edge_width"],
            zorder=3.4, solid_capstyle="round")

    # 上下两条可见母线：从左端切点一直画到斜切面
    for sign in (1, -1):
        y0, z0 = sign * R * math.cos(tt), sign * R * math.sin(tt)
        x_end = L - m * z0
        p = _prj([[0.0, y0, z0], [x_end, y0, z0]], kx, ky)
        ax.plot(p[:, 0], p[:, 1], color=s["visible"], lw=s["edge_width"],
                zorder=3.2)

    # 轴线
    axis_pts = _prj([[-0.55, 0, 0], [L + 0.65, 0, 0]], kx, ky)
    ax.plot(axis_pts[:, 0], axis_pts[:, 1], color=s["hidden"], lw=0.7,
            ls=(0, (7, 2, 1.2, 2)), zorder=5)

    # 轮廓上下切点：尺寸界线从这里引出，避免横线切进端面椭圆
    y_top = R * math.hypot(1.0, ky)
    y_bot = -y_top
    x_top = kx * R * math.cos(tt)
    x_bot = -x_top

    # 轴长尺寸
    yd = y_bot - 0.55
    _ext(ax, (0, y_bot), (0, yd - 0.12), s)
    _ext(ax, (L, y_bot), (L, yd - 0.12), s)
    _dim(ax, (0, yd), (L, yd), labels["length"], (0, -0.34), s)

    # 外径尺寸（左端面）
    xd = -0.85
    _ext(ax, (x_bot, y_bot), (xd - 0.12, y_bot), s)
    _ext(ax, (x_top, y_top), (xd - 0.12, y_top), s)
    _dim(ax, (xd, y_bot), (xd, y_top), labels["diameter"], (-0.42, 0), s,
         rot=90)

    # 两个标注：斜切面用橙色，可见母线用墨色
    _note(ax, _prj([[L - m * R * 0.7, R * 0.72, R * 0.7]], kx, ky)[0],
          labels["cut"], (L - 1.30, 2.05), s, color=s["accent"], ha="center")
    _note(ax, _prj([[2.3, R * math.cos(tt), R * math.sin(tt)]], kx, ky)[0],
          labels["gen"], (0.15, 2.00), s, ha="left")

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
        "cut": data.pop("label_cut"),
        "gen": data.pop("label_gen"),
        "length": data.pop("label_length"),
        "diameter": data.pop("label_diameter"),
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
