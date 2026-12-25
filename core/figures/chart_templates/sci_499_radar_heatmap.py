# -*- coding: utf-8 -*-
"""
1:1 pure-code matplotlib replication of d00499 (Nature multi-panel figure):
Three single-column potency heatmaps with vertical continuous colorbars
interleaved with two 16-spoke relative efficacy radar charts, plus top
aligned parameter-axis strip and condition headers.
All text is localized to Chinese and domain-desensitized.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["mathtext.default"] = "regular"


def _resolve_colors():
    """Return theme colors for the 3 groups (blue, green, magenta defaults)."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "recolor": False,
            "cmap_name": None,
            "hm_cmaps": [
                mcolors.LinearSegmentedColormap.from_list("hm_blue", ["#0505C1", "#FFFFFF"]),
                mcolors.LinearSegmentedColormap.from_list("hm_green", ["#099963", "#FFFFFF"]),
                mcolors.LinearSegmentedColormap.from_list("hm_mag", ["#B93FBC", "#FFFFFF"]),
            ],
            "radar_fills": ["#66BF9E", "#E38AE6"],
            "radar_edges": ["none", "none"],
            "radar_alpha": 0.92,
        }

    pal = list(get_palette("auto"))
    while len(pal) < 6:
        pal.extend(pal)
    c1, c2, c3 = pal[0], pal[2], pal[3]

    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        c_end1 = mcolors.to_hex(base_cmap(0.25))
        c_end2 = mcolors.to_hex(base_cmap(0.62))
        c_end3 = mcolors.to_hex(base_cmap(0.92))
        hm_cmaps = [
            mcolors.LinearSegmentedColormap.from_list("hm_rc1", [c_end1, "#F4F6F9"]),
            mcolors.LinearSegmentedColormap.from_list("hm_rc2", [c_end2, "#F4F6F9"]),
            mcolors.LinearSegmentedColormap.from_list("hm_rc3", [c_end3, "#F4F6F9"]),
        ]
        radar_fills = [c2, c1]
        radar_edges = ["none", "none"]
    else:
        hm_cmaps = [
            mcolors.LinearSegmentedColormap.from_list("hm_rc1", [c1, "#FFFFFF"]),
            mcolors.LinearSegmentedColormap.from_list("hm_rc2", [c2, "#FFFFFF"]),
            mcolors.LinearSegmentedColormap.from_list("hm_rc3", [c3, "#FFFFFF"]),
        ]
        radar_fills = [c2, c3]
        radar_edges = ["none", "none"]

    return {
        "recolor": True,
        "cmap_name": cmap_env or None,
        "hm_cmaps": hm_cmaps,
        "radar_fills": radar_fills,
        "radar_edges": radar_edges,
        "radar_alpha": 0.85,
    }


def _draw_heatmap_panel(fig, hm_rect, cb_rect, values, vmin, vmax, ticks, tick_labels,
                        cmap, row_labels, title, top_note=None):
    """Draw a 16x1 vertical heatmap with matching continuous colorbar."""
    arr = np.array(values, dtype=float).reshape(-1, 1)
    masked = np.ma.masked_invalid(arr)

    cmap_copy = cmap.copy()
    cmap_copy.set_bad(color="#FFFFFF")

    ax_hm = fig.add_axes(hm_rect)
    ax_hm.imshow(
        masked,
        aspect="auto",
        cmap=cmap_copy,
        vmin=vmin,
        vmax=vmax,
        interpolation="nearest",
        origin="upper",
    )
    ax_hm.set_xticks([])
    ax_hm.set_yticks(np.arange(len(row_labels)))
    ax_hm.set_yticklabels(row_labels, fontsize=8.6, color="#111111")
    ax_hm.tick_params(axis="y", length=2.4, width=0.8, pad=2.5, color="#222222")
    for spine in ax_hm.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.85)

    # Center title spanning heatmap + colorbar pair
    pair_cx = 0.5 * (hm_rect[0] + cb_rect[0] + cb_rect[2])
    title_y = hm_rect[1] + hm_rect[3] + 0.020
    fig.text(pair_cx, title_y, title, ha="center", va="bottom",
             fontsize=10.8, color="#111111")

    # Continuous colorbar using matching orientation (high value at top, strong color at bottom)
    ax_cb = fig.add_axes(cb_rect)
    grad = np.linspace(vmax, vmin, 256).reshape(-1, 1)
    ax_cb.imshow(
        grad,
        aspect="auto",
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        extent=[0.0, 1.0, vmin, vmax],
        origin="upper",
    )
    ax_cb.set_xticks([])
    ax_cb.set_yticks(ticks)
    ax_cb.set_yticklabels(tick_labels, fontsize=9.2, color="#111111")
    ax_cb.yaxis.tick_right()
    ax_cb.tick_params(axis="y", length=4.5, width=0.8, direction="in", pad=3.5, color="#222222")
    for spine in ax_cb.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.85)

    if top_note is not None:
        note_x = cb_rect[0] + cb_rect[2] + 0.0055
        note_y = cb_rect[1] + cb_rect[3] - 0.030
        fig.text(note_x, note_y, top_note, ha="left", va="top",
                 fontsize=9.1, color="#111111", linespacing=1.18)


def _draw_radar_panel(fig, cx, cy, radius_h, fig_ar, values, labels, fill_color, edge_color,
                      alpha, title):
    """Draw a crisp 16-spoke circular radar chart using Cartesian axes for exact circle & clean text."""
    # Make axes square in display coordinates
    box_h = radius_h * 2.38
    box_w = box_h / fig_ar
    ax = fig.add_axes([cx - box_w / 2.0, cy - box_h / 2.0, box_w, box_h])
    ax.set_aspect("equal")
    ax.set_xlim(-1.26, 1.26)
    ax.set_ylim(-1.26, 1.26)
    ax.axis("off")

    n = len(labels)
    # Clockwise starting from 12 o'clock (pi/2)
    thetas = np.pi / 2.0 - np.linspace(0, 2.0 * np.pi, n, endpoint=False)

    # Concentric grid circles at 0.2, 0.4, 0.6, 0.8, 1.0
    circ_t = np.linspace(0, 2.0 * np.pi, 360)
    for r in (0.2, 0.4, 0.6, 0.8, 1.0):
        ax.plot(r * np.cos(circ_t), r * np.sin(circ_t),
                color="#DCDCDC", linewidth=0.65, zorder=1)

    # Radial spokes
    for th in thetas:
        ax.plot([0.0, np.cos(th)], [0.0, np.sin(th)],
                color="#9A9A9A", linewidth=0.60, zorder=2)

    # Filled radar polygon
    vals = np.asarray(values, dtype=float)
    xs = vals * np.cos(thetas)
    ys = vals * np.sin(thetas)
    poly = Polygon(
        np.column_stack([xs, ys]),
        closed=True,
        facecolor=fill_color,
        edgecolor=edge_color,
        linewidth=0.0,
        alpha=alpha,
        zorder=3,
    )
    ax.add_patch(poly)

    # Re-draw faint inner spokes on top of polygon for authentic Nature look
    for th in thetas:
        ax.plot([0.0, np.cos(th)], [0.0, np.sin(th)],
                color="#444444", linewidth=0.35, alpha=0.35, zorder=4)
    for r in (0.2, 0.4, 0.6, 0.8, 1.0):
        ax.plot(r * np.cos(circ_t), r * np.sin(circ_t),
                color="#333333", linewidth=0.28, alpha=0.22, zorder=4)

    # Radial tick labels near 11:35 position (just left of top spoke)
    tick_ang = np.deg2rad(106.5)
    for r in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        lbl = "0" if r == 0.0 else f"{r:.1f}"
        if r == 0.0:
            tx, ty = -0.055, 0.025
        else:
            tx = r * np.cos(tick_ang) + 0.02
            ty = r * np.sin(tick_ang) - 0.015
        ax.text(tx, ty, lbl, ha="right", va="center",
                fontsize=9.2, color="#111111", zorder=6)

    # Spoke labels with generous angle-aware padding to prevent any overlap
    for idx, (th, lbl) in enumerate(zip(thetas, labels)):
        deg = (np.rad2deg(th)) % 360.0
        cos_t = np.cos(th)
        sin_t = np.sin(th)
        r_lbl = 1.13

        if idx == 0:  # top (90 deg)
            ha, va, r_lbl = "center", "bottom", 1.10
        elif idx == 8:  # bottom (270 deg)
            ha, va, r_lbl = "center", "top", 1.11
        elif idx == 4:  # right (0 deg)
            ha, va, r_lbl = "left", "center", 1.12
        elif idx == 12:  # left (180 deg)
            ha, va, r_lbl = "right", "center", 1.12
        elif idx == 14:  # 反馈通道 1 (upper-left)
            ha, va, r_lbl = "right", "center", 1.15
        elif idx == 15:  # 反馈通道 2 (top-left)
            ha, va, r_lbl = "right", "bottom", 1.17
        else:
            ha = "left" if cos_t > 0.08 else ("right" if cos_t < -0.08 else "center")
            va = "bottom" if sin_t > 0.15 else ("top" if sin_t < -0.15 else "center")
            r_lbl = 1.12

        tx, ty = r_lbl * cos_t, r_lbl * sin_t
        if idx == 15:
            tx -= 0.04
            ty += 0.02
        elif idx == 14:
            tx -= 0.02
        ax.text(tx, ty, lbl, ha=ha, va=va, fontsize=9.8, color="#111111", zorder=7)

    # Title above the radar chart
    fig.text(cx, cy + radius_h + 0.048, title, ha="center", va="bottom",
             fontsize=10.8, color="#111111")


def build_figure(out_png: Path):
    colors = _resolve_colors()

    fig_w, fig_h = 14.74, 5.65
    fig_ar = fig_w / fig_h
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # 16 domain-desensitized pathway/channel labels
    row_labels = [
        r"$\mathrm{S_q}$",
        r"$\mathrm{S_{11}}$",
        r"$\mathrm{S_{15}}$",
        r"$\mathrm{S_{i1}}$",
        r"$\mathrm{S_{i2}}$",
        r"$\mathrm{S_{i3}}$",
        r"$\mathrm{S_{oA}}$",
        r"$\mathrm{S_{oB}}$",
        r"$\mathrm{S_z}$",
        r"$\mathrm{S_g}$",
        r"$\mathrm{S_{12}}$",
        r"$\mathrm{S_{13}}$",
        r"$\mathrm{S_{sS}}$",
        r"$\mathrm{S_{sL}}$",
        "反馈通道 1",
        "反馈通道 2",
    ]

    # Top residual parameter-axis strip matching reference 5-column layout
    top_centers = [0.228, 0.398, 0.568, 0.729, 0.896]
    tick_str = "−12   −10    −8     −6     −4"
    for xc in top_centers:
        fig.text(xc, 0.892, tick_str, ha="center", va="center",
                 fontsize=9.6, color="#111111")
        fig.text(xc, 0.848, "log[输入量] (a.u.)", ha="center", va="center",
                 fontsize=10.2, color="#111111")

    # Two centered condition labels above the corresponding radar+heatmap pairs
    fig.text(0.382, 0.766, "方案 B", ha="center", va="center",
             fontsize=11.0, color="#111111")
    fig.text(0.751, 0.766, "方案 C", ha="center", va="center",
             fontsize=11.0, color="#111111")

    # Heatmap values (inverted from reference white-to-saturated colorbars)
    # Note: lower (more negative) values map to deeper color at bottom of colorbar!
    # HM1 (blue): vmin=-8.85 (deep blue), vmax=-7.65 (white)
    hm1_vals = [
        -8.54,  # S_q
        -8.85,  # S_11
        -8.78,  # S_15
        -8.06,  # S_i1
        -7.95,  # S_i2
        -7.80,  # S_i3
        -8.09,  # S_oA
        -7.76,  # S_oB
        -7.96,  # S_z
        -8.00,  # S_g
        np.nan, # S_12
        -7.89,  # S_13
        np.nan, # S_sS
        np.nan, # S_sL
        -8.10,  # 反馈通道 1
        -8.13,  # 反馈通道 2
    ]

    # HM2 (green): vmin=-6.80 (deep emerald), vmax=-3.85 (white)
    hm2_vals = [
        -6.03,  # S_q
        -6.80,  # S_11
        -6.68,  # S_15
        -5.32,  # S_i1
        -4.50,  # S_i2
        np.nan, # S_i3
        -5.24,  # S_oA
        -5.08,  # S_oB
        -5.66,  # S_z
        -6.80,  # S_g
        -4.76,  # S_12
        -4.93,  # S_13
        np.nan, # S_sS
        np.nan, # S_sL
        -5.89,  # 反馈通道 1
        -6.44,  # 反馈通道 2
    ]

    # HM3 (magenta): vmin=-5.68 (deep magenta), vmax=-4.00 (white)
    hm3_vals = [
        np.nan, # S_q
        np.nan, # S_11
        -5.68,  # S_15
        np.nan, # S_i1
        np.nan, # S_i2
        np.nan, # S_i3
        np.nan, # S_oA
        np.nan, # S_oB
        np.nan, # S_z
        np.nan, # S_g
        np.nan, # S_12
        np.nan, # S_13
        np.nan, # S_sS
        np.nan, # S_sL
        -4.70,  # 反馈通道 1
        -4.84,  # 反馈通道 2
    ]

    # Radar 1 (green, 方案 B) relative efficacy values (clockwise from S_q at 12 o'clock)
    radar1_vals = [
        1.03,  # S_q
        0.99,  # S_11
        1.06,  # S_15
        0.85,  # S_i1
        1.05,  # S_i2
        0.50,  # S_i3
        0.84,  # S_oA
        0.81,  # S_oB
        0.91,  # S_z
        0.42,  # S_g
        0.40,  # S_12
        0.86,  # S_13
        0.00,  # S_sS
        0.00,  # S_sL
        0.72,  # 反馈通道 1
        0.88,  # 反馈通道 2
    ]

    # Radar 2 (magenta, 方案 C) relative efficacy values
    radar2_vals = [
        0.00,  # S_q
        0.00,  # S_11
        0.52,  # S_15
        0.29,  # S_i1
        0.30,  # S_i2
        0.00,  # S_i3
        0.00,  # S_oA
        0.52,  # S_oB
        0.00,  # S_z
        0.52,  # S_g
        0.00,  # S_12
        0.45,  # S_13
        0.00,  # S_sS
        0.00,  # S_sL
        0.96,  # 反馈通道 1
        1.04,  # 反馈通道 2
    ]

    y0 = 0.095
    hm_h = 0.545

    # Panel 1: Left heatmap + colorbar (blue)
    _draw_heatmap_panel(
        fig,
        hm_rect=[0.094, y0, 0.032, hm_h],
        cb_rect=[0.132, y0, 0.022, hm_h],
        values=hm1_vals,
        vmin=-8.85,
        vmax=-7.65,
        ticks=[-7.8, -8.0, -8.3, -8.5, -8.8],
        tick_labels=["−7.8", "−8.0", "−8.3", "−8.5", "−8.8"],
        cmap=colors["hm_cmaps"][0],
        row_labels=row_labels,
        title=r"log($K_{50}$) (a.u.)",
    )

    # Panel 2: Radar chart 1 (green)
    _draw_radar_panel(
        fig,
        cx=0.312,
        cy=0.365,
        radius_h=0.205,
        fig_ar=fig_ar,
        values=radar1_vals,
        labels=row_labels,
        fill_color=colors["radar_fills"][0],
        edge_color=colors["radar_edges"][0],
        alpha=colors["radar_alpha"],
        title="相对效能",
    )

    # Panel 3: Center heatmap + colorbar (green)
    _draw_heatmap_panel(
        fig,
        hm_rect=[0.467, y0, 0.032, hm_h],
        cb_rect=[0.509, y0, 0.022, hm_h],
        values=hm2_vals,
        vmin=-6.80,
        vmax=-3.85,
        ticks=[-4.0, -4.5, -5.0, -5.5, -6.0, -6.5],
        tick_labels=["−4.0", "−4.5", "−5.0", "−5.5", "−6.0", "−6.5"],
        cmap=colors["hm_cmaps"][1],
        row_labels=row_labels,
        title=r"log($K_{50}$) (a.u.)",
    )

    # Panel 4: Radar chart 2 (magenta)
    _draw_radar_panel(
        fig,
        cx=0.686,
        cy=0.365,
        radius_h=0.205,
        fig_ar=fig_ar,
        values=radar2_vals,
        labels=row_labels,
        fill_color=colors["radar_fills"][1],
        edge_color=colors["radar_edges"][1],
        alpha=colors["radar_alpha"],
        title="相对效能",
    )

    # Panel 5: Right heatmap + colorbar (magenta)
    _draw_heatmap_panel(
        fig,
        hm_rect=[0.844, y0, 0.032, hm_h],
        cb_rect=[0.887, y0, 0.022, hm_h],
        values=hm3_vals,
        vmin=-5.68,
        vmax=-4.00,
        ticks=[-4.5, -5.0, -5.5],
        tick_labels=["−4.5", "−5.0", "−5.5"],
        cmap=colors["hm_cmaps"][2],
        row_labels=row_labels,
        title=r"log($K_{50}$) (a.u.)",
        top_note=">−4.0\n或未检出",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
