import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.lines import Line2D
import numpy as np
from scipy.ndimage import gaussian_filter, zoom

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmap():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_active = bool(env_pal or env_custom)

    # Native publication colors sampled from reference figure
    native_dark = ["#C85296", "#009E73", "#DC6B19", "#1B78B4"]
    native_light = ["#ECC9DC", "#AEE6D5", "#F7CEAC", "#A6D0EB"]
    native_star = "#E31A1C"

    if recolor_active:
        pal = list(get_palette("auto"))
        # Ensure at least 5 distinct colors
        while len(pal) < 5:
            pal.extend(pal)
        dark_cols = pal[:4]
        star_col = pal[4] if len(pal) > 4 else "#D62728"
        # Light tint blended with white for feedforward/baseline
        light_cols = []
        for hx in dark_cols:
            rgba = matplotlib.colors.to_rgb(hx)
            blended = tuple(0.38 * c + 0.62 * 1.0 for c in rgba)
            light_cols.append(matplotlib.colors.to_hex(blended))
    else:
        dark_cols = native_dark
        light_cols = native_light
        star_col = native_star

    if env_cmap:
        cmap_name = env_cmap
        cmap = plt.get_cmap(cmap_name)
    else:
        cmap = plt.get_cmap("viridis")

    return dark_cols, light_cols, star_col, cmap, recolor_active


def _build_heatmap_field(col_idx, seed):
    """Construct smooth 2D accuracy field matching the discrete grid structure."""
    rng = np.random.default_rng(seed)
    n_y = 10 if col_idx < 2 else 9
    n_x = 21  # buffer length 0..100 step 5

    if col_idx == 0:
        base_rows = np.array([
            [27.0, 29.5, 29.8, 30.0, 30.0, 30.0, 30.2, 30.0, 30.0, 29.8, 29.8],
            [59.5, 64.5, 64.8, 65.2, 65.8, 66.0, 66.4, 66.5, 66.3, 66.1, 65.9],
            [82.8, 87.8, 88.2, 88.4, 89.2, 89.3, 89.2, 89.0, 89.0, 89.2, 89.0],
            [88.6, 92.2, 92.8, 93.2, 93.4, 93.4, 93.3, 93.2, 92.9, 92.1, 91.9],
            [89.4, 94.2, 94.5, 94.8, 95.3, 94.8, 94.8, 94.7, 94.6, 94.5, 94.5],
            [89.8, 94.8, 95.0, 95.1, 95.4, 96.2, 96.2, 95.9, 95.8, 95.7, 95.7],
            [90.1, 94.9, 95.4, 95.9, 96.2, 96.5, 96.6, 96.3, 96.2, 96.1, 96.1],
            [90.4, 95.1, 96.1, 96.5, 96.8, 97.0, 97.1, 97.0, 97.0, 96.9, 96.9],
            [90.5, 95.4, 96.7, 97.0, 97.2, 97.2, 97.3, 97.2, 97.2, 97.2, 97.2],
            [90.6, 95.6, 97.0, 97.2, 97.3, 97.3, 97.4, 97.3, 97.3, 97.3, 97.3],
        ])
        # Refine contour around I=(38, y_idx=5 -> 40), II=(50, y_idx=7 -> 100)
        pts_i = (38.0, 5.0)
        pts_ii = (50.0, 7.0)
        contour_level = 95.3
        # Explicit smooth dashed boundary matching reference visual
        cx = np.array([9.0, 8.8, 9.2, 8.5, 9.5, 19.0, 29.0, 35.0, 38.0, 45.0, 55.0, 68.0, 85.0, 100.0])
        cy = np.array([9.0, 8.1, 7.1, 6.2, 5.7, 5.55, 5.4, 5.2, 4.95, 5.65, 5.7, 5.82, 5.85, 5.85])
    elif col_idx == 1:
        base_rows = np.array([
            [27.0, 31.8, 32.0, 32.0, 32.2, 32.0, 31.8, 31.0, 31.0, 30.8, 30.6],
            [58.5, 70.6, 71.2, 71.0, 70.8, 71.2, 70.9, 70.2, 69.5, 69.0, 68.6],
            [79.8, 95.8, 96.6, 96.8, 96.4, 97.0, 96.9, 96.6, 96.0, 95.4, 95.2],
            [81.4, 96.8, 97.8, 97.5, 97.6, 98.2, 97.8, 97.4, 97.2, 97.1, 97.0],
            [82.0, 97.5, 98.4, 98.9, 98.8, 98.9, 98.8, 98.7, 98.6, 98.6, 98.6],
            [85.8, 97.8, 98.8, 98.9, 99.1, 99.2, 99.1, 99.1, 99.0, 99.0, 99.0],
            [87.6, 98.2, 99.0, 99.2, 99.2, 99.3, 99.3, 99.2, 99.2, 99.2, 99.2],
            [88.8, 98.4, 99.1, 99.2, 99.3, 99.3, 99.3, 99.3, 99.2, 99.2, 99.2],
            [87.0, 98.6, 99.1, 99.3, 99.3, 99.3, 99.3, 99.3, 99.3, 99.3, 99.3],
            [83.5, 98.5, 99.1, 99.3, 99.3, 99.3, 99.3, 99.3, 99.3, 99.3, 99.3],
        ])
        pts_i = (26.0, 4.0)
        pts_ii = (38.0, 6.0)
        contour_level = 98.6
        cx = np.array([15.0, 11.0, 11.5, 6.0, 7.0, 12.0, 21.0, 26.0, 34.0, 40.0, 47.0, 52.0, 68.0, 86.0, 100.0])
        cy = np.array([9.0, 8.2, 7.4, 6.6, 5.9, 4.9, 4.2, 3.9, 4.5, 4.65, 4.6, 4.15, 4.35, 4.62, 4.78])
    elif col_idx == 2:
        base_rows = np.array([
            [59.5, 64.5, 63.2, 64.5, 62.8, 64.2, 64.8, 63.6, 62.5, 62.4, 62.0],
            [64.5, 84.0, 87.8, 87.6, 86.8, 88.2, 86.8, 85.4, 84.2, 84.0, 84.5],
            [65.5, 85.8, 89.2, 90.2, 89.8, 90.4, 89.4, 88.5, 87.6, 88.4, 88.6],
            [65.2, 86.0, 88.6, 89.4, 90.6, 90.4, 90.6, 90.4, 90.5, 90.2, 89.2],
            [68.0, 86.5, 89.0, 90.6, 90.8, 90.8, 90.9, 90.8, 90.8, 90.6, 90.5],
            [68.2, 86.8, 89.0, 90.6, 90.9, 90.9, 90.9, 90.8, 90.8, 90.8, 90.6],
            [68.4, 86.2, 88.8, 90.5, 90.8, 90.8, 90.8, 90.8, 90.7, 90.6, 90.4],
            [68.0, 85.6, 87.8, 88.8, 87.8, 87.8, 88.0, 88.2, 88.6, 88.6, 88.6],
            [66.2, 85.4, 88.2, 88.6, 87.2, 87.0, 87.2, 88.4, 88.6, 88.5, 87.2],
        ])
        pts_i = (28.0, 2.0)
        pts_ii = (38.0, 3.0)
        contour_level = 88.5
        cx = np.array([72.0, 72.0, 68.0, 56.0, 42.0, 35.0, 26.0, 21.0, 17.5, 22.0, 21.5, 28.0, 39.0, 52.0, 72.0, 92.0, 100.0])
        cy = np.array([8.0, 6.7, 6.3, 6.45, 6.3, 6.65, 6.1, 5.2, 4.0, 2.8, 2.1, 1.9, 2.25, 2.35, 2.6, 3.15, 3.35])
    else:
        base_rows = np.array([
            [44.2, 46.2, 51.2, 50.8, 50.0, 49.6, 49.4, 49.5, 50.1, 51.0, 50.8],
            [61.5, 68.8, 69.8, 67.2, 67.0, 69.8, 70.6, 70.5, 68.6, 68.8, 68.6],
            [62.8, 68.6, 70.2, 68.8, 68.8, 68.8, 68.9, 69.0, 68.9, 68.9, 68.9],
            [63.8, 68.6, 68.4, 69.2, 69.6, 70.6, 69.6, 69.2, 68.8, 68.9, 69.0],
            [61.5, 68.8, 70.6, 68.8, 69.8, 68.9, 68.6, 68.8, 68.6, 67.6, 68.2],
            [60.8, 68.5, 70.5, 68.8, 68.8, 69.0, 69.8, 70.6, 69.0, 68.8, 68.6],
            [62.6, 68.5, 70.2, 68.9, 68.9, 69.0, 68.9, 68.8, 68.9, 68.9, 68.9],
            [64.2, 68.8, 69.8, 68.8, 68.8, 68.9, 68.9, 68.8, 68.9, 68.9, 68.9],
            [67.2, 68.6, 69.2, 68.8, 68.8, 68.9, 68.9, 68.8, 68.9, 68.9, 68.9],
        ])
        pts_i = (16.0, 2.0)
        pts_ii = (16.0, 3.0)
        contour_level = 68.0
        cx = np.array([5.5, 6.2, 6.0, 10.5, 9.8, 12.0, 8.2, 6.5, 11.2, 16.0, 22.0, 36.0, 52.0, 72.0, 88.0, 100.0])
        cy = np.array([8.0, 6.9, 5.8, 5.0, 4.2, 3.5, 2.8, 2.3, 2.0, 1.9, 1.95, 2.05, 2.25, 2.45, 2.15, 2.0])

    # Upsample smoothly to give crisp high-res continuous shading with gentle natural variation
    hi = zoom(base_rows, (16, 18), order=1)
    noise = gaussian_filter(rng.normal(0.0, 0.75, size=hi.shape), sigma=(5.0, 8.0))
    # Suppress noise in the bottom band so the horizontal gradient ramp stays crisp
    y_ramp = np.clip((np.linspace(0, 1, hi.shape[0]) - 0.18) / 0.3, 0.0, 1.0)[:, None]
    hi = np.clip(hi + noise * y_ramp, 0.0, 100.0)
    hi = gaussian_filter(hi, sigma=(1.2, 1.6))

    # Add subtle pixel-level variation on the top region so contours look authentic
    hi = np.clip(hi, 0.0, 100.0)
    return hi, n_y, pts_i, pts_ii, cx, cy, contour_level


def _build_training_curves(col_idx, seed):
    rng = np.random.default_rng(seed)
    if col_idx == 0:
        ep = np.arange(0, 40)
        main = 95.3 - 83.0 * np.exp(-ep / 0.85) + 0.6 * (1 - np.exp(-ep / 12.0))
        main += gaussian_filter(rng.normal(0, 0.25, size=ep.size), sigma=0.8)
        main = np.clip(main, 10.0, 96.5)
        main[0] = 10.2
        main_std = 1.6 * np.exp(-ep / 4.0) + 0.45
        base = 9.9 + 0.4 * (1 - np.exp(-ep / 10.0)) + rng.normal(0, 0.2, size=ep.size)
        base_std = np.full_like(ep, 0.6, dtype=float)
    elif col_idx == 1:
        ep = np.arange(0, 40)
        main = 98.8 - 84.0 * np.exp(-ep / 0.75) - 2.8 * np.exp(-ep / 9.5)
        main += gaussian_filter(rng.normal(0, 0.2, size=ep.size), sigma=0.8)
        main = np.clip(main, 10.0, 99.1)
        main[0] = 12.5
        main_std = 1.4 * np.exp(-ep / 3.5) + 0.35
        base = 33.2 - 18.0 * np.exp(-ep / 1.1) - 6.0 * np.exp(-ep / 16.0)
        base += gaussian_filter(rng.normal(0, 0.35, size=ep.size), sigma=1.1)
        base[0] = 11.2
        base_std = 1.1 * np.exp(-ep / 10.0) + 0.45
    elif col_idx == 2:
        ep = np.arange(0, 110)
        main = 89.2 - 80.0 * np.exp(-ep / 2.2) - 7.5 * np.exp(-ep / 48.0)
        main += gaussian_filter(rng.normal(0, 1.35, size=ep.size), sigma=1.0)
        main[0] = 6.2
        main[1:4] = np.array([53.0, 68.5, 74.5])
        main = np.clip(main, 5.0, 91.5)
        main_std = 2.6 * np.exp(-ep / 12.0) + 0.85
        # Subtle spikes early on mimicking real training variance
        main_std[18:24] += 1.4
        base = 44.5 - 37.5 * np.exp(-ep / 26.0)
        base += rng.normal(0, 1.35, size=ep.size)
        base[0] = 5.5
        base = np.clip(base, 4.0, 48.0)
        base_std = 2.8 * np.exp(-ep / 18.0) + 1.05
    else:
        ep = np.arange(0, 80)
        main = 69.5 - 61.0 * np.exp(-ep / 3.8) - 10.5 * np.exp(-ep / 28.0)
        main += rng.normal(0, 0.95, size=ep.size)
        main[0] = 5.2
        main[1:5] = np.array([38.0, 46.5, 49.0, 52.5])
        main = np.clip(main, 4.0, 71.0)
        main_std = 2.2 * np.exp(-ep / 14.0) + 0.75
        base = 36.8 - 30.5 * np.exp(-ep / 13.5)
        base += gaussian_filter(rng.normal(0, 0.75, size=ep.size), sigma=0.9)
        base[0] = 4.8
        base_std = 4.2 * np.exp(-ep / 15.0) + 0.95
    return ep, main, main_std, base, base_std


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    dark_cols, light_cols, star_col, cmap, _ = _resolve_colors_and_cmap()

    # Exact aspect ratio matching reference 722 x 463 (AR=1.5594)
    fig = plt.figure(figsize=(10.0, 6.41), facecolor="#FFFFFF")

    # Explicit normalized axes positions matching the reference layout
    x_starts = [0.068, 0.288, 0.508, 0.728]
    w_col = 0.174
    y_row_a, h_row_a = 0.742, 0.218
    y_row_b, h_row_b = 0.418, 0.206
    y_row_c, h_row_c = 0.088, 0.214

    y_ticks_a_list = [
        [0, 2, 5, 10, 20, 40, 60, 100, 150, 200],
        [0, 2, 5, 10, 20, 40, 60, 100, 150, 200],
        [0, 2, 5, 10, 20, 40, 60, 100, 128],
        [0, 2, 5, 10, 20, 40, 60, 100, 128],
    ]

    # Slightly tighter spacing on the right for colorbar
    x_starts = [0.068, 0.286, 0.504, 0.722]
    w_col = 0.170

    # --- ROW A: 2D accuracy heatmaps ---
    im_last = None
    for idx in range(4):
        ax = fig.add_axes([x_starts[idx], y_row_a, w_col, h_row_a])
        field, n_y, pts_i, pts_ii, cx, cy, _ = _build_heatmap_field(idx, seed=100 + idx * 17)
        im_last = ax.imshow(
            field,
            origin="lower",
            aspect="auto",
            extent=[0, 100, -0.5, n_y - 0.5],
            cmap=cmap,
            vmin=0,
            vmax=100,
            interpolation="bilinear",
            zorder=1,
        )
        # White dashed contour matching the high-accuracy boundary
        ax.plot(cx, cy, color="#FFFFFF", linestyle="--", linewidth=0.95, alpha=0.95, zorder=2)

        # Black markers I and II
        ax.scatter([pts_i[0], pts_ii[0]], [pts_i[1], pts_ii[1]], s=11, color="#111111", zorder=4, linewidths=0)
        ax.text(pts_i[0] - 3.8, pts_i[1] - 0.55, "I", fontsize=8.5, color="#111111",
                ha="right", va="center", zorder=5)
        ax.text(pts_ii[0] - 4.2, pts_ii[1] - 0.05, "II", fontsize=8.5, color="#111111",
                ha="right", va="center", zorder=5)

        ax.set_xlim(0, 100)
        ax.set_ylim(-0.5, n_y - 0.5)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xticklabels(["0", "25", "50", "75", "100"], fontsize=7.5)
        ax.set_yticks(np.arange(n_y))
        ax.set_yticklabels([str(v) for v in y_ticks_a_list[idx]], fontsize=7.5)
        ax.set_xlabel("状态缓冲长度 (%)", fontsize=8.5, labelpad=3.5)
        if idx == 0:
            ax.set_ylabel("记忆状态数", fontsize=8.5, labelpad=4.0)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#333333")
        ax.spines["bottom"].set_color("#333333")
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)
        ax.tick_params(axis="both", which="major", width=0.7, length=2.8, pad=2.5, colors="#222222")

    # Colorbar next to panel a4
    cax = fig.add_axes([x_starts[3] + w_col + 0.008, y_row_a, 0.011, h_row_a])
    cb = fig.colorbar(im_last, cax=cax)
    cb.set_ticks([0, 20, 40, 60, 80, 100])
    cb.ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=7.5)
    cb.set_label("准确率 (%)", fontsize=8.5, rotation=270, labelpad=12.5)
    cb.outline.set_linewidth(0.6)
    cb.outline.set_edgecolor("#444444")
    cb.ax.tick_params(width=0.65, length=2.2, pad=2.0, colors="#222222")

    # --- ROW B: Training curves ---
    b_xticks = [[0, 15, 30], [0, 15, 30], [0, 30, 60, 90], [0, 25, 50, 75]]
    b_xlims = [(-1.5, 41), (-1.5, 41), (-4.0, 113), (-3.0, 82)]
    b_ylims = [(3, 103), (3, 103), (0, 103), (0, 103)]

    for idx in range(4):
        ax = fig.add_axes([x_starts[idx], y_row_b, w_col, h_row_b])
        ep, main, main_std, base, base_std = _build_training_curves(idx, seed=200 + idx * 29)
        dc = dark_cols[idx]
        lc = light_cols[idx]

        # Shaded error bands
        ax.fill_between(ep, np.clip(main - main_std, 0, 100), np.clip(main + main_std, 0, 100),
                        color=dc, alpha=0.18, linewidth=0, zorder=1)
        ax.fill_between(ep, np.clip(base - base_std, 0, 100), np.clip(base + base_std, 0, 100),
                        color=lc, alpha=0.35, linewidth=0, zorder=1)

        # Curves
        ax.plot(ep, main, color=dc, linestyle="-", linewidth=1.35, zorder=3)
        ax.plot(ep, base, color=lc, linestyle="--", linewidth=1.05, zorder=2)

        ax.set_xlim(*b_xlims[idx])
        ax.set_ylim(*b_ylims[idx])
        ax.set_xticks(b_xticks[idx])
        ax.set_xticklabels([str(v) for v in b_xticks[idx]], fontsize=7.5)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=7.5)
        ax.set_xlabel("训练轮次", fontsize=8.5, labelpad=3.5)
        if idx == 0:
            ax.set_ylabel("准确率 (%)", fontsize=8.5, labelpad=4.0)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#333333")
        ax.spines["bottom"].set_color("#333333")
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)
        ax.tick_params(axis="both", which="major", width=0.7, length=2.8, pad=2.5, colors="#222222")

        if idx == 3:
            handles = [
                Line2D([0], [0], color="#8E9499", lw=1.25, ls="-", label="DMP模型"),
                Line2D([0], [0], color="#8E9499", lw=1.0, ls="--", label="基线模型"),
            ]
            ax.legend(handles=handles, loc="upper right", frameon=False,
                      fontsize=7.6, handlelength=1.8, handletextpad=0.5, borderaxespad=0.35,
                      bbox_to_anchor=(0.98, 0.96))

    # --- ROW C: Accuracy vs Parameter Scale M (log x-axis) ---
    # Each entry: (x_M, y_acc, kind, label, dx_pt, dy_pt, ha, va)
    # kind: 'light' (feedforward), 'dark' (recurrent), 'star' (ours)
    row_c_data = [
        # Panel c0
        [
            (0.041, 40.8, "light", "前馈A", 5, 1.5, "left", "center"),
            (0.041, 72.5, "light", "前馈B", 5, 0, "left", "center"),
            (0.118, 72.0, "dark", "循环A", 5, 0, "left", "center"),
            (0.078, 94.0, "light", "双态", -1, -7.2, "center", "top"),
            (0.092, 95.5, "dark", "节律", 2, -7.5, "left", "top"),
            (0.148, 96.8, "dark", "延时", 0, 5.5, "center", "bottom"),
            (0.155, 94.8, "dark", "时控", 5.5, 2.5, "left", "center"),
            (0.160, 92.2, "dark", "自适", 5.5, -0.5, "left", "center"),
            (0.162, 90.2, "dark", "门控", 5.5, -6.0, "left", "center"),
            (0.060, 95.4, "star", "DMP(I)", 0, 6.2, "center", "bottom"),
            (0.100, 96.5, "star", "DMP(II)", -4, 6.2, "center", "bottom"),
        ],
        # Panel c1
        [
            (0.040, 58.6, "light", "前馈A", 5, -0.5, "left", "center"),
            (0.040, 88.2, "light", "前馈B", 5, -0.5, "left", "center"),
            (0.068, 93.0, "dark", "长程", 0, -7.2, "center", "top"),
            (0.118, 73.2, "dark", "循环A", 5, 0, "left", "center"),
            (0.080, 98.0, "dark", "双态", 9.0, 0.0, "left", "center"),
            (0.088, 97.2, "dark", "节律", 4.0, -8.5, "left", "top"),
            (0.156, 98.6, "dark", "时控", 0, 5.5, "center", "bottom"),
            (0.162, 97.2, "dark", "自适", 5.8, 1.8, "left", "center"),
            (0.165, 94.2, "dark", "门控", 5.8, -1.0, "left", "center"),
            (0.165, 91.2, "dark", "参控", 5.8, -3.8, "left", "center"),
            (0.050, 97.4, "star", "DMP(I)", -3.5, 6.2, "center", "bottom"),
            (0.073, 98.5, "star", "DMP(II)", 4.5, 6.2, "center", "bottom"),
        ],
        # Panel c2
        [
            (0.040, 48.0, "light", "前馈A", 5, 0, "left", "center"),
            (0.039, 89.2, "light", "前馈B", 7.0, -0.5, "left", "center"),
            (0.070, 72.2, "dark", "循环A", 5, 0, "left", "center"),
            (0.140, 91.2, "dark", "时控", 5, 0.5, "left", "center"),
            (0.142, 85.0, "dark", "自适", -1.5, -7.5, "center", "top"),
            (0.175, 83.2, "dark", "简环", 5.5, 0, "left", "center"),
            (0.040, 88.0, "star", "DMP(I)", 3, -7.5, "left", "top"),
            (0.041, 89.6, "star", "DMP(II)", 4, 6.5, "left", "bottom"),
        ],
        # Panel c3
        [
            (0.041, 41.0, "light", "前馈A", 5, 1.5, "left", "center"),
            (0.041, 69.2, "light", "前馈B", 5.8, 1.8, "left", "center"),
            (0.072, 60.2, "dark", "循环A", 0, -6.2, "center", "top"),
            (0.112, 61.5, "dark", "时控", 5, 0, "left", "center"),
            (0.780, 74.5, "dark", "自适", 0, 6.0, "center", "bottom"),
            (0.042, 68.5, "star", "DMP(I)", 1.0, -3.5, "left", "top"),
            (0.042, 71.8, "star", "DMP(II)", 2.0, 6.8, "left", "bottom"),
        ],
    ]

    c_xticks = [
        [0.04, 0.10, 0.20],
        [0.04, 0.10, 0.20],
        [0.04, 0.10, 0.20],
        [0.04, 0.10, 0.20, 0.50, 1.00],
    ]
    c_xlims = [(0.036, 0.275), (0.036, 0.275), (0.036, 0.275), (0.036, 1.28)]
    c_ylims = [(38.5, 102.5), (38.5, 102.5), (38.5, 102.5), (38.5, 102.5)]

    for idx in range(4):
        ax = fig.add_axes([x_starts[idx], y_row_c, w_col, h_row_c])
        ax.set_xscale("log")
        dc = dark_cols[idx]
        lc = light_cols[idx]

        for x, y, kind, label, dx, dy, ha, va in row_c_data[idx]:
            if kind == "light":
                ax.scatter([x], [y], s=22, color=lc, edgecolors="none", zorder=3)
            elif kind == "dark":
                ax.scatter([x], [y], s=22, color=dc, edgecolors="none", zorder=4)
            else:
                ax.scatter([x], [y], s=60, marker="*", color=star_col, edgecolors="none", zorder=6)

            ax.annotate(
                label,
                xy=(x, y),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=6.5,
                color="#1E1E1E",
                ha=ha,
                va=va,
                zorder=7,
            )

        ax.set_xlim(*c_xlims[idx])
        ax.set_ylim(*c_ylims[idx])
        ax.set_xticks(c_xticks[idx])
        ax.set_xticklabels([f"{v:.2f}" for v in c_xticks[idx]], fontsize=7.5)
        ax.xaxis.set_minor_formatter(mticker.NullFormatter())
        ax.set_yticks([50, 75, 100])
        ax.set_yticklabels(["50", "75", "100"], fontsize=7.5)
        ax.set_xlabel("$M$", fontsize=8.8, labelpad=3.0)
        if idx == 0:
            ax.set_ylabel("准确率 (%)", fontsize=8.5, labelpad=4.0)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#333333")
        ax.spines["bottom"].set_color("#333333")
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)
        ax.tick_params(axis="both", which="major", width=0.7, length=2.8, pad=2.5, colors="#222222")
        ax.tick_params(axis="x", which="minor", width=0.55, length=1.8, colors="#555555")

        if idx == 3:
            legend_handles = [
                Line2D([0], [0], marker="o", color="w", markerfacecolor="#9BA2A8",
                       markersize=4.8, label="前馈架构（浅色）"),
                Line2D([0], [0], marker="o", color="w", markerfacecolor="#222222",
                       markersize=4.8, label="循环架构（深色）"),
                Line2D([0], [0], marker="*", color="w", markerfacecolor=star_col,
                       markersize=7.6, label="DMP模型（本文）"),
            ]
            ax.legend(
                handles=legend_handles,
                loc="upper right",
                bbox_to_anchor=(1.02, 1.30),
                frameon=False,
                fontsize=7.3,
                handletextpad=0.35,
                labelspacing=0.22,
                borderaxespad=0.1,
            )

    # Panel letters a, b, c
    fig.text(0.012, 0.968, "a", fontsize=11.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.012, 0.642, "b", fontsize=11.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.012, 0.312, "c", fontsize=11.5, fontweight="bold", color="#111111", va="top", ha="left")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
