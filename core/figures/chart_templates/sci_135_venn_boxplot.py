"""1:1 Replicated Publication-Grade Composite Figure (d00135)
多组特征核密度分布、集合交集韦恩图与分组箱线统计复合面板
Inspired by Nature Fig 1 layout & soft pastel palette.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from scipy.stats import gaussian_kde
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Circle, Rectangle, ConnectionPatch
from matplotlib.gridspec import GridSpec

# --- NewMathAgent live palette hook ---
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

# --- Typography & SVG fidelity ---
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, object]:
    """Return original Nature-exact pastel hexes by default, or live NMA palette when env var is set."""
    use_live = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_live:
        pal = get_palette("auto")
        ext = [pal[i % len(pal)] for i in range(7)]
        return {
            "mint": ext[0],
            "peach": ext[1],
            "lavender": ext[2],
            "venn_b": ext[1],
            "venn_overlap": ext[3],
            "bar_cats": [
                ext[2],
                ext[3],
                ext[1],
                ext[4],
                ext[5],
                ext[0],
                "#8A8F94",
            ],
        }
    return {
        "mint": "#7ED8C3",          # 组 A / 薄荷绿
        "peach": "#F1B3A1",         # 组 B / 暖杏粉
        "lavender": "#A29FCD",      # 跨组 B-A / 丁香紫灰
        "venn_b": "#F8C38A",        # 韦恩图右圆暖杏黄，叠合产生原图橄榄金
        "venn_overlap": "#BAB376",  # 韦恩图交集橄榄金 (#BAB376)
        "bar_cats": [
            "#6A6FB3",  # 主类 I   (indigo-periwinkle)
            "#B9B97B",  # 主类 II  (olive gold)
            "#B86F7A",  # 主类 III (muted rose)
            "#316B30",  # 子类 IV  (deep forest green)
            "#4A9642",  # 子类 V   (meadow green)
            "#489A94",  # 子类 VI  (teal)
            "#8A8A8D",  # 其他类   (neutral grey)
        ],
    }


def _hex_to_rgb01(h: str) -> np.ndarray:
    s = h.lstrip("#")
    return np.array([int(s[i : i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _make_segmented_bar(
    ax: plt.Axes,
    x_center: float,
    width: float,
    heights: list[float],
    colors: list[str],
    rng: np.random.Generator,
) -> float:
    """Draw a publication-grade stacked bar with fine internal horizontal sub-feature striations."""
    y_bot = 0.0
    for cat_idx, (h_total, base_col) in enumerate(zip(heights, colors)):
        if h_total <= 0:
            continue
        rgb = _hex_to_rgb01(base_col)
        ax.add_patch(
            Rectangle(
                (x_center - width / 2.0, y_bot),
                width,
                h_total,
                facecolor=base_col,
                edgecolor="none",
                zorder=2,
            )
        )
        if h_total >= 45:
            n_stripes = max(4, int(h_total / (18 if cat_idx == 0 else 28)))
            edges = np.linspace(y_bot, y_bot + h_total, n_stripes + 1)
            for k in range(n_stripes):
                sh = edges[k + 1] - edges[k]
                delta = rng.uniform(-0.08, 0.09)
                scol = tuple(np.clip(rgb + delta, 0.0, 1.0))
                ax.add_patch(
                    Rectangle(
                        (x_center - width / 2.0, edges[k]),
                        width,
                        sh,
                        facecolor=scol,
                        edgecolor="none",
                        zorder=2.1,
                    )
                )
        if cat_idx < len(heights) - 1:
            ax.plot(
                [x_center - width / 2.0, x_center + width / 2.0],
                [y_bot + h_total, y_bot + h_total],
                color="#E5E7EB",
                lw=0.35,
                alpha=0.55,
                zorder=3,
            )
        y_bot += h_total
    return y_bot


def main() -> None:
    cols = _resolve_colors()
    c_mint = cols["mint"]
    c_peach = cols["peach"]
    c_lav = cols["lavender"]
    c_venn_b = cols["venn_b"]
    c_venn_ov = cols["venn_overlap"]
    bar_colors = cols["bar_cats"]

    rng = np.random.default_rng(202605)

    # Exact square-ish aspect matching original 1058 x 1033 (ar = 1.024)
    fig = plt.figure(figsize=(8.2, 8.0), facecolor="#FFFFFF")

    # Top row raised cleanly so Panel a's 3-line bottom labels never crowd Panel c!
    gs_top = GridSpec(
        1, 2,
        left=0.055, right=0.985, top=0.962, bottom=0.688,
        wspace=0.06, width_ratios=[1.02, 1.08],
    )
    ax_a = fig.add_subplot(gs_top[0, 0])
    ax_b = fig.add_subplot(gs_top[0, 1])

    # Panel c spans lower half cleanly with generous vertical gap below Panel a
    ax_c = fig.add_axes([0.092, 0.075, 0.488, 0.468])
    # Inset zoomed boxplot positioned cleanly upper-right of Panel c
    ax_in = fig.add_axes([0.608, 0.285, 0.362, 0.260])

    # =====================================================================
    # Panel a: Stacked bar chart of feature cluster counts + category legend
    # =====================================================================
    stack_order_idx = [5, 4, 3, 0, 1, 2, 6]
    ordered_colors = [bar_colors[i] for i in stack_order_idx]

    heights_a = [45, 78, 128, 1795, 162, 102, 30]   # sum = 2340
    heights_b = [28, 52, 74,  1058, 118, 58,  20]   # sum = 1408

    tot_a = _make_segmented_bar(ax_a, 0.0, 0.66, heights_a, ordered_colors, rng)
    tot_b = _make_segmented_bar(ax_a, 1.04, 0.66, heights_b, ordered_colors, rng)

    ax_a.text(0.0, tot_a + 70, "2,340", ha="center", va="bottom", fontsize=11.5, color="#111111")
    ax_a.text(1.04, tot_b + 70, "1,408", ha="center", va="bottom", fontsize=11.5, color="#111111")

    ax_a.text(-0.76, 1210, "特征类别数量", rotation=90, ha="center", va="center", fontsize=10.8, color="#111111")
    ax_a.annotate(
        "",
        xy=(-0.50, 910),
        xytext=(-0.50, 80),
        arrowprops=dict(arrowstyle="->,head_width=0.22,head_length=0.35", color="#111111", lw=1.0),
    )

    # Compact 3-line bottom cohort annotations cleanly above Panel c (no clipping!)
    ax_a.text(0.32, -95, "队列 A\n137 组样本\n32.0k 特征单元", ha="right", va="top",
              fontsize=9.2, linespacing=1.28, color="#111111", clip_on=False)
    ax_a.text(0.71, -95, "队列 B\n85 组样本\n12.7k 特征单元", ha="left", va="top",
              fontsize=9.2, linespacing=1.28, color="#111111", clip_on=False)

    ax_a.plot([-0.42, 1.46], [0, 0], color="#444444", lw=0.65, clip_on=False)

    ax_a.set_xlim(-0.98, 4.05)
    ax_a.set_ylim(0, 2760)
    ax_a.axis("off")

    legend_labels = [
        ("主类 I", bar_colors[0]),
        ("主类 II", bar_colors[1]),
        ("主类 III", bar_colors[2]),
        ("子类 IV", bar_colors[3]),
        ("子类 V", bar_colors[4]),
        ("子类 VI", bar_colors[5]),
        ("其他类", bar_colors[6]),
    ]
    ax_a.text(1.88, 2740, "特征分类", ha="left", va="bottom", fontsize=10.8, color="#111111")
    for idx_l, (lab, col) in enumerate(legend_labels):
        yl = 2460 - idx_l * 295
        ax_a.add_patch(Rectangle((1.90, yl - 88), 0.24, 155, facecolor=col, edgecolor="none"))
        ax_a.text(2.26, yl - 10, lab, ha="left", va="center", fontsize=10.2, color="#111111")

    # =====================================================================
    # Panel b: Area-proportional Venn diagram (exact Nature mint + peach + olive intersection)
    # =====================================================================
    ax_b.set_xlim(0.0, 1.0)
    ax_b.set_ylim(0.0, 1.0)
    ax_b.set_aspect("equal", adjustable="box")
    ax_b.axis("off")

    c_a_center = (0.37, 0.44)
    r_a = 0.37
    c_b_center = (0.57, 0.44)
    r_b = 0.295

    # Draw Circle A (mint), Circle B (warm apricot), and crisp olive-gold lens intersection via clip_path
    circ_a = Circle(c_a_center, r_a, facecolor=c_mint, edgecolor="none", alpha=0.92, zorder=1)
    circ_b = Circle(c_b_center, r_b, facecolor=c_venn_b, edgecolor="none", alpha=0.88, zorder=2)
    ax_b.add_patch(circ_a)
    ax_b.add_patch(circ_b)

    # Exact olive-gold overlap region matching Nature (#BAB376)
    circ_ov = Circle(c_b_center, r_b, facecolor=c_venn_ov, edgecolor="none", alpha=1.0, zorder=3)
    circ_ov.set_clip_path(circ_a)
    ax_b.add_patch(circ_ov)

    # Interior region labels
    ax_b.text(0.155, 0.44, "仅队列 A", ha="center", va="center", fontsize=10.2, color="#111111", zorder=5)
    ax_b.text(0.495, 0.44, "队列 A\n+\n队列 B", ha="center", va="center", fontsize=10.6, color="#111111", linespacing=1.35, zorder=5)
    ax_b.text(0.775, 0.44, "仅队列 B", ha="center", va="center", fontsize=10.2, color="#111111", zorder=5)

    # Leader lines pointing into each region
    ax_b.text(0.35, 0.90, "1,109 项特征", ha="left", va="bottom", fontsize=10.4, color="#111111")
    ax_b.plot([0.36, 0.31], [0.89, 0.735], color="#111111", lw=0.85, zorder=6)

    ax_b.text(0.59, 0.815, "1,231 项特征", ha="left", va="bottom", fontsize=10.4, color="#111111")
    ax_b.plot([0.605, 0.545], [0.805, 0.655], color="#111111", lw=0.85, zorder=6)

    ax_b.text(0.765, 0.695, "177 项特征", ha="left", va="bottom", fontsize=10.4, color="#111111")
    ax_b.plot([0.785, 0.745], [0.685, 0.565], color="#111111", lw=0.85, zorder=6)

    # Panel letters a, b, c (Nature bold lowercase sans)
    fig.text(0.018, 0.962, "a", fontsize=15.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.515, 0.962, "b", fontsize=15.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.018, 0.558, "c", fontsize=15.5, fontweight="bold", color="#111111", va="top", ha="left")

    # =====================================================================
    # Panel c: Overlapping Kernel Density Distributions (Similarity Index 96-100%)
    # =====================================================================
    x_grid = np.linspace(96.0, 100.0, 560)

    def _synth_kde_samples(components: list[tuple[float, float, int]], seed: int) -> np.ndarray:
        r = np.random.default_rng(seed)
        parts = [r.normal(mu, sd, n) for mu, sd, n in components]
        arr = np.concatenate(parts)
        return arr[(arr >= 96.0) & (arr <= 100.0)]

    s_aa = _synth_kde_samples([
        (96.75, 0.25, 210),
        (97.45, 0.28, 330),
        (98.06, 0.28, 860),
        (98.52, 0.26, 650),
        (98.90, 0.20, 260),
        (99.26, 0.14, 110),
        (99.64, 0.16, 105),
        (99.91, 0.07, 72),
    ], seed=41)

    s_bb = _synth_kde_samples([
        (96.75, 0.28, 160),
        (97.35, 0.26, 280),
        (97.92, 0.25, 520),
        (98.38, 0.24, 1040),
        (98.78, 0.20, 420),
        (99.18, 0.13, 210),
        (99.58, 0.14, 130),
        (99.90, 0.07, 98),
    ], seed=52)

    s_ba = _synth_kde_samples([
        (96.52, 0.25, 370),
        (97.08, 0.26, 440),
        (97.68, 0.20, 820),
        (98.08, 0.23, 640),
        (98.48, 0.22, 480),
        (98.88, 0.18, 220),
        (99.20, 0.08, 105),
    ], seed=63)

    def _eval_kde(samples: np.ndarray, bw: float) -> np.ndarray:
        return gaussian_kde(samples, bw_method=bw)(x_grid)

    y_aa = _eval_kde(s_aa, 0.125)
    y_bb = _eval_kde(s_bb, 0.115)
    y_ba = _eval_kde(s_ba, 0.115)

    y_aa = y_aa / y_aa.max() * 0.57
    y_bb = y_bb / y_bb.max() * 0.635
    y_ba = y_ba / y_ba.max() * 0.585

    def _plot_density(ax: plt.Axes, y: np.ndarray, color: str, alpha: float, z: float) -> None:
        xp = np.concatenate(([96.0], x_grid, [100.0]))
        yp = np.concatenate(([0.0], y, [0.0]))
        ax.fill(xp, yp, facecolor=color, edgecolor="none", alpha=alpha, zorder=z)
        ax.plot(xp, yp, color="#111111", lw=0.85, zorder=z + 0.05)

    _plot_density(ax_c, y_aa, c_mint, 0.80, 2.0)
    _plot_density(ax_c, y_bb, c_peach, 0.72, 2.5)
    _plot_density(ax_c, y_ba, c_lav, 0.72, 3.0)

    leg_handles = [
        patches.Patch(facecolor=c_mint, edgecolor="#111111", lw=0.85, label="A–A 同组"),
        patches.Patch(facecolor=c_peach, edgecolor="#111111", lw=0.85, label="B–B 同组"),
        patches.Patch(facecolor=c_lav, edgecolor="#111111", lw=0.85, label="B–A 跨组"),
    ]
    ax_c.legend(
        handles=leg_handles,
        loc="upper left",
        bbox_to_anchor=(0.015, 0.995),
        frameon=False,
        fontsize=10.6,
        handlelength=1.15,
        handleheight=1.15,
        handletextpad=0.55,
        labelspacing=0.32,
    )

    ax_c.set_xlim(96.0, 100.02)
    ax_c.set_ylim(0.0, 0.75)
    ax_c.set_xticks([96, 97, 98, 99, 100])
    ax_c.set_yticks([0.0, 0.2, 0.4, 0.6])
    ax_c.tick_params(axis="both", labelsize=10.6, direction="out", length=4.5, width=0.95, color="#111111")
    ax_c.set_xlabel("相似度指标 (%)", fontsize=11.6, labelpad=6, color="#111111")
    ax_c.set_ylabel("概率密度", fontsize=11.6, labelpad=8, color="#111111")

    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.95)
    ax_c.spines["bottom"].set_linewidth(0.95)

    zoom_rect = Rectangle(
        (99.58, 0.0), 0.42, 0.148,
        fill=False, edgecolor="#111111", linestyle="--", linewidth=1.05, zorder=6,
    )
    ax_c.add_patch(zoom_rect)

    # =====================================================================
    # Inset Panel: Horizontal Boxplot (zero deprecation warnings!)
    # =====================================================================
    d_th = np.concatenate([
        rng.uniform(99.752, 99.772, 12),
        rng.uniform(99.772, 99.818, 85),
        rng.uniform(99.818, 99.882, 18),
        np.array([99.893, 99.900, 99.910]),
    ])
    d_tt = np.concatenate([
        rng.uniform(99.758, 99.812, 22),
        rng.uniform(99.812, 99.927, 92),
        rng.uniform(99.927, 99.998, 22),
    ])
    d_hh = np.concatenate([
        rng.uniform(99.760, 99.821, 22),
        rng.uniform(99.821, 99.954, 96),
        rng.uniform(99.954, 99.999, 26),
    ])

    bp = ax_in.boxplot(
        [d_th, d_tt, d_hh],
        orientation="horizontal",
        positions=[0, 1, 2],
        widths=0.62,
        patch_artist=True,
        showcaps=False,
        whiskerprops=dict(color="#333333", lw=1.0),
        medianprops=dict(color="#222222", lw=2.1),
        flierprops=dict(marker="o", markersize=5.0, markerfacecolor="#555555", markeredgecolor="#333333", alpha=0.80),
        boxprops=dict(edgecolor="#444444", lw=0.95),
    )

    for patch, fc in zip(bp["boxes"], [c_lav, c_peach, c_mint]):
        patch.set_facecolor(fc)
        patch.set_alpha(0.95)

    ax_in.set_xlim(99.725, 100.015)
    ax_in.set_ylim(-0.55, 2.55)
    ax_in.set_xticks([99.75, 99.80, 99.85, 99.90, 99.95, 100.00])
    ax_in.set_xticklabels(["99.75", "99.80", "99.85", "99.90", "99.95", "100.00"], fontsize=9.6)
    ax_in.set_yticks([0, 1, 2])
    ax_in.set_yticklabels(["B–A", "B–B", "A–A"], fontsize=10.4)
    ax_in.set_xlabel("相似度指标 (%)", fontsize=10.6, labelpad=4, color="#111111")
    ax_in.set_ylabel("比较组", fontsize=10.6, labelpad=4, color="#111111")
    ax_in.tick_params(axis="both", direction="out", length=4, width=0.9, color="#111111")
    ax_in.set_zorder(5)
    ax_c.set_zorder(2)

    for sp in ("top", "right", "bottom", "left"):
        ax_in.spines[sp].set_visible(True)
        ax_in.spines[sp].set_color("#111111")
        ax_in.spines[sp].set_linewidth(0.95)

    # Diagonal zoom connector lines linking dashed rectangle to inset bottom corners
    # (ax_c -> ax_in, with xyB=(1.0, 0.0) anchored behind ax_in tick labels)
    con_top = ConnectionPatch(
        xyA=(99.58, 0.148), xyB=(0.0, 0.0),
        coordsA="data", coordsB="axes fraction",
        axesA=ax_c, axesB=ax_in,
        color="#111111", lw=0.95, zorder=1,
    )
    con_bot = ConnectionPatch(
        xyA=(100.00, 0.0), xyB=(1.0, 0.0),
        coordsA="data", coordsB="axes fraction",
        axesA=ax_c, axesB=ax_in,
        color="#111111", lw=0.95, zorder=1,
    )
    fig.add_artist(con_top)
    fig.add_artist(con_bot)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00135.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
