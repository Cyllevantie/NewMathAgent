# -*- coding: utf-8 -*-
"""1:1 复刻 d08957（高密复合数据面板）：模块异常区段结构域分布与富集柱图（去敏中文化）。"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, Polygon, FancyArrowPatch
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_white(color, frac):
    """Mix color with white; frac=0 gives white, frac=1 gives color."""
    r, g, b = mcolors.to_rgb(color)
    return (1.0 - frac + frac * r, 1.0 - frac + frac * g, 1.0 - frac + frac * b)


def _darken(color, factor=0.72):
    r, g, b = mcolors.to_rgb(color)
    return (max(0.0, r * factor), max(0.0, g * factor), max(0.0, b * factor))


def _resolve_colors():
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
        or os.environ.get("NMA_FIG_CMAP")
    )
    if recolor_on:
        cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
        pal_raw = get_palette("auto")
        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
            pal = [mcolors.to_hex(cmap(v)) for v in (0.15, 0.38, 0.62, 0.80, 0.92, 0.50)]
        else:
            pal = list(pal_raw) if len(pal_raw) >= 6 else (list(pal_raw) * 3)[:6]
        c_orange = pal[0]
        c_blue = pal[1]
        c_green = pal[2]
        c_red = pal[3]
        c_purple = pal[4]
        return {
            "recolor": True,
            "mut_orange": c_orange,
            "mut_orange_edge": _darken(c_orange, 0.72),
            "mut_purple": _mix_white(c_purple, 0.78),
            "mut_purple_edge": _darken(c_purple, 0.70),
            "dom_blue_fill": _mix_white(c_blue, 0.42),
            "dom_blue_arrow": _darken(c_blue, 0.82),
            "dom_blue_txt": _darken(c_blue, 0.78),
            "dom_green_fill": _mix_white(c_green, 0.42),
            "dom_green_arrow": _darken(c_green, 0.80),
            "dom_green_txt": _darken(c_green, 0.76),
            "dom_red_fill": _mix_white(c_red, 0.48),
            "dom_red_arrow": _darken(c_red, 0.85),
            "dom_red_txt": _darken(c_red, 0.80),
            "bar_bg": _mix_white(c_blue, 0.14),
            "bar_edge": "#262626",
            "h_bg_miss": _mix_white(c_orange, 0.16),
            "h_bg_trunc": _mix_white(c_purple, 0.18),
            "h_miss_txt": _darken(c_orange, 0.65),
            "h_trunc_txt": _darken(c_purple, 0.68),
            "h_grey_fill": _mix_white(pal[5], 0.30),
            "h_grey_edge": _darken(pal[5], 0.68),
            "h_grey_dot": _darken(pal[5], 0.56),
            "h_blue_fill": _mix_white(c_blue, 0.58),
            "h_blue_edge": _darken(c_blue, 0.78),
            "h_blue_dot": _darken(c_blue, 0.66),
            "h_green_fill": _mix_white(c_green, 0.58),
            "h_green_edge": _darken(c_green, 0.78),
            "h_green_dot": _darken(c_green, 0.64),
            "h_red_fill": _mix_white(c_red, 0.58),
            "h_red_edge": _darken(c_red, 0.78),
            "h_red_dot": _darken(c_red, 0.66),
        }

    # Exact Cancer Cell original palette anchored to reference swatches
    return {
        "recolor": False,
        "mut_orange": "#F5C330",
        "mut_orange_edge": "#C98D00",
        "mut_purple": "#B194C4",
        "mut_purple_edge": "#7A5594",
        "dom_blue_fill": "#9EC0E6",
        "dom_blue_arrow": "#386CB0",
        "dom_blue_txt": "#386CB0",
        "dom_green_fill": "#B9D49B",
        "dom_green_arrow": "#5B8434",
        "dom_green_txt": "#4E7428",
        "dom_red_fill": "#D98A88",
        "dom_red_arrow": "#A82420",
        "dom_red_txt": "#8E1B16",
        "bar_bg": "#ECEEEF",
        "bar_edge": "#262626",
        "h_bg_miss": "#FDF6DF",
        "h_bg_trunc": "#F2ECF7",
        "h_miss_txt": "#8A6D1F",
        "h_trunc_txt": "#6B3EA8",
        "h_grey_fill": "#D6D7D4",
        "h_grey_edge": "#96988D",
        "h_grey_dot": "#8D8F87",
        "h_blue_fill": "#A5C1E3",
        "h_blue_edge": "#4A72A6",
        "h_blue_dot": "#335B93",
        "h_green_fill": "#B5CF9A",
        "h_green_edge": "#5F873B",
        "h_green_dot": "#4B7325",
        "h_red_fill": "#E29B98",
        "h_red_edge": "#A82420",
        "h_red_dot": "#941A1A",
    }


def _draw_gradient_band(ax, x0, x1, y0, y1, color, alpha_max=0.62, side="both", zorder=2):
    """Draw a smooth feathered domain tint band inside a module bar."""
    n = 48
    xs = np.linspace(x0, x1, n + 1)
    rgb = mcolors.to_rgb(color)
    for i in range(n):
        t = (i + 0.5) / n
        if side == "both":
            # Soft feather at both ends
            fade = np.sin(np.pi * t) ** 0.55
        elif side == "left":
            fade = (t ** 0.65)
        elif side == "right":
            fade = ((1.0 - t) ** 0.65)
        else:
            fade = 1.0
        a = alpha_max * fade
        ax.add_patch(
            Rectangle(
                (xs[i], y0),
                xs[i + 1] - xs[i],
                y1 - y0,
                facecolor=rgb,
                edgecolor="none",
                alpha=a,
                zorder=zorder,
            )
        )


def _draw_dbl_arrow(ax, x0, x1, y, color, lw=1.45, ms=7.2, zorder=6):
    if x1 - x0 < 0.004:
        return
    arr = FancyArrowPatch(
        (x0, y),
        (x1, y),
        arrowstyle="<|-|>",
        mutation_scale=ms,
        linewidth=lw,
        color=color,
        shrinkA=0.0,
        shrinkB=0.0,
        zorder=zorder,
    )
    ax.add_patch(arr)


def _draw_break_slash(ax, x_mid, y0, y1, w=0.011, slant=0.012, bg="#FFFFFF", zorder=8):
    """Draw diagonal double-slash break symbol cutting through a long bar."""
    h = y1 - y0
    pad = h * 0.22
    pts = [
        (x_mid - w * 0.45, y0 - pad),
        (x_mid + w * 0.45, y0 - pad),
        (x_mid + w * 0.45 + slant, y1 + pad),
        (x_mid - w * 0.45 + slant, y1 + pad),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor=bg, edgecolor="none", zorder=zorder))
    ax.plot(
        [x_mid - w * 0.45, x_mid - w * 0.45 + slant],
        [y0 - pad, y1 + pad],
        color="#222222",
        lw=0.85,
        zorder=zorder + 1,
    )
    ax.plot(
        [x_mid + w * 0.45, x_mid + w * 0.45 + slant],
        [y0 - pad, y1 + pad],
        color="#222222",
        lw=0.85,
        zorder=zorder + 1,
    )


def _draw_bar(
    ax,
    x0,
    x1,
    yc,
    h,
    label,
    col,
    mut_color,
    muts=(),
    domains=(),
    diamonds=(),
    brk_x=None,
    tick_step=0.018,
    label_side="right",
    label_fs=8.5,
    start_tri=True,
    arrow_dy=0.0,
    solid_muts=False,
    mut_alpha=0.95,
):
    """Draw one horizontal schematic module bar with ticks, domains, mutations, arrows."""
    y0 = yc - h / 2.0
    y1 = yc + h / 2.0

    # Base rectangle
    ax.add_patch(
        Rectangle(
            (x0, y0),
            x1 - x0,
            h,
            facecolor=col["bar_bg"],
            edgecolor="none",
            zorder=1,
        )
    )

    # Domain gradient bands inside bar
    for d in domains:
        dx0, dx1, kind = d[0], d[1], d[2]
        side = d[3] if len(d) > 3 else "both"
        c_fill = (
            col["dom_blue_fill"]
            if kind == "blue"
            else col["dom_green_fill"]
            if kind == "green"
            else col["dom_red_fill"]
        )
        _draw_gradient_band(ax, dx0, dx1, y0, y1, c_fill, alpha_max=0.68, side=side, zorder=2)

    # Mutation segments (vertical bars inside bar)
    for mx0, mx1 in muts:
        ax.add_patch(
            Rectangle(
                (mx0, y0 + 0.0002),
                max(mx1 - mx0, 0.0014),
                h - 0.0004,
                facecolor=mut_color,
                edgecolor="none",
                alpha=1.0 if solid_muts else mut_alpha,
                zorder=3,
            )
        )

    # Tiny vertical scale tick marks along top edge inside bar
    tx = x0 + tick_step
    while tx < x1 - tick_step * 0.35:
        ax.plot([tx, tx], [y1 - h * 0.16, y1], color="#444444", lw=0.45, zorder=4)
        tx += tick_step

    # Crisp outer border
    ax.add_patch(
        Rectangle(
            (x0, y0),
            x1 - x0,
            h,
            facecolor="none",
            edgecolor=col["bar_edge"],
            lw=0.86,
            zorder=5,
        )
    )

    # Optional diagonal break slash for long bars
    if brk_x is not None:
        _draw_break_slash(ax, brk_x, y0, y1, w=0.009, slant=0.011, zorder=8)

    # Small black start arrowhead triangle inside left edge
    if start_tri:
        tw = min(0.0048, (x1 - x0) * 0.12)
        th = h * 0.23
        ax.add_patch(
            Polygon(
                [(x0 + 0.001, yc - th), (x0 + 0.001 + tw, yc), (x0 + 0.001, yc + th)],
                closed=True,
                facecolor="#151515",
                edgecolor="none",
                zorder=6,
            )
        )

    # Red transmembrane diamonds sitting on top border + thin vertical stripe
    for dx in diamonds:
        ax.plot([dx, dx], [y0, y1], color=col["dom_red_arrow"], lw=0.85, alpha=0.55, zorder=4)
        dw = 0.0046
        dh = h * 0.42
        ax.add_patch(
            Polygon(
                [(dx, y1 + dh), (dx + dw, y1), (dx, y1 - dh * 0.65), (dx - dw, y1)],
                closed=True,
                facecolor=col["dom_red_arrow"],
                edgecolor="#5A0B08",
                lw=0.45,
                zorder=7,
            )
        )

    # Domain double-headed arrows riding along top edge of bar
    ay_base = y1 + 0.0002 + arrow_dy
    for d in domains:
        dx0, dx1, kind = d[0], d[1], d[2]
        draw_arr = d[4] if len(d) > 4 else True
        if not draw_arr:
            continue
        c_arr = (
            col["dom_blue_arrow"]
            if kind == "blue"
            else col["dom_green_arrow"]
            if kind == "green"
            else col["dom_red_arrow"]
        )
        _draw_dbl_arrow(ax, dx0, dx1, ay_base, c_arr, lw=1.45, ms=7.0, zorder=7)

    # Italic code label
    if label:
        if label_side == "right":
            ax.text(
                x1 + 0.0055,
                yc,
                label,
                ha="left",
                va="center",
                fontsize=label_fs,
                fontstyle="italic",
                color="#1A1A1A",
                zorder=7,
            )
        else:
            ax.text(
                x0 - 0.0055,
                yc,
                label,
                ha="right",
                va="center",
                fontsize=label_fs,
                fontstyle="italic",
                color="#1A1A1A",
                zorder=7,
            )


def _draw_legend_item_box(ax, x, y, w, h, facecolor, edgecolor, text, fs=8.0, txt_color="#444444"):
    ax.add_patch(
        Rectangle(
            (x, y - h / 2.0),
            w,
            h,
            facecolor=facecolor,
            edgecolor=edgecolor,
            lw=0.85,
            zorder=6,
        )
    )
    ax.text(
        x + w + 0.005,
        y,
        text,
        ha="left",
        va="center",
        fontsize=fs,
        color=txt_color,
        linespacing=1.12,
        zorder=6,
    )


def _draw_legend_item_arrow(ax, x0, x1, y, color, text, fs=7.9, layout="right"):
    _draw_dbl_arrow(ax, x0, x1, y, color, lw=1.6, ms=7.8, zorder=6)
    if layout == "right":
        ax.text(
            x1 + 0.005,
            y,
            text,
            ha="left",
            va="center",
            fontsize=fs,
            color=color,
            linespacing=1.12,
            zorder=6,
        )
    else:
        ax.text(
            (x0 + x1) / 2.0,
            y - 0.011,
            text,
            ha="center",
            va="top",
            fontsize=fs,
            color=color,
            linespacing=1.12,
            zorder=6,
        )


def _build_panel_a(ax, col):
    """Panel A: 控制模块中的点扰动分布 (16 bars: 7 + 6 + 3)."""
    ax.text(0.005, 0.990, "A", fontsize=14.8, fontweight="bold", ha="left", va="top", color="#111111")
    ax.text(
        0.145, 0.988, "控制模块中的\n点扰动分布",
        fontsize=10.2, ha="center", va="top", color="#181818", linespacing=1.18,
    )

    h = 0.0192
    dy = 0.0238
    mc = col["mut_orange"]

    # Subgroup 1 (7 bars) - blue core binding aligned around x=0.075..0.125
    g1 = [
        (0.066, 0.222, "SA01", [(0.111, 0.120)], [(0.078, 0.120, "blue"), (0.188, 0.219, "green")]),
        (0.045, 0.194, "SA02", [(0.109, 0.116), (0.124, 0.127), (0.132, 0.139)], [(0.080, 0.120, "blue"), (0.140, 0.188, "green")]),
        (0.081, 0.223, "SA03", [(0.102, 0.116)], [(0.082, 0.120, "blue"), (0.148, 0.218, "green")]),
        (0.082, 0.219, "SA04", [(0.097, 0.113)], [(0.084, 0.120, "blue"), (0.148, 0.215, "green")]),
        (0.065, 0.218, "SA05", [(0.079, 0.114)], [(0.078, 0.120, "blue"), (0.132, 0.190, "green")]),
        (0.055, 0.207, "SA06", [(0.074, 0.108)], [(0.076, 0.119, "blue"), (0.125, 0.200, "green")]),
        (0.036, 0.160, "SA07", [(0.050, 0.054), (0.069, 0.074), (0.076, 0.101), (0.102, 0.111), (0.112, 0.120), (0.121, 0.125), (0.127, 0.129)], [(0.068, 0.125, "blue"), (0.136, 0.158, "green")]),
    ]
    y = 0.941
    for x0, x1, name, muts, doms in g1:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, tick_step=0.014)
        y -= dy

    # Subgroup 2 (6 bars) - right edge aligned ~0.228
    g2 = [
        (0.035, 0.228, "SB01", [(0.198, 0.204), (0.215, 0.220)], [(0.096, 0.116, "blue"), (0.196, 0.225, "green")]),
        (0.008, 0.228, "SB02", [(0.184, 0.193), (0.196, 0.199), (0.205, 0.212)], [(0.096, 0.158, "blue"), (0.190, 0.225, "green")]),
        (0.012, 0.228, "SB03", [(0.169, 0.175)], [(0.145, 0.173, "blue"), (0.190, 0.223, "green")]),
        (0.073, 0.228, "SB04", [(0.167, 0.173), (0.218, 0.222)], [(0.074, 0.114, "blue"), (0.160, 0.225, "green")]),
        (0.084, 0.228, "SB05", [(0.168, 0.174), (0.219, 0.224)], [(0.085, 0.118, "blue"), (0.160, 0.225, "green")]),
        (0.049, 0.228, "SB06", [(0.153, 0.162), (0.166, 0.182), (0.188, 0.195), (0.218, 0.223)], [(0.050, 0.114, "blue"), (0.148, 0.225, "green")]),
    ]
    y -= 0.012
    for x0, x1, name, muts, doms in g2:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, tick_step=0.016)
        y -= dy

    # Subgroup 3 (3 bars) - AR with break slash, ESR1, RXRA
    g3 = [
        (0.005, 0.223, "SC01", [(0.176, 0.182), (0.200, 0.207)], [(0.106, 0.133, "blue"), (0.169, 0.220, "green")], 0.032),
        (0.051, 0.223, "SC02", [(0.194, 0.202)], [(0.103, 0.132, "blue"), (0.152, 0.220, "green")], None),
        (0.068, 0.223, "SC03", [(0.194, 0.199)], [(0.102, 0.131, "blue"), (0.150, 0.218, "green")], None),
    ]
    y -= 0.012
    for x0, x1, name, muts, doms, brk in g3:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, brk_x=brk, tick_step=0.016)
        y -= dy

    # Legend below Panel A
    ly = 0.535
    _draw_legend_item_box(ax, 0.006, ly, 0.019, 0.019, col["mut_orange"], col["mut_orange_edge"], "异常区段", fs=8.0)
    _draw_legend_item_arrow(ax, 0.078, 0.112, ly + 0.004, col["dom_blue_arrow"], "核心绑定区", fs=7.8, layout="below")
    _draw_legend_item_arrow(ax, 0.148, 0.184, ly + 0.004, col["dom_green_arrow"], "协同与输入\n耦合区", fs=7.8, layout="below")


def _build_panel_b(ax, col):
    """Panel B: 状态调节模块中的点扰动分布 (6) + 回收调度系统 (4)."""
    ax.text(0.303, 0.990, "B", fontsize=14.8, fontweight="bold", ha="left", va="top", color="#111111")
    ax.text(
        0.456, 0.988, "状态调节模块中的\n点扰动分布",
        fontsize=10.2, ha="center", va="top", color="#181818", linespacing=1.18,
    )

    h = 0.0192
    dy = 0.0238
    mc = col["mut_orange"]

    # B1 (6 bars)
    b1 = [
        (0.362, 0.509, "EA01", [(0.483, 0.488), (0.491, 0.496)], [(0.471, 0.501, "blue")]),
        (0.332, 0.531, "EA02", [(0.427, 0.464)], [(0.468, 0.496, "blue")]),
        (0.386, 0.573, "EA03", [(0.467, 0.482)], [(0.464, 0.491, "blue")]),
        (0.385, 0.569, "EA04", [(0.469, 0.482)], [(0.464, 0.491, "blue")]),
        (0.443, 0.506, "EA05", [(0.494, 0.501)], [(0.479, 0.504, "blue")]),
        (0.450, 0.506, "EA06", [(0.495, 0.500)], [(0.488, 0.504, "blue")]),
    ]
    y = 0.941
    for x0, x1, name, muts, doms in b1:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, tick_step=0.014)
        y -= dy

    # Legend B1 on left
    _draw_legend_item_box(ax, 0.302, 0.878, 0.020, 0.019, col["mut_orange"], col["mut_orange_edge"], "异常\n区段", fs=7.8)
    _draw_legend_item_arrow(ax, 0.301, 0.334, 0.848, col["dom_blue_arrow"], "执行\n功能区", fs=7.7, layout="below")

    # B2 subtitle
    ax.text(0.456, 0.785, "回收调度系统", fontsize=10.0, ha="center", va="center", color="#181818")

    b2 = [
        (0.333, 0.506, "UA01", [(0.478, 0.483), (0.496, 0.500)], [(0.447, 0.466, "blue")]),
        (0.371, 0.511, "UA02", [(0.458, 0.461), (0.464, 0.467), (0.472, 0.475), (0.491, 0.509)], [(0.480, 0.510, "blue")]),
        (0.458, 0.518, "UA03", [(0.476, 0.483), (0.487, 0.503), (0.505, 0.513)], [(0.481, 0.515, "blue")]),
        (0.479, 0.556, "UA04", [(0.499, 0.516)], [(0.484, 0.520, "blue")]),
    ]
    y = 0.758
    for x0, x1, name, muts, doms in b2:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, tick_step=0.014)
        y -= dy

    # Legend B2 on left
    _draw_legend_item_box(ax, 0.302, 0.718, 0.020, 0.019, col["mut_orange"], col["mut_orange_edge"], "异常\n区段", fs=7.8)
    _draw_legend_item_arrow(ax, 0.369, 0.402, 0.720, col["dom_blue_arrow"], "目标\n识别区", fs=7.7, layout="below")


def _build_panel_c(ax, col):
    """Panel C: 状态切换单元 (5 bars)."""
    ax.text(0.303, 0.667, "C", fontsize=14.8, fontweight="bold", ha="left", va="top", color="#111111")
    ax.text(0.456, 0.662, "状态切换单元", fontsize=10.2, ha="center", va="top", color="#181818")

    h = 0.0192
    dy = 0.0238
    mc = col["mut_orange"]

    c_bars = [
        (0.378, 0.542, "GA01", [(0.386, 0.391), (0.432, 0.436), (0.515, 0.521)], [(0.380, 0.526, "blue")]),
        (0.378, 0.542, "GA02", [(0.386, 0.391), (0.432, 0.436), (0.515, 0.521)], [(0.380, 0.526, "blue")]),
        (0.378, 0.542, "GA03", [(0.386, 0.391), (0.432, 0.436)], [(0.380, 0.526, "blue")]),
        (0.378, 0.542, "GA04", [(0.382, 0.386), (0.399, 0.404), (0.422, 0.429)], [(0.380, 0.526, "blue")]),
        (0.378, 0.542, "GA05", [(0.389, 0.403), (0.408, 0.415), (0.418, 0.431), (0.506, 0.514)], [(0.380, 0.526, "blue")]),
    ]
    y = 0.630
    for x0, x1, name, muts, doms in c_bars:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, tick_step=0.018)
        y -= dy

    _draw_legend_item_box(ax, 0.302, 0.608, 0.020, 0.019, col["mut_orange"], col["mut_orange_edge"], "异常\n区段", fs=7.8)
    _draw_legend_item_arrow(ax, 0.301, 0.334, 0.573, col["dom_blue_arrow"], "切换\n核心区", fs=7.7, layout="below")


def _build_panel_d(ax, col):
    """Panel D: 接口接收模块中的点扰动分布 (6 + 5 bars aligned on red diamond)."""
    ax.text(0.652, 0.990, "D", fontsize=14.8, fontweight="bold", ha="left", va="top", color="#111111")
    ax.text(
        0.842, 0.988, "接口接收模块中的\n点扰动分布",
        fontsize=10.2, ha="center", va="top", color="#181818", linespacing=1.18,
    )

    h = 0.0192
    dy = 0.0238
    mc = col["mut_orange"]
    x_tm = 0.824  # transmembrane vertical alignment line

    d1 = [
        (0.772, 0.903, "RA01", [(0.818, 0.821), (0.861, 0.865), (0.869, 0.873)], [(0.774, 0.820, "green", "both"), (0.846, 0.888, "blue", "both")]),
        (0.770, 0.902, "RA02", [(0.799, 0.803), (0.825, 0.829), (0.843, 0.847), (0.870, 0.874)], [(0.772, 0.820, "green", "both"), (0.846, 0.888, "blue", "both")]),
        (0.768, 0.896, "RA03", [(0.785, 0.789), (0.805, 0.808), (0.821, 0.825), (0.868, 0.872)], [(0.770, 0.820, "green", "both"), (0.845, 0.886, "blue", "both")]),
        (0.742, 0.935, "RA04", [(0.752, 0.755), (0.770, 0.774), (0.782, 0.786), (0.802, 0.807), (0.838, 0.842), (0.850, 0.855), (0.864, 0.868), (0.872, 0.876), (0.881, 0.885), (0.897, 0.901)], [(0.744, 0.820, "green", "both"), (0.843, 0.888, "blue", "both")]),
        (0.740, 0.938, "RA05", [(0.749, 0.753), (0.770, 0.774), (0.781, 0.784), (0.820, 0.825), (0.847, 0.851), (0.858, 0.862), (0.866, 0.870), (0.876, 0.879)], [(0.742, 0.820, "green", "both"), (0.843, 0.888, "blue", "both")]),
        (0.740, 0.946, "RA06", [(0.747, 0.751), (0.758, 0.761), (0.767, 0.773), (0.779, 0.783), (0.786, 0.790), (0.793, 0.797), (0.799, 0.803), (0.810, 0.814), (0.846, 0.850), (0.872, 0.876), (0.886, 0.890)], [(0.742, 0.820, "green", "both"), (0.843, 0.888, "blue", "both")]),
    ]
    y = 0.941
    for x0, x1, name, muts, doms in d1:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, diamonds=[x_tm], tick_step=0.015)
        y -= dy

    d2 = [
        (0.743, 0.894, "RB01", [(0.802, 0.806), (0.831, 0.834), (0.843, 0.847), (0.874, 0.878)], [(0.745, 0.820, "green", "both"), (0.843, 0.888, "blue", "both")]),
        (0.740, 0.894, "RB02", [(0.836, 0.840), (0.871, 0.875), (0.883, 0.887)], [(0.742, 0.820, "green", "both"), (0.843, 0.888, "blue", "both")]),
        (0.734, 0.888, "RB03", [(0.828, 0.833), (0.869, 0.874)], [(0.736, 0.820, "green", "both"), (0.843, 0.882, "blue", "both")]),
        (0.684, 0.895, "RB04", [(0.715, 0.719), (0.728, 0.731), (0.843, 0.846), (0.858, 0.861), (0.878, 0.882)], [(0.686, 0.820, "green", "both"), (0.843, 0.888, "blue", "both")]),
        (0.683, 0.941, "RB05", [(0.741, 0.745), (0.869, 0.874), (0.885, 0.889), (0.903, 0.907)], [(0.685, 0.820, "green", "both"), (0.843, 0.888, "blue", "both")]),
    ]
    y -= 0.010
    for x0, x1, name, muts, doms in d2:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, diamonds=[x_tm], tick_step=0.015)
        y -= dy

    # Left-side legend for D
    _draw_legend_item_box(ax, 0.652, 0.918, 0.020, 0.019, col["mut_orange"], col["mut_orange_edge"], "异常\n区段", fs=7.8)
    _draw_legend_item_arrow(ax, 0.652, 0.678, 0.874, col["dom_green_arrow"], "外部\n输入区", fs=7.7, layout="below")
    _draw_legend_item_arrow(ax, 0.652, 0.678, 0.816, col["dom_red_arrow"], "边界\n跨接区", fs=7.7, layout="below")
    _draw_legend_item_arrow(ax, 0.652, 0.678, 0.758, col["dom_blue_arrow"], "核心\n响应区", fs=7.7, layout="below")


def _build_panel_e(ax, col):
    """Panel E: 级联信号通路 (4 bars)."""
    ax.text(0.652, 0.667, "E", fontsize=14.8, fontweight="bold", ha="left", va="top", color="#111111")
    ax.text(0.842, 0.662, "级联信号通路", fontsize=10.2, ha="center", va="top", color="#181818")

    h = 0.0192
    dy = 0.0238
    mc = col["mut_orange"]

    e_bars = [
        (0.733, 0.903, "MA01", [(0.751, 0.757), (0.810, 0.814), (0.858, 0.863), (0.869, 0.873)], [(0.762, 0.808, "green"), (0.810, 0.896, "blue")]),
        (0.768, 0.946, "MA02", [(0.822, 0.827), (0.845, 0.849)], [(0.806, 0.835, "green"), (0.848, 0.922, "blue")]),
        (0.804, 0.890, "MA03", [(0.821, 0.826), (0.862, 0.866), (0.876, 0.880)], [(0.812, 0.833, "green"), (0.836, 0.888, "blue")]),
        (0.811, 0.903, "MA04", [(0.826, 0.831), (0.840, 0.844), (0.872, 0.876)], [(0.815, 0.838, "green"), (0.841, 0.896, "blue")]),
    ]
    y = 0.630
    for x0, x1, name, muts, doms in e_bars:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, tick_step=0.016)
        y -= dy

    _draw_legend_item_box(ax, 0.652, 0.628, 0.020, 0.019, col["mut_orange"], col["mut_orange_edge"], "异常\n区段", fs=7.8)
    _draw_legend_item_arrow(ax, 0.652, 0.680, 0.592, col["dom_blue_arrow"], "响应与\n复位区", fs=7.6, layout="below")
    _draw_legend_item_arrow(ax, 0.652, 0.680, 0.538, col["dom_green_arrow"], "调控\n耦合区", fs=7.6, layout="below")


def _build_panel_f(ax, col):
    """Panel F: 抑制型单元末端豁免区缺失截断型扰动 (6 + 6 bars)."""
    ax.text(0.005, 0.504, "F", fontsize=14.8, fontweight="bold", ha="left", va="top", color="#111111")
    ax.text(
        0.132, 0.502, "抑制型单元末端豁免区\n缺失截断型扰动",
        fontsize=9.6, ha="center", va="top", color="#181818", linespacing=1.18,
    )

    h = 0.0192
    dy = 0.0238
    mc = col["mut_purple"]

    # Left column (6 bars) - right-aligned near 0.186
    f_left = [
        (0.044, 0.186, "DA01", [(0.045, 0.128)], [(0.118, 0.186, "blue")]),
        (0.062, 0.186, "DA02", [(0.063, 0.182)], [(0.132, 0.186, "blue")]),
        (0.027, 0.186, "DA03", [(0.028, 0.095), (0.155, 0.186)], [(0.125, 0.186, "blue")]),
        (0.014, 0.186, "DA04", [(0.025, 0.140)], [(0.142, 0.186, "blue")]),
        (0.024, 0.186, "DA05", [(0.025, 0.168)], [(0.024, 0.042, "blue"), (0.138, 0.186, "blue")]),
        (0.024, 0.186, "DA06", [(0.025, 0.141)], [(0.024, 0.042, "blue"), (0.141, 0.186, "blue")]),
    ]
    y = 0.456
    for x0, x1, name, muts, doms in f_left:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, tick_step=0.016, solid_muts=True)
        y -= dy

    # Right column (6 bars)
    f_right = [
        (0.285, 0.431, "DB01", [(0.286, 0.422)], [(0.285, 0.304, "blue"), (0.410, 0.431, "blue")]),
        (0.282, 0.413, "DB02", [(0.283, 0.402)], [(0.282, 0.304, "blue"), (0.391, 0.413, "blue")]),
        (0.264, 0.413, "DB03", [(0.265, 0.412)], [(0.264, 0.285, "blue"), (0.398, 0.413, "blue")]),
        (0.320, 0.413, "DB04", [(0.321, 0.412)], [(0.320, 0.340, "blue"), (0.397, 0.413, "blue")]),
        (0.270, 0.413, "DB05", [(0.271, 0.404)], [(0.395, 0.413, "blue")]),
        (0.312, 0.413, "DB06", [(0.313, 0.392)], [(0.388, 0.413, "blue")]),
    ]
    y = 0.456
    for x0, x1, name, muts, doms in f_right:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, tick_step=0.016, solid_muts=True)
        y -= dy

    # Legend between headers and right column
    _draw_legend_item_box(ax, 0.244, 0.486, 0.020, 0.019, col["mut_purple"], col["mut_purple_edge"], "异常\n区段", fs=7.8)
    _draw_legend_item_arrow(ax, 0.370, 0.408, 0.489, col["dom_blue_arrow"], "末端豁免区", fs=7.8, layout="right")


def _build_panel_g(ax, col):
    """Panel G: 激活型单元末端豁免区中的截断型扰动 (4 + 7 bars)."""
    ax.text(0.517, 0.504, "G", fontsize=14.8, fontweight="bold", ha="left", va="top", color="#111111")
    ax.text(
        0.618, 0.502, "激活型单元末端豁免区\n中的截断型扰动",
        fontsize=9.6, ha="center", va="top", color="#181818", linespacing=1.18,
    )

    h = 0.0192
    dy = 0.0238
    mc = col["mut_purple"]

    # Left column (4 bars, bottom aligned)
    g_left = [
        (0.625, 0.697, "XA01", [(0.687, 0.696)], [(0.674, 0.697, "blue")], None),
        (0.624, 0.697, "XA02", [(0.685, 0.696)], [(0.673, 0.697, "blue")], None),
        (0.622, 0.697, "XA03", [(0.688, 0.696)], [(0.675, 0.697, "blue")], None),
        (0.526, 0.697, "XA04", [(0.654, 0.696)], [(0.653, 0.697, "blue")], 0.575),
    ]
    y = 0.408
    for x0, x1, name, muts, doms, brk in g_left:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, brk_x=brk, tick_step=0.016, solid_muts=True)
        y -= dy

    # Right column (7 bars, right edge aligned at 0.945)
    g_right = [
        (0.840, 0.945, "XB01", [(0.935, 0.944)], [(0.920, 0.945, "blue")], None),
        (0.841, 0.945, "XB02", [(0.934, 0.944)], [(0.922, 0.945, "blue")], None),
        (0.793, 0.945, "XB03", [(0.928, 0.944)], [(0.916, 0.945, "blue")], None),
        (0.791, 0.945, "XB04", [(0.930, 0.944)], [(0.917, 0.945, "blue")], None),
        (0.788, 0.945, "XB05", [(0.932, 0.944)], [(0.920, 0.945, "blue")], None),
        (0.780, 0.945, "XB06", [(0.927, 0.944)], [(0.896, 0.945, "blue")], 0.822),
        (0.778, 0.945, "XB07", [(0.926, 0.944)], [(0.898, 0.945, "blue")], 0.822),
    ]
    y = 0.480
    for x0, x1, name, muts, doms, brk in g_right:
        _draw_bar(ax, x0, x1, y, h, name, col, mc, muts=muts, domains=doms, brk_x=brk, tick_step=0.016, solid_muts=True)
        y -= dy

    _draw_legend_item_box(ax, 0.558, 0.449, 0.020, 0.019, col["mut_purple"], col["mut_purple_edge"], "异常\n区段", fs=7.8)
    _draw_legend_item_arrow(ax, 0.634, 0.669, 0.452, col["dom_blue_arrow"], "末端豁免区", fs=7.8, layout="right")


def _build_panel_h(fig, ax_ov, col):
    """Panel H: 显著区段富集倍数 (x-fold) — 11 subgroups with bars, dots, stars."""
    rng = np.random.default_rng(202612)

    ax_ov.text(0.005, 0.308, "H", fontsize=14.8, fontweight="bold", ha="left", va="top", color="#111111")

    # Define 11 subgroups: (header, bars)
    # Each bar: (label, color_key, height_val, dots_list, star_text, label_color_key)
    groups = [
        ("谱系\n特异型", [
            ("其他", "grey", 0.56, [0.52, 0.53, 0.55, 0.57, 1.45], "", "grey"),
            ("核心\n绑定", "blue", 3.55, [1.5, 2.8, 3.6, 4.3, 5.1], "**", "blue"),
            ("协同\n耦合", "green", 0.53, [0.52, 0.54, 0.56], "", "green"),
        ]),
        ("响应\n激活型", [
            ("其他", "grey", 0.55, [0.52, 0.53, 0.55, 0.56, 0.96], "", "grey"),
            ("核心\n绑定", "blue", 0.55, [0.51, 0.53, 0.56, 0.98], "", "blue"),
            ("协同\n耦合", "green", 6.20, [2.1, 3.4, 7.6], "*", "green"),
        ]),
        ("输入\n激活型", [
            ("其他", "grey", 0.53, [0.51, 0.53, 0.55], "", "grey"),
            ("核心\n绑定", "blue", 0.54, [0.52, 0.53, 0.55], "", "blue"),
            ("输入\n耦合", "green", 2.55, [1.65, 2.05, 4.05], "*", "green"),
        ]),
        ("状态\n调节", [
            ("其他", "grey", 0.68, [0.53, 0.62, 0.72, 0.85, 0.99], "", "grey"),
            ("执行\n功能区", "blue", 4.10, [1.3, 2.7, 4.1, 5.8, 6.9], "**", "blue"),
        ]),
        ("回收\n调度", [
            ("其他", "grey", 0.60, [0.52, 0.55, 0.59, 0.80], "", "grey"),
            ("目标\n识别区", "blue", 2.75, [1.45, 2.55, 3.15, 3.85], "**", "blue"),
        ]),
        ("状态\n切换", [
            ("其他", "grey", 0.54, [0.51, 0.53, 0.54, 0.56], "", "grey"),
            ("切换\n核心区", "blue", 1.18, [1.10, 1.14, 1.18, 1.21, 1.24], "***", "blue"),
        ]),
        ("级联\n信号", [
            ("其他", "grey", 0.54, [0.52, 0.53, 0.55, 0.57], "", "grey"),
            ("调控\n耦合区", "green", 3.60, [1.95, 3.45, 5.05], "*", "green"),
            ("响应\n复位区", "blue", 0.70, [0.58, 0.65, 0.74, 0.80], "", "blue"),
        ]),
        ("一类核心\n接口模块", [
            ("其他", "grey", 0.95, [0.54, 0.55, 0.56, 0.60, 0.64, 2.35, 3.30], "", "grey"),
            ("核心\n响应区", "blue", 1.25, [0.60, 0.80, 1.12, 1.55, 2.45], "", "blue"),
            ("边界\n跨接区", "red", 5.55, [4.6, 7.6, 9.6, 13.8], "", "red"),
            ("外部\n输入区", "green", 0.68, [0.51, 0.53, 0.58, 1.05, 1.32], "", "green"),
        ]),
        ("其余接口\n响应模块", [
            ("其他", "grey", 0.55, [0.51, 0.53, 0.56, 0.58], "", "grey"),
            ("核心\n响应区", "blue", 2.58, [1.02, 1.65, 3.55, 4.95], "", "blue"),
            ("边界\n跨接区", "red", 5.65, [6.2, 8.9], "", "red"),
            ("外部\n输入区", "green", 0.54, [0.51, 0.53, 0.55], "", "green"),
        ]),
        ("抑制型\n单元", [
            ("其他", "grey", 1.04, [1.02, 1.05, 1.08, 1.12, 1.16, 1.22, 1.30, 1.38], "", "grey"),
            ("首端\n豁免区", "blue", 1.12, [0.55, 0.72, 0.98, 1.05, 1.12, 1.18, 1.24, 1.30, 1.36], "", "blue"),
            ("末端\n豁免区", "blue", 0.68, [0.51, 0.53, 0.58, 0.62, 0.70, 0.80, 0.92], "", "blue"),
        ]),
        ("激活型\n单元", [
            ("其他", "grey", 0.53, [0.51, 0.52, 0.53, 0.54, 0.55, 0.56], "", "grey"),
            ("首端\n豁免区", "blue", 0.53, [0.51, 0.52, 0.53, 0.55], "", "blue"),
            ("末端\n豁免区", "blue", 6.10, [3.2, 4.3, 5.1, 7.6, 9.6, 10.2], "***", "blue"),
        ]),
    ]

    # Compute x coordinates with group gaps
    bar_w = 0.74
    step_in = 0.96
    gap_g = 0.95
    x_positions = []
    group_spans = []
    x_cur = 0.75
    for g_idx, (gname, bars) in enumerate(groups):
        gx_start = x_cur - 0.58
        g_xs = []
        for b in bars:
            g_xs.append(x_cur)
            x_cur += step_in
        gx_end = x_cur - step_in + 0.58
        x_positions.append(g_xs)
        group_spans.append((gx_start, gx_end, gname, g_idx >= 9))
        x_cur += gap_g
    x_max = x_cur - gap_g + 0.45

    # Position Panel H axes
    ax_h = fig.add_axes([0.072, 0.080, 0.916, 0.140])
    ax_h.set_yscale("log")
    ax_h.set_xlim(0.0, x_max)
    ax_h.set_ylim(0.46, 17.5)
    ax_h.set_facecolor("none")

    # Background bands across header area (in ax_ov coordinates mapped from ax_h)
    inv_x = lambda xd: 0.072 + 0.916 * (xd / x_max)
    y_band_top = 0.270
    y_band_bot = 0.222
    # Left cream band (groups 0..8)
    ax_ov.add_patch(
        Rectangle(
            (inv_x(0.0), y_band_bot),
            inv_x(group_spans[8][1] + gap_g * 0.48) - inv_x(0.0),
            y_band_top - y_band_bot,
            facecolor=col["h_bg_miss"],
            edgecolor="none",
            zorder=0,
        )
    )
    # Right lavender band (groups 9..10)
    ax_ov.add_patch(
        Rectangle(
            (inv_x(group_spans[9][0] - gap_g * 0.48), y_band_bot),
            inv_x(x_max) - inv_x(group_spans[9][0] - gap_g * 0.48),
            y_band_top - y_band_bot,
            facecolor=col["h_bg_trunc"],
            edgecolor="none",
            zorder=0,
        )
    )

    # Top meta-category headers with arrows
    meta_specs = [
        (0, 2, "控制模块点扰动", col["h_miss_txt"]),
        (3, 6, "交互位点点扰动", col["h_miss_txt"]),
        (7, 8, "接口单元点扰动", col["h_miss_txt"]),
        (9, 10, "截断型扰动", col["h_trunc_txt"]),
    ]
    y_meta = 0.292
    for g0, g1, txt, mc_txt in meta_specs:
        xm0 = inv_x(group_spans[g0][0]) + 0.005
        xm1 = inv_x(group_spans[g1][1]) - 0.005
        xm_mid = (xm0 + xm1) / 2.0
        half_txt = 0.045 if len(txt) <= 5 else 0.062
        # Left arrow
        if xm_mid - half_txt - xm0 > 0.012:
            ax_ov.add_patch(
                FancyArrowPatch(
                    (xm_mid - half_txt, y_meta),
                    (xm0, y_meta),
                    arrowstyle="-|>",
                    mutation_scale=8.5,
                    lw=1.6,
                    color=mc_txt,
                    zorder=5,
                )
            )
            ax_ov.add_patch(
                FancyArrowPatch(
                    (xm_mid + half_txt, y_meta),
                    (xm1, y_meta),
                    arrowstyle="-|>",
                    mutation_scale=8.5,
                    lw=1.6,
                    color=mc_txt,
                    zorder=5,
                )
            )
        ax_ov.text(
            xm_mid, y_meta, txt,
            ha="center", va="center", fontsize=10.0, fontweight="bold",
            color=mc_txt, zorder=6,
        )

    # Subgroup titles + dashed vertical divider lines
    for gi, (gx0, gx1, gname, is_trunc) in enumerate(group_spans):
        tcol = col["h_trunc_txt"] if is_trunc else col["h_miss_txt"]
        ax_ov.text(
            inv_x((gx0 + gx1) / 2.0),
            (y_band_bot + y_band_top) / 2.0,
            gname,
            ha="center",
            va="center",
            fontsize=8.6,
            fontstyle="italic",
            color=tcol,
            linespacing=1.10,
            zorder=4,
        )
        if gi < len(group_spans) - 1:
            x_div = (gx1 + group_spans[gi + 1][0]) / 2.0
            ax_h.axvline(x_div, color="#8E8E8E", ls=(0, (4, 3)), lw=0.90, zorder=0)

    # Color lookup for bars & dots
    cmap_bar = {
        "grey": (col["h_grey_fill"], col["h_grey_edge"], col["h_grey_dot"]),
        "blue": (col["h_blue_fill"], col["h_blue_edge"], col["h_blue_dot"]),
        "green": (col["h_green_fill"], col["h_green_edge"], col["h_green_dot"]),
        "red": (col["h_red_fill"], col["h_red_edge"], col["h_red_dot"]),
    }

    tick_xs = []
    tick_lbls = []
    tick_cols = []

    for gi, (_, bars) in enumerate(groups):
        gxs = x_positions[gi]
        for bx, (blbl, ckey, val, dots, star, lkey) in zip(gxs, bars):
            fc, ec, dc = cmap_bar[ckey]
            # Draw bar anchored at y=1.0 baseline
            y_lo = min(1.0, val)
            y_hi = max(1.0, val)
            ax_h.add_patch(
                Rectangle(
                    (bx - bar_w / 2.0, y_lo),
                    bar_w,
                    y_hi - y_lo,
                    facecolor=fc,
                    edgecolor=ec,
                    lw=0.95,
                    zorder=2,
                )
            )
            # Thick horizontal baseline segment at 1.0 under each group
            ax_h.plot(
                [gxs[0] - bar_w * 0.66, gxs[-1] + bar_w * 0.66],
                [1.0, 1.0],
                color="#1A1A1A",
                lw=1.35,
                zorder=3,
            )
            # Jittered dots representing individual modules
            n_d = len(dots)
            if n_d == 1:
                ox = np.array([0.0])
            else:
                ox = np.linspace(-bar_w * 0.30, bar_w * 0.30, n_d) + rng.uniform(-0.04, 0.04, n_d)
            ax_h.scatter(
                bx + ox,
                dots,
                s=26,
                facecolor=dc,
                edgecolor="#FFFFFF",
                linewidth=0.40,
                zorder=4,
            )
            # Significance stars above bar group
            if star:
                ax_h.text(
                    bx,
                    14.4,
                    star,
                    ha="center",
                    va="center",
                    fontsize=11.4,
                    fontweight="bold",
                    color=dc,
                    zorder=5,
                )

            tick_xs.append(bx)
            tick_lbls.append(blbl)
            tick_cols.append(cmap_bar[lkey][2] if lkey != "grey" else "#5A5A5A")

    # Configure ax_h spines & ticks
    ax_h.set_yticks([0.5, 1.0, 3.0, 7.0, 15.0])
    ax_h.set_yticklabels(["0.5", "1.0", "3.0", "7.0", "15.0"], fontsize=9.0, color="#222222")
    ax_h.tick_params(axis="y", which="major", length=4.0, width=0.9, color="#222222")
    ax_h.tick_params(axis="y", which="minor", left=False)
    ax_h.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    for sp in ("top", "right", "bottom"):
        ax_h.spines[sp].set_visible(False)
    ax_h.spines["left"].set_color("#222222")
    ax_h.spines["left"].set_linewidth(0.95)

    # Custom colored rotated x-axis labels placed cleanly below ax_h
    for tx, tlbl, tcol in zip(tick_xs, tick_lbls, tick_cols):
        ax_ov.text(
            inv_x(tx),
            0.072,
            tlbl,
            ha="right",
            va="top",
            rotation=48,
            rotation_mode="anchor",
            fontsize=6.6,
            color=tcol,
            linespacing=0.95,
            zorder=5,
        )

    # Vertical y-axis label
    ax_ov.text(
        0.023,
        0.150,
        "显著区段富集倍数 (x-fold)",
        ha="center",
        va="center",
        rotation=90,
        fontsize=10.2,
        color="#181818",
        zorder=5,
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    col = _resolve_colors()

    # Exact aspect ratio of reference image 3321 x 2604 (AR = 1.2753)
    fig = plt.figure(figsize=(15.0, 11.76), facecolor="#FFFFFF")

    # Full-canvas overlay axes for Panels A-G and Panel H headers/labels
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="none")
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.axis("off")

    _build_panel_a(ax_ov, col)
    _build_panel_b(ax_ov, col)
    _build_panel_c(ax_ov, col)
    _build_panel_d(ax_ov, col)
    _build_panel_e(ax_ov, col)
    _build_panel_f(ax_ov, col)
    _build_panel_g(ax_ov, col)
    _build_panel_h(fig, ax_ov, col)

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches=None)
    plt.close(fig)


if __name__ == "__main__":
    main()
