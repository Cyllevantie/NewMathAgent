import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_se = [
        "#377EB8",  # SE1
        "#A1CAF1",  # SE2
        "#E68FAC",  # SE3
        "#BE0032",  # SE4
        "#008856",  # SE5
        "#2626F0",  # SE6
        "#F3C300",  # SE7
        "#F38400",  # SE8
        "#875692",  # SE9
    ]
    default_bar = "#4776B6"
    default_top = "#636363"

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 9:
            pal = (pal * ((9 // len(pal)) + 1))[:9]
        se_colors = pal[:9]
        bar_color = pal[0]
        top_color = pal[1] if len(pal) > 1 else pal[0]
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        se_colors = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 9)]
        bar_color = matplotlib.colors.to_hex(cmap(0.68))
        top_color = matplotlib.colors.to_hex(cmap(0.32))
    else:
        se_colors = default_se
        bar_color = default_bar
        top_color = default_top

    return se_colors, bar_color, top_color


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    se_colors, bar_color, top_color = _resolve_colors()

    # Exact labels (Chinese-localized & domain-desensitized)
    se_labels = [f"SE{i}" for i in range(1, 10)]
    col_labels = [
        "全部样本",
        "原生组",
        "迁移组",
        "子域 A",
        "子域 B",
        "子域 C",
        "子域 D",
        "子域 E",
    ]
    sample_counts = np.array([42, 18, 6.5, 12, 6.5, 4.2, 8.5, 8.5])

    # Bubble matrix Pearson r (9 rows: SE1..SE9 top-to-bottom, 8 cols)
    r_mat = np.array([
        [0.58, 0.58, 0.43, 0.08, 0.40, 0.08, 0.48, 0.74],  # SE1
        [0.65, 0.65, 0.65, 0.60, 0.62, 0.53, 0.60, 0.68],  # SE2
        [0.45, 0.42, 0.38, 0.55, 0.38, 0.22, 0.52, 0.56],  # SE3
        [0.58, 0.62, 0.55, 0.62, 0.53, 0.60, 0.58, 0.68],  # SE4
        [0.50, 0.54, 0.52, 0.52, 0.55, 0.08, 0.58, 0.60],  # SE5
        [0.48, 0.52, 0.60, 0.08, 0.56, 0.68, 0.28, 0.64],  # SE6
        [0.66, 0.66, 0.68, 0.70, 0.68, 0.58, 0.64, 0.68],  # SE7
        [0.60, 0.58, 0.46, 0.62, 0.46, 0.38, 0.62, 0.68],  # SE8
        [0.48, 0.56, 0.50, 0.60, 0.52, 0.66, 0.46, 0.62],  # SE9
    ])

    # Right horizontal barplot (SE1..SE9 top-to-bottom)
    bar_vals = np.array([0.62, 0.74, 0.49, 0.75, 0.70, 0.53, 0.89, 0.74, 0.51])
    bar_stars = ["****", "****", "**", "****", "****", "***", "****", "****", "***"]

    # Panel d boxplot points (4 cohorts x 9 SEs)
    d_vals = np.array([
        [0.75, 0.71, 0.62, 0.80, 0.74, 0.73, 0.69, 0.72, 0.67],  # Cohort 0 (n=1,000)
        [0.56, 0.66, 0.71, 0.73, 0.41, 0.21, 0.94, 0.78, 0.72],  # Cohort 1 (n=7)
        [0.62, 0.74, 0.49, 0.75, 0.70, 0.52, 0.87, 0.74, 0.50],  # Cohort 2 (n=42)
        [0.78, 0.67, 0.53, 0.80, 0.76, 0.32, 0.84, 0.81, 0.52],  # Cohort 3 (n=42)
    ])
    cohort_ns = ["$n = 1{,}000$", "$n = 7$", "$n = 42$", "$n = 42$"]
    upset_rows = ["合成整体", "整体观测", "单元采样", "空间网格"]
    # Active dots per column (row indices: 0=top .. 3=bottom)
    upset_cols = [[0, 2], [1, 2], [1, 3], [0, 3]]

    # Exact figure size calibrated so tight-cropped output matches 1536x853 (AR=1.801)
    fig = plt.figure(figsize=(12.2, 7.4), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Manual axes layout calibrated to reference image normalized bounds
    # ------------------------------------------------------------------
    strip_x0, strip_w = 0.084, 0.020
    mat_x0, mat_w = 0.107, 0.296
    bar_x0, bar_w = 0.411, 0.172

    mat_y0, mat_h = 0.245, 0.435
    top_y0, top_h = 0.692, 0.120

    ax_top = fig.add_axes([mat_x0, top_y0, mat_w, top_h])
    ax_strip = fig.add_axes([strip_x0, mat_y0, strip_w, mat_h])
    ax_mat = fig.add_axes([mat_x0, mat_y0, mat_w, mat_h])
    ax_bar = fig.add_axes([bar_x0, mat_y0, bar_w, mat_h])
    ax_leg_b = fig.add_axes([bar_x0 - 0.004, top_y0, bar_w + 0.045, top_h + 0.012])

    d_x0, d_w = 0.678, 0.214
    d_y0, d_h = 0.305, 0.530
    up_y0, up_h = 0.130, 0.165

    ax_d = fig.add_axes([d_x0, d_y0, d_w, d_h])
    ax_up = fig.add_axes([d_x0, up_y0, d_w, up_h])
    ax_leg_d = fig.add_axes([d_x0 + d_w + 0.012, d_y0 + 0.060, 0.075, d_h - 0.145])

    # Panel labels & titles (figure coords)
    fig.text(0.036, 0.892, "b", fontsize=17, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(
        mat_x0 + mat_w * 0.5,
        0.878,
        "配对整体观测与空间网格中\nSE 特征水平的一致性",
        fontsize=11.5,
        ha="center",
        va="center",
        color="#111111",
        linespacing=1.35,
    )

    fig.text(0.598, 0.892, "d", fontsize=17, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(
        d_x0 + d_w * 0.5,
        0.885,
        "空间解混评估模型的\n重构性能对比",
        fontsize=11.5,
        ha="center",
        va="center",
        color="#111111",
        linespacing=1.35,
    )

    # ------------------------------------------------------------------
    # Panel b - Top sample count barplot
    # ------------------------------------------------------------------
    xs = np.arange(8)
    ax_top.bar(xs, sample_counts, width=0.84, color=top_color, edgecolor="none", zorder=2)
    ax_top.set_xlim(-0.58, 7.58)
    ax_top.set_ylim(0, 49)
    ax_top.set_yticks([0, 20, 40])
    ax_top.tick_params(axis="y", labelsize=9.5, length=3.5, width=0.85, color="#111111", pad=3)
    ax_top.set_xticks([])
    ax_top.set_ylabel("样本\n数量", fontsize=10.2, color="#111111", labelpad=5, rotation=0, va="center", ha="right")
    for sp in ax_top.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    # ------------------------------------------------------------------
    # Panel b - Left SE color strip
    # ------------------------------------------------------------------
    for i, c in enumerate(se_colors):
        # Row 0 (SE1) at top (y=8.5..9.5), row 8 (SE9) at bottom (y=0.5..1.5)
        y_bot = 8 - i
        ax_strip.add_patch(
            mpatches.Rectangle((0, y_bot), 1.0, 1.0, facecolor=c, edgecolor="none")
        )
    ax_strip.set_xlim(0, 1)
    ax_strip.set_ylim(0, 9)
    ax_strip.set_xticks([])
    ax_strip.set_yticks(np.arange(0.5, 9.0, 1.0))
    ax_strip.set_yticklabels(se_labels[::-1], fontsize=10.5, color="#111111")
    ax_strip.tick_params(axis="y", length=0, pad=5)
    for sp in ax_strip.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    # ------------------------------------------------------------------
    # Panel b - Center bubble matrix
    # ------------------------------------------------------------------
    # Diameter proportional to r (consistent with legend 0.25 / 0.50 / 0.75)
    bubble_scale = 30.5  # marker diameter in pts at r=1.0
    for r_idx in range(9):
        y_pos = 8 - r_idx
        for c_idx in range(8):
            rv = r_mat[r_idx, c_idx]
            d_pt = max(rv * bubble_scale, 2.2)
            ax_mat.scatter(
                c_idx,
                y_pos,
                s=d_pt ** 2,
                color=bar_color,
                edgecolors="none",
                alpha=1.0,
                zorder=3,
            )

    ax_mat.set_xlim(-0.58, 7.58)
    ax_mat.set_ylim(-0.5, 8.5)
    ax_mat.set_yticks([])
    ax_mat.set_xticks(xs)
    ax_mat.set_xticklabels(
        col_labels,
        rotation=42,
        ha="right",
        va="top",
        rotation_mode="anchor",
        fontsize=10.0,
        color="#111111",
    )
    ax_mat.tick_params(axis="x", length=0, pad=5)
    for sp in ax_mat.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    # ------------------------------------------------------------------
    # Panel b - Top-right legend (r bubble size + significance key)
    # ------------------------------------------------------------------
    ax_leg_b.set_xlim(0, 1)
    ax_leg_b.set_ylim(0, 1)
    ax_leg_b.axis("off")

    ax_leg_b.text(0.01, 0.70, "$r$", fontsize=10.5, va="center", ha="left", color="#111111")
    leg_specs = [
        (0.11, 0.25, "0.25", 0.16),
        (0.37, 0.50, "0.50", 0.45),
        (0.68, 0.75, "0.75", 0.79),
    ]
    for cx, rv, lbl, tx in leg_specs:
        d_pt = rv * bubble_scale * 0.92
        ax_leg_b.scatter([cx], [0.70], s=d_pt ** 2, color="#111111", edgecolors="none", clip_on=False)
        ax_leg_b.text(tx, 0.70, lbl, fontsize=9.8, va="center", ha="left", color="#111111")

    ax_leg_b.text(0.01, 0.36, "**$P < 0.01$", fontsize=9.5, va="center", ha="left", color="#111111")
    ax_leg_b.text(0.45, 0.36, "***$P < 0.001$", fontsize=9.5, va="center", ha="left", color="#111111")
    ax_leg_b.text(0.01, 0.10, "****$P < 0.0001$", fontsize=9.5, va="center", ha="left", color="#111111")

    # ------------------------------------------------------------------
    # Panel b - Right horizontal barplot
    # ------------------------------------------------------------------
    ys = np.arange(9)[::-1]  # SE1 at y=8 .. SE9 at y=0
    ax_bar.barh(ys, bar_vals, height=0.84, color=bar_color, edgecolor="none", zorder=2)
    for y_pos, val, star in zip(ys, bar_vals, bar_stars):
        ax_bar.text(
            val + 0.03,
            y_pos - 0.05,
            star,
            fontsize=11.0,
            va="center",
            ha="left",
            color="#111111",
        )

    ax_bar.set_xlim(0, 1.24)
    ax_bar.set_ylim(-0.5, 8.5)
    ax_bar.set_yticks([])
    xticks_b = [0.0, 0.25, 0.50, 0.75, 1.00]
    ax_bar.set_xticks(xticks_b)
    ax_bar.set_xticklabels(
        ["0", "0.25", "0.50", "0.75", "1.00"],
        rotation=42,
        ha="right",
        va="top",
        rotation_mode="anchor",
        fontsize=9.8,
        color="#111111",
    )
    ax_bar.tick_params(axis="x", length=0, pad=5)
    ax_bar.set_xlabel(
        "皮尔逊相关系数 ($r$)\n($n = 42$ 个样本)",
        fontsize=10.2,
        color="#111111",
        labelpad=7,
    )
    for sp in ax_bar.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    # ------------------------------------------------------------------
    # Panel d - Boxplot + jittered SE points + NS brackets
    # ------------------------------------------------------------------
    rng = np.random.default_rng(2026)
    positions = np.arange(4)

    bp = ax_d.boxplot(
        [d_vals[i] for i in range(4)],
        positions=positions,
        widths=0.46,
        showfliers=False,
        showcaps=False,
        patch_artist=True,
        medianprops=dict(color="#111111", linewidth=1.35),
        boxprops=dict(facecolor="#FFFFFF", edgecolor="#111111", linewidth=1.2),
        whiskerprops=dict(color="#111111", linewidth=1.15),
        zorder=2,
    )
    for patch in bp["boxes"]:
        patch.set_facecolor("#FFFFFF")

    # Deterministic slight horizontal jitter matching original scatter spread
    fixed_jitter = np.array([
        [-0.08, 0.04, 0.09, 0.02, -0.05, 0.06, -0.09, -0.01, 0.03],
        [0.06, -0.03, -0.06, -0.04, -0.05, -0.04, -0.08, 0.05, 0.08],
        [0.05, -0.04, -0.08, 0.03, 0.00, 0.07, -0.09, -0.03, -0.06],
        [0.02, 0.04, -0.02, -0.01, 0.07, -0.01, -0.03, 0.08, 0.03],
    ])
    for c_idx in range(4):
        xj = positions[c_idx] + fixed_jitter[c_idx] + rng.uniform(-0.015, 0.015, size=9)
        for s_idx in range(9):
            ax_d.scatter(
                xj[s_idx],
                d_vals[c_idx, s_idx],
                s=34,
                color=se_colors[s_idx],
                edgecolors="none",
                zorder=4,
            )

    # NS significance brackets (col 0 vs 1, 2, 3)
    bracket_specs = [
        (0, 1, 0.99, 0.035),
        (0, 2, 1.13, 0.035),
        (0, 3, 1.27, 0.035),
    ]
    for x1, x2, y_top, tick_h in bracket_specs:
        ax_d.plot(
            [x1, x1, x2, x2],
            [y_top - tick_h, y_top, y_top, y_top - tick_h],
            color="#222222",
            linewidth=0.95,
            clip_on=False,
        )
        ax_d.text(
            (x1 + x2) * 0.5,
            y_top + 0.022,
            "NS",
            fontsize=9.8,
            ha="center",
            va="bottom",
            color="#111111",
        )

    ax_d.set_xlim(-0.55, 3.55)
    ax_d.set_ylim(-1.08, 1.38)
    ax_d.set_yticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax_d.tick_params(axis="y", labelsize=9.8, length=3.5, width=0.85, color="#111111", pad=4)
    ax_d.set_xticks([])
    ax_d.set_ylabel(
        "SE 特征水平一致性\n（皮尔逊相关系数）",
        fontsize=10.5,
        color="#111111",
        labelpad=6,
    )
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["bottom"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["left"].set_color("#111111")

    # ------------------------------------------------------------------
    # Panel d - UpSet intersection matrix below boxplot
    # ------------------------------------------------------------------
    for r_idx in range(4):
        # Row 0 (top, y=3..4) light gray; row 1 white; row 2 light gray; row 3 white
        bg = "#EAEBEC" if (r_idx % 2 == 0) else "#FFFFFF"
        y_bot = 3 - r_idx
        ax_up.add_patch(
            mpatches.Rectangle((-0.55, y_bot), 4.10, 1.0, facecolor=bg, edgecolor="none", zorder=0)
        )

    for c_idx, active_rows in enumerate(upset_cols):
        y_pts = [3 - r + 0.5 for r in active_rows]
        ax_up.plot(
            [c_idx, c_idx],
            [min(y_pts), max(y_pts)],
            color="#222222",
            linewidth=1.35,
            zorder=2,
        )
        ax_up.scatter(
            [c_idx] * len(y_pts),
            y_pts,
            s=82,
            color="#222222",
            edgecolors="none",
            zorder=3,
        )

    ax_up.set_xlim(-0.55, 3.55)
    ax_up.set_ylim(0, 4)
    ax_up.set_yticks([3.5, 2.5, 1.5, 0.5])
    ax_up.set_yticklabels(upset_rows, fontsize=9.8, color="#111111")
    ax_up.tick_params(axis="y", length=0, pad=6)
    ax_up.set_xticks(positions)
    ax_up.set_xticklabels(cohort_ns, fontsize=9.5, color="#111111")
    ax_up.tick_params(axis="x", length=0, pad=6)
    ax_up.set_xlabel("配对样本队列", fontsize=10.5, color="#111111", labelpad=7)
    for sp in ax_up.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    # ------------------------------------------------------------------
    # Panel d - Right SE legend
    # ------------------------------------------------------------------
    ax_leg_d.set_xlim(0, 1)
    ax_leg_d.set_ylim(0, 9)
    ax_leg_d.axis("off")
    for i, (lbl, col) in enumerate(zip(se_labels, se_colors)):
        y_pos = 8.4 - i * 0.92
        ax_leg_d.scatter([0.16], [y_pos], s=42, color=col, edgecolors="none", zorder=3)
        ax_leg_d.text(0.36, y_pos, lbl, fontsize=10.0, va="center", ha="left", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
