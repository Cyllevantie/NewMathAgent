# -*- coding: utf-8 -*-
"""1:1 replication of Nat Cardiovasc Res Fig. 4 (d00324):
Panel a: Forest plot with multi-column summary table (domain-neutral Chinese).
Panel b: Dual-panel regional association (Manhattan + recombination) plots
with shared bottom module-track diagrams.
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
import matplotlib.patches as mpatches
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return default reference palette or theme-recolor palette when requested."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(env_pal or env_custom or env_cmap)

    if not is_recolor:
        return {
            "is_recolor": False,
            "forest_main": "#111111",
            "forest_line": "#333333",
            "forest_ref": "#3A3A3A",
            "forest_text": "#111111",
            "forest_group": "#111111",
            "ld_bins": ["#F21810", "#FF9C12", "#18D61C", "#18DCE8", "#3A58B8"],
            "lead": "#8F26C8",
            "bg_gray": "#BDBDC0",
            "bg_edge": "#262626",
            "pt_edge": "#1A1A1A",
            "recomb": "#1F36D8",
            "sig_line": "#9E9EA4",
            "track_color": "#2F4072",
            "track_grid": "#EAEAEF",
            "spine": "#2A2B3B",
        }

    pal = list(get_palette("auto"))
    while len(pal) < 8:
        pal = pal + pal
    cmap = plt.get_cmap(env_cmap) if env_cmap else None

    if cmap is not None:
        ld_bins = [
            matplotlib.colors.to_hex(cmap(v))
            for v in (0.95, 0.72, 0.50, 0.30, 0.12)
        ]
        bg_gray = matplotlib.colors.to_hex(cmap(0.22))
        lead_col = matplotlib.colors.to_hex(cmap(0.85))
    else:
        ld_bins = [pal[0], pal[1], pal[2], pal[3], pal[4]]
        bg_gray = pal[5]
        lead_col = pal[6]

    return {
        "is_recolor": True,
        "forest_main": pal[0],
        "forest_line": pal[1],
        "forest_ref": pal[2],
        "forest_text": "#1A1A1A",
        "forest_group": pal[0],
        "ld_bins": ld_bins,
        "lead": lead_col,
        "bg_gray": bg_gray,
        "bg_edge": pal[7],
        "pt_edge": "#1F1F1F",
        "recomb": pal[0],
        "sig_line": pal[2],
        "track_color": pal[1],
        "track_grid": "#E5E8EE",
        "spine": "#2A2B3B",
    }


def _build_recomb_curve(x_grid):
    """Realistic sparse recombination-rate spikes matching the reference panel."""
    peaks = [
        (7.028, 27.5, 0.0018),
        (7.037, 13.0, 0.0016),
        (7.058, 11.0, 0.0022),
        (7.071, 20.5, 0.0018),
        (7.081, 14.0, 0.0020),
        (7.107, 11.5, 0.0020),
        (7.118, 17.5, 0.0022),
        (7.136, 30.2, 0.0016),
        (7.163, 7.0, 0.0035),
        (7.202, 5.5, 0.0030),
        (7.224, 8.2, 0.0030),
        (7.258, 4.5, 0.0040),
        (7.309, 9.0, 0.0030),
        (7.345, 7.5, 0.0035),
        (7.372, 6.2, 0.0032),
        (7.405, 11.8, 0.0045),
        (7.419, 9.5, 0.0035),
    ]
    y = np.full_like(x_grid, 0.35, dtype=float)
    for mu, amp, sig in peaks:
        y += amp * np.exp(-0.5 * ((x_grid - mu) / sig) ** 2)
    rng = np.random.default_rng(1704)
    y += np.clip(rng.normal(0.0, 0.35, size=x_grid.shape), -0.35, 1.2)
    return np.clip(y, 0.0, 100.0)


def _draw_forest_panel(fig, colors):
    """Draw Panel a: forest plot with left factor labels and right metric table."""
    groups = [
        (
            "工况 A（322,987 异常；1,441,499 基准）",
            [
                ("因子 A1", 1.14, 1.08, 1.20, "1.14 (1.08, 1.20)", r"$1.65 \times 10^{-6}$", "0.91"),
                ("因子 F3", 1.08, 1.05, 1.10, "1.08 (1.05, 1.10)", r"$9.01 \times 10^{-9}$", "0.01"),
                ("因子 S5", 1.10, 1.05, 1.14, "1.10 (1.05, 1.14)", r"$5.82 \times 10^{-6}$", "0"),
                ("因子 T2", 1.08, 1.06, 1.11, "1.08 (1.06, 1.11)", r"$1.91 \times 10^{-13}$", "0.03"),
            ],
        ),
        (
            "工况 B（242,283 异常；1,569,734 基准）",
            [
                ("因子 G1", 1.14, 1.06, 1.21, "1.14 (1.06, 1.21)", r"$1.39 \times 10^{-4}$", "0.01"),
                ("因子 I2", 1.03, 1.02, 1.04, "1.03 (1.02, 1.04)", r"$6.22 \times 10^{-7}$", "0.53"),
                ("因子 M4", 0.96, 0.94, 0.98, "0.96 (0.94, 0.98)", r"$2.38 \times 10^{-6}$", "0.01"),
                ("因子 N1", 0.82, 0.78, 0.86, "0.82 (0.78, 0.86)", r"$5.50 \times 10^{-16}$", "0"),
            ],
        ),
        (
            "工况 C（161,613 异常；1,252,808 基准）",
            [
                ("因子 P8", 1.20, 1.09, 1.31, "1.20 (1.09, 1.31)", r"$1.11 \times 10^{-4}$", "0.01"),
                ("因子 S3", 0.98, 0.98, 0.99, "0.98 (0.98, 0.99)", r"$1.16 \times 10^{-10}$", "0"),
                ("因子 T1", 1.03, 1.02, 1.04, "1.03 (1.02, 1.04)", r"$2.97 \times 10^{-5}$", "0.01"),
                ("因子 T2", 1.08, 1.04, 1.13, "1.08 (1.04, 1.13)", r"$3.72 \times 10^{-5}$", "0.03"),
            ],
        ),
        (
            "工况 D（83,293 异常；1,654,140 基准）",
            [
                ("因子 L4", 1.27, 1.12, 1.44, "1.27 (1.12, 1.44)", r"$1.97 \times 10^{-4}$", "0.72"),
            ],
        ),
        (
            "工况 E（42,331 异常；491,047 基准）",
            [
                ("因子 C2", 1.07, 1.04, 1.10, "1.07 (1.04, 1.10)", r"$7.86 \times 10^{-6}$", "0.01"),
                ("因子 N7", 0.99, 0.98, 0.99, "0.99 (0.98, 0.99)", r"$4.45 \times 10^{-5}$", "0.02"),
            ],
        ),
    ]

    # Overlay full-width figure-level coordinate axis for clean table alignment
    ax_tbl = fig.add_axes([0.0, 0.552, 1.0, 0.440])
    ax_tbl.set_xlim(0.0, 1.0)
    ax_tbl.set_ylim(0.0, 1.0)
    ax_tbl.axis("off")

    # Panel label 'a'
    ax_tbl.text(
        0.010,
        0.985,
        "a",
        fontsize=12.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )

    # Column x-positions
    x_lbl = 0.018
    x_or = 0.754
    x_p = 0.866
    x_pp = 0.953

    # Header row
    y_hdr = 0.924
    ax_tbl.text(x_lbl, y_hdr, "指标因子", fontsize=8.8, color="#111111", ha="left", va="bottom")
    ax_tbl.text(x_or + 0.044, y_hdr, "效应比 (95% CI)", fontsize=8.8, color="#111111", ha="center", va="bottom")
    ax_tbl.text(x_p + 0.032, y_hdr, r"$P$", fontsize=8.8, color="#111111", ha="center", va="bottom")
    ax_tbl.text(x_pp + 0.004, y_hdr, "后验 H4", fontsize=8.8, color="#111111", ha="center", va="bottom")

    # Top horizontal divider below headers
    ax_tbl.plot([0.015, 0.985], [0.910, 0.910], color="#333333", lw=0.8)

    # Compute row y-positions (normalized within ax_tbl: 0..1)
    y_cursor = 0.888
    row_step = 0.0345
    group_gap = 0.0250
    forest_rows = []
    for g_idx, (g_title, items) in enumerate(groups):
        if g_idx > 0:
            y_cursor -= group_gap
        ax_tbl.text(
            x_lbl,
            y_cursor,
            g_title,
            fontsize=8.0,
            color=colors["forest_group"],
            ha="left",
            va="center",
        )
        y_cursor -= row_step
        for name, est, lo, hi, or_str, p_str, pp_str in items:
            ax_tbl.text(x_lbl, y_cursor, name, fontsize=7.9, color=colors["forest_text"], ha="left", va="center")
            ax_tbl.text(x_or, y_cursor, or_str, fontsize=7.9, color=colors["forest_text"], ha="left", va="center")
            ax_tbl.text(x_p, y_cursor, p_str, fontsize=7.9, color=colors["forest_text"], ha="left", va="center")
            ax_tbl.text(x_pp, y_cursor, pp_str, fontsize=7.9, color=colors["forest_text"], ha="left", va="center")
            forest_rows.append((y_cursor, est, lo, hi))
            y_cursor -= row_step

    # Actual log-scaled forest plot axes mapped precisely to row y-coordinates
    f_left, f_width = 0.348, 0.376
    f_bottom_rel, f_height_rel = 0.118, 0.792  # relative to ax_tbl
    ax_f = fig.add_axes(
        [
            f_left,
            0.552 + f_bottom_rel * 0.440,
            f_width,
            f_height_rel * 0.440,
        ]
    )
    ax_f.patch.set_alpha(0.0)
    ax_f.set_xscale("log")
    ax_f.set_xlim(0.70, 1.40)
    ax_f.set_ylim(f_bottom_rel, f_bottom_rel + f_height_rel)

    # Vertical reference line at OR = 1.0
    ax_f.axvline(1.0, color=colors["forest_ref"], lw=0.75, zorder=1)

    for y_val, est, lo, hi in forest_rows:
        if hi > 1.40:
            ax_f.annotate(
                "",
                xy=(1.418, y_val),
                xytext=(lo, y_val),
                annotation_clip=False,
                arrowprops=dict(
                    arrowstyle="-|>",
                    color=colors["forest_line"],
                    lw=1.35,
                    mutation_scale=8.5,
                    shrinkA=0,
                    shrinkB=0,
                ),
                zorder=2,
            )
        else:
            ax_f.plot(
                [lo, hi],
                [y_val, y_val],
                color=colors["forest_line"],
                lw=1.35,
                solid_capstyle="butt",
                zorder=2,
            )
        ax_f.scatter(
            [est],
            [y_val],
            marker="s",
            s=28,
            color=colors["forest_main"],
            edgecolor=colors["forest_main"],
            linewidth=0.5,
            zorder=3,
        )

    # X-axis styling (bottom spine only)
    ticks = [0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4]
    ax_f.set_xticks(ticks)
    ax_f.set_xticklabels([f"{t:.1f}" for t in ticks], fontsize=8.0, color="#111111")
    ax_f.xaxis.set_minor_formatter(plt.NullFormatter())
    ax_f.set_yticks([])
    for sp in ("top", "left", "right"):
        ax_f.spines[sp].set_visible(False)
    ax_f.spines["bottom"].set_color(colors["spine"])
    ax_f.spines["bottom"].set_linewidth(0.75)
    ax_f.tick_params(axis="x", which="major", length=3.5, width=0.75, pad=3.5, color=colors["spine"])
    ax_f.tick_params(axis="x", which="minor", length=0)
    ax_f.set_xlabel(
        "指标每增加 1 个标准差对应的效应比 (95% CI)",
        fontsize=8.6,
        color="#111111",
        labelpad=5.5,
    )


def _generate_left_manhattan_data():
    """Synthetic regional association data resembling left panel (-log10 P: 0..100)."""
    rng = np.random.default_rng(401)
    # Gray background variants across [6.90, 7.43]
    x_g = rng.uniform(6.908, 7.432, 1450)
    y_g = np.abs(rng.normal(0.6, 1.25, 1450))
    # Subtle localized gray clusters
    x_g2 = rng.normal(7.19, 0.035, 180)
    y_g2 = rng.exponential(3.0, 180)
    x_g = np.clip(np.concatenate([x_g, x_g2]), 6.905, 7.435)
    y_g = np.clip(np.concatenate([y_g, y_g2]), 0.1, 18.0)

    # Extra gray outliers matching the mid-tower scatter in the reference
    extra_gray_x = np.array([7.175, 7.168, 7.185, 7.188, 7.182, 7.242, 7.272, 7.192, 7.180, 7.176, 7.205, 7.226])
    extra_gray_y = np.array([66.4, 49.0, 48.2, 47.4, 26.8, 27.1, 25.4, 22.8, 19.2, 18.0, 16.5, 15.8])
    x_g = np.concatenate([x_g, extra_gray_x])
    y_g = np.concatenate([y_g, extra_gray_y])

    # LD bin 0-0.2 (blue)
    x_b = rng.uniform(6.912, 7.420, 420)
    y_b = np.abs(rng.normal(0.7, 1.6, 420))
    # Local blue clusters around 7.11-7.14, 7.17-7.24, 7.27-7.35
    xb_c1 = rng.normal(7.125, 0.015, 75)
    yb_c1 = rng.uniform(1.0, 14.5, 75)
    xb_c2 = rng.normal(7.198, 0.024, 110)
    yb_c2 = np.clip(rng.exponential(5.5, 110) + 1.0, 0.8, 28.5)
    xb_c3 = rng.normal(7.255, 0.030, 80)
    yb_c3 = np.clip(rng.exponential(3.2, 80) + 0.8, 0.5, 15.0)
    xb_c4 = rng.normal(7.325, 0.028, 45)
    yb_c4 = np.clip(rng.exponential(2.5, 45) + 0.6, 0.4, 10.5)
    xb_c5 = rng.normal(7.040, 0.014, 30)
    yb_c5 = np.clip(rng.exponential(2.0, 30) + 0.4, 0.3, 8.2)
    x_b = np.clip(np.concatenate([x_b, xb_c1, xb_c2, xb_c3, xb_c4, xb_c5]), 6.910, 7.425)
    y_b = np.clip(np.concatenate([y_b, yb_c1, yb_c2, yb_c3, yb_c4, yb_c5]), 0.1, 29.0)

    # LD bin 0.2-0.4 (cyan)
    x_c = np.array([7.184, 7.224, 7.274, 7.172, 7.168, 7.195])
    y_c = np.array([50.8, 27.3, 26.8, 7.2, 3.8, 4.5])

    # LD bin 0.4-0.6 (green)
    x_gr = np.array([7.176, 7.166])
    y_gr = np.array([4.6, 2.2])

    # LD bin 0.6-0.8 (orange)
    x_o = np.array([7.171, 7.172, 7.169, 7.173])
    y_o = np.array([76.5, 77.8, 80.2, 78.6])

    # LD bin 0.8-1.0 (red)
    x_r = np.array([7.162, 7.163, 7.164, 7.165, 7.166, 7.168, 7.169, 7.171, 7.173, 7.174, 7.175, 7.170])
    y_r = np.array([84.2, 85.1, 86.2, 87.3, 88.0, 88.7, 89.2, 87.8, 90.4, 89.6, 86.0, 78.2])

    # Lead marker diamond
    lead = (7.178, 93.2)

    return {
        "gray": (x_g, y_g),
        "blue": (x_b, y_b),
        "cyan": (x_c, y_c),
        "green": (x_gr, y_gr),
        "orange": (x_o, y_o),
        "red": (x_r, y_r),
        "lead": lead,
    }


def _generate_right_manhattan_data():
    """Synthetic regional association data resembling right panel (-log10 P: 0..8)."""
    rng = np.random.default_rng(402)
    # Gray background variants across [6.90, 7.43]
    x_g = rng.uniform(6.908, 7.432, 1650)
    y_g = np.clip(rng.exponential(0.88, 1650), 0.03, 5.2)
    # Additional elevated scatter mirroring the reference
    x_gp = rng.uniform(6.935, 7.420, 105)
    y_gp = np.clip(rng.normal(1.65, 0.82, 105), 0.3, 4.4)
    x_g_hi = np.array([
        7.075, 7.084, 7.092, 7.108, 7.120, 7.145, 7.196, 7.216, 7.232, 7.238,
        7.253, 7.262, 7.274, 7.289, 7.310, 7.332, 7.336, 7.340, 7.392, 7.402,
        7.048, 7.058, 7.065, 7.136, 7.175, 7.192, 7.202, 7.224, 7.246, 7.270,
        7.302, 7.326, 7.362, 7.386,
    ])
    y_g_hi = np.array([
        4.15, 5.18, 4.45, 4.62, 3.12, 3.24, 6.08, 7.05, 6.95, 5.12,
        7.68, 5.68, 4.82, 3.85, 4.18, 5.75, 5.52, 4.92, 3.25, 2.95,
        2.90, 2.85, 3.05, 3.18, 3.45, 3.30, 3.10, 3.15, 3.55, 3.42,
        3.20, 3.35, 3.05, 2.95,
    ])
    x_g = np.clip(np.concatenate([x_g, x_gp, x_g_hi]), 6.905, 7.435)
    y_g = np.clip(np.concatenate([y_g, y_gp, y_g_hi]), 0.02, 7.85)

    # LD bin 0-0.2 (blue)
    x_b = rng.uniform(6.912, 7.420, 560)
    y_b = np.clip(rng.exponential(0.55, 560), 0.02, 3.1)
    xb_hi = np.array([7.068, 7.098, 7.138, 7.168, 7.205, 7.245, 7.285, 7.318, 7.340, 7.310])
    yb_hi = np.array([1.75, 1.85, 2.65, 3.18, 2.25, 2.02, 2.12, 2.68, 4.88, 1.90])
    x_b = np.clip(np.concatenate([x_b, xb_hi]), 6.910, 7.425)
    y_b = np.clip(np.concatenate([y_b, yb_hi]), 0.02, 5.0)

    # LD bin 0.2-0.4 (cyan)
    x_c = np.array([7.152, 7.185, 7.224, 7.274])
    y_c = np.array([0.82, 0.96, 1.12, 1.05])

    # LD bin 0.4-0.6 (green)
    x_gr = np.array([7.166])
    y_gr = np.array([1.15])

    # LD bin 0.6-0.8 (orange)
    x_o = np.array([7.155, 7.160, 7.158])
    y_o = np.array([4.72, 4.86, 4.98])

    # LD bin 0.8-1.0 (red)
    x_r = np.array([7.146, 7.148, 7.150, 7.152, 7.154, 7.156, 7.158, 7.161, 7.163, 7.165, 7.159, 7.153])
    y_r = np.array([5.15, 5.02, 5.26, 5.38, 5.48, 5.30, 5.18, 5.42, 5.25, 5.12, 5.08, 4.95])

    lead = (7.163, 5.82)

    return {
        "gray": (x_g, y_g),
        "blue": (x_b, y_b),
        "cyan": (x_c, y_c),
        "green": (x_gr, y_gr),
        "orange": (x_o, y_o),
        "red": (x_r, y_r),
        "lead": lead,
    }


def _draw_manhattan_panel(fig, rect, data, ylim, yticks, colors, show_legend=False, lead_offset=(0.015, 5.0)):
    """Draw a single regional Manhattan plot with right recombination rate axis."""
    ax = fig.add_axes(rect)
    ax.set_facecolor("#FFFFFF")

    # Right axis: recombination rate (%)
    ax_r = ax.twinx()
    ax_r.set_ylim(-2.0, 102.0)
    ax_r.set_yticks([0, 20, 40, 60, 80, 100])
    ax_r.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=7.6, color="#111111")
    ax_r.set_ylabel("耦合速率 (%)", fontsize=8.5, color="#111111", rotation=270, labelpad=12.0)
    ax_r.tick_params(axis="y", length=3.0, width=0.7, color=colors["spine"])
    for sp in ("top", "left", "bottom"):
        ax_r.spines[sp].set_visible(False)
    ax_r.spines["right"].set_color(colors["spine"])
    ax_r.spines["right"].set_linewidth(0.75)

    # Recombination curve behind points
    x_curve = np.linspace(6.915, 7.425, 650)
    y_curve = _build_recomb_curve(x_curve)
    ax_r.plot(x_curve, y_curve, color=colors["recomb"], lw=0.85, alpha=0.92, zorder=1)
    ax.set_zorder(ax_r.get_zorder() + 1)
    ax.patch.set_visible(False)

    # Horizontal significance threshold line at -log10(5e-8) = 7.301
    ax.axhline(7.301, color=colors["sig_line"], ls="--", lw=0.95, zorder=1.5)

    # Scatter points ordered from background to foreground
    ld_cols = colors["ld_bins"]  # [red, orange, green, cyan, blue]
    xg, yg = data["gray"]
    ax.scatter(xg, yg, s=27, facecolor=colors["bg_gray"], edgecolor=colors["bg_edge"], lw=0.52, zorder=2.0)
    xb, yb = data["blue"]
    ax.scatter(xb, yb, s=29, facecolor=ld_cols[4], edgecolor=colors["pt_edge"], lw=0.56, zorder=3.0)
    xc, yc = data["cyan"]
    ax.scatter(xc, yc, s=33, facecolor=ld_cols[3], edgecolor=colors["pt_edge"], lw=0.60, zorder=3.5)
    xgr, ygr = data["green"]
    ax.scatter(xgr, ygr, s=33, facecolor=ld_cols[2], edgecolor=colors["pt_edge"], lw=0.60, zorder=4.0)
    xo, yo = data["orange"]
    ax.scatter(xo, yo, s=35, facecolor=ld_cols[1], edgecolor=colors["pt_edge"], lw=0.62, zorder=4.5)
    xr, yr = data["red"]
    ax.scatter(xr, yr, s=38, facecolor=ld_cols[0], edgecolor=colors["pt_edge"], lw=0.65, zorder=5.0)

    # Lead diamond marker
    lx, ly = data["lead"]
    ax.scatter(
        [lx],
        [ly],
        marker="D",
        s=44,
        facecolor=colors["lead"],
        edgecolor="#111111",
        lw=0.75,
        zorder=6.0,
    )
    ax.annotate(
        "主节点 S4927",
        xy=(lx, ly),
        xytext=(lx + lead_offset[0], ly + lead_offset[1]),
        fontsize=7.8,
        color="#111111",
        ha="left",
        va="bottom",
        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.75, shrinkA=1.0, shrinkB=2.5),
        zorder=7.0,
    )

    if show_legend:
        labels = ["0.8–1.0", "0.6–0.8", "0.4–0.6", "0.2–0.4", "0–0.2"]
        handles = [
            mlines.Line2D(
                [],
                [],
                linestyle="None",
                marker="o",
                markersize=5.6,
                markerfacecolor=ld_cols[i],
                markeredgecolor="#111111",
                markeredgewidth=0.55,
                label=labels[i],
            )
            for i in range(5)
        ]
        leg = ax.legend(
            handles=handles,
            title=r"相关性 ($r^2$)",
            title_fontsize=8.2,
            fontsize=7.8,
            loc="upper right",
            bbox_to_anchor=(0.985, 0.945),
            frameon=False,
            handletextpad=0.35,
            labelspacing=0.38,
            borderpad=0.2,
        )
        leg._legend_box.align = "left"

    ax.set_xlim(6.90, 7.45)
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.set_yticklabels([str(t) for t in yticks], fontsize=7.6, color="#111111")
    ax.set_xticks([])
    ax.set_ylabel(r"$-\log_{10}(P)$", fontsize=8.6, color="#111111", labelpad=4.0)
    ax.tick_params(axis="y", length=3.0, width=0.7, color=colors["spine"])
    for sp in ("top", "bottom", "left", "right"):
        ax.spines[sp].set_color(colors["spine"])
        ax.spines[sp].set_linewidth(0.75)

    return ax


def _draw_track_panel(fig, rect, colors):
    """Draw the bottom domain-neutral module/segment track panel."""
    ax = fig.add_axes(rect)
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(6.90, 7.45)
    ax.set_ylim(-0.6, 9.75)

    # Subtle horizontal row guides
    for row_y in range(10):
        ax.axhline(row_y, color=colors["track_grid"], lw=0.45, zorder=0)

    # (row_idx, start, end, label, direction, exon_fracs)
    tracks = [
        # Row 9 (top)
        (9, 6.902, 7.055, "←MOD-01", "L", [0.95]),
        (9, 7.152, 7.200, "←MOD-02", "L", [0.18, 0.48, 0.80]),
        (9, 7.232, 7.272, "←MOD-03", "L", [0.2, 0.72]),
        (9, 7.318, 7.372, "MOD-04→", "R", [0.25, 0.55, 0.85]),
        # Row 8
        (8, 6.982, 7.015, "MOD-05→", "R", [0.25, 0.75]),
        (8, 7.105, 7.128, "←MOD-06", "L", [0.3, 0.7]),
        (8, 7.175, 7.212, "←MOD-07", "L", [0.15, 0.48, 0.82]),
        (8, 7.258, 7.302, "MOD-08→", "R", [0.22, 0.58, 0.86]),
        (8, 7.358, 7.402, "MOD-09→", "R", [0.22, 0.65]),
        # Row 7
        (7, 6.995, 7.022, "MOD-10→", "R", [0.2, 0.75]),
        (7, 7.125, 7.148, "MOD-11→", "R", [0.4]),
        (7, 7.218, 7.252, "←MOD-12", "L", [0.25, 0.72]),
        (7, 7.288, 7.322, "←MOD-13", "L", [0.2, 0.55, 0.88]),
        (7, 7.378, 7.412, "←MOD-14", "L", [0.25, 0.72]),
        # Row 6
        (6, 6.992, 7.018, "MOD-15→", "R", [0.45]),
        (6, 7.195, 7.232, "MOD-16→", "R", [0.22, 0.68]),
        (6, 7.288, 7.318, "←MOD-17", "L", [0.3, 0.75]),
        (6, 7.382, 7.415, "←MOD-18", "L", [0.2, 0.7]),
        # Row 5
        (5, 7.010, 7.024, "MOD-19→", "R", [0.5]),
        (5, 7.205, 7.235, "←MOD-20", "L", [0.25, 0.72]),
        (5, 7.295, 7.325, "←MOD-21", "L", [0.2, 0.58, 0.85]),
        (5, 7.400, 7.428, "MOD-22→", "R", [0.3, 0.7]),
        # Row 4
        (4, 7.012, 7.026, "←MOD-23", "L", [0.45]),
        (4, 7.205, 7.242, "←MOD-24", "L", [0.2, 0.5, 0.8]),
        (4, 7.320, 7.350, "←MOD-25", "L", [0.28, 0.72]),
        # Row 3
        (3, 7.015, 7.028, "←MOD-26", "L", [0.5]),
        (3, 7.218, 7.258, "←MOD-27", "L", [0.2, 0.5, 0.82]),
        (3, 7.335, 7.362, "MOD-28→", "R", [0.3, 0.75]),
        # Row 2
        (2, 7.018, 7.032, "MOD-29→", "R", [0.45]),
        (2, 7.235, 7.265, "←MOD-30", "L", [0.2, 0.65]),
        (2, 7.428, 7.438, "", "R", [0.5]),
        # Row 1
        (1, 7.022, 7.038, "MOD-31→", "R", [0.45]),
        (1, 7.242, 7.268, "←MOD-32", "L", [0.3, 0.75]),
        # Row 0
        (0, 7.028, 7.055, "←MOD-33", "L", [0.3, 0.75]),
        (0, 7.282, 7.305, "←MOD-34", "L", [0.25, 0.75]),
    ]

    tc = colors["track_color"]
    for row_y, s, e, lbl, _d, fracs in tracks:
        bar_y = row_y - 0.16
        ax.plot([s, e], [bar_y, bar_y], color=tc, lw=0.85, zorder=2)
        for f in fracs:
            ex = s + f * (e - s)
            w = max(0.0022, (e - s) * 0.08)
            rect_patch = mpatches.Rectangle(
                (ex - w / 2.0, bar_y - 0.17),
                w,
                0.34,
                facecolor=tc,
                edgecolor=tc,
                lw=0.25,
                zorder=3,
            )
            ax.add_patch(rect_patch)
        if lbl:
            ax.text(
                (s + e) / 2.0,
                row_y + 0.11,
                lbl,
                fontsize=4.7,
                color="#1A1A1A",
                ha="center",
                va="bottom",
                zorder=4,
            )

    ax.set_xticks([7.0, 7.1, 7.2, 7.3, 7.4])
    ax.set_xticklabels(["7.0", "7.1", "7.2", "7.3", "7.4"], fontsize=7.8, color="#111111")
    ax.set_yticks([])
    ax.set_xlabel("序列区段 17 (Mb)", fontsize=8.6, color="#111111", labelpad=4.5)
    ax.tick_params(axis="x", length=3.0, width=0.7, color=colors["spine"])
    for sp in ("top", "bottom", "left", "right"):
        ax.spines[sp].set_color(colors["spine"])
        ax.spines[sp].set_linewidth(0.72)

    return ax


def build_figure(out_png: Path):
    colors = _resolve_colors()
    fig = plt.figure(figsize=(8.6, 11.03), dpi=240, facecolor="#FFFFFF")

    # Panel a: Forest plot + summary table
    _draw_forest_panel(fig, colors)

    # Panel b label
    fig.text(
        0.010,
        0.530,
        "b",
        fontsize=12.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )

    # Left & right Manhattan + track geometry
    left_m_rect = [0.060, 0.205, 0.370, 0.308]
    left_t_rect = [0.060, 0.056, 0.370, 0.138]
    right_m_rect = [0.562, 0.205, 0.370, 0.308]
    right_t_rect = [0.562, 0.056, 0.370, 0.138]

    left_data = _generate_left_manhattan_data()
    right_data = _generate_right_manhattan_data()

    _draw_manhattan_panel(
        fig,
        left_m_rect,
        left_data,
        ylim=(-2.0, 102.0),
        yticks=[0, 20, 40, 60, 80, 100],
        colors=colors,
        show_legend=True,
        lead_offset=(0.022, 4.0),
    )
    _draw_track_panel(fig, left_t_rect, colors)

    _draw_manhattan_panel(
        fig,
        right_m_rect,
        right_data,
        ylim=(-0.18, 8.35),
        yticks=[0, 2, 4, 6, 8],
        colors=colors,
        show_legend=False,
        lead_offset=(0.028, 0.36),
    )
    _draw_track_panel(fig, right_t_rect, colors)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    build_figure(out_path)
