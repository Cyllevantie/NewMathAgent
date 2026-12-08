# -*- coding: utf-8 -*-
"""球体四分之一剖切：等轴测线框画一个切去四分之一（x>0 且 y<0）的球体，
两个竖直剖切面交于球心；可见边实线、被遮挡边虚线，不填色。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with
the caller's radius and label texts.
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

INDEX = "D104"
NAME = "球体四分之一剖切"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (7.2, 6.4),
    "axes_rect": [0.03, 0.03, 0.94, 0.94],
    "ink": "#1F3A5F",
    "visible": "#2F5F8F",
    "hidden": "#9DB4C8",
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "accent": "#C77700",
    "edge_width": 1.0,
    "grid_width": 0.7,
    "hidden_width": 0.62,
    "dash": (0, (3, 2)),
    "dim_width": 0.8,
    "dim_pt": 8.8,
    "note_pt": 9.0,
    "kx": 0.45,
    "ky": 0.28,
    "latitudes_deg": (-45.0, 0.0, 45.0),
    "longitudes_deg": (0.0, 45.0, 90.0, 135.0),
    "demo": {
        "R": 2.0,
        "label_radius": "半径 R = 20 mm",
        "label_diameter": "球径 D = 40 mm",
        "label_center": "球心 O",
        "label_cut": "剖切面",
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


def _eye(kx, ky):
    """视线方向单位向量；斜二测把 y 轴深度压向观察者。"""
    v = np.array([kx, -1.0, ky], float)
    return v / np.linalg.norm(v)


def _silhouette(R, kx, ky, n=480):
    """球面轮廓圆（与视线垂直的大圆）；投影为斜置椭圆。"""
    e = _eye(kx, ky)
    a1 = np.cross(e, np.array([0.0, 0.0, 1.0]))
    a1 /= np.linalg.norm(a1)
    a2 = np.cross(e, a1)
    t = np.linspace(0.0, 2.0 * np.pi, n)
    return R * (np.cos(t)[:, None] * a1 + np.sin(t)[:, None] * a2)


def _plot_mask(ax, q, mask, color, lw, ls, z):
    """按掩码把屏幕折线切成若干段画；断点处不连线。"""
    idx = np.flatnonzero(np.diff(np.r_[False, mask, False].astype(int)))
    for a, b in zip(idx[::2], idx[1::2]):
        if b - a < 2:
            continue
        ax.plot(q[a:b, 0], q[a:b, 1], color=color, lw=lw, ls=ls,
                zorder=z, solid_capstyle="round", solid_joinstyle="round")


def _sphere_grid(ax, pts, eye, s, lw):
    """球面网格线：法向朝观察者的实线，背向的虚线。"""
    p = np.asarray(pts, float)
    q = _prj(p, s["kx"], s["ky"])
    removed = (p[:, 0] > 1e-6) & (p[:, 1] < -1e-6)
    front = (p @ eye) > 1e-9
    _plot_mask(ax, q, front & ~removed, s["visible"], lw, "-", 3.0)
    _plot_mask(ax, q, (~front) & ~removed, s["hidden"],
               s["hidden_width"], s["dash"], 2.6)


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


def draw(ax, R, labels, style=None):
    """画切去四分之一（x>0 且 y<0）的球的等轴测线框。"""
    s = style or STYLE
    kx, ky = s["kx"], s["ky"]
    eye = _eye(kx, ky)

    # 球面轮廓：剖掉的象限处断开
    sil = _silhouette(R, kx, ky)
    keep = ~((sil[:, 0] > 1e-6) & (sil[:, 1] < -1e-6))
    _plot_mask(ax, _prj(sil, kx, ky), keep, s["visible"],
               s["edge_width"], "-", 3.4)

    # 球面经纬线：纬线按 z 分层，经线按方位角分层
    t = np.linspace(0.0, 2.0 * np.pi, 360)
    for lat in s["latitudes_deg"]:
        a = np.radians(lat)
        rr, zz = R * np.cos(a), R * np.sin(a)
        pts = np.column_stack([rr * np.cos(t), rr * np.sin(t),
                               np.full_like(t, zz)])
        _sphere_grid(ax, pts, eye, s, s["grid_width"])
    for lon in s["longitudes_deg"]:
        a = np.radians(lon)
        pts = np.column_stack([R * np.cos(t) * np.cos(a),
                               R * np.cos(t) * np.sin(a),
                               R * np.sin(t)])
        _sphere_grid(ax, pts, eye, s, s["grid_width"])

    # 两个剖切面：y=0 的右半圆与 x=0 的前半圆，交线是竖直直径
    ta = np.linspace(-0.5 * np.pi, 0.5 * np.pi, 240)
    face_a = np.column_stack([R * np.cos(ta), np.zeros_like(ta),
                              R * np.sin(ta)])
    tb = np.linspace(0.5 * np.pi, 1.5 * np.pi, 240)
    face_b = np.column_stack([np.zeros_like(tb), R * np.cos(tb),
                              R * np.sin(tb)])
    for face in (face_a, face_b):
        q = _prj(face, kx, ky)
        ax.plot(q[:, 0], q[:, 1], color=s["visible"], lw=s["edge_width"],
                zorder=4.0, solid_capstyle="round")
    crease = _prj([[0.0, 0.0, -R], [0.0, 0.0, R]], kx, ky)
    ax.plot(crease[:, 0], crease[:, 1], color=s["visible"],
            lw=s["edge_width"] + 0.05, zorder=4.1, solid_capstyle="round")

    # 球心
    ox, oy = _prj([[0.0, 0.0, 0.0]], kx, ky)[0]
    ax.plot([ox], [oy], marker="o", ms=2.8, color=s["visible"], zorder=9,
            mec="white", mew=0.6)

    # 半径：球心到赤道与剖切面的交点，只在圆周一端画箭头
    _dim(ax, (ox, oy), (ox + R - 0.06, oy), labels["radius"],
         (0.02, 0.34), s, arrow="-|>")

    # 球径：竖直量取整个球
    vx = ox + 0.20
    _dim(ax, (vx, oy - R + 0.05), (vx, oy + R - 0.05), "", (0, 0), s)
    ax.text(vx, oy - R - 0.24, labels["diameter"], fontsize=s["dim_pt"],
            color=s["dim_text"], ha="center", va="top", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.95))

    # 球心与剖切面
    _note(ax, (ox, oy), labels["center"], (ox - 2.55, oy + 0.55), s,
          ha="right")
    _note(ax, _prj([[0.55 * R, 0.0, 0.55 * R]], kx, ky)[0],
          labels["cut"], (2.45, 2.50), s, color=s["accent"])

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
        "radius": data.pop("label_radius"),
        "diameter": data.pop("label_diameter"),
        "center": data.pop("label_center"),
        "cut": data.pop("label_cut"),
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
