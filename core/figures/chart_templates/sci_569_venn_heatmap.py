# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, PathPatch, Ellipse
from matplotlib.path import Path as MplPath
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    return np.array(mcolors.to_rgb(h), dtype=float)


def _mix_colors(colors_rgb):
    """Natural translucent-like overlap blending that keeps single lobes exact."""
    n = len(colors_rgb)
    if n == 1:
        return colors_rgb[0]
    arr = np.vstack(colors_rgb)
    # Slightly soften multiplied overlap so inner regions stay luminous pastel
    avg = arr.mean(axis=0)
    prod = np.prod(np.clip(arr * 1.12, 0.0, 1.0), axis=0)
    return np.clip(0.82 * avg + 0.18 * prod, 0.0, 1.0)


def _build_venn_image(ellipses, colors_hex, xlim=(-2.35, 2.35), ylim=(-1.72, 1.62), res=(1200, 860)):
    """Render 4-ellipse Venn with exact single-lobe colors and compute poles of inaccessibility."""
    w, h = res
    xs = np.linspace(xlim[0], xlim[1], w)
    ys = np.linspace(ylim[0], ylim[1], h)
    XX, YY = np.meshgrid(xs, ys)

    masks = []
    for cx, cy, rx, ry, deg in ellipses:
        th = np.deg2rad(deg)
        ct, st = np.cos(th), np.sin(th)
        dx = XX - cx
        dy = YY - cy
        u = dx * ct + dy * st
        v = -dx * st + dy * ct
        d = (u / rx) ** 2 + (v / ry) ** 2
        masks.append(d <= 1.0)

    # Anti-aliased smooth alpha masks via signed distance proxy
    img = np.ones((h, w, 4), dtype=float)
    img[:, :, 3] = 0.0

    rgbs = [_hex_to_rgb(c) for c in colors_hex]
    code = (
        masks[0].astype(np.uint8) * 1
        + masks[1].astype(np.uint8) * 2
        + masks[2].astype(np.uint8) * 4
        + masks[3].astype(np.uint8) * 8
    )

    for bitmask in range(1, 16):
        sel = code == bitmask
        if not np.any(sel):
            continue
        active = [rgbs[i] for i in range(4) if (bitmask >> i) & 1]
        col = _mix_colors(active)
        img[sel, :3] = col
        img[sel, 3] = 1.0

    # Find pole of inaccessibility (deepest interior point) for every non-empty region
    centers = {}
    for bitmask in range(1, 16):
        sel = code == bitmask
        if sel.sum() < 20:
            continue
        dist = distance_transform_edt(sel)
        iy, ix = np.unravel_index(np.argmax(dist), dist.shape)
        centers[bitmask] = (float(xs[ix]), float(ys[iy]))

    return img, centers


def _draw_alluvial_ribbon(ax, x0, y0_bot, y0_top, x1, y1_bot, y1_top, color, alpha=0.68, lw=0.30, edge_color="#1A1A1A"):
    """Draw a smooth horizontal cubic-Bezier alluvial ribbon between adjacent stacked bars."""
    xm = 0.5 * (x0 + x1)
    verts = [
        (x0, y0_bot),
        (xm, y0_bot),
        (xm, y1_bot),
        (x1, y1_bot),
        (x1, y1_top),
        (xm, y1_top),
        (xm, y0_top),
        (x0, y0_top),
        (x0, y0_bot),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    path = MplPath(verts, codes)
    patch = PathPatch(path, facecolor=color, edgecolor=edge_color, linewidth=lw, alpha=alpha, zorder=2)
    ax.add_patch(patch)


def _draw_stacked_alluvial(ax, stage_labels, green_mat, grey_mat, red_mat, colors, bar_width=0.56, lw_bar=0.45, lw_rib=0.28):
    """Draw stacked bars with individual segments and smooth connecting alluvial flows.

    Each matrix has shape (n_segments, n_stages).
    """
    n_stages = len(stage_labels)
    xs = np.arange(n_stages, dtype=float)
    half_w = bar_width * 0.5

    all_mats = [
        (green_mat, colors["green"]),
        (grey_mat, colors["grey"]),
        (red_mat, colors["red"]),
    ]

    # Precompute cumulative bottom/top per stage for each segment
    # Keep track of segment order bottom -> top: green, grey, red
    cum_bot = np.zeros(n_stages, dtype=float)

    for mat, col in all_mats:
        n_seg = mat.shape[0]
        for i in range(n_seg):
            vals = mat[i]
            y_bot = cum_bot.copy()
            y_top = cum_bot + vals
            cum_bot = y_top.copy()

            # Connecting ribbons between consecutive stages
            for s in range(n_stages - 1):
                if vals[s] > 1e-6 or vals[s + 1] > 1e-6:
                    _draw_alluvial_ribbon(
                        ax,
                        xs[s] + half_w,
                        y_bot[s],
                        y_top[s],
                        xs[s + 1] - half_w,
                        y_bot[s + 1],
                        y_top[s + 1],
                        color=col,
                        alpha=0.72,
                        lw=lw_rib,
                        edge_color="#2A2A2A",
                    )

            # Bar rectangles
            for s in range(n_stages):
                if vals[s] > 1e-6:
                    rect = Rectangle(
                        (xs[s] - half_w, y_bot[s]),
                        bar_width,
                        vals[s],
                        facecolor=col,
                        edgecolor="#1A1A1A",
                        linewidth=lw_bar,
                        zorder=3,
                    )
                    ax.add_patch(rect)

    ax.set_xticks(xs)
    ax.set_xticklabels(stage_labels, fontsize=9.8)
    ax.set_xlim(-0.58, n_stages - 0.42)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="both", which="major", length=3.0, width=0.8, labelsize=9.2)


def _format_log_ticks(ax, axis="xy", exps=(-6, -5, -4, -3, -2, -1), mult_one=True, rotate_x=0):
    locs = [10.0 ** e for e in exps]
    if mult_one:
        labels = [rf"$1\times 10^{{{e}}}$" for e in exps]
    else:
        labels = [rf"$10^{{{e}}}$" for e in exps]
    if "x" in axis:
        ax.xaxis.set_major_locator(FixedLocator(locs))
        ax.xaxis.set_major_formatter(FixedFormatter(labels))
        ax.xaxis.set_minor_locator(NullLocator())
        if rotate_x:
            plt.setp(ax.get_xticklabels(), rotation=rotate_x, ha="right", rotation_mode="anchor")
    if "y" in axis:
        ax.yaxis.set_major_locator(FixedLocator(locs))
        ax.yaxis.set_major_formatter(FixedFormatter(labels))
        ax.yaxis.set_minor_locator(NullLocator())


def _generate_panel_c_data(rng, sample="S08"):
    """Synthesize realistic discrete-count log-log scatter distributions matching Panel c."""
    # Dense vertical baseline stripe at x = 1e-5
    if sample == "S08":
        n_vert_bg = 180
        y_vert_bg = 10 ** rng.uniform(-5.0, -2.92, size=n_vert_bg)
        x_vert_bg = np.full(n_vert_bg, 1e-5)

        # Quantized horizontal baseline at y = 1e-5
        x_horiz_bg = 10 ** rng.uniform(-5.0, -1.35, size=240)
        y_horiz_bg = np.full(240, 1e-5)

        # Discrete low-frequency quantized bands (1, 2, 3, 4... reads)
        band_ys = [1.8e-5, 3.2e-5, 5.2e-5, 8.0e-5, 1.2e-4, 1.8e-4, 2.7e-4, 4.0e-4]
        bx_list, by_list = [], []
        for idx, bv in enumerate(band_ys):
            cnt = max(8, 36 - idx * 4)
            bx = 10 ** rng.uniform(-4.95, -2.2 + 0.14 * min(idx, 5), size=cnt)
            bx_list.append(bx)
            by_list.append(np.full(cnt, bv * rng.uniform(0.96, 1.04, size=cnt)))
        bx_all = np.concatenate(bx_list)
        by_all = np.concatenate(by_list)

        # Diagonal/diffuse grey cloud
        d_x = 10 ** rng.uniform(-4.5, -1.55, size=75)
        d_y = d_x * (10 ** rng.uniform(-1.3, 0.25, size=75))
        d_y = np.clip(d_y, 1e-5, 1.5e-2)

        x_bg = np.concatenate([x_vert_bg, x_horiz_bg, bx_all, d_x])
        y_bg = np.concatenate([y_vert_bg, y_horiz_bg, by_all, d_y])

        # Highlighted candidate active orange points
        n_ov = 46
        x_ov = np.full(n_ov, 1e-5)
        y_ov = 10 ** rng.uniform(-2.95, -1.10, size=n_ov)
        # Add enriched off-axis orange points matching reference
        x_extra = np.array([
            8.5e-5, 8.5e-5, 9.0e-5, 1.4e-4, 1.5e-4, 1.6e-4, 1.7e-4, 2.4e-4,
            2.6e-4, 3.0e-4, 3.3e-4, 4.2e-4, 4.5e-4, 8.2e-4, 1.1e-3, 1.8e-4,
            9.5e-5, 2.0e-4, 3.8e-4,
        ])
        y_extra = np.array([
            2.1e-2, 1.8e-3, 4.8e-3, 2.6e-3, 1.1e-2, 7.5e-3, 2.1e-3, 1.7e-2,
            4.5e-2, 3.2e-2, 4.1e-2, 3.8e-2, 4.7e-2, 1.8e-2, 9.8e-2, 1.4e-3,
            3.2e-3, 6.2e-3, 2.8e-3,
        ])
        x_hi = np.concatenate([x_ov, x_extra])
        y_hi = np.concatenate([y_ov, y_extra])
    else:
        # S21: denser stripe at x=1e-5, second vertical cluster around x=2.2e-5, broad low cloud
        n_vert_bg = 240
        y_vert_bg = 10 ** rng.uniform(-5.0, -2.95, size=n_vert_bg)
        x_vert_bg = np.full(n_vert_bg, 1e-5)

        x_horiz_bg = 10 ** rng.uniform(-5.0, -1.65, size=200)
        y_horiz_bg = np.full(200, 1e-5)

        band_ys = [1.8e-5, 2.8e-5, 4.0e-5, 5.5e-5, 7.5e-5, 1.0e-4, 1.4e-4, 2.0e-4]
        bx_list, by_list = [], []
        for idx, bv in enumerate(band_ys):
            cnt = max(10, 42 - idx * 4)
            bx = 10 ** rng.uniform(-4.95, -2.6 + 0.08 * idx, size=cnt)
            bx_list.append(bx)
            by_list.append(np.full(cnt, bv * rng.uniform(0.95, 1.05, size=cnt)))
        bx_all = np.concatenate(bx_list)
        by_all = np.concatenate(by_list)

        d_x = 10 ** rng.uniform(-4.4, -2.0, size=38)
        d_y = d_x * (10 ** rng.uniform(-0.9, 0.45, size=38))
        d_y = np.clip(d_y, 1.2e-5, 1.2e-2)

        x_bg = np.concatenate([x_vert_bg, x_horiz_bg, bx_all, d_x])
        y_bg = np.concatenate([y_vert_bg, y_horiz_bg, by_all, d_y])

        n_ov = 68
        x_ov = np.full(n_ov, 1e-5)
        y_ov = 10 ** rng.uniform(-2.98, -1.08, size=n_ov)
        # Second discrete column at ~2.2e-5 and third sparse at ~4.0e-5
        x_ov2 = np.full(14, 2.3e-5)
        y_ov2 = 10 ** rng.uniform(-2.72, -1.62, size=14)
        x_ov3 = np.array([3.6e-5, 3.8e-5, 4.0e-5, 4.2e-5, 5.5e-5, 2.3e-5, 2.4e-5])
        y_ov3 = np.array([1.2e-2, 1.6e-2, 3.1e-3, 6.2e-3, 9.8e-3, 2.3e-2, 1.8e-2])
        x_hi = np.concatenate([x_ov, x_ov2, x_ov3])
        y_hi = np.concatenate([y_ov, y_ov2, y_ov3])

    return (x_bg, y_bg), (x_hi, y_hi)


def _generate_panel_d_data(rng, sample="S08"):
    """Synthesize discrete-count log-log scatter distributions matching Panel d."""
    if sample == "S08":
        # Vertical stripe at x=1e-6
        y_v = 10 ** rng.uniform(-5.6, -1.25, size=135)
        x_v = np.full(135, 1e-6)
        # Horizontal floor at y=1e-6
        x_h = 10 ** rng.uniform(-4.35, -1.35, size=150)
        y_h = np.full(150, 1e-6)
        # Quantized interior points
        band_ys = [2.2e-5, 4.2e-5, 7.5e-5, 1.3e-4, 2.4e-4, 4.5e-4, 9.0e-4, 1.8e-3, 3.8e-3, 8.5e-3]
        bx_list, by_list = [], []
        for idx, bv in enumerate(band_ys):
            cnt = max(4, 18 - idx * 2)
            bx = 10 ** rng.uniform(-4.25, -2.55 + 0.08 * min(idx, 5), size=cnt)
            bx_list.append(bx)
            by_list.append(np.full(cnt, bv * rng.uniform(0.95, 1.05, size=cnt)))
        d_x = 10 ** rng.uniform(-3.9, -2.55, size=28)
        d_y = 10 ** rng.uniform(-3.8, -1.6, size=28)

        x_nt = np.concatenate([x_v, x_h, np.concatenate(bx_list), d_x])
        y_nt = np.concatenate([y_v, y_h, np.concatenate(by_list), d_y])

        # Non-responsive (red)
        x_nr = np.array([1.0e-6, 4.2e-4, 5.5e-4])
        y_nr = np.array([5.8e-2, 1.6e-2, 5.5e-4])
        # Responsive (green)
        x_r = np.array([1.0e-6, 1.0e-6, 4.8e-5, 5.0e-5, 1.3e-4, 1.4e-4, 2.4e-4, 4.2e-4, 6.2e-4, 3.0e-3, 4.1e-3])
        y_r = np.array([3.6e-2, 5.2e-2, 1.1e-2, 5.8e-3, 1.1e-2, 5.1e-2, 2.2e-2, 1.2e-2, 1.1e-2, 1.3e-1, 1.4e-2])
    else:
        # S21: overwhelmingly concentrated on x = 1e-6 vertical stripe
        y_v = 10 ** rng.uniform(-5.85, -1.12, size=260)
        x_v = np.full(260, 1e-6)
        x_nt = np.concatenate([x_v, np.array([4.5e-3, 4.5e-3, 1.0e-2, 1.5e-2])])
        y_nt = np.concatenate([y_v, np.array([1.5e-5, 1.0e-6, 1.0e-6, 1.0e-6])])

        x_nr = np.array([1.0e-6, 1.0e-6, 1.0e-6])
        y_nr = np.array([1.6e-2, 1.3e-2, 3.2e-3])
        x_r = np.array([1.0e-6, 1.0e-6, 1.0e-6])
        y_r = np.array([3.8e-3, 3.0e-3, 2.6e-3])

    return (x_nt, y_nt), (x_nr, y_nr), (x_r, y_r)


def main():
    rng = np.random.default_rng(202604)

    # ---- Theme / Palette hook ----
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(pal_env or custom_env or cmap_env)

    if recolor_mode:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = list(pal) + ["#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2"]
        series_colors = [pal[0], pal[1], pal[2], pal[3]]
        c_orange = pal[4] if len(pal) > 4 else pal[0]
        c_grey_dot = mcolors.to_hex(0.55 * _hex_to_rgb(pal[3]) + 0.45 * np.array([0.85, 0.85, 0.85]))
        d_red = pal[0]
        d_grey = c_grey_dot
        d_green = pal[2]
        e_colors = {
            "red": pal[0],
            "grey": mcolors.to_hex(0.50 * _hex_to_rgb(pal[5]) + 0.50 * np.array([0.86, 0.86, 0.86])),
            "green": pal[2],
        }
    else:
        # Exact colors sampled from reference image
        series_colors = ["#FEB9B9", "#A2E2D6", "#FEDFA0", "#AFC9FE"]
        c_orange = "#FFB819"
        c_grey_dot = "#B5B5B5"
        d_red = "#C81B22"
        d_grey = "#B5B5B5"
        d_green = "#19B367"
        e_colors = {
            "red": "#AD1A1E",
            "grey": "#B5AFB3",
            "green": "#5CB060",
        }

    # Reference aspect ratio: 1817 x 1881 -> AR = 0.966
    fig = plt.figure(figsize=(10.8, 11.2), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL a: Top-left grouped bar chart + 4-ellipse Venn diagram
    # =========================================================================
    sample_names = ["S08", "S21", "S32", "S09"]
    ax_bar = fig.add_axes([0.056, 0.835, 0.222, 0.112])

    ranks = np.arange(1, 11)
    # Approximate productive frequency (%) profiles matching reference bars
    freq_data = np.array([
        [3.12, 2.40, 2.02, 1.48, 1.56, 1.28, 1.18, 0.90, 0.82, 0.56],  # S08 (pink)
        [1.68, 1.32, 1.18, 1.34, 1.26, 0.58, 0.64, 0.58, 0.52, 0.56],  # S21 (teal)
        [2.60, 2.00, 1.12, 1.00, 0.84, 0.64, 0.94, 0.58, 0.56, 0.42],  # S32 (yellow)
        [2.85, 1.26, 1.08, 1.12, 1.32, 0.68, 0.72, 0.72, 0.58, 0.56],  # S09 (blue)
    ])

    bw = 0.185
    offsets = np.array([-1.5, -0.5, 0.5, 1.5]) * bw
    for i in range(4):
        ax_bar.bar(
            ranks + offsets[i],
            freq_data[i],
            width=bw * 0.92,
            color=series_colors[i],
            edgecolor="none",
            zorder=3,
            label=sample_names[i],
        )

    ax_bar.set_xlim(0.42, 10.58)
    ax_bar.set_ylim(0, 3.25)
    ax_bar.set_xticks(ranks)
    ax_bar.set_yticks([0, 1, 2, 3])
    ax_bar.tick_params(axis="x", length=0, pad=4, labelsize=9.2)
    ax_bar.tick_params(axis="y", length=0, pad=4, labelsize=9.2)
    ax_bar.yaxis.grid(True, color="#D8D8D8", linewidth=0.75, zorder=0)
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_visible(False)
    ax_bar.spines["bottom"].set_color("#999999")
    ax_bar.spines["bottom"].set_linewidth(0.8)
    ax_bar.set_xlabel("排序位次", fontsize=10.2, labelpad=4)
    ax_bar.set_ylabel("有效频次 (%)", fontsize=10.2, labelpad=4)

    # Top horizontal legend for panel a (compact square swatches)
    handles_a = [
        Line2D([0], [0], marker="s", color="none", markerfacecolor=series_colors[i],
               markeredgecolor="none", markersize=8.5, label=sample_names[i])
        for i in range(4)
    ]
    fig.legend(
        handles=handles_a,
        loc="center",
        bbox_to_anchor=(0.160, 0.968),
        ncol=4,
        frameon=False,
        handletextpad=0.32,
        columnspacing=0.95,
        fontsize=9.4,
    )

    # 4-ellipse Venn diagram
    ax_venn = fig.add_axes([0.012, 0.618, 0.285, 0.178])
    # Classic symmetric 4-ellipse Venny geometry
    ellipses_venn = [
        (-0.56, -0.18, 1.50, 0.80, -37.0),  # bit 1 (0001): S08 (pink, lower-left)
        (-0.14,  0.22, 1.50, 0.80, -37.0),  # bit 2 (0010): S21 (teal, upper-left)
        ( 0.14,  0.22, 1.50, 0.80,  37.0),  # bit 4 (0100): S32 (yellow, upper-right)
        ( 0.56, -0.18, 1.50, 0.80,  37.0),  # bit 8 (1000): S09 (blue, lower-right)
    ]
    xlim_v, ylim_v = (-2.28, 2.28), (-1.42, 1.50)
    venn_img, venn_centers = _build_venn_image(ellipses_venn, series_colors, xlim=xlim_v, ylim=ylim_v, res=(1100, 740))
    ax_venn.imshow(venn_img, extent=[xlim_v[0], xlim_v[1], ylim_v[0], ylim_v[1]], aspect="auto", origin="lower", zorder=1)

    venn_counts = {
        1: "4,858",   # S08 only
        2: "167",     # S21 only
        4: "4,439",   # S32 only
        8: "1,569",   # S09 only
        3: "4",       # S08 & S21
        6: "1",       # S21 & S32
        12: "0",      # S32 & S09
        9: "3",       # S08 & S09
        5: "12",      # S08 & S32
        10: "2",      # S21 & S09
        7: "2",       # S08 & S21 & S32
        14: "0",      # S21 & S32 & S09
        11: "0",      # S08 & S21 & S09
        13: "0",      # S08 & S32 & S09
        15: "0",      # All 4
    }
    # Slight fine nudges for bottom/side visual balance only if needed
    for bitmask, label_txt in venn_counts.items():
        if bitmask in venn_centers:
            cx, cy = venn_centers[bitmask]
            ax_venn.text(cx, cy, label_txt, ha="center", va="center", fontsize=8.4, color="#111111", zorder=4)

    # Outer set labels matching reference placement
    ax_venn.text(-1.28, 1.32, "S21", ha="center", va="center", fontsize=9.0, color="#111111")
    ax_venn.text( 1.28, 1.32, "S32", ha="center", va="center", fontsize=9.0, color="#111111")
    ax_venn.text(-1.58, -1.04, "S08", ha="center", va="center", fontsize=9.0, color="#111111")
    ax_venn.text( 1.58, -1.04, "S09", ha="center", va="center", fontsize=9.0, color="#111111")

    ax_venn.set_xlim(xlim_v)
    ax_venn.set_ylim(ylim_v)
    ax_venn.axis("off")

    fig.text(0.154, 0.594, "特征编码交集分布", ha="center", va="center", fontsize=10.3, color="#111111")

    # =========================================================================
    # PANEL b: Pielou evenness narrow violin plot
    # =========================================================================
    ax_b = fig.add_axes([0.388, 0.642, 0.146, 0.312])
    g1_vals = np.array([0.920, 0.955, 0.998])
    g1_labels = ["S32", "S09", "S21"]
    g2_val = 0.825

    # Smooth tri-lobed KDE matching reference silhouette
    ys_kde = np.linspace(0.862, 1.058, 300)
    kde = gaussian_kde(g1_vals, bw_method=0.38)
    dens = kde(ys_kde)
    dens = dens / dens.max() * 0.255
    # Taper ends smoothly to zero
    taper = np.sin(np.pi * (ys_kde - ys_kde[0]) / (ys_kde[-1] - ys_kde[0])) ** 0.70
    half_w = dens * taper
    ax_b.fill_betweenx(ys_kde, -half_w, half_w, facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.25, zorder=2)

    for v, lbl in zip(g1_vals, g1_labels):
        ax_b.scatter([0.0], [v], s=32, facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.45, zorder=4)
        ax_b.text(0.335, v, lbl, ha="left", va="center", fontsize=8.8, color="#111111")

    ax_b.scatter([1.02], [g2_val], s=32, facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.45, zorder=4)
    ax_b.text(1.13, g2_val, "S08", ha="left", va="center", fontsize=8.8, color="#111111")

    ax_b.set_xlim(-0.42, 1.58)
    ax_b.set_ylim(0.79, 1.105)
    ax_b.set_xticks([0.0, 1.02])
    ax_b.set_xticklabels(["组I", "组II"], fontsize=10.0)
    ax_b.set_yticks([0.8, 0.9, 1.0, 1.1])
    ax_b.tick_params(axis="both", which="major", length=3.2, width=0.85, labelsize=9.3)
    for sp in ax_b.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#111111")
    ax_b.set_ylabel("Pielou 均匀度", fontsize=10.4, labelpad=4)

    # =========================================================================
    # PANEL c: Dual stacked log-log scatter plots (candidate active)
    # =========================================================================
    c_specs = [
        ("S08", [0.654, 0.808, 0.188, 0.150]),
        ("S21", [0.654, 0.614, 0.188, 0.150]),
    ]
    for sample_id, rect in c_specs:
        ax_c = fig.add_axes(rect)
        (x_bg, y_bg), (x_hi, y_hi) = _generate_panel_c_data(rng, sample=sample_id)

        ax_c.set_xscale("log")
        ax_c.set_yscale("log")
        ax_c.grid(True, which="major", color="#EBEBEB", linewidth=0.75, zorder=0)
        ax_c.scatter(x_bg, y_bg, s=9.5, color=c_grey_dot, edgecolors="none", alpha=0.88, zorder=2, rasterized=False)
        ax_c.scatter(x_hi, y_hi, s=19, color=c_orange, edgecolors="#111111", linewidths=0.58, zorder=3)

        ax_c.set_xlim(3.5e-6, 2.2e-1)
        ax_c.set_ylim(5.0e-6, 2.2e-1)
        _format_log_ticks(ax_c, axis="xy", exps=(-5, -4, -3, -2, -1), mult_one=False)
        ax_c.tick_params(axis="both", which="major", length=3.0, width=0.8, labelsize=8.8)
        for sp in ax_c.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#111111")

        ax_c.set_xlabel("占比（对照组）", fontsize=9.8, labelpad=3)
        ax_c.set_ylabel("占比（目标组）", fontsize=9.8, labelpad=3)
        # Left row tag matching ID08 / ID21 in reference
        fig.text(0.578, rect[1] + rect[3] * 0.50, sample_id, ha="center", va="center", fontsize=10.2, color="#111111")

    handles_c = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_grey_dot,
               markeredgecolor="#222222", markeredgewidth=0.65, markersize=8.5, label="–"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_orange,
               markeredgecolor="#222222", markeredgewidth=0.65, markersize=8.5, label="候选响应"),
    ]
    leg_c = fig.legend(
        handles=handles_c,
        title="候选响应:",
        loc="center left",
        bbox_to_anchor=(0.852, 0.885),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.45,
        fontsize=9.4,
        title_fontsize=9.8,
    )
    leg_c._legend_box.align = "left"

    # =========================================================================
    # PANEL d: Side-by-side log-log scatter plots (response validation)
    # =========================================================================
    d_specs = [
        ("S08", [0.100, 0.320, 0.232, 0.200]),
        ("S21", [0.478, 0.320, 0.232, 0.200]),
    ]
    for sample_id, rect in d_specs:
        ax_d = fig.add_axes(rect)
        (x_nt, y_nt), (x_nr, y_nr), (x_r, y_r) = _generate_panel_d_data(rng, sample=sample_id)

        ax_d.set_xscale("log")
        ax_d.set_yscale("log")
        ax_d.grid(True, which="major", color="#EBEBEB", linewidth=0.75, zorder=0)
        ax_d.scatter(x_nt, y_nt, s=11.5, color=d_grey, edgecolors="none", alpha=0.90, zorder=2)
        ax_d.scatter(x_nr, y_nr, s=26, color=d_red, edgecolors="#111111", linewidths=0.65, zorder=3)
        ax_d.scatter(x_r, y_r, s=26, color=d_green, edgecolors="#111111", linewidths=0.65, zorder=4)

        ax_d.set_xlim(3.8e-7, 2.5e-1)
        ax_d.set_ylim(3.8e-7, 2.8e-1)
        _format_log_ticks(ax_d, axis="x", exps=(-6, -5, -4, -3, -2, -1), mult_one=True, rotate_x=45)
        _format_log_ticks(ax_d, axis="y", exps=(-6, -5, -4, -3, -2, -1), mult_one=True)
        ax_d.tick_params(axis="both", which="major", length=3.0, width=0.8, labelsize=8.6)
        for sp in ax_d.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#111111")

        ax_d.set_title(sample_id, fontsize=10.2, pad=4, fontweight="normal")
        ax_d.set_xlabel("阶段后样本占比", fontsize=9.8, labelpad=3)
        ax_d.set_ylabel("目标组扩增占比", fontsize=9.8, labelpad=3)

    handles_d = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=d_red,
               markeredgecolor="#222222", markeredgewidth=0.65, markersize=8.0, label="无响应"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=d_grey,
               markeredgecolor="#222222", markeredgewidth=0.65, markersize=8.0, label="未验证"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=d_green,
               markeredgecolor="#222222", markeredgewidth=0.65, markersize=8.0, label="有响应"),
    ]
    leg_d = fig.legend(
        handles=handles_d,
        title="响应状态:",
        loc="center left",
        bbox_to_anchor=(0.724, 0.422),
        frameon=False,
        handletextpad=0.38,
        labelspacing=0.45,
        fontsize=9.3,
        title_fontsize=9.7,
    )
    leg_d._legend_box.align = "left"

    # =========================================================================
    # PANEL e: Side-by-side stacked bar alluvial plots
    # =========================================================================
    # Left chart: S08 (T7, T10, T13, G2) - total heights ~ [0.60, 0.05, 0.01, 1.77]
    ax_e1 = fig.add_axes([0.068, 0.032, 0.205, 0.198])
    stages_e1 = ["T7", "T10", "T13", "G2"]

    # Green blocks (few large validated segments)
    g1_weights = np.array([0.55, 0.10, 0.35])
    g1_weights /= g1_weights.sum()
    e1_green = np.outer(g1_weights, np.array([0.285, 0.012, 0.002, 0.855]))

    # Grey blocks (many thin bands)
    n_grey_1 = 36
    gy1_w = rng.lognormal(mean=-0.3, sigma=0.72, size=n_grey_1)
    gy1_w /= gy1_w.sum()
    # Add slightly different proportions at T7 vs G2 for authentic alluvial crossing feel
    gy1_t7 = gy1_w * rng.uniform(0.65, 1.35, size=n_grey_1)
    gy1_t7 /= gy1_t7.sum()
    gy1_g2 = gy1_w * rng.uniform(0.55, 1.45, size=n_grey_1)
    gy1_g2 /= gy1_g2.sum()
    e1_grey = np.column_stack([
        gy1_t7 * 0.295,
        gy1_w * 0.033,
        gy1_w * 0.006,
        gy1_g2 * 0.865,
    ])

    # Red blocks (thin dark crimson cap)
    r1_w = np.array([0.45, 0.35, 0.20])
    e1_red = np.outer(r1_w, np.array([0.018, 0.003, 0.001, 0.052]))

    _draw_stacked_alluvial(ax_e1, stages_e1, e1_green, e1_grey, e1_red, e_colors, bar_width=0.58)
    ax_e1.set_ylim(0, 2.00)
    ax_e1.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50, 1.75, 2.00])
    ax_e1.set_ylabel("占总信号比例 (%)", fontsize=10.0, labelpad=4)

    handles_e = [
        Line2D([0], [0], marker="s", color="none", markerfacecolor=e_colors["red"],
               markeredgecolor="#1A1A1A", markeredgewidth=0.65, markersize=8.5, label="无响应"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=e_colors["grey"],
               markeredgecolor="#1A1A1A", markeredgewidth=0.65, markersize=8.5, label="未验证"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=e_colors["green"],
               markeredgecolor="#1A1A1A", markeredgewidth=0.65, markersize=8.5, label="有响应"),
    ]
    leg_e1 = fig.legend(
        handles=handles_e,
        title="实验验证:",
        loc="center left",
        bbox_to_anchor=(0.285, 0.130),
        frameon=False,
        handletextpad=0.38,
        labelspacing=0.36,
        fontsize=9.2,
        title_fontsize=9.6,
    )
    leg_e1._legend_box.align = "left"

    # Right chart: S21 (T5, T7, T10, T12, 后续) - total heights ~ [0.212, 0.068, 0.059, 0.047, 0.0]
    ax_e2 = fig.add_axes([0.452, 0.032, 0.255, 0.198])
    stages_e2 = ["T5", "T7", "T10", "T12", "后续"]

    g2_weights = np.array([0.52, 0.48])
    e2_green = np.outer(g2_weights, np.array([0.013, 0.004, 0.0025, 0.0018, 0.0]))

    n_grey_2 = 42
    gy2_w = rng.lognormal(mean=-0.25, sigma=0.70, size=n_grey_2)
    gy2_w /= gy2_w.sum()
    e2_grey = np.column_stack([
        (gy2_w * rng.uniform(0.7, 1.3, size=n_grey_2)) / (gy2_w * rng.uniform(0.7, 1.3, size=n_grey_2)).sum() * 0.195,
        gy2_w * 0.062,
        gy2_w * 0.054,
        gy2_w * 0.043,
        np.zeros(n_grey_2),
    ])
    # Re-normalize first column accurately for smooth flow consistency
    col0_w = gy2_w * rng.uniform(0.75, 1.25, size=n_grey_2)
    e2_grey[:, 0] = col0_w / col0_w.sum() * 0.195

    r2_w = np.array([0.55, 0.45])
    e2_red = np.outer(r2_w, np.array([0.004, 0.0015, 0.0022, 0.0015, 0.0]))

    _draw_stacked_alluvial(ax_e2, stages_e2, e2_green, e2_grey, e2_red, e_colors, bar_width=0.58)
    ax_e2.set_ylim(0, 0.25)
    ax_e2.set_yticks([0.00, 0.05, 0.10, 0.15, 0.20, 0.25])
    ax_e2.set_ylabel("占总信号比例 (%)", fontsize=10.0, labelpad=4)

    leg_e2 = fig.legend(
        handles=handles_e,
        title="实验验证:",
        loc="center left",
        bbox_to_anchor=(0.718, 0.130),
        frameon=False,
        handletextpad=0.38,
        labelspacing=0.36,
        fontsize=9.2,
        title_fontsize=9.6,
    )
    leg_e2._legend_box.align = "left"

    # =========================================================================
    # Panel letters a, b, c, d, e (bold lowercase Nature style)
    # =========================================================================
    panel_tags = [
        ("a", 0.006, 0.980),
        ("b", 0.314, 0.980),
        ("c", 0.568, 0.980),
        ("d", 0.006, 0.542),
        ("e", 0.006, 0.244),
    ]
    for txt, px, py in panel_tags:
        fig.text(px, py, txt, ha="left", va="top", fontsize=14.0, fontweight="bold", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
