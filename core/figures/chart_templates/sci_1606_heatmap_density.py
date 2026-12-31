import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Rectangle
import numpy as np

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


def _kernel_smooth_with_ci(x, y, x_grid, bandwidth=0.22):
    """Robust local linear LOWESS-like smoother with approximate 95% CI."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    y_hat = np.empty_like(x_grid, dtype=float)
    se = np.empty_like(x_grid, dtype=float)

    for iter_idx in range(3):
        if iter_idx == 0:
            rob_w = np.ones_like(x)
        else:
            y_fit = np.interp(x, x_grid, y_hat)
            resid = np.abs(y - y_fit)
            mad = np.median(resid)
            scale = max(6.0 * mad, 1e-6)
            u = np.clip(resid / scale, 0.0, 1.0)
            rob_w = (1.0 - u ** 2) ** 2

        for k, x0 in enumerate(x_grid):
            dx = x - x0
            w = rob_w * np.exp(-0.5 * (dx / bandwidth) ** 2)
            s0 = np.sum(w)
            s1 = np.sum(w * dx)
            s2 = np.sum(w * dx * dx)
            t0 = np.sum(w * y)
            t1 = np.sum(w * dx * y)
            denom = s0 * s2 - s1 * s1
            if abs(denom) > 1e-12:
                a = (s2 * t0 - s1 * t1) / denom
                b = (-s1 * t0 + s0 * t1) / denom
            else:
                a = t0 / max(s0, 1e-12)
                b = 0.0
            y_hat[k] = a
            if iter_idx == 2:
                resid2 = (y - (a + b * dx)) ** 2
                local_var = np.sum(w * resid2) / max(s0, 1e-12)
                n_eff = (s0 ** 2) / max(np.sum(w ** 2), 1e-12)
                se[k] = np.sqrt(local_var / max(n_eff, 2.0))

    ci = 1.96 * se
    return y_hat, y_hat - ci, y_hat + ci


def _generate_data():
    rng = np.random.default_rng(20250916)

    # Sample CPS positions mirroring reference distribution (sparser left, denser right)
    x_left = np.array([
        0.045, 0.062, 0.075, 0.092, 0.112, 0.125, 0.140, 0.155,
        0.172, 0.195, 0.215, 0.232, 0.255, 0.270, 0.292, 0.312,
        0.340, 0.365, 0.388, 0.415, 0.440, 0.470, 0.495, 0.515,
        0.540, 0.562, 0.585,
    ])
    x_right = np.array([
        0.605, 0.618, 0.628, 0.638, 0.648, 0.656, 0.665, 0.674,
        0.682, 0.690, 0.698, 0.706, 0.713, 0.720, 0.727, 0.734,
        0.741, 0.748, 0.754, 0.761, 0.768, 0.775, 0.782, 0.789,
        0.795, 0.802, 0.808, 0.815, 0.822, 0.829,
    ])
    # Add a few tiny extra clusters near 0.62-0.82 for realistic density
    x_extra = rng.uniform(0.61, 0.82, size=8)
    x_vals = np.sort(np.concatenate([x_left, x_right, x_extra]))

    # Baseline smooth trends (in units of 1e-3) for the 5 strata: 1, 2, 3, 4, 5/6
    # Slopes gently steepen slightly beyond x ~ 0.62 just like the reference
    def trend(layer_idx, x):
        if layer_idx == 0:  # Layer 1
            return 7.85 - 3.05 * x - 1.75 * np.maximum(x - 0.56, 0.0)
        if layer_idx == 1:  # Layer 2
            return 6.45 - 3.05 * x - 1.15 * np.maximum(x - 0.54, 0.0)
        if layer_idx == 2:  # Layer 3
            return 4.70 - 2.35 * x - 2.40 * np.maximum(x - 0.60, 0.0)
        if layer_idx == 3:  # Layer 4
            return 4.20 - 2.95 * x - 2.25 * np.maximum(x - 0.58, 0.0)
        # Layer 5/6
        return 0.86 - 0.72 * x

    sigmas = [1.45, 1.32, 1.15, 1.05, 0.34]
    y_data = []
    for i in range(5):
        mu = trend(i, x_vals)
        noise = rng.normal(0.0, sigmas[i], size=len(x_vals))
        # Slightly wider spread at the sparse left end for layers 1-4
        if i < 4:
            noise += rng.normal(0.0, 0.45, size=len(x_vals)) * np.exp(-x_vals / 0.28)
        y = mu + noise
        if i == 4:
            # Red layer clusters near 0 with a noticeable floor at 0
            y = np.clip(y, 0.0, 1.55)
        else:
            y = np.clip(y, 0.08, 11.2)
        y_data.append(y)

    # Inject a few iconic visual anchors on the left so high points match reference silhouette
    y_data[0][0] = 10.95
    y_data[0][1] = 10.42
    y_data[1][0] = 10.05
    y_data[3][0] = 6.75
    y_data[2][0] = 5.95
    y_data[4][0] = 1.38

    return x_vals, y_data


def _get_colors():
    default_layers = ["#5B80BD", "#B7D45D", "#A863A5", "#6EC08D", "#D95D55"]
    default_hm_colors = ["#FFFFFF", "#9EC4DC", "#1C4B8C", "#293B70"]

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    use_recolor = bool(pal_env or cust_env)
    if use_recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 3)[:5]
        layer_colors = pal[:5]
    else:
        layer_colors = default_layers

    if cmap_env:
        cmap_obj = plt.get_cmap(cmap_env)
        hm_cmap = ListedColormap([cmap_obj(v) for v in (0.08, 0.36, 0.68, 0.94)])
        cbar_colors = [cmap_obj(v) for v in (0.08, 0.36, 0.68, 0.94)]
        # Also create continuous version for subtle cell shading variation
        hm_cont_cmap = cmap_obj
    elif use_recolor:
        # Derive a visibly distinct sequential colormap from the active recolor palette
        c_end = layer_colors[0]
        c_mid = layer_colors[1]
        hm_cont_cmap = LinearSegmentedColormap.from_list(
            "recolor_seq", ["#FFFFFF", c_mid, c_end]
        )
        cbar_colors = [hm_cont_cmap(v) for v in (0.0, 0.38, 0.72, 0.98)]
        hm_cmap = ListedColormap(cbar_colors)
    else:
        # Exact reference blue-navy palette for p-value heatmap
        hm_cont_cmap = LinearSegmentedColormap.from_list(
            "ref_pval_blues",
            [
                (0.00, "#FFFFFF"),
                (0.22, "#CFE1EF"),
                (0.36, "#AACDE1"),
                (0.50, "#3783BC"),
                (0.64, "#1960A9"),
                (0.76, "#26498B"),
                (0.88, "#283D72"),
                (1.00, "#293B70"),
            ],
        )
        cbar_colors = default_hm_colors
        hm_cmap = ListedColormap(cbar_colors)

    return layer_colors, hm_cont_cmap, hm_cmap, cbar_colors


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    layer_labels = ["1", "2", "3", "4", "5/6"]
    layer_colors, hm_cont_cmap, _hm_disc_cmap, cbar_colors = _get_colors()
    x_vals, y_data = _generate_data()
    x_grid = np.linspace(float(x_vals.min()), float(x_vals.max()), 120)

    # Exact figure proportions matching 610 x 493 (AR = 1.237)
    fig = plt.figure(figsize=(6.10, 4.93), facecolor="#FFFFFF")

    # Anchor invisible frame corners minimally to preserve balanced AR under tight bbox
    # Main scatter + kernel regression axes
    ax = fig.add_axes([0.218, 0.242, 0.518, 0.495])
    ax.set_facecolor("#FFFFFF")

    # Vertical dashed threshold lines
    for xv in (0.198, 0.394, 0.592, 0.790):
        ax.axvline(
            xv,
            color="#9C9C9C",
            linestyle=(0, (4.2, 3.0)),
            linewidth=1.35,
            zorder=1,
        )

    # Plot CI ribbons first (very subtle light gray), then scatter, then smooth lines
    for i in range(5):
        y_hat, y_lo, y_hi = _kernel_smooth_with_ci(
            x_vals, y_data[i], x_grid, bandwidth=0.225
        )
        y_lo = np.maximum(y_lo, 0.0)
        ax.fill_between(
            x_grid,
            y_lo,
            y_hi,
            color="#ECECEC",
            alpha=0.38,
            linewidth=0,
            zorder=2,
        )

    for i in range(5):
        ax.scatter(
            x_vals,
            y_data[i],
            s=22,
            color=layer_colors[i],
            alpha=0.94,
            edgecolors="none",
            zorder=3,
        )

    for i in range(5):
        y_hat, _, _ = _kernel_smooth_with_ci(
            x_vals, y_data[i], x_grid, bandwidth=0.225
        )
        ax.plot(
            x_grid,
            y_hat,
            color=layer_colors[i],
            linewidth=1.8,
            solid_capstyle="round",
            zorder=4,
        )

    # Axes styling
    ax.set_xlim(0.015, 0.865)
    ax.set_ylim(-0.22, 11.45)
    ax.set_xticks([0.2, 0.4, 0.6, 0.8])
    ax.set_xticklabels(["0.2", "0.4", "0.6", "0.8"], fontsize=13.5, color="#222222")
    ax.set_yticks([0, 4, 8])
    ax.set_yticklabels(["0", "4", "8"], fontsize=13.5, color="#222222")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#333333")
    ax.spines["bottom"].set_color("#333333")
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.tick_params(axis="both", which="major", direction="out", length=5.0, width=1.0, color="#333333", pad=5)

    # Scientific notation multiplier right above the y-axis spine
    ax.text(
        -0.025,
        1.015,
        r"$10^{-3}$",
        transform=ax.transAxes,
        fontsize=14.0,
        color="#222222",
        ha="center",
        va="bottom",
    )

    ax.set_ylabel("单位面积目标单元数", fontsize=15.0, color="#222222", labelpad=10)
    ax.set_xlabel("综合评分", fontsize=15.0, color="#222222", labelpad=9)

    # Two-line main plot title centered above main axes
    fig.text(
        0.468,
        0.860,
        "单位面积特征密度",
        fontsize=15.5,
        color="#1F1F1F",
        ha="center",
        va="center",
    )
    fig.text(
        0.468,
        0.802,
        "簇群 7",
        fontsize=15.5,
        color="#1F1F1F",
        ha="center",
        va="center",
    )

    # Top-left bold panel label
    fig.text(
        0.072,
        0.900,
        "i",
        fontsize=24,
        fontweight="bold",
        color="#1A1A1A",
        ha="center",
        va="center",
    )

    # ------------------------------------------------------------------
    # Top-right 5x5 p-value heatmap
    # ------------------------------------------------------------------
    # Values in [0, 1] scaled to mirror exact reference cell colors
    hm_vals = np.array([
        [0.50, 0.50, 0.89, 0.96, 0.97],  # Layer 1
        [0.48, 0.64, 0.90, 0.98, 0.98],  # Layer 2
        [0.51, 0.76, 0.96, 0.98, 0.98],  # Layer 3
        [0.50, 0.36, 0.91, 0.98, 0.98],  # Layer 4
        [0.00, 0.22, 0.70, 0.98, 0.98],  # Layer 5/6
    ])

    ax_hm = fig.add_axes([0.766, 0.638, 0.154, 0.168])
    ax_hm.imshow(
        hm_vals,
        cmap=hm_cont_cmap,
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        interpolation="nearest",
    )

    # Subtle internal cell borders matching reference grid look
    for r in range(5):
        for c in range(5):
            ax_hm.add_patch(
                Rectangle(
                    (c - 0.5, r - 0.5),
                    1.0,
                    1.0,
                    fill=False,
                    edgecolor="#FFFFFF",
                    linewidth=0.25,
                    alpha=0.22,
                )
            )

    ax_hm.set_yticks(np.arange(5))
    ax_hm.set_yticklabels(layer_labels, fontsize=10.5, color="#222222")
    ax_hm.set_xticks(np.arange(5))
    ax_hm.set_xticklabels(["0", "1", "2", "3", "4"], fontsize=10.5, color="#222222")
    ax_hm.tick_params(axis="both", which="both", length=0, pad=3)

    for spine in ax_hm.spines.values():
        spine.set_visible(False)

    ax_hm.set_xlabel("综合评分", fontsize=11.5, color="#222222", labelpad=3)
    # Place vertical "层级" label cleanly between dashed line (0.690) and "5/6" (0.728)
    fig.text(
        0.706,
        0.728,
        "层级",
        fontsize=11.0,
        color="#222222",
        rotation=90,
        ha="center",
        va="center",
    )

    # ------------------------------------------------------------------
    # Discrete 4-bin p-value colorbar below heatmap
    # ------------------------------------------------------------------
    ax_cb = fig.add_axes([0.752, 0.460, 0.168, 0.042])
    ax_cb.set_xlim(0, 4)
    ax_cb.set_ylim(0, 1)
    for idx, col in enumerate(cbar_colors):
        ax_cb.add_patch(
            Rectangle(
                (idx, 0),
                1.0,
                1.0,
                facecolor=col,
                edgecolor="#D8DDE2" if idx == 0 else "#FFFFFF",
                linewidth=0.7,
            )
        )
    # Outer crisp border box
    ax_cb.add_patch(
        Rectangle(
            (0, 0),
            4.0,
            1.0,
            fill=False,
            edgecolor="#333333",
            linewidth=1.1,
            clip_on=False,
        )
    )
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for spine in ax_cb.spines.values():
        spine.set_visible(False)

    fig.text(0.836, 0.522, r"$P$", fontsize=12.8, color="#222222", ha="center", va="center")
    # Staggered two-row tick labels mirroring reference layout
    fig.text(0.756, 0.428, "0", fontsize=10.2, color="#222222", ha="center", va="center")
    fig.text(0.838, 0.428, r"$10^{-10}$", fontsize=10.2, color="#222222", ha="center", va="center")
    fig.text(0.798, 0.384, r"$10^{-2}$", fontsize=10.2, color="#222222", ha="center", va="center")
    fig.text(0.892, 0.384, r"$>10^{-50}$", fontsize=10.2, color="#222222", ha="center", va="center")

    # ------------------------------------------------------------------
    # Bottom-right layer legend
    # ------------------------------------------------------------------
    ax_lg = fig.add_axes([0.768, 0.092, 0.155, 0.250])
    ax_lg.set_xlim(0, 1)
    ax_lg.set_ylim(0, 5)
    ax_lg.axis("off")

    for idx in range(5):
        y_pos = 4.45 - idx * 0.96
        ax_lg.plot(
            [0.24, 0.56],
            [y_pos, y_pos],
            color=layer_colors[idx],
            linewidth=2.0,
            solid_capstyle="butt",
        )
        ax_lg.text(
            0.66,
            y_pos,
            layer_labels[idx],
            fontsize=11.2,
            color="#222222",
            ha="left",
            va="center",
        )

    fig.text(
        0.770,
        0.217,
        "层级",
        fontsize=11.2,
        color="#222222",
        rotation=90,
        ha="center",
        va="center",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
