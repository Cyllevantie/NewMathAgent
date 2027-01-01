import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return cluster & region palettes respecting NMA_FIG_PALETTE / NMA_FIG_CMAP hooks."""
    # Exact reference colors per panel (Panel C spatial vs Panel D alphabetical order)
    # Default C: Alpha=red, GammaStar=green, Gamma=navy, Gad1=purple, Pitx2=orange, Visceral=yellow
    # Default D: Alpha=red, Gad1=navy, Gamma=green, GammaStar=purple, Pitx2=orange, Visceral=yellow
    default_c_clusters = {
        "Alpha": "#DA2A30",
        "GammaStar": "#318B46",
        "Gamma": "#2B326D",
        "Gad1": "#903195",
        "Pitx2": "#F58131",
        "Visceral": "#FDE910",
    }
    default_d_clusters = {
        "Alpha": "#DA2A30",
        "Gad1": "#2B326D",
        "Gamma": "#318B46",
        "GammaStar": "#903195",
        "Pitx2": "#F58131",
        "Visceral": "#FDE910",
    }
    default_regions = {
        "Distal": "#60BA64",
        "Intronic": "#6210A3",
        "Exonic": "#68C3F8",
        "Promoter": "#FEC654",
    }
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            cmap = plt.get_cmap(env_cmap if env_cmap else "viridis")
            pal = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 6)]
        c_keys = ["Alpha", "GammaStar", "Gamma", "Gad1", "Pitx2", "Visceral"]
        c_clusters = {k: pal[i % len(pal)] for i, k in enumerate(c_keys)}
        d_keys = ["Alpha", "Gad1", "Gamma", "GammaStar", "Pitx2", "Visceral"]
        d_clusters = {k: pal[i % len(pal)] for i, k in enumerate(d_keys)}
        r_keys = ["Distal", "Intronic", "Exonic", "Promoter"]
        if env_cmap:
            cmap = plt.get_cmap(env_cmap)
            r_cols = [matplotlib.colors.to_hex(cmap(v)) for v in [0.15, 0.42, 0.68, 0.92]]
        else:
            r_cols = [pal[i % len(pal)] for i in range(4)]
        regions = {k: r_cols[i] for i, k in enumerate(r_keys)}
        return c_clusters, d_clusters, regions

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c_keys = ["Alpha", "GammaStar", "Gamma", "Gad1", "Pitx2", "Visceral"]
        c_clusters = {
            k: matplotlib.colors.to_hex(cmap(v))
            for k, v in zip(c_keys, np.linspace(0.08, 0.94, 6))
        }
        d_keys = ["Alpha", "Gad1", "Gamma", "GammaStar", "Pitx2", "Visceral"]
        d_clusters = {
            k: matplotlib.colors.to_hex(cmap(v))
            for k, v in zip(d_keys, np.linspace(0.08, 0.94, 6))
        }
        r_keys = ["Distal", "Intronic", "Exonic", "Promoter"]
        regions = {
            k: matplotlib.colors.to_hex(cmap(v))
            for k, v in zip(r_keys, np.linspace(0.15, 0.90, 4))
        }
        return c_clusters, d_clusters, regions

    return default_c_clusters, default_d_clusters, default_regions


def _darken(hex_color, factor=0.72):
    r, g, b = matplotlib.colors.to_rgb(hex_color)
    return (r * factor, g * factor, b * factor)


def _sample_gmm(rng, comps):
    """Sample 2D points from a list of (n, mx, my, sx, sy, angle_deg)."""
    xs, ys = [], []
    for n, mx, my, sx, sy, ang in comps:
        pts = rng.normal(size=(n, 2))
        pts[:, 0] *= sx
        pts[:, 1] *= sy
        th = np.deg2rad(ang)
        ct, st = np.cos(th), np.sin(th)
        rx = pts[:, 0] * ct - pts[:, 1] * st + mx
        ry = pts[:, 0] * st + pts[:, 1] * ct + my
        xs.append(rx)
        ys.append(ry)
    return np.concatenate(xs), np.concatenate(ys)


def _build_umap_data(rng):
    # Coordinates normalized in [0, 1] x [0, 1] matching reference silhouette
    visceral = _sample_gmm(
        rng,
        [
            (720, 0.335, 0.910, 0.032, 0.024, 5),
            (650, 0.285, 0.775, 0.038, 0.032, -25),
            (460, 0.240, 0.715, 0.030, 0.026, 10),
            (480, 0.130, 0.655, 0.026, 0.036, 15),
            (420, 0.195, 0.620, 0.038, 0.030, -15),
            (380, 0.220, 0.545, 0.036, 0.025, 25),
            (460, 0.345, 0.615, 0.035, 0.030, 5),
            (380, 0.380, 0.705, 0.032, 0.024, -10),
            (320, 0.425, 0.605, 0.028, 0.028, 30),
            (340, 0.465, 0.525, 0.020, 0.018, 0),
            (320, 0.275, 0.630, 0.030, 0.026, 0),
            (180, 0.310, 0.560, 0.026, 0.022, -20),
            (190, 0.180, 0.415, 0.024, 0.020, 12),
            (140, 0.110, 0.410, 0.020, 0.018, -10),
            (95, 0.085, 0.385, 0.016, 0.016, 10),
            (120, 0.155, 0.375, 0.022, 0.018, 5),
            (90, 0.205, 0.390, 0.014, 0.024, 0),
            (60, 0.190, 0.470, 0.014, 0.016, 10),
            (70, 0.265, 0.790, 0.018, 0.020, 0),
            (75, 0.145, 0.715, 0.018, 0.018, -10),
        ],
    )
    alpha = _sample_gmm(
        rng,
        [
            (460, 0.768, 0.855, 0.026, 0.024, -20),
            (720, 0.795, 0.785, 0.036, 0.038, -28),
            (980, 0.822, 0.705, 0.045, 0.045, -18),
            (780, 0.820, 0.630, 0.044, 0.032, 12),
            (460, 0.865, 0.605, 0.028, 0.024, -15),
            (220, 0.775, 0.625, 0.026, 0.022, 20),
            (200, 0.735, 0.715, 0.022, 0.028, 10),
            (120, 0.740, 0.795, 0.018, 0.025, 5),
        ],
    )
    gamma_star = _sample_gmm(
        rng,
        [
            (260, 0.902, 0.505, 0.020, 0.024, -5),
            (220, 0.910, 0.475, 0.020, 0.018, 15),
            (120, 0.895, 0.545, 0.016, 0.014, 0),
            (80, 0.872, 0.485, 0.016, 0.014, 10),
        ],
    )
    gamma = _sample_gmm(
        rng,
        [
            (360, 0.720, 0.398, 0.024, 0.020, -10),
            (280, 0.730, 0.370, 0.024, 0.018, 12),
            (160, 0.695, 0.388, 0.018, 0.018, 0),
        ],
    )
    pitx2 = _sample_gmm(
        rng,
        [
            (260, 0.372, 0.328, 0.014, 0.020, -8),
            (280, 0.365, 0.278, 0.016, 0.020, 5),
            (120, 0.380, 0.305, 0.014, 0.022, 10),
        ],
    )
    gad1 = _sample_gmm(
        rng,
        [
            (220, 0.265, 0.075, 0.036, 0.013, 2),
            (240, 0.335, 0.088, 0.036, 0.014, -3),
            (160, 0.405, 0.078, 0.028, 0.013, 5),
            (120, 0.205, 0.082, 0.024, 0.012, -5),
        ],
    )
    # Add a few realistic stray specks across clusters
    stray_p = _sample_gmm(rng, [(18, 0.30, 0.64, 0.07, 0.05, 0)])
    stray_r = _sample_gmm(rng, [(16, 0.25, 0.56, 0.09, 0.08, 0), (10, 0.72, 0.40, 0.03, 0.03, 0)])
    return {
        "Visceral": visceral,
        "Alpha": (np.concatenate([alpha[0], stray_r[0]]), np.concatenate([alpha[1], stray_r[1]])),
        "GammaStar": gamma_star,
        "Gamma": gamma,
        "Pitx2": pitx2,
        "Gad1": (np.concatenate([gad1[0], stray_p[0]]), np.concatenate([gad1[1], stray_p[1]])),
    }


def _build_violin_samples(rng):
    """Generate skewed synthetic log10(Counts) distributions matching exact reference violins."""
    def make_dist(n, med, q1, q3, lo, hi, tail_frac=0.14):
        iqr_half_lo = max(med - q1, 0.05)
        iqr_half_hi = max(q3 - med, 0.05)
        s_lo = iqr_half_lo / 0.6745
        s_hi = iqr_half_hi / 0.6745
        n_core = int(n * (1.0 - tail_frac))
        n_tail = n - n_core
        u = rng.normal(0.0, 1.0, n_core)
        core = np.where(u < 0, med + u * s_lo, med + u * s_hi)
        tail = rng.uniform(lo, q1 - 0.05, n_tail)
        # concentrate tail mildly near lower core
        tail = q1 - 0.03 - (q1 - 0.03 - lo) * (rng.beta(1.15, 1.75, n_tail))
        vals = np.concatenate([core, tail])
        vals = np.clip(vals, lo, hi)
        return vals

    return [
        ("簇群 A", make_dist(900, 4.38, 4.26, 4.52, 3.04, 4.70, tail_frac=0.16), "Alpha"),
        ("节点 Q", make_dist(900, 3.84, 3.66, 4.00, 3.00, 4.66, tail_frac=0.13), "Gad1"),
        ("簇群 G", make_dist(900, 3.95, 3.74, 4.14, 3.01, 4.44, tail_frac=0.14), "Gamma"),
        ("簇群 G*", make_dist(900, 4.05, 3.86, 4.16, 3.05, 4.56, tail_frac=0.12), "GammaStar"),
        ("节点 P", make_dist(900, 4.00, 3.82, 4.16, 3.05, 4.53, tail_frac=0.13), "Pitx2"),
        ("簇群 V", make_dist(900, 3.92, 3.75, 4.08, 3.04, 4.53, tail_frac=0.14), "Visceral"),
    ]


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(549)
    c_cluster_colors, d_cluster_colors, region_colors = _resolve_colors()

    # Exact reference aspect ratio: 1906 / 782 = 2.4373
    fig = plt.figure(figsize=(12.1865, 5.0), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to keep output aspect ratio tightly matched to reference
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.axis("off")

    # Top full-width framed banner (generous breathing room above panels)
    banner_rect = Rectangle(
        (0.040, 0.838),
        0.918,
        0.078,
        linewidth=1.25,
        edgecolor="#1A1A1A",
        facecolor="#FFFFFF",
        transform=fig.transFigure,
        zorder=3,
    )
    fig.patches.append(banner_rect)
    fig.text(
        0.499,
        0.877,
        "多模态信号簇群联合分析",
        ha="center",
        va="center",
        fontsize=15.0,
        fontweight="normal",
        color="#111111",
        zorder=4,
    )

    # Panel letters aligned across top row
    label_y = 0.786
    for ch, lx in [("C", 0.044), ("D", 0.354), ("E", 0.556), ("F", 0.768)]:
        fig.text(
            lx,
            label_y,
            ch,
            ha="left",
            va="center",
            fontsize=15.5,
            fontweight="bold",
            color="#111111",
        )

    # ============================================================
    # Panel C: UMAP 2D Scatter
    # ============================================================
    ax_c = fig.add_axes([0.078, 0.148, 0.264, 0.644])
    umap_data = _build_umap_data(rng)

    # Note: plot order matches reference visual layering
    plot_order = [
        ("Visceral", 2.0, 0.90),
        ("Alpha", 2.2, 0.92),
        ("GammaStar", 2.2, 0.92),
        ("Gamma", 2.2, 0.92),
        ("Pitx2", 2.2, 0.92),
        ("Gad1", 2.4, 0.92),
    ]
    for key, sz, alp in plot_order:
        xs, ys = umap_data[key]
        ax_c.scatter(
            xs,
            ys,
            s=sz,
            c=c_cluster_colors[key],
            alpha=alp,
            edgecolors="none",
            rasterized=False,
            zorder=2,
        )

    ax_c.set_xlim(0.0, 1.0)
    ax_c.set_ylim(0.0, 1.0)
    ax_c.set_xticks([])
    ax_c.set_yticks([])
    for sp in ax_c.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.75)

    ax_c.set_xlabel("UMAP 维度 1", fontsize=11.5, color="#111111", labelpad=7)
    ax_c.set_ylabel("UMAP 维度 2", fontsize=11.5, color="#111111", labelpad=7)

    # In-plot cluster labels with crisp white halo (matching Cell look)
    halo = [pe.withStroke(linewidth=2.8, foreground="#FFFFFF")]
    c_labels = [
        (0.285, 0.655, "核心簇群 V"),
        (0.805, 0.722, "簇群 A"),
        (0.848, 0.502, "簇群 G*"),
        (0.715, 0.388, "簇群 G"),
        (0.365, 0.305, "调控节点 P"),
        (0.320, 0.088, "调控节点 Q"),
    ]
    for lx, ly, txt in c_labels:
        ax_c.text(
            lx,
            ly,
            txt,
            ha="center",
            va="center",
            fontsize=10.2,
            fontweight="normal",
            color="#111111",
            path_effects=halo,
            zorder=5,
        )

    # ============================================================
    # Panel D: Violin + Boxplot
    # ============================================================
    ax_d = fig.add_axes([0.402, 0.258, 0.146, 0.498])
    fig.text(
        0.475,
        0.786,
        "降采样基线数据",
        ha="center",
        va="center",
        fontsize=11.6,
        color="#111111",
    )

    v_samples = _build_violin_samples(rng)
    positions = np.arange(1, len(v_samples) + 1)

    for pos, (lbl, vals, ckey) in zip(positions, v_samples):
        base_col = d_cluster_colors[ckey]
        edge_col = _darken(base_col, 0.72) if ckey != "Visceral" else "#C9B700"
        lo, hi = float(np.min(vals)), float(np.max(vals))
        q1, med, q3 = np.percentile(vals, [25, 50, 75])

        # Smooth symmetric KDE violin
        kde = gaussian_kde(vals, bw_method=0.34)
        ys = np.linspace(lo, hi, 220)
        dens = kde(ys)
        dens = dens / dens.max() * 0.40

        ax_d.fill_betweenx(
            ys,
            pos - dens,
            pos + dens,
            facecolor=base_col,
            alpha=0.42,
            edgecolor=edge_col,
            linewidth=1.05,
            zorder=2,
        )
        # Vertical range whiskers
        ax_d.plot([pos, pos], [q3, hi], color=edge_col, linewidth=0.9, zorder=3)
        ax_d.plot([pos, pos], [lo, q1], color=edge_col, linewidth=0.9, zorder=3)
        # Embedded IQR box
        box_w = 0.74
        iqr_rect = Rectangle(
            (pos - box_w / 2.0, q1),
            box_w,
            q3 - q1,
            facecolor="none",
            edgecolor=edge_col,
            linewidth=1.05,
            zorder=4,
        )
        ax_d.add_patch(iqr_rect)
        # Thick median line
        ax_d.plot(
            [pos - box_w / 2.0, pos + box_w / 2.0],
            [med, med],
            color=edge_col,
            linewidth=2.3,
            solid_capstyle="butt",
            zorder=5,
        )

    ax_d.set_xlim(0.35, 6.65)
    ax_d.set_ylim(2.90, 4.78)
    ax_d.set_xticks(positions)
    ax_d.set_xticklabels([x[0] for x in v_samples], rotation=90, ha="center", va="top", fontsize=9.2, color="#111111")
    ax_d.set_yticks([3.0, 3.5, 4.0, 4.5])
    ax_d.set_yticklabels(["3.0", "3.5", "4.0", "4.5"], fontsize=10.2, color="#111111")
    ax_d.tick_params(axis="x", length=3.0, width=0.75, pad=3, color="#222222")
    ax_d.tick_params(axis="y", length=3.0, width=0.75, pad=3, color="#222222")
    ax_d.set_ylabel(r"$\log_{10}(\mathrm{Counts})$", fontsize=11.0, color="#111111", labelpad=3)
    for sp in ax_d.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.75)

    # ============================================================
    # Panel E: Stacked Bar Chart
    # ============================================================
    ax_e = fig.add_axes([0.614, 0.258, 0.146, 0.498])
    fig.text(
        0.687,
        0.786,
        "降采样基线数据",
        ha="center",
        va="center",
        fontsize=11.6,
        color="#111111",
    )

    e_labels = ["簇群 A", "节点 Q", "簇群 G", "簇群 G*", "节点 P", "簇群 V"]
    distal = np.array([16500, 8600, 10600, 13600, 15000, 10200], dtype=float)
    intronic = np.array([26600, 13000, 18400, 22400, 24000, 17000], dtype=float)
    exonic = np.array([4500, 2500, 3400, 3800, 4100, 3200], dtype=float)
    promoter = np.array([11000, 8900, 9900, 10500, 10400, 9800], dtype=float)

    x_e = np.arange(len(e_labels))
    bar_w = 0.86
    ax_e.bar(x_e, distal, width=bar_w, color=region_colors["Distal"], edgecolor="none", label="远端区")
    ax_e.bar(x_e, intronic, width=bar_w, bottom=distal, color=region_colors["Intronic"], edgecolor="none", label="过渡区")
    ax_e.bar(
        x_e,
        exonic,
        width=bar_w,
        bottom=distal + intronic,
        color=region_colors["Exonic"],
        edgecolor="none",
        label="核心区",
    )
    ax_e.bar(
        x_e,
        promoter,
        width=bar_w,
        bottom=distal + intronic + exonic,
        color=region_colors["Promoter"],
        edgecolor="none",
        label="起始区",
    )

    ax_e.set_xlim(-0.55, 5.55)
    ax_e.set_ylim(0, 62000)
    ax_e.set_xticks(x_e)
    ax_e.set_xticklabels(e_labels, rotation=90, ha="center", va="top", fontsize=9.2, color="#111111")
    ax_e.set_yticks([0, 20000, 40000, 60000])
    ax_e.set_yticklabels(["0", "20000", "40000", "60000"], fontsize=9.6, color="#111111")
    ax_e.tick_params(axis="x", length=3.0, width=0.75, pad=3, color="#222222")
    ax_e.tick_params(axis="y", length=3.0, width=0.75, pad=3, color="#222222")
    ax_e.set_ylabel("特征峰数量", fontsize=11.0, color="#111111", labelpad=3)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_color("#222222")
    ax_e.spines["left"].set_linewidth(0.75)
    ax_e.spines["bottom"].set_color("#222222")
    ax_e.spines["bottom"].set_linewidth(0.75)

    # 2x2 legend below Panel E (matching order: Promoter / Exonic on row 1, Intronic / Distal on row 2)
    leg_handles = [
        mpatches.Patch(facecolor=region_colors["Promoter"], edgecolor="none", label="起始区"),
        mpatches.Patch(facecolor=region_colors["Intronic"], edgecolor="none", label="过渡区"),
        mpatches.Patch(facecolor=region_colors["Exonic"], edgecolor="none", label="核心区"),
        mpatches.Patch(facecolor=region_colors["Distal"], edgecolor="none", label="远端区"),
    ]
    ax_e.legend(
        handles=leg_handles,
        ncol=2,
        loc="upper center",
        bbox_to_anchor=(0.45, -0.255),
        frameon=False,
        fontsize=9.6,
        handlelength=1.15,
        handleheight=1.15,
        columnspacing=1.3,
        labelspacing=0.6,
        handletextpad=0.55,
    )

    # ============================================================
    # Panel F: Broken Y-axis Bar Chart
    # ============================================================
    ax_f_top = fig.add_axes([0.828, 0.362, 0.128, 0.394])
    ax_f_bot = fig.add_axes([0.828, 0.258, 0.128, 0.080])
    fig.text(
        0.892,
        0.786,
        "降采样对比数据",
        ha="center",
        va="center",
        fontsize=11.6,
        color="#111111",
    )

    f_labels = ["簇群 A", "泛 G 簇群", "簇群 V"]
    f_vals = [10150.0, 2.05, 2.05]
    f_cols = [c_cluster_colors["Alpha"], c_cluster_colors["Gamma"], c_cluster_colors["Visceral"]]
    x_f = np.arange(len(f_labels))

    ax_f_top.bar(x_f, f_vals, width=0.84, color=f_cols, edgecolor="none")
    ax_f_bot.bar(x_f, f_vals, width=0.84, color=f_cols, edgecolor="none")

    ax_f_top.set_xlim(-0.55, 2.55)
    ax_f_bot.set_xlim(-0.55, 2.55)
    ax_f_top.set_ylim(500, 10450)
    ax_f_bot.set_ylim(0, 4.3)

    ax_f_top.set_xticks([])
    ax_f_top.set_yticks([2500, 5000, 7500, 10000])
    ax_f_top.set_yticklabels(["2500", "5000", "7500", "10000"], fontsize=9.8, color="#111111")
    ax_f_top.tick_params(axis="y", length=3.0, width=0.75, pad=3, color="#222222")
    ax_f_top.spines["top"].set_visible(False)
    ax_f_top.spines["right"].set_visible(False)
    ax_f_top.spines["bottom"].set_visible(False)
    ax_f_top.spines["left"].set_color("#222222")
    ax_f_top.spines["left"].set_linewidth(0.75)

    ax_f_bot.set_xticks(x_f)
    ax_f_bot.set_xticklabels(f_labels, rotation=42, ha="right", rotation_mode="anchor", fontsize=9.8, color="#111111")
    ax_f_bot.set_yticks([0, 2, 4])
    ax_f_bot.set_yticklabels(["0", "2", "4"], fontsize=9.8, color="#111111")
    ax_f_bot.tick_params(axis="x", length=3.0, width=0.75, pad=2, color="#222222")
    ax_f_bot.tick_params(axis="y", length=3.0, width=0.75, pad=3, color="#222222")
    ax_f_bot.spines["top"].set_visible(False)
    ax_f_bot.spines["right"].set_visible(False)
    ax_f_bot.spines["left"].set_color("#222222")
    ax_f_bot.spines["left"].set_linewidth(0.75)
    ax_f_bot.spines["bottom"].set_color("#222222")
    ax_f_bot.spines["bottom"].set_linewidth(0.75)

    # Combined y-label centered across broken axes
    fig.text(
        0.780,
        0.507,
        "差异特征数（中/末期 vs. 基线）",
        ha="center",
        va="center",
        rotation=90,
        fontsize=10.6,
        color="#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
