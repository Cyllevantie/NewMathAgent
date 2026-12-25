# -*- coding: utf-8 -*-
"""
Replication of d00477 (Multi-level Sankey flow diagram | Science style).
1:1 visual layout, gradient ribbons, crossing S-curves, badge markers,
Chinese-localized and fully domain-desensitized terminology.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hex_color: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(hex_color), dtype=float)


def _blend_palette(base_colors, pal_env: str, cmap_env: str):
    """Apply theme recoloring cleanly when env vars are set."""
    if not pal_env and not cmap_env:
        return list(base_colors), None
    if pal_env:
        pal = get_palette("auto")
    else:
        pal = []
    cmap = plt.get_cmap(cmap_env) if cmap_env else None
    n = len(base_colors)
    out = []
    if cmap is not None and not pal:
        for i in range(n):
            out.append(mcolors.to_hex(cmap(0.10 + 0.82 * (i / max(n - 1, 1)))))
    elif pal and cmap is None:
        for i in range(n):
            out.append(pal[i % len(pal)])
    else:
        # Combine both discrete palette and colormap for vivid recolor diff
        for i in range(n):
            if i < 4:
                out.append(pal[i % len(pal)])
            else:
                c_p = np.array(mcolors.to_rgb(pal[i % len(pal)]))
                c_m = np.array(cmap(0.10 + 0.82 * ((i - 4) / max(n - 5, 1)))[:3])
                out.append(mcolors.to_hex(0.45 * c_p + 0.55 * c_m))
    return out, cmap


def _draw_gradient_ribbon(
    ax,
    x0: float,
    x1: float,
    y0_top: float,
    y0_bot: float,
    y1_top: float,
    y1_bot: float,
    c_start: str,
    c_end: str,
    alpha: float = 0.90,
    zorder: int = 2,
    n_steps: int = 80,
):
    """Draw a seamless cubic-Bezier horizontal-gradient Sankey ribbon."""
    t = np.linspace(0.0, 1.0, n_steps)
    # Smooth cubic Bezier S-curve easing in y (x moves smoothly with control points at 0.45/0.55)
    b0 = (1.0 - t) ** 3
    b1 = 3.0 * (1.0 - t) ** 2 * t
    b2 = 3.0 * (1.0 - t) * t ** 2
    b3 = t ** 3

    cx0 = x0 + 0.46 * (x1 - x0)
    cx1 = x0 + 0.54 * (x1 - x0)
    xs = b0 * x0 + b1 * cx0 + b2 * cx1 + b3 * x1

    y_top = b0 * y0_top + b1 * y0_top + b2 * y1_top + b3 * y1_top
    y_bot = b0 * y0_bot + b1 * y0_bot + b2 * y1_bot + b3 * y1_bot

    # Build closed PathPatch for clipping
    verts = np.vstack([
        np.column_stack([xs, y_top]),
        np.column_stack([xs[::-1], y_bot[::-1]]),
        np.array([[xs[0], y_top[0]]]),
    ])
    codes = np.full(len(verts), mpath.Path.LINETO, dtype=np.uint8)
    codes[0] = mpath.Path.MOVETO
    codes[-1] = mpath.Path.CLOSEPOLY
    clip_patch = mpatches.PathPatch(
        mpath.Path(verts, codes),
        facecolor="none",
        edgecolor="none",
        linewidth=0.0,
        zorder=zorder,
    )
    ax.add_patch(clip_patch)

    # Seamless 1 x 256 RGBA gradient image clipped to ribbon path
    grad_t = np.linspace(0.0, 1.0, 256)[None, :, None]
    rgb0 = _hex_to_rgb(c_start)[None, None, :]
    rgb1 = _hex_to_rgb(c_end)[None, None, :]
    rgb = rgb0 * (1.0 - grad_t) + rgb1 * grad_t
    rgba = np.concatenate([rgb, np.full((1, 256, 1), alpha, dtype=float)], axis=2)

    ymin = float(min(y_top.min(), y_bot.min())) - 0.6
    ymax = float(max(y_top.max(), y_bot.max())) + 0.6
    im = ax.imshow(
        rgba,
        extent=[x0 - 0.2, x1 + 0.2, ymin, ymax],
        origin="lower",
        aspect="auto",
        interpolation="bilinear",
        zorder=zorder,
    )
    im.set_clip_path(clip_patch)


def build_figure():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    if not pal_env:
        pal_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(pal_env or cmap_env)

    # Exact reference palette (sampled directly from lib1_10526_p02.png)
    ref_left_bars = ["#294598", "#E94290", "#5EAD1C", "#F28F29"]
    ref_badges = ["#0B2D8A", "#E10A6B", "#4FA70C", "#F27908"]

    # Right bar colors for major + thin flows
    ref_domain0_major = ["#FDC518", "#15A1B8", "#ACD4A0", "#48A3DA"]
    ref_domain0_minor = [
        "#CD1314", "#F398AA", "#C1CC56", "#BD73AE", "#F9C0A5", "#8EC663",
        "#68CEDC", "#D7D8ED", "#B8D2EB", "#F1DFAD", "#D4ECD4", "#EDF8F4",
        "#E9D9C8", "#D4E7F4", "#F5E2C3", "#CCEAD9", "#E5D8EF", "#C2E5EE",
    ]
    ref_domain1_major = ["#3EADE4", "#991E16", "#3687C9"]
    ref_domain1_minor = [
        "#CBEAD8", "#8AD0B1", "#A7DAC5", "#D7EFE4", "#F0D79A", "#B7D5EA", "#E4D3EA",
    ]
    ref_domain2_cross = "#56B8CC"
    ref_domain2_major = "#D47700"
    ref_domain2_minor = [
        "#E5B9E0", "#F1BCD5", "#9ED9E4", "#C8BEDF", "#A6BCE0", "#B9DFEA",
    ]
    ref_domain3_cross = "#47BECB"
    ref_domain3_major = "#2AB3B4"

    all_defaults = (
        ref_left_bars
        + ref_domain0_major
        + ref_domain1_major
        + [ref_domain2_cross, ref_domain2_major, ref_domain3_cross, ref_domain3_major]
        + ref_domain0_minor
        + ref_domain1_minor
        + ref_domain2_minor
    )
    mapped, active_cmap = _blend_palette(all_defaults, pal_env, cmap_env)

    idx = 0
    left_colors = mapped[idx:idx + 4]; idx += 4
    d0_major_colors = mapped[idx:idx + 4]; idx += 4
    d1_major_colors = mapped[idx:idx + 3]; idx += 3
    d2_cross_color = mapped[idx]; idx += 1
    d2_major_color = mapped[idx]; idx += 1
    d3_cross_color = mapped[idx]; idx += 1
    d3_major_color = mapped[idx]; idx += 1
    d0_minor_colors = mapped[idx:idx + len(ref_domain0_minor)]; idx += len(ref_domain0_minor)
    d1_minor_colors = mapped[idx:idx + len(ref_domain1_minor)]; idx += len(ref_domain1_minor)
    d2_minor_colors = mapped[idx:idx + len(ref_domain2_minor)]; idx += len(ref_domain2_minor)

    if recolor_mode:
        # Slightly darken left bar colors for crisp circular badges
        badge_colors = []
        for c in left_colors:
            rgb = np.array(mcolors.to_rgb(c)) * 0.85
            badge_colors.append(mcolors.to_hex(np.clip(rgb, 0.0, 1.0)))
    else:
        badge_colors = ref_badges

    # Figure geometry matching exact reference AR = 547 / 331 = 1.6526
    W, H = 547.0, 331.0
    fig = plt.figure(figsize=(7.45, 4.51), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(H, 0.0)  # y=0 at top, matching image pixel coordinates
    ax.axis("off")

    # Anchor white canvas so bbox_inches="tight" preserves exact aspect ratio
    ax.add_patch(mpatches.Rectangle((0.0, 0.0), W, H, facecolor="#FFFFFF", edgecolor="none", zorder=-10))

    # Bar horizontal coordinates
    lx0, lx1 = 138.0, 151.0   # left node bar x-range (width = 13)
    rx0, rx1 = 315.0, 330.0   # right node bar x-range (width = 15)

    # Left bars: (y_top, y_bot, color, badge_char, badge_x, badge_y, label, count_str, label_y)
    left_nodes = [
        (51.0, 139.0, left_colors[0], badge_colors[0], "甲", 86.0, 95.0, "主干域", "350,153", 95.0),
        (204.0, 233.0, left_colors[1], badge_colors[1], "乙", 85.0, 218.5, "核心域", "114,003", 218.5),
        (257.0, 262.0, left_colors[2], badge_colors[2], "丙", 89.0, 258.5, "扩展域", "13,273", 258.5),
        (278.0, 280.5, left_colors[3], badge_colors[3], "未", 91.0, 279.5, "未归类", "4196", 279.5),
    ]

    # ---------- Domain 0 (主干域) flows ----------
    cur_y = 51.0
    d0_major_specs = [
        (30.0, 47.0, 78.0, d0_major_colors[0], 0.92),
        (29.5, 81.0, 111.0, d0_major_colors[1], 0.92),
        (9.0, 114.0, 123.0, d0_major_colors[2], 0.88),
        (6.5, 125.0, 132.0, d0_major_colors[3], 0.90),
    ]
    for lh, ry0, ry1, rcol, alp in d0_major_specs:
        _draw_gradient_ribbon(
            ax, lx1, rx0, cur_y, cur_y + lh, ry0, ry1,
            left_colors[0], rcol, alpha=alp, zorder=2,
        )
        ax.add_patch(mpatches.Rectangle((rx0, ry0), rx1 - rx0, ry1 - ry0, facecolor=rcol, edgecolor="none", zorder=4))
        cur_y += lh

    # Minor flows from 主干域 fanning cleanly from y=134 down to y=197
    d0_minor_ys = [
        (134.0, 136.0), (137.8, 139.3), (141.5, 143.1), (145.3, 146.9),
        (149.0, 150.6), (152.8, 154.4), (156.2, 157.8), (159.4, 160.8),
        (162.3, 163.5), (165.4, 166.6), (168.4, 169.6), (171.6, 172.8),
        (175.0, 176.3), (178.7, 179.9), (182.3, 183.5), (186.1, 187.2),
        (190.2, 191.2), (194.8, 195.8),
    ]
    rem_h = 139.0 - cur_y
    n_m0 = len(d0_minor_ys)
    weights0 = np.array([1.25, 1.05, 1.15, 1.05, 1.0, 1.05, 1.0, 0.85, 0.72, 0.72,
                         0.65, 0.65, 0.65, 0.58, 0.55, 0.52, 0.48, 0.46])
    weights0 = weights0 / weights0.sum() * rem_h
    for i, ((ry0, ry1), rcol, lh) in enumerate(zip(d0_minor_ys, d0_minor_colors, weights0)):
        _draw_gradient_ribbon(
            ax, lx1, rx0, cur_y, cur_y + lh, ry0, ry1,
            left_colors[0], rcol, alpha=0.80, zorder=2,
        )
        ax.add_patch(mpatches.Rectangle((rx0, ry0), rx1 - rx0, max(ry1 - ry0, 0.9), facecolor=rcol, edgecolor="none", zorder=4))
        cur_y += lh

    # ---------- Domain 1 (核心域) flows ----------
    cur_y = 204.0
    d1_major_specs = [
        (16.5, 203.0, 222.0, d1_major_colors[0], 0.92),
        (6.2, 224.0, 231.0, d1_major_colors[1], 0.92),
        (2.5, 233.0, 236.0, d1_major_colors[2], 0.90),
    ]
    for lh, ry0, ry1, rcol, alp in d1_major_specs:
        _draw_gradient_ribbon(
            ax, lx1, rx0, cur_y, cur_y + lh, ry0, ry1,
            left_colors[1], rcol, alpha=alp, zorder=2,
        )
        ax.add_patch(mpatches.Rectangle((rx0, ry0), rx1 - rx0, ry1 - ry0, facecolor=rcol, edgecolor="none", zorder=4))
        cur_y += lh

    d1_minor_ys = [
        (238.0, 239.4), (241.0, 242.1), (243.6, 244.6), (246.0, 247.0),
        (248.4, 249.4), (250.8, 251.7), (253.2, 254.0),
    ]
    rem_h1 = 233.0 - cur_y
    weights1 = np.array([1.25, 0.95, 0.85, 0.78, 0.72, 0.65, 0.58])
    weights1 = weights1 / weights1.sum() * rem_h1
    for (ry0, ry1), rcol, lh in zip(d1_minor_ys, d1_minor_colors, weights1):
        _draw_gradient_ribbon(
            ax, lx1, rx0, cur_y, cur_y + lh, ry0, ry1,
            left_colors[1], rcol, alpha=0.80, zorder=2,
        )
        ax.add_patch(mpatches.Rectangle((rx0, ry0), rx1 - rx0, max(ry1 - ry0, 0.8), facecolor=rcol, edgecolor="none", zorder=4))
        cur_y += lh

    # ---------- Domain 2 (扩展域) flows (includes sweeping upward crossing ribbon!) ----------
    # Crossing upward ribbon to 外部监测样本 (right y=198.2..199.4)
    _draw_gradient_ribbon(
        ax, lx1, rx0, 257.0, 257.85, 198.1, 199.2,
        left_colors[2], d2_cross_color, alpha=0.90, zorder=3,
    )
    ax.add_patch(mpatches.Rectangle((rx0, 198.1), rx1 - rx0, 1.1, facecolor=d2_cross_color, edgecolor="none", zorder=4))

    # Main amber/orange band (广谱扩展簇 P1)
    _draw_gradient_ribbon(
        ax, lx1, rx0, 257.85, 259.95, 256.8, 259.4,
        left_colors[2], d2_major_color, alpha=0.92, zorder=2,
    )
    ax.add_patch(mpatches.Rectangle((rx0, 256.8), rx1 - rx0, 2.6, facecolor=d2_major_color, edgecolor="none", zorder=4))

    d2_minor_ys = [
        (261.2, 262.3), (263.8, 264.9), (266.4, 267.4),
        (269.0, 270.0), (271.6, 272.5), (274.2, 275.2),
    ]
    cur_y = 259.95
    lh2 = (262.0 - cur_y) / len(d2_minor_ys)
    for (ry0, ry1), rcol in zip(d2_minor_ys, d2_minor_colors):
        _draw_gradient_ribbon(
            ax, lx1, rx0, cur_y, cur_y + lh2, ry0, ry1,
            left_colors[2], rcol, alpha=0.80, zorder=2,
        )
        ax.add_patch(mpatches.Rectangle((rx0, ry0), rx1 - rx0, max(ry1 - ry0, 0.8), facecolor=rcol, edgecolor="none", zorder=4))
        cur_y += lh2

    # ---------- Domain 3 (未归类) flows (includes sweeping upward crossing ribbon!) ----------
    # Crossing upward ribbon to 外部监测样本 (right y=199.3..200.4)
    _draw_gradient_ribbon(
        ax, lx1, rx0, 278.0, 278.75, 199.3, 200.3,
        left_colors[3], d3_cross_color, alpha=0.88, zorder=3,
    )
    ax.add_patch(mpatches.Rectangle((rx0, 199.3), rx1 - rx0, 1.0, facecolor=d3_cross_color, edgecolor="none", zorder=4))

    # Main teal band (混合观测样本)
    _draw_gradient_ribbon(
        ax, lx1, rx0, 278.75, 280.5, 278.7, 280.8,
        left_colors[3], d3_major_color, alpha=0.92, zorder=2,
    )
    ax.add_patch(mpatches.Rectangle((rx0, 278.7), rx1 - rx0, 2.1, facecolor=d3_major_color, edgecolor="none", zorder=4))

    # ---------- Left solid bars, circular badges, and labels ----------
    for yt, yb, bcol, ccol, bchar, bx, by, name, count_str, ly in left_nodes:
        ax.add_patch(mpatches.Rectangle((lx0, yt), lx1 - lx0, yb - yt, facecolor=bcol, edgecolor="none", zorder=5))
        # Circular badge
        ax.add_patch(mpatches.Circle((bx, by), radius=8.4, facecolor=ccol, edgecolor="none", zorder=6))
        ax.text(
            bx, by - 0.15, bchar,
            ha="center", va="center", fontsize=8.0, fontweight="bold",
            color="#FFFFFF", zorder=7,
        )
        # Domain name + count stacked neatly right-aligned near left bar
        ax.text(
            130.0, ly - 4.7, name,
            ha="right", va="center", fontsize=7.6, fontweight="normal",
            color="#1F2328", zorder=7,
        )
        ax.text(
            130.0, ly + 5.1, count_str,
            ha="right", va="center", fontsize=7.4, fontweight="bold",
            color="#111111", zorder=7,
        )

    # ---------- Right-side labels (two crisp aligned columns: count + name) ----------
    right_labels = [
        (62.5, "123,969", "主簇群 A1"),
        (96.0, "121,107", "稳态簇群 B1"),
        (117.5, "37,166", "协同组群 C1"),
        (129.0, "26,286", "聚合组群 D1"),
        (142.5, "5576", "高温响应簇 E1"),
        (154.0, "3687", "动态迁移簇 F1"),
        (165.5, "1729", "未细分主干子项"),
        (177.0, "426", "高能态分支 H1"),
        (188.5, "348", "边缘稳态簇 I1"),
        (200.0, "565", "外部监测样本"),
        (212.5, "73,944", "核心子域 K1"),
        (227.5, "27,291", "稳态输出簇 L1"),
        (239.0, "855", "离散过渡簇 M1"),
        (250.5, "176", "柔性重构簇 N1"),
        (262.0, "7600", "广谱扩展簇 P1"),
        (279.5, "4166", "混合观测样本"),
    ]
    x_num = 339.0
    x_name = 385.0
    for y_pos, cnt_txt, lbl_txt in right_labels:
        ax.text(
            x_num, y_pos, cnt_txt,
            ha="left", va="center", fontsize=7.1, fontweight="bold",
            color="#111111", zorder=7,
        )
        ax.text(
            x_name, y_pos, lbl_txt,
            ha="left", va="center", fontsize=7.1, fontweight="normal",
            color="#222222", zorder=7,
        )

    # Panel identifier "b" (top-left, exact Science placement)
    ax.text(
        40.0, 44.0, "b",
        ha="left", va="center", fontsize=11.5, fontweight="bold",
        color="#111111", zorder=8,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
