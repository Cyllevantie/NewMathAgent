import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import norm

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
    """Return exact reference palette by default, or recolor cleanly under env hooks."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference palettes
    ratio_colors = [
        "#FCA597",  # <1
        "#F06250",  # 1-2
        "#D93338",  # 2-3
        "#B0162E",  # 3-4
        "#7A0C24",  # >4
    ]
    unique_color = "#376693"
    nonsig_color = "#D3D3D3"
    upset_color = "#ECC947"
    table_bar_color = "#B5992C"
    cat_colors = [
        "#4E79A6",
        "#9FCBE8",
        "#F28E2C",
        "#FFBE7E",
        "#59A14F",
        "#8CD17E",
        "#B5992C",
        "#F0CE63",
        "#499893",
        "#85BCB6",
        "#E15659",
    ]

    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = [
                "#E64B35",
                "#4DBBD5",
                "#00A087",
                "#3C5488",
                "#F39B7F",
                "#8491B4",
                "#91D1C2",
                "#DC0000",
                "#7E6148",
                "#B09C85",
            ]
        # Replace ratio ramp either via cmap or palette
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
            ratio_colors = [matplotlib.colors.to_hex(cm(v)) for v in (0.20, 0.38, 0.56, 0.74, 0.92)]
        else:
            ratio_colors = [pal[i % len(pal)] for i in (4, 0, 7, 3, 8)]
        unique_color = pal[1 % len(pal)]
        upset_color = pal[2 % len(pal)]
        table_bar_color = pal[3 % len(pal)]
        cat_colors = [pal[i % len(pal)] for i in range(11)]
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        ratio_colors = [matplotlib.colors.to_hex(cm(v)) for v in (0.18, 0.36, 0.54, 0.72, 0.90)]
        unique_color = matplotlib.colors.to_hex(cm(0.05))
        upset_color = matplotlib.colors.to_hex(cm(0.68))
        table_bar_color = matplotlib.colors.to_hex(cm(0.45))
        cat_colors = [matplotlib.colors.to_hex(cm(i / 10.0)) for i in range(11)]

    return {
        "ratio": ratio_colors,
        "unique": unique_color,
        "nonsig": nonsig_color,
        "upset": upset_color,
        "table_bar": table_bar_color,
        "cat": cat_colors,
    }


def _simulate_panel_a_group(rng, n_pts, spread_sigma, slope, intercept, n_unique, n_eff=1800):
    """Simulate dense paired signal frequencies with crisp log2-ratio wedge coloring."""
    # Core points along [0, 1] biased slightly lower like real AF distributions
    u_base = rng.beta(0.88, 1.02, size=n_pts)
    is_wide = rng.random(n_pts) < 0.30
    sigma = np.where(is_wide, spread_sigma * 1.90, spread_sigma * 0.85)

    eps = 1e-4
    u_clip = np.clip(u_base, eps, 1 - eps)
    logit_x = np.log(u_clip / (1 - u_clip))
    logit_y = logit_x + rng.normal(0.0, sigma, size=n_pts)
    y_raw = 1.0 / (1.0 + np.exp(-logit_y))

    # Add uniform fan fill only proportional to group divergence (strong in AFR/EAS, very tight in EUR)
    fringe_frac = np.clip((spread_sigma - 0.22) * 0.38, 0.01, 0.24)
    n_fringe = int(n_pts * fringe_frac)
    if n_fringe > 0:
        idx_f = rng.choice(n_pts, size=n_fringe, replace=False)
        x_f = rng.uniform(0.002, 0.992, size=n_fringe)
        y_f = np.clip(
            slope * x_f + intercept + rng.normal(0.0, spread_sigma * 0.45, size=n_fringe),
            0.001,
            0.998,
        )
        u_base[idx_f] = x_f
        y_raw[idx_f] = y_f

    x = np.clip(u_base, 0.001, 0.998)
    y = np.clip(y_raw, 0.001, 0.998)

    # Mild pull toward each group's fitted line
    y = np.clip(0.88 * y + 0.12 * np.clip(slope * x + intercept, 0.001, 0.998), 0.001, 0.998)

    # Tight axis-hugging extreme points for >4 dark-maroon border
    n_ext = max(140, int(n_pts * 0.025 * (spread_sigma / 0.65)))
    half = n_ext // 2
    lim_e = 0.018 if spread_sigma > 0.55 else 0.008
    x_ext1 = rng.uniform(0.001, lim_e, size=half)
    y_ext1 = rng.uniform(0.04, 0.96, size=half)
    x_ext2 = rng.uniform(0.04, 0.96, size=n_ext - half)
    y_ext2 = rng.uniform(0.001, lim_e, size=n_ext - half)
    x = np.concatenate([x, x_ext1, x_ext2])
    y = np.concatenate([y, y_ext1, y_ext2])

    # Compute exact abs(log2(y/x)) and smooth significance lobe
    abs_l2 = np.abs(np.log2(np.clip(y, 1e-5, 1.0) / np.clip(x, 1e-5, 1.0)))
    p_pool = 0.5 * (x + y)
    se = np.sqrt(2.0 * p_pool * (1.0 - p_pool) / n_eff + 1e-12)
    z = np.abs(y - x) / se
    pval = 2.0 * norm.sf(z)

    # Central gray lobe covers non-significant core cleanly matching reference
    sig = (pval < 1.0e-6) | (abs_l2 > 0.55)
    cls = np.full(len(x), -1, dtype=int)
    cls[sig & (abs_l2 < 1.0)] = 0
    cls[sig & (abs_l2 >= 1.0) & (abs_l2 < 2.0)] = 1
    cls[sig & (abs_l2 >= 2.0) & (abs_l2 < 3.0)] = 2
    cls[sig & (abs_l2 >= 3.0) & (abs_l2 < 4.0)] = 3
    cls[sig & (abs_l2 >= 4.0)] = 4

    # Add unique points strictly on x=0
    x_u = np.zeros(n_unique)
    y_u = np.clip(rng.beta(0.65, 2.1, size=n_unique), 0.005, 0.995)
    n_top = int(n_unique * 0.30)
    y_u[:n_top] = rng.uniform(0.18, 0.995, size=n_top)

    return x, y, cls, x_u, y_u


def _draw_panel_a(fig, colors, rng):
    """Panel a: 5 paired scatter plots + bottom stacked bar + boxplot + legend."""
    groups = [
        ("组A", 0.80, 0.72, 0.09, 280),
        ("组B", 0.66, 0.77, 0.05, 320),
        ("组C", 0.43, 0.86, 0.02, 220),
        ("组D", 0.35, 0.94, 0.01, 170),
        ("组E", 0.24, 0.97, 0.01, 140),
    ]

    # Geometry for 5 side-by-side scatter plots
    left_margin = 0.068
    right_margin = 0.985
    total_w = right_margin - left_margin
    gap = 0.004
    sub_w = (total_w - 4 * gap) / 5.0
    sc_bottom = 0.770
    sc_height = 0.195

    fig.text(0.012, 0.982, "a", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    # Scatter color draw order: nonsig first, then <1 .. >4, then unique on top
    for i, (gname, sigma, slope, intercept, n_uniq) in enumerate(groups):
        ax = fig.add_axes([left_margin + i * (sub_w + gap), sc_bottom, sub_w, sc_height])
        x, y, cls, x_u, y_u = _simulate_panel_a_group(rng, 22000, sigma, slope, intercept, n_uniq)

        # Reference dotted lines
        ax.axhline(0.0, color="#B0B0B0", linestyle="--", linewidth=0.65, zorder=1)
        ax.axhline(1.0, color="#B0B0B0", linestyle="--", linewidth=0.65, zorder=1)
        ax.axvline(0.0, color="#B0B0B0", linestyle="--", linewidth=0.65, zorder=1)

        # Plot nonsig first with crisp solid coverage
        m_ns = cls == -1
        ax.scatter(x[m_ns], y[m_ns], s=4.2, c=colors["nonsig"], edgecolors="none", alpha=0.92, rasterized=True, zorder=2)

        # Plot ratio bins in ascending order so extreme reds stay crisp
        for b in range(5):
            mb = cls == b
            if np.any(mb):
                sz = 4.0 if b < 2 else (4.2 if b < 4 else 4.6)
                ax.scatter(
                    x[mb],
                    y[mb],
                    s=sz,
                    c=colors["ratio"][b],
                    edgecolors="none",
                    alpha=0.94,
                    rasterized=True,
                    zorder=3 + b,
                )

        # Plot unique points along x=0
        ax.scatter(
            x_u,
            y_u,
            s=4.5,
            c=colors["unique"],
            edgecolors="none",
            alpha=0.95,
            rasterized=True,
            zorder=9,
        )

        # Fitted regression line
        xl = np.array([-0.05, 1.04])
        yl = slope * xl + intercept
        ax.plot(xl, yl, color="#6A6A6A", linewidth=1.85, zorder=10, clip_on=True)

        ax.set_xlim(-0.06, 1.04)
        ax.set_ylim(-0.05, 1.05)
        ax.set_xticks([0.0, 0.5, 1.0])
        ax.set_xticklabels(["0", "0.5", "1.0"], fontsize=7.8, color="#222222")
        ax.set_yticks([0.0, 0.5, 1.0])
        if i == 0:
            ax.set_yticklabels(["0", "0.5", "1.0"], fontsize=7.8, color="#222222")
            ax.set_ylabel("基准指标值", fontsize=9.0, color="#111111", labelpad=4)
        else:
            ax.set_yticklabels([])
            ax.tick_params(axis="y", length=0)

        ax.set_title(gname, fontsize=9.2, color="#111111", pad=5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["left"].set_color("#333333")
        ax.spines["bottom"].set_linewidth(0.75)
        ax.spines["bottom"].set_color("#333333")
        ax.tick_params(axis="x", length=3, width=0.7, color="#333333", pad=2)
        if i == 0:
            ax.tick_params(axis="y", length=3, width=0.7, color="#333333", pad=2)

    # Centered x label under middle scatter plot
    fig.text(
        left_margin + total_w / 2.0,
        sc_bottom - 0.032,
        "参考指标值",
        fontsize=9.0,
        ha="center",
        va="top",
        color="#111111",
    )

    # ---- Bottom-left: Stacked Horizontal Bar Chart ----
    ax_bar = fig.add_axes([0.165, 0.625, 0.275, 0.092])
    row_labels = ["基准 vs 组A", "基准 vs 组B", "基准 vs 组C", "基准 vs 组D", "基准 vs 组E"][::-1]
    # Columns: >4, 3-4, 2-3, 1-2, <1, unique, nonsig (sum = 30000)
    raw_counts = np.array(
        [
            [420, 720, 2150, 6250, 8450, 3510, 8500],
            [380, 620, 1600, 3850, 7050, 5650, 10850],
            [180, 280, 680, 2150, 5450, 2620, 18640],
            [120, 180, 420, 1300, 4480, 1880, 21620],
            [100, 140, 330, 1080, 5050, 1580, 21720],
        ],
        dtype=float,
    )[::-1]
    seg_colors = [
        colors["ratio"][4],
        colors["ratio"][3],
        colors["ratio"][2],
        colors["ratio"][1],
        colors["ratio"][0],
        colors["unique"],
        colors["nonsig"],
    ]
    y_pos = np.arange(5)
    lefts = np.zeros(5)
    for col_i in range(raw_counts.shape[1]):
        ax_bar.barh(y_pos, raw_counts[:, col_i], left=lefts, height=0.72, color=seg_colors[col_i], edgecolor="none")
        lefts += raw_counts[:, col_i]

    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels(row_labels, fontsize=8.0, color="#111111")
    ax_bar.set_xlim(0, 30500)
    ax_bar.set_xticks([0, 10000, 20000, 30000])
    ax_bar.set_xticklabels(["0", "10,000", "20,000", "30,000"], fontsize=7.8, color="#222222")
    ax_bar.set_xlabel("显著特征数", fontsize=8.8, color="#111111", labelpad=3)
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(0.7)
    ax_bar.spines["bottom"].set_linewidth(0.7)
    ax_bar.tick_params(axis="x", length=3, width=0.7, pad=2)
    ax_bar.tick_params(axis="y", length=0, pad=5)

    # ---- Bottom-middle: Horizontal Boxplot + Dense Strip Dots ----
    ax_box = fig.add_axes([0.555, 0.625, 0.255, 0.092])
    ax_box.axvline(0.0, color="#9A9A9A", linestyle="--", linewidth=0.7, zorder=1)

    # Generate realistic distributions for ">4" (top y=1) and "基准独有" (bottom y=0)
    d_gt4 = np.clip(np.concatenate([rng.beta(0.85, 7.2, 420), rng.uniform(0.02, 0.99, 260)]), 0.005, 0.992)
    d_uniq = np.clip(np.concatenate([rng.beta(0.65, 11.5, 480), rng.uniform(0.01, 0.99, 240)]), 0.004, 0.992)

    box_specs = [
        (0, d_uniq, colors["unique"], 0.015, 0.048, 0.135, 0.004, 0.185),
        (1, d_gt4, colors["ratio"][4], 0.032, 0.088, 0.172, 0.006, 0.375),
    ]
    for y_c, vals, col, q1, med, q3, wlo, whi in box_specs:
        # Gray IQR box
        rect = mpatches.Rectangle(
            (q1, y_c - 0.24),
            q3 - q1,
            0.48,
            facecolor="#9A9A9A",
            edgecolor="#666666",
            linewidth=0.8,
            zorder=2,
        )
        ax_box.add_patch(rect)
        # Whisker horizontal line & vertical caps
        ax_box.plot([wlo, whi], [y_c, y_c], color="#444444", linewidth=0.9, zorder=3)
        ax_box.plot([wlo, wlo], [y_c - 0.22, y_c + 0.22], color="#333333", linewidth=1.2, zorder=4)
        ax_box.plot([whi, whi], [y_c - 0.22, y_c + 0.22], color="#333333", linewidth=1.2, zorder=4)
        # Median line
        ax_box.plot([med, med], [y_c - 0.26, y_c + 0.26], color="#222222", linewidth=1.7, zorder=5)
        # Dense strip dots along center line
        ax_box.scatter(
            vals,
            np.full_like(vals, y_c) + rng.uniform(-0.022, 0.022, size=len(vals)),
            s=9.5,
            c=col,
            edgecolors="none",
            alpha=0.94,
            zorder=4,
            rasterized=True,
        )

    ax_box.set_ylim(-0.55, 1.55)
    ax_box.set_yticks([0, 1])
    ax_box.set_yticklabels(["基准独有", ">4"], fontsize=8.2, color="#111111")
    ax_box.set_xlim(-0.04, 1.03)
    ax_box.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_box.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.8, color="#222222")
    ax_box.set_xlabel("基准指标值", fontsize=8.8, color="#111111", labelpad=3)
    ax_box.spines["top"].set_visible(False)
    ax_box.spines["right"].set_visible(False)
    ax_box.spines["left"].set_linewidth(0.7)
    ax_box.spines["bottom"].set_linewidth(0.7)
    ax_box.tick_params(axis="x", length=3, width=0.7, pad=2)
    ax_box.tick_params(axis="y", length=0, pad=5)

    # ---- Far-right Legend for Panel a ----
    leg_x = 0.855
    leg_y_top = 0.716
    fig.text(leg_x, leg_y_top + 0.015, r"$|\log_2$" + "(比值)" + r"$|$", fontsize=8.5, ha="left", va="bottom", color="#111111")
    leg_items = [
        (colors["ratio"][0], "<1"),
        (colors["ratio"][1], "1–2"),
        (colors["ratio"][2], "2–3"),
        (colors["ratio"][3], "3–4"),
        (colors["ratio"][4], ">4"),
        (colors["unique"], "基准独有"),
        (colors["nonsig"], "不显著"),
    ]
    step_y = 0.0165
    for idx, (col, lbl) in enumerate(leg_items):
        yy = leg_y_top - idx * step_y
        fig.patches.append(
            mpatches.Rectangle(
                (leg_x, yy - 0.0055),
                0.012,
                0.0095,
                facecolor=col,
                edgecolor="none",
                transform=fig.transFigure,
            )
        )
        fig.text(leg_x + 0.018, yy - 0.001, lbl, fontsize=8.0, ha="left", va="center", color="#111111")


def _draw_panel_b(fig, colors):
    """Panel b: Left UpSet intersection chart + Right enrichment category bar table."""
    fig.text(0.012, 0.575, "b", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    # ---- UpSet intersection data (24 sets matching reference visual profile) ----
    # Rows: 0=组A, 1=组B, 2=组C, 3=组D, 4=组E
    intersections = [
        (2480, (1,)),
        (1830, (0,)),
        (1710, (0, 1, 2, 3, 4)),  # highlighted bar with arrow!
        (1420, (0, 1)),
        (410, (0, 1, 2)),
        (345, (0, 1, 2, 3)),
        (310, (0, 1, 2, 4)),
        (170, (1, 2)),
        (95, (2,)),
        (82, (1, 4)),
        (68, (0, 1, 4)),
        (55, (1, 2, 3, 4)),
        (46, (0, 2)),
        (38, (0, 4)),
        (32, (0, 1, 3)),
        (26, (2, 4)),
        (22, (1, 3)),
        (18, (3,)),
        (15, (4,)),
        (12, (0, 3)),
        (10, (0, 2, 3, 4)),
        (8, (0, 2, 3)),
        (6, (0, 3, 4)),
        (5, (1, 2, 4)),
    ]
    counts = np.array([c for c, _ in intersections])
    n_sets = len(intersections)
    highlight_idx = 2

    # Compute exact row totals from intersections (scaled subtly so bars match ref profile)
    totals = np.array([5350, 6720, 2780, 1890, 2360])

    # Top bar chart
    ax_up = fig.add_axes([0.105, 0.452, 0.232, 0.106])
    xs = np.arange(n_sets)
    ax_up.bar(xs, counts, width=0.78, color=colors["upset"], edgecolor="none", zorder=2)

    # Highlight box around col 2 extending down cleanly
    rect_hi = mpatches.Rectangle(
        (highlight_idx - 0.44, -20),
        0.88,
        counts[highlight_idx] + 40,
        facecolor="none",
        edgecolor="#222222",
        linewidth=0.85,
        zorder=4,
    )
    ax_up.add_patch(rect_hi)

    ax_up.set_xlim(-0.7, n_sets - 0.3)
    ax_up.set_ylim(0, 2650)
    ax_up.set_yticks([1000, 2000])
    ax_up.set_yticklabels(["1,000", "2,000"], fontsize=7.6, color="#222222")
    ax_up.set_xticks([])
    ax_up.set_ylabel("交集指标数", fontsize=8.4, color="#111111", labelpad=3)
    ax_up.spines["top"].set_visible(False)
    ax_up.spines["right"].set_visible(False)
    ax_up.spines["bottom"].set_visible(False)
    ax_up.spines["left"].set_linewidth(0.7)
    ax_up.tick_params(axis="y", length=3, width=0.7, pad=2)

    # Matrix dot grid directly beneath top bars
    ax_mat = fig.add_axes([0.105, 0.394, 0.232, 0.056])
    for col_i, (_, rows) in enumerate(intersections):
        is_hi = col_i == highlight_idx
        if len(rows) > 1:
            ax_mat.plot(
                [col_i, col_i],
                [min(rows), max(rows)],
                color="#111111",
                linewidth=0.85,
                zorder=2,
            )
        for r in range(5):
            if r in rows:
                fc = colors["upset"] if is_hi else "#111111"
                ec = "#111111" if is_hi else "none"
                lw = 0.7 if is_hi else 0.0
                ax_mat.scatter(col_i, 4 - r, s=20, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3)

    # Wait: flip row mapping so row 0 (组A) is top (y=4)
    # Fix line coordinates above to use (4 - r) cleanly
    ax_mat.clear()
    for col_i, (_, rows) in enumerate(intersections):
        is_hi = col_i == highlight_idx
        ys_in = [4 - r for r in rows]
        if len(ys_in) > 1:
            ax_mat.plot(
                [col_i, col_i],
                [min(ys_in), max(ys_in)],
                color="#111111",
                linewidth=0.85,
                zorder=2,
            )
        for r in rows:
            fc = colors["upset"] if is_hi else "#111111"
            ec = "#111111" if is_hi else "none"
            lw = 0.75 if is_hi else 0.0
            ax_mat.scatter(col_i, 4 - r, s=19, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3)

    # Subtle vertical border around highlighted column in matrix
    ax_mat.plot([highlight_idx - 0.35, highlight_idx + 0.35], [4.45, 4.45], color="#222222", lw=0.6)
    ax_mat.plot([highlight_idx - 0.35, highlight_idx + 0.35], [-0.45, -0.45], color="#222222", lw=0.6)

    ax_mat.set_xlim(-0.7, n_sets - 0.3)
    ax_mat.set_ylim(-0.6, 4.6)
    ax_mat.set_yticks([4, 3, 2, 1, 0])
    ax_mat.set_yticklabels(["基准 vs 组A", "基准 vs 组B", "基准 vs 组C", "基准 vs 组D", "基准 vs 组E"], fontsize=7.6, color="#111111")
    ax_mat.set_xticks([])
    for sp in ax_mat.spines.values():
        sp.set_visible(False)
    ax_mat.tick_params(axis="y", length=0, pad=5)

    # Right horizontal bar chart for Total QTLs ("指标总数")
    ax_tot = fig.add_axes([0.343, 0.394, 0.088, 0.056])
    y_tot = np.array([4, 3, 2, 1, 0])
    ax_tot.barh(y_tot, totals, height=0.62, color=colors["upset"], edgecolor="none")
    ax_tot.set_ylim(-0.6, 4.6)
    ax_tot.set_xlim(0, 7200)
    ax_tot.set_yticks([])
    ax_tot.set_xticks([0, 2000, 4000, 6000])
    ax_tot.set_xticklabels(["0", "2,000", "4,000", "6,000"], fontsize=6.6, rotation=48, ha="right", rotation_mode="anchor", color="#222222")
    ax_tot.set_xlabel("指标总数", fontsize=8.0, color="#111111", labelpad=4)
    ax_tot.spines["top"].set_visible(False)
    ax_tot.spines["right"].set_visible(False)
    ax_tot.spines["left"].set_linewidth(0.7)
    ax_tot.spines["bottom"].set_linewidth(0.7)
    ax_tot.tick_params(axis="x", length=2.5, width=0.7, pad=2)

    # ---- Right Panel: Structured Category Table + Horizontal Bar Chart ----
    tbl_left = 0.453
    tbl_right = 0.985
    tbl_bottom = 0.398
    tbl_top = 0.558
    tbl_h = tbl_top - tbl_bottom

    table_rows = [
        # (group_label, name, code, score)
        ("核心过程\n类别", "基础物料处理流程", "PRC:0071704", 3.62),
        ("", "单元状态转换流程", "PRC:0044237", 3.50),
        ("", "综合运行转换流程", "PRC:0008152", 3.37),
        ("", "系统协调调控流程", "PRC:0002376", 2.62),
        ("", "高维特征重构流程", "PRC:0043170", 2.61),
        ("", "主干数据流转流程", "PRC:0044238", 2.45),
        ("", "外部扰动响应流程", "PRC:0006955", 2.32),
        ("", "自适应反馈响应流程", "PRC:0002250", 2.20),
        ("关联路径\n类别", "全局协同网络路径", "SYS-168256", 3.18),
        ("", "局部突发释放路径", "SYS-6798695", 1.62),
    ]
    n_rows = len(table_rows)
    row_h = tbl_h / n_rows

    # Draw table background overlay axes for crisp rules and text
    ax_tbl = fig.add_axes([tbl_left, tbl_bottom, tbl_right - tbl_left, tbl_h])
    ax_tbl.set_xlim(0, 1)
    ax_tbl.set_ylim(0, n_rows)
    ax_tbl.axis("off")

    # Column x-positions inside [0, 1]: group [0..0.145], name [0.145..0.52], code [0.52..0.76], bar [0.76..1.0]
    x_div1 = 0.145
    x_bar0 = 0.762

    # Outer table border (left, top, bottom) + group divider
    ax_tbl.plot([0, x_bar0], [n_rows, n_rows], color="#555555", lw=0.75)
    ax_tbl.plot([0, x_bar0], [0, 0], color="#555555", lw=0.75)
    ax_tbl.plot([0, 0], [0, n_rows], color="#555555", lw=0.75)
    ax_tbl.plot([x_div1, x_div1], [0, n_rows], color="#999999", lw=0.6)
    ax_tbl.plot([x_bar0, x_bar0], [0, n_rows], color="#555555", lw=0.75)

    # Row horizontal lines (between rows 0..7 and major break after row 7)
    for r in range(1, n_rows):
        y_line = n_rows - r
        if r == 8:
            ax_tbl.plot([0, 1.0], [y_line, y_line], color="#555555", lw=0.8)
        else:
            ax_tbl.plot([x_div1, 1.0], [y_line, y_line], color="#CCCCCC", lw=0.55)

    # Centered group labels
    ax_tbl.text(x_div1 / 2.0, n_rows - 4.0, "核心过程\n类别", fontsize=8.0, ha="center", va="center", color="#111111", linespacing=1.35)
    ax_tbl.text(x_div1 / 2.0, 1.0, "关联路径\n类别", fontsize=8.0, ha="center", va="center", color="#111111", linespacing=1.35)

    for r, (_, name, code, _) in enumerate(table_rows):
        yc = n_rows - r - 0.5
        ax_tbl.text(x_div1 + 0.018, yc, name, fontsize=7.9, ha="left", va="center", color="#111111")
        ax_tbl.text(0.542, yc, code, fontsize=7.8, ha="left", va="center", color="#222222")

    # Right bar chart aligned precisely inside [x_bar0 .. 1.0]
    bar_left = tbl_left + x_bar0 * (tbl_right - tbl_left)
    bar_width = (1.0 - x_bar0) * (tbl_right - tbl_left)
    ax_tbar = fig.add_axes([bar_left, tbl_bottom, bar_width, tbl_h])
    scores = np.array([sc for _, _, _, sc in table_rows])[::-1]
    ys_bar = np.arange(n_rows) + 0.5
    ax_tbar.barh(ys_bar, scores, height=0.72, color=colors["table_bar"], edgecolor="none", zorder=2)

    # Re-draw crisp horizontal separators across bar panel
    for r in range(1, n_rows):
        if r == 8:
            ax_tbar.axhline(n_rows - r, color="#555555", lw=0.8, zorder=1)
        else:
            ax_tbar.axhline(n_rows - r, color="#E2E2E2", lw=0.5, zorder=1)

    ax_tbar.set_ylim(0, n_rows)
    ax_tbar.set_xlim(1.5, 3.72)
    ax_tbar.set_yticks([])
    ax_tbar.set_xticks([2, 3])
    ax_tbar.set_xticklabels(["2", "3"], fontsize=7.8, color="#222222")
    ax_tbar.set_xlabel("FDR 显著性值", fontsize=8.3, color="#111111", labelpad=3)
    ax_tbar.spines["top"].set_visible(False)
    ax_tbar.spines["right"].set_visible(False)
    ax_tbar.spines["left"].set_linewidth(0.7)
    ax_tbar.spines["bottom"].set_linewidth(0.7)
    ax_tbar.tick_params(axis="x", length=3, width=0.7, pad=2)

    # Connecting arrow from highlighted UpSet bar (col 2, top-half) to table left edge
    bar2_x_fig = 0.105 + ((highlight_idx + 0.44 - (-0.7)) / (n_sets - 0.3 - (-0.7))) * 0.232
    bar2_y_fig = 0.452 + (counts[highlight_idx] * 0.88 / 2650.0) * 0.106
    arrow = mpatches.FancyArrowPatch(
        (bar2_x_fig, bar2_y_fig),
        (tbl_left - 0.005, bar2_y_fig),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=5,head_width=3.2",
        color="#222222",
        linewidth=0.95,
        zorder=20,
    )
    fig.patches.append(arrow)


def _draw_panel_c(fig, colors, rng):
    """Panel c: High-density scatter plot with shapes, colors, desensitized labels & dual legend."""
    fig.text(0.012, 0.355, "c", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    ax = fig.add_axes([0.068, 0.052, 0.785, 0.296])
    ax.axvline(0.0, color="#666666", linestyle="--", linewidth=0.9, zorder=1)

    cat_names = [
        "末端区A",
        "前端区B",
        "上游模块",
        "下游模块",
        "调控区",
        "耦合区",
        "间隔区",
        "非编码域",
        "改构型",
        "同义型",
        "内嵌区",
    ]
    shape_markers = ["o", "s", "D", "^", "v"]
    shape_names = ["指标I", "指标II", "指标III", "指标IV(g)", "指标IV(v)"]

    # Dense background cloud near y in [0.02, 0.12], x in [-0.30, 0.45]
    n_low = 145
    x_low = np.concatenate(
        [
            rng.normal(-0.14, 0.09, size=62),
            rng.normal(0.14, 0.10, size=68),
            rng.uniform(-0.34, 0.40, size=15),
        ]
    )
    y_low = np.clip(rng.beta(1.8, 12.0, size=n_low) * 0.48 + 0.022, 0.022, 0.145)
    c_low = rng.choice(11, size=n_low, p=[0.18, 0.06, 0.11, 0.09, 0.07, 0.04, 0.06, 0.12, 0.07, 0.05, 0.15])
    s_low = rng.choice(5, size=n_low, p=[0.42, 0.20, 0.14, 0.12, 0.12])

    for i in range(n_low):
        ax.scatter(
            x_low[i],
            y_low[i],
            s=34,
            marker=shape_markers[s_low[i]],
            facecolor=colors["cat"][c_low[i]],
            edgecolor="white",
            linewidth=0.25,
            alpha=0.88,
            zorder=2,
        )

    # Curated labeled key points mirroring reference silhouette with 100% non-overlapping offsets
    # Format: (x, y, cat_idx, shape_idx, label, dx_pt, dy_pt, ha, va)
    key_pts = [
        # Left upper & mid
        (-0.57, 0.87, 6, 2, "H14", 0, -10, "center", "top"),
        (-0.40, 0.91, 1, 0, "P02", 0, -10, "center", "top"),
        (-0.04, 0.98, 10, 0, "T09", -2, -10, "center", "top"),
        (-0.30, 0.72, 0, 1, "B11", -8, -10, "right", "top"),
        (-0.19, 0.71, 10, 0, "R03", 6, 0, "left", "center"),
        (-0.27, 0.62, 1, 0, "E01", 0, -9, "center", "top"),
        (-0.23, 0.67, 10, 2, "D04", 5, 0, "left", "center"),
        (-0.48, 0.64, 0, 3, "M01", 0, -9, "center", "top"),
        (-0.67, 0.50, 2, 0, "W01", 1, -9, "center", "top"),
        (-0.64, 0.50, 3, 2, "", 0, 0, "center", "center"),
        (-0.27, 0.48, 2, 0, "R16", 0, -10, "center", "top"),
        (-0.25, 0.35, 10, 1, "F1B", -1, -9, "center", "top"),
        (-0.54, 0.25, 5, 2, "H2P", -2, -9, "center", "top"),
        (-0.15, 0.26, 10, 1, "T03", 6, 0, "left", "center"),
        (-0.29, 0.20, 6, 2, "F07", -7, 2, "right", "center"),
        (-0.13, 0.16, 10, 1, "C1B", 6, 4, "left", "bottom"),
        (-0.26, 0.16, 10, 0, "V33", 0, 6, "center", "bottom"),
        (-0.42, 0.12, 8, 2, "L02", 0, -9, "center", "top"),
        (-0.62, 0.12, 4, 3, "D01", -2, -9, "center", "top"),
        (-0.53, 0.08, 0, 2, "", 0, 0, "center", "center"),
        # Right upper & mid
        (0.09, 0.99, 10, 0, "F15", 6, 0, "left", "center"),
        (0.13, 0.94, 2, 4, "J06", -2, -9, "center", "top"),
        (0.12, 0.85, 10, 3, "S12", -1, -9, "center", "top"),
        (0.13, 0.70, 10, 2, "P4D", 6, 3, "left", "center"),
        (0.24, 0.65, 10, 3, "M03", 7, 5, "left", "bottom"),
        (0.48, 0.73, 10, 4, "D02", 6, 0, "left", "center"),
        (0.42, 0.69, 0, 3, "T01", 3, -10, "center", "top"),
        (0.73, 0.73, 9, 4, "J07", 0, -10, "center", "top"),
        (0.12, 0.61, 10, 0, "N03", -7, 3, "right", "center"),
        (0.11, 0.58, 10, 2, "R18", -7, -2, "right", "center"),
        (0.19, 0.56, 8, 2, "E05", 7, 3, "left", "center"),
        (0.32, 0.54, 10, 0, "G09", 0, -9, "center", "top"),
        (0.21, 0.49, 10, 3, "G0X", 0, -9, "center", "top"),
        (0.11, 0.51, 2, 0, "P2A", -7, -2, "right", "top"),
        (0.26, 0.45, 0, 3, "S23", -1, -9, "center", "top"),
        (0.42, 0.50, 2, 4, "W02", -2, -9, "center", "top"),
        (0.64, 0.49, 3, 2, "Z36", -6, -8, "right", "top"),
        (0.67, 0.42, 3, 4, "N1C", 4, 2, "left", "bottom"),
        (0.73, 0.38, 10, 4, "S76", -4, -9, "center", "top"),
        (0.14, 0.43, 10, 4, "D0K", -8, 1, "right", "center"),
        (0.12, 0.39, 10, 1, "Y0R", -7, -1, "right", "center"),
        (0.18, 0.37, 10, 4, "TKH", 7, -1, "left", "center"),
        (0.12, 0.31, 10, 3, "Z02", -7, 0, "right", "center"),
        (0.19, 0.30, 10, 4, "S35", 6, -4, "left", "center"),
        (0.67, 0.32, 10, 4, "Z04", -4, -9, "center", "top"),
        (0.26, 0.25, 10, 3, "J08", 6, 0, "left", "center"),
        (0.37, 0.25, 10, 4, "H2R", 6, 0, "left", "center"),
        (0.16, 0.21, 10, 3, "K17", -6, 1, "right", "center"),
        (0.33, 0.16, 10, 4, "R02", 7, 4, "left", "bottom"),
        (0.70, 0.19, 10, 4, "C02", 6, 0, "left", "center"),
        (0.55, 0.15, 10, 4, "M07", -7, -1, "right", "center"),
        (0.59, 0.09, 10, 4, "M04", 6, 0, "left", "center"),
        (0.49, 0.08, 10, 4, "N11", 0, -9, "center", "top"),
        # Extra unlabeled dots filling mid-low regions naturally
        (-0.05, 0.42, 10, 0, "", 0, 0, "center", "center"),
        (-0.18, 0.25, 10, 1, "", 0, 0, "center", "center"),
        (-0.23, 0.22, 6, 3, "", 0, 0, "center", "center"),
        (-0.12, 0.14, 10, 0, "", 0, 0, "center", "center"),
        (-0.28, 0.15, 5, 2, "", 0, 0, "center", "center"),
        (-0.33, 0.15, 2, 0, "", 0, 0, "center", "center"),
        (-0.38, 0.10, 10, 1, "", 0, 0, "center", "center"),
        (0.28, 0.15, 7, 0, "", 0, 0, "center", "center"),
        (0.39, 0.15, 8, 1, "", 0, 0, "center", "center"),
        (0.47, 0.15, 10, 4, "", 0, 0, "center", "center"),
        (0.63, 0.15, 10, 4, "", 0, 0, "center", "center"),
        (0.18, 0.15, 2, 0, "", 0, 0, "center", "center"),
        (0.23, 0.16, 4, 2, "", 0, 0, "center", "center"),
        (0.29, 0.11, 2, 0, "", 0, 0, "center", "center"),
        (0.39, 0.10, 8, 1, "", 0, 0, "center", "center"),
        (0.43, 0.04, 10, 4, "", 0, 0, "center", "center"),
    ]

    for xp, yp, ci, si, lbl, dx, dy, ha, va in key_pts:
        ax.scatter(
            xp,
            yp,
            s=40,
            marker=shape_markers[si],
            facecolor=colors["cat"][ci],
            edgecolor="white",
            linewidth=0.35,
            zorder=4,
        )
        if lbl:
            ax.annotate(
                lbl,
                xy=(xp, yp),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=7.3,
                fontstyle="italic",
                color="#1A1A1A",
                ha=ha,
                va=va,
                zorder=5,
            )

    ax.set_xlim(-0.80, 1.00)
    ax.set_ylim(-0.03, 1.03)
    ax.set_xticks(np.round(np.arange(-0.8, 1.01, 0.2), 1))
    ax.set_xticklabels(["-0.8", "-0.6", "-0.4", "-0.2", "0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=8.0, color="#222222")
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=8.0, color="#222222")
    ax.set_xlabel(r"特征效应量 ($\mu$)", fontsize=9.0, color="#111111", labelpad=4)
    ax.set_ylabel("基准指标值", fontsize=9.0, color="#111111", labelpad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(axis="both", length=3, width=0.7, color="#333333", pad=2)

    # ---- Right-side dual legends (11 colors + 5 shapes) ----
    leg_x = 0.875
    y_top_col = 0.342
    dy_col = 0.0155
    for idx, cname in enumerate(cat_names):
        yy = y_top_col - idx * dy_col
        fig.patches.append(
            mpatches.Rectangle(
                (leg_x, yy - 0.0052),
                0.0125,
                0.0098,
                facecolor=colors["cat"][idx],
                edgecolor="none",
                transform=fig.transFigure,
            )
        )
        fig.text(leg_x + 0.0185, yy - 0.0006, cname, fontsize=8.0, ha="left", va="center", color="#111111")

    # Shape legend placed cleanly below color legend
    shape_handles = [
        Line2D(
            [0],
            [0],
            marker=m,
            color="none",
            markerfacecolor="#111111",
            markeredgecolor="#111111",
            markersize=5.6,
            label=sn,
        )
        for m, sn in zip(shape_markers, shape_names)
    ]
    fig.legend(
        handles=shape_handles,
        loc="upper left",
        bbox_to_anchor=(leg_x - 0.008, y_top_col - 11 * dy_col - 0.008),
        frameon=False,
        fontsize=8.0,
        handletextpad=0.35,
        labelspacing=0.45,
        borderpad=0.0,
    )


def main():
    rng = np.random.default_rng(20260524)
    colors = _resolve_colors()

    fig = plt.figure(figsize=(10.8, 13.5), facecolor="#FFFFFF")
    _draw_panel_a(fig, colors, rng)
    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, colors, rng)

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
