# -*- coding: utf-8 -*-
"""1:1 replication of d00186 (Nat Chem Biol):
含敏感区间高亮色带与状态示意微图的响应动力学曲线。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch, Polygon
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(hex_color: str, weight: float) -> tuple:
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple((1.0 - weight) * 1.0 + weight * rgb)


def _darken(hex_color: str, factor: float = 0.72) -> tuple:
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors() -> dict:
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        while len(pal) < 5:
            pal = list(pal) + list(pal)
        c_red = pal[0]
        c_cyan = pal[1]
        c_teal = pal[2]
        c_blue = pal[3]
        c_warm = pal[4]
        return {
            "band": _blend_with_white(c_cyan, 0.42),
            "line": c_blue,
            "marker": c_blue,
            "err": c_blue,
            "label_left": c_blue,
            "label_right": c_red,
            "bulb_fill": _blend_with_white(c_warm, 0.85),
            "bulb_edge": _darken(c_blue, 0.65),
            "bulb_ray": c_red,
            "chain_fill": _blend_with_white(c_blue, 0.55),
            "chain_edge": _darken(c_blue, 0.72),
            "frag_fill": _blend_with_white(c_teal, 0.55),
            "frag_edge": _darken(c_teal, 0.72),
            "node_fill": _blend_with_white(c_red, 0.55),
            "node_edge": _darken(c_red, 0.72),
            "node_back_fill": _blend_with_white(c_red, 0.25),
            "node_back_edge": _blend_with_white(c_red, 0.45),
            "spine": "#1A1A1A",
            "text": "#111111",
            "panel": "#000000",
        }
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c0 = mcolors.to_hex(cmap(0.18))
        c1 = mcolors.to_hex(cmap(0.45))
        c2 = mcolors.to_hex(cmap(0.72))
        c3 = mcolors.to_hex(cmap(0.90))
        return {
            "band": _blend_with_white(c1, 0.36),
            "line": c0,
            "marker": c0,
            "err": c0,
            "label_left": c0,
            "label_right": c2,
            "bulb_fill": c3,
            "bulb_edge": "#1A1A1A",
            "bulb_ray": c2,
            "chain_fill": _blend_with_white(c0, 0.52),
            "chain_edge": _darken(c0, 0.75),
            "frag_fill": _blend_with_white(c1, 0.55),
            "frag_edge": _darken(c1, 0.78),
            "node_fill": _blend_with_white(c2, 0.60),
            "node_edge": _darken(c2, 0.78),
            "node_back_fill": _blend_with_white(c2, 0.28),
            "node_back_edge": _blend_with_white(c2, 0.45),
            "spine": "#1A1A1A",
            "text": "#111111",
            "panel": "#000000",
        }

    # Exact colors sampled from original figure
    return {
        "band": "#FFFFDB",
        "line": "#111111",
        "marker": "#0A0A0A",
        "err": "#1A1A1A",
        "label_left": "#0C437A",
        "label_right": "#CA2D1C",
        "bulb_fill": "#F8F08B",
        "bulb_edge": "#1A1A1A",
        "bulb_ray": "#F2DB4E",
        "chain_fill": "#C9CACB",
        "chain_edge": "#767779",
        "frag_fill": "#DCDBDC",
        "frag_edge": "#939496",
        "node_fill": "#AEAFB0",
        "node_edge": "#5F6062",
        "node_back_fill": "#D7D7D8",
        "node_back_edge": "#B3B4B5",
        "spine": "#1A1A1A",
        "text": "#111111",
        "panel": "#000000",
    }


def _draw_bulb_inverted(ax, cx: float, cy: float, sx: float, sy: float, colors: dict) -> None:
    """Draw stimulus bulb with screw cap on top and glowing dome pointing down (exact match to original)."""
    verts_local = np.array([
        (-0.34, 0.56),
        (-0.35, 0.28), (-0.64, 0.08), (-0.78, -0.22),
        (-0.96, -0.68), (-0.62, -1.24), (0.00, -1.24),
        (0.62, -1.24), (0.96, -0.68), (0.78, -0.22),
        (0.64, 0.08), (0.35, 0.28), (0.34, 0.56),
        (-0.34, 0.56),
    ])
    codes = [MplPath.MOVETO] + [MplPath.CURVE4] * 12 + [MplPath.CLOSEPOLY]
    verts = np.column_stack([cx + verts_local[:, 0] * sx, cy + verts_local[:, 1] * sy])
    bulb_patch = PathPatch(
        MplPath(verts, codes),
        facecolor=colors["bulb_fill"],
        edgecolor=colors["bulb_edge"],
        linewidth=1.05,
        joinstyle="round",
        zorder=4,
    )
    ax.add_patch(bulb_patch)

    # Inner filament loop
    fil_verts = np.array([
        (-0.17, 0.55), (-0.17, -0.26), (-0.31, -0.52), (-0.10, -0.44),
        (0.00, -0.54), (0.10, -0.44), (0.31, -0.52), (0.17, -0.26), (0.17, 0.55),
    ])
    ax.plot(
        cx + fil_verts[:, 0] * sx,
        cy + fil_verts[:, 1] * sy,
        color=colors["bulb_edge"],
        linewidth=0.78,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=5,
    )

    # Screw cap grooves on top
    for y0, w, lw in [(0.74, 0.34, 1.35), (0.95, 0.31, 1.35), (1.16, 0.25, 1.25)]:
        ax.plot(
            [cx - w * sx, cx + w * sx],
            [cy + y0 * sy, cy + y0 * sy],
            color=colors["bulb_edge"],
            linewidth=lw,
            solid_capstyle="round",
            zorder=5,
        )
    ax.plot(
        [cx - 0.11 * sx, cx + 0.11 * sx],
        [cy + 1.34 * sy, cy + 1.34 * sy],
        color=colors["bulb_edge"],
        linewidth=1.55,
        solid_capstyle="round",
        zorder=5,
    )

    # 5 radiating golden light rays fanning below the dome
    ray_angles_deg = [-146, -118, -90, -62, -34]
    for ang_deg in ray_angles_deg:
        ang = np.deg2rad(ang_deg)
        r0 = 1.46 if abs(ang_deg + 90) > 40 else 1.44
        r1 = 1.98 if abs(ang_deg + 90) > 40 else 1.92
        x0 = cx + np.cos(ang) * r0 * sx * 0.96
        y0 = cy - 0.10 * sy + np.sin(ang) * r0 * sy * 0.92
        x1 = cx + np.cos(ang) * r1 * sx * 0.96
        y1 = cy - 0.10 * sy + np.sin(ang) * r1 * sy * 0.92
        ax.plot(
            [x0, x1],
            [y0, y1],
            color=colors["bulb_ray"],
            linewidth=2.0,
            solid_capstyle="round",
            zorder=4,
        )


def _draw_ribbon_segment(ax, x_pts, y_pts, lw_outer, lw_inner, colors, fill_key, edge_key, z=4):
    ax.plot(
        x_pts, y_pts,
        color=colors[edge_key],
        linewidth=lw_outer,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=z,
    )
    ax.plot(
        x_pts, y_pts,
        color=colors[fill_key],
        linewidth=lw_inner,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=z + 0.1,
    )


def _draw_tangled_chain(ax, cx: float, cy: float, sx: float, sy: float, colors: dict) -> None:
    """Draw compact tangled continuous flexible chain icon (initial coherent state)."""
    from scipy.interpolate import make_interp_spline

    ctrl = np.array([
        (-0.82, 0.08), (-0.70, 0.56), (-0.42, 0.42), (-0.48, -0.18),
        (-0.82, -0.35), (-0.64, -0.68), (-0.28, -0.36), (-0.18, 0.28),
        (0.08, 0.72), (0.34, 0.42), (0.14, -0.22), (-0.18, -0.78),
        (0.16, -0.92), (0.36, -0.45), (0.28, 0.16), (0.72, 0.10),
        (0.84, -0.26), (0.48, -0.46), (-0.02, -0.12), (-0.30, 0.50),
    ])
    t = np.linspace(0.0, 1.0, len(ctrl))
    t_s = np.linspace(0.0, 1.0, 260)
    x = make_interp_spline(t, ctrl[:, 0], k=3)(t_s)
    y = make_interp_spline(t, ctrl[:, 1], k=3)(t_s)
    _draw_ribbon_segment(
        ax,
        cx + x * sx,
        cy + y * sy,
        lw_outer=5.0,
        lw_inner=2.4,
        colors=colors,
        fill_key="chain_fill",
        edge_key="chain_edge",
        z=4,
    )


def _draw_fragmented_segments(ax, cx: float, cy: float, sx: float, sy: float, colors: dict) -> None:
    """Draw dispersing short curved segments (intermediate transition state)."""
    rng_segs = [
        (-0.80, 0.18, 0.22, 12, 0.07),
        (-0.48, 0.64, 0.28, 38, -0.09),
        (-0.04, 0.78, 0.24, -15, 0.08),
        (0.36, 0.56, 0.23, -62, 0.07),
        (0.62, 0.16, 0.26, 82, -0.08),
        (-0.62, -0.26, 0.25, -22, 0.09),
        (-0.24, 0.12, 0.21, 68, -0.07),
        (0.08, 0.30, 0.26, -42, 0.08),
        (0.36, -0.10, 0.24, 24, -0.07),
        (-0.36, -0.62, 0.25, 36, -0.08),
        (0.02, -0.42, 0.22, -72, 0.07),
        (0.50, -0.34, 0.32, 6, -0.08),
        (-0.84, -0.54, 0.19, 48, 0.06),
        (-0.12, -0.84, 0.23, -10, 0.08),
    ]
    u = np.linspace(-1.0, 1.0, 22)
    for dx, dy, half_len, ang_deg, bend in rng_segs:
        ang = np.deg2rad(ang_deg)
        lx = u * half_len
        ly = bend * (1.0 - u ** 2)
        rx = lx * np.cos(ang) - ly * np.sin(ang) + dx
        ry = lx * np.sin(ang) + ly * np.cos(ang) + dy
        _draw_ribbon_segment(
            ax,
            cx + rx * sx,
            cy + ry * sy,
            lw_outer=3.2,
            lw_inner=1.5,
            colors=colors,
            fill_key="frag_fill",
            edge_key="frag_edge",
            z=4,
        )


def _draw_node_cluster(ax, cx: float, cy: float, sx: float, sy: float, colors: dict) -> None:
    """Draw 5 discrete rounded particles (1 soft background + 4 crisp foreground)."""
    from matplotlib.patches import Ellipse

    # Background translucent-looking node
    bg = Ellipse(
        (cx - 0.56 * sx, cy + 0.16 * sy),
        width=0.52 * sx,
        height=0.52 * sy,
        facecolor=colors["node_back_fill"],
        edgecolor=colors["node_back_edge"],
        linewidth=1.15,
        zorder=3.6,
    )
    ax.add_patch(bg)

    # Four foreground nodes (exact layout matching original)
    fg_specs = [
        (-0.14, 0.00, 0.52),
        (0.46, 0.56, 0.52),
        (0.55, -0.22, 0.52),
        (-0.34, -0.78, 0.52),
    ]
    for dx, dy, diam in fg_specs:
        e = Ellipse(
            (cx + dx * sx, cy + dy * sy),
            width=diam * sx,
            height=diam * sy,
            facecolor=colors["node_fill"],
            edgecolor=colors["node_edge"],
            linewidth=1.18,
            zorder=4.2,
        )
        ax.add_patch(e)


def make_figure(out_png: Path) -> None:
    colors = _resolve_colors()

    # Exact aspect ratio of original: 553 x 425 (ar = 1.3012)
    fig_w, fig_h = 5.53, 4.25
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # Axes box matched to original pixel coordinates:
    # left=167/553=0.302, right=512/553=0.926, bottom=(425-340)/425=0.200, top=(425-46)/425=0.892
    ax = fig.add_axes([0.302, 0.200, 0.624, 0.692], facecolor="#FFFFFF")

    # Data
    x_data = np.array([0.0, 1.0, 2.0, 3.0])
    y_data = np.array([70.0, 74.8, 90.0, 91.2])
    y_err = np.array([2.1, 2.1, 6.4, 2.1])

    # Highlight band from x=0 to x=1
    ax.axvspan(0.0, 1.0, facecolor=colors["band"], edgecolor="none", zorder=1)

    # Line + markers + error bars
    ax.errorbar(
        x_data,
        y_data,
        yerr=y_err,
        color=colors["line"],
        ecolor=colors["err"],
        elinewidth=1.15,
        capsize=2.8,
        capthick=1.15,
        marker="o",
        markersize=5.0,
        markerfacecolor=colors["marker"],
        markeredgecolor=colors["marker"],
        linewidth=1.35,
        zorder=6,
    )

    # Significance bracket between x=2 and x=3
    bracket_y = 97.6
    ax.plot(
        [2.0, 3.0],
        [bracket_y, bracket_y],
        color=colors["spine"],
        linewidth=1.35,
        solid_capstyle="butt",
        zorder=6,
    )
    ax.text(
        2.50,
        98.55,
        "无显著差异",
        ha="center",
        va="bottom",
        fontsize=10.5,
        color=colors["text"],
        zorder=7,
    )

    # Bulb stimulus icon and duration text inside highlight band
    _draw_bulb_inverted(ax, cx=0.50, cy=84.8, sx=0.172, sy=2.12, colors=colors)
    ax.text(
        0.50,
        77.6,
        "10 分钟",
        ha="center",
        va="center",
        fontsize=11.0,
        color=colors["text"],
        zorder=6,
    )

    # Three schematic state icons below the curve
    # Scale factor keeps circles visually round given axes aspect ratio
    _draw_tangled_chain(ax, cx=0.50, cy=65.0, sx=0.28, sy=3.55, colors=colors)
    _draw_fragmented_segments(ax, cx=1.55, cy=65.5, sx=0.28, sy=3.95, colors=colors)
    _draw_node_cluster(ax, cx=2.56, cy=65.8, sx=0.29, sy=4.20, colors=colors)

    # Axes limits, ticks, and spines
    ax.set_xlim(-0.21, 3.20)
    ax.set_ylim(60.0, 102.3)

    ax.set_xticks([0.0, 1.0, 2.0, 3.0])
    ax.set_xticklabels(["", "0 分钟", "20 分钟", ""], fontsize=11.5, color=colors["text"])

    # Custom colored endpoint x-tick labels with bold numeral + subscript (visually centered under ticks)
    ax.text(
        -0.075, -0.065, "1",
        transform=ax.get_xaxis_transform(),
        ha="right", va="top",
        fontsize=13.5, fontweight="bold",
        color=colors["label_left"],
    )
    ax.text(
        -0.050, -0.102, "基态",
        transform=ax.get_xaxis_transform(),
        ha="left", va="top",
        fontsize=8.2, fontweight="bold",
        color=colors["label_left"],
    )
    ax.text(
        2.925, -0.065, "2",
        transform=ax.get_xaxis_transform(),
        ha="right", va="top",
        fontsize=13.5, fontweight="bold",
        color=colors["label_right"],
    )
    ax.text(
        2.950, -0.102, "稳态",
        transform=ax.get_xaxis_transform(),
        ha="left", va="top",
        fontsize=8.2, fontweight="bold",
        color=colors["label_right"],
    )

    ax.set_yticks([60, 70, 80, 90, 100])
    ax.set_yticks([65, 75, 85, 95], minor=True)
    ax.tick_params(axis="x", which="major", direction="out", length=6.0, width=1.15, colors=colors["spine"], pad=5.5)
    ax.tick_params(axis="y", which="major", direction="out", length=6.0, width=1.15, colors=colors["spine"], pad=5.5, labelsize=12.0)
    ax.tick_params(axis="y", which="minor", direction="out", length=3.8, width=1.0, colors=colors["spine"])

    for side in ("top", "bottom", "left", "right"):
        ax.spines[side].set_visible(True)
        ax.spines[side].set_linewidth(1.15)
        ax.spines[side].set_color(colors["spine"])

    # Y-axis label (two lines, cleanly centered vertically)
    ax.set_ylabel("响应计数率\n(千次/秒)", fontsize=14.0, color=colors["text"], labelpad=10.5, linespacing=1.22)

    # Panel label top-left
    fig.text(0.088, 0.902, "c", fontsize=22.0, fontweight="bold", ha="left", va="top", color=colors["panel"])

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00186.png"))
    )
    make_figure(out_png)


if __name__ == "__main__":
    main()
