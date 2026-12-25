# -*- coding: utf-8 -*-
"""d00504: 多分区关联峰谱与三角耦合热图复合分析面板 (1:1 纯代码复刻)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, Patch
from matplotlib.collections import LineCollection
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_theme:
        pal = get_palette("auto")
        # Ensure at least 5 distinct colors even if palette is short
        while len(pal) < 5:
            pal = list(pal) + ["#3C5488", "#00A087", "#F39B7F", "#E64B35", "#4DBBD5"]
        colors = {
            "a_even": pal[0],
            "a_odd": pal[1],
            "a_thresh": pal[3] if len(pal) > 3 else pal[0],
            "b_bar": pal[2],
            "b_link_main": pal[0],
            "b_link_alt": pal[3],
            "c_dot": pal[1],
            "d_box1": pal[2],
            "d_box2": pal[0],
            "d_box3": pal[1],
            "d_outlier": pal[3],
            "e_top": pal[0],
            "e_bot": pal[1],
        }
    else:
        colors = {
            "a_even": "#008000",
            "a_odd": "#FFA500",
            "a_thresh": "#CC4B4B",
            "b_bar": "#A6CEE3",
            "b_link_main": "#1E8429",
            "b_link_alt": "#B23A2E",
            "c_dot": "#0000FF",
            "d_box1": "#F2B77C",
            "d_box2": "#008000",
            "d_box3": "#0000C0",
            "d_outlier": "#E31A1C",
            "e_top": "#008000",
            "e_bot": "#0000C0",
        }

    if cmap_env:
        ld_cmap = plt.get_cmap(cmap_env)
    else:
        ld_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ld_nature",
            [
                (0.00, "#FFFFFF"),
                (0.18, "#FFFFB8"),
                (0.42, "#F2EE6C"),
                (0.68, "#F58F2E"),
                (0.88, "#FD1C09"),
                (1.00, "#E00800"),
            ],
        )
    return colors, ld_cmap


def _gen_manhattan_data(rng):
    # Relative widths matching the 12 partitions in the reference figure
    rel_w = np.array([12.0, 7.0, 8.7, 8.7, 8.2, 6.0, 8.7, 7.6, 8.7, 8.7, 7.6, 8.2])
    rel_w = rel_w / rel_w.sum()
    starts = np.concatenate([[0.0], np.cumsum(rel_w[:-1])])
    ends = np.cumsum(rel_w)
    centers = 0.5 * (starts + ends)

    # Spike specifications: (partition_idx 0-based, frac_pos, peak_y, width_frac, n_pts)
    spikes = [
        (0, 0.03, 5.75, 0.025, 220),
        (0, 0.14, 3.6, 0.04, 160),
        (0, 0.55, 3.4, 0.07, 180),
        (0, 0.92, 5.82, 0.018, 120),
        (1, 0.85, 5.60, 0.055, 260),
        (1, 0.65, 3.8, 0.06, 150),
        (2, 0.08, 4.10, 0.035, 180),
        (2, 0.72, 3.2, 0.06, 120),
        (3, 0.05, 5.05, 0.045, 220),
        (3, 0.77, 5.65, 0.045, 240),
        (4, 0.06, 6.58, 0.042, 340),
        (4, 0.45, 4.3, 0.08, 220),
        (4, 0.75, 4.2, 0.07, 200),
        (5, 0.82, 4.58, 0.06, 220),
        (5, 0.55, 3.6, 0.07, 130),
        (6, 0.22, 3.7, 0.06, 150),
        (6, 0.82, 4.25, 0.04, 170),
        (7, 0.09, 4.78, 0.04, 190),
        (7, 0.88, 4.60, 0.045, 190),
        (8, 0.08, 4.22, 0.05, 180),
        (8, 0.86, 5.45, 0.042, 230),
        (9, 0.05, 3.7, 0.05, 140),
        (9, 0.86, 5.15, 0.045, 200),
        (10, 0.14, 5.85, 0.038, 220),
        (10, 0.88, 9.18, 0.032, 360),
        (11, 0.18, 4.15, 0.05, 160),
        (11, 0.82, 3.85, 0.05, 150),
    ]

    xs_even, ys_even = [], []
    xs_odd, ys_odd = [], []

    for idx in range(12):
        w = rel_w[idx]
        n_base = int(round(46000 * w))
        x = rng.uniform(starts[idx], ends[idx], n_base)
        # Dense low carpet with natural exponential tail
        u = rng.uniform(0.0, 1.0, n_base)
        scale = 0.68 if idx in (0, 4) else (0.58 if idx in (2, 6, 8, 10) else 0.54)
        y = -np.log10(np.clip(1.0 - u * 0.9997, 1e-4, 1.0)) * scale * 1.48
        y = np.clip(y, 0.01, 4.0)
        # Extra ultra-dense floor between 0 and 2.5 (matches Nature Manhattan carpet)
        n_floor = int(round(20000 * w))
        xf = rng.uniform(starts[idx], ends[idx], n_floor)
        yf = rng.beta(1.6, 2.0, n_floor) * (3.0 if idx in (0, 4) else 2.5)
        x_all = [x, xf]
        y_all = [y, yf]

        for sp_idx, fpos, peak_y, wf, n_pts in spikes:
            if sp_idx != idx:
                continue
            sx = rng.normal(starts[idx] + fpos * w, wf * w, n_pts)
            sx = np.clip(sx, starts[idx] + 0.0005, ends[idx] - 0.0005)
            # Tapered tower rising cleanly toward peak_y
            dist = np.abs(sx - (starts[idx] + fpos * w)) / (wf * w + 1e-9)
            env = np.exp(-0.75 * dist ** 1.4)
            sy = peak_y * env * rng.uniform(0.32, 0.96, n_pts)
            x_all.append(sx)
            y_all.append(sy)
            # Pin exact apex point for primary peaks
            if peak_y >= 5.5:
                apex_x = np.array([starts[idx] + fpos * w])
                apex_y = np.array([peak_y])
                x_all.append(apex_x)
                y_all.append(apex_y)
                if peak_y > 8.5:
                    # Distinct vertical tower trail for Partition 11 peak
                    trail_y = np.array([8.05, 7.55, 7.12, 6.72, 6.28, 5.88, 5.45, 5.10, 4.72])
                    trail_x = starts[idx] + fpos * w + rng.normal(0.0, 0.0014, len(trail_y))
                    x_all.append(trail_x)
                    y_all.append(trail_y)

        xx = np.concatenate(x_all)
        yy = np.concatenate(y_all)
        if idx % 2 == 0:
            xs_even.append(xx)
            ys_even.append(yy)
        else:
            xs_odd.append(xx)
            ys_odd.append(yy)

    return (
        np.concatenate(xs_even),
        np.concatenate(ys_even),
        np.concatenate(xs_odd),
        np.concatenate(ys_odd),
        starts,
        centers,
    )


def _gen_ld_matrix(rng, n=160):
    # Create structured block + stripey D' matrix matching the iconic Nature LD triangle
    # Base high coupling with distinct low-coupling stripe markers
    idx = np.arange(n)
    dist = np.abs(idx[:, None] - idx[None, :])

    # Assign markers to 2 major block groups + subtle sub-blocks
    mat = 0.88 + 0.12 * rng.uniform(0, 1, (n, n))
    mat -= 0.0014 * dist

    # Strong pale-yellow off-diagonal zones (matching reference left-center & bottom-center bands)
    for (r0, r1, c0, c1, val) in [
        (18, 42, 42, 95, 0.35),
        (28, 55, 55, 118, 0.38),
        (45, 82, 98, 145, 0.42),
        (0, 22, 65, 110, 0.45),
        (72, 108, 110, 152, 0.48),
    ]:
        block_noise = rng.uniform(-0.18, 0.25, (r1 - r0, c1 - c0))
        mat[r0:r1, c0:c1] = np.minimum(mat[r0:r1, c0:c1], val + block_noise)

    # Distinct diagonal yellow/white stripes belonging to unlinked markers
    stripe_mask = rng.random(n) < 0.23
    stripe_strength = rng.uniform(0.18, 0.58, n)
    for k in np.where(stripe_mask)[0]:
        s = stripe_strength[k]
        mat[k, :] = np.minimum(mat[k, :], s + rng.uniform(-0.12, 0.28, n))
        mat[:, k] = np.minimum(mat[:, k], s + rng.uniform(-0.12, 0.28, n))

    # Extra high-red diagonal blocks (strong local coupling hubs)
    for (a, b) in [(0, 28), (30, 60), (62, 108), (108, 152)]:
        mat[a:b, a:b] = np.maximum(mat[a:b, a:b], rng.uniform(0.76, 0.99, (b - a, b - a)))

    # Re-apply a few sharp criss-crossing yellow lines inside red blocks
    sharp_stripes = rng.choice(n, size=24, replace=False)
    for k in sharp_stripes:
        if rng.random() < 0.7:
            val_line = rng.uniform(0.22, 0.55)
            mix = rng.uniform(0.0, 0.45, n)
            mat[k, :] = np.where(rng.random(n) < 0.65, val_line + mix * 0.4, mat[k, :])
            mat[:, k] = mat[k, :]

    # Symmetrize & clip
    mat = 0.5 * (mat + mat.T)
    np.fill_diagonal(mat, 1.0)
    # Sparse white flecks near the bottom apex
    apex_mask = (dist > n * 0.68) & (rng.random((n, n)) < 0.28)
    mat[apex_mask] = rng.uniform(0.0, 0.16, apex_mask.sum())
    mat = np.clip(mat, 0.0, 1.0)
    return mat


def _gen_bar_positions(rng, n=160):
    # Unevenly spaced positions clustered into 4 hubs to produce iconic green fan connectors
    n1, n2, n3, n4 = 38, 34, 68, 20
    p1 = np.sort(rng.uniform(0.005, 0.19, n1))
    p2 = np.sort(rng.uniform(0.27, 0.45, n2))
    p3 = np.sort(rng.uniform(0.60, 0.85, n3))
    p4 = np.sort(rng.uniform(0.955, 0.996, n4))
    return np.concatenate([p1, p2, p3, p4])


def _gen_scatter_data(rng):
    # Horizontal band around y ≈ 1.66 (matches reference distinct middle line of points)
    n_band = 74
    xb = rng.normal(5.5, 2.4, n_band)
    xb = np.clip(xb, 1.6, 12.6)
    yb = 1.66 + rng.normal(0.0, 0.0045, n_band)

    # Main scattered cloud around x=5.0, y=1.66 with slight negative correlation
    n_main = 186
    xm = rng.gamma(shape=4.8, scale=1.08, size=n_main) + 0.5
    xm = np.clip(xm, 1.3, 18.6)
    # Add a few points at right tail
    xm[:6] = np.array([13.2, 13.8, 14.5, 16.9, 18.3, 15.6])
    ym = 1.725 - 0.0115 * xm + rng.normal(0.0, 0.135, n_main)
    out_lo = ym < 1.35
    if np.any(out_lo):
        ym[out_lo] = 1.36 + rng.uniform(0.0, 0.14, int(out_lo.sum()))
    out_hi = ym > 2.08
    if np.any(out_hi):
        ym[out_hi] = 2.07 - rng.uniform(0.0, 0.12, int(out_hi.sum()))

    # Keep top-left prominent points matching reference
    extra_x = np.array([1.45, 2.25, 2.55, 2.72, 3.05, 4.05, 4.25, 4.80, 5.20])
    extra_y = np.array([1.92, 2.05, 1.98, 1.90, 1.88, 2.00, 1.95, 1.84, 1.79])

    x = np.concatenate([xb, xm, extra_x])
    y = np.concatenate([yb, ym, extra_y])
    return x, y


def build_figure(out_png: Path):
    rng = np.random.default_rng(20260504)
    colors, ld_cmap = _resolve_colors()

    # Exact aspect ratio matching 2059x2488 (AR = 0.8276)
    fig = plt.figure(figsize=(8.6, 10.4), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a: Multi-partition Manhattan spectrum
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.070, 0.665, 0.912, 0.312])
    xe, ye, xo, yo, starts, centers = _gen_manhattan_data(rng)
    ax_a.scatter(xe, ye, s=2.2, color=colors["a_even"], edgecolors="none", alpha=0.95, zorder=2)
    ax_a.scatter(xo, yo, s=2.2, color=colors["a_odd"], edgecolors="none", alpha=0.95, zorder=2)
    ax_a.axhline(6.0, color=colors["a_thresh"], linestyle=(0, (2.2, 2.6)), linewidth=0.9, zorder=3)

    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0.0, 10.0)
    ax_a.set_xticks(starts)
    ax_a.set_xticklabels([])
    # Minor ticks centered for labels (matches Nature style divider ticks + centered numbers)
    ax_a.set_xticks(centers, minor=True)
    ax_a.set_xticklabels([str(i) for i in range(1, 13)], minor=True, fontsize=8.2)
    ax_a.tick_params(axis="x", which="major", length=5.0, width=0.8, direction="out")
    ax_a.tick_params(axis="x", which="minor", length=0.0, pad=5.0)
    ax_a.set_yticks([0, 2, 4, 6, 8, 10])
    ax_a.tick_params(axis="y", labelsize=8.2, length=4.0, width=0.8)
    ax_a.set_xlabel("分区编号", fontsize=9.2, labelpad=6)
    ax_a.set_ylabel(r"$-\log_{10}[P]$", fontsize=9.5, labelpad=6)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_linewidth(0.85)
    fig.text(0.012, 0.980, "a", fontsize=11.5, fontweight="bold", va="top", ha="left")

    # ------------------------------------------------------------------
    # Panel b: Top coordinate bar + connector fan + triangular LD heatmap
    # ------------------------------------------------------------------
    n_ld = 160
    ld_mat = _gen_ld_matrix(rng, n_ld)
    bar_pos = _gen_bar_positions(rng, n_ld)

    # Top bar & connector fan axes
    ax_b_top = fig.add_axes([0.042, 0.541, 0.506, 0.068])
    ax_b_top.set_xlim(0.0, 1.0)
    ax_b_top.set_ylim(0.0, 1.0)
    ax_b_top.axis("off")

    # Coordinates text above bar
    ax_b_top.text(0.005, 0.87, "51.09 M", fontsize=8.4, va="bottom", ha="left")
    ax_b_top.text(0.50, 0.87, "跨度 190.22 k", fontsize=8.4, va="bottom", ha="center")
    ax_b_top.text(0.995, 0.87, "51.28 M", fontsize=8.4, va="bottom", ha="right")

    # Black horizontal module segments above bar
    for seg_x, seg_w in [(0.655, 0.010), (0.674, 0.016), (0.708, 0.009), (0.728, 0.007), (0.752, 0.032)]:
        ax_b_top.plot([seg_x, seg_x + seg_w], [0.76, 0.76], color="#000000", linewidth=2.2, solid_capstyle="round")

    # Light-blue horizontal coordinate bar
    ax_b_top.add_patch(Rectangle((0.0, 0.59), 1.0, 0.11, facecolor=colors["b_bar"], edgecolor="none", zorder=2))

    # Fine multi-color tick lines inside bar
    tick_colors = ["#C462A5", "#43A047", "#3A9AB2", "#D95F02", "#E7298A"]
    tick_segs = []
    tick_cols = []
    for i, bp in enumerate(bar_pos):
        if i % 2 == 0 or i in (36, 70, 130, 155):
            tick_segs.append([(bp, 0.59), (bp, 0.70)])
            tick_cols.append(tick_colors[i % len(tick_colors)])
    ax_b_top.add_collection(LineCollection(tick_segs, colors=tick_cols, linewidths=0.55, zorder=3))

    # Fan connector lines from bar positions to uniform triangle top edge
    tri_x = np.linspace(0.004, 0.996, n_ld)
    conn_main, conn_alt = [], []
    alt_set = {12, 44, 71, 72, 138, 151, 153}
    for i in range(n_ld):
        seg = [(bar_pos[i], 0.585), (tri_x[i], 0.06)]
        if i in alt_set:
            conn_alt.append(seg)
        else:
            conn_main.append(seg)
    ax_b_top.add_collection(LineCollection(conn_main, colors=colors["b_link_main"], linewidths=0.45, alpha=0.88, zorder=1))
    ax_b_top.add_collection(LineCollection(conn_alt, colors=colors["b_link_alt"], linewidths=0.55, alpha=0.90, zorder=2))

    # Small asterisk above triangle
    ax_b_top.text(0.415, -0.025, "*", fontsize=11.0, fontweight="bold", ha="center", va="center", clip_on=False)

    # Triangular LD heatmap (exact 45-45-90 right triangle pointing down)
    tri_w_fig = 0.506
    tri_h_fig = tri_w_fig * (8.6 / 10.4) * 0.5  # exact 45-degree diagonals
    ax_b_tri = fig.add_axes([0.042, 0.538 - tri_h_fig, tri_w_fig, tri_h_fig])
    ax_b_tri.set_xlim(0, n_ld - 1)
    ax_b_tri.set_ylim(-(n_ld - 1) / 2.0, 0)
    ax_b_tri.axis("off")

    # Build rotated diamond grid coordinates using pcolormesh
    ii, jj = np.meshgrid(np.arange(n_ld + 1), np.arange(n_ld + 1), indexing="ij")
    X_rot = 0.5 * (ii + jj) - 0.5
    Y_rot = -0.5 * (jj - ii)
    # Mask strictly lower triangle (keep upper triangle j >= i)
    upper_mask = np.triu(np.ones((n_ld, n_ld), dtype=bool), k=0)
    C_plot = np.ma.masked_where(~upper_mask, ld_mat)
    mesh = ax_b_tri.pcolormesh(
        X_rot, Y_rot, C_plot,
        cmap=ld_cmap, vmin=0.0, vmax=1.0,
        shading="flat", rasterized=True, edgecolors="none",
    )

    # Colorbar beneath right portion of triangle
    cax = fig.add_axes([0.365, 0.317, 0.175, 0.012])
    cb = fig.colorbar(mesh, cax=cax, orientation="horizontal")
    cb.outline.set_linewidth(0.75)
    cb.set_ticks([0.0, 1.0])
    cb.set_ticklabels(["0", "1.0"])
    cb.ax.tick_params(labelsize=7.8, length=0, pad=2.5)
    cax.set_title(r"$D'$", fontsize=8.6, pad=2.5)

    fig.text(0.012, 0.614, "b", fontsize=11.5, fontweight="bold", va="top", ha="left")

    # ------------------------------------------------------------------
    # Panel c: Scatter plot + linear regression
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.668, 0.352, 0.314, 0.242])
    cx, cy = _gen_scatter_data(rng)
    ax_c.scatter(cx, cy, s=11.5, color=colors["c_dot"], edgecolors="none", alpha=0.92, zorder=2)

    rx = np.array([0.8, 18.8])
    ry = -0.01 * rx + 1.71
    ax_c.plot(rx, ry, color="#000000", linewidth=1.1, zorder=3)

    ax_c.text(
        0.96, 0.94,
        "$y = -0.01x + 1.71$\n$R = -0.243,\\ P = 5.795 \\times 10^{-6}$",
        transform=ax_c.transAxes,
        ha="right", va="top", fontsize=8.0, linespacing=1.45,
    )

    ax_c.set_xlim(0.7, 19.0)
    ax_c.set_ylim(1.32, 2.24)
    ax_c.set_xticks([5, 10, 15])
    ax_c.set_yticks([1.4, 1.6, 1.8, 2.0, 2.2])
    ax_c.tick_params(labelsize=8.2, length=3.8, width=0.8)
    ax_c.set_xlabel("核心模块响应值", fontsize=9.0, labelpad=5)
    ax_c.set_ylabel(r"$\log_3$[综合指标]", fontsize=9.0, labelpad=4)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)
    fig.text(0.625, 0.614, "c", fontsize=11.5, fontweight="bold", va="top", ha="left")

    # ------------------------------------------------------------------
    # Panel d: Structural schematic + compact table + horizontal boxplot
    # ------------------------------------------------------------------
    # d-top: Schematic
    ax_d_sch = fig.add_axes([0.025, 0.180, 0.578, 0.112])
    ax_d_sch.set_xlim(0.0, 1.0)
    ax_d_sch.set_ylim(0.0, 1.0)
    ax_d_sch.axis("off")

    y_up, y_dn = 0.66, 0.39
    bh = 0.145
    ax_d_sch.plot([0.025, 0.960], [y_up, y_up], color="#000000", linewidth=0.95, zorder=1)
    ax_d_sch.plot([0.025, 0.960], [y_dn, y_dn], color="#000000", linewidth=0.95, zorder=1)

    blocks = [
        (0.105, 0.088),
        (0.415, 0.021),
        (0.452, 0.021),
        (0.535, 0.021),
        (0.578, 0.021),
        (0.658, 0.040),
        (0.722, 0.042),
        (0.912, 0.030),
    ]
    for bx, bw in blocks:
        ax_d_sch.add_patch(Rectangle((bx, y_up - bh / 2), bw, bh, facecolor="#000000", edgecolor="none", zorder=2))
        ax_d_sch.add_patch(Rectangle((bx, y_dn - bh / 2), bw, bh, facecolor="#000000", edgecolor="none", zorder=2))

    # Left site (offset 1)
    x_s1 = 0.056
    ax_d_sch.plot([x_s1, x_s1], [y_up - 0.03, y_up + 0.16], color="#000000", linewidth=0.9)
    ax_d_sch.plot([x_s1, x_s1], [y_dn - 0.13, y_dn + 0.05], color="#000000", linewidth=0.9)
    ax_d_sch.plot([x_s1 - 0.025, x_s1, x_s1 + 0.025], [y_dn - 0.21, y_dn - 0.12, y_dn - 0.21], color="#000000", linewidth=0.9)
    ax_d_sch.text(x_s1 + 0.012, y_up + 0.08, "-", fontsize=8.5, ha="left", va="center")
    ax_d_sch.text(x_s1 + 0.012, y_dn - 0.075, "+", fontsize=8.0, ha="left", va="center")
    ax_d_sch.text(x_s1 - 0.052, 0.06, "偏移 1: S12", fontsize=8.0, ha="left", va="center")

    # Second site (offset 2)
    x_s2 = 0.124
    ax_d_sch.plot([x_s2 - 0.022, x_s2, x_s2 + 0.022], [y_up + 0.19, y_up + 0.07, y_up + 0.19], color="#000000", linewidth=0.9)
    ax_d_sch.plot([x_s2, x_s2], [y_up + 0.19, y_up + 0.29], color="#000000", linewidth=0.9)
    ax_d_sch.text(x_s2 + 0.008, y_up - 0.105, "+", fontsize=8.0, ha="center", va="center")
    ax_d_sch.text(x_s2, y_up + 0.34, "偏移 2: G2", fontsize=8.0, ha="center", va="center")
    ax_d_sch.text(x_s2 + 0.048, y_dn - 0.105, "-", fontsize=8.5, ha="center", va="center")

    # Start / End markers
    ax_d_sch.text(0.088, 0.525, "起点", fontsize=7.6, ha="center", va="center")
    ax_d_sch.text(0.927, 0.525, "终点", fontsize=7.6, ha="center", va="center")

    # Middle site marker A / B
    x_mid = 0.425
    ax_d_sch.plot([x_mid, x_mid], [0.22, 0.78], color="#000000", linewidth=0.95, zorder=3)
    ax_d_sch.text(x_mid, 0.85, "A", fontsize=8.2, ha="center", va="center")
    ax_d_sch.text(x_mid, 0.14, "B", fontsize=8.2, ha="center", va="center")

    # Scale bar
    ax_d_sch.plot([0.865, 0.960], [0.10, 0.10], color="#000000", linewidth=1.35)
    ax_d_sch.text(0.9125, 0.18, "500 单位", fontsize=8.0, ha="center", va="center")

    # d-bottom-left: Compact summary table
    ax_d_tbl = fig.add_axes([0.015, 0.032, 0.188, 0.142])
    ax_d_tbl.set_xlim(0.0, 1.0)
    ax_d_tbl.set_ylim(0.0, 1.0)
    ax_d_tbl.axis("off")

    col_x = [0.04, 0.37, 0.67, 0.90]
    # Header row
    ax_d_tbl.text(col_x[1], 0.86, "偏移 1", fontsize=8.0, ha="center", va="center")
    ax_d_tbl.text(col_x[2], 0.86, "偏移 2", fontsize=8.0, ha="center", va="center")
    ax_d_tbl.text(col_x[3], 0.86, "位点", fontsize=8.0, ha="center", va="center")

    # Horizontal rules
    ax_d_tbl.plot([0.0, 1.0], [0.97, 0.97], color="#000000", linewidth=1.0)
    ax_d_tbl.plot([0.0, 1.0], [0.74, 0.74], color="#000000", linewidth=1.0)
    ax_d_tbl.plot([0.0, 1.0], [0.04, 0.04], color="#000000", linewidth=1.0)

    rows = [
        ("模式1", "0", "3", "A", 0.59),
        ("模式2", "12", "3", "A", 0.37),
        ("模式3", "12", "0", "B", 0.15),
    ]
    for label, v1, v2, v3, ry in rows:
        ax_d_tbl.text(col_x[0], ry, label, fontsize=8.0, ha="left", va="center")
        ax_d_tbl.text(col_x[1], ry, v1, fontsize=8.0, ha="center", va="center")
        ax_d_tbl.text(col_x[2], ry, v2, fontsize=8.0, ha="center", va="center")
        ax_d_tbl.text(col_x[3], ry, v3, fontsize=8.0, ha="center", va="center")

    # d-bottom-right: Horizontal boxplot
    ax_d_box = fig.add_axes([0.256, 0.042, 0.352, 0.128])

    # Carefully structured distributions matching reference boxes & whiskers
    d1 = np.concatenate([
        rng.normal(1.655, 0.035, 220),
        rng.uniform(1.58, 1.72, 65),
        rng.uniform(1.33, 1.56, 18),
        rng.uniform(1.74, 2.01, 16),
    ])
    d2 = np.array([1.66, 1.66, 1.66, 1.66, 1.68, 1.76, 1.88, 1.94, 1.94, 1.94, 1.95, 1.95, 1.96, 1.98])
    d3 = np.array([1.62, 1.66, 1.68, 1.73, 1.77, 1.79, 1.82, 1.95, 2.01, 2.08, 2.21])

    bp = ax_d_box.boxplot(
        [d3, d2, d1],
        positions=[1.0, 2.0, 3.0],
        orientation="horizontal",
        widths=0.60,
        patch_artist=True,
        showfliers=True,
        medianprops={"color": "#000000", "linewidth": 1.1},
        whiskerprops={"color": "#000000", "linewidth": 0.9},
        capprops={"color": "#000000", "linewidth": 0.9},
        boxprops={"edgecolor": "#000000", "linewidth": 0.9},
        flierprops={"marker": "o", "markerfacecolor": colors["d_outlier"], "markeredgecolor": "none", "markersize": 2.4},
    )
    box_cols = [colors["d_box3"], colors["d_box2"], colors["d_box1"]]
    for patch, fc in zip(bp["boxes"], box_cols):
        patch.set_facecolor(fc)

    # Sample size labels next to each box
    ax_d_box.text(2.05, 3.0, "$n = 319$", fontsize=7.6, va="center", ha="left")
    ax_d_box.text(2.02, 2.0, "$n = 14$", fontsize=7.6, va="center", ha="left")
    ax_d_box.text(2.25, 1.0, "$n = 11$", fontsize=7.6, va="center", ha="left")

    # Right-side statistical comparison brackets
    def _bracket(ax, x_pos, y0, y1, text, tick_len=0.04, text_pad=0.03):
        ax.plot([x_pos - tick_len, x_pos, x_pos, x_pos - tick_len], [y0, y0, y1, y1], color="#000000", linewidth=0.85, clip_on=False)
        ax.text(x_pos + text_pad, 0.5 * (y0 + y1), text, fontsize=7.6, va="center", ha="left", clip_on=False)

    _bracket(ax_d_box, 2.44, 2.06, 3.00, "$P < 0.001$", tick_len=0.035, text_pad=0.025)
    _bracket(ax_d_box, 2.54, 1.00, 1.94, "$P > 0.1$", tick_len=0.035, text_pad=0.025)
    _bracket(ax_d_box, 2.89, 1.00, 3.00, "$P < 0.001$", tick_len=0.035, text_pad=0.025)

    ax_d_box.set_xlim(1.2, 3.32)
    ax_d_box.set_ylim(0.45, 3.55)
    ax_d_box.set_xticks([1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4])
    ax_d_box.set_yticks([1.0, 2.0, 3.0])
    ax_d_box.set_yticklabels(["模式3", "模式2", "模式1"], fontsize=8.0)
    ax_d_box.tick_params(axis="x", labelsize=7.6, length=3.5, width=0.8)
    ax_d_box.tick_params(axis="y", length=3.5, width=0.8)
    ax_d_box.set_xlabel(r"$\log_3$[综合指标]", fontsize=8.6, labelpad=4)
    # Trim bottom spine to exact tick span [1.2, 2.4] just like Nature
    ax_d_box.spines["bottom"].set_bounds(1.2, 2.4)
    ax_d_box.spines["left"].set_bounds(0.45, 3.55)
    ax_d_box.spines["top"].set_visible(False)
    ax_d_box.spines["right"].set_visible(False)
    ax_d_box.spines["left"].set_linewidth(0.85)
    ax_d_box.spines["bottom"].set_linewidth(0.85)
    # Center xlabel under [1.2, 2.4]
    ax_d_box.xaxis.set_label_coords((1.8 - 1.2) / (3.32 - 1.2), -0.27)

    fig.text(0.012, 0.294, "d", fontsize=11.5, fontweight="bold", va="top", ha="left")

    # ------------------------------------------------------------------
    # Panel e: Stacked percentage bar chart
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.688, 0.068, 0.184, 0.205])
    cats = ["组A", "组B", "组C"]
    n_labels = ["$n = 12$", "$n = 100$", "$n = 269$"]
    bot_vals = np.array([58.3, 22.0, 2.6])
    top_vals = 100.0 - bot_vals
    xp = np.arange(3)
    bw = 0.72

    ax_e.bar(xp, bot_vals, width=bw, color=colors["e_bot"], edgecolor="#000000", linewidth=0.85, zorder=2)
    ax_e.bar(xp, top_vals, width=bw, bottom=bot_vals, color=colors["e_top"], edgecolor="#000000", linewidth=0.85, zorder=2)

    ax_e.set_xlim(-0.58, 2.58)
    ax_e.set_ylim(0, 100)
    ax_e.set_xticks(xp)
    ax_e.set_xticklabels(cats, fontsize=8.2)
    ax_e.set_yticks([0, 20, 40, 60, 80, 100])
    ax_e.tick_params(axis="y", labelsize=8.0, length=3.5, width=0.8)
    ax_e.tick_params(axis="x", length=0, pad=4)
    ax_e.set_ylabel("分布占比 (%)", fontsize=9.0, labelpad=4)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_linewidth(0.85)
    ax_e.spines["bottom"].set_linewidth(0.85)

    # Angled sample counts underneath x labels
    for i, nl in enumerate(n_labels):
        ax_e.text(i + 0.08, -11.5, nl, fontsize=7.6, rotation=45, ha="right", va="top", clip_on=False)

    # Legend positioned to upper right of bars (no frame)
    handles = [
        Patch(facecolor=colors["e_top"], edgecolor="#000000", linewidth=0.8, label="不含12位\n偏移状态"),
        Patch(facecolor=colors["e_bot"], edgecolor="#000000", linewidth=0.8, label="含12位\n偏移状态"),
    ]
    ax_e.legend(
        handles=handles, loc="upper left", bbox_to_anchor=(1.04, 1.00),
        frameon=False, fontsize=8.0, handlelength=1.15, handleheight=0.85,
        labelspacing=0.95, handletextpad=0.6,
    )

    fig.text(0.625, 0.294, "e", fontsize=11.5, fontweight="bold", va="top", ha="left")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out)
