# -*- coding: utf-8 -*-
"""
Replication of Nature Machine Intelligence Fig. 2 (tid: d00964)
多靶点山脊密度分布与箱线图 — 全中文去域化纯 Matplotlib 1:1 复刻
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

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


def _blend_with_white(color_hex: str, amount: float) -> str:
    r, g, b = mcolors.to_rgb(color_hex)
    r = r + (1.0 - r) * amount
    g = g + (1.0 - g) * amount
    b = b + (1.0 - b) * amount
    return mcolors.to_hex((r, g, b))


def _darken(color_hex: str, factor: float = 0.72) -> str:
    r, g, b = mcolors.to_rgb(color_hex)
    return mcolors.to_hex((r * factor, g * factor, b * factor))


def _resolve_colors():
    """Return color dict honoring NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or custom_env)
    if recolor:
        pal = get_palette("auto")
        c_id_kde = pal[0]
        c_ood_kde = pal[1] if len(pal) > 1 else pal[0]
        c_id_box = _blend_with_white(c_id_kde, 0.15)
        c_ood_box = _blend_with_white(c_ood_kde, 0.15)
        c_id_pt = c_id_kde
        c_ood_pt = c_ood_kde
        c_id_err = c_id_kde
        c_ood_err = c_ood_kde
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        c_id_kde = mcolors.to_hex(cm(0.22))
        c_ood_kde = mcolors.to_hex(cm(0.78))
        c_id_box = _blend_with_white(c_id_kde, 0.15)
        c_ood_box = _blend_with_white(c_ood_kde, 0.15)
        c_id_pt = c_id_kde
        c_ood_pt = c_ood_kde
        c_id_err = c_id_kde
        c_ood_err = c_ood_kde
    else:
        # Original Nature Machine Intelligence Fig. 2 exact slate-grey & warm amber palette
        c_id_box = "#90969B"
        c_ood_box = "#DFBE78"
        c_id_kde = "#6E8290"
        c_ood_kde = "#E6B95F"
        c_id_pt = "#7D858B"
        c_ood_pt = "#DEB867"
        c_id_err = "#8D98A1"
        c_ood_err = "#ECCB83"

    cmap_g = plt.get_cmap(cmap_env) if cmap_env else None
    return {
        "id_box": c_id_box,
        "ood_box": c_ood_box,
        "id_kde": c_id_kde,
        "ood_kde": c_ood_kde,
        "id_pt": c_id_pt,
        "ood_pt": c_ood_pt,
        "id_err": c_id_err,
        "ood_err": c_ood_err,
        "id_edge": _darken(c_id_box, 0.42),
        "ood_edge": _darken(c_ood_box, 0.45),
        "cmap_g": cmap_g,
        "recolor": recolor or bool(cmap_env),
    }


def _clean_axes(ax, hide_left=False):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.85)
    if hide_left:
        ax.spines["left"].set_visible(False)
    else:
        ax.spines["left"].set_color("#222222")
        ax.spines["left"].set_linewidth(0.85)
    ax.tick_params(axis="both", colors="#1A1A1A", width=0.85, length=3.2, labelsize=8.5)


def _draw_sig_bracket(ax, x1, x2, y, h, label, fontsize=8.0, lw=0.95):
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], color="#1A1A1A", lw=lw, clip_on=False)
    if label == "*":
        ax.text(
            (x1 + x2) / 2.0, y + h - 0.002 * (ax.get_ylim()[1] - ax.get_ylim()[0]),
            label, ha="center", va="bottom", fontsize=11.5, fontweight="bold", color="#111111", clip_on=False
        )
    else:
        ax.text(
            (x1 + x2) / 2.0, y + h + 0.008 * (ax.get_ylim()[1] - ax.get_ylim()[0]),
            label, ha="center", va="bottom", fontsize=fontsize, color="#111111", clip_on=False
        )


def _plot_box_with_points(ax, data_list, positions, colors_box, colors_pt, width=0.40,
                          rng=None, jitter=0.028, pt_size=14, alpha_box=0.72, alpha_pt=0.72):
    bp = ax.boxplot(
        data_list,
        positions=positions,
        widths=width,
        patch_artist=True,
        showfliers=False,
        whis=1.5,
        medianprops=dict(color="#1A1A1A", linewidth=1.35),
        boxprops=dict(edgecolor="#1E1E1E", linewidth=1.0),
        whiskerprops=dict(color="#1E1E1E", linewidth=0.95),
        capprops=dict(color="#1E1E1E", linewidth=0.95),
        zorder=3,
    )
    for patch, fc in zip(bp["boxes"], colors_box):
        patch.set_facecolor(fc)
        patch.set_alpha(alpha_box)

    if rng is None:
        rng = np.random.default_rng(0)
    for vals, pos, pc in zip(data_list, positions, colors_pt):
        # Slight vertical-line jitter matching the tight strip inside each box
        xj = pos + rng.normal(0.0, jitter, size=len(vals))
        xj = np.clip(xj, pos - width * 0.32, pos + width * 0.32)
        ax.scatter(
            xj, vals, s=pt_size, facecolor=pc, edgecolor="#252525",
            linewidth=0.55, alpha=alpha_pt, zorder=4
        )


def _generate_data():
    rng = np.random.default_rng(42)

    # Panel a: Scaffold / structural similarity to training set (n=33 per split)
    a_tr = np.clip(np.concatenate([rng.normal(0.47, 0.085, 30), [0.60, 0.62, 0.72]]), 0.28, 0.75)
    a_id = np.clip(np.concatenate([rng.normal(0.47, 0.088, 30), [0.59, 0.61, 0.72]]), 0.27, 0.74)
    a_ood = np.clip(np.concatenate([rng.normal(0.34, 0.068, 30), [0.13, 0.19, 0.43]]), 0.12, 0.45)

    # Panel b: Core feature overlap to training set
    b_tr = np.clip(np.concatenate([rng.normal(0.286, 0.029, 32), [0.517]]), 0.23, 0.53)
    b_id = np.clip(np.concatenate([rng.normal(0.284, 0.032, 32), [0.512]]), 0.22, 0.52)
    b_ood = np.clip(np.concatenate([rng.normal(0.254, 0.044, 33)]), 0.18, 0.36)

    # Panel c: Key pattern similarity to training set
    c_tr = np.clip(np.concatenate([rng.normal(0.348, 0.055, 29), [0.19, 0.205, 0.545, 0.588]]), 0.17, 0.60)
    c_id = np.clip(np.concatenate([rng.normal(0.345, 0.057, 29), [0.18, 0.20, 0.548, 0.592]]), 0.16, 0.60)
    c_ood = np.clip(np.concatenate([rng.normal(0.305, 0.048, 30), [0.165, 0.445, 0.528]]), 0.15, 0.55)

    # Panel d: Balanced accuracy across 5 model/feature setups (ID, OOD pairs)
    d_specs = [
        ((0.79, 0.075, 0.60, 0.935), (0.60, 0.088, 0.46, 0.835)),  # 特征A + 随机森林
        ((0.805, 0.074, 0.62, 0.94), (0.605, 0.092, 0.45, 0.885)),  # 特征B + 随机森林
        ((0.815, 0.068, 0.66, 0.945), (0.635, 0.088, 0.46, 0.875)),  # 特征B + 多层感知
        ((0.775, 0.066, 0.65, 0.92), (0.60, 0.094, 0.46, 0.84)),   # 序列编码+联合(无重构头)
        ((0.785, 0.064, 0.66, 0.93), (0.605, 0.092, 0.46, 0.885)),  # 序列编码 + 联合模型
    ]
    d_id, d_ood = [], []
    for (m1, s1, lo1, hi1), (m2, s2, lo2, hi2) in d_specs:
        v1 = np.clip(rng.normal(m1, s1, 31), lo1, hi1)
        v1 = np.concatenate([v1, [0.50, rng.uniform(0.55, 0.59)]])
        v2 = np.clip(rng.normal(m2, s2, 33), lo2, hi2)
        d_id.append(v1)
        d_ood.append(v2)

    # Panel e: Overall uncertainty/metric U(x) violin distributions
    e_id = np.concatenate([
        rng.normal(0.67, 0.24, 900),
        rng.normal(0.42, 0.26, 300),
        rng.normal(0.05, 0.24, 85),
        rng.normal(1.12, 0.16, 120),
    ])
    e_id = np.clip(e_id, -0.58, 1.52)

    e_ood = np.concatenate([
        rng.normal(0.86, 0.20, 950),
        rng.normal(0.68, 0.21, 240),
        rng.normal(1.10, 0.15, 160),
        rng.normal(0.18, 0.24, 55),
    ])
    e_ood = np.clip(e_ood, -0.45, 1.48)

    # Panel f: 33 stacked task/channel ridgeline distributions (organic variation like original)
    n_tasks = 33
    f_labels = [f"任务 {i:02d}" for i in range(1, n_tasks + 1)]
    f_id_samples = []
    f_ood_samples = []
    for i in range(n_tasks):
        t = i / (n_tasks - 1)
        # Mild overall rightward drift from top to bottom with strong per-task variation
        base_id = rng.uniform(0.18, 0.78) + 0.22 * t
        sep = 0.08 + 0.36 * (t ** 1.35) + rng.uniform(-0.08, 0.14)
        if i in (0, 2, 16, 21, 27):
            # Wide left-tailed / multi-modal profiles like top & mid rows of original
            id_s = np.concatenate([
                rng.normal(base_id - 0.10, 0.14, 180),
                rng.normal(base_id - 0.65, 0.22, 150),
                rng.normal(base_id - 1.15, 0.24, 70),
            ])
            ood_s = np.concatenate([
                rng.normal(base_id + sep + 0.08, 0.17, 250),
                rng.normal(base_id + sep - 0.22, 0.16, 110),
            ])
        elif i in (30, 31, 32):
            # Strongly separated bottom rows (analogous to bottom 3 rows in original)
            id_mu = 0.66 + (32 - i) * 0.05
            ood_mu = 1.36 - (32 - i) * 0.14
            id_s = np.concatenate([
                rng.normal(id_mu, 0.14, 290),
                rng.normal(id_mu - 0.32, 0.18, 70),
            ])
            ood_s = np.concatenate([
                rng.normal(ood_mu, 0.14, 260),
                rng.normal(ood_mu + 0.35, 0.15, 90),
            ])
        elif i % 4 == 1:
            # Sharp, tall, narrow paired peaks
            id_s = np.concatenate([
                rng.normal(base_id + 0.15, 0.11, 290),
                rng.normal(base_id - 0.25, 0.18, 80),
            ])
            ood_s = np.concatenate([
                rng.normal(base_id + 0.15 + sep * 0.85, 0.11, 300),
                rng.normal(base_id + 0.15 + sep * 0.85 + 0.26, 0.14, 65),
            ])
        else:
            id_sig = rng.uniform(0.11, 0.19)
            ood_sig = rng.uniform(0.11, 0.17)
            id_s = np.concatenate([
                rng.normal(base_id, id_sig, 270),
                rng.normal(base_id - rng.uniform(0.28, 0.62), rng.uniform(0.16, 0.24), rng.integers(60, 120)),
            ])
            ood_s = np.concatenate([
                rng.normal(base_id + sep, ood_sig, 290),
                rng.normal(base_id + sep + rng.uniform(-0.22, 0.32), rng.uniform(0.12, 0.20), rng.integers(55, 110)),
            ])
        f_id_samples.append(np.clip(id_s, -1.68, 2.08))
        f_ood_samples.append(np.clip(ood_s, -1.65, 2.15))

    # Panel g: 2D KDE samples (U(x) vs core feature overlap)
    g_id_x = np.concatenate([rng.normal(0.54, 0.16, 700), rng.normal(0.68, 0.15, 250), rng.normal(0.35, 0.14, 150)])
    g_id_y = np.concatenate([rng.normal(0.275, 0.045, 700), rng.normal(0.24, 0.040, 250), rng.normal(0.31, 0.042, 150)])
    g_id_y += -0.09 * (g_id_x - 0.54)

    g_ood_x = np.concatenate([rng.normal(0.79, 0.15, 750), rng.normal(0.68, 0.14, 220), rng.normal(0.95, 0.12, 130)])
    g_ood_y = np.concatenate([rng.normal(0.225, 0.036, 750), rng.normal(0.26, 0.036, 220), rng.normal(0.19, 0.035, 130)])
    g_ood_y += -0.08 * (g_ood_x - 0.79)

    # Panel h: Binned line plot (8 bins)
    h_bins = np.arange(1, 9)
    h_id_m = np.array([0.332, 0.315, 0.301, 0.289, 0.275, 0.273, 0.261, 0.259])
    h_id_e = np.array([0.012, 0.011, 0.010, 0.010, 0.009, 0.012, 0.014, 0.016])
    h_ood_m = np.array([0.298, 0.281, 0.282, 0.271, 0.257, 0.252, 0.251, 0.253])
    h_ood_e = np.array([0.013, 0.012, 0.011, 0.010, 0.009, 0.010, 0.011, 0.012])

    return {
        "a": [a_tr, a_id, a_ood],
        "b": [b_tr, b_id, b_ood],
        "c": [c_tr, c_id, c_ood],
        "d_id": d_id,
        "d_ood": d_ood,
        "e": [e_id, e_ood],
        "f_labels": f_labels,
        "f_id": f_id_samples,
        "f_ood": f_ood_samples,
        "g_id": (np.clip(g_id_x, -0.02, 1.25), np.clip(g_id_y, 0.09, 0.41)),
        "g_ood": (np.clip(g_ood_x, 0.12, 1.28), np.clip(g_ood_y, 0.09, 0.38)),
        "h": (h_bins, h_id_m, h_id_e, h_ood_m, h_ood_e),
    }


def _build_figure():
    C = _resolve_colors()
    D = _generate_data()
    rng = np.random.default_rng(123)

    # Target AR = 2161 / 1665 = 1.2979
    fig = plt.figure(figsize=(12.98, 10.0), facecolor="#FFFFFF")

    # Invisible full-canvas corners to lock aspect ratio under bbox_inches="tight"
    fig.text(0.001, 0.001, " ", fontsize=1, color="#FFFFFF")
    fig.text(0.999, 0.999, " ", fontsize=1, color="#FFFFFF")

    split_labels_3 = ["训练$_{\\mathrm{ID}}$", "测试$_{\\mathrm{ID}}$", "测试$_{\\mathrm{OOD}}$"]
    split_labels_2 = ["测试$_{\\mathrm{ID}}$", "测试$_{\\mathrm{OOD}}$"]

    # ------------------------------------------------------------------
    # Panels a, b, c: Top-row similarity / overlap boxplots
    # ------------------------------------------------------------------
    top_specs = [
        ("a", [0.068, 0.728, 0.098, 0.222], D["a"], "结构相似度\n(相对训练集)", (0.10, 0.77), [0.2, 0.4, 0.6], 0.732, 0.015),
        ("b", [0.258, 0.728, 0.098, 0.222], D["b"], "核心特征重合度\n(相对训练集)", (0.16, 0.555), [0.2, 0.3, 0.4, 0.5], 0.532, 0.010),
        ("c", [0.448, 0.728, 0.098, 0.222], D["c"], "关键模式相似度\n(相对训练集)", (0.13, 0.635), [0.2, 0.3, 0.4, 0.5, 0.6], 0.610, 0.012),
    ]
    for letter, rect, data, ylabel, ylim, yticks, by, bh in top_specs:
        ax = fig.add_axes(rect)
        _clean_axes(ax)
        _plot_box_with_points(
            ax, data, [1, 2, 3],
            [C["id_box"], C["id_box"], C["ood_box"]],
            [C["id_pt"], C["id_pt"], C["ood_pt"]],
            width=0.38, rng=rng, jitter=0.025, pt_size=13, alpha_box=0.72, alpha_pt=0.68
        )
        ax.set_xlim(0.45, 3.55)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_xticks([1, 2, 3])
        ax.set_xticklabels(split_labels_3, rotation=32, ha="right", rotation_mode="anchor", fontsize=8.3)
        ax.set_xlabel("数据划分", fontsize=9.2, labelpad=4)
        ax.set_ylabel(ylabel, fontsize=9.2, labelpad=5)
        _draw_sig_bracket(ax, 1.0, 1.96, by, bh, "不显著", fontsize=7.6)
        _draw_sig_bracket(ax, 2.04, 3.0, by, bh, "*")
        fig.text(rect[0] - 0.056, rect[1] + rect[3] + 0.024, letter, fontsize=14.0, fontweight="bold", ha="left", va="bottom", color="#111111")

    # ------------------------------------------------------------------
    # Panel d: Balanced accuracy across 5 methods
    # ------------------------------------------------------------------
    rect_d = [0.068, 0.398, 0.288, 0.228]
    ax_d = fig.add_axes(rect_d)
    _clean_axes(ax_d)
    group_centers = np.array([1.0, 2.15, 3.30, 4.60, 5.75])
    offset = 0.22
    all_data, all_pos, all_cbox, all_cpt = [], [], [], []
    for g_idx, gc in enumerate(group_centers):
        all_data.append(D["d_id"][g_idx])
        all_pos.append(gc - offset)
        all_cbox.append(C["id_box"])
        all_cpt.append(C["id_pt"])

        all_data.append(D["d_ood"][g_idx])
        all_pos.append(gc + offset)
        all_cbox.append(C["ood_box"])
        all_cpt.append(C["ood_pt"])

    _plot_box_with_points(
        ax_d, all_data, all_pos, all_cbox, all_cpt,
        width=0.25, rng=rng, jitter=0.020, pt_size=12, alpha_box=0.72, alpha_pt=0.68
    )
    ax_d.axvline(3.95, color="#B2B2B2", linestyle="--", linewidth=1.0, zorder=1)
    ax_d.set_xlim(0.45, 6.32)
    ax_d.set_ylim(0.42, 0.975)
    ax_d.set_yticks([0.5, 0.6, 0.7, 0.8, 0.9])
    ax_d.set_xticks(group_centers)
    ax_d.set_xticklabels(
        [
            "特征A\n+ 随机森林",
            "特征B\n+ 随机森林",
            "特征B\n+ 多层感知",
            "序列编码+联合\n(无重构头)",
            "序列编码\n+ 联合模型",
        ],
        fontsize=7.8,
        linespacing=1.18,
    )
    ax_d.set_ylabel("均衡准确率", fontsize=9.2, labelpad=6)
    for gc in group_centers:
        _draw_sig_bracket(ax_d, gc - offset, gc + offset, 0.952, 0.012, "*")
    fig.text(rect_d[0] - 0.056, rect_d[1] + rect_d[3] + 0.026, "d", fontsize=14.0, fontweight="bold", ha="left", va="bottom", color="#111111")

    # ------------------------------------------------------------------
    # Panel e: Violin plot of U(x)
    # ------------------------------------------------------------------
    rect_e = [0.458, 0.398, 0.098, 0.228]
    ax_e = fig.add_axes(rect_e)
    _clean_axes(ax_e)
    parts = ax_e.violinplot(D["e"], positions=[1, 2], widths=0.78, showmeans=False, showmedians=False, showextrema=False)
    for body, fc in zip(parts["bodies"], [C["id_kde"], C["ood_kde"]]):
        body.set_facecolor(fc)
        body.set_edgecolor("none")
        body.set_alpha(0.88)
        body.set_zorder(2)

    # Inner sleek box & whisker lines
    for pos, vals in zip([1, 2], D["e"]):
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        w_lo = max(vals.min(), q1 - 1.5 * iqr)
        w_hi = min(vals.max(), q3 + 1.5 * iqr)
        ax_e.plot([pos, pos], [w_lo, q1], color="#1A1A1A", lw=1.35, zorder=3)
        ax_e.plot([pos, pos], [q3, w_hi], color="#1A1A1A", lw=1.35, zorder=3)
        rect_box = plt.Rectangle((pos - 0.13, q1), 0.26, q3 - q1, facecolor="none", edgecolor="#1A1A1A", linewidth=1.1, zorder=4)
        ax_e.add_patch(rect_box)
        ax_e.plot([pos - 0.13, pos + 0.13], [med, med], color="#1A1A1A", lw=1.5, zorder=5)

    ax_e.set_xlim(0.35, 2.65)
    ax_e.set_ylim(-0.68, 1.66)
    ax_e.set_yticks([-0.5, 0.0, 0.5, 1.0, 1.5])
    ax_e.set_xticks([1, 2])
    ax_e.set_xticklabels(split_labels_2, rotation=32, ha="right", rotation_mode="anchor", fontsize=8.4)
    ax_e.set_xlabel("数据划分", fontsize=9.2, labelpad=4)
    ax_e.set_ylabel("$\\mathbb{U}(x)$", fontsize=9.8, labelpad=4)
    _draw_sig_bracket(ax_e, 1.0, 2.0, 1.53, 0.045, "*")
    fig.text(rect_e[0] - 0.056, rect_e[1] + rect_e[3] + 0.026, "e", fontsize=14.0, fontweight="bold", ha="left", va="bottom", color="#111111")

    # ------------------------------------------------------------------
    # Panel g: 2D KDE contour plot (bottom-left)
    # ------------------------------------------------------------------
    rect_g = [0.068, 0.062, 0.195, 0.214]
    ax_g = fig.add_axes(rect_g)
    _clean_axes(ax_g)

    xx, yy = np.mgrid[-0.08:1.30:140j, 0.07:0.42:140j]
    positions = np.vstack([xx.ravel(), yy.ravel()])

    kde_id_2d = gaussian_kde(np.vstack(D["g_id"]), bw_method=0.45)
    z_id = kde_id_2d(positions).reshape(xx.shape)
    z_id /= z_id.max()

    kde_ood_2d = gaussian_kde(np.vstack(D["g_ood"]), bw_method=0.42)
    z_ood = kde_ood_2d(positions).reshape(xx.shape)
    z_ood /= z_ood.max()

    levels = np.linspace(0.08, 1.0, 9)
    if C["cmap_g"] is not None:
        id_colors = [C["cmap_g"](v) for v in np.linspace(0.08, 0.42, len(levels) - 1)]
        ood_colors = [C["cmap_g"](v) for v in np.linspace(0.55, 0.95, len(levels) - 1)]
    else:
        id_rgb = mcolors.to_rgb(C["id_kde"])
        ood_rgb = mcolors.to_rgb(C["ood_kde"])
        id_colors = [(*id_rgb, a) for a in np.linspace(0.08, 0.60, len(levels) - 1)]
        ood_colors = [(*ood_rgb, a) for a in np.linspace(0.10, 0.72, len(levels) - 1)]

    ax_g.contourf(xx, yy, z_id, levels=levels, colors=id_colors, zorder=2)
    ax_g.contourf(xx, yy, z_ood, levels=levels, colors=ood_colors, zorder=3)
    ax_g.contour(xx, yy, z_ood, levels=levels[2:], colors=[_darken(C["ood_kde"], 0.76)], linewidths=0.55, alpha=0.58, zorder=4)

    ax_g.set_xlim(-0.06, 1.28)
    ax_g.set_ylim(0.075, 0.415)
    ax_g.set_xticks([0, 0.4, 0.8, 1.2])
    ax_g.set_xticklabels(["0", "0.4", "0.8", "1.2"])
    ax_g.set_yticks([0.1, 0.2, 0.3, 0.4])
    ax_g.set_xlabel("$\\mathbb{U}(x)$", fontsize=10.4, labelpad=4)
    ax_g.set_ylabel("核心特征重合度\n(相对训练集)", fontsize=9.2, labelpad=6)

    # Directional annotations inside panel g
    ax_g.annotate(
        "", xy=(0.035, 0.148), xytext=(0.035, 0.212),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=8),
        zorder=6
    )
    ax_g.text(0.035, 0.220, "分布新颖度", rotation=90, ha="center", va="bottom", fontsize=7.9, color="#1A1A1A", zorder=6)

    ax_g.text(0.01, 0.091, "重构误差增大", ha="left", va="center", fontsize=8.0, color="#1A1A1A", zorder=6)
    ax_g.annotate(
        "", xy=(0.95, 0.091), xytext=(0.64, 0.091),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=8),
        zorder=6
    )
    fig.text(rect_g[0] - 0.056, rect_g[1] + rect_g[3] + 0.018, "g", fontsize=14.0, fontweight="bold", ha="left", va="bottom", color="#111111")

    # ------------------------------------------------------------------
    # Panel h: Binned line plot with error bars (bottom-middle)
    # ------------------------------------------------------------------
    rect_h = [0.358, 0.062, 0.198, 0.214]
    ax_h = fig.add_axes(rect_h)
    _clean_axes(ax_h)

    bins, id_m, id_e, ood_m, ood_e = D["h"]
    ax_h.errorbar(
        bins, id_m, yerr=id_e, fmt="-o", color=C["id_err"],
        ecolor=C["id_err"], elinewidth=0.95, capsize=2.5, capthick=0.9,
        markersize=4.2, markerfacecolor=C["id_err"], markeredgecolor=_darken(C["id_err"], 0.65),
        markeredgewidth=0.65, linewidth=1.25, label="测试$_{\\mathrm{ID}}$", zorder=4
    )
    ax_h.errorbar(
        bins, ood_m, yerr=ood_e, fmt="-o", color=C["ood_err"],
        ecolor=C["ood_err"], elinewidth=0.95, capsize=2.5, capthick=0.9,
        markersize=4.2, markerfacecolor=C["ood_err"], markeredgecolor=_darken(C["ood_err"], 0.68),
        markeredgewidth=0.65, linewidth=1.25, label="测试$_{\\mathrm{OOD}}$", zorder=5
    )

    ax_h.set_xlim(0.45, 8.55)
    ax_h.set_ylim(0.233, 0.346)
    ax_h.set_xticks(bins)
    ax_h.set_yticks([0.250, 0.275, 0.300, 0.325])
    ax_h.set_xlabel("$\\mathbb{U}(x)$ 分箱", fontsize=9.6, labelpad=4)
    ax_h.set_ylabel("核心特征重合度\n(相对训练集)", fontsize=9.2, labelpad=5)
    ax_h.legend(frameon=False, loc="upper right", bbox_to_anchor=(0.94, 0.94), fontsize=8.4, handletextpad=0.45)

    ax_h.text(0.85, 0.240, "重构误差增大", ha="left", va="center", fontsize=8.0, color="#1A1A1A", zorder=6)
    ax_h.annotate(
        "", xy=(6.85, 0.240), xytext=(4.85, 0.240),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=8),
        zorder=6
    )
    fig.text(rect_h[0] - 0.056, rect_h[1] + rect_h[3] + 0.018, "h", fontsize=14.0, fontweight="bold", ha="left", va="bottom", color="#111111")

    # ------------------------------------------------------------------
    # Panel f: Right-hand 33-row ridgeline density plot
    # ------------------------------------------------------------------
    rect_f = [0.648, 0.062, 0.332, 0.888]
    ax_f = fig.add_axes(rect_f)
    _clean_axes(ax_f, hide_left=True)

    x_grid = np.linspace(-1.72, 2.18, 320)
    n_tasks = len(D["f_labels"])
    row_step = 1.0
    max_peak = 1.82  # Crisp taller ridge peaks matching Nature's ggridges look

    id_rgb = mcolors.to_rgb(C["id_kde"])
    ood_rgb = mcolors.to_rgb(C["ood_kde"])

    for i in range(n_tasks):
        # i=0 is top row, i=n_tasks-1 is bottom row
        y0 = (n_tasks - 1 - i) * row_step
        base_z = 2 + i * 1.0

        kde_id = gaussian_kde(D["f_id"][i], bw_method=0.25)(x_grid)
        kde_ood = gaussian_kde(D["f_ood"][i], bw_method=0.25)(x_grid)

        norm_max = max(kde_id.max(), kde_ood.max(), 1e-6)
        # Organic amplitude variation across tasks
        scale = max_peak * (0.74 + 0.26 * ((i * 7 + 3) % 6) / 5.0) / norm_max
        y_id = kde_id * scale
        y_ood = kde_ood * scale
        y_env = np.maximum(y_id, y_ood)

        # Clean white occluder beneath current row so upper row peeks neatly behind
        ax_f.fill_between(x_grid, y0, y0 + y_env, color="#FFFFFF", edgecolor="none", zorder=base_z + 0.0)
        # Horizontal baseline for each row
        ax_f.plot([x_grid[0], x_grid[-1]], [y0, y0], color="#222222", linewidth=0.75, zorder=base_z + 0.05)

        # Translucent filled distributions so overlap shows blended tint
        ax_f.fill_between(x_grid, y0, y0 + y_id, color=(*id_rgb, 0.72), edgecolor="none", zorder=base_z + 0.12)
        ax_f.fill_between(x_grid, y0, y0 + y_ood, color=(*ood_rgb, 0.72), edgecolor="none", zorder=base_z + 0.20)

        # Crisp dark top strokes
        ax_f.plot(x_grid, y0 + y_id, color="#141414", linewidth=1.22, zorder=base_z + 0.28)
        ax_f.plot(x_grid, y0 + y_ood, color="#141414", linewidth=1.22, zorder=base_z + 0.34)

        # Significance star on the right margin of every row
        ax_f.text(2.34, y0 - 0.05, "*", fontsize=10.5, fontweight="bold", ha="left", va="center", color="#111111", clip_on=False)

    ax_f.set_xlim(-2.02, 2.24)
    ax_f.set_ylim(-1.15, n_tasks + 0.85)
    ax_f.set_xticks([-2, -1, 0, 1, 2])
    ax_f.set_yticks([n_tasks - 1 - i for i in range(n_tasks)])
    ax_f.set_yticklabels(D["f_labels"], fontsize=7.9, color="#111111")
    ax_f.tick_params(axis="y", length=0, pad=7)
    ax_f.set_xlabel("$\\mathbb{U}(x)$", fontsize=10.2, labelpad=5)

    # Bottom directional annotation inside panel f
    ax_f.text(-1.72, -0.58, "重构误差增大", ha="left", va="center", fontsize=8.3, color="#1A1A1A", zorder=100)
    ax_f.annotate(
        "", xy=(-0.08, -0.58), xytext=(-0.62, -0.58),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=8),
        zorder=100
    )

    fig.text(rect_f[0] - 0.052, rect_f[1] + rect_f[3] + 0.002, "f", fontsize=14.0, fontweight="bold", ha="left", va="bottom", color="#111111")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = _build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
