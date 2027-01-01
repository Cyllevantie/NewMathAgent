# -*- coding: utf-8 -*-
"""同心多层圆筒截面：三层同心环的横截面，浅蓝填充 + 斜线切纹，
标注内径、外径与由内到外各层的壁厚。

Generic schematic; the demo data are synthetic.  Replace ``demo_data`` with
the caller's layer radii and labels.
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
from matplotlib.lines import Line2D
from matplotlib.patches import (Arc, Circle, FancyArrowPatch, PathPatch,
                                Polygon, Rectangle)
from matplotlib.path import Path as MPath
from matplotlib.text import Text

from styles.typography import TYPOGRAPHY

INDEX = "D108"
NAME = "同心多层圆筒截面"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (6.6, 5.6),
    "axes_rect": [0.03, 0.03, 0.94, 0.94],
    "ink": "#374151",
    "section": "#DCEBF7",
    "hatch": "#94A3B8",
    "hatch_pattern": "///",
    "hatch_width": 0.4,
    "centerline": "#9DB4C8",
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "edge_width": 1.0,
    "dim_width": 0.85,
    "dim_pt": 9.0,
    "demo": {
        "radii": [0.65, 0.95, 1.35, 1.75],
        "label_inner": "内径 φ130",
        "label_outer": "外径 φ350",
        "label_wall": "壁厚 30 / 40 / 40",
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
        "hatch.linewidth": STYLE["hatch_width"],
        "axes.unicode_minus": False,
    })


def _ring(radius, n=361):
    t = np.linspace(0.0, 2.0 * np.pi, n)
    return np.column_stack([radius * np.cos(t), radius * np.sin(t)])


def _orient(pts):
    """返回逆时针、首尾闭合的环。"""
    p = np.asarray(pts, float)
    if not np.allclose(p[0], p[-1]):
        p = np.vstack([p, p[0]])
    area = 0.5 * np.sum(p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1])
    if area < 0:
        p = p[::-1]
    return p


def _codes(p):
    c = np.full(len(p), MPath.LINETO, dtype=np.uint8)
    c[0] = MPath.MOVETO
    c[-1] = MPath.CLOSEPOLY
    return c


def _ring_path(p):
    return MPath(p, _codes(p))


def _annulus_fill(ax, r_out, r_in, style, z):
    """一个环形截面：浅蓝底 + 斜线切纹 + 墨色轮廓，内环挖空。"""
    outer = _orient(_ring(r_out))
    inner = _orient(_ring(r_in))[::-1]
    path = MPath.make_compound_path(_ring_path(outer), _ring_path(inner))
    ax.add_patch(PathPatch(path, facecolor=style["section"],
                           edgecolor=style["hatch"],
                           hatch=style["hatch_pattern"], linewidth=0.0,
                           zorder=z))
    ax.add_patch(PathPatch(path, facecolor="none", edgecolor=style["ink"],
                           lw=style["edge_width"], zorder=z + 0.5))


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


def _leader(ax, target, textpos, text, style, ha="left"):
    ax.annotate(text, xy=target, xytext=textpos, fontsize=style["dim_pt"],
                color=style["dim_text"], ha=ha, va="center", zorder=9,
                bbox=dict(fc="white", ec="none", pad=0.9, alpha=0.94),
                arrowprops=dict(arrowstyle="-|>", color=style["dim"],
                                lw=0.8, shrinkA=2.0, shrinkB=2.0,
                                mutation_scale=7.0))
    ax.plot([target[0]], [target[1]], marker="o", ms=2.0,
            color=style["dim"], zorder=9)


def _fit(ax, pad=0.075, iters=8):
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
            # 只量真正画出来的图元；坐标轴/脊线即使隐藏也会给出整幅画布的外接框
            if art is ax.patch or not art.get_visible():
                continue
            if isinstance(art, Text):
                if not art.get_text().strip():
                    continue
            elif not isinstance(art, (Line2D, Polygon, Rectangle, Circle,
                                      PathPatch, FancyArrowPatch, Arc)):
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


def draw(ax, radii, labels, style=None):
    """画同心多层圆筒的横截面；radii 由内到外，n+1 个半径围成 n 层。"""
    s = style or STYLE
    radii = [float(v) for v in radii]
    if len(radii) < 3:
        raise ValueError("radii 至少 3 个值，才能围出两层同心环")
    if any(b <= a for a, b in zip(radii, radii[1:])):
        raise ValueError("radii 必须由内到外严格递增")

    # 每层一个环形填充；相邻层共用半径，最后统一描各圈轮廓
    for i in range(len(radii) - 1):
        _annulus_fill(ax, radii[i + 1], radii[i], s, z=2.0 + 0.1 * i)
    for r in radii:
        ax.add_patch(Circle((0.0, 0.0), r, facecolor="none",
                            edgecolor=s["ink"], lw=s["edge_width"],
                            zorder=3.0))

    # 十字中心线，略伸出最外圈
    reach = radii[-1] + 0.30
    for p0, p1 in (((-reach, 0.0), (reach, 0.0)),
                   ((0.0, -reach), (0.0, reach))):
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=s["centerline"],
                lw=0.7, ls=(0, (9, 3, 2, 3)), zorder=4,
                solid_capstyle="butt")

    # 内径：在内孔里横向标注
    r_in = radii[0]
    _dim(ax, (-r_in, 0.0), (r_in, 0.0), labels["inner"], (0.0, 0.15), s)

    # 外径：圆下方标注
    r_out = radii[-1]
    yd = -(r_out + 0.50)
    for x in (-r_out, r_out):
        _ext(ax, (x, 0.0), (x, yd - 0.16), s)
    _dim(ax, (-r_out, yd), (r_out, yd), labels["outer"], (0.0, -0.19), s)

    # 壁厚：引线指向中间层，注出由内到外各层的厚度
    k = (len(radii) - 2) // 2
    r_mid = 0.5 * (radii[k] + radii[k + 1])
    ang = np.deg2rad(20.0)
    target = (r_mid * np.cos(ang), r_mid * np.sin(ang))
    _leader(ax, target, (r_out + 0.18, 0.92), labels["wall"], s)

    _fit(ax)
    return ax


def demo_data():
    return dict(STYLE["demo"])


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_axis_off()
    data = demo_data()
    labels = {
        "inner": data.pop("label_inner"),
        "outer": data.pop("label_outer"),
        "wall": data.pop("label_wall"),
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
