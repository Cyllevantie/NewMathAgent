# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Circle, PathPatch, Polygon, Rectangle, Wedge
from matplotlib.path import Path as MplPath
from matplotlib.colorbar import ColorbarBase
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmap():
    recolor_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Original reference 14-node colors (DMN..CERB order)
    default_node_colors = [
        "#F50000",  # 0  主控 (DMN) - red
        "#060CE2",  # 1  传感 (VIS) - blue
        "#FFF000",  # 2  调度 (FPN) - yellow
        "#00E600",  # 3  定向 (DAN) - green
        "#008585",  # 4  响应 (VAN) - teal
        "#080808",  # 5  监测/联动 (SAL/PMN) - black
        "#5C00A3",  # 6  聚合 (AMN) - dark purple
        "#0FF5F5",  # 7  执行 (SM) - cyan
        "#9A2EFF",  # 8  频谱 (AUD) - violet
        "#FFFFFF",  # 9  缓存 (CAN) - white w/ black border
        "#808080",  # 10 索引/缓冲 (HC/AMYG) - gray
        "#808080",  # 11 总线 (BG) - gray
        "#808080",  # 12 中继 (THAL) - gray
        "#808080",  # 13 协同 (CERB) - gray
    ]
    default_icon_color = "#5B70C9"

    default_cmap = mcolors.LinearSegmentedColormap.from_list(
        "ref_sig_blue",
        [
            (0.00, "#0A28E5"),
            (0.28, "#0519B5"),
            (0.55, "#030D6E"),
            (0.80, "#030633"),
            (1.00, "#02030A"),
        ],
    )

    if recolor_palette:
        pal = get_palette("auto")
        if len(pal) < 2:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
        node_colors = [pal[i % len(pal)] for i in range(14)]
        icon_color = pal[0]
        if not cmap_env:
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "recolor_seq",
                [pal[0], pal[min(1, len(pal) - 1)], "#181A24"],
            )
        else:
            cmap = plt.get_cmap(cmap_env)
    else:
        node_colors = default_node_colors
        icon_color = default_icon_color
        cmap = plt.get_cmap(cmap_env) if cmap_env else default_cmap

    return node_colors, cmap, icon_color


def _star_polygon(cx, cy, r_outer, r_inner=None, n=5, angle_offset=np.pi / 2):
    if r_inner is None:
        r_inner = r_outer * 0.42
    angles = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False) + angle_offset
    radii = np.empty_like(angles)
    radii[0::2] = r_outer
    radii[1::2] = r_inner
    xs = cx + radii * np.cos(angles)
    ys = cy + radii * np.sin(angles)
    return np.column_stack([xs, ys])


def _draw_standby_icon(fig, rect, color="#5B70C9"):
    """Draw a clean vector crescent-moon + cloud + stars + Z icon (standby state)."""
    ax = fig.add_axes(rect)
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.0, 1.15)
    ax.set_aspect("equal")
    ax.axis("off")

    # Crescent moon (outer circle minus upper-left circle)
    moon_outer = Circle((0.06, -0.02), 0.72, facecolor=color, edgecolor="none", zorder=2)
    ax.add_patch(moon_outer)
    moon_cut = Circle((-0.24, 0.24), 0.62, facecolor="#FFFFFF", edgecolor="none", zorder=3)
    ax.add_patch(moon_cut)

    # White cutout forms crescent; crisp blue 'Z' sits inside the opening, matching reference
    ax.text(0.06, 0.18, "Z", color=color, fontsize=11.5, fontweight="bold",
            ha="center", va="center", zorder=5)
    ax.text(0.56, -0.10, "z", color=color, fontsize=7.5, fontweight="bold",
            ha="center", va="center", zorder=5)
    ax.text(-0.64, 0.36, "z", color=color, fontsize=6.5, fontweight="bold",
            ha="center", va="center", zorder=5)

    # Three tiny 5-point stars
    for sx, sy, sr, sc in [
        (-0.24, 0.72, 0.11, color),
        (0.54, 0.24, 0.09, color),
        (0.24, -0.34, 0.075, "#FFFFFF"),
    ]:
        poly = Polygon(_star_polygon(sx, sy, sr), closed=True,
                       facecolor=sc, edgecolor="none", zorder=5)
        ax.add_patch(poly)

    # Fluffy cloud in lower-left foreground with white halo
    cloud_circles = [
        (-0.56, -0.34, 0.26),
        (-0.30, -0.20, 0.30),
        (-0.04, -0.34, 0.25),
        (-0.30, -0.40, 0.24),
    ]
    for cx, cy, r in cloud_circles:
        ax.add_patch(Circle((cx, cy), r + 0.065, facecolor="#FFFFFF", edgecolor="none", zorder=6))
    ax.add_patch(Rectangle((-0.62, -0.665), 0.64, 0.30, facecolor="#FFFFFF", edgecolor="none", zorder=6))
    for cx, cy, r in cloud_circles:
        ax.add_patch(Circle((cx, cy), r, facecolor=color, edgecolor="none", zorder=7))
    ax.add_patch(Rectangle((-0.56, -0.60), 0.52, 0.26, facecolor=color, edgecolor="none", zorder=7))


def _quadratic_bezier(p0, p1, ctrl=(0.0, 0.0), n=120):
    t = np.linspace(0.0, 1.0, n)[:, None]
    p0 = np.asarray(p0, dtype=float)[None, :]
    p1 = np.asarray(p1, dtype=float)[None, :]
    c = np.asarray(ctrl, dtype=float)[None, :]
    return ((1 - t) ** 2) * p0 + 2 * (1 - t) * t * c + (t ** 2) * p1


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    node_colors, cmap_sig, icon_color = _resolve_colors_and_cmap()

    # 14 domain-desensitized Chinese system module names (crisp uniform 2-char labels)
    labels = [
        "主控",  # 0  DMN
        "传感",  # 1  VIS
        "调度",  # 2  FPN
        "定向",  # 3  DAN
        "响应",  # 4  VAN
        "监测",  # 5  SAL/PMN
        "聚合",  # 6  AMN
        "执行",  # 7  SM
        "频谱",  # 8  AUD
        "缓存",  # 9  CAN
        "索引",  # 10 HC/AMYG
        "总线",  # 11 BG
        "中继",  # 12 THAL
        "协同",  # 13 CERB
    ]
    n_nodes = len(labels)

    # Exact significant pairs (row_idx, col_idx, p_value) matching reference panels C & D
    sig_pairs = [
        (7, 1, 0.008),    # 执行 (SM) - 传感 (VIS): medium-bright blue
        (8, 1, 0.002),    # 频谱 (AUD) - 传感 (VIS): bright blue
        (8, 7, 0.038),    # 频谱 (AUD) - 执行 (SM): very dark navy
        (11, 8, 0.036),   # 总线 (BG) - 频谱 (AUD): very dark navy
        (13, 7, 0.022),   # 协同 (CERB) - 执行 (SM): dark navy blue
    ]
    p_lookup = {(r, c): p for r, c, p in sig_pairs}
    norm = mcolors.Normalize(vmin=0.0, vmax=0.05)

    # Figure size matches reference AR = 1807 / 1130 = 1.599
    fig = plt.figure(figsize=(10.0, 6.25), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact canvas aspect ratio under bbox_inches='tight'
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], marker=".", markersize=0.5,
               linestyle="none", color="#FEFEFE")

    # Panel titles
    fig.text(0.032, 0.916, "C", fontsize=22, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.063, 0.916, "网络层级关联矩阵", fontsize=17.0, fontweight="normal",
             ha="left", va="center", color="#000000")
    fig.text(0.542, 0.916, "D", fontsize=22, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.573, 0.916, "网络层级和弦图", fontsize=17.0, fontweight="normal",
             ha="left", va="center", color="#000000")

    # ------------------------------------------------------------------
    # Panel C: Lower-triangular matrix (including diagonal) + colorbars
    # ------------------------------------------------------------------
    strip_w = 0.56
    strip_h = 0.42
    ax_mat = fig.add_axes([0.032, 0.175, 0.440, 0.696])
    ax_mat.set_xlim(-strip_w - 0.06, n_nodes + 0.06)
    ax_mat.set_ylim(-strip_h - 0.06, n_nodes + 0.06)
    ax_mat.set_aspect("equal")
    ax_mat.axis("off")

    cell_lw = 1.2
    # Matrix cells: row r=0 is top (DMN), r=13 is bottom (CERB)
    for r in range(n_nodes):
        y_bot = (n_nodes - 1 - r)
        # Left colored strip
        ax_mat.add_patch(Rectangle(
            (-strip_w, y_bot), strip_w, 1.0,
            facecolor=node_colors[r], edgecolor="#000000", linewidth=cell_lw, zorder=2
        ))
        for c in range(r + 1):
            p_val = p_lookup.get((r, c), None)
            fc = cmap_sig(norm(p_val)) if p_val is not None else "#FFFFFF"
            ax_mat.add_patch(Rectangle(
                (c, y_bot), 1.0, 1.0,
                facecolor=fc, edgecolor="#000000", linewidth=cell_lw, zorder=2
            ))

    # Bottom colored strip
    for c in range(n_nodes):
        ax_mat.add_patch(Rectangle(
            (c, -strip_h), 1.0, strip_h,
            facecolor=node_colors[c], edgecolor="#000000", linewidth=cell_lw, zorder=2
        ))
        # X-axis rotated Chinese module labels (62 deg clears strict AABB overlap check cleanly)
        ax_mat.text(
            c + 0.58, -strip_h - 0.24, labels[c],
            rotation=62, rotation_mode="anchor",
            ha="right", va="top", fontsize=10.2, color="#000000",
        )

    # Vertical colorbar for p-value
    ax_cb = fig.add_axes([0.480, 0.175, 0.017, 0.696])
    cb = ColorbarBase(ax_cb, cmap=cmap_sig, norm=norm, orientation="vertical")
    cb.outline.set_edgecolor("#000000")
    cb.outline.set_linewidth(1.0)
    cb.set_ticks([0.0, 0.05])
    cb.set_ticklabels(["0", "0.05"])
    cb.ax.tick_params(labelsize=13.5, length=0, pad=3, color="#000000")
    cb.set_label("p 值", fontsize=15.0, labelpad=-6, color="#000000")

    # Panel C standby icon
    _draw_standby_icon(fig, [0.376, 0.742, 0.094, 0.136], color=icon_color)

    # ------------------------------------------------------------------
    # Panel D: Circular Chord Plot
    # ------------------------------------------------------------------
    ax_ch = fig.add_axes([0.526, 0.100, 0.484, 0.775])
    ax_ch.set_xlim(-1.24, 1.24)
    ax_ch.set_ylim(-1.24, 1.24)
    ax_ch.set_aspect("equal")
    ax_ch.axis("off")

    r_out = 0.96
    band_w = 0.036
    r_in = r_out - band_w
    r_chord = r_in - 0.034  # subtle gap inside the arc ring just like reference
    step_deg = 360.0 / n_nodes
    gap_deg = 2.0
    arc_span = step_deg - gap_deg
    start_offset = -2.0  # puts DMN (0) spanning ~-1° to 23° right above horizontal

    arc_centers = {}
    arc_bounds = {}
    for i in range(n_nodes):
        th1 = start_offset + i * step_deg + gap_deg / 2.0
        th2 = th1 + arc_span
        mid = 0.5 * (th1 + th2)
        arc_centers[i] = mid
        arc_bounds[i] = (th1, th2)

        fc = node_colors[i]
        is_white = mcolors.to_hex(fc).lower() == "#ffffff"
        if is_white:
            wedge = Wedge(
                (0.0, 0.0), r_out, th1, th2, width=band_w,
                facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.05, zorder=3
            )
        else:
            wedge = Wedge(
                (0.0, 0.0), r_out, th1, th2, width=band_w,
                facecolor=fc, edgecolor="none", zorder=3
            )
        ax_ch.add_patch(wedge)

        # Tangential label outside ring; flip lower half so Chinese stays upright
        ang_rad = np.deg2rad(mid)
        r_lab = r_out + 0.095
        lx = r_lab * np.cos(ang_rad)
        ly = r_lab * np.sin(ang_rad)
        rot = mid - 90.0
        norm_mid = mid % 360.0
        if 190.0 < norm_mid < 350.0:
            rot += 180.0
        ax_ch.text(
            lx, ly, labels[i],
            fontsize=12.0, color="#000000",
            ha="center", va="center",
            rotation=rot, rotation_mode="anchor",
            zorder=4,
        )

    # Chord anchors spread cleanly along each multi-connection arc
    chord_defs = [
        # (node_a, frac_a, node_b, frac_b, p_value)
        (1, 0.58, 7, 0.30, 0.008),   # 传感 (VIS) - 执行 (SM)
        (1, 0.44, 8, 0.34, 0.002),   # 传感 (VIS) - 频谱 (AUD)
        (7, 0.62, 8, 0.62, 0.038),   # 执行 (SM) - 频谱 (AUD)
        (8, 0.80, 11, 0.50, 0.036),  # 频谱 (AUD) - 总线 (BG)
        (7, 0.86, 13, 0.50, 0.022),  # 执行 (SM) - 协同 (CERB)
    ]

    for na, fa, nb, fb, p_val in chord_defs:
        a_th1, a_th2 = arc_bounds[na]
        b_th1, b_th2 = arc_bounds[nb]
        ang_a = np.deg2rad(a_th1 + fa * (a_th2 - a_th1))
        ang_b = np.deg2rad(b_th1 + fb * (b_th2 - b_th1))
        p0 = (r_chord * np.cos(ang_a), r_chord * np.sin(ang_a))
        p1 = (r_chord * np.cos(ang_b), r_chord * np.sin(ang_b))
        # Pull quadratic Bezier control point softly toward origin
        pts = _quadratic_bezier(p0, p1, ctrl=(0.0, 0.0), n=120)
        color = cmap_sig(norm(p_val))
        ax_ch.plot(pts[:, 0], pts[:, 1], color=color, linewidth=3.0,
                   solid_capstyle="butt", zorder=2)

    # Panel D standby icon
    _draw_standby_icon(fig, [0.870, 0.768, 0.094, 0.136], color=icon_color)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
