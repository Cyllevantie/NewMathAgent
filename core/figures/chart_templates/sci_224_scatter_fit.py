import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    hx = hx.lstrip("#")
    return np.array([int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _tint_color(color, mix_white: float = 0.72):
    rgb = _hex_to_rgb(color) if isinstance(color, str) else np.array(color[:3], dtype=float)
    return tuple(rgb * (1.0 - mix_white) + mix_white)


def _resolve_colors():
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_pal:
        pal = get_palette("auto")
        primary = pal[0]
        band_src = pal[1] if len(pal) > 1 else pal[0]
        band = _tint_color(band_src, 0.70)
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        primary = cmap(0.28)
        band = _tint_color(cmap(0.82), 0.70)
    else:
        primary = "#9D62A6"
        band = "#FCE1C6"
    return primary, band


def _generate_burst_strip(rng, clusters, trend_fn, seed_extra=0):
    """Generate high-density vertical burst scatter points with crisp bout streaks capped at y=70.0."""
    xs_all = []
    ys_all = []
    for x0, x1, n_pts, spread_low, top_frac, low_tail_n in clusters:
        # Concentrate points into narrow sub-bursts to mimic discrete bout streaks
        n_bouts = max(2, int(round((x1 - x0) / 0.014)))
        bout_centers = np.linspace(x0 + 0.003, x1 - 0.003, n_bouts) + rng.uniform(-0.0018, 0.0018, n_bouts)
        bout_idx = rng.integers(0, n_bouts, size=n_pts)
        xs = bout_centers[bout_idx] + rng.normal(0.0, 0.0022, size=n_pts)
        xs = np.clip(xs, x0, x1)
        # Main mass biased strongly toward 66..70 with crisp upper ceiling at 70.0
        base = trend_fn(xs)
        u = rng.beta(1.65, 0.95, size=n_pts)
        ys = base + (70.0 - base) * u - rng.exponential(spread_low, size=n_pts) * (1.0 - u)
        # Extra points piled cleanly near/at the ceiling 70.0
        n_top = int(n_pts * top_frac)
        top_idx = rng.choice(n_pts, size=n_top, replace=False)
        ys[top_idx] = rng.uniform(69.50, 70.0, size=n_top)
        # Sparse lower tail down to ~61.6-64.8 aligned to the same bout columns
        if low_tail_n > 0:
            tb_idx = rng.integers(0, n_bouts, size=low_tail_n)
            xt = np.clip(bout_centers[tb_idx] + rng.normal(0.0, 0.0018, size=low_tail_n), x0, x1)
            yt = rng.uniform(61.65 + 0.08 * seed_extra, 64.9, size=low_tail_n)
            xs = np.concatenate([xs, xt])
            ys = np.concatenate([ys, yt])
        ys = np.clip(ys, 61.55, 70.0)
        xs_all.append(xs)
        ys_all.append(ys)
    x_cat = np.concatenate(xs_all)
    y_cat = np.concatenate(ys_all)
    order = np.argsort(x_cat)
    return x_cat[order], y_cat[order]


def _build_moving_average(rng, x_knots, y_knots, n_out=120, jitter=0.14):
    """Construct dense slightly jagged moving-average trajectory matching panel style."""
    x_dense = np.linspace(x_knots[0], x_knots[-1], n_out)
    y_base = np.interp(x_dense, x_knots, y_knots)
    noise = rng.normal(0.0, jitter, size=n_out)
    # Short smoothing kernel so curve looks like a genuine rolling mean
    kernel = np.array([0.2, 0.3, 0.3, 0.2])
    y_sm = np.convolve(noise, kernel, mode="same")
    return x_dense, y_base + y_sm


def main():
    primary_color, band_color = _resolve_colors()
    rng = np.random.default_rng(202604)

    # ---- Left panel synthetic data (3 burst-session days: 66, 67, 68) ----
    # Day 66: dense vertical bout streaks from 66.36 to 66.71
    c66 = [
        (66.362, 66.395, 340, 1.35, 0.14, 14),
        (66.404, 66.432, 290, 1.25, 0.15, 13),
        (66.440, 66.468, 320, 1.20, 0.15, 12),
        (66.476, 66.506, 380, 1.15, 0.16, 16),
        (66.512, 66.544, 420, 1.05, 0.17, 15),
        (66.550, 66.582, 360, 1.15, 0.16, 14),
        (66.594, 66.622, 210, 1.40, 0.14, 10),
        (66.634, 66.662, 200, 1.35, 0.14, 11),
        (66.676, 66.706, 220, 1.35, 0.14, 11),
    ]
    x66, y66 = _generate_burst_strip(
        rng, c66, lambda x: 64.4 + 1.8 * np.sin((x - 66.35) / 0.36 * np.pi), seed_extra=1
    )
    ma66_x, ma66_y = _build_moving_average(
        rng,
        [66.36, 66.40, 66.44, 66.48, 66.52, 66.56, 66.59, 66.62, 66.66, 66.70],
        [65.35, 66.15, 66.55, 66.85, 66.72, 67.88, 66.95, 66.82, 66.78, 66.30],
        n_out=110,
        jitter=0.22,
    )

    # Day 67 (inside shaded intervention band 67..68): 67.36 to 67.80 with crisp bout gaps
    c67 = [
        (67.362, 67.398, 340, 1.25, 0.16, 13),
        (67.405, 67.442, 380, 1.25, 0.16, 16),
        (67.450, 67.488, 390, 1.30, 0.17, 15),
        (67.495, 67.532, 370, 1.20, 0.16, 14),
        (67.540, 67.578, 340, 1.20, 0.16, 12),
        (67.588, 67.624, 240, 1.30, 0.15, 11),
        (67.652, 67.674, 170, 1.35, 0.14, 9),
        (67.772, 67.802, 210, 1.35, 0.16, 9),
    ]
    x67, y67 = _generate_burst_strip(
        rng, c67, lambda x: 65.4 + 0.65 * np.cos((x - 67.40) / 0.35 * np.pi), seed_extra=0
    )
    ma67a_x, ma67a_y = _build_moving_average(
        rng,
        [67.36, 67.40, 67.45, 67.50, 67.54, 67.58, 67.62, 67.67],
        [67.85, 67.20, 67.08, 67.02, 67.95, 67.75, 67.65, 67.75],
        n_out=95,
        jitter=0.18,
    )
    ma67b_x, ma67b_y = _build_moving_average(
        rng,
        [67.774, 67.788, 67.800],
        [67.80, 67.55, 67.68],
        n_out=22,
        jitter=0.15,
    )

    # Day 68: 68.34 to 68.84 with clear gap around 68.62..68.72 and sparser narrow right bouts
    c68 = [
        (68.344, 68.380, 340, 1.15, 0.20, 12),
        (68.385, 68.422, 390, 1.05, 0.22, 12),
        (68.428, 68.468, 430, 0.95, 0.24, 10),
        (68.476, 68.518, 400, 1.00, 0.22, 11),
        (68.526, 68.562, 260, 1.15, 0.18, 10),
        (68.576, 68.606, 175, 1.30, 0.15, 8),
        (68.726, 68.750, 115, 1.35, 0.16, 7),
        (68.806, 68.836, 145, 1.35, 0.16, 8),
    ]
    x68, y68 = _generate_burst_strip(
        rng, c68, lambda x: 66.2 + 1.05 * np.sin((x - 68.34) / 0.30 * np.pi), seed_extra=2
    )
    ma68a_x, ma68a_y = _build_moving_average(
        rng,
        [68.345, 68.38, 68.42, 68.47, 68.51, 68.55, 68.60],
        [67.95, 68.58, 68.88, 69.14, 68.72, 68.50, 68.35],
        n_out=85,
        jitter=0.17,
    )
    ma68b_x, ma68b_y = _build_moving_average(
        rng,
        [68.728, 68.755, 68.805, 68.835],
        [68.28, 68.02, 67.96, 68.22],
        n_out=30,
        jitter=0.13,
    )

    xs_all = np.concatenate([x66, x67, x68])
    ys_all = np.concatenate([y66, y67, y68])

    # ---- Right panel paired data (20 matched observations) ----
    y_ctrl = np.array([
        2.43, 2.20, 1.32, 1.29, 1.06,
        1.04, 0.99, 0.91, 0.62, 0.48,
        0.43, 0.38, 0.33, 0.30, 0.26,
        0.20, 0.13, -0.04, -0.06, -0.92,
    ])
    y_int = np.array([
        2.04, 3.41, 0.89, 0.45, 0.56,
        0.42, 0.02, -0.03, 0.31, 0.91,
        -0.55, 0.41, 0.38, -0.90, 0.46,
        -0.66, 0.14, -0.58, -1.68, -0.55,
    ])
    # Slightly tune mean of intervention bar near 0.28 matching visual balance
    mean_ctrl = float(np.mean(y_ctrl))
    mean_int = float(np.mean(y_int))

    # ---- Figure layout matching reference aspect ratio 0.918 (624x680) ----
    fig = plt.figure(figsize=(4.60, 5.01), facecolor="#FFFFFF")

    # Left panel: high-density scatter strip
    ax1 = fig.add_axes([0.205, 0.175, 0.295, 0.655])
    ax1.set_facecolor("none")

    # Intervention shaded background band (67 to 68)
    ax1.axvspan(67.0, 68.0, color=band_color, alpha=1.0, linewidth=0, zorder=0)

    # Dense purple points with crisp vertical bout visibility
    ax1.scatter(xs_all, ys_all, s=2.9, color=primary_color, alpha=0.86,
                edgecolors="none", linewidths=0, rasterized=False, zorder=2)

    # Moving average lines
    for mx, my in [(ma66_x, ma66_y), (ma67a_x, ma67a_y), (ma67b_x, ma67b_y),
                   (ma68a_x, ma68a_y), (ma68b_x, ma68b_y)]:
        ax1.plot(mx, my, color="#000000", linewidth=2.05, solid_capstyle="round",
                 solid_joinstyle="round", zorder=4)

    # Band label centered above 67..68
    ax1.text(67.5, 70.25, "干预", ha="center", va="bottom",
             fontsize=10.5, color="#000000", clip_on=False)

    ax1.set_xlim(66.0, 69.0)
    ax1.set_ylim(60.0, 70.0)
    ax1.set_xticks([66, 67, 68, 69])
    ax1.set_xticklabels(["66", "67", "68", "69"], fontsize=10.0, color="#000000")
    ax1.set_yticks([60, 65, 70])
    ax1.set_yticklabels(["60", "65", "70"], fontsize=10.0, color="#000000")
    ax1.yaxis.set_minor_locator(mticker.MultipleLocator(1.0))

    ax1.tick_params(axis="both", which="major", direction="in", length=5.2, width=0.85,
                    colors="#000000", pad=4.5)
    ax1.tick_params(axis="y", which="minor", direction="in", length=2.8, width=0.75,
                    colors="#000000")
    ax1.tick_params(axis="x", which="minor", bottom=False)

    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_linewidth(0.85)
    ax1.spines["bottom"].set_linewidth(0.85)
    ax1.spines["left"].set_color("#000000")
    ax1.spines["bottom"].set_color("#000000")

    ax1.set_xlabel("阶段 (天)", fontsize=10.5, color="#000000", labelpad=5.5)
    ax1.set_ylabel("信号成熟度 (天)", fontsize=10.5, color="#000000", labelpad=6.0)

    # Legend inside lower-left of panel
    h_all = plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=primary_color,
                       markeredgecolor="none", markersize=5.2, label="全部")
    h_ma = plt.Line2D([0], [0], marker="o", color="none", markerfacecolor="#000000",
                      markeredgecolor="none", markersize=4.6, label="移动平均")
    leg = ax1.legend(
        handles=[h_all, h_ma],
        loc="lower left",
        bbox_to_anchor=(0.015, 0.015),
        frameon=False,
        handletextpad=0.35,
        handlelength=1.0,
        labelspacing=0.38,
        borderaxespad=0.2,
        fontsize=9.6,
    )
    for txt in leg.get_texts():
        txt.set_color("#000000")

    # Right panel: paired slope plot with hollow mean bars
    ax2 = fig.add_axes([0.715, 0.175, 0.220, 0.655])
    ax2.set_facecolor("none")

    # Zero reference line
    ax2.axhline(0.0, color="#000000", linewidth=0.95, zorder=1)

    # Hollow mean bars
    bar_w = 0.56
    ax2.bar([0.0, 1.0], [mean_ctrl, mean_int], width=bar_w,
            facecolor="none", edgecolor=primary_color, linewidth=1.95, zorder=2)

    # Paired connecting lines
    for yc, yi in zip(y_ctrl, y_int):
        ax2.plot([0.0, 1.0], [yc, yi], color=primary_color, alpha=0.66,
                 linewidth=1.30, zorder=3)

    # Paired scatter dots
    ax2.scatter(np.zeros_like(y_ctrl), y_ctrl, s=26, color=primary_color,
                alpha=0.62, edgecolors=primary_color, linewidths=0.65, zorder=4)
    ax2.scatter(np.ones_like(y_int), y_int, s=26, color=primary_color,
                alpha=0.62, edgecolors=primary_color, linewidths=0.65, zorder=4)

    # Asymmetric significance bracket matching reference
    ax2.plot([0.0, 0.0, 1.0, 1.0], [2.78, 4.14, 4.14, 3.74],
             color="#000000", linewidth=0.80, clip_on=False, zorder=5)
    ax2.text(0.5, 4.17, "*", ha="center", va="bottom",
             fontsize=11.5, color="#000000", clip_on=False, zorder=6)

    ax2.set_xlim(-0.85, 1.70)
    ax2.set_ylim(-2.0, 4.0)
    ax2.set_xticks([0.0, 1.0])
    ax2.set_xticklabels(["对照", "干预"], fontsize=10.0, color="#000000",
                        rotation=40, ha="right", rotation_mode="anchor")
    ax2.set_yticks([-2, 0, 2, 4])
    ax2.set_yticklabels(["−2", "0", "2", "4"], fontsize=10.0, color="#000000")
    ax2.yaxis.set_minor_locator(mticker.MultipleLocator(1.0))

    ax2.tick_params(axis="both", which="major", direction="in", length=5.2, width=0.85,
                    colors="#000000", pad=4.5)
    ax2.tick_params(axis="y", which="minor", direction="in", length=2.8, width=0.75,
                    colors="#000000")
    ax2.tick_params(axis="x", which="minor", bottom=False)

    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_linewidth(0.85)
    ax2.spines["bottom"].set_linewidth(0.85)
    ax2.spines["left"].set_color("#000000")
    ax2.spines["bottom"].set_color("#000000")

    ax2.set_ylabel("每日 Δ信号成熟度 (天)", fontsize=10.5, color="#000000", labelpad=5.0)

    # Panel letter & top title
    fig.text(0.065, 0.942, "d", fontsize=15.0, fontweight="bold",
             color="#000000", ha="left", va="top")
    fig.text(0.555, 0.935, "通道 M–S 单元 H4", fontsize=11.0,
             color="#000000", ha="center", va="top")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
