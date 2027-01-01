# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import Patch, Rectangle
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
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_bar3 = ["#D9D9D9", "#0072BD", "#D95319"]
    default_mod8 = [
        "#771A8A",
        "#4E7EAB",
        "#0A7D1E",
        "#9303BF",
        "#94AB72",
        "#AD741C",
        "#0462C4",
        "#FFC670",
    ]
    default_stack2 = ["#E8B119", "#00B6BC"]

    if has_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        bar3 = [pal[i % len(pal)] for i in range(3)]
        mod8 = [pal[i % len(pal)] for i in range(8)]
        stack2 = [pal[0], pal[min(2, len(pal) - 1)]]
        if cmap_name:
            div_cmap = plt.get_cmap(cmap_name)
        else:
            div_cmap = LinearSegmentedColormap.from_list(
                "pal_div", [pal[1 % len(pal)], "#F4F4F4", pal[0]]
            )
    else:
        bar3 = default_bar3
        mod8 = default_mod8
        stack2 = default_stack2
        if cmap_name:
            div_cmap = plt.get_cmap(cmap_name)
        else:
            div_cmap = LinearSegmentedColormap.from_list(
                "nhb_div",
                [
                    (0.00, "#0F59A1"),
                    (0.18, "#3B89C4"),
                    (0.35, "#92C5DE"),
                    (0.47, "#EDF1F5"),
                    (0.50, "#F3F3F3"),
                    (0.53, "#F5EAE4"),
                    (0.66, "#F1A27F"),
                    (0.84, "#CE5336"),
                    (1.00, "#8E111B"),
                ],
            )
    return bar3, mod8, stack2, div_cmap


def _build_synthetic_data():
    rng = np.random.default_rng(202607)

    # 8 desensitized modules totaling 116 nodes
    mod_names = [
        "模块一",
        "模块二",
        "模块三",
        "模块四",
        "模块五",
        "模块六",
        "模块七",
        "模块八",
    ]
    mod_sizes = [18, 14, 17, 13, 5, 13, 25, 11]
    n_nodes = sum(mod_sizes)
    bounds = np.cumsum([0] + mod_sizes)

    # Base symmetric correlation matrix with realistic soft block structure (panel a)
    z = rng.normal(0.0, 1.0, (n_nodes, 34))
    # Inject gentle shared module factors + sub-factors matching original visual texture
    for m_idx, (s, e) in enumerate(zip(bounds[:-1], bounds[1:])):
        mod_fac = rng.normal(0.0, 1.0, (1, 34))
        strength = [0.58, 0.45, 0.48, 0.46, 0.40, 0.44, 0.54, 0.50][m_idx]
        z[s:e] += strength * mod_fac
        if e - s >= 10:
            mid = (s + e) // 2
            sub_fac = rng.normal(0.0, 1.0, (1, 34))
            z[s:mid] += 0.34 * sub_fac
            z[mid:e] -= 0.12 * sub_fac
    # Broad cross-module positive/negative couplings for realistic tapestry texture
    cross_pairs = [
        (0, 2, 0.36), (0, 6, 0.28), (0, 7, 0.30), (2, 3, 0.32),
        (3, 7, 0.24), (5, 6, 0.34), (6, 7, 0.38), (1, 6, -0.26),
        (1, 2, 0.22), (0, 4, -0.20), (3, 6, -0.24), (2, 7, 0.22),
    ]
    for a, b, w in cross_pairs:
        fac = rng.normal(0.0, 1.0, (1, 34))
        z[bounds[a]:bounds[a + 1]] += abs(w) * fac
        z[bounds[b]:bounds[b + 1]] += np.sign(w) * abs(w) * fac

    # Compute correlation-like matrix scaled to [-1, 1] matching panel a contrast
    zn = z - z.mean(axis=1, keepdims=True)
    zn /= np.linalg.norm(zn, axis=1, keepdims=True) + 1e-12
    fc_wake = zn @ zn.T
    # Soften & add fine symmetric speckle noise matching original heatmap grain
    noise_w = rng.normal(0.0, 0.20, (n_nodes, n_nodes))
    noise_w = 0.5 * (noise_w + noise_w.T)
    fc_wake = np.clip(np.tanh(fc_wake * 1.12) + noise_w, -1.0, 1.0)
    np.fill_diagonal(fc_wake, 0.0)

    # Panel d exact bar counts: (stateA > stateB, stateA < stateB) for 116 nodes
    counts_by_mod = [
        # Module 1 (18)
        [(9, 2), (3, 1), (0, 2), (2, 0), (2, 2), (1, 0), (3, 1), (1, 2), (2, 3),
         (3, 0), (2, 1), (2, 0), (1, 1), (4, 1), (6, 0), (8, 2), (3, 2), (6, 2)],
        # Module 2 (14)
        [(0, 0), (1, 1), (0, 0), (0, 0), (0, 0), (0, 3), (0, 0), (2, 0), (1, 0),
         (1, 0), (4, 0), (0, 0), (0, 0), (0, 0)],
        # Module 3 (17)
        [(4, 2), (2, 1), (1, 1), (3, 3), (2, 1), (4, 0), (1, 0), (2, 0), (6, 3),
         (3, 2), (2, 1), (2, 2), (6, 0), (2, 0), (1, 0), (0, 1), (0, 1)],
        # Module 4 (13)
        [(0, 0), (0, 0), (4, 0), (3, 0), (8, 2), (9, 2), (8, 1), (5, 1), (1, 1),
         (1, 1), (9, 3), (6, 0), (2, 0)],
        # Module 5 (5)
        [(0, 0), (8, 0), (2, 0), (5, 1), (7, 0)],
        # Module 6 (13)
        [(2, 0), (0, 0), (0, 0), (1, 1), (1, 0), (0, 1), (1, 1), (0, 0), (1, 1),
         (6, 2), (3, 2), (2, 0), (1, 0)],
        # Module 7 (25)
        [(10, 2), (2, 0), (2, 0), (7, 3), (3, 0), (1, 1), (0, 0), (2, 0), (4, 0),
         (1, 0), (3, 2), (2, 2), (1, 0), (1, 0), (3, 1), (6, 1), (13, 3), (6, 1),
         (2, 0), (5, 2), (1, 0), (4, 0), (3, 1), (5, 1), (2, 1)],
        # Module 8 (11)
        [(1, 0), (2, 0), (5, 0), (11, 0), (2, 0), (13, 2), (2, 0), (9, 1), (9, 2),
         (11, 2), (0, 0)],
    ]
    pos_counts = np.array([c[0] for m in counts_by_mod for c in m], dtype=float)
    neg_counts = np.array([c[1] for m in counts_by_mod for c in m], dtype=float)

    # Build sparse symmetric difference matrix (panel c) matching density profile of panel d
    diff_mat = np.zeros((n_nodes, n_nodes), dtype=float)
    # Weight matrix so sparse significant edges cluster in modules 1, 3, 4, 7, 8
    node_weight = (pos_counts + neg_counts) + 0.2
    prob_mat = np.outer(node_weight, node_weight)
    # Boost intra-module blocks slightly for module 1, 4, 7, 8
    for mi in (0, 3, 6, 7):
        s, e = bounds[mi], bounds[mi + 1]
        prob_mat[s:e, s:e] *= 2.4
    prob_mat[bounds[3]:bounds[4], bounds[6]:bounds[7]] *= 1.8
    prob_mat[bounds[6]:bounds[7], bounds[3]:bounds[4]] *= 1.8
    prob_mat[bounds[7]:bounds[8], bounds[6]:bounds[7]] *= 2.0
    prob_mat[bounds[6]:bounds[7], bounds[7]:bounds[8]] *= 2.0
    prob_mat[bounds[0]:bounds[1], bounds[0]:bounds[1]] *= 2.5
    np.fill_diagonal(prob_mat, 0.0)
    # Sample ~340 symmetric edges
    iu, ju = np.triu_indices(n_nodes, k=1)
    p = prob_mat[iu, ju]
    p = p / p.sum()
    chosen = rng.choice(len(iu), size=265, replace=False, p=p)
    pos_ratio = pos_counts.sum() / (pos_counts.sum() + neg_counts.sum())
    for idx in chosen:
        i, j = iu[idx], ju[idx]
        sign = 1.0 if rng.random() < pos_ratio else -1.0
        mag = rng.uniform(0.11, 0.44)
        # Slightly stronger values inside module 1, 7, 8
        if (i < bounds[1] and j < bounds[1]) or (i >= bounds[6] and j >= bounds[6]):
            mag = rng.uniform(0.14, 0.48)
        diff_mat[i, j] = sign * mag
        diff_mat[j, i] = sign * mag

    # Panel a: sleep and predicted sleep derived from wake + realistic differences
    diff_bg = rng.normal(0.0, 0.24, (n_nodes, n_nodes))
    diff_bg = 0.5 * (diff_bg + diff_bg.T)
    fc_sleep = np.clip(0.55 * fc_wake - diff_mat + diff_bg, -1.0, 1.0)
    np.fill_diagonal(fc_sleep, 0.0)

    pred_noise = rng.normal(0.0, 0.14, (n_nodes, n_nodes))
    pred_noise = 0.5 * (pred_noise + pred_noise.T)
    fc_pred = np.clip(0.76 * fc_sleep + 0.14 * fc_wake + pred_noise, -1.0, 1.0)
    np.fill_diagonal(fc_pred, 0.0)

    # Panel d annotations for nodes >= 10 (spaced cleanly)
    label_specs = [
        (0, "节点01", 0.0),
        (15, "节点16", 0.0),
        (53, "节点54", -0.7),
        (54, "节点55", 0.0),
        (59, "节点60", 0.0),
        (80, "节点81", 0.0),
        (83, "节点84", 0.0),
        (96, "节点97", 0.0),
        (108, "节点109", 0.0),
        (110, "节点111", 0.0),
        (112, "节点113", -0.4),
        (113, "节点114", 0.15),
        (114, "节点115", 0.7),
    ]
    return (
        mod_names,
        mod_sizes,
        bounds,
        fc_wake,
        fc_sleep,
        fc_pred,
        diff_mat,
        pos_counts,
        neg_counts,
        label_specs,
    )


def main():
    bar3, mod8, stack2, div_cmap = _resolve_colors()
    (
        mod_names,
        mod_sizes,
        bounds,
        fc_wake,
        fc_sleep,
        fc_pred,
        diff_mat,
        pos_counts,
        neg_counts,
        label_specs,
    ) = _build_synthetic_data()
    n_nodes = sum(mod_sizes)

    # Target exact AR = 1824 / 2221 = 0.8213
    fig = plt.figure(figsize=(10.0, 12.18), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchors to keep bbox_inches="tight" AR locked
    fig.text(0.002, 0.002, ".", color="#FFFFFF", alpha=0.01, fontsize=1)
    fig.text(0.998, 0.998, ".", color="#FFFFFF", alpha=0.01, fontsize=1)

    # =========================================================================
    # Panel a: Three FC matrices
    # =========================================================================
    fig.text(0.012, 0.990, "a", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.036, 0.988, "典型样本的功能关联矩阵", fontsize=12.0, va="top", ha="left", color="#111111")

    a_specs = [
        ([0.060, 0.746, 0.236, 0.194], fc_wake, "状态A"),
        ([0.344, 0.746, 0.236, 0.194], fc_sleep, "状态B"),
        ([0.628, 0.746, 0.236, 0.194], fc_pred, "由状态A预测的状态B"),
    ]
    norm_a = TwoSlopeNorm(vmin=-1.0, vcenter=0.0, vmax=1.0)
    tick_pos_a = [20, 40, 60, 80, 100]
    im_a = None
    for rect, mat, title in a_specs:
        ax = fig.add_axes(rect)
        im_a = ax.imshow(
            mat,
            cmap=div_cmap,
            norm=norm_a,
            aspect="equal",
            interpolation="nearest",
        )
        ax.set_title(title, fontsize=10.2, pad=5, color="#111111")
        ax.set_xticks(tick_pos_a)
        ax.set_yticks(tick_pos_a)
        ax.set_xticklabels([])
        ax.set_yticklabels([])
        ax.tick_params(axis="both", direction="in", length=2.8, width=0.7, color="#333333")
        for sp in ax.spines.values():
            sp.set_linewidth(0.75)
            sp.set_color("#333333")

    cax_a = fig.add_axes([0.892, 0.746, 0.019, 0.194])
    cbar_a = fig.colorbar(im_a, cax=cax_a)
    cbar_a.set_ticks([1.0, 0.8, 0.6, 0.4, 0.2, 0.0, -0.2, -0.4, -0.6, -0.8, -1.0])
    cbar_a.set_ticklabels(["1.0", "0.8", "0.6", "0.4", "0.2", "0", "-0.2", "-0.4", "-0.6", "-0.8", "-1.0"])
    cbar_a.ax.tick_params(labelsize=8.2, length=2.5, width=0.65, color="#333333", pad=3)
    cbar_a.outline.set_linewidth(0.7)
    cbar_a.outline.set_edgecolor("#333333")
    cbar_a.set_label("关联强度", fontsize=9.2, rotation=270, labelpad=13, color="#111111")

    # =========================================================================
    # Panel b: Similarity and MAD horizontal bar chart
    # =========================================================================
    fig.text(0.012, 0.722, "b", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.036, 0.720, "关联矩阵相似度与差异", fontsize=12.0, va="top", ha="left", color="#111111")

    ax_b = fig.add_axes([0.095, 0.376, 0.256, 0.312])
    # Y positions: top group = 相似度, bottom group = 平均绝对差
    y_sim = [4.0, 3.2, 2.4]
    y_mad = [1.2, 0.4, -0.4]
    vals_sim = [0.31, 0.44, 0.77]
    err_sim = [0.008, 0.009, 0.006]
    vals_mad = [0.31, 0.26, 0.18]
    err_mad = [0.008, 0.007, 0.006]
    labels_b = ["状态B 对比 状态A", "基线校准法", "增强映射法"]

    bh = 0.62
    for i in range(3):
        ax_b.barh(
            y_sim[i],
            vals_sim[i],
            height=bh,
            color=bar3[i],
            edgecolor="#222222",
            linewidth=0.7,
            xerr=err_sim[i],
            error_kw=dict(ecolor="#222222", elinewidth=0.8, capsize=2.0, capthick=0.7),
            label=labels_b[i],
            zorder=3,
        )
        ax_b.text(
            vals_sim[i] + 0.035,
            y_sim[i],
            f"{vals_sim[i]:.2f}",
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color="#111111",
        )
        ax_b.barh(
            y_mad[i],
            vals_mad[i],
            height=bh,
            color=bar3[i],
            edgecolor="#222222",
            linewidth=0.7,
            xerr=err_mad[i],
            error_kw=dict(ecolor="#222222", elinewidth=0.8, capsize=2.0, capthick=0.7),
            zorder=3,
        )
        ax_b.text(
            vals_mad[i] + 0.035,
            y_mad[i],
            f"{vals_mad[i]:.2f}",
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color="#111111",
        )

    ax_b.set_xlim(0.0, 1.0)
    ax_b.set_ylim(-1.05, 5.15)
    ax_b.set_yticks([3.2, 0.4])
    ax_b.set_yticklabels(["相似度", "平均绝对差"], fontsize=9.8, color="#111111")
    ax_b.set_xticks([0.0, 0.5, 1.0])
    ax_b.set_xticklabels(["0", "0.5", "1"], fontsize=9.0, color="#111111")
    ax_b.tick_params(axis="y", length=0, pad=6)
    ax_b.tick_params(axis="x", direction="in", length=3.2, width=0.75, color="#333333", pad=4)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.8)
    ax_b.spines["bottom"].set_linewidth(0.8)
    ax_b.spines["left"].set_color("#333333")
    ax_b.spines["bottom"].set_color("#333333")

    leg_b = ax_b.legend(
        loc="upper right",
        bbox_to_anchor=(1.03, 1.00),
        frameon=False,
        fontsize=8.2,
        handlelength=1.0,
        handleheight=0.9,
        labelspacing=0.45,
        borderpad=0.2,
    )
    for t in leg_b.get_texts():
        t.set_color("#111111")

    # =========================================================================
    # Panel c: Difference matrix with module strips & dividers
    # =========================================================================
    fig.text(0.402, 0.722, "c", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.425, 0.720, "状态A与状态B间的关联差异", fontsize=12.0, va="top", ha="left", color="#111111")

    c_left = 0.500
    c_bot = 0.355
    c_h = 0.338
    c_w = c_h / (10.0 / 12.18)  # strictly square in physical inches

    # Left vertical module color strip
    ax_cs = fig.add_axes([c_left - 0.023, c_bot, 0.019, c_h])
    ax_cs.set_xlim(0, 1)
    ax_cs.set_ylim(n_nodes, 0)
    for m_idx, (s, e) in enumerate(zip(bounds[:-1], bounds[1:])):
        ax_cs.add_patch(
            Rectangle((0, s), 1.0, e - s, facecolor=mod8[m_idx], edgecolor="#FFFFFF", linewidth=0.8)
        )
    ax_cs.set_xticks([])
    centers = [0.5 * (s + e) for s, e in zip(bounds[:-1], bounds[1:])]
    ax_cs.set_yticks(centers)
    ax_cs.set_yticklabels(mod_names, fontsize=8.8, color="#111111")
    ax_cs.tick_params(axis="y", length=0, pad=5)
    for sp in ax_cs.spines.values():
        sp.set_visible(False)

    ax_c = fig.add_axes([c_left, c_bot, c_w, c_h])
    norm_c = TwoSlopeNorm(vmin=-0.5, vcenter=0.0, vmax=0.5)
    # Show near-zero entries as very clean pale gray background matching original
    im_c = ax_c.imshow(
        diff_mat,
        cmap=div_cmap,
        norm=norm_c,
        aspect="equal",
        interpolation="nearest",
        extent=(0, n_nodes, n_nodes, 0),
    )
    ax_c.set_title("状态A - 状态B", fontsize=10.5, pad=6, color="#111111")

    for b_pos in bounds[1:-1]:
        ax_c.axhline(b_pos, color="#666666", linewidth=0.85, zorder=4)
        ax_c.axvline(b_pos, color="#666666", linewidth=0.85, zorder=4)

    ax_c.set_xticks(centers)
    ax_c.set_xticklabels(mod_names, rotation=90, fontsize=8.6, color="#111111", va="top", ha="center")
    ax_c.set_yticks([])
    ax_c.tick_params(axis="x", length=0, pad=4)
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.75)
        sp.set_color("#333333")

    cax_c = fig.add_axes([c_left + c_w + 0.015, c_bot, 0.017, c_h])
    cbar_c = fig.colorbar(im_c, cax=cax_c)
    cbar_c.set_ticks([0.5, 0.4, 0.3, 0.2, 0.1, 0.0, -0.1, -0.2, -0.3, -0.4, -0.5])
    cbar_c.set_ticklabels(["0.5", "0.4", "0.3", "0.2", "0.1", "0", "-0.1", "-0.2", "-0.3", "-0.4", "-0.5"])
    cbar_c.ax.tick_params(labelsize=8.2, length=2.5, width=0.65, color="#333333", pad=3)
    cbar_c.outline.set_linewidth(0.7)
    cbar_c.outline.set_edgecolor("#333333")
    cbar_c.set_label("关联差异", fontsize=9.2, rotation=270, labelpad=13, color="#111111")

    # =========================================================================
    # Panel d: Number of affected FCs stacked bar chart
    # =========================================================================
    fig.text(0.012, 0.278, "d", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.036, 0.276, "受影响关联数量", fontsize=12.0, va="top", ha="left", color="#111111")

    d_left = 0.056
    d_bot = 0.048
    d_w = 0.788
    d_h = 0.205

    ax_d = fig.add_axes([d_left, d_bot, d_w, d_h])
    x = np.arange(n_nodes)
    ax_d.bar(
        x,
        pos_counts,
        width=0.88,
        color=stack2[0],
        edgecolor="#222222",
        linewidth=0.45,
        label="状态A > 状态B",
        zorder=3,
    )
    ax_d.bar(
        x,
        neg_counts,
        bottom=pos_counts,
        width=0.88,
        color=stack2[1],
        edgecolor="#222222",
        linewidth=0.45,
        label="状态A < 状态B",
        zorder=3,
    )

    ax_d.axhline(10, color="#444444", linestyle="--", linewidth=1.0, zorder=2)
    for b_pos in bounds[1:-1]:
        ax_d.axvline(b_pos - 0.5, color="#666666", linestyle="--", linewidth=0.85, zorder=2)

    totals = pos_counts + neg_counts
    for idx, lbl, dx in label_specs:
        ax_d.text(
            idx + dx,
            totals[idx] + 0.45,
            lbl,
            rotation=90,
            fontsize=6.8,
            color="#111111",
            ha="center",
            va="bottom",
            zorder=5,
        )

    ax_d.set_xlim(-0.8, n_nodes - 0.2)
    ax_d.set_ylim(0, 20)
    ax_d.set_yticks([0, 5, 10, 15, 20])
    ax_d.set_yticklabels(["0", "5", "10", "15", "20"], fontsize=9.0, color="#111111")
    ax_d.set_xticks([])
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.8)
    ax_d.spines["bottom"].set_linewidth(0.8)
    ax_d.spines["left"].set_color("#333333")
    ax_d.spines["bottom"].set_color("#333333")
    ax_d.tick_params(axis="y", direction="in", length=3.2, width=0.75, color="#333333", pad=4)

    # Legend on the right side of panel d
    handles_d = [
        Patch(facecolor=stack2[0], edgecolor="#222222", linewidth=0.5, label="状态A > 状态B"),
        Patch(facecolor=stack2[1], edgecolor="#222222", linewidth=0.5, label="状态A < 状态B"),
    ]
    leg_d = ax_d.legend(
        handles=handles_d,
        loc="center left",
        bbox_to_anchor=(1.015, 0.28),
        frameon=False,
        fontsize=8.6,
        handlelength=1.1,
        handleheight=1.0,
        labelspacing=0.6,
    )
    for t in leg_d.get_texts():
        t.set_color("#111111")

    # Bottom module color bar strip aligned cleanly under panel d
    ax_ds = fig.add_axes([d_left, 0.019, d_w, 0.021])
    ax_ds.set_xlim(-0.8, n_nodes - 0.2)
    ax_ds.set_ylim(0, 1)
    for m_idx, (s, e) in enumerate(zip(bounds[:-1], bounds[1:])):
        ax_ds.add_patch(
            Rectangle((s - 0.5, 0), e - s, 1.0, facecolor=mod8[m_idx], edgecolor="#FFFFFF", linewidth=1.1)
        )
    ax_ds.set_xticks([])
    ax_ds.set_yticks([])
    for sp in ax_ds.spines.values():
        sp.set_visible(False)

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
