import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_matrix(entries, n=22):
    mat = np.zeros((n, n), dtype=float)
    for r, c, v in entries:
        if 0 <= r < n and 0 <= c < n:
            mat[r, c] = float(v)
    return mat


def _get_heatmap_data():
    """Reconstructed 22x22 cross-segment association count matrices for three clusters."""
    # Exact pattern derived from reference (row=source segment 0..21, col=target segment 0..21)
    m_a = [
        # seg 1
        (0, 0, 4), (0, 1, 4), (0, 4, 2), (0, 6, 1), (0, 8, 1), (0, 10, 1),
        (0, 13, 2), (0, 15, 2), (0, 16, 2), (0, 18, 1), (0, 21, 1),
        # seg 2
        (1, 2, 2), (1, 5, 4), (1, 6, 1), (1, 8, 1), (1, 16, 4), (1, 17, 1),
        # seg 3
        (2, 0, 2), (2, 2, 2), (2, 3, 2), (2, 5, 2), (2, 11, 1), (2, 14, 2),
        (2, 16, 1), (2, 18, 2), (2, 19, 1),
        # seg 4
        (3, 1, 2), (3, 2, 1), (3, 6, 2), (3, 10, 1), (3, 11, 1), (3, 13, 1),
        (3, 14, 1), (3, 18, 1),
        # seg 5
        (4, 0, 3), (4, 2, 1), (4, 4, 2), (4, 8, 1), (4, 11, 1), (4, 12, 1),
        (4, 15, 1), (4, 16, 2), (4, 21, 2),
        # seg 6
        (5, 0, 1), (5, 1, 1), (5, 5, 1), (5, 9, 1), (5, 11, 1), (5, 13, 2),
        (5, 16, 2), (5, 19, 1),
        # seg 7
        (6, 1, 2), (6, 6, 3), (6, 8, 1), (6, 12, 1), (6, 14, 1), (6, 16, 2),
        (6, 17, 1), (6, 18, 1),
        # seg 8
        (7, 1, 1), (7, 2, 1), (7, 6, 1), (7, 7, 3), (7, 8, 1), (7, 10, 1),
        (7, 11, 1), (7, 12, 1), (7, 13, 1), (7, 14, 1), (7, 16, 1), (7, 17, 1),
        (7, 18, 1), (7, 20, 1),
        # seg 9
        (8, 0, 1), (8, 1, 2), (8, 2, 1), (8, 6, 2), (8, 9, 1), (8, 15, 1),
        (8, 17, 1), (8, 18, 1),
        # seg 10
        (9, 0, 2), (9, 1, 2), (9, 2, 1), (9, 9, 3), (9, 10, 1), (9, 14, 1),
        # seg 11
        (10, 1, 1), (10, 4, 1), (10, 10, 2), (10, 15, 3), (10, 21, 2),
        # seg 12
        (11, 0, 1), (11, 6, 3), (11, 10, 2), (11, 13, 1), (11, 16, 2), (11, 18, 1),
        # seg 13
        (12, 0, 3), (12, 1, 2), (12, 3, 1), (12, 10, 1),
        # seg 14
        (13, 0, 1), (13, 5, 1), (13, 8, 1), (13, 11, 1), (13, 14, 1), (13, 18, 2),
        # seg 15
        (14, 0, 2), (14, 2, 1), (14, 4, 1), (14, 5, 1), (14, 8, 1),
        (14, 14, 2), (14, 15, 2), (14, 18, 1),
        # seg 16
        (15, 4, 1), (15, 6, 1), (15, 10, 1), (15, 11, 2), (15, 15, 3),
        (15, 16, 1), (15, 18, 1),
        # seg 17
        (16, 0, 1), (16, 2, 2), (16, 4, 3), (16, 10, 4), (16, 14, 1),
        (16, 16, 2), (16, 18, 1),
        # seg 18
        (17, 5, 2), (17, 7, 1), (17, 11, 1), (17, 15, 1), (17, 19, 1), (17, 20, 1),
        # seg 19
        (18, 5, 1), (18, 7, 1), (18, 13, 2), (18, 17, 1), (18, 18, 2),
        # seg 20
        (19, 6, 1), (19, 7, 1), (19, 11, 1), (19, 17, 1), (19, 18, 2),
        # seg 21
        (20, 1, 1), (20, 2, 1), (20, 4, 1), (20, 7, 1), (20, 10, 1),
        (20, 11, 1), (20, 15, 1), (20, 18, 1),
        # seg 22
        (21, 3, 1), (21, 11, 1), (21, 12, 1), (21, 16, 1), (21, 18, 1),
    ]

    m_b = [
        # seg 1
        (0, 0, 1), (0, 1, 1), (0, 5, 1), (0, 6, 2), (0, 7, 1), (0, 9, 1),
        (0, 10, 1), (0, 12, 1), (0, 15, 1), (0, 19, 1),
        # seg 2
        (1, 0, 2), (1, 1, 1), (1, 2, 1), (1, 10, 2), (1, 19, 1), (1, 21, 1),
        # seg 3
        (2, 1, 1), (2, 4, 2), (2, 6, 1), (2, 7, 1), (2, 8, 1), (2, 9, 1),
        (2, 15, 1), (2, 16, 1), (2, 18, 1), (2, 21, 2),
        # seg 4
        (3, 2, 1), (3, 4, 1), (3, 5, 1), (3, 10, 1), (3, 13, 1), (3, 18, 1), (3, 19, 2),
        # seg 5
        (4, 1, 1), (4, 3, 1), (4, 8, 1), (4, 10, 1), (4, 14, 1), (4, 16, 1),
        # seg 6
        (5, 0, 1), (5, 5, 1), (5, 10, 1), (5, 13, 2),
        # seg 7
        (6, 5, 1),
        # seg 8
        (7, 0, 2), (7, 1, 1), (7, 5, 1), (7, 11, 1), (7, 17, 1), (7, 18, 2),
        # seg 9
        (8, 0, 1), (8, 5, 2), (8, 6, 2), (8, 7, 1), (8, 15, 1), (8, 18, 2),
        # seg 10
        (9, 0, 2), (9, 1, 1), (9, 10, 1), (9, 15, 1), (9, 16, 1),
        # seg 11
        (10, 0, 1), (10, 3, 1), (10, 4, 1), (10, 16, 1), (10, 18, 1),
        # seg 12
        (11, 0, 1), (11, 3, 2), (11, 6, 1), (11, 18, 1),
        # seg 13
        (12, 0, 2), (12, 16, 1), (12, 19, 1),
        # seg 14
        (13, 0, 1), (13, 10, 1), (13, 14, 1),
        # seg 15
        (14, 6, 2),
        # seg 16
        (15, 0, 1), (15, 1, 2), (15, 5, 3), (15, 11, 1), (15, 15, 2), (15, 18, 1),
        # seg 17
        (16, 0, 1), (16, 1, 1), (16, 4, 2), (16, 5, 1), (16, 10, 1), (16, 18, 1),
        # seg 18
        (17, 3, 1), (17, 6, 1), (17, 19, 1),
        # seg 19
        (18, 10, 1), (18, 13, 1), (18, 18, 1),
        # seg 20
        (19, 3, 1), (19, 4, 1), (19, 10, 1), (19, 15, 1),
        # seg 21
        (20, 0, 1), (20, 1, 1), (20, 5, 1), (20, 10, 1), (20, 19, 2),
        # seg 22
        (21, 5, 1), (21, 11, 1), (21, 15, 1),
    ]

    m_c = [
        # seg 1
        (0, 0, 1), (0, 2, 1), (0, 3, 2), (0, 16, 1), (0, 18, 1),
        # seg 2
        (1, 5, 1), (1, 8, 1), (1, 18, 2),
        # seg 3
        (2, 15, 1), (2, 18, 1),
        # seg 4
        (3, 0, 1),
        # seg 5
        (4, 2, 2), (4, 5, 1), (4, 6, 1), (4, 17, 1),
        # seg 6
        (5, 1, 1), (5, 8, 1), (5, 10, 1), (5, 15, 1), (5, 16, 1), (5, 19, 1),
        # seg 7
        (6, 0, 2), (6, 9, 1),
        # seg 8
        (7, 0, 1), (7, 9, 1), (7, 10, 1), (7, 11, 1), (7, 15, 1), (7, 16, 1), (7, 18, 1),
        # seg 9
        (8, 10, 1), (8, 11, 1), (8, 15, 1), (8, 16, 1), (8, 18, 2),
        # seg 10
        (9, 0, 1), (9, 1, 1), (9, 15, 1), (9, 16, 2),
        # seg 11
        (10, 0, 2), (10, 2, 1), (10, 3, 1), (10, 4, 1), (10, 14, 1),
        (10, 15, 1), (10, 18, 2), (10, 19, 1),
        # seg 12
        (11, 12, 1), (11, 14, 1), (11, 16, 1),
        # seg 13
        (12, 1, 1), (12, 7, 1),
        # seg 14
        (13, 12, 1),
        # seg 15
        (14, 5, 1), (14, 9, 1), (14, 15, 1),
        # seg 16
        (15, 5, 1), (15, 6, 1), (15, 10, 1), (15, 18, 1),
        # seg 17
        (16, 7, 1), (16, 11, 1), (16, 15, 1),
        # seg 18
        (17, 10, 1), (17, 11, 1),
        # seg 19
        (18, 10, 1),
        # seg 20
        (19, 14, 1),
        # seg 21
        (20, 17, 1), (20, 18, 1),
    ]
    return [_build_matrix(m_a), _build_matrix(m_b), _build_matrix(m_c)]


def _generate_manhattan_data(seed=42):
    rng = np.random.default_rng(seed)
    # Realistic relative lengths for 22 segments (mirroring classic genome layout proportions)
    seg_lens = np.array([
        249, 243, 198, 191, 181, 171, 159, 145, 138, 134, 135,
        133, 114, 107, 102, 90, 83, 80, 59, 64, 47, 51
    ], dtype=float)
    gap = 12.0
    starts = np.zeros(22)
    centers = np.zeros(22)
    cursor = 0.0
    for i, sl in enumerate(seg_lens):
        starts[i] = cursor
        centers[i] = cursor + sl * 0.5
        cursor += sl + gap

    total_len = cursor - gap

    def make_bg(n_per_unit=18, peak_configs=None):
        xs = []
        ys = []
        segs = []
        for i, sl in enumerate(seg_lens):
            n_pts = int(sl * n_per_unit)
            px = starts[i] + rng.uniform(0.0, sl, size=n_pts)
            # Null -log10(p) distribution capped visually like dense genome-wide Manhattan band
            py = -np.log10(rng.uniform(1e-6, 1.0, size=n_pts))
            # Compress rare null spikes gently below threshold except intentional small bumps
            mask_hi = py > 3.6
            py[mask_hi] = 3.6 + (py[mask_hi] - 3.6) * 0.45
            py = np.clip(py, 0.02, 6.2)
            # Add occasional tiny null background spikes up to ~5.0
            n_bump = int(rng.integers(1, 4))
            bump_x = starts[i] + rng.uniform(0.05 * sl, 0.95 * sl, size=n_bump)
            bump_y = rng.uniform(3.2, 4.9, size=n_bump)
            xs.append(np.concatenate([px, bump_x]))
            ys.append(np.concatenate([py, bump_y]))
            segs.append(np.full(n_pts + n_bump, i, dtype=int))
        x_all = np.concatenate(xs)
        y_all = np.concatenate(ys)
        s_all = np.concatenate(segs)

        if peak_configs:
            for seg_idx, rel_pos, y_vals in peak_configs:
                cx = starts[seg_idx] + rel_pos * seg_lens[seg_idx]
                px = cx + rng.normal(0.0, 2.5, size=len(y_vals))
                x_all = np.concatenate([x_all, px])
                y_all = np.concatenate([y_all, y_vals])
                s_all = np.concatenate([s_all, np.full(len(y_vals), seg_idx, dtype=int)])
        return x_all, y_all, s_all

    # Metric M1 (analogous to upper plot): local peak on segment 16 (index 15)
    m1_grey_peak = rng.uniform(3.5, 7.2, size=24)
    m1_x, m1_y, m1_s = make_bg(n_per_unit=16, peak_configs=[(15, 0.50, m1_grey_peak)])
    m1_cis_x = np.full(26, starts[15] + 0.50 * seg_lens[15]) + rng.normal(0.0, 1.8, size=26)
    m1_cis_y = np.concatenate([
        rng.uniform(7.5, 11.2, size=14),
        rng.uniform(11.3, 14.8, size=12),
    ])

    # Metric M2 (analogous to lower plot): tall local peak on segment 7 (index 6) + cross peak on segment 16 (index 15)
    m2_grey_peak_7 = rng.uniform(3.5, 7.2, size=28)
    m2_grey_peak_16 = rng.uniform(3.5, 7.2, size=20)
    m2_x, m2_y, m2_s = make_bg(
        n_per_unit=16,
        peak_configs=[(6, 0.72, m2_grey_peak_7), (15, 0.50, m2_grey_peak_16)],
    )
    m2_cis_x = np.full(52, starts[6] + 0.72 * seg_lens[6]) + rng.normal(0.0, 2.0, size=52)
    m2_cis_y = np.concatenate([
        rng.uniform(7.4, 13.5, size=20),
        rng.uniform(15.2, 22.0, size=8),
        rng.uniform(22.2, 32.2, size=24),
    ])
    m2_trans_x = np.full(6, starts[15] + 0.50 * seg_lens[15]) + rng.normal(0.0, 2.2, size=6)
    m2_trans_y = np.array([7.6, 7.9, 8.2, 8.4, 8.6, 8.8])

    return {
        "total_len": total_len,
        "centers": centers,
        "m1": (m1_x, m1_y, m1_s, m1_cis_x, m1_cis_y),
        "m2": (m2_x, m2_y, m2_s, m2_cis_x, m2_cis_y, m2_trans_x, m2_trans_y),
    }


def main():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(env_pal or env_custom or env_cmap)

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
    else:
        pal = []

    if recolor_mode:
        cmap_name = env_cmap if env_cmap else "viridis"
        base_cmap = plt.get_cmap(cmap_name)
        hm_cmap = ListedColormap([base_cmap(v) for v in np.linspace(0.08, 0.96, 5)])
        cb_cmap = LinearSegmentedColormap.from_list(
            "recolor_cb", [base_cmap(v) for v in np.linspace(0.08, 0.96, 256)]
        )
        col_thresh = pal[0] if len(pal) > 0 else base_cmap(0.85)
        col_cis = pal[1] if len(pal) > 1 else base_cmap(0.30)
        col_trans = pal[2] if len(pal) > 2 else base_cmap(0.75)
        col_grey_odd = pal[3] if len(pal) > 3 else "#7A869A"
        col_grey_even = pal[4] if len(pal) > 4 else "#B8C2CC"
    else:
        # Exact reference colors
        hm_colors = ["#FFFFFF", "#FFD0C0", "#FF9E81", "#FE6847", "#FE0000"]
        hm_cmap = ListedColormap(hm_colors)
        cb_colors = ["#FFFFFF", "#FFF4F0", "#FFC7B4", "#FF987B", "#FE6442", "#FC0702"]
        cb_cmap = LinearSegmentedColormap.from_list("ref_red", cb_colors, N=256)
        col_thresh = "#EF2B2D"
        col_cis = "#1F77B4"
        col_trans = "#2CA02C"
        col_grey_odd = "#9E9F9F"
        col_grey_even = "#CFCFD0"

    mats = _get_heatmap_data()
    cluster_titles = ["簇群 A", "簇群 B", "簇群 C"]
    seg_labels = [f"段{i}" for i in range(1, 23)]

    fig = plt.figure(figsize=(14.03, 10.0), facecolor="#FFFFFF")

    # Panel a: three 22x22 heatmaps
    hm_lefts = [0.064, 0.366, 0.668]
    hm_bottom = 0.568
    hm_w = 0.232
    hm_h = 0.394
    ticks = np.arange(22)

    for idx, (left, mat, title) in enumerate(zip(hm_lefts, mats, cluster_titles)):
        ax = fig.add_axes([left, hm_bottom, hm_w, hm_h])
        ax.imshow(
            mat,
            cmap=hm_cmap,
            vmin=-0.5,
            vmax=4.5,
            aspect="auto",
            interpolation="nearest",
        )
        ax.set_title(title, fontsize=12.5, pad=8, color="#111111")
        ax.set_xticks(ticks)
        ax.set_xticklabels(seg_labels, rotation=90, fontsize=8.0, color="#1A1A1A")
        ax.set_yticks(ticks)
        ax.set_yticklabels(seg_labels, fontsize=8.0, color="#1A1A1A")
        ax.set_xlabel("响应区段", fontsize=11.5, labelpad=6, color="#111111")
        ax.set_ylabel("触发区段", fontsize=11.5, labelpad=6, color="#111111")
        ax.tick_params(axis="both", length=0, pad=2.5)
        for sp in ax.spines.values():
            sp.set_visible(False)

    # Colorbar positioned right of heatmap 3 (matches reference vertical span and position)
    cb_ax = fig.add_axes([0.928, 0.695, 0.016, 0.102])
    sm = plt.cm.ScalarMappable(cmap=cb_cmap, norm=plt.Normalize(vmin=0, vmax=4))
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cb_ax, ticks=[0, 1, 2, 3, 4])
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=9.5, length=2.5, width=0.6, color="#666666", pad=3)
    cb.ax.set_yticklabels(["0", "1", "2", "3", "4"])
    fig.text(
        0.946, 0.816, "跨区段\n关联数",
        ha="center", va="bottom", fontsize=11.0, linespacing=1.22, color="#111111"
    )

    # Panel b: two stacked Manhattan plots (preserving native empty space on bottom-right)
    mdata = _generate_manhattan_data(seed=2025)
    total_len = mdata["total_len"]
    centers = mdata["centers"]
    odd_idx = np.arange(0, 22, 2)  # segments 1, 3, ..., 21

    mp_left = 0.056
    mp_w = 0.354
    mp_h = 0.172
    mp_bottoms = [0.258, 0.056]
    mp_titles = ["指标 M1", "指标 M2"]
    thresh_y = 7.3

    for row_idx, (bottom, title) in enumerate(zip(mp_bottoms, mp_titles)):
        ax = fig.add_axes([mp_left, bottom, mp_w, mp_h])
        if row_idx == 0:
            x, y, s, cis_x, cis_y = mdata["m1"]
            trans_x, trans_y = None, None
        else:
            x, y, s, cis_x, cis_y, trans_x, trans_y = mdata["m2"]

        odd_mask = (s % 2 == 0)
        even_mask = ~odd_mask
        ax.scatter(
            x[odd_mask], y[odd_mask],
            s=4.2, c=col_grey_odd, linewidths=0, alpha=0.9, rasterized=True, zorder=1
        )
        ax.scatter(
            x[even_mask], y[even_mask],
            s=4.2, c=col_grey_even, linewidths=0, alpha=0.9, rasterized=True, zorder=1
        )
        ax.axhline(
            thresh_y, color=col_thresh, linestyle=(0, (4.2, 2.6)), linewidth=1.7, zorder=2
        )
        ax.scatter(
            cis_x, cis_y,
            s=11.0, c=col_cis, linewidths=0, alpha=0.95, zorder=3
        )
        if trans_x is not None:
            ax.scatter(
                trans_x, trans_y,
                s=13.5, c=col_trans, linewidths=0, alpha=0.95, zorder=4
            )

        ax.set_xlim(-total_len * 0.008, total_len * 1.008)
        ax.set_ylim(-1.2, 36.0)
        ax.set_yticks([0, 5, 10, 15, 20, 25, 30])
        ax.set_yticklabels(["0", "5", "10", "15", "20", "25", "30"], fontsize=9.5, color="#1A1A1A")
        ax.set_ylabel(r"$-\log_{10}$(P 值)", fontsize=11.0, labelpad=4, color="#111111")
        ax.set_xticks(centers)
        if row_idx == 0:
            ax.set_xticklabels([])
            ax.tick_params(axis="x", length=0)
        else:
            ax.set_xticks(centers)
            labels_x = [str(i + 1) if i % 2 == 0 else "" for i in range(22)]
            ax.set_xticklabels(labels_x, fontsize=9.5, color="#1A1A1A")
            ax.set_xlabel("区段编号", fontsize=11.5, labelpad=6, color="#111111")
            ax.tick_params(axis="x", length=3.0, width=0.8, color="#333333", pad=3)

        ax.tick_params(axis="y", length=3.5, width=0.8, color="#333333", pad=3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["left"].set_color("#222222")
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["bottom"].set_color("#222222")

        ax.text(
            0.018, 1.015, title,
            transform=ax.transAxes, ha="left", va="bottom",
            fontsize=11.5, fontweight="normal", color="#111111"
        )

    # Legend between the two Manhattan plots on the right
    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col_cis, markersize=8.5, label="同区段"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col_trans, markersize=8.5, label="跨区段"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="center left",
        bbox_to_anchor=(0.422, 0.242),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.38,
        fontsize=11.0,
    )

    # Panel letters a, b (Nature Genetics bold lowercase)
    fig.text(0.008, 0.976, "a", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.008, 0.456, "b", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
