import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import gaussian_kde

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


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        c1_a = pal[0]
        c2_a = pal[1]
        c1_c = pal[0]
        c2_c = pal[1]
        c_sim = pal[2]
        c_lod = pal[3]
        c_nonfunc = pal[4]
        if cmap_env:
            node_cmap = plt.get_cmap(cmap_env)
        else:
            node_cmap = mcolors.LinearSegmentedColormap.from_list(
                "recolor_rei", [pal[5], pal[0], pal[2], pal[1]]
            )
    else:
        # Original exact publication palette sampled visually from d08925.jpg
        c1_a = "#4B7DA6"   # 15-phase steel blue (Panel A & E)
        c2_a = "#EE914F"   # 20-phase soft orange (Panel A & E)
        c1_c = "#10558E"   # 15-phase deep cobalt blue (Panel C)
        c2_c = "#E6601A"   # 20-phase vermilion orange (Panel C)
        c_sim = "#9AC8D6"  # neutral/constrained pale cyan-blue rays
        c_lod = "#F09B38"  # < LOD orange dashed
        c_nonfunc = "#CF4436"  # Non-functional dark red dashed
        node_cmap = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("viridis")
    return {
        "c1_a": c1_a,
        "c2_a": c2_a,
        "c1_c": c1_c,
        "c2_c": c2_c,
        "c_sim": c_sim,
        "c_lod": c_lod,
        "c_nonfunc": c_nonfunc,
        "node_cmap": node_cmap,
    }


def _gen_panel_a_data(rng):
    # 15-phase clusters (blue)
    n1 = 36
    x1_main = rng.normal(0.95, 0.34, n1 - 5)
    y1_main = -0.06 - np.abs(rng.normal(0.0, 0.12, n1 - 5)) + rng.normal(0.0, 0.03, n1 - 5)
    x1_tail = np.array([0.52, 0.85, 0.90, 0.72, 1.38])
    y1_tail = np.array([-0.46, -0.80, -0.54, -0.50, -0.49])
    x1 = np.clip(np.concatenate([x1_main, x1_tail]), 0.02, 1.92)
    y1 = np.clip(np.concatenate([y1_main, y1_tail]), -1.35, 0.06)
    s1 = rng.choice([28, 42, 58, 76, 92], size=n1, p=[0.28, 0.25, 0.22, 0.15, 0.10])

    # 20-phase clusters (orange)
    n2 = 52
    x2_main = rng.normal(1.06, 0.33, n2 - 8)
    y2_main = -0.05 - np.abs(rng.normal(0.0, 0.13, n2 - 8)) + rng.normal(0.0, 0.03, n2 - 8)
    x2_tail = np.array([0.48, 0.50, 0.95, 1.12, 0.42, 0.62, 0.89, 0.74])
    y2_tail = np.array([-1.28, -1.21, -1.14, -1.21, -0.62, -0.50, -0.48, -0.26])
    x2 = np.clip(np.concatenate([x2_main, x2_tail]), 0.08, 2.02)
    y2 = np.clip(np.concatenate([y2_main, y2_tail]), -1.38, 0.06)
    s2 = rng.choice([26, 40, 56, 74, 96], size=n2, p=[0.26, 0.24, 0.22, 0.16, 0.12])
    return (x1, y1, s1), (x2, y2, s2)


def _gen_panel_c_data(rng):
    # 15-phase paired observed vs simulated
    n1 = 38
    xo1 = np.clip(rng.normal(0.68, 0.34, n1), -0.05, 1.55)
    yo1 = -0.08 - np.abs(rng.normal(0.0, 0.14, n1))
    # Outliers for observed
    yo1[:4] = np.array([-0.55, -0.78, -1.12, -0.48])
    xo1[:4] = np.array([0.65, 0.95, 0.92, 0.20])
    # Simulated shifted left & down
    xs1 = np.clip(xo1 - rng.normal(1.22, 0.28, n1), -1.48, -0.10)
    ys1 = np.clip(yo1 * 0.42 - rng.normal(0.45, 0.22, n1), -1.42, -0.08)
    # Tight diagonal correlation for simulated
    ys1 = np.clip(0.88 * xs1 + rng.normal(0.08, 0.14, n1), -1.42, -0.08)
    # Ensure a couple of simulated points drop low like ref
    xs1[2] = -1.25
    ys1[2] = -1.38

    # 20-phase paired observed vs simulated
    n2 = 52
    xo2 = np.clip(rng.normal(0.88, 0.36, n2), 0.10, 1.68)
    yo2 = -0.07 - np.abs(rng.normal(0.0, 0.12, n2))
    yo2[:5] = np.array([-0.46, -0.52, -0.72, -1.16, -0.42])
    xo2[:5] = np.array([0.62, 0.48, 0.86, 1.16, 0.35])
    xs2 = np.clip(xo2 - rng.normal(1.58, 0.32, n2), -1.45, -0.18)
    ys2 = np.clip(0.86 * xs2 - rng.normal(0.06, 0.15, n2), -1.38, -0.12)
    xs2[3] = -1.32
    ys2[3] = -1.30
    return (xo1, yo1, xs1, ys1), (xo2, yo2, xs2, ys2)


def _gen_tree(
    rng,
    n_nodes=34,
    max_x=13,
    k_peak=1.45,
    k_drop_prob=0.14,
    s_drop_prob=0.22,
    hub_idx=None,
    hub_val=0.05,
    deep_drops=2,
):
    """Generate a realistic branching evolution tree starting at (0, 0)."""
    xs = [0.0]
    yk = [0.0]
    ys = [0.0]
    edges = []
    rei = [0.04]

    # Build branching structure
    for i in range(1, n_nodes):
        # Prefer branching from earlier or mid nodes
        probs = np.exp(-np.array(xs) * 0.22)
        probs /= probs.sum()
        parent = int(rng.choice(len(xs), p=probs))
        step = int(rng.choice([1, 2, 3], p=[0.52, 0.35, 0.13]))
        nx = min(max_x, xs[parent] + step)
        if nx == xs[parent]:
            nx = min(max_x, nx + 1)

        # K (affinity-like metric, mostly in positive band with 1-2 isolated drops)
        if parent == 0:
            ny_k = rng.normal(k_peak * 0.78, 0.32)
            if rng.random() < k_drop_prob:
                ny_k = -rng.uniform(0.8, 2.2)
        else:
            if yk[parent] < -0.35:
                # Keep deleterious drops as short terminal tips rather than huge lower clusters
                ny_k = np.clip(rng.normal(k_peak * 0.85, 0.30), 0.3, 2.3)
            elif rng.random() < k_drop_prob * 0.55:
                ny_k = -rng.uniform(0.6, 2.3)
            else:
                ny_k = np.clip(yk[parent] + rng.normal(0.10, 0.28), 0.2, 2.45)

        # S (expression-like metric, tightly hugging 0 with occasional sparse drops)
        if ys[parent] < -0.4:
            ny_s = np.clip(rng.normal(-0.05, 0.09), -0.35, 0.08)
        elif rng.random() < s_drop_prob:
            ny_s = -rng.uniform(0.55, 2.15)
        else:
            ny_s = np.clip(rng.normal(-0.05, 0.09), -0.35, 0.10)

        xs.append(float(nx))
        yk.append(float(ny_k))
        ys.append(float(ny_s))
        edges.append((parent, i))
        rei.append(float(np.clip(rng.uniform(0.02, 0.09), 0.01, 0.38)))

    # Add a couple of dramatic deep drops to match reference visually
    for d in range(deep_drops):
        idx = int(rng.integers(max(3, n_nodes // 3), n_nodes))
        ys[idx] = -rng.uniform(1.6, 3.26)
        if d == 0:
            yk[idx] = -rng.uniform(1.8, 3.18)

    if hub_idx is not None and 0 < hub_idx < n_nodes:
        rei[hub_idx] = hub_val
        # Make hub sit in a clear mid-tree position
        xs[hub_idx] = float(np.clip(xs[hub_idx], 2, 8))
        yk[hub_idx] = float(np.clip(yk[hub_idx], 0.9, 1.9))
        ys[hub_idx] = float(np.clip(ys[hub_idx], -0.22, 0.05))

    return (
        np.array(xs),
        np.array(yk),
        np.array(ys),
        edges,
        np.array(rei),
    )


def _gen_sim_rays(rng, n_rays=34, constrained=False, metric="k"):
    """Generate semi-transparent sweeping simulation trajectories from (0, 0)."""
    rays = []
    for _ in range(n_rays):
        length = int(rng.integers(3, 12))
        if not constrained:
            # Neutral simulation fans DOWN steeply in both K and S
            slope = rng.uniform(-0.34, -0.10)
            xs = np.linspace(0, length, 5)
            ys = slope * xs + np.cumsum(rng.normal(-0.04, 0.08, 5))
            ys[0] = 0.0
            if metric == "k":
                ys = np.clip(ys, -2.7, 0.25)
            else:
                ys = np.clip(ys, -2.85, 0.15)
        else:
            if metric == "k":
                # Affinity-constrained simulation rises UP into positive K band!
                target = rng.uniform(0.55, 1.82)
                xs = np.array([0.0, rng.uniform(1.2, 3.0), rng.uniform(3.5, 6.5), length])
                ys = np.array([
                    0.0,
                    target * rng.uniform(0.45, 0.85),
                    target * rng.uniform(0.85, 1.10),
                    target + rng.normal(0.0, 0.20),
                ])
                if rng.random() < 0.14:
                    ys[-1] = -rng.uniform(0.5, 1.6)
                ys = np.clip(ys, -2.0, 2.35)
            else:
                # Expression still slopes downward under constrained simulation
                slope = rng.uniform(-0.26, -0.02)
                xs = np.linspace(0, length, 5)
                ys = slope * xs + np.cumsum(rng.normal(-0.03, 0.06, 5))
                ys[0] = 0.0
                ys = np.clip(ys, -2.55, 0.15)
        rays.append((xs, ys))
    return rays


def _plot_kde_1d(ax, vals, grid, color, fill=True, alpha_fill=0.30, lw=1.25, horizontal=True):
    kde = gaussian_kde(vals, bw_method=0.45)
    dens = kde(grid)
    if horizontal:
        ax.plot(grid, dens, color=color, lw=lw, zorder=3)
        if fill:
            ax.fill_between(grid, 0, dens, color=color, alpha=alpha_fill, zorder=2)
    else:
        ax.plot(dens, grid, color=color, lw=lw, zorder=3)
        if fill:
            ax.fill_betweenx(grid, 0, dens, color=color, alpha=alpha_fill, zorder=2)


def _draw_panel_e_cross(ax, x, vals, w=0.22):
    med = np.median(vals)
    q25, q75 = np.percentile(vals, [25, 75])
    ax.plot([x - w, x + w], [med, med], color="#111111", lw=2.4, zorder=6, solid_capstyle="butt")
    ax.plot([x, x], [q25, q75], color="#111111", lw=1.5, zorder=6, solid_capstyle="butt")


def main():
    rng = np.random.default_rng(20260417)
    colors = _resolve_colors()
    c1_a = colors["c1_a"]
    c2_a = colors["c2_a"]
    c1_c = colors["c1_c"]
    c2_c = colors["c2_c"]
    c_sim = colors["c_sim"]
    c_lod = colors["c_lod"]
    c_nonfunc = colors["c_nonfunc"]
    node_cmap = colors["node_cmap"]

    # Match reference AR = 3333 / 1740 = 1.9155 exactly
    fig = plt.figure(figsize=(15.32, 8.00), facecolor="#FFFFFF")

    # Helper for panel letters
    def add_panel_label(letter, x, y):
        fig.text(x, y, letter, fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")

    # =========================================================================
    # PANEL A: Marginal density scatter (Top-Left)
    # =========================================================================
    (ax1, ay1, as1), (ax2, ay2, as2) = _gen_panel_a_data(rng)

    ax_a = fig.add_axes([0.058, 0.565, 0.184, 0.310])
    ax_at = fig.add_axes([0.058, 0.882, 0.184, 0.068], sharex=ax_a)
    ax_ar = fig.add_axes([0.246, 0.565, 0.044, 0.310], sharey=ax_a)

    ax_a.axvline(0.0, color="#222222", ls="--", lw=0.95, zorder=1)
    ax_a.axhline(0.0, color="#222222", ls="--", lw=0.95, zorder=1)

    ax_a.scatter(ax1, ay1, s=as1, color=c1_a, edgecolor="#FFFFFF", linewidth=0.55, alpha=0.92, zorder=3)
    ax_a.scatter(ax2, ay2, s=as2, color=c2_a, edgecolor="#FFFFFF", linewidth=0.55, alpha=0.92, zorder=4)

    ax_a.set_xlim(-0.28, 2.22)
    ax_a.set_ylim(-1.72, 0.42)
    ax_a.set_xticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax_a.set_yticks([-1.5, -1.0, -0.5, 0.0])
    ax_a.tick_params(labelsize=9.5, length=3.5, pad=3)
    ax_a.set_xlabel(r"中位 $-\Delta\log_{10}(K)$", fontsize=10.5, labelpad=4)
    ax_a.set_ylabel(r"中位 $\Delta\log_{10}(S)$", fontsize=10.5, labelpad=3)

    # Top marginal KDE
    gx = np.linspace(-0.28, 2.22, 220)
    _plot_kde_1d(ax_at, ax1, gx, c1_a, fill=True, alpha_fill=0.30, lw=1.2, horizontal=True)
    _plot_kde_1d(ax_at, ax2, gx, c2_a, fill=True, alpha_fill=0.30, lw=1.2, horizontal=True)
    ax_at.axvline(0.0, color="#222222", ls="--", lw=0.95, zorder=1)
    ax_at.set_ylim(0, None)
    for sp in ("top", "right", "left"):
        ax_at.spines[sp].set_visible(False)
    ax_at.set_yticks([])
    ax_at.tick_params(axis="x", which="both", bottom=False, labelbottom=False)

    # Right marginal KDE
    gy = np.linspace(-1.72, 0.42, 220)
    _plot_kde_1d(ax_ar, ay1, gy, c1_a, fill=True, alpha_fill=0.30, lw=1.2, horizontal=False)
    _plot_kde_1d(ax_ar, ay2, gy, c2_a, fill=True, alpha_fill=0.30, lw=1.2, horizontal=False)
    ax_ar.axhline(0.0, color="#222222", ls="--", lw=0.95, zorder=1)
    ax_ar.set_xlim(0, None)
    for sp in ("top", "right", "bottom"):
        ax_ar.spines[sp].set_visible(False)
    ax_ar.set_xticks([])
    ax_ar.tick_params(axis="y", which="both", left=False, labelleft=False)

    # Legend for Panel A (to the right of right marginal)
    handles_a = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c1_a, markeredgecolor="none", markersize=7.0, label="15 期"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c2_a, markeredgecolor="none", markersize=7.0, label="20 期"),
    ]
    leg_a1 = fig.legend(
        handles=handles_a,
        title="阶段:",
        loc="upper left",
        bbox_to_anchor=(0.295, 0.805),
        frameon=False,
        fontsize=9.5,
        title_fontsize=10.0,
        handletextpad=0.3,
        labelspacing=0.45,
        borderaxespad=0.0,
    )
    leg_a1._legend_box.align = "left"

    handles_a2 = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#9B9B9B", markeredgecolor="#444444", markeredgewidth=0.5, markersize=4.8, label="30"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#9B9B9B", markeredgecolor="#444444", markeredgewidth=0.5, markersize=6.8, label="60"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#9B9B9B", markeredgecolor="#444444", markeredgewidth=0.5, markersize=8.6, label="90"),
    ]
    leg_a2 = fig.legend(
        handles=handles_a2,
        title="样本量:",
        loc="upper left",
        bbox_to_anchor=(0.295, 0.695),
        frameon=False,
        fontsize=9.5,
        title_fontsize=10.0,
        handletextpad=0.3,
        labelspacing=0.48,
        borderaxespad=0.0,
    )
    leg_a2._legend_box.align = "left"

    add_panel_label("A", 0.008, 0.968)

    # =========================================================================
    # PANEL B: 2 x 6 evolution trajectory grid (Top-Right)
    # =========================================================================
    b_lefts = [0.402, 0.487, 0.572, 0.674, 0.759, 0.844]
    b_w = 0.079
    b_h = 0.172
    b_y_top = 0.742
    b_y_bot = 0.562
    b_titles = ["簇群 #14", "簇群 #15", "簇群 #35", "簇群 #79", "簇群 #105", "簇群 #119"]
    b_configs = [
        dict(n_nodes=35, max_x=13, k_peak=1.55, k_drop_prob=0.05, s_drop_prob=0.10, hub_idx=12, hub_val=0.25, deep_drops=1),
        dict(n_nodes=38, max_x=12, k_peak=1.30, k_drop_prob=0.09, s_drop_prob=0.13, hub_idx=None, hub_val=0.05, deep_drops=2),
        dict(n_nodes=30, max_x=13, k_peak=1.40, k_drop_prob=0.07, s_drop_prob=0.12, hub_idx=7, hub_val=0.35, deep_drops=1),
        dict(n_nodes=36, max_x=12, k_peak=1.35, k_drop_prob=0.06, s_drop_prob=0.13, hub_idx=9, hub_val=0.23, deep_drops=1),
        dict(n_nodes=38, max_x=11, k_peak=1.40, k_drop_prob=0.05, s_drop_prob=0.11, hub_idx=None, hub_val=0.05, deep_drops=1),
        dict(n_nodes=40, max_x=12, k_peak=1.22, k_drop_prob=0.08, s_drop_prob=0.14, hub_idx=11, hub_val=0.16, deep_drops=2),
    ]

    norm_rei = mcolors.Normalize(vmin=0.01, vmax=0.36)
    lod_k, nonfunc_k = -3.02, -3.28
    lod_s, nonfunc_s = -3.02, -3.28

    for idx, (lx, title, cfg) in enumerate(zip(b_lefts, b_titles, b_configs)):
        ax_bt = fig.add_axes([lx, b_y_top, b_w, b_h])
        ax_bb = fig.add_axes([lx, b_y_bot, b_w, b_h])

        tx, tyk, tys, edges, rei = _gen_tree(rng, **cfg)
        rays_k = _gen_sim_rays(rng, n_rays=36, constrained=False, metric="k")
        rays_s = _gen_sim_rays(rng, n_rays=36, constrained=False, metric="s")

        # Top row: K metric
        ax_bt.axhline(0.0, color="#222222", ls="--", lw=0.85, zorder=1)
        ax_bt.axhline(lod_k, color=c_lod, ls="--", lw=0.95, zorder=1)
        ax_bt.axhline(nonfunc_k, color=c_nonfunc, ls="--", lw=0.95, zorder=1)
        for rx, ry in rays_k:
            ax_bt.plot(rx, ry, color=c_sim, lw=1.65, alpha=0.68, zorder=2, solid_capstyle="round")
        for p, ch in edges:
            ax_bt.plot([tx[p], tx[ch]], [tyk[p], tyk[ch]], color="#333333", lw=0.55, alpha=0.82, zorder=3)
        ax_bt.scatter(tx[1:], tyk[1:], c=rei[1:], cmap=node_cmap, norm=norm_rei, s=9.5, edgecolor="#222222", linewidth=0.2, zorder=4)
        # Emphasize hub node slightly larger
        if cfg["hub_idx"] is not None:
            hi = cfg["hub_idx"]
            ax_bt.scatter([tx[hi]], [tyk[hi]], c=[rei[hi]], cmap=node_cmap, norm=norm_rei, s=24.0, edgecolor="#222222", linewidth=0.4, zorder=5)

        ax_bt.set_xlim(-0.6, 15.8)
        ax_bt.set_ylim(-3.60, 2.95)
        ax_bt.set_xticks([0, 5, 10])
        ax_bt.set_yticks([-2, 0, 2])
        ax_bt.tick_params(axis="x", labelbottom=False, length=2.5)
        ax_bt.tick_params(axis="y", labelsize=9.0, length=3.0)
        if idx > 0:
            ax_bt.tick_params(axis="y", labelleft=False)
        else:
            ax_bt.set_ylabel(r"$-\Delta\log_{10}(K)$", fontsize=10.5, labelpad=3)
        ax_bt.set_title(title, fontsize=10.0, pad=5)

        # Bottom row: S metric
        ax_bb.axhline(0.0, color="#222222", ls="--", lw=0.85, zorder=1)
        ax_bb.axhline(lod_s, color=c_lod, ls="--", lw=0.95, zorder=1)
        ax_bb.axhline(nonfunc_s, color=c_nonfunc, ls="--", lw=0.95, zorder=1)
        for rx, ry in rays_s:
            ax_bb.plot(rx, ry, color=c_sim, lw=1.65, alpha=0.68, zorder=2, solid_capstyle="round")
        for p, ch in edges:
            ax_bb.plot([tx[p], tx[ch]], [tys[p], tys[ch]], color="#333333", lw=0.55, alpha=0.82, zorder=3)
        ax_bb.scatter(tx[1:], tys[1:], c=rei[1:], cmap=node_cmap, norm=norm_rei, s=9.5, edgecolor="#222222", linewidth=0.2, zorder=4)
        if cfg["hub_idx"] is not None:
            hi = cfg["hub_idx"]
            ax_bb.scatter([tx[hi]], [tys[hi]], c=[rei[hi]], cmap=node_cmap, norm=norm_rei, s=24.0, edgecolor="#222222", linewidth=0.4, zorder=5)

        ax_bb.set_xlim(-0.6, 15.8)
        ax_bb.set_ylim(-3.55, 0.65)
        ax_bb.set_xticks([0, 5, 10])
        ax_bb.set_yticks([-3, -2, -1, 0])
        ax_bb.tick_params(axis="x", labelsize=9.0, length=3.0, pad=2.5)
        ax_bb.tick_params(axis="y", labelsize=9.0, length=3.0)
        if idx > 0:
            ax_bb.tick_params(axis="y", labelleft=False)
        else:
            ax_bb.set_ylabel(r"$-\Delta\log_{10}(S)$", fontsize=10.5, labelpad=3)

    # Group bracket lines and labels above Panel B
    y_br = 0.946
    fig.lines.append(Line2D([b_lefts[0], b_lefts[2] + b_w], [y_br, y_br], transform=fig.transFigure, color="#222222", lw=0.95))
    fig.lines.append(Line2D([b_lefts[3], b_lefts[5] + b_w], [y_br, y_br], transform=fig.transFigure, color="#222222", lw=0.95))
    fig.text((b_lefts[0] + b_lefts[2] + b_w) / 2, y_br + 0.008, "15 期", ha="center", va="bottom", fontsize=10.8)
    fig.text((b_lefts[3] + b_lefts[5] + b_w) / 2, y_br + 0.008, "20 期", ha="center", va="bottom", fontsize=10.8)

    # Shared x-axis labels under each group of 3 columns
    fig.text((b_lefts[0] + b_lefts[2] + b_w) / 2, 0.517, "演化步数", ha="center", va="top", fontsize=10.5)
    fig.text((b_lefts[3] + b_lefts[5] + b_w) / 2, 0.517, "演化步数", ha="center", va="top", fontsize=10.5)

    # Colorbar for Panel B
    cax_b = fig.add_axes([0.934, 0.772, 0.011, 0.132])
    sm_b = plt.cm.ScalarMappable(cmap=node_cmap, norm=norm_rei)
    sm_b.set_array([])
    cb_b = fig.colorbar(sm_b, cax=cax_b)
    cb_b.set_ticks([0.1, 0.2, 0.3])
    cb_b.ax.tick_params(labelsize=9.0, length=2.5, pad=2.5)
    cb_b.outline.set_linewidth(0.7)
    fig.text(0.942, 0.916, "演化指数", ha="center", va="bottom", fontsize=9.8)

    # Legend for Panel B (middle-right)
    leg_b_handles = [
        Line2D([0], [0], color="#333333", lw=0.9, marker="o", markerfacecolor=node_cmap(0.70), markeredgecolor="#222222", markeredgewidth=0.35, markersize=4.5, label="实测演化树"),
        Line2D([0], [0], color=c_sim, lw=2.4, alpha=0.85, label="中性仿真"),
    ]
    fig.legend(
        handles=leg_b_handles,
        loc="upper left",
        bbox_to_anchor=(0.924, 0.735),
        frameon=False,
        fontsize=8.8,
        handlelength=1.1,
        handletextpad=0.35,
        labelspacing=0.65,
        borderaxespad=0.0,
    )

    # Threshold annotations aligned with bottom-row dashed lines
    y_lod_fig = b_y_bot + (lod_s - (-3.55)) / (0.65 - (-3.55)) * b_h
    y_nf_fig = b_y_bot + (nonfunc_s - (-3.55)) / (0.65 - (-3.55)) * b_h
    fig.text(0.928, y_lod_fig + 0.005, "< 检测下限", ha="left", va="center", fontsize=8.8, color=c_lod)
    fig.text(0.928, y_nf_fig - 0.015, "失效阈值", ha="left", va="center", fontsize=8.8, color=c_nonfunc)

    add_panel_label("B", 0.355, 0.968)

    # =========================================================================
    # PANEL C: Paired marginal density scatter (Bottom-Left)
    # =========================================================================
    (xo1, yo1, xs1, ys1), (xo2, yo2, xs2, ys2) = _gen_panel_c_data(rng)

    ax_c = fig.add_axes([0.058, 0.088, 0.165, 0.285])
    ax_ct = fig.add_axes([0.058, 0.379, 0.165, 0.068], sharex=ax_c)
    ax_cr = fig.add_axes([0.227, 0.088, 0.043, 0.285], sharey=ax_c)

    ax_c.axvline(0.0, color="#222222", ls="--", lw=0.95, zorder=1)
    ax_c.axhline(0.0, color="#222222", ls="--", lw=0.95, zorder=1)

    # Connecting gray lines between observed and simulated pairs
    for a, b, c, d in zip(xo1, yo1, xs1, ys1):
        ax_c.plot([a, c], [b, d], color="#7A7A7A", lw=0.42, alpha=0.48, zorder=2)
    for a, b, c, d in zip(xo2, yo2, xs2, ys2):
        ax_c.plot([a, c], [b, d], color="#7A7A7A", lw=0.42, alpha=0.48, zorder=2)

    # Simulated (hollow circles)
    ax_c.scatter(xs1, ys1, s=22, facecolor="#FFFFFF", edgecolor=c1_c, linewidth=0.9, zorder=3)
    ax_c.scatter(xs2, ys2, s=22, facecolor="#FFFFFF", edgecolor=c2_c, linewidth=0.9, zorder=3)
    # Observed (filled circles)
    ax_c.scatter(xo1, yo1, s=24, facecolor=c1_c, edgecolor="#FFFFFF", linewidth=0.35, zorder=4)
    ax_c.scatter(xo2, yo2, s=24, facecolor=c2_c, edgecolor="#FFFFFF", linewidth=0.35, zorder=4)

    ax_c.set_xlim(-1.68, 1.88)
    ax_c.set_ylim(-1.58, 0.42)
    ax_c.set_xticks([-1.0, 0.0, 1.0])
    ax_c.set_yticks([-1.5, -1.0, -0.5, 0.0])
    ax_c.tick_params(labelsize=9.5, length=3.5, pad=3)
    ax_c.set_xlabel(r"中位 $-\Delta\log_{10}(K)$", fontsize=10.5, labelpad=4)
    ax_c.set_ylabel(r"中位 $\Delta\log_{10}(S)$", fontsize=10.5, labelpad=3)

    # Top marginal KDE
    gcx = np.linspace(-1.68, 1.88, 240)
    _plot_kde_1d(ax_ct, xo1, gcx, c1_c, fill=True, alpha_fill=0.28, lw=1.15, horizontal=True)
    _plot_kde_1d(ax_ct, xo2, gcx, c2_c, fill=True, alpha_fill=0.28, lw=1.15, horizontal=True)
    _plot_kde_1d(ax_ct, xs1, gcx, c1_c, fill=False, lw=1.15, horizontal=True)
    _plot_kde_1d(ax_ct, xs2, gcx, c2_c, fill=False, lw=1.15, horizontal=True)
    ax_ct.axvline(0.0, color="#222222", ls="--", lw=0.95, zorder=1)
    ax_ct.set_ylim(0, None)
    for sp in ("top", "right", "left"):
        ax_ct.spines[sp].set_visible(False)
    ax_ct.set_yticks([])
    ax_ct.tick_params(axis="x", which="both", bottom=False, labelbottom=False)

    # Right marginal KDE
    gcy = np.linspace(-1.58, 0.42, 240)
    _plot_kde_1d(ax_cr, yo1, gcy, c1_c, fill=True, alpha_fill=0.28, lw=1.15, horizontal=False)
    _plot_kde_1d(ax_cr, yo2, gcy, c2_c, fill=True, alpha_fill=0.28, lw=1.15, horizontal=False)
    _plot_kde_1d(ax_cr, ys1, gcy, c1_c, fill=False, lw=1.15, horizontal=False)
    _plot_kde_1d(ax_cr, ys2, gcy, c2_c, fill=False, lw=1.15, horizontal=False)
    ax_cr.axhline(0.0, color="#222222", ls="--", lw=0.95, zorder=1)
    ax_cr.set_xlim(0, None)
    for sp in ("top", "right", "bottom"):
        ax_cr.spines[sp].set_visible(False)
    ax_cr.set_xticks([])
    ax_cr.tick_params(axis="y", which="both", left=False, labelleft=False)

    # Legend + stats for Panel C
    leg_c1 = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c1_c, markeredgecolor="none", markersize=6.8, label="15 期，实测"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#FFFFFF", markeredgecolor=c1_c, markeredgewidth=1.0, markersize=6.6, label="15 期，仿真"),
    ]
    fig.legend(
        handles=leg_c1,
        loc="upper left",
        bbox_to_anchor=(0.282, 0.375),
        frameon=False,
        fontsize=9.6,
        handletextpad=0.35,
        labelspacing=0.55,
        borderaxespad=0.0,
    )
    fig.text(0.307, 0.286, r"$P_{\Delta K} < 0.0001$", fontsize=9.5, style="italic", color="#111111")
    fig.text(0.307, 0.253, r"$P_{\Delta S} < 0.0001$", fontsize=9.5, style="italic", color="#111111")

    leg_c2 = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c2_c, markeredgecolor="none", markersize=6.8, label="20 期，实测"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#FFFFFF", markeredgecolor=c2_c, markeredgewidth=1.0, markersize=6.6, label="20 期，仿真"),
    ]
    fig.legend(
        handles=leg_c2,
        loc="upper left",
        bbox_to_anchor=(0.282, 0.215),
        frameon=False,
        fontsize=9.6,
        handletextpad=0.35,
        labelspacing=0.55,
        borderaxespad=0.0,
    )
    fig.text(0.307, 0.126, r"$P_{\Delta K} < 0.0001$", fontsize=9.5, style="italic", color="#111111")
    fig.text(0.307, 0.093, r"$P_{\Delta S} < 0.0001$", fontsize=9.5, style="italic", color="#111111")

    add_panel_label("C", 0.008, 0.456)

    # =========================================================================
    # PANEL D: 2 x 2 affinity-constrained evolution grid (Bottom-Center)
    # =========================================================================
    d_lefts = [0.464, 0.551]
    d_w = 0.081
    d_h = 0.145
    d_y_top = 0.244
    d_y_bot = 0.088
    d_titles = ["簇群 #18 (15期)", "簇群 #105 (20期)"]
    d_configs = [
        dict(n_nodes=36, max_x=13, k_peak=1.35, k_drop_prob=0.05, s_drop_prob=0.09, hub_idx=None, hub_val=0.05, deep_drops=1),
        dict(n_nodes=38, max_x=12, k_peak=1.38, k_drop_prob=0.05, s_drop_prob=0.11, hub_idx=None, hub_val=0.05, deep_drops=1),
    ]

    for idx, (lx, title, cfg) in enumerate(zip(d_lefts, d_titles, d_configs)):
        ax_dt = fig.add_axes([lx, d_y_top, d_w, d_h])
        ax_db = fig.add_axes([lx, d_y_bot, d_w, d_h])

        tx, tyk, tys, edges, rei = _gen_tree(rng, **cfg)
        rays_k = _gen_sim_rays(rng, n_rays=32, constrained=True, metric="k")
        rays_s = _gen_sim_rays(rng, n_rays=32, constrained=True, metric="s")

        # Top row: K metric (constrained rays go UP!)
        ax_dt.axhline(0.0, color="#222222", ls="--", lw=0.85, zorder=1)
        for rx, ry in rays_k:
            ax_dt.plot(rx, ry, color=c_sim, lw=1.65, alpha=0.72, zorder=2, solid_capstyle="round")
        for p, ch in edges:
            ax_dt.plot([tx[p], tx[ch]], [tyk[p], tyk[ch]], color="#333333", lw=0.55, alpha=0.82, zorder=3)
        ax_dt.scatter(tx[1:], tyk[1:], c=rei[1:], cmap=node_cmap, norm=norm_rei, s=9.5, edgecolor="#222222", linewidth=0.2, zorder=4)
        ax_dt.set_xlim(-0.6, 16.5)
        ax_dt.set_ylim(-2.3, 2.95)
        ax_dt.set_xticks([0, 10])
        ax_dt.set_yticks([-2, 0, 2])
        ax_dt.tick_params(axis="x", labelbottom=False, length=2.5)
        ax_dt.tick_params(axis="y", labelsize=9.0, length=3.0)
        if idx > 0:
            ax_dt.tick_params(axis="y", labelleft=False)
        else:
            ax_dt.set_ylabel(r"$-\Delta\log_{10}(K)$", fontsize=10.5, labelpad=3)
        ax_dt.set_title(title, fontsize=9.8, pad=5)

        # Bottom row: S metric
        ax_db.axhline(0.0, color="#222222", ls="--", lw=0.85, zorder=1)
        for rx, ry in rays_s:
            ax_db.plot(rx, ry, color=c_sim, lw=1.65, alpha=0.72, zorder=2, solid_capstyle="round")
        for p, ch in edges:
            ax_db.plot([tx[p], tx[ch]], [tys[p], tys[ch]], color="#333333", lw=0.55, alpha=0.82, zorder=3)
        ax_db.scatter(tx[1:], tys[1:], c=rei[1:], cmap=node_cmap, norm=norm_rei, s=9.5, edgecolor="#222222", linewidth=0.2, zorder=4)
        ax_db.set_xlim(-0.6, 16.5)
        ax_db.set_ylim(-2.65, 0.55)
        ax_db.set_xticks([0, 10])
        ax_db.set_yticks([-2, -1, 0])
        ax_db.tick_params(axis="x", labelsize=9.0, length=3.0, pad=2.5)
        ax_db.tick_params(axis="y", labelsize=9.0, length=3.0)
        if idx > 0:
            ax_db.tick_params(axis="y", labelleft=False)
        else:
            ax_db.set_ylabel(r"$-\Delta\log_{10}(S)$", fontsize=10.5, labelpad=3)

    fig.text((d_lefts[0] + d_lefts[1] + d_w) / 2, 0.044, "演化步数", ha="center", va="top", fontsize=10.5)

    # Colorbar for Panel D
    cax_d = fig.add_axes([0.646, 0.268, 0.011, 0.130])
    sm_d = plt.cm.ScalarMappable(cmap=node_cmap, norm=norm_rei)
    sm_d.set_array([])
    cb_d = fig.colorbar(sm_d, cax=cax_d)
    cb_d.set_ticks([0.1, 0.2, 0.3])
    cb_d.ax.tick_params(labelsize=9.0, length=2.5, pad=2.5)
    cb_d.outline.set_linewidth(0.7)
    fig.text(0.654, 0.410, "演化指数", ha="center", va="bottom", fontsize=9.8)

    # Legend for Panel D
    leg_d_handles = [
        Line2D([0], [0], color="#333333", lw=0.9, marker="o", markerfacecolor=node_cmap(0.70), markeredgecolor="#222222", markeredgewidth=0.35, markersize=4.5, label="实测演化树"),
        Line2D([0], [0], color=c_sim, lw=2.4, alpha=0.85, label="约束仿真"),
    ]
    fig.legend(
        handles=leg_d_handles,
        loc="upper left",
        bbox_to_anchor=(0.638, 0.228),
        frameon=False,
        fontsize=8.8,
        handlelength=1.1,
        handletextpad=0.35,
        labelspacing=0.65,
        borderaxespad=0.0,
    )

    add_panel_label("D", 0.414, 0.456)

    # =========================================================================
    # PANEL E: Paired slope comparison (Bottom-Right)
    # =========================================================================
    e_lefts = [0.808, 0.903]
    e_w = 0.086
    e_h = 0.302
    e_y = 0.088

    # 15-phase paired values
    n_e1 = 40
    obs_e1 = np.clip(-0.04 - np.abs(rng.normal(0.0, 0.11, n_e1)), -0.58, 0.02)
    obs_e1[:4] = np.array([-0.55, -0.50, -0.78, -1.14])
    sim_e1 = np.clip(obs_e1 * 0.25 - rng.normal(0.14, 0.08, n_e1), -0.52, -0.02)
    sim_e1[2] = -0.34
    sim_e1[3] = -0.22

    # 20-phase paired values
    n_e2 = 60
    obs_e2 = np.clip(-0.05 - np.abs(rng.normal(0.0, 0.11, n_e2)), -0.58, 0.02)
    obs_e2[:5] = np.array([-0.46, -0.52, -0.70, -1.21, -1.27])
    sim_e2 = np.clip(obs_e2 * 0.30 - rng.normal(0.20, 0.09, n_e2), -0.56, -0.06)
    sim_e2[3] = -0.28
    sim_e2[4] = -0.34

    e_specs = [
        ("15 期", obs_e1, sim_e1, c1_a),
        ("20 期", obs_e2, sim_e2, c2_a),
    ]

    for idx, (title, obs_v, sim_v, col) in enumerate(e_specs):
        ax_e = fig.add_axes([e_lefts[idx], e_y, e_w, e_h])
        ax_e.axhline(0.0, color="#222222", ls="--", lw=0.85, zorder=1)
        for ov, sv in zip(obs_v, sim_v):
            ax_e.plot([0, 1], [ov, sv], color=col, lw=0.72, alpha=0.76, zorder=2)
        ax_e.scatter(np.zeros_like(obs_v), obs_v, s=15, color="#555555", edgecolor="none", alpha=0.52, zorder=3)
        ax_e.scatter(np.ones_like(sim_v), sim_v, s=15, color="#555555", edgecolor="none", alpha=0.52, zorder=3)
        _draw_panel_e_cross(ax_e, 0.0, obs_v, w=0.22)
        _draw_panel_e_cross(ax_e, 1.0, sim_v, w=0.22)

        ax_e.set_xlim(-0.34, 1.34)
        ax_e.set_ylim(-1.35, 0.16)
        ax_e.set_xticks([0, 1])
        ax_e.set_xticklabels(["实测", "约束仿真"], fontsize=9.5, rotation=32, ha="right")
        ax_e.set_yticks([-1.2, -0.8, -0.4, 0.0])
        ax_e.tick_params(axis="y", labelsize=9.2, length=3.0)
        if idx > 0:
            ax_e.tick_params(axis="y", labelleft=False)
        else:
            ax_e.set_ylabel(r"中位 $\Delta\log_{10}(S)$", fontsize=10.5, labelpad=3)
        ax_e.set_title(title, fontsize=10.5, pad=6)
        ax_e.text(0.55, -1.25, r"$P < 0.0001$", ha="center", va="center", fontsize=8.8, style="italic", color="#111111")

    add_panel_label("E", 0.742, 0.456)

    # Save output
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
