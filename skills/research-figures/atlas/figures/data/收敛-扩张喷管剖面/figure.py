# -*- coding: utf-8 -*-
"""收敛-扩张喷管剖面：沿轴线剖开拉瓦尔喷管，只画上下对称的壁面纵剖面，
浅蓝填充加斜线切纹，用尺寸线标出入口、喉部、出口与总长，并注明出口段壁厚。

纯二维轴对称剖视图；需要三维外形时用 D102/D103 的线框，只需要整体外观时
用 D101 渐变蓝结构图。Generic schematic; the demo data are synthetic.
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
from matplotlib.axis import Axis
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, PathPatch, Polygon, Rectangle
from matplotlib.spines import Spine
from matplotlib.text import Text

from styles.typography import TYPOGRAPHY

INDEX = "D107"
NAME = "收敛-扩张喷管剖面"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (6.9, 5.2),
    "axes_rect": [0.035, 0.035, 0.93, 0.93],
    "ink": "#374151",
    "section": "#DCEBF7",
    "hatch": "#94A3B8",
    "hatch_pattern": "////",
    "centerline": "#9DB4C8",
    "center_ls": (0, (9, 3, 2, 3)),
    "dim": "#5B7FA6",
    "dim_text": "#1F3A5F",
    "edge_width": 1.0,
    "dim_width": 0.8,
    "dim_pt": 8.8,
    "note_pt": 9.0,
    "demo": {
        "r_in": 1.25,
        "r_throat": 0.50,
        "r_exit": 1.50,
        "x_throat": 1.40,
        "L": 4.40,
        "t": 0.16,
        "label_inlet": "入口 φ250",
        "label_throat": "喉部 φ100",
        "label_exit": "出口 φ310",
        "label_length": "总长 440",
        "label_wall": "壁厚 16",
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


def _profile(x_throat, L, r_in, r_throat, r_exit, n1=120, n2=240):
    """收敛段余弦、扩张段幂律，两段在喉部切线水平。"""
    x1 = np.linspace(0.0, x_throat, n1)
    r1 = r_throat + (r_in - r_throat) * 0.5 * (
        1.0 + np.cos(np.pi * x1 / x_throat))
    x2 = np.linspace(x_throat, L, n2)
    u = (x2 - x_throat) / (L - x_throat)
    r2 = r_throat + (r_exit - r_throat) * u ** 1.7
    return np.concatenate([x1, x2[1:]]), np.concatenate([r1, r2[1:]])


def _arrow(ax, p0, p1, style, ms=7.0):
    ax.add_patch(FancyArrowPatch(
        p0, p1, arrowstyle="<|-|>", mutation_scale=ms,
        color=style["dim"], lw=style["dim_width"], shrinkA=0, shrinkB=0,
        zorder=8, joinstyle="miter"))


def _ext(ax, p0, p1, style):
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=style["dim"],
            lw=0.65, zorder=7, solid_capstyle="butt")


def _vdim(ax, y0, y1, x, text, style, side="right", pad=0.20, rot=90):
    _arrow(ax, (x, y0), (x, y1), style)
    for y in (y0, y1):
        ax.plot([x - 0.07, x + 0.07], [y, y], color=style["dim"], lw=0.85,
                zorder=8, solid_capstyle="butt")
    xm = x + pad if side == "right" else x - pad
    ax.text(xm, (y0 + y1) / 2.0, text, fontsize=style["dim_pt"],
            color=style["dim_text"], rotation=rot, ha="center", va="center",
            rotation_mode="anchor", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.94))


def _hdim(ax, x0, x1, y, text, style, below=True, pad=0.13):
    _arrow(ax, (x0, y), (x1, y), style)
    for x in (x0, x1):
        ax.plot([x, x], [y - 0.07, y + 0.07], color=style["dim"], lw=0.85,
                zorder=8, solid_capstyle="butt")
    ax.text((x0 + x1) / 2.0, y - pad if below else y + pad, text,
            fontsize=style["dim_pt"], color=style["dim_text"],
            ha="center", va="top" if below else "bottom", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.94))


def _leader(ax, target, tpos, text, style, ha="left"):
    ax.annotate(text, xy=target, xytext=tpos, fontsize=style["note_pt"],
                color=style["dim_text"], ha=ha, va="center", zorder=9,
                bbox=dict(fc="white", ec="none", pad=0.9, alpha=0.94),
                arrowprops=dict(arrowstyle="-|>", color=style["dim"],
                                lw=0.75, shrinkA=2.0, shrinkB=1.5,
                                mutation_scale=7.0))


def _fit(ax, pad=0.07, iters=6):
    """按已有图元的外接框设坐标范围，并补齐到画布比例。"""
    fig = ax.figure
    # 取未等比缩过的原始矩形：get_position() 会先 apply_aspect，比例不对。
    pos = ax.get_position(original=True)
    fw, fh = fig.get_size_inches()
    ar = (pos.width * fw) / (pos.height * fh)
    xs, ys = [], []
    for _ in range(iters):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        xs, ys = [], []
        for art in ax.get_children():
            if art is ax.patch or isinstance(art, (Axis, Spine)):
                continue
            if not art.get_visible():
                continue
            if isinstance(art, Text) and not art.get_text().strip():
                continue
            if not isinstance(art, (Line2D, Polygon, Rectangle, PathPatch,
                                    FancyArrowPatch, Text)):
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


def draw(ax, r_in, r_throat, r_exit, x_throat, L, t, labels, style=None):
    """画收敛-扩张喷管的轴对称剖面；t 为壁厚，L 为总长。"""
    s = style or STYLE
    x, r = _profile(x_throat, L, r_in, r_throat, r_exit)

    # 上下两片壁：内型线 + 向外偏移 t 的外型线，剖面填充 + 斜线切纹
    for sgn in (1.0, -1.0):
        inner = np.column_stack([x, sgn * r])
        outer = np.column_stack([x[::-1], sgn * (r[::-1] + t)])
        band = np.vstack([inner, outer])
        ax.add_patch(Polygon(band, closed=True, facecolor=s["section"],
                             edgecolor=s["hatch"], hatch=s["hatch_pattern"],
                             linewidth=0.0, zorder=2))
        ax.add_patch(Polygon(band, closed=True, facecolor="none",
                             edgecolor=s["ink"], lw=s["edge_width"],
                             zorder=3))

    # 轴线：两端留出气口尺寸线，不与之相交
    ax.plot([-0.22, L + 0.02], [0.0, 0.0], color=s["centerline"], lw=0.65,
            ls=s["center_ls"], zorder=4, solid_capstyle="butt")

    # 入口：外径（含壁厚）
    y_in = r_in + t
    for yy in (-y_in, y_in):
        _ext(ax, (0.0, yy), (-0.46, yy), s)
    _vdim(ax, -y_in, y_in, -0.34, labels["inlet"], s, side="left")

    # 喉部：内径横向箭头，标注放在扩张段通道内
    _arrow(ax, (x_throat, -r_throat), (x_throat, r_throat), s, ms=6.5)
    for yy in (-r_throat, r_throat):
        ax.plot([x_throat - 0.07, x_throat + 0.07], [yy, yy],
                color=s["dim"], lw=0.85, zorder=8, solid_capstyle="butt")
    ax.text(x_throat + 0.18, 0.30, labels["throat"],
            fontsize=s["dim_pt"], color=s["dim_text"], ha="left",
            va="center", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.94))

    # 出口：外径（含壁厚）
    y_ex = r_exit + t
    for yy in (-y_ex, y_ex):
        _ext(ax, (L, yy), (L + 0.22, yy), s)
    _vdim(ax, -y_ex, y_ex, L + 0.10, labels["exit"], s, side="right")

    # 总长
    yd = -y_ex - 0.24
    _ext(ax, (0.0, -y_in), (0.0, yd - 0.10), s)
    _ext(ax, (L, -y_ex), (L, yd - 0.10), s)
    _hdim(ax, 0.0, L, yd, labels["length"], s, below=True)

    # 壁厚：引到出口段壁厚中线上，避开内外两条型线
    x_t = L - 0.16
    r_t = float(np.interp(x_t, x, r))
    _leader(ax, (x_t, r_t + 0.5 * t), (L - 1.18, y_ex + 0.34),
            labels["wall"], s)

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
    ax.set_facecolor("white")
    data = demo_data()
    labels = {
        "inlet": data.pop("label_inlet"),
        "throat": data.pop("label_throat"),
        "exit": data.pop("label_exit"),
        "length": data.pop("label_length"),
        "wall": data.pop("label_wall"),
    }
    draw(ax, labels=labels, **data)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
