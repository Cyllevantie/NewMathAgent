# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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


def _build_colormap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        c_low = pal[0]
        c_high = pal[1] if len(pal) > 1 else "#D62728"
        if len(pal) >= 3 and c_low.lower() == c_high.lower():
            c_high = pal[2]
        return LinearSegmentedColormap.from_list(
            "theme_diverging",
            [c_low, "#F7F5F4", c_high],
            N=512,
        )

    stops = [
        (0.00, "#0C3463"),
        (0.14, "#134B86"),
        (0.28, "#347AB5"),
        (0.41, "#8FC1DC"),
        (0.50, "#F7F5F4"),
        (0.59, "#F5C8AB"),
        (0.72, "#DC765B"),
        (0.86, "#9C182B"),
        (1.00, "#680621"),
    ]
    return LinearSegmentedColormap.from_list("ref_cell_rdbu", stops, N=512)


def _generate_correlation_matrix(seed=202604):
    rng = np.random.default_rng(seed)

    # 11 modules M1..M11 summing to N=323 features (matching reference boundaries)
    sizes = [43, 60, 35, 24, 28, 24, 21, 21, 25, 21, 21]
    n_mod = len(sizes)
    bounds = np.zeros(n_mod + 1, dtype=int)
    bounds[1:] = np.cumsum(sizes)
    n_total = int(bounds[-1])

    # Shared feature-level stripes (makes column/row plaid patterns continuous across blocks)
    g1 = np.zeros(n_total)
    g2 = np.zeros(n_total)
    for m in range(n_mod):
        s, e = bounds[m], bounds[m + 1]
        raw1 = rng.normal(0.0, 1.0, e - s)
        raw2 = rng.normal(0.0, 1.0, e - s)
        # Mild grouping of a few adjacent features for authentic clustered stripes
        kernel = np.array([0.2, 0.6, 0.2])
        raw1 = np.convolve(np.pad(raw1, 1, mode="edge"), kernel, mode="valid")
        raw2 = np.convolve(np.pad(raw2, 1, mode="edge"), kernel, mode="valid")
        # Emphasize central high-intensity band inside M4
        if m == 3:
            idx = np.linspace(-1.0, 1.0, e - s)
            raw1 += 0.9 * np.exp(-3.2 * idx ** 2)
        raw1 = (raw1 - raw1.mean()) / (raw1.std() + 1e-8)
        raw2 = (raw2 - raw2.mean()) / (raw2.std() + 1e-8)
        g1[s:e] = raw1
        g2[s:e] = raw2

    # Block specification: (base, global_stripe_amp, pair_stripe_amp, noise_amp)
    # Upper triangle (i < j), mirrored symmetrically
    block_spec = {
        # M1
        (0, 1): (-0.48, 0.72, 0.48, 0.16),
        (0, 2): (-0.32, 0.72, 0.50, 0.16),
        (0, 3): (-0.34, 0.52, 0.24, 0.12),
        (0, 4): (1.52, 0.20, 0.18, 0.11),
        (0, 5): (1.82, 0.04, 0.04, 0.04),
        (0, 6): (-1.80, 0.05, 0.04, 0.05),
        (0, 7): (-1.82, 0.04, 0.04, 0.04),
        (0, 8): (-1.76, 0.05, 0.04, 0.06),
        (0, 9): (-1.66, 0.08, 0.06, 0.08),
        (0, 10): (-0.10, 0.58, 0.44, 0.18),
        # M2
        (1, 2): (0.04, 0.66, 0.48, 0.22),
        (1, 3): (0.38, 0.58, 0.36, 0.16),
        (1, 4): (0.20, 0.70, 0.54, 0.22),
        (1, 5): (0.06, 0.70, 0.50, 0.22),
        (1, 6): (-0.64, 0.66, 0.48, 0.18),
        (1, 7): (-0.56, 0.64, 0.46, 0.18),
        (1, 8): (0.88, 0.60, 0.46, 0.18),
        (1, 9): (-0.18, 0.72, 0.52, 0.22),
        (1, 10): (-0.34, 0.48, 0.34, 0.14),
        # M3
        (2, 3): (-0.30, 0.50, 0.32, 0.14),
        (2, 4): (1.80, 0.04, 0.04, 0.04),
        (2, 5): (0.34, 0.72, 0.54, 0.22),
        (2, 6): (-0.76, 0.66, 0.50, 0.18),
        (2, 7): (-0.62, 0.66, 0.48, 0.18),
        (2, 8): (0.14, 0.70, 0.50, 0.22),
        (2, 9): (1.76, 0.06, 0.05, 0.06),
        (2, 10): (-1.12, 0.42, 0.28, 0.13),
        # M4
        (3, 4): (-0.26, 0.50, 0.34, 0.14),
        (3, 5): (-0.38, 0.50, 0.32, 0.14),
        (3, 6): (0.30, 0.48, 0.28, 0.14),
        (3, 7): (0.34, 0.50, 0.30, 0.14),
        (3, 8): (0.18, 0.52, 0.34, 0.16),
        (3, 9): (-0.24, 0.48, 0.30, 0.14),
        (3, 10): (-0.32, 0.46, 0.28, 0.13),
        # M5
        (4, 5): (1.82, 0.04, 0.04, 0.04),
        (4, 6): (-1.78, 0.05, 0.05, 0.05),
        (4, 7): (-1.78, 0.05, 0.05, 0.05),
        (4, 8): (-0.44, 0.66, 0.48, 0.20),
        (4, 9): (0.72, 0.66, 0.48, 0.18),
        (4, 10): (-1.06, 0.44, 0.30, 0.15),
        # M6
        (5, 6): (-1.82, 0.04, 0.04, 0.04),
        (5, 7): (-1.82, 0.04, 0.04, 0.04),
        (5, 8): (-1.80, 0.05, 0.04, 0.05),
        (5, 9): (-0.36, 0.68, 0.52, 0.20),
        (5, 10): (-1.14, 0.42, 0.28, 0.14),
        # M7
        (6, 7): (1.82, 0.04, 0.04, 0.04),
        (6, 8): (1.80, 0.05, 0.04, 0.05),
        (6, 9): (0.38, 0.70, 0.52, 0.22),
        (6, 10): (0.74, 0.56, 0.38, 0.18),
        # M8
        (7, 8): (1.80, 0.05, 0.04, 0.05),
        (7, 9): (-0.28, 0.70, 0.52, 0.22),
        (7, 10): (0.30, 0.62, 0.46, 0.20),
        # M9
        (8, 9): (0.90, 0.60, 0.46, 0.18),
        (8, 10): (-0.30, 0.50, 0.36, 0.15),
        # M10
        (9, 10): (-0.42, 0.48, 0.34, 0.14),
    }

    mat = np.zeros((n_total, n_total), dtype=float)

    for i in range(n_mod):
        si, ei = bounds[i], bounds[i + 1]
        hi = ei - si
        # Diagonal blocks: saturated deep crimson with rare tiny speckles
        diag_blk = 1.65 + rng.normal(0.0, 0.14, (hi, hi))
        if i in (1, 10):
            speckles = rng.random((hi, hi)) < 0.015
            diag_blk[speckles] = rng.uniform(-0.2, 0.4, int(speckles.sum()))
        diag_blk = 0.5 * (diag_blk + diag_blk.T)
        mat[si:ei, si:ei] = diag_blk

        for j in range(i + 1, n_mod):
            sj, ej = bounds[j], bounds[j + 1]
            hj = ej - sj
            base, g_amp, p_amp, n_amp = block_spec[(i, j)]

            # Continuous stripe component from global profiles
            if (i, j) in ((0, 3), (1, 3), (2, 3), (3, 4), (3, 5), (3, 6), (3, 7), (3, 8), (3, 9), (3, 10)):
                # M4 shows particularly crisp horizontal/vertical band pattern across rows/cols
                sign_m = -1.0 if base < 0 else 1.0
                if i == 3:
                    stripe = g_amp * (0.35 * g1[si:ei, None] + sign_m * 0.85 * g1[None, sj:ej])
                else:
                    stripe = g_amp * (0.35 * g1[si:ei, None] + sign_m * 0.85 * g1[None, sj:ej])
            else:
                stripe = g_amp * (0.62 * g1[si:ei, None] + 0.62 * g2[None, sj:ej])

            # Pair-specific sharp row/column lines (authentic barcode plaid texture)
            u_r = rng.normal(0.0, 1.0, hi)
            v_c = rng.normal(0.0, 1.0, hj)
            # Occasional strong feature-specific outlier line
            u_r[rng.random(hi) < 0.12] *= 1.8
            v_c[rng.random(hj) < 0.12] *= 1.8
            pair_stripe = p_amp * (0.72 * u_r[:, None] + 0.72 * v_c[None, :])

            noise = rng.normal(0.0, n_amp, (hi, hj))
            blk = base + stripe + pair_stripe + noise

            # Specific visual refinement: M1-M5 has dashed horizontal/vertical light streaks
            if (i, j) == (0, 4):
                row_sel = rng.random(hi) < 0.14
                col_sel = rng.random(hj) < 0.12
                blk[row_sel, :] -= rng.uniform(0.35, 0.95, (int(row_sel.sum()), hj))
                blk[:, col_sel] -= rng.uniform(0.30, 0.85, (hi, int(col_sel.sum())))

            # Specific visual refinement: M1-M2/M1-M3/M1-M4 dark edge flanking in M1-M4
            if (i, j) == (0, 3):
                prof = np.exp(-3.5 * np.linspace(-1.0, 1.0, hj) ** 2)
                blk += 0.55 * prof[None, :] - 0.18

            # M5-M9 has blue-dominant interior with crisp red speckles/bands on right side
            if (i, j) == (4, 8):
                blk[:, hj // 2:] += 0.42
                blk[:, : hj // 2] -= 0.42

            # M6-M10 dark left/right streaks
            if (i, j) == (5, 9):
                blk += 0.18 * (rng.normal(0.0, 1.0, (1, hj)) > 0.7)

            # M2-M4 has crisp bright crimson/peach/white plaid with minimal dark blue
            if (i, j) == (1, 3):
                blk = np.maximum(blk, -0.42)

            mat[si:ei, sj:ej] = blk
            mat[sj:ej, si:ei] = blk.T

    # Symmetric clip to [-1, 1] matching saturated Z-score display range
    mat = np.clip(mat, -1.0, 1.0)
    return mat, bounds, n_total


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    mat, bounds, n_total = _generate_correlation_matrix(seed=202604)
    cmap = _build_colormap()

    # Exact aspect ratio of reference (945 x 1001, AR = 0.944)
    fig_w, fig_h = 5.67, 6.006
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # White corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", ha="left", va="bottom")
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", ha="right", va="top")

    # Main square heatmap axis
    left = 0.125
    width = 0.823
    height = width * (fig_w / fig_h)
    bottom = 0.120
    ax = fig.add_axes([left, bottom, width, height])

    ax.imshow(
        mat,
        cmap=cmap,
        vmin=-1.0,
        vmax=1.0,
        aspect="equal",
        origin="upper",
        interpolation="nearest",
        extent=[0, n_total, n_total, 0],
    )

    # Crisp pale thin diagonal line (exact self-correlation diagonal)
    ax.plot([0, n_total], [0, n_total], color="#EBE7E9", lw=0.72, solid_capstyle="butt", zorder=3)

    # Solid black module boundary gridlines
    for b in bounds[1:-1]:
        ax.axhline(b, color="#0A0A0A", lw=0.85, zorder=4)
        ax.axvline(b, color="#0A0A0A", lw=0.85, zorder=4)

    # Outer black frame
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#0A0A0A")
        sp.set_linewidth(0.95)
        sp.set_zorder(5)

    # Module labels M1..M11 centered vertically in each block
    y_centers = 0.5 * (bounds[:-1] + bounds[1:])
    y_labels = [f"M{i + 1}" for i in range(len(y_centers))]
    ax.set_yticks(y_centers)
    ax.set_yticklabels(y_labels, fontsize=12.8, color="#000000")
    ax.tick_params(axis="y", length=0, pad=5)

    # X-axis ticks 0, 50, 100, 150, 200, 250, 300
    x_ticks = [0, 50, 100, 150, 200, 250, 300]
    ax.set_xticks(x_ticks)
    ax.set_xticklabels([str(v) for v in x_ticks], fontsize=11.5, color="#000000")
    ax.tick_params(axis="x", direction="out", length=3.2, width=0.85, pad=3.5, color="#000000")

    ax.set_xlim(0, n_total)
    ax.set_ylim(n_total, 0)

    # Title directly above matrix
    ax.set_title(
        "局部相关性（按模块排序的指标）",
        fontsize=15.8,
        color="#000000",
        pad=8.0,
        loc="center",
    )

    # Panel letter F in top-left corner
    fig.text(
        0.042,
        0.968,
        "F",
        fontsize=28.0,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    # X-axis title centered beneath ticks (around 150)
    fig.text(
        left + width * 0.468,
        0.052,
        "指标",
        fontsize=14.6,
        color="#000000",
        ha="center",
        va="center",
    )

    # Bottom-right inline horizontal colorbar legend
    cbar_left = left + width * 0.785
    cbar_width = width * 0.215
    cbar_bottom = 0.038
    cbar_height = 0.036
    cax = fig.add_axes([cbar_left, cbar_bottom, cbar_width, cbar_height])

    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, extent=[0, 1, 0, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)

    # Inside-bar low/high labels
    cax.text(
        0.040,
        0.50,
        "低",
        fontsize=10.5,
        color="#FFFFFF",
        fontweight="bold",
        ha="left",
        va="center",
    )
    cax.text(
        0.960,
        0.50,
        "高",
        fontsize=10.5,
        color="#FFFFFF",
        fontweight="bold",
        ha="right",
        va="center",
    )

    # Z-score caption directly left of colorbar
    fig.text(
        cbar_left - 0.008,
        cbar_bottom + cbar_height * 0.50,
        "Z 分数",
        fontsize=11.8,
        color="#000000",
        ha="right",
        va="center",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
