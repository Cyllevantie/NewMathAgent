"""1:1 replicated multi-panel figure (d08875) in pure matplotlib.

Chinese-localized and domain-desensitized composite figure featuring:
- Panels a-d: Dual-chamber state-transition setup, learning curve, optical
  control schematic, and group comparison.
- Panels e-f: Coaxial optical imaging rig schematic with dark-field emitter
  ROI image and stacked sparse multi-channel traces.
- Panels g-j: Sorted population response heatmaps, pie summaries, average
  transient traces, and colorbars across three event alignments.
- Panels k-p: 3D-projected PCA state trajectories with floor shadows,
  trajectory-distance metrics, and linear SVM decoding accuracy curves.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
    Wedge,
)
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, gaussian_filter1d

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


def _resolve_theme():
    """Return palette dictionary supporting NMA_FIG_PALETTE / CMAP recoloring."""
    pal_env = (os.environ.get("NMA_FIG_PALETTE") or "").strip()
    custom_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    cmap_env = (os.environ.get("NMA_FIG_CMAP") or "").strip()
    is_recolor = bool(pal_env or custom_env or cmap_env)

    # Exact reference-matched default palette (muted Nature slate/peach/olive/charcoal)
    colors = {
        "blue": "#5B82AB",
        "blue_light": "#B7CBE0",
        "blue_dark": "#3E6692",
        "peach": "#D6A387",
        "peach_light": "#EAD0C1",
        "peach_dark": "#B77554",
        "olive": "#A3B474",
        "olive_light": "#D7E0BE",
        "olive_bg": "#EEF2E2",
        "gray": "#989A9D",
        "gray_light": "#DCDDDF",
        "gray_band": "#EBEBEB",
        "gray_mid": "#B4B5B8",
        "dark": "#1E1F21",
        "text": "#222325",
    }

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 1:
            colors["blue"] = pal[0]
            colors["blue_dark"] = pal[0]
            colors["blue_light"] = pal[0]
        if len(pal) >= 2:
            colors["peach"] = pal[1]
            colors["peach_dark"] = pal[1]
            colors["peach_light"] = pal[1]
        if len(pal) >= 3:
            colors["olive"] = pal[2]
            colors["olive_light"] = pal[2]
            colors["olive_bg"] = pal[2]
        if len(pal) >= 4:
            colors["gray"] = pal[3]

    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        cmap_blue = base_cmap
        cmap_peach = base_cmap
        if not (pal_env or custom_env):
            colors["blue"] = matplotlib.colors.to_hex(base_cmap(0.82))
            colors["blue_dark"] = matplotlib.colors.to_hex(base_cmap(0.92))
            colors["blue_light"] = matplotlib.colors.to_hex(base_cmap(0.60))
            colors["peach"] = matplotlib.colors.to_hex(base_cmap(0.22))
            colors["peach_dark"] = matplotlib.colors.to_hex(base_cmap(0.12))
            colors["peach_light"] = matplotlib.colors.to_hex(base_cmap(0.38))
            colors["olive"] = matplotlib.colors.to_hex(base_cmap(0.55))
            colors["olive_light"] = matplotlib.colors.to_hex(base_cmap(0.45))
            colors["olive_bg"] = matplotlib.colors.to_hex(base_cmap(0.42))
    elif pal_env or custom_env:
        cmap_blue = LinearSegmentedColormap.from_list(
            "nma_div_a", ["#1B1D20", "#D9D9DB", "#F4F4F5", colors["blue"]]
        )
        cmap_peach = LinearSegmentedColormap.from_list(
            "nma_div_b", ["#1B1D20", "#D9D9DB", "#F4F4F5", colors["peach"]]
        )
    else:
        cmap_blue = LinearSegmentedColormap.from_list(
            "ref_slate",
            [(0, '#181A1D'), (0.11, '#606368'), (0.19, '#D3D4D6'), (0.25, '#F7F7F7'), (0.69, '#9DB7D1'), (1, '#4A74A2')],
        )
        cmap_peach = LinearSegmentedColormap.from_list(
            "ref_peach",
            [(0, '#181A1D'), (0.11, '#606368'), (0.19, '#D4D2D0'), (0.25, '#F8F6F4'), (0.69, '#E5BDA7'), (1, '#C67E5A')],
        )

    return colors, cmap_blue, cmap_peach, is_recolor


def _clean_ax(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_facecolor("none")


def _draw_speaker(ax, x, y, scale=1.0, flip=False, color="#222325", lw=0.75):
    """Minimal vector speaker icon with radiating acoustic arcs."""
    s = scale
    d = -1.0 if flip else 1.0
    body = Polygon(
        [
            (x - 0.015 * s * d, y - 0.018 * s),
            (x + 0.002 * s * d, y - 0.018 * s),
            (x + 0.020 * s * d, y - 0.036 * s),
            (x + 0.020 * s * d, y + 0.036 * s),
            (x + 0.002 * s * d, y + 0.018 * s),
            (x - 0.015 * s * d, y + 0.018 * s),
        ],
        closed=True,
        facecolor=color,
        edgecolor=color,
        lw=lw * 0.6,
        zorder=8,
    )
    ax.add_patch(body)
    for r in (0.026, 0.044, 0.062):
        ang = np.linspace(-0.62, 0.62, 18)
        xx = x + 0.020 * s * d + r * s * d * np.cos(ang)
        yy = y + r * s * np.sin(ang)
        ax.plot(xx, yy, color=color, lw=lw * 0.85, solid_capstyle="round", zorder=8)


def _draw_bolt(ax, x, y, scale=1.0, facecolor="#D6A387", edgecolor="#8F5338", lw=0.6):
    """Vector lightning/pulse icon (avoids missing Unicode glyphs)."""
    s = scale
    pts = np.array([
        [0.012, 0.055],
        [-0.022, 0.004],
        [0.004, 0.004],
        [-0.016, -0.058],
        [0.026, 0.012],
        [-0.001, 0.012],
    ]) * s
    pts[:, 0] += x
    pts[:, 1] += y
    ax.add_patch(
        Polygon(pts, closed=True, facecolor=facecolor, edgecolor=edgecolor, lw=lw, zorder=9)
    )


def _draw_agent(ax, x, y, scale=1.0, color="#1D1E20", alpha=1.0, flip=False):
    """Clean domain-desensitized capsule rover/agent silhouette."""
    s = scale
    d = -1.0 if flip else 1.0
    # Body capsule
    ax.add_patch(
        Ellipse((x, y), 0.13 * s, 0.052 * s, facecolor=color, edgecolor="none", alpha=alpha, zorder=7)
    )
    # Forward sensor nose
    ax.add_patch(
        Polygon(
            [
                (x + 0.048 * s * d, y - 0.018 * s),
                (x + 0.088 * s * d, y + 0.002 * s),
                (x + 0.048 * s * d, y + 0.024 * s),
            ],
            closed=True,
            facecolor=color,
            edgecolor="none",
            alpha=alpha,
            zorder=7,
        )
    )
    # Trailing antenna/fin
    ax.plot(
        [x - 0.058 * s * d, x - 0.105 * s * d],
        [y + 0.005 * s, y + 0.020 * s],
        color=color,
        lw=max(0.7, 1.3 * s),
        alpha=alpha,
        solid_capstyle="round",
        zorder=7,
    )
    # Two small contact skids
    for ox in (-0.032, 0.028):
        ax.add_patch(
            Circle((x + ox * s * d, y - 0.028 * s), 0.011 * s, facecolor=color, alpha=alpha, zorder=7)
        )


def _draw_chamber_box(ax, x0, y0, w, h, dx=0.22, dy=0.14, lw=0.85, show_grid=True):
    """Draw isometric dual-chamber enclosure."""
    p = {
        "blf": (x0, y0),
        "brf": (x0 + w, y0),
        "trf": (x0 + w, y0 + h),
        "tlf": (x0, y0 + h),
        "blb": (x0 + dx, y0 + dy),
        "brb": (x0 + w + dx, y0 + dy),
        "trb": (x0 + w + dx, y0 + h + dy),
        "tlb": (x0 + dx, y0 + h + dy),
    }
    # Back walls subtle shading
    ax.add_patch(
        Polygon([p["blb"], p["brb"], p["trb"], p["tlb"]], facecolor="#F9F9F9", edgecolor="#77797C", lw=lw * 0.7, zorder=1)
    )
    ax.add_patch(
        Polygon([p["blf"], p["blb"], p["brb"], p["brf"]], facecolor="#F3F3F4", edgecolor="#222325", lw=lw * 0.75, zorder=1)
    )
    # Floor grid bars
    if show_grid:
        for t in np.linspace(0.06, 0.94, 15):
            ax.plot(
                [x0 + t * w, x0 + dx + t * w],
                [y0, y0 + dy],
                color="#4B4D50",
                lw=lw * 0.45,
                zorder=2,
            )
    # Divider wall with central hallway cutout
    mx_f = x0 + 0.50 * w
    mx_b = x0 + 0.50 * w + dx
    my_f = y0
    my_b = y0 + dy
    div = Polygon(
        [(mx_f, my_f), (mx_b, my_b), (mx_b, my_b + h), (mx_f, my_f + h)],
        facecolor="#FFFFFF",
        edgecolor="#222325",
        lw=lw * 0.85,
        alpha=0.82,
        zorder=4,
    )
    ax.add_patch(div)
    # Central doorway opening
    t1, t2 = 0.25, 0.70
    door_h = 0.42 * h
    door = Polygon(
        [
            (mx_f + t1 * dx, my_f + t1 * dy),
            (mx_f + t2 * dx, my_f + t2 * dy),
            (mx_f + t2 * dx, my_f + t2 * dy + door_h),
            (mx_f + t1 * dx, my_f + t1 * dy + door_h),
        ],
        facecolor="#E5E6E8",
        edgecolor="#222325",
        lw=lw * 0.75,
        zorder=5,
    )
    ax.add_patch(door)
    # Outer wireframe edges
    for a, b in [
        ("blf", "brf"), ("brf", "trf"), ("trf", "tlf"), ("tlf", "blf"),
        ("tlf", "tlb"), ("trf", "trb"), ("brf", "brb"), ("blf", "blb"),
        ("tlb", "trb"), ("trb", "brb"), ("brb", "blb"), ("blb", "tlb"),
    ]:
        ax.plot([p[a][0], p[b][0]], [p[a][1], p[b][1]], color="#1F2022", lw=lw, zorder=6)
    return p


def _draw_panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=15.0, fontweight="bold", color="#111111", va="top", ha="left")


def _draw_pie_inset(fig, rect, sizes, colors, start_angle=90):
    ax_p = fig.add_axes(rect)
    ax_p.set_aspect("equal")
    ax_p.set_xlim(-1.12, 1.12)
    ax_p.set_ylim(-1.12, 1.12)
    _clean_ax(ax_p)
    total = float(sum(sizes))
    ang = start_angle
    for val, col in zip(sizes, colors):
        d_ang = 360.0 * val / total
        ax_p.add_patch(
            Wedge((0, 0), 1.0, ang - d_ang, ang, facecolor=col, edgecolor="#FFFFFF", lw=0.65)
        )
        ang -= d_ang
    return ax_p


def _draw_mini_timeline_icon(ax, t_lim, label_text, show_runner=False, color="#222325"):
    """Compact icon row above PCA panels k and n."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    _clean_ax(ax)
    if show_runner:
        ax.text(0.50, 0.88, label_text, fontsize=7.8, ha="center", va="center", color=color)
        _draw_speaker(ax, 0.09, 0.56, scale=0.85, color=color, lw=0.6)
        for idx, alpha in enumerate((0.95, 0.55, 0.25)):
            _draw_agent(ax, 0.44 + idx * 0.16, 0.62, scale=0.82, color=color, alpha=alpha)
    else:
        ax.text(0.50, 0.86, label_text, fontsize=7.8, ha="center", va="center", color=color)
        _draw_speaker(ax, 0.26, 0.64, scale=0.85, color=color, lw=0.6)


def _draw_3d_pca_panel(fig, rect, rng, mode, colors):
    """Draw 3D-projected PCA trajectory manifold with floor shadows and arrows."""
    ax = fig.add_axes(rect)
    ax.set_xlim(-1.45, 1.55)
    ax.set_ylim(-1.45, 1.40)
    _clean_ax(ax)

    def proj(x, y, z):
        # Clean oblique isometric 3D projection
        px = 0.82 * x - 0.55 * y
        py = 0.24 * x + 0.34 * y + 0.88 * z
        return px, py

    t = np.linspace(-1.0, 1.0, 65)
    t_zero_idx = 30
    n_trials = 24

    for cls_idx, (col_main, col_sh) in enumerate(
        [(colors["blue"], colors["blue"]), (colors["peach"], colors["peach"])]
    ):
        for i in range(n_trials):
            jitter_y = rng.normal(0, 0.07)
            jitter_z = rng.normal(0, 0.06)
            jitter_x = rng.normal(0, 0.07)
            amp = rng.uniform(0.82, 1.18)

            # Project a smooth loop through state landmarks. Depth also
            # determines the foreshortened trajectory on the floor.
            paths = {
                ("cs", 0): ([.04,.31,.72,1.17,1.31,1.19,.89],[-.45,-.18,.40,.78,.59,.01,-.36],[.14,.34,.69,.57,-.11,-.72,-.95]),
                ("cs", 1): ([-.08,-.1,-.23,-.4,-.59,-.62,-.54],[-.4,.02,.62,.82,.57,.25,.04],[.13,.46,.64,.35,-.15,-.53,-.67]),
                ("run", 0): ([-.66,-.89,-1.02,-.82,-.42,-.14,.05],[.33,.65,.26,-.02,-.22,-.55,-.46],[-.64,-.15,.58,.25,-.32,-.50,.06]),
                ("run", 1): ([.63,.78,.99,1.18,.96,.57,.03],[-.23,.32,.57,.71,-.07,-.45,-.54],[.01,.53,.78,.21,-.28,-.44,.06]),
            }
            u = np.linspace(0, 1, len(t))
            def smooth(points):
                return CubicSpline(np.linspace(0,1,len(points)), points)(u)
            xp, yp, depth = map(smooth, paths[mode, cls_idx])
            xp = xp * amp + jitter_x + rng.normal(0,.016,len(t))
            yp = -.42 + (yp + .42) * amp + jitter_z + rng.normal(0,.019,len(t))
            depth = -.13 + .48 * depth + jitter_y
            x = (.34*xp + .55*depth)/.4108
            y = (.82*depth - .24*xp)/.4108
            z = (yp - depth)/.88
            t_zero_idx = 0

            # Floor shadow
            sx, sy = proj(x, y, np.full_like(z, -1.05))
            ax.plot(sx, sy, color=col_sh, lw=0.65, alpha=0.22, zorder=1)

            # Main 3D curve
            px, py = proj(x, y, z)
            ax.plot(px, py, color=col_main, lw=0.72, alpha=0.68, zorder=3)

            # t=0 cluster marker
            ax.scatter(
                [px[t_zero_idx]],
                [py[t_zero_idx]],
                s=41 if cls_idx == 0 else 38,
                color=col_main,
                edgecolors="none",
                alpha=0.88,
                zorder=5,
            )

    # Direction curved arrows
    if mode == "cs":
        arr1 = FancyArrowPatch(
            (0.28, 0.56), (0.85, 0.90),
            connectionstyle="arc3,rad=-0.28",
            arrowstyle="-|>,head_length=5,head_width=3",
            color=colors["blue"], lw=1.6, zorder=6,
        )
        arr2 = FancyArrowPatch(
            (0.95, 0.52), (0.48, 0.14),
            connectionstyle="arc3,rad=-0.18",
            arrowstyle="-|>,head_length=5,head_width=3",
            color=colors["blue"], lw=1.6, zorder=6,
        )
        arr3 = FancyArrowPatch(
            (-0.66, 0.34), (-0.54, 0.78),
            connectionstyle="arc3,rad=-0.26",
            arrowstyle="-|>,head_length=5,head_width=3",
            color=colors["peach"], lw=1.6, zorder=6,
        )
        arr4 = FancyArrowPatch(
            (-0.14, 0.52), (-0.28, 0.08),
            connectionstyle="arc3,rad=0.20",
            arrowstyle="-|>,head_length=5,head_width=3",
            color=colors["peach"], lw=1.6, zorder=6,
        )
        for a in (arr1, arr2, arr3, arr4):
            ax.add_patch(a)
    else:
        arr1 = FancyArrowPatch(
            (-1.00, 0.70), (-1.18, 0.24),
            connectionstyle="arc3,rad=0.25",
            arrowstyle="-|>,head_length=5,head_width=3",
            color=colors["blue"], lw=1.6, zorder=6,
        )
        arr2 = FancyArrowPatch(
            (-0.56, 0.12), (-0.30, 0.44),
            connectionstyle="arc3,rad=-0.22",
            arrowstyle="-|>,head_length=5,head_width=3",
            color=colors["blue"], lw=1.6, zorder=6,
        )
        arr3 = FancyArrowPatch(
            (0.24, -0.36), (0.64, -0.10),
            connectionstyle="arc3,rad=0.25",
            arrowstyle="-|>,head_length=5,head_width=3",
            color=colors["peach"], lw=1.6, zorder=6,
        )
        for a in (arr1, arr2, arr3):
            ax.add_patch(a)

    # Compact 3D axis triad (PC1, PC2, PC3) bottom-left
    ox, oy = -1.24, -1.26
    ax.plot([ox, ox + 0.34], [oy, oy - 0.11], color="#222325", lw=0.95)
    ax.plot([ox, ox + 0.24], [oy, oy + 0.22], color="#222325", lw=0.95)
    ax.plot([ox, ox], [oy, oy + 0.42], color="#222325", lw=0.95)
    ax.text(ox + 0.08, oy - 0.17, "PC1", fontsize=7.2, color="#222325", ha="center", va="top")
    ax.text(ox + 0.19, oy + 0.23, "PC2", fontsize=7.2, color="#222325", ha="left", va="center")
    ax.text(ox - 0.04, oy + 0.24, "PC3", fontsize=7.2, color="#222325", ha="right", va="center", rotation=90)

    # Legend top-right
    labels = ("S1-S", "S1-F") if mode == "cs" else ("规避切换", "非规避切换")
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["blue"], markersize=6.2, label=labels[0]),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["peach"], markersize=6.2, label=labels[1]),
    ]
    ax.legend(
        handles=handles,
        loc="upper right",
        bbox_to_anchor=(0.98, 0.99),
        frameon=False,
        fontsize=7.6,
        handletextpad=0.35,
        labelspacing=0.32,
        borderaxespad=0.1,
    )

    # Mini timeline schematic top-left
    x_tl, y_tl = -1.32, 1.05
    if mode == "cs":
        _draw_speaker(ax, x_tl + 0.24, y_tl + 0.18, scale=0.82, color="#222325", lw=0.6)
        ax.text(x_tl + 0.42, y_tl + 0.19, "S1", fontsize=7.2, color="#222325", va="center")
    else:
        _draw_speaker(ax, x_tl + 0.12, y_tl + 0.17, scale=0.72, color="#222325", lw=0.55)
        ax.text(x_tl + 0.45, y_tl + 0.23, "规避切换", fontsize=7.0, color="#222325", ha="center")
        for idx, alpha in enumerate((0.92, 0.50, 0.24)):
            _draw_agent(ax, x_tl + 0.34 + idx * 0.13, y_tl + 0.10, scale=0.65, color="#222325", alpha=alpha)
    ax.plot([x_tl, x_tl + 0.62], [y_tl, y_tl], color=colors["blue"], lw=1.0)
    ax.plot([x_tl, x_tl + 0.62], [y_tl - 0.15, y_tl - 0.15], color=colors["peach"], lw=1.0)
    ax.scatter([x_tl + 0.22], [y_tl], s=32, color=colors["blue"], zorder=6)
    ax.scatter([x_tl + 0.22], [y_tl - 0.15], s=32, color=colors["peach"], zorder=6)
    ax.text(x_tl + 0.01, y_tl - 0.28, "-2" if mode == "cs" else "-3", fontsize=6.8, ha="center", color="#222325")
    ax.text(x_tl + 0.22, y_tl - 0.28, "0", fontsize=6.8, ha="center", color="#222325")
    ax.text(x_tl + 0.60, y_tl - 0.28, "3", fontsize=6.8, ha="center", color="#222325")
    return ax


def _draw_distance_schematic(fig, rect, label_top, label_bot, colors):
    """Draw schematic comparing Euclidean distance d(t) between two state clouds."""
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    _clean_ax(ax)

    rng = np.random.default_rng(77 if "S1" in label_top else 88)
    # Top blue cluster
    ax.add_patch(Circle((0.20, 0.74), 0.16, facecolor=colors["blue_light"], alpha=0.45, edgecolor="none"))
    pts_top = rng.normal(loc=[0.20, 0.74], scale=0.055, size=(10, 2))
    ax.scatter(pts_top[:, 0], pts_top[:, 1], s=10, color=colors["blue"], zorder=4)
    ax.scatter([0.20], [0.74], s=22, color=colors["blue_dark"], zorder=5)

    # Bottom peach cluster
    ax.add_patch(Circle((0.20, 0.24), 0.16, facecolor=colors["peach_light"], alpha=0.52, edgecolor="none"))
    pts_bot = rng.normal(loc=[0.20, 0.24], scale=0.055, size=(10, 2))
    ax.scatter(pts_bot[:, 0], pts_bot[:, 1], s=10, color=colors["peach"], zorder=4)
    ax.scatter([0.20], [0.24], s=22, color=colors["peach_dark"], zorder=5)

    # Vertical arrow d(t)
    ax.annotate(
        "", xy=(0.20, 0.68), xytext=(0.20, 0.30),
        arrowprops=dict(arrowstyle="<->", color="#1E1F21", lw=1.0),
        zorder=6,
    )
    ax.text(0.08, 0.49, "$d(t)$", fontsize=8.0, color="#1E1F21", ha="center", va="center")

    # Right rounded pills
    ax.add_patch(
        FancyBboxPatch((0.46, 0.61), 0.48, 0.24, boxstyle="round,pad=0.02,rounding_size=0.05",
                       facecolor=colors["blue_light"], alpha=0.65, edgecolor="none")
    )
    ax.text(0.70, 0.73, label_top, fontsize=7.6, color="#1E1F21", ha="center", va="center")

    ax.add_patch(
        FancyBboxPatch((0.46, 0.13), 0.48, 0.24, boxstyle="round,pad=0.02,rounding_size=0.05",
                       facecolor=colors["peach_light"], alpha=0.70, edgecolor="none")
    )
    ax.text(0.70, 0.25, label_bot, fontsize=7.6, color="#1E1F21", ha="center", va="center")

    ax.annotate(
        "", xy=(0.70, 0.59), xytext=(0.70, 0.39),
        arrowprops=dict(arrowstyle="<->", color="#1E1F21", lw=1.0),
    )
    ax.text(0.62, 0.49, "$d$", fontsize=8.2, color="#1E1F21", ha="right", va="center")


def _draw_svm_schematic(fig, rect, pulse_label, label_left, label_right, colors, show_runner=False):
    """Draw linear SVM decoding pipeline schematic."""
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    _clean_ax(ax)

    # Top pulse bar
    if show_runner:
        _draw_agent(ax, 0.52, 0.90, scale=0.82, color="#222325")
        ax.text(0.45, 0.75, pulse_label, fontsize=7.2, ha="center", va="center", color="#222325")
    else:
        ax.text(0.16, 0.80, pulse_label, fontsize=7.4, ha="right", va="center", color="#222325")
    ax.plot([0.19, 0.26, 0.26, 0.70, 0.70, 0.82], [0.74, 0.74, 0.88, 0.88, 0.74, 0.74],
            color="#222325", lw=0.95)
    ax.fill_between([0.26, 0.70], 0.74, 0.88, color="#D8D9DB", zorder=1)
    # Time slice dashed line
    ax.plot([0.45, 0.45], [0.64, 0.88], color="#222325", lw=0.8, ls="--")
    ax.text(0.49, 0.65, "$t$", fontsize=7.8, color="#222325", va="center")

    # Population vector & trial dots
    ax.text(0.50, 0.56, "群体向量", fontsize=7.4, color="#222325", ha="center", va="center")
    ax.text(0.19, 0.45, "试验:", fontsize=6.8, color="#222325", ha="right", va="center")
    xs = np.linspace(0.26, 0.88, 6)
    for i, xx in enumerate(xs):
        col = colors["blue_light"] if i % 2 == 0 else colors["peach_light"]
        ec = colors["blue"] if i % 2 == 0 else colors["peach"]
        ax.add_patch(Circle((xx, 0.45), 0.048, facecolor=col, edgecolor=ec, lw=0.55))
        ax.annotate("", xy=(xx, 0.30), xytext=(xx, 0.40),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.36,head_width=0.16", color="#222325", lw=0.75))

    # Classifier box
    ax.add_patch(
        FancyBboxPatch((0.20, 0.16), 0.74, 0.13, boxstyle="round,pad=0.012,rounding_size=0.025",
                       facecolor="#EAEBEC", edgecolor="#C4C6C9", lw=0.7)
    )
    ax.text(0.57, 0.225, "线性 SVM 分类器", fontsize=7.3, color="#222325", ha="center", va="center")

    # Output class pills
    ax.add_patch(
        FancyBboxPatch((0.18, 0.01), 0.35, 0.12, boxstyle="round,pad=0.01,rounding_size=0.025",
                       facecolor=colors["blue_light"], alpha=0.70, edgecolor="none")
    )
    ax.text(0.355, 0.07, label_left, fontsize=6.8, color="#1E1F21", ha="center", va="center")

    ax.add_patch(
        FancyBboxPatch((0.60, 0.01), 0.35, 0.12, boxstyle="round,pad=0.01,rounding_size=0.025",
                       facecolor=colors["peach_light"], alpha=0.75, edgecolor="none")
    )
    ax.text(0.775, 0.07, label_right, fontsize=6.8, color="#1E1F21", ha="center", va="center")

    ax.text(0.57, -0.09, "预测状态类别", fontsize=7.1, color="#222325", ha="center", va="center")


def build_figure(out_png: Path):
    rng = np.random.default_rng(202505)
    colors, cmap_blue, cmap_peach, _ = _resolve_theme()

    # Exact aspect ratio of reference (2168 x 1595 = 1.3592)
    fig = plt.figure(figsize=(15.63, 11.82), facecolor="#FFFFFF")

    # Panel letters matching reference exact layout
    _draw_panel_label(fig, 0.008, 0.985, "a")
    _draw_panel_label(fig, 0.466, 0.985, "b")
    _draw_panel_label(fig, 0.684, 0.985, "c")
    _draw_panel_label(fig, 0.858, 0.985, "d")
    _draw_panel_label(fig, 0.008, 0.708, "e")
    _draw_panel_label(fig, 0.008, 0.542, "f")
    _draw_panel_label(fig, 0.180, 0.708, "g")
    _draw_panel_label(fig, 0.352, 0.556, "h")
    _draw_panel_label(fig, 0.494, 0.708, "i")
    _draw_panel_label(fig, 0.766, 0.708, "j")
    _draw_panel_label(fig, 0.008, 0.342, "k")
    _draw_panel_label(fig, 0.244, 0.342, "l")
    _draw_panel_label(fig, 0.244, 0.185, "m")
    _draw_panel_label(fig, 0.506, 0.342, "n")
    _draw_panel_label(fig, 0.742, 0.342, "o")
    _draw_panel_label(fig, 0.742, 0.185, "p")

    # =========================================================================
    # PANEL a: Dual-chamber setup + Success/Failure protocol timelines
    # =========================================================================
    ax_a1 = fig.add_axes([0.015, 0.742, 0.198, 0.235])
    ax_a1.set_xlim(0, 1.0)
    ax_a1.set_ylim(0, 1.0)
    _clean_ax(ax_a1)
    _draw_chamber_box(ax_a1, 0.04, 0.18, 0.58, 0.34, dx=0.28, dy=0.27, lw=0.85)
    _draw_speaker(ax_a1, 0.16, 0.44, scale=0.68, color="#222325", lw=0.65)
    _draw_speaker(ax_a1, 0.76, 0.63, scale=0.68, flip=True, color="#222325", lw=0.65)
    _draw_agent(ax_a1, 0.32, 0.27, scale=1.08, color="#1D1E20")
    ax_a1.annotate(
        "声源节点 (S1)\n10 s 引导信号",
        xy=(0.79, 0.68), xytext=(0.78, 0.87),
        fontsize=7.2, ha="center", va="center", color="#222325",
        arrowprops=dict(arrowstyle="-", lw=0.55, color="#555555"),
    )
    ax_a1.annotate(
        "中央通道\n(分隔双腔)",
        xy=(0.48, 0.32), xytext=(0.76, 0.15),
        fontsize=7.2, ha="center", va="center", color="#222325",
        arrowprops=dict(arrowstyle="-", lw=0.55, color="#555555"),
    )
    ax_a1.annotate(
        "栅格底板 (S2)\n0.4 mA 激励",
        xy=(0.24, 0.20), xytext=(0.18, 0.03),
        fontsize=7.2, ha="center", va="center", color="#222325",
        arrowprops=dict(arrowstyle="-", lw=0.55, color="#555555"),
    )

    # Panel a middle & right: Success / Failure timelines + mini chambers
    for idx, (x0, title, t_col, is_fail) in enumerate([
        (0.226, "成功响应", colors["blue"], False),
        (0.344, "延迟响应", colors["peach"], True),
    ]):
        ax_t = fig.add_axes([x0, 0.742, 0.112, 0.225])
        ax_t.set_xlim(0, 1.0)
        ax_t.set_ylim(0, 1.0)
        _clean_ax(ax_t)

        ax_t.text(0.54, 0.96, title, fontsize=7.6, color=t_col, ha="center", va="center", fontweight="bold")
        if not is_fail:
            ax_t.text(0.06, 0.82, "S1", fontsize=7.0, ha="right", va="center", color="#222325")
            ax_t.text(0.06, 0.69, "切换", fontsize=6.6, ha="right", va="center", color="#222325")
            ax_t.text(0.06, 0.56, "S2", fontsize=7.0, ha="right", va="center", color="#222325")

        # Baseline tracks
        for yy in (0.79, 0.66, 0.54):
            ax_t.plot([0.10, 0.96], [yy, yy], color="#222325", lw=0.8)

        if not is_fail:
            # CS bar 0..10s
            ax_t.add_patch(Rectangle((0.12, 0.79), 0.60, 0.08, facecolor="#C6C7CA", edgecolor="#222325", lw=0.7))
            # Shuttle pulse
            ax_t.add_patch(Rectangle((0.70, 0.66), 0.05, 0.055, facecolor=colors["blue_light"], edgecolor="#222325", lw=0.6))
            ax_t.annotate("", xy=(0.82, 0.70), xytext=(0.66, 0.74),
                        arrowprops=dict(arrowstyle="-|>,head_length=0.36,head_width=0.16",
                                        connectionstyle="arc3,rad=-0.45", lw=0.65, color="#222325"))
            # Av window bar
            ax_t.add_patch(Rectangle((0.12, 0.45), 0.60, 0.06, facecolor=colors["blue_light"], alpha=0.85, edgecolor="none"))
            ax_t.text(0.42, 0.48, "规避窗", fontsize=6.7, color="#1E1F21", ha="center", va="center")
            for xv, lbl in [(0.12, "0"), (0.34, "2"), (0.56, "4")]:
                ax_t.text(xv, 0.39, lbl, fontsize=6.6, ha="center", color="#222325")
        else:
            # CS bar extends from left to 10s
            ax_t.add_patch(Rectangle((0.10, 0.79), 0.42, 0.08, facecolor="#C6C7CA", edgecolor="#222325", lw=0.7))
            # Shuttle after US
            ax_t.add_patch(Rectangle((0.63, 0.66), 0.05, 0.055, facecolor=colors["peach_light"], edgecolor="#222325", lw=0.6))
            ax_t.annotate("", xy=(0.76, 0.70), xytext=(0.59, 0.74),
                        arrowprops=dict(arrowstyle="-|>,head_length=0.36,head_width=0.16",
                                        connectionstyle="arc3,rad=-0.45", lw=0.65, color="#222325"))
            # US pulse with bolt
            ax_t.add_patch(Rectangle((0.52, 0.54), 0.16, 0.085, facecolor=colors["peach_light"], edgecolor="#222325", lw=0.7))
            _draw_bolt(ax_t, 0.60, 0.585, scale=0.62, facecolor=colors["peach"], edgecolor="#6E3B25")
            # Nonav window
            ax_t.add_patch(Rectangle((0.10, 0.45), 0.42, 0.06, facecolor=colors["blue_light"], alpha=0.72, edgecolor="none"))
            ax_t.add_patch(Rectangle((0.52, 0.45), 0.44, 0.06, facecolor=colors["peach_light"], alpha=0.90, edgecolor="none"))
            ax_t.text(0.74, 0.48, "非规避", fontsize=6.5, color="#1E1F21", ha="center", va="center")
            for xv, lbl in [(0.14, "7"), (0.52, "10"), (0.72, "12"), (0.93, "15")]:
                ax_t.text(xv, 0.39, lbl, fontsize=6.6, ha="center", color="#222325")

        # Mini 3D chamber underneath
        _draw_chamber_box(ax_t, 0.08, 0.03, 0.68, 0.24, dx=0.19, dy=0.11, lw=0.65, show_grid=True)
        _draw_speaker(ax_t, 0.14, 0.21, scale=0.45, color="#222325", lw=0.5)
        if not is_fail:
            _draw_agent(ax_t, 0.25, 0.09, scale=0.62, color="#1D1E20", alpha=0.95)
            _draw_agent(ax_t, 0.43, 0.09, scale=0.62, color="#4A4C50", alpha=0.65)
            _draw_agent(ax_t, 0.63, 0.09, scale=0.62, color="#787A7E", alpha=0.45)
            ax_t.plot([0.12, 0.23], [0.43, 0.26], color="#777777", ls="--", lw=0.65)
            ax_t.plot([0.72, 0.63], [0.43, 0.16], color="#777777", ls="--", lw=0.65)
        else:
            _draw_bolt(ax_t, 0.31, 0.24, scale=0.92, facecolor=colors["peach"], edgecolor="#8A4B30")
            _draw_agent(ax_t, 0.26, 0.09, scale=0.62, color="#1D1E20", alpha=0.95)
            _draw_agent(ax_t, 0.46, 0.09, scale=0.62, color="#4A4C50", alpha=0.65)
            _draw_agent(ax_t, 0.66, 0.09, scale=0.62, color="#787A7E", alpha=0.45)
            ax_t.plot([0.52, 0.32], [0.43, 0.31], color="#777777", ls="--", lw=0.65)
            ax_t.plot([0.66, 0.62], [0.43, 0.16], color="#777777", ls="--", lw=0.65)

    # =========================================================================
    # PANEL b: Avoidance learning curve across 3 stages
    # =========================================================================
    ax_b = fig.add_axes([0.514, 0.778, 0.155, 0.175])
    x_b = np.arange(1, 16)
    y_b = np.array([0.14, 0.06, 0.05, 0.07, 0.08, 0.19, 0.27, 0.24, 0.35, 0.39, 0.52, 0.68, 0.59, 0.68, 0.65])
    err_b = np.array([0.035, 0.025, 0.022, 0.025, 0.028, 0.048, 0.055, 0.045, 0.055, 0.058, 0.062, 0.056, 0.052, 0.055, 0.052])
    ax_b.plot(x_b, y_b, color=colors["blue"], lw=1.25, zorder=2)
    ax_b.errorbar(
        x_b, y_b, yerr=err_b, fmt="o", ms=5.8,
        mfc=colors["blue_light"], mec=colors["blue"], mew=0.95,
        ecolor=colors["blue"], elinewidth=0.9, capsize=2.0, zorder=3,
    )
    ax_b.axvline(5.5, color="#333333", ls="--", lw=0.85, dashes=(5, 4))
    ax_b.axvline(10.5, color="#333333", ls="--", lw=0.85, dashes=(5, 4))
    ax_b.set_xlim(0.4, 15.6)
    ax_b.set_ylim(0.0, 1.0)
    ax_b.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_b.set_xticks([3, 8, 13])
    ax_b.set_xticklabels(["阶段 1", "阶段 2", "阶段 3"], fontsize=7.6)
    ax_b.set_ylabel("规避概率", fontsize=8.0, labelpad=4)
    ax_b.tick_params(axis="y", labelsize=7.4, length=3)
    ax_b.tick_params(axis="x", length=0, pad=5)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.75)
    ax_b.spines["bottom"].set_linewidth(0.75)

    # =========================================================================
    # PANEL c: Optical intervention schematic & stage timeline
    # =========================================================================
    ax_c = fig.add_axes([0.678, 0.742, 0.172, 0.232])
    ax_c.set_xlim(0, 1.0)
    ax_c.set_ylim(0, 1.0)
    _clean_ax(ax_c)

    # Abstract dual-channel control header (domain-desensitized)
    _draw_agent(ax_c, 0.22, 0.88, scale=0.68, color="#1D1E20")
    ax_c.text(0.40, 0.88, "模块 A", fontsize=7.6, color="#222325", va="center", fontweight="bold")
    ax_c.text(0.32, 0.78, "通道-B 调控", fontsize=7.3, color=colors["olive"], ha="center", va="center", fontweight="bold")

    # 535 nm pill
    ax_c.add_patch(
        FancyBboxPatch((0.02, 0.57), 0.25, 0.11, boxstyle="round,pad=0.01,rounding_size=0.02",
                       facecolor=colors["olive_light"], edgecolor="none")
    )
    ax_c.text(0.145, 0.625, "535 nm", fontsize=7.0, color="#2B3318", ha="center", va="center")

    # Abstract symmetrical dual-core contour (not anatomical brain)
    t_ang = np.linspace(0, 2 * np.pi, 100)
    cx_core, cy_core = 0.34, 0.39
    rx = np.cos(t_ang) * 0.22 * (1.0 + 0.12 * np.cos(2 * t_ang))
    ry = np.sin(t_ang) * 0.18 * (1.0 - 0.18 * np.sin(t_ang))
    ax_c.fill(cx_core + rx, cy_core + ry, facecolor="#FAF8F0", edgecolor="#222325", lw=0.95, zorder=2)
    # Inner symmetrical rings/lobes
    for sx in (-1, 1):
        ax_c.add_patch(Ellipse((cx_core + sx * 0.085, cy_core + 0.06), 0.11, 0.17, angle=sx * 18,
                               facecolor="#F0EEE3", edgecolor="#444444", lw=0.65, zorder=3))
        ax_c.add_patch(Ellipse((cx_core + sx * 0.09, cy_core - 0.08), 0.075, 0.10,
                               facecolor="#ECEAE0", edgecolor="#555555", lw=0.55, zorder=3))
    ax_c.plot([cx_core, cx_core], [cy_core - 0.18, cy_core + 0.16], color="#333333", lw=0.7, zorder=4)
    # Dual optical fibers descending
    for fx in (cx_core - 0.022, cx_core + 0.022):
        ax_c.plot([fx, fx], [0.40, 0.68], color="#222325", lw=1.8, zorder=5)
        ax_c.plot([fx, fx], [0.40, 0.68], color="#DCE6C8", lw=0.8, zorder=6)
    # Laser cones
    for fx in (cx_core - 0.022, cx_core + 0.022):
        ax_c.add_patch(
            Polygon([(fx, 0.40), (fx - 0.024, 0.30), (fx + 0.024, 0.30)],
                    facecolor=colors["olive"], alpha=0.78, edgecolor="none", zorder=5)
        )
    # Incoming green line from 535 nm pill
    ax_c.plot([0.27, cx_core - 0.022], [0.625, 0.66], color=colors["olive"], lw=1.0, zorder=4)
    ax_c.plot([0.27, cx_core + 0.022], [0.625, 0.68], color=colors["olive"], lw=1.0, zorder=4)

    # Right protocol vertical timeline
    ax_c.text(0.75, 0.94, "阶段", fontsize=7.6, ha="center", va="center", color="#222325")
    nodes = [
        (0.81, "<0", "预训", "#E5E6E8"),
        (0.65, "1", "前测", colors["olive_light"]),
        (0.49, "2", "测试", colors["olive"]),
        (0.33, "3", "后测", colors["olive_light"]),
    ]
    ax_c.plot([0.75, 0.75], [0.33, 0.81], color="#222325", lw=0.95, zorder=1)
    for yy, code, lbl, fcol in nodes:
        ax_c.add_patch(Circle((0.75, yy), 0.062, facecolor=fcol, edgecolor="#222325", lw=0.85, zorder=3))
        ax_c.text(0.75, yy, code, fontsize=6.6, ha="center", va="center", color="#111111", zorder=4)
        ax_c.text(0.84, yy, lbl, fontsize=7.2, ha="left", va="center", color="#222325")

    # Bottom timing pulses
    ax_c.text(0.66, 0.145, "S1", fontsize=7.0, ha="right", va="center", color="#222325")
    ax_c.plot([0.69, 0.96], [0.115, 0.115], color="#222325", lw=0.8)
    ax_c.add_patch(Rectangle((0.74, 0.115), 0.17, 0.065, facecolor="#CCCCCC", edgecolor="#222325", lw=0.75))

    ax_c.text(0.66, 0.045, "光控", fontsize=7.0, ha="right", va="center", color="#222325")
    ax_c.plot([0.69, 0.96], [0.015, 0.015], color="#222325", lw=0.8)
    ax_c.add_patch(
        Polygon([(0.71, 0.015), (0.71, 0.08), (0.93, 0.08), (0.955, 0.015)],
                facecolor=colors["olive"], alpha=0.80, edgecolor="#222325", lw=0.75)
    )

    # =========================================================================
    # PANEL d: Paired comparison (Control vs Modulation)
    # =========================================================================
    ax_d = fig.add_axes([0.896, 0.778, 0.088, 0.175])
    ax_d.axvspan(1.60, 2.40, color=colors["olive_bg"], alpha=0.85, zorder=0)

    ctrl_pts = np.array([
        [0.44, 0.42, 0.50], [0.56, 0.58, 0.68], [0.64, 0.70, 0.76],
        [0.52, 0.56, 0.62], [0.76, 0.78, 0.85], [0.62, 0.68, 0.74], [0.48, 0.56, 0.64],
    ])
    mod_pts = np.array([
        [0.52, 0.18, 0.48], [0.60, 0.30, 0.62], [0.56, 0.24, 0.54],
        [0.42, 0.32, 0.46], [0.64, 0.42, 0.68], [0.58, 0.36, 0.44], [0.62, 0.28, 0.52],
    ])
    xs_d = np.array([1, 2, 3])
    for row in ctrl_pts:
        ax_d.plot(xs_d, row, color=colors["gray"], lw=0.65, alpha=0.55, zorder=1)
    for row in mod_pts:
        ax_d.plot(xs_d, row, color=colors["olive"], lw=0.65, alpha=0.60, zorder=1)

    c_mean, c_sem = ctrl_pts.mean(axis=0), ctrl_pts.std(axis=0) / np.sqrt(len(ctrl_pts))
    m_mean, m_sem = mod_pts.mean(axis=0), mod_pts.std(axis=0) / np.sqrt(len(mod_pts))
    ax_d.plot(xs_d, c_mean, color=colors["gray"], lw=1.4, zorder=3)
    ax_d.errorbar(xs_d, c_mean, yerr=c_sem, fmt="o", ms=7.2, color=colors["gray"],
                  ecolor=colors["gray"], elinewidth=1.0, capsize=0, zorder=4)
    ax_d.plot(xs_d, m_mean, color=colors["olive"], lw=1.4, zorder=3)
    ax_d.errorbar(xs_d, m_mean, yerr=m_sem, fmt="o", ms=7.2, color=colors["olive"],
                  ecolor=colors["olive"], elinewidth=1.0, capsize=0, zorder=4)

    ax_d.text(2.0, 0.08, "$P = 0.0068$", fontsize=7.2, ha="center", va="center", color="#222325")
    ax_d.set_xlim(0.55, 3.45)
    ax_d.set_ylim(0.0, 1.0)
    ax_d.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_d.set_xticks([1, 2, 3])
    ax_d.set_xticklabels(["前测", "测试", "后测"], fontsize=7.4)
    ax_d.set_ylabel("规避概率", fontsize=8.0, labelpad=3)
    ax_d.tick_params(axis="y", labelsize=7.2, length=3)
    ax_d.tick_params(axis="x", length=0, pad=5)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.75)
    ax_d.spines["bottom"].set_linewidth(0.75)
    leg_d = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["gray"], markersize=6.0, label="对照"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["olive"], markersize=6.0, label="调控"),
    ]
    ax_d.legend(handles=leg_d, loc="upper center", bbox_to_anchor=(0.48, 1.15),
                ncol=2, frameon=False, fontsize=7.2, handletextpad=0.25, columnspacing=0.9)

    # =========================================================================
    # PANEL e: Coaxial optical imaging rig + synthetic dark-field micrograph
    # =========================================================================
    ax_e_rig = fig.add_axes([0.015, 0.566, 0.082, 0.132])
    ax_e_rig.set_xlim(0, 1.0)
    ax_e_rig.set_ylim(0, 1.0)
    _clean_ax(ax_e_rig)
    ax_e_rig.text(0.62, 0.94, "模块 A", fontsize=7.5, ha="center", va="center", color="#222325", fontweight="bold")
    ax_e_rig.text(0.58, 0.80, "通道-B 监测", fontsize=7.0, ha="center", va="center", color=colors["olive"], fontweight="bold")
    # Abstract cylindrical sensor target (desensitized)
    ax_e_rig.add_patch(Ellipse((0.52, 0.25), 0.72, 0.38, angle=14, facecolor="#DCC6B9", edgecolor="none", alpha=0.88))
    ax_e_rig.add_patch(Ellipse((0.68, 0.20), 0.34, 0.24, angle=-10, facecolor="#CBB0A0", edgecolor="none", alpha=0.75))
    ax_e_rig.add_patch(Circle((0.62, 0.26), 0.055, facecolor="#555555", edgecolor="#222325", lw=0.6))
    # Microscope turret & probe
    ax_e_rig.add_patch(Rectangle((0.36, 0.43), 0.13, 0.27, facecolor="#242528", edgecolor="#111111", lw=0.6))
    ax_e_rig.add_patch(Rectangle((0.32, 0.58), 0.21, 0.12, facecolor="#36383C", edgecolor="#111111", lw=0.6))
    ax_e_rig.add_patch(Rectangle((0.25, 0.53), 0.09, 0.06, facecolor="#242528", edgecolor="#111111", lw=0.6))
    ax_e_rig.plot([0.425, 0.425], [0.28, 0.43], color="#4D8FC2", lw=2.2, zorder=5)
    ax_e_rig.plot([0.425, 0.425], [0.28, 0.43], color="#A8D1F0", lw=0.8, zorder=6)

    # Synthetic dark-field micrograph
    ax_e_img = fig.add_axes([0.096, 0.562, 0.078, 0.118])
    H, W = 120, 116
    yy, xx = np.mgrid[0:H, 0:W]
    img = 0.16 + 0.18 * np.exp(-((xx - 56) ** 2 + (yy - 60) ** 2) / (2 * 44.0 ** 2))
    # Curved inner shadow mimicking dark-field optical cavity
    img += 0.28 * np.exp(-((xx - 26) ** 2 + (yy - 42) ** 2) / (2 * 15.0 ** 2))
    img -= 0.08 * np.exp(-((xx - 78) ** 2 + (yy - 70) ** 2) / (2 * 22.0 ** 2))
    img += rng.normal(0, 0.025, size=(H, W))
    img = gaussian_filter(img, 1.4)
    # Bright emitter dots inside probe ROI
    for _ in range(34):
        ex = rng.uniform(22, 39)
        ey = rng.uniform(18, 86)
        img += rng.uniform(0.18, 0.48) * np.exp(-((xx - ex) ** 2 + (yy - ey) ** 2) / (2 * rng.uniform(1.6, 3.0) ** 2))
    img = np.clip(img, 0, 1)
    ax_e_img.imshow(img, cmap="gray", vmin=0.05, vmax=0.92, aspect="auto")
    ax_e_img.add_patch(Rectangle((16, 12), 18, 76, fill=False, edgecolor="#FFFFFF", ls="--", lw=0.9))
    ax_e_img.annotate(
        "成像\n探针",
        xy=(35, 50), xytext=(55, 42),
        fontsize=6.2, color="#FFFFFF", ha="left", va="center",
        arrowprops=dict(arrowstyle="-|>,head_length=0.36,head_width=0.16", color="#FFFFFF", lw=0.7),
    )
    # Scale bar
    ax_e_img.plot([8, 28], [112, 112], color="#FFFFFF", lw=1.8)
    _clean_ax(ax_e_img)

    # Inset zoomed emitter cluster bottom-right
    ax_e_in = fig.add_axes([0.132, 0.568, 0.036, 0.048])
    H2, W2 = 48, 48
    y2, x2 = np.mgrid[0:H2, 0:W2]
    fov = 0.25 + rng.normal(0, 0.03, size=(H2, W2))
    for _ in range(22):
        fx = rng.uniform(4, 44)
        fy = rng.uniform(4, 44)
        fov += rng.uniform(0.28, 0.65) * np.exp(-((x2 - fx) ** 2 + (y2 - fy) ** 2) / (2 * rng.uniform(1.5, 2.8) ** 2))
    fov = gaussian_filter(np.clip(fov, 0, 1), 0.7)
    ax_e_in.imshow(fov, cmap="gray", vmin=0.1, vmax=1.0)
    for sp in ax_e_in.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#FFFFFF")
        sp.set_linewidth(0.75)
    ax_e_in.set_xticks([])
    ax_e_in.set_yticks([])

    # =========================================================================
    # PANEL f: Stacked sparse multi-channel transient traces
    # =========================================================================
    ax_f = fig.add_axes([0.022, 0.398, 0.150, 0.140])
    t_f = np.linspace(0, 60, 720)
    for k in range(10):
        base = np.full_like(t_f, k * 1.15)
        sig = np.zeros_like(t_f)
        n_ev = rng.integers(14, 36)
        for _ in range(n_ev):
            t0 = rng.uniform(0.5, 58.0)
            amp = rng.uniform(0.32, 0.95)
            tau = rng.uniform(0.16, 0.55)
            msk = t_f >= t0
            sig[msk] += amp * np.exp(-(t_f[msk] - t0) / tau) * (1.0 - np.exp(-(t_f[msk] - t0) / 0.035))
        sig += rng.normal(0, 0.028, size=t_f.shape)
        ax_f.plot(t_f, base + sig, color="#1F2022", lw=0.45)

    ax_f.set_xlim(-1.2, 60.8)
    ax_f.set_ylim(-0.6, 11.8)
    # L-shaped scale bar
    ax_f.plot([-0.6, -0.6], [-0.45, 1.35], color="#1F2022", lw=1.15)
    ax_f.text(-1.8, 0.45, r"$6\sigma$", fontsize=7.0, ha="right", va="center", rotation=90)
    ax_f.plot([-0.6, 10.5], [-0.45, -0.45], color="#1F2022", lw=1.15)
    ax_f.text(5.0, -0.95, "1 分钟", fontsize=7.0, ha="center", va="top")
    _clean_ax(ax_f)

    # =========================================================================
    # PANEL g: S1-modulated heatmap, colorbar, pie summary & average traces
    # =========================================================================
    fig.text(0.285, 0.696, "S1 信号调控", fontsize=8.4, ha="center", va="center", color="#222325")
    t_g = np.linspace(-2, 3, 120)
    n_cells_g = 400
    hm_g = rng.normal(0, 0.12, size=(n_cells_g, len(t_g)))
    post = t_g >= 0
    # Top ~145 activated, middle ~185 flat, bottom ~70 inhibited
    for r in range(145):
        amp = np.interp(r, [0, 144], [1.48, 0.22])
        delay = rng.uniform(0.05, 0.45)
        tau = rng.uniform(1.0, 3.2)
        wave = np.where(t_g > delay, amp * (1.0 - np.exp(-(t_g - delay) / 0.22)) * np.exp(-(t_g - delay) / tau), 0.0)
        hm_g[r] += wave
    for r in range(145, 330):
        hm_g[r] += rng.normal(0, 0.08, size=len(t_g))
    for r in range(330, 400):
        amp = np.interp(r, [330, 399], [-0.14, -0.62])
        delay = rng.uniform(0.0, 0.35)
        wave = np.where(t_g > delay, amp * (1.0 - np.exp(-(t_g - delay) / 0.25)), 0.0)
        hm_g[r] += wave
    hm_g += rng.normal(0, 0.075, (400, 1))
    hm_g = gaussian_filter(hm_g, sigma=(0.25, 1.05))

    ax_g = fig.add_axes([0.232, 0.398, 0.106, 0.270])
    im_g = ax_g.imshow(hm_g, aspect="auto", cmap=cmap_blue, vmin=-0.5, vmax=1.5,
                       extent=[-2, 3, n_cells_g, 0], interpolation="nearest")
    ax_g.axvline(0, color="#1F2022", ls=":", lw=1.0)
    ax_g.set_xticks([-2, -1, 0, 1, 2, 3])
    ax_g.set_yticks([])
    ax_g.set_ylabel("400 通道", fontsize=7.6, labelpad=3)
    ax_g.set_xlabel("相对 S1 起始 (s)", fontsize=7.6, labelpad=3)
    ax_g.tick_params(axis="x", labelsize=7.0, length=2.5, pad=2)
    for sp in ("top", "right"):
        ax_g.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_g.spines[sp].set_linewidth(0.7)

    # Stimulus gradient bar above heatmap g
    ax_g_top = fig.add_axes([0.232, 0.672, 0.106, 0.018])
    ax_g_top.set_xlim(-2, 3)
    ax_g_top.set_ylim(0, 1)
    _clean_ax(ax_g_top)
    grad = np.linspace(0.55, 0.05, 80)[None, :]
    ax_g_top.imshow(grad, cmap="Greys", vmin=0, vmax=1, extent=[0, 3, 0.15, 0.85], aspect="auto")
    _draw_speaker(ax_g_top, 0.18, 0.50, scale=4.2, color="#222325", lw=0.6)

    # Colorbar left of g
    ax_cb_g = fig.add_axes([0.194, 0.398, 0.011, 0.175])
    cb_g = plt.colorbar(im_g, cax=ax_cb_g)
    cb_g.set_ticks([-0.5, 0.0, 1.5])
    cb_g.set_ticklabels(["-0.5", "0", ">1.5"])
    cb_g.ax.tick_params(labelsize=6.8, length=2, pad=2)
    cb_g.ax.yaxis.set_ticks_position("right")
    ax_cb_g.set_ylabel(r"响应幅值 ($\sigma$)", fontsize=7.2, labelpad=3)
    ax_cb_g.yaxis.set_label_position("left")

    # Panel g right average traces + pie
    ax_gt = fig.add_axes([0.360, 0.578, 0.122, 0.095])
    ax_gt.axvspan(0, 3, color="#EBEBEB", alpha=0.85, zorder=0)
    act_g = np.where(t_g > 0, 0.92 * (1 - np.exp(-t_g / 0.35)) * np.exp(-t_g / 2.2), 0.0)
    inh_g = np.where(t_g > 0, -0.34 * (1 - np.exp(-t_g / 0.35)) * np.exp(-t_g / 5.0), 0.0)
    nr_g = np.where(t_g > 0, 0.05 * np.sin(t_g * 1.1) * np.exp(-t_g / 2.5), 0.0)
    for y_tr, se_tr, col in [
        (act_g, 0.08, colors["blue"]),
        (inh_g, 0.05, colors["dark"]),
        (nr_g, 0.03, colors["gray"]),
    ]:
        ax_gt.fill_between(t_g, y_tr - se_tr, y_tr + se_tr, color=col, alpha=0.18, lw=0)
        ax_gt.plot(t_g, y_tr, color=col, lw=1.05)
    ax_gt.plot([0.12, 0.12], [0.16, 0.66], color="#222325", lw=1.0)
    ax_gt.text(-0.08, 0.41, r"$0.5\sigma$", fontsize=6.6, ha="right", va="center", rotation=90)
    ax_gt.set_xlim(-2, 3)
    ax_gt.set_ylim(-0.55, 1.05)
    ax_gt.set_xticks([-2, -1, 0, 1, 2, 3])
    ax_gt.set_yticks([])
    ax_gt.tick_params(axis="x", labelsize=6.8, length=2, pad=2)
    for sp in ("top", "right", "left"):
        ax_gt.spines[sp].set_visible(False)
    ax_gt.spines["bottom"].set_linewidth(0.7)
    leg_g = [
        Line2D([0], [0], color=colors["blue"], lw=1.4, label="激活"),
        Line2D([0], [0], color=colors["dark"], lw=1.4, label="抑制"),
        Line2D([0], [0], color=colors["gray"], lw=1.4, label="无响应"),
    ]
    ax_gt.legend(handles=leg_g, loc="lower left", bbox_to_anchor=(0.06, 0.90),
                 frameon=False, fontsize=6.8, handlelength=0.8, labelspacing=0.18, handletextpad=0.35)
    _draw_pie_inset(fig, [0.345, 0.612, 0.042, 0.056], [42, 16, 42], [colors["blue"], colors["dark"], colors["gray"]])

    # =========================================================================
    # PANEL h: 2x2 Success-modulated traces
    # =========================================================================
    fig.text(0.422, 0.548, "成功状态调控", fontsize=7.6, ha="center", va="center", color="#222325")
    leg_h = [
        Line2D([0], [0], color=colors["blue"], lw=1.4, label="成功"),
        Line2D([0], [0], color=colors["peach"], lw=1.4, label="失败"),
    ]
    fig.legend(handles=leg_h, loc="center", bbox_to_anchor=(0.422, 0.531),
               ncol=2, frameon=False, fontsize=6.8, handlelength=0.9, columnspacing=1.0, handletextpad=0.35)

    specs_h = [
        (0.368, 0.456, "成功 > 失败", True,
         np.where(t_g > 0, 0.85 * (1 - np.exp(-t_g / 0.3)) * np.exp(-t_g / 2.2), 0.0),
         np.where(t_g > 0, 0.16 * (1 - np.exp(-t_g / 0.4)) * np.exp(-t_g / 2.5), 0.0),
         r"$0.5\sigma$"),
        (0.426, 0.456, "失败 > 成功", True,
         np.where(t_g > 0, 0.25 * (1 - np.exp(-t_g / 0.35)) * np.exp(-t_g / 3.0), 0.0),
         np.where(t_g > 0, 0.72 * (1 - np.exp(-t_g / 0.35)) * np.exp(-t_g / 2.0), 0.0),
         ""),
        (0.368, 0.398, "", False,
         np.where(t_g > 0, -0.35 * (1 - np.exp(-t_g / 0.35)), 0.0),
         np.where(t_g > 0, -0.02 * (1 - np.exp(-t_g / 0.3)), 0.0),
         r"$0.2\sigma$"),
        (0.426, 0.398, "", False,
         np.where(t_g > 0, -0.10 * (1 - np.exp(-t_g / 0.35)), 0.0),
         np.where(t_g > 0, -0.28 * (1 - np.exp(-t_g / 0.35)), 0.0),
         ""),
    ]
    for (xh, yh, sub_title, is_top, y_s, y_f, scale_lbl) in specs_h:
        ax_h = fig.add_axes([xh, yh, 0.054, 0.052])
        ax_h.axvspan(0, 3, color="#EBEBEB", alpha=0.85, zorder=0)
        ax_h.fill_between(t_g, y_s - 0.09, y_s + 0.09, color=colors["blue"], alpha=0.20, lw=0)
        ax_h.plot(t_g, y_s, color=colors["blue"], lw=1.0)
        ax_h.fill_between(t_g, y_f - 0.09, y_f + 0.09, color=colors["peach"], alpha=0.24, lw=0)
        ax_h.plot(t_g, y_f, color=colors["peach"], lw=1.0)
        ax_h.set_xlim(-2, 3)
        ax_h.set_ylim((-0.25, 1.05) if is_top else (-0.52, 0.16))
        ax_h.set_yticks([])
        if is_top:
            ax_h.set_xticks([])
            ax_h.set_title(sub_title, fontsize=6.6, pad=2.5, color="#222325")
        else:
            ax_h.set_xticks([-2, 0, 2])
            ax_h.tick_params(axis="x", labelsize=6.5, length=2, pad=2)
        if scale_lbl:
            ax_h.set_ylabel("激活" if is_top else "抑制", fontsize=6.8, labelpad=9)
            bar_y = (0.28, 0.78) if is_top else (-0.36, -0.10)
            ax_h.plot([-0.25, -0.25], bar_y, color="#222325", lw=0.9)
            ax_h.text(-0.55, sum(bar_y) * 0.5, scale_lbl, fontsize=5.8, ha="right", va="center", rotation=90)
        for sp in ("top", "right", "left"):
            ax_h.spines[sp].set_visible(False)
        ax_h.spines["bottom"].set_linewidth(0.65)
    fig.text(0.422, 0.365, "相对 S1 起始 (s)", fontsize=7.2, ha="center", va="center", color="#222325")

    # =========================================================================
    # PANEL i: Av-run modulated heatmap (diagonal wave) + 2 right summaries
    # =========================================================================
    fig.text(0.574, 0.696, "规避切换调控", fontsize=8.4, ha="center", va="center", color="#222325")
    t_i = np.linspace(-3, 3, 140)
    n_cells_i = 400
    hm_i = rng.normal(0, 0.12, size=(n_cells_i, len(t_i)))
    for r in range(n_cells_i):
        t_peak = np.interp(r, [0, 399], [-2.5, 2.3]) + rng.normal(0, 0.18)
        amp = rng.uniform(0.42, 1.38)
        width = rng.uniform(0.25, 0.65)
        hm_i[r] += amp * np.exp(-0.5 * ((t_i - t_peak) / width) ** 2)
        if r % 9 == 0:
            hm_i[r] = -rng.uniform(0.22, 0.52) + rng.normal(0, 0.08, size=len(t_i))
    hm_i = gaussian_filter(hm_i, sigma=(0.15, 1.15))

    ax_i = fig.add_axes([0.514, 0.398, 0.114, 0.270])
    ax_i.imshow(hm_i, aspect="auto", cmap=cmap_blue, vmin=-0.5, vmax=1.5,
                extent=[-3, 3, n_cells_i, 0], interpolation="nearest")
    ax_i.axvline(0, color="#1F2022", ls=":", lw=1.0)
    ax_i.set_xticks([-3, -2, -1, 0, 1, 2, 3])
    ax_i.set_yticks([])
    ax_i.set_xlabel("相对切换时刻 (s)", fontsize=7.6, labelpad=3)
    ax_i.tick_params(axis="x", labelsize=7.0, length=2.5, pad=2)
    for sp in ("top", "right"):
        ax_i.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_i.spines[sp].set_linewidth(0.7)

    # Top icon above i
    ax_i_top = fig.add_axes([0.514, 0.672, 0.114, 0.018])
    ax_i_top.set_xlim(0, 1)
    ax_i_top.set_ylim(0, 1)
    _clean_ax(ax_i_top)
    _draw_speaker(ax_i_top, 0.05, 0.50, scale=0.80, color="#222325", lw=0.55)
    ax_i_top.add_patch(Rectangle((0.10, 0.25), 0.36, 0.50, facecolor="#D6D7DA", edgecolor="none"))
    for idx, alpha in enumerate((0.92, 0.52, 0.24)):
        _draw_agent(ax_i_top, 0.54 + idx * 0.15, 0.50, scale=1.02, color="#222325", alpha=alpha)

    # Right upper & lower summaries for panel i
    for (yi, title_i, pie_s, is_ant) in [
        (0.552, "切换前 (预判型)", [25, 21, 54], True),
        (0.398, "切换时 (起始型)", [27, 17, 56], False),
    ]:
        ax_is = fig.add_axes([0.654, yi, 0.098, 0.096])
        ax_is.axvspan(-3, 0, color="#EBEBEB", alpha=0.88, zorder=0)
        if is_ant:
            ya = 0.64 * np.exp(-0.5 * ((t_i + 0.55) / 0.85) ** 2)
            yi_tr = -0.26 * np.exp(-0.5 * ((t_i + 1.1) / 1.1) ** 2) + 0.08 * np.exp(-0.5 * ((t_i - 1.2) / 1.0) ** 2)
            yn = 0.06 * np.exp(-0.5 * ((t_i + 0.5) / 1.0) ** 2)
        else:
            ya = 0.78 * np.exp(-0.5 * ((t_i - 0.65) / 1.15) ** 2)
            yi_tr = -0.34 * np.exp(-0.5 * ((t_i - 0.65) / 1.1) ** 2)
            yn = 0.07 * np.exp(-0.5 * ((t_i - 0.35) / 1.0) ** 2)
        for y_tr, col in [(ya, colors["blue"]), (yi_tr, colors["dark"]), (yn, colors["gray"])]:
            ax_is.fill_between(t_i, y_tr - 0.07, y_tr + 0.07, color=col, alpha=0.18, lw=0)
            ax_is.plot(t_i, y_tr, color=col, lw=1.05)
        ax_is.plot([-3.0, -3.0], [-0.08, 0.42], color="#222325", lw=1.0)
        ax_is.text(-3.25, 0.17, r"$0.5\sigma$", fontsize=6.5, ha="right", va="center", rotation=90)
        ax_is.set_xlim(-3, 3)
        ax_is.set_ylim(-0.46, 0.96)
        ax_is.set_xticks([-3, -2, -1, 0, 1, 2, 3])
        ax_is.set_yticks([])
        ax_is.tick_params(axis="x", labelsize=6.6, length=2, pad=2)
        if not is_ant:
            ax_is.set_xlabel("相对切换时刻 (s)", fontsize=7.2, labelpad=2)
        for sp in ("top", "right", "left"):
            ax_is.spines[sp].set_visible(False)
        ax_is.spines["bottom"].set_linewidth(0.7)
        ax_is.set_title(title_i, fontsize=7.2, pad=10, color="#222325")
        _draw_pie_inset(fig, [0.656, yi + 0.044, 0.036, 0.048], pie_s,
                        [colors["blue"], colors["dark"], colors["gray"]])

    # =========================================================================
    # PANEL j: Shock/S2 modulated heatmap (peach) + pie + traces + colorbar
    # =========================================================================
    fig.text(0.835, 0.696, "激励 S2 调控", fontsize=8.4, ha="center", va="center", color="#222325")
    t_j = np.linspace(-2, 3, 120)
    n_cells_j = 400
    hm_j = rng.normal(0, 0.12, size=(n_cells_j, len(t_j)))
    for r in range(185):
        amp = np.interp(r, [0, 184], [1.46, 0.24])
        delay = rng.uniform(0.0, 0.25)
        tau = rng.uniform(0.9, 2.8)
        hm_j[r] += np.where(t_j > delay, amp * (1 - np.exp(-(t_j - delay) / 0.18)) * np.exp(-(t_j - delay) / tau), 0.0)
    for r in range(185, 330):
        hm_j[r] += rng.normal(0, 0.09, size=len(t_j))
    for r in range(330, 400):
        amp = np.interp(r, [330, 399], [-0.15, -0.60])
        hm_j[r] += np.where(t_j > 0.05, amp * (1 - np.exp(-(t_j - 0.05) / 0.25)), 0.0)
    hm_j += rng.normal(0, 0.075, (400, 1))
    hm_j = gaussian_filter(hm_j, sigma=(0.25, 1.05))

    ax_j = fig.add_axes([0.778, 0.398, 0.114, 0.270])
    im_j = ax_j.imshow(hm_j, aspect="auto", cmap=cmap_peach, vmin=-0.5, vmax=1.5,
                       extent=[-2, 3, n_cells_j, 0], interpolation="nearest")
    ax_j.axvline(0, color="#1F2022", ls=":", lw=1.0)
    ax_j.set_xticks([-2, -1, 0, 1, 2, 3])
    ax_j.set_yticks([])
    ax_j.set_xlabel("相对激励起始 (s)", fontsize=7.6, labelpad=3)
    ax_j.tick_params(axis="x", labelsize=7.0, length=2.5, pad=2)
    for sp in ("top", "right"):
        ax_j.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_j.spines[sp].set_linewidth(0.7)

    # Top icon above j
    ax_j_top = fig.add_axes([0.778, 0.672, 0.114, 0.018])
    ax_j_top.set_xlim(0, 1)
    ax_j_top.set_ylim(0, 1)
    _clean_ax(ax_j_top)
    _draw_agent(ax_j_top, 0.14, 0.48, scale=1.05, color="#1D1E20")
    _draw_bolt(ax_j_top, 0.41, 0.50, scale=6.2, facecolor=colors["peach"], edgecolor="#8A4B30", lw=0.5)

    # Right summary traces + pie for j
    ax_jt = fig.add_axes([0.902, 0.532, 0.082, 0.105])
    ax_jt.axvspan(-2, 0, color="#EBEBEB", alpha=0.88, zorder=0)
    act_j = np.where(t_j > 0, 1.48 * (1 - np.exp(-t_j / 0.22)) * np.exp(-t_j / 1.5), 0.0)
    inh_j = np.where(t_j > 0, -0.35 * (1 - np.exp(-t_j / 0.28)) * np.exp(-t_j / 4.2), 0.0)
    nr_j = np.where(t_j > 0, 0.12 * (1 - np.exp(-t_j / 0.25)) * np.exp(-t_j / 2.0), 0.0)
    for y_tr, col in [(act_j, colors["peach"]), (inh_j, colors["dark"]), (nr_j, colors["gray"])]:
        ax_jt.fill_between(t_j, y_tr - 0.07, y_tr + 0.07, color=col, alpha=0.20, lw=0)
        ax_jt.plot(t_j, y_tr, color=col, lw=1.05)
    ax_jt.plot([-0.22, -0.22], [0.22, 0.72], color="#222325", lw=1.0)
    ax_jt.set_xlim(-2, 3)
    ax_jt.set_ylim(-0.48, 1.58)
    ax_jt.set_xticks([-2, -1, 0, 1, 2, 3])
    ax_jt.set_yticks([])
    ax_jt.tick_params(axis="x", labelsize=6.5, length=2, pad=2)
    ax_jt.set_xlabel("相对激励起始 (s)", fontsize=7.0, labelpad=2)
    for sp in ("top", "right", "left"):
        ax_jt.spines[sp].set_visible(False)
    ax_jt.spines["bottom"].set_linewidth(0.7)
    leg_j = [
        Line2D([0], [0], color=colors["peach"], lw=1.4, label="激活"),
        Line2D([0], [0], color=colors["dark"], lw=1.4, label="抑制"),
        Line2D([0], [0], color=colors["gray"], lw=1.4, label="无响应"),
    ]
    ax_jt.legend(handles=leg_j, loc="lower left", bbox_to_anchor=(-0.06, 0.96),
                 frameon=False, fontsize=6.7, handlelength=0.8, labelspacing=0.18, handletextpad=0.35)
    _draw_pie_inset(fig, [0.946, 0.585, 0.036, 0.048], [46, 15, 39],
                    [colors["peach"], colors["dark"], colors["gray"]])

    # Colorbar lower right of j
    ax_cb_j = fig.add_axes([0.913, 0.398, 0.011, 0.095])
    cb_j = plt.colorbar(im_j, cax=ax_cb_j)
    cb_j.set_ticks([-0.5, 0.0, 1.5])
    cb_j.set_ticklabels(["-0.5", "0", ">1.5"])
    cb_j.ax.tick_params(labelsize=6.6, length=2, pad=2)
    cb_j.ax.yaxis.set_ticks_position("left")
    ax_cb_j.set_ylabel(r"响应幅值 ($\sigma$)", fontsize=7.0, labelpad=3)
    ax_cb_j.yaxis.set_label_position("right")

    # =========================================================================
    # PANEL k: 3D PCA trajectory (S1-S vs S1-F)
    # =========================================================================
    _draw_3d_pca_panel(fig, [0.015, 0.046, 0.222, 0.280], rng, "cs", colors)

    # =========================================================================
    # PANEL l: Trajectory distance schematic + curve (S1)
    # =========================================================================
    _draw_distance_schematic(fig, [0.256, 0.214, 0.112, 0.118], "S1-S", "S1-F", colors)
    ax_l = fig.add_axes([0.410, 0.222, 0.090, 0.106])
    ax_l.axvspan(0, 3, color="#EBEBEB", alpha=0.88, zorder=0)
    y_l = np.where(t_g > 0, 34.0 * (1 - np.exp(-t_g / 0.55)) * (1 - 0.12 * np.exp(-((t_g - 2.2) / 0.9) ** 2)), 0.0)
    y_l += np.where(t_g < 0, 0.6 * np.sin(t_g * 2.2), 0.0)
    y_l = gaussian_filter1d(y_l, 1.4)
    se_l = np.where(t_g > 0, 12.0 * (1 - np.exp(-t_g / 0.5)) + 1.5, 0.9)
    ax_l.fill_between(t_g, np.maximum(0, y_l - se_l), y_l + se_l, color=colors["gray"], alpha=0.45, lw=0)
    ax_l.plot(t_g, y_l, color="#1F2022", lw=1.15)
    ax_l.plot([0.1, 2.9], [-3.2, -3.2], color="#1F2022", lw=1.6)
    ax_l.set_xlim(-2, 3)
    ax_l.set_ylim(-6, 54)
    ax_l.set_xticks([-2, -1, 0, 1, 2, 3])
    ax_l.set_yticks([0, 10, 20, 30, 40, 50])
    ax_l.tick_params(labelsize=6.6, length=2.2, pad=2)
    ax_l.set_ylabel("轨迹距离 (au)", fontsize=7.4, labelpad=2)
    ax_l.spines["top"].set_visible(False)
    ax_l.spines["right"].set_visible(False)
    ax_l.spines["left"].set_linewidth(0.7)
    ax_l.spines["bottom"].set_linewidth(0.7)
    _draw_speaker(ax_l, 0.22, 43, scale=3.2, color="#222325", lw=0.55)

    # =========================================================================
    # PANEL m: Linear SVM schematic + decoding accuracy (S1)
    # =========================================================================
    _draw_svm_schematic(fig, [0.252, 0.068, 0.116, 0.120], "S1", "S1-S", "S1-F", colors, show_runner=False)
    ax_m = fig.add_axes([0.410, 0.062, 0.090, 0.114])
    ax_m.axvspan(0, 3, color="#EBEBEB", alpha=0.88, zorder=0)
    chance = 50.0 + rng.normal(0, 0.6, size=len(t_g))
    chance_sm = gaussian_filter1d(chance, 2.0)
    ax_m.fill_between(t_g, chance_sm - 14.0, chance_sm + 14.0, color=colors["gray"], alpha=0.40, lw=0)
    ax_m.plot(t_g, chance_sm, color="#333333", ls="--", lw=1.0)
    acc_m = np.where(t_g > -0.1, 50.0 + 49.0 * (1 - np.exp(-(t_g + 0.1) / 0.35)), 52.0 + 4.0 * np.sin(t_g * 2.5))
    acc_m = gaussian_filter1d(np.clip(acc_m, 0, 100), 1.4)
    se_m = np.where(t_g > 0, 6.0 * np.exp(-t_g / 1.5) + 2.5, 11.0)
    ax_m.fill_between(t_g, np.clip(acc_m - se_m, 0, 100), np.clip(acc_m + se_m, 0, 100),
                      color=colors["blue"], alpha=0.35, lw=0)
    ax_m.plot(t_g, acc_m, color=colors["blue"], lw=1.2)
    ax_m.plot([0.1, 2.9], [4.5, 4.5], color="#1F2022", lw=1.6)
    ax_m.set_xlim(-2, 3)
    ax_m.set_ylim(0, 106)
    ax_m.set_xticks([-2, -1, 0, 1, 2, 3])
    ax_m.set_yticks([0, 25, 50, 75, 100])
    ax_m.tick_params(labelsize=6.6, length=2.2, pad=2)
    ax_m.set_ylabel("解码准确率 (%)", fontsize=7.4, labelpad=2)
    ax_m.set_xlabel("相对 S1 起始 (s)", fontsize=7.4, labelpad=2)
    ax_m.spines["top"].set_visible(False)
    ax_m.spines["right"].set_visible(False)
    ax_m.spines["left"].set_linewidth(0.7)
    ax_m.spines["bottom"].set_linewidth(0.7)
    _draw_speaker(ax_m, 0.22, 92, scale=3.2, color="#222325", lw=0.55)

    # =========================================================================
    # PANEL n: 3D PCA trajectory (Av-run vs Nonav-run)
    # =========================================================================
    _draw_3d_pca_panel(fig, [0.514, 0.046, 0.222, 0.280], rng, "run", colors)

    # =========================================================================
    # PANEL o: Trajectory distance schematic + curve (Av-run)
    # =========================================================================
    _draw_distance_schematic(fig, [0.752, 0.214, 0.112, 0.118], "规避切换", "非规避切换", colors)
    ax_o = fig.add_axes([0.896, 0.222, 0.088, 0.106])
    ax_o.axvspan(0, 3, color="#EBEBEB", alpha=0.88, zorder=0)
    y_o = (
        22.0 * np.exp(-0.5 * ((t_i + 0.15) / 0.45) ** 2)
        + 18.0 * (1 / (1 + np.exp(-(t_i - 0.5) / 0.35)))
        + 3.5 * np.exp(-0.5 * ((t_i - 2.3) / 0.55) ** 2)
    )
    y_o = gaussian_filter1d(y_o, 1.3)
    se_o = np.where(t_i > -0.7, 7.5 + 2.5 * np.sin(np.clip(t_i, 0, 3)), 0.8)
    ax_o.fill_between(t_i, np.maximum(0, y_o - se_o), y_o + se_o, color=colors["gray"], alpha=0.45, lw=0)
    ax_o.plot(t_i, y_o, color="#1F2022", lw=1.15)
    ax_o.plot([-0.6, 2.9], [-2.2, -2.2], color="#1F2022", lw=1.6)
    ax_o.set_xlim(-3, 3)
    ax_o.set_ylim(-4, 37)
    ax_o.set_xticks([-3.0, -1.5, 0, 1.5, 3.0])
    ax_o.set_xticklabels(["-3.0", "-1.5", "0", "1.5", "3.0"])
    ax_o.set_yticks([0, 10, 20, 30])
    ax_o.tick_params(labelsize=6.6, length=2.2, pad=2)
    ax_o.set_ylabel("轨迹距离 (au)", fontsize=7.4, labelpad=2)
    ax_o.spines["top"].set_visible(False)
    ax_o.spines["right"].set_visible(False)
    ax_o.spines["left"].set_linewidth(0.7)
    ax_o.spines["bottom"].set_linewidth(0.7)
    # Tiny moving agent silhouettes above o
    ax_o_top = fig.add_axes([0.922, 0.330, 0.056, 0.018])
    ax_o_top.set_xlim(0, 1)
    ax_o_top.set_ylim(0, 1)
    _clean_ax(ax_o_top)
    for idx, alpha in enumerate((0.92, 0.50, 0.24)):
        _draw_agent(ax_o_top, 0.22 + idx * 0.28, 0.50, scale=2.1, color="#222325", alpha=alpha)

    # =========================================================================
    # PANEL p: Linear SVM schematic + decoding accuracy (Av-run)
    # =========================================================================
    _draw_svm_schematic(fig, [0.748, 0.068, 0.116, 0.120], "切换", "规避切换", "非规避切换", colors, show_runner=True)
    ax_p = fig.add_axes([0.896, 0.062, 0.088, 0.114])
    ax_p.axvspan(0, 3, color="#EBEBEB", alpha=0.88, zorder=0)
    chance_p = gaussian_filter1d(50.0 + rng.normal(0, 0.7, size=len(t_i)), 2.0)
    ax_p.fill_between(t_i, chance_p - 12.0, chance_p + 12.0, color=colors["gray"], alpha=0.40, lw=0)
    ax_p.plot(t_i, chance_p, color="#333333", ls="--", lw=1.0)
    # Anticipatory dip near t=-1.8 then steep rise to ~100% before t=0
    acc_p = (
        99.0
        - 38.0 * np.exp(-0.5 * ((t_i + 1.85) / 0.34) ** 2)
        - 16.0 * np.exp(-0.5 * ((t_i + 2.9) / 0.35) ** 2)
    )
    acc_p = gaussian_filter1d(np.clip(acc_p, 0, 100), 1.3)
    se_p = np.where(t_i < -1.2, 13.0, 5.0 * np.exp(-(t_i + 1.2) / 0.7) + 1.6)
    ax_p.fill_between(t_i, np.clip(acc_p - se_p, 0, 100), np.clip(acc_p + se_p, 0, 100),
                      color=colors["blue"], alpha=0.35, lw=0)
    ax_p.plot(t_i, acc_p, color=colors["blue"], lw=1.2)
    ax_p.plot([-2.6, -2.2], [4.5, 4.5], color="#1F2022", lw=1.6)
    ax_p.plot([-0.8, 2.9], [4.5, 4.5], color="#1F2022", lw=1.6)
    ax_p.set_xlim(-3, 3)
    ax_p.set_ylim(0, 106)
    ax_p.set_xticks([-3.0, -1.5, 0, 1.5, 3.0])
    ax_p.set_xticklabels(["-3.0", "-1.5", "0", "1.5", "3.0"])
    ax_p.set_yticks([0, 25, 50, 75, 100])
    ax_p.tick_params(labelsize=6.6, length=2.2, pad=2)
    ax_p.set_ylabel("解码准确率 (%)", fontsize=7.4, labelpad=2)
    ax_p.set_xlabel("相对切换时刻 (s)", fontsize=7.4, labelpad=2)
    ax_p.spines["top"].set_visible(False)
    ax_p.spines["right"].set_visible(False)
    ax_p.spines["left"].set_linewidth(0.7)
    ax_p.spines["bottom"].set_linewidth(0.7)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
