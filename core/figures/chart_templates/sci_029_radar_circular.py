#!/usr/bin/env python3
"""1:1 replication of Nature composite figure: PCA scatter, loading heatmap, and 6-panel radar chart."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

# Compatible import of NewMathAgent palette utilities
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:  # pragma: no cover - standalone fallback
    def get_palette(name: str = "auto") -> tuple[str, ...]:
        return ("#432DF4", "#A476FE", "#E4543C", "#0A6A3E", "#FEA600", "#838F9D")

# Optional colormap helper
try:
    from core.figures.plot_utils import get_colormap as _nma_get_colormap
except Exception:
    _nma_get_colormap = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    """Use exact original Nature colors by default; switch seamlessly on NMA_FIG_PALETTE override."""
    use_env = bool(
        str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
        or str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    )
    if use_env:
        raw = list(get_palette("auto"))
        if len(raw) < 6:
            raw = (raw * 6)[:6]
        return {
            "base": "#111111",
            "m1": raw[0],
            "m2": raw[1],
            "m3": raw[2],
            "m4": raw[3],
            "m5": raw[4],
            "m6": raw[5],
            "ctrl": "#7D8590",
            "radar_blue": raw[0],
            "radar_red": raw[1] if raw[1] != raw[0] else raw[2],
            "radar_ring": raw[2] if len(raw) > 2 else "#008B8B",
        }
    return {
        "base": "#111111",
        "m1": "#08127D",       # deep indigo / navy (original IFNα / oIFNAR2)
        "m2": "#F20AE8",       # vivid magenta (original IL-10 / o10R)
        "m3": "#FFA600",       # amber orange (original IL-21 / o21R)
        "m4": "#0A6D3F",       # dark emerald green (original IL-2 / o2R)
        "m5": "#61A615",       # olive green (original IL-7 / o7R)
        "m6": "#C6330A",       # rust coral red (original IL-4 / o4R)
        "ctrl": "#7C8288",     # neutral slate grey (original receptor controls)
        "radar_blue": "#1674BD",
        "radar_red": "#CD2626",
        "radar_ring": "#00868B",
    }


def _resolve_colormap():
    """Return exact original electric-violet -> white -> coral-red diverging colormap or env override."""
    env_cmap = str(os.environ.get("NMA_FIG_CMAP") or "").strip()
    if env_cmap:
        if _nma_get_colormap is not None:
            try:
                return _nma_get_colormap(env_cmap)
            except Exception:
                pass
        return plt.get_cmap(env_cmap)

    stops = [
        (0.00, "#0A00F6"),
        (0.16, "#432DF4"),
        (0.34, "#A476FE"),
        (0.45, "#D4BBFD"),
        (0.50, "#FFFFFF"),
        (0.57, "#F7DDD7"),
        (0.68, "#F1AA9B"),
        (0.83, "#E4543C"),
        (1.00, "#F80A02"),
    ]
    return LinearSegmentedColormap.from_list("nma_nature_div", stops, N=512)


def _draw_square_x(ax, x, y, color, size=5.4, zorder=4):
    """Draw hollow square with interior X matching oGCSFR marker style."""
    ax.plot(x, y, linestyle="none", marker="s", markersize=size,
            markerfacecolor="none", markeredgecolor=color, markeredgewidth=0.75, zorder=zorder)
    ax.plot(x, y, linestyle="none", marker="x", markersize=size * 0.72,
            markeredgecolor=color, markeredgewidth=0.65, zorder=zorder)


def build_figure(out_path: str) -> None:
    colors = _resolve_colors()
    cmap = _resolve_colormap()

    # Exact original image aspect: 2107 / 1296 = 1.6258
    fig_w, fig_h = 12.2, 7.5
    aspect = fig_w / fig_h
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Panel labels (bold clean lowercase matching Nature)
    fig.text(0.030, 0.922, "a", fontsize=13.5, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.468, 0.922, "b", fontsize=13.5, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.030, 0.352, "c", fontsize=13.5, fontweight="bold", color="#000000", ha="left", va="center")

    # =========================================================================
    # Panel a: PCA projection scatter plot + manual radial callouts + legend
    # =========================================================================
    ax_pca = fig.add_axes([0.082, 0.456, 0.305, 0.450])
    ax_pca.set_facecolor("#FFFFFF")
    ax_pca.spines["top"].set_visible(False)
    ax_pca.spines["right"].set_visible(False)
    ax_pca.spines["left"].set_linewidth(0.85)
    ax_pca.spines["bottom"].set_linewidth(0.85)
    ax_pca.spines["left"].set_color("#1A1A1A")
    ax_pca.spines["bottom"].set_color("#1A1A1A")

    # 20 groups: (label, color_key, marker, filled, pts_list)
    groups = [
        ("基准", "base", "o", False, [(0.00, -0.145), (-0.01, -0.155), (0.00, -0.195)]),
        ("M1", "m1", "o", True, [(-1.19, 0.165), (-1.15, 0.085), (-1.14, 0.055)]),
        ("cM1", "m1", "o", False, [(-0.42, 0.045), (-0.34, -0.055), (-0.33, -0.068)]),
        ("cM0", "ctrl", "o", False, [(-0.87, 0.232), (-0.84, 0.190), (-0.83, 0.115)]),
        ("M2", "m2", "o", True, [(-0.14, -0.495), (-0.08, -0.468), (-0.07, -0.478)]),
        ("cM2", "m2", "o", False, [(0.23, -0.258), (0.24, -0.240), (0.23, -0.285)]),
        ("M3", "m3", "o", True, [(0.07, -0.455), (0.09, -0.448), (0.10, -0.455)]),
        ("cM3", "m3", "o", False, [(0.20, -0.220), (0.22, -0.205), (0.22, -0.225)]),
        ("M4", "m4", "o", True, [(0.19, 0.455), (0.20, 0.475), (0.22, 0.482)]),
        ("cM4", "m4", "o", False, [(0.30, 0.052), (0.31, 0.036), (0.31, 0.025)]),
        ("M5", "m5", "o", True, [(0.31, -0.035), (0.32, -0.055), (0.33, -0.072)]),
        ("cM5", "m5", "o", False, [(0.27, 0.238), (0.29, 0.195), (0.31, 0.185)]),
        ("cK1", "ctrl", "^", False, [(0.08, -0.080), (0.13, -0.082), (0.10, -0.092)]),
        ("cK2", "ctrl", "+", False, [(-0.07, -0.068), (-0.06, -0.082), (-0.07, -0.098)]),
        ("cK3", "ctrl", "x", False, [(0.13, -0.058), (0.14, -0.078), (0.13, -0.115)]),
        ("cK4", "ctrl", "D", False, [(0.08, 0.175), (0.09, 0.182), (0.11, 0.165)]),
        ("cK5", "ctrl", "v", False, [(0.01, -0.015), (0.04, -0.028), (0.08, -0.030)]),
        ("cK6", "ctrl", "sx", False, [(0.07, 0.102), (0.08, 0.092), (0.11, 0.022)]),
        ("M6", "m6", "o", True, [(0.25, 0.320), (0.26, 0.305), (0.28, 0.312)]),
        ("cM6", "m6", "o", False, [(0.30, 0.440), (0.32, 0.398), (0.33, 0.348)]),
    ]

    for label, ckey, marker, filled, pts in groups:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        col = colors[ckey]
        if marker == "sx":
            for x, y in pts:
                _draw_square_x(ax_pca, x, y, col, size=5.0)
        elif marker in ("+", "x"):
            ax_pca.plot(xs, ys, linestyle="none", marker=marker, markersize=4.8,
                        markeredgecolor=col, markeredgewidth=0.9, zorder=4)
        else:
            mfc = col if filled else "none"
            mec = col
            ax_pca.plot(xs, ys, linestyle="none", marker=marker, markersize=4.4,
                        markerfacecolor=mfc, markeredgecolor=mec, markeredgewidth=0.85, zorder=5 if filled else 4)

    # Callout annotations: separate line + text so bounding boxes match text precisely (zero false arrow overlaps)
    callouts = [
        ("M1", (-1.15, 0.09), (-0.98, 0.21), colors["m1"], "center", "bottom"),
        ("cM0", (-0.84, 0.19), (-0.68, 0.22), colors["ctrl"], "left", "center"),
        ("cM1", (-0.36, -0.04), (-0.56, -0.22), colors["m1"], "right", "center"),
        ("cK5", (0.04, -0.02), (-0.24, 0.04), colors["ctrl"], "right", "center"),
        ("cK2", (-0.06, -0.08), (-0.25, -0.19), colors["ctrl"], "right", "center"),
        ("cK1", (0.10, -0.08), (-0.08, -0.15), colors["ctrl"], "right", "center"),
        ("基准", (0.00, -0.16), (-0.52, -0.49), colors["base"], "right", "center"),
        ("M2", (-0.09, -0.47), (-0.15, -0.39), colors["m2"], "center", "bottom"),
        ("M3", (0.09, -0.45), (0.28, -0.49), colors["m3"], "left", "center"),
        ("cM3", (0.21, -0.22), (0.07, -0.33), colors["m3"], "center", "center"),
        ("cM2", (0.23, -0.26), (0.28, -0.35), colors["m2"], "center", "center"),
        ("cK3", (0.13, -0.07), (0.17, -0.01), colors["ctrl"], "center", "bottom"),
        ("M5", (0.32, -0.05), (0.34, -0.15), colors["m5"], "center", "top"),
        ("cM4", (0.31, 0.04), (0.31, 0.13), colors["m4"], "center", "bottom"),
        ("cM5", (0.29, 0.20), (0.35, 0.255), colors["m5"], "center", "center"),
        ("cK6", (0.08, 0.10), (-0.04, 0.29), colors["ctrl"], "center", "bottom"),
        ("cK4", (0.09, 0.18), (0.18, 0.285), colors["ctrl"], "center", "bottom"),
        ("M6", (0.26, 0.31), (-0.18, 0.48), colors["m6"], "right", "center"),
        ("M4", (0.20, 0.47), (0.06, 0.48), colors["m4"], "right", "center"),
        ("cM6", (0.32, 0.40), (0.31, 0.48), colors["m6"], "center", "center"),
    ]
    for txt, xy_pt, xy_txt, col, ha, va in callouts:
        # Slight shorten near target marker and text for clean Nature leader-line spacing
        dx = xy_txt[0] - xy_pt[0]
        dy = xy_txt[1] - xy_pt[1]
        dist = float(np.hypot(dx, dy))
        if dist > 0.04:
            sx = xy_pt[0] + 0.016 * (dx / dist)
            sy = xy_pt[1] + 0.016 * (dy / dist)
            # Stop short before text edge
            ex = xy_txt[0] - 0.025 * (dx / dist)
            ey = xy_txt[1] - 0.025 * (dy / dist)
            if (ex - sx) * dx + (ey - sy) * dy > 0:
                ax_pca.plot([sx, ex], [sy, ey], color=col, lw=0.95, solid_capstyle="round", zorder=3)
        ax_pca.text(xy_txt[0], xy_txt[1], txt, color=col, fontsize=7.5, ha=ha, va=va, zorder=6)

    ax_pca.set_xlim(-1.26, 0.42)
    ax_pca.set_ylim(-0.53, 0.52)
    ax_pca.set_xticks([-1.0, -0.5, 0.0])
    ax_pca.set_xticklabels(["-1.0", "-0.5", "0"], fontsize=8.0, color="#1A1A1A")
    ax_pca.set_yticks([-0.50, -0.25, 0.0, 0.25, 0.50])
    ax_pca.set_yticklabels(["-0.50", "-0.25", "0", "0.25", "0.50"], fontsize=8.0, color="#1A1A1A")
    ax_pca.tick_params(axis="both", length=3.0, width=0.8, color="#1A1A1A", pad=3)
    ax_pca.set_xlabel("PC1：方差解释率 62.1%", fontsize=8.6, color="#1A1A1A", labelpad=5)
    ax_pca.set_ylabel("PC2：方差解释率 26.5%", fontsize=8.6, color="#1A1A1A", labelpad=5)

    # Vertical legend right beside PCA plot (20 entries matching original)
    leg_handles = []
    for label, ckey, marker, filled, _ in groups:
        col = colors[ckey]
        if marker == "sx":
            h = (
                Line2D([0], [0], linestyle="none", marker="s", markersize=4.6,
                       markerfacecolor="none", markeredgecolor=col, markeredgewidth=0.75),
                Line2D([0], [0], linestyle="none", marker="x", markersize=3.4,
                       markeredgecolor=col, markeredgewidth=0.65),
            )
            leg_handles.append((h, label))
        elif marker in ("+", "x"):
            h = Line2D([0], [0], linestyle="none", marker=marker, markersize=4.6,
                       markeredgecolor=col, markeredgewidth=0.85, label=label)
            leg_handles.append((h, label))
        else:
            h = Line2D([0], [0], linestyle="none", marker=marker, markersize=4.3,
                       markerfacecolor=(col if filled else "none"),
                       markeredgecolor=col, markeredgewidth=0.85, label=label)
            leg_handles.append((h, label))

    from matplotlib.legend_handler import HandlerTuple
    ax_pca.legend(
        handles=[x[0] for x in leg_handles],
        labels=[x[1] for x in leg_handles],
        handler_map={tuple: HandlerTuple(ndivide=1, pad=0.0)},
        loc="center left",
        bbox_to_anchor=(1.008, 0.50),
        frameon=False,
        fontsize=7.2,
        labelspacing=0.56,
        handletextpad=0.35,
        handlelength=1.0,
        borderaxespad=0.0,
    )

    # =========================================================================
    # Panel b: Top color strip + 4x20 diverging heatmap + upper-right colorbar
    # =========================================================================
    hm_left, hm_bottom, hm_width, hm_height = 0.482, 0.474, 0.390, 0.404
    bar_bottom, bar_height = 0.884, 0.024

    # Color-coded top group bar (20 blocks matching PCA colors)
    ax_bar = fig.add_axes([hm_left, bar_bottom, hm_width, bar_height])
    ax_bar.set_xlim(0, 20)
    ax_bar.set_ylim(0, 1)
    for idx, (_, ckey, _, _, _) in enumerate(groups):
        ax_bar.add_patch(Rectangle((idx, 0), 1.0, 1.0, facecolor=colors[ckey], edgecolor="none"))
    ax_bar.axis("off")

    # 4 x 20 matrix read faithfully from original heatmap pattern
    # Rows: 因子1 (STAT1), 因子2 (STAT3), 因子3 (STAT5), 因子4 (STAT6)
    hm_data = np.array([
        [1.00, 2.48, 0.55, 1.85, 0.85, 0.88, 0.90, 0.92, 0.18, 0.42, 0.46, 0.50, 0.95, 0.80, 0.65, 0.98, 0.72, 0.58, 0.40, 0.36],
        [1.00, 0.16, 0.56, 0.38, 1.32, 1.24, 1.34, 1.15, 0.24, 0.65, 0.62, 0.72, 0.92, 0.82, 0.72, 1.00, 0.82, 0.68, 0.42, 0.38],
        [1.00, 0.04, 0.66, 0.36, 0.92, 0.95, 0.92, 0.96, 0.80, 1.06, 0.92, 1.08, 0.96, 0.98, 0.90, 1.05, 1.10, 1.08, 1.16, 1.14],
        [1.00, 0.14, 0.62, 0.42, 0.70, 0.78, 0.78, 0.86, 0.72, 0.82, 0.88, 0.96, 0.74, 0.62, 0.52, 0.92, 0.80, 0.72, 1.92, 1.72],
    ])

    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_width, hm_height])
    norm = TwoSlopeNorm(vmin=0.0, vcenter=1.0, vmax=2.5)
    im = ax_hm.imshow(hm_data, cmap=cmap, norm=norm, aspect="auto", interpolation="nearest")

    # Crisp black border around heatmap only (no interior gridlines)
    for sp in ax_hm.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#1A1A1A")

    col_labels = [g[0] for g in groups]
    row_labels = ["因子1", "因子2", "因子3", "因子4"]
    ax_hm.set_xticks(np.arange(20))
    ax_hm.set_xticklabels(col_labels, rotation=90, fontsize=7.6, color="#1A1A1A", ha="center", va="top")
    ax_hm.set_yticks(np.arange(4))
    ax_hm.set_yticklabels(row_labels, fontsize=8.0, color="#1A1A1A")
    ax_hm.yaxis.tick_right()
    ax_hm.tick_params(axis="both", length=0, pad=5)

    # Panel b title above annotation bar
    fig.text(hm_left + hm_width / 2.0, 0.922, "预测主因子载荷活性",
             fontsize=9.2, color="#1A1A1A", ha="center", va="center")

    # Colorbar floating near top-right matching original proportions
    cax = fig.add_axes([0.926, 0.712, 0.015, 0.168])
    cbar = fig.colorbar(im, cax=cax, orientation="vertical")
    cbar.outline.set_visible(False)
    cbar.set_ticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5])
    cbar.set_ticklabels(["0", "0.5", "1.0", "1.5", "2.0", "2.5"])
    cbar.ax.tick_params(axis="y", which="both", length=2.8, width=0.8, color="#FFFFFF",
                        direction="in", labelsize=7.5, pad=3.5)
    cax.set_title("比值", fontsize=8.0, color="#1A1A1A", pad=5, loc="center")

    # =========================================================================
    # Panel c: 6 horizontal 4-axis polar radar charts
    # =========================================================================
    radar_specs = [
        ("cM1 + cM4", "cM1 + M1", [0.76, 0.50, 0.64, 0.54], [0.98, 0.11, 0.08, 0.10]),
        ("cM2 + cM4", "cM2 + M2", [0.38, 0.90, 0.88, 0.62], [0.42, 0.95, 0.52, 0.36]),
        ("cM3 + cM4", "cM3 + M3", [0.38, 0.95, 0.84, 0.52], [0.42, 0.97, 0.76, 0.42]),
        ("cM4 + cM4", "cM4 + M4", [0.22, 0.64, 0.98, 0.64], [0.06, 0.15, 0.95, 0.50]),
        ("cM5 + cM4", "cM5 + M5", [0.22, 0.74, 0.98, 0.68], [0.24, 0.72, 0.97, 0.66]),
        ("cM6 + cM4", "cM6 + M6", [0.20, 0.42, 0.84, 0.99], [0.22, 0.46, 0.78, 0.99]),
    ]

    # Angles: Top (因子1), Right (因子2), Bottom (因子3), Left (因子4)
    angles = np.array([0.0, np.pi / 2.0, np.pi, 3.0 * np.pi / 2.0, 0.0])
    ring_theta = np.linspace(0, 2.0 * np.pi, 240)

    centers_x = [0.158, 0.334, 0.465, 0.596, 0.727, 0.858]
    center_y = 0.242
    radius_w = 0.0605
    radius_h = radius_w * aspect  # true circle in figure coordinates!

    for idx, (lbl_b, lbl_r, vals_b, vals_r) in enumerate(radar_specs):
        cx = centers_x[idx]
        ax_r = fig.add_axes(
            [cx - radius_w, center_y - radius_h, 2.0 * radius_w, 2.0 * radius_h],
            projection="polar",
        )
        ax_r.set_theta_zero_location("N")
        ax_r.set_theta_direction(-1)
        ax_r.set_facecolor("#F0F0F0")
        ax_r.set_ylim(0.0, 1.0)
        ax_r.set_yticks([])
        ax_r.set_xticks([])
        ax_r.grid(False)
        ax_r.spines["polar"].set_visible(False)

        # Crosshair grid lines
        for a in [0.0, np.pi / 2.0, np.pi, 3.0 * np.pi / 2.0]:
            ax_r.plot([a, a], [0.0, 1.0], color="#B8BEC6", lw=0.75, zorder=1)

        # Inner dashed 50% circle + outer dashed 100% circle
        ax_r.plot(ring_theta, np.full_like(ring_theta, 0.50), color=colors["radar_ring"],
                  ls=(0, (4, 2.5)), lw=1.05, zorder=2)
        ax_r.plot(ring_theta, np.full_like(ring_theta, 1.00), color="#9AA2AC",
                  ls=(0, (4, 2.5)), lw=0.95, zorder=2, clip_on=False)

        # Plot Series 1 (blue) and Series 2 (red)
        vb = np.array(vals_b + [vals_b[0]])
        vr = np.array(vals_r + [vals_r[0]])
        ax_r.plot(angles, vb, color=colors["radar_blue"], lw=2.0, marker="o",
                  markersize=6.2, markerfacecolor=colors["radar_blue"],
                  markeredgecolor=colors["radar_blue"], zorder=4, clip_on=False)
        ax_r.plot(angles, vr, color=colors["radar_red"], lw=2.0, marker="o",
                  markersize=6.2, markerfacecolor=colors["radar_red"],
                  markeredgecolor=colors["radar_red"], zorder=5, clip_on=False)

        # Labels: first chart gets outer axes + 50%/100%; others get clean 0% inside
        if idx == 0:
            ax_r.text(0.0, 1.15, "因子1", ha="center", va="bottom", fontsize=8.0, color="#1A1A1A")
            ax_r.text(np.pi / 2.0, 1.16, "因子2", ha="left", va="center", fontsize=8.0, color="#1A1A1A")
            ax_r.text(np.pi, 1.16, "因子3", ha="center", va="top", fontsize=8.0, color="#1A1A1A")
            ax_r.text(3.0 * np.pi / 2.0, 1.16, "因子4", ha="right", va="center", fontsize=8.0, color="#1A1A1A")
            ax_r.text(-0.62, 1.06, "100%", ha="right", va="bottom", fontsize=7.6, color="#1A1A1A")
            ax_r.text(-0.62, 0.56, "50%", ha="right", va="bottom", fontsize=7.6, color="#1A1A1A")
        else:
            # Place 0% neatly inside each radar's widest open grey pocket
            if idx in (1, 2):
                ax_r.text(2.40, 0.23, "0%", ha="center", va="center", fontsize=7.4, color="#1A1A1A", zorder=6)
            elif idx == 3:
                ax_r.text(3.92, 0.28, "0%", ha="center", va="center", fontsize=7.4, color="#1A1A1A", zorder=6)
            else:
                ax_r.text(3.95, 0.22, "0%", ha="center", va="center", fontsize=7.4, color="#1A1A1A", zorder=6)

        # Bottom two-line colored legends matching original placement
        fig.text(cx, 0.072, lbl_b, ha="center", va="center", fontsize=8.0, color=colors["radar_blue"])
        fig.text(cx, 0.042, lbl_r, ha="center", va="center", fontsize=8.0, color=colors["radar_red"])

    # Output path contract
    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out_p), dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    build_figure(out_path)


if __name__ == "__main__":
    main()
