# -*- coding: utf-8 -*-
"""
d08965 - Multi-panel high-density flow scatter, contour, histogram & bar composite figure.
1:1 pure-code matplotlib replication with full Chinese localization and domain desensitization.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle, Ellipse, Circle
import numpy as np
from scipy.ndimage import gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _resolve_theme():
    """Return theme color dictionary respecting NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        c_red = pal[0]
        c_blue = pal[1]
        c_orange = pal[2]
        c_purple = pal[3]
        c_dark = pal[4]
        c_gray = pal[5]
        c_red_dark = pal[0]
        c_orange_dark = pal[2]
        c_hist_bg = pal[5]
        c_contour = pal[4]
        c_expr_cmap = LinearSegmentedColormap.from_list(
            "expr_theme", ["#EBE8E9", pal[3], pal[1]], N=256
        )
        c_pseudo_cmap = LinearSegmentedColormap.from_list(
            "pseudo_theme", ["#FFFFFF", pal[3], pal[1], pal[2], pal[0]], N=256
        )
    else:
        c_red = "#E63E32"
        c_red_dark = "#E0261F"
        c_orange = "#F3784A"
        c_orange_dark = "#E66E24"
        c_blue = "#406BEF"
        c_purple = "#8C63D6"
        c_dark = "#181818"
        c_gray = "#8F8F92"
        c_hist_bg = "#5E5E60"
        c_contour = "#2E2E30"
        c_expr_cmap = LinearSegmentedColormap.from_list(
            "expr_ref", ["#D5D2D6", "#9D8BC4", "#5C3E99", "#3B2072"], N=256
        )
        c_pseudo_cmap = LinearSegmentedColormap.from_list(
            "pseudo_ref",
            ["#FFFFFF", "#1210C0", "#0080F0", "#00E0C8", "#D0F020", "#FFA000", "#DC1400"],
            N=256,
        )

    if cmap_env:
        base_cm = plt.get_cmap(cmap_env)
        c_expr_cmap = base_cm
        c_pseudo_cmap = base_cm
        if not has_pal:
            c_red = matplotlib.colors.to_hex(base_cm(0.85))
            c_orange = matplotlib.colors.to_hex(base_cm(0.65))
            c_blue = matplotlib.colors.to_hex(base_cm(0.25))
            c_purple = matplotlib.colors.to_hex(base_cm(0.45))

    return {
        "has_pal": has_pal or bool(cmap_env),
        "red": c_red,
        "red_dark": c_red_dark,
        "orange": c_orange,
        "orange_dark": c_orange_dark,
        "blue": c_blue,
        "purple": c_purple,
        "dark": c_dark,
        "gray": c_gray,
        "hist_bg": c_hist_bg,
        "contour": c_contour,
        "expr_cmap": c_expr_cmap,
        "pseudo_cmap": c_pseudo_cmap,
        "bar_orange": "#F29635" if not has_pal else c_orange,
        "bar_blue": "#5A9AF0" if not has_pal else c_blue,
        "bar_black": "#111111" if not has_pal else c_dark,
        "bar_gray": "#8D8D90" if not has_pal else c_gray,
        "bar_gray_lt": "#B6B5B7" if not has_pal else c_gray,
        "umap_bg": "#D3D1D5" if not has_pal else "#DCDFE4",
        "gate_bg": "#3A3A3C" if not has_pal else c_dark,
    }


def _clean_ax(ax, left=True, bottom=True, lw=0.65, color="#1A1A1A"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    ax.spines["left"].set_linewidth(lw)
    ax.spines["bottom"].set_linewidth(lw)
    ax.spines["left"].set_color(color)
    ax.spines["bottom"].set_color(color)
    ax.set_xticks([])
    ax.set_yticks([])


def _box_ax(ax, lw=0.58, color="#1A1A1A"):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(lw)
        sp.set_color(color)
    ax.set_xticks([])
    ax.set_yticks([])


def _density_grid(x, y, xlim=(0, 100), ylim=(0, 100), bins=84, sigma=2.1):
    H, xe, ye = np.histogram2d(x, y, bins=bins, range=[xlim, ylim])
    H = gaussian_filter(H.T, sigma=sigma)
    xc = 0.5 * (xe[:-1] + xe[1:])
    yc = 0.5 * (ye[:-1] + ye[1:])
    return xc, yc, H


def _plot_flow_contour(
    ax, x, y, xlim=(0, 100), ylim=(0, 100), levels=8,
    color="#222224", lw=0.45, alpha_dots=0.22, dot_size=0.45,
    dot_color="#222224", bins=80, sigma=2.0, n_dots=450, rng=None,
    overlay_x=None, overlay_y=None, overlay_color="#E63E32", overlay_size=0.6, overlay_alpha=0.55,
):
    xc, yc, H = _density_grid(x, y, xlim=xlim, ylim=ylim, bins=bins, sigma=sigma)
    hmax = H.max()
    if hmax > 0:
        lvls = np.linspace(hmax * 0.08, hmax * 0.96, levels)
        ax.contour(xc, yc, H, levels=lvls, colors=[color], linewidths=lw, alpha=0.85, zorder=2)
    if n_dots > 0 and len(x) > 0:
        if rng is not None and len(x) > n_dots:
            idx = rng.choice(len(x), size=n_dots, replace=False)
            xd, yd = x[idx], y[idx]
        else:
            xd, yd = x[:n_dots], y[:n_dots]
        ax.scatter(xd, yd, s=dot_size, c=dot_color, alpha=alpha_dots, linewidths=0, rasterized=True, zorder=1)
    if overlay_x is not None and overlay_y is not None:
        ax.scatter(
            overlay_x, overlay_y, s=overlay_size, c=overlay_color,
            alpha=overlay_alpha, linewidths=0, rasterized=True, zorder=3,
        )
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)


def _plot_pseudocolor(ax, x, y, cmap, xlim=(0, 100), ylim=(0, 100), bins=90, sigma=1.7):
    xc, yc, H = _density_grid(x, y, xlim=xlim, ylim=ylim, bins=bins, sigma=sigma)
    hmax = H.max()
    Hn = H / (hmax + 1e-12)
    # Apply slight non-linearity so mid-low density shows rich cyan/blue ring
    Hn = np.power(np.clip(Hn, 0, 1), 0.58)
    Hn[Hn < 0.06] = np.nan
    ax.imshow(
        Hn, origin="lower", extent=[xlim[0], xlim[1], ylim[0], ylim[1]],
        cmap=cmap, aspect="auto", interpolation="bilinear", vmin=0.05, vmax=1.0, zorder=2,
    )
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)


def _sample_blob(rng, cx, cy, sx, sy, n, rho=0.0):
    cov = np.array([[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]])
    pts = rng.multivariate_normal([cx, cy], cov, size=n)
    return pts[:, 0], pts[:, 1]


def _make_umap_shape(rng, n=5600):
    # Compact kidney/crescent silhouette closely matching reference panel a
    c1x, c1y = _sample_blob(rng, 0.45, 0.50, 0.13, 0.19, int(n * 0.46), rho=0.28)
    c2x, c2y = _sample_blob(rng, 0.66, 0.36, 0.11, 0.12, int(n * 0.27), rho=-0.30)
    c3x, c3y = _sample_blob(rng, 0.38, 0.72, 0.085, 0.10, int(n * 0.12), rho=0.15)
    c4x, c4y = _sample_blob(rng, 0.74, 0.61, 0.070, 0.09, int(n * 0.09), rho=0.35)
    rem = n - int(n * 0.46) - int(n * 0.27) - int(n * 0.12) - int(n * 0.09)
    c5x, c5y = _sample_blob(rng, 0.22, 0.40, 0.050, 0.075, rem, rho=0.05)
    x = np.concatenate([c1x, c2x, c3x, c4x, c5x])
    y = np.concatenate([c1y, c2y, c3y, c4y, c5y])
    x = np.clip(x, 0.06, 0.94)
    y = np.clip(y, 0.06, 0.94)
    return x, y


def _add_panel_letter(fig, x, y, ch):
    fig.text(x, y, ch, fontsize=10.5, fontweight="bold", ha="left", va="top", color="#000000")


def _draw_sig_bracket(ax, x1, x2, y, h, text, fs=5.2, lw=0.6):
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], color="#111111", lw=lw, clip_on=False)
    ax.text(
        0.5 * (x1 + x2), y + h + 0.015 * (ax.get_ylim()[1] - ax.get_ylim()[0]),
        text, fontsize=fs, ha="center", va="bottom", color="#111111", clip_on=False,
    )


def _draw_bar_with_dots(
    ax, vals, colors, ylim, yticks, ylabel=None, markers=None, edge_colors=None,
    brackets=None, rng=None, bar_w=0.60, jitter=0.14, dot_size=6.5, lw=0.62,
    y_label_pad=2.0,
):
    n = len(vals)
    xs = np.arange(n)
    means = [float(np.mean(v)) for v in vals]
    for i in range(n):
        ec = "#111111" if edge_colors is None else edge_colors[i]
        ax.bar(
            xs[i], means[i], width=bar_w, color=colors[i],
            edgecolor=ec, linewidth=0.62, zorder=2,
        )
        m = "o" if markers is None else markers[i]
        yv = np.asarray(vals[i], dtype=float)
        if rng is None:
            jit = np.linspace(-jitter, jitter, len(yv)) if len(yv) > 1 else np.array([0.0])
        else:
            jit = rng.uniform(-jitter, jitter, size=len(yv))
        dot_fc = "#111111"
        dot_ec = "#FFFFFF"
        if colors[i] in ("#111111", "#181818"):
            # Open circles on top of black bars so points above bar remain visible
            dot_fc = "none"
            dot_ec = "#111111"
        ax.scatter(
            xs[i] + jit, yv, s=dot_size, marker=m,
            facecolors=dot_fc, edgecolors=dot_ec if colors[i] in ("#111111", "#181818") else "none",
            linewidths=0.45, zorder=4, clip_on=False,
        )
        # Re-plot black marker inside white/colored bars clearly
        if colors[i] not in ("#111111", "#181818"):
            ax.scatter(xs[i] + jit, yv, s=dot_size, marker=m, c="#111111", linewidths=0, zorder=4, clip_on=False)

    ax.set_xlim(-0.58, n - 0.42)
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.tick_params(axis="y", labelsize=5.3, length=2.2, width=0.55, pad=1.5)
    ax.set_xticks([])
    _clean_ax(ax, left=True, bottom=True, lw=lw)
    ax.tick_params(axis="y", which="both", left=True, labelleft=True)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=5.6, labelpad=y_label_pad, color="#111111")
    if brackets:
        for (i1, i2, y_pos, h_bar, txt) in brackets:
            _draw_sig_bracket(ax, i1, i2, y_pos, h_bar, txt, fs=5.0, lw=0.55)


def build_figure(out_png: Path):
    rng = np.random.default_rng(202604)
    th = _resolve_theme()

    # Exact reference aspect ratio: 1697 x 2244 -> 0.7562
    fig = plt.figure(figsize=(10.2, 13.5), facecolor="#FFFFFF")
    fig_w, fig_h = fig.get_size_inches()

    # Invisible full-bleed anchor so bbox_inches="tight" preserves exact aspect ratio
    bg_anchor = fig.add_axes([0.002, 0.002, 0.996, 0.996], frameon=False)
    bg_anchor.set_xticks([])
    bg_anchor.set_yticks([])
    bg_anchor.patch.set_alpha(0.0)

    # =========================================================================
    # PANEL a: 2x2 UMAP / Manifold expression maps (top-left)
    # =========================================================================
    _add_panel_letter(fig, 0.006, 0.990, "a")
    ux, uy = _make_umap_shape(rng, n=5600)
    expr_defs = [
        (0.036, 0.880, "指标A", 1.5, [0, 0.5, 1.0, 1.5],
         np.clip(rng.exponential(0.18, len(ux)) * ((ux < 0.50) & (uy < 0.55)) + rng.exponential(0.05, len(ux)), 0, 1.5)),
        (0.158, 0.880, "指标B", 3.0, [0, 1, 2, 3],
         np.clip(2.4 * np.exp(-(((ux - 0.58) / 0.25) ** 2 + ((uy - 0.42) / 0.28) ** 2)) + rng.normal(0, 0.35, len(ux)), 0, 3.0)),
        (0.036, 0.785, "指标C", 1.5, [0, 0.5, 1.0, 1.5],
         np.clip(rng.exponential(0.15, len(ux)) * ((ux < 0.45) & (uy < 0.52)) + rng.exponential(0.04, len(ux)), 0, 1.5)),
        (0.158, 0.785, "指标D", 2.0, [0, 0.5, 1.0, 1.5, 2.0],
         np.clip(1.65 * np.exp(-(((ux - 0.74) / 0.14) ** 2 + ((uy - 0.48) / 0.22) ** 2)) + rng.exponential(0.08, len(ux)), 0, 2.0)),
    ]
    # Boost sparse bright points in panel A/C/D like reference
    expr_defs[0][5][rng.choice(len(ux), 220, replace=False)] = rng.uniform(0.7, 1.45, 220)
    expr_defs[2][5][rng.choice(len(ux), 180, replace=False)] = rng.uniform(0.6, 1.38, 180)
    expr_defs[1][5][expr_defs[1][5] < 0.55] = 0.0

    for (ax_l, ax_b, title, vmax, ticks, vals) in expr_defs:
        ax = fig.add_axes([ax_l, ax_b, 0.098, 0.082])
        low_mask = vals < (0.14 * vmax)
        ax.scatter(ux[low_mask], uy[low_mask], s=0.9, c=th["umap_bg"], linewidths=0, rasterized=True, zorder=1)
        order = np.argsort(vals[~low_mask])
        hi_x = ux[~low_mask][order]
        hi_y = uy[~low_mask][order]
        hi_v = vals[~low_mask][order]
        sc = ax.scatter(
            hi_x, hi_y, c=hi_v, cmap=th["expr_cmap"], vmin=0, vmax=vmax,
            s=1.25, linewidths=0, rasterized=True, zorder=2,
        )
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(title, fontsize=6.4, fontweight="bold", pad=1.5, style="italic", color="#111111")

        # Tiny colorbar
        cax = fig.add_axes([ax_l + 0.099, ax_b + 0.012, 0.007, 0.036])
        cb = plt.colorbar(sc, cax=cax)
        cb.outline.set_linewidth(0.35)
        cb.set_ticks([ticks[0], ticks[-1]] if len(ticks) > 3 else ticks)
        cb.ax.tick_params(labelsize=4.5, length=1.2, width=0.35, pad=1.0)
        # Keep ref tick style (1.5 / 3 / 1.5 / 2)
        if vmax == 3.0:
            cb.set_ticks([0, 3])
        elif vmax == 2.0:
            cb.set_ticks([0, 1, 2])
        else:
            cb.set_ticks([0, 1.5])

    # Shared outer axes for panel a
    a_frame = fig.add_axes([0.030, 0.778, 0.240, 0.195], frameon=False)
    a_frame.set_xticks([])
    a_frame.set_yticks([])
    a_frame.plot([0, 0, 1], [1, 0, 0], color="#111111", lw=0.72, clip_on=False)
    a_frame.set_xlim(0, 1)
    a_frame.set_ylim(0, 1)
    fig.text(0.150, 0.768, "投影维1", fontsize=6.2, ha="center", va="top")
    fig.text(0.018, 0.876, "投影维2", fontsize=6.2, ha="center", va="center", rotation=90)

    # =========================================================================
    # PANEL b: 2x2 contour + red overlay plots
    # =========================================================================
    _add_panel_letter(fig, 0.282, 0.990, "b")
    fig.text(0.305, 0.962, r"群G1$^+$", fontsize=6.8, ha="left", va="bottom", fontweight="bold")

    # Shared underlying data
    b_x1, b_y1 = _sample_blob(rng, 58, 42, 11, 14, 2400, rho=0.25)
    b_rx1, b_ry1 = _sample_blob(rng, 30, 62, 4.5, 7.5, 420, rho=0.1)
    b_x2, b_y2 = _sample_blob(rng, 52, 46, 10, 13, 2400, rho=0.35)
    b_rx2, b_ry2 = _sample_blob(rng, 68, 52, 5.0, 9.0, 520, rho=0.25)

    ax_b1 = fig.add_axes([0.312, 0.880, 0.072, 0.074])
    _plot_flow_contour(ax_b1, b_x1, b_y1, overlay_x=b_rx1, overlay_y=b_ry1,
                       color=th["contour"], dot_color=th["contour"], overlay_color=th["red"], rng=rng, n_dots=500)
    ax_b1.add_patch(Rectangle((20, 48), 20, 28, fill=False, edgecolor=th["red"], lw=0.85, zorder=5))
    ax_b1.set_ylabel("通道1", fontsize=5.8, labelpad=1.5)
    ax_b1.set_xlabel("通道2", fontsize=5.8, labelpad=1.2)
    _clean_ax(ax_b1)

    ax_b2 = fig.add_axes([0.415, 0.880, 0.072, 0.074])
    _plot_flow_contour(ax_b2, b_x2, b_y2, overlay_x=b_rx2, overlay_y=b_ry2,
                       color=th["contour"], dot_color=th["contour"], overlay_color=th["red"], rng=rng, n_dots=650, levels=0)
    ax_b2.set_ylabel("通道3", fontsize=5.8, labelpad=1.5)
    ax_b2.set_xlabel("通道4", fontsize=5.8, labelpad=1.2)
    _clean_ax(ax_b2)

    b_x3, b_y3 = _sample_blob(rng, 58, 38, 12, 12, 2400, rho=0.2)
    b_rx3, b_ry3 = _sample_blob(rng, 30, 58, 4.5, 8.5, 420, rho=0.1)
    ax_b3 = fig.add_axes([0.312, 0.785, 0.072, 0.074])
    _plot_flow_contour(ax_b3, b_x3, b_y3, overlay_x=b_rx3, overlay_y=b_ry3,
                       color=th["contour"], dot_color=th["contour"], overlay_color=th["red"], rng=rng, n_dots=500)
    ax_b3.add_patch(Rectangle((20, 42), 20, 32, fill=False, edgecolor=th["red"], lw=0.85, zorder=5))
    ax_b3.set_ylabel("通道5", fontsize=5.8, labelpad=1.5)
    ax_b3.set_xlabel("通道2", fontsize=5.8, labelpad=1.2)
    _clean_ax(ax_b3)

    ax_b4 = fig.add_axes([0.415, 0.785, 0.072, 0.074])
    _plot_flow_contour(ax_b4, b_x2, b_y2, overlay_x=b_rx2 + rng.normal(0, 1.5, len(b_rx2)),
                       overlay_y=b_ry2 + rng.normal(0, 1.5, len(b_ry2)),
                       color=th["contour"], dot_color=th["contour"], overlay_color=th["red"], rng=rng, n_dots=650, levels=0)
    ax_b4.set_ylabel("通道3", fontsize=5.8, labelpad=1.5)
    ax_b4.set_xlabel("通道4", fontsize=5.8, labelpad=1.2)
    _clean_ax(ax_b4)

    # =========================================================================
    # PANEL c: 2x1 stacked gating plots
    # =========================================================================
    _add_panel_letter(fig, 0.502, 0.990, "c")
    c_x = np.concatenate([_sample_blob(rng, 42, 62, 7.5, 8.5, 1600, rho=0.2)[0],
                          _sample_blob(rng, 58, 50, 9.0, 7.5, 1100, rho=-0.15)[0]])
    c_y = np.concatenate([_sample_blob(rng, 42, 62, 7.5, 8.5, 1600, rho=0.2)[1],
                          _sample_blob(rng, 58, 50, 9.0, 7.5, 1100, rho=-0.15)[1]])
    ax_c1 = fig.add_axes([0.525, 0.880, 0.076, 0.074])
    _plot_flow_contour(ax_c1, c_x, c_y, color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=350)
    ax_c1.add_patch(Polygon([(22, 54), (48, 54), (50, 82), (22, 82)], fill=False, edgecolor=th["red"], lw=0.85, zorder=5))
    ax_c1.add_patch(Polygon([(42, 42), (78, 36), (82, 58), (50, 62)], fill=False, edgecolor=th["dark"], lw=0.85, zorder=5))
    ax_c1.text(10, 85, "簇A 37.3", fontsize=5.2, color="#111111", va="bottom")
    ax_c1.text(65, 28, "簇B\n16.1", fontsize=5.0, color="#111111", ha="center", va="top")
    ax_c1.set_ylabel("通道6", fontsize=5.8, labelpad=1.5)
    ax_c1.set_xlabel("通道7", fontsize=5.8, labelpad=1.2)
    _clean_ax(ax_c1)

    c2_gx, c2_gy = _sample_blob(rng, 68, 58, 10, 10, 1500, rho=0.35)
    c2_rx, c2_ry = _sample_blob(rng, 30, 56, 6.5, 9.0, 550, rho=0.1)
    ax_c2 = fig.add_axes([0.525, 0.785, 0.076, 0.074])
    _plot_flow_contour(ax_c2, c2_gx, c2_gy, overlay_x=c2_rx, overlay_y=c2_ry,
                       color=th["gray"], dot_color=th["gray"], overlay_color=th["red"],
                       levels=0, n_dots=700, overlay_alpha=0.35, rng=rng)
    ax_c2.add_patch(Rectangle((6, 56), 28, 36, fill=False, edgecolor=th["red"], lw=0.85, zorder=5))
    ax_c2.add_patch(Rectangle((6, 12), 28, 38, fill=False, edgecolor=th["dark"], lw=0.85, zorder=5))
    ax_c2.text(20, 74, "簇A", fontsize=5.3, ha="center", va="center", color="#111111")
    ax_c2.text(20, 31, "簇B", fontsize=5.3, ha="center", va="center", color="#111111")
    ax_c2.set_ylabel("通道5", fontsize=5.8, labelpad=1.5)
    ax_c2.set_xlabel("通道1", fontsize=5.8, labelpad=1.2)
    _clean_ax(ax_c2)

    # =========================================================================
    # PANEL d: Gating tree -> 3 contour plots + stacked density curves
    # =========================================================================
    _add_panel_letter(fig, 0.618, 0.990, "d")
    ax_d0 = fig.add_axes([0.650, 0.886, 0.088, 0.074])
    d0_x = np.concatenate([_sample_blob(rng, 44, 58, 7.5, 7.0, 1500)[0],
                           _sample_blob(rng, 68, 44, 8.0, 7.0, 1100)[0]])
    d0_y = np.concatenate([_sample_blob(rng, 44, 58, 7.5, 7.0, 1500)[1],
                           _sample_blob(rng, 68, 44, 8.0, 7.0, 1100)[1]])
    _plot_flow_contour(ax_d0, d0_x, d0_y, color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=400)
    # Red, orange, blue subgates
    ax_d0.add_patch(Polygon([(20, 52), (48, 52), (48, 82), (20, 82)], fill=False, edgecolor=th["red"], lw=0.85, zorder=5))
    ax_d0.add_patch(Polygon([(46, 46), (62, 46), (62, 66), (46, 66)], fill=False, edgecolor=th["orange"], lw=0.85, zorder=5))
    ax_d0.add_patch(Polygon([(52, 30), (90, 30), (90, 52), (52, 52)], fill=False, edgecolor=th["blue"], lw=0.85, zorder=5))
    ax_d0.text(38, 86, "簇A", fontsize=5.2, color="#111111", ha="center")
    ax_d0.text(85, 57, "簇B", fontsize=5.2, color="#111111", ha="center", va="bottom")
    ax_d0.set_ylabel("通道6", fontsize=5.8, labelpad=1.5)
    ax_d0.set_xlabel("通道7", fontsize=5.8, labelpad=1.2)
    _clean_ax(ax_d0)

    # Bottom 3 plots in panel d
    d_bot_specs = [
        (0.635, "簇A低", "50.4", 58, 52, th["red"], (0.678, 0.922)),
        (0.718, "簇A中", "6.41", 32, 36, th["orange"], (0.700, 0.918)),
        (0.801, "簇B", "0.15", 22, 30, th["blue"], (0.715, 0.908)),
    ]
    for idx, (ax_l, title, pct, cx, cy, col, arr_start) in enumerate(d_bot_specs):
        ax = fig.add_axes([ax_l, 0.785, 0.072, 0.068])
        bx, by = _sample_blob(rng, 25, 34, 8, 9, 1400, rho=0.2)
        tx, ty = _sample_blob(rng, cx, cy, 7.5, 8.5, int(600 if idx == 0 else (180 if idx == 1 else 45)), rho=0.1)
        _plot_flow_contour(ax, np.concatenate([bx, tx]), np.concatenate([by, ty]),
                           color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=480, levels=7)
        ax.add_patch(Rectangle((46, 20), 46, 62, fill=False, edgecolor="#111111", lw=0.72, zorder=5))
        ax.text(6, 94, title, fontsize=5.2, va="top", ha="left", color="#111111")
        ax.text(68, 12, pct, fontsize=5.2, va="center", ha="center", color="#111111")
        _clean_ax(ax)
        if idx == 0:
            ax.set_ylabel("通道4", fontsize=5.6, labelpad=1.5)
        if idx == 1:
            ax.set_xlabel("探针信号", fontsize=5.6, labelpad=1.8)
        # Arrow from d0 gate to this subplot
        fig.add_artist(FancyArrowPatch(
            arr_start, (ax_l + 0.036, 0.855), transform=fig.transFigure,
            arrowstyle="-|>,head_length=3.2,head_width=2.0",
            color=col, lw=0.85, zorder=10,
        ))

    # Top-right stacked normalized density curves (panel d)
    xx = np.linspace(0, 10, 240)
    def _gauss(m, s):
        g = np.exp(-0.5 * ((xx - m) / s) ** 2)
        return g / g.max() * 100.0

    # Legend above curves
    leg_d = [
        (0.840, 0.978, th["red"], "-", "簇A低"),
        (0.922, 0.978, th["blue"], "-", "簇B"),
        (0.840, 0.964, th["orange"], "-", "簇A中"),
        (0.922, 0.964, "#5A5A5C", "--", "对照"),
    ]
    for (lx, ly, lc, ls, lt) in leg_d:
        fig.lines.append(matplotlib.lines.Line2D([lx - 0.018, lx - 0.004], [ly, ly],
                                                 color=lc, lw=1.0, ls=ls, transform=fig.transFigure))
        fig.text(lx, ly, lt, fontsize=5.1, va="center", ha="left", color="#111111")

    ax_dh1 = fig.add_axes([0.818, 0.916, 0.168, 0.038])
    ax_dh1.plot(xx, _gauss(4.2, 0.95), color="#5A5A5C", ls="--", lw=0.85)
    ax_dh1.plot(xx, _gauss(5.6, 0.75), color=th["red"], lw=0.95)
    ax_dh1.plot(xx, _gauss(6.4, 0.65), color=th["orange"], lw=0.95)
    ax_dh1.plot(xx, _gauss(7.1, 0.62), color=th["blue"], lw=0.95)
    ax_dh1.text(10.1, 96, "指标C", fontsize=5.5, ha="right", va="top", fontweight="bold")
    ax_dh1.set_xlim(0.5, 10.4)
    ax_dh1.set_ylim(0, 114)
    ax_dh1.set_yticks([0, 100])
    ax_dh1.tick_params(axis="y", labelsize=4.8, length=1.8, pad=1.0)
    _clean_ax(ax_dh1, left=True, bottom=True)
    ax_dh1.tick_params(axis="y", left=True, labelleft=True)

    ax_dh2 = fig.add_axes([0.818, 0.870, 0.168, 0.038])
    ax_dh2.plot(xx, _gauss(3.2, 0.92), color="#5A5A5C", ls="--", lw=0.85)
    ax_dh2.plot(xx, _gauss(6.0, 0.70), color=th["red"], lw=0.95)
    ax_dh2.plot(xx, _gauss(6.5, 0.62), color=th["orange"], lw=0.95)
    ax_dh2.plot(xx, _gauss(7.2, 0.58), color=th["blue"], lw=0.95)
    ax_dh2.text(10.1, 96, "指标D", fontsize=5.5, ha="right", va="top", fontweight="bold")
    ax_dh2.set_xlim(0.5, 10.4)
    ax_dh2.set_ylim(0, 114)
    ax_dh2.set_yticks([0, 100])
    ax_dh2.tick_params(axis="y", labelsize=4.8, length=1.8, pad=1.0)
    _clean_ax(ax_dh2, left=True, bottom=True)
    ax_dh2.tick_params(axis="y", left=True, labelleft=True)
    fig.text(0.793, 0.912, "占峰值 (%)", fontsize=5.4, ha="center", va="center", rotation=90)

    # =========================================================================
    # PANEL e: Gating strategy (left middle)
    # =========================================================================
    _add_panel_letter(fig, 0.006, 0.758, "e")
    ax_e0 = fig.add_axes([0.070, 0.706, 0.068, 0.044])
    e0_x = np.concatenate([_sample_blob(rng, 45, 76, 15, 5.5, 800)[0],
                           _sample_blob(rng, 45, 24, 15, 5.5, 800)[0]])
    e0_y = np.concatenate([_sample_blob(rng, 45, 76, 15, 5.5, 800)[1],
                           _sample_blob(rng, 45, 24, 15, 5.5, 800)[1]])
    _plot_flow_contour(ax_e0, e0_x, e0_y, levels=0, n_dots=900, dot_color=th["contour"], alpha_dots=0.25)
    ax_e0.add_patch(Rectangle((12, 56), 76, 36, fill=False, edgecolor="#111111", lw=0.72))
    ax_e0.add_patch(Rectangle((12, 8), 76, 36, fill=False, edgecolor="#111111", lw=0.72))
    ax_e0.text(14, 74, "组A", fontsize=5.1, va="center", ha="left")
    ax_e0.text(14, 26, "组B", fontsize=5.1, va="center", ha="left")
    ax_e0.set_title("有效集", fontsize=5.6, pad=1.2)
    ax_e0.set_ylabel("标记信号", fontsize=5.2, labelpad=1.2)
    ax_e0.set_xlabel("散射幅", fontsize=5.2, labelpad=1.0)
    _clean_ax(ax_e0)

    e_rows = [
        (0.650, "组A", "39.8", 40, 48, 35, 38),
        (0.594, "组B", "92.3", 55, 62, 32, 32),
    ]
    for ri, (yb, gname, pct, c1x, c1y, c2x, c2y) in enumerate(e_rows):
        ax_el = fig.add_axes([0.025, yb, 0.068, 0.044])
        elx = np.concatenate([_sample_blob(rng, 22, 24, 6, 8, 900)[0], _sample_blob(rng, 68, 22, 7, 7, 700)[0]])
        ely = np.concatenate([_sample_blob(rng, 22, 24, 6, 8, 900)[1], _sample_blob(rng, 68, 22, 7, 7, 700)[1]])
        _plot_flow_contour(ax_el, elx, ely, color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=350, levels=6)
        ax_el.add_patch(Rectangle((12, 36), 34, 48, fill=False, edgecolor="#111111", lw=0.72))
        ax_el.set_title(gname, fontsize=5.2, loc="left", pad=1.2)
        _clean_ax(ax_el)

        ax_er = fig.add_axes([0.125, yb, 0.068, 0.044])
        erx = _sample_blob(rng, c1x, c1y, 9, 10, 1400)[0]
        ery = _sample_blob(rng, c1x, c1y, 9, 10, 1400)[1]
        _plot_flow_contour(ax_er, erx, ery, color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=350, levels=6)
        ax_er.add_patch(Rectangle((18, 20), 42, 62, fill=False, edgecolor="#111111", lw=0.72))
        ax_er.text(21, 14, pct, fontsize=5.1, va="top", ha="left")
        _clean_ax(ax_er)

        if ri == 1:
            ax_el.set_ylabel("通道6", fontsize=5.2, labelpad=1.2)
            ax_el.set_xlabel("通道8", fontsize=5.2, labelpad=1.0)
            ax_er.set_ylabel("通道6", fontsize=5.2, labelpad=1.2)
            ax_er.set_xlabel("通道9", fontsize=5.2, labelpad=1.0)

        fig.add_artist(FancyArrowPatch(
            (0.062, yb + 0.032), (0.124, yb + 0.032), transform=fig.transFigure,
            arrowstyle="-|>,head_length=2.8,head_width=1.8", color="#111111", lw=0.7,
        ))

    # =========================================================================
    # PANEL g: Bar chart with vertical dashed dividers
    # =========================================================================
    _add_panel_letter(fig, 0.006, 0.576, "g")
    ax_g = fig.add_axes([0.045, 0.492, 0.145, 0.068])
    g_vals = [
        [2, 3, 5, 8, 12],
        [92, 95, 97, 98, 99, 94, 96, 99, 97, 98],
        [15, 22, 28, 32, 38, 46, 52],
        [30, 38, 46, 58, 65, 82],
        [5, 8, 12, 16, 22],
    ]
    g_cols = [th["bar_gray"], th["red_dark"], th["orange"], th["orange_dark"], th["bar_gray_lt"]]
    _draw_bar_with_dots(
        ax_g, g_vals, g_cols, ylim=(0, 108), yticks=[0, 20, 40, 60, 80, 100],
        ylabel=r"3$^+$4$^+$占比 (%)",
        brackets=[(1, 2, 102, 4, "<0.0001"), (0, 3, 114, 4, "0.0219")],
        rng=rng, bar_w=0.68, dot_size=4.8,
        edge_colors=["none"] * 5,
    )
    ax_g.axvline(2.5, color="#333333", ls="--", lw=0.65)
    ax_g.axvline(3.5, color="#333333", ls="--", lw=0.65)
    ax_g.text(1.0, 134, "组A", fontsize=5.1, ha="center", va="bottom", clip_on=False)
    ax_g.text(3.0, 134, "组B", fontsize=5.1, ha="center", va="bottom", clip_on=False)
    ax_g.text(4.0, 134, "组C", fontsize=5.1, ha="center", va="bottom", clip_on=False)
    ax_g.set_xticks([0, 1, 2, 3, 4])
    ax_g.set_xticklabels(["基线", "状态H", "工况甲", "工况乙", "状态L"], fontsize=4.8, rotation=32, ha="right")
    ax_g.tick_params(axis="x", length=0, pad=1.0)

    # =========================================================================
    # PANEL f: 5x5 matrix (3 flow contour plots + 2 stacked filled histograms)
    # =========================================================================
    _add_panel_letter(fig, 0.214, 0.758, "f")
    fig.text(0.292, 0.742, r"群S1$^+$8$^-$9$^-$", fontsize=6.2, fontweight="bold", ha="left", va="bottom")

    f_rows = [
        ("组A\n工况甲", [(62.5, 32.8), (60.1, 38.7), (30.2, 66.4)], (3.8, 6.2, "3,179", "1,812"), (4.0, 6.4, "3,816", "2,529"), True),
        ("组B\n工况甲", [(83.1, 15.5), (84.7, 14.3), (71.8, 26.8)], (3.6, 6.3, "3,256", "1,582"), (3.7, 6.5, "4,432", "2,311"), True),
        ("组A\n状态H",  [(91.4, 7.12), (89.8, 7.75), (91.8, 7.52)], (4.8, 5.8, "1,181", "938"),  (4.9, 5.9, "1,098", "747"),  True),
        ("组A\n基线",   [(1.35, 96.5), (1.32, 96.8), (2.12, 93.6)], (4.1, 4.9, "446", "329"),    (4.3, 5.4, "744", "595"),    False),
        ("组C\n状态L",  [(2.00, 93.8), (3.20, 95.2), (2.62, 93.7)], (4.3, 4.8, "5,511", "3,786"),(4.4, 4.9, "12,941","9,026"), False),
    ]
    f_col_x = [0.292, 0.391, 0.490]
    f_hist_x = [0.588, 0.684]
    f_w = 0.088
    f_h = 0.044
    f_row_y = [0.692, 0.640, 0.588, 0.536, 0.484]

    for ri, (rlabel, gates, h1, h2, high_up) in enumerate(f_rows):
        yb = f_row_y[ri]
        fig.text(0.278, yb + f_h * 0.5, rlabel, fontsize=5.3, ha="right", va="center", linespacing=1.15)
        for ci in range(3):
            ax = fig.add_axes([f_col_x[ci], yb, f_w, f_h])
            p_hi, p_lo = gates[ci]
            n_hi = max(80, int(1400 * p_hi / 100.0))
            n_lo = max(80, int(1400 * p_lo / 100.0))
            hi_cx = 56 if ci == 0 else (48 if ci == 1 else 42)
            lo_cx = 40 if ci == 0 else (46 if ci == 1 else 48)
            ux_hi, uy_hi = _sample_blob(rng, hi_cx, 66, 9, 10, n_hi, rho=-0.35)
            ux_lo, uy_lo = _sample_blob(rng, lo_cx, 28, 9, 8, n_lo, rho=-0.15)
            _plot_flow_contour(
                ax, np.concatenate([ux_hi, ux_lo]), np.concatenate([uy_hi, uy_lo]),
                color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=580,
                alpha_dots=0.28, levels=7, bins=64, sigma=1.8,
            )
            # Red upper gate and black lower gate
            ax.add_patch(Polygon([(2, 50), (40, 50), (96, 50), (96, 96), (2, 96)],
                                 fill=False, edgecolor=th["red"], lw=0.72, zorder=5))
            ax.add_patch(Polygon([(2, 2), (56, 2), (56, 36), (36, 50), (2, 50)],
                                 fill=False, edgecolor="#111111", lw=0.72, zorder=5))
            ax.text(8, 88 if p_hi < 50 else 86, f"{p_hi:.1f}" if p_hi >= 10 else f"{p_hi:.2f}",
                    fontsize=5.0, color=th["red"], va="top", ha="left", fontweight="bold" if high_up else "normal")
            ax.text(88, 12, f"{p_lo:.1f}" if p_lo >= 10 else f"{p_lo:.2f}",
                    fontsize=5.0, color="#111111", va="bottom", ha="right")
            _box_ax(ax, lw=0.52)
            if ri == 4:
                ax.set_xlabel(["通道4", "通道1", "通道5"][ci], fontsize=5.4, labelpad=1.5)
                if ci == 0:
                    ax.set_ylabel("通道3", fontsize=5.4, labelpad=1.5)

        # Two stacked histograms
        hx = np.linspace(0, 10, 160)
        for hi, (m_lo, m_hi, txt_hi, txt_lo) in enumerate([h1, h2]):
            axh = fig.add_axes([f_hist_x[hi], yb, f_w, f_h])
            s_lo = 0.52 if ri in (2, 4) else 0.72
            s_hi = 0.58 if ri in (2, 4) else 0.80
            g_lo = np.exp(-0.5 * ((hx - m_lo) / s_lo) ** 2)
            g_hi = np.exp(-0.5 * ((hx - m_hi) / s_hi) ** 2)
            axh.fill_between(hx, 0, g_lo * 0.85, color=th["hist_bg"], alpha=0.50, lw=0)
            axh.plot(hx, g_lo * 0.85, color="#2D2D2F", lw=0.55)
            axh.fill_between(hx, 0.95, 0.95 + g_hi * 0.90, color=th["red"], alpha=0.52, lw=0)
            axh.plot(hx, 0.95 + g_hi * 0.90, color=th["red"], lw=0.62)
            axh.axhline(0.95, color="#444444", lw=0.45)
            # Annotate numbers clearly away from peaks
            tx_hi = 2.0 if m_hi > 5.2 else 7.8
            tx_lo = 2.0 if m_lo > 5.2 else 7.8
            axh.text(tx_hi, 1.48, txt_hi, fontsize=4.8, ha="center", va="center", color="#111111")
            axh.text(tx_lo, 0.42, txt_lo, fontsize=4.8, ha="center", va="center", color="#111111")
            axh.set_xlim(0.5, 9.5)
            axh.set_ylim(0, 2.0)
            _clean_ax(axh, left=False, bottom=True, lw=0.52)
            if ri == 4:
                axh.set_xlabel(["通道1", "通道5"][hi], fontsize=5.4, labelpad=1.5)

    # =========================================================================
    # PANEL h: Gating flow + paired slope dot-line plot
    # =========================================================================
    _add_panel_letter(fig, 0.785, 0.758, "h")
    ax_h0 = fig.add_axes([0.818, 0.692, 0.068, 0.052])
    hx0 = np.concatenate([_sample_blob(rng, 42, 42, 9, 10, 1200)[0], _sample_blob(rng, 68, 66, 9, 10, 900)[0]])
    hy0 = np.concatenate([_sample_blob(rng, 42, 42, 9, 10, 1200)[1], _sample_blob(rng, 68, 66, 9, 10, 900)[1]])
    _plot_flow_contour(ax_h0, hx0, hy0, color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=400, levels=6)
    ax_h0.add_patch(Rectangle((54, 52), 40, 42, fill=False, edgecolor=th["purple"], lw=0.85))
    ax_h0.add_patch(Rectangle((12, 12), 38, 38, fill=False, edgecolor=th["blue"], lw=0.85))
    ax_h0.add_patch(Rectangle((52, 12), 42, 38, fill=False, edgecolor=th["orange"], lw=0.85))
    ax_h0.set_title(r"群9$^-$", fontsize=5.5, pad=1.2)
    ax_h0.set_ylabel("通道3", fontsize=5.0, labelpad=1.2)
    ax_h0.set_xlabel("通道4", fontsize=5.0, labelpad=1.0)
    _clean_ax(ax_h0)

    # Right top (purple arrow -> 14.3)
    ax_h1 = fig.add_axes([0.916, 0.692, 0.068, 0.052])
    h1x = _sample_blob(rng, 60, 56, 13, 10, 1400, rho=0.3)[0]
    h1y = _sample_blob(rng, 60, 56, 13, 10, 1400, rho=0.3)[1]
    _plot_flow_contour(ax_h1, h1x, h1y, color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=350, levels=6)
    ax_h1.add_patch(Ellipse((62, 56), 54, 42, angle=20, fill=False, edgecolor="#111111", lw=0.82))
    ax_h1.text(74, 86, "14.3", fontsize=5.0, ha="center", va="center")
    ax_h1.set_ylabel("通道6", fontsize=5.0, labelpad=1.2)
    ax_h1.set_xlabel("探针信号", fontsize=5.0, labelpad=1.0)
    _clean_ax(ax_h1)
    fig.add_artist(FancyArrowPatch((0.880, 0.728), (0.915, 0.728), transform=fig.transFigure,
                                   arrowstyle="-|>,head_length=2.8,head_width=1.8", color=th["purple"], lw=0.85))

    # Middle two plots (blue -> 1.51, orange -> 4.24)
    ax_h2 = fig.add_axes([0.818, 0.625, 0.068, 0.046])
    _plot_flow_contour(ax_h2, _sample_blob(rng, 45, 50, 10, 8, 1200, rho=0.25)[0],
                       _sample_blob(rng, 45, 50, 10, 8, 1200, rho=0.25)[1],
                       color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=350, levels=6)
    ax_h2.add_patch(Ellipse((60, 56), 44, 34, angle=20, fill=False, edgecolor="#111111", lw=0.92))
    ax_h2.text(72, 85, "1.51", fontsize=4.9, ha="center", va="center")
    ax_h2.set_ylabel("通道6", fontsize=5.0, labelpad=1.2)
    _clean_ax(ax_h2)
    fig.add_artist(FancyArrowPatch((0.836, 0.696), (0.836, 0.672), transform=fig.transFigure,
                                   arrowstyle="-|>,head_length=2.6,head_width=1.6", color=th["blue"], lw=0.82))

    ax_h3 = fig.add_axes([0.916, 0.625, 0.068, 0.046])
    _plot_flow_contour(ax_h3, _sample_blob(rng, 48, 52, 11, 8, 1200, rho=0.25)[0],
                       _sample_blob(rng, 48, 52, 11, 8, 1200, rho=0.25)[1],
                       color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=350, levels=6)
    ax_h3.add_patch(Ellipse((62, 56), 46, 36, angle=20, fill=False, edgecolor="#111111", lw=0.92))
    ax_h3.text(72, 85, "4.24", fontsize=4.9, ha="center", va="center")
    ax_h3.set_ylabel("通道6", fontsize=5.0, labelpad=1.2)
    _clean_ax(ax_h3)
    fig.add_artist(FancyArrowPatch((0.872, 0.696), (0.930, 0.672), transform=fig.transFigure,
                                   arrowstyle="-|>,head_length=2.6,head_width=1.6", color=th["orange"], lw=0.82))
    fig.text(0.900, 0.613, "探针信号", fontsize=5.0, ha="center", va="top")

    # Paired dot-line chart in panel h
    ax_hp = fig.add_axes([0.840, 0.560, 0.130, 0.044])
    p_data = np.array([
        [14.2, 4.1, 1.3],
        [10.2, 3.3, 0.8],
        [9.4, 2.7, 0.5],
    ])
    p_cols = [th["purple"], th["orange"], th["blue"]]
    for row in p_data:
        ax_hp.plot([0, 1, 2], row, color="#4A4A4C", lw=0.65, zorder=2)
    for j in range(3):
        ax_hp.scatter([j] * len(p_data), p_data[:, j], s=9.5, c=p_cols[j], zorder=4)
    ax_hp.set_xlim(-0.35, 2.35)
    ax_hp.set_ylim(0, 20)
    ax_hp.set_yticks([0, 10, 20])
    ax_hp.tick_params(axis="y", labelsize=4.8, length=1.8, pad=1.2)
    ax_hp.set_xticks([0, 1, 2])
    ax_hp.set_xticklabels([r"3$^+$4$^+$", r"3$^-$4$^+$", r"3$^-$4$^-$"], fontsize=4.6, rotation=24, ha="right")
    ax_hp.tick_params(axis="x", length=0, pad=1.0)
    ax_hp.set_ylabel(r"探针$^+$占比 (%)", fontsize=4.9, labelpad=1.2)
    _clean_ax(ax_hp)
    ax_hp.tick_params(axis="y", left=True, labelleft=True)
    _draw_sig_bracket(ax_hp, 0, 1, 15.2, 1.0, "0.0099", fs=4.7, lw=0.52)
    _draw_sig_bracket(ax_hp, 0, 2, 18.2, 1.0, "0.0011", fs=4.7, lw=0.52)

    # =========================================================================
    # PANEL i: 11-pair bar chart (fold change)
    # =========================================================================
    _add_panel_letter(fig, 0.785, 0.540, "i")
    ax_i = fig.add_axes([0.818, 0.484, 0.172, 0.044])
    i_t = np.array([0.42, 0.78, 0.30, 1.28, 1.65, 1.18, 1.15, 1.22, 1.25, 1.32, 1.28])
    i_l = np.array([1.35, 1.72, 1.05, 1.20, 1.18, 1.38, 1.12, 1.30, 1.22, 1.32, 1.85])
    xi = np.arange(11)
    ax_i.bar(xi - 0.18, i_t, width=0.34, color=th["bar_black"], edgecolor="none", label="指标C", zorder=3)
    ax_i.bar(xi + 0.18, i_l, width=0.34, color=th["red_dark"], edgecolor="none", label="指标D", zorder=3)
    ax_i.axhline(1.0, color="#333333", ls="--", lw=0.58, zorder=2)
    ax_i.set_xlim(-0.6, 10.6)
    ax_i.set_ylim(0, 2.55)
    ax_i.set_yticks([0, 0.5, 1.0, 1.5, 2.0, 2.5])
    ax_i.tick_params(axis="y", labelsize=4.6, length=1.6, pad=1.0)
    ax_i.set_xticks([])
    ax_i.set_ylabel("相对倍数", fontsize=5.1, labelpad=1.2)
    _clean_ax(ax_i)
    ax_i.tick_params(axis="y", left=True, labelleft=True)
    ax_i.legend(loc="upper center", bbox_to_anchor=(0.5, 1.24), ncol=2, frameon=False,
                fontsize=4.9, handlelength=0.8, handletextpad=0.3, columnspacing=0.9)
    # Numbered dark badges 1..11 below x-axis
    for k in range(11):
        ax_i.text(k, -0.34, str(k + 1), fontsize=4.3, color="#FFFFFF", ha="center", va="center",
                  bbox=dict(boxstyle="circle,pad=0.22", facecolor="#141414", edgecolor="none"),
                  clip_on=False)

    # =========================================================================
    # PANEL j: Two 3x2 contour plot blocks
    # =========================================================================
    _add_panel_letter(fig, 0.006, 0.458, "j")
    j_blocks = [
        (0.032, ["原型/原型", "变甲/原型", "变甲/变甲"],
         [(46.6, 52.1), (38.7, 60.4), (21.7, 77.2)],
         [(36.2, 11.0), (28.4, 9.50), (11.8, 14.6)]),
        (0.352, ["原型/原型", "原型/变乙", "变甲/变乙"],
         [(61.5, 37.8), (28.2, 70.9), (27.7, 71.6)],
         [(45.2, 17.0), (18.0, 26.6), (19.3, 16.4)]),
    ]
    for bi, (x0, titles, top_pcts, bot_pcts) in enumerate(j_blocks):
        for ci in range(3):
            ax_l = x0 + ci * 0.100
            # Top row: B-1 vs B-2
            axt = fig.add_axes([ax_l, 0.365, 0.088, 0.072])
            pa, pb = top_pcts[ci]
            xa = _sample_blob(rng, 38, 60, 8, 9, max(80, int(1200 * pa / 100.0)), rho=0.2)[0]
            ya = _sample_blob(rng, 38, 60, 8, 9, max(80, int(1200 * pa / 100.0)), rho=0.2)[1]
            xb = _sample_blob(rng, 66, 50, 8, 8, max(80, int(1200 * pb / 100.0)), rho=0.15)[0]
            yb = _sample_blob(rng, 66, 50, 8, 8, max(80, int(1200 * pb / 100.0)), rho=0.15)[1]
            _plot_flow_contour(axt, np.concatenate([xa, xb]), np.concatenate([ya, yb]),
                               color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=260, levels=6)
            axt.add_patch(Polygon([(18, 46), (52, 46), (52, 82), (24, 82)], fill=False, edgecolor="#111111", lw=0.72))
            axt.add_patch(Polygon([(52, 34), (92, 34), (92, 74), (52, 74)], fill=False, edgecolor="#111111", lw=0.72))
            if ci == 0:
                axt.text(8, 36, f"簇A\n{pa:.1f}", fontsize=4.8, va="top", ha="left", linespacing=1.05)
                axt.text(82, 26, f"簇B\n{pb:.1f}", fontsize=4.8, va="top", ha="center", linespacing=1.05)
                axt.set_ylabel("通道6", fontsize=5.3, labelpad=1.2)
                axt.set_xlabel("通道7", fontsize=5.3, labelpad=1.0)
            else:
                axt.text(8, 36, f"{pa:.1f}", fontsize=4.9, va="top", ha="left")
                axt.text(82, 26, f"{pb:.1f}", fontsize=4.9, va="top", ha="center")
            axt.set_title(titles[ci], fontsize=5.6, pad=1.8, fontweight="bold")
            _box_ax(axt, lw=0.52)

            # Bottom row: Sub-A vs Sub-B
            axb = fig.add_axes([ax_l, 0.278, 0.088, 0.072])
            sa, sb = bot_pcts[ci]
            sxa = _sample_blob(rng, 24, 66, 6, 12, max(60, int(900 * sa / 100.0)))[0]
            sya = _sample_blob(rng, 24, 66, 6, 12, max(60, int(900 * sa / 100.0)))[1]
            sxb = _sample_blob(rng, 24, 30, 6, 10, max(60, int(900 * sb / 100.0)))[0]
            syb = _sample_blob(rng, 24, 30, 6, 10, max(60, int(900 * sb / 100.0)))[1]
            _plot_flow_contour(axb, np.concatenate([sxa, sxb]), np.concatenate([sya, syb]),
                               color=th["contour"], dot_color=th["contour"], rng=rng, n_dots=260, levels=6)
            axb.add_patch(Rectangle((12, 46), 34, 46, fill=False, edgecolor="#111111", lw=0.72))
            axb.add_patch(Rectangle((12, 4), 34, 42, fill=False, edgecolor="#111111", lw=0.72))
            if ci == 0:
                axb.text(50, 76, f"子A {sa:.1f}", fontsize=4.8, va="center", ha="left")
                axb.text(50, 18, f"子B {sb:.1f}", fontsize=4.8, va="center", ha="left")
                axb.set_ylabel("通道4", fontsize=5.3, labelpad=1.2)
                axb.set_xlabel("通道2", fontsize=5.3, labelpad=1.0)
            else:
                axb.text(50, 76, f"{sa:.1f}", fontsize=4.9, va="center", ha="left")
                axb.text(50, 18, f"{sb:.2f}" if sb < 10 else f"{sb:.1f}", fontsize=4.9, va="center", ha="left")
            _box_ax(axb, lw=0.52)

    # =========================================================================
    # PANEL l: 3x2 bright pseudocolor density plots (right middle-bottom)
    # =========================================================================
    _add_panel_letter(fig, 0.668, 0.458, "l")
    l_specs = [
        (0.365, ["原型/原型", "变甲/原型", "变甲/变甲"], [(0.96, 98.9), (0.51, 99.4), (0.41, 99.5)]),
        (0.278, ["原型/原型", "原型/变乙", "变甲/变乙"], [(1.10, 98.8), (0.51, 99.4), (0.46, 99.4)]),
    ]
    for ri, (yb, titles, pcts) in enumerate(l_specs):
        for ci in range(3):
            ax = fig.add_axes([0.692 + ci * 0.100, yb, 0.088, 0.072])
            pa, pb = pcts[ci]
            lx = np.concatenate([
                _sample_blob(rng, 58, 52, 8.5, 8.5, 2200, rho=0.25)[0],
                _sample_blob(rng, 32, 62, 7.0, 7.5, 110, rho=0.1)[0],
            ])
            ly = np.concatenate([
                _sample_blob(rng, 58, 52, 8.5, 8.5, 2200, rho=0.25)[1],
                _sample_blob(rng, 32, 62, 7.0, 7.5, 110, rho=0.1)[1],
            ])
            _plot_pseudocolor(ax, lx, ly, cmap=th["pseudo_cmap"])
            ax.add_patch(Polygon([(18, 48), (44, 48), (44, 80), (18, 80)], fill=False, edgecolor="#111111", lw=0.72, zorder=5))
            ax.add_patch(Polygon([(46, 30), (92, 30), (92, 76), (46, 76)], fill=False, edgecolor="#111111", lw=0.72, zorder=5))
            if ri == 0 and ci == 0:
                ax.text(8, 36, f"簇A\n{pa:.2f}", fontsize=4.8, va="top", ha="left", linespacing=1.05, zorder=6)
                ax.text(78, 25, f"簇B\n{pb:.1f}", fontsize=4.8, va="top", ha="center", linespacing=1.05, zorder=6)
            else:
                ax.text(8, 36, f"{pa:.2f}", fontsize=4.8, va="top", ha="left", zorder=6)
                ax.text(78, 22, f"{pb:.1f}", fontsize=4.8, va="top", ha="center", zorder=6)
            ax.set_title(titles[ci], fontsize=5.6, pad=1.8, fontweight="bold")
            _box_ax(ax, lw=0.52)
            if ri == 1 and ci == 0:
                ax.set_ylabel("通道6", fontsize=5.3, labelpad=1.2)
                ax.set_xlabel("通道7", fontsize=5.3, labelpad=1.0)

    # =========================================================================
    # PANEL k: 4x2 bar+dot plots (bottom-left)
    # =========================================================================
    _add_panel_letter(fig, 0.006, 0.246, "k")
    k_cols_top = ["#FFFFFF", th["bar_orange"], th["bar_black"]]
    k_cols_bot = ["#FFFFFF", th["bar_blue"], th["bar_black"]]
    k_mk = ["o", "^", "o"]
    k_top = [
        ("簇A (%总集)", (0, 52), [0, 10, 20, 30, 40, 50], [[30, 33, 35, 38, 41], [21, 24, 26, 28, 31], [10, 13, 15, 18]], [(0, 2, 43, 2.2, "0.0055")]),
        ("簇B (%总集)", (0, 62), [0, 20, 40, 60], [[28, 32, 35, 38], [29, 34, 38, 41], [36, 40, 45, 48]], None),
        (r"子A (%群1)", (0, 52), [0, 10, 20, 30, 40, 50], [[28, 32, 35, 38, 41], [20, 24, 28, 31], [6, 9, 13, 16]], [(0, 2, 47, 2.2, "0.0061"), (1, 2, 37, 2.2, "0.0157")]),
        (r"子B (%群1)", (0, 26), [0, 5, 10, 15, 20, 25], [[8, 9, 11, 13], [7, 9, 12, 19], [9, 12, 15, 21]], None),
    ]
    k_bot = [
        ("簇A (%总集)", (0, 66), [0, 20, 40, 60], [[38, 43, 48, 52], [18, 22, 24, 27, 30], [20, 23, 26, 28]], [(0, 2, 57, 2.5, "<0.0001"), (0, 1, 47, 2.5, "0.0003")]),
        ("簇B (%总集)", (0, 66), [0, 20, 40, 60], [[22, 28, 32, 36], [28, 33, 37, 41], [40, 45, 50, 55]], [(0, 2, 57, 2.5, "0.0073")]),
        (r"子A (%群1)", (0, 66), [0, 20, 40, 60], [[30, 35, 40, 46], [10, 14, 17, 20], [8, 11, 14, 16]], [(0, 2, 58, 2.5, "<0.0001"), (0, 1, 47, 2.5, "<0.0001")]),
        (r"子B (%群1)", (0, 26), [0, 5, 10, 15, 20, 25], [[10, 14, 18, 23], [12, 15, 19, 22], [10, 12, 14, 18]], None),
    ]
    for ci in range(4):
        ax_kt = fig.add_axes([0.048 + ci * 0.110, 0.150, 0.068, 0.072])
        yl, ylim, yt, vals, brk = k_top[ci]
        _draw_bar_with_dots(ax_kt, vals, k_cols_top, ylim, yt, ylabel=yl, markers=k_mk, brackets=brk, rng=rng, dot_size=5.0)
        ax_kb = fig.add_axes([0.048 + ci * 0.110, 0.048, 0.068, 0.072])
        yl, ylim, yt, vals, brk = k_bot[ci]
        _draw_bar_with_dots(ax_kb, vals, k_cols_bot, ylim, yt, ylabel=yl, markers=k_mk, brackets=brk, rng=rng, dot_size=5.0)

    # =========================================================================
    # PANEL m: 2x2 bar+dot plots (bottom-center)
    # =========================================================================
    _add_panel_letter(fig, 0.482, 0.246, "m")
    m_top = [
        (r"簇A (%群1)", (0, 1.68), [0, 0.5, 1.0, 1.5], [[0.85, 0.98, 1.06, 1.25], [0.46, 0.51, 0.56], [0.35, 0.42, 0.50]], [(0, 2, 1.48, 0.06, "<0.0001"), (0, 1, 1.24, 0.06, "<0.0001")]),
        (r"常规簇 (%群1)", (0, 102), [0, 20, 40, 60, 80, 100], [[82, 84, 86], [83, 85, 86], [81, 83, 85]], None),
    ]
    m_bot = [
        (r"簇A (%群1)", (0, 2.55), [0, 0.5, 1.0, 1.5, 2.0, 2.5], [[0.8, 1.1, 1.4, 1.9], [0.42, 0.50, 0.58, 0.65], [0.32, 0.42, 0.52]], [(0, 2, 2.30, 0.10, "0.0004"), (0, 1, 1.92, 0.10, "0.0003")]),
        (r"常规簇 (%群1)", (0, 102), [0, 20, 40, 60, 80, 100], [[80, 82, 84], [81, 83, 85], [79, 82, 84]], None),
    ]
    for ci in range(2):
        ax_mt = fig.add_axes([0.526 + ci * 0.106, 0.150, 0.064, 0.072])
        yl, ylim, yt, vals, brk = m_top[ci]
        _draw_bar_with_dots(ax_mt, vals, k_cols_top, ylim, yt, ylabel=yl, markers=k_mk, brackets=brk, rng=rng, dot_size=5.0)
        ax_mb = fig.add_axes([0.526 + ci * 0.106, 0.048, 0.064, 0.072])
        yl, ylim, yt, vals, brk = m_bot[ci]
        _draw_bar_with_dots(ax_mb, vals, k_cols_bot, ylim, yt, ylabel=yl, markers=k_mk, brackets=brk, rng=rng, dot_size=5.0)

    # =========================================================================
    # PANEL n: 2x2 bar+dot plots (bottom-right, 2 bars each)
    # =========================================================================
    _add_panel_letter(fig, 0.728, 0.246, "n")
    n_cols = ["#FFFFFF", th["bar_black"]]
    fig.text(0.742, 0.186, "区域甲", fontsize=5.8, ha="center", va="center", rotation=90, fontweight="bold")
    fig.text(0.742, 0.084, "区域乙", fontsize=5.8, ha="center", va="center", rotation=90, fontweight="bold")
    n_specs = [
        (0.790, 0.150, r"子A (%群1)", (0, 15.5), [0, 5, 10, 15], [[7.2, 8.8, 10.2, 12.2, 14.0], [2.4, 3.2, 3.8, 4.4]], [(0, 1, 13.8, 0.65, "0.0061")]),
        (0.916, 0.150, r"子B (%群1)", (0, 6.2), [0, 2, 4, 6], [[2.4, 2.8, 3.1, 5.2], [1.4, 2.1, 2.6, 3.4, 4.5]], None),
        (0.790, 0.048, r"子A (%群1)", (0, 0.52), [0, 0.1, 0.2, 0.3, 0.4, 0.5], [[0.18, 0.26, 0.36], [0.06, 0.09, 0.12, 0.16, 0.20]], [(0, 1, 0.45, 0.022, "0.0091")]),
        (0.916, 0.048, r"常规簇 (%群1)", (0, 102), [0, 20, 40, 60, 80, 100], [[72, 76, 80, 83], [70, 75, 79, 82]], None),
    ]
    for (ax_l, ax_b, yl, ylim, yt, vals, brk) in n_specs:
        ax_n = fig.add_axes([ax_l, ax_b, 0.056, 0.072])
        _draw_bar_with_dots(ax_n, vals, n_cols, ylim, yt, ylabel=yl, brackets=brk, rng=rng, bar_w=0.62, dot_size=5.0)

    # =========================================================================
    # Bottom shared legend
    # =========================================================================
    leg_items = [
        ("s", "#FFFFFF", "#111111", "原型/原型"),
        ("s", th["bar_black"], "#111111", "变甲/变乙"),
        ("^", th["bar_orange"], "#111111", "变甲/原型"),
        ("^", th["bar_blue"], "#111111", "原型/变乙"),
    ]
    ax_leg = fig.add_axes([0.18, 0.006, 0.64, 0.020], frameon=False)
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])
    handles = [
        plt.Line2D([0], [0], marker=m, color="none", markerfacecolor=fc,
                   markeredgecolor=ec, markeredgewidth=0.7, markersize=5.2, label=lbl)
        for (m, fc, ec, lbl) in leg_items
    ]
    ax_leg.legend(handles=handles, loc="center", ncol=4, frameon=False,
                  fontsize=6.3, handletextpad=0.3, columnspacing=2.2)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out)
