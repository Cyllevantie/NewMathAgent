# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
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


def _resolve_colors():
    """Return discrete colors, bar dot colors, grey background, and continuous cmap."""
    default_clusters = [
        "#165A99",  # C0 - deep blue
        "#7BB6DD",  # C1 - sky blue
        "#76539A",  # C2 - purple
        "#F5A8C7",  # C3 - soft pink
        "#C8DA2B",  # C4 - lime yellow
        "#D81B68",  # C5 - magenta
        "#EE7D1A",  # C6 - orange
        "#71B63D",  # C7 - olive green
    ]
    default_dot_blue = "#1B78B4"
    default_dot_orange = "#DF6A10"
    default_grey = "#C6C6C8"
    default_cmap = mcolors.LinearSegmentedColormap.from_list(
        "orig_indigo",
        [
            (0.00, "#FFFFFF"),
            (0.08, "#F8F6FF"),
            (0.24, "#DFD5FB"),
            (0.45, "#B7A6F5"),
            (0.70, "#6E61F4"),
            (1.00, "#1511F2"),
        ],
    )

    has_discrete_env = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap_env = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    if has_discrete_env:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 4)[:8]
        clusters = pal[:8]
        dot_blue = pal[0]
        dot_orange = pal[1] if len(pal) > 1 else pal[0]
        if not has_cmap_env:
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "pal_tinted",
                [
                    (0.00, "#FFFFFF"),
                    (0.25, mcolors.to_hex(np.array(mcolors.to_rgb(pal[0])) * 0.25 + 0.75)),
                    (0.60, mcolors.to_hex(np.array(mcolors.to_rgb(pal[0])) * 0.65 + 0.35)),
                    (1.00, pal[0]),
                ],
            )
        else:
            cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
    else:
        clusters = default_clusters
        dot_blue = default_dot_blue
        dot_orange = default_dot_orange
        cmap = (
            plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
            if has_cmap_env
            else default_cmap
        )

    return clusters, dot_blue, dot_orange, default_grey, cmap


def _blob(rng, n, cx, cy, sx, sy, angle_deg=0.0):
    x = rng.normal(0.0, sx, size=n)
    y = rng.normal(0.0, sy, size=n)
    th = np.deg2rad(angle_deg)
    xr = x * np.cos(th) - y * np.sin(th) + cx
    yr = x * np.sin(th) + y * np.cos(th) + cy
    return xr, yr


def _generate_region_a_manifold(seed=42):
    rng = np.random.default_rng(seed)

    # C1: large curved bottom-left crescent
    t = rng.uniform(0.0, 1.0, 2600)
    ang = np.deg2rad(168 + 108 * t)
    rad = 0.56 + rng.normal(0.0, 0.135, 2600)
    c1x = -0.10 + rad * np.cos(ang) * 1.15
    c1y = -0.08 + rad * np.sin(ang) * 1.10
    ex, ey = _blob(rng, 450, -0.58, -0.42, 0.16, 0.14, 28)
    c1x = np.concatenate([c1x, ex])
    c1y = np.concatenate([c1y, ey])

    # C2: large rounded upper-right cloud
    p1x, p1y = _blob(rng, 1800, 0.34, 0.34, 0.19, 0.21, -18)
    p2x, p2y = _blob(rng, 550, 0.44, 0.18, 0.13, 0.12, 15)
    p3x, p3y = _blob(rng, 450, 0.17, 0.28, 0.12, 0.12, 35)
    p4x, p4y = _blob(rng, 220, 0.32, 0.56, 0.13, 0.08, -22)
    c2x = np.concatenate([p1x, p2x, p3x, p4x])
    c2y = np.concatenate([p1y, p2y, p3y, p4y])

    # C7: chunky mid-left cloud
    g1x, g1y = _blob(rng, 1150, -0.34, 0.16, 0.18, 0.11, -10)
    g2x, g2y = _blob(rng, 550, -0.18, 0.12, 0.13, 0.10, 20)
    g3x, g3y = _blob(rng, 250, -0.46, 0.25, 0.10, 0.08, -25)
    c7x = np.concatenate([g1x, g2x, g3x])
    c7y = np.concatenate([g1y, g2y, g3y])

    # C4: lime yellow upper-left band + small bridge toward center
    y1x, y1y = _blob(rng, 520, -0.40, 0.28, 0.17, 0.055, -8)
    y2x, y2y = _blob(rng, 220, -0.22, 0.34, 0.12, 0.045, 22)
    y3x, y3y = _blob(rng, 180, -0.02, 0.36, 0.075, 0.055, -15)
    c4x = np.concatenate([y1x, y2x, y3x])
    c4y = np.concatenate([y1y, y2y, y3y])

    # C3: soft pink lower-center-right rounded cloud
    k1x, k1y = _blob(rng, 720, 0.18, -0.34, 0.135, 0.115, 18)
    k2x, k2y = _blob(rng, 260, 0.30, -0.38, 0.085, 0.085, -20)
    k3x, k3y = _blob(rng, 220, 0.09, -0.20, 0.085, 0.065, 35)
    c3x = np.concatenate([k1x, k2x, k3x])
    c3y = np.concatenate([k1y, k2y, k3y])

    # C6: orange compact cluster tucked beneath green
    o1x, o1y = _blob(rng, 420, -0.34, -0.04, 0.115, 0.065, -8)
    o2x, o2y = _blob(rng, 180, -0.24, -0.08, 0.075, 0.050, 12)
    c6x = np.concatenate([o1x, o2x])
    c6y = np.concatenate([o1y, o2y])

    # C5: magenta thin cluster between green, orange, pink
    m1x, m1y = _blob(rng, 230, -0.14, -0.06, 0.085, 0.042, -32)
    m2x, m2y = _blob(rng, 110, -0.21, -0.01, 0.055, 0.032, 18)
    c5x = np.concatenate([m1x, m2x])
    c5y = np.concatenate([m1y, m2y])

    # C0: dark blue elongated comet pointing down-right under pink
    s0 = rng.uniform(0.0, 1.0, 260)
    c0x = 0.02 + 0.14 * s0 + rng.normal(0.0, 0.015 * (1.05 - 0.55 * s0), 260)
    c0y = -0.34 - 0.17 * s0 + rng.normal(0.0, 0.015 * (1.05 - 0.55 * s0), 260)

    # Subtle sparse grey/background points bridging clusters
    stray_x = np.concatenate([
        rng.normal(-0.02, 0.14, 180),
        rng.normal(0.14, 0.13, 130),
    ])
    stray_y = np.concatenate([
        rng.normal(0.04, 0.14, 180),
        rng.normal(-0.02, 0.11, 130),
    ])

    return {
        0: (c0x, c0y),
        1: (c1x, c1y),
        2: (c2x, c2y),
        3: (c3x, c3y),
        4: (c4x, c4y),
        5: (c5x, c5y),
        6: (c6x, c6y),
        7: (c7x, c7y),
    }, (stray_x, stray_y)


def _generate_region_b_manifold(seed=99):
    rng = np.random.default_rng(seed)

    # Upper-right curved lobe
    u1x, u1y = _blob(rng, 1100, 0.44, 0.34, 0.14, 0.22, 32)
    u2x, u2y = _blob(rng, 520, 0.52, 0.12, 0.10, 0.18, -10)
    u3x, u3y = _blob(rng, 320, 0.31, 0.53, 0.13, 0.09, -18)

    # Lower-left rounded lobe
    l1x, l1y = _blob(rng, 1150, -0.38, -0.26, 0.17, 0.15, -24)
    l2x, l2y = _blob(rng, 480, -0.51, -0.05, 0.095, 0.13, 18)
    l3x, l3y = _blob(rng, 320, -0.18, -0.40, 0.13, 0.085, 10)

    # Wispy left-center bridge
    t = rng.uniform(0.0, 1.0, 260)
    bx = -0.50 + 0.52 * t + rng.normal(0.0, 0.055, 260)
    by = 0.06 + 0.46 * (t ** 1.15) + rng.normal(0.0, 0.045, 260)

    # Very light stray cloud in the crescent interior
    sx, sy = _blob(rng, 220, 0.14, 0.02, 0.22, 0.24, 15)

    # Highlighted cluster C0 comet at lower-right corner
    s0 = rng.uniform(0.0, 1.0, 180)
    c0x = 0.09 + 0.13 * s0 + rng.normal(0.0, 0.012 * (1.0 - 0.45 * s0), 180)
    c0y = -0.33 - 0.17 * s0 + rng.normal(0.0, 0.012 * (1.0 - 0.45 * s0), 180)

    bg_x = np.concatenate([u1x, u2x, u3x, l1x, l2x, l3x, bx, sx])
    bg_y = np.concatenate([u1y, u2y, u3y, l1y, l2y, l3y, by, sy])
    return (bg_x, bg_y), (c0x, c0y)


def _draw_bar_with_points(
    ax,
    vals_left,
    vals_right,
    color_left,
    color_right,
    xlabels,
    ylabel,
    ylim,
    yticks,
    yticklabels,
    pval_text,
    group_label=None,
    seed=12,
):
    rng = np.random.default_rng(seed)
    means = [float(np.mean(vals_left)), float(np.mean(vals_right))]
    stds = [float(np.std(vals_left, ddof=1)), float(np.std(vals_right, ddof=1))]
    xs = [0.0, 1.0]

    ax.bar(
        xs,
        means,
        width=0.68,
        color="#FFFFFF",
        edgecolor="#111111",
        linewidth=1.1,
        zorder=2,
    )
    ax.errorbar(
        xs,
        means,
        yerr=stds,
        fmt="none",
        ecolor="#111111",
        elinewidth=1.0,
        capsize=5.0,
        capthick=1.0,
        zorder=3,
    )

    for xi, vals, col in ((0.0, vals_left, color_left), (1.0, vals_right, color_right)):
        n = len(vals)
        if n <= 4:
            offsets = np.linspace(-0.18, 0.18, n)
            # slight deterministic shuffle so points don't look strictly monotonic
            order = np.argsort(vals)
            jit = np.zeros(n)
            pattern = np.array([-0.14, 0.15, -0.04, 0.08])[:n] if n == 4 else offsets
            jit[order] = pattern
        else:
            jit = rng.uniform(-0.20, 0.20, n)
        ax.scatter(
            np.full(n, xi) + jit,
            vals,
            s=14,
            color=col,
            edgecolors="none",
            zorder=4,
            clip_on=False,
        )

    # Significance bracket
    top_y = max(
        float(np.max(vals_left)),
        float(np.max(vals_right)),
        means[0] + stds[0],
        means[1] + stds[1],
    )
    bracket_y = max(top_y * 1.06, ylim[1] * 0.86)
    bracket_y = min(bracket_y, ylim[1] * 0.90)
    ax.plot([0.0, 1.0], [bracket_y, bracket_y], color="#111111", linewidth=0.95, zorder=5)
    ax.text(
        0.5,
        bracket_y + ylim[1] * 0.028,
        pval_text,
        ha="center",
        va="bottom",
        fontsize=8.2,
        color="#111111",
    )

    ax.set_xlim(-0.62, 1.62)
    ax.set_ylim(ylim[0], ylim[1])
    ax.set_xticks(xs)
    ax.set_xticklabels(xlabels, fontsize=8.1, color="#111111")
    ax.set_yticks(yticks)
    ax.set_yticklabels(yticklabels, fontsize=8.0, color="#111111")
    ax.set_ylabel(ylabel, fontsize=8.5, color="#111111", labelpad=5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(axis="both", length=3.5, width=0.9, color="#111111", pad=3)

    if group_label:
        ax.plot(
            [-0.42, 1.42],
            [-0.27, -0.27],
            transform=ax.get_xaxis_transform(),
            color="#111111",
            linewidth=0.95,
            clip_on=False,
        )
        ax.text(
            0.5,
            -0.31,
            group_label,
            transform=ax.get_xaxis_transform(),
            ha="center",
            va="top",
            fontsize=8.1,
            color="#111111",
            clip_on=False,
        )


def _clear_axes_ticks(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.axis("off")


def _draw_panel_f(ax, ax_cb, cmap):
    """Draw bipartite directed interaction network with 4 connected sub-blocks."""
    ax.set_xlim(-2.65, 18.65)
    ax.set_ylim(-0.55, 4.49)
    ax.set_aspect("equal")
    _clear_axes_ticks(ax)

    r = 0.565
    y_top = 3.25
    y_bot = 0.80
    vmax = 3500.0

    # Top row nodes: (x, label, intensity_value)
    top_nodes = [
        # Block 1
        (0.61, "$L_1$", 0),
        (1.83, "$L_2$", 3450),
        (3.05, "$L_3$", 0),
        # Block 2
        (5.71, "$L_4$", 240),
        (6.93, "$L_5$", 0),
        (8.15, "$L_6$", 860),
        # Block 3
        (10.20, "$L_7$", 0),
        (11.42, "$L_8$", 0),
        (12.64, "$L_9$", 0),
        (13.86, "$L_{10}$", 0),
        # Block 4
        (15.91, "$L_{11}$", 210),
        (17.13, "$L_{12}$", 820),
    ]

    # Bottom row nodes: (x, label, intensity_value)
    bot_nodes = [
        # Block 1
        (0.00, "$R_1$", 0),
        (1.22, "$R_2$", 1320),
        (2.44, "$R_3$", 360),
        (3.66, "$R_4$", 0),
        # Block 2
        (5.10, "$R_5$", 0),
        (6.32, "$R_6$", 350),
        (7.54, "$R_7$", 0),
        (8.76, "$R_8$", 0),
        # Block 3
        (10.20, "$R_9$", 330),
        (11.42, "$R_3$", 250),
        (12.64, "$R_{10}$", 0),
        (13.86, "$R_{11}$", 0),
        # Block 4
        (15.30, "$R_{12}$", 0),
        (16.52, "$R_{13}$", 1220),
        (17.74, "$R_{14}$", 0),
    ]

    # Edges: (top_index, bottom_index)
    edges = [
        # Block 1
        (0, 0), (0, 1), (0, 2),
        (1, 1), (1, 2),
        (2, 2), (2, 3),
        # Block 2
        (3, 4), (3, 5),
        (4, 5), (4, 6), (4, 7),
        (5, 6), (5, 7),
        # Block 3
        (6, 8), (7, 9), (8, 10), (9, 11),
        # Block 4
        (10, 13), (10, 14),
        (11, 12), (11, 13), (11, 14),
    ]

    # Draw arrows cleanly between circle boundaries
    for ti, bi in edges:
        x1, y1 = top_nodes[ti][0], y_top
        x2, y2 = bot_nodes[bi][0], y_bot
        dx, dy = x2 - x1, y2 - y1
        dist = float(np.hypot(dx, dy))
        ux, uy = dx / dist, dy / dist
        sx, sy = x1 + ux * (r + 0.02), y1 + uy * (r + 0.02)
        ex, ey = x2 - ux * (r + 0.03), y2 - uy * (r + 0.03)
        arr = FancyArrowPatch(
            (sx, sy),
            (ex, ey),
            arrowstyle="-|>,head_length=3.8,head_width=2.3",
            linewidth=1.05,
            color="#111111",
            mutation_scale=1.0,
            zorder=2,
        )
        ax.add_patch(arr)

    norm = mcolors.Normalize(vmin=0.0, vmax=vmax)

    # Draw nodes
    for nodes, y_pos in ((top_nodes, y_top), (bot_nodes, y_bot)):
        for x_pos, lbl, val in nodes:
            fc = "#FFFFFF" if val <= 0 else cmap(norm(val))
            circ = Circle(
                (x_pos, y_pos),
                radius=r,
                facecolor=fc,
                edgecolor="#111111",
                linewidth=1.1,
                zorder=3,
            )
            ax.add_patch(circ)
            rgb = mcolors.to_rgb(fc)
            lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
            txt_col = "#FFFFFF" if lum < 0.48 else "#111111"
            ax.text(
                x_pos,
                y_pos,
                lbl,
                ha="center",
                va="center",
                fontsize=8.3,
                color=txt_col,
                zorder=4,
            )

    # Row labels on left
    ax.text(
        -1.55,
        y_top,
        "源端\n信号",
        ha="center",
        va="center",
        fontsize=8.8,
        color="#111111",
        linespacing=1.35,
    )
    ax.text(
        -1.55,
        y_bot,
        "宿端\n接收",
        ha="center",
        va="center",
        fontsize=8.8,
        color="#111111",
        linespacing=1.35,
    )

    # Colorbar
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = plt.colorbar(sm, cax=ax_cb)
    cb.outline.set_visible(False)
    cb.set_ticks([1000, 2000, 3000])
    cb.set_ticklabels(["1,000", "2,000", "3,000"])
    ax_cb.tick_params(axis="y", length=3.0, width=0.8, labelsize=7.9, pad=3, color="#111111")
    ax_cb.set_title("信号强度", fontsize=8.5, color="#111111", pad=7, loc="center")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    clusters, dot_blue, dot_orange, grey_bg, cmap = _resolve_colors()

    # Exact aspect ratio of original image: 2152 / 808 = 2.66337
    fig = plt.figure(figsize=(13.317, 5.0), facecolor="#FFFFFF")

    # Invisible full-figure white corner anchors to lock aspect ratio under tight bbox
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=0)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    _clear_axes_ticks(ax_anchor)
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=1, color="#FFFFFF", edgecolors="none")

    # Panel labels
    panel_labels = [
        ("a", 0.032, 0.916),
        ("b", 0.244, 0.916),
        ("c", 0.598, 0.916),
        ("d", 0.032, 0.432),
        ("e", 0.178, 0.432),
        ("f", 0.326, 0.432),
    ]
    for ch, px, py in panel_labels:
        fig.text(px, py, ch, fontsize=13.5, fontweight="bold", color="#111111", va="center", ha="left")

    # ---------------- Panel a: Multi-cluster embedding ----------------
    ax_a = fig.add_axes([0.025, 0.562, 0.118, 0.305])
    reg_a, (stray_x, stray_y) = _generate_region_a_manifold(seed=42)
    draw_order = [1, 2, 7, 4, 3, 6, 5, 0]
    for cid in draw_order:
        xs, ys = reg_a[cid]
        ax_a.scatter(
            xs, ys, s=0.65, color=clusters[cid], edgecolors="none", rasterized=True, zorder=2
        )
    ax_a.set_xlim(-1.02, 0.86)
    ax_a.set_ylim(-0.92, 0.88)
    ax_a.set_aspect("equal")
    _clear_axes_ticks(ax_a)

    # Panel a legend (beside scatter, frameless, crisp gap)
    ax_aleg = fig.add_axes([0.146, 0.568, 0.088, 0.295])
    ax_aleg.set_xlim(0, 1)
    ax_aleg.set_ylim(0, 8.6)
    _clear_axes_ticks(ax_aleg)
    cluster_names = [
        "簇群 C0",
        "簇群 C1",
        "簇群 C2",
        "簇群 C3",
        "簇群 C4",
        "簇群 C5",
        "簇群 C6",
        "簇群 C7",
    ]
    for idx, (cid, cname) in enumerate(zip(range(8), cluster_names)):
        yc = 7.85 - idx * 1.01
        rect = Rectangle(
            (0.02, yc - 0.30),
            0.11,
            0.60,
            facecolor=clusters[cid],
            edgecolor="none",
        )
        ax_aleg.add_patch(rect)
        ax_aleg.text(0.19, yc, cname, va="center", ha="left", fontsize=8.4, color="#111111")

    # ---------------- Panel b: Region A scatter pair + bar plot ----------------
    all_ax = np.concatenate([reg_a[k][0] for k in range(1, 8)] + [stray_x])
    all_ay = np.concatenate([reg_a[k][1] for k in range(1, 8)] + [stray_y])
    rng_b = np.random.default_rng(101)
    idx_b1 = rng_b.choice(len(all_ax), size=int(len(all_ax) * 0.72), replace=False)
    idx_b2 = rng_b.choice(len(all_ax), size=int(len(all_ax) * 0.78), replace=False)
    c0x, c0y = reg_a[0]
    c0_b1 = rng_b.choice(len(c0x), size=85, replace=False)
    c0_b2 = rng_b.choice(len(c0x), size=235, replace=False)

    ax_b1 = fig.add_axes([0.242, 0.568, 0.108, 0.278])
    ax_b1.scatter(all_ax[idx_b1], all_ay[idx_b1], s=0.60, color=grey_bg, edgecolors="none", rasterized=True)
    ax_b1.scatter(c0x[c0_b1], c0y[c0_b1], s=0.90, color=clusters[0], edgecolors="none", rasterized=True, zorder=3)
    ax_b1.set_xlim(-1.02, 0.86)
    ax_b1.set_ylim(-0.92, 0.88)
    ax_b1.set_aspect("equal")
    _clear_axes_ticks(ax_b1)
    ax_b1.set_title("区域 A 对照组", fontsize=8.7, color="#111111", pad=5)

    ax_b2 = fig.add_axes([0.354, 0.568, 0.108, 0.278])
    ax_b2.scatter(all_ax[idx_b2], all_ay[idx_b2], s=0.60, color=grey_bg, edgecolors="none", rasterized=True)
    ax_b2.scatter(c0x[c0_b2], c0y[c0_b2], s=0.95, color=clusters[0], edgecolors="none", rasterized=True, zorder=3)
    ax_b2.set_xlim(-1.02, 0.86)
    ax_b2.set_ylim(-0.92, 0.88)
    ax_b2.set_aspect("equal")
    _clear_axes_ticks(ax_b2)
    ax_b2.set_title("区域 A 干预组", fontsize=8.7, color="#111111", pad=5)

    ax_b3 = fig.add_axes([0.514, 0.596, 0.056, 0.270])
    _draw_bar_with_points(
        ax_b3,
        vals_left=[1.6e3, 2.3e3, 5.4e3, 9.7e3],
        vals_right=[2.12e4, 3.08e4, 3.55e4, 3.92e4],
        color_left=dot_blue,
        color_right=dot_blue,
        xlabels=["对照", "干预"],
        ylabel="区域 A 簇群 C0 计数",
        ylim=(0, 5.1e4),
        yticks=[0, 1e4, 2e4, 3e4, 4e4, 5e4],
        yticklabels=["0", r"$1 \times 10^4$", r"$2 \times 10^4$", r"$3 \times 10^4$", r"$4 \times 10^4$", r"$5 \times 10^4$"],
        pval_text="0.0008",
        seed=11,
    )

    # ---------------- Panel c: Region B scatter pair + bar plot ----------------
    (bg_bx, bg_by), (c0_bx, c0_by) = _generate_region_b_manifold(seed=99)
    rng_c = np.random.default_rng(202)
    idx_c1 = rng_c.choice(len(bg_bx), size=int(len(bg_bx) * 0.76), replace=False)
    idx_c2 = rng_c.choice(len(bg_bx), size=int(len(bg_bx) * 0.84), replace=False)
    cb1 = rng_c.choice(len(c0_bx), size=55, replace=False)
    cb2 = rng_c.choice(len(c0_bx), size=150, replace=False)

    ax_c1 = fig.add_axes([0.600, 0.585, 0.106, 0.262])
    ax_c1.scatter(bg_bx[idx_c1], bg_by[idx_c1], s=0.60, color=grey_bg, edgecolors="none", rasterized=True)
    ax_c1.scatter(c0_bx[cb1], c0_by[cb1], s=0.90, color=clusters[0], edgecolors="none", rasterized=True, zorder=3)
    ax_c1.set_xlim(-0.88, 0.88)
    ax_c1.set_ylim(-0.78, 0.88)
    ax_c1.set_aspect("equal")
    _clear_axes_ticks(ax_c1)
    ax_c1.set_title("区域 B 对照组", fontsize=8.7, color="#111111", pad=5)

    ax_c2 = fig.add_axes([0.712, 0.585, 0.106, 0.262])
    ax_c2.scatter(bg_bx[idx_c2], bg_by[idx_c2], s=0.60, color=grey_bg, edgecolors="none", rasterized=True)
    ax_c2.scatter(c0_bx[cb2], c0_by[cb2], s=0.95, color=clusters[0], edgecolors="none", rasterized=True, zorder=3)
    ax_c2.set_xlim(-0.88, 0.88)
    ax_c2.set_ylim(-0.78, 0.88)
    ax_c2.set_aspect("equal")
    _clear_axes_ticks(ax_c2)
    ax_c2.set_title("区域 B 干预组", fontsize=8.7, color="#111111", pad=5)

    # Shared compact legend below panel c scatters
    ax_cleg = fig.add_axes([0.678, 0.498, 0.082, 0.072])
    ax_cleg.set_xlim(0, 1)
    ax_cleg.set_ylim(0, 2.2)
    _clear_axes_ticks(ax_cleg)
    for idx, (col, lbl) in enumerate([(clusters[0], "簇群 C0"), (grey_bg, "其余簇群")]):
        yc = 1.62 - idx * 1.00
        ax_cleg.add_patch(Rectangle((0.02, yc - 0.32), 0.115, 0.64, facecolor=col, edgecolor="none"))
        ax_cleg.text(0.19, yc, lbl, va="center", ha="left", fontsize=8.4, color="#111111")

    ax_c3 = fig.add_axes([0.882, 0.596, 0.056, 0.270])
    _draw_bar_with_points(
        ax_c3,
        vals_left=[760, 1280, 1320, 2340],
        vals_right=[2110, 2720, 2860, 3860],
        color_left=dot_blue,
        color_right=dot_blue,
        xlabels=["对照", "干预"],
        ylabel="区域 B 簇群 C0 计数",
        ylim=(0, 5.1e3),
        yticks=[0, 1e3, 2e3, 3e3, 4e3, 5e3],
        yticklabels=["0", r"$1 \times 10^3$", r"$2 \times 10^3$", r"$3 \times 10^3$", r"$4 \times 10^3$", r"$5 \times 10^3$"],
        pval_text="0.0261",
        seed=22,
    )

    # ---------------- Panel d: Region B control vs knockout ----------------
    ax_d = fig.add_axes([0.090, 0.145, 0.056, 0.268])
    _draw_bar_with_points(
        ax_d,
        vals_left=[750, 1180, 1300, 2150, 3450, 3650, 4800, 7250, 13650, 16200],
        vals_right=[300, 520, 620, 910, 1080, 1320, 1520, 2180, 2850],
        color_left=dot_blue,
        color_right=dot_orange,
        xlabels=["标准\n型", "缺失\n型"],
        ylabel="区域 B 簇群 C0 计数",
        ylim=(0, 2.05e4),
        yticks=[0, 5e3, 1e4, 1.5e4, 2e4],
        yticklabels=["0", r"$5.0 \times 10^3$", r"$1.0 \times 10^4$", r"$1.5 \times 10^4$", r"$2.0 \times 10^4$"],
        pval_text="0.0268",
        group_label="干预",
        seed=33,
    )

    # ---------------- Panel e: Region A control vs knockout ----------------
    ax_e = fig.add_axes([0.236, 0.145, 0.056, 0.268])
    _draw_bar_with_points(
        ax_e,
        vals_left=[4.2e4, 4.9e4, 5.1e4, 5.6e4, 6.4e4, 1.06e5, 1.52e5, 2.04e5, 2.11e5, 2.46e5],
        vals_right=[0.5e4, 0.8e4, 1.0e4, 1.2e4, 1.8e4, 2.1e4, 3.8e4, 4.2e4, 4.6e4],
        color_left=dot_blue,
        color_right=dot_orange,
        xlabels=["标准\n型", "缺失\n型"],
        ylabel="区域 A 簇群 C0 计数",
        ylim=(0, 3.05e5),
        yticks=[0, 1e5, 2e5, 3e5],
        yticklabels=["0", r"$1 \times 10^5$", r"$2 \times 10^5$", r"$3 \times 10^5$"],
        pval_text="0.0026",
        group_label="干预",
        seed=44,
    )

    # ---------------- Panel f: Bipartite signaling network ----------------
    ax_f = fig.add_axes([0.334, 0.072, 0.582, 0.365])
    ax_cb = fig.add_axes([0.928, 0.128, 0.011, 0.212])
    _draw_panel_f(ax_f, ax_cb, cmap)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
