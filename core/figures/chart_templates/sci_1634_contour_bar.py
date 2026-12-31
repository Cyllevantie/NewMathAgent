# -*- coding: utf-8 -*-
"""
Replication of d09190 (Sci Immunol multi-panel distribution & statistics figure).
Standalone pure-code matplotlib script, Chinese-localized & domain-desensitized.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import LogLocator, NullFormatter, FuncFormatter
import numpy as np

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


def _resolve_colors():
    """Return exact original palette by default; switch when NMA_FIG_* env vars are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(env_pal or env_custom or env_cmap)

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * ((8 // len(pal)) + 1))[:8]
        colors = {
            "7ed": pal[0],
            "6ed": pal[1],
            "4ed": pal[2],
            "3ed": pal[3],
            "2ed": pal[4],
            "bolus": pal[5],
            "mag": pal[6 % len(pal)],
            "d4": pal[3],
            "d7": pal[6 % len(pal)],
            "d10": pal[1],
            "d12": pal[4],
        }
    else:
        colors = {
            "7ed": "#111111",
            "6ed": "#F26720",
            "4ed": "#DBA6D3",
            "3ed": "#562D8D",
            "2ed": "#99DCF7",
            "bolus": "#935323",
            "mag": "#EF347C",
            "d4": "#562D8D",
            "d7": "#EF347C",
            "d10": "#F26720",
            "d12": "#6AD0F5",
        }

    if env_cmap:
        flow_cmap = plt.get_cmap(env_cmap)
    elif env_pal or env_custom:
        flow_cmap = LinearSegmentedColormap.from_list(
            "recolor_flow",
            ["#FFFFFF", colors["2ed"], colors["3ed"], colors["7ed"]],
        )
    else:
        flow_cmap = LinearSegmentedColormap.from_list(
            "orig_flow",
            ["#FFFFFF", "#EDEDED", "#C8C8C8", "#8F8F8F", "#4D4D4D", "#1A1A1A"],
        )

    return colors, flow_cmap, is_recolor


def _panel_tag(fig, x, y, text):
    fig.text(
        x, y, text,
        fontsize=11.5, fontweight="bold", color="#111111",
        ha="left", va="top", family="sans-serif",
    )


def _style_clean_ax(ax, lw=0.85):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(lw)
    ax.spines["bottom"].set_linewidth(lw)
    ax.tick_params(axis="both", which="major", width=lw, length=3.0, labelsize=7.0, pad=1.8)
    ax.tick_params(axis="y", which="minor", width=lw * 0.7, length=1.8)


def _log_pow_formatter(val, _pos):
    if val <= 0:
        return ""
    exp = int(round(np.log10(val)))
    if abs(val - 10 ** exp) / (10 ** exp) < 1e-4:
        return f"$10^{{{exp}}}$"
    return ""


def _make_legend_handles(labels_colors, ms=5.0, marker="o"):
    return [
        Line2D(
            [0], [0],
            marker=marker, color="none",
            markerfacecolor=c, markeredgecolor="#111111",
            markeredgewidth=0.65, markersize=ms, label=lbl,
        )
        for lbl, c in labels_colors
    ]


def _add_top_legend_box(fig, bbox, labels_colors, ncol=3, fontsize=6.4, ms=4.8, col_sp=0.75, handletextpad=0.28):
    """Draw a clean bordered legend box placed at fig coordinates [x, y, w, h].
    Note: Matplotlib fills ncol>1 legends column-major; reorder so rows read L->R naturally.
    """
    ax_leg = fig.add_axes(bbox)
    ax_leg.set_axis_off()
    n = len(labels_colors)
    if ncol > 1 and n % ncol == 0:
        nrows = n // ncol
        reordered = [labels_colors[r * ncol + c] for c in range(ncol) for r in range(nrows)]
    else:
        reordered = labels_colors
    handles = _make_legend_handles(reordered, ms=ms, marker="o")
    leg = ax_leg.legend(
        handles=handles,
        ncol=ncol,
        loc="center",
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#111111",
        framealpha=1.0,
        fontsize=fontsize,
        columnspacing=col_sp,
        handletextpad=handletextpad,
        labelspacing=0.25,
        borderpad=0.32,
        handlelength=1.05,
    )
    leg.get_frame().set_linewidth(0.85)
    return ax_leg


def _draw_bar_scatter_log(
    ax, groups, colors_list, stats, ylabel, ylim, yticks,
    is_recolor=False, rng=None, dot_size=25, bar_width=0.62,
    use_bars=True, ytick_mode="log_pow", star_factor=1.35,
    ylabel_fs=7.6, star_fs=6.8,
):
    """Draw white-filled (or lightly tinted in recolor mode) bars + SEM + jittered dots on log or linear y-axis."""
    if rng is None:
        rng = np.random.default_rng(42)
    n = len(groups)
    xs = np.arange(n)
    is_log = ytick_mode in ("log_pow", "log_int")

    for i, (vals, col, stat) in enumerate(zip(groups, colors_list, stats)):
        vals = np.asarray(vals, dtype=float)
        if is_log:
            # Geometric mean / median-aligned visual bar matching reference immunology plots
            mean_v = float(np.mean(vals))
            sem_v = float(np.std(vals, ddof=1) / np.sqrt(len(vals))) if len(vals) > 1 else 0.0
            top_bar = mean_v
            y_err_hi = mean_v + sem_v
            y_err_lo = max(ylim[0] * 1.05, mean_v - sem_v * 0.6)
        else:
            mean_v = float(np.mean(vals))
            sem_v = float(np.std(vals, ddof=1) / np.sqrt(len(vals))) if len(vals) > 1 else 0.0
            top_bar = mean_v
            y_err_hi = mean_v + sem_v
            y_err_lo = mean_v - sem_v

        if use_bars:
            face = col if is_recolor else "#FFFFFF"
            falpha = 0.25 if is_recolor else 1.0
            rect = mpatches.Rectangle(
                (i - bar_width / 2, ylim[0]),
                bar_width,
                top_bar - ylim[0],
                facecolor=face,
                edgecolor="#111111",
                linewidth=0.8,
                alpha=falpha,
                zorder=1,
            )
            ax.add_patch(rect)
            # Crisp black border on top (unaffected by alpha)
            rect_edge = mpatches.Rectangle(
                (i - bar_width / 2, ylim[0]),
                bar_width,
                top_bar - ylim[0],
                facecolor="none",
                edgecolor="#111111",
                linewidth=0.8,
                zorder=2,
            )
            ax.add_patch(rect_edge)

            # Error bar (T-cap)
            cap = bar_width * 0.25
            ax.plot([i, i], [y_err_lo, y_err_hi], color="#111111", lw=0.75, zorder=3)
            ax.plot([i - cap, i + cap], [y_err_hi, y_err_hi], color="#111111", lw=0.75, zorder=3)
            if not is_log:
                ax.plot([i - cap, i + cap], [y_err_lo, y_err_lo], color="#111111", lw=0.75, zorder=3)
        else:
            # Horizontal mean line (Panel E)
            hw = bar_width * 0.42
            ax.plot([i - hw, i + hw], [mean_v, mean_v], color="#111111", lw=1.0, zorder=4)

        # Jittered scatter points
        jitter = rng.uniform(-bar_width * 0.30, bar_width * 0.30, size=len(vals))
        # Ensure slightly cleaner spread without overlapping strictly
        if len(vals) >= 4:
            order = np.argsort(vals)
            base_j = np.linspace(-bar_width * 0.26, bar_width * 0.26, len(vals))
            rng.shuffle(base_j)
            jitter = base_j[order] * 0.92 + rng.uniform(-0.025, 0.025, size=len(vals))
        ax.scatter(
            np.full(len(vals), i) + jitter,
            vals,
            s=dot_size,
            color=col,
            edgecolors="#111111",
            linewidths=0.55,
            zorder=5,
        )

        # Significance star / ns cleanly above highest point & error cap
        if stat:
            anchor = max(float(np.max(vals)), y_err_hi if use_bars else mean_v)
            if is_log:
                sy = min(ylim[1] * 0.90, anchor * star_factor)
            else:
                sy = min(ylim[1] - 0.12, anchor + star_factor)
            fs_use = star_fs - 0.6 if stat == "ns" else star_fs
            ax.text(
                i, sy, stat,
                ha="center", va="bottom",
                fontsize=fs_use, fontweight="normal" if stat == "ns" else "bold",
                color="#111111", zorder=6,
            )

    ax.set_xlim(-0.58, n - 0.42)
    ax.set_ylim(ylim)
    if is_log:
        ax.set_yscale("log")
        ax.set_yticks(yticks)
        if ytick_mode == "log_pow":
            ax.yaxis.set_major_formatter(FuncFormatter(_log_pow_formatter))
        else:
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(round(v))}" if v >= 1 else f"{v:g}"))
        ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
        ax.yaxis.set_minor_formatter(NullFormatter())
    else:
        ax.set_yticks(yticks)

    ax.set_xticks([])
    ax.set_ylabel(ylabel, fontsize=ylabel_fs, fontweight="bold", color="#111111", labelpad=2.0)
    _style_clean_ax(ax, lw=0.88)


def _draw_flow_panel(fig, bbox, titles_pcts, blobs_list, gate_verts, xlabel, ylabel, flow_cmap, rng, label_fs=7.8):
    """Draw a 2x2 grid of FlowJo-style contour+outlier density plots with shared arrow axes."""
    x0, y0, w, h = bbox
    gap_x = 0.012
    gap_y = 0.036
    pw = (w - gap_x) / 2.0
    ph = (h - gap_y) / 2.0

    # Grid of 2x2 positions: TL, TR, BL, BR
    sub_boxes = [
        [x0, y0 + ph + gap_y, pw, ph],
        [x0 + pw + gap_x, y0 + ph + gap_y, pw, ph],
        [x0, y0, pw, ph],
        [x0 + pw + gap_x, y0, pw, ph],
    ]

    gx = np.linspace(0, 1, 90)
    gy = np.linspace(0, 1, 90)
    GX, GY = np.meshgrid(gx, gy)

    for idx, (sbox, (ttl, sub_lbl), blobs, gverts) in enumerate(zip(sub_boxes, titles_pcts, blobs_list, gate_verts)):
        ax = fig.add_axes(sbox)
        Z = np.zeros_like(GX)
        pts_x = []
        pts_y = []
        for (mx, my, sx, sy, rho, amp, npts) in blobs:
            dx = GX - mx
            dy = GY - my
            denom = 1.0 - rho ** 2
            q = (dx ** 2 / sx ** 2 - 2 * rho * dx * dy / (sx * sy) + dy ** 2 / sy ** 2) / (2 * denom)
            Z += amp * np.exp(-q)
            cov = [[sx ** 2, rho * sx * sy], [rho * sx * sy, sy ** 2]]
            samp = rng.multivariate_normal([mx, my], cov, size=npts)
            pts_x.append(samp[:, 0])
            pts_y.append(samp[:, 1])

        Z = Z / (Z.max() + 1e-12)
        all_x = np.clip(np.concatenate(pts_x), 0.02, 0.98)
        all_y = np.clip(np.concatenate(pts_y), 0.02, 0.98)

        # Scatter outliers softly underneath contours
        ax.scatter(all_x, all_y, s=1.0, color="#1A1A1A", alpha=0.62, edgecolors="none", zorder=1)
        # Filled density contours
        levels_f = [0.07, 0.14, 0.24, 0.36, 0.50, 0.66, 0.82, 1.01]
        ax.contourf(GX, GY, Z, levels=levels_f, cmap=flow_cmap, zorder=2, alpha=0.92)
        ax.contour(GX, GY, Z, levels=levels_f[:-1], colors="#1E1E1E", linewidths=0.35, zorder=3)

        # Polygon gate
        poly = Polygon(gverts, closed=True, facecolor="none", edgecolor="#111111", linewidth=0.78, zorder=4)
        ax.add_patch(poly)

        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_xticks([0.15, 0.4, 0.65, 0.9])
        ax.set_yticks([0.15, 0.4, 0.65, 0.9])
        ax.set_xticklabels([])
        ax.set_yticklabels([])
        ax.tick_params(axis="both", length=1.8, width=0.6, direction="out")
        for sp in ax.spines.values():
            sp.set_linewidth(0.68)
            sp.set_color("#222222")

        # Title + sub-label with ample vertical gap so zero mathtext overlap occurs
        ax.text(0.5, 1.24, ttl, transform=ax.transAxes, ha="center", va="bottom",
                fontsize=6.2, fontweight="bold", color="#111111")
        ax.text(0.5, 1.02, sub_lbl, transform=ax.transAxes, ha="center", va="bottom",
                fontsize=4.9, color="#222222")

    # Outer arrow axes (left pointing up, bottom pointing right)
    arrow_pad_x = 0.011
    arrow_pad_y = 0.009
    ax_ov = fig.add_axes([x0 - 0.032, y0 - 0.025, w + 0.050, h + 0.058], frameon=False)
    ax_ov.set_xlim(0, 1)
    ax_ov.set_ylim(0, 1)
    ax_ov.set_axis_off()

    left_x = (0.032 - arrow_pad_x) / (w + 0.050)
    bot_y = (0.025 - arrow_pad_y) / (h + 0.058)
    top_y = (0.025 + h + 0.022) / (h + 0.058)
    right_x = (0.032 + w + 0.014) / (w + 0.050)

    ax_ov.annotate(
        "", xy=(left_x, top_y), xytext=(left_x, bot_y),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.45, mutation_scale=10.5),
    )
    ax_ov.annotate(
        "", xy=(right_x, bot_y), xytext=(left_x, bot_y),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.45, mutation_scale=10.5),
    )
    ax_ov.text(
        left_x - 0.04, (bot_y + top_y) / 2, ylabel,
        rotation=90, ha="right", va="center", fontsize=label_fs, fontweight="bold", color="#111111",
    )
    ax_ov.text(
        (left_x + right_x) / 2, bot_y - 0.036, xlabel,
        ha="center", va="top", fontsize=label_fs, fontweight="bold", color="#111111",
    )


def _gen_log_pts(rng, center, spread_dex, n=9, clip_lo=None, clip_hi=None):
    vals = 10 ** (np.log10(center) + rng.normal(0, spread_dex, size=n))
    if clip_lo is not None:
        vals = np.maximum(vals, clip_lo)
    if clip_hi is not None:
        vals = np.minimum(vals, clip_hi)
    return vals


def build_figure(out_png: Path):
    colors, flow_cmap, is_recolor = _resolve_colors()
    rng = np.random.default_rng(202509)

    # Exact aspect ratio 1593/2070 = 0.7696
    fig = plt.figure(figsize=(9.24, 12.00), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A: 3x2 injection schedule bar charts (top-left)
    # =========================================================================
    _panel_tag(fig, 0.012, 0.990, "A")
    a_specs = [
        ("7段递增", [0, 2, 4, 6, 8, 10, 12], [0.5, 1.0, 2.0, 4.0, 9.0, 21.5, 62.0], colors["7ed"]),
        ("6段递增", [1, 3, 5, 7, 9, 11], [0.6, 1.4, 3.2, 8.2, 23.8, 62.8], colors["6ed"]),
        ("4段递增", [0, 4, 8, 12], [1.8, 8.2, 24.0, 62.0], colors["4ed"]),
        ("3段递增", [0, 6, 12], [9.2, 25.0, 65.8], colors["3ed"]),
        ("2段递增", [0, 12], [20.0, 80.0], colors["2ed"]),
        ("单次全量", [0], [100.0], colors["bolus"]),
    ]
    a_x0s = [0.068, 0.312]
    a_y0s = [0.893, 0.762, 0.631]
    a_w, a_h = 0.175, 0.088
    for idx, (lbl, days, vals, col) in enumerate(a_specs):
        r, c = divmod(idx, 2)
        ax = fig.add_axes([a_x0s[c], a_y0s[r], a_w, a_h])
        ax.bar(days, vals, width=0.78, color=col, edgecolor="#111111", linewidth=0.58, zorder=3)
        ax.set_xlim(-0.8, 14.8)
        ax.set_ylim(0, 105)
        ax.set_xticks([0, 2, 4, 6, 8, 10, 12, 14])
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.set_xlabel("时间 (天)", fontsize=7.2, fontweight="bold", labelpad=1.5)
        ax.set_ylabel("注入占比 (%)", fontsize=7.2, fontweight="bold", labelpad=1.5)
        _style_clean_ax(ax, lw=0.78)
        ax.tick_params(labelsize=6.1, pad=1.3)
        sq = mpatches.Patch(facecolor=col, edgecolor="#111111", linewidth=0.5, label=lbl)
        ax.legend(
            handles=[sq], loc="upper right", frameon=False,
            fontsize=6.5, handlelength=0.85, handleheight=0.85,
            handletextpad=0.35, bbox_to_anchor=(0.99, 1.04),
        )

    # Shared legend specs for B, C, D, E (row-major logical order: row1 then row2)
    leg_std = [
        ("7段递增", colors["7ed"]),
        ("4段递增", colors["4ed"]),
        ("2段递增", colors["2ed"]),
        ("6段递增", colors["6ed"]),
        ("3段递增", colors["3ed"]),
        ("单次全量", colors["bolus"]),
    ]
    col_std = [colors["7ed"], colors["6ed"], colors["4ed"], colors["3ed"], colors["2ed"], colors["bolus"]]

    # =========================================================================
    # PANEL B: Flow cytometry (C1) + bar-scatter plot (top-right)
    # =========================================================================
    _panel_tag(fig, 0.506, 0.990, "B")
    gate_b = [(0.55, 0.14), (0.66, 0.25), (0.80, 0.25), (0.82, 0.11), (0.62, 0.08)]
    blobs_b = [
        [(0.42, 0.48, 0.16, 0.14, 0.25, 1.0, 260), (0.69, 0.18, 0.08, 0.06, -0.1, 0.28, 120)],
        [(0.44, 0.50, 0.17, 0.14, 0.20, 1.0, 260), (0.69, 0.18, 0.08, 0.06, -0.1, 0.30, 130)],
        [(0.42, 0.49, 0.15, 0.13, 0.25, 1.0, 250), (0.68, 0.17, 0.06, 0.05, -0.1, 0.14, 55)],
        [(0.45, 0.52, 0.16, 0.14, 0.22, 1.0, 260), (0.70, 0.18, 0.09, 0.06, -0.1, 0.34, 145)],
    ]
    titles_b = [
        ("7段递增", "核心簇 C1 5.63"),
        ("4段递增", "核心簇 C1 6.23"),
        ("单次全量", "核心簇 C1 1.60"),
        ("3段递增", "核心簇 C1 7.97"),
    ]
    _draw_flow_panel(
        fig, [0.550, 0.818, 0.166, 0.136], titles_b, blobs_b,
        [gate_b] * 4, "指标 X1", "指标 Y1", flow_cmap, rng, label_fs=7.8,
    )
    _add_top_legend_box(fig, [0.728, 0.945, 0.258, 0.042], leg_std, ncol=3, fontsize=6.0, ms=4.5, col_sp=0.65)
    ax_b = fig.add_axes([0.785, 0.818, 0.195, 0.118])
    data_b = [
        _gen_log_pts(rng, 5.5e5, 0.16, 11, 2.5e5, 1.05e6),
        _gen_log_pts(rng, 4.6e5, 0.20, 10, 1.6e5, 1.05e6),
        _gen_log_pts(rng, 2.6e5, 0.15, 10, 1.4e5, 5.2e5),
        _gen_log_pts(rng, 2.2e5, 0.15, 11, 1.1e5, 4.0e5),
        _gen_log_pts(rng, 1.1e5, 0.22, 9, 4.5e4, 3.6e5),
        _gen_log_pts(rng, 1.0e5, 0.22, 10, 4.0e4, 2.9e5),
    ]
    _draw_bar_scatter_log(
        ax_b, data_b, col_std, ["****", "****", "**", "*", "ns", ""],
        "核心簇 C1 计数", (1e4, 2.3e6), [1e4, 1e5, 1e6],
        is_recolor=is_recolor, rng=rng, dot_size=31, star_factor=1.18,
    )

    # =========================================================================
    # PANEL C: Flow cytometry (C2) + bar-scatter plot (mid-right)
    # =========================================================================
    _panel_tag(fig, 0.506, 0.783, "C")
    gate_c = [(0.52, 0.44), (0.64, 0.70), (0.85, 0.76), (0.82, 0.46), (0.63, 0.37)]
    blobs_c = [
        [(0.43, 0.34, 0.08, 0.07, 0.35, 1.0, 260), (0.66, 0.56, 0.08, 0.09, 0.2, 0.42, 155)],
        [(0.43, 0.34, 0.08, 0.07, 0.35, 1.0, 260), (0.65, 0.55, 0.07, 0.08, 0.2, 0.30, 105)],
        [(0.42, 0.33, 0.08, 0.07, 0.35, 1.0, 260), (0.64, 0.54, 0.06, 0.06, 0.2, 0.14, 42)],
        [(0.43, 0.34, 0.08, 0.07, 0.35, 1.0, 260), (0.65, 0.55, 0.07, 0.08, 0.2, 0.28, 100)],
    ]
    titles_c = [
        ("7段递增", "协同簇 C2 3.01"),
        ("4段递增", "协同簇 C2 1.40"),
        ("单次全量", "协同簇 C2 0.29"),
        ("3段递增", "协同簇 C2 1.22"),
    ]
    _draw_flow_panel(
        fig, [0.550, 0.620, 0.166, 0.136], titles_c, blobs_c,
        [gate_c] * 4, "指标 X2", "指标 Y2", flow_cmap, rng, label_fs=7.8,
    )
    _add_top_legend_box(fig, [0.728, 0.746, 0.258, 0.042], leg_std, ncol=3, fontsize=6.0, ms=4.5, col_sp=0.65)
    ax_c = fig.add_axes([0.785, 0.620, 0.195, 0.118])
    data_c = [
        _gen_log_pts(rng, 1.3e5, 0.14, 11, 8.0e4, 3.0e5),
        _gen_log_pts(rng, 4.5e4, 0.25, 10, 1.4e4, 1.3e5),
        _gen_log_pts(rng, 3.5e4, 0.20, 10, 1.6e4, 9.5e4),
        _gen_log_pts(rng, 2.5e4, 0.22, 11, 9.5e3, 6.2e4),
        _gen_log_pts(rng, 1.4e4, 0.18, 9, 5.5e3, 2.8e4),
        _gen_log_pts(rng, 7.5e3, 0.20, 10, 3.2e3, 1.6e4),
    ]
    _draw_bar_scatter_log(
        ax_c, data_c, col_std, ["****", "****", "****", "****", "*", ""],
        "协同簇 C2 计数", (1e3, 1.4e6), [1e3, 1e4, 1e5, 1e6],
        is_recolor=is_recolor, rng=rng, dot_size=31, star_factor=1.35,
    )

    # =========================================================================
    # PANEL D: Flow cytometry (S+ C1) + bar-scatter plot (row 2 left-mid)
    # =========================================================================
    _panel_tag(fig, 0.012, 0.585, "D")
    gate_d = [(0.34, 0.42), (0.72, 0.80), (0.86, 0.72), (0.48, 0.34)]
    blobs_d = [
        [(0.24, 0.22, 0.06, 0.06, 0.75, 1.0, 240), (0.56, 0.55, 0.12, 0.12, 0.88, 0.48, 175)],
        [(0.24, 0.22, 0.06, 0.06, 0.75, 1.0, 240), (0.53, 0.52, 0.11, 0.11, 0.88, 0.35, 130)],
        [(0.24, 0.22, 0.06, 0.06, 0.75, 1.0, 240), (0.48, 0.46, 0.09, 0.09, 0.88, 0.18, 55)],
        [(0.24, 0.22, 0.06, 0.06, 0.75, 1.0, 240), (0.53, 0.52, 0.11, 0.11, 0.88, 0.34, 125)],
    ]
    titles_d = [
        ("7段递增", "$\\mathrm{S}^+$簇 C1 25.7"),
        ("4段递增", "$\\mathrm{S}^+$簇 C1 13.1"),
        ("单次全量", "$\\mathrm{S}^+$簇 C1 2.69"),
        ("3段递增", "$\\mathrm{S}^+$簇 C1 12.9"),
    ]
    _draw_flow_panel(
        fig, [0.068, 0.435, 0.194, 0.132], titles_d, blobs_d,
        [gate_d] * 4, "特征 S", "特征 S", flow_cmap, rng, label_fs=7.8,
    )
    _add_top_legend_box(fig, [0.348, 0.552, 0.300, 0.041], leg_std, ncol=3, fontsize=6.2, ms=4.5, col_sp=0.75)
    ax_d = fig.add_axes([0.398, 0.428, 0.248, 0.116])
    data_d = [
        _gen_log_pts(rng, 1.1e5, 0.22, 12, 2.5e4, 2.4e5),
        _gen_log_pts(rng, 7.2e4, 0.22, 11, 2.8e4, 2.2e5),
        _gen_log_pts(rng, 2.6e4, 0.30, 10, 3.0e3, 8.8e4),
        _gen_log_pts(rng, 1.2e4, 0.36, 11, 1.0e3, 7.5e4),
        _gen_log_pts(rng, 2.2e3, 0.45, 9, 2.2e2, 2.8e4),
        _gen_log_pts(rng, 1.1e3, 0.38, 12, 2.0e2, 7.5e3),
    ]
    _draw_bar_scatter_log(
        ax_d, data_d, col_std, ["****", "****", "****", "***", "ns", ""],
        "$\\mathrm{S}^+$簇 C1 计数", (1e2, 1.6e6), [1e2, 1e3, 1e4, 1e5, 1e6],
        is_recolor=is_recolor, rng=rng, dot_size=31, star_factor=1.35,
    )

    # =========================================================================
    # PANEL E: Dot + mean line plot (log10 response index) with 8x/60x brackets
    # =========================================================================
    _panel_tag(fig, 0.658, 0.585, "E")
    _add_top_legend_box(fig, [0.688, 0.552, 0.298, 0.041], leg_std, ncol=3, fontsize=6.2, ms=4.5, col_sp=0.75)
    ax_e = fig.add_axes([0.742, 0.428, 0.238, 0.116])
    data_e = [
        rng.normal(6.02, 0.05, 5),
        rng.normal(5.85, 0.10, 5),
        rng.normal(5.92, 0.16, 5),
        rng.normal(5.82, 0.16, 5),
        rng.normal(5.08, 0.24, 5),
        rng.normal(4.26, 0.22, 5),
    ]
    _draw_bar_scatter_log(
        ax_e, data_e, col_std, ["****", "****", "****", "****", "**", ""],
        "综合响应指数 ($\\log_{10}$)", (3.0, 7.0), [3, 4, 5, 6, 7],
        is_recolor=is_recolor, rng=rng, dot_size=36, use_bars=False,
        ytick_mode="linear", star_factor=0.35, ylabel_fs=7.2,
    )
    # Fold-change brackets under groups 3-4 (8x) and 3-5 (60x)
    ax_e.plot([3, 3, 4, 4], [4.58, 4.44, 4.44, 4.58], color="#111111", lw=0.75)
    ax_e.text(3.5, 4.38, "8×", ha="center", va="top", fontsize=6.0, color="#111111")
    ax_e.plot([3, 3, 5, 5], [3.86, 3.72, 3.72, 3.86], color="#111111", lw=0.75)
    ax_e.text(4.0, 3.66, "60×", ha="center", va="top", fontsize=6.0, color="#111111")

    # =========================================================================
    # PANEL F: Grouped interval schedule bar chart (row 3 left)
    # =========================================================================
    _panel_tag(fig, 0.012, 0.402, "F")
    ax_f = fig.add_axes([0.072, 0.296, 0.200, 0.095])
    f_groups = [
        ("T0_T4", colors["d4"], [0, 4], [20, 80]),
        ("T0_T7", colors["d7"], [0, 7], [20, 80]),
        ("T0_T10", colors["d10"], [0, 10], [20, 80]),
        ("T0_T12", colors["d12"], [0, 12], [20, 80]),
    ]
    bw = 0.28
    offsets = [-0.42, -0.14, 0.14, 0.42]
    for (lbl, col, ds, vs), off in zip(f_groups, offsets):
        xs = [d + off if d == 0 else d for d in ds]
        ax_f.bar(xs, vs, width=bw if 0 in ds else 0.34, color=col, edgecolor="#111111", linewidth=0.5, label=lbl, zorder=3)
    ax_f.set_xlim(-0.85, 14.5)
    ax_f.set_ylim(0, 104)
    ax_f.set_xticks([0, 2, 4, 6, 8, 10, 12, 14])
    ax_f.set_yticks([0, 20, 40, 60, 80, 100])
    ax_f.set_xlabel("时间 (天)", fontsize=7.2, fontweight="bold", labelpad=1.5)
    ax_f.set_ylabel("注入占比 (%)", fontsize=7.2, fontweight="bold", labelpad=1.5)
    _style_clean_ax(ax_f, lw=0.82)
    ax_f.tick_params(labelsize=6.2, pad=1.4)
    leg_f_h = [mpatches.Patch(facecolor=c, edgecolor="#111111", lw=0.5, label=l) for l, c, _, _ in f_groups]
    ax_f.legend(
        handles=leg_f_h, loc="center left", bbox_to_anchor=(1.01, 0.50),
        frameon=False, fontsize=6.2, handlelength=0.85, handleheight=0.85,
        handletextpad=0.35, labelspacing=0.65,
    )

    # Legend & colors for G, H, I
    leg_t0 = [
        ("7段递增", colors["7ed"]),
        ("T0_T7", colors["d7"]),
        ("T0_T12", colors["d12"]),
        ("T0_T4", colors["d4"]),
        ("T0_T10", colors["d10"]),
        ("单次全量", colors["bolus"]),
    ]
    col_t0 = [colors["7ed"], colors["d4"], colors["d7"], colors["d10"], colors["d12"], colors["bolus"]]

    # =========================================================================
    # PANEL G: C1 count for T0_Tx regimes (row 3 middle)
    # =========================================================================
    _panel_tag(fig, 0.345, 0.408, "G")
    _add_top_legend_box(fig, [0.372, 0.374, 0.280, 0.039], leg_t0, ncol=3, fontsize=6.0, ms=4.4, col_sp=0.68)
    ax_g = fig.add_axes([0.415, 0.292, 0.232, 0.075])
    data_g = [
        _gen_log_pts(rng, 7.6e5, 0.14, 7, 3.8e5, 1.05e6),
        _gen_log_pts(rng, 1.5e5, 0.20, 7, 6.2e4, 3.4e5),
        _gen_log_pts(rng, 4.4e5, 0.16, 7, 2.5e5, 9.2e5),
        _gen_log_pts(rng, 2.5e5, 0.14, 7, 1.5e5, 4.2e5),
        _gen_log_pts(rng, 7.5e4, 0.18, 7, 3.5e4, 1.2e5),
        _gen_log_pts(rng, 7.0e4, 0.16, 7, 3.6e4, 1.3e5),
    ]
    _draw_bar_scatter_log(
        ax_g, data_g, col_t0, ["****", "ns", "****", "***", "ns", ""],
        "核心簇 C1 计数", (1e4, 2.5e6), [1e4, 1e5, 1e6],
        is_recolor=is_recolor, rng=rng, dot_size=28, star_factor=1.18, ylabel_fs=7.0, star_fs=6.4,
    )

    # =========================================================================
    # PANEL H: C2 count for T0_Tx regimes (row 3 right)
    # =========================================================================
    _panel_tag(fig, 0.668, 0.408, "H")
    _add_top_legend_box(fig, [0.696, 0.374, 0.286, 0.039], leg_t0, ncol=3, fontsize=6.0, ms=4.4, col_sp=0.68)
    ax_h = fig.add_axes([0.742, 0.292, 0.236, 0.075])
    data_h = [
        _gen_log_pts(rng, 1.2e5, 0.18, 7, 6.5e4, 3.0e5),
        _gen_log_pts(rng, 9.0e3, 0.24, 7, 3.2e3, 2.3e4),
        _gen_log_pts(rng, 2.5e4, 0.24, 7, 1.2e4, 8.2e4),
        _gen_log_pts(rng, 3.6e4, 0.20, 7, 2.1e4, 8.5e4),
        _gen_log_pts(rng, 1.6e4, 0.10, 7, 1.2e4, 2.2e4),
        _gen_log_pts(rng, 5.2e3, 0.18, 7, 2.2e3, 8.0e3),
    ]
    _draw_bar_scatter_log(
        ax_h, data_h, col_t0, ["****", "ns", "***", "***", "**", ""],
        "协同簇 C2 计数", (1e3, 1.6e6), [1e3, 1e4, 1e5, 1e6],
        is_recolor=is_recolor, rng=rng, dot_size=28, star_factor=1.35, ylabel_fs=7.0, star_fs=6.4,
    )

    # =========================================================================
    # PANEL I: S+ C1 count for T0_Tx regimes (row 4 left)
    # =========================================================================
    _panel_tag(fig, 0.012, 0.270, "I")
    _add_top_legend_box(fig, [0.042, 0.236, 0.282, 0.039], leg_t0, ncol=3, fontsize=6.0, ms=4.4, col_sp=0.68)
    ax_i = fig.add_axes([0.084, 0.154, 0.235, 0.075])
    data_i = [
        _gen_log_pts(rng, 1.0e5, 0.22, 7, 3.8e4, 2.6e5),
        _gen_log_pts(rng, 2.4e3, 0.26, 7, 1.1e3, 8.0e3),
        _gen_log_pts(rng, 2.4e4, 0.22, 7, 1.0e4, 4.5e4),
        _gen_log_pts(rng, 1.1e4, 0.22, 7, 5.2e3, 3.8e4),
        _gen_log_pts(rng, 2.2e2, 0.24, 7, 1.2e2, 6.5e2),
        _gen_log_pts(rng, 5.5e2, 0.30, 7, 2.0e2, 1.6e3),
    ]
    _draw_bar_scatter_log(
        ax_i, data_i, col_t0, ["****", "*", "****", "****", "ns", ""],
        "$\\mathrm{S}^+$簇 C1 计数", (1e2, 1.8e6), [1e2, 1e3, 1e4, 1e5, 1e6],
        is_recolor=is_recolor, rng=rng, dot_size=28, star_factor=1.40, ylabel_fs=7.0, star_fs=6.4,
    )

    # =========================================================================
    # PANEL J: Split-ratio schedule bar chart (row 4 middle)
    # =========================================================================
    _panel_tag(fig, 0.345, 0.270, "J")
    ax_j = fig.add_axes([0.402, 0.158, 0.185, 0.095])
    j_groups = [
        ("12_88", colors["d4"], [12, 88]),
        ("20_80", colors["d7"], [20, 80]),
        ("30_70", colors["d10"], [30, 70]),
        ("50_50", colors["d12"], [50, 50]),
    ]
    for (lbl, col, vs), off in zip(j_groups, offsets):
        ax_j.bar([0 + off, 7 + off], vs, width=0.28, color=col, edgecolor="#111111", linewidth=0.5, zorder=3)
    ax_j.set_xlim(-0.85, 14.5)
    ax_j.set_ylim(0, 104)
    ax_j.set_xticks([0, 2, 4, 6, 8, 10, 12, 14])
    ax_j.set_yticks([0, 20, 40, 60, 80, 100])
    ax_j.set_xlabel("时间 (天)", fontsize=7.2, fontweight="bold", labelpad=1.5)
    ax_j.set_ylabel("注入占比 (%)", fontsize=7.2, fontweight="bold", labelpad=1.5)
    _style_clean_ax(ax_j, lw=0.82)
    ax_j.tick_params(labelsize=6.2, pad=1.4)
    leg_j_h = [mpatches.Patch(facecolor=c, edgecolor="#111111", lw=0.5, label=l) for l, c, _ in j_groups]
    ax_j.legend(
        handles=leg_j_h, loc="center left", bbox_to_anchor=(1.01, 0.50),
        frameon=False, fontsize=6.2, handlelength=0.85, handleheight=0.85,
        handletextpad=0.35, labelspacing=0.65,
    )

    # Legend & colors for K, L, M
    leg_sp = [
        ("7段递增", colors["7ed"]),
        ("20_80", colors["d7"]),
        ("50_50", colors["d12"]),
        ("12_88", colors["d4"]),
        ("30_70", colors["d10"]),
        ("单次全量", colors["bolus"]),
    ]
    col_sp = [colors["7ed"], colors["d4"], colors["d7"], colors["d10"], colors["d12"], colors["bolus"]]

    # =========================================================================
    # PANEL K: C1 count for split-ratio regimes (row 4 right)
    # =========================================================================
    _panel_tag(fig, 0.668, 0.270, "K")
    _add_top_legend_box(fig, [0.696, 0.236, 0.286, 0.039], leg_sp, ncol=3, fontsize=6.0, ms=4.4, col_sp=0.68)
    ax_k = fig.add_axes([0.742, 0.154, 0.236, 0.075])
    data_k = [
        _gen_log_pts(rng, 7.6e5, 0.14, 7, 4.0e5, 1.02e6),
        _gen_log_pts(rng, 2.2e5, 0.18, 7, 9.5e4, 4.5e5),
        _gen_log_pts(rng, 4.4e5, 0.16, 7, 2.5e5, 8.8e5),
        _gen_log_pts(rng, 2.8e5, 0.14, 7, 1.6e5, 4.6e5),
        _gen_log_pts(rng, 1.1e5, 0.14, 7, 7.2e4, 1.9e5),
        _gen_log_pts(rng, 7.0e4, 0.16, 7, 4.0e4, 1.4e5),
    ]
    _draw_bar_scatter_log(
        ax_k, data_k, col_sp, ["****", "**", "****", "***", "ns", ""],
        "核心簇 C1 计数", (1e4, 2.5e6), [1e4, 1e5, 1e6],
        is_recolor=is_recolor, rng=rng, dot_size=28, star_factor=1.18, ylabel_fs=7.0, star_fs=6.4,
    )

    # =========================================================================
    # PANEL L: C2 count for split-ratio regimes (row 5 left)
    # =========================================================================
    _panel_tag(fig, 0.012, 0.132, "L")
    _add_top_legend_box(fig, [0.042, 0.098, 0.282, 0.039], leg_sp, ncol=3, fontsize=6.0, ms=4.4, col_sp=0.68)
    ax_l = fig.add_axes([0.084, 0.018, 0.235, 0.075])
    data_l = [
        _gen_log_pts(rng, 1.2e5, 0.18, 7, 6.2e4, 2.4e5),
        _gen_log_pts(rng, 2.6e4, 0.26, 7, 1.0e4, 8.2e4),
        _gen_log_pts(rng, 2.8e4, 0.22, 7, 1.2e4, 8.0e4),
        _gen_log_pts(rng, 1.9e4, 0.16, 7, 1.3e4, 3.8e4),
        _gen_log_pts(rng, 6.0e3, 0.12, 7, 4.5e3, 8.5e3),
        _gen_log_pts(rng, 4.8e3, 0.24, 7, 1.5e3, 7.8e3),
    ]
    _draw_bar_scatter_log(
        ax_l, data_l, col_sp, ["****", "***", "***", "**", "ns", ""],
        "协同簇 C2 计数", (1e3, 1.6e6), [1e3, 1e4, 1e5, 1e6],
        is_recolor=is_recolor, rng=rng, dot_size=28, star_factor=1.35, ylabel_fs=7.0, star_fs=6.4,
    )

    # =========================================================================
    # PANEL M: S+ C1 count for split-ratio regimes (row 5 middle)
    # =========================================================================
    _panel_tag(fig, 0.345, 0.132, "M")
    _add_top_legend_box(fig, [0.372, 0.098, 0.280, 0.039], leg_sp, ncol=3, fontsize=6.0, ms=4.4, col_sp=0.68)
    ax_m = fig.add_axes([0.415, 0.018, 0.232, 0.075])
    data_m = [
        _gen_log_pts(rng, 1.0e5, 0.22, 7, 3.8e4, 2.4e5),
        _gen_log_pts(rng, 1.8e4, 0.38, 7, 2.5e3, 8.8e4),
        _gen_log_pts(rng, 2.5e4, 0.16, 7, 1.3e4, 4.5e4),
        _gen_log_pts(rng, 9.0e3, 0.18, 7, 4.6e3, 1.8e4),
        _gen_log_pts(rng, 9.5e3, 0.24, 7, 3.6e3, 2.4e4),
        _gen_log_pts(rng, 6.2e2, 0.28, 7, 2.0e2, 1.3e3),
    ]
    _draw_bar_scatter_log(
        ax_m, data_m, col_sp, ["****", "****", "****", "***", "**", ""],
        "$\\mathrm{S}^+$簇 C1 计数", (1e2, 1.8e6), [1e2, 1e3, 1e4, 1e5, 1e6],
        is_recolor=is_recolor, rng=rng, dot_size=28, star_factor=1.40, ylabel_fs=7.0, star_fs=6.4,
    )

    # =========================================================================
    # PANEL N: % S+ C1 for 3 key regimes (row 5 right)
    # =========================================================================
    _panel_tag(fig, 0.668, 0.132, "N")
    ax_n = fig.add_axes([0.742, 0.018, 0.236, 0.106])
    data_n = [
        np.array([1.25, 1.32, 2.68, 2.95, 3.15]),
        np.array([3.30, 9.05, 10.6, 17.5, 21.8]),
        np.array([10.5, 17.2, 20.6, 22.8, 28.5, 32.0]),
    ]
    col_n = [colors["bolus"], colors["d7"], colors["7ed"]]
    _draw_bar_scatter_log(
        ax_n, data_n, col_n, ["", "*", "***"],
        "$\\mathrm{S}^+$簇 C1 占比 (%)", (1.0, 110.0), [1, 10, 100],
        is_recolor=is_recolor, rng=rng, dot_size=34, bar_width=0.56,
        ytick_mode="log_int", star_factor=1.28, ylabel_fs=7.0, star_fs=7.2,
    )
    ax_n.set_xlim(-0.55, 2.95)
    leg_n = _make_legend_handles(
        [("单次全量", colors["bolus"]), ("2段递增", colors["d7"]), ("7段递增", colors["7ed"])],
        ms=4.5, marker="o",
    )
    ln = ax_n.legend(
        handles=leg_n, loc="upper right", bbox_to_anchor=(0.99, 1.02),
        frameon=True, facecolor="#FFFFFF", edgecolor="#111111", framealpha=1.0,
        fontsize=6.0, handlelength=0.95, handletextpad=0.35, labelspacing=0.30, borderpad=0.32,
    )
    ln.get_frame().set_linewidth(0.8)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    _out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(_out)
